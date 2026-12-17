import re
from collections.abc import Iterable

_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BACKTICK_RUN_RE = re.compile(r"`+")
_WHITESPACE_RUN_RE = re.compile(r"\s+")
# Bare http(s) URL in rendered prose, protected from GFM tilde escaping ("https://host/~user").
_HTTP_URL_RE = re.compile(r"https?://[^\s<>\"'`]+", re.IGNORECASE)
# A LaTeXML-split URL still inside its hostname right before a dot and space ("https://arxiv. org"
# or "https://vicuna. lmsys. org").
_BROKEN_URL_START_RE = re.compile(r"https?://([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)\.", re.IGNORECASE)
# Fast-path guard: only scan a prose line when an http(s) hostname actually ends in dot + space.
_BROKEN_URL_TRIGGER_RE = re.compile(r"https?://[^/\s]+\.[ \t]", re.IGNORECASE)
# One lowercase domain label chain after a dot-space break, plus an optional path/port/query tail.
_URL_HOST_CONT_RE = re.compile(
    r"([a-z][a-z0-9-]*(?:\.[a-z0-9-]+)*)(?:((?::\d+|/[^\s<>\"'`]*|[?#][^\s<>\"'`]*)))?"
)
# Common top-level domains accepted when closing a repaired plain-text hostname.
_KNOWN_TLDS = frozenset(
    [
        "ac",
        "ai",
        "app",
        "au",
        "be",
        "biz",
        "br",
        "ca",
        "cat",
        "cc",
        "ch",
        "cl",
        "cloud",
        "cn",
        "co",
        "code",
        "com",
        "cz",
        "data",
        "de",
        "dev",
        "dk",
        "edu",
        "ee",
        "es",
        "eu",
        "fi",
        "fm",
        "fr",
        "gg",
        "gl",
        "gov",
        "gr",
        "hk",
        "hr",
        "hu",
        "id",
        "ie",
        "il",
        "in",
        "info",
        "int",
        "io",
        "ir",
        "it",
        "jp",
        "ke",
        "kr",
        "link",
        "lt",
        "lu",
        "lv",
        "ly",
        "me",
        "mil",
        "ml",
        "mx",
        "my",
        "name",
        "net",
        "network",
        "news",
        "nl",
        "no",
        "nz",
        "online",
        "org",
        "page",
        "ph",
        "pk",
        "pl",
        "press",
        "pro",
        "pt",
        "pub",
        "research",
        "ro",
        "ru",
        "sa",
        "science",
        "se",
        "sg",
        "sh",
        "si",
        "site",
        "sk",
        "so",
        "space",
        "systems",
        "tech",
        "th",
        "to",
        "tools",
        "tr",
        "tv",
        "tw",
        "ua",
        "uk",
        "us",
        "vc",
        "vn",
        "wiki",
        "ws",
        "xyz",
        "za",
    ]
)
# Multi-part second-level domains where another 2-letter ccTLD may follow a known TLD
# (e.g. "example.co. uk", "uni.ac. uk", "site.com. cn").
_SECOND_LEVEL_CCTLDS: dict[str, frozenset[str]] = {
    "ac": frozenset({"cn", "il", "in", "jp", "kr", "nz", "uk", "za"}),
    "co": frozenset({"il", "in", "jp", "ke", "kr", "nz", "uk", "za"}),
    "com": frozenset({"au", "br", "cn", "hk", "mx", "sg", "tr", "tw"}),
    "edu": frozenset({"au", "cn", "hk", "sg", "tr", "tw"}),
    "gov": frozenset({"au", "cn", "uk"}),
    "net": frozenset({"au", "cn", "jp", "uk"}),
    "or": frozenset({"jp", "kr"}),
    "org": frozenset({"au", "cn", "uk"}),
}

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
    dropped, since a final `\\` would show as a backslash. Also repairs plain-text LaTeXML broken
    URLs and escapes GFM strikethrough tildes across the resulting paragraph.
    """
    lines = [
        _repair_broken_urls(line)
        for part in value.split(LINE_BREAK)
        if (line := normalize_inline_ws(part))
    ]
    joined = "\\\n".join(lines[:1] + [_escape_block_start(line) for line in lines[1:]])
    return _escape_gfm_tildes(joined)


def normalize_prose(value: str) -> str:
    """Collapse whitespace, repair broken plain-text URLs, and guard GFM strikethrough tildes."""
    return _escape_gfm_tildes(_repair_broken_urls(normalize_inline_ws(value)))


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


def _can_append_host_label(labels: list[str], next_label: str) -> bool:
    """True when `next_label` may legally continue `labels` across a dot-space break."""
    if len(labels) < 2:
        return True
    last = labels[-1].lower()
    if last not in _KNOWN_TLDS:
        return True
    allowed_cctlds = _SECOND_LEVEL_CCTLDS.get(last)
    return allowed_cctlds is not None and next_label in allowed_cctlds


def _try_repair_url_at(text: str, pos: int) -> tuple[str, int] | None:
    """Repair a LaTeXML dot-space hostname break starting at `pos`, or return None."""
    start_match = _BROKEN_URL_START_RE.match(text, pos)
    if start_match is None:
        return None
    cursor = start_match.end()
    end = len(text)
    if cursor >= end or text[cursor] not in (" ", "\t"):
        return None

    scheme = text[pos : start_match.start(1)]
    labels = start_match.group(1).split(".")
    committed: tuple[str, int] | None = None

    while cursor < end and text[cursor] in (" ", "\t"):
        next_pos = cursor
        while next_pos < end and text[next_pos] in (" ", "\t"):
            next_pos += 1
        cont = _URL_HOST_CONT_RE.match(text, next_pos)
        if cont is None:
            break
        new_labels = cont.group(1).split(".")
        tail = cont.group(2)
        stop = cont.end()
        if (
            tail is None
            and stop < end
            and (text[stop : stop + 3] == "://" or text[stop].isalnum() or text[stop] in "-_/")
        ):
            break
        if not _can_append_host_label(labels, new_labels[0]):
            break
        labels.extend(new_labels)
        if tail is not None:
            return f"{scheme}{'.'.join(labels)}{tail}", stop
        if labels[-1] in _KNOWN_TLDS:
            committed = (f"{scheme}{'.'.join(labels)}", stop)
        if stop < end and text[stop] == ".":
            cursor = stop + 1
            continue
        break
    return committed


def _repair_broken_urls(text: str) -> str:
    """Join LaTeXML dot-space breaks inside plain-text `http(s)://` hostnames outside code/math."""
    if _BROKEN_URL_TRIGGER_RE.search(text) is None:
        return text
    out: list[str] = []
    pos = 0
    end = len(text)
    while pos < end:
        skipped = _skip_protected_span(text, pos)
        if skipped is not None:
            out.append(text[pos:skipped])
            pos = skipped
            continue
        if text[pos] in ("h", "H") and (repaired := _try_repair_url_at(text, pos)) is not None:
            url, next_pos = repaired
            out.append(url)
            pos = next_pos
            continue
        out.append(text[pos])
        pos += 1
    return "".join(out)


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
