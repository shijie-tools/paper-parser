from bs4 import Tag

_INLINE_SVG_PLACEHOLDER = "*[Inline SVG figure not rendered]*"


def render_inline_svg(tag: Tag, *, classes: set[str]) -> str:
    if "ltx_picture" not in classes:
        return ""
    return _INLINE_SVG_PLACEHOLDER
