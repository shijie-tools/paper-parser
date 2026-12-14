"""Convert a whole LaTeXML HTML document to Markdown: `convert` and its `Conversion` result."""

from collections.abc import Mapping
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag
from bs4.builder._htmlparser import HTMLParserTreeBuilder

from paper_parser._blocks import _render_block
from paper_parser._dom import _STRIP_CLASSES_LIST, _STRIP_TAGS, _resolve_html_base_url, _tag_classes
from paper_parser._inline import _prepare_footnotes
from paper_parser._svg import FigureCollector, require_svg_extra
from paper_parser._text import normalize_markdown


def _close_open_items(root: Tag) -> None:
    """Move each `<li>` that the parser nested in the `<li>` before it to follow that item.

    LaTeXML leaves the items of a list set in columns open until the column ends (arXiv
    2402.19173v1 #S4.I1.i1.I1.i1: `<li>C ... <li>C# ...</li></li>`). A browser closes an open
    item at the next `<li>`; html.parser nests the next item inside it instead.
    """
    for item in root.find_all("li"):
        parent = item.parent
        if parent is not None and (parent.name or "").lower() == "li":
            parent.insert_after(item.extract())


def _html_to_markdown(
    html: str,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
) -> str:
    """Convert arXiv LaTeXML / ar5iv HTML into clean high-fidelity Markdown."""
    if not html or not html.strip():
        return ""

    builder = HTMLParserTreeBuilder(preserve_whitespace_tags={"pre", "textarea", "span"})
    soup = BeautifulSoup(html, builder=builder)
    effective_base_url = _resolve_html_base_url(soup, base_url)

    root: Tag = (
        soup.find("article", class_="ltx_document")
        or soup.find("div", class_="ltx_page_content")
        or soup.find("article")
        or soup.find("main")
        or soup.body
        or soup
    )

    for tag in list(root.find_all(_STRIP_TAGS)):
        if tag.attrs is None:
            continue
        if (tag.name or "").lower() == "svg" and "ltx_picture" in _tag_classes(tag):
            continue
        tag.decompose()

    for tag in list(root.find_all(class_=_STRIP_CLASSES_LIST)):
        if tag.attrs is not None:
            tag.decompose()

    _close_open_items(root)
    _prepare_footnotes(root)
    markdown = _render_block(
        root, base_url=effective_base_url, figure_collector=figure_collector, top=True
    )
    return normalize_markdown(markdown)


@dataclass(frozen=True)
class Conversion:
    """The result of `convert`: the Markdown, and the PNG figures it links to."""

    markdown: str
    # PNG bytes by filename (`svg_<16 hex digits>.png`); empty unless `render_svg=True`.
    figures: Mapping[str, bytes]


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
        return Conversion(markdown=_html_to_markdown(html, base_url=base_url), figures={})
    require_svg_extra()
    collector = FigureCollector(prefix=figure_prefix)
    markdown = _html_to_markdown(html, base_url=base_url, figure_collector=collector)
    return Conversion(markdown=markdown, figures=collector.figures)
