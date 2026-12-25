"""Pair, label and render LaTeXML footnotes (`ltx_note`)."""

import copy
import re
from typing import Protocol, TypeIs

from lxml.html import HtmlElement

from paper_parser._dom import (
    Node,
    _find_first_by_class,
    _has_class,
    _is_script,
    _iter_children,
    _tag_classes,
    _text_content,
)
from paper_parser._svg import FigureCollector
from paper_parser._text import (
    _escape_block_start,
    _escape_emphasis_chars,
    _escape_plain_asterisks,
    join_inline,
    normalize_inline_ws,
    normalize_prose,
)

# The parts of a LaTeXML note that are not its text: the mark, the "footnote:" type label, and the
# number current arXiv HTML prints inside the note, <span class="ltx_tag ltx_tag_note">1</span>.
_LTX_NOTE_META_CLASSES = frozenset({"ltx_note_mark", "ltx_note_type", "ltx_tag_note"})
# The footnote label each referenced note gets before rendering, unique in the document.
NOTE_LABEL_ATTR = "data-footnote-label"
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


class _InlineRenderer(Protocol):
    """Callback matching `_inline._render_inline` so `_footnotes` never imports `_inline`."""

    def __call__(
        self,
        node: Node,
        *,
        base_url: str | None = None,
        figure_collector: FigureCollector | None = None,
        font_spans: bool = True,
        emphasis: bool = True,
        internal_ref_ids: frozenset[str] | None = None,
    ) -> str: ...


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


def _note_parts(
    note: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    render_inline: _InlineRenderer,
    internal_ref_ids: frozenset[str] | None = None,
) -> tuple[HtmlElement | None, str]:
    """The superscript a note's text opens with, if any, and the rest of its text, on one line."""
    lead: HtmlElement | None = None
    parts: list[str] = []
    for child in _iter_children(_note_content(note)):
        if isinstance(child, HtmlElement):
            if _tag_classes(child) & _LTX_NOTE_META_CLASSES:
                continue
            if (
                lead is None
                and _is_script(child)
                and not _is_note(child)
                and not normalize_inline_ws("".join(parts))
            ):
                lead = child
                continue
            parts.append(
                render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            )
        else:
            parts.append(render_inline(child))
    return lead, normalize_prose(join_inline(parts))


def _note_text(
    note: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    render_inline: _InlineRenderer,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """The text of a note, without its mark, type label and number, on one line."""
    lead, text = _note_parts(
        note,
        base_url=base_url,
        figure_collector=figure_collector,
        render_inline=render_inline,
        internal_ref_ids=internal_ref_ids,
    )
    if lead is None:
        return text
    return (
        render_inline(
            lead,
            base_url=base_url,
            figure_collector=figure_collector,
            internal_ref_ids=internal_ref_ids,
        )
        + text
    )


def _render_note_paragraph(
    note: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    render_inline: _InlineRenderer,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """A note outside running text: its printed label, a space, then its text.

    When the text opens with a superscript, that is the label the author printed (arXiv
    2401.11627v2, #footnotex1: LaTeXML's mark is a dagger, the text opens with a superscript star).
    A label that would open a list item or heading ("*", "-", "#") is escaped.
    """
    lead, text = _note_parts(
        note,
        base_url=base_url,
        figure_collector=figure_collector,
        render_inline=render_inline,
        internal_ref_ids=internal_ref_ids,
    )
    if not text:
        return ""
    if lead is None:
        printed = _printed_label(note)
        # LaTeX unnumbered footnotes (\blfootnote / \footnotetext[0]) emit mark "0" (arXiv
        # 2106.09685v2 #footnotex1, 2308.12950v3 #footnotex2); omit that placeholder label.
        label = "" if printed == "0" else _escape_plain_asterisks(printed)
    else:
        parts = (
            render_inline(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                font_spans=False,
                emphasis=False,
                internal_ref_ids=internal_ref_ids,
            )
            for child in _iter_children(lead)
        )
        label = normalize_inline_ws(join_inline(parts))
    return _escape_block_start(" ".join(part for part in (label, text) if part))


def _is_unmarked_footnotetext(note: HtmlElement) -> bool:
    """True for a footnotetext no footnotemark took: it is printed as a paragraph of its own."""
    return _note_role(note) == "text" and NOTE_LABEL_ATTR not in note.attrib


def _render_ltx_note(
    tag: HtmlElement,
    *,
    base_url: str | None = None,
    render_inline: _InlineRenderer,
) -> str:
    """Render a note in running text as its footnote reference, `[^label]`.

    A footnotemark that marks no text keeps its printed mark as a superscript; a footnotetext no
    mark points to renders nothing here, and the enclosing block prints it after itself.
    """
    label = tag.get(NOTE_LABEL_ATTR)
    if label is not None:
        # Check whether the note has non-empty content without rasterising inline SVGs twice:
        # `_with_footnotes` renders the actual definition with `figure_collector`.
        has_text = bool(_note_text(tag, base_url=base_url, render_inline=render_inline))
        return f"[^{label}]" if has_text else ""
    if _note_role(tag) == "mark":
        printed = _printed_label(tag)
        return f"<sup>{_escape_emphasis_chars(printed)}</sup>" if printed else ""
    return ""
