"""Render images and image objects as Markdown image links with safe, resolved URLs."""

from urllib.parse import urljoin, urlsplit

from bs4 import Tag

from paper_parser._dom import _UNSAFE_IMAGE_SCHEMES, _has_whitespace_or_control_chars
from paper_parser._text import normalize_inline_ws

# The alt text LaTeXML gives an image when the author wrote none (arXiv 2402.18614v1).
_PLACEHOLDER_ALT = "Refer to caption"


def _render_image_url(
    raw_src: object,
    *,
    raw_alt: object = None,
    base_url: str | None = None,
) -> str:
    if not isinstance(raw_src, str):
        return ""
    src = raw_src.strip()
    if not src or _has_whitespace_or_control_chars(src) or src.startswith("//"):
        return ""

    src_scheme = urlsplit(src).scheme.lower()
    if src_scheme in _UNSAFE_IMAGE_SCHEMES:
        return ""
    if src_scheme and src_scheme not in {"http", "https"}:
        return ""

    if src_scheme in {"http", "https"}:
        resolved_url = src
    elif base_url is not None:
        resolved_url = urljoin(base_url, src)
    else:
        return ""

    if _has_whitespace_or_control_chars(resolved_url):
        return ""
    parsed_resolved = urlsplit(resolved_url)
    if parsed_resolved.scheme.lower() not in {"http", "https"} or not parsed_resolved.netloc:
        return ""

    safe_url = resolved_url.replace("\\", "%5C").replace("(", "%28").replace(")", "%29")

    alt_text = normalize_inline_ws(raw_alt) if isinstance(raw_alt, str) else ""
    safe_alt = (
        alt_text.replace("\\", r"\\").replace("[", r"\[").replace("]", r"\]")
        if alt_text
        else "Figure"
    )
    return f"![{safe_alt}]({safe_url})"


def _render_image(tag: Tag, *, base_url: str | None = None) -> str:
    raw_alt = tag.get("alt")
    if raw_alt == _PLACEHOLDER_ALT:
        raw_alt = None
    return _render_image_url(tag.get("src"), raw_alt=raw_alt, base_url=base_url)


def _render_image_object(tag: Tag, *, base_url: str | None = None) -> str:
    raw_type = tag.get("type")
    media_type = raw_type.split(";", 1)[0].strip().lower() if isinstance(raw_type, str) else ""
    if not media_type.startswith("image/"):
        return ""
    raw_alt = tag.get("aria-label") or tag.get("title")
    return _render_image_url(tag.get("data"), raw_alt=raw_alt, base_url=base_url)
