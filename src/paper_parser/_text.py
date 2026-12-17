import re
from collections.abc import Iterable

_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BACKTICK_RUN_RE = re.compile(r"`+")
_WHITESPACE_RUN_RE = re.compile(r"\s+")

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
    dropped, since a final `\\` would show as a backslash.
    """
    lines = [line for part in value.split(LINE_BREAK) if (line := normalize_inline_ws(part))]
    return "\\\n".join(lines[:1] + [_escape_block_start(line) for line in lines[1:]])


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


def _ends_with_unescaped_dollar(text: str) -> bool:
    if not text.endswith("$"):
        return False
    backslashes = 0
    pos = len(text) - 2
    while pos >= 0 and text[pos] == "\\":
        backslashes += 1
        pos -= 1
    return (backslashes % 2) == 0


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
        if out and part.startswith("$") and _ends_with_unescaped_dollar(out[-1]):
            out.append(" ")
        out.append(part)
    return "".join(out)
