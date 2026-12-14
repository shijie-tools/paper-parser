from paper_parser import convert


def test_convert_marks_inline_tikz_svg_as_not_rendered() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure" id="S3.F3">
        <span class="ltx_inline-block">
          <svg class="ltx_picture ltx_centering"><g><path d="M 0 0"/></g></svg>
        </span>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 3:</span> Random crops.
        </figcaption>
      </figure>
      <svg><text>Decorative SVG Noise</text></svg>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2002.05709").markdown

    assert "*[Inline SVG figure not rendered]*" in md
    assert "**Figure 3:** Random crops." in md
    assert "Decorative SVG Noise" not in md
