"""Render tables as Markdown tables, and equation tables through `_equations`."""

import re
from functools import partial
from itertools import pairwise
from typing import NamedTuple

from lxml.html import HtmlElement

from paper_parser._dom import (
    _collect_table_rows,
    _has_class,
    _row_cells,
    _tag_classes,
    _tag_name,
)
from paper_parser._equations import EQUATION_TABLE_CLASSES, render_equation_table
from paper_parser._inline import _render_inline
from paper_parser._svg import FigureCollector
from paper_parser._text import _escape_gfm_tildes, is_escaped, normalize_prose

_MAX_TABLE_SPAN = 100

# LaTeXML marks a horizontal rule above a cell (\midrule, \hline, \toprule) with these classes.
_RULE_ABOVE_CLASSES = frozenset({"ltx_border_t", "ltx_border_tt"})
# A table cell holding one number ("52.3", "-0.5", "12%"), emphasis markers aside.
_NUMERIC_CELL_RE = re.compile(r"^[-+±−]?\d[\d.,]*%?$")
# The two halves of a number a table splits on its decimal point to align it: "12" | ".5".
_INTEGER_PART_RE = re.compile(r"^[-+±−]?\d+$")
_FRACTION_PART_RE = re.compile(r"^[.,]\d")
# A hyphenated word wrapped across two header rows in the same column ("Fine-" + "tune" in arXiv
# 2212.00776 #A2.T11.5); excludes spaced dashes ("Score -") and double hyphens ("A--").
_HYPHEN_WRAP_LEFT_RE = re.compile(r"[^\W_][-‐‑]$")
_HYPHEN_WRAP_RIGHT_RE = re.compile(r"^[^\W_]")
_EMPHASIS_MARKERS = ("***", "**", "*")


def _parse_span_attr(tag: HtmlElement, attr: str) -> int:
    raw = tag.get(attr)
    if raw is None:
        return 1
    try:
        value = int(raw.strip())
    except ValueError:
        return 1
    return max(1, min(value, _MAX_TABLE_SPAN))


class _TableSlot(NamedTuple):
    """One grid position: the text of the cell covering it, the row that cell starts in, whether
    the position is a later column of that cell's colspan, whether a horizontal rule (`ltx_border_t`
    or `ltx_border_tt`) or specifically a double rule (`ltx_border_tt`) runs above the cell, and
    whether the cell has no padding on its left or right (a column joined to its neighbour with no
    space between them, `@{}` in the LaTeX column spec)."""

    text: str
    origin_row: int
    spanned_column: bool
    rule_above: bool
    double_rule_above: bool = False
    nopad_left: bool = False
    nopad_right: bool = False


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
            colspan = _parse_span_attr(cell, "colspan")
            rowspan = _parse_span_attr(cell, "rowspan")
            raw_text = normalize_prose(
                _render_inline(
                    cell,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            ).replace("|", r"\|")
            classes = _tag_classes(cell)
            slot = _TableSlot(
                raw_text,
                row_idx,
                False,
                bool(classes & _RULE_ABOVE_CLASSES),
                "ltx_border_tt" in classes,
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


def _is_below_full_rule(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when a rule runs above the row across every column: the rule under the header.

    A rule under one group label only (`\\cmidrule`) leaves the columns outside the group bare.
    """
    return len(row) == max_cols and all(
        slot is not None and slot.origin_row == row_idx and slot.rule_above for slot in row
    )


def _is_below_full_double_rule(row: list[_TableSlot | None], row_idx: int, max_cols: int) -> bool:
    """True when `ltx_border_tt` runs above every column without cutting an earlier `rowspan`."""
    return len(row) == max_cols and all(
        slot is not None and slot.origin_row == row_idx and slot.double_rule_above for slot in row
    )


def _rebase_grid_slice(
    grid: list[list[_TableSlot | None]], start: int, end: int
) -> list[list[_TableSlot | None]]:
    """Return `grid[start:end]` with `origin_row` shifted so indices stay 0-based."""
    if start == 0:
        return grid[:end]
    return [
        [
            slot._replace(origin_row=slot.origin_row - start) if slot is not None else None
            for slot in row
        ]
        for row in grid[start:end]
    ]


def _is_subtable_header_boundary(
    grid: list[list[_TableSlot | None]], row_idx: int, max_cols: int
) -> bool:
    row = grid[row_idx]
    return (
        _is_below_full_double_rule(row, row_idx, max_cols)
        and any(slot is not None and slot.text for slot in row)
        and not _holds_numbers(row, row_idx)
    )


def _split_stacked_subtables(
    grid: list[list[_TableSlot | None]], rows: list[HtmlElement], max_cols: int
) -> list[tuple[list[list[_TableSlot | None]], list[HtmlElement]]]:
    """Split vertically stacked subtables separated by full-width `ltx_border_tt` label rows.

    LaTeX tables sometimes stack multiple subtables inside one `<table>` separated by `\\toprule`
    or `\\hline\\hline` (`ltx_border_tt` on every column: arXiv 2012.15671v5 #S5.T1–T3,
    2402.19173v1 #S7.T10.5). Only split where neither side loses its body rows and no `rowspan`
    is cut.
    """
    total = len(grid)
    if total < 4:
        return [(grid, rows)]

    splits = [0]
    start = 0
    cur_header = _header_row_count(grid, max_cols, rows)
    row_idx = start + cur_header + 1
    while row_idx <= total - 2:
        if _is_subtable_header_boundary(grid, row_idx, max_cols):
            tail_grid = _rebase_grid_slice(grid, row_idx, total)
            next_header = _header_row_count(tail_grid, max_cols, rows[row_idx:])
            splits.append(row_idx)
            start = row_idx
            cur_header = next_header
            row_idx = start + cur_header + 1
            continue
        row_idx += 1

    if len(splits) == 1:
        return [(grid, rows)]
    splits.append(total)
    return [(_rebase_grid_slice(grid, s, e), rows[s:e]) for s, e in pairwise(splits)]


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


def _leading_thead_rows(rows: list[HtmlElement]) -> int:
    """Count leading row elements placed directly inside `<thead>` or `span.ltx_thead`."""
    count = 0
    for tr in rows:
        parent = tr.getparent()
        if parent is not None and (_tag_name(parent) == "thead" or _has_class(parent, "ltx_thead")):
            count += 1
        else:
            break
    return count


def _thead_header_row_count(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> int:
    """Count leading `<thead>` rows that belong to the header when row 0 has no colspan.

    LaTeXML's header guesser (`ltx_guessed_headers`) can pull the first body row below `\\midrule`
    into `<thead>` (arXiv 2512.14480 #S4.F3.fig2.2.1: `Total words | 992 | 992` with
    `ltx_border_t`). Stop before any full horizontal rule or numeric row, and keep a full-width
    title row alone.
    """
    limit = min(_leading_thead_rows(rows), len(grid) - 1)
    if limit <= 1 or _is_full_width_row(grid[0], 0, max_cols):
        return 1
    count = 1
    while count < limit:
        if _is_below_full_rule(grid[count], count, max_cols) or _holds_numbers(grid[count], count):
            break
        count += 1
    return count


def _ruled_header_row_count(grid: list[list[_TableSlot | None]], max_cols: int) -> int:
    """Count leading non-numeric rows bounded by a top rule on row 0 and the first full rule below.

    LaTeX tables wrap long single-column headers over two rows between `\\toprule` and `\\midrule`
    without using `\\multicolumn` (arXiv 2103.00020v1 #S7.T5.2, #S7.T6.2, #A5.T14.2), or place a
    shared sub-label below row 0 without a colspan in row 0 (arXiv 2402.19173v1 #S7.T13.5).
    """
    if not _is_below_full_rule(grid[0], 0, max_cols) or _is_full_width_row(grid[0], 0, max_cols):
        return 1
    for row_idx in range(1, len(grid)):
        if _is_below_full_rule(grid[row_idx], row_idx, max_cols):
            if row_idx > 1 and all(not _holds_numbers(grid[idx], idx) for idx in range(row_idx)):
                return row_idx
            return 1
    return 1


def _header_row_count(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> int:
    """How many leading rows form the header: the first, then each next row while the row above
    groups columns under one label (a colspan narrower than the table) and no rule across the
    table separates the two rows.

    That is a header of several levels ("HumanEval" over "pass@1 | pass@10"), which a Markdown
    table, having a single header row, can only show merged. The rules come from LaTeXML's
    `ltx_border_t` classes (arXiv 2308.12950v3, #A7.T17.3: two rows of numeric sub-labels above
    the rule).

    A table ruled across above every one of its leading label rows, from the top, has no rule
    that marks the header's end (arXiv 2602.00735v1, #Ch0.T3.5.1). There the label rows are the
    header. When no colspan groups the first row, leading non-numeric unruled rows in `<thead>` or
    a block of non-numeric rows between a top rule and the first full rule below it form the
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
    if count > 1:
        return count
    thead_count = _thead_header_row_count(grid, max_cols, rows)
    if thead_count > 1:
        return thead_count
    return _ruled_header_row_count(grid, max_cols)


def _has_emphasis_run(text: str, length: int, *, opening: bool) -> bool:
    """True when `text` has an unescaped run of `length` `*` acting as an opener or closer."""
    idx = 0
    end = len(text)
    while idx < end:
        if text[idx] != "*" or is_escaped(text, idx):
            idx += 1
            continue
        run_end = idx + 1
        while run_end < end and text[run_end] == "*":
            run_end += 1
        if run_end - idx == length:
            if opening and run_end < end and not text[run_end].isspace():
                return True
            if not opening and idx > 0 and not text[idx - 1].isspace():
                return True
        idx = run_end
    return False


def _ends_with_emphasis(text: str, marker: str) -> bool:
    length = len(marker)
    if (
        not text.endswith(marker)
        or text.endswith(marker + "*")
        or is_escaped(text, len(text) - length)
    ):
        return False
    body = text[:-length]
    return bool(body) and not body[-1].isspace() and _has_emphasis_run(body, length, opening=True)


def _starts_with_emphasis(text: str, marker: str) -> bool:
    length = len(marker)
    if not text.startswith(marker) or text.startswith(marker + "*"):
        return False
    body = text[length:]
    return bool(body) and not body[0].isspace() and _has_emphasis_run(body, length, opening=False)


def _is_hyphen_wrap(left: str, right: str) -> bool:
    """True when `left` ends with a word-hyphen and `right` resumes the word on the next row."""
    plain_left = left
    for marker in _EMPHASIS_MARKERS:
        if _ends_with_emphasis(plain_left, marker):
            plain_left = plain_left[: -len(marker)]
            break
    plain_right = right
    for marker in _EMPHASIS_MARKERS:
        if _starts_with_emphasis(plain_right, marker):
            plain_right = plain_right[len(marker) :]
            break
    return bool(
        _HYPHEN_WRAP_LEFT_RE.search(plain_left) and _HYPHEN_WRAP_RIGHT_RE.match(plain_right)
    )


def _join_header_parts(left: str, right: str, sep: str) -> str:
    """Join adjacent header fragments, merging matching emphasis runs across the boundary."""
    for marker in _EMPHASIS_MARKERS:
        if _ends_with_emphasis(left, marker) and _starts_with_emphasis(right, marker):
            return left[: -len(marker)] + sep + right[len(marker) :]
    return f"{left}{sep}{right}"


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
        row_idx for row_idx in range(count) if _is_below_full_rule(grid[row_idx], row_idx, max_cols)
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
                    slot.origin_row == row_idx and slot.rule_above and row_idx not in full_rule_rows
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
            acc = _join_header_parts(acc, text, sep)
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

    header_cells = _merged_header(grid, header_count, max_cols)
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
