"""Render tables as Markdown tables, and equation tables through `_equations`."""

import re
from typing import NamedTuple

from bs4 import Tag

from paper_parser._dom import _STRIP_CLASSES, _STRIP_TAGS, _tag_classes
from paper_parser._equations import EQUATION_TABLE_CLASSES, EquationHtmlHooks, render_equation_table
from paper_parser._inline import _render_inline, _render_ltx_note
from paper_parser._text import normalize_inline_ws

_MAX_TABLE_SPAN = 100

# LaTeXML marks a horizontal rule above a cell (\midrule, \hline, \toprule) with these classes.
_RULE_ABOVE_CLASSES = frozenset({"ltx_border_t", "ltx_border_tt"})
# A table cell holding one number ("52.3", "-0.5", "12%"), emphasis markers aside.
_NUMERIC_CELL_RE = re.compile(r"^[-+±−]?\d[\d.,]*%?$")
# The two halves of a number a table splits on its decimal point to align it: "12" | ".5".
_INTEGER_PART_RE = re.compile(r"^[-+±−]?\d+$")
_FRACTION_PART_RE = re.compile(r"^[.,]\d")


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
    the position is a later column of that cell's colspan, whether a rule runs above the cell,
    and whether the cell has no padding on its left or right (a column joined to its neighbour
    with no space between them, `@{}` in the LaTeX column spec)."""

    text: str
    origin_row: int
    spanned_column: bool
    rule_above: bool
    nopad_left: bool = False
    nopad_right: bool = False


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
            slot = _TableSlot(
                raw_text,
                row_idx,
                False,
                bool(classes & _RULE_ABOVE_CLASSES),
                "ltx_nopad_l" in classes,
                "ltx_nopad_r" in classes,
            )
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


def _is_split_number(left: str, right: str) -> bool:
    return bool(
        _INTEGER_PART_RE.match(left.strip("* ")) and _FRACTION_PART_RE.match(right.lstrip("* "))
    )


def _split_number_boundaries(grid: list[list[_TableSlot | None]], max_cols: int) -> set[int]:
    """Columns c whose boundary with c + 1 splits numbers on their decimal point ("12" | ".5").

    LaTeX tables align decimals with two columns joined by `@{}`; LaTeXML keeps them apart, the
    cells either side unpadded. A boundary counts when every row either spans it or meets there
    unpadded, and some row splits a number at it.
    """
    boundaries: set[int] = set()
    for col in range(max_cols - 1):
        splits_number = False
        for row in grid:
            left = row[col] if col < len(row) else None
            right = row[col + 1] if col + 1 < len(row) else None
            if left is None or right is None:
                break
            if right.spanned_column:
                continue
            if not (left.nopad_right and right.nopad_left):
                break
            splits_number = splits_number or _is_split_number(left.text, right.text)
        else:
            if splits_number:
                boundaries.add(col)
    return boundaries


def _join_parts(left: str, right: str) -> str:
    """Join the halves of a split number; emphasis on both stays one span: "**64.08**"."""
    for marker in ("**", "*"):
        same = left.endswith(marker) and right.startswith(marker)
        if same and not (left.endswith(marker + "*") or right.startswith(marker + "*")):
            return left[: -len(marker)] + right[len(marker) :]
    return left + right


def _join_split_numbers(
    grid: list[list[_TableSlot | None]], boundaries: set[int]
) -> list[list[_TableSlot | None]]:
    joined: list[list[_TableSlot | None]] = []
    for row in grid:
        out: list[_TableSlot | None] = []
        for col, slot in enumerate(row):
            prev = out[-1] if out else None
            if col - 1 not in boundaries or slot is None or prev is None:
                out.append(slot)
            elif not slot.spanned_column:
                out[-1] = prev._replace(text=_join_parts(prev.text, slot.text))
            # A cell spanning the boundary is already in the column before it.
        joined.append(out)
    return joined


def _groups_columns(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when a cell starting in this row spans some of the columns but not all of them.

    A label over every column ("Model details" in the model card of arXiv 2308.12950v3) titles
    the rows below it instead of grouping the columns.
    """
    spans = any(
        slot is not None and slot.spanned_column and slot.origin_row == row_idx for slot in row
    )
    full_width = (
        len(row) == max_cols
        and row[0] is not None
        and row[0].origin_row == row_idx
        and all(
            slot is not None and slot.spanned_column and slot.origin_row == row_idx
            for slot in row[1:]
        )
    )
    return spans and not full_width


def _is_below_full_rule(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when a rule runs above the row across every column: the rule under the header.

    A rule under one group label only (`\\cmidrule`) leaves the columns outside the group bare.
    """
    return len(row) == max_cols and all(
        slot is not None and slot.origin_row == row_idx and slot.rule_above for slot in row
    )


def _holds_numbers(row: list[_TableSlot | None], row_idx: int) -> bool:
    """True when a cell starting in this row holds one number: a body row, not labels."""
    return any(
        slot is not None
        and slot.origin_row == row_idx
        and bool(_NUMERIC_CELL_RE.match(slot.text.replace("*", "").strip()))
        for slot in row
    )


def _label_row_count(grid: list[list[_TableSlot | None]], max_cols: int) -> int:
    """How many leading rows read as labels: the first, then each next row while the row above
    groups columns and the row holds no numbers."""
    count = 1
    while count < len(grid) - 1:
        if not _groups_columns(grid[count - 1], count - 1, max_cols):
            break
        if _holds_numbers(grid[count], count):
            break
        count += 1
    return count


def _header_row_count(grid: list[list[_TableSlot | None]], max_cols: int) -> int:
    """How many leading rows form the header: the first, then each next row while the row above
    groups columns under one label (a colspan narrower than the table) and no rule across the
    table separates the two rows.

    That is a header of several levels ("HumanEval" over "pass@1 | pass@10"), which a Markdown
    table, having a single header row, can only show merged. The rules come from LaTeXML's
    `ltx_border_t` classes (arXiv 2308.12950v3, #A7.T17.3: two rows of numeric sub-labels above
    the rule).

    A table ruled across above every one of its leading label rows, from the top, has no rule
    that marks the header's end (arXiv 2602.00735v1, #Ch0.T3.5.1). There the label rows are the
    header.
    """
    labels = _label_row_count(grid, max_cols)
    if labels > 1 and all(_is_below_full_rule(grid[idx], idx, max_cols) for idx in range(labels)):
        return labels
    count = 1
    while count < len(grid) - 1:
        if not _groups_columns(grid[count - 1], count - 1, max_cols):
            break
        if _is_below_full_rule(grid[count], count, max_cols):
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
    boundaries = _split_number_boundaries(grid, max_cols)
    if boundaries:
        grid = _join_split_numbers(grid, boundaries)
        max_cols -= len(boundaries)

    header_count = _header_row_count(grid, max_cols)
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
