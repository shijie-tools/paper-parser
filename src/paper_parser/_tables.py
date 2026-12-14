"""Render tables as Markdown tables, and equation tables through `_equations`."""

import re
from typing import NamedTuple

from bs4 import Tag

from paper_parser._dom import _STRIP_CLASSES, _STRIP_TAGS, _tag_classes
from paper_parser._equations import EQUATION_TABLE_CLASSES, EquationHtmlHooks, render_equation_table
from paper_parser._inline import _render_inline, _render_ltx_note
from paper_parser._text import normalize_inline_ws

_MAX_TABLE_SPAN = 100

# A table cell holding one number ("52.3", "-0.5", "12%"), emphasis markers aside.
_NUMERIC_CELL_RE = re.compile(r"^[-+±−]?\d[\d.,]*%?$")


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
    """One grid position: the text of the cell covering it, the row that cell starts in, whether
    the position is a later column of that cell's colspan, and whether LaTeXML marked the cell a
    column header."""

    text: str
    origin_row: int
    spanned_column: bool
    column_header: bool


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
            classes = _tag_classes(cell)
            slot = _TableSlot(raw_text, row_idx, False, "ltx_th_column" in classes)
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


def _header_row_count(grid: list[list[_TableSlot | None]]) -> int:
    """How many leading rows form the header: the first, then each next row while the row above
    groups columns under one label (a colspan) and the row itself holds labels: column headers to
    LaTeXML, or no numbers at all.

    That is a two-level header ("HumanEval" over "pass@1 | pass@10"), which a Markdown table,
    having a single header row, can only show merged.
    """
    count = 1
    while count < len(grid) - 1:
        groups_columns = any(
            slot is not None and slot.spanned_column and slot.origin_row == count - 1
            for slot in grid[count - 1]
        )
        own_cells = [
            slot for slot in grid[count] if slot and slot.origin_row == count and slot.text
        ]
        labels = all(slot.column_header for slot in own_cells) or not any(
            _NUMERIC_CELL_RE.match(slot.text.replace("*", "").strip()) for slot in own_cells
        )
        if not groups_columns or not labels:
            break
        count += 1
    return count


def _merged_header(grid: list[list[_TableSlot | None]], count: int, max_cols: int) -> list[str]:
    """One header cell per column, joining its labels top-down ("HumanEval pass@1").

    A column that the last header row spans into (a number split over two columns, say) stays
    blank: only columns with a label of their own repeat the group label above.
    """
    header: list[str] = []
    for col in range(max_cols):
        last = grid[count - 1][col] if col < len(grid[count - 1]) else None
        parts: list[str] = []
        for row in grid[:count]:
            slot = row[col] if col < len(row) else None
            if last is None or last.spanned_column or slot is None or not slot.text:
                continue
            if not parts or parts[-1] != slot.text:
                parts.append(slot.text)
        header.append(" ".join(parts))
    return header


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

    header_count = _header_row_count(grid)
    body_rows: list[list[str]] = []
    for row in grid[header_count:]:
        cells: list[str] = []
        for col in range(max_cols):
            slot = row[col] if col < len(row) else None
            # A row label spanning rows (multirow) repeats in each row it labels; a colspan fills
            # its first column only.
            keep = slot is not None and not slot.spanned_column and slot.origin_row >= header_count
            cells.append(slot.text if keep and slot is not None else "")
        body_rows.append(cells)

    header = "| " + " | ".join(_merged_header(grid, header_count, max_cols)) + " |"
    separator = "| " + " | ".join("---" for _ in range(max_cols)) + " |"
    body_lines = ["| " + " | ".join(row) + " |" for row in body_rows]
    return "\n".join([header, separator, *body_lines])
