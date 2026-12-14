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


def test_convert_single_equation_tables_tags_edge_cases_and_regular_table() -> None:
    html = read_fixture("arxiv_single_equation_tables.html")
    md = convert(html).markdown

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
    # Regular non-equation HTML table remains a GFM Markdown table
    assert "| Metric | Value |\n| --- | --- |\n| mIoU | 61.3 |" in md
