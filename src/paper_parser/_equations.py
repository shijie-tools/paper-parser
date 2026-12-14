import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from bs4 import NavigableString, PageElement, Tag

from paper_parser._text import normalize_inline_ws

EQUATION_TABLE_CLASSES = frozenset({"ltx_equation", "ltx_equationgroup", "ltx_eqn_table"})
_EQUATION_PAD_CLASSES = frozenset(
    {"ltx_eqn_center_padleft", "ltx_eqn_center_padright", "ltx_eqn_leftpad", "ltx_eqn_rightpad"}
)

_TEX_ENCODING_RE = re.compile(r"tex", re.IGNORECASE)
_DOUBLE_DOLLAR_RE = re.compile(r"\$\$")


@dataclass(frozen=True, slots=True)
class EquationHtmlHooks:
    render_inline: Callable[..., str]
    render_ltx_note: Callable[..., str]
    tag_classes: Callable[[Tag], set[str]]
    collect_table_rows: Callable[[Tag], list[Tag]]
    strip_tags: frozenset[str]
    strip_classes: frozenset[str]


def _is_escaped(text: str, idx: int) -> bool:
    backslashes = 0
    pos = idx - 1
    while pos >= 0 and text[pos] == "\\":
        backslashes += 1
        pos -= 1
    return (backslashes % 2) == 1


def _strip_wrapping_math_delimiters(latex: str) -> str:
    cleaned = latex.strip()
    while True:
        if (
            len(cleaned) >= 4
            and cleaned.startswith("$$")
            and cleaned.endswith("$$")
            and not _is_escaped(cleaned, len(cleaned) - 2)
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
            and not _is_escaped(cleaned, len(cleaned) - 1)
        ):
            cleaned = cleaned[1:-1].strip()
            continue
        break
    return _DOUBLE_DOLLAR_RE.sub(
        lambda match: r"$ \$" if _is_escaped(cleaned, match.start()) else r"\$\$",
        cleaned,
    )


def extract_math_latex(tag: Tag) -> str:
    alttext = tag.get("alttext")
    latex = alttext.strip() if isinstance(alttext, str) else ""
    if not latex:
        annotation = tag.find("annotation", attrs={"encoding": _TEX_ENCODING_RE})
        if annotation is None:
            annotation = tag.find("annotation")
        if annotation is not None:
            latex = annotation.get_text(" ", strip=True)
    if not latex:
        latex = normalize_inline_ws(tag.get_text(" ", strip=True))
    return _strip_wrapping_math_delimiters(latex) if latex else ""


def render_math(tag: Tag) -> str:
    latex = extract_math_latex(tag)
    if not latex:
        return ""
    if str(tag.get("display", "")).lower() == "block":
        return f"\n$$\n{latex}\n$$\n"
    return f"${latex}$"


def _collect_equation_cell_tokens(
    node: PageElement,
    out: list[tuple[Literal["math", "text"], str]],
    notes: list[str],
    *,
    base_url: str | None = None,
    hooks: EquationHtmlHooks,
) -> None:
    if isinstance(node, NavigableString):
        out.append(("text", str(node)))
        return
    if not isinstance(node, Tag) or node.attrs is None:
        return
    name = (node.name or "").lower()
    if name in hooks.strip_tags:
        return
    classes = hooks.tag_classes(node)
    if classes & hooks.strip_classes:
        return
    if name == "math":
        latex = extract_math_latex(node)
        if latex:
            out.append(("math", latex))
        return
    if "ltx_note" in classes:
        note = hooks.render_ltx_note(node, base_url=base_url).strip()
        if note:
            notes.append(note)
        return
    for child in node.children:
        _collect_equation_cell_tokens(child, out, notes, base_url=base_url, hooks=hooks)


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


def _join_equation_tokens(tokens: list[tuple[Literal["math", "text"], str]]) -> str:
    return " ".join(value for _, value in tokens)


def _is_empty_equation_pad_cell(
    cell: Tag,
    *,
    hooks: EquationHtmlHooks,
    require_no_math: bool,
) -> bool:
    if not (hooks.tag_classes(cell) & _EQUATION_PAD_CLASSES):
        return False
    if require_no_math and cell.find("math") is not None:
        return False
    if cell.find("img") is not None:
        return False
    return not normalize_inline_ws(cell.get_text(" ", strip=True))


def _append_equation_cell(
    cell: Tag,
    row_tokens: list[tuple[Literal["math", "text"], str]],
    note_fallbacks: list[str],
    *,
    base_url: str | None,
    hooks: EquationHtmlHooks,
) -> bool:
    """Append one formula cell's tokens (or its fallbacks); return True if it adds math."""
    raw_tokens: list[tuple[Literal["math", "text"], str]] = []
    cell_notes: list[str] = []
    _collect_equation_cell_tokens(cell, raw_tokens, cell_notes, base_url=base_url, hooks=hooks)
    merged = _merge_equation_cell_tokens(raw_tokens)
    if not merged:
        note_fallbacks.extend(cell_notes)
        return False

    cell_has_math = any(kind == "math" for kind, _ in merged)
    note_fallbacks.extend(cell_notes)
    row_tokens.extend(merged)
    return cell_has_math


def _render_equation_row_inline(
    cells: list[Tag],
    *,
    base_url: str | None,
    hooks: EquationHtmlHooks,
) -> list[str]:
    inline_parts = [
        part
        for cell in cells
        if not _is_empty_equation_pad_cell(cell, hooks=hooks, require_no_math=False)
        and (part := normalize_inline_ws(hooks.render_inline(cell, base_url=base_url)))
    ]
    line = normalize_inline_ws(" ".join(inline_parts))
    return [line] if line else []


def _render_display_equation_blocks(
    row_tokens: list[tuple[Literal["math", "text"], str]],
    note_fallbacks: list[str],
) -> list[str]:
    formula_tokens: list[tuple[Literal["math", "text"], str]] = []
    text_fallbacks: list[str] = []
    for piece_kind, piece_text in row_tokens:
        if piece_kind == "text":
            text_fallbacks.append(piece_text)
        else:
            formula_tokens.append((piece_kind, piece_text))

    combined_latex = _join_equation_tokens(formula_tokens)
    blocks: list[str] = []
    if combined_latex:
        blocks.append(f"$$\n{combined_latex}\n$$")
    blocks.extend(text_fallbacks)
    blocks.extend(note_fallbacks)
    return blocks


def _render_equation_row(
    tr: Tag,
    *,
    base_url: str | None = None,
    hooks: EquationHtmlHooks,
) -> list[str]:
    cells = [
        child
        for child in tr.children
        if isinstance(child, Tag) and (child.name or "").lower() in ("th", "td")
    ]
    if not cells:
        return []

    row_tokens: list[tuple[Literal["math", "text"], str]] = []
    note_fallbacks: list[str] = []
    has_math = False
    for cell in cells:
        if _is_empty_equation_pad_cell(cell, hooks=hooks, require_no_math=True):
            continue
        if _append_equation_cell(cell, row_tokens, note_fallbacks, base_url=base_url, hooks=hooks):
            has_math = True

    if not has_math:
        return _render_equation_row_inline(cells, base_url=base_url, hooks=hooks)
    return _render_display_equation_blocks(row_tokens, note_fallbacks)


def render_equation_table(
    table: Tag,
    *,
    base_url: str | None = None,
    hooks: EquationHtmlHooks,
) -> str:
    rows = hooks.collect_table_rows(table)
    if not rows:
        return ""
    blocks: list[str] = []
    for tr in rows:
        blocks.extend(_render_equation_row(tr, base_url=base_url, hooks=hooks))
    return "\n\n".join(block for block in blocks if block)
