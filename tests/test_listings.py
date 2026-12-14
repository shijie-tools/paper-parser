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
      <div class="ltx_listing">
        <a class="ltx_listing_data" href="data:text/plain;charset=utf-8;base64,{encoded_py}">
          raw
        </a>
        <div class="ltx_listingline">stale fallback text</div>
      </div>
      <div class="ltx_lstlisting">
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


def test_convert_algorithm_lines_close_em_space_gaps_inside_a_line() -> None:
    # A wrapped algorithm line loses its line break in LaTeXML but keeps the quad indent of its
    # continuation, leaving a wide gap; the indent at the start of a line stays.
    html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_float ltx_float_algorithm">
        <figcaption class="ltx_caption">Algorithm 1: Sorting by Halves</figcaption>
        <div class="ltx_listing">
<div class="ltx_listingline"><span class="ltx_text">\u2002\u200aInput: Pile Count, \
\u2003\u2003\u2003Bin Labels</span></div>
<div class="ltx_listingline"><span class="ltx_text">\u2003\u2002\u2006k := 1\u2003# first bin\
</span></div>
        </div>
      </figure>
    </article></body></html>
    """
    md = convert(html).markdown

    assert (
        "```algorithm\n\u2002\u200aInput: Pile Count, Bin Labels\n"
        "\u2003\u2002\u2006k := 1\u2003# first bin\n```"
    ) in md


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
    assert "```python\ndef clean_fallback(x):\n    return x + 1\n```" in parsed
    assert "int y = 42;" in parsed
    assert "\ufffd" not in parsed
