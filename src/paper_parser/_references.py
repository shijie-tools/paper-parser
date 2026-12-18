"""Render bibliographies (`ltx_bibliography`) as Markdown lists."""

import re

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    _find_all_by_class,
    _has_class,
    _iter_children,
)
from paper_parser._inline import _render_inline
from paper_parser._text import normalize_inline_ws, normalize_prose

# A 4-digit publication year inside an author-year `ltx_tag_bibitem`: "(2021)", "(2024a)",
# "[1998]", "[2024a]" (arXiv 2205.07459v1, 2505.23833v1, 2503.23058v1).
_BIBITEM_YEAR_RE = re.compile(r"(?<!\d)\d{4}(?!\d)")
# Separator ending the first-author surname inside an author-year `ltx_tag_bibitem`:
# "Al-Rfou et al. (2019)", "Costa-jussà and Fonollosa (2016)", "Ben Allal (2023)",
# "d’Avila Garcez & Lamb (2020)" (arXiv 2012.15671v5 #bib, 2402.19173v1, 2505.23833v1).
_BIBITEM_TAG_AUTHOR_END_RE = re.compile(
    r"\s+(?:et\s+al(?:\.|(?=\W|$))|and(?=\s|$))|\s*&\s*|[,(\[]", re.IGNORECASE
)
# Separator ending the first author in `ltx_bibblock`, covering both surname-first ("Akhbardeh, F.",
# "Barrera-Ballesteros J. K.") and "Firstname Surname" ("Rami Al-Rfou, ...", "Philip Gage. 1994.",
# "Marta R. Costa-jussà and ...", "J. Shen et al., 2024."); keeps single-letter initials like "R."
# and "O." inside the author name (arXiv 2012.15671v5 #bib, 2312.10275v2, 2506.13124v1).
_BIBITEM_FIRST_AUTHOR_END_RE = re.compile(
    r",|;|\s+(?:and(?=\s|$)|et\s+al(?:\.|(?=\W|$)))|\s*&\s*|(?<=[^\W\d_]{2})\.(?=\s|$)",
    re.IGNORECASE,
)
_NON_WORD_RE = re.compile(r"[\W_]+")


def _normalized_words(text: str) -> list[str]:
    return [word for token in text.split() if (word := _NON_WORD_RE.sub("", token).casefold())]


def _tag_surname_words(tag_text: str) -> list[str]:
    before_year = _BIBITEM_YEAR_RE.split(tag_text, maxsplit=1)[0]
    lead = _BIBITEM_TAG_AUTHOR_END_RE.split(before_year, maxsplit=1)[0]
    return _normalized_words(lead)


def _first_author_words(block_text: str) -> list[str]:
    segment = _BIBITEM_FIRST_AUTHOR_END_RE.split(block_text, maxsplit=1)[0]
    return _normalized_words(segment)


def _entry_contains_year(entry_text: str, year: str) -> bool:
    return any(match.group(0) == year for match in _BIBITEM_YEAR_RE.finditer(entry_text))


def _is_redundant_bibitem_tag(tag_text: str, block_text: str, entry_text: str) -> bool:
    """True when `tag_text` is an author-year label repeating the start of the bibliography item."""
    if not tag_text or not block_text:
        return False
    if tag_text.startswith("[") and tag_text.endswith("]"):
        return False
    year_match = _BIBITEM_YEAR_RE.search(tag_text)
    if year_match is None:
        return False
    surname = _tag_surname_words(tag_text)
    if not surname or not any(ch.isalpha() for ch in surname[0]):
        return False
    first_author = _first_author_words(block_text)
    return (
        len(first_author) >= len(surname)
        and (first_author[: len(surname)] == surname or first_author[-len(surname) :] == surname)
        and _entry_contains_year(entry_text, year_match.group(0))
    )


def _render_bibitem(
    item: HtmlElement,
    *,
    base_url: str | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render one `ltx_bibitem` entry on a single line."""
    # Children are the tag span ("[13]" or "Akhbardeh et al. (2021)") followed by the bibblocks;
    # joining with spaces keeps adjacent blocks from running together. Natbib author-year items
    # repeat the leading author surname in `ltx_tag_bibitem` and the immediately following
    # `ltx_bibblock` — either surname-first (arXiv 2205.07459v1, 2505.23833v1) or Firstname
    # Surname with the year in the entry body (arXiv 2012.15671v5, 2402.19173v1); omit the tag
    # when it duplicates the entry.
    rendered: list[tuple[HtmlElement | None, str]] = [
        (
            child if isinstance(child, HtmlElement) else None,
            _render_inline(
                child,
                base_url=base_url,
                font_spans=False,
                internal_ref_ids=internal_ref_ids,
            ),
        )
        for child in _iter_children(item)
    ]
    skip_idx: int | None = None
    for idx, (child, text) in enumerate(rendered):
        if child is None or not _has_class(child, "ltx_tag_bibitem"):
            continue
        tag_text = normalize_inline_ws(text)
        for next_idx, (next_child, next_text) in enumerate(rendered[idx + 1 :], start=idx + 1):
            block_text = normalize_inline_ws(next_text)
            if not block_text:
                continue
            if next_child is not None and _has_class(next_child, "ltx_bibblock"):
                entry_text = normalize_inline_ws(" ".join(t for _, t in rendered[next_idx:]))
                if _is_redundant_bibitem_tag(tag_text, block_text, entry_text):
                    skip_idx = idx
            break
        break
    parts = [text for idx, (_, text) in enumerate(rendered) if idx != skip_idx]
    return normalize_prose(" ".join(parts))


def _render_bibliography_entries(
    node: HtmlElement,
    *,
    base_url: str | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> tuple[str, tuple[str, ...]]:
    """Render a LaTeXML bibliography as `(markdown, entry_ids)` in rendered list order.

    Keeping the reference list lets numeric citations such as "[34]" be resolved to a paper, and
    returning each rendered `ltx_bibitem`'s LaTeXML `id` (or `""` if absent) aligns internal
    `#bib.bibN` links with list positions.
    """
    entries: list[str] = []
    entry_ids: list[str] = []
    for item in _find_all_by_class(node, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG):
        entry = _render_bibitem(item, base_url=base_url, internal_ref_ids=internal_ref_ids)
        if not entry:
            continue
        entries.append(f"- {entry}")
        entry_ids.append((item.get("id") or "").strip())
    if not entries:
        return "", ()
    return "## References\n\n" + "\n".join(entries), tuple(entry_ids)


def _render_bibliography(
    node: HtmlElement,
    *,
    base_url: str | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render a LaTeXML bibliography as `## References` with one `- <entry>` line per item."""
    markdown, _ = _render_bibliography_entries(
        node, base_url=base_url, internal_ref_ids=internal_ref_ids
    )
    return markdown
