import base64

import pytest

from paper_parser import convert


def test_convert_listing_uses_source_embedded_in_listing_data_link() -> None:
    # Trimmed from arXiv 2308.12950v3 (#A12.F20.5): the base64 source sits on an <a> inside
    # div.ltx_listing_data; the listing lines show the quotes typeset as curly quotes.
    source = (
        "    if re.match(r'^(\\\\d+)$', host) is not None:\n        return (\"0.0.0.0\", int(host))"
    )
    encoded = base64.b64encode(source.encode("utf-8")).decode("ascii")
    html = f"""
    <html><body><article class="ltx_document">
<div class="ltx_listing ltx_figure_panel ltx_lst_language_python ltx_lstlisting ltx_listing" \
id="A12.F20.5"><div class="ltx_listing_data"><a download="" \
href="data:text/plain;base64,{encoded}">⬇</a></div>
<div class="ltx_listingline" id="lstnumberx88"><span class="ltx_text ltx_lst_space"> </span><span \
class="ltx_text ltx_lst_keyword ltx_font_bold">if</span><span class="ltx_text ltx_lst_space"> \
</span><span class="ltx_text ltx_lst_identifier">re</span>.<span class="ltx_text \
ltx_lst_identifier">match</span>(<span class="ltx_text ltx_lst_string">r’^(\\\\d+)$’</span>,<span \
class="ltx_text ltx_lst_space"> </span><span class="ltx_text ltx_lst_identifier">host</span>)<span \
class="ltx_text ltx_lst_space"> </span><span class="ltx_text ltx_lst_keyword ltx_font_bold">is\
</span><span class="ltx_text ltx_lst_space"> </span><span class="ltx_text ltx_lst_keyword \
ltx_font_bold">not</span><span class="ltx_text ltx_lst_space"> </span><span class="ltx_text \
ltx_lst_identifier">None</span>:
</div>
<div class="ltx_listingline" id="lstnumberx89"><span class="ltx_text ltx_lst_space"> </span><span \
class="ltx_text ltx_lst_keyword ltx_font_bold">return</span><span class="ltx_text \
ltx_lst_space"> </span>(<span class="ltx_text ltx_lst_string">"0.0.0.0"</span>,<span \
class="ltx_text ltx_lst_space"> </span><span class="ltx_text ltx_lst_keyword ltx_lst_keywords2 \
ltx_font_bold">int</span>(<span class="ltx_text ltx_lst_identifier">host</span>))
</div>
</div>
    </article></body></html>
    """
    assert convert(html).markdown == f"```python\n{source}\n```"


@pytest.mark.parametrize(
    ("language", "info_string"),
    [("bash", "bash"), ("Bash", "bash"), ("lean", "lean"), ("C++", "cpp"), ("Python", "python")],
)
def test_convert_listing_info_string_comes_from_latexml_language_class(
    language: str, info_string: str
) -> None:
    # Trimmed from arXiv 2308.12950v3 (#S1.F1.4); LaTeXML keeps the author's spelling of the
    # language name (2401.11627v2 has ltx_lst_language_Python).
    source = 'find . -maxdepth 1 -type f -mtime -30 -name "*.txt"'
    encoded = base64.b64encode(source.encode("utf-8")).decode("ascii")
    html = f"""
    <html><body><article class="ltx_document">
<div class="ltx_listing ltx_figure_panel ltx_lst_language_{language} ltx_lstlisting ltx_listing" \
id="S1.F1.4"><div class="ltx_listing_data"><a download="" \
href="data:text/plain;base64,{encoded}">⬇</a></div>
<div class="ltx_listingline" id="lstnumberx1"><span class="ltx_text ltx_lst_identifier">find</span>\
<span class="ltx_text ltx_lst_space"> </span>. -maxdepth 1 -type f -mtime -30 -name <span \
class="ltx_text ltx_lst_string">"*.txt"</span>
</div>
</div>
    </article></body></html>
    """
    assert convert(html).markdown == f"```{info_string}\n{source}\n```"


def test_convert_listings_base64_fallback_algorithms_and_dynamic_fences() -> None:
    py_code = "def forward(x):\n    # contains ``` triple backticks\n    return x * 2\n"
    encoded_py = base64.b64encode(py_code.encode("utf-8")).decode("ascii")

    html = f"""
    <html><body><article class="ltx_document">
      <div class="ltx_listing ltx_lst_language_python">
        <a class="ltx_listing_data" href="data:text/plain;charset=utf-8;base64,{encoded_py}">
          raw
        </a>
        <div class="ltx_listingline">stale fallback text</div>
      </div>
      <div class="ltx_lstlisting ltx_lst_language_c++">
        <div class="ltx_listingline">#include &lt;vector&gt;</div>
        <div class="ltx_listingline">std::vector&lt;int&gt; v;</div>
      </div>
      <figure class="ltx_float ltx_algorithm">
        <figcaption class="ltx_caption">Algorithm 1: First Match</figcaption>
        <div class="ltx_listing">
          <div class="ltx_listingline">Input: List S</div>
          <div class="ltx_listingline">for s in S do return s</div>
        </div>
      </figure>
    </article></body></html>
    """
    md = convert(html).markdown

    # Dynamic 4-backtick fence because code contains ```
    assert "````python\n" in md
    assert "def forward(x):" in md
    assert "stale fallback text" not in md
    assert "\n````" in md

    # C++ fallback via ltx_listingline
    assert "```cpp\n#include <vector>\nstd::vector<int> v;\n```" in md

    # Algorithm caption + algorithm code fence
    assert "**Algorithm 1:** First Match" in md
    assert "```algorithm\nInput: List S\nfor s in S do return s\n```" in md


def test_convert_algorithm_lines_keep_each_formula_once_as_latex() -> None:
    # LaTeXML layout: every line div opens with source-indentation whitespace, and each <math>
    # carries both MathML glyphs and a TeX annotation.
    html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_float ltx_float_algorithm">
        <figcaption class="ltx_caption">Algorithm 1: Running Total</figcaption>
        <div class="ltx_listing">
          <div class="ltx_listingline">
            <span class="ltx_text">Input: Step Count </span><math alttext="n"><semantics>
            <mi>n</mi><annotation encoding="application/x-tex">n</annotation></semantics>
            </math><span class="ltx_text">, Weights </span><math
            alttext="\\mathbf{W}\\in\\mathbb{R}^{n\\times 2}">
            <semantics><mrow><mi>𝐖</mi><mo>∈</mo><msup><mi>ℝ</mi><mrow><mi>n</mi><mo>×</mo>
            <mn>2</mn></mrow></msup></mrow><annotation encoding="application/x-tex">
            \\mathbf{W}\\in\\mathbb{R}^{n\\times 2}</annotation></semantics></math>
          </div>
          <div class="ltx_listingline">
            <span class="ltx_text">total := [ costs[</span><math><semantics><mn>0</mn>
            <annotation encoding="application/x-tex">0</annotation></semantics></math><span
            class="ltx_text">] ]</span>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    md = convert(html).markdown

    assert (
        "```algorithm\n"
        "Input: Step Count $n$, Weights $\\mathbf{W}\\in\\mathbb{R}^{n\\times 2}$\n"
        "total := [ costs[$0$] ]\n"
        "```"
    ) in md
    assert "𝐖" not in md
    assert "ℝ" not in md


def test_convert_algorithm_lines_put_number_indent_and_text_on_one_line() -> None:
    # Trimmed from arXiv 2401.11627v2 (#alg1.3): the line number tag is followed by source
    # indentation, then one em space per nesting level and an en space; a long line wraps in the
    # HTML source.
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_float ltx_float_algorithm ltx_framed ltx_framed_top" id="alg1">
<figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_float"><span class="ltx_text \
ltx_font_bold" id="alg1.2">Algorithm 1</span> </span> Certifying BNNs using PIE</figcaption>
<div class="ltx_listing ltx_framed ltx_framed_topbottom ltx_listing" id="alg1.3">
<div class="ltx_listingline" id="alg1.l1">
<span class="ltx_tag ltx_tag_listingline">1:</span>

            \u2002<span class="ltx_text ltx_font_bold" id="alg1.l1.1">Input:</span> BNN <math \
alttext="f_{{\\mathbf{w}}}" class="ltx_Math" display="inline" id="alg1.l1.m1"></math>,
number of samples <math alttext="s\\in\\mathbb{N}" class="ltx_Math" display="inline" \
id="alg1.l1.m4"></math>,
and scaling factor <math alttext="\\lambda&gt;0" class="ltx_Math" display="inline" \
id="alg1.l1.m5"></math>.

</div>
<div class="ltx_listingline" id="alg1.l4">
<span class="ltx_tag ltx_tag_listingline">4:</span>

            \u2002<span class="ltx_text ltx_font_bold" id="alg1.l4.1">for</span> <math \
alttext="i\\leftarrow 1" class="ltx_Math" display="inline" id="alg1.l4.m1"></math> to <math \
alttext="s" class="ltx_Math" display="inline" id="alg1.l4.m2"></math> <span class="ltx_text \
ltx_font_bold" id="alg1.l4.2">do</span>
</div>
<div class="ltx_listingline" id="alg1.l8">
<span class="ltx_tag ltx_tag_listingline">8:</span>

            \u2003\u2002<span class="ltx_text ltx_font_bold" id="alg1.l8.1">while</span> <math \
alttext="j\\leq s" class="ltx_Math" display="inline" id="alg1.l8.m1"></math> <span \
class="ltx_text ltx_font_bold" id="alg1.l8.2">do</span>
</div>
<div class="ltx_listingline" id="alg1.l10">
<span class="ltx_tag ltx_tag_listingline">10:</span>

            \u2003\u2003\u2002<math alttext="j=j+1" class="ltx_Math" display="inline" \
id="alg1.l10.m1"></math>
</div>
<div class="ltx_listingline" id="alg1.l11">
<span class="ltx_tag ltx_tag_listingline">11:</span>

            \u2003\u2002<span class="ltx_text ltx_font_bold" id="alg1.l11.1">end</span> <span \
class="ltx_text ltx_font_bold" id="alg1.l11.2">while</span>
</div>
<div class="ltx_listingline" id="alg1.l13">
<span class="ltx_tag ltx_tag_listingline">13:</span>

            \u2002<span class="ltx_text ltx_font_bold" id="alg1.l13.1">end</span> <span \
class="ltx_text ltx_font_bold" id="alg1.l13.2">for</span>
</div>
</div>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "**Algorithm 1** Certifying BNNs using PIE\n\n"
        "```algorithm\n"
        "1: Input: BNN $f_{{\\mathbf{w}}}$, number of samples $s\\in\\mathbb{N}$, "
        "and scaling factor $\\lambda>0$.\n"
        "4: for $i\\leftarrow 1$ to $s$ do\n"
        "8:   while $j\\leq s$ do\n"
        "10:     $j=j+1$\n"
        "11:   end while\n"
        "13: end for\n"
        "```"
    )


def test_convert_algorithm_line_math_drops_leading_displaystyle() -> None:
    # Trimmed from arXiv 2401.11627v2 (#alg2.l9).
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_float ltx_float_algorithm ltx_framed ltx_framed_top" id="alg2">
<div class="ltx_listing ltx_framed ltx_framed_topbottom ltx_listing" id="alg2.3">
<div class="ltx_listingline" id="alg2.l9">
<span class="ltx_tag ltx_tag_listingline">9:</span>

            \u2003\u2002<math alttext="\\displaystyle\\bm{v}^{+}=\\lambda\\bm{\\sigma}" \
class="ltx_Math" display="inline" id="alg2.l9.m1"></math>
</div>
</div>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == "```algorithm\n9:   $\\bm{v}^{+}=\\lambda\\bm{\\sigma}$\n```"


def test_convert_listing_in_an_algorithm_float_gets_the_algorithm_info_string() -> None:
    # No line reads as pseudo-code (no Input:, no for ... do); the listing sits directly in an
    # algorithm float, as in arXiv 2401.11627v2 (#alg2). The text is invented.
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_float ltx_float_algorithm ltx_framed ltx_framed_top" id="alg2">
<div class="ltx_listing ltx_framed ltx_framed_topbottom ltx_listing" id="alg2.3">
<div class="ltx_listingline" id="alg2.l1">
<span class="ltx_tag ltx_tag_listingline">1:</span>

             Sort the bins by size
</div>
<div class="ltx_listingline" id="alg2.l2">
<span class="ltx_tag ltx_tag_listingline">2:</span>

             <span class="ltx_text ltx_font_bold">return</span> the first bin
</div>
</div>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "```algorithm\n1: Sort the bins by size\n2: return the first bin\n```"
    )


def test_convert_algorithm_skips_empty_lines() -> None:
    # The markup follows arXiv 2401.11627v2 (#alg1), with an empty line div added between two
    # steps; the text is invented.
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_float ltx_float_algorithm ltx_framed ltx_framed_top" id="alg1">
<div class="ltx_listing ltx_framed ltx_framed_topbottom ltx_listing" id="alg1.3">
<div class="ltx_listingline" id="alg1.l1">
<span class="ltx_tag ltx_tag_listingline">1:</span>

             <span class="ltx_text ltx_font_bold">Input:</span> List S
</div>
<div class="ltx_listingline" id="alg1.l2">

</div>
<div class="ltx_listingline" id="alg1.l3">
<span class="ltx_tag ltx_tag_listingline">2:</span>

             <span class="ltx_text ltx_font_bold">return</span> S
</div>
</div>
</figure>
    </article></body></html>
    """
    assert convert(html).markdown == "```algorithm\n1: Input: List S\n2: return S\n```"


def test_convert_unnumbered_algorithm_lines_get_only_the_indent() -> None:
    # The indent sits in a text span, with a hair or six-per-em space after the en space; a wrapped
    # line keeps the em spaces of its continuation in the middle. The structure follows arXiv
    # 2205.07459v1 (#alg1); the text is invented.
    html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_float ltx_float_algorithm">
        <figcaption class="ltx_caption">Algorithm 1: Sorting by Halves</figcaption>
        <div class="ltx_listing">
<div class="ltx_listingline">
<span class="ltx_text">\u2002\u200a</span><span class="ltx_text ltx_font_bold">Input:</span><span \
class="ltx_text"> Pile Count, \u2003\u2003\u2003Bin Labels</span>
</div>
<div class="ltx_listingline">
<span class="ltx_text">\u2003\u2002\u2006k := 1\u2003# first bin</span>
</div>
        </div>
      </figure>
    </article></body></html>
    """
    md = convert(html).markdown

    assert "```algorithm\nInput: Pile Count, Bin Labels\n  k := 1 # first bin\n```" in md


def test_convert_listing_data_label_falls_back_to_listing_lines() -> None:
    # Anchor label like "code" / "view" / "data" must not decode as binary garbage;
    # falls back cleanly to ltx_listingline
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_listing">
        <a class="ltx_listing_data">code</a>
        <div class="ltx_listingline">def clean_fallback(x):</div>
        <div class="ltx_listingline">    return x + 1</div>
      </div>
      <div class="ltx_listing">
        <span class="ltx_listing_data">data</span>
        <div class="ltx_listingline">int y = 42;</div>
      </div>
    </article></body></html>
    """
    parsed = convert(html).markdown
    assert "```\ndef clean_fallback(x):\n    return x + 1\n```" in parsed
    assert "int y = 42;" in parsed
    assert "\ufffd" not in parsed


def test_convert_listing_line_shortens_a_midline_em_space_run_to_one_space() -> None:
    # A code listing without embedded source takes its lines from ltx_listingline, where a run of
    # em spaces inside a line, the indent of a continuation whose line break LaTeXML dropped,
    # becomes one space. The text is invented.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_listing">
        <div class="ltx_listingline">width = 3,\u2003\u2003\u2003height = 4</div>
      </div>
    </article></body></html>
    """
    assert convert(html).markdown == "```\nwidth = 3, height = 4\n```"


def test_convert_leaves_unannotated_listings_without_guessed_language() -> None:
    # Listings without a LaTeXML language or algorithm class emit a bare code fence rather than
    # guessing from code keywords (which mislabels Java/TS/BibTeX/shell snippets).
    shell_source = 'for f in $FILES; do\n  echo "$f"\ndone'
    encoded_shell = base64.b64encode(shell_source.encode("utf-8")).decode("ascii")
    bibtex_source = "@article{key2024,\n  title={Paper}\n}"
    encoded_bibtex = base64.b64encode(bibtex_source.encode("utf-8")).decode("ascii")
    html = f"""
    <html><body><article class="ltx_document">
      <div class="ltx_listing ltx_lstlisting">
        <div class="ltx_listing_data"><a href="data:text/plain;base64,{encoded_shell}">⬇</a></div>
        <div class="ltx_listingline">for f in $FILES; do</div>
      </div>
      <div class="ltx_listing ltx_lstlisting">
        <div class="ltx_listing_data"><a href="data:text/plain;base64,{encoded_bibtex}">⬇</a></div>
      </div>
      <div class="ltx_listing">
        <div class="ltx_listingline">Input: Graph G</div>
        <div class="ltx_listingline">for v in G do visit(v)</div>
      </div>
      <div class="ltx_listing">
        <div class="ltx_listingline">import java.util.List;</div>
        <div class="ltx_listingline">#include &lt;vector&gt;</div>
      </div>
    </article></body></html>
    """
    assert convert(html).markdown == (
        f"```\n{shell_source}\n```\n\n"
        f"```\n{bibtex_source}\n```\n\n"
        "```\nInput: Graph G\nfor v in G do visit(v)\n```\n\n"
        "```\nimport java.util.List;\n#include <vector>\n```"
    )


def test_convert_renders_listings_and_pre_inside_list_items_as_indented_code_blocks() -> None:
    # Trimmed from arXiv 2409.00921v1 (#S2.I4.i1, #S2.I4.i2, CC BY 4.0): a list item holding a
    # label paragraph and an ltx_listing with embedded base64 source must render as an indented
    # fenced code block rather than leaking the download icon and shattering inline backticks.
    sketch = "let List.length: [(String, Bool)] -> Int =\n  fun xs -> ?? end in"
    encoded = base64.b64encode(sketch.encode("utf-8")).decode("ascii")
    html = f"""
    <html><body><article class="ltx_document">
      <ul class="ltx_itemize">
        <li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span>
          <div class="ltx_para">
            <p class="ltx_p"><span class="ltx_text ltx_font_bold">Sketch</span></p>
            <div class="ltx_listing ltx_lst_language_caml ltx_lstlisting">
              <div class="ltx_listing_data"><a href="data:text/plain;base64,{encoded}">⬇</a></div>
              <div class="ltx_listingline"><span
                class="ltx_text ltx_lst_keyword ltx_font_typewriter ltx_font_bold">let</span></div>
            </div>
          </div>
        </li>
        <li class="ltx_item"><span class="ltx_tag ltx_tag_item">(a)</span>
          <pre>echo hi</pre>
        </li>
      </ul>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "- **Sketch**\n\n"
        "  ```caml\n"
        "  let List.length: [(String, Bool)] -> Int =\n"
        "    fun xs -> ?? end in\n"
        "  ```\n"
        "- (a)\n\n"
        "  ```\n"
        "  echo hi\n"
        "  ```"
    )


def test_convert_listing_falls_back_to_plain_text_excluding_caption_and_data_div() -> None:
    html = (
        '<html><body><article class="ltx_document">'
        '<div class="ltx_listing ltx_lst_language_python">'
        '<figcaption class="ltx_caption"><span class="ltx_tag">Listing 1:</span> Demo</figcaption>'
        '<div class="ltx_listing_data">⬇</div>'
        "<span>x = 1</span>\n"
        "y = 2"
        "</div></article></body></html>"
    )
    assert convert(html).markdown == "**Listing 1:** Demo\n\n```python\nx = 1\ny = 2\n```"


def test_convert_listing_language_aliases_em_quad_indent_and_adjacent_math() -> None:
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_listing ltx_lst_language_cxx">
        <div class="ltx_listingline">int x = 1;</div>
      </div>
      <div class="ltx_listing ltx_lst_language_Python3">
        <div class="ltx_listingline">x = 1</div>
      </div>
      <div class="ltx_listing ltx_custom_cpp_box">
        <div class="ltx_listingline">plain text</div>
      </div>
      <figure class="ltx_float ltx_float_algorithm">
        <div class="ltx_listing">
          <div class="ltx_listingline">
            <span class="ltx_tag ltx_tag_listingline">1:</span>
            \u2001\u2002<math alttext="a" display="inline"></math><math
              alttext="b" display="inline"></math>
          </div>
        </div>
      </figure>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "```cpp\nint x = 1;\n```\n\n"
        "```python\nx = 1\n```\n\n"
        "```\nplain text\n```\n\n"
        "```algorithm\n1:   $a$ $b$\n```"
    )


def test_convert_listing_extended_language_aliases_and_math_in_fallback_text() -> None:
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_listing ltx_lst_language_C++17">
        <div class="ltx_listingline">auto x = 1;</div>
      </div>
      <div class="ltx_listing ltx_lst_language_C#">
        <div class="ltx_listingline">var x = 1;</div>
      </div>
      <div class="ltx_listing ltx_lst_language_F#">
        <div class="ltx_listingline">let x = 1</div>
      </div>
      <div class="ltx_listing ltx_lst_language_Python2">
        <div class="ltx_listingline">print 1</div>
      </div>
      <div class="ltx_listing"><span>let y = <math alttext="x+1" display="inline"><semantics>
        <mrow><mi>x</mi><mo>+</mo><mn>1</mn></mrow>
        <annotation encoding="application/x-tex">x+1</annotation></semantics></math></span></div>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "```cpp\nauto x = 1;\n```\n\n"
        "```csharp\nvar x = 1;\n```\n\n"
        "```fsharp\nlet x = 1\n```\n\n"
        "```python\nprint 1\n```\n\n"
        "```\nlet y = $x+1$\n```"
    )
