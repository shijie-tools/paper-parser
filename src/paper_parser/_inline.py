"""Render inline content as Markdown: emphasis, code, links, math, SVG, scripts and captions."""

import colorsys
import math
import re
from functools import lru_cache
from typing import NamedTuple
from urllib.parse import urlsplit

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SCRIPT_CLASSES,
    _SKIP_MATH_AND_SVG,
    Node,
    _find_first_tag,
    _has_class,
    _has_whitespace_or_control_chars,
    _is_script,
    _iter_children,
    _normalize_http_base_url,
    _parse_classes,
    _tag_classes,
    _tag_name,
)
from paper_parser._equations import render_math
from paper_parser._footnotes import NOTE_LABEL_ATTR, _is_note, _render_ltx_note
from paper_parser._images import _render_image, _render_image_object
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._text import (
    EMPH_CLOSE,
    EMPH_OPEN,
    LINE_BREAK,
    MARK_CLOSE,
    MARK_OPEN,
    STRIKE_DELIM,
    _escape_emphasis_chars,
    _escape_link_label,
    _find_closing_backticks,
    inline_code_ticks,
    is_escaped,
    join_inline,
    normalize_inline_ws,
    normalize_prose,
    resolve_emphasis,
)

_LTX_TAG_CLASS_RE = re.compile(r"^ltx_tag")
# `ltx_tag_*` classes that belong to inner notes, list items, or bibliography entries rather than
# caption labels (so an unnumbered caption holding a footnote never grabs `ltx_tag_note`).
_NON_CAPTION_TAG_CLASSES = frozenset({"ltx_tag_note", "ltx_tag_item", "ltx_tag_bibitem"})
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
# Whitespace and line breaks LaTeXML inserts inside rendered `\url{}` / `hyperref` anchor text.
_URL_BREAK_WS_RE = re.compile(rf"[\s{LINE_BREAK}]+")
# HTML and LaTeXML strikethrough markup: `<del>`, `<s>`, `<strike>`, ulem `\sout`
# (`ltx_ulem_sout`, arXiv 1905.11006v2 #S4.F3), and soul `\st` (`ltx_soul_st`).
_STRIKETHROUGH_TAGS = frozenset({"del", "s", "strike"})
_STRIKETHROUGH_CLASSES = frozenset({"ltx_ulem_sout", "ltx_soul_st"})
# HTML and LaTeXML underline markup: `<u>`, `\underline` (`ltx_underline`, arXiv 1905.11006v2
# #S4.T3, 2112.12750v1, 2402.19173v1, 2506.13124v1), ulem underline variants, and soul `\ul`.
_UNDERLINE_TAGS = frozenset({"u"})
_UNDERLINE_CLASSES = frozenset(
    {
        "ltx_underline",
        "ltx_ulem_uline",
        "ltx_ulem_uuline",
        "ltx_ulem_uwave",
        "ltx_ulem_dashuline",
        "ltx_ulem_dotuline",
        "ltx_soul_ul",
    }
)
_EMPHASIS_TAGS = frozenset({"strong", "b", "em", "i"})
# Inline phrasing elements eligible for CSS background-color semantic highlights (explicitly
# excluding table cells/rows and block wrappers so zebra-striping and box fills stay plain).
_INLINE_HIGHLIGHT_TAGS = frozenset(
    {
        "span",
        "strong",
        "b",
        "em",
        "i",
        "u",
        "del",
        "s",
        "strike",
        "a",
        "code",
        "cite",
        "q",
        "small",
        "abbr",
        "mark",
    }
)
_HIGHLIGHT_CLASSES = frozenset({"ltx_soul_hl"})
_SPECIAL_INLINE_TAGS = frozenset({"svg", "sup", "sub", "img", "object"})
_DECORATION_TAGS = _STRIKETHROUGH_TAGS | _UNDERLINE_TAGS | {"mark"}
_DECORATION_CLASSES = _STRIKETHROUGH_CLASSES | _UNDERLINE_CLASSES | _HIGHLIGHT_CLASSES
_INLINE_WRAP_TAGS = frozenset({"strong", "b", "em", "i", "a"})
_NON_PASSTHROUGH_INLINE_TAGS = (
    _SPECIAL_INLINE_TAGS | _DECORATION_TAGS | _INLINE_WRAP_TAGS | {"code"}
)

_ICLS_NOTE = 1
_ICLS_NOTE_TYPE = 2
_ICLS_SCRIPT = 4
_ICLS_DECOR = 8
_ICLS_CODE = 16
_ICLS_FONT = 32
_IMPORTANT_RE = re.compile(r"\s*!important\s*$", re.IGNORECASE)
_HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_FUNC_COLOR_RE = re.compile(r"^(rgba?|hsla?)\(([^()]+)\)$", re.IGNORECASE)
# Minimum alpha-weighted RGB chroma (`(max - min) * alpha`) for a background color to count as a
# semantic highlight rather than neutral white/gray/black shading (e.g. `#FFFF00` = 255 in arXiv
# 1904.09324v2, `#BFFF00` = 255 in 2104.08771v2, `#FADC78` = 130 in 2409.00921v1, `red!10` = 25).
_MIN_HIGHLIGHT_CHROMA = 16.0
# Standard CSS named colors (chromatic highlights plus neutral grays/white/black, which map to
# zero chroma and are filtered numerically by `_MIN_HIGHLIGHT_CHROMA`).
_CSS_NAMED_COLORS: dict[str, tuple[int, int, int]] = {
    "aliceblue": (240, 248, 255),
    "aqua": (0, 255, 255),
    "aquamarine": (127, 255, 212),
    "azure": (240, 255, 255),
    "beige": (245, 245, 220),
    "bisque": (255, 228, 196),
    "black": (0, 0, 0),
    "blue": (0, 0, 255),
    "brown": (165, 42, 42),
    "burlywood": (222, 184, 135),
    "cadetblue": (95, 158, 160),
    "chartreuse": (127, 255, 0),
    "chocolate": (210, 105, 30),
    "coral": (255, 127, 80),
    "cornflowerblue": (100, 149, 237),
    "crimson": (220, 20, 60),
    "cyan": (0, 255, 255),
    "darkblue": (0, 0, 139),
    "darkcyan": (0, 139, 139),
    "darkgray": (169, 169, 169),
    "darkgreen": (0, 100, 0),
    "darkgrey": (169, 169, 169),
    "darkkhaki": (189, 183, 107),
    "darkmagenta": (139, 0, 139),
    "darkolivegreen": (85, 107, 47),
    "darkorange": (255, 140, 0),
    "darkred": (139, 0, 0),
    "darkturquoise": (0, 206, 209),
    "darkviolet": (148, 0, 211),
    "deeppink": (255, 20, 147),
    "deepskyblue": (0, 191, 255),
    "dimgray": (105, 105, 105),
    "dimgrey": (105, 105, 105),
    "dodgerblue": (30, 144, 255),
    "firebrick": (178, 34, 34),
    "forestgreen": (34, 139, 34),
    "fuchsia": (255, 0, 255),
    "gainsboro": (220, 220, 220),
    "ghostwhite": (248, 248, 255),
    "gold": (255, 215, 0),
    "goldenrod": (218, 165, 32),
    "gray": (128, 128, 128),
    "green": (0, 128, 0),
    "greenyellow": (173, 255, 47),
    "grey": (128, 128, 128),
    "honeydew": (240, 255, 240),
    "hotpink": (255, 105, 180),
    "indianred": (205, 92, 92),
    "indigo": (75, 0, 130),
    "ivory": (255, 255, 240),
    "khaki": (240, 230, 140),
    "lavender": (230, 230, 250),
    "lemonchiffon": (255, 250, 205),
    "lightblue": (173, 216, 230),
    "lightcoral": (240, 128, 128),
    "lightcyan": (224, 255, 255),
    "lightgray": (211, 211, 211),
    "lightgreen": (144, 238, 144),
    "lightgrey": (211, 211, 211),
    "lightpink": (255, 182, 193),
    "lightsalmon": (255, 160, 122),
    "lightskyblue": (135, 206, 250),
    "lightyellow": (255, 255, 224),
    "lime": (0, 255, 0),
    "limegreen": (50, 205, 50),
    "magenta": (255, 0, 255),
    "maroon": (128, 0, 0),
    "mediumseagreen": (60, 179, 113),
    "mediumpurple": (147, 112, 219),
    "mintcream": (245, 255, 250),
    "mistyrose": (255, 228, 225),
    "moccasin": (255, 228, 181),
    "navy": (0, 0, 128),
    "olive": (128, 128, 0),
    "orange": (255, 165, 0),
    "orangered": (255, 69, 0),
    "orchid": (218, 112, 214),
    "palegoldenrod": (238, 232, 170),
    "palegreen": (152, 251, 152),
    "paleturquoise": (175, 238, 238),
    "palevioletred": (219, 112, 147),
    "papayawhip": (255, 239, 213),
    "peachpuff": (255, 218, 185),
    "peru": (205, 133, 63),
    "pink": (255, 192, 203),
    "plum": (221, 160, 221),
    "purple": (128, 0, 128),
    "red": (255, 0, 0),
    "rosybrown": (188, 143, 143),
    "royalblue": (65, 105, 225),
    "salmon": (250, 128, 114),
    "sandybrown": (244, 164, 96),
    "seagreen": (46, 139, 87),
    "sienna": (160, 82, 45),
    "silver": (192, 192, 192),
    "skyblue": (135, 206, 235),
    "slateblue": (106, 90, 205),
    "snow": (255, 250, 250),
    "springgreen": (0, 255, 127),
    "steelblue": (70, 130, 180),
    "tan": (210, 180, 140),
    "teal": (0, 128, 128),
    "thistle": (216, 191, 216),
    "tomato": (255, 99, 71),
    "turquoise": (64, 224, 208),
    "violet": (238, 130, 238),
    "wheat": (245, 222, 179),
    "white": (255, 255, 255),
    "whitesmoke": (245, 245, 245),
    "yellow": (255, 255, 0),
    "yellowgreen": (154, 205, 50),
}


def _has_inline_style_decoration(style: str | None) -> bool:
    """Fast substring check for CSS declarations carrying underline, strikethrough, or bg color."""
    if not style:
        return False
    low = style.lower()
    return "bg-color" in low or "background" in low or "decoration" in low


def _parse_style_declarations(style: str | None) -> dict[str, str]:
    """Parse inline CSS `prop: val; ...` into lowercased property names (last value wins)."""
    if not style:
        return {}
    decls: dict[str, str] = {}
    for item in style.split(";"):
        prop, sep, val = item.partition(":")
        if not sep:
            continue
        key = prop.strip().lower()
        value = val.strip()
        if key and value:
            decls[key] = value
    return decls


def _parse_rgb_channel(token: str) -> int | None:
    try:
        val = float(token[:-1]) * 2.55 if token.endswith("%") else float(token)
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return max(0, min(255, round(val)))


def _parse_alpha_channel(token: str) -> float | None:
    try:
        val = float(token[:-1]) / 100.0 if token.endswith("%") else float(token)
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return max(0.0, min(1.0, val))


def _parse_func_color_args(raw_args: str) -> tuple[list[str], str | None] | None:
    if "," in raw_args:
        parts = [p.strip() for p in raw_args.split(",")]
        if len(parts) == 3:
            return parts, None
        if len(parts) == 4:
            return parts[:3], parts[3]
        return None
    main, sep, alpha = raw_args.partition("/")
    parts = main.split()
    if len(parts) != 3:
        return None
    return parts, (alpha.strip() if sep else None)


def _parse_func_color(func: str, raw_args: str) -> tuple[int, int, int, float] | None:
    parsed = _parse_func_color_args(raw_args)
    if parsed is None:
        return None
    channels, alpha_tok = parsed
    alpha = 1.0 if alpha_tok is None else _parse_alpha_channel(alpha_tok)
    if alpha is None:
        return None
    if func in ("rgb", "rgba"):
        rgb = [_parse_rgb_channel(tok) for tok in channels]
        if any(c is None for c in rgb):
            return None
        r, g, b = (c for c in rgb if c is not None)
        return r, g, b, alpha
    if not (channels[1].endswith("%") and channels[2].endswith("%")):
        return None
    try:
        hue_tok = channels[0].lower().removesuffix("deg")
        raw_h = float(hue_tok)
        raw_s = float(channels[1][:-1])
        raw_l = float(channels[2][:-1])
    except ValueError:
        return None
    if not (math.isfinite(raw_h) and math.isfinite(raw_s) and math.isfinite(raw_l)):
        return None
    h = (raw_h % 360.0) / 360.0
    s = max(0.0, min(1.0, raw_s / 100.0))
    lightness = max(0.0, min(1.0, raw_l / 100.0))
    rf, gf, bf = colorsys.hls_to_rgb(h, lightness, s)
    return round(rf * 255), round(gf * 255), round(bf * 255), alpha


def _parse_css_color(token: str) -> tuple[int, int, int, float] | None:
    cleaned = token.strip()
    if not cleaned:
        return None
    if (hex_match := _HEX_COLOR_RE.match(cleaned)) is not None:
        digits = hex_match.group(1)
        if len(digits) in (3, 4):
            r = int(digits[0] * 2, 16)
            g = int(digits[1] * 2, 16)
            b = int(digits[2] * 2, 16)
            a = int(digits[3] * 2, 16) / 255.0 if len(digits) == 4 else 1.0
            return r, g, b, a
        r = int(digits[0:2], 16)
        g = int(digits[2:4], 16)
        b = int(digits[4:6], 16)
        a = int(digits[6:8], 16) / 255.0 if len(digits) == 8 else 1.0
        return r, g, b, a
    if (named := _CSS_NAMED_COLORS.get(cleaned.lower())) is not None:
        return named[0], named[1], named[2], 1.0
    if (func_match := _FUNC_COLOR_RE.match(cleaned)) is not None:
        return _parse_func_color(func_match.group(1).lower(), func_match.group(2))
    return None


def _split_css_tokens(value: str) -> list[str]:
    """Split a CSS shorthand property on whitespace while keeping `fn(...)` intact."""
    tokens: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in value:
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")" and depth > 0:
            depth -= 1
            buf.append(ch)
        elif ch.isspace() and depth == 0:
            if buf:
                tokens.append("".join(buf))
                buf.clear()
        else:
            buf.append(ch)
    if buf:
        tokens.append("".join(buf))
    return tokens


def _extract_highlight_color_key(style: str | None) -> str | None:
    """Return a canonical highlight key for a semantic inline background color, else None."""
    if not style:
        return None
    low = style.lower()
    if "bg-color" not in low and "background" not in low:
        return None
    decls = _parse_style_declarations(style)
    rgba: tuple[int, int, int, float] | None = None
    if (raw := decls.get("--ltx-bg-color")) or (raw := decls.get("background-color")):
        rgba = _parse_css_color(_IMPORTANT_RE.sub("", raw))
    elif raw := decls.get("background"):
        for token in _split_css_tokens(_IMPORTANT_RE.sub("", raw)):
            if (parsed := _parse_css_color(token)) is not None:
                rgba = parsed
                break
    if rgba is None:
        return None
    r, g, b, alpha = rgba
    if (max(r, g, b) - min(r, g, b)) * alpha < _MIN_HIGHLIGHT_CHROMA:
        return None
    return f"rgba({r},{g},{b},{round(alpha, 3)})"


def _highlight_key(name: str, classes: frozenset[str], style: str | None) -> str | None:
    if "ltx_rule" in classes:
        return None
    if name == "mark":
        return _extract_highlight_color_key(style) or "mark"
    if classes & _HIGHLIGHT_CLASSES:
        return _extract_highlight_color_key(style) or "hl"
    if name in _INLINE_HIGHLIGHT_TAGS:
        return _extract_highlight_color_key(style)
    return None


def _text_decoration_tokens(style: str | None) -> frozenset[str]:
    if not style or "decoration" not in style.lower():
        return frozenset()
    decls = _parse_style_declarations(style)
    tokens: set[str] = set()
    for prop in ("text-decoration", "text-decoration-line"):
        if val := decls.get(prop):
            tokens.update(val.lower().split())
    return frozenset(tokens)


def _is_strikethrough(
    name: str, classes: frozenset[str], decoration_tokens: frozenset[str] = frozenset()
) -> bool:
    return (
        name in _STRIKETHROUGH_TAGS
        or bool(classes & _STRIKETHROUGH_CLASSES)
        or "line-through" in decoration_tokens
    )


def _is_underline(
    name: str, classes: frozenset[str], decoration_tokens: frozenset[str] = frozenset()
) -> bool:
    return (
        name in _UNDERLINE_TAGS
        or bool(classes & _UNDERLINE_CLASSES)
        or "underline" in decoration_tokens
    )


def _render_special_inline(
    node: HtmlElement,
    name: str,
    classes: frozenset[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None,
) -> str | None:
    """Render inline elements with dedicated handling; None means render children as text."""
    if name == "svg":
        return render_inline_svg(node, figure_collector=figure_collector)
    if "ltx_note" in classes:
        return _render_ltx_note(node, base_url=base_url, render_inline=_render_inline)
    if "ltx_note_type" in classes:
        return ""
    if name in ("sup", "sub") and (classes & _SCRIPT_CLASSES):
        return _render_script(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            internal_ref_ids=internal_ref_ids,
        )
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    return None


def _render_script(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render a superscript or subscript in text as `<sup>` / `<sub>` around its plain content.

    Emphasis inside is dropped: LaTeXML italicises symbols there ("SoA.<sup>†</sup>", arXiv
    2401.11627v2), and `*` markers next to a word do not open emphasis ("Model*(128)*"). `*` and
    `_` in its text outside math are escaped.
    """
    name = _tag_name(node)
    inner = join_inline(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            emphasis=False,
            escape_emphasis=True,
            internal_ref_ids=internal_ref_ids,
        )
        for child in _iter_children(node)
    )
    text = normalize_inline_ws(inner)
    return f"<{name}>{text}</{name}>" if text else ""


def _wrap_emphasis(inner: str, marker: str) -> str:
    """Wrap inner in a Markdown emphasis marker, leaving its outer whitespace and breaks outside.

    Markers carry internal noncharacter sentinels (`EMPH_OPEN`/`EMPH_CLOSE`) so `resolve_emphasis`
    can repair CommonMark §6.2 flanking failures once sibling text is joined (e.g.
    `<span class="ltx_font_italic">latent-</span>GLAT` in arXiv 2204.02030 -> `*latent*-GLAT`).
    """
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{EMPH_OPEN}{marker}{EMPH_OPEN}{core}{EMPH_CLOSE}{marker}{EMPH_CLOSE}{trail}"


def _wrap_strikethrough(inner: str) -> str:
    """Wrap inner in sentinel-marked strikethrough delimiters, keeping outer whitespace outside."""
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{STRIKE_DELIM}{core}{STRIKE_DELIM}{trail}"


def _wrap_html_tag(inner: str, tag: str) -> str:
    """Wrap inner in `<tag>...</tag>`, keeping outer whitespace and breaks outside."""
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}<{tag}>{core}</{tag}>{trail}"


def _wrap_mark(inner: str, key: str) -> str:
    """Wrap inner in sentinel-marked highlight delimiters, keeping outer whitespace outside."""
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{MARK_OPEN}{key}{MARK_OPEN}{core}{MARK_CLOSE}{key}{MARK_CLOSE}{trail}"


def _apply_inline_decorations(
    inner: str,
    *,
    strike: bool,
    underline: bool,
    highlight_key: str | None = None,
) -> str:
    """Wrap `inner` in active underline (`<u>`), strikethrough (`~~`), and highlight (`<mark>`)."""
    if underline:
        inner = _wrap_html_tag(inner, "u")
    if strike:
        inner = _wrap_strikethrough(inner)
    if highlight_key is not None:
        inner = _wrap_mark(inner, highlight_key)
    return inner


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


def _is_code_span(name: str, classes: frozenset[str], *, font_spans: bool, in_code: bool) -> bool:
    if in_code:
        return False
    return name == "code" or (
        font_spans
        and name == "span"
        and ("ltx_font_typewriter" in classes or "ltx_lstlisting" in classes)
    )


def _render_code_span(
    node: HtmlElement,
    *,
    is_typewriter: bool,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render `<code>` or a LaTeXML typewriter span, keeping notes after and scripts outside.

    LaTeXML puts `<sup>` and `<sub>` inside typewriter spans (e.g. `rf+sa-CNN<sup>∗</sup>(Simul.)`
    in arXiv 2406.07843v3, #S4.T2.2.4.1.1); inside backticks those tags would read as literal text,
    so code closes before each script and reopens after it.
    """
    runs: list[tuple[bool, list[str]]] = []
    code_buf: list[str] = []
    notes_out: list[str] = []
    has_script = False
    has_math = False

    def _flush_code() -> None:
        if code_buf:
            runs.append((False, code_buf.copy()))
            code_buf.clear()

    for child in _iter_children(node):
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
                    internal_ref_ids=internal_ref_ids,
                )
            )
        elif _is_script(child):
            script = _render_script(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
            if script:
                _flush_code()
                has_script = True
                runs.append((True, [script]))
        else:
            if (
                is_typewriter
                and not has_math
                and isinstance(child, HtmlElement)
                and (_tag_name(child) == "math" or _find_first_tag(child, "math") is not None)
            ):
                has_math = True
            code_buf.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    font_spans=False,
                    emphasis=False,
                    escape_emphasis=False,
                    in_code=True,
                )
            )
    _flush_code()
    after = "".join(notes_out)

    # LaTeXML's typewriter text; with a <math> element in it, code would show the TeX raw.
    if is_typewriter and has_math:
        return join_inline(part for _, parts in runs for part in parts) + after
    if not has_script:
        return _inline_code("".join(part for _, parts in runs for part in parts)) + after
    rendered = "".join(
        parts[0] if is_script else _render_code_piece("".join(parts)) for is_script, parts in runs
    ).strip()
    return rendered + after


def _urls_match(candidate: str, href: str) -> bool:
    try:
        pa = urlsplit(candidate)
        pb = urlsplit(href)
    except ValueError:
        return False
    return (
        pa.scheme.lower() == pb.scheme.lower()
        and pa.netloc.lower() == pb.netloc.lower()
        and pa.path.rstrip("/") == pb.path.rstrip("/")
        and pa.query == pb.query
        and pa.fragment == pb.fragment
    )


def _strip_single_code_span(text: str) -> str | None:
    if not text.startswith("`"):
        return None
    fence_len = len(text) - len(text.lstrip("`"))
    if _find_closing_backticks(text, fence_len, fence_len) != len(text):
        return None
    body = text[fence_len:-fence_len]
    if len(body) >= 2 and body.startswith(" ") and body.endswith(" ") and body.strip():
        body = body[1:-1]
    return body


def _render_link_text(
    node: HtmlElement,
    classes: frozenset[str],
    inner: str,
    *,
    internal_ref_ids: frozenset[str] | None,
    in_code: bool,
) -> str:
    """Render `<a>` as plain text (repairing split `http(s)` URLs) or an internal `#id` link."""
    stripped = inner.strip()
    if not stripped:
        return ""
    raw_href = node.get("href")
    if not raw_href:
        return stripped
    cleaned_href = raw_href.strip()
    if not cleaned_href:
        return stripped
    if (
        internal_ref_ids is not None
        and not in_code
        and "ltx_ref" in classes
        and cleaned_href.startswith("#")
    ):
        target_id = cleaned_href[1:]
        if (
            target_id
            and not _has_whitespace_or_control_chars(target_id)
            and target_id in internal_ref_ids
            and not any(NOTE_LABEL_ATTR in el.attrib for el in node.iter() if el is not node)
        ):
            edges = _EMPHASIS_EDGES_RE.match(stripped)
            if edges is None or not edges.group(2):
                return stripped
            lead, core, trail = edges.groups()
            label = _escape_link_label(resolve_emphasis(core))
            safe_target = target_id.replace("\\", "%5C").replace("(", "%28").replace(")", "%29")
            return f"{lead.strip()}[{label}](#{safe_target}){trail.strip()}"
        return stripped
    if stripped == cleaned_href or cleaned_href[0] not in ("h", "H"):
        return stripped
    href = _normalize_http_base_url(cleaned_href)
    if href is None:
        return stripped
    code_body = _strip_single_code_span(stripped)
    target = code_body if code_body is not None else stripped
    if "." not in target and ":" not in target:
        return stripped
    collapsed = _URL_BREAK_WS_RE.sub("", target)
    matches = _urls_match(collapsed, href) or (
        bool(_URL_BREAK_WS_RE.search(target))
        and _urls_match(f"{urlsplit(href).scheme}://{collapsed}", href)
    )
    if matches:
        return _inline_code(href) if code_body is not None else href
    return stripped


def _wrap_inline_text(
    node: HtmlElement,
    name: str,
    classes: frozenset[str],
    inner: str,
    *,
    emphasis: bool,
    internal_ref_ids: frozenset[str] | None,
    in_code: bool,
) -> str:
    """Apply Markdown emphasis / link-text formatting to rendered children."""
    if name in ("strong", "b"):
        return _wrap_emphasis(inner, "**") if emphasis else inner
    if name in ("em", "i"):
        return _wrap_emphasis(inner, "*") if emphasis else inner
    if name == "a":
        return _render_link_text(
            node,
            classes,
            inner,
            internal_ref_ids=internal_ref_ids,
            in_code=in_code,
        )
    return inner


class _Font(NamedTuple):
    bold: bool = False
    italic: bool = False


_FONT_CLASSES = frozenset(
    {"ltx_font_bold", "ltx_font_medium", "ltx_font_italic", "ltx_font_upright"}
)


def _font_within(classes: frozenset[str], outer: _Font) -> _Font:
    return _Font(
        bold=("ltx_font_bold" in classes or outer.bold) and "ltx_font_medium" not in classes,
        italic=("ltx_font_italic" in classes or outer.italic) and "ltx_font_upright" not in classes,
    )


def _merge_font_runs(runs: list[tuple[str, _Font]]) -> list[tuple[str, _Font]]:
    merged: list[tuple[str, _Font]] = []
    for text, run_font in runs:
        if merged and merged[-1][1] == run_font:
            merged[-1] = (join_inline((merged[-1][0], text)), run_font)
        else:
            merged.append((text, run_font))
    return merged


def _child_font_state(name: str, classes: frozenset[str], outer: _Font) -> tuple[bool, bool, _Font]:
    """Return `(can_descend, explicit_font, inner_font)` for a child inside `_font_runs`."""
    if name in ("strong", "b"):
        return True, True, _font_within(classes, outer._replace(bold=True))
    if name in ("em", "i"):
        return True, True, _font_within(classes, outer._replace(italic=True))
    if (
        name == "span"
        and "ltx_note" not in classes
        and "ltx_note_type" not in classes
        and not _is_code_span("span", classes, font_spans=True, in_code=False)
    ):
        has_font = bool(classes & _FONT_CLASSES)
        return True, has_font, (_font_within(classes, outer) if has_font else outer)
    return False, False, outer


def _font_runs(
    node: HtmlElement,
    font: _Font,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    escape_emphasis: bool = False,
    in_strikethrough: bool = False,
    in_underline: bool = False,
    in_highlight: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> list[tuple[str, _Font]]:
    runs: list[tuple[str, _Font]] = []
    for child in _iter_children(node):
        if isinstance(child, HtmlElement):
            child_name = _tag_name(child)
            child_classes = _tag_classes(child)
            can_descend, explicit_font, inner_font = _child_font_state(
                child_name, child_classes, font
            )
            if can_descend:
                child_style = child.get("style")
                decor_tokens = _text_decoration_tokens(child_style)
                child_strike = not in_strikethrough and _is_strikethrough(
                    child_name, child_classes, decor_tokens
                )
                child_underline = not in_underline and _is_underline(
                    child_name, child_classes, decor_tokens
                )
                child_highlight = (
                    None if in_highlight else _highlight_key(child_name, child_classes, child_style)
                )
                if child_strike or child_underline or child_highlight is not None:
                    inner_runs = _merge_font_runs(
                        _font_runs(
                            child,
                            inner_font,
                            base_url=base_url,
                            figure_collector=figure_collector,
                            escape_emphasis=escape_emphasis,
                            in_strikethrough=in_strikethrough or child_strike,
                            in_underline=in_underline or child_underline,
                            in_highlight=in_highlight or child_highlight is not None,
                            internal_ref_ids=internal_ref_ids,
                        )
                    )
                    non_empty_fonts = [rf for txt, rf in inner_runs if txt.strip()]
                    base_font = _Font(
                        bold=(
                            font.bold
                            and bool(non_empty_fonts)
                            and all(rf.bold for rf in non_empty_fonts)
                        ),
                        italic=(
                            font.italic
                            and bool(non_empty_fonts)
                            and all(rf.italic for rf in non_empty_fonts)
                        ),
                    )
                    wrapped = _apply_inline_decorations(
                        _nest_emphasis(inner_runs, base_font),
                        strike=child_strike,
                        underline=child_underline,
                        highlight_key=child_highlight,
                    )
                    runs.append((wrapped, base_font))
                    continue
                if explicit_font or len(child) > 0:
                    runs.extend(
                        _font_runs(
                            child,
                            inner_font,
                            base_url=base_url,
                            figure_collector=figure_collector,
                            escape_emphasis=escape_emphasis,
                            in_strikethrough=in_strikethrough,
                            in_underline=in_underline,
                            in_highlight=in_highlight,
                            internal_ref_ids=internal_ref_ids,
                        )
                    )
                    continue
        # A superscript keeps no emphasis, so it sits outside the markers:
        # "**Ben Batten**<sup>∗</sup>" (arXiv 2401.11627v2, #p2.1).
        run_font = _Font() if _is_script(child) else font
        rendered = _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis or run_font.bold or run_font.italic,
            in_strikethrough=in_strikethrough,
            in_underline=in_underline,
            in_highlight=in_highlight,
            internal_ref_ids=internal_ref_ids,
        )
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
    return join_inline(parts)


def _render_font_span(
    node: HtmlElement,
    classes: frozenset[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    escape_emphasis: bool = False,
    in_strikethrough: bool = False,
    in_underline: bool = False,
    in_highlight: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render a LaTeXML bold/italic span (\\textbf, \\textit) as Markdown emphasis.

    Spans nest, and an inner \\textmd or \\textup span switches bold or italic back off
    ("**38.3** (+5.6)", arXiv 2112.12750v1), so the markers follow each run's font.
    """
    font = _font_within(classes, _Font())
    merged = _merge_font_runs(
        _font_runs(
            node,
            font,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis,
            in_strikethrough=in_strikethrough,
            in_underline=in_underline,
            in_highlight=in_highlight,
            internal_ref_ids=internal_ref_ids,
        )
    )
    return _nest_emphasis(merged, _Font())


@lru_cache(maxsize=2048)
def _classify_inline_classes(raw_cls: str) -> int:
    """Bitmask of inline-relevant LaTeXML classes, cached per raw class string."""
    classes = _parse_classes(raw_cls)
    flags = 0
    if "ltx_note" in classes:
        flags |= _ICLS_NOTE
    if "ltx_note_type" in classes:
        flags |= _ICLS_NOTE_TYPE
    if classes & _SCRIPT_CLASSES:
        flags |= _ICLS_SCRIPT
    if classes & _DECORATION_CLASSES:
        flags |= _ICLS_DECOR
    if "ltx_font_typewriter" in classes or "ltx_lstlisting" in classes:
        flags |= _ICLS_CODE
    if classes & _FONT_CLASSES:
        flags |= _ICLS_FONT
    return flags


def _render_inline_children(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
    escape_emphasis: bool,
    in_code: bool,
    in_strikethrough: bool,
    in_underline: bool,
    in_highlight: bool,
    internal_ref_ids: frozenset[str] | None,
) -> str:
    """Render direct text and child elements without generator or `str`-recursion frames."""
    parts: list[str] = []
    text = node.text
    if text:
        parts.append(_escape_emphasis_chars(text) if escape_emphasis else text)
    for child in node:
        rendered = _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=escape_emphasis,
            in_code=in_code,
            in_strikethrough=in_strikethrough,
            in_underline=in_underline,
            in_highlight=in_highlight,
            internal_ref_ids=internal_ref_ids,
        )
        if rendered:
            if (
                parts
                and rendered[0] == "$"
                and parts[-1][-1] == "$"
                and not is_escaped(parts[-1], len(parts[-1]) - 1)
            ):
                parts.append(" ")
            parts.append(rendered)
        tail = child.tail
        if tail:
            piece = _escape_emphasis_chars(tail) if escape_emphasis else tail
            if (
                parts
                and piece[0] == "$"
                and parts[-1][-1] == "$"
                and not is_escaped(parts[-1], len(parts[-1]) - 1)
            ):
                parts.append(" ")
            parts.append(piece)
    if len(parts) > 1:
        return "".join(parts)
    return parts[0] if parts else ""


def _render_inline(
    node: Node,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    font_spans: bool = True,
    emphasis: bool = True,
    escape_emphasis: bool = False,
    in_code: bool = False,
    in_strikethrough: bool = False,
    in_underline: bool = False,
    in_highlight: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render node as inline Markdown; font_spans False leaves LaTeXML bold/italic/typewriter text
    plain, for headings, caption labels and references, and emphasis False also leaves `<em>`,
    `<strong>`, strikethrough, underline, and highlights plain."""
    if isinstance(node, str):
        return _escape_emphasis_chars(node) if escape_emphasis else node

    raw_tag = node.tag
    name = raw_tag if type(raw_tag) is str and raw_tag.islower() else _tag_name(node)
    if name == "math":
        return render_math(node)
    if name == "br":
        return LINE_BREAK

    raw_cls = node.get("class")
    cls_flags = _classify_inline_classes(raw_cls) if raw_cls else 0
    style = node.get("style")
    has_style_decor = style is not None and _has_inline_style_decoration(style)

    # Fast path for ordinary elements without special tags, inline decorations, code, or font spans.
    if cls_flags == 0 and not has_style_decor and name not in _NON_PASSTHROUGH_INLINE_TAGS:
        if len(node) == 0:
            text = node.text
            if not text:
                return ""
            return _escape_emphasis_chars(text) if escape_emphasis else text
        return _render_inline_children(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=escape_emphasis,
            in_code=in_code,
            in_strikethrough=in_strikethrough,
            in_underline=in_underline,
            in_highlight=in_highlight,
            internal_ref_ids=internal_ref_ids,
        )

    classes = _parse_classes(raw_cls) if raw_cls else frozenset()
    if (
        name in _SPECIAL_INLINE_TAGS
        or (cls_flags & (_ICLS_NOTE | _ICLS_NOTE_TYPE))
        or ((cls_flags & _ICLS_SCRIPT) and name in ("sup", "sub"))
    ):
        special = _render_special_inline(
            node,
            name,
            classes,
            base_url=base_url,
            figure_collector=figure_collector,
            internal_ref_ids=internal_ref_ids,
        )
        if special is not None:
            return special

    if (
        emphasis
        and not in_code
        and (has_style_decor or (cls_flags & _ICLS_DECOR) or name in _DECORATION_TAGS)
    ):
        decor_tokens = _text_decoration_tokens(style) if has_style_decor else frozenset()
        is_strike = not in_strikethrough and _is_strikethrough(name, classes, decor_tokens)
        is_underline = not in_underline and _is_underline(name, classes, decor_tokens)
        highlight_key = None if in_highlight else _highlight_key(name, classes, style)
    else:
        is_strike = False
        is_underline = False
        highlight_key = None

    if not in_code and (
        name == "code" or (font_spans and name == "span" and (cls_flags & _ICLS_CODE))
    ):
        rendered = _render_code_span(
            node,
            is_typewriter=name == "span",
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            internal_ref_ids=internal_ref_ids,
        )
        return _apply_inline_decorations(
            rendered, strike=is_strike, underline=is_underline, highlight_key=highlight_key
        )
    if font_spans and name == "span" and (cls_flags & _ICLS_FONT):
        rendered = _render_font_span(
            node,
            classes,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis,
            in_strikethrough=in_strikethrough or is_strike,
            in_underline=in_underline or is_underline,
            in_highlight=in_highlight or highlight_key is not None,
            internal_ref_ids=internal_ref_ids,
        )
        return _apply_inline_decorations(
            rendered, strike=is_strike, underline=is_underline, highlight_key=highlight_key
        )

    child_escape = escape_emphasis or (emphasis and not in_code and name in _EMPHASIS_TAGS)
    if len(node) == 0:
        text = node.text
        inner = (_escape_emphasis_chars(text) if child_escape else text) if text else ""
    else:
        inner = _render_inline_children(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=child_escape,
            in_code=in_code,
            in_strikethrough=in_strikethrough or is_strike,
            in_underline=in_underline or is_underline,
            in_highlight=in_highlight or highlight_key is not None,
            internal_ref_ids=None if name == "a" else internal_ref_ids,
        )
    wrapped = (
        _wrap_inline_text(
            node,
            name,
            classes,
            inner,
            emphasis=emphasis,
            internal_ref_ids=internal_ref_ids,
            in_code=in_code,
        )
        if name in _INLINE_WRAP_TAGS
        else inner
    )
    return _apply_inline_decorations(
        wrapped, strike=is_strike, underline=is_underline, highlight_key=highlight_key
    )


def _find_caption_tag_span(tag: HtmlElement) -> HtmlElement | None:
    stack: list[HtmlElement] = list(tag)[::-1]
    while stack:
        node = stack.pop()
        name = _tag_name(node)
        if name in _SKIP_MATH_AND_SVG or _has_class(node, "ltx_note"):
            continue
        classes = _tag_classes(node)
        if any(_LTX_TAG_CLASS_RE.match(cls) for cls in classes) and not (
            classes & _NON_CAPTION_TAG_CLASSES
        ):
            return node
        if len(node):
            stack.extend(list(node)[::-1])
    return None


def _render_caption_without_tag(
    node: HtmlElement,
    skip: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None,
) -> str:
    """Render `node`'s inline content excluding `skip`, even when `skip` is nested in a wrapper."""
    if skip.getparent() is node:
        return join_inline(
            _render_inline(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
            for child in _iter_children(node)
            if child is not skip
        )
    ancestors = set(skip.iterancestors())
    parts: list[str] = []
    for child in _iter_children(node):
        if child is skip:
            continue
        if isinstance(child, HtmlElement) and child in ancestors:
            parts.append(
                _render_caption_without_tag(
                    child,
                    skip,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            )
        else:
            parts.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            )
    return join_inline(parts)


def _render_caption(
    tag: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    tag_span = _find_caption_tag_span(tag)
    if tag_span is not None:
        label = normalize_inline_ws(
            _render_inline(
                tag_span,
                base_url=base_url,
                figure_collector=figure_collector,
                font_spans=False,
                internal_ref_ids=internal_ref_ids,
            )
        )
        # Manual line breaks inside \caption (arXiv 2205.07459v1, 2103.00020) collapse to spaces
        # just like headings and table cells rather than becoming Markdown hard breaks.
        rest = normalize_prose(
            _render_caption_without_tag(
                tag,
                tag_span,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
        )
        if label:
            return f"**{label}** {rest}" if rest else f"**{label}**"

    text = normalize_prose(
        _render_inline(
            tag,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            internal_ref_ids=internal_ref_ids,
        )
    )
    if not text:
        return ""
    match = _CAPTION_LABEL_RE.match(text)
    if match is not None:
        label = match.group("label").strip()
        sep = match.group("sep") or ":"
        rest = match.group("rest").strip()
        return f"**{label}{sep}** {rest}" if rest else f"**{label}{sep}**"
    return f"**{text}**"
