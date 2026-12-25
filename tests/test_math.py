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


def test_convert_display_math_inside_a_paragraph_keeps_its_fences() -> None:
    html = """
    <html><body><article class="ltx_document">
<p class="ltx_p" id="S1.p1.1">before <math alttext="x=1" class="ltx_Math" display="block"
id="S1.p1.1.m1"><semantics><mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow><annotation
encoding="application/x-tex">x=1</annotation></semantics></math> after</p>
    </article></body></html>
    """
    assert convert(html).markdown == "before\n\n$$\nx=1\n$$\n\nafter"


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
        r"and matrix\* $\begin{pmatrix*}-1 & 2\end{pmatrix*}$."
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


def test_convert_normalizes_xcolor_model_specs_in_math() -> None:
    # Modeled on arXiv 2603.04892 (#S5.T1, #S5.T3, #S5.T4): LaTeXML emits xcolor `[model]{spec}`
    # syntax inside math (including inside `\textbf{...}`), which KaTeX rejects. Normalize standard
    # xcolor models to `#rrggbb` across color commands and strip unparseable specs safely.
    models_alt = r"{\color[rgb]{.5, 0, 1}a} + {\color[RGB]{255,128,0}b} + {\color[HTML]{1A2b3C}c}"
    more_alt = r"{\color[html]{#ABCDEF}d} + {\color[gray]{0.5}e} + {\color[Gray]{15}f}"
    cmds_alt = (
        r"\textcolor[RGB]{0,128,255}{x + y} + "
        r"\textcolor[HTML]{FF0000}{\text{Euler\textquoteright s}}"
    )
    boxes_alt = r"\colorbox[gray]{0.9}{note\textquoteright s} + \fcolorbox[rgb]{1,0,0}{0,0,1}{A}"
    two_model_alt = r"\fcolorbox[RGB]{255,0,0}[HTML]{00FF00}{B} + \fcolorbox{red}[gray]{0.5}{C}"
    fallback_alt = (
        r"{\color[named]{BrickRed} x} + \alpha\color[rgb]{1.5,0,0}y + "
        r"\text{hi\color[rgb]{bad} there} + {\color[wave]{500}w}"
    )
    body_fallback_alt = (
        r"\textcolor[named]{ForestGreen}{a + b} + \alpha\textcolor[rgb]{bad}{x} + "
        r"\colorbox[wave]{500}{hi}"
    )
    untouched_alt = (
        r"{\color{red}x} + {\color{#668c66}y} + \textcolor{blue}{z} + "
        r"\colorbox{yellow}{a} + \fcolorbox{red}{yellow}{b}"
    )
    guards_alt = r"\colorfoo[rgb]{1,0,0} + \textcolorbar[rgb]{1,0,0}{x} + \\color[rgb]{1,0,0}"
    html = f"""
    <html><body><article class="ltx_document">
      <p class="ltx_p">Delta 23.47<math
        alttext="{{}}_{{{{\\textbf{{{{\\color[rgb]{{0.4,0.55,0.4}}+6.17}}}}}}}}"
        display="inline"></math>,
        models <math alttext="{models_alt}" display="inline"></math>,
        more <math alttext="{more_alt}" display="inline"></math>,
        cmyk <math
        alttext="{{\\color[cmyk]{{0.2,0.4,0.6,0.5}}g}} + {{\\color[cmy]{{0,0.5,1}}h}}"
        display="inline"></math>,
        hsb <math
        alttext="{{\\color[hsb]{{0,1,1}}i}} + {{\\color[HSB]{{80,240,240}}j}}"
        display="inline"></math>.</p>
      <p class="ltx_p">Commands <math alttext="{cmds_alt}" display="inline"></math>,
        mathcolor <math alttext="\\mathcolor[rgb]{{1,0,0}}{{z}}" display="inline"></math>,
        boxes <math alttext="{boxes_alt}" display="inline"></math>,
        two-model <math alttext="{two_model_alt}" display="inline"></math>.</p>
      <p class="ltx_p">Fallbacks <math alttext="{fallback_alt}" display="inline"></math>,
        body fallbacks <math alttext="{body_fallback_alt}" display="inline"></math>,
        fbox fallbacks <math
        alttext="\\fcolorbox[rgb]{{bad}}{{0,0,1}}{{P}} + \\fcolorbox{{red}}[rgb]{{1,2,3}}{{Q}}"
        display="inline"></math>.</p>
      <p class="ltx_p">Untouched <math alttext="{untouched_alt}" display="inline"></math>,
        guards <math alttext="{guards_alt}" display="inline"></math>.</p>
      <math alttext="a % \\color[rgb]{{1,0,0}}&#10;+ {{\\color[rgb]{{0,1,0}}b}}"
        display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"Delta 23.47${}_{{\textbf{{\color{#668c66}+6.17}}}}$, "
        r"models ${\color{#8000ff}a} + {\color{#ff8000}b} + {\color{#1a2b3c}c}$, "
        r"more ${\color{#abcdef}d} + {\color{#808080}e} + {\color{#ffffff}f}$, "
        r"cmyk ${\color{#664d33}g} + {\color{#ff8000}h}$, "
        r"hsb ${\color{#ff0000}i} + {\color{#00ff00}j}$."
        "\n\n"
        r"Commands $\textcolor{#0080ff}{x + y} + \textcolor{#ff0000}{\text{Euler’s}}$, "
        r"mathcolor $\textcolor{#ff0000}{z}$, "
        r"boxes $\colorbox{#e6e6e6}{note’s} + \fcolorbox{#ff0000}{#0000ff}{A}$, "
        r"two-model $\fcolorbox{#ff0000}{#00ff00}{B} + \fcolorbox{red}{#808080}{C}$."
        "\n\n"
        r"Fallbacks ${x} + \alpha y + \text{hi there} + {w}$, "
        r"body fallbacks $a + b + \alpha x + hi$, "
        r"fbox fallbacks $P + Q$."
        "\n\n"
        r"Untouched ${\color{red}x} + {\color{#668c66}y} + \textcolor{blue}{z} "
        r"+ \colorbox{yellow}{a} + \fcolorbox{red}{yellow}{b}$, "
        r"guards $\colorfoo[rgb]{1,0,0} + \textcolorbar[rgb]{1,0,0}{x} + \\color[rgb]{1,0,0}$."
        "\n\n"
        "$$\n"
        "a % \\color[rgb]{1,0,0}\n"
        "+ {\\color{#00ff00}b}\n"
        "$$"
    )


def test_convert_strips_tex_pagecolor_penalty_and_break_primitives_in_math() -> None:
    # Modeled on arXiv 2212.02437 (#algorithm1, #S6.T4, #S6.SS1.SSS0.Px5.p1.1) and 2512.17369v3
    # (#S1.E6, #S2.E9): LaTeXML leaks TeX page-color, penalty, and break/paragraph-mode primitives
    # into math `alttext`, which KaTeX rejects as unknown macros.
    algo1 = r"S\leftarrow\hbox{\pagecolor{rosewater}EXTRACT\_WORD\_NGRAMS\_WITH\_COUNTS}(x)"
    algo2 = r"Score[i]\leftarrow\hbox{\pagecolor{cream}NGRAM\_OVERLAP\_SCORE}(S,Q[i])"
    pagecolor_more = (
        r"{\pagecolor[rgb]{1,0.9,0.8}a} + \nopagecolor b + "
        r"\alpha\pagecolor{yellow}x + \text{hi\pagecolor{cream} there}"
    )
    penalty_nums = (
        r"\penalty10000 x + \penalty 10000 y + \penalty -10000 z + "
        r"\penalty\@M w + \alpha\penalty10000 u + \alpha\penalty10000\beta"
    )
    penalty_spaces = (
        r"h_{\penalty\ \tau}^{\mu} + h_{\nu}^{\penalty\ \lambda} + "
        r"\text{Fig.\penalty\ 2} + a \penalty\ b + x\penalty\ "
    )
    penalty_lb = r"a\penalty\\ b"
    breaks = (
        r"a\nobreak + \leavevmode b + \noindent\indent c\unskip + \ignorespaces d + "
        r"e \linebreak[4] + f \nolinebreak[2] + g \pagebreak + h \nopagebreak[0]"
    )
    guards = (
        r"a + \allowbreak b + \penaltyfoo + \pagecolorfoo{x} + \nobreakfoo + "
        r"\\penalty 10000 + \\pagecolor{red}"
    )
    html = f"""
    <html><body><article class="ltx_document">
      <div class="ltx_algorithm"><div class="ltx_listing">
        <div class="ltx_listingline"><span class="ltx_tag ltx_tag_listingline">1:</span><math
          alttext="{algo1}" display="inline"></math></div>
        <div class="ltx_listingline"><span class="ltx_tag ltx_tag_listingline">2:</span><math
          alttext="{algo2}" display="inline"></math></div>
      </div></div>
      <p class="ltx_p">0.837 <math alttext="\\pm\\penalty\\ 0.015" display="inline"></math>
        and extremely low Bleu score of <math alttext="\\penalty\\ 1" display="inline"></math>.</p>
      <p class="ltx_p">Pagecolor <math alttext="{pagecolor_more}" display="inline"></math>,
        penalties <math alttext="{penalty_nums}" display="inline"></math>,
        blank penalty <math alttext="{penalty_spaces}" display="inline"></math>,
        linebreak <math alttext="{penalty_lb}" display="inline"></math>.</p>
      <p class="ltx_p">Breaks <math alttext="{breaks}" display="inline"></math>,
        guards <math alttext="{guards}" display="inline"></math>.</p>
      <math alttext="a % \\penalty 10000 \\pagecolor{{red}}&#10;+ \\penalty\\ b"
        display="block"></math>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "```algorithm\n"
        r"1: $S\leftarrow\hbox{EXTRACT\_WORD\_NGRAMS\_WITH\_COUNTS}(x)$"
        "\n"
        r"2: $Score[i]\leftarrow\hbox{NGRAM\_OVERLAP\_SCORE}(S,Q[i])$"
        "\n```\n\n"
        r"0.837 $\pm 0.015$ and extremely low Bleu score of $1$."
        "\n\n"
        r"Pagecolor ${a} + b + \alpha x + \text{hi there}$, "
        r"penalties $x + y + z + w + \alpha u + \alpha\beta$, "
        r"blank penalty $h_{\tau}^{\mu} + h_{\nu}^{\lambda} + \text{Fig. 2} + a b + x$, "
        r"linebreak $a\\ b$."
        "\n\n"
        r"Breaks $a + b + c + d + e + f + g + h$, "
        r"guards $a + \allowbreak b + \penaltyfoo + \pagecolorfoo{x} + \nobreakfoo + "
        r"\\penalty 10000 + \\pagecolor{red}$."
        "\n\n"
        "$$\n"
        "a % \\penalty 10000 \\pagecolor{red}\n"
        "+ b\n"
        "$$"
    )
