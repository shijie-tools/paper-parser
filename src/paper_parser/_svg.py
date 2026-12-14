import hashlib
import logging
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from bs4 import NavigableString, PageElement, Tag

logger = logging.getLogger(__name__)

_INLINE_SVG_PLACEHOLDER = "*[Inline SVG figure not rendered]*"
_MISSING_SVG_EXTRA = "render_svg=True needs PyMuPDF: install paper-parser[svg]"
_MAX_INLINE_SVG_FIGURES = 40
_MAX_SVG_INPUT_BYTES = 512 * 1024
_MAX_SVG_PIXMAP_DIM = 1600
_SVG_RENDER_DPI = 220

_SVG_PT_UNIT_RE = re.compile(r"([0-9.]+)\s*pt\b", re.IGNORECASE)
_SVG_FONT_SIZE_RE = re.compile(r"font-size\s*:\s*([0-9.]+(?:pt|px))", re.IGNORECASE)
_WHITESPACE_RUN_RE = re.compile(r"\s+")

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


def _extract_mathml_label_text(node: PageElement) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    name = (node.name or "").lower()
    if name == "annotation":
        return ""
    if name == "mover":
        children = [child for child in node.children if isinstance(child, Tag)]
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
    return "".join(_extract_mathml_label_text(child) for child in node.children)


def _collect_foreignobject_runs(node: PageElement, raw_runs: list[tuple[str, str | None]]) -> None:
    if isinstance(node, NavigableString):
        val = str(node)
        if val:
            raw_runs.append((val, None))
        return
    if not isinstance(node, Tag):
        return
    name = (node.name or "").lower()
    if name == "annotation":
        return
    if name in ("msub", "msup"):
        children = [child for child in node.children if isinstance(child, Tag)]
        if len(children) == 2:
            _collect_foreignobject_runs(children[0], raw_runs)
            script_text = _extract_mathml_label_text(children[1]).strip()
            if script_text:
                raw_runs.append((script_text, "sub" if name == "msub" else "sup"))
            return
    if name == "mover":
        moved = _extract_mathml_label_text(node)
        if moved:
            raw_runs.append((moved, None))
        return
    for child in node.children:
        _collect_foreignobject_runs(child, raw_runs)


def _append_foreignobject_as_svg_text(fo: Tag, parent_el: ET.Element) -> None:
    style = str(fo.get("style") or "")
    font_match = _SVG_FONT_SIZE_RE.search(style)
    font_size = font_match.group(1) if font_match is not None else "9pt"

    try:
        box_height = float(str(fo.get("height") or "10"))
    except ValueError:
        box_height = 10.0
    try:
        box_width = float(str(fo.get("width") or "0"))
    except ValueError:
        box_width = 0.0

    raw_runs: list[tuple[str, str | None]] = []
    _collect_foreignobject_runs(fo, raw_runs)

    merged_runs: list[tuple[str, str | None]] = []
    for txt, kind in raw_runs:
        normalized = _WHITESPACE_RUN_RE.sub(" ", txt)
        if not normalized.strip():
            continue
        if merged_runs and merged_runs[-1][1] == kind and kind is None:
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
    if fo.get("transform"):
        attrs["transform"] = str(fo.get("transform"))

    text_el = ET.SubElement(parent_el, "text", attrs)
    for txt, kind in merged_runs:
        if not txt:
            continue
        if kind == "sub":
            ts = ET.SubElement(text_el, "tspan", {"dy": "2.2", "font-size": "72%"})
            ts.text = txt
            reset = ET.SubElement(text_el, "tspan", {"dy": "-2.2"})
            reset.text = "\u200b"
        elif kind == "sup":
            ts = ET.SubElement(text_el, "tspan", {"dy": "-3.2", "font-size": "72%"})
            ts.text = txt
            reset = ET.SubElement(text_el, "tspan", {"dy": "3.2"})
            reset.text = "\u200b"
        else:
            ts = ET.SubElement(text_el, "tspan")
            ts.text = txt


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


def _pad_svg_viewbox(attrs: dict[str, str]) -> bool:
    if "viewBox" not in attrs:
        return True
    parts = attrs["viewBox"].split()
    if len(parts) != 4:
        return True
    try:
        vx, vy, vw, vh = (float(p) for p in parts)
    except ValueError:
        return True
    if vw <= 0 or vh <= 0:
        return False
    pad = 8.0
    attrs["viewBox"] = f"{vx - pad:.2f} {vy - pad:.2f} {vw + 2 * pad:.2f} {vh + 2 * pad:.2f}"
    attrs["width"] = f"{vw + 2 * pad:.2f}"
    attrs["height"] = f"{vh + 2 * pad:.2f}"
    return True


def _sanitize_svg_attr_value(key_l: str, attr_val: str | list[str]) -> str | None:
    """Return the cleaned value of an allowlisted attribute, or None to drop it."""
    val = " ".join(attr_val) if isinstance(attr_val, list) else str(attr_val)
    if "url(" in val.lower() or "javascript:" in val.lower():
        return None
    if key_l == "style":
        return _sanitize_svg_style(val) or None
    if key_l in ("stroke-dasharray", "stroke-dashoffset"):
        return _SVG_PT_UNIT_RE.sub(r"\1", val)
    return val


def _svg_element_attrs(node: Tag, out_name: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    if out_name == "svg":
        attrs["xmlns"] = "http://www.w3.org/2000/svg"
    for attr_key, attr_val in node.attrs.items():
        key_l = attr_key.lower()
        if key_l not in _ALLOWED_SVG_ATTRS:
            continue
        val = _sanitize_svg_attr_value(key_l, attr_val)
        if val is not None:
            attrs[_SVG_ATTR_CASE.get(key_l, key_l)] = val
    return attrs


def _copy_svg_children(node: Tag, el: ET.Element, out_name: str) -> None:
    for child in node.children:
        if isinstance(child, Tag):
            _copy_svg_node(child, el)
        elif isinstance(child, NavigableString) and out_name in ("text", "tspan"):
            txt = str(child)
            if txt.strip():
                el.text = (el.text or "") + txt


def _copy_svg_node(node: Tag, parent: ET.Element | None) -> ET.Element | None:
    """Copy an allowlisted SVG subtree into ElementTree, dropping everything else."""
    name = (node.name or "").lower()
    if name == "foreignobject":
        if parent is not None:
            _append_foreignobject_as_svg_text(node, parent)
        return None
    if name not in _ALLOWED_SVG_TAGS:
        return None

    out_name = "clipPath" if name == "clippath" else name
    attrs = _svg_element_attrs(node, out_name)
    if out_name == "svg" and not _pad_svg_viewbox(attrs):
        return None

    el = ET.Element(out_name, attrs) if parent is None else ET.SubElement(parent, out_name, attrs)
    if out_name == "svg":
        ET.SubElement(
            el,
            "rect",
            {"x": "-9999", "y": "-9999", "width": "19998", "height": "19998", "fill": "#ffffff"},
        )
    _copy_svg_children(node, el, out_name)
    return el


def _sanitize_inline_svg_bytes(svg_tag: Tag) -> bytes | None:
    raw_len = len(str(svg_tag))
    if raw_len == 0 or raw_len > _MAX_SVG_INPUT_BYTES:
        return None
    root = _copy_svg_node(svg_tag, None)
    if root is None:
        return None
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _rasterize_inline_svg_to_png(svg_tag: Tag) -> bytes | None:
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


def render_inline_svg(
    tag: Tag,
    *,
    classes: set[str],
    figure_collector: FigureCollector | None = None,
) -> str:
    if "ltx_picture" not in classes:
        return ""
    if figure_collector is None or len(figure_collector.figures) >= _MAX_INLINE_SVG_FIGURES:
        return _INLINE_SVG_PLACEHOLDER
    png_bytes = _rasterize_inline_svg_to_png(tag)
    if not png_bytes:
        return _INLINE_SVG_PLACEHOLDER
    digest = hashlib.sha256(png_bytes).hexdigest()[:16]
    filename = f"svg_{digest}.png"
    figure_collector.figures[filename] = png_bytes
    return f"![Figure]({figure_collector.prefix}{filename})"
