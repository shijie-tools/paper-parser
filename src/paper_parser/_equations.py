import re
from collections.abc import Callable
from typing import Literal, NamedTuple

from bs4 import NavigableString, PageElement, Tag

from paper_parser._dom import _STRIP_TAGS, _collect_table_rows, _row_cells, _tag_classes
from paper_parser._text import normalize_inline_ws

EQUATION_TABLE_CLASSES = frozenset({"ltx_equation", "ltx_equationgroup", "ltx_eqn_table"})
_EQUATION_PAD_CLASSES = frozenset(
    {"ltx_eqn_center_padleft", "ltx_eqn_center_padright", "ltx_eqn_leftpad", "ltx_eqn_rightpad"}
)
_EQUATION_TAG_CLASSES = frozenset({"ltx_tag", "ltx_tag_equation"})

_TEX_ENCODING_RE = re.compile(r"tex", re.IGNORECASE)
_LEADING_DISPLAYSTYLE_RE = re.compile(r"^(?:\\displaystyle\b\s*)+")
_EXISTING_LATEX_TAG_RE = re.compile(r"\\tag\*?\s*\{")
_UNSAFE_TAG_CHARS_RE = re.compile(r"[{}\\$]+")
_DOUBLE_DOLLAR_RE = re.compile(r"\$\$")
_EQN_PUNCT_RE = re.compile(r"^[.,;:()\[\]]+$")
_MAX_EQN_INLINE_PROSE_CHARS = 48

# Renders an element as inline Markdown: _inline's renderer, with the document's base URL bound.
# _inline imports this module, so the renderer comes in as an argument.
type RenderInline = Callable[[Tag], str]


def _is_escaped(text: str, idx: int) -> bool:
    backslashes = 0
    pos = idx - 1
    while pos >= 0 and text[pos] == "\\":
        backslashes += 1
        pos -= 1
    return (backslashes % 2) == 1


def _replace_inner_dollar_math(latex: str) -> str:
    """Rewrite paired inner `$...$` math delimiters as `\\(...\\)`.

    LaTeX allows `$...$` inside text boxes within math (e.g. `\\mbox{${\\mathbb{E}}[\\,C_{j}\\,]$}`
    in arXiv 2505.03349v1, or `\\text{the $m$-th order germ of $F$ at $\\ell$}` in 2405.11943v2).
    In Markdown an unescaped `$` closes inline `$...$` early, while `\\(...\\)` means the same in
    LaTeX and KaTeX. Escaped `\\$` stays literal, bare `$$` outside a single-dollar span stays for
    display-delimiter escaping, and an unpaired `$` leaves the formula unchanged.
    """
    if "$" not in latex:
        return latex
    out: list[str] = []
    in_math = False
    idx = 0
    length = len(latex)
    while idx < length:
        ch = latex[idx]
        if ch == "$" and not _is_escaped(latex, idx):
            if not in_math and idx + 1 < length and latex[idx + 1] == "$":
                out.append("$$")
                idx += 2
                continue
            out.append(r"\)" if in_math else r"\(")
            in_math = not in_math
        else:
            out.append(ch)
        idx += 1
    if in_math:
        return latex
    return "".join(out)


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
    cleaned = _replace_inner_dollar_math(cleaned)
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


def strip_leading_displaystyle(latex: str) -> str:
    """Drop the `\\displaystyle` LaTeXML puts before formulas typeset in display style."""
    return _LEADING_DISPLAYSTYLE_RE.sub("", latex).strip()


def render_math(tag: Tag) -> str:
    latex = extract_math_latex(tag)
    if not latex:
        return ""
    if str(tag.get("display", "")).lower() == "block":
        return f"\n$$\n{latex}\n$$\n"
    return f"${latex}$"


def _is_equation_number_cell(cell: Tag) -> bool:
    if "ltx_eqn_eqno" in _tag_classes(cell):
        return True
    if cell.find("math") is not None:
        return False
    meaningful_children = [
        child
        for child in cell.children
        if (isinstance(child, NavigableString) and str(child).strip())
        or (isinstance(child, Tag) and (child.name or "").lower() not in _STRIP_TAGS)
    ]
    if len(meaningful_children) == 1 and isinstance(meaningful_children[0], Tag):
        return bool(_tag_classes(meaningful_children[0]) & _EQUATION_TAG_CLASSES)
    return False


def _escape_latex_text(raw: str) -> str:
    cleaned = normalize_inline_ws(_UNSAFE_TAG_CHARS_RE.sub("", raw))
    if not cleaned:
        return ""
    return (
        cleaned.replace("&", r"\&")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("_", r"\_")
        .replace("^", r"\^{}")
    )


def _last_line_has_unescaped_percent(latex: str) -> bool:
    last_line = latex.rsplit("\n", 1)[-1]
    return any(ch == "%" and not _is_escaped(last_line, idx) for idx, ch in enumerate(last_line))


def _append_equation_tag(latex: str, eqno_label: str) -> str:
    if _EXISTING_LATEX_TAG_RE.search(latex):
        return latex
    sep = "\n" if _last_line_has_unescaped_percent(latex) else " "
    return f"{latex}{sep}\\tag{{{eqno_label}}}"


def _extract_equation_tag(cell: Tag) -> str | None:
    raw = normalize_inline_ws(cell.get_text(" ", strip=True))
    if not raw:
        return None
    if raw.startswith("(") and raw.endswith(")") and len(raw) >= 2:
        raw = raw[1:-1].strip()
    escaped = _escape_latex_text(raw)
    return escaped or None


def _collect_equation_cell_tokens(
    node: PageElement,
    out: list[tuple[Literal["math", "text"], str]],
    notes: list[str],
    *,
    render_inline: RenderInline,
) -> None:
    if isinstance(node, NavigableString):
        out.append(("text", str(node)))
        return
    if not isinstance(node, Tag):
        return
    name = (node.name or "").lower()
    if name in _STRIP_TAGS:
        return
    if name == "math":
        cleaned_latex = strip_leading_displaystyle(extract_math_latex(node))
        if cleaned_latex:
            out.append(("math", cleaned_latex))
        return
    if "ltx_note" in _tag_classes(node):
        note = render_inline(node)
        if note:
            notes.append(note)
        return
    for child in node.children:
        _collect_equation_cell_tokens(child, out, notes, render_inline=render_inline)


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


def _join_equation_tokens(tokens: list[tuple[Literal["math", "text", "punct"], str]]) -> str:
    parts: list[str] = []
    prev_kind: Literal["math", "text", "punct"] | None = None
    for kind, value in tokens:
        if kind == "punct":
            if parts:
                parts[-1] = f"{parts[-1]}{value}"
            else:
                parts.append(value)
            prev_kind = "punct"
            continue

        if kind == "text":
            safe_text = _escape_latex_text(value)
            if not safe_text:
                continue
            piece = f"\\text{{{safe_text}}}"
            if prev_kind == "math":
                parts.append(f"\\;{piece}")
            elif parts:
                parts.append(f" {piece}")
            else:
                parts.append(piece)
            prev_kind = "text"
            continue

        if prev_kind == "text":
            parts.append(f"\\;{value}")
        elif parts:
            parts.append(f" {value}")
        else:
            parts.append(value)
        prev_kind = "math"
    return "".join(parts).strip()


def _is_empty_equation_pad_cell(cell: Tag, *, require_no_math: bool) -> bool:
    if not (_tag_classes(cell) & _EQUATION_PAD_CLASSES):
        return False
    if require_no_math and cell.find("math") is not None:
        return False
    if cell.find("img") is not None:
        return False
    return not normalize_inline_ws(cell.get_text(" ", strip=True))


def _append_equation_cell(
    cell: Tag,
    row_tokens: list[tuple[Literal["math", "text", "punct"], str]],
    prose_fallbacks: list[str],
    note_fallbacks: list[str],
    *,
    render_inline: RenderInline,
) -> bool:
    """Append one formula cell's tokens (or its fallbacks); return True if it adds math."""
    raw_tokens: list[tuple[Literal["math", "text"], str]] = []
    cell_notes: list[str] = []
    _collect_equation_cell_tokens(cell, raw_tokens, cell_notes, render_inline=render_inline)
    merged = _merge_equation_cell_tokens(raw_tokens)
    if not merged:
        note_fallbacks.extend(cell_notes)
        return False

    cell_has_math = any(kind == "math" for kind, _ in merged)
    non_punct_text_len = sum(
        len(val) for kind, val in merged if kind == "text" and not _EQN_PUNCT_RE.fullmatch(val)
    )

    if cell_has_math and non_punct_text_len > _MAX_EQN_INLINE_PROSE_CHARS:
        rendered_prose = normalize_inline_ws(render_inline(cell))
        if rendered_prose:
            prose_fallbacks.append(rendered_prose)
        return False

    note_fallbacks.extend(cell_notes)
    for kind, val in merged:
        if kind == "math":
            row_tokens.append(("math", val))
        elif _EQN_PUNCT_RE.fullmatch(val):
            row_tokens.append(("punct", val))
        else:
            row_tokens.append(("text", val))
    return cell_has_math


def _render_equation_row_inline(cells: list[Tag], *, render_inline: RenderInline) -> list[str]:
    inline_parts = [
        part
        for cell in cells
        if not _is_empty_equation_pad_cell(cell, require_no_math=False)
        and (part := normalize_inline_ws(render_inline(cell)))
    ]
    line = normalize_inline_ws(" ".join(inline_parts))
    return [line] if line else []


def _render_display_equation_blocks(
    row_tokens: list[tuple[Literal["math", "text", "punct"], str]],
    prose_fallbacks: list[str],
    note_fallbacks: list[str],
    eqno_label: str | None,
) -> list[str]:
    formula_tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    long_text_fallbacks: list[str] = []
    for piece_kind, piece_text in row_tokens:
        if piece_kind == "text" and len(piece_text) > _MAX_EQN_INLINE_PROSE_CHARS:
            long_text_fallbacks.append(piece_text)
        else:
            formula_tokens.append((piece_kind, piece_text))

    combined_latex = _join_equation_tokens(formula_tokens)
    blocks: list[str] = []
    if combined_latex:
        if eqno_label:
            combined_latex = _append_equation_tag(combined_latex, eqno_label)
        blocks.append(f"$$\n{combined_latex}\n$$")
    blocks.extend(prose_fallbacks)
    blocks.extend(long_text_fallbacks)
    # Footnote references cannot sit inside the formula, so they follow it as one paragraph.
    if note_fallbacks:
        blocks.append("".join(note_fallbacks))
    return blocks


def _render_equation_row(tr: Tag, *, render_inline: RenderInline) -> list[str]:
    cells = _row_cells(tr)
    if not cells:
        return []

    eqno_label: str | None = None
    formula_cells: list[Tag] = []
    for cell in cells:
        if not _is_equation_number_cell(cell):
            formula_cells.append(cell)
        elif eqno_label is None:
            eqno_label = _extract_equation_tag(cell)

    row_tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    prose_fallbacks: list[str] = []
    note_fallbacks: list[str] = []
    has_math = False
    for cell in formula_cells:
        if _is_empty_equation_pad_cell(cell, require_no_math=True):
            continue
        if _append_equation_cell(
            cell, row_tokens, prose_fallbacks, note_fallbacks, render_inline=render_inline
        ):
            has_math = True

    if not has_math:
        return _render_equation_row_inline(cells, render_inline=render_inline)
    return _render_display_equation_blocks(row_tokens, prose_fallbacks, note_fallbacks, eqno_label)


def _render_align_cell(cell: Tag, *, render_inline: RenderInline) -> str | None:
    """LaTeX of one align column; None when the cell carries prose, notes or nested tables."""
    tokens: list[tuple[Literal["math", "text", "punct"], str]] = []
    prose_fallbacks: list[str] = []
    note_fallbacks: list[str] = []
    _append_equation_cell(
        cell, tokens, prose_fallbacks, note_fallbacks, render_inline=render_inline
    )
    has_long_text = any(
        kind == "text" and len(value) > _MAX_EQN_INLINE_PROSE_CHARS for kind, value in tokens
    )
    if prose_fallbacks or note_fallbacks or has_long_text:
        return None
    return _join_equation_tokens(tokens)


def _rowspan(cell: Tag) -> int:
    try:
        return max(1, int(str(cell.get("rowspan", "1")).strip()))
    except ValueError:
        return 1


class _AlignRow(NamedTuple):
    """One align row: its `col & col` line, its equation number and how many rows that spans."""

    line: str
    eqno_label: str | None
    eqno_rows: int


def _render_align_row(tr: Tag, *, render_inline: RenderInline) -> _AlignRow | None:
    """One row of an align group, without its tag; None if the row is not plain math."""
    eqno_label: str | None = None
    eqno_rows = 1
    columns: list[str] = []
    for cell in _row_cells(tr):
        if _is_equation_number_cell(cell):
            if eqno_label is None:
                eqno_label = _extract_equation_tag(cell)
                eqno_rows = _rowspan(cell)
            continue
        if _is_empty_equation_pad_cell(cell, require_no_math=True):
            continue
        column = _render_align_cell(cell, render_inline=render_inline)
        if column is None:
            return None
        columns.append(column)
    if not any(columns):
        return None
    return _AlignRow(" & ".join(columns), eqno_label, eqno_rows)


def _number_spans_all_rows(rows: list[Tag]) -> bool:
    """True when the first row's equation-number cell spans every row of the group.

    That is one equation written over several rows, which LaTeXML marks as an
    `ltx_equationgroup` without `ltx_eqn_align` (arXiv 2404.19245v2, #S3.E2): the rows carry the
    same right and left aligned cells as an align group, and one number cell with a rowspan.
    """
    for cell in _row_cells(rows[0]):
        if _is_equation_number_cell(cell):
            return _rowspan(cell) >= len(rows)
    return False


def _render_align_group(table: Tag, rows: list[Tag], *, render_inline: RenderInline) -> str | None:
    """Keep a multi-row LaTeX align group as one aligned block instead of one block per row.

    `align*` (not `align`) so renderers never auto-number rows; numbered rows keep `\\tag`, on the
    last row their number cell spans. Returns None to fall back to per-row rendering when any row
    is not plain math.
    """
    if len(rows) < 2:
        return None
    if "ltx_eqn_align" not in _tag_classes(table) and not _number_spans_all_rows(rows):
        return None
    aligned: list[_AlignRow] = []
    for tr in rows:
        row = _render_align_row(tr, render_inline=render_inline)
        if row is None:
            return None
        aligned.append(row)
    tags: dict[int, str] = {}
    for idx, row in enumerate(aligned):
        if row.eqno_label:
            tags.setdefault(min(idx + row.eqno_rows, len(aligned)) - 1, row.eqno_label)
    lines = [
        _append_equation_tag(row.line, tags[idx]) if idx in tags else row.line
        for idx, row in enumerate(aligned)
    ]
    body = " \\\\\n".join(lines)
    return f"$$\n\\begin{{align*}}\n{body}\n\\end{{align*}}\n$$"


def render_equation_table(table: Tag, *, render_inline: RenderInline) -> str:
    rows = _collect_table_rows(table)
    if not rows:
        return ""
    aligned = _render_align_group(table, rows, render_inline=render_inline)
    if aligned is not None:
        return aligned
    blocks: list[str] = []
    for tr in rows:
        blocks.extend(_render_equation_row(tr, render_inline=render_inline))
    return "\n\n".join(block for block in blocks if block)
