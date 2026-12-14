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
