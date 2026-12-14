"""Render tables as Markdown tables, and equation tables through `_equations`."""

from typing import NamedTuple

from bs4 import Tag

from paper_parser._dom import _STRIP_CLASSES, _STRIP_TAGS, _tag_classes
from paper_parser._equations import EQUATION_TABLE_CLASSES, EquationHtmlHooks, render_equation_table
from paper_parser._inline import _render_inline, _render_ltx_note
from paper_parser._text import normalize_inline_ws

_MAX_TABLE_SPAN = 100


def _parse_span_attr(tag: Tag, attr: str) -> int:
    raw = tag.get(attr)
    if raw is None:
        return 1
    try:
        value = int(str(raw).strip())
    except ValueError:
        return 1
    return max(1, min(value, _MAX_TABLE_SPAN))


def _collect_table_rows(table: Tag) -> list[Tag]:
    rows: list[Tag] = []
    for child in table.children:
        if not isinstance(child, Tag):
            continue
        child_name = (child.name or "").lower()
        if child_name == "tr":
            rows.append(child)
        elif child_name in ("thead", "tbody", "tfoot"):
            rows.extend(
                sub
                for sub in child.children
                if isinstance(sub, Tag) and (sub.name or "").lower() == "tr"
            )
    return rows


_EQUATION_HOOKS = EquationHtmlHooks(
    render_inline=_render_inline,
    render_ltx_note=_render_ltx_note,
    tag_classes=_tag_classes,
    collect_table_rows=_collect_table_rows,
    strip_tags=_STRIP_TAGS,
    strip_classes=_STRIP_CLASSES,
)


class _TableSlot(NamedTuple):
    """One grid position: the text of the cell covering it, the row that cell starts in, and
    whether the position is a later column of that cell's colspan."""

    text: str
    origin_row: int
    spanned_column: bool


def _table_grid(rows: list[Tag], *, base_url: str | None) -> list[list[_TableSlot | None]]:
    grid: list[list[_TableSlot | None]] = []
    for row_idx, tr in enumerate(rows):
        while len(grid) <= row_idx:
            grid.append([])
        col_idx = 0
        cells = [
            child
            for child in tr.children
            if isinstance(child, Tag) and (child.name or "").lower() in ("th", "td")
        ]
        for cell in cells:
            while col_idx < len(grid[row_idx]) and grid[row_idx][col_idx] is not None:
                col_idx += 1
            colspan = _parse_span_attr(cell, "colspan")
            rowspan = _parse_span_attr(cell, "rowspan")
            raw_text = normalize_inline_ws(_render_inline(cell, base_url=base_url)).replace(
                "|", r"\|"
            )
            slot = _TableSlot(raw_text, row_idx, False)
            for dr in range(rowspan):
                target_row = row_idx + dr
                while len(grid) <= target_row:
                    grid.append([])
                row_buf = grid[target_row]
                while len(row_buf) < col_idx + colspan:
                    row_buf.append(None)
                for dc in range(colspan):
                    row_buf[col_idx + dc] = slot._replace(spanned_column=dc > 0)
            col_idx += colspan
    return grid


def _render_table(table: Tag, *, base_url: str | None = None) -> str:
    if _tag_classes(table) & EQUATION_TABLE_CLASSES:
        return render_equation_table(table, base_url=base_url, hooks=_EQUATION_HOOKS)

    rows = _collect_table_rows(table)
    if not rows:
        return ""

    grid = _table_grid(rows, base_url=base_url)
    max_cols = max((len(row) for row in grid), default=0)
    if max_cols == 0:
        return ""

    header_count = 1
    body_rows: list[list[str]] = []
    for row_idx, row in enumerate(grid[header_count:], start=header_count):
        cells: list[str] = []
        for col in range(max_cols):
            slot = row[col] if col < len(row) else None
            # A merged cell's text fills its first row and its first column only.
            keep = slot is not None and not slot.spanned_column and slot.origin_row == row_idx
            cells.append(slot.text if keep and slot is not None else "")
        body_rows.append(cells)

    first_row = grid[0] + [None] * (max_cols - len(grid[0]))
    labels = [slot.text if slot and not slot.spanned_column else "" for slot in first_row]
    header = "| " + " | ".join(labels) + " |"
    separator = "| " + " | ".join("---" for _ in range(max_cols)) + " |"
    body_lines = ["| " + " | ".join(row) + " |" for row in body_rows]
    return "\n".join([header, separator, *body_lines])
