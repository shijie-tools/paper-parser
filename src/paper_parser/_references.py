"""Render bibliographies (`ltx_bibliography`) and prepare `#ref-<N>` citation links."""

import re
from collections.abc import Mapping, Sequence
from urllib.parse import urljoin, urlsplit

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    _find_all_by_class,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
)
from paper_parser._footnotes import _note_role
from paper_parser._inline import CITE_REF_ATTR, _render_inline
from paper_parser._text import normalize_inline_ws, normalize_prose

# Contexts inside which `<cite>` links stay plain text (nested links, code, bibliographies).
_CITE_LISTING_CLASSES = frozenset({"ltx_listing", "ltx_lstlisting", "ltx_algorithm"})
# Containers whose renderers never call `_render_bibliography` on descendant `ltx_bibliography`.
_NON_BIB_CONTAINER_TAGS = frozenset(
    {"pre", "p", "table", "h1", "h2", "h3", "h4", "h5", "h6", "figcaption", "code"}
)
_NON_BIB_CONTAINER_CLASSES = _CITE_LISTING_CLASSES | {"ltx_caption", "ltx_note"}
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


def _render_bibitem(item: HtmlElement, *, base_url: str | None = None) -> str:
    """Render one `ltx_bibitem` entry on a single line, without citation links."""
    # Children are the tag span ("[13]" or "Akhbardeh et al. (2021)") followed by the bibblocks;
    # joining with spaces keeps adjacent blocks from running together. Natbib author-year items
    # repeat the leading author surname in `ltx_tag_bibitem` and the immediately following
    # `ltx_bibblock` — either surname-first (arXiv 2205.07459v1, 2505.23833v1) or Firstname
    # Surname with the year in the entry body (arXiv 2012.15671v5, 2402.19173v1); omit the tag
    # when it duplicates the entry.
    rendered: list[tuple[HtmlElement | None, str]] = [
        (
            child if isinstance(child, HtmlElement) else None,
            _render_inline(child, base_url=base_url, font_spans=False, cite_links=False),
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


def _render_bibliography(
    node: HtmlElement,
    *,
    base_url: str | None = None,
    rendered_bibitems: Mapping[HtmlElement, str] | None = None,
) -> str:
    """Render a LaTeXML bibliography as `## References` with one `- <entry>` line per item.

    Keeping the reference list lets numeric citations such as "[34]" be resolved to a paper.
    """
    entries: list[str] = []
    for item in _find_all_by_class(node, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG):
        if rendered_bibitems is not None and item in rendered_bibitems:
            entry = rendered_bibitems[item]
        else:
            entry = _render_bibitem(item, base_url=base_url)
        if entry:
            entries.append(f"- {entry}")
    if not entries:
        return ""
    return "## References\n\n" + "\n".join(entries)


def _same_document_key(raw_url: str) -> tuple[str, str, str, str] | None:
    try:
        parsed = urlsplit(raw_url.strip())
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.netloc:
        return None
    return (scheme, parsed.netloc.lower(), parsed.path.rstrip("/"), parsed.query)


def _citation_target_id(
    href: str | None, *, base_url: str | None, page_keys: set[tuple[str, str, str, str]]
) -> str | None:
    """Return the fragment id of a same-document bibliography href, else None.

    Accepts bare `#id` fragments as well as full same-document URLs emitted by older LaTeXML
    builds (e.g. `https://arxiv.org/html/2503.23058v1#bib.bib13` in arXiv 2503.23058v1).
    """
    if not href:
        return None
    cleaned = href.strip()
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        return None
    fragment = parsed.fragment.strip()
    if not fragment:
        return None
    if not (parsed.scheme or parsed.netloc or parsed.path or parsed.query):
        return fragment
    if not page_keys:
        return None
    scheme = parsed.scheme.lower()
    if scheme and scheme not in ("http", "https"):
        return None
    try:
        resolved = cleaned if scheme else (urljoin(base_url, cleaned) if base_url else "")
    except ValueError:
        return None
    key = _same_document_key(resolved) if resolved else None
    return fragment if key is not None and key in page_keys else None


def _in_excluded_cite_context(a: HtmlElement) -> bool:
    """True when `a` sits inside a context where citation links would break or nest."""
    in_caption = False
    in_note = False
    for anc in a.iterancestors():
        name = _tag_name(anc)
        classes = _tag_classes(anc)
        if name == "figcaption" or "ltx_caption" in classes:
            in_caption = True
        if "ltx_note" in classes:
            in_note = True
        if name == "a" or "ltx_bibliography" in classes:
            return True
        if not in_note and name in ("code", "pre"):
            return True
        # Algorithm/listing floats wrap their caption inside `<figure class="ltx_algorithm">`
        # (arXiv 2602.00735v1 #alg1); allow links in the caption and footnotes, not in code lines.
        if not in_caption and not in_note and (classes & _CITE_LISTING_CLASSES):
            return True
    return False


def _is_rendered_bibliography(bib: HtmlElement, *, root: HtmlElement) -> bool:
    """True when `bib` is attached to `root` and not inside an atomic non-bibliography block."""
    if bib is root:
        return True
    for anc in bib.iterancestors():
        if anc is root:
            return True
        if _tag_name(anc) in _NON_BIB_CONTAINER_TAGS or (
            _tag_classes(anc) & _NON_BIB_CONTAINER_CLASSES
        ):
            return False
    return False


def _collect_bibitem_anchors(
    bibliographies: Sequence[HtmlElement], *, root: HtmlElement, base_url: str | None
) -> tuple[dict[str, str], dict[HtmlElement, str]]:
    """Map each non-empty `ltx_bibitem`'s HTML id to its 1-based `ref-<N>` anchor and cache its
    rendered text so `_render_bibliography` does not render every entry twice.

    When a document includes multiple `ltx_bibliography` sections with identical rendered entries
    (for instance a merged main paper and supplementary material where LaTeXML points every
    `<cite>` at the later copy, as in arXiv 2608.02792 `#bib` and `#as1_bib`), later duplicates
    alias to the first bibliography's `ref-<N>` while entries unique to the later bibliography keep
    their own 1-based position.
    """
    anchors: dict[str, str] = {}
    rendered_bibitems: dict[HtmlElement, str] = {}
    first_ref_by_entry: dict[str, str] = {}
    idx = 0
    for bib in bibliographies:
        if not _is_rendered_bibliography(bib, root=root):
            continue
        bib_entries: list[tuple[str, str]] = []
        for item in _find_all_by_class(bib, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG):
            if item in rendered_bibitems:
                continue
            rendered = _render_bibitem(item, base_url=base_url)
            rendered_bibitems[item] = rendered
            if not rendered:
                continue
            idx += 1
            ref = first_ref_by_entry.get(rendered, f"ref-{idx}")
            bib_entries.append((rendered, ref))
            raw_id = item.get("id")
            if raw_id and (item_id := raw_id.strip()) and item_id not in anchors:
                anchors[item_id] = ref
        for entry_text, ref in bib_entries:
            first_ref_by_entry.setdefault(entry_text, ref)
    return anchors, rendered_bibitems


def _prepare_citations(
    bibliographies: Sequence[HtmlElement],
    cites: Sequence[HtmlElement],
    notes: Sequence[HtmlElement],
    *,
    root: HtmlElement,
    base_url: str | None = None,
    raw_base_url: str | None = None,
) -> dict[HtmlElement, str]:
    """Map each rendered `ltx_bibitem` id to its 1-based `ref-<N>` anchor, annotate matching
    `<cite>` links in `CITE_REF_ATTR`, and return cached rendered `ltx_bibitem` strings.

    LaTeXML's HTML ids (e.g. `#bib.bib67` for entry `[68]` in arXiv 2512.14480) can differ from
    rendered order, and non-numeric bibliographies have no printed number; numbering by rendered
    `## References` order gives one `#ref-<N>` contract for every paper.
    """
    if not bibliographies:
        return {}
    anchors, rendered_bibitems = _collect_bibitem_anchors(
        bibliographies, root=root, base_url=base_url
    )
    if not anchors:
        return rendered_bibitems

    page_keys = {
        key
        for candidate in (raw_base_url, base_url)
        if candidate and (key := _same_document_key(candidate)) is not None
    }

    all_cites = list(cites)
    # `_prepare_footnotes` deep-copies matched `\footnotetext` content into `\footnotemark`,
    # creating new `<cite>` elements after `_preprocess_tree` ran.
    for note in notes:
        if _note_role(note) == "mark":
            all_cites.extend(el for el in note.iter("cite") if isinstance(el, HtmlElement))

    for cite in all_cites:
        for a in cite.iter("a"):
            if not isinstance(a, HtmlElement) or _in_excluded_cite_context(a):
                continue
            target_id = _citation_target_id(a.get("href"), base_url=base_url, page_keys=page_keys)
            if target_id is not None and (ref := anchors.get(target_id)) is not None:
                a.set(CITE_REF_ATTR, ref)
    return rendered_bibitems
