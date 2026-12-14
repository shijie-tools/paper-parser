"""Render inline content as Markdown: emphasis, code, links, math, SVG, notes and captions."""

import re
from typing import NamedTuple

from bs4 import NavigableString, PageElement, Tag

from paper_parser._dom import _STRIP_CLASSES, _STRIP_TAGS, _tag_classes
from paper_parser._equations import render_math
from paper_parser._images import _render_image, _render_image_object
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._text import inline_code_ticks, normalize_inline_ws

_LTX_NOTE_META_CLASSES = frozenset({"ltx_note_mark", "ltx_note_type"})

_LTX_TAG_CLASS_RE = re.compile(r"^ltx_tag")
_CAPTION_LABEL_RE = re.compile(
    r"^(?P<label>(?:Figure|Fig\.|Table|Algorithm|Listing)\s+[A-Za-z0-9.]+)\s*(?P<sep>[:.])?\s*(?P<rest>.*)$",
    re.IGNORECASE | re.DOTALL,
)


def _render_ltx_note(tag: Tag, *, base_url: str | None = None) -> str:
    if _tag_classes(tag) & _STRIP_CLASSES:
        return ""
    content = tag.find(class_="ltx_note_content") or tag.find(class_="ltx_note_outer") or tag
    parts: list[str] = []
    for child in content.children:
        if isinstance(child, Tag):
            child_classes = _tag_classes(child)
            if child_classes & _STRIP_CLASSES or child_classes & _LTX_NOTE_META_CLASSES:
                continue
            parts.append(_render_inline(child, base_url=base_url))
        elif isinstance(child, NavigableString):
            parts.append(str(child))
    cleaned = normalize_inline_ws("".join(parts))
    return f" ({cleaned})" if cleaned else ""


def _render_special_inline(
    node: Tag,
    name: str,
    classes: set[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
) -> str | None:
    """Render inline elements with dedicated handling; None means render children as text."""
    if name == "svg":
        return render_inline_svg(node, classes=classes, figure_collector=figure_collector)
    if name in _STRIP_TAGS or (classes & _STRIP_CLASSES):
        return ""
    if "ltx_note" in classes:
        return _render_ltx_note(node, base_url=base_url)
    if "ltx_note_type" in classes:
        return ""
    if name == "math":
        return render_math(node)
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    if name == "br":
        return "\n"
    return None


def _wrap_emphasis(inner: str, marker: str) -> str:
    """Wrap inner in a Markdown emphasis marker, leaving its outer whitespace outside.

    Text that already starts or ends with `*` (emphasis nested in emphasis) is left as is: `***x***`
    does not read back as bold italic.
    """
    core = inner.strip()
    if not core or core.startswith("*") or core.endswith("*"):
        return inner
    lead = inner[: len(inner) - len(inner.lstrip())]
    trail = inner[len(inner.rstrip()) :]
    return f"{lead}{marker}{core}{marker}{trail}"


def _inline_code(inner: str) -> str:
    cleaned = inner.strip()
    if not cleaned:
        return ""
    ticks = inline_code_ticks(cleaned)
    pad = " " if cleaned.startswith("`") or cleaned.endswith("`") else ""
    return f"{ticks}{pad}{cleaned}{pad}{ticks}"


def _wrap_inline_text(name: str, classes: set[str], inner: str, *, font_spans: bool) -> str:
    """Apply Markdown emphasis / code / link-text formatting to rendered children."""
    if name in ("strong", "b"):
        return _wrap_emphasis(inner, "**")
    if name in ("em", "i"):
        return _wrap_emphasis(inner, "*")
    if name == "code":
        return _inline_code(inner)
    # LaTeXML's typewriter text; with math in it, code would show the TeX raw.
    if font_spans and name == "span" and "ltx_font_typewriter" in classes and "$" not in inner:
        return _inline_code(inner)
    if name == "a":
        return inner.strip()
    return inner


class _Font(NamedTuple):
    bold: bool = False
    italic: bool = False


_FONT_CLASSES = frozenset(
    {"ltx_font_bold", "ltx_font_medium", "ltx_font_italic", "ltx_font_upright"}
)


def _is_font_span(node: PageElement) -> bool:
    return (
        isinstance(node, Tag)
        and node.attrs is not None
        and (node.name or "").lower() == "span"
        and bool(_tag_classes(node) & _FONT_CLASSES)
    )


def _font_within(classes: set[str], outer: _Font) -> _Font:
    return _Font(
        bold=("ltx_font_bold" in classes or outer.bold) and "ltx_font_medium" not in classes,
        italic=("ltx_font_italic" in classes or outer.italic) and "ltx_font_upright" not in classes,
    )


def _font_runs(
    node: Tag, font: _Font, *, base_url: str | None, figure_collector: FigureCollector | None
) -> list[tuple[str, _Font]]:
    runs: list[tuple[str, _Font]] = []
    for child in node.children:
        if isinstance(child, Tag) and _is_font_span(child):
            inner_font = _font_within(_tag_classes(child), font)
            runs.extend(
                _font_runs(child, inner_font, base_url=base_url, figure_collector=figure_collector)
            )
        else:
            runs.append(
                (_render_inline(child, base_url=base_url, figure_collector=figure_collector), font)
            )
    return runs


def _render_font_span(
    node: Tag, *, base_url: str | None, figure_collector: FigureCollector | None
) -> str:
    """Render a LaTeXML bold/italic span (\\textbf, \\textit) as Markdown emphasis.

    Spans nest, and an inner \\textmd or \\textup span switches bold or italic back off
    ("**38.3** (+5.6)", arXiv 2112.12750v1), so each run of text is wrapped for its own font.
    Bold italic shows as bold: `***x***` does not read back.
    """
    font = _font_within(_tag_classes(node), _Font())
    merged: list[tuple[str, _Font]] = []
    for text, run_font in _font_runs(
        node, font, base_url=base_url, figure_collector=figure_collector
    ):
        if merged and merged[-1][1] == run_font:
            merged[-1] = (merged[-1][0] + text, run_font)
        else:
            merged.append((text, run_font))
    parts: list[str] = []
    for text, run_font in merged:
        if run_font.bold:
            parts.append(_wrap_emphasis(text, "**"))
        elif run_font.italic:
            parts.append(_wrap_emphasis(text, "*"))
        else:
            parts.append(text)
    return "".join(parts)


def _render_inline(
    node: PageElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    font_spans: bool = True,
) -> str:
    """Render node as inline Markdown; font_spans False leaves LaTeXML bold/italic/typewriter text
    plain, for headings, caption labels and references."""
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag) or node.attrs is None:
        return ""

    name = (node.name or "").lower()
    classes = _tag_classes(node)
    special = _render_special_inline(
        node, name, classes, base_url=base_url, figure_collector=figure_collector
    )
    if special is not None:
        return special
    if font_spans and _is_font_span(node):
        return _render_font_span(node, base_url=base_url, figure_collector=figure_collector)

    inner = "".join(
        _render_inline(
            child, base_url=base_url, figure_collector=figure_collector, font_spans=font_spans
        )
        for child in node.children
    )
    return _wrap_inline_text(name, classes, inner, font_spans=font_spans)


def _render_caption(tag: Tag, *, base_url: str | None = None) -> str:
    tag_span = tag.find(class_=_LTX_TAG_CLASS_RE)
    if tag_span is not None:
        label = normalize_inline_ws(_render_inline(tag_span, base_url=base_url, font_spans=False))
        rest_parts = [
            _render_inline(child, base_url=base_url)
            for child in tag.children
            if child is not tag_span
        ]
        rest = normalize_inline_ws("".join(rest_parts))
        if label:
            return f"**{label}** {rest}".strip() if rest else f"**{label}**"

    text = normalize_inline_ws(_render_inline(tag, base_url=base_url, font_spans=False))
    if not text:
        return ""
    match = _CAPTION_LABEL_RE.match(text)
    if match is not None:
        label = match.group("label").strip()
        sep = match.group("sep") or ":"
        rest = match.group("rest").strip()
        return f"**{label}{sep}** {rest}".strip() if rest else f"**{label}{sep}**"
    return f"**{text}**"
