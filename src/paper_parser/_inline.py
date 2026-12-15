"""Render inline content as Markdown: emphasis, code, links, math, SVG, notes and captions."""

import copy
import re
from typing import NamedTuple

from bs4 import NavigableString, PageElement, Tag

from paper_parser._dom import _tag_classes
from paper_parser._equations import render_math
from paper_parser._images import _render_image, _render_image_object
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._text import (
    LINE_BREAK,
    _escape_block_start,
    inline_code_ticks,
    normalize_inline_ws,
    normalize_lines,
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


def _is_note(node: PageElement) -> bool:
    return isinstance(node, Tag) and "ltx_note" in _tag_classes(node)


def _note_role(note: Tag) -> str:
    """`mark` for \\footnotemark, `text` for \\footnotetext, `note` for every other note."""
    classes = _tag_classes(note)
    if "ltx_role_footnotemark" in classes:
        return "mark"
    if "ltx_role_footnotetext" in classes:
        return "text"
    return "note"


def _note_content(note: Tag) -> Tag:
    return note.find(class_="ltx_note_content") or note.find(class_="ltx_note_outer") or note


def _printed_label(note: Tag) -> str:
    """The label LaTeXML prints for a note: its number tag, else its mark ("1", "†")."""
    label = note.find(class_="ltx_tag_note") or note.find(class_="ltx_note_mark")
    return normalize_inline_ws(label.get_text()) if label is not None else ""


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


def _copy_note_text(target: Tag, source: Tag) -> None:
    """Give a footnotemark the text of the note it marks."""
    content = _note_content(target)
    for child in list(content.children):
        child.extract()
    for child in _note_content(source).children:
        content.append(copy.copy(child))


def _drop_space_before(note: Tag) -> None:
    """A footnote reference follows its word directly: "dataset <note>" reads "dataset[^4]"."""
    previous = note.previous_sibling
    if type(previous) is NavigableString:
        previous.replace_with(previous.rstrip())


def _prepare_footnotes(root: Tag) -> None:
    """Pair each footnotemark with the text it marks, and label every note that is referenced.

    A footnotemark takes the text of the footnotetext with its printed label, which then renders
    nowhere else; failing that, of the footnote with that label, which it prints again (arXiv
    2308.12950v3, #footnotex1 repeats footnote 1). Each referenced note gets a footnote label,
    unique in the document, in `NOTE_LABEL_ATTR`.
    """
    notes = root.find_all(class_="ltx_note")
    texts: dict[str, list[Tag]] = {}
    footnotes: dict[str, Tag] = {}
    for note in notes:
        if _note_role(note) == "text":
            texts.setdefault(_printed_label(note), []).append(note)
        elif _note_role(note) == "note":
            footnotes.setdefault(_printed_label(note), note)
    used: set[str] = set()
    for note in notes:
        if note.decomposed or _note_role(note) == "text":
            continue
        _drop_space_before(note)
        printed = _printed_label(note)
        if _note_role(note) == "mark":
            source = texts[printed].pop(0) if texts.get(printed) else footnotes.get(printed)
            if source is None:
                continue
            _copy_note_text(note, source)
            if _note_role(source) == "text":
                source.decompose()
        note[NOTE_LABEL_ATTR] = _reference_label(printed, used)


def _note_parts(note: Tag, *, base_url: str | None) -> tuple[Tag | None, str]:
    """The superscript a note's text opens with, if any, and the rest of its text, on one line."""
    lead: Tag | None = None
    parts: list[str] = []
    for child in _note_content(note).children:
        if isinstance(child, Tag):
            if _tag_classes(child) & _LTX_NOTE_META_CLASSES:
                continue
            if lead is None and _is_script(child) and not normalize_inline_ws("".join(parts)):
                lead = child
                continue
            parts.append(_render_inline(child, base_url=base_url))
        elif isinstance(child, NavigableString):
            parts.append(str(child))
    return lead, normalize_inline_ws("".join(parts))


def _note_text(note: Tag, *, base_url: str | None = None) -> str:
    """The text of a note, without its mark, type label and number, on one line."""
    lead, text = _note_parts(note, base_url=base_url)
    if lead is None:
        return text
    return _render_script(lead, base_url=base_url, figure_collector=None) + text


def _render_note_paragraph(note: Tag, *, base_url: str | None = None) -> str:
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
            for child in lead.children
        )
        label = normalize_inline_ws("".join(parts))
    return _escape_block_start(" ".join(part for part in (label, text) if part))


def _is_unmarked_footnotetext(note: Tag) -> bool:
    """True for a footnotetext no footnotemark took: it is printed as a paragraph of its own."""
    return _note_role(note) == "text" and not note.has_attr(NOTE_LABEL_ATTR)


def _render_ltx_note(tag: Tag, *, base_url: str | None = None) -> str:
    """Render a note in running text as its footnote reference, `[^label]`.

    A footnotemark that marks no text keeps its printed mark as a superscript; a footnotetext no
    mark points to renders nothing here, and the enclosing block prints it after itself.
    """
    label = tag.get(NOTE_LABEL_ATTR)
    if isinstance(label, str):
        return f"[^{label}]" if _note_text(tag, base_url=base_url) else ""
    if _note_role(tag) == "mark":
        printed = _printed_label(tag)
        return f"<sup>{_escape_emphasis_chars(printed)}</sup>" if printed else ""
    return ""


def _render_special_inline(
    node: Tag,
    name: str,
    classes: set[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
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
        return _render_script(node, base_url=base_url, figure_collector=figure_collector)
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    if name == "br":
        return LINE_BREAK
    return None


def _is_script(node: PageElement) -> bool:
    return (
        isinstance(node, Tag)
        and (node.name or "").lower() in ("sup", "sub")
        and bool(_tag_classes(node) & _SCRIPT_CLASSES)
    )


def _escape_emphasis_chars(text: str) -> str:
    return _EMPHASIS_CHAR_RE.sub(r"\\\g<0>", text)


def _with_escaped_text(node: Tag) -> Tag:
    """A copy of node whose text outside math has `*` and `_` escaped; math keeps its LaTeX."""
    escaped = copy.copy(node)
    for text in escaped.find_all(string=True):
        if text.find_parent("math") is None:
            text.replace_with(_escape_emphasis_chars(str(text)))
    return escaped


def _render_script(
    node: Tag, *, base_url: str | None, figure_collector: FigureCollector | None
) -> str:
    """Render a superscript or subscript in text as `<sup>` / `<sub>` around its plain content.

    Emphasis inside is dropped: LaTeXML italicises symbols there ("SoA.<sup>†</sup>", arXiv
    2401.11627v2), and `*` markers next to a word do not open emphasis ("Model*(128)*"). `*` and
    `_` in its text are escaped.
    """
    name = (node.name or "").lower()
    inner = "".join(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            emphasis=False,
        )
        for child in _with_escaped_text(node).children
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
    node: Tag,
    *,
    is_typewriter: bool,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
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

    for child in node.children:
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
                )
            )
        elif isinstance(child, Tag) and _is_script(child):
            script = _render_script(child, base_url=base_url, figure_collector=figure_collector)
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


def _wrap_inline_text(name: str, inner: str, *, emphasis: bool) -> str:
    """Apply Markdown emphasis / link-text formatting to rendered children."""
    if name in ("strong", "b"):
        return _wrap_emphasis(inner, "**") if emphasis else inner
    if name in ("em", "i"):
        return _wrap_emphasis(inner, "*") if emphasis else inner
    if name == "a":
        return inner.strip()
    return inner


class _Font(NamedTuple):
    bold: bool = False
    italic: bool = False


_FONT_CLASSES = frozenset(
    {"ltx_font_bold", "ltx_font_medium", "ltx_font_italic", "ltx_font_upright"}
)


def _is_font_span(node: PageElement) -> bool:
    return (
        isinstance(node, Tag)
        and (node.name or "").lower() == "span"
        and bool(_tag_classes(node) & _FONT_CLASSES)
    )


def _font_within(classes: set[str], outer: _Font) -> _Font:
    return _Font(
        bold=("ltx_font_bold" in classes or outer.bold) and "ltx_font_medium" not in classes,
        italic=("ltx_font_italic" in classes or outer.italic) and "ltx_font_upright" not in classes,
    )


def _font_runs(
    node: Tag, font: _Font, *, base_url: str | None, figure_collector: FigureCollector | None
) -> list[tuple[str, _Font]]:
    runs: list[tuple[str, _Font]] = []
    for child in node.children:
        if isinstance(child, Tag) and _is_font_span(child):
            inner_font = _font_within(_tag_classes(child), font)
            runs.extend(
                _font_runs(child, inner_font, base_url=base_url, figure_collector=figure_collector)
            )
        else:
            # A superscript keeps no emphasis, so it sits outside the markers:
            # "**Ben Batten**<sup>∗</sup>" (arXiv 2401.11627v2, #p2.1).
            run_font = _Font() if _is_script(child) else font
            rendered = _render_inline(child, base_url=base_url, figure_collector=figure_collector)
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
    node: Tag, *, base_url: str | None, figure_collector: FigureCollector | None
) -> str:
    """Render a LaTeXML bold/italic span (\\textbf, \\textit) as Markdown emphasis.

    Spans nest, and an inner \\textmd or \\textup span switches bold or italic back off
    ("**38.3** (+5.6)", arXiv 2112.12750v1), so the markers follow each run's font.
    """
    font = _font_within(_tag_classes(node), _Font())
    merged: list[tuple[str, _Font]] = []
    for text, run_font in _font_runs(
        node, font, base_url=base_url, figure_collector=figure_collector
    ):
        if merged and merged[-1][1] == run_font:
            merged[-1] = (merged[-1][0] + text, run_font)
        else:
            merged.append((text, run_font))
    return _nest_emphasis(merged, _Font())


def _render_inline(
    node: PageElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    font_spans: bool = True,
    emphasis: bool = True,
) -> str:
    """Render node as inline Markdown; font_spans False leaves LaTeXML bold/italic/typewriter text
    plain, for headings, caption labels and references, and emphasis False also leaves `<em>` and
    `<strong>` plain."""
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""

    name = (node.name or "").lower()
    classes = _tag_classes(node)
    special = _render_special_inline(
        node, name, classes, base_url=base_url, figure_collector=figure_collector
    )
    if special is not None:
        return special
    if font_spans and _is_font_span(node):
        return _render_font_span(node, base_url=base_url, figure_collector=figure_collector)
    if _is_code_span(name, classes, font_spans=font_spans):
        return _render_code_span(
            node,
            is_typewriter=name == "span",
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
        )

    inner = "".join(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
        )
        for child in node.children
    )
    return _wrap_inline_text(name, inner, emphasis=emphasis)


def _render_caption(tag: Tag, *, base_url: str | None = None) -> str:
    tag_span = tag.find(class_=_LTX_TAG_CLASS_RE)
    if tag_span is not None:
        label = normalize_inline_ws(_render_inline(tag_span, base_url=base_url, font_spans=False))
        rest_parts = [
            _render_inline(child, base_url=base_url)
            for child in tag.children
            if child is not tag_span
        ]
        rest = normalize_lines("".join(rest_parts))
        if label:
            return f"**{label}** {rest}" if rest else f"**{label}**"

    text = normalize_lines(_render_inline(tag, base_url=base_url, font_spans=False))
    if not text:
        return ""
    match = _CAPTION_LABEL_RE.match(text)
    if match is not None:
        label = match.group("label").strip()
        sep = match.group("sep") or ":"
        rest = match.group("rest").strip()
        return f"**{label}{sep}** {rest}" if rest else f"**{label}{sep}**"
    return f"**{text}**"
