"""Convert a whole LaTeXML HTML document to Markdown: `convert` and its `Conversion` result."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache

from lxml.html import HtmlElement

from paper_parser._blocks import Block, _render_document_blocks
from paper_parser._dom import (
    _STRIP_CLASSES,
    _STRIP_TAGS,
    _find_first_by_class,
    _find_first_tag,
    _parse_classes,
    _parse_html,
    _resolve_html_base_url,
    _tag_classes,
    _tag_name,
)
from paper_parser._footnotes import _prepare_footnotes
from paper_parser._svg import FigureCollector, inline_text_svg_foreignobject, require_svg_extra


def _find_document_root(doc: HtmlElement) -> HtmlElement:
    for finder in (
        lambda: _find_first_by_class(doc, "ltx_document", tag_name="article"),
        lambda: _find_first_by_class(doc, "ltx_page_content", tag_name="div"),
        lambda: _find_first_tag(doc, "article"),
        lambda: _find_first_tag(doc, "main"),
        lambda: _find_first_tag(doc, "body"),
    ):
        found = finder()
        if found is not None:
            return found
    return doc


def _unwrap_inline_text_svg(svg_tag: HtmlElement, fo: HtmlElement) -> HtmlElement | None:
    """Replace an inline text-decoration `<svg>` with a `<span>` carrying its `<foreignObject>`."""
    parent = svg_tag.getparent()
    if parent is None:
        return None
    wrapper = svg_tag.makeelement("span")
    if svg_id := svg_tag.get("id"):
        wrapper.set("id", svg_id)
    wrapper.text = fo.text
    for child in list(fo):
        wrapper.append(child)
    wrapper.tail = svg_tag.tail
    parent.replace(svg_tag, wrapper)
    return wrapper


_CLS_STRIP = 1
_CLS_NOTE = 2
_CLS_BLOCK_SPAN = 4


@lru_cache(maxsize=2048)
def _classify_preprocess_classes(raw_cls: str) -> int:
    classes = _parse_classes(raw_cls)
    if classes & _STRIP_CLASSES:
        return _CLS_STRIP
    flags = 0
    if "ltx_note" in classes:
        flags |= _CLS_NOTE
    if "ltx_tabular" in classes or "ltx_figure" in classes:
        flags |= _CLS_BLOCK_SPAN
    return flags


def _preprocess_tree(root: HtmlElement) -> tuple[list[HtmlElement], frozenset[HtmlElement]]:
    """Strip noise elements in one top-down pass, collect footnotes, and index block-span `<p>`s.

    `drop_tree()` removes each stripped element while keeping its `.tail` text intact.
    """
    notes: list[HtmlElement] = []
    block_span_paragraphs: set[HtmlElement] = set()
    # Copy children via `list(node)` + in-place `reverse()` rather than `reversed(node)` to avoid
    # O(N^2) indexed child lookups on libxml2's doubly-linked child list and extra slice copies.
    stack = list(root)
    stack.reverse()
    while stack:
        node = stack.pop()
        raw_tag = node.tag
        name = raw_tag if type(raw_tag) is str and raw_tag.islower() else _tag_name(node)
        if name == "svg":
            svg_classes = _tag_classes(node)
            if "ltx_picture" not in svg_classes or (svg_classes & _STRIP_CLASSES):
                node.drop_tree()
                continue
            if (fo := inline_text_svg_foreignobject(node)) is not None and (
                unwrapped := _unwrap_inline_text_svg(node, fo)
            ) is not None:
                stack.append(unwrapped)
                continue
            continue
        if name in _STRIP_TAGS:
            node.drop_tree()
            continue
        raw_cls = node.get("class")
        if raw_cls:
            flags = _classify_preprocess_classes(raw_cls)
            if flags & _CLS_STRIP:
                node.drop_tree()
                continue
            if flags & _CLS_NOTE:
                notes.append(node)
            if flags & _CLS_BLOCK_SPAN:
                for anc in node.iterancestors():
                    anc_tag = anc.tag
                    if anc_tag == "p" or (anc_tag != "span" and _tag_name(anc) == "p"):
                        block_span_paragraphs.add(anc)
        if name != "math" and len(node):
            children = list(node)
            children.reverse()
            stack.extend(children)
    return notes, frozenset(block_span_paragraphs)


def _collect_document_ids(root: HtmlElement) -> frozenset[str]:
    """Collect all surviving element `id` attributes inside the preprocessed document root."""
    return frozenset(
        cleaned for el in root.iter() if (raw := el.get("id")) and (cleaned := raw.strip())
    )


def _html_to_blocks(
    html: str,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    link_internal_refs: bool = False,
) -> tuple[Block, ...]:
    """Convert arXiv LaTeXML / ar5iv HTML into ordered top-level Markdown blocks."""
    doc = _parse_html(html)
    if doc is None:
        return ()

    effective_base_url = _resolve_html_base_url(doc, base_url)
    root = _find_document_root(doc)
    notes, block_span_paragraphs = _preprocess_tree(root)
    has_labeled_notes, has_unmarked_notes = _prepare_footnotes(notes)
    internal_ref_ids = _collect_document_ids(root) if link_internal_refs else None
    return _render_document_blocks(
        root,
        base_url=effective_base_url,
        figure_collector=figure_collector,
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
        block_span_paragraphs=block_span_paragraphs,
        internal_ref_ids=internal_ref_ids,
    )


@dataclass(frozen=True)
class Conversion:
    """The result of `convert`: the Markdown, its top-level blocks, and the PNG figures."""

    markdown: str
    # PNG bytes by filename (`svg_<16 hex digits>.png`); empty unless `render_svg=True`.
    figures: Mapping[str, bytes]
    # The top-level blocks in document order; joined by `\n\n`, they equal `markdown`.
    blocks: tuple[Block, ...] = ()


def convert(
    html: str,
    *,
    base_url: str | None = None,
    render_svg: bool = False,
    figure_prefix: str = "",
    link_internal_refs: bool = False,
) -> Conversion:
    """Convert one LaTeXML-generated HTML document (arXiv HTML, ar5iv) into Markdown.

    Args:
        html: The whole HTML document.
        base_url: The http(s) URL the document came from. Relative image links resolve against
            it, or against the document's own `<base href>` when that stays on the same host
            and scheme strength. Without it, relative image links are dropped.
        render_svg: Rasterise each inline SVG figure to PNG and return it in
            `Conversion.figures`. Off, each one becomes `*[Inline SVG figure not rendered]*`.
        figure_prefix: Put before each rasterised figure's filename in its Markdown link,
            `![Figure](<figure_prefix>svg_<16 hex digits>.png)`.
        link_internal_refs: Emit `[text](#LaTeXML-id)` links for internal `<a class="ltx_ref">`
            references (citations, figures, tables, equations, sections) whose target id exists in
            the document. Off by default so citations and cross-references stay plain text.

    Raises:
        ImportError: `render_svg=True` without PyMuPDF (the `paper-parser[svg]` extra).
    """
    collector: FigureCollector | None = None
    if render_svg:
        require_svg_extra()
        collector = FigureCollector(prefix=figure_prefix)
    blocks = _html_to_blocks(
        html,
        base_url=base_url,
        figure_collector=collector,
        link_internal_refs=link_internal_refs,
    )
    markdown = "\n\n".join(block.markdown for block in blocks)
    return Conversion(
        markdown=markdown,
        figures=collector.figures if collector is not None else {},
        blocks=blocks,
    )
