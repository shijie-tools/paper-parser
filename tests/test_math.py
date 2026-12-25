from support import read_fixture

from paper_parser import convert


def test_convert_math_inline_block_and_annotation_fallback() -> None:
    html = """
    <html>
      <body>
        <article class="ltx_document">
          <h1 class="ltx_title ltx_title_document">Attention Paper</h1>
          <div class="ltx_abstract">
            <h6 class="ltx_title ltx_title_abstract">Abstract</h6>
            <p>We compute <math alttext="\\alpha_i = \\text{softmax}(q_i^\\top k)">ignored</math>
            and use <math><semantics><mrow>x</mrow>
            <annotation encoding="application/x-tex">\\beta_j</annotation></semantics></math>.</p>
          </div>
          <section>
            <h2>1 Method</h2>
            <p>The objective is:</p>
            <math display="block" alttext="\\mathcal{L} = \\sum_{i=1}^N (y_i - \\hat{y}_i)^2">
              fallback
            </math>
          </section>
        </article>
      </body>
    </html>
    """
    md = convert(html).markdown

    assert "# Attention Paper" in md
    assert "## Abstract" in md
    assert r"$\alpha_i = \text{softmax}(q_i^\top k)$" in md
    assert r"$\beta_j$" in md
    assert "## 1 Method" in md
    assert "$$\n\\mathcal{L} = \\sum_{i=1}^N (y_i - \\hat{y}_i)^2\n$$" in md


def test_convert_equation_group_align_table_renders_one_aligned_block() -> None:
    html = read_fixture("arxiv_equation_group_align.html")
    md = convert(html).markdown

    assert (
        "$$\n\\begin{align*}\n"
        r"\textup{Attn}_{p} & =\textup{SoftMax}(\boldsymbol{x}\boldsymbol{x}^{T}), \tag{4} \\"
        "\n"
        r"\boldsymbol{z} & =\textup{Proj}(\textup{Attn}_{p}\cdot\boldsymbol{v}), \tag{5}"
        "\n\\end{align*}\n$$"
    ) in md
    assert md.count("$$") == 2
    assert r"\displaystyle" not in md
    assert "\n\n(4)" not in md
    assert "\n\n(5)" not in md
    assert "$\\textup{Attn}_{p}$" not in md


def test_convert_align_group_keeps_unnumbered_rows_and_falls_back_on_prose() -> None:
    def _row(lhs: str, rhs: str, eqno: str = "") -> str:
        lhs_cell = f'<math alttext="{lhs}"></math>' if lhs else ""
        eqno_cell = (
            f'<td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">{eqno}</span></td>'
            if eqno
            else ""
        )
        return (
            '<tr class="ltx_equation ltx_eqn_row">'
            '<td class="ltx_eqn_cell ltx_eqn_center_padleft"></td>'
            f'<td class="ltx_td ltx_align_right ltx_eqn_cell">{lhs_cell}</td>'
            f'<td class="ltx_td ltx_align_left ltx_eqn_cell">{rhs}</td>'
            f'<td class="ltx_eqn_cell ltx_eqn_center_padright"></td>{eqno_cell}</tr>'
        )

    long_prose = "applies to every index that lies past the last nonzero term of the sequence"
    split_rows = _row("g(t)", '<math alttext="\\displaystyle=\\sum_{k}c_{k}t^{k}"></math>') + _row(
        "", '<math alttext="=\\sum_{k}c_{k}e^{k\\log t}"></math>', "(1)"
    )
    prose_rows = _row("h_{0}", '<math alttext="=1"></math>', "(2)") + _row(
        "h_{n}", '<math alttext="=0"></math> ' + long_prose, "(3)"
    )
    html = f"""
    <html><body><article class="ltx_document">
      <table class="ltx_equationgroup ltx_eqn_align ltx_eqn_table">{split_rows}</table>
      <table class="ltx_equationgroup ltx_eqn_align ltx_eqn_table">{prose_rows}</table>
    </article></body></html>
    """
    md = convert(html).markdown

    # Unnumbered first row stays untagged; the empty left column keeps the `=` aligned.
    assert (
        "$$\n\\begin{align*}\n"
        "g(t) & =\\sum_{k}c_{k}t^{k} \\\\\n"
        " & =\\sum_{k}c_{k}e^{k\\log t} \\tag{1}\n"
        "\\end{align*}\n$$"
    ) in md
    # A row carrying long prose is not plain math, so the group falls back to one block per row.
    assert md.count("\\begin{align*}") == 1
    assert "$$\nh_{0} =1 \\tag{2}\n$$" in md
    assert long_prose in md


def test_convert_rows_sharing_one_equation_number_render_as_one_aligned_block() -> None:
    # One equation written over two rows: an ltx_equationgroup without ltx_eqn_align whose
    # number cell spans every row. The math is invented; the structure follows arXiv 2404.19245v2
    # (#S3.E2).
    html = """
    <html><body><article class="ltx_document">
<table class="ltx_equationgroup ltx_eqn_table" id="S2.E7">
<tbody>
<tr class="ltx_equation ltx_eqn_row ltx_align_baseline" id="S2.E7X">
<td class="ltx_eqn_cell ltx_eqn_center_padleft"></td>
<td class="ltx_td ltx_align_right ltx_eqn_cell"><math alttext="\\displaystyle f(x)"
class="ltx_Math" display="inline">f(x)</math></td>
<td class="ltx_td ltx_align_left ltx_eqn_cell"><math alttext="\\displaystyle=(x+1)^{2}"
class="ltx_Math" display="inline">=(x+1)2</math></td>
<td class="ltx_eqn_cell ltx_eqn_center_padright"></td>
<td class="ltx_eqn_cell ltx_eqn_eqno ltx_align_middle ltx_align_right" rowspan="2"><span
class="ltx_tag ltx_tag_equationgroup ltx_align_right">(7)</span></td></tr>
<tr class="ltx_equation ltx_eqn_row ltx_align_baseline" id="S2.E7Xa">
<td class="ltx_eqn_cell ltx_eqn_center_padleft"></td>
<td class="ltx_td ltx_eqn_cell"></td>
<td class="ltx_td ltx_align_left ltx_eqn_cell"><math alttext="\\displaystyle=x^{2}+2x+1"
class="ltx_Math" display="inline">=x2+2x+1</math></td>
<td class="ltx_eqn_cell ltx_eqn_center_padright"></td></tr></tbody>
</table>
    </article></body></html>
    """
    # The number goes on the last row it spans.
    assert convert(html).markdown == (
        "$$\n\\begin{align*}\nf(x) & =(x+1)^{2} \\\\\n & =x^{2}+2x+1 \\tag{7}\n\\end{align*}\n$$"
    )


def test_convert_display_math_inside_a_paragraph_keeps_its_fences() -> None:
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="S1.p1.1">before <math alttext="x=1" class="ltx_Math" display="block"
id="S1.p1.1.m1"><semantics><mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow><annotation
encoding="application/x-tex">x=1</annotation></semantics></math> after</p>
    </article></body></html>
    """
    assert convert(html).markdown == "before\n\n$$\nx=1\n$$\n\nafter"


def test_convert_single_equation_tables_tags_edge_cases_and_regular_table() -> None:
    html = read_fixture("arxiv_single_equation_tables.html")
    md = convert(html).markdown

    # Numbered single equation with trailing punctuation preserved
    assert "$$\ny = Wx + b, \\tag{1}\n$$" in md
    # Unnumbered single equation
    assert "$$\na^2 + b^2 = c^2\n$$" in md
    # Already-present \tag{A.1} is NOT double-tagged with \tag{3}
    assert "$$\nE = mc^2 \\tag{A.1}\n$$" in md
    assert r"\tag{3}" not in md
    # Unsafe braces/backslashes in tag text sanitized cleanly (detected via ltx_tag_equation)
    assert "$$\n\\alpha + \\beta = 1 \\tag{4b}\n$$" in md
    # Tag that becomes empty after sanitization omits \tag{...} completely
    assert "$$\n\\gamma = 0\n$$" in md
    assert r"\tag{}" not in md
    # Pure-text fallback row stays on a single inline line without blank-line splitting
    assert "Subject to: x >= 0 (6)" in md
    # Short prose between math tokens wrapped cleanly in \text{...} with trailing punctuation
    assert "$$\na = b\\;\\text{for all}\\;i \\in \\mathcal{I}. \\tag{8}\n$$" in md
    # Regular non-equation HTML table remains a GFM Markdown table
    assert "| Metric | Value |\n| --- | --- |\n| mIoU | 61.3 |" in md


def test_convert_equation_tables_katex_escaping_notes_prose_delims_and_comments() -> None:
    html = read_fixture("arxiv_equation_tables_katex_notes.html")
    md = convert(html).markdown

    # 1. Active KaTeX text-mode characters escaped in both \text{...} and \tag{...}
    assert (
        "$$\n"
        r"x = y\;\text{with 50\% \& \#1\_a \^{}2} \tag{A\_1 \& 50\% \#2 \^{}x}"
        "\n$$"
    ) in md

    # 2. A footnote in a formula: its reference follows the display block, its definition the
    # reference
    assert (
        "$$\nf(x) = x^2 \\tag{2}\n$$\n\n[^1]\n\n"
        r"[^1]: Here $x \in \mathbb{R}$ is a very long explanatory footnote exceeding "
        r"forty-eight characters in total length."
    ) in md

    # 3. No-math / prose-heavy fallback preserves sibling text cell AND eqno (3)
    assert (
        "Case 1: This is a long prose explanation exceeding forty-eight characters where "
        "$x > 0$ holds everywhere. (3)"
    ) in md

    # 4a. Wrapping $$ ... $$ and $ ... $ delimiters stripped cleanly; internal $$ sanitized
    assert "$$\np + q = r \\tag{4}\n$$" in md
    assert "$$\nm = n \\tag{5}\n$$" in md
    assert "$$\nu + \\$\\$ + v\n$$" in md
    assert "$$$$" not in md

    # 4b. Trailing unescaped % comment puts \tag{...} on a new line so it isn't commented out
    assert "$$\na = b % inline comment\n\\tag{6}\n$$" in md
    # Escaped \% is NOT treated as a comment
    assert "$$\nr = 50\\% \\tag{7}\n$$" in md

    # 5. Deeply nested equation tables render once with outer eqno preserved
    assert md.count("$$\nw = z \\tag{8}\n$$") == 1


def test_convert_equation_row_orders_prose_long_text_and_note_fallbacks() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_equation ltx_eqn_table" id="C1">
        <tr class="ltx_equation ltx_eqn_row"></tr>
        <tr class="ltx_equation ltx_eqn_row">
          <td><math alttext="x = y" display="inline">x=y</math></td>
          <td>where the remaining symbols denote learned projection weights per head</td>
          <td>
            This long explanatory prose clearly exceeds the inline limit whenever
            <math alttext="k" display="inline">k</math> varies.
          </td>
          <td>
            <span class="ltx_note ltx_role_footnote">
              <sup class="ltx_note_mark">1</sup>
              <span class="ltx_note_outer"><span class="ltx_note_content">
                <sup class="ltx_note_mark">1</sup>
                <span class="ltx_note_type">footnote: </span>Row footnote.
              </span></span>
            </span>
          </td>
          <td class="ltx_eqn_eqno">(9)</td>
        </tr>
      </table>
    </article></body></html>
    """
    # Empty row is skipped; display math first, then prose-heavy cell, long text cell, the
    # footnote reference and, after the equation, its definition
    assert convert(html).markdown == (
        "$$\nx = y \\tag{9}\n$$\n\n"
        "This long explanatory prose clearly exceeds the inline limit whenever $k$ varies.\n\n"
        "where the remaining symbols denote learned projection weights per head\n\n"
        "[^1]\n\n"
        "[^1]: Row footnote."
    )


def test_convert_rewrites_paired_inner_dollar_math_delimiters() -> None:
    # Real LaTeXML math from arXiv 2505.03349v1 (CC BY 4.0) and 2405.11943v2 (CC BY 4.0), plus
    # outer-wrapped, adjacent inner `$...$` and algorithm cases.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Total cost <math alttext="\\sum_{j}\\mbox{${\\mathbb{E}}[\\,C_{j}\\,]$}"
        class="ltx_Math" display="inline"></math>, outer-wrapped <math
        alttext="$\\sum_{j}\\mbox{${\\mathbb{E}}[\\,C_{j}\\,]$}$"
        class="ltx_Math" display="inline"></math>, and adjacent <math
        alttext="\\mbox{$a$$b$}" class="ltx_Math" display="inline"></math>.</p>
      <math alttext="\\longmapsto(\\ell,[\\text{the $m$-th order germ of $F$ at $\\ell$}])"
        class="ltx_Math" display="block"></math>
      <table class="ltx_equation ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell"><math
            alttext="\\displaystyle=L_{0}+\\text{terms with $L_{n\\neq 0}$},"
            class="ltx_Math" display="inline"></math></td>
        </tr>
      </tbody></table>
      <div class="ltx_algorithm"><div class="ltx_listing">
        <div class="ltx_listingline"><span class="ltx_tag ltx_tag_listingline">1:</span>return
          <math alttext="\\mbox{$x$}" class="ltx_Math" display="inline"></math></div>
      </div></div>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Total cost $\sum_{j}\mbox{\({\mathbb{E}}[\,C_{j}\,]\)}$, "
        r"outer-wrapped $\sum_{j}\mbox{\({\mathbb{E}}[\,C_{j}\,]\)}$, "
        r"and adjacent $\mbox{\(a\)\(b\)}$."
        "\n\n"
        "$$\n"
        r"\longmapsto(\ell,[\text{the \(m\)-th order germ of \(F\) at \(\ell\)}])"
        "\n$$\n\n"
        "$$\n"
        r"=L_{0}+\text{terms with \(L_{n\neq 0}\)},"
        "\n$$\n\n"
        "```algorithm\n"
        r"1: return $\mbox{\(x\)}$"
        "\n```"
    )


def test_convert_keeps_escaped_and_unpaired_inner_dollars_in_math() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Escaped <math alttext="\\text{costs \\$5 for $x$}"
        class="ltx_Math" display="inline"></math>, adjacent escaped <math
        alttext="\\text{\\$$x$}" class="ltx_Math" display="inline"></math>, unpaired <math
        alttext="\\text{budget $5}" class="ltx_Math" display="inline"></math>, odd <math
        alttext="\\text{$a$ and $5}" class="ltx_Math" display="inline"></math>, and bare <math
        alttext="u + $$ + v" class="ltx_Math" display="inline"></math>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Escaped $\text{costs \$5 for \(x\)}$, "
        r"adjacent escaped $\text{\$\(x\)}$, "
        r"unpaired $\text{budget $5}$, "
        r"odd $\text{$a$ and $5}$, "
        r"and bare $u + \$\$ + v$."
    )


def test_convert_separates_adjacent_inline_math_with_a_space() -> None:
    # LaTeXML can emit two adjacent inline <math> elements with no text between them, including
    # inside bold/italic font spans in table headers (arXiv 2608.02792 #as1_S3.T10). Joining them
    # directly produces `$$` in the middle, which breaks Markdown math parsers.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Direct <math alttext="a" display="inline">a</math><math
        alttext="b" display="inline">b</math>, empty span <math alttext="x"
        display="inline">x</math><span></span><math alttext="y" display="inline">y</math>,
        typewriter <span class="ltx_font_typewriter"><math alttext="u"
        display="inline">u</math><math alttext="v" display="inline">v</math></span>,
        and literal code <code><span>$</span><span>$</span></code>.</p>
      <figure class="ltx_table">
        <table>
          <thead><tr>
            <th>Method</th>
            <th><span class="ltx_text ltx_font_bold ltx_font_italic">Metric<span
              class="ltx_text ltx_font_upright"> <math alttext="\\delta_{1}"
              display="inline">δ1</math><math alttext="\\uparrow"
              display="inline">↑</math></span></span></th>
          </tr></thead>
          <tbody><tr><td>Base</td><td>88.5</td></tr></tbody>
        </table>
        <figcaption><span class="ltx_tag">Table 1:</span> <math alttext="\\alpha"
          display="inline">α</math><math alttext="\\beta" display="inline">β</math></figcaption>
      </figure>
      <ul><li><math alttext="p" display="inline">p</math><math alttext="q"
        display="inline">q</math><span class="ltx_note ltx_role_footnote"><sup
        class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><span class="ltx_tag ltx_tag_note">1</span>Note <math
        alttext="r" display="inline">r</math><math alttext="s"
        display="inline">s</math>.</span></span></span></li></ul>
    </article></body></html>
    """
    md = convert(html).markdown

    assert "Direct $a$ $b$, empty span $x$ $y$, typewriter $u$ $v$, and literal code `$$`." in md
    assert r"| Method | ***Metric* $\delta_{1}$ $\uparrow$** |" in md
    assert r"**Table 1:** $\alpha$ $\beta$" in md
    assert "- $p$ $q$[^1]\n\n[^1]: Note $r$ $s$." in md
    assert "$$" not in md.replace("`$$`", "")


def test_convert_normalizes_latexml_text_artifacts_and_preserves_package_macros() -> None:
    # Real LaTeXML text-expansion artifacts from arXiv 2412.18716v2 (\textquoteright),
    # 2605.01940v1 (\textmu), and 2204.02030 (\lx@sectionsign), plus nested-brace
    # \textsuperscript/\textsubscript; package macros (\mbox, \mathbbm, \mathds, \textsc,
    # \xlongrightarrow, \sslash) stay verbatim.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Quote <math alttext="\\text{Euler\\textquoteright s}"
        display="inline"></math>,
        empty group <math alttext="\\text{it\\textquoteright{} s}" display="inline"></math>,
        prime <math alttext="u\\textquoteright\\in\\mathcal{U}" display="inline"></math>,
        micro <math alttext="\\text{5 \\textmu m}" display="inline"></math>,
        bare micro <math alttext="\\textmu" display="inline"></math>,
        section <math alttext="\\lx@sectionsign" display="inline"></math> 4.3,
        section group <math alttext="\\lx@sectionsign{} 4.3" display="inline"></math>,
        section spaced <math alttext="\\lx@sectionsign 4.3" display="inline"></math>,
        box <math alttext="\\mbox{hello $x$}" display="inline"></math>,
        mbox script <math alttext="\\mbox{10\\textsuperscript{th}}" display="inline"></math>,
        scripts <math alttext="10\\textsuperscript{th} + A\\textsubscript{a {b} \\{c\\}}"
        display="inline"></math>,
        text-box script <math alttext="\\text{10\\textsuperscript{th}}" display="inline"></math>,
        inner-math script <math alttext="\\text{the $10\\textsuperscript{th}$ term}"
        display="inline"></math>,
        and macros <math alttext="\\mathbbm{1} + \\mathds{1}_{\\ell} + \\Delta_{\\textsc{num}}"
        display="inline"></math>.</p>
      <math alttext="X\\xlongrightarrow[g]{\\widetilde{q}_{2}}Y\\sslash G" display="block"></math>
      <math alttext="a % \\textmu ignored&#10;+ \\textmu m" display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Quote $\text{Euler’s}$, "
        r"empty group $\text{it’ s}$, "
        r"prime $u’\in\mathcal{U}$, "
        r"micro $\text{5 µm}$, "
        "bare micro $µ$, "
        "section $§$ 4.3, "
        "section group $§ 4.3$, "
        "section spaced $§4.3$, "
        r"box $\mbox{hello \(x\)}$, "
        r"mbox script $\mbox{10\(^{\text{th}}\)}$, "
        r"scripts $10^{\text{th}} + A_{\text{a {b} \{c\}}}$, "
        r"text-box script $\text{10\(^{\text{th}}\)}$, "
        r"inner-math script $\text{the \(10^{\text{th}}\) term}$, "
        r"and macros $\mathbbm{1} + \mathds{1}_{\ell} + \Delta_{\textsc{num}}$."
        "\n\n"
        "$$\n"
        r"X\xlongrightarrow[g]{\widetilde{q}_{2}}Y\sslash G"
        "\n$$\n\n"
        "$$\n"
        "a % \\textmu ignored\n"
        "+ µm\n"
        "$$"
    )


def test_convert_math_normalization_respects_command_boundaries_escapes_and_physics_macros() -> (
    None
):
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Boundary <math
        alttext="\\textmubar + \\textquoterightx + \\lx@sectionsignfoo + \\lx@sectionsign@x"
        display="inline"></math>,
        spacing <math alttext="e.g.\\@ \\lx@sectionsign" display="inline"></math>,
        linebreak <math alttext="a \\\\textmu b \\\\\\textmu c \\\\\\lx@sectionsign d"
        display="inline"></math>,
        unclosed <math alttext="x\\textsuperscript{unclosed" display="inline"></math>,
        and physics <math
        alttext="\\expectationvalue*{A} + \\innerproduct{x}{y} + \\absolutevalue{z}"
        display="inline"></math>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Boundary $\textmubar + \textquoterightx + \lx@sectionsignfoo + \lx@sectionsign@x$, "
        r"spacing $e.g.\@ §$, "
        r"linebreak $a \\textmu b \\µc \\§d$, "
        r"unclosed $x\textsuperscript{unclosed$, "
        r"and physics $\expectationvalue*{A} + \innerproduct{x}{y} + \absolutevalue{z}$."
    )


def test_convert_normalizes_general_latexml_text_and_lx_symbols_and_left_aligned_pads() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Symbols <math
        alttext="\\text{\\textquoteleft a\\textquoteright\\textendash\\textemdash 90\\textdegree}"
        display="inline"></math> and
        <math alttext="\\text{5\\textpm 1\\texttimes 2}\\;\\lx@paragraphsign\\lx@dagger"
        display="inline"></math>.</p>
      <table class="ltx_equationgroup ltx_eqn_align ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell ltx_eqn_left_padleft"></td>
          <td class="ltx_eqn_cell ltx_align_right"><math alttext="a" display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_align_left"><math
            alttext="= b + c" display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_eqn_left_padright"></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(1)</span></td>
        </tr>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell ltx_eqn_left_padleft"></td>
          <td class="ltx_eqn_cell ltx_align_right"></td>
          <td class="ltx_eqn_cell ltx_align_left"><math alttext="= d" display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_eqn_left_padright"></td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Symbols $\text{‘a’–—90°}$ and $\text{5±1×2}\;¶†$."
        "\n\n"
        "$$\n"
        "\\begin{align*}\n"
        "a & = b + c \\tag{1} \\\\\n"
        " & = d\n"
        "\\end{align*}\n"
        "$$"
    )


def test_convert_strips_empty_optional_alignment_brackets_on_math_environments() -> None:
    # Modeled on arXiv 1911.02727v3 (#A4.E9), 1701.06639v1 (#S3.E3.m1), 2503.11470v1 (#S2.E3.m1),
    # and 2505.03349v1 (#A3.Ex66.m1): LaTeXML emits empty `[]` optional alignment arguments that
    # KaTeX rejects. Strip empty `[]` / `[ ]` on optional-argument alignment environments while
    # preserving non-empty options, comments, escaped backslashes, and content `[...]` in other
    # environments.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Array <math alttext="\\begin{array}[]{ll}a &amp;= b\\end{array}"
        display="inline"></math>,
        spaced <math alttext="\\begin{array} [ ] {c}x\\end{array}" display="inline"></math>,
        tabular <math alttext="\\begin{tabular}[]{l}\\text{if }x\\end{tabular}"
        display="inline"></math>,
        aligned <math alttext="\\begin{aligned}[]a &amp;= b\\end{aligned}"
        display="inline"></math>,
        gathered <math alttext="\\begin{gathered}[]a \\\\ b\\end{gathered}"
        display="inline"></math>,
        alignedat <math alttext="\\begin{alignedat}[]{2}a &amp;= b\\end{alignedat}"
        display="inline"></math>,
        and matrix* <math alttext="\\begin{pmatrix*}[]-1 &amp; 2\\end{pmatrix*}"
        display="inline"></math>.</p>
      <p class="ltx_p">Keep non-empty <math
        alttext="\\begin{array}[t]{ll}a &amp;= b\\end{array} + \\begin{aligned}[b]x\\end{aligned}"
        display="inline"></math> and <math
        alttext="\\begin{pmatrix*}[r]-1\\end{pmatrix*}" display="inline"></math>,
        keep non-opt env <math alttext="\\begin{align*}[] = \\emptyset\\end{align*}"
        display="inline"></math>,
        and keep escaped <math alttext="\\\\begin{array}[]{l}" display="inline"></math>.</p>
      <math alttext="\\begin{array}[]{l} % \\begin{array}[]{l}&#10;x\\textquoteright\\end{array}"
        display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Array $\begin{array}{ll}a &= b\end{array}$, "
        r"spaced $\begin{array} {c}x\end{array}$, "
        r"tabular $\begin{array}{l}\text{if }\text{x}\end{array}$, "
        r"aligned $\begin{aligned}a &= b\end{aligned}$, "
        r"gathered $\begin{gathered}a \\ b\end{gathered}$, "
        r"alignedat $\begin{alignedat}{2}a &= b\end{alignedat}$, "
        r"and matrix* $\begin{pmatrix*}-1 & 2\end{pmatrix*}$."
        "\n\n"
        r"Keep non-empty $\begin{array}[t]{ll}a &= b\end{array} + "
        r"\begin{aligned}[b]x\end{aligned}$ and $\begin{pmatrix*}[r]-1\end{pmatrix*}$, "
        r"keep non-opt env $\begin{align*}[] = \emptyset\end{align*}$, "
        r"and keep escaped $\\begin{array}[]{l}$."
        "\n\n"
        "$$\n"
        "\\begin{array}{l} % \\begin{array}[]{l}\n"
        "x’\\end{array}\n"
        "$$"
    )


def test_convert_strips_tex_vskip_and_hskip_primitives_in_math() -> None:
    # Modeled on arXiv 2201.12329v4 (#S4.E5), 2303.00257v1 (#S3.EGx6), and 2505.05741v2 (#S3.E4):
    # LaTeXML leaks TeX glue-skipping primitives (`\vskip`, `\hskip`) with undelimited dimension
    # arguments into math `alttext`. Strip them while preserving adjacent tokens, command
    # boundaries, comments, escaped backslashes, and non-dimension uses.
    cases_alt = (
        r"p(z_{i})=\begin{cases}\vskip-5.69054ptc_{i,z_{i}}&amp;\text{if }i&gt;0\\"
        "&#10;"
        r"0&amp;\text{otherwise}\end{cases}.\vskip-0.28453pt"
    )
    html = f"""
    <html><body><article class="ltx_document">
      <table class="ltx_equation ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell"><math
            alttext="\\vskip-2.84544pt\\text{{Attn}}(x,y)=x\\cdot y,\\vskip-2.84544pt"
            display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(5)</span></td>
        </tr>
      </tbody></table>
      <table class="ltx_equation ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell"><math alttext="{cases_alt}" display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(6)</span></td>
        </tr>
      </tbody></table>
      <table class="ltx_equation ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell"><math
            alttext="\\hskip-5.0pt\\mathcal{{L}}_{{DRFL}}=\\sum_{{i}}x_{{i}},"
            display="inline"></math></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(4)</span></td>
        </tr>
      </tbody></table>
      <p class="ltx_p">Spaced <math alttext="\\vskip -2.8pt x + \\hskip 1em y"
        display="inline"></math>,
        leading <math alttext="\\hskip 10.0pta_{{0}} = 1" display="inline"></math>,
        interior <math alttext="A_{{\\beta}}\\hskip 28.45274pt\\text{{with}}\\hskip .5cm b"
        display="inline"></math>,
        glue <math alttext="\\vskip 2pt plus 1pt minus 0.5pt a + \\hskip 0pt plus 1fil b"
        display="inline"></math>,
        cmd boundary <math alttext="\\alpha\\hskip-2pt x + \\beta\\hskip-1pt\\gamma"
        display="inline"></math>,
        trailing <math alttext="z \\vskip 1.5mm" display="inline"></math>,
        non-match <math
          alttext="\\vskipfoo + \\hskipbar + \\\\vskip-2pt + \\vskip\\baselineskip"
        display="inline"></math>.</p>
      <math alttext="a % \\vskip-2pt&#10;+ \\hskip +0.5cm b" display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "$$\n"
        r"\text{Attn}(x,y)=x\cdot y, \tag{5}"
        "\n$$\n\n"
        "$$\n"
        r"p(z_{i})=\begin{cases}c_{i,z_{i}}&\text{if }i>0\\"
        "\n"
        r"0&\text{otherwise}\end{cases}. \tag{6}"
        "\n$$\n\n"
        "$$\n"
        r"\mathcal{L}_{DRFL}=\sum_{i}x_{i}, \tag{4}"
        "\n$$\n\n"
        r"Spaced $x + \hspace{1em} y$, "
        r"leading $a_{0} = 1$, "
        r"interior $A_{\beta}\hspace{28.45274pt}\text{with}\hspace{0.5cm} b$, "
        r"glue $a + b$, "
        r"cmd boundary $\alpha x + \beta\gamma$, "
        r"trailing $z$, "
        r"non-match $\vskipfoo + \hskipbar + \\vskip-2pt + \vskip\baselineskip$."
        "\n\n"
        "$$\n"
        "a % \\vskip-2pt\n"
        "+ \\hspace{0.5cm} b\n"
        "$$"
    )


def test_convert_normalizes_tabular_inside_math_to_cases_and_array() -> None:
    # Modeled on arXiv 2211.17192v2 (#S3.SS2.p4.1, #A1.SS5.p3.1) and 2505.03349v1 (#A3.Ex66.m1):
    # LaTeXML preserves text-mode `\begin{tabular}{...}...\end{tabular}` (often with nested
    # `\(...\)` math delimiters) inside MathML `alttext`. Normalize `\left\{\begin{tabular}...
    # \end{tabular}\right.` piecewise definitions to `\begin{cases}...\end{cases}` and other
    # math-mode `tabular` environments to `\begin{array}{...}...\end{array}`.
    piecewise_1 = (
        r"\beta=E_{x\sim q(x)}\left\{\begin{tabular}{@{}p{0.5cm}p{1.8cm}}"
        r"\(1\)&amp;\(q(x)\leq p(x)\)\\ "
        r"\(\frac{p(x)}{q(x)}\)&amp;\(q(x)&gt;p(x)\)\\ "
        r"\end{tabular}\right.=\sum_{x}\min(p(x),q(x))"
    )
    piecewise_2 = (
        r"\alpha=E_{x\sim q(x)}\left\{\begin{tabular}{@{}p{0.5cm}p{2cm}}"
        r"\(1\)&amp;\(lq(x)\leq p(x)\)\\ "
        r"\(\frac{p(x)}{lq(x)}\)&amp;\(lq(x)&gt;p(x)\)\\ "
        r"\end{tabular}\right."
    )
    text_box_tabular = (
        r"\begin{tabular}[]{l}\text{if \(h^{\prime}\in\{2,\dots,\gamma-1\}\),}\\"
        "&#10;"
        r"\text{s.t.\ \(p_{G_{h^{\prime}}}\leq C^{+}_{i}(h)\)}\end{tabular}"
    )
    mixed_cases = (
        r"\left\{\begin{tabular}{ll}\(1\) &amp; if \(x &gt; 0\) \\ "
        r"\(0\) &amp; otherwise \\ \end{tabular}\right."
    )
    colspec_array = (
        r"\begin{tabular}[t]{@{}m{1cm}|*{2}{p{1cm}}}"
        r"\(a\) &amp; \(b\) &amp; \(c\) \\ \hline \(1\) &amp; \(2\) &amp; \(3\)\end{tabular}"
    )
    three_col_left = r"\left\{\begin{tabular}{lll}\(a\) &amp; \(b\) &amp; \(c\)\end{tabular}\right."
    both_braces = r"\left\{\begin{tabular}{ll}\(a\) &amp; \(b\)\end{tabular}\right\}"
    dollar_cases = (
        r"\left\{\begin{tabular}{ll}$1$ &amp; $x&gt;0$ \\ $0$ &amp; otherwise\end{tabular}\right."
    )
    guards = r"a % \begin{tabular}{l}x\end{tabular}&#10;+ \\begin{tabular}{l}y\end{tabular}"

    html = f"""
    <html><body><article class="ltx_document">
      <p class="ltx_p">One <math alttext="{piecewise_1}" display="inline"></math> and
        two <math alttext="{piecewise_2}" display="inline"></math>.</p>
      <math alttext="{text_box_tabular}" display="block"></math>
      <p class="ltx_p">Mixed <math alttext="{mixed_cases}" display="inline"></math>,
        dollar <math alttext="{dollar_cases}" display="inline"></math>,
        array <math alttext="{colspec_array}" display="inline"></math>,
        three-col <math alttext="{three_col_left}" display="inline"></math>,
        both-braces <math alttext="{both_braces}" display="inline"></math>,
        unclosed <math alttext="\\begin{{tabular}}{{l}}x" display="inline"></math>.</p>
      <math alttext="{guards}" display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"One $\beta=E_{x\sim q(x)}\begin{cases}1&q(x)\leq p(x)\\ "
        r"\frac{p(x)}{q(x)}&q(x)>p(x)\end{cases}=\sum_{x}\min(p(x),q(x))$ and "
        r"two $\alpha=E_{x\sim q(x)}\begin{cases}1&lq(x)\leq p(x)\\ "
        r"\frac{p(x)}{lq(x)}&lq(x)>p(x)\end{cases}$."
        "\n\n"
        "$$\n"
        r"\begin{array}{l}\text{if \(h^{\prime}\in\{2,\dots,\gamma-1\}\),}\\"
        "\n"
        r"\text{s.t.\ \(p_{G_{h^{\prime}}}\leq C^{+}_{i}(h)\)}\end{array}"
        "\n$$\n\n"
        r"Mixed $\begin{cases}1 & \text{if }x > 0 \\ 0 & \text{otherwise}\end{cases}$, "
        r"dollar $\begin{cases}1 & x>0 \\ 0 & \text{otherwise}\end{cases}$, "
        r"array $\begin{array}[t]{l|ll}a & b & c \\ \hline 1 & 2 & 3\end{array}$, "
        r"three-col $\left\{\begin{array}{lll}a & b & c\end{array}\right.$, "
        r"both-braces $\left\{\begin{array}{ll}a & b\end{array}\right\}$, "
        r"unclosed $\begin{tabular}{l}x$."
        "\n\n"
        "$$\n"
        "a % \\begin{tabular}{l}x\\end{tabular}\n"
        r"+ \\begin{tabular}{l}y\end{tabular}"
        "\n$$"
    )


def test_convert_strips_inpgf_ignorespaces_and_normalizes_tabular_star_x_and_booktabs() -> None:
    star = r"\left\{\begin{tabular*}{\linewidth}{ll}\(1\)&\(x>0\)\\\end{tabular*}\right."
    tabularx = (
        r"\begin{tabularx}{\textwidth}{lX}"
        r"\toprule \(a\) & note \\ \midrule \(b\) & text \\ \bottomrule\end{tabularx}"
    )
    ruled = r"\left\{\begin{tabular}{ll}\toprule \(1\) & \(x>0\) \\ \bottomrule\end{tabular}\right."
    html = (
        '<html><body><article class="ltx_document">'
        r'<p>PGF math <math alttext="{\lx@inpgf@ignorespaces\alpha_{1}}" display="inline"></math>'
        r' and inline <math alttext="\sum\lx@inpgf@ignorespaces x" display="inline"></math>.</p>'
        f'<p>Star <math alttext="{star}" display="inline"></math>, '
        f'tabularx <math alttext="{tabularx}" display="inline"></math>, '
        f'ruled cases <math alttext="{ruled}" display="inline"></math>.</p>'
        "</article></body></html>"
    )
    assert convert(html).markdown == (
        r"PGF math ${\alpha_{1}}$ and inline $\sum x$."
        "\n\n"
        r"Star $\begin{cases}1&x>0\end{cases}$, "
        r"tabularx $\begin{array}{ll}\hline a & \text{note} \\ \hline b & \text{text} \\ "
        r"\hline\end{array}$, "
        r"ruled cases $\left\{\begin{array}{ll}\hline 1 & x>0 \\ \hline\end{array}\right.$."
    )
