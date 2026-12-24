import re
from collections.abc import Callable
from typing import Literal, NamedTuple

from lxml.html import HtmlElement

from paper_parser._dom import (
    _STRIP_TAGS,
    Node,
    _collect_table_rows,
    _find_first_tag,
    _has_class,
    _iter_children,
    _row_cells,
    _tag_classes,
    _tag_name,
    _text_content,
)
from paper_parser._text import is_escaped, normalize_inline_ws, normalize_prose

EQUATION_TABLE_CLASSES = frozenset({"ltx_equation", "ltx_equationgroup", "ltx_eqn_table"})
_EQUATION_PAD_SUFFIXES = ("padleft", "padright", "_leftpad", "_rightpad")
_EQUATION_TAG_CLASSES = frozenset({"ltx_tag", "ltx_tag_equation"})

_TEX_ENCODING_RE = re.compile(r"tex", re.IGNORECASE)
_LEADING_DISPLAYSTYLE_RE = re.compile(r"^(?:\\displaystyle\b\s*)+")
_EXISTING_LATEX_TAG_RE = re.compile(r"\\tag\*?\s*\{")
_UNSAFE_TAG_CHARS_RE = re.compile(r"[{}\\$]+")
_DOUBLE_DOLLAR_RE = re.compile(r"\$\$")
_EQN_PUNCT_RE = re.compile(r"^[.,;:()\[\]]+$")
_MAX_EQN_INLINE_PROSE_CHARS = 48

# Standard TeX/textcomp and LaTeXML internal `\lx@*` text-symbol control words emitted in math
# `alttext` (e.g. `\textquoteright` in arXiv 2412.18716v2, `\textmu` in 2605.01940v1,
# `\lx@sectionsign` in 2204.02030).
_TEXT_SYMBOL_COMMANDS: dict[str, str] = {
    r"\textquoteleft": "‘",
    r"\textquoteright": "’",
    r"\textquotedblleft": "“",
    r"\textquotedblright": "”",
    r"\textendash": "–",
    r"\textemdash": "—",
    r"\textellipsis": "…",
    r"\textmu": "µ",
    r"\textdegree": "°",
    r"\textpm": "±",
    r"\texttimes": "×",
    r"\textdiv": "÷",
    r"\textminus": "−",
    r"\textohm": "Ω",
    r"\textcelsius": "℃",
    r"\textbullet": "•",
    r"\textperiodcentered": "·",
    r"\textdagger": "†",
    r"\textdaggerdbl": "‡",
    r"\textsection": "§",
    r"\textparagraph": "¶",
    r"\textcopyright": "©",
    r"\textregistered": "®",
    r"\texttrademark": "™",
    r"\textasteriskcentered": "∗",
    r"\textbar": "|",
    r"\textless": "<",
    r"\textgreater": ">",
    r"\textunderscore": "_",
    r"\textasciitilde": "~",
    r"\textasciicircum": "^",
    r"\lx@sectionsign": "§",
    r"\lx@paragraphsign": "¶",
    r"\lx@dagger": "†",
    r"\lx@ddagger": "‡",
    r"\lx@copyright": "©",
    r"\lx@pounds": "£",
}
# Commands whose braced argument switches from math mode into text mode (tracked so
# `\textsuperscript` / `\textsubscript` inside text boxes wrap their script in `\(...\)`).
_TEXT_BOX_COMMANDS = frozenset(
    {
        r"\mbox",
        r"\hbox",
        r"\text",
        r"\textrm",
        r"\textbf",
        r"\textit",
        r"\textsf",
        r"\texttt",
        r"\textsc",
        r"\textup",
        r"\textmd",
        r"\textnormal",
    }
)
_MATH_SCRIPT_COMMANDS: dict[str, str] = {
    r"\textsuperscript": "^",
    r"\textsubscript": "_",
}
# LaTeX delimiter-sizing prefixes that consume a single following delimiter token (`\left|` ->
# `\left\vert`, `\left\|` -> `\left\Vert`, `\left||x|\right|` -> `\left\vert\vert x\vert\right\vert`
# without merging the two bars into `\Vert`).
_MATH_DELIM_PREFIX_COMMANDS = frozenset(
    {
        r"\left",
        r"\right",
        r"\middle",
        r"\big",
        r"\Big",
        r"\bigg",
        r"\Bigg",
        r"\bigl",
        r"\bigr",
        r"\bigm",
        r"\Bigl",
        r"\Bigr",
        r"\Bigm",
        r"\biggl",
        r"\biggr",
        r"\biggm",
        r"\Biggl",
        r"\Biggr",
        r"\Biggm",
    }
)
# Math alignment/matrix environments accepting an optional `[pos]`/`[align]` argument where
# LaTeXML emits an empty `[]` that KaTeX rejects (`\begin{array}[]{ll}` in arXiv 1911.02727v3
# #A4.E9, 1701.06639v1 #S3.E3.m1, 2503.11470v1 #S2.E3.m1; `\begin{tabular}[]{l}` in 2505.03349v1
# #A3.Ex66.m1). Environments without an optional argument (e.g. `align*`, `equation`) are excluded
# so leading `[]` math content stays intact.
_OPT_ARG_MATH_ENVS = frozenset(
    {
        "array",
        "darray",
        "tabular",
        "aligned",
        "gathered",
        "alignedat",
        "matrix*",
        "pmatrix*",
        "bmatrix*",
        "Bmatrix*",
        "vmatrix*",
        "Vmatrix*",
        "smallmatrix*",
    }
)
_EMPTY_OPT_BRACKETS_RE = re.compile(r"[ \t]*\[\s*\]")
_EMPTY_OPT_ENV_TRIGGER_RE = re.compile(
    r"\\begin[ \t]*\{[ \t]*(?:"
    + "|".join(re.escape(env) for env in sorted(_OPT_ARG_MATH_ENVS))
    + r")[ \t]*\}[ \t]*\[\s*\]"
)
# Raw TeX glue-skipping primitives leaked by LaTeXML into math `alttext` (e.g. `\vskip-2.84544pt`
# in arXiv 2201.12329v4 #S4.E5, `\vskip-5.69054ptc_{i,z_{i}}` in 2303.00257v1 #S3.EGx6,
# `\hskip-5.0pt` in 2505.05741v2 #S3.E4, `\hskip 10.0pt` in 2409.18172v2 #S5.E45, and interior
# `\hskip 28.45274pt` around `\text{with}` in 2512.17369v3 #S3.E47).
_SKIP_COMMANDS = frozenset({r"\vskip", r"\hskip"})
_SKIP_TRIGGER_RE = re.compile(r"\\[vh]skip(?![A-Za-z@])")
_TEX_UNIT = r"(?:pt|pc|in|bp|cm|mm|dd|cc|sp|em|ex|px)"
_TEX_STRETCH = (
    rf"(?:[+-][ \t]*)*(?:\d+(?:\.\d*)?|\.\d+)[ \t]*(?:filll|fill|fil|(?:true[ \t]+)?{_TEX_UNIT})"
)
_TEX_GLUE_RE = re.compile(
    rf"[ \t]*(?P<signs>(?:[+-][ \t]*)*)"
    rf"(?P<num>\d+(?:\.\d*)?|\.\d+)[ \t]*(?:true[ \t]+)?(?P<unit>{_TEX_UNIT})"
    rf"(?:[ \t]*plus[ \t]*{_TEX_STRETCH})?"
    rf"(?:[ \t]*minus[ \t]*{_TEX_STRETCH})?",
    re.IGNORECASE,
)
_TRAILING_HSPACE_RE = re.compile(r"[ \t]*")
_END_ENV_LOOKAHEAD_RE = re.compile(r"\\end[ \t]*\{")
# Fast-path guard derived from the normalized command tables so they cannot drift apart.
_MATH_NORMALIZE_TRIGGER_RE = re.compile(
    r"\\(?:"
    + "|".join(
        re.escape(cmd.removeprefix("\\"))
        for cmd in (*_TEXT_SYMBOL_COMMANDS, *_MATH_SCRIPT_COMMANDS)
    )
    + r")(?![A-Za-z@])"
)

# Renders an element as inline Markdown: _inline's renderer, with the document's base URL bound.
# _inline imports this module, so the renderer comes in as an argument.
type RenderInline = Callable[[HtmlElement], str]


def _replace_inner_dollar_math(latex: str) -> str:
    """Rewrite paired inner `$...$` math delimiters as `\\(...\\)`.

    LaTeX allows `$...$` inside text boxes within math (e.g. `\\mbox{${\\mathbb{E}}[\\,C_{j}\\,]$}`
    in arXiv 2505.03349v1, or `\\text{the $m$-th order germ of $F$ at $\\ell$}` in 2405.11943v2).
    In Markdown an unescaped `$` closes inline `$...$` early, while `\\(...\\)` means the same in
    LaTeX and KaTeX. Escaped `\\$` stays literal, bare `$$` outside a single-dollar span stays for
    display-delimiter escaping, and an unpaired `$` leaves the formula unchanged.
    """
    if "$" not in latex:
        return latex
    out: list[str] = []
    in_math = False
    idx = 0
    length = len(latex)
    while idx < length:
        ch = latex[idx]
        if ch == "$" and not is_escaped(latex, idx):
            if not in_math and idx + 1 < length and latex[idx + 1] == "$":
                out.append("$$")
                idx += 2
                continue
            out.append(r"\)" if in_math else r"\(")
            in_math = not in_math
        else:
            out.append(ch)
        idx += 1
    if in_math:
        return latex
    return "".join(out)


def _strip_wrapping_math_delimiters(latex: str) -> str:
    cleaned = latex.strip()
    if "$" not in cleaned:
        return cleaned
    while True:
        if (
            len(cleaned) >= 4
            and cleaned.startswith("$$")
            and cleaned.endswith("$$")
            and not is_escaped(cleaned, len(cleaned) - 2)
        ):
            inner = cleaned[2:-2].strip()
            if "$$" not in inner:
                cleaned = inner
                continue
        elif (
            len(cleaned) >= 2
            and cleaned.startswith("$")
            and cleaned.endswith("$")
            and not cleaned.startswith("$$")
            and not is_escaped(cleaned, len(cleaned) - 1)
        ):
            cleaned = cleaned[1:-1].strip()
            continue
        break
    cleaned = _replace_inner_dollar_math(cleaned)
    if "$$" not in cleaned:
        return cleaned
    return _DOUBLE_DOLLAR_RE.sub(
        lambda match: r"$ \$" if is_escaped(cleaned, match.start()) else r"\$\$",
        cleaned,
    )


def _find_tex_annotation(tag: HtmlElement) -> HtmlElement | None:
    first_any: HtmlElement | None = None
    for node in tag.iter("annotation"):
        if node is tag:
            continue
        if first_any is None:
            first_any = node
        encoding = node.get("encoding")
        if encoding and _TEX_ENCODING_RE.search(encoding):
            return node
    return first_any


def _math_text_chunks(node: Node, out: list[str]) -> None:
    if isinstance(node, str):
        stripped = node.strip()
        if stripped:
            out.append(stripped)
        return
    if _tag_name(node) in _STRIP_TAGS:
        return
    for child in _iter_children(node):
        _math_text_chunks(child, out)


def _read_braced_group(text: str, pos: int) -> tuple[str, int] | None:
    """Read a balanced `{...}` TeX group starting at `pos` (skipping leading horizontal spaces)."""
    end = len(text)
    while pos < end and text[pos] in (" ", "\t"):
        pos += 1
    if pos >= end or text[pos] != "{":
        return None
    depth = 1
    idx = pos + 1
    while idx < end:
        ch = text[idx]
        if ch == "\\" and idx + 1 < end:
            idx += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[pos + 1 : idx], idx + 1
        idx += 1
    return None


def _consume_control_word_tail(text: str, pos: int) -> int:
    """Consume `{}` or horizontal word-separating spaces after a TeX control word."""
    if text[pos : pos + 2] == "{}":
        return pos + 2
    end = len(text)
    while pos < end and text[pos] in (" ", "\t"):
        pos += 1
    return pos


def _ends_with_control_word(out: list[str]) -> bool:
    """True when the last non-empty emitted token is an unterminated TeX control word."""
    for token in reversed(out):
        if token:
            return (
                len(token) >= 2
                and token[0] == "\\"
                and all(ch.isascii() and (ch.isalpha() or ch == "@") for ch in token[1:])
            )
    return False


def _has_math_content_before(out: list[str]) -> bool:
    """True when `out` has non-boundary math content before the current position."""
    for token in reversed(out):
        stripped = token.strip()
        if not stripped:
            continue
        return stripped not in (r"\displaystyle", "&", r"\\")
    return False


def _has_math_content_after(latex: str, pos: int) -> bool:
    """True when `latex[pos:]` has non-boundary math content after the current position."""
    end = len(latex)
    while pos < end and latex[pos] in (" ", "\t", "\r", "\n"):
        pos += 1
    if pos >= end or latex[pos] == "&" or latex.startswith(r"\\", pos):
        return False
    return _END_ENV_LOOKAHEAD_RE.match(latex, pos) is None


def _normalize_skip_command(latex: str, cmd: str, cmd_end: int, out: list[str]) -> tuple[str, int]:
    """Strip `\\vskip` and non-positive/edge `\\hskip`; rewrite interior positive `\\hskip`."""
    glue = _TEX_GLUE_RE.match(latex, cmd_end)
    if glue is None:
        return cmd, cmd_end
    glue_end = glue.end()
    is_negative = glue.group("signs").count("-") % 2 == 1
    raw_num = glue.group("num")
    if (
        cmd == r"\hskip"
        and not is_negative
        and float(raw_num) > 0
        and _has_math_content_before(out)
        and _has_math_content_after(latex, glue_end)
    ):
        clean_num = raw_num.rstrip(".")
        if clean_num.startswith("."):
            clean_num = f"0{clean_num}"
        return f"\\hspace{{{clean_num}{glue.group('unit').lower()}}}", glue_end
    ws_match = _TRAILING_HSPACE_RE.match(latex, glue_end)
    next_pos = ws_match.end() if ws_match is not None else glue_end
    needs_space = (
        _ends_with_control_word(out)
        and next_pos < len(latex)
        and latex[next_pos].isascii()
        and (latex[next_pos].isalpha() or latex[next_pos] == "@")
    )
    return (" " if needs_space else ""), next_pos


def _normalize_control_word(
    latex: str,
    cmd: str,
    cmd_end: int,
    *,
    in_text_mode: bool,
    out: list[str],
) -> tuple[str, int]:
    """Rewrite one LaTeXML text-artifact control word, TeX skip, or empty alignment option."""
    if cmd in _SKIP_COMMANDS:
        return _normalize_skip_command(latex, cmd, cmd_end, out)
    if cmd == r"\begin":
        group = _read_braced_group(latex, cmd_end)
        if group is None:
            return cmd, cmd_end
        env_name, next_pos = group
        if env_name.strip() in _OPT_ARG_MATH_ENVS:
            opt = _EMPTY_OPT_BRACKETS_RE.match(latex, next_pos)
            if opt is not None:
                return f"{cmd}{latex[cmd_end:next_pos]}", opt.end()
        return cmd, cmd_end
    if (symbol := _TEXT_SYMBOL_COMMANDS.get(cmd)) is not None:
        return symbol, _consume_control_word_tail(latex, cmd_end)
    if (script_op := _MATH_SCRIPT_COMMANDS.get(cmd)) is not None:
        group = _read_braced_group(latex, cmd_end)
        if group is None:
            return cmd, cmd_end
        inner, next_pos = group
        rendered = f"{script_op}{{\\text{{{_normalize_math_latex(inner, text_mode=True)}}}}}"
        return (f"\\({rendered}\\)" if in_text_mode else rendered), next_pos
    if cmd in _TEXT_BOX_COMMANDS:
        group = _read_braced_group(latex, cmd_end)
        if group is None:
            return cmd, cmd_end
        inner, next_pos = group
        return f"{cmd}{{{_normalize_math_latex(inner, text_mode=True)}}}", next_pos
    return cmd, cmd_end


def _scan_control_word(latex: str, pos: int) -> int:
    """Return index right after a TeX control word starting at `pos` (`\\` + ASCII letters/`@`)."""
    end = len(latex)
    cmd_end = pos + 2
    while (
        cmd_end < end
        and latex[cmd_end].isascii()
        and (latex[cmd_end].isalpha() or latex[cmd_end] == "@")
    ):
        cmd_end += 1
    return cmd_end


def replace_math_pipes(latex: str) -> str:
    """Replace vertical bars in table-cell math with `\\vert` / `\\Vert`.

    GFM pipe tables split on unescaped `|` while remark-gfm + remark-math / KaTeX keep `\\|`
    verbatim inside `$...$` (turning `$|\\Theta|$` into double-bar norm `$\\|\\Theta\\|$`, and
    `$||W_{q}||_{F}$` into quadruple bars `$\\|\\|W_{q}\\|\\|_{F}$`; arXiv 2106.09685v2 #S3.T1,
    #S7.T7). Rewriting `|` / `||` / `\\|` to `\\vert` / `\\Vert` removes raw `|` from math while
    preserving LaTeX/KaTeX semantics.
    """
    if "|" not in latex:
        return latex
    out: list[str] = []
    pos = 0
    end = len(latex)
    after_delim_prefix = False
    while pos < end:
        ch = latex[pos]
        if ch == "\\":
            if pos + 1 < end and latex[pos + 1] == "|":
                out.append(r"\Vert")
                pos += 2
                if pos < end and latex[pos].isascii() and latex[pos].isalpha():
                    out.append(" ")
                after_delim_prefix = False
                continue
            if pos + 1 < end and latex[pos + 1].isascii() and latex[pos + 1].isalpha():
                cmd_end = _scan_control_word(latex, pos)
                cmd = latex[pos:cmd_end]
                out.append(cmd)
                after_delim_prefix = cmd in _MATH_DELIM_PREFIX_COMMANDS
                pos = cmd_end
                continue
            step = 2 if pos + 1 < end else 1
            out.append(latex[pos : pos + step])
            pos += step
            after_delim_prefix = False
            continue
        if ch == "|":
            if not after_delim_prefix and pos + 1 < end and latex[pos + 1] == "|":
                out.append(r"\Vert")
                pos += 2
            else:
                out.append(r"\vert")
                pos += 1
            if pos < end and latex[pos].isascii() and latex[pos].isalpha():
                out.append(" ")
            after_delim_prefix = False
            continue
        out.append(ch)
        if not ch.isspace():
            after_delim_prefix = False
        pos += 1
    return "".join(out)


def _normalize_math_latex(latex: str, *, text_mode: bool = False) -> str:
    """Normalize LaTeXML text-expansion, TeX skip, and empty-option artifacts in math LaTeX."""
    has_text_trigger = (
        r"\text" in latex or r"\lx@" in latex
    ) and _MATH_NORMALIZE_TRIGGER_RE.search(latex) is not None
    has_env_trigger = (
        r"\begin" in latex and "[" in latex and _EMPTY_OPT_ENV_TRIGGER_RE.search(latex) is not None
    )
    has_skip_trigger = (r"\vskip" in latex or r"\hskip" in latex) and _SKIP_TRIGGER_RE.search(
        latex
    ) is not None
    if not (has_text_trigger or has_env_trigger or has_skip_trigger):
        return latex
    out: list[str] = []
    pos = 0
    end = len(latex)
    in_inner_math = False
    while pos < end:
        ch = latex[pos]
        if ch == "%":
            nl = latex.find("\n", pos)
            stop = end if nl < 0 else nl
            out.append(latex[pos:stop])
            pos = stop
            continue
        if ch != "\\":
            out.append(ch)
            pos += 1
            continue
        if pos + 1 >= end:
            out.append(ch)
            break
        nxt = latex[pos + 1]
        if not (nxt.isascii() and nxt.isalpha()):
            ctrl_sym = latex[pos : pos + 2]
            if text_mode:
                if ctrl_sym == r"\(":
                    in_inner_math = True
                elif ctrl_sym == r"\)":
                    in_inner_math = False
            out.append(ctrl_sym)
            pos += 2
            continue
        cmd_end = _scan_control_word(latex, pos)
        replacement, pos = _normalize_control_word(
            latex,
            latex[pos:cmd_end],
            cmd_end,
            in_text_mode=text_mode and not in_inner_math,
            out=out,
        )
        out.append(replacement)
    return "".join(out)


def extract_math_latex(tag: HtmlElement) -> str:
    alttext = tag.get("alttext")
    latex = alttext.strip() if alttext else ""
    if not latex:
        annotation = _find_tex_annotation(tag)
        if annotation is not None:
            chunks: list[str] = []
            _math_text_chunks(annotation, chunks)
            latex = " ".join(chunks)
    if not latex:
        chunks = []
        _math_text_chunks(tag, chunks)
        latex = normalize_inline_ws(" ".join(chunks))
    return _normalize_math_latex(_strip_wrapping_math_delimiters(latex)).strip() if latex else ""


def strip_leading_displaystyle(latex: str) -> str:
    """Drop the `\\displaystyle` LaTeXML puts before formulas typeset in display style."""
    return _LEADING_DISPLAYSTYLE_RE.sub("", latex).strip()


def render_math(tag: HtmlElement) -> str:
    latex = extract_math_latex(tag)
    if not latex:
        return ""
    if (tag.get("display") or "").lower() == "block":
        return f"\n$$\n{latex}\n$$\n"
    return f"${latex}$"


def _is_equation_number_cell(cell: HtmlElement) -> bool:
    if _has_class(cell, "ltx_eqn_eqno"):
        return True
    if _find_first_tag(cell, "math") is not None:
        return False
    meaningful_children = [
        child
        for child in _iter_children(cell)
        if (isinstance(child, str) and child.strip())
        or (isinstance(child, HtmlElement) and _tag_name(child) not in _STRIP_TAGS)
    ]
    if len(meaningful_children) == 1 and isinstance(meaningful_children[0], HtmlElement):
        return bool(_tag_classes(meaningful_children[0]) & _EQUATION_TAG_CLASSES)
    return False


def _escape_latex_text(raw: str) -> str:
    cleaned = normalize_inline_ws(_UNSAFE_TAG_CHARS_RE.sub("", raw))
    if not cleaned:
        return ""
    return (
        cleaned.replace("&", r"\&")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("_", r"\_")
        .replace("^", r"\^{}")
    )


def _last_line_has_unescaped_percent(latex: str) -> bool:
    last_line = latex.rsplit("\n", 1)[-1]
    return any(ch == "%" and not is_escaped(last_line, idx) for idx, ch in enumerate(last_line))


def _append_equation_tag(latex: str, eqno_label: str) -> str:
    if _EXISTING_LATEX_TAG_RE.search(latex):
        return latex
    sep = "\n" if _last_line_has_unescaped_percent(latex) else " "
    return f"{latex}{sep}\\tag{{{eqno_label}}}"


def _extract_equation_tag(cell: HtmlElement) -> str | None:
    raw = normalize_inline_ws(_text_content(cell, sep=" ", strip=True))
    if not raw:
        return None
    if raw.startswith("(") and raw.endswith(")") and len(raw) >= 2:
        raw = raw[1:-1].strip()
    escaped = _escape_latex_text(raw)
    return escaped or None


def _collect_equation_cell_tokens(
    node: Node,
    out: list[tuple[Literal["math", "text"], str]],
    notes: list[str],
    *,
    render_inline: RenderInline,
) -> None:
    if isinstance(node, str):
        out.append(("text", node))
        return
    name = _tag_name(node)
    if name in _STRIP_TAGS:
        return
    if name == "math":
        cleaned_latex = strip_leading_displaystyle(extract_math_latex(node))
        if cleaned_latex:
            out.append(("math", cleaned_latex))
        return
    if _has_class(node, "ltx_note"):
        note = render_inline(node)
        if note:
            notes.append(note)
        return
    for child in _iter_children(node):
        _collect_equation_cell_tokens(child, out, notes, render_inline=render_inline)


def _merge_equation_cell_tokens(
    raw_tokens: list[tuple[Literal["math", "text"], str]],
) -> list[tuple[Literal["math", "text"], str]]:
    merged: list[tuple[Literal["math", "text"], str]] = []
    text_buf: list[str] = []

    def _flush_text() -> None:
        if not text_buf:
            return
        cleaned = normalize_inline_ws("".join(text_buf))
        text_buf.clear()
        if cleaned:
            merged.append(("text", cleaned))

    for kind, value in raw_tokens:
        if kind == "text":
            text_buf.append(value)
        else:
            _flush_text()
            merged.append(("math", value))
    _flush_text()
    return merged


def _join_equation_tokens(tokens: list[tuple[Literal["math", "text", "punct"], str]]) -> str:
    parts: list[str] = []
    prev_kind: Literal["math", "text", "punct"] | None = None
    for kind, value in tokens:
        if kind == "punct":
            if parts:
                parts[-1] = f"{parts[-1]}{value}"
            else:
                parts.append(value)
            prev_kind = "punct"
            continue

        if kind == "text":
            safe_text = _escape_latex_text(value)
            if not safe_text:
                continue
            piece = f"\\text{{{safe_text}}}"
            if prev_kind == "math":
                parts.append(f"\\;{piece}")
            elif parts:
                parts.append(f" {piece}")
            else:
                parts.append(piece)
            prev_kind = "text"
            continue

        if prev_kind == "text":
            parts.append(f"\\;{value}")
        elif parts:
            parts.append(f" {value}")
        else:
            parts.append(value)
        prev_kind = "math"
    return "".join(parts).strip()


def _is_equation_pad_class(classes: frozenset[str]) -> bool:
    """True for LaTeXML equation layout padding cells (center, left, or right aligned)."""
    return any(
        cls.startswith("ltx_eqn_") and cls.endswith(_EQUATION_PAD_SUFFIXES) for cls in classes
    )


def _is_empty_equation_pad_cell(cell: HtmlElement, *, require_no_math: bool) -> bool:
    if not _is_equation_pad_class(_tag_classes(cell)):
        return False
    if require_no_math and _find_first_tag(cell, "math") is not None:
        return False
    if _find_first_tag(cell, "img") is not None:
        return False
    return not normalize_inline_ws(_text_content(cell, sep=" ", strip=True))


def _append_equation_cell(
    cell: HtmlElement,
    row_tokens: list[tuple[Literal["math", "text", "punct"], str]],
    prose_fallbacks: list[str],
    note_fallbacks: list[str],
    *,
    render_inline: RenderInline,
) -> bool:
    """Append one formula cell's tokens (or its fallbacks); return True if it adds math."""
    raw_tokens: list[tuple[Literal["math", "text"], str]] = []
    cell_notes: list[str] = []
    _collect_equation_cell_tokens(cell, raw_tokens, cell_notes, render_inline=render_inline)
    merged = _merge_equation_cell_tokens(raw_tokens)
    if not merged:
        note_fallbacks.extend(cell_notes)
        return False

    cell_has_math = any(kind == "math" for kind, _ in merged)
    non_punct_text_len = sum(
        len(val) for kind, val in merged if kind == "text" and not _EQN_PUNCT_RE.fullmatch(val)
    )

    if cell_has_math and non_punct_text_len > _MAX_EQN_INLINE_PROSE_CHARS:
        rendered_prose = normalize_prose(render_inline(cell))
        if rendered_prose:
            prose_fallbacks.append(rendered_prose)
        return False

    note_fallbacks.extend(cell_notes)
    for kind, val in merged:
        if kind == "math":
            row_tokens.append(("math", val))
        elif _EQN_PUNCT_RE.fullmatch(val):
            row_tokens.append(("punct", val))
        else:
            row_tokens.append(("text", val))
    return cell_has_math


def _render_equation_row_inline(
    cells: list[HtmlElement], *, render_inline: RenderInline
) -> list[str]:
    inline_parts = [
        part
        for cell in cells
        if not _is_empty_equation_pad_cell(cell, require_no_math=False)
        and (part := normalize_inline_ws(render_inline(cell)))
    ]
    line = normalize_prose(" ".join(inline_parts))
    return [line] if line else []


def _render_display_equation_blocks(
    row_tokens: list[tuple[Literal["math", "text", "punct"], str]],
    prose_fallbacks: list[str],
    note_fallbacks: list[str],
    eqno_label: str | None,
) -> list[str]:
    formula_tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    long_text_fallbacks: list[str] = []
    for piece_kind, piece_text in row_tokens:
        if piece_kind == "text" and len(piece_text) > _MAX_EQN_INLINE_PROSE_CHARS:
            long_text_fallbacks.append(piece_text)
        else:
            formula_tokens.append((piece_kind, piece_text))

    combined_latex = _join_equation_tokens(formula_tokens)
    blocks: list[str] = []
    if combined_latex:
        if eqno_label:
            combined_latex = _append_equation_tag(combined_latex, eqno_label)
        blocks.append(f"$$\n{combined_latex}\n$$")
    blocks.extend(prose_fallbacks)
    blocks.extend(long_text_fallbacks)
    # Footnote references cannot sit inside the formula, so they follow it as one paragraph.
    if note_fallbacks:
        blocks.append("".join(note_fallbacks))
    return blocks


def _render_equation_row(tr: HtmlElement, *, render_inline: RenderInline) -> list[str]:
    cells = _row_cells(tr)
    if not cells:
        return []

    eqno_label: str | None = None
    formula_cells: list[HtmlElement] = []
    for cell in cells:
        if not _is_equation_number_cell(cell):
            formula_cells.append(cell)
        elif eqno_label is None:
            eqno_label = _extract_equation_tag(cell)

    row_tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    prose_fallbacks: list[str] = []
    note_fallbacks: list[str] = []
    has_math = False
    for cell in formula_cells:
        if _is_empty_equation_pad_cell(cell, require_no_math=True):
            continue
        if _append_equation_cell(
            cell, row_tokens, prose_fallbacks, note_fallbacks, render_inline=render_inline
        ):
            has_math = True

    if not has_math:
        return _render_equation_row_inline(cells, render_inline=render_inline)
    return _render_display_equation_blocks(row_tokens, prose_fallbacks, note_fallbacks, eqno_label)


def _render_align_cell(cell: HtmlElement, *, render_inline: RenderInline) -> str | None:
    """LaTeX of one align column; None when the cell carries prose, notes or nested tables."""
    tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    prose_fallbacks: list[str] = []
    note_fallbacks: list[str] = []
    _append_equation_cell(
        cell, tokens, prose_fallbacks, note_fallbacks, render_inline=render_inline
    )
    has_long_text = any(
        kind == "text" and len(value) > _MAX_EQN_INLINE_PROSE_CHARS for kind, value in tokens
    )
    if prose_fallbacks or note_fallbacks or has_long_text:
        return None
    return _join_equation_tokens(tokens)


def _rowspan(cell: HtmlElement) -> int:
    try:
        return max(1, int((cell.get("rowspan") or "1").strip()))
    except ValueError:
        return 1


class _AlignRow(NamedTuple):
    """One align row: its `col & col` line, its equation number and how many rows that spans."""

    line: str
    eqno_label: str | None
    eqno_rows: int


def _render_align_row(tr: HtmlElement, *, render_inline: RenderInline) -> _AlignRow | None:
    """One row of an align group, without its tag; None if the row is not plain math."""
    eqno_label: str | None = None
    eqno_rows = 1
    columns: list[str] = []
    for cell in _row_cells(tr):
        if _is_equation_number_cell(cell):
            if eqno_label is None:
                eqno_label = _extract_equation_tag(cell)
                eqno_rows = _rowspan(cell)
            continue
        if _is_empty_equation_pad_cell(cell, require_no_math=True):
            continue
        column = _render_align_cell(cell, render_inline=render_inline)
        if column is None:
            return None
        columns.append(column)
    if not any(columns):
        return None
    return _AlignRow(" & ".join(columns), eqno_label, eqno_rows)


def _number_spans_all_rows(rows: list[HtmlElement]) -> bool:
    """True when the first row's equation-number cell spans every row of the group.

    That is one equation written over several rows, which LaTeXML marks as an
    `ltx_equationgroup` without `ltx_eqn_align` (arXiv 2404.19245v2, #S3.E2): the rows carry the
    same right and left aligned cells as an align group, and one number cell with a rowspan.
    """
    for cell in _row_cells(rows[0]):
        if _is_equation_number_cell(cell):
            return _rowspan(cell) >= len(rows)
    return False


def _render_align_group(
    table: HtmlElement, rows: list[HtmlElement], *, render_inline: RenderInline
) -> str | None:
    """Keep a multi-row LaTeX align group as one aligned block instead of one block per row.

    `align*` (not `align`) so renderers never auto-number rows; numbered rows keep `\\tag`, on the
    last row their number cell spans. Returns None to fall back to per-row rendering when any row
    is not plain math.
    """
    if len(rows) < 2:
        return None
    if not _has_class(table, "ltx_eqn_align") and not _number_spans_all_rows(rows):
        return None
    aligned: list[_AlignRow] = []
    for tr in rows:
        row = _render_align_row(tr, render_inline=render_inline)
        if row is None:
            return None
        aligned.append(row)
    tags: dict[int, str] = {}
    for idx, row in enumerate(aligned):
        if row.eqno_label:
            tags.setdefault(min(idx + row.eqno_rows, len(aligned)) - 1, row.eqno_label)
    lines = [
        _append_equation_tag(row.line, tags[idx]) if idx in tags else row.line
        for idx, row in enumerate(aligned)
    ]
    body = " \\\\\n".join(lines)
    return f"$$\n\\begin{{align*}}\n{body}\n\\end{{align*}}\n$$"


def render_equation_table(table: HtmlElement, *, render_inline: RenderInline) -> str:
    rows = _collect_table_rows(table)
    if not rows:
        return ""
    aligned = _render_align_group(table, rows, render_inline=render_inline)
    if aligned is not None:
        return aligned
    blocks: list[str] = []
    for tr in rows:
        blocks.extend(_render_equation_row(tr, render_inline=render_inline))
    return "\n\n".join(block for block in blocks if block)
