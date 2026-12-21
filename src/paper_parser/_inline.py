"""Render inline content as Markdown: emphasis, code, links, math, SVG, scripts and captions."""

import re
from typing import NamedTuple
from urllib.parse import urlsplit

from lxml.html import HtmlElement

from paper_parser._dom import (
    _SCRIPT_CLASSES,
    Node,
    _find_first_tag,
    _has_whitespace_or_control_chars,
    _is_script,
    _iter_children,
    _normalize_http_base_url,
    _tag_classes,
    _tag_name,
)
from paper_parser._equations import render_math
from paper_parser._footnotes import NOTE_LABEL_ATTR, _is_note, _render_ltx_note
from paper_parser._images import _render_image, _render_image_object
from paper_parser._svg import FigureCollector, render_inline_svg
from paper_parser._text import (
    EMPH_CLOSE,
    EMPH_OPEN,
    LINE_BREAK,
    STRIKE_DELIM,
    _escape_emphasis_chars,
    _escape_link_label,
    _find_closing_backticks,
    inline_code_ticks,
    is_escaped,
    join_inline,
    normalize_inline_ws,
    normalize_prose,
    resolve_emphasis,
)

_LTX_TAG_CLASS_RE = re.compile(r"^ltx_tag")
# Whitespace and line breaks at either end of emphasised text, which stay outside the markers.
_EMPHASIS_EDGES_RE = re.compile(rf"^([\s{LINE_BREAK}]*)(.*?)([\s{LINE_BREAK}]*)$", re.DOTALL)
# A line break in code, with the newline LaTeXML writes before it in the source and any
# whitespace after it ("benbatten/\n<br>TightVerification", arXiv 2401.11627v2, #footnotex2.2).
# A space before the break with no newline is the code's own.
_CODE_BREAK_RE = re.compile(rf"(?:[\r\n]\s*)?{LINE_BREAK}\s*")
_CAPTION_LABEL_RE = re.compile(
    r"^(?P<label>(?:Figure|Fig\.|Table|Algorithm|Listing)\s+[A-Za-z0-9.]+)\s*(?P<sep>[:.])?\s*(?P<rest>.*)$",
    re.IGNORECASE | re.DOTALL,
)
# Whitespace and line breaks LaTeXML inserts inside rendered `\url{}` / `hyperref` anchor text.
_URL_BREAK_WS_RE = re.compile(rf"[\s{LINE_BREAK}]+")
# HTML and LaTeXML strikethrough markup: `<del>`, `<s>`, `<strike>`, ulem `\sout`
# (`ltx_ulem_sout`, arXiv 1905.11006v2 #S4.F3), and soul `\st` (`ltx_soul_st`).
_STRIKETHROUGH_TAGS = frozenset({"del", "s", "strike"})
_STRIKETHROUGH_CLASSES = frozenset({"ltx_ulem_sout", "ltx_soul_st"})
_EMPHASIS_TAGS = frozenset({"strong", "b", "em", "i"})


def _is_strikethrough(name: str, classes: frozenset[str]) -> bool:
    return name in _STRIKETHROUGH_TAGS or bool(classes & _STRIKETHROUGH_CLASSES)


def _render_special_inline(
    node: HtmlElement,
    name: str,
    classes: frozenset[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None,
) -> str | None:
    """Render inline elements with dedicated handling; None means render children as text."""
    if name == "svg":
        return render_inline_svg(node, figure_collector=figure_collector)
    if "ltx_note" in classes:
        return _render_ltx_note(node, base_url=base_url, render_inline=_render_inline)
    if "ltx_note_type" in classes:
        return ""
    if name in ("sup", "sub") and (classes & _SCRIPT_CLASSES):
        return _render_script(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            internal_ref_ids=internal_ref_ids,
        )
    if name == "img":
        return _render_image(node, base_url=base_url)
    if name == "object":
        return _render_image_object(node, base_url=base_url)
    return None


def _render_script(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render a superscript or subscript in text as `<sup>` / `<sub>` around its plain content.

    Emphasis inside is dropped: LaTeXML italicises symbols there ("SoA.<sup>†</sup>", arXiv
    2401.11627v2), and `*` markers next to a word do not open emphasis ("Model*(128)*"). `*` and
    `_` in its text outside math are escaped.
    """
    name = _tag_name(node)
    inner = join_inline(
        _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            emphasis=False,
            escape_emphasis=True,
            internal_ref_ids=internal_ref_ids,
        )
        for child in _iter_children(node)
    )
    text = normalize_inline_ws(inner)
    return f"<{name}>{text}</{name}>" if text else ""


def _wrap_emphasis(inner: str, marker: str) -> str:
    """Wrap inner in a Markdown emphasis marker, leaving its outer whitespace and breaks outside.

    Markers carry internal noncharacter sentinels (`EMPH_OPEN`/`EMPH_CLOSE`) so `resolve_emphasis`
    can repair CommonMark §6.2 flanking failures once sibling text is joined (e.g.
    `<span class="ltx_font_italic">latent-</span>GLAT` in arXiv 2204.02030 -> `*latent*-GLAT`).
    """
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{EMPH_OPEN}{marker}{EMPH_OPEN}{core}{EMPH_CLOSE}{marker}{EMPH_CLOSE}{trail}"


def _wrap_strikethrough(inner: str) -> str:
    """Wrap inner in sentinel-marked strikethrough delimiters, keeping outer whitespace outside."""
    edges = _EMPHASIS_EDGES_RE.match(inner)
    if edges is None or not edges.group(2):
        return inner
    lead, core, trail = edges.groups()
    return f"{lead}{STRIKE_DELIM}{core}{STRIKE_DELIM}{trail}"


def _inline_code(inner: str) -> str:
    # A break in code splits a long token over two lines ("https://github.com/benbatten/
    # <br>TightVerification...", arXiv 2401.11627v2), so the two halves join.
    cleaned = _CODE_BREAK_RE.sub("", inner).strip()
    if not cleaned:
        return ""
    ticks = inline_code_ticks(cleaned)
    pad = " " if cleaned.startswith("`") or cleaned.endswith("`") else ""
    return f"{ticks}{pad}{cleaned}{pad}{ticks}"


def _render_code_piece(text: str) -> str:
    """Render one non-script run of a code span, keeping outer spaces outside backticks."""
    joined = _CODE_BREAK_RE.sub("", text)
    core = joined.strip()
    if not core:
        return joined
    lead = joined[: len(joined) - len(joined.lstrip())]
    trail = joined[len(joined.rstrip()) :]
    return f"{lead}{_inline_code(core)}{trail}"


def _is_code_span(name: str, classes: frozenset[str], *, font_spans: bool, in_code: bool) -> bool:
    if in_code:
        return False
    return name == "code" or (
        font_spans
        and name == "span"
        and ("ltx_font_typewriter" in classes or "ltx_lstlisting" in classes)
    )


def _render_code_span(
    node: HtmlElement,
    *,
    is_typewriter: bool,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render `<code>` or a LaTeXML typewriter span, keeping notes after and scripts outside.

    LaTeXML puts `<sup>` and `<sub>` inside typewriter spans (e.g. `rf+sa-CNN<sup>∗</sup>(Simul.)`
    in arXiv 2406.07843v3, #S4.T2.2.4.1.1); inside backticks those tags would read as literal text,
    so code closes before each script and reopens after it.
    """
    runs: list[tuple[bool, list[str]]] = []
    code_buf: list[str] = []
    notes_out: list[str] = []
    has_script = False
    has_math = False

    def _flush_code() -> None:
        if code_buf:
            runs.append((False, code_buf.copy()))
            code_buf.clear()

    for child in _iter_children(node):
        if _is_note(child):
            # A footnote on code text is no code (\texttt{pandas\footnote{...}}, arXiv
            # 2308.12950v3): its reference follows the code span.
            notes_out.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    font_spans=font_spans,
                    emphasis=emphasis,
                    internal_ref_ids=internal_ref_ids,
                )
            )
        elif _is_script(child):
            script = _render_script(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
            if script:
                _flush_code()
                has_script = True
                runs.append((True, [script]))
        else:
            if (
                is_typewriter
                and not has_math
                and isinstance(child, HtmlElement)
                and (_tag_name(child) == "math" or _find_first_tag(child, "math") is not None)
            ):
                has_math = True
            code_buf.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    font_spans=False,
                    emphasis=False,
                    escape_emphasis=False,
                    in_code=True,
                )
            )
    _flush_code()
    after = "".join(notes_out)

    # LaTeXML's typewriter text; with a <math> element in it, code would show the TeX raw.
    if is_typewriter and has_math:
        return join_inline(part for _, parts in runs for part in parts) + after
    if not has_script:
        return _inline_code("".join(part for _, parts in runs for part in parts)) + after
    rendered = "".join(
        parts[0] if is_script else _render_code_piece("".join(parts)) for is_script, parts in runs
    ).strip()
    return rendered + after


def _urls_match(candidate: str, href: str) -> bool:
    try:
        pa = urlsplit(candidate)
        pb = urlsplit(href)
    except ValueError:
        return False
    return (
        pa.scheme.lower() == pb.scheme.lower()
        and pa.netloc.lower() == pb.netloc.lower()
        and pa.path.rstrip("/") == pb.path.rstrip("/")
        and pa.query == pb.query
        and pa.fragment == pb.fragment
    )


def _strip_single_code_span(text: str) -> str | None:
    if not text.startswith("`"):
        return None
    fence_len = len(text) - len(text.lstrip("`"))
    if _find_closing_backticks(text, fence_len, fence_len) != len(text):
        return None
    body = text[fence_len:-fence_len]
    if len(body) >= 2 and body.startswith(" ") and body.endswith(" ") and body.strip():
        body = body[1:-1]
    return body


def _render_link_text(
    node: HtmlElement,
    classes: frozenset[str],
    inner: str,
    *,
    internal_ref_ids: frozenset[str] | None,
    in_code: bool,
) -> str:
    """Render `<a>` as plain text (repairing split `http(s)` URLs) or an internal `#id` link."""
    stripped = inner.strip()
    if not stripped:
        return ""
    raw_href = node.get("href")
    if not raw_href:
        return stripped
    cleaned_href = raw_href.strip()
    if not cleaned_href:
        return stripped
    if (
        internal_ref_ids is not None
        and not in_code
        and "ltx_ref" in classes
        and cleaned_href.startswith("#")
    ):
        target_id = cleaned_href[1:]
        if (
            target_id
            and not _has_whitespace_or_control_chars(target_id)
            and target_id in internal_ref_ids
            and not any(NOTE_LABEL_ATTR in el.attrib for el in node.iter() if el is not node)
        ):
            edges = _EMPHASIS_EDGES_RE.match(stripped)
            if edges is None or not edges.group(2):
                return stripped
            lead, core, trail = edges.groups()
            label = _escape_link_label(resolve_emphasis(core))
            safe_target = target_id.replace("\\", "%5C").replace("(", "%28").replace(")", "%29")
            return f"{lead.strip()}[{label}](#{safe_target}){trail.strip()}"
        return stripped
    if stripped == cleaned_href or cleaned_href[0] not in ("h", "H"):
        return stripped
    href = _normalize_http_base_url(cleaned_href)
    if href is None:
        return stripped
    code_body = _strip_single_code_span(stripped)
    target = code_body if code_body is not None else stripped
    if "." not in target and ":" not in target:
        return stripped
    collapsed = _URL_BREAK_WS_RE.sub("", target)
    matches = _urls_match(collapsed, href) or (
        bool(_URL_BREAK_WS_RE.search(target))
        and _urls_match(f"{urlsplit(href).scheme}://{collapsed}", href)
    )
    if matches:
        return _inline_code(href) if code_body is not None else href
    return stripped


def _wrap_inline_text(
    node: HtmlElement,
    name: str,
    classes: frozenset[str],
    inner: str,
    *,
    emphasis: bool,
    internal_ref_ids: frozenset[str] | None,
    in_code: bool,
) -> str:
    """Apply Markdown emphasis / link-text formatting to rendered children."""
    if name in ("strong", "b"):
        return _wrap_emphasis(inner, "**") if emphasis else inner
    if name in ("em", "i"):
        return _wrap_emphasis(inner, "*") if emphasis else inner
    if name == "a":
        return _render_link_text(
            node,
            classes,
            inner,
            internal_ref_ids=internal_ref_ids,
            in_code=in_code,
        )
    return inner


class _Font(NamedTuple):
    bold: bool = False
    italic: bool = False


_FONT_CLASSES = frozenset(
    {"ltx_font_bold", "ltx_font_medium", "ltx_font_italic", "ltx_font_upright"}
)


def _font_within(classes: frozenset[str], outer: _Font) -> _Font:
    return _Font(
        bold=("ltx_font_bold" in classes or outer.bold) and "ltx_font_medium" not in classes,
        italic=("ltx_font_italic" in classes or outer.italic) and "ltx_font_upright" not in classes,
    )


def _merge_font_runs(runs: list[tuple[str, _Font]]) -> list[tuple[str, _Font]]:
    merged: list[tuple[str, _Font]] = []
    for text, run_font in runs:
        if merged and merged[-1][1] == run_font:
            merged[-1] = (join_inline((merged[-1][0], text)), run_font)
        else:
            merged.append((text, run_font))
    return merged


def _font_runs(
    node: HtmlElement,
    font: _Font,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    escape_emphasis: bool = False,
    in_strikethrough: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> list[tuple[str, _Font]]:
    runs: list[tuple[str, _Font]] = []
    for child in _iter_children(node):
        if isinstance(child, HtmlElement) and _tag_name(child) == "span":
            child_classes = _tag_classes(child)
            if child_classes & _FONT_CLASSES:
                inner_font = _font_within(child_classes, font)
                if not in_strikethrough and bool(child_classes & _STRIKETHROUGH_CLASSES):
                    base_font = _Font(
                        bold=font.bold and inner_font.bold,
                        italic=font.italic and inner_font.italic,
                    )
                    inner_runs = _merge_font_runs(
                        _font_runs(
                            child,
                            inner_font,
                            base_url=base_url,
                            figure_collector=figure_collector,
                            escape_emphasis=escape_emphasis,
                            in_strikethrough=True,
                            internal_ref_ids=internal_ref_ids,
                        )
                    )
                    runs.append(
                        (_wrap_strikethrough(_nest_emphasis(inner_runs, base_font)), base_font)
                    )
                    continue
                runs.extend(
                    _font_runs(
                        child,
                        inner_font,
                        base_url=base_url,
                        figure_collector=figure_collector,
                        escape_emphasis=escape_emphasis,
                        in_strikethrough=in_strikethrough,
                        internal_ref_ids=internal_ref_ids,
                    )
                )
                continue
        # A superscript keeps no emphasis, so it sits outside the markers:
        # "**Ben Batten**<sup>∗</sup>" (arXiv 2401.11627v2, #p2.1).
        run_font = _Font() if _is_script(child) else font
        rendered = _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis or run_font.bold or run_font.italic,
            in_strikethrough=in_strikethrough,
            internal_ref_ids=internal_ref_ids,
        )
        runs.append((rendered, run_font))
    return runs


def _stretch_end(runs: list[tuple[str, _Font]], start: int, *, bold: bool) -> int:
    """The index after the runs from start on that are all bold (bold=True) or all italic."""
    end = start
    while end < len(runs) and (runs[end][1].bold if bold else runs[end][1].italic):
        end += 1
    return end


def _nest_emphasis(runs: list[tuple[str, _Font]], outer: _Font) -> str:
    """Wrap runs in emphasis markers that nest the way CommonMark reads them back.

    Where bold and italic overlap, the one covering more runs from here opens first and the other
    nests inside it; on a tie italic is outside: bold italic then italic gives `***a** b*`, bold
    italic alone `***a***`.
    """
    parts: list[str] = []
    idx = 0
    while idx < len(runs):
        text, font = runs[idx]
        new_bold = font.bold and not outer.bold
        new_italic = font.italic and not outer.italic
        if not (new_bold or new_italic):
            parts.append(text)
            idx += 1
            continue
        bold_end = _stretch_end(runs, idx, bold=True) if new_bold else idx
        italic_end = _stretch_end(runs, idx, bold=False) if new_italic else idx
        if italic_end >= bold_end:
            inner = _nest_emphasis(runs[idx:italic_end], outer._replace(italic=True))
            parts.append(_wrap_emphasis(inner, "*"))
            idx = italic_end
        else:
            inner = _nest_emphasis(runs[idx:bold_end], outer._replace(bold=True))
            parts.append(_wrap_emphasis(inner, "**"))
            idx = bold_end
    return join_inline(parts)


def _render_font_span(
    node: HtmlElement,
    classes: frozenset[str],
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    escape_emphasis: bool = False,
    in_strikethrough: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render a LaTeXML bold/italic span (\\textbf, \\textit) as Markdown emphasis.

    Spans nest, and an inner \\textmd or \\textup span switches bold or italic back off
    ("**38.3** (+5.6)", arXiv 2112.12750v1), so the markers follow each run's font.
    """
    font = _font_within(classes, _Font())
    merged = _merge_font_runs(
        _font_runs(
            node,
            font,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis,
            in_strikethrough=in_strikethrough,
            internal_ref_ids=internal_ref_ids,
        )
    )
    return _nest_emphasis(merged, _Font())


def _append_inline_part(out: list[str], part: str) -> None:
    if out and part[0] == "$" and out[-1][-1] == "$" and not is_escaped(out[-1], len(out[-1]) - 1):
        out.append(" ")
    out.append(part)


def _render_inline_children(
    node: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    font_spans: bool,
    emphasis: bool,
    escape_emphasis: bool,
    in_code: bool,
    in_strikethrough: bool,
    internal_ref_ids: frozenset[str] | None,
) -> str:
    """Render direct text and child elements without generator or `str`-recursion frames."""
    parts: list[str] = []
    text = node.text
    if text:
        parts.append(_escape_emphasis_chars(text) if escape_emphasis else text)
    for child in node:
        rendered = _render_inline(
            child,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=escape_emphasis,
            in_code=in_code,
            in_strikethrough=in_strikethrough,
            internal_ref_ids=internal_ref_ids,
        )
        if rendered:
            _append_inline_part(parts, rendered)
        tail = child.tail
        if tail:
            _append_inline_part(parts, _escape_emphasis_chars(tail) if escape_emphasis else tail)
    if len(parts) > 1:
        return "".join(parts)
    return parts[0] if parts else ""


def _render_inline(
    node: Node,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    font_spans: bool = True,
    emphasis: bool = True,
    escape_emphasis: bool = False,
    in_code: bool = False,
    in_strikethrough: bool = False,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    """Render node as inline Markdown; font_spans False leaves LaTeXML bold/italic/typewriter text
    plain, for headings, caption labels and references, and emphasis False also leaves `<em>`,
    `<strong>` and `ltx_ulem_sout` plain."""
    if isinstance(node, str):
        return _escape_emphasis_chars(node) if escape_emphasis else node

    name = _tag_name(node)
    if name == "math":
        return render_math(node)
    if name == "br":
        return LINE_BREAK
    # Fast path for the most frequent LaTeXML leaf wrapper (`<span class="ltx_text">word</span>`):
    # avoids class lookup and helper dispatch for plain text leaves.
    if name == "span" and len(node) == 0 and node.get("class") in (None, "ltx_text"):
        text = node.text
        if not text:
            return ""
        return _escape_emphasis_chars(text) if escape_emphasis else text

    classes = _tag_classes(node)
    special = _render_special_inline(
        node,
        name,
        classes,
        base_url=base_url,
        figure_collector=figure_collector,
        internal_ref_ids=internal_ref_ids,
    )
    if special is not None:
        return special
    if _is_code_span(name, classes, font_spans=font_spans, in_code=in_code):
        return _render_code_span(
            node,
            is_typewriter=name == "span",
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            internal_ref_ids=internal_ref_ids,
        )
    is_strike = (
        emphasis and not in_code and not in_strikethrough and _is_strikethrough(name, classes)
    )
    if font_spans and name == "span" and (classes & _FONT_CLASSES):
        rendered = _render_font_span(
            node,
            classes,
            base_url=base_url,
            figure_collector=figure_collector,
            escape_emphasis=escape_emphasis,
            in_strikethrough=in_strikethrough or is_strike,
            internal_ref_ids=internal_ref_ids,
        )
        return _wrap_strikethrough(rendered) if is_strike else rendered

    child_escape = escape_emphasis or (emphasis and not in_code and name in _EMPHASIS_TAGS)
    if len(node) == 0:
        text = node.text
        inner = (_escape_emphasis_chars(text) if child_escape else text) if text else ""
    else:
        inner = _render_inline_children(
            node,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=font_spans,
            emphasis=emphasis,
            escape_emphasis=child_escape,
            in_code=in_code,
            in_strikethrough=in_strikethrough or is_strike,
            internal_ref_ids=None if name == "a" else internal_ref_ids,
        )
    wrapped = _wrap_inline_text(
        node,
        name,
        classes,
        inner,
        emphasis=emphasis,
        internal_ref_ids=internal_ref_ids,
        in_code=in_code,
    )
    return _wrap_strikethrough(wrapped) if is_strike else wrapped


def _find_caption_tag_span(tag: HtmlElement) -> HtmlElement | None:
    for node in tag.iter():
        if node is tag:
            continue
        if any(_LTX_TAG_CLASS_RE.match(cls) for cls in _tag_classes(node)):
            return node
    return None


def _render_caption_without_tag(
    node: HtmlElement,
    skip: HtmlElement,
    *,
    base_url: str | None,
    figure_collector: FigureCollector | None,
    internal_ref_ids: frozenset[str] | None,
) -> str:
    """Render `node`'s inline content excluding `skip`, even when `skip` is nested in a wrapper."""
    if skip.getparent() is node:
        return join_inline(
            _render_inline(
                child,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
            for child in _iter_children(node)
            if child is not skip
        )
    ancestors = set(skip.iterancestors())
    parts: list[str] = []
    for child in _iter_children(node):
        if child is skip:
            continue
        if isinstance(child, HtmlElement) and child in ancestors:
            parts.append(
                _render_caption_without_tag(
                    child,
                    skip,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            )
        else:
            parts.append(
                _render_inline(
                    child,
                    base_url=base_url,
                    figure_collector=figure_collector,
                    internal_ref_ids=internal_ref_ids,
                )
            )
    return join_inline(parts)


def _render_caption(
    tag: HtmlElement,
    *,
    base_url: str | None = None,
    figure_collector: FigureCollector | None = None,
    internal_ref_ids: frozenset[str] | None = None,
) -> str:
    tag_span = _find_caption_tag_span(tag)
    if tag_span is not None:
        label = normalize_inline_ws(
            _render_inline(
                tag_span,
                base_url=base_url,
                figure_collector=figure_collector,
                font_spans=False,
                internal_ref_ids=internal_ref_ids,
            )
        )
        # Manual line breaks inside \caption (arXiv 2205.07459v1, 2103.00020) collapse to spaces
        # just like headings and table cells rather than becoming Markdown hard breaks.
        rest = normalize_prose(
            _render_caption_without_tag(
                tag,
                tag_span,
                base_url=base_url,
                figure_collector=figure_collector,
                internal_ref_ids=internal_ref_ids,
            )
        )
        if label:
            return f"**{label}** {rest}" if rest else f"**{label}**"

    text = normalize_prose(
        _render_inline(
            tag,
            base_url=base_url,
            figure_collector=figure_collector,
            font_spans=False,
            internal_ref_ids=internal_ref_ids,
        )
    )
    if not text:
        return ""
    match = _CAPTION_LABEL_RE.match(text)
    if match is not None:
        label = match.group("label").strip()
        sep = match.group("sep") or ":"
        rest = match.group("rest").strip()
        return f"**{label}{sep}** {rest}" if rest else f"**{label}{sep}**"
    return f"**{text}**"
