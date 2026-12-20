from paper_parser import convert


def _footnote(note_id: str, label: str, body: str) -> str:
    """A LaTeXML footnote as current arXiv HTML writes it (arXiv 2305.18290v3, #footnote4)."""
    return (
        f'<span class="ltx_note ltx_role_footnote" id="{note_id}"><sup class="ltx_note_mark">'
        f'{label}</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup '
        f'class="ltx_note_mark">{label}</sup>\n<span class="ltx_tag ltx_tag_note">{label}</span>\n'
        f"{body}</span></span></span>"
    )


def test_convert_footnotes_become_references_defined_after_their_paragraph() -> None:
    # Trimmed from arXiv 2305.18290v3 (#S6.SS2.p2.1): two footnotes in one paragraph, each with a
    # space before it in the source.
    url4 = "https://huggingface.co/reciprocate/ppo_hh_pythia-6B"
    url5 = "https://github.com/CarperAI/trlx/tree/main/examples/hh"
    link4 = f'<a class="ltx_ref ltx_url ltx_font_typewriter" href="{url4}">{url4}</a>'
    link5 = f'<a class="ltx_ref ltx_url ltx_font_typewriter" href="{url5}">{url5}</a>'
    html = f"""
    <html><body><article class="ltx_document">
<section class="ltx_subsection" id="S6.SS2">
<h3 class="ltx_title ltx_title_subsection"><span class="ltx_tag ltx_tag_subsection">6.2 </span>Can \
DPO scale to real preference datasets?</h3>
<div class="ltx_para" id="S6.SS2.p2">
<p class="ltx_p" id="S6.SS2.p2.1">We also evaluate an RLHF model trained with PPO on the \
Anthropic HH dataset {_footnote("footnote4", "4", link4)} from a well-known source \
{_footnote("footnote5", "5", link5)}, but are unable to find a prompt or sampling temperature \
that gives performance better than the base Pythia-2.8B model.</p>
</div>
</section>
<section class="ltx_subsection" id="S6.SS3">
<h3 class="ltx_title ltx_title_subsection"><span class="ltx_tag ltx_tag_subsection">6.3 </span>\
Generalization to a new input distribution</h3>
</section>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "### 6.2 Can DPO scale to real preference datasets?\n\n"
        "We also evaluate an RLHF model trained with PPO on the Anthropic HH dataset[^4] from a "
        "well-known source[^5], but are unable to find a prompt or sampling temperature that "
        "gives performance better than the base Pythia-2.8B model.\n\n"
        f"[^4]: {url4}\n"
        f"[^5]: {url5}\n\n"
        "### 6.3 Generalization to a new input distribution"
    )


def test_convert_footnotemark_repeating_an_earlier_footnote_gets_its_own_definition() -> None:
    # Trimmed from arXiv 2308.12950v3: the abstract's footnote 1 (#footnote1), and a footnotemark
    # with the same label in the introduction (#footnotex1) that prints that footnote's mark again.
    url = "https://github.com/facebookresearch/codellama"
    link = f'<a class="ltx_ref ltx_url ltx_font_typewriter" href="{url}">{url}</a>'
    html = f"""
    <html><body><article class="ltx_document">
<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>
<p class="ltx_p" id="abstract1.1">We release Code Llama under a permissive license that allows \
for both research and commercial use.{_footnote("footnote1", "1", link)}</p>
</div>
<section class="ltx_section" id="S1">
<h2 class="ltx_title ltx_title_section"><span class="ltx_tag ltx_tag_section">1 </span>\
Introduction</h2>
<div class="ltx_para" id="S1.p1">
<p class="ltx_p" id="S1.p1.1">We provide inference code for both completion and infilling models \
in the accompanying repository.<span class="ltx_note ltx_role_footnotemark" id="footnotex1"><sup \
class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">1</sup><span class="ltx_note_type">footnotemark: </span>
<span class="ltx_tag ltx_tag_note">1</span>
</span></span></span>
Our approach is based on gradually specializing models.</p>
</div>
</section>
    </article></body></html>
    """
    # Labels are unique in the document, and each section holds the definitions it refers to.
    assert convert(html).markdown == (
        "## Abstract\n\n"
        "We release Code Llama under a permissive license that allows for both research and "
        "commercial use.[^1]\n\n"
        f"[^1]: {url}\n\n"
        "## 1 Introduction\n\n"
        "We provide inference code for both completion and infilling models in the accompanying "
        "repository.[^1-2] Our approach is based on gradually specializing models.\n\n"
        f"[^1-2]: {url}"
    )


def test_convert_footnotetext_without_a_mark_becomes_a_paragraph_after_its_block() -> None:
    # Trimmed from arXiv 2308.12950v3 (#S1.p1.1): a footnotetext for the author notes, with mark
    # 0, at the end of a paragraph; no footnotemark carries that label.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="S1.p1.1">Our approach applies a cascade of training and fine-tuning steps \
(Figure 2): <span class="ltx_note ltx_role_footnotetext" id="footnotex2"><sup \
class="ltx_note_mark">0</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">0</sup><span class="ltx_note_type">footnotetext: </span><math \
alttext="\\dagger" class="ltx_Math" display="inline"></math>: Core contributors. <math \
alttext="\\ast" class="ltx_Math" display="inline"></math>: Meta AI, CERMICS École des Ponts \
ParisTech.</span></span></span></p>
<ul class="ltx_itemize"><li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span>
<div class="ltx_para"><p class="ltx_p">Code-training from foundation models.</p></div></li></ul>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Our approach applies a cascade of training and fine-tuning steps (Figure 2):\n\n"
        "$\\dagger$: Core contributors. $\\ast$: Meta AI, CERMICS École des Ponts ParisTech.\n\n"
        "- Code-training from foundation models."
    )


def test_convert_footnotetext_between_blocks_is_labelled_by_its_opening_superscript() -> None:
    # Trimmed from arXiv 2401.11627v2 (#footnotex1, #footnotex2): footnotetexts between
    # paragraphs whose text opens with the author's own superscript label; LaTeXML's mark is a
    # dagger for both.
    html = """
    <html><body><article class="ltx_document">
<section class="ltx_section" id="S1">
<div class="ltx_para" id="S1.p2"><p class="ltx_p" id="S1.p2.1">To identify fragilities before \
deployment.</p></div>
<span class="ltx_note ltx_role_footnotetext" id="footnotex1"><sup class="ltx_note_mark">†</sup>\
<span class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">†</sup>\
<span class="ltx_note_type">footnotetext: </span><sup class="ltx_sup" id="footnotex1.1"><span \
class="ltx_text ltx_font_italic" id="footnotex1.1.1">∗</span></sup>Equal \
contribution.</span></span></span>
<span class="ltx_note ltx_role_footnotetext" id="footnotex2"><sup class="ltx_note_mark">†</sup>\
<span class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">†</sup>\
<span class="ltx_note_type">footnotetext: </span><sup class="ltx_sup" id="footnotex2.1"><span \
class="ltx_text ltx_font_italic" id="footnotex2.1.1">†</span></sup>The code is available at <span \
class="ltx_text ltx_font_typewriter" id="footnotex2.2">https://github.com/benbatten/
<br class="ltx_break"/>TightVerificationOfProbabilisticRobustnessInBNNs</span>.</span></span></span>
</section>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "To identify fragilities before deployment.\n\n"
        "∗ Equal contribution.\n\n"
        "† The code is available at "
        "`https://github.com/benbatten/TightVerificationOfProbabilisticRobustnessInBNNs`."
    )


def test_convert_footnotemark_takes_the_text_of_the_footnotetext_with_its_label() -> None:
    # \\footnotemark in one paragraph, \\footnotetext in a later one; the markup follows arXiv
    # 2308.12950v3 (#footnotex1, #footnotex2), the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Accuracy rises with depth.<span class="ltx_note ltx_role_footnotemark"><sup \
class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">2</sup><span class="ltx_note_type">footnotemark: </span>
<span class="ltx_tag ltx_tag_note">2</span>
</span></span></span> It levels off later.</p>
<p class="ltx_p">Training took two days.<span class="ltx_note ltx_role_footnotetext"><sup \
class="ltx_note_mark">2</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">2</sup><span class="ltx_note_type">footnotetext: </span>Measured on the \
held-out split.</span></span></span></p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Accuracy rises with depth.[^2] It levels off later.\n\n"
        "[^2]: Measured on the held-out split.\n\n"
        "Training took two days."
    )


def test_convert_footnotemark_without_a_matching_text_keeps_its_printed_mark() -> None:
    # The markup follows arXiv 2308.12950v3 (#footnotex1); the text is invented.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p">Shown before <span class="ltx_note ltx_role_footnotemark"><sup \
class="ltx_note_mark">3</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">3</sup><span class="ltx_note_type">footnotemark: </span>
<span class="ltx_tag ltx_tag_note">3</span>
</span></span></span> in the setup.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "Shown before<sup>3</sup> in the setup."


def test_convert_gives_symbol_and_repeated_footnote_labels_unique_ascii_labels() -> None:
    # LaTeXML labels footnotes with symbols when the author sets \\fnsymbol, and numbers and
    # symbols can repeat when the counter is reset; the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">First{_footnote("footnote1", "1", "One.")} and second\
{_footnote("footnote2", "†", "Dagger.")}.</p>
<p class="ltx_p">Appendix{_footnote("footnote3", "1", "One again.")} and more\
{_footnote("footnote4", "†", "Dagger again.")}.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "First[^1] and second[^dagger].\n\n"
        "[^1]: One.\n"
        "[^dagger]: Dagger.\n\n"
        "Appendix[^1-2] and more[^dagger-2].\n\n"
        "[^1-2]: One again.\n"
        "[^dagger-2]: Dagger again."
    )


def test_convert_names_the_usual_footnote_symbols_in_their_labels() -> None:
    # The marks LaTeX's \\fnsymbol prints and other symbols authors use as footnote marks, as
    # LaTeXML prints them (arXiv 2401.11627v2, #footnotex1: "†"); the text is invented.
    symbols = ["∗", "†", "‡", "§", "¶", "‖", "⋆", "♯", "♭"]
    notes = "".join(
        f"{word}{_footnote(f'footnote{idx}', symbol, 'Note.')} "
        for idx, (word, symbol) in enumerate(zip("abcdefghi", symbols, strict=True), 1)
    )
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">{notes}</p>
    </article></body></html>
    """
    names = ["ast", "dagger", "ddagger", "sect", "para", "Vert", "star", "sharp", "flat"]
    references = " ".join(f"{word}[^{name}]" for word, name in zip("abcdefghi", names, strict=True))
    definitions = "\n".join(f"[^{name}]: Note." for name in names)
    assert convert(html).markdown == f"{references}\n\n{definitions}"


def test_convert_joins_the_symbol_names_of_a_multi_symbol_footnote_label_with_hyphens() -> None:
    # \\fnsymbol doubles its marks after the sixth footnote ("††"); the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">Seventh{_footnote("footnote7", "**", "Stars.")} and eighth\
{_footnote("footnote8", "††", "Daggers.")}.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Seventh[^ast-ast] and eighth[^dagger-dagger].\n\n"
        "[^ast-ast]: Stars.\n"
        "[^dagger-dagger]: Daggers."
    )


def test_convert_labels_other_footnote_symbols_by_their_code_points() -> None:
    # A mark without a name keeps its code point, also next to a named one; the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">Lozenge{_footnote("footnote1", "◊", "Plain.")} and both\
{_footnote("footnote2", "†◊", "Mixed.")}.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Lozenge[^u25ca] and both[^dagger-u25ca].\n\n[^u25ca]: Plain.\n[^dagger-u25ca]: Mixed."
    )


def test_convert_footnote_in_a_figure_caption_is_defined_after_the_figure() -> None:
    # The structure follows arXiv 2205.07459v1 (#footnote3, in a figure caption); the text is
    # invented.
    html = f"""
    <html><body><article class="ltx_document">
<figure class="ltx_figure" id="S3.F2"><img src="https://example.org/f.png" alt="Plot">
<figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 2: </span>Loss per \
step.{_footnote("footnote3", "3", "Smoothed over ten steps.")}</figcaption>
</figure>
<p class="ltx_p">Next.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "![Plot](https://example.org/f.png)\n\n"
        "**Figure 2:** Loss per step.[^3]\n\n"
        "[^3]: Smoothed over ten steps.\n\n"
        "Next."
    )


def test_convert_footnote_in_a_table_cell_is_defined_after_the_table_and_its_caption() -> None:
    html = f"""
    <html><body><article class="ltx_document">
<figure class="ltx_table" id="S4.T1">
<table class="ltx_tabular"><tbody>
<tr><td class="ltx_td">Model</td><td class="ltx_td">Score</td></tr>
<tr><td class="ltx_td">Small{_footnote("footnote6", "6", "Two layers.")}</td><td \
class="ltx_td">1.5</td></tr>
</tbody></table>
<figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 1: </span>Scores.\
</figcaption>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Model | Score |\n"
        "| --- | --- |\n"
        "| Small[^6] | 1.5 |\n\n"
        "**Table 1:** Scores.\n\n"
        "[^6]: Two layers."
    )


def test_convert_footnote_in_a_list_item_is_defined_after_the_whole_list() -> None:
    html = f"""
    <html><body><article class="ltx_document">
<ul class="ltx_itemize">
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span><div class="ltx_para"><p \
class="ltx_p">First step.{_footnote("footnote7", "7", "Run once.")}</p></div></li>
<li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span><div class="ltx_para"><p \
class="ltx_p">Second step.</p></div></li>
</ul>
    </article></body></html>
    """
    assert convert(html).markdown == "- First step.[^7]\n- Second step.\n\n[^7]: Run once."


def test_convert_footnote_on_typewriter_text_is_referenced_after_the_code_span() -> None:
    # Trimmed from arXiv 2308.12950v3 (#A12.p1.1.2): \texttt{pandas\footnote{...}}.
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="A12.p1.1">We use <span class="ltx_text ltx_font_typewriter" \
id="A12.p1.1.2">pandas<span class="ltx_note ltx_role_footnote" id="footnote4"><sup \
class="ltx_note_mark">4</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup \
class="ltx_note_mark">4</sup>
<span class="ltx_tag ltx_tag_note"><span class="ltx_text ltx_font_serif" \
id="footnote4.1">4</span></span>
<a class="ltx_ref ltx_url" href="https://pandas.pydata.org/" title="">https://pandas.pydata.org/\
</a></span></span></span></span> for tables.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "We use `pandas`[^4] for tables.\n\n[^4]: https://pandas.pydata.org/"
    )


def _footnotetext(note_id: str, mark: str, body: str) -> str:
    """A LaTeXML \\footnotetext as arXiv HTML writes it (arXiv 2401.11627v2, #footnotex1)."""
    return (
        f'<span class="ltx_note ltx_role_footnotetext" id="{note_id}"><sup class="ltx_note_mark">'
        f'{mark}</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup '
        f'class="ltx_note_mark">{mark}</sup><span class="ltx_note_type">footnotetext: </span>'
        f"{body}</span></span></span>"
    )


def test_convert_footnotetext_between_the_blocks_of_a_figure_follows_the_figure_once() -> None:
    # A footnotetext no mark takes, between a table and its caption; the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<figure class="ltx_table" id="S4.T1">
<table class="ltx_tabular"><tbody>
<tr><td class="ltx_td">Model</td><td class="ltx_td">Score</td></tr>
<tr><td class="ltx_td">Small</td><td class="ltx_td">1.5</td></tr>
</tbody></table>
{_footnotetext("footnotex1", "2", "Measured on the test split.")}
<figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_table">Table 1: </span>Scores.\
</figcaption>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Model | Score |\n"
        "| --- | --- |\n"
        "| Small | 1.5 |\n\n"
        "**Table 1:** Scores.\n\n"
        "2 Measured on the test split."
    )


def test_convert_footnotetext_between_the_blocks_of_a_quote_follows_the_quote_once() -> None:
    # A footnotetext no mark takes, after a quoted paragraph; the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<blockquote class="ltx_quote"><p class="ltx_p">Quoted line.</p>
{_footnotetext("footnotex1", "3", "Taken from the manual.")}
</blockquote>
    </article></body></html>
    """
    assert convert(html).markdown == "> Quoted line.\n\n3 Taken from the manual."


def test_convert_footnotetext_label_from_a_math_superscript_is_its_latex() -> None:
    # The text opens with \\textsuperscript{$\\dagger$}: math in the superscript that arXiv
    # 2401.11627v2 (#footnotex1) opens with a plain star. The text is invented.
    lead = (
        '<sup class="ltx_sup"><math alttext="\\dagger" class="ltx_Math" display="inline">'
        '<semantics><mo>†</mo><annotation encoding="application/x-tex">\\dagger</annotation>'
        "</semantics></math></sup>Contact for the code."
    )
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">First paragraph.</p>
{_footnotetext("footnotex1", "†", lead)}
    </article></body></html>
    """
    assert convert(html).markdown == "First paragraph.\n\n$\\dagger$ Contact for the code."


def test_convert_footnotetext_paragraph_with_a_list_marker_label_is_escaped() -> None:
    # Authors use ASCII marks as footnote labels too; printed bare, they would open list items.
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">First paragraph.</p>
{_footnotetext("footnotex1", "*", "Equal contribution.")}
{_footnotetext("footnotex2", "+", "Work done at a lab.")}
{_footnotetext("footnotex3", "-", "Now elsewhere.")}
    </article></body></html>
    """
    assert convert(html).markdown == (
        "First paragraph.\n\n"
        "\\* Equal contribution.\n\n"
        "\\+ Work done at a lab.\n\n"
        "\\- Now elsewhere."
    )


def test_convert_footnotemark_without_text_escapes_a_star_mark() -> None:
    # Two starred marks with no text; unescaped, the stars would pair up as emphasis. The markup
    # follows arXiv 2308.12950v3 (#footnotex1); the text is invented.
    mark = (
        '<span class="ltx_note ltx_role_footnotemark"><sup class="ltx_note_mark">*</sup><span '
        'class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">*</sup>'
        '<span class="ltx_note_type">footnotemark: </span></span></span></span>'
    )
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">Alpha{mark} and Beta{mark} share weights.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "Alpha<sup>\\*</sup> and Beta<sup>\\*</sup> share weights."


def test_convert_gives_footnote_labels_that_differ_only_in_case_distinct_labels() -> None:
    # GFM matches footnote labels without regard to case; the text is invented.
    html = f"""
    <html><body><article class="ltx_document">
<p class="ltx_p">Lower{_footnote("footnote1", "a", "Small.")} and upper\
{_footnote("footnote2", "A", "Large.")}.</p>
    </article></body></html>
    """
    assert convert(html).markdown == "Lower[^a] and upper[^A-2].\n\n[^a]: Small.\n[^A-2]: Large."


def test_convert_unreferenced_footnotetext_omits_zero_placeholder_label() -> None:
    # Trimmed from arXiv 2106.09685v2 (#footnotex1): LaTeX unnumbered footnotes
    # (\\blfootnote / \\footnotetext[0]) emit ltx_note_mark "0". Drop the "0" placeholder while
    # keeping symbol and positive integer labels intact.
    html = f"""
    <html><body><article class="ltx_document">
<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>
<p class="ltx_p">Summary.</p></div>
<span id="footnotex1" class="ltx_note ltx_role_footnotetext"><sup class="ltx_note_mark">0</sup>\
<span class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">0</sup>\
<span class="ltx_note_type">footnotetext: </span>Compared to V1, this draft includes better \
baselines.</span></span></span>
{_footnotetext("footnotex2", "†", "Equal contribution.")}
{_footnotetext("footnotex3", "2", "Measured on dev.")}
    </article></body></html>
    """
    assert convert(html).markdown == (
        "## Abstract\n\n"
        "Summary.\n\n"
        "Compared to V1, this draft includes better baselines.\n\n"
        "† Equal contribution.\n\n"
        "2 Measured on dev."
    )
