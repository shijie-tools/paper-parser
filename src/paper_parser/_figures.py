"""Detect and split compound and multi-caption float containers (`<figure>`, `ltx_flex_figure`)."""

from collections.abc import Iterator, Sequence
from typing import Literal

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SKIP_MATH_AND_SVG,
    _STRIP_CLASSES,
    _STRIP_TAGS,
    Node,
    _has_class,
    _iter_children,
    _tag_classes,
    _tag_name,
    _text_content,
)
from paper_parser._equations import EQUATION_TABLE_CLASSES

type _FloatBlockType = Literal["figure", "table", "code"]

_LISTING_CLASSES = frozenset({"ltx_listing", "ltx_lstlisting", "ltx_algorithm"})
# Algorithm and listing floats wrap their code in <figure class="ltx_float ltx_float_algorithm">
# or <figure class="ltx_float ltx_float_listing"> (arXiv 2503.11470v1 #alg1).
_CODE_FLOAT_CLASSES = _LISTING_CLASSES | {"ltx_float_algorithm", "ltx_float_listing"}
# Block/media tags that distinguish a real figure or table body from a caption-only `<figure>`
# emitted for `\captionof{table}` (arXiv 2512.14480 #S4.F3.fig2). Inline `<svg class="ltx_picture">`
# is checked separately before `_STRIP_TAGS`.
_FLOAT_CONTENT_TAGS = frozenset(
    {"img", "object", "table", "math", "pre", "p", "ul", "ol", "blockquote", "figure"}
)
# Leaf block tags that `_BlockCollector.collect` renders atomically rather than descending into.
_ATOMIC_BLOCK_TAGS = frozenset(
    {"table", "blockquote", "ul", "ol", "p", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}
)
_NON_COMPOUND_CLASSES = _CODE_FLOAT_CLASSES | {"ltx_bibliography", "ltx_note"}
# Punctuation LaTeXML isolates in a trailing `ltx_figure_panel` paragraph when an author leaves
# punctuation right after `\caption{...}` inside a float (arXiv 1905.11006v2 #S4.F3).
_CAPTION_TRAILING_PUNCT = frozenset({".", ",", ";"})
_FLEX_WRAPPER_CLASSES = frozenset({"ltx_flex_figure", "ltx_flex_cell"})
_PUNCT_WRAPPER_TAGS = frozenset({"p", "div", "span"})
_NON_PUNCT_PANEL_TAGS = frozenset({"img", "object", "math", "svg", "table", "figcaption"})


def _flex_rows(node: HtmlElement) -> list[list[Node]]:
    """Split an `ltx_flex_figure` into non-empty rows separated by `ltx_flex_break`."""
    rows: list[list[Node]] = [[]]
    for child in _iter_children(node):
        if isinstance(child, HtmlElement) and _has_class(child, "ltx_flex_break"):
            rows.append([])
        elif isinstance(child, HtmlElement) or child.strip():
            rows[-1].append(child)
    return [row for row in rows if row]


def _is_caption(node: HtmlElement) -> bool:
    return _tag_name(node) == "figcaption" or _has_class(node, "ltx_caption")


def _punctuation_panel_text(node: Node) -> str | None:
    """Return the punctuation mark for stray punctuation following a caption (bare text, a
    punctuation-only paragraph/div/span wrapper, or a single-cell flex wrapper), else None."""
    if isinstance(node, str):
        text = node.strip()
        return text if text in _CAPTION_TRAILING_PUNCT else None
    name = _tag_name(node)
    classes = _tag_classes(node)
    if _is_caption(node) or _is_stripped_element(name, classes):
        return None
    if classes & _FLEX_WRAPPER_CLASSES:
        items = [
            child
            for child in _iter_children(node)
            if not _is_ignored_figure_child(child)
            and not (isinstance(child, HtmlElement) and _has_class(child, "ltx_flex_break"))
        ]
        if len(items) == 1:
            return _punctuation_panel_text(items[0])
        return None
    if name in _PUNCT_WRAPPER_TAGS:
        if any(
            _tag_name(el) in _NON_PUNCT_PANEL_TAGS
            or _tag_name(el) in _STRIP_TAGS
            or _has_class(el, "ltx_note")
            or _has_class(el, "ltx_caption")
            for el in node.iter()
            if el is not node
        ):
            return None
        text = _text_content(node).strip()
        return text if text in _CAPTION_TRAILING_PUNCT else None
    return None


def _has_own_caption(fig: HtmlElement) -> bool:
    """True when `fig` owns a caption directly (not inside a nested `<figure>`)."""
    stack: list[HtmlElement] = list(reversed(fig))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure" or name in _SKIP_MATH_AND_SVG:
            continue
        if _is_caption(el):
            return True
        if len(el):
            stack.extend(reversed(el))
    return False


def _has_captioned_inner_figure(root: HtmlElement) -> bool:
    """True when `root` has a reachable descendant `<figure>` that carries its own caption."""
    stack: list[HtmlElement] = list(reversed(root))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure" and _has_own_caption(el):
            return True
        if name in _SKIP_MATH_AND_SVG or name in _ATOMIC_BLOCK_TAGS:
            continue
        if _tag_classes(el) & _NON_COMPOUND_CLASSES:
            continue
        if len(el):
            stack.extend(reversed(el))
    return False


def _is_compound_figure_wrapper(node: HtmlElement, name: str, classes: frozenset[str]) -> bool:
    """True for a captionless `<figure>` used solely to lay out independent captioned floats
    (arXiv 2402.19173v1 #A2.T27, 2512.14480 #S4.F3)."""
    return (
        name == "figure"
        and not (classes & _NON_COMPOUND_CLASSES)
        and not _has_own_caption(node)
        and _has_captioned_inner_figure(node)
    )


def _is_compound_flex_wrapper(node: HtmlElement, classes: frozenset[str]) -> bool:
    """True for a captionless `ltx_flex_figure` laying out independent captioned floats."""
    return (
        "ltx_flex_figure" in classes
        and not (classes & _NON_COMPOUND_CLASSES)
        and not _has_own_caption(node)
        and _has_captioned_inner_figure(node)
    )


def _is_block_listing(name: str, classes: frozenset[str]) -> bool:
    """True for block listing/algorithm elements, excluding inline `ltx_lstlisting` spans."""
    return name != "span" and bool(classes & _LISTING_CLASSES)


def _is_stripped_element(name: str, classes: frozenset[str]) -> bool:
    if name == "svg" and "ltx_picture" in classes:
        return False
    return name in _STRIP_TAGS or bool(classes & _STRIP_CLASSES)


def _is_caption_only_figure(fig: HtmlElement) -> bool:
    """True for a `<figure>` holding only caption(s), as LaTeXML emits for `\\captionof{table}`
    beside a resized tabular (arXiv 2512.14480 #S4.F3.fig2)."""
    has_caption = False
    stack: list[Node] = list(reversed(list(_iter_children(fig))))
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if item.strip():
                return False
            continue
        if _is_caption(item):
            has_caption = True
            continue
        name = _tag_name(item)
        classes = _tag_classes(item)
        if name == "svg" and "ltx_picture" in classes:
            return False
        if _is_stripped_element(name, classes):
            continue
        if name in _FLOAT_CONTENT_TAGS or _is_block_listing(name, classes):
            return False
        stack.extend(reversed(list(_iter_children(item))))
    return has_caption


def _top_figures_in(nodes: Sequence[Node]) -> list[HtmlElement]:
    """Top-most `<figure>` elements inside `nodes`, not descending into nested figures."""
    figures: list[HtmlElement] = []
    stack: list[HtmlElement] = [n for n in reversed(nodes) if isinstance(n, HtmlElement)]
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        if name == "figure":
            figures.append(el)
            continue
        if name not in _SKIP_MATH_AND_SVG and len(el):
            stack.extend(reversed(el))
    return figures


def _paired_caption_figure(row: list[Node]) -> HtmlElement | None:
    """Return the caption-only `<figure>` if a flex row pairs sibling content with exactly one."""
    if len(row) < 2:
        return None
    figures = _top_figures_in(row)
    if len(figures) == 1 and _is_caption_only_figure(figures[0]):
        return figures[0]
    return None


def _is_figure_media(name: str, classes: frozenset[str]) -> bool:
    return name in ("img", "object") or (name == "svg" and "ltx_picture" in classes)


def _iter_float_elements(nodes: Sequence[HtmlElement]) -> Iterator[HtmlElement]:
    """Yield elements in `nodes` in document order without descending into `<math>` or `<svg>`."""
    stack: list[HtmlElement] = list(reversed(nodes))
    while stack:
        el = stack.pop()
        yield el
        if _tag_name(el) not in _SKIP_MATH_AND_SVG and len(el):
            children = list(el)
            children.reverse()
            stack.extend(children)


def _has_figure_media(nodes: Sequence[HtmlElement]) -> bool:
    return any(
        _is_figure_media(_tag_name(el), _tag_classes(el)) for el in _iter_float_elements(nodes)
    )


def _is_direct_caption(node: Node) -> bool:
    return isinstance(node, HtmlElement) and _is_caption(node)


def _is_ignored_figure_child(node: Node) -> bool:
    if isinstance(node, str):
        return not node.strip()
    return _is_stripped_element(_tag_name(node), _tag_classes(node))


def _split_multi_caption_figure(
    node: HtmlElement, name: str, classes: frozenset[str]
) -> list[list[Node]] | None:
    """Split a `<figure>` holding flat alternating `[content, caption]` pairs into groups.

    LaTeX authors sometimes put multiple `\\caption` or `\\captionof` floats inside one float
    environment so they stay on the same page; LaTeXML emits them as flat sibling blocks and
    direct `<figcaption>` or `ltx_caption` elements inside one `<figure>` (arXiv 2103.00020v1
    #A1.F22, #A6.T20.fig1). Returns None unless the children partition cleanly into two or more
    caption-last or caption-first pairs.
    """
    if name != "figure" or (classes & _NON_COMPOUND_CLASSES):
        return None
    items = [child for child in _iter_children(node) if not _is_ignored_figure_child(child)]
    caption_count = sum(1 for item in items if _is_direct_caption(item))
    if caption_count < 2:
        return None

    starts_with_cap = _is_direct_caption(items[0])
    ends_with_cap = _is_direct_caption(items[-1]) or (
        len(items) >= 2
        and _punctuation_panel_text(items[-1]) is not None
        and _is_direct_caption(items[-2])
    )
    if starts_with_cap == ends_with_cap:
        return None

    groups: list[list[Node]] = []
    if ends_with_cap:
        buf: list[Node] = []
        for item in items:
            if _is_direct_caption(item):
                if not buf:
                    return None
                groups.append([*buf, item])
                buf = []
            elif not buf and groups and _punctuation_panel_text(item) is not None:
                groups[-1].append(item)
            else:
                buf.append(item)
        return groups if len(groups) >= 2 and not buf else None

    current: list[Node] = []
    for item in items:
        if _is_direct_caption(item):
            if current:
                if len(current) < 2:
                    return None
                groups.append(current)
            current = [item]
        else:
            current.append(item)
    if len(current) < 2:
        return None
    groups.append(current)
    return groups if len(groups) >= 2 else None


def _group_block_type(
    content_elements: Sequence[HtmlElement], *, fallback: _FloatBlockType
) -> _FloatBlockType:
    """Classify a split multi-caption float slice from its HTML tags and classes alone."""
    has_media = False
    has_table = False
    has_code = False
    stack: list[HtmlElement] = list(reversed(content_elements))
    while stack:
        el = stack.pop()
        name = _tag_name(el)
        classes = _tag_classes(el)
        if _is_figure_media(name, classes):
            has_media = True
            continue
        if name == "table" and not (classes & EQUATION_TABLE_CLASSES):
            has_table = True
            continue
        if name == "pre" or _is_block_listing(name, classes):
            has_code = True
            continue
        if name not in _SKIP_MATH_AND_SVG and len(el):
            children = list(el)
            children.reverse()
            stack.extend(children)
    if has_media and not has_table:
        return "figure"
    if has_table and not has_media:
        return "table"
    if has_code and not has_table and not has_media:
        return "code"
    return fallback


def _group_id_node(content_elements: Sequence[HtmlElement]) -> HtmlElement | None:
    """Return the primary content element of a split float slice so `_block_id` reads its id."""
    for el in _iter_float_elements(content_elements):
        name = _tag_name(el)
        classes = _tag_classes(el)
        if (
            name in ("table", "pre", "figure")
            or _is_figure_media(name, classes)
            or _is_block_listing(name, classes)
        ):
            return el
    return content_elements[0] if len(content_elements) == 1 else None


def _has_table_content(nodes: Sequence[HtmlElement]) -> bool:
    for el in _iter_float_elements(nodes):
        name = _tag_name(el)
        classes = _tag_classes(el)
        if (name == "table" or "ltx_tabular" in classes) and not (classes & EQUATION_TABLE_CLASSES):
            return True
    return False


def _figure_block_type(
    classes: frozenset[str],
    *,
    media_nodes: Sequence[HtmlElement] = (),
    inherited_float_type: _FloatBlockType | None = None,
) -> _FloatBlockType:
    if "ltx_table" in classes:
        return "table"
    if classes & _CODE_FLOAT_CLASSES:
        return "code"
    # LaTeXML gives minipage subfloats inside `<figure class="ltx_table">` the class `ltx_figure`
    # (arXiv 2402.19173v1 #A2.T27); inherit "table" when the subfloat is a panel or holds a table
    # and carries no figure media.
    if (
        inherited_float_type == "table"
        and not _has_figure_media(media_nodes)
        and ("ltx_figure_panel" in classes or _has_table_content(media_nodes))
    ):
        return "table"
    return "figure"
