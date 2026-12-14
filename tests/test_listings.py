import base64

from paper_parser import convert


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
