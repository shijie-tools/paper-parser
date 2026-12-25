import hashlib
import logging
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from lxml import html as lxml_html
from lxml.html import HtmlElement

from paper_parser._dom import (
    _STRIP_CLASSES,
    _STRIP_TAGS,
    Node,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
)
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
# Positive SVG numeric lengths with optional px/pt unit ("33.89", "12.24px", "10pt").
_SVG_LENGTH_RE = re.compile(r"^([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(px|pt)?$", re.IGNORECASE)
# SVG path drawing commands ("M -16.39 -6.19 L 16.39 -6.19" -> 2; circle path -> 7).
_SVG_PATH_CMD_RE = re.compile(r"[A-Za-z]")
# How far a foreignObject subscript drops and a superscript rises (SVG `dy`), then the shift back.
_SCRIPT_SHIFTS = {"sub": ("2.2", "-2.2"), "sup": ("-3.2", "3.2")}
# Standard TeX/MathML `<mover>` accents mapped to Unicode combining marks for rasterized SVG labels.
_MATHML_OVER_ACCENTS: dict[str, str] = {
    "~": "\u0303",
    "˜": "\u0303",
    "∼": "\u0303",
    "^": "\u0302",
    "ˆ": "\u0302",
    "¯": "\u0304",
    "−": "\u0304",
    "-": "\u0304",
    "˙": "\u0307",
    "⋅": "\u0307",
    ".": "\u0307",
    "¨": "\u0308",
    "→": "\u20d7",
    "⃗": "\u20d7",
    "ˇ": "\u030c",
    "´": "\u0301",
    "`": "\u0300",
    "˘": "\u0306",
}

# Inline text-decoration SVGs emitted by LaTeXML for TikZ/PGF underlines, circled numbers, pills,
# and framed badges (arXiv 2510.12764v2 #S5.T2 dashed underlines, 2603.04892 #S5.T5 circled digits).
_SVG_SHAPE_TAGS = frozenset({"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"})
_SVG_DISALLOWED_INLINE_TAGS = frozenset(
    {"svg", "text", "image", "use", "marker", "pattern", "filter", "mask"}
)
_SVG_DISALLOWED_INLINE_CLASSES = frozenset({"ltx_nestedsvg", "ltx_tikzmatrix"})
_SVG_FOREIGNOBJECT_BLOCK_TAGS = frozenset(
    {
        "blockquote",
        "div",
        "dl",
        "figure",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "img",
        "object",
        "ol",
        "p",
        "pre",
        "svg",
        "table",
        "ul",
    }
)
_SVG_FOREIGNOBJECT_BLOCK_CLASSES = frozenset(
    {
        "ltx_algorithm",
        "ltx_bibliography",
        "ltx_figure",
        "ltx_listing",
        "ltx_minipage",
        "ltx_tabular",
    }
)
_INLINE_TEXT_CONTEXT_TAGS = frozenset(
    {
        "blockquote",
        "dd",
        "dt",
        "figcaption",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
        "p",
        "td",
        "th",
    }
)
_INLINE_TEXT_CONTEXT_CLASSES = frozenset(
    {"ltx_bibitem", "ltx_caption", "ltx_keywords", "ltx_note", "ltx_td", "ltx_th"}
)
_MAX_INLINE_TEXT_SVG_SHAPES = 4
_MAX_INLINE_TEXT_SVG_PATH_COMMANDS = 64
_MAX_INLINE_TEXT_SVG_HEIGHT = 40.0
_MAX_INLINE_TEXT_SVG_FO_HEIGHT = 32.0
_MAX_INLINE_TEXT_SVG_PAD_X = 28.0
_MAX_INLINE_TEXT_SVG_PAD_Y = 24.0
_MAX_INLINE_TEXT_SVG_FALLBACK_WIDTH = 120.0
_MAX_INLINE_TEXT_SVG_FALLBACK_HEIGHT = 32.0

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


def _parse_svg_length(raw: str | None) -> float | None:
    if not raw:
        return None
    match = _SVG_LENGTH_RE.match(raw.strip())
    if match is None:
        return None
    val = float(match.group(1))
    if not math.isfinite(val) or val <= 0:
        return None
    unit = match.group(2)
    return val * (4.0 / 3.0) if unit and unit.lower() == "pt" else val


def _svg_dimensions(svg_tag: HtmlElement) -> tuple[float, float, float] | None:
    """Return `(coord_width, coord_height, visual_height)` for `svg_tag`, else None."""
    width_attr = _parse_svg_length(svg_tag.get("width"))
    height_attr = _parse_svg_length(svg_tag.get("height"))
    raw_vb = svg_tag.get("viewbox") or svg_tag.get("viewBox")
    if raw_vb:
        parts = raw_vb.split()
        if len(parts) == 4:
            try:
                vw, vh = float(parts[2]), float(parts[3])
            except ValueError:
                vw = vh = 0.0
            if math.isfinite(vw) and math.isfinite(vh) and vw > 0 and vh > 0:
                return vw, vh, (height_attr if height_attr is not None else vh)
    if width_attr is not None and height_attr is not None:
        return width_attr, height_attr, height_attr
    return None


def _figure_paragraph_has_prose(paragraph: HtmlElement) -> bool:
    """True when a `<p>` inside a non-table `<figure>` carries prose outside inline SVGs."""
    if paragraph.text and paragraph.text.strip():
        return True
    stack: list[HtmlElement] = list(paragraph)
    while stack:
        el = stack.pop()
        if el.tail and el.tail.strip():
            return True
        name = _tag_name(el)
        if name in ("svg", "img", "object") or name in _STRIP_TAGS:
            continue
        if _tag_classes(el) & _STRIP_CLASSES:
            continue
        if name == "math":
            return True
        if el.text and el.text.strip():
            return True
        if len(el):
            stack.extend(el)
    return False


def _is_inline_svg_context(svg_tag: HtmlElement) -> bool:
    """True when `svg_tag` sits inside inline text content rather than as a standalone figure."""
    paragraph: HtmlElement | None = None
    for anc in svg_tag.iterancestors():
        name = _tag_name(anc)
        classes = _tag_classes(anc)
        if name == "figure" or "ltx_flex_figure" in classes or "ltx_figure" in classes:
            if paragraph is not None:
                return bool(
                    classes & {"ltx_table", "ltx_flex_table"}
                ) or _figure_paragraph_has_prose(paragraph)
            return False
        if name == "p":
            if paragraph is None:
                paragraph = anc
            continue
        if name in _INLINE_TEXT_CONTEXT_TAGS or (classes & _INLINE_TEXT_CONTEXT_CLASSES):
            return True
    return paragraph is not None


def _svg_fits_inline_bounds(svg_tag: HtmlElement, fo: HtmlElement) -> bool:
    dims = _svg_dimensions(svg_tag)
    if dims is None:
        return False
    coord_w, coord_h, visual_h = dims
    if visual_h > _MAX_INLINE_TEXT_SVG_HEIGHT or coord_h > _MAX_INLINE_TEXT_SVG_HEIGHT:
        return False
    fo_w = _parse_svg_length(fo.get("width"))
    fo_h = _parse_svg_length(fo.get("height"))
    if fo_w is not None and fo_h is not None:
        return (
            fo_h <= _MAX_INLINE_TEXT_SVG_FO_HEIGHT
            and coord_w - fo_w <= _MAX_INLINE_TEXT_SVG_PAD_X
            and coord_h - fo_h <= _MAX_INLINE_TEXT_SVG_PAD_Y
        )
    return (
        coord_w <= _MAX_INLINE_TEXT_SVG_FALLBACK_WIDTH
        and coord_h <= _MAX_INLINE_TEXT_SVG_FALLBACK_HEIGHT
    )


def _foreignobject_has_inline_content(fo: HtmlElement) -> bool:
    """True when `fo` holds non-empty inline phrasing/math content and no block/media nodes."""
    has_content = bool(fo.text and fo.text.strip())
    stack: list[HtmlElement] = list(fo)
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        classes = _tag_classes(el)
        if (
            name in _SVG_FOREIGNOBJECT_BLOCK_TAGS
            or (classes & _SVG_FOREIGNOBJECT_BLOCK_CLASSES)
            or (name != "span" and "ltx_lstlisting" in classes)
        ):
            return False
        if el.tail and el.tail.strip():
            has_content = True
        if name in _STRIP_TAGS or name == "annotation" or (classes & _STRIP_CLASSES):
            continue
        if name == "math":
            if (el.get("alttext") or "").strip() or any(t.strip() for t in el.itertext()):
                has_content = True
            continue
        if el.text and el.text.strip():
            has_content = True
        if len(el):
            stack.extend(el)
    return has_content


def inline_text_svg_foreignobject(svg_tag: HtmlElement) -> HtmlElement | None:
    """Return the single `<foreignObject>` of an inline text-decoration `svg.ltx_picture`, else
    None so genuine vector diagrams remain on the SVG figure path."""
    if not _has_class(svg_tag, "ltx_picture") or not _is_inline_svg_context(svg_tag):
        return None
    fo: HtmlElement | None = None
    shape_count = 0
    path_commands = 0
    stack: list[HtmlElement] = list(svg_tag)
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "foreignobject":
            if fo is not None:
                return None
            fo = el
            continue
        if name in _SVG_DISALLOWED_INLINE_TAGS or (
            _tag_classes(el) & _SVG_DISALLOWED_INLINE_CLASSES
        ):
            return None
        if name in _SVG_SHAPE_TAGS:
            shape_count += 1
            if shape_count > _MAX_INLINE_TEXT_SVG_SHAPES:
                return None
            if name == "path" and (d_attr := el.get("d")):
                path_commands += len(_SVG_PATH_CMD_RE.findall(d_attr))
                if path_commands > _MAX_INLINE_TEXT_SVG_PATH_COMMANDS:
                    return None
        if len(el):
            stack.extend(el)
    if fo is None:
        return None
    if not _svg_fits_inline_bounds(svg_tag, fo) or not _foreignobject_has_inline_content(fo):
        return None
    return fo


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
            if (accent := _MATHML_OVER_ACCENTS.get(over)) is not None:
                return f"{base}{accent}"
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
