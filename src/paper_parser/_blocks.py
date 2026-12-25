"""Render block elements as Markdown: paragraphs, lists, quotes, headings, figures, references."""

import re
from collections.abc import Iterator, Sequence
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
from paper_parser._equations import EQUATION_TABLE_CLASSES
from paper_parser._figures import (
    _figure_block_type,
    _flex_rows,
    _FloatBlockType,
    _group_block_type,
    _group_id_node,
    _is_block_listing,
    _is_caption,
    _is_compound_figure_wrapper,
    _is_compound_flex_wrapper,
    _is_direct_caption,
    _paired_caption_figure,
    _punctuation_panel_text,
    _split_multi_caption_figure,
    _top_figures_in,
)
from paper_parser._footnotes import (
    NOTE_LABEL_ATTR,
    _is_unmarked_footnotetext,
    _note_text,
    _render_note_paragraph,
)
from paper_parser._images import _render_image, _render_image_object
from paper_parser._inline import _render_caption, _render_inline
from paper_parser._listings import _render_listing
from paper_parser._math import render_math
from paper_parser._references import _render_bibliography, _render_bibliography_entries
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._tables import _render_table
from paper_parser._text import (
    _escape_plain_asterisks,
    dynamic_fence,
    join_inline,
    normalize_inline_ws,
    normalize_lines,
    normalize_markdown,
    normalize_prose,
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
    entry_ids: tuple[str, ...] = ()


_TAG_BLOCK_TYPES: dict[str, _BlockType] = {
    "blockquote": "quote",
    "dl": "list",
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
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
# The blocks a list item can hold: paragraphs, nested lists and numbered display equations.
# arXiv 2308.12950v3 #S2.I1.i3 holds <p> then <ol>; 2404.19245v2 #A1.I4.i1 holds <p>, then
# <table class="ltx_equation ltx_eqn_table">, then more <p>.
_ITEM_BLOCK_TAGS = frozenset({"p", "ul", "ol", "dl"})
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


def _is_item_code_block(node: HtmlElement) -> bool:
    name = _tag_name(node)
    return name == "pre" or _is_block_listing(name, _tag_classes(node))


def _is_item_block(node: HtmlElement) -> bool:
    name = _tag_name(node)
    return (
        name in _ITEM_BLOCK_TAGS
        or _is_item_code_block(node)
        or (name == "table" and bool(_tag_classes(node) & EQUATION_TABLE_CLASSES))
    )


def _iter_item_blocks(node: HtmlElement) -> Iterator[HtmlElement]:
    """Yield top-level blocks in a list item, without descending into nested blocks."""
    for child in node:
        if _is_item_block(child):
            yield child
        else:
            yield from _iter_item_blocks(child)


def _item_needs_block_render(item: HtmlElement) -> bool:
    """True when a list item holds multiple blocks or any fenced code/listing block."""
    return any(
        idx > 0 or _is_item_code_block(block) for idx, block in enumerate(_iter_item_blocks(item))
    )


@dataclass(frozen=True, slots=True)
class _RenderContext:
    """Immutable document rendering options threaded through block renderers."""

    base_url: str | None = None
    figure_collector: FigureCollector | None = None
    block_span_paragraphs: frozenset[HtmlElement] | None = None
    internal_ref_ids: frozenset[str] | None = None


def _render_item_blocks(item: HtmlElement, ctx: _RenderContext, *, ordered: bool) -> str:
    """Render a list item that holds several blocks as blocks, its printed marker (if it is not
    the list's own) leading the first one."""
    marker = ""
    blocks: list[str] = []
    for child in _iter_children(item):
        if isinstance(child, HtmlElement) and _has_class(child, "ltx_tag_item"):
            if not _is_redundant_list_marker(child, ordered=ordered):
                marker = normalize_inline_ws(
                    _render_inline(
                        child,
                        base_url=ctx.base_url,
                        figure_collector=ctx.figure_collector,
                        internal_ref_ids=ctx.internal_ref_ids,
                    )
                )
        elif rendered := _render_block(child, ctx):
            blocks.append(rendered)
    if marker:
        if blocks and blocks[0].startswith(("```", "$$")):
            blocks.insert(0, marker)
        else:
            blocks[:1] = [" ".join([marker, *blocks[:1]])]
    return "\n\n".join(blocks)


def _render_item(item: HtmlElement, ctx: _RenderContext, *, ordered: bool) -> str:
    if _item_needs_block_render(item):
        return _render_item_blocks(item, ctx, ordered=ordered)
    parts = [
        _render_inline(
            sub,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            internal_ref_ids=ctx.internal_ref_ids,
        )
        for sub in _iter_children(item)
        if not (isinstance(sub, HtmlElement) and _is_redundant_list_marker(sub, ordered=ordered))
    ]
    return normalize_lines(join_inline(parts))


def _format_list_item(prefix: str, text: str) -> str:
    indent = " " * len(prefix)
    first, *rest = text.split("\n")
    return "\n".join([prefix + first, *(indent + ln if ln else ln for ln in rest)])


def _list_items(tag: HtmlElement) -> list[HtmlElement]:
    """The `<li>` items of a list in document order, including those set in columns."""
    items: list[HtmlElement] = []
    for child in tag:
        if _tag_name(child) == "li":
            items.append(child)
        elif _has_class(child, _LIST_COLUMN_CLASS):
            items.extend(_list_items(child))
    return items


def _render_list(tag: HtmlElement, ctx: _RenderContext, *, ordered: bool) -> str:
    """Render a list, one item per line; an item's first block sits on its marker line, its
    further blocks (and lines after a hard break) follow indented to its content."""
    items: list[str] = []
    idx = 1
    for child in _list_items(tag):
        numbered = ordered and _is_numbered_item(child)
        text = _render_item(child, ctx, ordered=numbered)
        if not text:
            continue
        prefix = f"{idx}. " if numbered else "- "
        items.append(_format_list_item(prefix, text))
        idx += 1
    return "\n".join(items)


def _iter_dl_children(tag: HtmlElement) -> Iterator[HtmlElement]:
    """Yield `<dt>` and `<dd>` elements inside a `<dl>`, descending into `<div>` groups."""
    for child in tag:
        name = _tag_name(child)
        if name in ("dt", "dd"):
            yield child
        elif name == "div":
            yield from _iter_dl_children(child)


def _render_description_list(tag: HtmlElement, ctx: _RenderContext) -> str:
    """Render a LaTeXML description list (`<dl>`, arXiv 1701.06639v1 #S2.I1) as `- <term> <def>`."""
    groups: list[tuple[list[HtmlElement], list[HtmlElement]]] = []
    for child in _iter_dl_children(tag):
        name = _tag_name(child)
        if name == "dt":
            if not groups or groups[-1][1]:
                groups.append(([child], []))
            else:
                groups[-1][0].append(child)
        else:
            if not groups:
                groups.append(([], [child]))
            else:
                groups[-1][1].append(child)

    items: list[str] = []
    for terms, defs in groups:
        term_text = " ".join(
            part
            for dt in terms
            if (
                part := normalize_inline_ws(
                    _render_inline(
                        dt,
                        base_url=ctx.base_url,
                        figure_collector=ctx.figure_collector,
                        internal_ref_ids=ctx.internal_ref_ids,
                    )
                )
            )
        )
        def_blocks = [rendered for dd in defs if (rendered := _render_item(dd, ctx, ordered=False))]
        if term_text and def_blocks:
            if def_blocks[0].startswith(("```", "$$")):
                body = "\n\n".join([term_text, *def_blocks])
            else:
                body = "\n\n".join([f"{term_text} {def_blocks[0]}", *def_blocks[1:]])
        elif term_text:
            body = term_text
        elif def_blocks:
            body = "\n\n".join(def_blocks)
        else:
            continue
        items.append(_format_list_item("- ", body))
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


def _has_block_span(node: HtmlElement) -> bool:
    """True when `node` holds a LaTeXML block-level span (`ltx_tabular` or `ltx_figure`).

    HTML5 forbids `<table>` and `<figure>` inside `<p>`, so LaTeXML emits span-based tables
    (arXiv 2402.19173v1 #S7.T22, #A1.T25) and subfigures (arXiv 2412.18716v2 #S1.F1, #A3.F5)
    inside `<p>`.
    """
    stack: list[HtmlElement] = list(reversed(node))
    while stack:
        el = stack.pop()
        raw_cls = el.get("class")
        if raw_cls is not None and ("ltx_tabular" in raw_cls or "ltx_figure" in raw_cls):
            cls = set(raw_cls.split())
            if "ltx_tabular" in cls or "ltx_figure" in cls:
                return True
        if _tag_name(el) not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    return False


def _split_display_math(rendered: str) -> list[str]:
    if "\n$$\n" not in rendered:
        text = normalize_lines(rendered)
        return [text] if text else []
    # The split alternates paragraph text and the LaTeX of each display formula between them.
    parts = _DISPLAY_MATH_RE.split(rendered)
    blocks: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2:
            blocks.append(f"$$\n{part}\n$$")
        elif text := normalize_lines(part):
            blocks.append(text)
    return blocks


def _render_mixed_paragraph(node: HtmlElement, ctx: _RenderContext) -> list[str]:
    """Render a `<p>` or wrapper containing LaTeXML block spans (`ltx_tabular`, `ltx_figure`)."""
    blocks: list[str] = []
    inline_buf: list[Node] = []

    def _flush_inline() -> None:
        if not inline_buf:
            return
        rendered = join_inline(
            _render_inline(
                item,
                base_url=ctx.base_url,
                figure_collector=ctx.figure_collector,
                internal_ref_ids=ctx.internal_ref_ids,
            )
            for item in inline_buf
        )
        inline_buf.clear()
        blocks.extend(_split_display_math(rendered))

    for child in _iter_children(node):
        if isinstance(child, HtmlElement):
            child_name = _tag_name(child)
            child_classes = _tag_classes(child)
            if "ltx_tabular" in child_classes or child_name == "table":
                _flush_inline()
                if rendered := _render_table(
                    child,
                    base_url=ctx.base_url,
                    figure_collector=ctx.figure_collector,
                    internal_ref_ids=ctx.internal_ref_ids,
                ):
                    blocks.append(rendered)
                continue
            if child_name == "figcaption" or "ltx_caption" in child_classes:
                _flush_inline()
                if rendered := _render_caption(
                    child,
                    base_url=ctx.base_url,
                    figure_collector=ctx.figure_collector,
                    internal_ref_ids=ctx.internal_ref_ids,
                ):
                    blocks.append(rendered)
                continue
            if "ltx_figure" in child_classes or _has_block_span(child):
                _flush_inline()
                blocks.extend(_render_mixed_paragraph(child, ctx))
                continue
        inline_buf.append(child)
    _flush_inline()
    return blocks


def _render_paragraph(node: HtmlElement, ctx: _RenderContext) -> str:
    if _is_citation_only(node):
        return ""
    has_mixed = (
        (node in ctx.block_span_paragraphs)
        if ctx.block_span_paragraphs is not None
        else (bool(len(node)) and _has_block_span(node))
    )
    if has_mixed:
        return "\n\n".join(_render_mixed_paragraph(node, ctx))
    rendered = _render_inline(
        node,
        base_url=ctx.base_url,
        figure_collector=ctx.figure_collector,
        internal_ref_ids=ctx.internal_ref_ids,
    )
    return "\n\n".join(_split_display_math(rendered))


def _render_keywords(node: HtmlElement, ctx: _RenderContext) -> str:
    """Render a LaTeXML `ltx_keywords` container as one labeled paragraph (`**Keywords:** ...`).

    LaTeXML styles `h6.ltx_title_keywords` as an inline run-in label and places keywords directly
    inside `<div class="ltx_keywords">` without a `<p>` wrapper (arXiv 2205.07459, 2506.13124v1).
    Rendering the container as one inline paragraph avoids a spurious H6 heading and prevents
    inline `<span>` children from splitting into detached paragraphs.
    """
    title_node: HtmlElement | None = None
    body_parts: list[str] = []
    for child in _iter_children(node):
        if (
            title_node is None
            and isinstance(child, HtmlElement)
            and (_has_class(child, "ltx_title_keywords") or _tag_name(child) in _HEADING_TAGS)
        ):
            title_node = child
            continue
        rendered = _render_inline(
            child,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            internal_ref_ids=ctx.internal_ref_ids,
        )
        if not rendered:
            continue
        if (
            isinstance(child, HtmlElement)
            and _tag_name(child) in ("p", "div")
            and body_parts
            and not body_parts[-1][-1].isspace()
            and not rendered[0].isspace()
        ):
            body_parts.append(" ")
        body_parts.append(rendered)

    title = (
        normalize_inline_ws(
            _render_inline(
                title_node,
                base_url=ctx.base_url,
                figure_collector=ctx.figure_collector,
                font_spans=False,
                emphasis=False,
            )
        )
        if title_node is not None
        else ""
    )
    body = normalize_inline_ws(join_inline(body_parts))
    if title and body:
        return normalize_prose(f"**{title}** {body}")
    if title:
        return normalize_prose(f"**{title}**")
    return normalize_prose(body)


def _render_heading(
    node: HtmlElement, name: str, classes: frozenset[str], ctx: _RenderContext
) -> str:
    heading_text = normalize_prose(
        _render_inline(
            node,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            font_spans=False,
            internal_ref_ids=ctx.internal_ref_ids,
        )
    )
    if not heading_text:
        return ""
    if "ltx_title_abstract" in classes:
        return "## Abstract"
    return f"{'#' * int(name[1])} {heading_text}"


def _render_child_blocks(node: HtmlElement, ctx: _RenderContext) -> str:
    parts = [_render_block(child, ctx) for child in _iter_children(node)]
    return "\n\n".join(part for part in parts if part)


def _render_figure_items(items: Sequence[Node], ctx: _RenderContext) -> str:
    """Render figure items, attaching stray trailing punctuation after a caption onto it."""
    parts: list[str] = []
    last_was_caption = False
    for child in items:
        if last_was_caption and (punct := _punctuation_panel_text(child)) is not None:
            parts[-1] += punct
            last_was_caption = False
            continue
        rendered = _render_block(child, ctx)
        if not rendered:
            continue
        parts.append(rendered)
        last_was_caption = isinstance(child, HtmlElement) and _is_caption(child)
    return "\n\n".join(parts)


def _render_figure(node: HtmlElement, ctx: _RenderContext) -> str:
    """Render `<figure>` children, attaching trailing punctuation panels to their caption."""
    return _render_figure_items(list(_iter_children(node)), ctx)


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
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None,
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
            note_body = _note_text(
                note,
                base_url=base_url,
                figure_collector=figure_collector,
                render_inline=_render_inline,
                internal_ref_ids=internal_ref_ids,
            )
            definitions.append(f"[^{label}]: {note_body}")
        elif _is_unmarked_footnotetext(note):
            paragraphs.append(
                _render_note_paragraph(
                    note,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    render_inline=_render_inline,
                    internal_ref_ids=internal_ref_ids,
                )
            )
    if not definitions and not paragraphs:
        return rendered
    parts = [rendered, "\n".join(definitions), *paragraphs]
    return "\n\n".join(part for part in parts if part)


def _render_flex_row(cells: list[Node], ctx: _RenderContext) -> str:
    """Render one flex-figure row; a row of two or more image-only cells stays one paragraph."""
    parts = [_render_block(cell, ctx) for cell in cells]
    if len(parts) >= 2 and all(_IMAGE_LINK_RE.fullmatch(part) for part in parts):
        return " ".join(parts)
    return "\n\n".join(part for part in parts if part)


def _render_flex_figure(node: HtmlElement, ctx: _RenderContext) -> str:
    """Render a LaTeXML `ltx_flex_figure` row by row; `ltx_flex_break` starts a new row."""
    parts = [_render_flex_row(row, ctx) for row in _flex_rows(node)]
    return "\n\n".join(part for part in parts if part)


def _render_blockquote(node: HtmlElement, ctx: _RenderContext) -> str:
    inner = _render_child_blocks(node, ctx)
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
    node: HtmlElement, name: str, classes: frozenset[str], ctx: _RenderContext
) -> str | None:
    """Render a block element by tag name; None for a generic container."""
    if name == "math":
        return render_math(node).strip()
    if name == "img":
        return _render_image(node, base_url=ctx.base_url)
    if name == "object":
        return _render_image_object(node, base_url=ctx.base_url)
    if name in _HEADING_TAGS:
        return _render_heading(node, name, classes, ctx)
    if name == "p":
        return _render_paragraph(node, ctx)
    if name == "table" or "ltx_tabular" in classes:
        return _render_table(
            node,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            internal_ref_ids=ctx.internal_ref_ids,
        )
    if name == "figcaption" or "ltx_caption" in classes:
        return _render_caption(
            node,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            internal_ref_ids=ctx.internal_ref_ids,
        )
    if name == "blockquote":
        return _render_blockquote(node, ctx)
    if name == "ul":
        return _render_list(node, ctx, ordered=False)
    if name == "ol":
        return _render_list(node, ctx, ordered=True)
    if name == "dl":
        return _render_description_list(node, ctx)
    if name == "pre":
        return _render_pre(node)
    if name == "figure":
        return _render_figure(node, ctx)
    return None


def _render_leaf_block(
    node: HtmlElement, name: str, classes: frozenset[str], ctx: _RenderContext
) -> str | None:
    """Render a block that is not a plain container; None means its children are the blocks."""
    if name == "svg":
        return render_inline_svg(node, figure_collector=ctx.figure_collector)
    if name in _STRIP_TAGS or (classes & _STRIP_CLASSES):
        return ""
    if "ltx_bibliography" in classes:
        return _render_bibliography(
            node, base_url=ctx.base_url, internal_ref_ids=ctx.internal_ref_ids
        )
    if "ltx_keywords" in classes:
        return _render_keywords(node, ctx)
    if "ltx_note" in classes:
        return _render_note_paragraph(
            node,
            base_url=ctx.base_url,
            figure_collector=ctx.figure_collector,
            render_inline=_render_inline,
            internal_ref_ids=ctx.internal_ref_ids,
        )
    if _is_block_listing(name, classes):
        return _render_listing(node, internal_ref_ids=ctx.internal_ref_ids)
    if "ltx_flex_figure" in classes:
        return _render_flex_figure(node, ctx)
    return _render_element_by_name(node, name, classes, ctx)


def _render_block(node: Node, ctx: _RenderContext) -> str:
    """Render an inner block (inside a list item, quote or figure) as Markdown."""
    if isinstance(node, str):
        return normalize_prose(_escape_plain_asterisks(node))
    if _is_unmarked_footnotetext(node):
        # The top-level block around it prints it after itself, in _with_footnotes.
        return ""
    rendered = _render_leaf_block(node, _tag_name(node), _tag_classes(node), ctx)
    if rendered is None:
        return _render_child_blocks(node, ctx)
    return rendered


def _node_part(classes: frozenset[str], inherited: _BlockPart) -> _BlockPart:
    if "ltx_bibliography" in classes:
        return "references"
    if "ltx_appendix" in classes:
        return "appendix"
    if "ltx_abstract" in classes:
        return "abstract"
    return inherited


def _leaf_block_type(
    name: str,
    classes: frozenset[str],
    *,
    node: HtmlElement | None = None,
    inherited_float_type: _FloatBlockType | None = None,
) -> _BlockType:
    if name == "svg":
        return "figure"
    if "ltx_bibliography" in classes:
        return "references"
    if "ltx_keywords" in classes:
        return "paragraph"
    if "ltx_note" in classes:
        return "paragraph"
    if _is_block_listing(name, classes):
        return "code"
    if name == "figure" or "ltx_flex_figure" in classes:
        media_nodes = (node,) if node is not None else ()
        return _figure_block_type(
            classes, media_nodes=media_nodes, inherited_float_type=inherited_float_type
        )
    if name == "table" or "ltx_tabular" in classes:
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

    ctx: _RenderContext = field(default_factory=_RenderContext)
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
        entry_ids: tuple[str, ...] = (),
    ) -> None:
        own_body = normalize_markdown(rendered)
        with_notes = _with_footnotes(
            rendered,
            note_nodes,
            base_url=self.ctx.base_url,
            figure_collector=self.ctx.figure_collector,
            internal_ref_ids=self.ctx.internal_ref_ids,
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
        effective_entry_ids = entry_ids if effective_type == "references" else ()
        self.blocks.append(
            Block(
                id=block_id,
                type=effective_type,
                part=part,
                level=level,
                markdown=markdown,
                entry_ids=effective_entry_ids,
            )
        )

    def collect_flex_figure(
        self,
        node: HtmlElement,
        *,
        part: _BlockPart,
        inherited_float_type: _FloatBlockType | None,
    ) -> None:
        """Collect top-level blocks from a compound `ltx_flex_figure` row by row."""
        row_float_type: _FloatBlockType | None = (
            "table"
            if (_tag_classes(node) & {"ltx_table", "ltx_flex_table"})
            else inherited_float_type
        )
        for row in _flex_rows(node):
            row_elements = [cell for cell in row if isinstance(cell, HtmlElement)]
            caption_fig = _paired_caption_figure(row)
            if caption_fig is not None:
                rendered = _render_flex_row(row, self.ctx)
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
        inherited_float_type: _FloatBlockType | None = None,
    ) -> None:
        if isinstance(node, str):
            if not node or node.isspace():
                return
            if text := normalize_prose(_escape_plain_asterisks(node)):
                markdown = normalize_markdown(text)
                if markdown:
                    self.blocks.append(
                        Block(id=None, type="paragraph", part=part, level=None, markdown=markdown)
                    )
            return
        raw_tag = node.tag
        name = raw_tag if type(raw_tag) is str and raw_tag.islower() else _tag_name(node)
        classes = _tag_classes(node)
        current_part = _node_part(classes, part)
        if _is_compound_figure_wrapper(node, name, classes):
            child_float_type: _FloatBlockType | None = (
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
                group_rendered = _render_figure_items(group, self.ctx)
                group_elements = [item for item in group if isinstance(item, HtmlElement)]
                content_elements = [
                    item
                    for item in group_elements
                    if not _is_direct_caption(item) and _punctuation_panel_text(item) is None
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
        if "ltx_bibliography" in classes:
            rendered_bib, entry_ids = _render_bibliography_entries(
                node,
                base_url=self.ctx.base_url,
                internal_ref_ids=self.ctx.internal_ref_ids,
            )
            self.append(
                rendered_bib,
                note_nodes=(node,),
                id_node=node,
                block_type="references",
                part=current_part,
                entry_ids=entry_ids,
            )
            return
        rendered = _render_leaf_block(node, name, classes, self.ctx)
        if rendered is None:
            if node.text and not node.text.isspace():
                self.collect(
                    node.text, part=current_part, inherited_float_type=inherited_float_type
                )
            for child in node:
                self.collect(child, part=current_part, inherited_float_type=inherited_float_type)
                if child.tail and not child.tail.isspace():
                    self.collect(
                        child.tail, part=current_part, inherited_float_type=inherited_float_type
                    )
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
    block_span_paragraphs: frozenset[HtmlElement] | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> tuple[Block, ...]:
    collector = _BlockCollector(
        ctx=_RenderContext(
            base_url=base_url,
            figure_collector=figure_collector,
            block_span_paragraphs=block_span_paragraphs,
            internal_ref_ids=internal_ref_ids,
        ),
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
    )
    collector.collect(root, part="body")
    return tuple(collector.blocks)
