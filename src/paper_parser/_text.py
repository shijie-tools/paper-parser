import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BACKTICK_RUN_RE = re.compile(r"`+")
_WHITESPACE_RUN_RE = re.compile(r"\s+")
# Bare http(s) URL in rendered prose, protected from GFM tilde escaping ("https://host/~user").
_HTTP_URL_RE = re.compile(r"https?://[^\s<>\"'`]+", re.IGNORECASE)

# What a <br> renders to inside inline text: not whitespace, so it survives whitespace collapsing
# until the enclosing block decides what a break is there (a hard line break, a space or nothing).
LINE_BREAK = "\x0e"
# Internal Unicode noncharacter sentinels wrapping emitted emphasis markers (`*` / `**`) until
# `resolve_emphasis` checks CommonMark §6.2 flanking against final inline neighbours.
EMPH_OPEN = "\ufdd0"
EMPH_CLOSE = "\ufdd1"
# Internal noncharacter sentinel marking intentional `~~` strikethrough delimiters (`ltx_ulem_sout`)
# so `_escape_gfm_tildes` escapes literal `~` in the same prose unit without escaping `~~`.
STRIKE_DELIM = "\ufdd2"
# Internal noncharacter sentinels wrapping semantic highlight spans (`<mark>...</mark>`) with a
# canonical color key so adjacent same-color spans merge across whitespace.
MARK_OPEN = "\ufdd3"
MARK_CLOSE = "\ufdd4"
# Internal noncharacter sentinels wrapping underline spans (`<u>...</u>`) so adjacent identical
# underline runs collapse without touching literal `<u>` inside inline code or math.
UNDERLINE_OPEN = "\ufdd5"
UNDERLINE_CLOSE = "\ufdd6"
_ADJACENT_UNDERLINE = f"{UNDERLINE_CLOSE}{UNDERLINE_OPEN}"
_ADJACENT_STRIKE = f"{STRIKE_DELIM}{STRIKE_DELIM}"
_ADJACENT_SAME_MARK_RE = re.compile(
    rf"{MARK_CLOSE}([^{MARK_OPEN}{MARK_CLOSE}]+){MARK_CLOSE}([ \t\n\r\f]*){MARK_OPEN}\1{MARK_OPEN}"
)
_MARK_OPEN_RE = re.compile(rf"{MARK_OPEN}[^{MARK_OPEN}{MARK_CLOSE}]+{MARK_OPEN}")
_MARK_CLOSE_RE = re.compile(rf"{MARK_CLOSE}[^{MARK_OPEN}{MARK_CLOSE}]+{MARK_CLOSE}")
_ASCII_PUNCT = frozenset(r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~""")
_EMPH_MARKERS = frozenset({"*", "**"})
_EMPHASIS_RUN_MARKERS = ("***", "**", "*")
# The start of a line that CommonMark would read as a new block instead of the paragraph going on
# after a hard break: a heading, bullet, block quote, code fence, rule or setext underline
# (arXiv 2308.12950v3 breaks a chat transcript into lines such as "* ‘-type f‘ tells ...").
_BLOCK_START_RE = re.compile(r"^(?:#{1,6}(?=\s|$)|[-+*](?=\s|$)|>|```|~~~|(?:[-*_=]\s*){3,}$|=+$)")
# An ordered-list marker opening a line: "1. Check the software’s task manager".
_ORDERED_START_RE = re.compile(r"^(\d{1,9})([.)])(?=\s|$)")
# Markup opening a line, which can start an HTML block: "<div", "</p>", "<!--", "<?php". The
# <sup>, <sub>, <u> and <mark> tags the converter emits are inline and stay HTML.
_HTML_START_RE = re.compile(r"^<(?!su[bp]>|u>|mark>)[A-Za-z/!?]")
# Inline HTML tags emitted by the converter; treated as atomic spans during flanking repair.
_INLINE_HTML_TAGS = ("sup", "sub", "u", "mark")
# Inline HTML wrappers whose adjacent identical spans merge when joining table header/decimal parts.
_MERGE_INLINE_TAGS = (("<u>", "</u>"), ("<mark>", "</mark>"))
# Characters that can break CommonMark emphasis or code spans inside `*...*` / `**...**` and
# `<sup>`/`<sub>` scripts: `\`, `*`, `` ` ``, and any `_` not strictly between two word characters
# (arXiv 2312.01597v4 #S4.T1: `<span class="ltx_font_bold">*</span>` -> `**\***`).
_EMPHASIS_CHAR_RE = re.compile(r"[\\*`]|(?<![^\W_])_|_(?![^\W_])")
# Literal `*` (with any immediately preceding backslashes) in plain HTML text outside code, math,
# and URLs (arXiv 2303.06662v2 #S4.T2: `27.49**` -> `27.49\*\*`, `**27.53****` -> `**27.53**\*\*`).
_PLAIN_STAR_RE = re.compile(r"(\\*)\*")


def _is_cmark_punct(ch: str) -> bool:
    """CommonMark 0.31.2 §2.1 Unicode punctuation character (ASCII punct or category P*/S*)."""
    if not ch:
        return False
    return (
        ch in _ASCII_PUNCT or ch == STRIKE_DELIM or unicodedata.category(ch).startswith(("P", "S"))
    )


def _is_cmark_ws(ch: str) -> bool:
    """CommonMark §2.1 Unicode whitespace (or line boundary / internal line break)."""
    if not ch:
        return True
    return ch in (" ", "\t", "\n", "\r", "\f", LINE_BREAK) or unicodedata.category(ch) == "Zs"


def _is_cmark_word(ch: str) -> bool:
    return bool(ch) and not _is_cmark_ws(ch) and not _is_cmark_punct(ch)


@dataclass(slots=True)
class _EmphSpan:
    marker: str
    children: list["str | _EmphSpan"]


def _parse_emphasis_tokens(text: str) -> list[str | _EmphSpan]:
    """Parse sentinel-delimited emphasis markers into a nested tree; unmatched markers stay raw."""
    stack: list[_EmphSpan] = [_EmphSpan("", [])]
    pos = 0
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == EMPH_OPEN:
            close = text.find(EMPH_OPEN, pos + 1)
            if close > pos + 1 and (marker := text[pos + 1 : close]) in _EMPH_MARKERS:
                span = _EmphSpan(marker, [])
                stack[-1].children.append(span)
                stack.append(span)
                pos = close + 1
                continue
        elif ch == EMPH_CLOSE:
            close = text.find(EMPH_CLOSE, pos + 1)
            if close > pos + 1 and (marker := text[pos + 1 : close]) in _EMPH_MARKERS:
                if len(stack) > 1 and stack[-1].marker == marker:
                    stack.pop()
                else:
                    stack[-1].children.append(marker)
                pos = close + 1
                continue
        next_open = text.find(EMPH_OPEN, pos + 1)
        next_close = text.find(EMPH_CLOSE, pos + 1)
        stop = min((i for i in (next_open, next_close) if i >= 0), default=end)
        stack[-1].children.append(text[pos:stop])
        pos = stop
    # Unclosed spans (e.g. split by display math) fall back to their literal opening marker.
    while len(stack) > 1:
        unclosed = stack.pop()
        parent = stack[-1].children
        parent.pop()
        parent.append(unclosed.marker)
        parent.extend(unclosed.children)
    return stack[0].children


def _first_visible_char(nodes: list[str | _EmphSpan]) -> str:
    for item in nodes:
        if isinstance(item, str):
            if item:
                return item[0]
        elif ch := _first_visible_char(item.children):
            return ch
    return ""


def _last_visible_char(nodes: list[str | _EmphSpan]) -> str:
    for item in reversed(nodes):
        if isinstance(item, str):
            if item:
                return item[-1]
        elif ch := _last_visible_char(item.children):
            return ch
    return ""


def _find_markdown_link_end(text: str, start: int) -> int:
    """Index right after a `[label](dest)` Markdown link starting at `start`, or -1."""
    pos = start + 1
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch in ("`", "$"):
            skipped = _skip_protected_span(text, pos)
            if skipped is not None:
                pos = skipped
                continue
        if ch == "[":
            return -1
        if ch == "]":
            if pos + 1 < end and text[pos + 1] == "(":
                dest_end = _skip_link_destination(text, pos + 1)
                if dest_end > pos + 2 and text[dest_end - 1] == ")":
                    return dest_end
            return -1
        pos += 1
    return -1


def _find_markdown_link_start(text: str) -> int:
    """Start index of a `[label](dest)` Markdown link ending at `len(text)`, or -1."""
    pos = len(text) - 2
    depth = 1
    while pos >= 0:
        ch = text[pos]
        if ch.isspace():
            return -1
        if ch == ")" and not is_escaped(text, pos):
            depth += 1
        elif ch == "(" and not is_escaped(text, pos):
            depth -= 1
            if depth == 0:
                break
        pos -= 1
    if depth != 0 or pos < 2 or text[pos - 1] != "]" or is_escaped(text, pos - 1):
        return -1
    cand = text.rfind("[", 0, pos - 1)
    while cand >= 0:
        if not is_escaped(text, cand) and _find_markdown_link_end(text, cand) == len(text):
            return cand
        cand = text.rfind("[", 0, cand)
    return -1


def _peel_leading_unit(text: str) -> tuple[str, str]:
    """Peel one leading punctuation char or atomic inline span (`\\X`, `$...$`, code, tag, note)."""
    if text[0] == "\\" and len(text) >= 2:
        return text[:2], text[2:]
    if text[0] == "$":
        close = _find_closing_dollar(text, 1)
        if close > 0:
            return text[:close], text[close:]
    if text[0] == "`":
        run_end = len(text) - len(text.lstrip("`"))
        close = _find_closing_backticks(text, run_end, run_end)
        if close > 0:
            return text[:close], text[close:]
    for tag in _INLINE_HTML_TAGS:
        open_tag, close_tag = f"<{tag}>", f"</{tag}>"
        if text.startswith(open_tag) and (idx := text.find(close_tag, len(open_tag))) >= 0:
            stop = idx + len(close_tag)
            return text[:stop], text[stop:]
    if text.startswith("[^") and (idx := text.find("]", 2)) >= 0:
        return text[: idx + 1], text[idx + 1 :]
    if text[0] == "[" and (stop := _find_markdown_link_end(text, 0)) > 0:
        return text[:stop], text[stop:]
    if text[0] == STRIKE_DELIM and (idx := text.find(STRIKE_DELIM, 1)) >= 0:
        return text[: idx + 1], text[idx + 1 :]
    return text[0], text[1:]


def _peel_trailing_unit(text: str) -> tuple[str, str]:
    """Peel one trailing punctuation char or atomic inline span (`\\X`, math, code, tag, note)."""
    if len(text) >= 2 and is_escaped(text, len(text) - 1):
        return text[:-2], text[-2:]
    if text[-1] == "$":
        pos = len(text) - 2
        while pos >= 0:
            if text[pos] == "$" and not is_escaped(text, pos):
                return text[:pos], text[pos:]
            pos -= 1
    if text[-1] == "`":
        fence_len = len(text) - len(text.rstrip("`"))
        idx = text.rfind("`" * fence_len, 0, len(text) - fence_len)
        if idx >= 0:
            return text[:idx], text[idx:]
    for tag in _INLINE_HTML_TAGS:
        open_tag, close_tag = f"<{tag}>", f"</{tag}>"
        if (
            text.endswith(close_tag)
            and (idx := text.rfind(open_tag, 0, len(text) - len(close_tag))) >= 0
        ):
            return text[:idx], text[idx:]
    if (
        text.endswith("]")
        and (idx := text.rfind("[^", 0, len(text) - 1)) >= 0
        and "]" not in text[idx + 2 : -1]
    ):
        return text[:idx], text[idx:]
    if text[-1] == ")" and (idx := _find_markdown_link_start(text)) >= 0:
        return text[:idx], text[idx:]
    if text[-1] == STRIKE_DELIM and (idx := text.rfind(STRIKE_DELIM, 0, len(text) - 1)) >= 0:
        return text[:idx], text[idx:]
    return text[:-1], text[-1]


def _peel_edge_ws(nodes: list[str | _EmphSpan], *, right: bool) -> str:
    """Strip leading (`right=False`) or trailing (`right=True`) whitespace out of `nodes`."""
    peeled: list[str] = []
    while nodes:
        edge = nodes[-1] if right else nodes[0]
        if isinstance(edge, str):
            if right:
                cut = len(edge)
                while cut > 0 and _is_cmark_ws(edge[cut - 1]):
                    cut -= 1
                if cut == len(edge):
                    break
                peeled.append(edge[cut:])
                if cut == 0:
                    nodes.pop()
                else:
                    nodes[-1] = edge[:cut]
                    break
            else:
                cut = 0
                while cut < len(edge) and _is_cmark_ws(edge[cut]):
                    cut += 1
                if cut == 0:
                    break
                peeled.append(edge[:cut])
                if cut == len(edge):
                    nodes.pop(0)
                else:
                    nodes[0] = edge[cut:]
                    break
        else:
            sub = _peel_edge_ws(edge.children, right=right)
            if sub:
                peeled.append(sub)
            if not edge.children:
                nodes.pop() if right else nodes.pop(0)
            else:
                break
    return "".join(reversed(peeled) if right else peeled)


def _peel_edge_punct(nodes: list[str | _EmphSpan], *, right: bool) -> str:
    """Peel one leading or trailing punctuation unit from `nodes`, descending into edge spans."""
    while nodes:
        edge = nodes[-1] if right else nodes[0]
        if isinstance(edge, str):
            if not edge:
                nodes.pop() if right else nodes.pop(0)
                continue
            if right:
                rest, unit = _peel_trailing_unit(edge)
                if rest:
                    nodes[-1] = rest
                else:
                    nodes.pop()
            else:
                unit, rest = _peel_leading_unit(edge)
                if rest:
                    nodes[0] = rest
                else:
                    nodes.pop(0)
            return unit
        unit = _peel_edge_punct(edge.children, right=right)
        if not edge.children:
            nodes.pop() if right else nodes.pop(0)
        if unit:
            return unit
    return ""


def _fix_emphasis_nodes(
    nodes: list[str | _EmphSpan], outer_before: str, outer_after: str
) -> list[str | _EmphSpan]:
    """Move non-flanking edge punctuation and newly exposed edge spaces outside emphasis spans."""
    out: list[str | _EmphSpan] = []
    for idx, item in enumerate(nodes):
        if isinstance(item, str):
            out.append(item)
            continue
        before = _last_visible_char(out) or outer_before
        after = _first_visible_char(nodes[idx + 1 :]) or outer_after
        lead_parts: list[str] = []
        trail_parts: list[str] = []

        if ws := _peel_edge_ws(item.children, right=False):
            lead_parts.append(ws)
            before = ws[-1]
        if ws := _peel_edge_ws(item.children, right=True):
            trail_parts.insert(0, ws)
            after = ws[0]

        first_in = _first_visible_char(item.children)
        if first_in and _is_cmark_word(before) and _is_cmark_punct(first_in):
            if unit := _peel_edge_punct(item.children, right=False):
                lead_parts.append(unit)
                before = unit[-1]
            if ws := _peel_edge_ws(item.children, right=False):
                lead_parts.append(ws)
                before = ws[-1]

        last_in = _last_visible_char(item.children)
        if last_in and _is_cmark_punct(last_in) and _is_cmark_word(after):
            if unit := _peel_edge_punct(item.children, right=True):
                trail_parts.insert(0, unit)
                after = unit[0]
            if ws := _peel_edge_ws(item.children, right=True):
                trail_parts.insert(0, ws)
                after = ws[0]

        if lead_parts:
            out.append("".join(lead_parts))
        if item.children:
            item.children = _fix_emphasis_nodes(item.children, before, after)
            if item.children:
                out.append(item)
        if trail_parts:
            out.append("".join(trail_parts))
    return out


def _emit_emphasis_nodes(nodes: list[str | _EmphSpan]) -> str:
    out: list[str] = []
    for item in nodes:
        if isinstance(item, str):
            out.append(item)
        elif inner := _emit_emphasis_nodes(item.children):
            out.append(f"{item.marker}{inner}{item.marker}")
    return "".join(out)


def _collapse_adjacent_decorations(value: str) -> str:
    """Collapse back-to-back identical highlight, underline, and strikethrough sentinels."""
    if MARK_CLOSE in value and MARK_OPEN in value:
        value = _ADJACENT_SAME_MARK_RE.sub(r"\2", value)
    if _ADJACENT_UNDERLINE in value:
        value = value.replace(_ADJACENT_UNDERLINE, "")
    if _ADJACENT_STRIKE in value:
        value = value.replace(_ADJACENT_STRIKE, "")
    return value


def _materialize_decorations(value: str) -> str:
    """Collapse adjacent decoration sentinels and emit `<mark>` / `<u>` tags."""
    value = _collapse_adjacent_decorations(value)
    if MARK_OPEN in value or MARK_CLOSE in value:
        value = _MARK_CLOSE_RE.sub("</mark>", _MARK_OPEN_RE.sub("<mark>", value))
    if UNDERLINE_OPEN in value or UNDERLINE_CLOSE in value:
        value = value.replace(UNDERLINE_OPEN, "<u>").replace(UNDERLINE_CLOSE, "</u>")
    return value


def _flatten_emphasis_runs(
    nodes: list[str | _EmphSpan],
    bold: bool,
    italic: bool,
    out: list[tuple[str, bool, bool]],
) -> None:
    """Flatten `_EmphSpan` trees into merged `(text, bold, italic)` runs.

    Adjacent emphasis spans with identical or overlapping bold/italic flags (e.g.
    `<span class="ltx_markedasmath ltx_font_bold">+6.0</span><span class="ltx_font_bold">AP</span>`
    in arXiv 2203.03605v4 #abstract1.1 and #S4.T3) coalesce into one run instead of emitting
    invalid CommonMark back-to-back delimiters (`**+6.0****AP**`).
    """
    for item in nodes:
        if isinstance(item, str):
            if not item:
                continue
            if out and out[-1][1] == bold and out[-1][2] == italic:
                out[-1] = (join_inline((out[-1][0], item)), bold, italic)
            else:
                out.append((item, bold, italic))
        else:
            _flatten_emphasis_runs(
                item.children,
                bold or item.marker == "**",
                italic or item.marker == "*",
                out,
            )


def _emphasis_run_stretch(runs: list[tuple[str, bool, bool]], start: int, *, bold: bool) -> int:
    end = start
    while end < len(runs) and (runs[end][1] if bold else runs[end][2]):
        end += 1
    return end


def _rebuild_emphasis_nodes(
    runs: list[tuple[str, bool, bool]], outer_bold: bool, outer_italic: bool
) -> list[str | _EmphSpan]:
    """Rebuild `_EmphSpan` trees from merged runs and materialize leaf decoration sentinels."""
    out: list[str | _EmphSpan] = []
    idx = 0
    while idx < len(runs):
        text, is_bold, is_italic = runs[idx]
        new_bold = is_bold and not outer_bold
        new_italic = is_italic and not outer_italic
        if not (new_bold or new_italic):
            out.append(_materialize_decorations(text))
            idx += 1
            continue
        bold_end = _emphasis_run_stretch(runs, idx, bold=True) if new_bold else idx
        italic_end = _emphasis_run_stretch(runs, idx, bold=False) if new_italic else idx
        if italic_end >= bold_end:
            children = _rebuild_emphasis_nodes(runs[idx:italic_end], outer_bold, True)
            out.append(_EmphSpan("*", children))
            idx = italic_end
        else:
            children = _rebuild_emphasis_nodes(runs[idx:bold_end], True, outer_italic)
            out.append(_EmphSpan("**", children))
            idx = bold_end
    return out


def _has_inline_sentinels(value: str) -> bool:
    return (
        EMPH_OPEN in value
        or EMPH_CLOSE in value
        or MARK_OPEN in value
        or MARK_CLOSE in value
        or UNDERLINE_OPEN in value
        or UNDERLINE_CLOSE in value
        or STRIKE_DELIM in value
    )


def resolve_emphasis(value: str) -> str:
    """Resolve inline formatting sentinels, coalescing adjacent runs and fixing §6.2 flanking."""
    if not _has_inline_sentinels(value):
        return value
    value = _collapse_adjacent_decorations(value)
    if EMPH_OPEN not in value and EMPH_CLOSE not in value:
        return _materialize_decorations(value)
    runs: list[tuple[str, bool, bool]] = []
    _flatten_emphasis_runs(_parse_emphasis_tokens(value), False, False, runs)
    nodes = _rebuild_emphasis_nodes(runs, False, False)
    return _emit_emphasis_nodes(_fix_emphasis_nodes(nodes, "", ""))


def normalize_inline_ws(value: str) -> str:
    """Collapse all whitespace to single spaces; a line break becomes a space too."""
    if LINE_BREAK in value:
        value = value.replace(LINE_BREAK, " ")
    if _has_inline_sentinels(value):
        value = resolve_emphasis(value)
    return " ".join(value.split())


def _escape_emphasis_chars(text: str) -> str:
    return _EMPHASIS_CHAR_RE.sub(r"\\\g<0>", text)


def _escape_stars_chunk(chunk: str) -> str:
    if "*" not in chunk:
        return chunk
    if "\\" not in chunk:
        return chunk.replace("*", r"\*")
    return _PLAIN_STAR_RE.sub(lambda m: m.group(1) * 2 + r"\*", chunk)


def _escape_plain_asterisks(text: str) -> str:
    """Escape literal `*` in plain HTML text while preserving `http(s)://` URLs."""
    if "*" not in text:
        return text
    if "://" not in text:
        return _escape_stars_chunk(text)
    out: list[str] = []
    last = 0
    for match in _HTTP_URL_RE.finditer(text):
        out.append(_escape_stars_chunk(text[last : match.start()]))
        out.append(match.group(0))
        last = match.end()
    out.append(_escape_stars_chunk(text[last:]))
    return "".join(out)


def _escape_link_label(text: str) -> str:
    """Escape unescaped `[` / `]` (and trailing `\\`) outside code and math in a link label."""
    if "[" not in text and "]" not in text and not text.endswith("\\"):
        return text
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
                out.append(r"\\")
                pos += 1
            continue
        if ch in ("`", "$"):
            skipped = _skip_protected_span(text, pos)
            if skipped is not None:
                out.append(text[pos:skipped])
                pos = skipped
                continue
        if ch in ("[", "]"):
            out.append(f"\\{ch}")
            pos += 1
            continue
        out.append(ch)
        pos += 1
    return "".join(out)


def _escape_block_start(line: str) -> str:
    ordered = _ORDERED_START_RE.match(line)
    if ordered is not None:
        return f"{ordered.group(1)}\\{ordered.group(2)}{line[ordered.end() :]}"
    block_start = _BLOCK_START_RE.match(line) or _HTML_START_RE.match(line)
    return f"\\{line}" if block_start else line


def normalize_lines(value: str) -> str:
    """Collapse whitespace like `normalize_inline_ws`, keeping line breaks as hard line breaks.

    Each break ends its line with `\\`. Breaks in a row count as one, and breaks at either end are
    dropped, since a final `\\` would show as a backslash. Also escapes GFM strikethrough tildes
    across the resulting paragraph.
    """
    if LINE_BREAK not in value:
        return normalize_prose(value)
    if _has_inline_sentinels(value):
        value = resolve_emphasis(value)
    lines = [line for part in value.split(LINE_BREAK) if (line := normalize_inline_ws(part))]
    joined = "\\\n".join(lines[:1] + [_escape_block_start(line) for line in lines[1:]])
    return _escape_gfm_tildes(joined)


def normalize_prose(value: str) -> str:
    """Collapse whitespace and guard GFM strikethrough tildes."""
    return _escape_gfm_tildes(normalize_inline_ws(value))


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


def _find_closing_double_dollar(text: str, start: int) -> int:
    """Index right after the closing unescaped `$$` of a display math span, or -1."""
    pos = start
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "$" and pos + 1 < end and text[pos + 1] == "$":
            return pos + 2
        pos += 1
    return -1


def _skip_link_destination(text: str, start: int) -> int:
    """Skip a Markdown `](url)` destination starting at `start` (pointing at `(`)."""
    pos = start + 1
    end = len(text)
    depth = 1
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return pos + 1
        elif ch.isspace():
            return start + 1
        pos += 1
    return start + 1


def _skip_protected_span(text: str, pos: int) -> int | None:
    """Return the index after an escaped pair, code span, math span, or link destination."""
    end = len(text)
    ch = text[pos]
    if ch == "\\":
        return min(pos + 2, end)
    if ch == "`":
        run_end = pos
        while run_end < end and text[run_end] == "`":
            run_end += 1
        close = _find_closing_backticks(text, run_end, run_end - pos)
        return close if close > 0 else run_end
    if ch == "$":
        close = _find_closing_dollar(text, pos + 1)
        return close if close > 0 else pos + 1
    if ch == "]" and pos + 1 < end and text[pos + 1] == "(":
        return _skip_link_destination(text, pos + 1)
    return None


def _escape_gfm_tildes(text: str) -> str:
    """Escape literal `~` in prose when a paragraph holds `~~`, strikethrough, or 2+ literal `~`.

    Standard GFM (`cmark-gfm`, `remark-gfm`) treats paired single `~...~` as strikethrough, which
    corrupts prose like `from ~5 to ~10 layers`. Single isolated `~` stays unescaped for low noise;
    when an intentional `ltx_ulem_sout` strikethrough (`STRIKE_DELIM`) is present, any literal `~`
    is escaped before unwrapping `STRIKE_DELIM` to `~~`. Math spans, inline code, URLs
    (`https://host/~user`), and link destinations are skipped.
    """
    has_strike = STRIKE_DELIM in text
    if "~" not in text:
        return text.replace(STRIKE_DELIM, "~~") if has_strike else text
    tilde_positions: list[int] = []
    pos = 0
    end = len(text)
    while pos < end:
        skipped = _skip_protected_span(text, pos)
        if skipped is not None:
            pos = skipped
            continue
        if text[pos] in ("h", "H") and (url_match := _HTTP_URL_RE.match(text, pos)) is not None:
            pos = url_match.end()
            continue
        if text[pos] == "~":
            tilde_positions.append(pos)
        pos += 1
    if not tilde_positions or (len(tilde_positions) < 2 and not has_strike):
        return text.replace(STRIKE_DELIM, "~~") if has_strike else text
    out: list[str] = []
    last = 0
    for idx in tilde_positions:
        out.append(text[last:idx])
        out.append(r"\~")
        last = idx + 1
    out.append(text[last:])
    escaped = "".join(out)
    return escaped.replace(STRIKE_DELIM, "~~") if has_strike else escaped


def normalize_markdown(value: str) -> str:
    if "\r" in value:
        value = value.replace("\r\n", "\n").replace("\r", "\n")
    if "\x00" in value:
        value = value.replace("\x00", "")
    if (
        MARK_OPEN in value
        or MARK_CLOSE in value
        or UNDERLINE_OPEN in value
        or UNDERLINE_CLOSE in value
        or STRIKE_DELIM in value
    ):
        value = _materialize_decorations(value)
        if STRIKE_DELIM in value:
            value = value.replace(STRIKE_DELIM, "~~")
    if "\n" not in value:
        return value.strip()
    lines = [line.rstrip() for line in value.split("\n")]
    joined = "\n".join(lines)
    return _EXCESS_BLANK_LINES_RE.sub("\n\n", joined).strip()


def _longest_backtick_run(code: str) -> int:
    return max((len(match.group(0)) for match in _BACKTICK_RUN_RE.finditer(code)), default=0)


def dynamic_fence(code: str) -> str:
    return "`" * max(3, _longest_backtick_run(code) + 1)


def inline_code_ticks(code: str) -> str:
    return "`" * (_longest_backtick_run(code) + 1)


def is_escaped(text: str, idx: int) -> bool:
    """True when `text[idx]` is preceded by an odd number of backslashes."""
    backslashes = 0
    pos = idx - 1
    while pos >= 0 and text[pos] == "\\":
        backslashes += 1
        pos -= 1
    return (backslashes % 2) == 1


def _has_emphasis_run(text: str, length: int, *, opening: bool) -> bool:
    """True when `text` has an unescaped run of `length` `*` acting as an opener or closer."""
    idx = 0
    end = len(text)
    while idx < end:
        if text[idx] != "*" or is_escaped(text, idx):
            idx += 1
            continue
        run_end = idx + 1
        while run_end < end and text[run_end] == "*":
            run_end += 1
        if run_end - idx == length:
            if opening and run_end < end and not text[run_end].isspace():
                return True
            if not opening and idx > 0 and not text[idx - 1].isspace():
                return True
        idx = run_end
    return False


def _ends_with_emphasis(text: str, marker: str) -> bool:
    length = len(marker)
    if not text.endswith(marker) or is_escaped(text, len(text) - length):
        return False
    if text.endswith(marker + "*") and not is_escaped(text, len(text) - length - 1):
        return False
    body = text[:-length]
    return bool(body) and not body[-1].isspace() and _has_emphasis_run(body, length, opening=True)


def _starts_with_emphasis(text: str, marker: str) -> bool:
    length = len(marker)
    if not text.startswith(marker) or text.startswith(marker + "*"):
        return False
    body = text[length:]
    return bool(body) and not body[0].isspace() and _has_emphasis_run(body, length, opening=False)


def strip_edge_emphasis(text: str, *, end: bool) -> str:
    """Remove a single valid emphasis marker at the end (`end=True`) or start (`end=False`)."""
    for marker in _EMPHASIS_RUN_MARKERS:
        if end and _ends_with_emphasis(text, marker):
            return text[: -len(marker)]
        if not end and _starts_with_emphasis(text, marker):
            return text[len(marker) :]
    return text


def join_emphasis_parts(left: str, right: str, sep: str = "") -> str:
    """Join adjacent inline fragments, merging matching HTML tags and `*`/`**`/`***` spans."""
    for open_tag, close_tag in _MERGE_INLINE_TAGS:
        if (
            left.endswith(close_tag)
            and open_tag in left[: -len(close_tag)]
            and right.startswith(open_tag)
            and close_tag in right[len(open_tag) :]
        ):
            left = left[: -len(close_tag)]
            right = right[len(open_tag) :]
    for marker in _EMPHASIS_RUN_MARKERS:
        if _ends_with_emphasis(left, marker) and _starts_with_emphasis(right, marker):
            return left[: -len(marker)] + sep + right[len(marker) :]
    return f"{left}{sep}{right}"


def join_inline(parts: Iterable[str]) -> str:
    """Join rendered inline fragments, inserting a space where two `$` delimiters would touch.

    LaTeXML emits adjacent inline `<math>` elements with no text between them (e.g.
    `<math>\\delta_{1}</math><math>\\uparrow</math>` in arXiv 2608.02792 #as1_S3.T10); joining
    them directly produces `$$` in the middle, which Markdown math parsers read as a display-math
    delimiter.
    """
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if (
            out
            and part[0] == "$"
            and out[-1][-1] == "$"
            and not is_escaped(out[-1], len(out[-1]) - 1)
        ):
            out.append(" ")
        out.append(part)
    return "".join(out)
