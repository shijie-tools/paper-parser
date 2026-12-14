import importlib
import re
import sys

import pytest
from bs4 import BeautifulSoup, Tag

from paper_parser import convert
from paper_parser._svg import _sanitize_inline_svg_bytes

# A pgfplots figure trimmed from arXiv 2402.18614v1 (CC BY 4.0): LaTeXML inlines TikZ drawings as
# <svg class="ltx_picture">.
_PICTURE_FIGURE_HTML = """
<html><body><article class="ltx_document">
<figure id="S3.F2" class="ltx_figure"><span class="ltx_inline-block"><svg id="S3.F2.pic1"
class="ltx_picture ltx_centering" height="169.1" overflow="visible" version="1.1"
viewBox="0 0 187.21 169.1" width="187.21"><g color="#BFBFBF" fill="#BFBFBF" stroke="#BFBFBF"
stroke-dasharray="3.0pt,2.0pt" stroke-dashoffset="0.0pt" stroke-width="0.4pt"><path
style="fill:none" d="M 5.85 0 L 5.85 128.68 M 64.34 0 L 64.34 128.68"></path></g></svg></span>
<figcaption class="ltx_caption ltx_centering"><span class="ltx_tag ltx_tag_figure"><span
class="ltx_text" style="font-size:90%;">Figure 2</span>: </span><span class="ltx_text"
style="font-size:90%;">Test MSE.</span></figcaption>
</figure>
</article></body></html>
"""
_CAPTION_MD = "**Figure 2:** Test MSE."
_FIGURE_NAME_RE = re.compile(r"svg_[0-9a-f]{16}\.png")


def test_convert_marks_inline_svg_unrendered_when_render_svg_is_off() -> None:
    result = convert(_PICTURE_FIGURE_HTML)

    assert result.markdown == f"*[Inline SVG figure not rendered]*\n\n{_CAPTION_MD}"
    assert result.figures == {}


def test_convert_links_rendered_svg_figure_under_figure_prefix() -> None:
    result = convert(_PICTURE_FIGURE_HTML, render_svg=True, figure_prefix="figures/")

    [(name, png)] = result.figures.items()
    assert _FIGURE_NAME_RE.fullmatch(name)
    assert png.startswith(b"\x89PNG")
    assert result.markdown == f"![Figure](figures/{name})\n\n{_CAPTION_MD}"


def test_convert_links_rendered_svg_figure_relatively_by_default() -> None:
    result = convert(_PICTURE_FIGURE_HTML, render_svg=True)

    [name] = result.figures
    assert result.markdown == f"![Figure]({name})\n\n{_CAPTION_MD}"


def test_convert_raises_import_error_naming_svg_extra_when_pymupdf_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "pymupdf", None)

    # The input has no inline SVG: the check runs before converting, not at the first figure.
    with pytest.raises(ImportError, match=r"paper-parser\[svg\]"):
        convert("<p>No figures here.</p>", render_svg=True)


def test_convert_works_without_pymupdf_when_render_svg_is_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    # Import the package afresh, so that a module-level PyMuPDF import would fail here too.
    loaded = [name for name in sys.modules if name.partition(".")[0] == "paper_parser"]
    for name in loaded:
        monkeypatch.delitem(sys.modules, name)
    fresh = importlib.import_module("paper_parser")

    result = fresh.convert(_PICTURE_FIGURE_HTML)

    assert result.markdown == f"*[Inline SVG figure not rendered]*\n\n{_CAPTION_MD}"


def _first_tag(html: str, name: str) -> Tag:
    tag = BeautifulSoup(html, "html.parser").find(name)
    assert isinstance(tag, Tag)
    return tag


def test_sanitize_inline_svg_drops_unsafe_tags_and_attrs_and_keeps_text_runs() -> None:
    svg = _first_tag(
        '<svg viewBox="0 0 10 20" onload="alert(1)">'
        '<script>alert(1)</script><image href="x.png"/>'
        '<path d="M 0 0" fill="url(#grad)" stroke="javascript:alert(1)" style="behavior:x"'
        ' stroke-dasharray="3.0pt 1pt" stroke-width="2"/>'
        '<text x="1">Label <tspan>  </tspan><tspan>sub</tspan> tail</text></svg>',
        "svg",
    )

    assert _sanitize_inline_svg_bytes(svg) == (
        b"<?xml version='1.0' encoding='utf-8'?>\n"
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8.00 -8.00 26.00 36.00"'
        b' width="26.00" height="36.00">'
        b'<rect x="-9999" y="-9999" width="19998" height="19998" fill="#ffffff" />'
        b'<path d="M 0 0" stroke-dasharray="3.0 1" stroke-width="2" />'
        b'<text x="1">Label  tail<tspan /><tspan>sub</tspan></text></svg>'
    )


def test_sanitize_inline_svg_rejects_oversized_degenerate_and_non_svg_roots() -> None:
    oversized = _first_tag('<svg><path d="' + "M 0 0 " * 90_000 + '"/></svg>', "svg")
    assert _sanitize_inline_svg_bytes(oversized) is None

    zero_width = _first_tag('<svg viewBox="0 0 0 10"><path d="M 0 0"/></svg>', "svg")
    assert _sanitize_inline_svg_bytes(zero_width) is None

    foreign_root = _first_tag(
        '<svg><foreignObject width="5"><span>x</span></foreignObject></svg>', "foreignobject"
    )
    assert _sanitize_inline_svg_bytes(foreign_root) is None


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
