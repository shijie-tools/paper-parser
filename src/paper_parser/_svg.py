import hashlib
import logging
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from lxml import html as lxml_html
from lxml.html import HtmlElement

from paper_parser._dom import _STRIP_TAGS, Node, _iter_children, _tag_name
from paper_parser._text import _WHITESPACE_RUN_RE

logger = logging.getLogger(__name__)

_INLINE_SVG_PLACEHOLDER = "*[Inline SVG figure not rendered]*"
_MISSING_SVG_EXTRA = "render_svg=True needs PyMuPDF: install paper-parser[svg]"
_MAX_INLINE_SVG_FIGURES = 40
_MAX_SVG_INPUT_BYTES = 512 * 1024
_MAX_SVG_PIXMAP_DIM = 1600
_SVG_RENDER_DPI = 220

_SVG_PT_UNIT_RE = re.compile(r"([0-9.]+)\s*pt\b", re.IGNORECASE)
_SVG_FONT_SIZE_RE = re.compile(r"font-size\s*:\s*([0-9.]+(?:pt|px))", re.IGNORECASE)
# How far a foreignObject subscript drops and a superscript rises (SVG `dy`), then the shift back.
_SCRIPT_SHIFTS = {"sub": ("2.2", "-2.2"), "sup": ("-3.2", "3.2")}

_ALLOWED_SVG_TAGS = frozenset(
    {
        "svg",
        "g",
        "path",
        "rect",
        "circle",
        "ellipse",
        "line",
        "polyline",
        "polygon",
        "defs",
        "clippath",
        "text",
        "tspan",
    }
)
_ALLOWED_SVG_ATTRS = frozenset(
    {
        "width",
        "height",
        "viewbox",
        "preserveaspectratio",
        "transform",
        "d",
        "x",
        "y",
        "x1",
        "y1",
        "x2",
        "y2",
        "cx",
        "cy",
        "r",
        "rx",
        "ry",
        "points",
        "fill",
        "stroke",
        "stroke-width",
        "stroke-dasharray",
        "stroke-dashoffset",
        "stroke-linecap",
        "stroke-linejoin",
        "stroke-miterlimit",
        "stroke-opacity",
        "fill-opacity",
        "fill-rule",
        "clip-rule",
        "opacity",
        "font-size",
        "font-family",
        "font-style",
        "font-weight",
        "text-anchor",
        "style",
    }
)
_SVG_ATTR_CASE: dict[str, str] = {
    "viewbox": "viewBox",
    "preserveaspectratio": "preserveAspectRatio",
}
_ALLOWED_SVG_STYLE_PROPS = frozenset(
    {
        "fill",
        "stroke",
        "stroke-width",
        "stroke-dasharray",
        "stroke-dashoffset",
        "stroke-linecap",
        "stroke-linejoin",
        "opacity",
        "fill-opacity",
        "stroke-opacity",
        "font-size",
        "font-weight",
        "font-style",
    }
)


@dataclass(frozen=True)
class FigureCollector:
    """Receives the PNG of each rasterised inline SVG; its Markdown link starts with prefix."""

    prefix: str = ""
    figures: dict[str, bytes] = field(default_factory=dict)


def require_svg_extra() -> None:
    """Raise ImportError naming the svg extra, unless PyMuPDF can be imported."""
    try:
        import pymupdf  # noqa: F401  # imported only to check that the svg extra is installed
    except ImportError as exc:
        raise ImportError(_MISSING_SVG_EXTRA) from exc


def _extract_mathml_label_text(node: Node) -> str:
    if isinstance(node, str):
        return node
    name = _tag_name(node)
    if name == "annotation" or name in _STRIP_TAGS:
        return ""
    if name == "mover":
        children = list(node)
        if len(children) == 2:
            base = _extract_mathml_label_text(children[0]).strip()
            over = _extract_mathml_label_text(children[1]).strip()
            if over in ("~", "˜", "∼"):
                return f"{base}\u0303"
            if over in ("^", "ˆ"):
                return f"{base}\u0302"
            if over in ("¯", "−", "-"):
                return f"{base}\u0304"
            return base
    return "".join(_extract_mathml_label_text(child) for child in _iter_children(node))


def _collect_foreignobject_runs(node: Node, raw_runs: list[tuple[str, str | None]]) -> None:
    if isinstance(node, str):
        if node:
            raw_runs.append((node, None))
        return
    name = _tag_name(node)
    if name == "annotation" or name in _STRIP_TAGS:
        return
    if name in ("msub", "msup"):
        children = list(node)
        if len(children) == 2:
            _collect_foreignobject_runs(children[0], raw_runs)
            script_text = _extract_mathml_label_text(children[1]).strip()
            if script_text:
                raw_runs.append((script_text, "sub" if name == "msub" else "sup"))
            return
    if name == "msubsup":
        children = list(node)
        if len(children) == 3:
            _collect_foreignobject_runs(children[0], raw_runs)
            sub_text = _extract_mathml_label_text(children[1]).strip()
            sup_text = _extract_mathml_label_text(children[2]).strip()
            if sub_text:
                raw_runs.append((sub_text, "sub"))
            if sup_text:
                raw_runs.append((sup_text, "sup"))
            return
    if name == "mover":
        moved = _extract_mathml_label_text(node)
        if moved:
            raw_runs.append((moved, None))
        return
    for child in _iter_children(node):
        _collect_foreignobject_runs(child, raw_runs)


def _append_foreignobject_as_svg_text(fo: HtmlElement, parent_el: ET.Element) -> None:
    style = fo.get("style") or ""
    font_match = _SVG_FONT_SIZE_RE.search(style)
    font_size = font_match.group(1) if font_match is not None else "9pt"

    try:
        box_height = float(fo.get("height") or "10")
    except ValueError:
        box_height = 10.0
    try:
        box_width = float(fo.get("width") or "0")
    except ValueError:
        box_width = 0.0

    raw_runs: list[tuple[str, str | None]] = []
    _collect_foreignobject_runs(fo, raw_runs)

    merged_runs: list[tuple[str, str | None]] = []
    for txt, kind in raw_runs:
        normalized = _WHITESPACE_RUN_RE.sub(" ", txt)
        if not normalized.strip():
            continue
        if kind is None and merged_runs and merged_runs[-1][1] is None:
            merged_runs[-1] = (merged_runs[-1][0] + normalized, None)
        else:
            merged_runs.append((normalized.strip() if kind else normalized, kind))

    if not merged_runs:
        return

    first_txt, first_kind = merged_runs[0]
    merged_runs[0] = (first_txt.lstrip(), first_kind)
    last_txt, last_kind = merged_runs[-1]
    merged_runs[-1] = (last_txt.rstrip(), last_kind)

    attrs: dict[str, str] = {
        "x": f"{box_width * 0.5:.2f}" if box_width > 0 else "0",
        "y": f"{box_height * 0.78:.2f}",
        "font-size": font_size,
        "font-family": "serif",
        "stroke": "none",
        "fill": "#111111",
    }
    if box_width > 0:
        attrs["text-anchor"] = "middle"
    if transform := fo.get("transform"):
        attrs["transform"] = transform

    text_el = ET.SubElement(parent_el, "text", attrs)
    for txt, kind in merged_runs:
        if kind is None:
            ts = ET.SubElement(text_el, "tspan")
            ts.text = txt
            continue
        shift, back = _SCRIPT_SHIFTS[kind]
        ts = ET.SubElement(text_el, "tspan", {"dy": shift, "font-size": "72%"})
        ts.text = txt
        # A zero-width space carries the shift back to the baseline.
        reset = ET.SubElement(text_el, "tspan", {"dy": back})
        reset.text = "\u200b"


def _sanitize_svg_style(raw: str) -> str:
    kept: list[str] = []
    for part in raw.split(";"):
        chunk = part.strip()
        if not chunk or ":" not in chunk:
            continue
        prop, val = chunk.split(":", 1)
        prop_l = prop.strip().lower()
        val_clean = val.strip()
        if prop_l not in _ALLOWED_SVG_STYLE_PROPS:
            continue
        val_lower = val_clean.lower()
        if "url(" in val_lower or "expression" in val_lower or "javascript:" in val_lower:
            continue
        if prop_l in ("stroke-dasharray", "stroke-dashoffset"):
            val_clean = _SVG_PT_UNIT_RE.sub(r"\1", val_clean)
        kept.append(f"{prop_l}:{val_clean}")
    return ";".join(kept)


def _pad_svg_viewbox(attrs: dict[str, str]) -> tuple[bool, tuple[str, str, str, str] | None]:
    if "viewBox" not in attrs:
        return True, None
    parts = attrs["viewBox"].split()
    if len(parts) != 4:
        return True, None
    try:
        vx, vy, vw, vh = (float(p) for p in parts)
    except ValueError:
        return True, None
    if vw <= 0 or vh <= 0:
        return False, None
    pad = 8.0
    bx, by = f"{vx - pad:.2f}", f"{vy - pad:.2f}"
    bw, bh = f"{vw + 2 * pad:.2f}", f"{vh + 2 * pad:.2f}"
    attrs["viewBox"] = f"{bx} {by} {bw} {bh}"
    attrs["width"] = bw
    attrs["height"] = bh
    return True, (bx, by, bw, bh)


def _sanitize_svg_attr_value(key_l: str, attr_val: str) -> str | None:
    """Return the cleaned value of an allowlisted attribute, or None to drop it."""
    if "url(" in attr_val.lower() or "javascript:" in attr_val.lower():
        return None
    if key_l == "style":
        return _sanitize_svg_style(attr_val) or None
    if key_l in ("stroke-dasharray", "stroke-dashoffset"):
        return _SVG_PT_UNIT_RE.sub(r"\1", attr_val)
    return attr_val


def _svg_element_attrs(node: HtmlElement, out_name: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    if out_name == "svg":
        attrs["xmlns"] = "http://www.w3.org/2000/svg"
    for attr_key, attr_val in node.attrib.items():
        key_l = attr_key.lower()
        if key_l not in _ALLOWED_SVG_ATTRS:
            continue
        val = _sanitize_svg_attr_value(key_l, attr_val)
        if val is not None:
            attrs[_SVG_ATTR_CASE.get(key_l, key_l)] = val
    return attrs


def _copy_svg_children(node: HtmlElement, el: ET.Element, out_name: str) -> None:
    for child in _iter_children(node):
        if isinstance(child, HtmlElement):
            _copy_svg_node(child, el)
        elif out_name in ("text", "tspan") and child.strip():
            el.text = (el.text or "") + child


def _copy_svg_node(node: HtmlElement, parent: ET.Element | None) -> ET.Element | None:
    """Copy an allowlisted SVG subtree into ElementTree, dropping everything else."""
    name = _tag_name(node)
    if name == "foreignobject":
        if parent is not None:
            _append_foreignobject_as_svg_text(node, parent)
        return None
    if name not in _ALLOWED_SVG_TAGS:
        return None

    out_name = "clipPath" if name == "clippath" else name
    attrs = _svg_element_attrs(node, out_name)
    backdrop_box: tuple[str, str, str, str] | None = None
    if out_name == "svg":
        ok, backdrop_box = _pad_svg_viewbox(attrs)
        if not ok:
            return None

    el = ET.Element(out_name, attrs) if parent is None else ET.SubElement(parent, out_name, attrs)
    if out_name == "svg":
        bx, by, bw, bh = backdrop_box or ("-9999", "-9999", "19998", "19998")
        ET.SubElement(
            el,
            "rect",
            {"x": bx, "y": by, "width": bw, "height": bh, "fill": "#ffffff"},
        )
    _copy_svg_children(node, el, out_name)
    return el


def _sanitize_inline_svg_bytes(svg_tag: HtmlElement) -> bytes | None:
    raw_len = len(lxml_html.tostring(svg_tag, encoding="utf-8", with_tail=False))
    if raw_len == 0 or raw_len > _MAX_SVG_INPUT_BYTES:
        return None
    root = _copy_svg_node(svg_tag, None)
    if root is None:
        return None
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _rasterize_inline_svg_to_png(svg_tag: HtmlElement) -> bytes | None:
    # Imported here, outside the try below: PyMuPDF is the optional svg extra.
    import pymupdf

    clean_svg = _sanitize_inline_svg_bytes(svg_tag)
    if clean_svg is None:
        return None
    try:
        with pymupdf.open(stream=clean_svg, filetype="svg") as doc:
            if doc.page_count == 0:
                return None
            page = doc[0]
            rect = page.rect
            if rect.width <= 0 or rect.height <= 0:
                return None
            scale = _SVG_RENDER_DPI / 72.0
            max_side = max(rect.width, rect.height)
            if max_side * scale > _MAX_SVG_PIXMAP_DIM:
                scale = _MAX_SVG_PIXMAP_DIM / max_side
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            if pix.width <= 0 or pix.height <= 0:
                return None
            return bytes(pix.tobytes("png"))
    except Exception as exc:  # noqa: BLE001  # PyMuPDF errors vary; the figure gets the marker
        logger.warning("Inline SVG rasterization failed: %s", type(exc).__name__)
        return None


def render_inline_svg(tag: HtmlElement, *, figure_collector: FigureCollector | None) -> str:
    """Render an inline `svg.ltx_picture` as a link to its PNG, or as the not-rendered marker."""
    if figure_collector is None or len(figure_collector.figures) >= _MAX_INLINE_SVG_FIGURES:
        return _INLINE_SVG_PLACEHOLDER
    png_bytes = _rasterize_inline_svg_to_png(tag)
    if not png_bytes:
        return _INLINE_SVG_PLACEHOLDER
    digest = hashlib.sha256(png_bytes).hexdigest()[:16]
    filename = f"svg_{digest}.png"
    figure_collector.figures[filename] = png_bytes
    return f"![Figure]({figure_collector.prefix}{filename})"
