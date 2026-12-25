import importlib
import re
import sys
from pathlib import Path

import pytest
from lxml.html import HtmlElement

from paper_parser import convert
from paper_parser._dom import _find_first_tag, _parse_html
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


def _first_tag(html: str, name: str) -> HtmlElement:
    doc = _parse_html(html)
    assert doc is not None
    tag = _find_first_tag(doc, name.lower())
    assert tag is not None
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
        b'<rect x="-8.00" y="-8.00" width="26.00" height="36.00" fill="#ffffff" />'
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


# A TikZ matrix label trimmed from arXiv 2405.11943v2 (CC BY 4.0, #S4.Ex23.m1.pic1): LaTeXML puts
# the label's math in a <foreignObject>, which the sanitiser rewrites as SVG <text>.
_LABEL_SVG = (
    '<svg class="ltx_picture ltx_markedasmath" height="75.58" overflow="visible" version="1.1"'
    ' viewBox="0 0 520.9 75.58" width="520.9"><g fill="#000000" stroke="#000000"'
    ' style="--ltx-stroke-color:#000000;--ltx-fill-color:#000000;">{label}</g></svg>'
)


def test_sanitize_inline_svg_writes_foreignobject_math_with_accent_and_subscript_as_text() -> None:
    label = (
        '<foreignObject style="--ltx-fo-width:19.18em;--ltx-fo-height:0.85em;'
        '--ltx-fo-depth:0.25em;font-size:10pt;" height="15.21" overflow="visible"'
        ' transform="matrix(1 0 0 -1 0 11.75)" width="265.37"><span'
        ' class="ltx_foreignobject_container"><span class="ltx_foreignobject_content"><math'
        ' class="ltx_Math" alttext="{\\lx@inpgf@ignorespaces\\widetilde{X}_{\\mathrm{sm}}}"'
        ' display="inline"><semantics><msub><mover accent="true"><mi>X</mi><mo>~</mo></mover>'
        '<mi>sm</mi></msub><annotation encoding="application/x-tex">'
        "{\\lx@inpgf@ignorespaces\\widetilde{X}_{\\mathrm{sm}}}</annotation></semantics></math>"
        "</span></span></foreignObject>"
    )
    svg = _first_tag(_LABEL_SVG.format(label=label), "svg")

    assert (
        b'<g fill="#000000" stroke="#000000"><text x="132.69" y="11.86" font-size="10pt"'
        b' font-family="serif" stroke="none" fill="#111111" text-anchor="middle"'
        b' transform="matrix(1 0 0 -1 0 11.75)"><tspan>X\xcc\x83</tspan>'
        b'<tspan dy="2.2" font-size="72%">sm</tspan><tspan dy="-2.2">\xe2\x80\x8b</tspan>'
        b"</text></g>"
    ) in (_sanitize_inline_svg_bytes(svg) or b"")


def test_sanitize_inline_svg_writes_foreignobject_superscript_as_raised_tspan() -> None:
    label = (
        '<foreignObject style="--ltx-fo-width:1.13em;--ltx-fo-height:0.81em;--ltx-fo-depth:0em;'
        'font-size:10pt;" height="11.26" overflow="visible" transform="matrix(1 0 0 -1 0 11.26)"'
        ' width="15.62"><span class="ltx_foreignobject_container"><span'
        ' class="ltx_foreignobject_content"><math class="ltx_Math"'
        ' alttext="{\\lx@inpgf@ignorespaces\\mathbb{P}^{2}}" display="inline"><semantics><msup>'
        '<mi>ℙ</mi><mn>2</mn></msup><annotation encoding="application/x-tex">'
        "{\\lx@inpgf@ignorespaces\\mathbb{P}^{2}}</annotation></semantics></math></span></span>"
        "</foreignObject>"
    )
    svg = _first_tag(_LABEL_SVG.format(label=label), "svg")

    assert (
        b'<text x="7.81" y="8.78" font-size="10pt" font-family="serif" stroke="none"'
        b' fill="#111111" text-anchor="middle" transform="matrix(1 0 0 -1 0 11.26)">'
        b'<tspan>\xe2\x84\x99</tspan><tspan dy="-3.2" font-size="72%">2</tspan>'
        b'<tspan dy="3.2">\xe2\x80\x8b</tspan></text>'
    ) in (_sanitize_inline_svg_bytes(svg) or b"")


def test_sanitize_inline_svg_writes_foreignobject_overline_in_a_subscript_as_a_macron() -> None:
    # Trimmed from arXiv 2405.11943v2 (CC BY 4.0, #S5.E9.m1.pic1.m4), with the subscripted
    # \mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})} left out of
    # \mathsf{Tot}((-1)_{|\overline{\mathbb{V}}}).
    label = (
        '<foreignObject style="--ltx-fo-width:7.88em;--ltx-fo-height:0.75em;--ltx-fo-depth:0.4em;'
        'font-size:10pt;" height="15.89" overflow="visible" transform="matrix(1 0 0 -1 0 10.38)"'
        ' width="109.02"><span class="ltx_foreignobject_container"><span'
        ' class="ltx_foreignobject_content"><math class="ltx_math_unparsed" display="inline">'
        '<semantics><mrow><mi>𝖳𝗈𝗍</mi><mrow><mo stretchy="false">(</mo><msub><mrow>'
        '<mo stretchy="false">(</mo><mo lspace="0em">−</mo><mn>1</mn><mo stretchy="false">)</mo>'
        '</mrow><mrow><mo fence="false" rspace="0.167em" stretchy="false">|</mo>'
        '<mover accent="true"><mi>𝕍</mi><mo stretchy="true">¯</mo></mover></mrow></msub>'
        '<mo stretchy="false">)</mo></mrow></mrow><annotation encoding="application/x-tex">'
        "{\\lx@inpgf@ignorespaces\\mathsf{Tot}((-1)_{|\\overline{\\mathbb{V}}})}</annotation>"
        "</semantics></math></span></span></foreignObject>"
    )
    svg = _first_tag(_LABEL_SVG.format(label=label), "svg")

    assert (
        "<tspan>𝖳𝗈𝗍((−1)</tspan>"
        '<tspan dy="2.2" font-size="72%">|𝕍\u0304</tspan><tspan dy="-2.2">\u200b</tspan>'
        "<tspan>)</tspan></text>"
    ).encode() in (_sanitize_inline_svg_bytes(svg) or b"")


def test_sanitize_inline_svg_ignores_tail_size_and_strips_script_style_in_foreignobject() -> None:
    big_tail = "x" * (600 * 1024)
    svg = _first_tag(
        '<p><svg viewBox="0 0 100 50"><foreignObject width="50" height="20">'
        "<style>.x{color:red}</style><script>evil()</script><span>Label</span>"
        f"</foreignObject></svg>{big_tail}</p>",
        "svg",
    )
    sanitized = _sanitize_inline_svg_bytes(svg)
    assert sanitized is not None
    assert b"<tspan>Label</tspan>" in sanitized
    assert b"evil()" not in sanitized
    assert b"color:red" not in sanitized


def test_convert_renders_inline_svg_inside_equations_tables_lists_captions_and_footnotes() -> None:
    # LaTeXML places TikZ-CD diagrams as <svg class="ltx_picture"> inside equation tables
    # (arXiv 2405.11943v2 #S1.Ex1.m1.pic1), as well as inside data tables, lists, and captions.
    svg = (
        '<svg class="ltx_picture" viewBox="0 0 20 10" width="20" height="10">'
        '<path d="M 0 5 L 20 5" stroke="#000" fill="none"/></svg>'
    )
    html = f"""
    <html><body><article class="ltx_document">
      <table id="S1.Ex1" class="ltx_equation ltx_eqn_table"><tbody>
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell"><span class="ltx_inline-block">{svg}</span></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(1)</span></td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr><th>Name</th><th>Diagram</th></tr>
        <tr><td>Arrow</td><td>{svg}</td></tr>
      </tbody></table>
      <ul><li>Item {svg}</li></ul>
      <figure class="ltx_figure">
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 1:</span>
          In caption {svg}</figcaption>
      </figure>
      <p>Note<span class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
        class="ltx_note_outer"><span class="ltx_note_content"><span
        class="ltx_tag ltx_tag_note">1</span> See {svg}.</span></span></span></p>
    </article></body></html>
    """
    result = convert(html, render_svg=True)

    assert "*[Inline SVG figure not rendered]*" not in result.markdown
    assert len(result.figures) == 1
    [name] = result.figures
    assert f"![Figure]({name}) (1)" in result.markdown
    assert f"| Arrow | ![Figure]({name}) |" in result.markdown
    assert f"- Item ![Figure]({name})" in result.markdown
    assert f"**Figure 1:** In caption ![Figure]({name})" in result.markdown
    assert f"[^1]: See ![Figure]({name})." in result.markdown


def test_convert_renders_all_equation_table_svgs_in_real_snapshot_2405_11943v2() -> None:
    html = (
        Path(__file__).resolve().parent / "snapshots" / "2405.11943v2" / "input.html"
    ).read_text(encoding="utf-8")
    result = convert(html, base_url="https://arxiv.org/html/2405.11943v2", render_svg=True)

    assert len(result.figures) == 9
    assert "*[Inline SVG figure not rendered]*" not in result.markdown


def test_sanitize_inline_svg_strips_unsafe_style_values_and_keeps_malformed_viewbox() -> None:
    svg = _first_tag(
        '<svg viewBox="0 0 bad 10">'
        '<path d="M 0 0" style="fill:url(#g); stroke:javascript:alert(1)"/>'
        '<path d="M 1 1" style="opacity:expression(1); stroke-dasharray:3.0pt 1.5pt;'
        ' stroke-width:2"/>'
        "</svg>",
        "svg",
    )
    sanitized = _sanitize_inline_svg_bytes(svg)

    assert sanitized is not None
    assert b'viewBox="0 0 bad 10"' in sanitized
    assert b'<path d="M 0 0" />' in sanitized
    assert b'<path d="M 1 1" style="stroke-dasharray:3.0 1.5;stroke-width:2" />' in sanitized
    assert b"url(" not in sanitized
    assert b"javascript:" not in sanitized
    assert b"expression" not in sanitized

    short_viewbox = _first_tag('<svg viewBox="0 0 10"><path d="M 0 0"/></svg>', "svg")
    sanitized_short = _sanitize_inline_svg_bytes(short_viewbox)
    assert sanitized_short is not None
    assert b'viewBox="0 0 10"' in sanitized_short


def test_convert_falls_back_to_placeholder_when_svg_is_degenerate_or_rasterizer_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    degenerate_html = (
        '<html><body><article class="ltx_document">'
        '<figure class="ltx_figure">'
        '<svg class="ltx_picture" viewBox="0 0 0 10"><path d="M 0 0"/></svg>'
        "</figure></article></body></html>"
    )
    degenerate = convert(degenerate_html, render_svg=True)
    assert degenerate.markdown == "*[Inline SVG figure not rendered]*"
    assert degenerate.figures == {}

    import pymupdf

    def _boom(*_args: object, **_kwargs: object) -> object:
        msg = "corrupt svg"
        raise RuntimeError(msg)

    monkeypatch.setattr(pymupdf, "open", _boom)
    failed = convert(_PICTURE_FIGURE_HTML, render_svg=True)
    assert failed.markdown == f"*[Inline SVG figure not rendered]*\n\n{_CAPTION_MD}"
    assert failed.figures == {}


def test_sanitize_inline_svg_renders_msubsup_and_scales_backdrop_to_viewbox() -> None:
    svg = _first_tag(
        '<svg viewBox="20000 30000 100 50">'
        '<foreignObject width="40" height="20">'
        "<math><semantics><msubsup><mi>x</mi><mi>i</mi><mn>2</mn></msubsup></semantics></math>"
        "</foreignObject></svg>",
        "svg",
    )
    sanitized = _sanitize_inline_svg_bytes(svg)

    assert sanitized is not None
    assert b'x="19992.00" y="29992.00" width="116.00" height="66.00" fill="#ffffff"' in sanitized
    assert (
        b"<tspan>x</tspan>"
        b'<tspan dy="2.2" font-size="72%">i</tspan><tspan dy="-2.2">\xe2\x80\x8b</tspan>'
        b'<tspan dy="-3.2" font-size="72%">2</tspan><tspan dy="3.2">\xe2\x80\x8b</tspan>'
    ) in sanitized


def _dashed_underline_svg(text_html: str, *, width: float, fo_width: float) -> str:
    """Trimmed inline dashed-underline TikZ SVG from arXiv 2510.12764v2 (#S5.T2)."""
    return (
        f'<span class="ltx_inline-block"><svg class="ltx_picture" height="12.24"'
        f' style="vertical-align:-1.94px" viewBox="0 0 {width} 12.24" width="{width}">'
        '<g><g><foreignObject height="8.92" width="'
        f'{fo_width}"><span class="ltx_foreignobject_container">'
        f'<span class="ltx_foreignobject_content">{text_html}</span></span></foreignObject></g>'
        '<g stroke-dasharray="3.0pt,2.0pt" stroke-width="0.8pt">'
        '<path style="fill:none" d="M -16 0 L 16 0"></path></g></g></svg></span>'
    )


def _circled_badge_svg(text_html: str, *, svg_id: str | None = None) -> str:
    """Trimmed inline circled-number TikZ SVG from arXiv 2603.04892 (#S5.T5)."""
    id_attr = f' id="{svg_id}"' if svg_id else ""
    return (
        f'<span class="ltx_inline-block"><svg{id_attr} class="ltx_picture" height="15.83"'
        ' viewBox="0 0 15.83 15.83" width="15.83"><g>'
        '<g fill="#8C6666"><path style="stroke:none" d="M 7.91 0 C 7.91 4.37 4.37 7.91 0 7.91'
        " C -4.37 7.91 -7.91 4.37 -7.91 0 C -7.91 -4.37 -4.37 -7.91 0 -7.91"
        ' C 4.37 -7.91 7.91 -4.37 7.91 0 Z M 0 0"></path></g>'
        '<g><foreignObject height="8.92" width="7.96"><span class="ltx_foreignobject_container">'
        f'<span class="ltx_foreignobject_content">{text_html}</span></span>'
        "</foreignObject></g></g></svg></span>"
    )


def test_convert_unwraps_inline_dashed_underline_svg_in_caption_and_table() -> None:
    third = _dashed_underline_svg(
        '<span class="ltx_text">third</span>', width=33.89, fo_width=30.02
    )
    num1 = _dashed_underline_svg('<span class="ltx_text">61.95</span>', width=35.39, fo_width=31.52)
    wide = _dashed_underline_svg(
        '<span class="ltx_text">51.68 (73.35)</span>', width=82.28, fo_width=78.41
    )
    med = _dashed_underline_svg('<span class="ltx_text">0.3378</span>', width=42.31, fo_width=38.44)
    html = f"""
    <html><body><article class="ltx_document">
      <figure id="S5.T2" class="ltx_table">
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_table">Table 2: </span>Highlights for
          <span class="ltx_text ltx_font_bold">best</span>,
          <span class="ltx_text ltx_underline">second</span> and {third} best scores.
        </figcaption>
        <table class="ltx_tabular"><tbody>
          <tr><th>Method</th><th>mIoU</th><th>Pair</th><th>Loss</th></tr>
          <tr>
            <td>FeatUp</td>
            <td>{num1}</td>
            <td>{wide}</td>
            <td><span class="ltx_text ltx_font_bold"><span
              class="ltx_text ltx_font_medium">{med}</span></span></td>
          </tr>
        </tbody></table>
      </figure>
    </article></body></html>
    """
    for render_svg in (False, True):
        result = convert(html, render_svg=render_svg)
        assert result.figures == {}
        assert "*[Inline SVG figure not rendered]*" not in result.markdown
        assert (
            "**Table 2:** Highlights for **best**, <u>second</u> and third best scores."
            in result.markdown
        )
        assert "| FeatUp | 61.95 | 51.68 (73.35) | 0.3378 |" in result.markdown


def test_convert_unwraps_inline_circled_badge_svg_in_table_and_paragraph() -> None:
    badge = _circled_badge_svg(
        '<span class="ltx_text ltx_font_bold" style="--ltx-fg-color:#FFFFFF;">1</span>',
        svg_id="S5.T5.pic1",
    )
    med_badge = _circled_badge_svg('<span class="ltx_text ltx_font_medium">2</span>')
    html = f"""
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr><th>Group</th><th>Method</th></tr>
        <tr><td rowspan="2">{badge}</td><td>A</td></tr>
        <tr><td>B</td></tr>
      </tbody></table>
      <p>Part {badge} improves accuracy.</p>
      <p><span class="ltx_text ltx_font_bold">Method {badge} wins.</span></p>
      <p><span class="ltx_text ltx_font_bold">Score {med_badge} tie.</span></p>
    </article></body></html>
    """
    result = convert(html, render_svg=True)

    assert result.figures == {}
    assert "| **1** | A |\n| **1** | B |" in result.markdown
    assert "Part **1** improves accuracy." in result.markdown
    assert "**Method 1 wins.**" in result.markdown
    assert "**Score** 2 **tie.**" in result.markdown


def test_convert_unwraps_general_inline_text_decoration_svgs_across_contexts() -> None:
    boxed_math = (
        '<svg class="ltx_picture" viewBox="0 0 28 16" width="28" height="16">'
        '<rect x="0" y="0" width="28" height="16" fill="#eef"/>'
        '<rect x="0" y="0" width="28" height="16" fill="none" stroke="#00f"/>'
        '<foreignObject width="20" height="10"><span class="ltx_foreignobject_container">'
        '<span class="ltx_foreignobject_content"><math alttext="\\alpha_{1}">'
        "<semantics><msub><mi>α</mi><mn>1</mn></msub></semantics></math>"
        "</span></span></foreignObject></svg>"
    )
    framed_four_sides = (
        '<svg class="ltx_picture" viewBox="0 0 36 16" width="36" height="16">'
        '<line x1="0" y1="0" x2="36" y2="0"/><line x1="0" y1="16" x2="36" y2="16"/>'
        '<line x1="0" y1="0" x2="0" y2="16"/><line x1="36" y1="0" x2="36" y2="16"/>'
        '<foreignObject width="26" height="10"><i>x</i><sup class="ltx_sup">†</sup></foreignObject>'
        "</svg>"
    )
    wide_phrase = _dashed_underline_svg(
        '<span class="ltx_text">our proposed method</span>', width=180.0, fo_width=176.0
    )
    ref_badge = _circled_badge_svg('<a class="ltx_ref" href="#S1">Sec. 1</a>', svg_id="badge-ref")
    heading_badge = _circled_badge_svg('<span class="ltx_text ltx_font_bold">A</span>')
    table_num = _dashed_underline_svg(
        '<span class="ltx_text">9.4</span>', width=24.0, fo_width=20.0
    )
    phantom_svg = (
        '<svg class="ltx_picture ltx_phantom" viewBox="0 0 24 12" width="24" height="12">'
        '<foreignObject width="20" height="10"><span>ghost</span></foreignObject></svg>'
    )
    html = f"""
    <html><body><article class="ltx_document">
      <section id="S1">
        <h2>{heading_badge} Overview</h2>
        <p>Value {boxed_math} and {framed_four_sides} tail{phantom_svg}; see {wide_phrase}
          in {ref_badge} and <a class="ltx_ref" href="#badge-ref">badge</a>.</p>
        <ul><li>Step {boxed_math}</li></ul>
        <p>Claim<span class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup>
          <span class="ltx_note_outer"><span class="ltx_note_content">
          <span class="ltx_tag ltx_tag_note">1</span> Note {boxed_math}.</span></span></span></p>
        <figure class="ltx_table">
          <figure id="T1.sub" class="ltx_figure ltx_figure_panel">
            <figcaption class="ltx_caption"><span class="ltx_tag">Table 1:</span> Sub</figcaption>
            <table class="ltx_tabular"><tbody>
              <tr><th>M</th><th>S</th></tr>
              <tr><td>X</td><td>{table_num}</td></tr>
            </tbody></table>
          </figure>
        </figure>
      </section>
    </article></body></html>
    """
    result = convert(html, render_svg=True, link_internal_refs=True)

    assert result.figures == {}
    assert "ghost" not in result.markdown
    assert "## A Overview" in result.markdown
    assert (
        "Value $\\alpha_{1}$ and *x*<sup>†</sup> tail; see our proposed method in [Sec. 1](#S1) "
        "and [badge](#badge-ref)."
    ) in result.markdown
    assert "- Step $\\alpha_{1}$" in result.markdown
    assert "[^1]: Note $\\alpha_{1}$." in result.markdown
    table_blocks = [b for b in result.blocks if b.id == "T1.sub"]
    assert len(table_blocks) == 1
    assert table_blocks[0].type == "table"
    assert "| X | 9.4 |" in table_blocks[0].markdown


@pytest.mark.parametrize(
    ("name", "body_html"),
    [
        (
            "two_foreignobjects_including_empty",
            '<p><svg class="ltx_picture" viewBox="0 0 30 15" width="30" height="15">'
            '<foreignObject width="10" height="10"><span>A</span></foreignObject>'
            '<foreignObject width="0" height="0"></foreignObject></svg></p>',
        ),
        (
            "foreignobject_plus_svg_text",
            '<p><svg class="ltx_picture" viewBox="0 0 30 15" width="30" height="15">'
            '<foreignObject width="20" height="10"><span>A</span></foreignObject>'
            '<text x="1" y="10">B</text></svg></p>',
        ),
        (
            "too_many_shapes",
            '<p><svg class="ltx_picture" viewBox="0 0 30 15" width="30" height="15">'
            + '<path d="M 0 0 L 1 1"/>' * 5
            + '<foreignObject width="20" height="10"><span>A</span></foreignObject></svg></p>',
        ),
        (
            "complex_single_path",
            '<p><svg class="ltx_picture" viewBox="0 0 30 15" width="30" height="15">'
            '<path d="M 0 0 ' + "L 1 1 " * 70 + '"/>'
            '<foreignObject width="20" height="10"><span>A</span></foreignObject></svg></p>',
        ),
        (
            "tall_diagram_height",
            '<p><svg class="ltx_picture" viewBox="0 0 60 60" width="60" height="60">'
            '<path d="M 0 0 L 60 60"/>'
            '<foreignObject width="50" height="45"><span>A</span></foreignObject></svg></p>',
        ),
        (
            "wide_arrow_excess_horizontal_padding",
            '<p><svg class="ltx_picture" viewBox="0 0 120 18" width="120" height="18">'
            '<path d="M 0 9 L 120 9"/>'
            '<foreignObject width="12" height="10"><span>f</span></foreignObject></svg></p>',
        ),
        (
            "excess_vertical_padding",
            '<p><svg class="ltx_picture" viewBox="0 0 24 38" width="24" height="38">'
            '<path d="M 12 0 L 12 38"/>'
            '<foreignObject width="12" height="9"><span>x</span></foreignObject></svg></p>',
        ),
        (
            "block_content_inside_foreignobject",
            '<p><svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<foreignObject width="24" height="12"><span class="ltx_minipage"><p>Box</p></span>'
            "</foreignObject></svg></p>",
        ),
        (
            "phantom_only_foreignobject",
            '<p><svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<path d="M 0 8 L 30 8"/>'
            '<foreignObject width="24" height="12"><span class="ltx_phantom">x</span>'
            "</foreignObject></svg></p>",
        ),
        (
            "standalone_figure_body",
            '<figure class="ltx_figure"><span class="ltx_inline-block">'
            '<svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<rect x="0" y="0" width="30" height="16"/>'
            '<foreignObject width="20" height="10"><span>Box</span></foreignObject>'
            "</svg></span><figcaption>Figure 1: Diagram.</figcaption></figure>",
        ),
        (
            "standalone_figure_paragraph_body",
            '<figure class="ltx_figure"><p class="ltx_p"><span class="ltx_inline-block">'
            '<svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<rect x="0" y="0" width="30" height="16"/>'
            '<foreignObject width="20" height="10"><span>Box</span></foreignObject>'
            "</svg></span></p><figcaption>Figure 1: Diagram.</figcaption></figure>",
        ),
        (
            "standalone_flex_figure_paragraph_body",
            '<div class="ltx_flex_figure"><div class="ltx_flex_cell"><p class="ltx_p">'
            '<svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<rect x="0" y="0" width="30" height="16"/>'
            '<foreignObject width="20" height="10"><span>Box</span></foreignObject>'
            "</svg></p></div></div>",
        ),
        (
            "top_level_standalone_svg",
            '<svg class="ltx_picture" viewBox="0 0 30 16" width="30" height="16">'
            '<rect x="0" y="0" width="30" height="16"/>'
            '<foreignObject width="20" height="10"><span>Box</span></foreignObject></svg>',
        ),
    ],
)
def test_convert_keeps_genuine_svg_figures_and_diagrams_not_unwrapped(
    name: str, body_html: str
) -> None:
    html = f'<html><body><article class="ltx_document">{body_html}</article></body></html>'

    res_off = convert(html, render_svg=False)
    assert "*[Inline SVG figure not rendered]*" in res_off.markdown, name

    res_on = convert(html, render_svg=True)
    assert len(res_on.figures) == 1, name


def test_convert_unwrapped_inline_svgs_do_not_consume_figure_limit() -> None:
    badges = " ".join(
        _dashed_underline_svg(f'<span class="ltx_text">{i}</span>', width=20.0, fo_width=16.0)
        for i in range(45)
    )
    html = f"""
    <html><body><article class="ltx_document">
      <p>Scores: {badges}</p>
      <figure class="ltx_figure">
        <span class="ltx_inline-block">
          <svg class="ltx_picture" viewBox="0 0 120 80" width="120" height="80">
            <path d="M 0 0 L 120 80" stroke="#000" fill="none"/>
          </svg>
        </span>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 1:</span> Plot.</figcaption>
      </figure>
    </article></body></html>
    """
    result = convert(html, render_svg=True)

    assert len(result.figures) == 1
    assert "*[Inline SVG figure not rendered]*" not in result.markdown
    assert "Scores: 0 1 2" in result.markdown
    assert "43 44" in result.markdown


def test_sanitize_inline_svg_renders_standard_mathml_mover_accents() -> None:
    svg = _first_tag(
        '<svg viewBox="0 0 100 50"><foreignObject width="80" height="20"><math><semantics>'
        "<mrow>"
        "<mover><mi>x</mi><mo>˙</mo></mover>"
        "<mover><mi>y</mi><mo>¨</mo></mover>"
        "<mover><mi>v</mi><mo>→</mo></mover>"
        "<mover><mi>a</mi><mo>ˇ</mo></mover>"
        "<mover><mi>b</mi><mo>´</mo></mover>"
        "<mover><mi>c</mi><mo>`</mo></mover>"
        "<mover><mi>d</mi><mo>˘</mo></mover>"
        "</mrow></semantics></math></foreignObject></svg>",
        "svg",
    )
    sanitized = _sanitize_inline_svg_bytes(svg)

    assert sanitized is not None
    expected = "x\u0307y\u0308v\u20d7a\u030cb\u0301c\u0300d\u0306".encode()
    assert expected in sanitized
