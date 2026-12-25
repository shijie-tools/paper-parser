"""Render tables as Markdown tables, and equation tables through `_equations`."""

import re
from functools import lru_cache, partial
from itertools import pairwise
from typing import NamedTuple

from lxml.html import HtmlElement

from paper_parser._dom import (
    _collect_table_rows,
    _has_class,
    _parse_classes,
    _row_cells,
    _tag_classes,
    _tag_name,
)
from paper_parser._equations import EQUATION_TABLE_CLASSES, render_equation_table
from paper_parser._inline import _render_inline
from paper_parser._math import replace_math_pipes
from paper_parser._svg import FigureCollector
from paper_parser._text import (
    _escape_gfm_tildes,
    _find_closing_backticks,
    _find_closing_dollar,
    _find_closing_double_dollar,
    is_escaped,
    join_emphasis_parts,
    normalize_prose,
    strip_edge_emphasis,
)

_MAX_TABLE_SPAN = 100

# Trailing footnote/script/significance marks on a table cell ("74.2<sup>†</sup>", "52.3[^1]").
_CELL_ANNOTATION_RE = re.compile(r"(?:\[\^[^\]\s]+\]|<(?:sup|sub)>.*?</(?:sup|sub)>|\\\*)+$")
# TeX math spacing/sign/scientific macros normalized before testing whether a cell is numeric.
_MATH_PM_RE = re.compile(r"\\(?:pm|mp)(?![A-Za-z])")
_MATH_SCI_RE = re.compile(r"\s*\\(?:times|cdot)(?![A-Za-z])\s*10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?")
_MATH_SPACE_RE = re.compile(r"\\[,;! ]")
_NUM_ATOM = r"[-+±−]?\d[\d.,]*(?:[eE][-+]?\d+)?%?"
# A table cell holding a numeric value ("52.3", "-0.5", "12%", "1.2e-3"), optionally with an
# uncertainty ("81.5 ± 0.4"), parenthesized delta ("38.3 (+5.6)"), or slash-separated pair/triple
# ("0.59 / 0.48", arXiv 2510.12764v2 #S5.T6).
_NUMERIC_CELL_RE = re.compile(
    rf"^{_NUM_ATOM}(?:"
    rf"\s*[±∓]\s*[-+]?\d[\d.,]*(?:[eE][-+]?\d+)?%?"
    rf"|\s*\(\s*{_NUM_ATOM}\s*\)"
    rf"|(?:\s*/\s*{_NUM_ATOM})+"
    rf")?$"
)
# The two halves of a number a table splits on its decimal point to align it: "12" | ".5".
_INTEGER_PART_RE = re.compile(r"^[-+±−]?\d+$")
_FRACTION_PART_RE = re.compile(r"^[.,]\d")
# A hyphenated word wrapped across two header rows in the same column ("Fine-" + "tune" in arXiv
# 2212.00776 #A2.T11.5); excludes spaced dashes ("Score -") and double hyphens ("A--").
_HYPHEN_WRAP_LEFT_RE = re.compile(r"[^\W_][-‐‑]$")
_HYPHEN_WRAP_RIGHT_RE = re.compile(r"^[^\W_]")


def _clamp_span(raw: str) -> int:
    try:
        value = int(raw.strip())
    except ValueError:
        return 1
    return max(1, min(value, _MAX_TABLE_SPAN))


@lru_cache(maxsize=1024)
def _cell_class_meta(raw_cls: str) -> tuple[int, int, int, int, bool, bool]:
    """Parse span, border thickness, and nopad flags from a table cell's class string once."""
    classes = _parse_classes(raw_cls)
    colspan = 1
    rowspan = 1
    border_t = 0
    border_b = 0
    for cls in classes:
        if cls.startswith("ltx_border_"):
            suffix = cls[11:]
            if suffix:
                if all(ch == "t" for ch in suffix):
                    border_t = max(border_t, len(suffix))
                elif all(ch == "b" for ch in suffix):
                    border_b = max(border_b, len(suffix))
        elif cls.startswith("ltx_colspan_"):
            colspan = max(colspan, _clamp_span(cls[12:]))
        elif cls.startswith("ltx_rowspan_"):
            rowspan = max(rowspan, _clamp_span(cls[12:]))
    return colspan, rowspan, border_t, border_b, "ltx_nopad_l" in classes, "ltx_nopad_r" in classes


_DEFAULT_CELL_META = (1, 1, 0, 0, False, False)


class _TableSlot(NamedTuple):
    """One grid position: the cell text, its row span `[origin_row, end_row]`, whether it is a
    later column of a colspan, its top/bottom horizontal rule thicknesses (`0` none, `1` single,
    `>=2` double/thick), and whether it has no left/right padding (`@{}` in the LaTeX spec)."""

    text: str
    origin_row: int
    end_row: int
    spanned_column: bool
    rule_above: int
    rule_below: int = 0
    nopad_left: bool = False
    nopad_right: bool = False


def _escape_code_span_pipes(code_span: str) -> str:
    """Escape unescaped `|` inside an inline code span so GFM tables do not split on it."""
    if "|" not in code_span:
        return code_span
    return "".join(
        r"\|" if ch == "|" and not is_escaped(code_span, idx) else ch
        for idx, ch in enumerate(code_span)
    )


def _escape_table_cell_pipes(text: str) -> str:
    """Escape `|` in table cells: `\\|` outside math, `\\vert`/`\\Vert` inside `$...$`/`$$...$$`."""
    if "|" not in text:
        return text
    out: list[str] = []
    pos = 0
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            step = 2 if pos + 1 < end else 1
            out.append(text[pos : pos + step])
            pos += step
            continue
        if ch == "`":
            run_end = pos
            while run_end < end and text[run_end] == "`":
                run_end += 1
            close = _find_closing_backticks(text, run_end, run_end - pos)
            if close > 0:
                out.append(_escape_code_span_pipes(text[pos:close]))
                pos = close
                continue
            out.append(text[pos:run_end])
            pos = run_end
            continue
        if ch == "$":
            if pos + 1 < end and text[pos + 1] == "$":
                close = _find_closing_double_dollar(text, pos + 2)
                if close > 0:
                    out.append(f"$${replace_math_pipes(text[pos + 2 : close - 2])}$$")
                    pos = close
                    continue
                out.append("$$")
                pos += 2
                continue
            close = _find_closing_dollar(text, pos + 1)
            if close > 0:
                inner = text[pos + 1 : close - 1]
                if inner and not inner[0].isspace() and not inner[-1].isspace():
                    out.append(f"${replace_math_pipes(inner)}$")
                    pos = close
                    continue
            out.append("$")
            pos += 1
            continue
        if ch == "|":
            out.append(r"\|")
            pos += 1
            continue
        out.append(ch)
        pos += 1
    return "".join(out)


def _table_grid(
    rows: list[HtmlElement],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> list[list[_TableSlot | None]]:
    grid: list[list[_TableSlot | None]] = []
    for row_idx, tr in enumerate(rows):
        while len(grid) <= row_idx:
            grid.append([])
        col_idx = 0
        for cell in _row_cells(tr):
            while col_idx < len(grid[row_idx]) and grid[row_idx][col_idx] is not None:
                col_idx += 1
            raw_cls = cell.get("class")
            cls_colspan, cls_rowspan, border_t, border_b, nopad_l, nopad_r = (
                _cell_class_meta(raw_cls) if raw_cls else _DEFAULT_CELL_META
            )
            raw_colspan = cell.get("colspan")
            colspan = _clamp_span(raw_colspan) if raw_colspan is not None else cls_colspan
            raw_rowspan = cell.get("rowspan")
            rowspan = _clamp_span(raw_rowspan) if raw_rowspan is not None else cls_rowspan
            raw_text = _escape_table_cell_pipes(
                normalize_prose(
                    _render_inline(
                        cell,
                        base_url=base_url,
                        figure_collector=figure_collector,
                        internal_ref_ids=internal_ref_ids,
                    )
                )
            )
            slot = _TableSlot(
                raw_text,
                row_idx,
                row_idx + rowspan - 1,
                False,
                border_t,
                border_b,
                nopad_l,
                nopad_r,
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


_CELL_WRAPPER_PAIRS = (("<u>", "</u>"), ("<mark>", "</mark>"), ("~~", "~~"))


def _strip_cell_decorations(text: str) -> str:
    """Strip outer inline wrappers (`<u>`, `<mark>`, `~~`, `*`) and trailing cell annotations."""
    cleaned = text.strip()
    while True:
        prev = cleaned
        cleaned = _CELL_ANNOTATION_RE.sub("", cleaned).strip()
        for open_tag, close_tag in _CELL_WRAPPER_PAIRS:
            if (
                cleaned.startswith(open_tag)
                and cleaned.endswith(close_tag)
                and len(cleaned) > len(open_tag) + len(close_tag)
                and close_tag not in cleaned[len(open_tag) : -len(close_tag)]
            ):
                cleaned = cleaned[len(open_tag) : -len(close_tag)].strip()
        cleaned = cleaned.replace("*", "").strip()
        if cleaned == prev:
            return cleaned


def _is_split_number(left: str, right: str) -> bool:
    return bool(
        _INTEGER_PART_RE.match(_strip_cell_decorations(left))
        and _FRACTION_PART_RE.match(_strip_cell_decorations(right))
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
                out[-1] = prev._replace(
                    text=join_emphasis_parts(prev.text, slot.text),
                    rule_above=min(prev.rule_above, slot.rule_above),
                    rule_below=min(prev.rule_below, slot.rule_below),
                )
            # A cell spanning the boundary is already in the column before it.
        joined.append(out)
    return joined


def _is_full_width_row(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when one cell starting in this row spans every column of the table."""
    return (
        len(row) == max_cols
        and row[0] is not None
        and row[0].origin_row == row_idx
        and all(
            slot is not None and slot.spanned_column and slot.origin_row == row_idx
            for slot in row[1:]
        )
    )


def _groups_columns(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when a cell starting in this row spans some of the columns but not all of them.

    A label over every column ("Model details" in the model card of arXiv 2308.12950v3) titles
    the rows below it instead of grouping the columns.
    """
    spans = any(
        slot is not None and slot.spanned_column and slot.origin_row == row_idx for slot in row
    )
    return spans and not _is_full_width_row(row, row_idx, max_cols)


def _cell_boundary_strength(grid: list[list[_TableSlot | None]], row_idx: int, col: int) -> int:
    """Horizontal rule thickness directly above `(row_idx, col)`, or 0 if a rowspan crosses it."""
    row = grid[row_idx]
    slot = row[col] if col < len(row) else None
    if slot is None or slot.origin_row != row_idx:
        return 0
    strength = slot.rule_above
    if row_idx > 0:
        prev_row = grid[row_idx - 1]
        above = prev_row[col] if col < len(prev_row) else None
        if above is not None and above.end_row == row_idx - 1:
            strength = max(strength, above.rule_below)
    return strength


def _row_boundary_strength(grid: list[list[_TableSlot | None]], row_idx: int, max_cols: int) -> int:
    """Minimum horizontal rule thickness across every column above `row_idx` (0 if incomplete).

    Combines row `row_idx`'s top rules (`ltx_border_t*`) with row `row_idx - 1`'s bottom rules
    (`ltx_border_b*`), returning 0 whenever any earlier `rowspan` crosses the boundary or a rule
    covers only a subset of columns (`\\cmidrule`).
    """
    if len(grid[row_idx]) < max_cols:
        return 0
    return min(_cell_boundary_strength(grid, row_idx, col) for col in range(max_cols))


def _rebase_grid_slice(
    grid: list[list[_TableSlot | None]], start: int, end: int
) -> list[list[_TableSlot | None]]:
    """Return `grid[start:end]` with row indices shifted to 0-based and top boundary preserved."""
    if start == 0:
        return grid[:end]
    rebased: list[list[_TableSlot | None]] = []
    for offset, row in enumerate(grid[start:end]):
        new_row: list[_TableSlot | None] = []
        for col, slot in enumerate(row):
            if slot is None:
                new_row.append(None)
                continue
            rule_above = (
                _cell_boundary_strength(grid, start, col) if offset == 0 else slot.rule_above
            )
            new_row.append(
                slot._replace(
                    origin_row=slot.origin_row - start,
                    end_row=slot.end_row - start,
                    rule_above=rule_above,
                )
            )
        rebased.append(new_row)
    return rebased


def _subtable_next_header(
    grid: list[list[_TableSlot | None]],
    rows: list[HtmlElement],
    row_idx: int,
    max_cols: int,
) -> int | None:
    """Return the header row count of a stacked subtable starting at `row_idx`, or None.

    A stacked subtable opens on a full thick/double horizontal boundary (strength >= 2, not cutting
    a `rowspan`) with at least two non-empty column labels (or one column-grouping colspan) and no
    numeric cells, so full-width section banners (arXiv 2505.05741v2 #S3.T1, #S4.T2) and
    single-cell group labels stay in the current table. Both the new header and at least one
    distinct body row must remain.
    """
    row = grid[row_idx]
    if _row_boundary_strength(grid, row_idx, max_cols) < 2 or _holds_numbers(row, row_idx):
        return None
    non_empty = sum(1 for slot in row if slot is not None and not slot.spanned_column and slot.text)
    if non_empty < 2 and not (non_empty == 1 and _groups_columns(row, row_idx, max_cols)):
        return None
    tail_grid = _rebase_grid_slice(grid, row_idx, len(grid))
    tail_rows = rows[row_idx:]
    next_header = _header_row_count(tail_grid, max_cols, tail_rows)
    if next_header == 0 or row_idx + next_header >= len(grid):
        return None
    first_body = tail_grid[next_header]
    has_header_end = (
        _row_boundary_strength(tail_grid, next_header, max_cols) >= 1
        or _holds_numbers(first_body, next_header)
        or _is_in_thead(tail_rows[0])
        or _row_th_flags(tail_rows[0])[2]
    )
    return next_header if has_header_end else None


def _split_stacked_subtables(
    grid: list[list[_TableSlot | None]], rows: list[HtmlElement], max_cols: int
) -> list[tuple[list[list[_TableSlot | None]], list[HtmlElement]]]:
    """Split vertically stacked subtables separated by full-width double/thick label rows.

    LaTeX tables sometimes stack multiple subtables inside one `<table>` separated by `\\toprule`
    or `\\hline\\hline` (arXiv 2012.15671v5 #S5.T1–T3, 2402.19173v1 #S7.T10.5). Only split where
    both sides keep a real column header and at least one body row and no `rowspan` is cut.
    """
    total = len(grid)
    if total < 4:
        return [(grid, rows)]

    cur_header = _header_row_count(grid, max_cols, rows)
    if cur_header == 0:
        return [(grid, rows)]
    splits = [0]
    row_idx = cur_header + 1
    while row_idx <= total - 2:
        next_header = _subtable_next_header(grid, rows, row_idx, max_cols)
        if next_header is not None:
            splits.append(row_idx)
            row_idx += next_header + 1
            continue
        row_idx += 1

    if len(splits) == 1:
        return [(grid, rows)]
    splits.append(total)
    return [(_rebase_grid_slice(grid, s, e), rows[s:e]) for s, e in pairwise(splits)]


def _is_numeric_cell(text: str) -> bool:
    """True when `text` holds a numeric datum (plain, math, ± uncertainty, or delta)."""
    cleaned = _strip_cell_decorations(text)
    if (
        len(cleaned) >= 2
        and cleaned.startswith("$")
        and cleaned.endswith("$")
        and "$" not in cleaned[1:-1]
    ):
        cleaned = cleaned[1:-1].strip()
        cleaned = cleaned.replace(r"\%", "%")
        cleaned = _MATH_SCI_RE.sub(r"e\1", cleaned)
        cleaned = _MATH_PM_RE.sub("±", cleaned)
        cleaned = _MATH_SPACE_RE.sub(" ", cleaned).strip()
    return bool(_NUMERIC_CELL_RE.fullmatch(cleaned))


def _holds_numbers(row: list[_TableSlot | None], row_idx: int) -> bool:
    """True when a cell starting in this row holds a numeric datum: a body row, not labels."""
    return any(
        slot is not None and slot.origin_row == row_idx and _is_numeric_cell(slot.text)
        for slot in row
    )


def _rowspan_crosses(grid: list[list[_TableSlot | None]], row_idx: int) -> bool:
    """True when any cell starting before `row_idx` continues into `row_idx`."""
    if row_idx <= 0 or row_idx >= len(grid):
        return False
    return any(slot is not None and slot.origin_row < row_idx for slot in grid[row_idx])


def _grouped_header_row_count(grid: list[list[_TableSlot | None]], max_cols: int) -> int:
    """Count leading rows grouped by partial colspans above the header's closing boundary.

    When every leading non-numeric grouped row carries a full horizontal boundary above it (as in
    arXiv 2602.00735v1 #Ch0.T3.5.1), or when a full horizontal boundary closes the grouped label
    rows below them (as in arXiv 1612.03144v2 #S5.T5, which omits the top rule above row 0),
    internal rules do not mark the header end so all grouped label rows join (provided no rowspan
    crosses the resulting boundary); otherwise stop at the first full horizontal boundary.
    """
    label_rows = 1
    while label_rows < len(grid) - 1:
        if not _groups_columns(grid[label_rows - 1], label_rows - 1, max_cols):
            break
        if _is_full_width_row(grid[label_rows], label_rows, max_cols) or _holds_numbers(
            grid[label_rows], label_rows
        ):
            break
        label_rows += 1
    if label_rows > 1 and not _rowspan_crosses(grid, label_rows):
        all_ruled_above = all(
            _row_boundary_strength(grid, idx, max_cols) >= 1 for idx in range(label_rows)
        )
        if all_ruled_above or _row_boundary_strength(grid, label_rows, max_cols) >= 1:
            return label_rows

    count = 1
    while count < len(grid) - 1:
        if not _groups_columns(grid[count - 1], count - 1, max_cols):
            break
        if (
            _is_full_width_row(grid[count], count, max_cols)
            or _row_boundary_strength(grid, count, max_cols) >= 1
        ):
            break
        count += 1
    return count


def _is_in_thead(tr: HtmlElement) -> bool:
    parent = tr.getparent()
    return parent is not None and (_tag_name(parent) == "thead" or _has_class(parent, "ltx_thead"))


def _leading_thead_rows(rows: list[HtmlElement]) -> int:
    """Count leading row elements placed directly inside `<thead>` or `span.ltx_thead`."""
    count = 0
    for tr in rows:
        if _is_in_thead(tr):
            count += 1
        else:
            break
    return count


def _row_th_flags(tr: HtmlElement) -> tuple[bool, bool, bool]:
    """Return `(has_th_row, has_nonempty_th_row, has_th_column)` for a row's cells."""
    has_row = False
    has_nonempty_row = False
    has_col = False
    for cell in _row_cells(tr):
        classes = _tag_classes(cell)
        if "ltx_th_column" in classes:
            has_col = True
        if "ltx_th_row" in classes:
            has_row = True
            if any(chunk.strip() for chunk in cell.itertext()):
                has_nonempty_row = True
    return has_row, has_nonempty_row, has_col


def _is_headerless_row_header_table(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> bool:
    """True when leading rows carry `ltx_th_row` without `ltx_th_column` or a header rule.

    Key-value and example tables (arXiv 2203.08773v1 #S4.T7) put row labels in `<th
    class="ltx_th ltx_th_row">` on every row with no column headers; without this check,
    `_ruled_header_row_count` would merge every row above the first internal divider into one
    header row.
    """
    if _is_in_thead(rows[0]):
        return False
    _, has_nonempty_row0, has_col0 = _row_th_flags(rows[0])
    if not has_nonempty_row0 or has_col0:
        return False
    if len(rows) == 1:
        return True
    if _is_in_thead(rows[1]) or _row_boundary_strength(grid, 1, max_cols) >= 1:
        return False
    has_row1, _, has_col1 = _row_th_flags(rows[1])
    return has_row1 and not has_col1


def _ungrouped_header_row_count(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> int:
    """Count leading header rows when row 0 has no partial colspan.

    Checks in order:
    1. Explicit `<thead>` rows, stopping at any full horizontal boundary or numeric row (protecting
       against LaTeXML's `ltx_guessed_headers` pulling body rows below `\\midrule` into `<thead>`,
       arXiv 2512.14480 #S4.F3.fig2.2.1).
    2. Headerless row-header-only tables (`ltx_th_row` without `ltx_th_column` or a row-1 rule).
    3. Non-numeric wrapped headers bounded by a top rule on row 0 and the first full rule below
       (arXiv 2103.00020v1 #S7.T5.2, 2402.19173v1 #S7.T13.5).
    """
    thead_limit = min(_leading_thead_rows(rows), len(grid) - 1)
    if thead_limit > 1:
        count = 1
        while count < thead_limit:
            if (
                _row_boundary_strength(grid, count, max_cols) >= 1
                or _is_full_width_row(grid[count], count, max_cols)
                or _holds_numbers(grid[count], count)
            ):
                break
            count += 1
        if count > 1:
            return count

    if _is_headerless_row_header_table(grid, max_cols, rows):
        return 0

    if _row_boundary_strength(grid, 0, max_cols) >= 1:
        for row_idx in range(1, len(grid)):
            if _row_boundary_strength(grid, row_idx, max_cols) >= 1:
                if row_idx > 1 and all(
                    not _holds_numbers(grid[idx], idx)
                    and not _is_full_width_row(grid[idx], idx, max_cols)
                    for idx in range(row_idx)
                ):
                    return row_idx
                return 1
            if _is_full_width_row(grid[row_idx], row_idx, max_cols):
                return 1
    return 1


def _header_row_count(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> int:
    """How many leading rows form the header: 0 for headerless row-header tables, 1 for a
    full-width title row, or multiple rows merged by column grouping, `<thead>`, or full rules."""
    if _is_full_width_row(grid[0], 0, max_cols):
        return 1
    grouped = _grouped_header_row_count(grid, max_cols)
    if grouped > 1:
        return grouped
    return _ungrouped_header_row_count(grid, max_cols, rows)


def _is_hyphen_wrap(left: str, right: str) -> bool:
    """True when `left` ends with a word-hyphen and `right` resumes the word on the next row."""
    plain_left = strip_edge_emphasis(left, end=True)
    plain_right = strip_edge_emphasis(right, end=False)
    return bool(
        _HYPHEN_WRAP_LEFT_RE.search(plain_left) and _HYPHEN_WRAP_RIGHT_RE.match(plain_right)
    )


def _slot_spans_columns(grid: list[list[_TableSlot | None]], row_idx: int, col: int) -> bool:
    """True when the cell at `(row_idx, col)` spans more than one column in the grid."""
    row = grid[row_idx]
    slot = row[col] if col < len(row) else None
    if slot is None:
        return False
    if slot.spanned_column:
        return True
    if col + 1 < len(row):
        nxt = row[col + 1]
        if nxt is not None and nxt.spanned_column and nxt.origin_row == slot.origin_row:
            return True
    return False


def _merged_header(grid: list[list[_TableSlot | None]], count: int, max_cols: int) -> list[str]:
    """One header cell per column, joining its labels top-down.

    Column groups (a cell spanning multiple columns, or a sub-label separated from its parent by a
    partial `\\cmidrule` in a non-full-rule row, as in arXiv 2512.14480 #S4.T7.3 and 2204.02030
    #S4.T1.2) join with ` / `; same-column wrapped labels join with a space, or directly when a
    word wraps at a trailing hyphen (`Fine-` + `tune` -> `Fine-tune`, arXiv 2212.00776 #A2.T11.5).
    Adjacent fragments carrying the same emphasis level merge into one span.

    A column spanned across every header row without a label of its own (a number split over two
    columns, say) stays blank; a column that has its own label in an earlier header row keeps it
    even when a later header row spans across it (arXiv 2402.19173v1 #S7.T13.5).
    """
    full_rule_rows = {
        row_idx for row_idx in range(count) if _row_boundary_strength(grid, row_idx, max_cols) >= 1
    }
    header: list[str] = []
    for col in range(max_cols):
        last = grid[count - 1][col] if col < len(grid[count - 1]) else None
        has_own_label = any(
            (slot := row[col] if col < len(row) else None) is not None
            and not slot.spanned_column
            and slot.text
            for row in grid[:count]
        )
        if (last is None or last.spanned_column) and not has_own_label:
            header.append("")
            continue
        entries: list[tuple[str, bool, bool]] = []
        for row_idx, row in enumerate(grid[:count]):
            slot = row[col] if col < len(row) else None
            if slot is None or not slot.text:
                continue
            if not entries or entries[-1][0] != slot.text:
                spans_cols = _slot_spans_columns(grid, row_idx, col)
                partial_rule = (
                    _cell_boundary_strength(grid, row_idx, col) >= 1
                    and row_idx not in full_rule_rows
                )
                entries.append((slot.text, spans_cols, partial_rule))
        if not entries:
            header.append("")
            continue
        acc, prev_spans, _ = entries[0]
        for text, spans_cols, partial_rule in entries[1:]:
            if prev_spans or spans_cols or partial_rule:
                sep = " / "
            elif _is_hyphen_wrap(acc, text):
                sep = ""
            else:
                sep = " "
            acc = join_emphasis_parts(acc, text, sep)
            prev_spans = spans_cols
        header.append(_escape_gfm_tildes(acc))
    return header


def _render_subtable(grid: list[list[_TableSlot | None]], rows: list[HtmlElement]) -> str:
    max_cols = max((len(row) for row in grid), default=0)
    if max_cols == 0:
        return ""
    boundaries = _split_number_boundaries(grid, max_cols)
    if boundaries:
        grid = _join_split_numbers(grid, boundaries)
        max_cols -= len(boundaries)

    header_count = _header_row_count(grid, max_cols, rows)
    body_rows: list[list[str]] = []
    for row in grid[header_count:]:
        cells: list[str] = []
        for col in range(max_cols):
            slot = row[col] if col < len(row) else None
            # A row label spanning rows (multirow) repeats in each row it labels; a colspan fills
            # its first column only.
            keep = slot is not None and not slot.spanned_column and slot.origin_row >= header_count
            cells.append(slot.text if keep and slot is not None else "")
        # Drop all-empty body rows (e.g. trailing ltx_border_tt rule rows in arXiv 2412.18716v2).
        if any(cells):
            body_rows.append(cells)

    header_cells = (
        _merged_header(grid, header_count, max_cols) if header_count > 0 else [""] * max_cols
    )
    # Drop spacer columns that are empty in both the header and every body row (arXiv
    # 2103.00020v1 #A1.T10.2, 2402.18614v1 #S3.T1.7), and omit all-empty strut tables
    # (arXiv 2312.10275v2 #p1.1).
    non_empty_cols = [
        col for col in range(max_cols) if header_cells[col] or any(row[col] for row in body_rows)
    ]
    if not non_empty_cols:
        return ""
    header_cells = [header_cells[col] for col in non_empty_cols]
    body_rows = [[row[col] for col in non_empty_cols] for row in body_rows]

    header = "| " + " | ".join(header_cells) + " |"
    separator = "| " + " | ".join("---" for _ in non_empty_cols) + " |"
    body_lines = ["| " + " | ".join(row) + " |" for row in body_rows]
    return "\n".join([header, separator, *body_lines])


def _render_table(
    table: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    if _tag_classes(table) & EQUATION_TABLE_CLASSES:
        return render_equation_table(
            table,
            render_inline=partial(
                _render_inline,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            ),
        )

    rows = _collect_table_rows(table)
    if not rows:
        return ""

    grid = _table_grid(
        rows,
        base_url=base_url,
        figure_collector=figure_collector,
        internal_ref_ids=internal_ref_ids,
    )
    max_cols = max((len(row) for row in grid), default=0)
    if max_cols == 0:
        return ""

    subtables = _split_stacked_subtables(grid, rows, max_cols)
    rendered = [
        part for sub_grid, sub_rows in subtables if (part := _render_subtable(sub_grid, sub_rows))
    ]
    return "\n\n".join(rendered)
