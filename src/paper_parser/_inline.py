"""Render inline content as Markdown: emphasis, code, links, math, SVG, notes and captions."""

import copy
import re
from collections.abc import Sequence
from typing import NamedTuple, TypeIs
from urllib.parse import urljoin, urlsplit

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    Node,
    _find_all_by_class,
    _find_first_by_class,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
    _text_content,
)
from paper_parser._equations import render_math
from paper_parser._images import _render_image, _render_image_object
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._text import (
    LINE_BREAK,
    _escape_block_start,
    inline_code_ticks,
    normalize_inline_ws,
)

# The parts of a LaTeXML note that are not its text: the mark, the "footnote:" type label, and the
# number current arXiv HTML prints inside the note, <span class="ltx_tag ltx_tag_note">1</span>.
_LTX_NOTE_META_CLASSES = frozenset({"ltx_note_mark", "ltx_note_type", "ltx_tag_note"})
# The footnote label each referenced note gets before rendering, unique in the document.
NOTE_LABEL_ATTR = "data-footnote-label"
# The 1-based `#ref-<N>` anchor assigned to each `<cite>` bibliography link before rendering.
CITE_REF_ATTR = "data-citation-ref"
# Contexts inside which `<cite>` links stay plain text (nested links, code, bibliographies).
_CITE_LISTING_CLASSES = frozenset({"ltx_listing", "ltx_lstlisting", "ltx_algorithm"})
# Containers whose renderers never call `_render_bibliography` on descendant `ltx_bibliography`.
_NON_BIB_CONTAINER_TAGS = frozenset(
    {"pre", "p", "table", "h1", "h2", "h3", "h4", "h5", "h6", "figcaption", "code"}
)
_NON_BIB_CONTAINER_CLASSES = _CITE_LISTING_CLASSES | {"ltx_caption", "ltx_note"}
# A note label that can serve as a GFM footnote label as it is: "1", "a".
_PLAIN_NOTE_LABEL_RE = re.compile(r"[A-Za-z0-9]+")
# Names for the marks LaTeX's \fnsymbol prints (∗ † ‡ § ¶ ‖, then doubled: "††") and for other
# symbols authors use as footnote marks, as LaTeXML prints them (arXiv 2401.11627v2, #footnotex1:
# "†"); each is named after its LaTeX macro or HTML entity.
_NOTE_SYMBOL_NAMES = {
    "∗": "ast",
    "*": "ast",
    "†": "dagger",
    "‡": "ddagger",
    "§": "sect",
    "¶": "para",
    "‖": "Vert",
    "⋆": "star",
    "♯": "sharp",
    "♭": "flat",
}
# LaTeXML's \textsuperscript and \textsubscript in running text: <sup class="ltx_sup">,
# <sub class="ltx_sub">. Footnote marks are <sup class="ltx_note_mark"> and render as notes.
_SCRIPT_CLASSES = frozenset({"ltx_sup", "ltx_sub"})
# The characters that open and close emphasis. Between the tags of a script nothing keeps them
# from doing so: "A<sup>*</sup> and B<sup>*</sup>" reads as emphasis from one star to the next.
_EMPHASIS_CHAR_RE = re.compile(r"[*_]")

_LTX_TAG_CLASS_RE = re.compile(r"^ltx_tag")
# Whitespace and line breaks at either end of emphasised text, which stay outside the markers.
_EMPHASIS_EDGES_RE = re.compile(rf"^([\s{LINE_BREAK}]*)(.*?)([\s{LINE_BREAK}]*)$", re.DOTALL)
# A line break in code, with the newline LaTeXML writes before it in the source and any
# whitespace after it ("benbatten/\n<br>TightVerification", arXiv 2401.11627v2, #footnotex2.2).
# A space before the break with no newline is the code's own.
_CODE_BREAK_RE = re.compile(rf"(?:[\r\n]\s*)?{LINE_BREAK}\s*")
_CAPTION_LABEL_RE = re.compile(
    r"^(?P<label>(?:Figure|Fig\.|Table|Algorithm|Listing)\s+[A-Za-z0-9.]+)\s*(?P<sep>[:.])?\s*(?P<rest>.*)$",
    re.IGNORECASE | re.DOTALL,
)
# A 4-digit publication year inside an author-year `ltx_tag_bibitem`: "(2021)", "(2024a)",
# "[1998]", "[2024a]" (arXiv 2205.07459v1, 2505.23833v1, 2503.23058v1).
_BIBITEM_YEAR_RE = re.compile(r"(?<!\d)\d{4}(?!\d)")
# Leading token of a bibliography tag or block before whitespace or separator punctuation:
# "Akhbardeh" in "Akhbardeh, F.", "Barrera-Ballesteros" in "Barrera-Ballesteros J. K.",
# "d’Avila" in "d’Avila Garcez, A." (arXiv 2505.23833v1, 2506.13124v1).
_BIBITEM_LEAD_TOKEN_RE = re.compile(r"^\W*([^\s,;:()\[\]]+)")
# Separator ending the first-author surname inside an author-year `ltx_tag_bibitem`:
# "Al-Rfou et al. (2019)", "Costa-jussà and Fonollosa (2016)", "Ben Allal (2023)"
# (arXiv 2012.15671v5 #bib, 2402.19173v1).
_BIBITEM_TAG_AUTHOR_END_RE = re.compile(
    r"\s+(?:et\s+al(?:\.|(?=\W|$))|and(?=\s|$))|\s*&\s*|[,(\[]", re.IGNORECASE
)
# Separator ending the first author in a "Firstname Surname" `ltx_bibblock` ("Rami Al-Rfou, ...",
# "Philip Gage. 1994.", "Marta R. Costa-jussà and ...", "J. Shen et al., 2024."); keeps
# single-letter initials like "R." and "O." inside the author name (arXiv 2012.15671v5 #bib,
# 2312.10275v2).
_BIBITEM_FIRST_AUTHOR_END_RE = re.compile(
    r",|;|\s+(?:and(?=\s|$)|et\s+al(?:\.|(?=\W|$)))|\s*&\s*|(?<=[^\W\d_]{2})\.(?=\s|$)",
    re.IGNORECASE,
)
_NON_WORD_RE = re.compile(r"[\W_]+")


def _is_note(node: Node) -> TypeIs[HtmlElement]:
    return isinstance(node, HtmlElement) and _has_class(node, "ltx_note")


def _note_role(note: HtmlElement) -> str:
    """`mark` for \\footnotemark, `text` for \\footnotetext, `note` for every other note."""
    classes = _tag_classes(note)
    if "ltx_role_footnotemark" in classes:
        return "mark"
    if "ltx_role_footnotetext" in classes:
        return "text"
    return "note"


def _note_content(note: HtmlElement) -> HtmlElement:
    content = _find_first_by_class(note, "ltx_note_content")
    if content is not None:
        return content
    outer = _find_first_by_class(note, "ltx_note_outer")
    return outer if outer is not None else note


def _printed_label(note: HtmlElement) -> str:
    """The label LaTeXML prints for a note: its number tag, else its mark ("1", "†")."""
    label = _find_first_by_class(note, "ltx_tag_note")
    if label is None:
        label = _find_first_by_class(note, "ltx_note_mark")
    return normalize_inline_ws(_text_content(label)) if label is not None else ""


def _reference_label(printed: str, used: set[str]) -> str:
    """A GFM footnote label for a note, unique among used (casefolded labels), which it joins.

    Letters and digits stay as printed; anything else is spelt out character by character, joined
    by `-`: a usual footnote symbol by its name, any other character as `u` and its hex code point
    ("††" gives `dagger-dagger`, "◊" gives `u25ca`). A label already used gets `-2`, `-3`, ...;
    GFM matches labels without regard to case, so after `a`, "A" gets `A-2`.
    """
    if _PLAIN_NOTE_LABEL_RE.fullmatch(printed):
        base = printed
    else:
        names = (
            _NOTE_SYMBOL_NAMES.get(ch, f"u{ord(ch):04x}") for ch in printed if not ch.isspace()
        )
        base = "-".join(names) or "note"
    label = base
    suffix = 2
    while label.casefold() in used:
        label = f"{base}-{suffix}"
        suffix += 1
    used.add(label.casefold())
    return label


def _copy_note_text(target: HtmlElement, source: HtmlElement) -> None:
    """Give a footnotemark the text of the note it marks."""
    content = _note_content(target)
    for child in list(content):
        content.remove(child)
    src = _note_content(source)
    content.text = src.text
    for child in src:
        content.append(copy.deepcopy(child))


def _drop_space_before(note: HtmlElement) -> None:
    """A footnote reference follows its word directly: "dataset <note>" reads "dataset[^4]"."""
    prev = note.getprevious()
    if prev is not None:
        if prev.tail:
            prev.tail = prev.tail.rstrip()
        return
    parent = note.getparent()
    if parent is not None and parent.text:
        parent.text = parent.text.rstrip()


def _is_removed(note: HtmlElement, removed: set[HtmlElement]) -> bool:
    return note in removed or any(ancestor in removed for ancestor in note.iterancestors())


def _prepare_footnotes(notes: list[HtmlElement]) -> tuple[bool, bool]:
    """Pair each footnotemark with the text it marks, and label every note that is referenced.

    A footnotemark takes the text of the footnotetext with its printed label, which then renders
    nowhere else; failing that, of the footnote with that label, which it prints again (arXiv
    2308.12950v3, #footnotex1 repeats footnote 1). Each referenced note gets a footnote label,
    unique in the document, in `NOTE_LABEL_ATTR`. Returns `(has_labeled, has_unmarked)`: whether
    any note got a footnote label, and whether any footnotetext stayed unmarked.
    """
    if not notes:
        return False, False
    texts: dict[str, list[HtmlElement]] = {}
    footnotes: dict[str, HtmlElement] = {}
    for note in notes:
        role = _note_role(note)
        if role == "text":
            texts.setdefault(_printed_label(note), []).append(note)
        elif role == "note":
            footnotes.setdefault(_printed_label(note), note)
    used: set[str] = set()
    removed: set[HtmlElement] = set()
    for note in notes:
        if _is_removed(note, removed) or _note_role(note) == "text":
            continue
        _drop_space_before(note)
        printed = _printed_label(note)
        if _note_role(note) == "mark":
            source = texts[printed].pop(0) if texts.get(printed) else footnotes.get(printed)
            if source is None:
                continue
            _copy_note_text(note, source)
            if _note_role(source) == "text":
                source.drop_tree()
                removed.add(source)
        note.set(NOTE_LABEL_ATTR, _reference_label(printed, used))
    has_unmarked = any(not _is_removed(note, removed) for queue in texts.values() for note in queue)
    return bool(used), has_unmarked


def _bibitem_lead_word(text: str) -> str:
    match = _BIBITEM_LEAD_TOKEN_RE.match(text)
    if match is None:
        return ""
    return _NON_WORD_RE.sub("", match.group(1)).casefold()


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
    tag_lead = _bibitem_lead_word(tag_text)
    if not tag_lead or not any(ch.isalpha() for ch in tag_lead):
        return False
    if tag_lead == _bibitem_lead_word(block_text):
        return True
    surname = _tag_surname_words(tag_text)
    first_author = _first_author_words(block_text)
    return (
        bool(surname)
        and len(first_author) >= len(surname)
        and first_author[-len(surname) :] == surname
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
    return normalize_inline_ws(" ".join(parts))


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
) -> dict[str, str]:
    """Map each non-empty `ltx_bibitem`'s HTML id to its 1-based `ref-<N>` anchor."""
    anchors: dict[str, str] = {}
    seen_items: set[HtmlElement] = set()
    idx = 0
    for bib in bibliographies:
        if not _is_rendered_bibliography(bib, root=root):
            continue
        for item in _find_all_by_class(bib, "ltx_bibitem", skip_tags=_SKIP_MATH_AND_SVG):
            if item in seen_items:
                continue
            seen_items.add(item)
            if not _render_bibitem(item, base_url=base_url):
                continue
            idx += 1
            raw_id = item.get("id")
            if raw_id and (item_id := raw_id.strip()) and item_id not in anchors:
                anchors[item_id] = f"ref-{idx}"
    return anchors


def _prepare_citations(
    bibliographies: Sequence[HtmlElement],
    cites: Sequence[HtmlElement],
    notes: Sequence[HtmlElement],
    *,
    root: HtmlElement,
    base_url: str | None = None,
    raw_base_url: str | None = None,
) -> None:
    """Map each rendered `ltx_bibitem` id to its 1-based `ref-<N>` anchor and annotate matching
    `<cite>` links in `CITE_REF_ATTR`.

    LaTeXML's HTML ids (e.g. `#bib.bib67` for entry `[68]` in arXiv 2512.14480) can differ from
    rendered order, and non-numeric bibliographies have no printed number; numbering by rendered
    `## References` order gives one `#ref-<N>` contract for every paper.
    """
    if not bibliographies:
        return
    anchors = _collect_bibitem_anchors(bibliographies, root=root, base_url=base_url)
    if not anchors:
        return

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


def _note_parts(note: HtmlElement, *, base_url: str | None) -> tuple[HtmlElement | None, str]:
    """The superscript a note's text opens with, if any, and the rest of its text, on one line."""
    lead: HtmlElement | None = None
    parts: list[str] = []
    for child in _iter_children(_note_content(note)):
        if isinstance(child, HtmlElement):
            if _tag_classes(child) & _LTX_NOTE_META_CLASSES:
                continue
            if lead is None and _is_script(child) and not normalize_inline_ws("".join(parts)):
                lead = child
                continue
            parts.append(_render_inline(child, base_url=base_url))
        else:
            parts.append(child)
    return lead, normalize_inline_ws("".join(parts))


def _note_text(note: HtmlElement, *, base_url: str | None = None) -> str:
    """The text of a note, without its mark, type label and number, on one line."""
    lead, text = _note_parts(note, base_url=base_url)
    if lead is None:
        return text
    return _render_script(lead, base_url=base_url, figure_collector=None) + text


def _render_note_paragraph(note: HtmlElement, *, base_url: str | None = None) -> str:
    """A note outside running text: its printed label, a space, then its text.

    When the text opens with a superscript, that is the label the author printed (arXiv
    2401.11627v2, #footnotex1: LaTeXML's mark is a dagger, the text opens with a superscript star).
    A label that would open a list item or heading ("*", "-", "#") is escaped.
    """
    lead, text = _note_parts(note, base_url=base_url)
    if not text:
        return ""
    if lead is None:
        label = _printed_label(note)
    else:
        parts = (
            _render_inline(child, base_url=base_url, font_spans=False, emphasis=False)
            for child in _iter_children(lead)
        )
        label = normalize_inline_ws("".join(parts))
    return _escape_block_start(" ".join(part for part in (label, text) if part))


def _is_unmarked_footnotetext(note: HtmlElement) -> bool:
    """True for a footnotetext no footnotemark took: it is printed as a paragraph of its own."""
    return _note_role(note) == "text" and NOTE_LABEL_ATTR not in note.attrib


def _render_ltx_note(tag: HtmlElement, *, base_url: str | None = None) -> str:
    """Render a note in running text as its footnote reference, `[^label]`.

    A footnotemark that marks no text keeps its printed mark as a superscript; a footnotetext no
    mark points to renders nothing here, and the enclosing block prints it after itself.
    """
    label = tag.get(NOTE_LABEL_ATTR)
    if label is not None:
        return f"[^{label}]" if _note_text(tag, base_url=base_url) else ""
    if _note_role(tag) == "mark":
        printed = _printed_label(tag)
        return f"<sup>{_escape_emphasis_chars(printed)}</sup>" if printed else ""
    return ""


def _render_special_inline(
    node: HtmlElement,
    name: str,
    classes: set[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    cite_links: bool,
) -> str | None:
    """Render inline elements with dedicated handling; None means render children as text."""
    if name == "svg":
        return render_inline_svg(node, figure_collector=figure_collector)
    if "ltx_note" in classes:
        return _render_ltx_note(node, base_url=base_url)
    if "ltx_note_type" in classes:
        return ""
    if name == "math":
        return render_math(node)
    if _is_script(node):
        return _render_script(
            node, base_url=base_url, figure_collector=figure_collector, cite_links=cite_links
        )
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    if name == "br":
        return LINE_BREAK
    return None


def _is_script(node: Node) -> TypeIs[HtmlElement]:
    return (
        isinstance(node, HtmlElement)
        and _tag_name(node) in ("sup", "sub")
        and bool(_tag_classes(node) & _SCRIPT_CLASSES)
    )


def _escape_emphasis_chars(text: str) -> str:
    return _EMPHASIS_CHAR_RE.sub(r"\\\g<0>", text)


def _render_script(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    cite_links: bool = True,
) -> str:
    """Render a superscript or subscript in text as `<sup>` / `<sub>` around its plain content.

    Emphasis inside is dropped: LaTeXML italicises symbols there ("SoA.<sup>†</sup>", arXiv
    2401.11627v2), and `*` markers next to a word do not open emphasis ("Model*(128)*"). `*` and
    `_` in its text outside math are escaped.
    """
    name = _tag_name(node)
    inner = "".join(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            emphasis=False,
            escape_emphasis=True,
            cite_links=cite_links,
        )
        for child in _iter_children(node)
    )
    text = normalize_inline_ws(inner)
    return f"<{name}>{text}</{name}>" if text else ""


def _wrap_emphasis(inner: str, marker: str) -> str:
    """Wrap inner in a Markdown emphasis marker, leaving its outer whitespace and breaks outside."""
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{marker}{core}{marker}{trail}"


def _inline_code(inner: str) -> str:
    # A break in code splits a long token over two lines ("https://github.com/benbatten/
    # <br>TightVerification...", arXiv 2401.11627v2), so the two halves join.
    cleaned = _CODE_BREAK_RE.sub("", inner).strip()
    if not cleaned:
        return ""
    ticks = inline_code_ticks(cleaned)
    pad = " " if cleaned.startswith("`") or cleaned.endswith("`") else ""
    return f"{ticks}{pad}{cleaned}{pad}{ticks}"


def _render_code_piece(text: str) -> str:
    """Render one non-script run of a code span, keeping outer spaces outside backticks."""
    joined = _CODE_BREAK_RE.sub("", text)
    core = joined.strip()
    if not core:
        return joined
    lead = joined[: len(joined) - len(joined.lstrip())]
    trail = joined[len(joined.rstrip()) :]
    return f"{lead}{_inline_code(core)}{trail}"


def _is_code_span(name: str, classes: set[str], *, font_spans: bool) -> bool:
    return name == "code" or (font_spans and name == "span" and "ltx_font_typewriter" in classes)


def _render_code_span(
    node: HtmlElement,
    *,
    is_typewriter: bool,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
    escape_emphasis: bool,
) -> str:
    """Render `<code>` or a LaTeXML typewriter span, keeping notes after and scripts outside.

    LaTeXML puts `<sup>` and `<sub>` inside typewriter spans (e.g. `rf+sa-CNN<sup>∗</sup>(Simul.)`
    in arXiv 2406.07843v3, #S4.T2.2.4.1.1); inside backticks those tags would read as literal text,
    so code closes before each script and reopens after it.
    """
    runs: list[tuple[bool, str]] = []
    code_buf: list[str] = []
    notes_out: list[str] = []
    has_script = False

    def _flush_code() -> None:
        if code_buf:
            runs.append((False, "".join(code_buf)))
            code_buf.clear()

    for child in _iter_children(node):
        if _is_note(child):
            # A footnote on code text is no code (\texttt{pandas\footnote{...}}, arXiv
            # 2308.12950v3): its reference follows the code span.
            notes_out.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    font_spans=font_spans,
                    emphasis=emphasis,
                    escape_emphasis=escape_emphasis,
                )
            )
        elif _is_script(child):
            script = _render_script(
                child, base_url=base_url, figure_collector=figure_collector, cite_links=False
            )
            if script:
                _flush_code()
                has_script = True
                runs.append((True, script))
        else:
            code_buf.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    font_spans=font_spans,
                    emphasis=emphasis,
                    escape_emphasis=escape_emphasis,
                    cite_links=False,
                )
            )
    _flush_code()
    after = "".join(notes_out)

    # LaTeXML's typewriter text; with math in it, code would show the TeX raw.
    if is_typewriter and any(not is_script and "$" in text for is_script, text in runs):
        return "".join(text for _, text in runs) + after
    if not has_script:
        return _inline_code("".join(text for _, text in runs)) + after
    rendered = "".join(
        text if is_script else _render_code_piece(text) for is_script, text in runs
    ).strip()
    return rendered + after


def _find_closing_backticks(text: str, start: int, fence_len: int) -> int:
    """Index right after the matching run of exactly `fence_len` backticks, or -1."""
    pos = start
    end = len(text)
    while pos < end:
        tick = text.find("`", pos)
        if tick < 0:
            return -1
        run_end = tick
        while run_end < end and text[run_end] == "`":
            run_end += 1
        if run_end - tick == fence_len:
            return run_end
        pos = run_end
    return -1


def _find_closing_dollar(text: str, start: int) -> int:
    """Index right after the closing unescaped `$` of an inline math span, or -1."""
    pos = start
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "$":
            return pos + 1
        pos += 1
    return -1


def _escape_link_text(text: str) -> str:
    """Escape unescaped `[` / `]` and a trailing unpaired `\\` outside code spans and math."""
    out: list[str] = []
    pos = 0
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            if pos + 1 < end:
                out.append(text[pos : pos + 2])
                pos += 2
            else:
                out.append("\\\\")
                pos += 1
        elif ch == "`":
            run_end = pos
            while run_end < end and text[run_end] == "`":
                run_end += 1
            close = _find_closing_backticks(text, run_end, run_end - pos)
            stop = close if close > 0 else run_end
            out.append(text[pos:stop])
            pos = stop
        elif ch == "$":
            close = _find_closing_dollar(text, pos + 1)
            stop = close if close > 0 else pos + 1
            out.append(text[pos:stop])
            pos = stop
        elif ch in "[]":
            out.append(f"\\{ch}")
            pos += 1
        else:
            out.append(ch)
            pos += 1
    return "".join(out)


def _format_citation_link(inner: str, ref: str) -> str:
    label = inner.replace(LINE_BREAK, " ").strip()
    if not label:
        return ""
    return f"[{_escape_link_text(label)}](#{ref})"


def _wrap_inline_text(
    node: HtmlElement, name: str, inner: str, *, emphasis: bool, cite_links: bool
) -> str:
    """Apply Markdown emphasis / link-text formatting to rendered children."""
    if name in ("strong", "b"):
        return _wrap_emphasis(inner, "**") if emphasis else inner
    if name in ("em", "i"):
        return _wrap_emphasis(inner, "*") if emphasis else inner
    if name == "a":
        if cite_links and (ref := node.get(CITE_REF_ATTR)) is not None:
            return _format_citation_link(inner, ref)
        return inner.strip()
    return inner


class _Font(NamedTuple):
    bold: bool = False
    italic: bool = False


_FONT_CLASSES = frozenset(
    {"ltx_font_bold", "ltx_font_medium", "ltx_font_italic", "ltx_font_upright"}
)


def _is_font_span(node: Node) -> TypeIs[HtmlElement]:
    return (
        isinstance(node, HtmlElement)
        and _tag_name(node) == "span"
        and bool(_tag_classes(node) & _FONT_CLASSES)
    )


def _font_within(classes: set[str], outer: _Font) -> _Font:
    return _Font(
        bold=("ltx_font_bold" in classes or outer.bold) and "ltx_font_medium" not in classes,
        italic=("ltx_font_italic" in classes or outer.italic) and "ltx_font_upright" not in classes,
    )


def _font_runs(
    node: HtmlElement,
    font: _Font,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    cite_links: bool,
) -> list[tuple[str, _Font]]:
    runs: list[tuple[str, _Font]] = []
    for child in _iter_children(node):
        if _is_font_span(child):
            inner_font = _font_within(_tag_classes(child), font)
            runs.extend(
                _font_runs(
                    child,
                    inner_font,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    cite_links=cite_links,
                )
            )
        else:
            # A superscript keeps no emphasis, so it sits outside the markers:
            # "**Ben Batten**<sup>∗</sup>" (arXiv 2401.11627v2, #p2.1).
            run_font = _Font() if _is_script(child) else font
            rendered = _render_inline(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                cite_links=cite_links,
            )
            runs.append((rendered, run_font))
    return runs


def _stretch_end(runs: list[tuple[str, _Font]], start: int, *, bold: bool) -> int:
    """The index after the runs from start on that are all bold (bold=True) or all italic."""
    end = start
    while end < len(runs) and (runs[end][1].bold if bold else runs[end][1].italic):
        end += 1
    return end


def _nest_emphasis(runs: list[tuple[str, _Font]], outer: _Font) -> str:
    """Wrap runs in emphasis markers that nest the way CommonMark reads them back.

    Where bold and italic overlap, the one covering more runs from here opens first and the other
    nests inside it; on a tie italic is outside: bold italic then italic gives `***a** b*`, bold
    italic alone `***a***`.
    """
    parts: list[str] = []
    idx = 0
    while idx < len(runs):
        text, font = runs[idx]
        new_bold = font.bold and not outer.bold
        new_italic = font.italic and not outer.italic
        if not (new_bold or new_italic):
            parts.append(text)
            idx += 1
            continue
        bold_end = _stretch_end(runs, idx, bold=True) if new_bold else idx
        italic_end = _stretch_end(runs, idx, bold=False) if new_italic else idx
        if italic_end >= bold_end:
            inner = _nest_emphasis(runs[idx:italic_end], outer._replace(italic=True))
            parts.append(_wrap_emphasis(inner, "*"))
            idx = italic_end
        else:
            inner = _nest_emphasis(runs[idx:bold_end], outer._replace(bold=True))
            parts.append(_wrap_emphasis(inner, "**"))
            idx = bold_end
    return "".join(parts)


def _render_font_span(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    cite_links: bool,
) -> str:
    """Render a LaTeXML bold/italic span (\\textbf, \\textit) as Markdown emphasis.

    Spans nest, and an inner \\textmd or \\textup span switches bold or italic back off
    ("**38.3** (+5.6)", arXiv 2112.12750v1), so the markers follow each run's font.
    """
    font = _font_within(_tag_classes(node), _Font())
    merged: list[tuple[str, _Font]] = []
    for text, run_font in _font_runs(
        node, font, base_url=base_url, figure_collector=figure_collector, cite_links=cite_links
    ):
        if merged and merged[-1][1] == run_font:
            merged[-1] = (merged[-1][0] + text, run_font)
        else:
            merged.append((text, run_font))
    return _nest_emphasis(merged, _Font())


def _render_inline(
    node: Node,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    font_spans: bool = True,
    emphasis: bool = True,
    escape_emphasis: bool = False,
    cite_links: bool = True,
) -> str:
    """Render node as inline Markdown; font_spans False leaves LaTeXML bold/italic/typewriter text
    plain, for headings, caption labels and references, and emphasis False also leaves `<em>` and
    `<strong>` plain."""
    if isinstance(node, str):
        return _escape_emphasis_chars(node) if escape_emphasis else node

    name = _tag_name(node)
    classes = _tag_classes(node)
    special = _render_special_inline(
        node,
        name,
        classes,
        base_url=base_url,
        figure_collector=figure_collector,
        cite_links=cite_links,
    )
    if special is not None:
        return special
    if font_spans and _is_font_span(node):
        return _render_font_span(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            cite_links=cite_links,
        )
    if _is_code_span(name, classes, font_spans=font_spans):
        return _render_code_span(
            node,
            is_typewriter=name == "span",
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=escape_emphasis,
        )

    inner = "".join(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=escape_emphasis,
            cite_links=cite_links,
        )
        for child in _iter_children(node)
    )
    return _wrap_inline_text(node, name, inner, emphasis=emphasis, cite_links=cite_links)


def _find_caption_tag_span(tag: HtmlElement) -> HtmlElement | None:
    for node in tag.iter():
        if node is tag:
            continue
        if any(_LTX_TAG_CLASS_RE.match(cls) for cls in _tag_classes(node)):
            return node
    return None


def _render_caption(tag: HtmlElement, *, base_url: str | None = None) -> str:
    tag_span = _find_caption_tag_span(tag)
    if tag_span is not None:
        label = normalize_inline_ws(_render_inline(tag_span, base_url=base_url, font_spans=False))
        rest_parts = [
            _render_inline(child, base_url=base_url)
            for child in _iter_children(tag)
            if child is not tag_span
        ]
        # Manual line breaks inside \caption (arXiv 2205.07459v1, 2103.00020) collapse to spaces
        # just like headings and table cells rather than becoming Markdown hard breaks.
        rest = normalize_inline_ws("".join(rest_parts))
        if label:
            return f"**{label}** {rest}" if rest else f"**{label}**"

    text = normalize_inline_ws(_render_inline(tag, base_url=base_url, font_spans=False))
    if not text:
        return ""
    match = _CAPTION_LABEL_RE.match(text)
    if match is not None:
        label = match.group("label").strip()
        sep = match.group("sep") or ":"
        rest = match.group("rest").strip()
        return f"**{label}{sep}** {rest}" if rest else f"**{label}{sep}**"
    return f"**{text}**"
