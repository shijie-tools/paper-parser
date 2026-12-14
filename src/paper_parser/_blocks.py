"""Render block elements as Markdown: paragraphs, lists, quotes, headings, figures, references."""

import re

from bs4 import NavigableString, PageElement, Tag

from paper_parser._dom import _STRIP_CLASSES, _STRIP_TAGS, _tag_classes
from paper_parser._equations import render_math
from paper_parser._images import _render_image, _render_image_object
from paper_parser._inline import (
    NOTE_LABEL_ATTR,
    _is_unmarked_footnotetext,
    _note_text,
    _render_caption,
    _render_inline,
    _render_note_paragraph,
)
from paper_parser._listings import _render_listing
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._tables import _render_table
from paper_parser._text import dynamic_fence, normalize_inline_ws, normalize_lines

_LISTING_CLASSES = frozenset({"ltx_listing", "ltx_lstlisting", "ltx_algorithm"})

_UNORDERED_ITEM_MARKER_RE = re.compile(r"^[•◦▪▫●○■□·\-–—*]+$")
_ORDERED_ITEM_MARKER_RE = re.compile(r"^\(?[0-9A-Za-zivxlcdmIVXLCDM]{1,6}[.)]?$")
_IMAGE_LINK_RE = re.compile(r"!\[(?:\\.|[^\\\]])*\]\([^\s()]+\)")
# A display formula as render_math writes it into inline text: "\n$$\nx=1\n$$\n".
_DISPLAY_MATH_RE = re.compile(r"\n\$\$\n(.*?)\n\$\$\n", re.DOTALL)


def _is_redundant_list_marker(tag: Tag, *, ordered: bool) -> bool:
    if "ltx_tag_item" not in _tag_classes(tag):
        return False
    marker = normalize_inline_ws(tag.get_text(" ", strip=True))
    if not marker:
        return True
    if ordered:
        return bool(_ORDERED_ITEM_MARKER_RE.fullmatch(marker))
    return bool(_UNORDERED_ITEM_MARKER_RE.fullmatch(marker))


def _render_list(tag: Tag, *, ordered: bool, base_url: str | None = None) -> str:
    items: list[str] = []
    idx = 1
    for child in tag.children:
        if not isinstance(child, Tag) or (child.name or "").lower() != "li":
            continue
        parts = [
            _render_inline(sub, base_url=base_url)
            for sub in child.children
            if not (isinstance(sub, Tag) and _is_redundant_list_marker(sub, ordered=ordered))
        ]
        text = normalize_lines("".join(parts))
        if not text:
            continue
        prefix = f"{idx}. " if ordered else "- "
        # Lines after a hard break stay in the item, indented to its content.
        items.append(prefix + text.replace("\n", "\n" + " " * len(prefix)))
        idx += 1
    return "\n".join(items)


def _is_citation_only(node: Tag) -> bool:
    """True for a paragraph of nothing but citations: how LaTeXML renders a \\nocite list (works
    put in the bibliography without being cited), a run of bare reference numbers like "2417"."""
    has_citation = False
    for child in node.children:
        if isinstance(child, Tag) and (child.name or "").lower() == "cite":
            has_citation = True
        elif not isinstance(child, NavigableString) or child.strip():
            return False
    return has_citation


def _render_paragraph(
    node: Tag,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    if _is_citation_only(node):
        return ""
    rendered = _render_inline(node, base_url=base_url, figure_collector=figure_collector)
    # The split alternates paragraph text and the LaTeX of each display formula between them.
    parts = _DISPLAY_MATH_RE.split(rendered)
    blocks: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2:
            blocks.append(f"$$\n{part}\n$$")
        elif text := normalize_lines(part):
            blocks.append(text)
    return "\n\n".join(blocks)


def _render_heading(node: Tag, name: str, classes: set[str], *, base_url: str | None = None) -> str:
    heading_text = normalize_inline_ws(_render_inline(node, base_url=base_url, font_spans=False))
    if not heading_text:
        return ""
    if "ltx_title_abstract" in classes or heading_text.lower() == "abstract":
        return "## Abstract"
    return f"{'#' * int(name[1])} {heading_text}"


def _render_bibliography(node: Tag, *, base_url: str | None = None) -> str:
    """Render a LaTeXML bibliography as `## References` with one `- <tag> <entry>` line per item.

    Keeping the reference list lets numeric citations such as "[34]" be resolved to a paper.
    """
    entries: list[str] = []
    for item in node.find_all(class_="ltx_bibitem"):
        # Children are the tag span ("[13]" or "Ahmad et al. (2021)") followed by the bibblocks;
        # joining with spaces keeps adjacent blocks from running together.
        parts = [
            _render_inline(child, base_url=base_url, font_spans=False) for child in item.children
        ]
        entry = normalize_inline_ws(" ".join(parts))
        if entry:
            entries.append(f"- {entry}")
    if not entries:
        return ""
    return "## References\n\n" + "\n".join(entries)


def _render_child_blocks(
    node: Tag,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    top: bool = False,
) -> str:
    parts = [
        _render_block(child, base_url=base_url, figure_collector=figure_collector, top=top)
        for child in node.children
    ]
    return "\n\n".join(part for part in parts if part)


def _with_footnotes(rendered: str, node: Tag, *, base_url: str | None) -> str:
    """Follow a block with the definitions of the footnotes it refers to, one per line, in mark
    order, then with each footnotetext in it that no mark points to, as a paragraph.

    They go right after the block, never at the end of the document: callers split documents by
    section, and a definition must stay in the section of its reference.
    """
    definitions: list[str] = []
    paragraphs: list[str] = []
    for note in node.find_all(class_="ltx_note"):
        label = note.get(NOTE_LABEL_ATTR)
        if isinstance(label, str) and f"[^{label}]" in rendered:
            definitions.append(f"[^{label}]: {_note_text(note, base_url=base_url)}")
        elif _is_unmarked_footnotetext(note):
            paragraphs.append(_render_note_paragraph(note, base_url=base_url))
    parts = [rendered, "\n".join(definitions), *paragraphs]
    return "\n\n".join(part for part in parts if part)


def _render_flex_row(
    cells: list[PageElement],
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    """Render one flex-figure row; a row of two or more image-only cells stays one paragraph."""
    parts = [
        _render_block(cell, base_url=base_url, figure_collector=figure_collector) for cell in cells
    ]
    if len(parts) >= 2 and all(_IMAGE_LINK_RE.fullmatch(part) for part in parts):
        return " ".join(parts)
    return "\n\n".join(part for part in parts if part)


def _render_flex_figure(
    node: Tag,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    """Render a LaTeXML `ltx_flex_figure` row by row; `ltx_flex_break` starts a new row."""
    rows: list[list[PageElement]] = [[]]
    for child in node.children:
        if isinstance(child, Tag) and "ltx_flex_break" in _tag_classes(child):
            rows.append([])
        elif isinstance(child, Tag) or str(child).strip():
            rows[-1].append(child)
    parts = [
        _render_flex_row(row, base_url=base_url, figure_collector=figure_collector) for row in rows
    ]
    return "\n\n".join(part for part in parts if part)


def _render_blockquote(
    node: Tag,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    inner = _render_child_blocks(node, base_url=base_url, figure_collector=figure_collector)
    if not inner:
        return ""
    return "\n".join(f"> {line}" if line else ">" for line in inner.splitlines())


def _render_pre(node: Tag) -> str:
    code = node.get_text("", strip=False).strip("\n")
    if not code.strip():
        return ""
    fence = dynamic_fence(code)
    return f"{fence}\n{code}\n{fence}"


def _render_element_by_name(
    node: Tag,
    name: str,
    classes: set[str],
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str | None:
    """Render a block element by tag name; None for a generic container."""
    if name == "math":
        return render_math(node).strip()
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    if name in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return _render_heading(node, name, classes, base_url=base_url)
    if name == "p":
        return _render_paragraph(node, base_url=base_url, figure_collector=figure_collector)
    if name == "table":
        return _render_table(node, base_url=base_url)
    if name == "figcaption" or "ltx_caption" in classes:
        return _render_caption(node, base_url=base_url)
    if name == "blockquote":
        return _render_blockquote(node, base_url=base_url, figure_collector=figure_collector)
    if name == "ul":
        return _render_list(node, ordered=False, base_url=base_url)
    if name == "ol":
        return _render_list(node, ordered=True, base_url=base_url)
    if name == "pre":
        return _render_pre(node)
    if name == "figure":
        return _render_child_blocks(node, base_url=base_url, figure_collector=figure_collector)
    return None


def _render_leaf_block(
    node: Tag,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str | None:
    """Render a block that is not a plain container; None means its children are the blocks."""
    name = (node.name or "").lower()
    classes = _tag_classes(node)
    if name == "svg":
        return render_inline_svg(node, classes=classes, figure_collector=figure_collector)
    if name in _STRIP_TAGS or (classes & _STRIP_CLASSES):
        return ""
    if "ltx_bibliography" in classes:
        return _render_bibliography(node, base_url=base_url)
    if "ltx_note" in classes:
        return _render_note_paragraph(node, base_url=base_url)
    if classes & _LISTING_CLASSES:
        return _render_listing(node)
    if "ltx_flex_figure" in classes:
        return _render_flex_figure(node, base_url=base_url, figure_collector=figure_collector)
    return _render_element_by_name(
        node, name, classes, base_url=base_url, figure_collector=figure_collector
    )


def _render_block(
    node: PageElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    top: bool = False,
) -> str:
    """Render node as Markdown blocks.

    top is True for blocks at document level, outside any paragraph, list, table or figure: each
    of them is followed by the definitions of the footnotes in it.
    """
    if isinstance(node, NavigableString):
        return normalize_inline_ws(str(node))
    if not isinstance(node, Tag) or node.attrs is None:
        return ""
    if not top and _is_unmarked_footnotetext(node):
        # The top-level block around it prints it after itself, in _with_footnotes.
        return ""
    rendered = _render_leaf_block(node, base_url=base_url, figure_collector=figure_collector)
    if rendered is None:
        return _render_child_blocks(
            node, base_url=base_url, figure_collector=figure_collector, top=top
        )
    return _with_footnotes(rendered, node, base_url=base_url) if top else rendered
