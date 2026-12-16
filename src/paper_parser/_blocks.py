"""Render block elements as Markdown: paragraphs, lists, quotes, headings, figures, references."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Literal

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    _STRIP_CLASSES,
    _STRIP_TAGS,
    Node,
    _find_all_by_class,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
    _text_content,
)
from paper_parser._equations import EQUATION_TABLE_CLASSES, render_math
from paper_parser._images import _render_image, _render_image_object
from paper_parser._inline import (
    NOTE_LABEL_ATTR,
    _is_unmarked_footnotetext,
    _note_text,
    _render_bibitem,
    _render_caption,
    _render_inline,
    _render_note_paragraph,
)
from paper_parser._listings import _render_listing
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._tables import _render_table
from paper_parser._text import (
    dynamic_fence,
    normalize_inline_ws,
    normalize_lines,
    normalize_markdown,
)

type _BlockType = Literal[
    "heading",
    "paragraph",
    "equation",
    "figure",
    "table",
    "list",
    "quote",
    "code",
    "references",
]
type _BlockPart = Literal["abstract", "body", "appendix", "references"]


@dataclass(frozen=True)
class Block:
    """One top-level block of a converted paper, in document order."""

    id: str | None
    type: Literal[
        "heading",
        "paragraph",
        "equation",
        "figure",
        "table",
        "list",
        "quote",
        "code",
        "references",
    ]
    part: Literal["abstract", "body", "appendix", "references"]
    level: int | None
    markdown: str


_LISTING_CLASSES = frozenset({"ltx_listing", "ltx_lstlisting", "ltx_algorithm"})
# Algorithm and listing floats wrap their code in <figure class="ltx_float ltx_float_algorithm">
# or <figure class="ltx_float ltx_float_listing"> (arXiv 2503.11470v1 #alg1).
_CODE_FLOAT_CLASSES = _LISTING_CLASSES | {"ltx_float_algorithm", "ltx_float_listing"}
_TAG_BLOCK_TYPES: dict[str, _BlockType] = {
    "blockquote": "quote",
    "figcaption": "paragraph",
    "h1": "heading",
    "h2": "heading",
    "h3": "heading",
    "h4": "heading",
    "h5": "heading",
    "h6": "heading",
    "img": "figure",
    "math": "equation",
    "object": "figure",
    "ol": "list",
    "p": "paragraph",
    "pre": "code",
    "svg": "figure",
    "ul": "list",
}

_UNORDERED_ITEM_MARKER_RE = re.compile(r"^[•◦▪▫●○■□·\-–—*]+$")
# The labels LaTeXML prints for enumerate items (ltx_tag_item) that Markdown numbering repeats:
# "1." by default, "1", "1)" or "(1)" from custom labels. Letters and roman numerals ("(a)",
# arXiv 2308.12950v3 #S2.I1.i3.I1.i1; "ii.") are not numbers Markdown can print.
_NUMBERED_ITEM_LABEL_RE = re.compile(r"\d+[.)]?|\(\d+\)")
_IMAGE_LINK_RE = re.compile(r"!\[(?:\\.|[^\\\]])*\]\([^\s()]+\)")
# A display formula as render_math writes it into inline text: "\n$$\nx=1\n$$\n".
_DISPLAY_MATH_RE = re.compile(r"\n\$\$\n(.*?)\n\$\$\n", re.DOTALL)
# The blocks a list item can hold: paragraphs, nested lists and numbered display equations.
# arXiv 2308.12950v3 #S2.I1.i3 holds <p> then <ol>; 2404.19245v2 #A1.I4.i1 holds <p>, then
# <table class="ltx_equation ltx_eqn_table">, then more <p>.
_ITEM_BLOCK_TAGS = frozenset({"p", "ul", "ol", "dl"})
_EQUATION_TABLE_CLASSES = frozenset({"ltx_equation", "ltx_equationgroup"})
# A list set in columns puts its items in one ltx_minipage block per column, inside the <ul>
# (arXiv 2402.19173v1 #S4.I1.i1.I1.1).
_LIST_COLUMN_CLASS = "ltx_minipage"
# Block/media tags that distinguish a real figure or table body from a caption-only `<figure>`
# emitted for `\captionof{table}` (arXiv 2512.14480 #S4.F3.fig2). Inline `<svg class="ltx_picture">`
# is checked separately before `_STRIP_TAGS`.
_FLOAT_CONTENT_TAGS = frozenset(
    {"img", "object", "table", "math", "pre", "p", "ul", "ol", "blockquote", "figure"}
)
# Leaf block tags that `_BlockCollector.collect` renders atomically rather than descending into.
_ATOMIC_BLOCK_TAGS = frozenset(
    {"table", "blockquote", "ul", "ol", "p", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}
)
_NON_COMPOUND_CLASSES = _CODE_FLOAT_CLASSES | {"ltx_bibliography", "ltx_note"}


def _is_redundant_list_marker(tag: HtmlElement, *, ordered: bool) -> bool:
    if not _has_class(tag, "ltx_tag_item"):
        return False
    marker = normalize_inline_ws(_text_content(tag, sep=" ", strip=True))
    if not marker:
        return True
    if ordered:
        return bool(_NUMBERED_ITEM_LABEL_RE.fullmatch(marker))
    return bool(_UNORDERED_ITEM_MARKER_RE.fullmatch(marker))


def _is_numbered_item(item: HtmlElement) -> bool:
    """True for an `<ol>` item Markdown can number: its printed label is an arabic number, or it
    has none. Any other item becomes a `- ` item that keeps its label."""
    for child in item:
        if _has_class(child, "ltx_tag_item"):
            return _is_redundant_list_marker(child, ordered=True)
    return True


def _is_item_block(node: HtmlElement) -> bool:
    name = _tag_name(node)
    return name in _ITEM_BLOCK_TAGS or (
        name == "table" and bool(_tag_classes(node) & _EQUATION_TABLE_CLASSES)
    )


def _count_item_blocks(node: HtmlElement) -> int:
    """Count the blocks in a list item, not those inside them (a nested list is one block)."""
    count = 0
    for child in node:
        count += 1 if _is_item_block(child) else _count_item_blocks(child)
    return count


def _render_item_blocks(item: HtmlElement, *, ordered: bool, base_url: str | None) -> str:
    """Render a list item that holds several blocks as blocks, its printed marker (if it is not
    the list's own) leading the first one."""
    marker = ""
    blocks: list[str] = []
    for child in _iter_children(item):
        if isinstance(child, HtmlElement) and _has_class(child, "ltx_tag_item"):
            if not _is_redundant_list_marker(child, ordered=ordered):
                marker = normalize_inline_ws(_render_inline(child, base_url=base_url))
        elif rendered := _render_block(child, base_url=base_url):
            blocks.append(rendered)
    if marker:
        blocks[:1] = [" ".join([marker, *blocks[:1]])]
    return "\n\n".join(blocks)


def _render_item(item: HtmlElement, *, ordered: bool, base_url: str | None) -> str:
    if _count_item_blocks(item) > 1:
        return _render_item_blocks(item, ordered=ordered, base_url=base_url)
    parts = [
        _render_inline(sub, base_url=base_url)
        for sub in _iter_children(item)
        if not (isinstance(sub, HtmlElement) and _is_redundant_list_marker(sub, ordered=ordered))
    ]
    return normalize_lines("".join(parts))


def _list_items(tag: HtmlElement) -> list[HtmlElement]:
    """The `<li>` items of a list in document order, including those set in columns."""
    items: list[HtmlElement] = []
    for child in tag:
        if _tag_name(child) == "li":
            items.append(child)
        elif _has_class(child, _LIST_COLUMN_CLASS):
            items.extend(_list_items(child))
    return items


def _render_list(tag: HtmlElement, *, ordered: bool, base_url: str | None = None) -> str:
    """Render a list, one item per line; an item's first block sits on its marker line, its
    further blocks (and lines after a hard break) follow indented to its content."""
    items: list[str] = []
    idx = 1
    for child in _list_items(tag):
        numbered = ordered and _is_numbered_item(child)
        text = _render_item(child, ordered=numbered, base_url=base_url)
        if not text:
            continue
        prefix = f"{idx}. " if numbered else "- "
        indent = " " * len(prefix)
        first, *rest = text.split("\n")
        items.append("\n".join([prefix + first, *(indent + ln if ln else ln for ln in rest)]))
        idx += 1
    return "\n".join(items)


def _is_citation_only(node: HtmlElement) -> bool:
    """True for a paragraph of nothing but citations: how LaTeXML renders a \\nocite list (works
    put in the bibliography without being cited), a run of bare reference numbers like "2417"."""
    has_citation = False
    for child in _iter_children(node):
        if isinstance(child, HtmlElement) and _tag_name(child) == "cite":
            has_citation = True
        elif not isinstance(child, str) or child.strip():
            return False
    return has_citation


def _render_paragraph(
    node: HtmlElement,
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


def _render_heading(
    node: HtmlElement, name: str, classes: set[str], *, base_url: str | None = None
) -> str:
    heading_text = normalize_inline_ws(_render_inline(node, base_url=base_url, font_spans=False))
    if not heading_text:
        return ""
    if "ltx_title_abstract" in classes or heading_text.lower() == "abstract":
        return "## Abstract"
    return f"{'#' * int(name[1])} {heading_text}"


def _render_bibliography(node: HtmlElement, *, base_url: str | None = None) -> str:
    """Render a LaTeXML bibliography as `## References` with one `- <tag> <entry>` line per item.

    Keeping the reference list lets numeric citations such as "[34]" be resolved to a paper.
    """
    entries = [
        f"- {entry}"
        for item in _find_all_by_class(node, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG)
        if (entry := _render_bibitem(item, base_url=base_url))
    ]
    if not entries:
        return ""
    return "## References\n\n" + "\n".join(entries)


def _render_child_blocks(
    node: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    parts = [
        _render_block(child, base_url=base_url, figure_collector=figure_collector)
        for child in _iter_children(node)
    ]
    return "\n\n".join(part for part in parts if part)


def _block_notes(nodes: Sequence[HtmlElement], *, include_self: bool) -> list[HtmlElement]:
    notes: list[HtmlElement] = []
    for root in nodes:
        if include_self and _has_class(root, "ltx_note"):
            notes.append(root)
        notes.extend(_find_all_by_class(root, "ltx_note", skip_tags=_SKIP_MATH_AND_SVG))
    return notes


def _with_footnotes(
    rendered: str,
    nodes: Sequence[HtmlElement],
    *,
    base_url: str | None,
    has_labeled_notes: bool,
    has_unmarked_notes: bool,
    include_self: bool = False,
) -> str:
    """Follow a block with the definitions of the footnotes it refers to, one per line, in mark
    order, then with each footnotetext in it that no mark points to, as a paragraph.

    They go right after the block, never at the end of the document: callers split documents by
    section, and a definition must stay in the section of its reference.
    """
    if not has_unmarked_notes and (not has_labeled_notes or "[^" not in rendered):
        return rendered
    definitions: list[str] = []
    paragraphs: list[str] = []
    for note in _block_notes(nodes, include_self=include_self):
        label = note.get(NOTE_LABEL_ATTR)
        if label is not None and f"[^{label}]" in rendered:
            definitions.append(f"[^{label}]: {_note_text(note, base_url=base_url)}")
        elif _is_unmarked_footnotetext(note):
            paragraphs.append(_render_note_paragraph(note, base_url=base_url))
    if not definitions and not paragraphs:
        return rendered
    parts = [rendered, "\n".join(definitions), *paragraphs]
    return "\n\n".join(part for part in parts if part)


def _flex_rows(node: HtmlElement) -> list[list[Node]]:
    """Split an `ltx_flex_figure` into non-empty rows separated by `ltx_flex_break`."""
    rows: list[list[Node]] = [[]]
    for child in _iter_children(node):
        if isinstance(child, HtmlElement) and _has_class(child, "ltx_flex_break"):
            rows.append([])
        elif isinstance(child, HtmlElement) or child.strip():
            rows[-1].append(child)
    return [row for row in rows if row]


def _render_flex_row(
    cells: list[Node],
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
    node: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    """Render a LaTeXML `ltx_flex_figure` row by row; `ltx_flex_break` starts a new row."""
    parts = [
        _render_flex_row(row, base_url=base_url, figure_collector=figure_collector)
        for row in _flex_rows(node)
    ]
    return "\n\n".join(part for part in parts if part)


def _render_blockquote(
    node: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    inner = _render_child_blocks(node, base_url=base_url, figure_collector=figure_collector)
    if not inner:
        return ""
    return "\n".join(f"> {line}" if line else ">" for line in inner.splitlines())


def _render_pre(node: HtmlElement) -> str:
    code = _text_content(node).strip("\n")
    if not code.strip():
        return ""
    fence = dynamic_fence(code)
    return f"{fence}\n{code}\n{fence}"


def _render_element_by_name(
    node: HtmlElement,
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
    node: HtmlElement,
    name: str,
    classes: set[str],
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str | None:
    """Render a block that is not a plain container; None means its children are the blocks."""
    if name == "svg":
        return render_inline_svg(node, figure_collector=figure_collector)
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
    node: Node,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    """Render an inner block (inside a list item, quote or figure) as Markdown."""
    if isinstance(node, str):
        return normalize_inline_ws(node)
    if _is_unmarked_footnotetext(node):
        # The top-level block around it prints it after itself, in _with_footnotes.
        return ""
    rendered = _render_leaf_block(
        node,
        _tag_name(node),
        _tag_classes(node),
        base_url=base_url,
        figure_collector=figure_collector,
    )
    if rendered is None:
        return _render_child_blocks(node, base_url=base_url, figure_collector=figure_collector)
    return rendered


def _node_part(classes: set[str], inherited: _BlockPart) -> _BlockPart:
    if "ltx_bibliography" in classes:
        return "references"
    if "ltx_appendix" in classes:
        return "appendix"
    if "ltx_abstract" in classes:
        return "abstract"
    return inherited


def _is_caption(node: HtmlElement) -> bool:
    return _tag_name(node) == "figcaption" or _has_class(node, "ltx_caption")


def _has_own_caption(fig: HtmlElement) -> bool:
    """True when `fig` owns a caption directly (not inside a nested `<figure>`)."""
    stack: list[HtmlElement] = list(reversed(fig))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure" or name in _SKIP_MATH_AND_SVG:
            continue
        if _is_caption(el):
            return True
        if len(el):
            stack.extend(reversed(el))
    return False


def _has_captioned_inner_figure(root: HtmlElement) -> bool:
    """True when `root` has a reachable descendant `<figure>` that carries its own caption."""
    stack: list[HtmlElement] = list(reversed(root))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure" and _has_own_caption(el):
            return True
        if name in _SKIP_MATH_AND_SVG or name in _ATOMIC_BLOCK_TAGS:
            continue
        if _tag_classes(el) & _NON_COMPOUND_CLASSES:
            continue
        if len(el):
            stack.extend(reversed(el))
    return False


def _is_compound_figure_wrapper(node: HtmlElement, name: str, classes: set[str]) -> bool:
    """True for a captionless `<figure>` used solely to lay out independent captioned floats
    (arXiv 2402.19173v1 #A2.T27, 2512.14480 #S4.F3)."""
    return (
        name == "figure"
        and not (classes & _NON_COMPOUND_CLASSES)
        and not _has_own_caption(node)
        and _has_captioned_inner_figure(node)
    )


def _is_compound_flex_wrapper(node: HtmlElement, classes: set[str]) -> bool:
    """True for a captionless `ltx_flex_figure` laying out independent captioned floats."""
    return (
        "ltx_flex_figure" in classes
        and not (classes & _NON_COMPOUND_CLASSES)
        and not _has_own_caption(node)
        and _has_captioned_inner_figure(node)
    )


def _is_caption_only_figure(fig: HtmlElement) -> bool:
    """True for a `<figure>` holding only caption(s), as LaTeXML emits for `\\captionof{table}`
    beside a resized tabular (arXiv 2512.14480 #S4.F3.fig2)."""
    has_caption = False
    stack: list[Node] = list(reversed(list(_iter_children(fig))))
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if item.strip():
                return False
            continue
        if _is_caption(item):
            has_caption = True
            continue
        name = _tag_name(item)
        classes = _tag_classes(item)
        if name == "svg" and "ltx_picture" in classes:
            return False
        if name in _STRIP_TAGS or (classes & _STRIP_CLASSES):
            continue
        if name in _FLOAT_CONTENT_TAGS or (classes & _LISTING_CLASSES):
            return False
        stack.extend(reversed(list(_iter_children(item))))
    return has_caption


def _top_figures_in(nodes: Sequence[Node]) -> list[HtmlElement]:
    """Top-most `<figure>` elements inside `nodes`, not descending into nested figures."""
    figures: list[HtmlElement] = []
    stack: list[HtmlElement] = [n for n in reversed(nodes) if isinstance(n, HtmlElement)]
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure":
            figures.append(el)
            continue
        if name not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    return figures


def _paired_caption_figure(row: list[Node]) -> HtmlElement | None:
    """Return the caption-only `<figure>` if a flex row pairs sibling content with exactly one."""
    if len(row) < 2:
        return None
    figures = _top_figures_in(row)
    if len(figures) == 1 and _is_caption_only_figure(figures[0]):
        return figures[0]
    return None


def _has_figure_media(nodes: Sequence[HtmlElement]) -> bool:
    stack: list[HtmlElement] = list(reversed(nodes))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name in ("img", "object") or (name == "svg" and _has_class(el, "ltx_picture")):
            return True
        if name not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    return False


def _is_direct_figcaption(node: Node) -> bool:
    return isinstance(node, HtmlElement) and _tag_name(node) == "figcaption"


def _is_ignored_figure_child(node: Node) -> bool:
    if isinstance(node, str):
        return not node.strip()
    name = _tag_name(node)
    classes = _tag_classes(node)
    if name == "svg" and "ltx_picture" in classes:
        return False
    return name in _STRIP_TAGS or bool(classes & _STRIP_CLASSES)


def _split_multi_caption_figure(
    node: HtmlElement, name: str, classes: set[str]
) -> list[list[Node]] | None:
    """Split a `<figure>` holding flat alternating `[content, <figcaption>]` pairs into groups.

    LaTeX authors sometimes put multiple `\\caption` or `\\captionof` floats inside one float
    environment so they stay on the same page; LaTeXML emits them as flat sibling blocks and
    direct `<figcaption>` elements inside one `<figure>` (arXiv 2103.00020v1 #A1.F22,
    #A6.T20.fig1). Returns None unless the children partition cleanly into two or more
    caption-last or caption-first pairs.
    """
    if name != "figure" or (classes & _NON_COMPOUND_CLASSES):
        return None
    items = [child for child in _iter_children(node) if not _is_ignored_figure_child(child)]
    caption_count = sum(1 for item in items if _is_direct_figcaption(item))
    if caption_count < 2:
        return None

    starts_with_cap = _is_direct_figcaption(items[0])
    ends_with_cap = _is_direct_figcaption(items[-1])
    if starts_with_cap == ends_with_cap:
        return None

    groups: list[list[Node]] = []
    if ends_with_cap:
        buf: list[Node] = []
        for item in items:
            if _is_direct_figcaption(item):
                if not buf:
                    return None
                groups.append([*buf, item])
                buf = []
            else:
                buf.append(item)
        return groups if len(groups) >= 2 and not buf else None

    current: list[Node] = []
    for item in items:
        if _is_direct_figcaption(item):
            if current:
                if len(current) < 2:
                    return None
                groups.append(current)
            current = [item]
        else:
            current.append(item)
    if len(current) < 2:
        return None
    groups.append(current)
    return groups if len(groups) >= 2 else None


def _group_block_type(
    content_elements: Sequence[HtmlElement], *, fallback: _BlockType
) -> _BlockType:
    """Classify a split multi-caption float slice from its HTML tags and classes alone."""
    has_media = False
    has_table = False
    has_code = False
    stack: list[HtmlElement] = list(reversed(content_elements))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        classes = _tag_classes(el)
        if name in ("img", "object") or (name == "svg" and "ltx_picture" in classes):
            has_media = True
            continue
        if name == "table" and not (classes & EQUATION_TABLE_CLASSES):
            has_table = True
            continue
        if name == "pre" or (classes & _LISTING_CLASSES):
            has_code = True
            continue
        if name not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    if has_media and not has_table:
        return "figure"
    if has_table and not has_media:
        return "table"
    if has_code and not has_table and not has_media:
        return "code"
    return fallback


def _group_id_node(content_elements: Sequence[HtmlElement]) -> HtmlElement | None:
    """Return the primary content element of a split float slice so `_block_id` reads its id."""
    stack: list[HtmlElement] = list(reversed(content_elements))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        classes = _tag_classes(el)
        if (
            name in ("table", "img", "object", "pre", "figure")
            or (name == "svg" and "ltx_picture" in classes)
            or bool(classes & _LISTING_CLASSES)
        ):
            return el
        if name not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    return content_elements[0] if len(content_elements) == 1 else None


def _figure_block_type(
    classes: set[str],
    *,
    media_nodes: Sequence[HtmlElement] = (),
    inherited_float_type: _BlockType | None = None,
) -> _BlockType:
    if "ltx_table" in classes:
        return "table"
    if classes & _CODE_FLOAT_CLASSES:
        return "code"
    # LaTeXML gives minipage panels inside `<figure class="ltx_table">` the class `ltx_figure`
    # (arXiv 2402.19173v1 #A2.T27); inherit "table" unless the panel holds figure media.
    if (
        inherited_float_type == "table"
        and "ltx_figure_panel" in classes
        and not _has_figure_media(media_nodes)
    ):
        return "table"
    return "figure"


def _leaf_block_type(
    name: str,
    classes: set[str],
    *,
    node: HtmlElement | None = None,
    inherited_float_type: _BlockType | None = None,
) -> _BlockType:
    if name == "svg":
        return "figure"
    if "ltx_bibliography" in classes:
        return "references"
    if "ltx_note" in classes:
        return "paragraph"
    if classes & _LISTING_CLASSES:
        return "code"
    if name == "figure" or "ltx_flex_figure" in classes:
        media_nodes = (node,) if node is not None else ()
        return _figure_block_type(
            classes, media_nodes=media_nodes, inherited_float_type=inherited_float_type
        )
    if name == "table":
        return "equation" if (classes & EQUATION_TABLE_CLASSES) else "table"
    return _TAG_BLOCK_TYPES.get(name, "paragraph")


def _raw_id(tag: HtmlElement) -> str | None:
    raw = tag.get("id")
    if raw:
        cleaned = raw.strip()
        return cleaned or None
    return None


def _block_id(node: HtmlElement, block_type: _BlockType, seen_ids: set[str]) -> str | None:
    candidate = _raw_id(node)
    if candidate is None and block_type == "heading":
        parent = node.getparent()
        if parent is not None:
            candidate = _raw_id(parent)
    if candidate is None or candidate in seen_ids:
        return None
    seen_ids.add(candidate)
    return candidate


def _heading_level(markdown: str) -> int:
    return len(markdown) - len(markdown.lstrip("#"))


@dataclass(slots=True)
class _BlockCollector:
    """Document-level state shared across top-level block collection."""

    base_url: str | None = None
    figure_collector: FigureCollector | None = None
    has_labeled_notes: bool = True
    has_unmarked_notes: bool = True
    seen_ids: set[str] = field(default_factory=set)
    blocks: list[Block] = field(default_factory=list)

    def append(
        self,
        rendered: str,
        *,
        note_nodes: Sequence[HtmlElement],
        id_node: HtmlElement | None,
        block_type: _BlockType,
        part: _BlockPart,
        include_self_notes: bool = False,
    ) -> None:
        own_body = normalize_markdown(rendered)
        with_notes = _with_footnotes(
            rendered,
            note_nodes,
            base_url=self.base_url,
            has_labeled_notes=self.has_labeled_notes,
            has_unmarked_notes=self.has_unmarked_notes,
            include_self=include_self_notes,
        )
        markdown = own_body if with_notes is rendered else normalize_markdown(with_notes)
        if not markdown:
            return
        has_own_body = bool(own_body)
        effective_type: _BlockType = block_type if has_own_body else "paragraph"
        block_id = (
            _block_id(id_node, effective_type, self.seen_ids)
            if has_own_body and id_node is not None
            else None
        )
        level = _heading_level(markdown) if effective_type == "heading" else None
        self.blocks.append(
            Block(id=block_id, type=effective_type, part=part, level=level, markdown=markdown)
        )

    def collect_flex_figure(
        self,
        node: HtmlElement,
        *,
        part: _BlockPart,
        inherited_float_type: _BlockType | None,
    ) -> None:
        """Collect top-level blocks from a compound `ltx_flex_figure` row by row."""
        row_float_type: _BlockType | None = (
            "table"
            if (_tag_classes(node) & {"ltx_table", "ltx_flex_table"})
            else inherited_float_type
        )
        for row in _flex_rows(node):
            row_elements = [cell for cell in row if isinstance(cell, HtmlElement)]
            caption_fig = _paired_caption_figure(row)
            if caption_fig is not None:
                rendered = _render_flex_row(
                    row, base_url=self.base_url, figure_collector=self.figure_collector
                )
                self.append(
                    rendered,
                    note_nodes=row_elements,
                    id_node=caption_fig,
                    block_type=_figure_block_type(
                        _tag_classes(caption_fig),
                        media_nodes=row_elements,
                        inherited_float_type=row_float_type,
                    ),
                    part=part,
                    include_self_notes=True,
                )
                continue
            if len(row) >= 2 and not _top_figures_in(row):
                # Collect each cell once so SVG rasterisation never runs twice; merge into one
                # side-by-side figure block only when every cell renders as a single bare image
                # link.
                trial_ids = set(self.seen_ids)
                per_cell: list[list[Block]] = []
                for cell in row:
                    trial = replace(self, seen_ids=trial_ids, blocks=[])
                    trial.collect(cell, part=part, inherited_float_type=row_float_type)
                    per_cell.append(trial.blocks)
                if all(
                    len(cb) == 1 and _IMAGE_LINK_RE.fullmatch(cb[0].markdown) for cb in per_cell
                ):
                    self.blocks.append(
                        Block(
                            id=None,
                            type="figure",
                            part=part,
                            level=None,
                            markdown=" ".join(cb[0].markdown for cb in per_cell),
                        )
                    )
                else:
                    self.seen_ids.update(trial_ids)
                    for cb in per_cell:
                        self.blocks.extend(cb)
                continue
            for cell in row:
                self.collect(cell, part=part, inherited_float_type=row_float_type)

    def collect(
        self,
        node: Node,
        *,
        part: _BlockPart,
        inherited_float_type: _BlockType | None = None,
    ) -> None:
        if isinstance(node, str):
            if not node or node.isspace():
                return
            if text := normalize_inline_ws(node):
                markdown = normalize_markdown(text)
                if markdown:
                    self.blocks.append(
                        Block(id=None, type="paragraph", part=part, level=None, markdown=markdown)
                    )
            return
        name = _tag_name(node)
        classes = _tag_classes(node)
        current_part = _node_part(classes, part)
        if _is_compound_figure_wrapper(node, name, classes):
            child_float_type: _BlockType | None = (
                "table" if "ltx_table" in classes else inherited_float_type
            )
            for child in _iter_children(node):
                self.collect(child, part=current_part, inherited_float_type=child_float_type)
            return
        if _is_compound_flex_wrapper(node, classes):
            self.collect_flex_figure(
                node, part=current_part, inherited_float_type=inherited_float_type
            )
            return
        if (groups := _split_multi_caption_figure(node, name, classes)) is not None:
            fallback_type = _figure_block_type(classes, inherited_float_type=inherited_float_type)
            for group in groups:
                parts = [
                    _render_block(
                        item, base_url=self.base_url, figure_collector=self.figure_collector
                    )
                    for item in group
                ]
                group_rendered = "\n\n".join(part for part in parts if part)
                group_elements = [item for item in group if isinstance(item, HtmlElement)]
                content_elements = [
                    item for item in group_elements if not _is_direct_figcaption(item)
                ]
                self.append(
                    group_rendered,
                    note_nodes=group_elements,
                    id_node=_group_id_node(content_elements),
                    block_type=_group_block_type(content_elements, fallback=fallback_type),
                    part=current_part,
                    include_self_notes=True,
                )
            return
        rendered = _render_leaf_block(
            node, name, classes, base_url=self.base_url, figure_collector=self.figure_collector
        )
        if rendered is None:
            for child in _iter_children(node):
                self.collect(child, part=current_part, inherited_float_type=inherited_float_type)
            return
        self.append(
            rendered,
            note_nodes=(node,),
            id_node=node,
            block_type=_leaf_block_type(
                name, classes, node=node, inherited_float_type=inherited_float_type
            ),
            part=current_part,
        )


def _render_document_blocks(
    root: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    has_labeled_notes: bool = True,
    has_unmarked_notes: bool = True,
) -> tuple[Block, ...]:
    collector = _BlockCollector(
        base_url=base_url,
        figure_collector=figure_collector,
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
    )
    collector.collect(root, part="body")
    return tuple(collector.blocks)
