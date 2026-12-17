"""Render listings and algorithms as fenced code blocks."""

import base64
import logging
import re

from lxml.html import HtmlElement

from paper_parser._dom import (
    Node,
    _find_all_by_class,
    _find_first_by_class,
    _find_first_tag,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
    _text_content,
)
from paper_parser._equations import extract_math_latex, strip_leading_displaystyle
from paper_parser._inline import _render_caption
from paper_parser._text import _WHITESPACE_RUN_RE, dynamic_fence, normalize_inline_ws

logger = logging.getLogger(__name__)

_PYTHON_CODE_RE = re.compile(r"(?m)^\s*(?:def |class |import |from \S+ import |@)")
_CPP_CODE_RE = re.compile(r"(?m)^\s*#include\b")
# Pseudo-code lines, after the line number an algorithm line may start with: "1: Input: ...".
_ALGO_CODE_RE = re.compile(
    r"(?im)^\s*(?:\d+:\s*)?"
    r"(?:input:|output:|require:|ensure:|algorithm\b|for .+ do\b|while .+ do\b)"
)
_DATA_BASE64_RE = re.compile(r"^data:[^,]*;base64,(.+)$", re.IGNORECASE | re.DOTALL)
# The listings language LaTeXML names in a class, in the author's spelling: "ltx_lst_language_bash",
# "ltx_lst_language_Python" (matched against the lowercased class list).
_LST_LANGUAGE_CLASS_RE = re.compile(r"(?:^|\s)ltx_lst_language_([\w+#.-]+)(?=\s|$)")
# A run of two or more em spaces between the words of a line, as LaTeX quad spacing leaves it.
_MIDLINE_EM_SPACES_RE = re.compile(r"(?<=\S)(?:\s*[\u2001\u2003]){2,}\s*(?=\S)")
# An algorithm line opens with one em space per nesting level, then an en space, sometimes followed
# by a hair or six-per-em space: "\u2003\u2003\u2002" is two levels deep (arXiv 2401.11627v2,
# #alg1.l9; 2205.07459v1, #alg3).
_NESTING_SPACE = "\u2003"
_INDENT_PER_LEVEL = "  "


def _has_disallowed_control_chars(value: str) -> bool:
    return any((ord(ch) < 32 and ch not in ("\t", "\r", "\n")) or ord(ch) == 127 for ch in value)


def _decode_listing_data(tag: HtmlElement) -> str | None:
    data_elem = _find_first_by_class(tag, "ltx_listing_data")
    if data_elem is None:
        return None

    # LaTeXML puts the source on a download link inside the data element (arXiv 2308.12950v3):
    # <div class="ltx_listing_data"><a download="" href="data:text/plain;base64,…">⬇</a></div>.
    link: HtmlElement | None = (
        data_elem
        if "href" in data_elem.attrib
        else next(
            (el for el in data_elem.iter("a") if el is not data_elem and "href" in el.attrib),
            None,
        )
    )
    candidates: list[str] = []
    href = link.get("href") if link is not None else None
    if href and href.strip():
        match = _DATA_BASE64_RE.match(href.strip())
        if match is not None:
            candidates.append(match.group(1))
    data_content = data_elem.get("data-content")
    if data_content and data_content.strip():
        candidates.append(data_content.strip())
    if _tag_name(data_elem) != "a":
        raw_text = _text_content(data_elem, sep="", strip=True)
        if raw_text:
            candidates.append(raw_text)

    for candidate in candidates:
        cleaned = _WHITESPACE_RUN_RE.sub("", candidate)
        if not cleaned:
            continue
        try:
            decoded = base64.b64decode(cleaned, validate=True).decode("utf-8", errors="strict")
        except Exception:  # noqa: BLE001  # a candidate that fails to decode is just skipped
            logger.debug("Skipping non-base64 or non-UTF-8 code candidate")
            continue
        if decoded.strip() and not _has_disallowed_control_chars(decoded):
            return decoded.rstrip("\n")
    return None


def _detect_code_language(
    tag: HtmlElement, code: str, *, is_algorithm: bool, allow_algorithm_heuristic: bool
) -> str:
    classes = " ".join(sorted(_tag_classes(tag))).lower()
    if "python" in classes:
        return "python"
    if "c++" in classes or "cpp" in classes or "cxx" in classes:
        return "cpp"
    if is_algorithm:
        return "algorithm"
    language = _LST_LANGUAGE_CLASS_RE.search(classes)
    if language is not None:
        return language.group(1)

    if _PYTHON_CODE_RE.search(code) or "self." in code:
        return "python"
    if _CPP_CODE_RE.search(code) or "std::" in code or "template<" in code:
        return "cpp"
    if allow_algorithm_heuristic and _ALGO_CODE_RE.search(code):
        return "algorithm"
    return ""


def _collect_line_text(
    node: Node,
    out: list[str],
    *,
    strip_displaystyle: bool,
    skip_node: HtmlElement | None = None,
) -> None:
    if isinstance(node, str):
        out.append(node)
        return
    if node is skip_node:
        return
    if _tag_name(node) == "math":
        latex = extract_math_latex(node)
        if strip_displaystyle:
            latex = strip_leading_displaystyle(latex)
        if latex:
            out.append(f"${latex}$")
        return
    for child in _iter_children(node):
        _collect_line_text(child, out, strip_displaystyle=strip_displaystyle, skip_node=skip_node)


def _listing_line_text(line_elem: HtmlElement) -> str:
    """Return one listing line, keeping each LaTeXML <math> once as `$latex$`.

    Plain _text_content() would emit both the MathML glyphs and the TeX annotation of every
    formula. Newlines at either end come from the HTML source layout, not the listing. A run of em
    spaces inside the line is most often the indent of a continuation line whose line break
    LaTeXML dropped ("…, \\\\ \\quad\\quad\\quad Bin Labels …"), so it becomes one space.
    """
    parts: list[str] = []
    _collect_line_text(line_elem, parts, strip_displaystyle=False)
    text = "".join(parts).strip("\r\n")
    return _MIDLINE_EM_SPACES_RE.sub(" ", text)


def _algorithm_line_text(line_elem: HtmlElement) -> str:
    """Return one algorithm line as its number, two spaces per nesting level, then its text.

    The text is one line: LaTeXML wraps long lines in the HTML source, and a run of em spaces
    inside a line is the indent of a continuation whose line break it dropped.
    """
    number = ""
    number_tag = _find_first_by_class(line_elem, "ltx_tag_listingline")
    if number_tag is not None:
        number = normalize_inline_ws(_text_content(number_tag))
    parts: list[str] = []
    _collect_line_text(line_elem, parts, strip_displaystyle=True, skip_node=number_tag)
    text = "".join(parts)
    body = text.lstrip()
    depth = text[: len(text) - len(body)].count(_NESTING_SPACE)
    content = f"{_INDENT_PER_LEVEL * depth}{normalize_inline_ws(body)}"
    return f"{number} {content}".rstrip() if number else content.rstrip()


def _is_algorithm_listing(tag: HtmlElement) -> bool:
    """True for pseudo-code: an `ltx_algorithm`, or a listing directly inside an algorithm float."""
    parent = tag.getparent()
    in_algorithm_float = parent is not None and _has_class(parent, "ltx_float_algorithm")
    return in_algorithm_float or _has_class(tag, "ltx_algorithm")


def _extract_listing_code(tag: HtmlElement, caption: HtmlElement | None) -> tuple[str, bool]:
    """Return `(code, from_listing_lines)` for a listing or algorithm element."""
    decoded = _decode_listing_data(tag)
    if decoded is not None:
        return decoded, False

    algorithm = _is_algorithm_listing(tag)
    line_text = _algorithm_line_text if algorithm else _listing_line_text
    lines = [line_text(line_elem) for line_elem in _find_all_by_class(tag, "ltx_listingline")]
    if algorithm:
        # Pseudo-code has no blank lines: an empty line element holds no step.
        lines = [line for line in lines if line]
    if lines:
        return "\n".join(lines).strip("\n"), True

    # Exclude caption text if falling back to full tag text
    fallback_texts: list[str] = []
    for child in _iter_children(tag):
        if child is caption:
            continue
        if isinstance(child, HtmlElement):
            if _has_class(child, "ltx_listing_data"):
                continue
            fallback_texts.append(_text_content(child, sep="\n"))
        else:
            fallback_texts.append(child)
    return "".join(fallback_texts).strip("\n"), False


def _render_listing(tag: HtmlElement) -> str:
    is_algorithm = _is_algorithm_listing(tag)
    parts: list[str] = []

    caption = _find_first_tag(tag, "figcaption")
    if caption is None:
        caption = _find_first_by_class(tag, "ltx_caption")
    if caption is not None:
        rendered_caption = _render_caption(caption)
        if rendered_caption:
            parts.append(rendered_caption)

    code, from_listing_lines = _extract_listing_code(tag, caption)
    if code and code.strip():
        lang = _detect_code_language(
            tag, code, is_algorithm=is_algorithm, allow_algorithm_heuristic=from_listing_lines
        )
        fence = dynamic_fence(code)
        parts.append(f"{fence}{lang}\n{code}\n{fence}")

    return "\n\n".join(parts)
