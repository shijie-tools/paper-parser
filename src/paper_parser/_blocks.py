"""Render block elements as Markdown: paragraphs, lists, quotes, headings, figures, references."""

import re
from dataclasses import dataclass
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
    entries: list[str] = []
    for item in _find_all_by_class(node, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG):
        # Children are the tag span ("[13]" or "Ahmad et al. (2021)") followed by the bibblocks;
        # joining with spaces keeps adjacent blocks from running together.
        parts = [
            _render_inline(child, base_url=base_url, font_spans=False)
            for child in _iter_children(item)
        ]
        entry = normalize_inline_ws(" ".join(parts))
        if entry:
            entries.append(f"- {entry}")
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


def _with_footnotes(
    rendered: str,
    node: HtmlElement,
    *,
    base_url: str | None,
    has_labeled_notes: bool,
    has_unmarked_notes: bool,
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
    for note in _find_all_by_class(node, "ltx_note", skip_tags=_SKIP_MATH_AND_SVG):
        label = note.get(NOTE_LABEL_ATTR)
        if label is not None and f"[^{label}]" in rendered:
            definitions.append(f"[^{label}]: {_note_text(note, base_url=base_url)}")
        elif _is_unmarked_footnotetext(note):
            paragraphs.append(_render_note_paragraph(note, base_url=base_url))
    if not definitions and not paragraphs:
        return rendered
    parts = [rendered, "\n".join(definitions), *paragraphs]
    return "\n\n".join(part for part in parts if part)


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
    rows: list[list[Node]] = [[]]
    for child in _iter_children(node):
        if isinstance(child, HtmlElement) and _has_class(child, "ltx_flex_break"):
            rows.append([])
        elif isinstance(child, HtmlElement) or child.strip():
            rows[-1].append(child)
    parts = [
        _render_flex_row(row, base_url=base_url, figure_collector=figure_collector) for row in rows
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


def _figure_block_type(classes: set[str]) -> _BlockType:
    if "ltx_table" in classes:
        return "table"
    if classes & _CODE_FLOAT_CLASSES:
        return "code"
    return "figure"


def _leaf_block_type(name: str, classes: set[str]) -> _BlockType:
    if name == "svg":
        return "figure"
    if "ltx_bibliography" in classes:
        return "references"
    if "ltx_note" in classes:
        return "paragraph"
    if classes & _LISTING_CLASSES:
        return "code"
    if name == "figure" or "ltx_flex_figure" in classes:
        return _figure_block_type(classes)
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


def _collect_top_blocks(
    node: Node,
    *,
    part: _BlockPart,
    seen_ids: set[str],
    out: list[Block],
    base_url: str | None,
    figure_collector: FigureCollector | None,
    has_labeled_notes: bool,
    has_unmarked_notes: bool,
) -> None:
    if isinstance(node, str):
        if not node or node.isspace():
            return
        if text := normalize_inline_ws(node):
            markdown = normalize_markdown(text)
            if markdown:
                out.append(
                    Block(id=None, type="paragraph", part=part, level=None, markdown=markdown)
                )
        return
    name = _tag_name(node)
    classes = _tag_classes(node)
    current_part = _node_part(classes, part)
    rendered = _render_leaf_block(
        node, name, classes, base_url=base_url, figure_collector=figure_collector
    )
    if rendered is None:
        for child in _iter_children(node):
            _collect_top_blocks(
                child,
                part=current_part,
                seen_ids=seen_ids,
                out=out,
                base_url=base_url,
                figure_collector=figure_collector,
                has_labeled_notes=has_labeled_notes,
                has_unmarked_notes=has_unmarked_notes,
            )
        return
    own_body = normalize_markdown(rendered)
    with_notes = _with_footnotes(
        rendered,
        node,
        base_url=base_url,
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
    )
    markdown = own_body if with_notes is rendered else normalize_markdown(with_notes)
    if not markdown:
        return
    has_own_body = bool(own_body)
    block_type: _BlockType = _leaf_block_type(name, classes) if has_own_body else "paragraph"
    block_id = _block_id(node, block_type, seen_ids) if has_own_body else None
    level = _heading_level(markdown) if block_type == "heading" else None
    out.append(
        Block(id=block_id, type=block_type, part=current_part, level=level, markdown=markdown)
    )


def _render_document_blocks(
    root: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    has_labeled_notes: bool = True,
    has_unmarked_notes: bool = True,
) -> tuple[Block, ...]:
    blocks: list[Block] = []
    _collect_top_blocks(
        root,
        part="body",
        seen_ids=set(),
        out=blocks,
        base_url=base_url,
        figure_collector=figure_collector,
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
    )
    return tuple(blocks)
