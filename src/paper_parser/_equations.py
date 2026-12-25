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
# LaTeXML internal no-op macros injected into math `alttext` (e.g. `\lx@inpgf@ignorespaces`
# inside PGF/TikZ `<foreignObject>` math, arXiv 2405.11943v2 #S1.Ex1.m1.pic1).
_NOOP_MATH_COMMANDS = frozenset({r"\lx@inpgf@ignorespaces"})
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
# Text-mode `tabular` / `tabular*` / `tabularx` environments leaked by LaTeXML into math `alttext`
# (e.g. `\left\{\begin{tabular}{@{}p{0.5cm}p{1.8cm}}\(1\)&\(q(x)\leq p(x)\)\\ ...` in arXiv
# 2211.17192v2 #S3.SS2.p4.1 and `\begin{tabular}[]{l}\text{if ...}\end{tabular}` in 2505.03349v1
# #A3.Ex66.m1).
_MATH_TABULAR_ENVS = frozenset({"tabular", "tabular*", "tabularx"})
_MATH_TABULAR_WIDTH_ENVS = frozenset({"tabular*", "tabularx"})
_TABULAR_TRIGGER_RE = re.compile(r"\\begin[ \t]*\{[ \t]*tabular(?:\*|x)?[ \t]*\}")
_LEFT_BRACE_TABULAR_RE = re.compile(
    r"[ \t\r\n]*\\\{[ \t\r\n]*\\begin[ \t]*\{[ \t]*(tabular(?:\*|x)?)[ \t]*\}"
)
_RIGHT_DOT_RE = re.compile(r"[ \t\r\n]*\\right[ \t\r\n]*\.")
_OPT_BRACKETS_RE = re.compile(r"[ \t]*\[([^\]]*)\]")
_ROW_BREAK_TAIL_RE = re.compile(r"\*?(?:[ \t]*\[[^\]]*\])?[ \t]*(?:\r?\n)?")
_TABULAR_RULE_COMMANDS = frozenset({r"\hline", r"\toprule", r"\midrule", r"\bottomrule"})
_TABULAR_HLINE_RE = re.compile(r"\\(?:hline|toprule|midrule|bottomrule)(?![A-Za-z@])")
_TABULAR_BARE_PUNCT_RE = re.compile(r"^[.,;:]+$")
_MAX_COLSPEC_REPEAT = 50
# Fast-path guard derived from the normalized command tables so they cannot drift apart.
_MATH_NORMALIZE_TRIGGER_RE = re.compile(
    r"\\(?:"
    + "|".join(
        re.escape(cmd.removeprefix("\\"))
        for cmd in (*_TEXT_SYMBOL_COMMANDS, *_MATH_SCRIPT_COMMANDS, *_NOOP_MATH_COMMANDS)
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


def _normalize_colspec_repeat(colspec: str, pos: int, depth: int) -> tuple[str, int, int] | None:
    """Expand one `*{<n>}{<spec>}` tabular colspec repeat starting after `*`."""
    count_group = _read_braced_group(colspec, pos)
    if count_group is None:
        return None
    inner_group = _read_braced_group(colspec, count_group[1])
    if inner_group is None:
        return None
    try:
        count = int(count_group[0].strip())
    except ValueError:
        return None
    if count < 0 or count > _MAX_COLSPEC_REPEAT:
        return None
    expanded = _normalize_tabular_colspec(inner_group[0], _depth=depth + 1)
    if expanded is None:
        return None
    return expanded[0] * count, expanded[1] * count, inner_group[1]


def _consume_colspec_item(colspec: str, pos: int, depth: int) -> tuple[str, int, int] | None:
    """Consume one column-spec token at `pos`; return `(rendered, col_delta, next_pos)` or None."""
    ch = colspec[pos]
    if ch.isspace():
        return "", 0, pos + 1
    if ch in ("l", "c", "r"):
        return ch, 1, pos + 1
    if ch == "|":
        return "|", 0, pos + 1
    if ch == "X":
        return "l", 1, pos + 1
    if ch in ("p", "m", "b"):
        group = _read_braced_group(colspec, pos + 1)
        return ("l", 1, group[1]) if group is not None else None
    if ch in ("w", "W"):
        align_g = _read_braced_group(colspec, pos + 1)
        width_g = _read_braced_group(colspec, align_g[1]) if align_g is not None else None
        if align_g is None or width_g is None:
            return None
        align = align_g[0].strip()
        return (align if align in ("l", "c", "r") else "l"), 1, width_g[1]
    if ch in ("@", "!", ">", "<"):
        group = _read_braced_group(colspec, pos + 1)
        return ("", 0, group[1]) if group is not None else None
    if ch == "*":
        return _normalize_colspec_repeat(colspec, pos + 1, depth)
    return "", 0, pos + 1


def _normalize_tabular_colspec(colspec: str, *, _depth: int = 0) -> tuple[str, int] | None:
    """Normalize a LaTeX `tabular` column spec for `array`; return `(spec, col_count)` or None."""
    if _depth > 8:
        return None
    out: list[str] = []
    cols = 0
    pos = 0
    end = len(colspec)
    while pos < end:
        item = _consume_colspec_item(colspec, pos, _depth)
        if item is None:
            return None
        piece, col_delta, pos = item
        if piece:
            out.append(piece)
        cols += col_delta
    return ("".join(out), cols) if cols > 0 else None


def _find_matching_end_env(latex: str, body_start: int, env_name: str) -> tuple[int, int] | None:
    """Find `(body_end, after_end)` for the `\\end{<env_name>}` matching an opened environment."""
    depth = 1
    pos = body_start
    end = len(latex)
    while pos < end:
        ch = latex[pos]
        if ch == "%":
            nl = latex.find("\n", pos)
            pos = end if nl < 0 else nl + 1
            continue
        if ch != "\\":
            pos += 1
            continue
        if pos + 1 >= end:
            break
        if not (latex[pos + 1].isascii() and latex[pos + 1].isalpha()):
            pos += 2
            continue
        cmd_end = _scan_control_word(latex, pos)
        cmd = latex[pos:cmd_end]
        if cmd in (r"\begin", r"\end"):
            group = _read_braced_group(latex, cmd_end)
            if group is not None and group[0].strip() == env_name:
                depth += 1 if cmd == r"\begin" else -1
                if depth == 0:
                    return pos, group[1]
                pos = group[1]
                continue
        pos = cmd_end
    return None


def _find_matching_inline_math_end(text: str, start: int) -> int | None:
    """Return index of `\\)` closing an inline `\\(` whose inner content starts at `start`."""
    pos = start
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "%":
            nl = text.find("\n", pos)
            pos = end if nl < 0 else nl + 1
            continue
        if ch == "\\":
            if pos + 1 < end and text[pos + 1] == ")":
                return pos
            pos += 2
            continue
        pos += 1
    return None


def _step_env_depth(text: str, pos: int, env_depth: int) -> tuple[int, int]:
    """Scan a control word at `pos`, updating nested `\\begin`/`\\end` depth."""
    cmd_end = _scan_control_word(text, pos)
    cmd = text[pos:cmd_end]
    if cmd in (r"\begin", r"\end") and _read_braced_group(text, cmd_end) is not None:
        env_depth = max(0, env_depth + (1 if cmd == r"\begin" else -1))
    return cmd_end, env_depth


def _split_tabular_rows(body: str) -> tuple[list[str], list[str]]:
    """Split a `tabular` body at top-level `\\\\` into `(rows, separators)`."""
    rows: list[str] = []
    seps: list[str] = []
    row_start = 0
    brace_depth = 0
    env_depth = 0
    pos = 0
    end = len(body)
    while pos < end:
        ch = body[pos]
        if ch == "%":
            nl = body.find("\n", pos)
            pos = end if nl < 0 else nl + 1
        elif ch == "{":
            brace_depth += 1
            pos += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
            pos += 1
        elif ch == "\\" and pos + 1 < end:
            nxt = body[pos + 1]
            if nxt == "\\" and brace_depth == 0 and env_depth == 0:
                tail = _ROW_BREAK_TAIL_RE.match(body, pos + 2)
                sep_end = tail.end() if tail is not None else pos + 2
                rows.append(body[row_start:pos])
                seps.append(body[pos:sep_end])
                row_start = pos = sep_end
            elif nxt.isascii() and nxt.isalpha():
                pos, env_depth = _step_env_depth(body, pos, env_depth)
            else:
                pos += 2
        else:
            pos += 1
    rows.append(body[row_start:])
    return rows, seps


def _split_tabular_cells(row: str) -> list[str]:
    """Split one `tabular` row at top-level `&`."""
    cells: list[str] = []
    cell_start = 0
    brace_depth = 0
    env_depth = 0
    pos = 0
    end = len(row)
    while pos < end:
        ch = row[pos]
        if ch == "%":
            nl = row.find("\n", pos)
            pos = end if nl < 0 else nl + 1
        elif ch == "{":
            brace_depth += 1
            pos += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
            pos += 1
        elif ch == "&" and brace_depth == 0 and env_depth == 0:
            cells.append(row[cell_start:pos])
            cell_start = pos = pos + 1
        elif ch == "\\" and pos + 1 < end:
            nxt = row[pos + 1]
            if nxt.isascii() and nxt.isalpha():
                pos, env_depth = _step_env_depth(row, pos, env_depth)
            else:
                pos += 2
        else:
            pos += 1
    cells.append(row[cell_start:])
    return cells


def _try_scan_tabular_math_token(cell: str, pos: int) -> tuple[str, int] | None:
    """Scan a math-valid token starting at `\\` inside a text-mode `tabular` cell, else None."""
    end = len(cell)
    if pos + 1 >= end:
        return None
    nxt = cell[pos + 1]
    if nxt == "(":
        close_pos = _find_matching_inline_math_end(cell, pos + 2)
        if close_pos is not None:
            return _normalize_math_latex(cell[pos + 2 : close_pos], text_mode=False), close_pos + 2
        return None
    if not (nxt.isascii() and nxt.isalpha()):
        return None
    cmd_end = _scan_control_word(cell, pos)
    cmd = cell[pos:cmd_end]
    if cmd in _TABULAR_RULE_COMMANDS:
        return r"\hline", cmd_end
    if cmd in _TEXT_BOX_COMMANDS:
        group = _read_braced_group(cell, cmd_end)
        if group is not None:
            return f"{cmd}{{{_normalize_math_latex(group[0], text_mode=True)}}}", group[1]
    if cmd == r"\begin":
        group = _read_braced_group(cell, cmd_end)
        if group is not None:
            env_end = _find_matching_end_env(cell, group[1], group[0].strip())
            if env_end is not None:
                return _normalize_math_latex(cell[pos : env_end[1]], text_mode=False), env_end[1]
    return None


def _render_tabular_cell_pieces(pieces: list[tuple[Literal["math", "text"], str]]) -> str:
    """Render parsed cell pieces, wrapping non-empty prose fragments in `\\text{...}`."""
    rendered: list[str] = []
    last_idx = len(pieces) - 1
    for idx, (kind, value) in enumerate(pieces):
        if kind == "math":
            rendered.append(value)
            continue
        norm = _normalize_math_latex(value, text_mode=True)
        stripped = norm.strip()
        if not stripped or _TABULAR_BARE_PUNCT_RE.fullmatch(stripped):
            rendered.append(norm)
            continue
        keep_lead_out = idx == 0 or pieces[idx - 1][1] == r"\hline"
        lead = norm[: len(norm) - len(norm.lstrip(" \t\r\n"))] if keep_lead_out else ""
        rem = norm[len(lead) :]
        trail = rem[len(rem.rstrip(" \t\r\n")) :] if idx == last_idx else ""
        core = rem[: len(rem) - len(trail)]
        rendered.append(f"{lead}\\text{{{core}}}{trail}")
    return "".join(rendered)


def _normalize_tabular_cell(cell: str) -> str:
    """Convert one text-mode `tabular` cell into math-mode content."""
    pieces: list[tuple[Literal["math", "text"], str]] = []
    text_buf: list[str] = []
    pos = 0
    end = len(cell)

    def _flush() -> None:
        if text_buf:
            pieces.append(("text", "".join(text_buf)))
            text_buf.clear()

    while pos < end:
        ch = cell[pos]
        if ch == "%":
            _flush()
            nl = cell.find("\n", pos)
            stop = end if nl < 0 else nl
            pieces.append(("math", cell[pos:stop]))
            pos = stop
        elif ch == "\\":
            token = _try_scan_tabular_math_token(cell, pos)
            if token is not None:
                _flush()
                pieces.append(("math", token[0]))
                pos = token[1]
            else:
                step = 2 if pos + 1 < end else 1
                text_buf.append(cell[pos : pos + step])
                pos += step
        else:
            text_buf.append(ch)
            pos += 1
    _flush()
    return _render_tabular_cell_pieces(pieces)


def _normalize_tabular_body(body: str, *, is_cases: bool) -> str:
    """Normalize rows and cells of a `tabular` body for `cases` or `array`."""
    rows, seps = _split_tabular_rows(body)
    normalized_rows = [
        "&".join(_normalize_tabular_cell(c) for c in _split_tabular_cells(r)) for r in rows
    ]
    if is_cases and len(normalized_rows) > 1 and not normalized_rows[-1].strip():
        normalized_rows.pop()
        seps.pop()
        normalized_rows[-1] = normalized_rows[-1].rstrip(" \t\r\n")
    out: list[str] = []
    for idx, row in enumerate(normalized_rows):
        out.append(row)
        if idx < len(seps):
            out.append(seps[idx])
    return "".join(out)


def _parse_tabular_env(
    latex: str, after_begin_brace: int, *, env_name: str = "tabular"
) -> tuple[str, str, int, str, int] | None:
    """Parse width (if any), optional `[pos]`, `{colspec}`, body, and `\\end{<env>}`."""
    pos = after_begin_brace
    if env_name in _MATH_TABULAR_WIDTH_ENVS:
        width_group = _read_braced_group(latex, pos)
        if width_group is None:
            return None
        pos = width_group[1]
    opt_pos = ""
    opt = _OPT_BRACKETS_RE.match(latex, pos)
    if opt is not None:
        opt_content = opt.group(1).strip()
        if opt_content:
            opt_pos = f"[{opt_content}]"
        pos = opt.end()
    colspec_group = _read_braced_group(latex, pos)
    if colspec_group is None:
        return None
    normalized_spec = _normalize_tabular_colspec(colspec_group[0])
    if normalized_spec is None:
        return None
    env_end = _find_matching_end_env(latex, colspec_group[1], env_name)
    if env_end is None:
        return None
    body = latex[colspec_group[1] : env_end[0]]
    return opt_pos, normalized_spec[0], normalized_spec[1], body, env_end[1]


def _try_normalize_left_tabular_cases(latex: str, cmd_end: int) -> tuple[str, int] | None:
    """Convert `\\left\\{\\begin{tabular}...\\end{tabular}\\right.` to `\\begin{cases}...`."""
    left_match = _LEFT_BRACE_TABULAR_RE.match(latex, cmd_end)
    if left_match is None:
        return None
    parsed = _parse_tabular_env(latex, left_match.end(), env_name=left_match.group(1))
    if parsed is None:
        return None
    _, colspec, col_count, body, after_end = parsed
    right_match = _RIGHT_DOT_RE.match(latex, after_end)
    if (
        right_match is None
        or col_count > 2
        or "|" in colspec
        or _TABULAR_HLINE_RE.search(body) is not None
    ):
        return None
    converted = _normalize_tabular_body(body, is_cases=True)
    return f"\\begin{{cases}}{converted}\\end{{cases}}", right_match.end()


def _normalize_control_word(
    latex: str,
    cmd: str,
    cmd_end: int,
    *,
    in_text_mode: bool,
    out: list[str],
) -> tuple[str, int]:
    """Rewrite one LaTeXML text-artifact control word, TeX skip, or environment in math."""
    if cmd in _NOOP_MATH_COMMANDS:
        next_pos = _consume_control_word_tail(latex, cmd_end)
        needs_space = (
            _ends_with_control_word(out)
            and next_pos < len(latex)
            and latex[next_pos].isascii()
            and (latex[next_pos].isalpha() or latex[next_pos] == "@")
        )
        return (" " if needs_space else ""), next_pos
    if cmd in _SKIP_COMMANDS:
        return _normalize_skip_command(latex, cmd, cmd_end, out)
    if cmd == r"\left" and not in_text_mode:
        cases = _try_normalize_left_tabular_cases(latex, cmd_end)
        return cases if cases is not None else (cmd, cmd_end)
    if cmd == r"\begin":
        group = _read_braced_group(latex, cmd_end)
        if group is None:
            return cmd, cmd_end
        env_name, next_pos = group
        stripped_env = env_name.strip()
        if stripped_env in _MATH_TABULAR_ENVS and not in_text_mode:
            parsed = _parse_tabular_env(latex, next_pos, env_name=stripped_env)
            if parsed is not None:
                opt_pos, colspec, _, body, after_end = parsed
                converted = _normalize_tabular_body(body, is_cases=False)
                return f"\\begin{{array}}{opt_pos}{{{colspec}}}{converted}\\end{{array}}", after_end
        if stripped_env in _OPT_ARG_MATH_ENVS:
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
    """Normalize LaTeXML text-expansion, TeX skip, tabular, and empty-option math artifacts."""
    has_text_trigger = (
        r"\text" in latex or r"\lx@" in latex
    ) and _MATH_NORMALIZE_TRIGGER_RE.search(latex) is not None
    has_env_trigger = r"\begin" in latex and (
        ("[" in latex and _EMPTY_OPT_ENV_TRIGGER_RE.search(latex) is not None)
        or ("tabular" in latex and _TABULAR_TRIGGER_RE.search(latex) is not None)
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
