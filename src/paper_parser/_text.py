import re
from collections.abc import Iterable

_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BACKTICK_RUN_RE = re.compile(r"`+")
_WHITESPACE_RUN_RE = re.compile(r"\s+")
# Bare http(s) URL in rendered prose, protected from GFM tilde escaping ("https://host/~user").
_HTTP_URL_RE = re.compile(r"https?://[^\s<>\"'`]+", re.IGNORECASE)

# What a <br> renders to inside inline text: not whitespace, so it survives whitespace collapsing
# until the enclosing block decides what a break is there (a hard line break, a space or nothing).
LINE_BREAK = "\x0e"
# The start of a line that CommonMark would read as a new block instead of the paragraph going on
# after a hard break: a heading, bullet, block quote, code fence, rule or setext underline
# (arXiv 2308.12950v3 breaks a chat transcript into lines such as "* ‘-type f‘ tells ...").
_BLOCK_START_RE = re.compile(r"^(?:#{1,6}(?=\s|$)|[-+*](?=\s|$)|>|```|~~~|(?:[-*_=]\s*){3,}$|=+$)")
# An ordered-list marker opening a line: "1. Check the software’s task manager".
_ORDERED_START_RE = re.compile(r"^(\d{1,9})([.)])(?=\s|$)")
# Markup opening a line, which can start an HTML block: "<div", "</p>", "<!--", "<?php". The
# <sup> and <sub> the converter writes for scripts cannot interrupt a paragraph and stay HTML.
_HTML_START_RE = re.compile(r"^<(?!su[bp]>)[A-Za-z/!?]")
# The characters that open and close emphasis. Between the tags of a script nothing keeps them
# from doing so: "A<sup>*</sup> and B<sup>*</sup>" reads as emphasis from one star to the next.
_EMPHASIS_CHAR_RE = re.compile(r"[*_]")


def normalize_inline_ws(value: str) -> str:
    """Collapse all whitespace to single spaces; a line break becomes a space too."""
    return " ".join(value.replace(LINE_BREAK, " ").split())


def _escape_emphasis_chars(text: str) -> str:
    return _EMPHASIS_CHAR_RE.sub(r"\\\g<0>", text)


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
    """Escape literal `~` in prose when a paragraph holds `~~` or 2+ unescaped tildes.

    Standard GFM (`cmark-gfm`, `remark-gfm`) treats paired single `~...~` as strikethrough, which
    corrupts prose like `from ~5 to ~10 layers`. Single isolated `~` stays unescaped for low noise;
    math spans, inline code, URLs (`https://host/~user`), and link destinations are skipped.
    """
    if "~" not in text:
        return text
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
    if len(tilde_positions) < 2:
        return text
    out: list[str] = []
    last = 0
    for idx in tilde_positions:
        out.append(text[last:idx])
        out.append(r"\~")
        last = idx + 1
    out.append(text[last:])
    return "".join(out)


def normalize_markdown(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [line.rstrip() for line in text.split("\n")]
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
