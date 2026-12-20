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
from paper_parser._text import (
    _escape_gfm_tildes,
    _find_closing_backticks,
    _find_closing_dollar,
    is_escaped,
    normalize_prose,
)

_MAX_TABLE_SPAN = 100

# LaTeXML marks a horizontal rule above a cell (\midrule, \hline, \toprule) with these classes
# (including `ltx_border_ttt` for thick booktabs `\toprule`, arXiv 2106.09685v2 #S5.T4, #S7.T5).
_RULE_ABOVE_CLASSES = frozenset({"ltx_border_t", "ltx_border_tt", "ltx_border_ttt"})
# LaTeX delimiter-sizing prefixes that consume a single following delimiter token (`\left|` ->
# `\left\vert`, `\left\|` -> `\left\Vert`, `\left||x|\right|` -> `\left\vert\vert x\vert\right\vert`
# without merging the two bars into `\Vert`).
_MATH_DELIM_PREFIX_COMMANDS = frozenset(
    {
        r"\left",
        r"\right",
        r"\middle",
        r"\big",
        r"\Big",
        r"\bigg",
        r"\Bigg",
        r"\bigl",
        r"\bigr",
        r"\bigm",
        r"\Bigl",
        r"\Bigr",
        r"\Bigm",
        r"\biggl",
        r"\biggr",
        r"\biggm",
        r"\Biggl",
        r"\Biggr",
        r"\Biggm",
    }
)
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


def _clamp_span(raw: str) -> int:
    try:
        value = int(raw.strip())
    except ValueError:
        return 1
    return max(1, min(value, _MAX_TABLE_SPAN))


def _parse_span(tag: HtmlElement, classes: frozenset[str], attr: str) -> int:
    raw = tag.get(attr)
    if raw is not None:
        return _clamp_span(raw)
    # Span-based LaTeXML tables (<span class="ltx_td">) cannot carry HTML colspan/rowspan
    # attributes and encode spans as `ltx_colspan_N` / `ltx_rowspan_N` (arXiv 1910.11555v2 #S4.T2).
    prefix = f"ltx_{attr}_"
    span = 1
    for cls in classes:
        if cls.startswith(prefix):
            span = max(span, _clamp_span(cls[len(prefix) :]))
    return span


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


def _find_closing_double_dollar(text: str, start: int) -> int:
    """Index right after the closing unescaped `$$` of a display math span, or -1."""
    pos = start
    end = len(text)
    while pos < end:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "$" and pos + 1 < end and text[pos + 1] == "$":
            return pos + 2
        pos += 1
    return -1


def _replace_math_pipes(latex: str) -> str:
    """Replace vertical bars in table-cell math with `\\vert` / `\\Vert`.

    GFM pipe tables split on unescaped `|` while remark-gfm + remark-math / KaTeX keep `\\|`
    verbatim inside `$...$` (turning `$|\\Theta|$` into double-bar norm `$\\|\\Theta\\|$`, and
    `$||W_{q}||_{F}$` into quadruple bars `$\\|\\|W_{q}\\|\\|_{F}$`; arXiv 2106.09685v2 #S3.T1,
    #S7.T7). Rewriting `|` / `||` / `\\|` to `\\vert` / `\\Vert` removes raw `|` from math while
    preserving LaTeX/KaTeX semantics.
    """
    if "|" not in latex:
        return latex
    out: list[str] = []
    pos = 0
    end = len(latex)
    after_delim_prefix = False
    while pos < end:
        ch = latex[pos]
        if ch == "\\":
            if pos + 1 < end and latex[pos + 1] == "|":
                out.append(r"\Vert")
                pos += 2
                if pos < end and latex[pos].isascii() and latex[pos].isalpha():
                    out.append(" ")
                after_delim_prefix = False
                continue
            if pos + 1 < end and latex[pos + 1].isascii() and latex[pos + 1].isalpha():
                cmd_end = pos + 2
                while (
                    cmd_end < end
                    and latex[cmd_end].isascii()
                    and (latex[cmd_end].isalpha() or latex[cmd_end] == "@")
                ):
                    cmd_end += 1
                cmd = latex[pos:cmd_end]
                out.append(cmd)
                after_delim_prefix = cmd in _MATH_DELIM_PREFIX_COMMANDS
                pos = cmd_end
                continue
            step = 2 if pos + 1 < end else 1
            out.append(latex[pos : pos + step])
            pos += step
            after_delim_prefix = False
            continue
        if ch == "|":
            if not after_delim_prefix and pos + 1 < end and latex[pos + 1] == "|":
                out.append(r"\Vert")
                pos += 2
            else:
                out.append(r"\vert")
                pos += 1
            if pos < end and latex[pos].isascii() and latex[pos].isalpha():
                out.append(" ")
            after_delim_prefix = False
            continue
        out.append(ch)
        if not ch.isspace():
            after_delim_prefix = False
        pos += 1
    return "".join(out)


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
                    out.append(f"$${_replace_math_pipes(text[pos + 2 : close - 2])}$$")
                    pos = close
                    continue
                out.append("$$")
                pos += 2
                continue
            close = _find_closing_dollar(text, pos + 1)
            if close > 0:
                inner = text[pos + 1 : close - 1]
                if inner and not inner[0].isspace() and not inner[-1].isspace():
                    out.append(f"${_replace_math_pipes(inner)}$")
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
            classes = _tag_classes(cell)
            colspan = _parse_span(cell, classes, "colspan")
            rowspan = _parse_span(cell, classes, "rowspan")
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


def _subtable_next_header(
    grid: list[list[_TableSlot | None]],
    rows: list[HtmlElement],
    row_idx: int,
    max_cols: int,
) -> int | None:
    """Return the header row count of a stacked subtable starting at `row_idx`, or None.

    A stacked subtable opens on a full double rule (`ltx_border_tt` not cutting a `rowspan`) with
    at least two non-empty column labels (or one column-grouping colspan) and no numeric cells, so
    full-width section banners (arXiv 2505.05741v2 #S3.T1, #S4.T2) and single-cell group labels
    stay in the current table. Both the new header and at least one distinct body row must remain.
    """
    row = grid[row_idx]
    if not _is_below_full_double_rule(row, row_idx, max_cols) or _holds_numbers(row, row_idx):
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
        _is_below_full_rule(first_body, next_header, max_cols)
        or _holds_numbers(first_body, next_header)
        or _is_in_thead(tail_rows[0])
        or _row_th_flags(tail_rows[0])[2]
    )
    return next_header if has_header_end else None


def _split_stacked_subtables(
    grid: list[list[_TableSlot | None]], rows: list[HtmlElement], max_cols: int
) -> list[tuple[list[list[_TableSlot | None]], list[HtmlElement]]]:
    """Split vertically stacked subtables separated by full-width `ltx_border_tt` label rows.

    LaTeX tables sometimes stack multiple subtables inside one `<table>` separated by `\\toprule`
    or `\\hline\\hline` (`ltx_border_tt` on every column: arXiv 2012.15671v5 #S5.T1–T3,
    2402.19173v1 #S7.T10.5). Only split where both sides keep a real column header and at least one
    body row and no `rowspan` is cut.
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
    if _is_in_thead(rows[1]) or _is_below_full_rule(grid[1], 1, max_cols):
        return False
    has_row1, _, has_col1 = _row_th_flags(rows[1])
    return has_row1 and not has_col1


def _thead_header_row_count(
    grid: list[list[_TableSlot | None]], max_cols: int, rows: list[HtmlElement]
) -> int:
    """Count leading `<thead>` rows that belong to the header when row 0 has no colspan.

    LaTeXML's header guesser (`ltx_guessed_headers`) can pull the first body row below `\\midrule`
    into `<thead>` (arXiv 2512.14480 #S4.F3.fig2.2.1: `Total words | 992 | 992` with
    `ltx_border_t`). Stop before any full horizontal rule or numeric row.
    """
    limit = min(_leading_thead_rows(rows), len(grid) - 1)
    if limit <= 1:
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
    if not _is_below_full_rule(grid[0], 0, max_cols):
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
    """How many leading rows form the header: 0 for headerless row-header tables, 1 for a
    full-width title row, or multiple rows merged when leading rows group columns under a colspan,
    form an unruled non-numeric `<thead>`, or sit between a top rule and the first full rule below.
    """
    if _is_full_width_row(grid[0], 0, max_cols):
        return 1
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
    if _is_headerless_row_header_table(grid, max_cols, rows):
        return 0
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
    if not text.endswith(marker) or is_escaped(text, len(text) - length):
        return False
    if text.endswith(marker + "*") and not is_escaped(text, len(text) - length - 1):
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
