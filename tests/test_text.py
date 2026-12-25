import re

from support import read_fixture

from paper_parser import convert


def test_convert_renders_latexml_font_spans_as_emphasis() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section class="ltx_section">
        <h2 class="ltx_title ltx_title_section"><span class="ltx_tag ltx_tag_section">3 </span><span
          class="ltx_text ltx_font_italic">TinyAdapt</span></h2>
        <p class="ltx_p"><span class="ltx_text ltx_font_italic">TinyAdapt<span
          class="ltx_text ltx_font_upright"> is demanding; the </span>TinyAdapt<span
          class="ltx_text ltx_font_upright"> framework helps.</span></span></p>
        <p class="ltx_p"><span class="ltx_text ltx_font_bold ltx_font_italic">Claim I<span
          class="ltx_text ltx_font_medium">: heads split.</span></span></p>
        <figure class="ltx_table">
          <table class="ltx_tabular"><tbody>
            <tr><td><span class="ltx_text ltx_font_bold">Prior<span
              class="ltx_text ltx_font_medium"> [12]</span></span></td><td>Ours</td></tr>
            <tr><td>52.3</td><td><span class="ltx_text ltx_font_bold">57.9</span></td></tr>
          </tbody></table>
          <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table"><span
            class="ltx_text ltx_font_bold">Table 1</span>: </span>Results of <span
            class="ltx_text ltx_font_italic">Ours</span>.</figcaption>
        </figure>
      </section>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[1]</span>
            <span class="ltx_bibblock">A. Author. In <span class="ltx_text ltx_font_italic">Proc.
            ACL</span>, 2020.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown

    # Headings, caption labels and references stay plain.
    assert "## 3 TinyAdapt\n" in md
    assert "**Table 1:** Results of *Ours*." in md
    assert "- [1] A. Author. In Proc. ACL, 2020." in md
    # An upright or medium span inside switches italic or bold back off.
    assert "*TinyAdapt* is demanding; the *TinyAdapt* framework helps." in md
    assert "***Claim I**: heads split.*" in md
    assert "| **Prior** [12] | Ours |\n| --- | --- |\n| 52.3 | **57.9** |" in md


def test_convert_keeps_spaces_outside_emphasis() -> None:
    # LaTeXML often keeps the space or line break around a bold run inside its span; the second
    # paragraph is trimmed from arXiv 2412.18716v2 (#A2.p1.1).
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">We tune with<span class="ltx_text ltx_font_bold"> rank 8 </span>adapters.</p>
<p class="ltx_p" id="A2.p1.1"><span class="ltx_text ltx_font_bold" id="A2.p1.1.1">Introduction
<br class="ltx_break"></span><span class="ltx_text" id="A2.p1.1.2">Thank you for being here.</span
></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "We tune with **rank 8** adapters.\n\n**Introduction**\\\nThank you for being here."
    )


def test_convert_renders_typewriter_spans_as_code_unless_they_hold_math() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">We tune on <span class="ltx_text ltx_font_typewriter">notes-2k</span>
        with<span class="ltx_text ltx_font_bold"> rank 8 </span>adapters and <span
        class="ltx_text ltx_font_typewriter"><math alttext="x" display="inline">x</math></span>
        math.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "We tune on `notes-2k` with **rank 8** adapters and $x$ math."


def test_convert_nests_emphasis_where_a_medium_span_ends_the_bold_of_a_bold_italic_span() -> None:
    # A bold italic run label whose text switches back to medium weight; the structure follows
    # arXiv 2404.19245v2 (#S2.SS3.p2.1.1), the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p"><span class="ltx_text ltx_font_bold ltx_font_italic">Finding A<span
class="ltx_text ltx_font_medium">: smaller steps converge on every split.</span></span></p>
    </article></body></html>
    """
    # CommonMark reads this as <em><strong>Finding A</strong>: smaller ... split.</em>.
    assert convert(html).markdown == "***Finding A**: smaller steps converge on every split.*"


def test_convert_renders_bold_italic_text_as_triple_asterisks() -> None:
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">One <span class="ltx_text ltx_font_bold ltx_font_italic">both</span>, two
<strong><em>nested</em></strong>, three <em><strong>inverted</strong></em>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "One ***both***, two ***nested***, three ***inverted***."


def test_convert_nests_partial_emphasis_inside_emphasis() -> None:
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p"><strong>Bold <em>tail</em></strong> and <em><strong>head</strong> italic</em>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "**Bold *tail*** and ***head** italic*."


def test_convert_renders_text_superscripts_as_html_without_emphasis() -> None:
    # Trimmed from arXiv 2401.11627v2: the abstract ends on an italic dagger (#abstract1.1.1); an
    # author name in bold carries a superscript star (#p2.1.1.1).
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="abstract1.1">showing that our algorithms compute bounds up to 40%
tighter than the SoA.<sup class="ltx_sup" id="abstract1.1.1"><span class="ltx_text \
ltx_font_italic" id="abstract1.1.1.1">†</span></sup></p>
<p class="ltx_p" id="p2.1"><span class="ltx_text ltx_font_bold" id="p2.1.1.1.1.1.1.1">Ben \
Batten<sup class="ltx_sup" id="p2.1.1.1.1.1.1.1.1">∗</sup></span></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "showing that our algorithms compute bounds up to 40% tighter than the SoA.<sup>†</sup>\n\n"
        "**Ben Batten**<sup>∗</sup>"
    )


def test_convert_renders_superscripts_and_subscripts_after_words_and_in_table_cells() -> None:
    # The structures follow arXiv 2404.19245v2 (#S3.T2.6.1.6.1, #S3.T2.6.1.8.1, and an italic
    # word with an italic superscript in #S4.SS1.SSS0.Px2.p1.1.6); the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">We scale with <span class="ltx_text ltx_font_italic">Qv<sup class="ltx_sup"><span
class="ltx_text ltx_font_italic">2</span></sup></span> and <sup class="ltx_sup"><math
alttext="k+1" class="ltx_Math" display="inline"></math></sup> steps.</p>
<table class="ltx_tabular"><tbody>
<tr class="ltx_tr"><td class="ltx_td">Method</td><td class="ltx_td">Score</td></tr>
<tr class="ltx_tr"><td class="ltx_td"><span class="ltx_text" style="font-size:90%;">Prefix</span
><sub class="ltx_sub"><span class="ltx_text ltx_font_italic" style="font-size:90%;">(128)</span
></sub><span class="ltx_text" style="font-size:90%;"> </span><cite class="ltx_cite">[<a
class="ltx_ref">7</a>]</cite></td><td class="ltx_td">1.5</td></tr>
<tr class="ltx_tr"><td class="ltx_td"><span class="ltx_text" style="font-size:90%;">(XY)</span
><sup class="ltx_sup"><span class="ltx_text" style="font-size:90%;">2</span></sup></td><td
class="ltx_td">2.5</td></tr>
</tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "We scale with *Qv*<sup>2</sup> and <sup>$k+1$</sup> steps.\n\n"
        "| Method | Score |\n"
        "| --- | --- |\n"
        "| Prefix<sub>(128)</sub> [7] | 1.5 |\n"
        "| (XY)<sup>2</sup> | 2.5 |"
    )


def test_convert_escapes_emphasis_characters_in_text_superscripts_outside_math() -> None:
    # Unescaped, the two stars would pair up as emphasis across the text between them. LaTeXML
    # wraps script text in a font span (arXiv 2401.11627v2, #abstract1.1.1); the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Alpha<sup class="ltx_sup">*</sup> and Beta<sup class="ltx_sup"><span \
class="ltx_text ltx_font_italic">*</span></sup> share weights, as do Gamma<sub class="ltx_sub">\
_v</sub> and <sup class="ltx_sup"><math alttext="k_{1}" class="ltx_Math" display="inline">\
</math></sup> layers.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Alpha<sup>\\*</sup> and Beta<sup>\\*</sup> share weights, as do Gamma<sub>\\_v</sub> and "
        "<sup>$k_{1}$</sup> layers."
    )


def test_convert_superscript_inside_html_emphasis_stays_inside_the_markers() -> None:
    # Only LaTeXML font spans close their markers before a script; <em> wraps it whole.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">We scale with <em>Qv<sup class="ltx_sup">2</sup></em> steps.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "We scale with *Qv<sup>2</sup>* steps."


def test_convert_closes_inline_code_around_latexml_scripts() -> None:
    # Trimmed from arXiv 2406.07843v3 (CC BY 4.0: #S3.SS3.p2.1.2, #S4.T2.2.4.1.1, #S4.SS2.p5.1.3),
    # plus <code>, leading/only script, and spaces next to a script.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Models <span class="ltx_text ltx_font_typewriter" id="S3.SS3.p2.1.2">rf+sa-CNN<sup
class="ltx_sup" id="S3.SS3.p2.1.2.1">∗</sup></span> and <span class="ltx_text ltx_font_typewriter"
id="S4.SS2.p5.1.3">ff+sa-CNN<sup class="ltx_sup" id="S4.SS2.p5.1.3.1">∗</sup>(Incr.FC<sub
class="ltx_sub" id="S4.SS2.p5.1.3.2">1</sub>)</span>.</p>
<table class="ltx_tabular"><tbody>
  <tr><td>Model</td><td>Score</td></tr>
  <tr><td><span class="ltx_text ltx_font_typewriter" id="S4.T2.2.4.1.1">rf+sa-CNN<sup
    class="ltx_sup" id="S4.T2.2.4.1.1.1">∗</sup>(Simul.)</span></td><td>0.8</td></tr>
</tbody></table>
<p class="ltx_p">Code <code>FC<sub class="ltx_sub">1</sub></code>, leading
<code><sup class="ltx_sup">∗</sup>tail</code>, only <code><sup class="ltx_sup">∗</sup></code>,
empty script <code>foo<sup class="ltx_sup"> </sup>bar</code>,
and spaced <code>rf+sa-CNN<sup class="ltx_sup">∗</sup> (Simul.)</code>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Models `rf+sa-CNN`<sup>∗</sup> and `ff+sa-CNN`<sup>∗</sup>`(Incr.FC`<sub>1</sub>`)`.\n\n"
        "| Model | Score |\n"
        "| --- | --- |\n"
        "| `rf+sa-CNN`<sup>∗</sup>`(Simul.)` | 0.8 |\n\n"
        "Code `FC`<sub>1</sub>, leading <sup>∗</sup>`tail`, only <sup>∗</sup>, "
        "empty script `foobar`, and spaced `rf+sa-CNN`<sup>∗</sup> `(Simul.)`."
    )


def test_convert_keeps_literal_sup_text_and_existing_code_rules() -> None:
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Literal <code>&lt;sup&gt;x&lt;/sup&gt;</code> and <span
class="ltx_text ltx_font_typewriter">tag &lt;sup&gt;</span>, note <span
class="ltx_text ltx_font_typewriter">FC<sub class="ltx_sub">1</sub><span
class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">1</sup><span
class="ltx_note_type">footnote: </span>Layer one.</span></span></span></span>, break <span
class="ltx_text ltx_font_typewriter">foo/
<br class="ltx_break"/>bar<sup class="ltx_sup">1</sup></span>, math in code <span
class="ltx_text ltx_font_typewriter"><math alttext="x" class="ltx_Math" display="inline"></math><sup
class="ltx_sup">2</sup></span>, and math in script <span
class="ltx_text ltx_font_typewriter">Model<sup class="ltx_sup"><math alttext="k" class="ltx_Math"
display="inline"></math></sup></span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Literal `<sup>x</sup>` and `tag <sup>`, note `FC`<sub>1</sub>[^1], "
        "break `foo/bar`<sup>1</sup>, math in code $x$<sup>2</sup>, "
        "and math in script `Model`<sup>$k$</sup>.\n\n"
        "[^1]: Layer one."
    )


def test_convert_line_breaks_in_a_paragraph_become_hard_breaks() -> None:
    # Trimmed from arXiv 2308.12950v3 (#S1.F1.6, #A9.F15.4): LaTeXML puts a source newline before
    # each break; two breaks in a row stand for an empty line.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p ltx_figure_panel" id="S1.F1.6"><span class="ltx_text" id="S1.F1.6.1" \
style="font-size:80%;">The command uses these options:
<br class="ltx_break"/>* ‘.‘ specifies the current directory.
<br class="ltx_break"/>- ‘-type f‘ tells ‘find‘ to only search for files.
<br class="ltx_break"/>
<br class="ltx_break"/>1. Check the task manager.
<br class="ltx_break"/># and ‘kill 1234‘ ends it.</span></p>
    </article></body></html>
    """
    # A line that would open a list, heading or quote is escaped, so the paragraph goes on.
    assert convert(html).markdown == (
        "The command uses these options:\\\n"
        "\\* ‘.‘ specifies the current directory.\\\n"
        "\\- ‘-type f‘ tells ‘find‘ to only search for files.\\\n"
        "1\\. Check the task manager.\\\n"
        "\\# and ‘kill 1234‘ ends it."
    )


def test_convert_line_after_a_break_that_opens_html_is_escaped() -> None:
    # Lines of markup in a prompt, broken the way arXiv 2308.12950v3 (#A9.F15.4) breaks its
    # transcripts; the text is invented. The <sup> the converter writes is no HTML block and stays.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p"><span class="ltx_text">The page holds:
<br class="ltx_break"/>&lt;div class="note"&gt;
<br class="ltx_break"/>&lt;!-- hidden --&gt;
<br class="ltx_break"/>&lt;/div&gt;
<br class="ltx_break"/>&lt;?php echo 1; ?&gt;
<br class="ltx_break"/><sup class="ltx_sup">2</sup> marks the end.</span></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "The page holds:\\\n"
        '\\<div class="note">\\\n'
        "\\<!-- hidden -->\\\n"
        "\\</div>\\\n"
        "\\<?php echo 1; ?>\\\n"
        "<sup>2</sup> marks the end."
    )


def test_convert_line_breaks_at_the_edges_of_a_paragraph_are_dropped() -> None:
    # Trimmed from arXiv 2308.12950v3 (#A12.F19.18), with a break added at its start: the break
    # before a horizontal rule ends the paragraph. From 2305.18290v3 (#A3.SS2.p1.1): a break before
    # a bold run.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p ltx_figure_panel" id="A12.F19.18"><span class="ltx_text" id="A12.F19.18.1" \
style="font-size:90%;">
<br class="ltx_break"/>It’s important to note that the reverb level is a value between 0 and 100.
<br class="ltx_break"/><span class="ltx_rule" style="width:469.8pt;height:1.0pt;\
--ltx-bg-color:black;display:inline-block;">\xa0</span></span></p>
<p class="ltx_p" id="A3.SS2.p1.1">The order of summaries or responses are randomly chosen for \
every evaluation.
<br class="ltx_break" style="--ltx-break-space:5.7pt;"/>
<span class="ltx_text ltx_font_bold" id="A3.SS2.p1.1.2">Summarization GPT-4 win rate prompt \
(S).</span></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "It’s important to note that the reverb level is a value between 0 and 100.\n\n"
        "The order of summaries or responses are randomly chosen for every evaluation.\\\n"
        "**Summarization GPT-4 win rate prompt (S).**"
    )


def test_convert_line_break_inside_emphasis_keeps_the_emphasis_around_both_lines() -> None:
    # Trimmed from arXiv 2401.11627v2 (#p1.1.1): the title, set in bold, breaks over two lines.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="p1.1"><span class="ltx_text ltx_font_bold" id="p1.1.1">Tight Verification \
of Probabilistic Robustness
<br class="ltx_break"/>in Bayesian Neural Networks</span></p>
<p class="ltx_p"><em>Ends on a break
<br class="ltx_break"/></em>and goes on.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "**Tight Verification of Probabilistic Robustness\\\nin Bayesian Neural Networks**\n\n"
        "*Ends on a break*\\\nand goes on."
    )


def test_convert_line_break_inside_typewriter_text_joins_with_nothing() -> None:
    # Trimmed from arXiv 2401.11627v2 (#footnotex2.2): a long URL broken over two lines.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">The code is available at <span class="ltx_text ltx_font_typewriter" \
id="footnotex2.2">https://github.com/benbatten/
<br class="ltx_break"/>TightVerificationOfProbabilisticRobustnessInBNNs</span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "The code is available at "
        "`https://github.com/benbatten/TightVerificationOfProbabilisticRobustnessInBNNs`."
    )


def test_convert_line_break_inside_typewriter_text_keeps_the_space_before_it() -> None:
    # A break between two words of a command, with spaces around it; the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Run <span class="ltx_text ltx_font_typewriter">pip install <br \
class="ltx_break"/> numpy</span> first.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "Run `pip install numpy` first."


def test_convert_line_breaks_in_headings_and_table_cells_stay_spaces() -> None:
    # Trimmed from arXiv 2305.18290v3: the title (h1) and a table cell (#A3.T3.2.2.1) break lines.
    html = """
    <html><body><article class="ltx_document">
<h1 class="ltx_title ltx_title_document">Direct Preference Optimization:
<br class="ltx_break"/>Your Language Model is Secretly a Reward Model</h1>
<table class="ltx_tabular"><tbody>
<tr><td class="ltx_td">Post</td></tr>
<tr><td class="ltx_td ltx_align_left ltx_align_top ltx_border_t" id="A3.T3.2.2.1">
<span class="ltx_inline-block ltx_align_top" id="A3.T3.2.2.1.1" style="width:184.9pt;">
<span class="ltx_p" id="A3.T3.2.2.1.1.1">SUBREDDIT: r/relationships
<br class="ltx_break"/>TITLE: The girl [26 F] I [22 M] have been seeing for a month</span>
</span></td></tr>
</tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "# Direct Preference Optimization: Your Language Model is Secretly a Reward Model\n\n"
        "| Post |\n"
        "| --- |\n"
        "| SUBREDDIT: r/relationships TITLE: The girl [26 F] I [22 M] have been seeing for a "
        "month |"
    )


def test_convert_line_breaks_in_captions_become_spaces_and_list_items_keep_hard_breaks() -> None:
    # A caption with a manual line break (arXiv 2205.07459v1, #alg1.5) collapses to a single line
    # like headings and table cells; list items and paragraphs still emit Markdown hard breaks.
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_figure"><img src="https://example.org/a.png" alt="A">
<figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure"><span class="ltx_text \
ltx_font_bold">Figure 2</span>: </span> <span class="ltx_text" style="font-size:80%;">Sorting \
by halves.<br class="ltx_break"/><span class="ltx_text">Bins</span> are filled left first.</span>\
</figcaption></figure>
<ul class="ltx_itemize">
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span>
<div class="ltx_para"><p class="ltx_p">First line,<br class="ltx_break"/>second line.</p></div>
</li>
</ul>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "![A](https://example.org/a.png)\n\n"
        "**Figure 2:** Sorting by halves. Bins are filled left first.\n\n"
        "- First line,\\\n  second line."
    )


def test_convert_folds_figcaption_line_breaks_and_em_spaces_without_affecting_body() -> None:
    # Dual-column papers often insert manual line breaks and em-space padding inside \caption
    # (arXiv 2205.07459v1 / 2103.00020); collapse them inside <figcaption> (figures, tables,
    # algorithms) while leaving body <p> breaks as hard line breaks.
    html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_float ltx_float_algorithm">
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_float">Algorithm 1 </span
          ><span>Greedy / Lookahead Decoding in Pytorch-like<br class="ltx_break"><span
          >\u2003\u2003\u2003</span> Parallel Pseudocode</span></figcaption>
        <div class="ltx_listing"><div class="ltx_listingline">1: return x</div></div>
      </figure>
      <figure class="ltx_table">
        <figcaption class="ltx_caption">Table 1:<br class="ltx_break"><span>\u2003</span>Summary \
results</figcaption>
        <table class="ltx_tabular"><tbody><tr><td>A</td></tr></tbody></table>
      </figure>
      <p class="ltx_p">Body line one.<br class="ltx_break">Body line two.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "**Algorithm 1** Greedy / Lookahead Decoding in Pytorch-like Parallel Pseudocode\n\n"
        "```algorithm\n1: return x\n```\n\n"
        "**Table 1:** Summary results\n\n"
        "| A |\n| --- |\n\n"
        "Body line one.\\\nBody line two."
    )


def test_convert_nested_list_follows_its_item_indented_to_the_item_content() -> None:
    # Trimmed from arXiv 2308.12950v3 (#S2.I1): the third step holds a list of sub-steps.
    html = """
    <html><body><article class="ltx_document">
<ol class="ltx_enumerate" id="S2.I1">
<li class="ltx_item" id="S2.I1.i2" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">2.</span>
<div class="ltx_para ltx_noindent" id="S2.I1.i2.p1">
<p class="ltx_p" id="S2.I1.i2.p1.1">De-duplicate the set of questions by removing exact \
duplicates.</p>
</div></li>
<li class="ltx_item" id="S2.I1.i3" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">3.</span>
<div class="ltx_para ltx_noindent" id="S2.I1.i3.p1">
<p class="ltx_p" id="S2.I1.i3.p1.1">For each of these questions:</p>
<ol class="ltx_enumerate" id="S2.I1.i3.I1">
<li class="ltx_item" id="S2.I1.i3.I1.i1" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">(a)</span>
<div class="ltx_para ltx_noindent" id="S2.I1.i3.I1.i1.p1">
<p class="ltx_p" id="S2.I1.i3.I1.i1.p1.1">Generate unit tests by prompting <span class="ltx_text \
ltx_font_smallcaps" id="S2.I1.i3.I1.i1.p1.1.1">Code Llama</span> 7B</p>
</div></li>
<li class="ltx_item" id="S2.I1.i3.I1.i3" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">(c)</span>
<div class="ltx_para" id="S2.I1.i3.I1.i3.p1">
<p class="ltx_p" id="S2.I1.i3.I1.i3.p1.1">Run the unit tests on the ten solutions.</p>
</div></li>
</ol>
</div></li>
</ol>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "1. De-duplicate the set of questions by removing exact duplicates.\n"
        "2. For each of these questions:\n\n"
        "   - (a) Generate unit tests by prompting Code Llama 7B\n"
        "   - (c) Run the unit tests on the ten solutions."
    )


def test_convert_list_items_set_in_columns_stay_items_of_their_list() -> None:
    # The structure of arXiv 2402.19173v1 (#S4.I1.i1.I1), with invented text: a nested list set
    # in columns puts its items in ltx_minipage blocks inside the <ul>, and leaves each item open
    # until the column ends, so the items of a column close together after its last one.
    html = """
    <html><body><article class="ltx_document">
<ul class="ltx_itemize" id="S4.I1">
<li class="ltx_item" id="S4.I1.i1" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">•</span>
<div class="ltx_para ltx_noindent" id="S4.I1.i1.p1">
<p class="ltx_p" id="S4.I1.i1.p1.1">We keep these fruits:</p>
<ul class="ltx_itemize" id="S4.I1.i1.I1">
<div class="ltx_block ltx_minipage ltx_align_top" id="S4.I1.i1.I1.1" style="width:122.1pt;">
<li class="ltx_item" id="S4.I1.i1.I1.i1" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item"><span class="ltx_text ltx_font_bold">–</span></span>
<div class="ltx_para ltx_noindent" id="S4.I1.i1.I1.i1.p1">
<p class="ltx_p" id="S4.I1.i1.I1.i1.p1.1">Apple</p>
</div>
<li class="ltx_item" id="S4.I1.i1.I1.i2" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item"><span class="ltx_text ltx_font_bold">–</span></span>
<div class="ltx_para" id="S4.I1.i1.I1.i2.p1">
<p class="ltx_p" id="S4.I1.i1.I1.i2.p1.1">Banana</p>
</div></li></li>
</div>
<div class="ltx_block ltx_minipage ltx_align_top" id="S4.I1.i1.I1.2" style="width:122.1pt;">
<li class="ltx_item" id="S4.I1.i1.I1.i3" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item"><span class="ltx_text ltx_font_bold">–</span></span>
<div class="ltx_para" id="S4.I1.i1.I1.i3.p1">
<p class="ltx_p" id="S4.I1.i1.I1.i3.p1.1">Cherry</p>
</div></li>
</div>
</ul>
</div></li>
<li class="ltx_item" id="S4.I1.i2" style="list-style-type:none;"><span class="ltx_tag \
ltx_tag_item">•</span>
<div class="ltx_para" id="S4.I1.i2.p1">
<p class="ltx_p" id="S4.I1.i2.p1.1">We drop the rest.</p>
</div></li>
</ul>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "- We keep these fruits:\n\n  - Apple\n  - Banana\n  - Cherry\n- We drop the rest."
    )


def test_convert_lettered_and_roman_ordered_items_become_bullets_keeping_the_label() -> None:
    # LaTeXML prints each enumerate item's label in ltx_tag_item (arXiv 2308.12950v3,
    # #S2.I1.i3.I1.i1: "(a)"); Markdown cannot number with letters or roman numerals. The text is
    # invented.
    html = """
    <html><body><article class="ltx_document">
<ol class="ltx_enumerate">
<li class="ltx_item" style="list-style-type:none;"><span class="ltx_tag ltx_tag_item">(a)</span>
<div class="ltx_para"><p class="ltx_p">Sort the bins.</p></div></li>
<li class="ltx_item" style="list-style-type:none;"><span class="ltx_tag ltx_tag_item">(b)</span>
<div class="ltx_para"><p class="ltx_p">Fill the bins.</p></div></li>
</ol>
<p class="ltx_p">Then:</p>
<ol class="ltx_enumerate">
<li class="ltx_item" style="list-style-type:none;"><span class="ltx_tag ltx_tag_item">i.</span>
<div class="ltx_para"><p class="ltx_p">Count the piles.</p></div></li>
<li class="ltx_item" style="list-style-type:none;"><span class="ltx_tag ltx_tag_item">ii.</span>
<div class="ltx_para"><p class="ltx_p">Label the piles.</p></div></li>
</ol>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "- (a) Sort the bins.\n"
        "- (b) Fill the bins.\n\n"
        "Then:\n\n"
        "- i. Count the piles.\n"
        "- ii. Label the piles."
    )


def test_convert_ordered_items_with_arabic_labels_stay_numbered_without_the_label() -> None:
    # The forms LaTeXML prints for arabic enumerate labels: "1." by default, the others from
    # custom labels; the text is invented.
    html = """
    <html><body><article class="ltx_document">
<ol class="ltx_enumerate">
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">1</span><p class="ltx_p">One.</p></li>
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">2.</span><p class="ltx_p">Two.</p></li>
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">3)</span><p class="ltx_p">Three.</p></li>
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">(4)</span><p class="ltx_p">Four.</p></li>
</ol>
    </article></body></html>
    """
    assert convert(html).markdown == "1. One.\n2. Two.\n3. Three.\n4. Four."


def test_convert_list_item_keeps_display_equations_and_later_paragraphs_as_blocks() -> None:
    # An item whose paragraphs hold numbered display equations; the structure follows arXiv
    # 2404.19245v2 (#A1.I4.i1), the text and formulas are invented.
    def equation(eq_id: str, latex: str, number: str) -> str:
        return (
            f'<table class="ltx_equation ltx_eqn_table" id="{eq_id}"><tbody><tr '
            'class="ltx_equation ltx_eqn_row ltx_align_baseline"><td class="ltx_eqn_cell '
            'ltx_eqn_center_padleft"></td>'
            f'<td class="ltx_eqn_cell ltx_align_center"><math alttext="{latex}" class="ltx_Math" '
            'display="block"></math></td><td class="ltx_eqn_cell ltx_eqn_center_padright"></td>'
            '<td class="ltx_eqn_cell ltx_eqn_eqno ltx_align_middle ltx_align_right" rowspan="1">'
            f'<span class="ltx_tag ltx_tag_equation ltx_align_right">({number})</span></td></tr>'
            "</tbody></table>"
        )

    html = f"""
    <html><body><article class="ltx_document">
<ul class="ltx_itemize" id="A1.I4">
<li class="ltx_item" id="A1.I4.i1"><span class="ltx_tag ltx_tag_item">•</span>
<div class="ltx_para" id="A1.I4.i1.p1"><p class="ltx_p" id="A1.I4.i1.p1.1"><span class="ltx_text \
ltx_font_bold">Gate.</span> Each token gets a score:</p></div>
<div class="ltx_para" id="A1.I4.i1.p2">{equation("A1.E5", "g=Wx", "5")}</div>
<div class="ltx_para" id="A1.I4.i1.p3"><p class="ltx_p" id="A1.I4.i1.p3.1">The output sums the \
paths:</p>{equation("A1.E6", "y=\\sum_{i}g_{i}", "6")}<p class="ltx_p" id="A1.I4.i1.p3.2">\
where each path is scaled.</p></div>
</li>
<li class="ltx_item" id="A1.I4.i2"><span class="ltx_tag ltx_tag_item">•</span>
<div class="ltx_para" id="A1.I4.i2.p1"><p class="ltx_p">Second item.</p></div>
</li>
</ul>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "- **Gate.** Each token gets a score:\n\n"
        "  $$\n  g=Wx \\tag{5}\n  $$\n\n"
        "  The output sums the paths:\n\n"
        "  $$\n  y=\\sum_{i}g_{i} \\tag{6}\n  $$\n\n"
        "  where each path is scaled.\n"
        "- Second item."
    )


def test_convert_strips_noise_and_formats_captions_lists_blockquotes_and_pre() -> None:
    html = """
    <html>
      <head><style>.hidden { display: none; }</style></head>
      <body>
        <nav class="ltx_page_navbar">Top Navigation</nav>
        <script>alert("xss")</script>
        <noscript>Enable JS</noscript>
        <article class="ltx_document">
          <button>Toggle Theme</button>
          <svg><text>SVG Noise</text></svg>
          <h2>1 Introduction</h2>
          <p>First <strong>bold</strong> and <em>italic</em> with <code>inline_fn()</code>.</p>
          <blockquote><p>Quoted key insight.</p></blockquote>
          <ul><li>First bullet</li><li>Second bullet</li></ul>
          <ol><li>Step one</li><li>Step two</li></ol>
          <pre>raw pre block</pre>
          <figure>
            <figcaption><span class="ltx_tag">Figure 1:</span> System Architecture</figcaption>
          </figure>
          <section class="ltx_bibliography">
            <h2>References</h2>
            <ul><li>Vaswani et al. 2017</li></ul>
          </section>
        </article>
        <footer class="ltx_page_footer">Generated by LaTeXML</footer>
      </body>
    </html>
    """
    md = convert(html).markdown

    for stripped in (
        "Top Navigation",
        "alert(",
        "Enable JS",
        "Toggle Theme",
        "SVG Noise",
        "Vaswani et al. 2017",
        "Generated by LaTeXML",
        ".hidden",
    ):
        assert stripped not in md

    assert "**bold**" in md
    assert "*italic*" in md
    assert "`inline_fn()`" in md
    assert "> Quoted key insight." in md
    assert "- First bullet" in md
    assert "1. Step one" in md
    assert "2. Step two" in md
    assert "```\nraw pre block\n```" in md
    assert "**Figure 1:** System Architecture" in md


def test_convert_deduplicates_list_markers() -> None:
    html = """
    <html><body><article class="ltx_document">
      <h2>1 Introduction</h2>
      <ul class="ltx_itemize">
        <li class="ltx_item" style="list-style-type:none;">
          <span class="ltx_tag ltx_tag_item">•</span>
          <div class="ltx_para"><p class="ltx_p">First bullet item.</p></div>
        </li>
        <li class="ltx_item" style="list-style-type:none;">
          <span class="ltx_tag ltx_tag_item">Note:</span>
          <div class="ltx_para"><p class="ltx_p">Keep custom label.</p></div>
        </li>
      </ul>
      <ol class="ltx_enumerate">
        <li class="ltx_item" style="list-style-type:none;">
          <span class="ltx_tag ltx_tag_item">1.</span>
          <div class="ltx_para"><p class="ltx_p">First numbered item.</p></div>
        </li>
      </ol>
    </article></body></html>
    """
    md = convert(html).markdown

    assert "- First bullet item." in md
    assert "- •" not in md
    assert "- Note: Keep custom label." in md
    assert "1. First numbered item." in md
    assert "1. 1." not in md


def test_convert_drops_empty_blocks_and_labels_block_level_notes() -> None:
    html = """
    <html><body><article class="ltx_document">
      <h2>   </h2>
      <h3>Kept <em>Heading</em></h3>
      <blockquote>   </blockquote>
      <blockquote><p>First quoted line.</p><p>Second quoted line.</p></blockquote>
      <pre>   </pre>
      <div class="ltx_note ltx_role_footnote">
        <sup class="ltx_note_mark">2</sup>
        <span class="ltx_note_outer"><span class="ltx_note_content">
          <sup class="ltx_note_mark">2</sup>
          <span class="ltx_note_type">footnote: </span>Block-level note text.
        </span></span>
      </div>
      <p>Tail paragraph.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "### Kept *Heading*\n\n"
        "> First quoted line.\n>\n> Second quoted line.\n\n"
        "2 Block-level note text.\n\n"
        "Tail paragraph."
    )


def test_convert_strips_latexml_front_matter_authors_and_dates_preserving_body_notes() -> None:
    html = read_fixture("arxiv_latexml_front_matter.html")
    md = convert(html).markdown

    for stripped in (
        "arXiv Header Noise",
        "Ada Example",
        "Affiliation: Example Institute",
        "Correspondence to:",
        "March 2021",
        "cs.CV",
    ):
        assert stripped not in md

    assert "# Learning Transferable Visual Models" in md
    assert "important body footnote preserved" in md


def test_convert_strips_icml_affiliationnotice_and_cleans_body_footnotes() -> None:
    html = read_fixture("arxiv_icml_affiliationnotice.html")
    md = convert(html).markdown

    for stripped in (
        "†",
        "affiliationnotice:",
        "Equal contribution",
        "Work done during internship.",
        "footnote:",
    ):
        assert stripped not in md

    assert "1\n1" not in md
    assert "We evaluate zero-shot transfer[^1] across 30 datasets.\n\n[^1]: See Appendix A." in md


def test_convert_drops_latexml_address_notes() -> None:
    # Trimmed from arXiv 2402.18614v1 (#id1): the authors' addresses follow the abstract as a note.
    html = """
    <html><body><article class="ltx_document ltx_authors_1line">
<div class="ltx_abstract" id="abstract1"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>
<p class="ltx_p" id="abstract1.1">The recently discovered Neural collapse (NC) phenomenon.</p>
</div><span id="id1" class="ltx_note ltx_role_address"><sup class="ltx_note_mark">†</sup><span
class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">†</sup><span
class="ltx_note_type">address: </span><sup id="id1.1" class="ltx_sup"><span id="id1.1.1"
class="ltx_text ltx_font_italic">1</span></sup> Samsung Research UK, <sup id="id1.2"
class="ltx_sup"><span id="id1.2.1" class="ltx_text ltx_font_italic">2</span></sup> Samsung
Research Korea</span></span></span>
<section class="ltx_section" id="S1"><h2 class="ltx_title ltx_title_section"><span
class="ltx_tag ltx_tag_section">1 </span>Introduction</h2></section>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "## Abstract\n\n"
        "The recently discovered Neural collapse (NC) phenomenon.\n\n"
        "## 1 Introduction"
    )


def test_convert_renders_inline_breaks_objects_pictures_and_drops_noise() -> None:
    html = """
    <html><body><article class="ltx_document">
      <h2>2 Inline Elements</h2>
      <p class="ltx_p">First line<br>second line with <code> </code>empty code,
      a hidden <button>Copy</button> button, a stray <span class="ltx_note_type">footnote</span>
      label, an <span class="ltx_role_thanks">ack</span> note,
      an embedded <object type="image/png" data="figs/plot.png" aria-label="Loss curve"></object>
      plot, a skipped <object type="application/pdf" data="figs/plot.pdf"></object> object
      and an inline <svg class="ltx_picture"><g><path d="M 0 0"/></g></svg> picture
      plus decorative <svg><text>noise</text></svg> art.</p>
    </article></body></html>
    """
    prose = (
        "First line\\\nsecond line with empty code, a hidden button, a stray label, an note, "
        "an embedded ![Loss curve](https://arxiv.org/html/figs/plot.png) plot, "
        "a skipped object and an inline {picture} picture plus decorative art."
    )
    base_url = "https://arxiv.org/html/2401.00001"

    md = convert(html, base_url=base_url).markdown
    placeholder = "*[Inline SVG figure not rendered]*"
    assert md == "## 2 Inline Elements\n\n" + prose.format(picture=placeholder)

    with_figures = convert(html, base_url=base_url, render_svg=True)
    assert len(with_figures.figures) == 1
    figure_name = next(iter(with_figures.figures))
    assert re.fullmatch(r"svg_[0-9a-f]{16}\.png", figure_name)
    assert with_figures.figures[figure_name].startswith(b"\x89PNG")
    figure_md = f"![Figure]({figure_name})"
    assert with_figures.markdown == "## 2 Inline Elements\n\n" + prose.format(picture=figure_md)


def test_convert_handles_empty_comment_only_xml_decl_and_fragment_html() -> None:
    for empty_input in ("", "   \n\t ", "\x00", "<!-- only comment -->", "<!-- a --> <!-- b -->"):
        empty = convert(empty_input)
        assert empty.markdown == ""
        assert empty.blocks == ()

    xml_decl = '<?xml version="1.0" encoding="ISO-8859-1"?><html><body><p>Café</p></body></html>'
    assert convert(xml_decl).markdown == "Café"
    assert convert("\x00<p>a\x00b</p>\x00<p>there</p>").markdown == "ab\n\nthere"
    assert convert("<p><math><script>alert(1)</script></math>ok</p>").markdown == "ok"
    assert convert("<p>Fragment <em>text</em>.</p>").markdown == "Fragment *text*."
    assert convert("Just plain text.").markdown == "Just plain text."


def test_convert_preserves_tail_text_after_stripped_elements_and_trims_note_space() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Before<script>bad()</script> after <button>Copy</button> tail
      <span class="ltx_role_thanks">thanks</span> end.</p>
      <p class="ltx_p">Lead <span class="ltx_note ltx_role_footnote"><sup
        class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><sup class="ltx_note_mark">1</sup><span
        class="ltx_tag ltx_tag_note">1</span> First note.</span></span></span> and
      <em>emph</em> <span class="ltx_note ltx_role_footnotemark"><sup
        class="ltx_note_mark">2</sup></span><span class="ltx_note ltx_role_footnotetext"><sup
        class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><sup class="ltx_note_mark">2</sup><span
        class="ltx_note_type">footnotetext: </span>Second note.</span></span></span> tail.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Before after tail end.\n\n"
        "Lead[^1] and *emph*[^2] tail.\n\n"
        "[^1]: First note.\n"
        "[^2]: Second note."
    )


def test_convert_repairs_broken_http_anchor_urls_and_keeps_descriptive_and_unsafe_links_plain() -> (
    None
):
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Paper at <a class="ltx_ref ltx_url ltx_font_typewriter"
        href="https://arxiv.org/abs/2303.09540">https://arxiv. org/abs/2303.09540</a>,
        demo at <a class="ltx_ref ltx_url"
        href="https://vicuna.lmsys.org/">https://vicuna. lmsys. org</a>,
        slash break <a class="ltx_ref ltx_url"
        href="https://github.com/org/repo">https://github.com/org/<br class="ltx_break"/>repo</a>,
        scheme-less <a class="ltx_ref ltx_url"
        href="https://vicuna.lmsys.org">vicuna. lmsys. org</a>,
        code link <a href="https://example.org/tool"><code>https://example. org/tool</code></a>,
        descriptive <a class="ltx_ref ltx_href" href="https://github.com/org/repo">GitHub</a>,
        mismatched <a href="https://other.org/path">https://example.org/path</a>,
        and unsafe <a href="javascript:alert(1)">javascript:alert(1)</a>,
        <a href="data:text/plain,hi">data:text/plain,hi</a>,
        <a href="#sec1">Section 1</a>,
        <a href="/relative/path">/relative/path</a>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Paper at https://arxiv.org/abs/2303.09540, "
        "demo at https://vicuna.lmsys.org/, "
        "slash break https://github.com/org/repo, "
        "scheme-less https://vicuna.lmsys.org, "
        "code link `https://example.org/tool`, "
        "descriptive GitHub, "
        "mismatched https://example.org/path, "
        "and unsafe javascript:alert(1), "
        "data:text/plain,hi, "
        "Section 1, "
        "/relative/path."
    )


def test_convert_escapes_gfm_strikethrough_tildes_with_low_noise_and_exclusions() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Single ~5 layers stays clean.</p>
      <p class="ltx_p">Another single ~10 paragraph stays clean too.</p>
      <p class="ltx_p">Range from ~5 to ~10 layers avoids strikethrough.</p>
      <p class="ltx_p">Double ~~approx~~ and bare ~~5 stay literal.</p>
      <p class="ltx_p">Across break ~5<br class="ltx_break"/>to ~10 layers.</p>
      <p class="ltx_p">Exclude math <math alttext="a~b~c" display="inline"></math>,
        code <code>~a ~b</code>, and URL https://host/~alice plus https://host/~bob
        with ~5 layers.</p>
      <p class="ltx_p">Keep URL https://host/~user intact from ~5 to ~10 layers.</p>
      <math alttext="\\mathbb{P}(C=c~|~U=u)" display="block"></math>
      <h2>From ~5 to ~10</h2>
      <pre>from ~5 to ~10 layers</pre>
      <table class="ltx_tabular"><tbody>
        <tr><td>Single</td><td>Pair</td></tr>
        <tr><td>~5</td><td>~5 to ~10</td></tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Single ~5 layers stays clean.\n\n"
        "Another single ~10 paragraph stays clean too.\n\n"
        "Range from \\~5 to \\~10 layers avoids strikethrough.\n\n"
        "Double \\~\\~approx\\~\\~ and bare \\~\\~5 stay literal.\n\n"
        "Across break \\~5\\\nto \\~10 layers.\n\n"
        "Exclude math $a~b~c$, code `~a ~b`, and URL https://host/~alice plus "
        "https://host/~bob with ~5 layers.\n\n"
        "Keep URL https://host/~user intact from \\~5 to \\~10 layers.\n\n"
        "$$\n\\mathbb{P}(C=c~|~U=u)\n$$\n\n"
        "## From \\~5 to \\~10\n\n"
        "```\nfrom ~5 to ~10 layers\n```\n\n"
        "| Single | Pair |\n"
        "| --- | --- |\n"
        "| ~5 | \\~5 to \\~10 |"
    )


def test_convert_renders_inline_lstlisting_spans_as_single_code_spans() -> None:
    # Trimmed from arXiv 2409.00921v1 (#S2.I7.i2, #S2.I9.i2, CC BY 4.0): LaTeXML emits inline
    # `\lstinline` as `<span class="... ltx_lstlisting">` with syntax-highlighted child token
    # spans (including bold keywords and typewriter tokens). Keep each span one clean code span
    # without shattered touching backticks or bolded keywords.
    html = """
    <html><body><article class="ltx_document">
      <ul class="ltx_itemize">
        <li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span>
          <p class="ltx_p"><span class="ltx_text ltx_lst_keyword ltx_lst_language_caml
            ltx_lstlisting ltx_font_typewriter ltx_font_bold">type</span>
            <span class="ltx_text ltx_lst_identifier ltx_lst_language_caml ltx_lstlisting
            ltx_font_typewriter">Action</span>
            <span class="ltx_text ltx_lst_language_caml ltx_lstlisting"><span
              class="ltx_text ltx_lst_space ltx_font_typewriter"> </span><span
              class="ltx_text ltx_font_typewriter">=</span></span>
            <span class="ltx_text ltx_lst_language_caml ltx_lstlisting"><span
              class="ltx_text ltx_lst_identifier ltx_font_typewriter">SelectEmoji</span><span
              class="ltx_text ltx_font_typewriter">(<span
                class="ltx_text ltx_lst_identifier">Emoji</span>)</span></span></p>
        </li>
        <li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span>
          <p class="ltx_p"><span class="ltx_text ltx_lst_language_caml ltx_lstlisting"><span
              class="ltx_text ltx_lst_identifier ltx_font_typewriter">extractAliases</span><span
              class="ltx_text ltx_font_typewriter">:</span></span>
            <span class="ltx_text ltx_lst_language_caml ltx_lstlisting"><span
              class="ltx_text ltx_lst_identifier ltx_font_typewriter">Type</span><span
              class="ltx_text ltx_lst_space ltx_font_typewriter"> </span><span
              class="ltx_text ltx_font_typewriter">-&gt;<span
                class="ltx_text ltx_lst_space"> </span>[<span
                class="ltx_text ltx_lst_identifier">Type</span>]</span></span></p>
        </li>
      </ul>
      <p class="ltx_p">Nested <code><code>inner</code></code> stays one span.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "- `type` `Action` `=` `SelectEmoji(Emoji)`\n"
        "- `extractAliases:` `Type -> [Type]`\n\n"
        "Nested `inner` stays one span."
    )


def test_convert_renders_description_lists_as_list_blocks() -> None:
    # Trimmed from arXiv 1701.06639v1 (CC0 1.0, #S2.I1): LaTeXML renders \begin{description} as
    # <dl class="ltx_description"> with <dt> terms and <dd> definitions (including equations).
    html = """
    <html><body><article class="ltx_document">
      <dl id="S2.I1" class="ltx_description">
        <dt id="S2.I1.ix1" class="ltx_item"><span class="ltx_tag ltx_tag_item"><span
          class="ltx_text ltx_font_bold">(A)</span></span></dt>
        <dd class="ltx_item">
          <div class="ltx_para">
            <p class="ltx_p">For all <math alttext="k" display="inline">k</math> we have</p>
            <table class="ltx_equation ltx_eqn_table"><tbody>
              <tr class="ltx_equation ltx_eqn_row">
                <td class="ltx_eqn_cell"><math alttext="x=y." display="inline">x=y.</math></td>
              </tr>
            </tbody></table>
          </div>
        </dd>
        <dt id="S2.I1.ix2" class="ltx_item"><span class="ltx_tag ltx_tag_item"><span
          class="ltx_text ltx_font_bold">(B)</span></span></dt>
        <dd class="ltx_item">
          <div class="ltx_para"><p class="ltx_p">Single paragraph definition.</p></div>
        </dd>
      </dl>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 1
    assert result.blocks[0].id == "S2.I1"
    assert result.blocks[0].type == "list"
    assert result.markdown == (
        "- **(A)** For all $k$ we have\n"
        "\n"
        "  $$\n"
        "  x=y.\n"
        "  $$\n"
        "- **(B)** Single paragraph definition."
    )


def test_convert_strips_invisible_ltx_phantom_placeholders() -> None:
    # Trimmed from arXiv 2512.17369v3 (CC BY 4.0, #p1.1): \phantom{...} emits ltx_phantom with
    # visibility:hidden; drop it while keeping trailing text intact.
    html = """
    <html><body><article class="ltx_document">
      <p id="p1.1" class="ltx_p"><span id="p1.1.1" class="ltx_text ltx_phantom"><span
        style="visibility:hidden">hep-ph/***</span></span>FTUAM-21-xx</p>
    </article></body></html>
    """
    assert convert(html).markdown == "FTUAM-21-xx"


def test_convert_preserves_tildes_in_image_urls_and_escaped_math_dollars() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <img src="https://host/~alice/fig~1.png" alt="Plot" />
        and <img src="https://host/~bob/fig(a~b).png" alt="Other" />
        with ~5 layers.</p>
      <p class="ltx_p">Keep <img src="https://host/~alice/fig~1.png" alt="Plot" />
        intact from ~5 to ~10 layers.</p>
      <p class="ltx_p">Cost <math alttext="\\$5~\\text{to}~\\$10" display="inline"></math>
        with ~5 layers.</p>
      <p class="ltx_p">Literal unclosed `tick from ~5 to ~10 layers.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "See ![Plot](https://host/~alice/fig~1.png) "
        "and ![Other](https://host/~bob/fig%28a~b%29.png) with ~5 layers.\n\n"
        "Keep ![Plot](https://host/~alice/fig~1.png) intact from \\~5 to \\~10 layers.\n\n"
        "Cost $\\$5~\\text{to}~\\$10$ with ~5 layers.\n\n"
        "Literal unclosed `tick from \\~5 to \\~10 layers."
    )


def test_convert_renders_description_list_edge_cases() -> None:
    html = """
    <html><body><article class="ltx_document">
      <dl id="S2.I2" class="ltx_description">
        <dd class="ltx_item"><p class="ltx_p">Leading definition without a term.</p></dd>
        <div>
          <dt class="ltx_item"><b>(A)</b></dt>
          <dt class="ltx_item"><b>(A')</b></dt>
          <dd class="ltx_item"><pre>x = 1</pre></dd>
        </div>
        <dt class="ltx_item"><b>(B)</b></dt>
        <dd class="ltx_item"><p class="ltx_p">   </p></dd>
        <dt class="ltx_item">   </dt>
        <dd class="ltx_item">   </dd>
      </dl>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 1
    assert result.blocks[0].id == "S2.I2"
    assert result.blocks[0].type == "list"
    assert result.markdown == (
        "- Leading definition without a term.\n"
        "- **(A)** **(A')**\n"
        "\n"
        "  ```\n"
        "  x = 1\n"
        "  ```\n"
        "- **(B)**"
    )


def test_convert_moves_non_flanking_edge_punctuation_outside_emphasis_markers() -> None:
    # Real LaTeXML patterns that violate CommonMark §6.2 flanking rules: arXiv 2204.02030
    # (*latent-*GLAT in prose, footnotes, tables, and nested bold captions), 1701.06639v1
    # (*[*MS07*]*), 2405.11943v2 (*[*Via13*, Theorem 3.2]* and 16*.*), 2412.18716v2
    # (<em>...option</em><span class="ltx_font_italic">.</span>), and 2503.11470v1
    # (***Definition 3 ($k$-skeleton).***The).
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">We propose <span class="ltx_text ltx_font_italic">latent-</span>GLAT<span
        class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
        class="ltx_note_outer"><span class="ltx_note_content"><span
        class="ltx_tag ltx_tag_note">1</span>Code for <span
        class="ltx_text ltx_font_italic">latent-</span>GLAT is public.</span></span></span>
        and symmetric foo<em>-bar</em>, foo<strong>-bar</strong>, foo<em>- bar</em>,
        <em>foo -</em>bar, and <strong>end-</strong>word.</p>
      <figure class="ltx_figure">
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 1: </span><span
          class="ltx_text ltx_font_bold">Model architecture of <span
          class="ltx_text ltx_font_italic">latent-</span>GLAT.</span></figcaption>
      </figure>
      <table class="ltx_tabular"><tbody>
        <tr><th>Model</th><th>BLEU</th></tr>
        <tr><td><span class="ltx_text ltx_font_italic">latent-</span>GLAT</td><td>27.5</td></tr>
      </tbody></table>
      <p class="ltx_p">See <cite><span class="ltx_text ltx_font_italic">[</span><a
        href="#b">MS07</a><span class="ltx_text ltx_font_italic">]</span></cite> and <span
        class="ltx_text ltx_font_italic">[</span><a href="#v">Via13</a><span
        class="ltx_text ltx_font_italic">, Theorem 3.2]</span> and <em>preferred option</em><span
        class="ltx_text ltx_font_italic">.</span></p>
      <p class="ltx_p"><span class="ltx_text ltx_font_bold ltx_font_italic">Definition 3
        (<math alttext="k" display="inline">k</math>-skeleton).</span>The complex.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "We propose *latent*-GLAT[^1] and symmetric foo-*bar*, foo-**bar**, foo- *bar*, "
        "*foo* -bar, and **end**-word.\n\n"
        "[^1]: Code for *latent*-GLAT is public.\n\n"
        "**Figure 1:** **Model architecture of *latent*-GLAT.**\n\n"
        "| Model | BLEU |\n"
        "| --- | --- |\n"
        "| *latent*-GLAT | 27.5 |\n\n"
        "See [MS07] and [Via13, *Theorem 3.2]* and *preferred option*.\n\n"
        "***Definition 3 ($k$-skeleton)***.The complex."
    )


def test_convert_flanking_repair_protects_atomic_spans_and_keeps_valid_emphasis() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Math <span class="ltx_text ltx_font_italic"><math
        alttext="\\propto\\#" display="inline"></math></span>Max,
        trailing math <em>foo <math alttext="x" display="inline">x</math></em>bar,
        leading math foo<em><math alttext="x" display="inline">x</math> bar</em>,
        code <em>foo <code>bar</code></em>baz,
        script <em>foo<sup class="ltx_sup">2</sup></em>bar,
        and note <em>foo<span class="ltx_note ltx_role_footnote"><sup
        class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><span class="ltx_tag ltx_tag_note">1</span>Note.</span></span>
        </span></em>bar.</p>
      <p class="ltx_p">Valid: <em>latent-</em>, <em>(foo)</em>, <em>i.e</em>.,
        <strong>bold</strong>., <strong>Claim I</strong>: text, and <em>latent-</em></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Math $\propto\#$Max, trailing math *foo* $x$bar, leading math foo$x$ *bar*, "
        "code *foo* `bar`baz, script *foo*<sup>2</sup>bar, and note *foo*[^1]bar.\n\n"
        "[^1]: Note.\n\n"
        "Valid: *latent-*, *(foo)*, *i.e*., **bold**., **Claim I**: text, and *latent-*"
    )


def test_convert_renders_ltx_ulem_sout_strikethrough_with_nesting_and_tildes() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.F3): color-wrapped \sout inside a caption, plus nested
    # emphasis, combined font+sout spans, code/script suppression, and literal tildes.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Deleted <span class="ltx_text" style="--ltx-fg-color:#FF0000;"> <span
        class="ltx_text ltx_ulem_sout">red strikethrough</span></span>, with<span
        class="ltx_text ltx_ulem_sout"> old text </span>here, blank<span
        class="ltx_text ltx_ulem_sout">   </span>gap, and empty<span
        class="ltx_text ltx_ulem_sout"></span>.</p>
      <p class="ltx_p">Nested <span class="ltx_text ltx_ulem_sout">very <span
        class="ltx_text ltx_font_italic">old</span> <strong>term</strong></span>, combined <span
        class="ltx_text ltx_font_bold ltx_ulem_sout">bold <span
        class="ltx_text ltx_font_medium">plain</span></span>, outer <span
        class="ltx_text ltx_font_bold">keep <span class="ltx_text ltx_ulem_sout">drop</span></span>,
        inner font <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_italic ltx_ulem_sout">italic drop</span></span>, and medium <span
        class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_medium ltx_ulem_sout">plain drop</span></span>.</p>
      <p class="ltx_p">Tildes: <span class="ltx_text ltx_ulem_sout">about ~5 layers</span> and
        ~10 more, double <span class="ltx_text ltx_ulem_sout">x~~y</span>, nested <span
        class="ltx_text ltx_ulem_sout">a <span class="ltx_text ltx_ulem_sout">b</span></span>, and
        <a href="https://example.org/~user">https://example.org/~user</a>.</p>
      <p class="ltx_p">Code <code><span class="ltx_text ltx_ulem_sout">raw</span></code> and
        script x<sup class="ltx_sup"><span class="ltx_text ltx_ulem_sout">old</span></sup>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Deleted ~~red strikethrough~~, with ~~old text~~ here, blank gap, and empty.\n\n"
        "Nested ~~very *old* **term**~~, combined ~~**bold** plain~~, outer **keep ~~drop~~**, "
        "inner font **keep ~~*italic drop*~~**, and medium **keep** ~~plain drop~~.\n\n"
        r"Tildes: ~~about \~5 layers~~ and \~10 more, double ~~x\~\~y~~, nested ~~a b~~, and "
        "https://example.org/~user.\n\n"
        "Code `raw` and script x<sup>old</sup>."
    )


def test_convert_skips_latexml_error_nodes_and_drops_blocks_left_empty() -> None:
    # Trimmed from arXiv 2505.05741v2 (#p1.1): LaTeXML emits undefined macros as `ltx_ERROR`.
    # Drop them everywhere, preserving sibling tail text and omitting blocks left empty.
    html = """
    <html><body><article class="ltx_document">
      <div id="p1" class="ltx_para">
        <span id="p1.1" class="ltx_ERROR ltx_centering undefined">\\@titlefont</span>
        <p id="p1.2" class="ltx_p">Body after error.</p>
      </div>
      <p id="p2" class="ltx_p"><span class="ltx_ERROR undefined">\\badmacro</span></p>
      <p id="p3" class="ltx_p">Keep <span class="ltx_ERROR undefined">\\foo</span>tail text.</p>
    </article></body></html>
    """
    result = convert(html)

    assert [b.id for b in result.blocks] == ["p1.2", "p3"]
    assert result.markdown == "Body after error.\n\nKeep tail text."


def test_convert_generalizes_typewriter_math_strikethrough_caption_tag_and_frontmatter() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Env <span class="ltx_text ltx_font_typewriter">$PATH</span> and
        <span class="ltx_text ltx_font_typewriter">echo $HOME</span> stay code, while
        <span class="ltx_text ltx_font_typewriter"><math
          alttext="x" display="inline">x</math></span>
        stays math.</p>
      <p class="ltx_p">Strike <del>deleted</del>, <s>struck</s>, and <span
        class="ltx_text ltx_soul_st">soul text</span>.</p>
      <figure class="ltx_figure">
        <figcaption class="ltx_caption"><span class="ltx_text"><span
          class="ltx_tag ltx_tag_figure">Figure 2: </span>Nested label body.</span></figcaption>
      </figure>
      <div class="ltx_note ltx_note_frontmatter">Frontmatter note</div>
      <span class="ltx_note ltx_role_curraddr">Current address</span>
      <span class="ltx_note ltx_role_corresp">Correspondence</span>
      <span class="ltx_note ltx_role_dedicatory">Dedicated to X</span>
      <span class="ltx_text ltx_role_email">a@example.org</span>
      <span class="ltx_text ltx_role_orcid">0000-0000</span>
      <p class="ltx_p">Body link <a class="ltx_ref ltx_role_url"
        href="https://example.org">https://example.org</a> stays.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Env `$PATH` and `echo $HOME` stay code, while $x$ stays math.\n\n"
        "Strike ~~deleted~~, ~~struck~~, and ~~soul text~~.\n\n"
        "**Figure 2:** Nested label body.\n\n"
        "Body link https://example.org stays."
    )


def test_convert_strips_latexml_pubnotes_while_keeping_keywords() -> None:
    # Modeled on arXiv 2505.05741v2 (ACM MM '25): ltx_pubnotes / ltx_pubnote hold conference,
    # ISBN, DOI and CCS metadata that must not leak into body paragraphs; ltx_dates and author
    # ltx_contact notes stay stripped while ltx_keywords stays intact.
    html = """
    <html><body><article class="ltx_document">
      <h1 class="ltx_title ltx_title_document">Paper Title</h1>
      <div class="ltx_authors">
        <span class="ltx_creator ltx_role_author">
          <span class="ltx_personname">Ada Example</span>
          <span class="ltx_author_notes"><span class="ltx_author_notes_content">
            <span class="ltx_contact ltx_role_note"><span class="ltx_contact_name">Note: </span>
              Corresponding author.</span>
          </span></span>
        </span>
      </div>
      <div class="ltx_dates">2025</div>
      <span class="ltx_pubnotes ltx_pubnotes_meta"><span class="ltx_pubnotes_content">
        <span class="ltx_pubnote ltx_role_conference"><span
          class="ltx_note_name">Conference: </span>Proceedings of ACM MM '25.</span>
        <span class="ltx_pubnote ltx_role_booktitle">MM '25, Dublin, Ireland</span>
        <span class="ltx_pubnote ltx_role_isbn"><span class="ltx_note_name">ISBN: </span>
          979-8-4007-2035-2</span>
        <span class="ltx_pubnote ltx_role_doi"><span class="ltx_note_name">DOI: </span>
          <a href="https://doi.org/10.1145/123456">10.1145/123456</a></span>
        <span class="ltx_pubnote ltx_role_ccs"><span class="ltx_note_name">CCS: </span>
          Computing methodologies</span>
      </span></span>
      <span class="ltx_pubnote ltx_role_journal">Standalone Pubnote</span>
      <div class="ltx_abstract" id="abstract1">
        <h6 class="ltx_title ltx_title_abstract">Abstract</h6>
        <p id="abstract1.1" class="ltx_p">Summary text.</p>
      </div>
      <div class="ltx_keywords">
        <h6 class="ltx_title ltx_title_keywords">Keywords: </h6>object detection, transformers
      </div>
    </article></body></html>
    """
    result = convert(html)

    assert result.markdown == (
        "# Paper Title\n\n"
        "## Abstract\n\n"
        "Summary text.\n\n"
        "**Keywords:** object detection, transformers"
    )
    assert [(b.type, b.part) for b in result.blocks] == [
        ("heading", "body"),
        ("heading", "abstract"),
        ("paragraph", "abstract"),
        ("paragraph", "body"),
    ]


def test_convert_escapes_special_markdown_chars_inside_emphasis() -> None:
    # Modeled on arXiv 2312.01597v4 (#S4.T1 caption): `<span class="ltx_font_bold">*</span>`
    # rendered as `*****` instead of `**\***`. Also check italic, bold-italic, HTML tags,
    # non-intraword underscores, backticks, backslashes, and untouched math/code/plain spans.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Asterisk <span class="ltx_text ltx_font_bold">*</span>,
        italic <span class="ltx_text ltx_font_italic">*</span>,
        both <span class="ltx_text ltx_font_bold ltx_font_italic">*</span>,
        tags <strong>a*b</strong> and <em>c*d</em>.</p>
      <p class="ltx_p">Underscores <strong>_wrap_</strong>, <em>a _b_ c</em>,
        <strong>a__b</strong>, clean <strong>train_val</strong>,
        backtick <strong>a `b` c</strong>, and slash <strong>foo\\</strong>.</p>
      <p class="ltx_p">Protected <strong><math alttext="a*b_1" display="inline"></math></strong>,
        code <strong><code>a*b_c\\d</code></strong>,
        reset <span class="ltx_text ltx_font_bold">bold* <span
          class="ltx_text ltx_font_medium">plain*</span></span>,
        and plain * here.</p>
      <h2><span class="ltx_text ltx_font_bold">*</span> Heading</h2>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Asterisk **\***, italic *\**, both ***\****, tags **a\*b** and *c\*d*."
        "\n\n"
        r"Underscores **\_wrap\_**, *a \_b\_ c*, **a\_\_b**, clean **train_val**, "
        r"backtick **a \`b\` c**, and slash **foo\\**."
        "\n\n"
        r"Protected **$a*b_1$**, code **`a*b_c\d`**, reset **bold\*** plain*, and plain * here."
        "\n\n"
        "## * Heading"
    )


def test_convert_renders_underline_spans_and_tags_with_nesting_breaks_and_suppression() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.T3) plus 2112.12750v1 / 2402.19173v1 / 2506.13124v1:
    # cover HTML <u>, ltx_underline, ulem/soul underline classes, inline CSS text-decoration,
    # outer whitespace, nested/combined emphasis & strikethrough & code, hard breaks, flanking
    # repair, and suppression inside code and scripts.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">All scores with <span class="ltx_text ltx_underline">underlines</span>,
        HTML <u>plain</u>, ulem <span class="ltx_text ltx_ulem_uline">single</span>,
        <span class="ltx_text ltx_ulem_uuline">double</span>,
        <span class="ltx_text ltx_ulem_uwave">wave</span>,
        soul <span class="ltx_text ltx_soul_ul">soul</span>,
        and CSS <span class="ltx_text" style="text-decoration: underline;">styled</span>
        plus <span class="ltx_text" style="text-decoration-line: underline line-through;"
        >both</span> and <span class="ltx_text" style="text-decoration: none;">plain</span>.</p>
      <p class="ltx_p">Spacing<span class="ltx_text ltx_underline"> padded </span>word,
        blank<span class="ltx_text ltx_underline">   </span>gap,
        empty<span class="ltx_text ltx_underline"></span>,
        nested <u>a <span class="ltx_text ltx_underline">b</span></u>.</p>
      <p class="ltx_p">Combined <span class="ltx_text ltx_underline ltx_font_bold">25.8</span>,
        reset <span class="ltx_text ltx_underline ltx_font_bold">bold <span
        class="ltx_text ltx_font_medium">plain</span></span>,
        outer <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_underline">score</span></span>,
        inner font <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_italic ltx_underline">italic</span></span>,
        inner medium <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_medium ltx_underline">plain</span></span>,
        strike <span class="ltx_text ltx_underline ltx_ulem_sout">removed</span>,
        and code span <span class="ltx_text ltx_font_typewriter ltx_underline">fn()</span>.</p>
      <p class="ltx_p">Suppressed in <code><span class="ltx_text ltx_underline">raw</span></code>
        and script x<sup class="ltx_sup"><span class="ltx_text ltx_underline">2</span></sup>,
        flanking <em>foo <u>bar</u></em>baz,
        and break:<br class="ltx_break"/><span class="ltx_text ltx_underline">next line</span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "All scores with <u>underlines</u>, HTML <u>plain</u>, ulem <u>single</u>, "
        "<u>double</u>, <u>wave</u>, soul <u>soul</u>, and CSS <u>styled</u> plus "
        "~~<u>both</u>~~ and plain.\n\n"
        "Spacing <u>padded</u> word, blank gap, empty, nested <u>a b</u>.\n\n"
        "Combined <u>**25.8**</u>, reset <u>**bold** plain</u>, outer **keep <u>score</u>**, "
        "inner font **keep <u>*italic*</u>**, inner medium **keep** <u>plain</u>, "
        "strike ~~<u>removed</u>~~, and code span <u>`fn()`</u>.\n\n"
        "Suppressed in `raw` and script x<sup>2</sup>, flanking *foo* <u>bar</u>baz, "
        "and break:\\\n<u>next line</u>."
    )


def test_convert_renders_semantic_highlights_merges_same_color_and_skips_neutrals() -> None:
    # Modeled on arXiv 1904.09324v2 (#S3.F1), 2104.08771v2 (#A1.tab1), and 2409.00921v1
    # (#S2 highlighted inline code): cover --ltx-bg-color, legacy background-color / background,
    # <mark>, ltx_soul_hl, hex/rgb/rgba/hsl/named colors, neutral filtering, adjacent same-color
    # merging, different-color separation, nesting, breaks, flanking, and suppression.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">The <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">departure</span>
        <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">of</span>
        <span class="ltx_text" style="--ltx-bg-color:#ff0;">the</span>
        <span class="ltx_text" style="background-color: rgb(255, 255, 0);">French</span>
        combat.</p>
      <p class="ltx_p">Colors: <span class="ltx_text" style="--ltx-bg-color:#81E072;">good</span>
        <span class="ltx_text" style="--ltx-bg-color:#DB7367;">bad</span>,
        legacy <span class="ltx_text" style="background: #BFFF00 no-repeat;">lime</span>,
        alpha <span class="ltx_text" style="background-color: rgba(255, 255, 0, 0.4);">tint</span>,
        hsl <span class="ltx_text" style="--ltx-bg-color: hsl(60, 100%, 70%);">warm</span>,
        named <span class="ltx_text" style="--ltx-bg-color: yellow !important;">named</span>,
        HTML <mark>marked</mark>, and soul <span class="ltx_text ltx_soul_hl">hl</span>.</p>
      <p class="ltx_p">Skip neutral: <span class="ltx_text" style="--ltx-bg-color:#FFFFFF;"
        >white</span>, <span class="ltx_text" style="--ltx-bg-color:#F5F5F5;">offwhite</span>,
        <span class="ltx_text" style="--ltx-bg-color:#CCCCCC;">gray</span>,
        <span class="ltx_text" style="background-color: transparent;">trans</span>,
        <span class="ltx_text" style="background-color: rgba(255, 255, 0, 0.02);">faint</span>,
        <span class="ltx_text" style="--ltx-bg-color: black;">black</span>,
        <span class="ltx_text" style="--ltx-bg-color: rgb(nan, 0, 0);">badnum</span>,
        <span class="ltx_text" style="--ltx-bg-color: hsl(inf, 50%, 50%);">badhsl</span>,
        <span class="ltx_rule" style="--ltx-bg-color:#FF0000;">bar</span>.</p>
      <p class="ltx_p">Nesting: <span class="ltx_text ltx_font_bold"
        style="--ltx-bg-color:#FADC78;">bold</span> <span class="ltx_text ltx_underline"
        style="--ltx-bg-color:#FADC78;">under</span>,
        code <span class="ltx_text ltx_lst_language_caml ltx_lstlisting ltx_font_typewriter"
        style="--ltx-bg-color:#FADC78;">??</span>,
        nested <mark>a <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">b</span></mark>,
        outer font <span class="ltx_text ltx_font_bold">keep <span class="ltx_text ltx_font_medium"
        style="--ltx-bg-color:#FFFF00;">hl</span></span>,
        suppressed <code><span class="ltx_text" style="--ltx-bg-color:#FFFF00;">raw</span></code>
        and x<sup class="ltx_sup"><span class="ltx_text"
        style="--ltx-bg-color:#FFFF00;">2</span></sup>,
        flanking <em>foo <mark>bar</mark></em>baz,
        and break:<br class="ltx_break"/><span class="ltx_text"
        style="--ltx-bg-color:#FFFF00;">next</span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "The <mark>departure of the French</mark> combat.\n\n"
        "Colors: <mark>good</mark> <mark>bad</mark>, legacy <mark>lime</mark>, "
        "alpha <mark>tint</mark>, hsl <mark>warm</mark>, named <mark>named</mark>, "
        "HTML <mark>marked</mark>, and soul <mark>hl</mark>.\n\n"
        "Skip neutral: white, offwhite, gray, trans, faint, black, badnum, badhsl, bar.\n\n"
        "Nesting: <mark>**bold** <u>under</u></mark>, code <mark>`??`</mark>, "
        "nested <mark>a b</mark>, outer font **keep** <mark>hl</mark>, "
        "suppressed `raw` and x<sup>2</sup>, flanking *foo* <mark>bar</mark>baz, "
        "and break:\\\n<mark>next</mark>."
    )


def test_convert_merges_nested_html_emphasis_and_decorated_font_spans() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p"><span class="ltx_text ltx_font_bold">A <b>B</b> C</span>,
        <span class="ltx_text ltx_font_bold">A <span class="ltx_text ltx_underline"><span
          class="ltx_text ltx_font_bold">B</span></span> C</span>,
        <span class="ltx_text ltx_font_bold">A <span class="ltx_text ltx_underline"><span
          class="ltx_text ltx_font_medium">B</span></span> C</span>,
        <span class="ltx_text ltx_font_bold">A <i>B</i> C</span>,
        <span class="ltx_text ltx_font_italic">Given <em class="ltx_emph ltx_font_upright"
          >upright</em> text.</span></p>
      <figure class="ltx_figure">
        <figcaption class="ltx_caption">Unnumbered caption<span
          class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
          class="ltx_note_outer"><span class="ltx_note_content"><span
          class="ltx_tag ltx_tag_note">1</span> Footnote text.</span></span></span>.</figcaption>
      </figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "**A B C**, **A <u>B</u> C**, **A** <u>B</u> **C**, **A *B* C**, "
        "*Given* upright *text.*\n\n"
        "**Unnumbered caption[^1].**\n\n"
        "[^1]: Footnote text."
    )
