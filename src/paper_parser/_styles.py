"""Parse inline CSS colors and LaTeXML/HTML text-decoration markup (no DOM dependency)."""

import colorsys
import math
import re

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
_DECORATION_TAGS = _STRIKETHROUGH_TAGS | _UNDERLINE_TAGS | {"mark"}
_DECORATION_CLASSES = _STRIKETHROUGH_CLASSES | _UNDERLINE_CLASSES | _HIGHLIGHT_CLASSES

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
