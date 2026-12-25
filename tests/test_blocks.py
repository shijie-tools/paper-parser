import json
from dataclasses import FrozenInstanceError, asdict

import pytest

from paper_parser import Block, Conversion, convert


def test_convert_emits_heading_blocks_with_markdown_hash_level() -> None:
    # LaTeXML sets abstract and theorem titles as <h6> (arXiv 2402.18614v1): the abstract heading
    # renders as "## Abstract", so its level is 2 rather than 6.
    html = """
    <html><body><article class="ltx_document">
      <h1 class="ltx_title ltx_title_document">Paper Title</h1>
      <div class="ltx_abstract">
        <h6 class="ltx_title ltx_title_abstract">Abstract</h6>
      </div>
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title ltx_title_section"><span class="ltx_tag">1 </span>Introduction</h2>
        <h3 class="ltx_title ltx_title_subsection">Abstract</h3>
        <div id="S1.Thm1" class="ltx_theorem">
          <h6 class="ltx_title ltx_runin"><span class="ltx_tag">Theorem 1.</span></h6>
        </div>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(id=None, type="heading", part="body", level=1, markdown="# Paper Title"),
        Block(id=None, type="heading", part="abstract", level=2, markdown="## Abstract"),
        Block(id="S1", type="heading", part="body", level=2, markdown="## 1 Introduction"),
        Block(id=None, type="heading", part="body", level=3, markdown="### Abstract"),
        Block(id="S1.Thm1", type="heading", part="body", level=6, markdown="###### Theorem 1."),
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_paragraph_blocks_for_p_stray_text_and_standalone_note() -> None:
    # Top-level stray text occurs in inline enumerations (arXiv 2402.19173v1 #I1.ix1), and
    # unmatched \footnotetext stands alone as span.ltx_note (arXiv 2406.07843v3 #footnotex1).
    html = """
    <html><body><article class="ltx_document">
      <div id="S1.p1" class="ltx_para"><p id="S1.p1.1" class="ltx_p">First paragraph.</p></div>
      <div id="I1" class="ltx_inline-itemize">
        <div id="I1.ix1" class="ltx_inline-item"><span class="ltx_tag">1)</span> stray item</div>
      </div>
      <span id="footnotex1" class="ltx_note ltx_role_footnotetext"><sup
        class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><sup class="ltx_note_mark">2</sup><span
        class="ltx_note_type">footnotetext: </span>Standalone note.</span></span></span>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(id="S1.p1.1", type="paragraph", part="body", level=None, markdown="First paragraph."),
        Block(id=None, type="paragraph", part="body", level=None, markdown="1)"),
        Block(id=None, type="paragraph", part="body", level=None, markdown="stray item"),
        Block(
            id="footnotex1",
            type="paragraph",
            part="body",
            level=None,
            markdown="2 Standalone note.",
        ),
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_equation_blocks_for_equation_tables_and_block_math() -> None:
    # Numbered equations and aligned groups use <table class="ltx_equation ..."> (arXiv
    # 2312.10275v2 #S3.E1); bare display <math> is also an equation block.
    html = """
    <html><body><article class="ltx_document">
      <table id="S3.E1" class="ltx_equation ltx_eqn_table">
        <tr class="ltx_equation ltx_eqn_row ltx_align_baseline">
          <td class="ltx_eqn_cell ltx_eqn_center_padleft"></td>
          <td class="ltx_eqn_cell ltx_align_center"><math alttext="x=1"
            display="block">x=1</math></td>
          <td class="ltx_eqn_cell ltx_eqn_center_padright"></td>
          <td rowspan="1" class="ltx_eqn_cell ltx_eqn_eqno ltx_align_middle ltx_align_right"><span
            class="ltx_tag ltx_tag_equation ltx_align_right">(1)</span></td>
        </tr>
      </table>
      <table id="S3.EGx1" class="ltx_equationgroup ltx_eqn_align ltx_eqn_table">
        <tbody id="S3.E2"><tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell ltx_align_right"><math alttext="a" display="inline">a</math></td>
          <td class="ltx_eqn_cell ltx_align_left"><math alttext="=b" display="inline">=b</math></td>
        </tr></tbody>
      </table>
      <math id="S3.m1" alttext="y=2" display="block">y=2</math>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.level) for block in result.blocks] == [
        ("S3.E1", "equation", None),
        ("S3.EGx1", "equation", None),
        ("S3.m1", "equation", None),
    ]
    assert result.blocks[0].markdown == "$$\nx=1 \\tag{1}\n$$"
    assert result.blocks[2].markdown == "$$\ny=2\n$$"
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_figure_blocks_for_ltx_figure_and_inline_svg() -> None:
    # Figures are <figure class="ltx_figure"> holding images or <svg class="ltx_picture">
    # (arXiv 2402.18614v1 #S3.F2).
    html = """
    <html><body><article class="ltx_document">
      <figure id="S3.F1" class="ltx_figure">
        <img src="https://arxiv.org/html/2402.18614v1/x1.png" alt="Refer to caption"/>
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 1:
          </span>Plot.</figcaption>
      </figure>
      <figure id="S3.F2" class="ltx_figure">
        <svg id="S3.F2.pic1" class="ltx_picture" viewBox="0 0 10 10"><path d="M 0 0 L 10 10"/></svg>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(
            id="S3.F1",
            type="figure",
            part="body",
            level=None,
            markdown="![Figure](https://arxiv.org/html/2402.18614v1/x1.png)\n\n**Figure 1:** Plot.",
        ),
        Block(
            id="S3.F2",
            type="figure",
            part="body",
            level=None,
            markdown="*[Inline SVG figure not rendered]*",
        ),
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_table_blocks_for_ltx_table_figure_and_bare_tabular() -> None:
    # LaTeXML wraps a table float in <figure class="ltx_table"> (arXiv 2112.12750v1 #S4.T1); its
    # class marks it as a table rather than a figure.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.T1" class="ltx_table">
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 1:
          </span>Scores.</figcaption>
        <table class="ltx_tabular">
          <tr><th>Model</th><th>Acc</th></tr>
          <tr><td>Base</td><td>91.2</td></tr>
        </table>
      </figure>
      <table id="S4.T2" class="ltx_tabular">
        <tr><th>A</th><th>B</th></tr>
        <tr><td>1</td><td>2</td></tr>
      </table>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.level) for block in result.blocks] == [
        ("S4.T1", "table", None),
        ("S4.T2", "table", None),
    ]
    assert result.blocks[0].markdown.startswith("**Table 1:** Scores.\n\n| Model | Acc |")
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_list_and_quote_blocks() -> None:
    # Itemize/enumerate lists and <blockquote class="ltx_quote"> (arXiv 2412.18716v2).
    html = """
    <html><body><article class="ltx_document">
      <ul id="S2.I1" class="ltx_itemize">
        <li id="S2.I1.i1" class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span><div
          class="ltx_para"><p class="ltx_p">Alpha</p></div></li>
      </ul>
      <ol id="S2.I2" class="ltx_enumerate">
        <li id="S2.I2.i1" class="ltx_item"><span class="ltx_tag ltx_tag_item">1.</span><div
          class="ltx_para"><p class="ltx_p">First</p></div></li>
      </ol>
      <blockquote id="S2.Q1" class="ltx_quote">
        <p class="ltx_p">Quoted passage.</p>
      </blockquote>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(id="S2.I1", type="list", part="body", level=None, markdown="- Alpha"),
        Block(id="S2.I2", type="list", part="body", level=None, markdown="1. First"),
        Block(id="S2.Q1", type="quote", part="body", level=None, markdown="> Quoted passage."),
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_code_blocks_and_normalizes_blank_lines_inside_pre() -> None:
    # Algorithm floats carry ltx_float_algorithm on <figure> (arXiv 2503.11470v1 #alg1); code
    # listings use figure.ltx_lstlisting or div.ltx_listing (arXiv 2409.00921v1 #S1.p3.1); a <pre>
    # with consecutive blank lines is normalized per block so joining matches whole-paper output
    # (arXiv 2505.23833v1 #A1.SS10.SSS2.p3.2).
    html = """
    <html><body><article class="ltx_document">
      <figure id="alg1" class="ltx_float ltx_float_algorithm ltx_framed">
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_listing">Algorithm 1
          </span>Step</figcaption>
        <div class="ltx_listing">
          <div class="ltx_listingline"><span
            class="ltx_tag ltx_tag_listingline">1:</span>for $i=1$ to $n$ do</div>
        </div>
      </figure>
      <div id="S1.p3.1" class="ltx_framed ltx_listing ltx_lst_language_python ltx_lstlisting">
        <div class="ltx_listingline">def f(x): return x</div>
      </div>
      <pre id="A1.SS10.SSS2.p3.2" class="ltx_verbatim">line 1\n\n\nline 2</pre>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.level) for block in result.blocks] == [
        ("alg1", "code", None),
        ("S1.p3.1", "code", None),
        ("A1.SS10.SSS2.p3.2", "code", None),
    ]
    assert result.blocks[2].markdown == "```\nline 1\n\nline 2\n```"
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_emits_single_references_block_for_entire_bibliography() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Author One. Title One, 2023.</span></li>
          <li id="bib.bib2" class="ltx_bibitem"><span class="ltx_tag">[2]</span>
            <span class="ltx_bibblock">Author Two. Title Two, 2024.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(
            id="bib",
            type="references",
            part="references",
            level=None,
            markdown=(
                "## References\n\n- [1] Author One. Title One, 2023.\n"
                "- [2] Author Two. Title Two, 2024."
            ),
            entry_ids=("bib.bib1", "bib.bib2"),
        ),
    )


def test_convert_assigns_part_from_latexml_classes_not_heading_text_or_position() -> None:
    # A section titled "Appendix" without \appendix stays ltx_section -> body; body blocks can
    # also follow ltx_bibliography (arXiv 2405.11943v2, 2505.03349v1).
    html = """
    <html><body><article class="ltx_document">
      <h1 class="ltx_title ltx_title_document">Title</h1>
      <div class="ltx_abstract">
        <h6 class="ltx_title ltx_title_abstract">Abstract</h6>
        <p id="abs.p1" class="ltx_p">Summary.</p>
      </div>
      <div id="kw" class="ltx_keywords"><h6 class="ltx_title ltx_title_keywords">Keywords:</h6>
        <p id="kw.p1" class="ltx_p">graphs</p>
      </div>
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title ltx_title_section">Appendix Without Macro</h2>
        <p id="S1.p1" class="ltx_p">Still body.</p>
      </section>
      <section id="ack" class="ltx_acknowledgements">
        <h6 class="ltx_title ltx_title_acknowledgements">Acknowledgements.</h6>
        <p id="ack.p1" class="ltx_p">Thanks.</p>
      </section>
      <section id="A1" class="ltx_appendix">
        <h2 class="ltx_title ltx_title_appendix"><span class="ltx_tag">Appendix A </span>Proofs</h2>
        <p id="A1.p1" class="ltx_p">Proof details.</p>
      </section>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Ref.</span></li>
        </ul>
      </section>
      <div class="ltx_para"><p id="post.p1" class="ltx_p">Trailing contact block.</p></div>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.part) for block in result.blocks] == [
        (None, "heading", "body"),
        (None, "heading", "abstract"),
        ("abs.p1", "paragraph", "abstract"),
        ("kw", "paragraph", "body"),
        ("S1", "heading", "body"),
        ("S1.p1", "paragraph", "body"),
        ("ack", "heading", "body"),
        ("ack.p1", "paragraph", "body"),
        ("A1", "heading", "appendix"),
        ("A1.p1", "paragraph", "appendix"),
        ("bib", "references", "references"),
        ("post.p1", "paragraph", "body"),
    ]


def test_convert_resolves_block_ids_and_drops_duplicate_ids_to_none() -> None:
    # Only headings fall back to their parent element's id; non-headings without their own id get
    # None even inside a container with an id, and duplicate ids become None rather than repeating.
    html = """
    <html><body><article class="ltx_document">
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title ltx_title_section">Section</h2>
        <h3 id="S1.custom" class="ltx_title ltx_title_subsection">Own Heading Id</h3>
        <div id="S1.p1" class="ltx_para"><p class="ltx_p">Paragraph without own id.</p></div>
        <p id="   " class="ltx_p">Blank id attribute.</p>
        <p id="dup" class="ltx_p">First with id.</p>
        <p id="dup" class="ltx_p">Duplicate id.</p>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert [block.id for block in result.blocks] == ["S1", "S1.custom", None, None, "dup", None]


def test_convert_keeps_footnote_definitions_in_referencing_block_markdown() -> None:
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_para"><p id="S1.p1.1" class="ltx_p">Claim <span id="footnote1"
        class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
        class="ltx_note_outer"><span class="ltx_note_content"><sup
        class="ltx_note_mark">1</sup><span class="ltx_tag ltx_tag_note">1</span>Note
        body.</span></span></span> holds.</p></div>
      <div class="ltx_para"><p id="S1.p2.1" class="ltx_p">Next paragraph.</p></div>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(
            id="S1.p1.1",
            type="paragraph",
            part="body",
            level=None,
            markdown="Claim[^1] holds.\n\n[^1]: Note body.",
        ),
        Block(
            id="S1.p2.1",
            type="paragraph",
            part="body",
            level=None,
            markdown="Next paragraph.",
        ),
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_skips_empty_blocks_and_returns_empty_tuple_on_blank_input() -> None:
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_authors">Ignored author</div>
      <h2 class="ltx_title">   </h2>
      <p id="empty.p" class="ltx_p">   </p>
      <p id="nocite.p" class="ltx_p"><cite class="ltx_cite"><a class="ltx_ref">1</a></cite></p>
      <blockquote id="empty.q" class="ltx_quote"></blockquote>
      <pre id="empty.pre" class="ltx_verbatim">   </pre>
      <p id="real.p" class="ltx_p">Kept.</p>
    </article></body></html>
    """
    assert convert("").blocks == ()
    assert convert("   \n  ").blocks == ()

    result = convert(html)
    assert result.blocks == (
        Block(id="real.p", type="paragraph", part="body", level=None, markdown="Kept."),
    )


def test_convert_classifies_unmatched_footnotetext_inside_empty_heading_as_paragraph() -> None:
    # When an outer heading renders empty and only its inner \footnotetext produces text, the
    # rescued note is a paragraph (id=None), not a level-0 heading stealing the section id.
    html = """
    <html><body><article class="ltx_document">
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title"><span id="footnotex1" class="ltx_note ltx_role_footnotetext"><sup
          class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span
          class="ltx_note_content"><sup class="ltx_note_mark">2</sup><span
          class="ltx_note_type">footnotetext: </span>Orphan note.</span></span></span></h2>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks == (
        Block(id=None, type="paragraph", part="body", level=None, markdown="2 Orphan note."),
    )
    assert result.markdown == "2 Orphan note."


def test_block_is_frozen_and_asdict_serializes_to_json() -> None:
    result = convert(
        '<article class="ltx_document"><section id="S1" class="ltx_section">'
        '<h2 class="ltx_title">1 Intro</h2><p id="S1.p1.1" class="ltx_p">Body.</p>'
        "</section></article>"
    )

    payload = json.loads(json.dumps([asdict(block) for block in result.blocks]))
    assert payload == [
        {
            "id": "S1",
            "type": "heading",
            "part": "body",
            "level": 2,
            "markdown": "## 1 Intro",
            "entry_ids": [],
        },
        {
            "id": "S1.p1.1",
            "type": "paragraph",
            "part": "body",
            "level": None,
            "markdown": "Body.",
            "entry_ids": [],
        },
    ]
    assert Conversion(markdown="x", figures={}).blocks == ()

    with pytest.raises(FrozenInstanceError):
        result.blocks[0].markdown = "changed"  # type: ignore[misc]  # verifies frozen dataclass


def test_convert_splits_captionless_figure_wrapping_mixed_figure_and_captionof_tables() -> None:
    # A captionless minipage figure wrapping one figure and two tables whose captions come from
    # \captionof{table} as sibling caption-only <figure class="ltx_table"> cells (arXiv 2512.14480
    # #S4.F3) splits into one figure block and two table blocks with their own ids and footnotes.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F3" class="ltx_figure">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S4.F3.fig1" class="ltx_figure ltx_figure_panel ltx_minipage">
              <img src="https://arxiv.org/html/2512.14480v1/plot.png" alt="Distribution" />
              <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 3:
                </span>Similarity distribution.</figcaption>
            </figure>
          </div>
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S4.F3.fig2" class="ltx_figure ltx_figure_panel ltx_minipage">
              <div class="ltx_flex_figure">
                <div class="ltx_flex_cell ltx_flex_size_2">
                  <div id="S4.F3.fig2.1" class="ltx_inline-block ltx_figure_panel">
                    <span class="ltx_transformed_inner">
                      <table id="S4.F3.fig2.1.1" class="ltx_tabular">
                        <tr><th>Part</th><th>GFLOPs<span class="ltx_note ltx_role_footnote"><sup
                          class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
                          class="ltx_note_content"><span class="ltx_tag ltx_tag_note">1</span>Per
                          image.</span></span></span></th></tr>
                        <tr><td>Head</td><td>0.05</td></tr>
                      </table>
                    </span>
                  </div>
                </div>
                <div class="ltx_flex_cell ltx_flex_size_2">
                  <figure id="S4.T3" class="ltx_table ltx_figure_panel">
                    <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 3:
                      </span>FLOPs count.</figcaption>
                  </figure>
                </div>
                <div class="ltx_flex_break"></div>
                <div class="ltx_flex_cell ltx_flex_size_2">
                  <div id="S4.F3.fig2.2" class="ltx_inline-block ltx_figure_panel">
                    <span class="ltx_transformed_inner">
                      <table id="S4.F3.fig2.2.1" class="ltx_tabular">
                        <tr><th>Metric</th><th>Value</th></tr>
                        <tr><td>Slope</td><td>0.14</td></tr>
                      </table>
                    </span>
                  </div>
                </div>
                <div class="ltx_flex_cell ltx_flex_size_2">
                  <figure id="S4.T4" class="ltx_table ltx_figure_panel">
                    <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 4:
                      </span>Summary<span class="ltx_note ltx_role_footnote"><sup
                      class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span
                      class="ltx_note_content"><span class="ltx_tag ltx_tag_note">2</span>Over 1k
                      words.</span></span></span>.</figcaption>
                  </figure>
                </div>
              </div>
            </figure>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.part) for block in result.blocks] == [
        ("S4.F3.fig1", "figure", "body"),
        ("S4.T3", "table", "body"),
        ("S4.T4", "table", "body"),
    ]
    assert result.blocks[0].markdown == (
        "![Distribution](https://arxiv.org/html/2512.14480v1/plot.png)\n\n"
        "**Figure 3:** Similarity distribution."
    )
    assert result.blocks[1].markdown == (
        "| Part | GFLOPs[^1] |\n| --- | --- |\n| Head | 0.05 |\n\n"
        "**Table 3:** FLOPs count.\n\n"
        "[^1]: Per image."
    )
    assert result.blocks[2].markdown == (
        "| Metric | Value |\n| --- | --- |\n| Slope | 0.14 |\n\n"
        "**Table 4:** Summary[^2].\n\n"
        "[^2]: Over 1k words."
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_splits_captionless_table_float_wrapping_minipage_tables() -> None:
    # Two side-by-side tables in a captionless <figure class="ltx_table"> (arXiv 2402.19173v1
    # #A2.T27): LaTeXML gives the inner minipages `ltx_figure`, so they inherit "table" from the
    # unwrapped outer table float.
    html = """
    <html><body><article class="ltx_document">
      <section id="A2" class="ltx_appendix">
        <figure id="A2.T27" class="ltx_table">
          <div class="ltx_flex_figure ltx_flex_table">
            <div class="ltx_flex_cell ltx_flex_size_2">
              <figure id="A2.T27.fig1" class="ltx_figure ltx_figure_panel ltx_minipage">
                <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Table 26:
                  </span>Left table.</figcaption>
                <table class="ltx_tabular">
                  <tr><th>A</th><th>B</th></tr>
                  <tr><td>1</td><td>2</td></tr>
                </table>
              </figure>
            </div>
            <div class="ltx_flex_cell ltx_flex_size_2">
              <figure id="A2.T27.fig2" class="ltx_figure ltx_figure_panel ltx_minipage">
                <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Table 27:
                  </span>Right table.</figcaption>
                <table class="ltx_tabular">
                  <tr><th>C</th><th>D</th></tr>
                  <tr><td>3</td><td>4</td></tr>
                </table>
              </figure>
            </div>
          </div>
        </figure>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.part) for block in result.blocks] == [
        ("A2.T27.fig1", "table", "appendix"),
        ("A2.T27.fig2", "table", "appendix"),
    ]
    assert result.blocks[0].markdown.startswith("**Table 26:** Left table.\n\n| A | B |")
    assert result.blocks[1].markdown.startswith("**Table 27:** Right table.\n\n| C | D |")
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_splits_captionless_figure_wrapping_side_by_side_figures() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F8" class="ltx_figure">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S4.F7" class="ltx_figure ltx_figure_panel ltx_minipage">
              <img src="https://arxiv.org/html/2401.00001v1/a.png" alt="Left" />
              <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 7:
                </span>First.</figcaption>
            </figure>
          </div>
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S4.F8.fig2" class="ltx_figure ltx_figure_panel ltx_minipage">
              <img src="https://arxiv.org/html/2401.00001v1/b.png" alt="Right" />
              <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 8:
                </span>Second.</figcaption>
            </figure>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [
        ("S4.F7", "figure"),
        ("S4.F8.fig2", "figure"),
    ]
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_keeps_captioned_figure_with_subpanels_as_one_block() -> None:
    # Subfigures/subtables sharing an outer caption (arXiv 1701.06639v1 #S5.F2, 2112.12750v1
    # #S5.T3) stay a single block with the outer figure's id and type.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S5.F2" class="ltx_figure ltx_panels_gallery">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S5.F2.sf1" class="ltx_figure ltx_figure_panel">
              <img src="https://arxiv.org/html/1701.06639v1/a.png" alt="A" />
              <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">(a)</span>
                First panel.</figcaption>
            </figure>
          </div>
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure id="S5.F2.sf2" class="ltx_figure ltx_figure_panel">
              <img src="https://arxiv.org/html/1701.06639v1/b.png" alt="B" />
              <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">(b)</span>
                Second panel.</figcaption>
            </figure>
          </div>
        </div>
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 2:
          </span>Combined panels.</figcaption>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [("S5.F2", "figure")]
    assert "**(a)** First panel." in result.blocks[0].markdown
    assert "**Figure 2:** Combined panels." in result.blocks[0].markdown


def test_convert_keeps_captioned_ltx_flex_figure_with_subpanels_as_one_block() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure id="S5.F2" class="ltx_figure ltx_flex_figure">
        <div class="ltx_flex_cell ltx_flex_size_2">
          <figure id="S5.F2.sf1" class="ltx_figure ltx_figure_panel">
            <img src="https://arxiv.org/html/1701.06639v1/a.png" alt="A" />
            <figcaption class="ltx_caption"><span class="ltx_tag">(a)</span> First.</figcaption>
          </figure>
        </div>
        <div class="ltx_flex_cell ltx_flex_size_2">
          <figure id="S5.F2.sf2" class="ltx_figure ltx_figure_panel">
            <img src="https://arxiv.org/html/1701.06639v1/b.png" alt="B" />
            <figcaption class="ltx_caption"><span class="ltx_tag">(b)</span> Second.</figcaption>
          </figure>
        </div>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 2:</span> Combined.
        </figcaption>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [("S5.F2", "figure")]
    assert "**Figure 2:** Combined." in result.blocks[0].markdown


def test_convert_does_not_treat_inline_svg_figure_as_caption_only_in_flex_row() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F1" class="ltx_figure">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell"><p id="S4.p1" class="ltx_p">Introductory note.</p></div>
          <div class="ltx_flex_cell">
            <figure id="S4.F2" class="ltx_figure ltx_figure_panel">
              <svg class="ltx_picture" viewBox="0 0 10 10"><path d="M 0 0 L 10 10"/></svg>
              <figcaption class="ltx_caption"><span class="ltx_tag">Figure 2:</span>
                TikZ diagram.</figcaption>
            </figure>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [
        ("S4.p1", "paragraph"),
        ("S4.F2", "figure"),
    ]
    assert result.blocks[0].markdown == "Introductory note."
    assert (
        result.blocks[1].markdown
        == "*[Inline SVG figure not rendered]*\n\n**Figure 2:** TikZ diagram."
    )


def test_convert_classifies_paired_image_cell_inside_table_wrapper_as_figure() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.T1" class="ltx_table">
        <div class="ltx_flex_figure ltx_flex_table">
          <div class="ltx_flex_cell">
            <img src="https://arxiv.org/html/2512.14480v1/plot.png" alt="Plot" />
          </div>
          <div class="ltx_flex_cell">
            <figure id="S4.F1" class="ltx_figure ltx_figure_panel">
              <figcaption class="ltx_caption"><span class="ltx_tag">Figure 1:</span>
                Plot.</figcaption>
            </figure>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [("S4.F1", "figure")]
    assert result.blocks[0].markdown == (
        "![Plot](https://arxiv.org/html/2512.14480v1/plot.png)\n\n**Figure 1:** Plot."
    )


def test_convert_rasterizes_svg_once_in_mixed_unwrapped_flex_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A mixed row (inline SVG + paragraph) inside an unwrapped ltx_flex_figure must render its
    # inline SVG only once, so it does not double-count against the 40-figure limit.
    calls: list[str | None] = []

    def fake_rasterize(svg_tag: object) -> bytes:
        calls.append(getattr(svg_tag, "get", lambda _: None)("id"))
        return b"fake-png-bytes"

    monkeypatch.setattr("paper_parser._svg._rasterize_inline_svg_to_png", fake_rasterize)
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F1" class="ltx_figure">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell">
            <svg id="pic1" class="ltx_picture" viewBox="0 0 10 10"><path d="M 0 0 L 10 10"/></svg>
          </div>
          <div class="ltx_flex_cell"><p id="note1" class="ltx_p">Side note.</p></div>
          <div class="ltx_flex_break"></div>
          <div class="ltx_flex_cell">
            <figure id="S4.F2" class="ltx_figure ltx_figure_panel">
              <img src="https://arxiv.org/html/2512.14480v1/b.png" alt="B" />
              <figcaption class="ltx_caption"><span class="ltx_tag">Figure 2:</span> B.
              </figcaption>
            </figure>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    result = convert(html, render_svg=True)

    assert len(calls) == 1
    assert [(block.id, block.type) for block in result.blocks] == [
        ("pic1", "figure"),
        ("note1", "paragraph"),
        ("S4.F2", "figure"),
    ]
    assert len(result.figures) == 1
    filename = next(iter(result.figures))
    assert result.blocks[0].markdown == f"![Figure]({filename})"


def test_convert_splits_figure_with_multiple_direct_figcaptions_for_mixed_table_and_figure() -> (
    None
):
    # The structure of arXiv 2103.00020v1 (#A1.F22), with invented text: one
    # `<figure class="ltx_table">` holding flat sibling `[content, figcaption]` pairs for a table
    # and a figure. Each pair becomes its own block with its own id, type and footnotes.
    html = """
    <html><body><article class="ltx_document">
      <section id="A1" class="ltx_appendix">
        <figure id="A1.F22" class="ltx_table">
          <div class="ltx_flex_figure ltx_flex_table">
            <div class="ltx_flex_cell ltx_flex_size_1">
              <table id="A1.F22.2" class="ltx_tabular ltx_figure_panel">
                <tr><th>Model</th><th>Acc<span class="ltx_note ltx_role_footnote"><sup
                  class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
                  class="ltx_note_content"><span class="ltx_tag ltx_tag_note">1</span>Top-1
                  score.</span></span></span></th></tr>
                <tr><td>Base</td><td>81.1</td></tr>
              </table>
            </div>
          </div>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 11:
            </span>Summary scores.</figcaption>
          <div class="ltx_flex_figure">
            <div class="ltx_flex_cell ltx_flex_size_1">
              <object id="A1.F22.g1" type="image/svg+xml"
                data="https://arxiv.org/html/2103.00020v1/plot.svg"
                class="ltx_graphics ltx_figure_panel"></object>
            </div>
          </div>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Figure 22:
            </span>Comparison curve<span class="ltx_note ltx_role_footnote"><sup
            class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span
            class="ltx_note_content"><span class="ltx_tag ltx_tag_note">2</span>Averaged over
            runs.</span></span></span>.</figcaption>
        </figure>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.part) for block in result.blocks] == [
        ("A1.F22.2", "table", "appendix"),
        ("A1.F22.g1", "figure", "appendix"),
    ]
    assert result.blocks[0].markdown == (
        "| Model | Acc[^1] |\n| --- | --- |\n| Base | 81.1 |\n\n"
        "**Table 11:** Summary scores.\n\n"
        "[^1]: Top-1 score."
    )
    assert result.blocks[1].markdown == (
        "![Figure](https://arxiv.org/html/2103.00020v1/plot.svg)\n\n"
        "**Figure 22:** Comparison curve[^2].\n\n"
        "[^2]: Averaged over runs."
    )
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_splits_figure_with_multiple_direct_figcaptions_for_stacked_tables() -> None:
    # The structure of arXiv 2103.00020v1 (#A6.T20.fig1), with invented text, plus the
    # caption-before-body layout: each `[table, figcaption]` or `[figcaption, table]` pair splits
    # cleanly.
    html = """
    <html><body><article class="ltx_document">
      <section id="A6" class="ltx_appendix">
        <figure id="A6.T20.fig1" class="ltx_table ltx_minipage">
          <div class="ltx_flex_figure ltx_flex_table">
            <div class="ltx_flex_cell ltx_flex_size_1">
              <table id="A6.T20.fig1.2" class="ltx_tabular ltx_figure_panel">
                <tr><th>Param</th><th>Value</th></tr>
                <tr><td>Batch</td><td>32</td></tr>
              </table>
            </div>
          </div>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 18:
            </span>Common settings.</figcaption>
          <div class="ltx_flex_figure">
            <div class="ltx_flex_cell ltx_flex_size_1">
              <table id="A6.T20.fig1.3" class="ltx_tabular ltx_figure_panel">
                <tr><th>Model</th><th>LR</th></tr>
                <tr><td>Small</td><td>1e-4</td></tr>
              </table>
            </div>
          </div>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 19:
            </span>Small settings.</figcaption>
          <div class="ltx_flex_figure">
            <div class="ltx_flex_cell ltx_flex_size_1">
              <table class="ltx_tabular ltx_figure_panel">
                <tr><th>Model</th><th>LR</th></tr>
                <tr><td>Large</td><td>5e-5</td></tr>
              </table>
            </div>
          </div>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 20:
            </span>Large settings.</figcaption>
        </figure>
        <figure id="A6.T22" class="ltx_table">
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 21:
            </span>Top captioned first.</figcaption>
          <table id="A6.T22.1" class="ltx_tabular">
            <tr><th>K</th><th>V</th></tr>
            <tr><td>a</td><td>1</td></tr>
          </table>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 22:
            </span>Top captioned second.</figcaption>
          <table id="A6.T22.2" class="ltx_tabular">
            <tr><th>K</th><th>V</th></tr>
            <tr><td>b</td><td>2</td></tr>
          </table>
        </figure>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type, block.part) for block in result.blocks] == [
        ("A6.T20.fig1.2", "table", "appendix"),
        ("A6.T20.fig1.3", "table", "appendix"),
        (None, "table", "appendix"),
        ("A6.T22.1", "table", "appendix"),
        ("A6.T22.2", "table", "appendix"),
    ]
    assert result.blocks[0].markdown.endswith("**Table 18:** Common settings.")
    assert result.blocks[1].markdown.endswith("**Table 19:** Small settings.")
    assert result.blocks[2].markdown.endswith("**Table 20:** Large settings.")
    assert result.blocks[3].markdown.startswith("**Table 21:** Top captioned first.")
    assert result.blocks[4].markdown.startswith("**Table 22:** Top captioned second.")
    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_keeps_figure_with_two_captions_framing_one_table_as_one_block() -> None:
    # A single table framed by both a top caption and a bottom note caption does not alternate
    # cleanly into pairs, so it stays one block with the outer figure's id.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.T1" class="ltx_table">
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 1:
          </span>Results.</figcaption>
        <table id="S4.T1.1" class="ltx_tabular">
          <tr><th>A</th><th>B</th></tr>
          <tr><td>1</td><td>2</td></tr>
        </table>
        <figcaption class="ltx_caption">Notes on methodology.</figcaption>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert [(block.id, block.type) for block in result.blocks] == [("S4.T1", "table")]
    assert "**Table 1:** Results." in result.blocks[0].markdown
    assert "**Notes on methodology.**" in result.blocks[0].markdown


def test_convert_multi_caption_figure_splits_code_slice_and_rejects_adjacent_captions() -> None:
    split_code_html = """
    <html><body><article class="ltx_document">
      <figure id="A1.F9" class="ltx_figure">
        <div id="A1.F9.l1" class="ltx_listing ltx_lst_language_python">
          <div class="ltx_listingline">return 42</div>
        </div>
        <figcaption class="ltx_caption"><span class="ltx_tag">Listing 1:</span>
          Helper.</figcaption>
        <img id="A1.F9.g1" src="plot.png" alt="Plot" />
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 9:</span>
          Plot.</figcaption>
      </figure>
    </article></body></html>
    """
    split_result = convert(split_code_html, base_url="https://arxiv.org/html/2408.04883v2/")
    assert [(block.id, block.type) for block in split_result.blocks] == [
        ("A1.F9.l1", "code"),
        ("A1.F9.g1", "figure"),
    ]

    adjacent_last_html = """
    <html><body><article class="ltx_document">
      <figure id="A1.F10" class="ltx_figure">
        <img src="a.png" alt="A" />
        <figcaption class="ltx_caption">Cap 1</figcaption>
        <figcaption class="ltx_caption">Cap 2</figcaption>
      </figure>
      <figure id="A1.F11" class="ltx_figure">
        <figcaption class="ltx_caption">Cap 1</figcaption>
        <figcaption class="ltx_caption">Cap 2</figcaption>
        <img src="b.png" alt="B" />
      </figure>
      <figure id="A1.F12" class="ltx_figure">
        <figcaption class="ltx_caption">Cap 1</figcaption>
        <img src="c.png" alt="C" />
        <figcaption class="ltx_caption">Cap 2</figcaption>
      </figure>
    </article></body></html>
    """
    unsplit = convert(adjacent_last_html, base_url="https://arxiv.org/html/2408.04883v2/")
    assert [(block.id, block.type) for block in unsplit.blocks] == [
        ("A1.F10", "figure"),
        ("A1.F11", "figure"),
        ("A1.F12", "figure"),
    ]


def test_convert_renders_ltx_keywords_as_single_labeled_paragraph_block() -> None:
    # Real LaTeXML ltx_keywords structures from arXiv 2205.07459 (plain text), 2402.18614v1
    # (Index Terms:), and 2506.13124v1 (inline <span> elements without a <p> wrapper that
    # previously shattered into multiple paragraphs), plus adjacent <p> children and footnotes.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_keywords">
        <h6 class="ltx_title ltx_title_keywords">Keywords:&nbsp;</h6>Non-autoregressive Text
        Generation, Machine Translation
      </div>
      <div id="kw2" class="ltx_keywords">
        <h6 class="ltx_title ltx_title_keywords">Index Terms:&nbsp;</h6>
        galaxies: star formation — (ISM:) <span id="3" class="ltx_text">H&#8201;<span
        id="3.1" class="ltx_text ltx_font_smallcaps">ii</span></span> regions<span
        class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
        class="ltx_note_outer"><span class="ltx_note_content"><span
        class="ltx_tag ltx_tag_note">1</span>Astro keyword note.</span></span></span>
      </div>
      <div class="ltx_keywords">
        <h6 class="ltx_title ltx_title_keywords"><em>Keywords:</em></h6><p>first</p><p>second</p>
      </div>
      <div class="ltx_keywords">bare keyword without title</div>
      <div class="ltx_keywords"><h6 class="ltx_title ltx_title_keywords">Keywords:</h6></div>
      <div class="ltx_keywords">   </div>
    </article></body></html>
    """
    result = convert(html)

    assert [(b.id, b.type, b.part, b.level) for b in result.blocks] == [
        (None, "paragraph", "body", None),
        ("kw2", "paragraph", "body", None),
        (None, "paragraph", "body", None),
        (None, "paragraph", "body", None),
        (None, "paragraph", "body", None),
    ]
    assert result.blocks[0].markdown == (
        "**Keywords:** Non-autoregressive Text Generation, Machine Translation"
    )
    assert result.blocks[1].markdown == (
        "**Index Terms:** galaxies: star formation — (ISM:) H ii regions[^1]\n\n"
        "[^1]: Astro keyword note."
    )
    assert result.blocks[2].markdown == "**Keywords:** first second"
    assert result.blocks[3].markdown == "bare keyword without title"
    assert result.blocks[4].markdown == "**Keywords:**"


def test_convert_populates_references_block_entry_ids_in_list_order() -> None:
    # Modeled on arXiv 2512.14480v1 where bib.bib48 displays as [47] and bib.bib49 as [52], plus
    # an entry without an id attribute and an empty entry that is omitted from Markdown.
    html = """
    <html><body><article class="ltx_document">
      <p id="S1.p1" class="ltx_p">Intro.</p>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib48" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[47]</span>
            <span class="ltx_bibblock">J. Li, R. Selvaraju, et al.</span></li>
          <li id="bib.empty" class="ltx_bibitem"></li>
          <li id="bib.bib49" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[52]</span>
            <span class="ltx_bibblock">L. H. Li* et al.</span></li>
          <li class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[53]</span>
            <span class="ltx_bibblock">No id entry.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 2
    intro, refs = result.blocks
    assert intro.entry_ids == ()
    assert refs.type == "references"
    assert refs.entry_ids == ("bib.bib48", "bib.bib49", "")
    lines = [line for line in refs.markdown.splitlines() if line.startswith("- ")]
    assert len(lines) == len(refs.entry_ids)
    assert lines[refs.entry_ids.index("bib.bib48")].startswith("- [47] J. Li, R. Selvaraju")
    assert lines[refs.entry_ids.index("bib.bib49")].startswith(r"- [52] L. H. Li\*")

    # Existing 5-argument construction keeps working; Block stays frozen and JSON-serializable.
    plain = Block(id="p1", type="paragraph", part="body", level=None, markdown="Hi")
    assert plain.entry_ids == ()
    with pytest.raises(FrozenInstanceError):
        refs.entry_ids = ()  # type: ignore[misc]
    assert json.loads(json.dumps(asdict(refs)))["entry_ids"] == ["bib.bib48", "bib.bib49", ""]
