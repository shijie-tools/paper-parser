"""DOM helpers shared by the renderers: class lookup, noise to strip and the document base URL."""

from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

_UNSAFE_IMAGE_SCHEMES = frozenset({"data", "javascript", "vbscript", "file", "blob"})

_STRIP_TAGS = frozenset({"script", "style", "noscript", "nav", "footer", "button", "svg"})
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
    }
)
_STRIP_CLASSES_LIST = tuple(sorted(_STRIP_CLASSES))


def _tag_classes(tag: Tag) -> set[str]:
    raw = tag.get("class")
    if isinstance(raw, list):
        return {str(cls) for cls in raw}
    if isinstance(raw, str):
        return set(raw.split())
    return set()


def _has_whitespace_or_control_chars(value: str) -> bool:
    return any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value)


def _normalize_http_base_url(raw_url: str) -> str | None:
    cleaned = raw_url.strip()
    if not cleaned or _has_whitespace_or_control_chars(cleaned):
        return None
    parsed = urlsplit(cleaned)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    return cleaned


def _resolve_html_base_url(soup: BeautifulSoup, base_url: str | None) -> str | None:
    if not isinstance(base_url, str):
        return None
    effective_base = _normalize_http_base_url(base_url)
    if effective_base is None:
        return None

    base_tag = soup.find("base", href=True)
    if base_tag is None:
        return effective_base

    raw_href = base_tag.get("href")
    href = raw_href.strip() if isinstance(raw_href, str) else ""
    if not href or _has_whitespace_or_control_chars(href) or href.startswith("//"):
        return effective_base

    href_scheme = urlsplit(href).scheme.lower()
    if href_scheme in _UNSAFE_IMAGE_SCHEMES or href_scheme not in {"", "http", "https"}:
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
