"""Convert a whole LaTeXML HTML document to Markdown: `convert` and its `Conversion` result."""

from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag
from bs4.builder._htmlparser import HTMLParserTreeBuilder

from paper_parser._blocks import _render_block
from paper_parser._dom import _STRIP_CLASSES_LIST, _STRIP_TAGS, _resolve_html_base_url, _tag_classes
from paper_parser._text import normalize_markdown


def _html_to_markdown(html: str, *, base_url: str | None = None) -> str:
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

    markdown = _render_block(root, base_url=effective_base_url)
    return normalize_markdown(markdown)


@dataclass(frozen=True)
class Conversion:
    """The result of `convert`: the Markdown."""

    markdown: str


def convert(html: str, *, base_url: str | None = None) -> Conversion:
    """Convert one LaTeXML-generated HTML document (arXiv HTML, ar5iv) into Markdown.

    Args:
        html: The whole HTML document.
        base_url: The http(s) URL the document came from. Relative image links resolve against
            it, or against the document's own `<base href>` when that stays on the same host
            and scheme strength. Without it, relative image links are dropped.
    """
    return Conversion(markdown=_html_to_markdown(html, base_url=base_url))
