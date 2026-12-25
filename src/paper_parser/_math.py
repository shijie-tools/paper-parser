"""Extract, normalize, and render LaTeX math from LaTeXML `<math>` elements."""

import colorsys
import math
import re
from typing import Literal

from lxml.html import HtmlElement

from paper_parser._dom import _STRIP_TAGS, Node, _iter_children, _tag_name
from paper_parser._text import is_escaped, normalize_inline_ws

_TEX_ENCODING_RE = re.compile(r"tex", re.IGNORECASE)
_LEADING_DISPLAYSTYLE_RE = re.compile(r"^(?:\\displaystyle\b\s*)+")
_DOUBLE_DOLLAR_RE = re.compile(r"\$\$")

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
# LaTeX `xcolor` commands accepting an optional `[model]` color specification that KaTeX rejects
# (e.g. `\color[rgb]{0.4,0.55,0.4}` in arXiv 2603.04892 #S5.T1, #S5.T3, #S5.T4).
_COLOR_MODEL_COMMANDS = frozenset(
    {r"\color", r"\textcolor", r"\mathcolor", r"\colorbox", r"\fcolorbox"}
)
_COLOR_MODEL_TRIGGER_RE = re.compile(
    r"\\(?:color|textcolor|mathcolor|colorbox|fcolorbox)(?![A-Za-z@])"
)
_HTML_HEX_COLOR_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")
# Non-math TeX/LaTeX page-color and line/page-break layout primitives leaked by LaTeXML into math
# `alttext` (e.g. `\pagecolor{rosewater}` and `\penalty\ ` in arXiv 2212.02437 #algorithm1, #S6.T4,
# #S6.SS1.SSS0.Px5.p1.1; `\penalty\ ` in 2512.17369v3 #S1.E6, #S2.E9).
_LAYOUT_NOOP_COMMANDS = frozenset(
    {
        r"\nopagecolor",
        r"\nobreak",
        r"\leavevmode",
        r"\noindent",
        r"\indent",
        r"\unskip",
        r"\ignorespaces",
    }
)
_OPT_BREAK_COMMANDS = frozenset({r"\linebreak", r"\nolinebreak", r"\pagebreak", r"\nopagebreak"})
_LAYOUT_COMMANDS = frozenset(
    {r"\pagecolor", r"\penalty", *_LAYOUT_NOOP_COMMANDS, *_OPT_BREAK_COMMANDS}
)
_OPT_BREAK_ARG_RE = re.compile(r"[ \t]*\[[ \t]*[0-4][ \t]*\]")
_PENALTY_ARG_RE = re.compile(r"[ \t]*(?:(?:[+-][ \t]*)?\d+(?!\.\d)|\\@M(?![A-Za-z@]))")
_CONTROL_SPACE_RE = re.compile(r"\\(?: |$)")
_LAYOUT_SUBSTR_HINTS = (
    "color",
    "penalty",
    "break",
    "indent",
    "leavevmode",
    "unskip",
    "ignorespaces",
)
_LAYOUT_TRIGGER_RE = re.compile(
    r"\\(?:"
    + "|".join(re.escape(cmd.removeprefix("\\")) for cmd in sorted(_LAYOUT_COMMANDS))
    + r")(?![A-Za-z@])"
)
# Fast-path guard derived from the normalized command tables so they cannot drift apart.
_MATH_NORMALIZE_TRIGGER_RE = re.compile(
    r"\\(?:"
    + "|".join(
        re.escape(cmd.removeprefix("\\"))
        for cmd in (*_TEXT_SYMBOL_COMMANDS, *_MATH_SCRIPT_COMMANDS, *_NOOP_MATH_COMMANDS)
    )
    + r")(?![A-Za-z@])"
)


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


def _needs_control_word_space(out: list[str], latex: str, next_pos: int) -> bool:
    """True when dropping a token between `out` and `latex[next_pos:]` would merge control words."""
    return (
        _ends_with_control_word(out)
        and next_pos < len(latex)
        and latex[next_pos].isascii()
        and (latex[next_pos].isalpha() or latex[next_pos] == "@")
    )


def _last_non_empty_char(out: list[str]) -> str:
    """Return the last character of the last non-empty token in `out`, or empty string."""
    for token in reversed(out):
        if token:
            return token[-1]
    return ""


def _strip_token_spacing(out: list[str], latex: str, end_pos: int) -> tuple[str, int]:
    """Compute replacement space and next index when stripping a token ending at `end_pos`."""
    prev_ch = _last_non_empty_char(out)
    if not prev_ch or prev_ch in (" ", "\t", "\n", "\r", "{", "(", "["):
        ws_match = _TRAILING_HSPACE_RE.match(latex, end_pos)
        return "", (ws_match.end() if ws_match is not None else end_pos)
    return (" " if _needs_control_word_space(out, latex, end_pos) else ""), end_pos


def _normalize_layout_command(
    latex: str, cmd: str, cmd_end: int, out: list[str]
) -> tuple[str, int]:
    """Strip non-math TeX/LaTeX page-color, penalty, and break/paragraph-mode primitives."""
    if cmd == r"\pagecolor":
        opt = _OPT_BRACKETS_RE.match(latex, cmd_end)
        spec_group = _read_braced_group(latex, opt.end() if opt is not None else cmd_end)
        if spec_group is None:
            return cmd, cmd_end
        return _strip_token_spacing(out, latex, spec_group[1])
    if cmd == r"\penalty":
        arg_match = _PENALTY_ARG_RE.match(latex, cmd_end)
        end_pos = arg_match.end() if arg_match is not None else cmd_end
        ctrl_space = _CONTROL_SPACE_RE.match(latex, end_pos)
        if ctrl_space is not None:
            ws_match = _TRAILING_HSPACE_RE.match(latex, ctrl_space.end())
            next_pos = ws_match.end() if ws_match is not None else ctrl_space.end()
            prev_ch = _last_non_empty_char(out)
            next_ch = latex[next_pos] if next_pos < len(latex) else ""
            has_before = bool(prev_ch) and prev_ch not in (" ", "\t", "\n", "\r", "{", "(", "[")
            has_after = bool(next_ch) and next_ch not in (" ", "\t", "\n", "\r", "}", ")", "]")
            return (" " if has_before and has_after else ""), next_pos
        return _strip_token_spacing(out, latex, end_pos)
    if cmd in _OPT_BREAK_COMMANDS:
        opt = _OPT_BREAK_ARG_RE.match(latex, cmd_end)
        return _strip_token_spacing(out, latex, opt.end() if opt is not None else cmd_end)
    end_pos = cmd_end + 2 if latex[cmd_end : cmd_end + 2] == "{}" else cmd_end
    return _strip_token_spacing(out, latex, end_pos)


def _prefix_control_word_space(out: list[str], replacement: str) -> str:
    """Prepend a space to `replacement` when appending it to `out` would merge a control word."""
    if (
        _ends_with_control_word(out)
        and replacement
        and replacement[0].isascii()
        and (replacement[0].isalpha() or replacement[0] == "@")
    ):
        return f" {replacement}"
    return replacement


def _parse_color_floats(spec: str, count: int, upper: float) -> tuple[float, ...] | None:
    """Parse `count` comma-separated finite numbers in `[0, upper]`."""
    parts = spec.split(",")
    if len(parts) != count:
        return None
    values: list[float] = []
    for part in parts:
        try:
            value = float(part.strip())
        except ValueError:
            return None
        if not math.isfinite(value) or value < 0.0 or value > upper:
            return None
        values.append(value)
    return tuple(values)


def _rgb_unit_to_hex(red: float, green: float, blue: float) -> str:
    """Format unit-interval `(r, g, b)` channels as lowercase `#rrggbb`."""
    return (
        f"#{int(red * 255.0 + 0.5):02x}{int(green * 255.0 + 0.5):02x}{int(blue * 255.0 + 0.5):02x}"
    )


def _xcolor_to_hex(model: str, spec: str) -> str | None:
    """Convert a standard LaTeX `xcolor` `(model, spec)` pair to `#rrggbb`, else None."""
    clean_model = model.strip()
    clean_spec = spec.strip()
    if clean_model == "rgb":
        vals = _parse_color_floats(clean_spec, 3, 1.0)
        return _rgb_unit_to_hex(*vals) if vals is not None else None
    if clean_model == "RGB":
        vals = _parse_color_floats(clean_spec, 3, 255.0)
        if vals is None:
            return None
        return f"#{int(vals[0] + 0.5):02x}{int(vals[1] + 0.5):02x}{int(vals[2] + 0.5):02x}"
    if clean_model in ("HTML", "html"):
        match = _HTML_HEX_COLOR_RE.fullmatch(clean_spec)
        return f"#{match.group(1).lower()}" if match is not None else None
    if clean_model == "gray":
        vals = _parse_color_floats(clean_spec, 1, 1.0)
        return _rgb_unit_to_hex(vals[0], vals[0], vals[0]) if vals is not None else None
    if clean_model == "Gray":
        vals = _parse_color_floats(clean_spec, 1, 15.0)
        if vals is None:
            return None
        unit = vals[0] / 15.0
        return _rgb_unit_to_hex(unit, unit, unit)
    if clean_model == "cmyk":
        vals = _parse_color_floats(clean_spec, 4, 1.0)
        if vals is None:
            return None
        cyan, magenta, yellow, black = vals
        scale = 1.0 - black
        return _rgb_unit_to_hex(
            (1.0 - cyan) * scale, (1.0 - magenta) * scale, (1.0 - yellow) * scale
        )
    if clean_model == "cmy":
        vals = _parse_color_floats(clean_spec, 3, 1.0)
        if vals is None:
            return None
        return _rgb_unit_to_hex(1.0 - vals[0], 1.0 - vals[1], 1.0 - vals[2])
    if clean_model == "hsb":
        vals = _parse_color_floats(clean_spec, 3, 1.0)
        return _rgb_unit_to_hex(*colorsys.hsv_to_rgb(*vals)) if vals is not None else None
    if clean_model == "HSB":
        vals = _parse_color_floats(clean_spec, 3, 240.0)
        if vals is None:
            return None
        return _rgb_unit_to_hex(
            *colorsys.hsv_to_rgb(vals[0] / 240.0, vals[1] / 240.0, vals[2] / 240.0)
        )
    return None


def _normalize_color_command(
    latex: str,
    cmd: str,
    cmd_end: int,
    *,
    in_text_mode: bool,
    out: list[str],
) -> tuple[str, int]:
    """Normalize `xcolor` `[model]{spec}` color commands to KaTeX `#rrggbb` or strip safely."""
    if cmd == r"\fcolorbox":
        opt1 = _OPT_BRACKETS_RE.match(latex, cmd_end)
        border_group = _read_braced_group(latex, opt1.end() if opt1 is not None else cmd_end)
        if border_group is None:
            return cmd, cmd_end
        opt2 = _OPT_BRACKETS_RE.match(latex, border_group[1])
        if opt1 is None and opt2 is None:
            return cmd, cmd_end
        bg_group = _read_braced_group(latex, opt2.end() if opt2 is not None else border_group[1])
        if bg_group is None:
            return cmd, cmd_end
        body_group = _read_braced_group(latex, bg_group[1])
        if body_group is None:
            return cmd, cmd_end
        norm_body = _normalize_math_latex(body_group[0], text_mode=True)
        border_color = (
            _xcolor_to_hex(opt1.group(1), border_group[0]) if opt1 is not None else border_group[0]
        )
        bg_model = opt2.group(1) if opt2 is not None else (opt1.group(1) if opt1 else None)
        bg_color = _xcolor_to_hex(bg_model, bg_group[0]) if bg_model is not None else bg_group[0]
        if border_color is not None and bg_color is not None:
            return f"\\fcolorbox{{{border_color}}}{{{bg_color}}}{{{norm_body}}}", body_group[1]
        return _prefix_control_word_space(out, norm_body), body_group[1]

    opt = _OPT_BRACKETS_RE.match(latex, cmd_end)
    if opt is None:
        return cmd, cmd_end
    spec_group = _read_braced_group(latex, opt.end())
    if spec_group is None:
        return cmd, cmd_end
    hex_color = _xcolor_to_hex(opt.group(1), spec_group[0])
    if cmd == r"\color":
        if hex_color is not None:
            return f"\\color{{{hex_color}}}", spec_group[1]
        return _strip_token_spacing(out, latex, spec_group[1])

    body_group = _read_braced_group(latex, spec_group[1])
    if body_group is None:
        return cmd, cmd_end
    norm_body = _normalize_math_latex(
        body_group[0], text_mode=True if cmd == r"\colorbox" else in_text_mode
    )
    if hex_color is not None:
        target_cmd = r"\textcolor" if cmd == r"\mathcolor" else cmd
        return f"{target_cmd}{{{hex_color}}}{{{norm_body}}}", body_group[1]
    return _prefix_control_word_space(out, norm_body), body_group[1]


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
    return (" " if _needs_control_word_space(out, latex, next_pos) else ""), next_pos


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


def _normalize_begin_env(
    latex: str, cmd: str, cmd_end: int, *, in_text_mode: bool
) -> tuple[str, int]:
    """Rewrite math-mode `tabular*`/`tabularx` environments and strip empty `[]` options."""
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


def _normalize_control_word(
    latex: str,
    cmd: str,
    cmd_end: int,
    *,
    in_text_mode: bool,
    out: list[str],
) -> tuple[str, int]:
    """Rewrite one LaTeXML text-artifact control word, TeX skip, color, or environment in math."""
    if cmd in _NOOP_MATH_COMMANDS:
        next_pos = _consume_control_word_tail(latex, cmd_end)
        return (" " if _needs_control_word_space(out, latex, next_pos) else ""), next_pos
    if cmd in _SKIP_COMMANDS:
        return _normalize_skip_command(latex, cmd, cmd_end, out)
    if cmd in _COLOR_MODEL_COMMANDS:
        return _normalize_color_command(latex, cmd, cmd_end, in_text_mode=in_text_mode, out=out)
    if cmd in _LAYOUT_COMMANDS:
        return _normalize_layout_command(latex, cmd, cmd_end, out)
    if cmd == r"\left" and not in_text_mode:
        cases = _try_normalize_left_tabular_cases(latex, cmd_end)
        return cases if cases is not None else (cmd, cmd_end)
    if cmd == r"\begin":
        return _normalize_begin_env(latex, cmd, cmd_end, in_text_mode=in_text_mode)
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
    has_color_trigger = (
        "[" in latex and "color" in latex and _COLOR_MODEL_TRIGGER_RE.search(latex) is not None
    )
    has_layout_trigger = (
        "\\" in latex
        and any(hint in latex for hint in _LAYOUT_SUBSTR_HINTS)
        and _LAYOUT_TRIGGER_RE.search(latex) is not None
    )
    if not (
        has_text_trigger
        or has_env_trigger
        or has_skip_trigger
        or has_color_trigger
        or has_layout_trigger
    ):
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
