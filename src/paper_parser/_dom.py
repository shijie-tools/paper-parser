"""DOM helpers shared by the renderers: parsing, traversal, classes, noise and URLs."""

import re
from collections.abc import Iterator
from functools import lru_cache
from typing import TypeIs
from urllib.parse import urljoin, urlsplit

from lxml import etree
from lxml.html import HtmlElement

type Node = HtmlElement | str

_UNSAFE_IMAGE_SCHEMES = frozenset({"data", "javascript", "vbscript", "file", "blob"})

_STRIP_TAGS = frozenset({"script", "style", "noscript", "nav", "footer", "button", "svg"})
# Subtrees whose descendants never hold page chrome, footnotes or bibliography items; skipping
# them avoids walking MathML elements inside `<math>` and vector primitives inside `<svg>`.
_SKIP_MATH_AND_SVG = frozenset({"math", "svg"})
# LaTeXML's \textsuperscript and \textsubscript in running text: <sup class="ltx_sup">,
# <sub class="ltx_sub">. Footnote marks are <sup class="ltx_note_mark"> and render as notes.
_SCRIPT_CLASSES = frozenset({"ltx_sup", "ltx_sub"})
_STRIP_CLASSES = frozenset(
    {
        "ltx_page_navbar",
        "ltx_page_footer",
        "ltx_authors",
        "ltx_dates",
        "ltx_page_header",
        "ltx_classification",
        "ltx_role_affiliationnotice",
        "ltx_role_thanks",
        "ltx_role_affiliation",
        # The authors' addresses as a note after the abstract (arXiv 2402.18614v1).
        "ltx_role_address",
        # Other unambiguous LaTeXML front-matter / contact / layout metadata classes that can
        # appear outside `ltx_authors` (arXiv 1701.06639v1, 2409.00921v1, 2506.13124v1).
        "ltx_note_frontmatter",
        "ltx_role_curraddr",
        "ltx_role_dedicatory",
        "ltx_role_corresp",
        "ltx_role_correspondent",
        "ltx_role_email",
        "ltx_role_orcid",
        "ltx_role_newpage",
        # Bibliography back-reference spans ("Cited by: §1, ...") inside ltx_bibitem
        # (arXiv 2602.00735v1, 2605.01940v1, 2512.14480).
        "ltx_bib_cited",
        # Invisible LaTeX spacing placeholders (\phantom, \hphantom, \vphantom; arXiv 2512.17369v3).
        "ltx_phantom",
        # LaTeXML undefined-macro / parser error nodes (arXiv 2505.05741v2 #p1.1, 2503.23058v1).
        "ltx_ERROR",
        # Front-matter publication metadata (conference, booktitle, ISBN, DOI, CCS, journal,
        # volume; arXiv 2505.05741v2, 2409.00921v1, 2506.13124v1).
        "ltx_pubnotes",
        "ltx_pubnote",
    }
)
_TABLE_SECTION_TAGS = frozenset({"thead", "tbody", "tfoot"})
_TABLE_SECTION_CLASSES = frozenset({"ltx_thead", "ltx_tbody", "ltx_tfoot"})
_TABLE_CELL_CLASSES = frozenset({"ltx_td", "ltx_th"})
_EMPTY_CLASSES: frozenset[str] = frozenset()
_PARSE_CHUNK_CHARS = 65_536
# Any Unicode whitespace or ASCII control character forbidden inside URLs and fragment ids.
_WS_OR_CTRL_RE = re.compile(r"[\s\x00-\x1f\x7f]")
# C-level element lookup returning plain `HtmlElement` instances (with `drop_tree()`), avoiding
# `lxml.html`'s Python `HtmlElementClassLookup.lookup` callback on every accessed DOM node.
_HTML_ELEMENT_LOOKUP = etree.ElementDefaultClassLookup(element=HtmlElement)


def _parse_html(raw: str) -> HtmlElement | None:
    """Parse an HTML document or fragment into an `HtmlElement`, or None when empty."""
    cleaned = raw.replace("\x00", "") if "\x00" in raw else raw
    if not cleaned or cleaned.isspace():
        return None
    # Feed UTF-8 bytes in chunks so an `<?xml ... encoding="..."?>` declaration in a decoded str
    # does not fail, encoding a 4-byte UCS-4 string does not spike Python heap 4x, and external
    # network/entity loading stays off for untrusted HTML.
    parser = etree.HTMLParser(
        encoding="utf-8",
        recover=True,
        remove_comments=True,
        remove_pis=True,
        no_network=True,
        collect_ids=False,
    )
    parser.set_element_class_lookup(_HTML_ELEMENT_LOOKUP)
    try:
        for start in range(0, len(cleaned), _PARSE_CHUNK_CHARS):
            parser.feed(
                cleaned[start : start + _PARSE_CHUNK_CHARS].encode("utf-8", errors="ignore")
            )
        doc = parser.close()
    except etree.ParserError:
        return None
    return doc if isinstance(doc, HtmlElement) else None


def _tag_name(el: HtmlElement) -> str:
    tag = el.tag
    if type(tag) is str:
        return tag if tag.islower() else tag.lower()
    return tag.lower() if isinstance(tag, str) else ""


@lru_cache(maxsize=2048)
def _parse_classes(raw: str) -> frozenset[str]:
    return frozenset(raw.split())


def _tag_classes(el: HtmlElement) -> frozenset[str]:
    raw = el.get("class")
    return _parse_classes(raw) if raw else _EMPTY_CLASSES


def _has_class(el: HtmlElement, class_name: str) -> bool:
    raw = el.get("class")
    return raw is not None and class_name in raw and class_name in _parse_classes(raw)


def _is_script(node: Node) -> TypeIs[HtmlElement]:
    return (
        isinstance(node, HtmlElement)
        and _tag_name(node) in ("sup", "sub")
        and bool(_tag_classes(node) & _SCRIPT_CLASSES)
    )


def _iter_children(el: HtmlElement) -> Iterator[Node]:
    """Yield direct text chunks and child elements of `el` in document order."""
    if el.text:
        yield el.text
    for child in el:
        yield child
        if child.tail:
            yield child.tail


def _text_content(el: HtmlElement, *, sep: str = "", strip: bool = False) -> str:
    """Return text under `el`, optionally stripping each text chunk and joining with `sep`."""
    if strip:
        return sep.join(part for raw in el.itertext() if (part := raw.strip()))
    return sep.join(el.itertext())


def _find_first_tag(root: HtmlElement, tag_name: str) -> HtmlElement | None:
    for node in root.iter():
        if node is not root and _tag_name(node) == tag_name:
            return node
    return None


def _find_first_by_class(
    root: HtmlElement, class_name: str, *, tag_name: str | None = None
) -> HtmlElement | None:
    """Return the first descendant matching `class_name` (and optional `tag_name`)."""
    stack = list(root)
    stack.reverse()
    while stack:
        node = stack.pop()
        raw_tag = node.tag
        name = raw_tag if type(raw_tag) is str and raw_tag.islower() else _tag_name(node)
        if (tag_name is None or name == tag_name) and _has_class(node, class_name):
            return node
        if len(node):
            children = list(node)
            children.reverse()
            stack.extend(children)
    return None


def _find_all_by_class(
    root: HtmlElement, class_name: str, *, skip_tags: frozenset[str] = frozenset()
) -> list[HtmlElement]:
    """Return all descendants carrying `class_name` in document order."""
    matches: list[HtmlElement] = []
    stack = list(root)
    stack.reverse()
    while stack:
        node = stack.pop()
        if _has_class(node, class_name):
            matches.append(node)
        if len(node):
            raw_tag = node.tag
            name = raw_tag if type(raw_tag) is str and raw_tag.islower() else _tag_name(node)
            if name not in skip_tags:
                children = list(node)
                children.reverse()
                stack.extend(children)
    return matches


def _is_table_row(el: HtmlElement) -> bool:
    return _tag_name(el) == "tr" or _has_class(el, "ltx_tr")


def _collect_table_rows(table: HtmlElement) -> list[HtmlElement]:
    """Collect row elements from either HTML `<table>` or LaTeXML `span.ltx_tabular`."""
    rows: list[HtmlElement] = []
    for child in table:
        child_name = _tag_name(child)
        if child_name == "tr" or _has_class(child, "ltx_tr"):
            rows.append(child)
        elif child_name in _TABLE_SECTION_TAGS or bool(
            _tag_classes(child) & _TABLE_SECTION_CLASSES
        ):
            rows.extend(sub for sub in child if _is_table_row(sub))
    return rows


def _row_cells(tr: HtmlElement) -> list[HtmlElement]:
    return [
        cell
        for cell in tr
        if _tag_name(cell) in ("th", "td") or bool(_tag_classes(cell) & _TABLE_CELL_CLASSES)
    ]


def _has_whitespace_or_control_chars(value: str) -> bool:
    return _WS_OR_CTRL_RE.search(value) is not None


def _escape_markdown_url(url: str) -> str:
    """Percent-encode characters (`\\`, `(`, `)`) that terminate Markdown link destinations."""
    return url.replace("\\", "%5C").replace("(", "%28").replace(")", "%29")


def _url_reference(raw: str | None) -> str | None:
    """raw stripped, if it is an http(s) or relative reference (not `//host`); else None."""
    if raw is None:
        return None
    value = raw.strip()
    if not value or _has_whitespace_or_control_chars(value) or value.startswith("//"):
        return None
    scheme = urlsplit(value).scheme.lower()
    if scheme in _UNSAFE_IMAGE_SCHEMES or scheme not in {"", "http", "https"}:
        return None
    return value


def _normalize_http_base_url(raw_url: str) -> str | None:
    cleaned = raw_url.strip()
    if not cleaned or _has_whitespace_or_control_chars(cleaned):
        return None
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        return None
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    return cleaned


def _resolve_html_base_url(doc: HtmlElement, base_url: str | None) -> str | None:
    if not isinstance(base_url, str):
        return None
    effective_base = _normalize_http_base_url(base_url)
    if effective_base is None:
        return None

    # HTML5 parsers place `<base>` inside `<head>`; check `<head>` directly to avoid walking
    # large document bodies (and MathML subtrees) when no `<base>` tag is present.
    head = doc.find("head")
    search_root = head if head is not None else doc
    base_tag = next((tag for tag in search_root.iter("base") if tag.get("href") is not None), None)
    if base_tag is None:
        return effective_base

    href = _url_reference(base_tag.get("href"))
    if href is None:
        return effective_base

    resolved = _normalize_http_base_url(urljoin(effective_base, href))
    if resolved is None:
        return effective_base

    base_split = urlsplit(effective_base)
    resolved_split = urlsplit(resolved)
    same_origin_host = resolved_split.netloc.lower() == base_split.netloc.lower()
    no_https_downgrade = (
        base_split.scheme.lower() != "https" or resolved_split.scheme.lower() == "https"
    )
    return resolved if (same_origin_host and no_https_downgrade) else effective_base
