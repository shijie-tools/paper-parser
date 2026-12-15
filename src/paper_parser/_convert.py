"""Convert a whole LaTeXML HTML document to Markdown: `convert` and its `Conversion` result."""

from collections.abc import Mapping
from dataclasses import dataclass

from lxml.html import HtmlElement

from paper_parser._blocks import Block, _render_document_blocks
from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    _STRIP_CLASSES,
    _STRIP_TAGS,
    _find_first_by_class,
    _find_first_tag,
    _has_class,
    _parse_html,
    _resolve_html_base_url,
    _tag_classes,
    _tag_name,
)
from paper_parser._inline import CITE_REF_ATTR, _prepare_citations, _prepare_footnotes
from paper_parser._svg import FigureCollector, require_svg_extra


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


def _preprocess_tree(
    root: HtmlElement,
) -> tuple[list[HtmlElement], list[HtmlElement], list[HtmlElement]]:
    """Strip noise elements in one top-down pass and collect notes, bibliographies and cites.

    `drop_tree()` removes each stripped element while keeping its `.tail` text intact.
    """
    notes: list[HtmlElement] = []
    bibliographies: list[HtmlElement] = []
    cites: list[HtmlElement] = []
    stack: list[HtmlElement] = list(reversed(root))
    while stack:
        node = stack.pop()
        name = _tag_name(node)
        if name in _STRIP_TAGS and not (name == "svg" and _has_class(node, "ltx_picture")):
            node.drop_tree()
            continue
        classes = _tag_classes(node)
        if classes & _STRIP_CLASSES:
            node.drop_tree()
            continue
        if name == "a" and CITE_REF_ATTR in node.attrib:
            del node.attrib[CITE_REF_ATTR]
        elif name == "cite":
            cites.append(node)
        if "ltx_note" in classes:
            notes.append(node)
        if "ltx_bibliography" in classes:
            bibliographies.append(node)
        if name not in _SKIP_MATH_AND_SVG and len(node):
            stack.extend(reversed(node))
    return notes, bibliographies, cites


def _html_to_blocks(
    html: str,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> tuple[Block, ...]:
    """Convert arXiv LaTeXML / ar5iv HTML into ordered top-level Markdown blocks."""
    doc = _parse_html(html)
    if doc is None:
        return ()

    effective_base_url = _resolve_html_base_url(doc, base_url)
    root = _find_document_root(doc)
    notes, bibliographies, cites = _preprocess_tree(root)
    has_labeled_notes, has_unmarked_notes = _prepare_footnotes(notes)
    _prepare_citations(
        bibliographies,
        cites,
        notes,
        root=root,
        base_url=effective_base_url,
        raw_base_url=base_url,
    )
    return _render_document_blocks(
        root,
        base_url=effective_base_url,
        figure_collector=figure_collector,
        has_labeled_notes=has_labeled_notes,
        has_unmarked_notes=has_unmarked_notes,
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
    html: str, *, base_url: str | None = None, render_svg: bool = False, figure_prefix: str = ""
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

    Raises:
        ImportError: `render_svg=True` without PyMuPDF (the `paper-parser[svg]` extra).
    """
    if not render_svg:
        blocks = _html_to_blocks(html, base_url=base_url)
        markdown = "\n\n".join(block.markdown for block in blocks)
        return Conversion(markdown=markdown, figures={}, blocks=blocks)
    require_svg_extra()
    collector = FigureCollector(prefix=figure_prefix)
    blocks = _html_to_blocks(html, base_url=base_url, figure_collector=collector)
    markdown = "\n\n".join(block.markdown for block in blocks)
    return Conversion(markdown=markdown, figures=collector.figures, blocks=blocks)
