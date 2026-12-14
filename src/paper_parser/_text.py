import re

_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BACKTICK_RUN_RE = re.compile(r"`+")


def normalize_inline_ws(value: str) -> str:
    return " ".join(value.split())


def normalize_markdown(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [line.rstrip() for line in text.split("\n")]
    joined = "\n".join(lines)
    return _EXCESS_BLANK_LINES_RE.sub("\n\n", joined).strip()


def dynamic_fence(code: str) -> str:
    longest = max((len(match.group(0)) for match in _BACKTICK_RUN_RE.finditer(code)), default=0)
    return "`" * max(3, longest + 1)


def inline_code_ticks(code: str) -> str:
    longest = max((len(match.group(0)) for match in _BACKTICK_RUN_RE.finditer(code)), default=0)
    return "`" * (longest + 1)
