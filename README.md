# paper-parser

Convert LaTeXML-generated paper HTML (arXiv HTML, ar5iv) into clean Markdown and ordered top-level blocks: heading levels, paragraphs, inline and display math as LaTeX, tables, images with captions, code and algorithms, footnotes and references. Optionally, inline SVG figures are rasterised to PNG and returned with the Markdown.

Give it either an HTML string or an arXiv id. For an id, it downloads the paper's HTML from arxiv.org/html, falling back to ar5iv; the converter itself never touches the network. It does not read PDFs or store files: it returns text (and figure bytes when asked).

## Install

The package is not on PyPI. Pin a release tag in the consuming project's `pyproject.toml`:

```toml
[project]
dependencies = ["paper-parser"]

[tool.uv.sources]
paper-parser = { git = "https://github.com/shijie-tools/paper-parser", tag = "vX.Y.Z" }
```

Rasterising inline SVG figures needs the `svg` extra (PyMuPDF): `paper-parser[svg]`.

## Public API

```python
from paper_parser import Block, Conversion, convert

result = convert(html, base_url="https://arxiv.org/html/2305.18290v3")
result.markdown  # the whole Markdown text
result.blocks  # tuple[Block, ...]: top-level blocks; "\n\n".join(...) == result.markdown
result.figures  # PNG bytes by filename; empty unless render_svg=True
```

### `convert(html, *, base_url=None, render_svg=False, figure_prefix="", link_internal_refs=False) -> Conversion`

Converts one LaTeXML-generated HTML document, given as a string, into Markdown. It never touches the network or the file system.

| Parameter | Default | Meaning |
|---|---|---|
| `html` | | The whole HTML document. Empty or blank input gives empty Markdown. |
| `base_url` | `None` | The http(s) URL the document came from. Relative image URLs resolve against it. A `<base href>` in the document is used instead only when it resolves to the same host without going from https to http; without `base_url` it is ignored. Without a usable `base_url`, images with relative URLs are left out. |
| `render_svg` | `False` | Rasterise each inline SVG figure to PNG and return it in `Conversion.figures`. Off, each one becomes a marker. Needs the `svg` extra. |
| `figure_prefix` | `""` | Text put before each rasterised figure's filename in its Markdown link, such as `"figures/"`. It is inserted as given, unescaped. |
| `link_internal_refs` | `False` | Emit `[text](#LaTeXML-id)` links for internal `<a class="ltx_ref" href="#...">` references (citations, figures, tables, equations, sections) whose target `id` exists in the document. Off by default so citations and cross-references stay plain text. |

With `render_svg=True` and PyMuPDF not installed, `convert` raises `ImportError` naming `paper-parser[svg]` before it converts anything. It never falls back silently.

### `Conversion`

A frozen dataclass:

- `markdown: str`: the Markdown described in "Output contract" below, equal to `"\n\n".join(block.markdown for block in blocks)`.
- `figures: Mapping[str, bytes]`: the PNG bytes of each rasterised inline SVG figure, keyed by the filename its link uses. Empty unless `render_svg=True`.
- `blocks: tuple[Block, ...]`: the top-level blocks of the document, in document order.

### `Block`

A frozen dataclass representing one top-level block of the converted paper. Its fields use only `str`, `int`, `None` and tuples of `str`, so `dataclasses.asdict(block)` serialises directly to JSON:

- `id: str | None`: the LaTeXML `id` attribute of the block element (such as `"S3.p2.1"`, `"S3.E1"`, `"S3.F1"`), or, for a heading without its own `id`, its parent element's `id` (such as `"S3"`). `None` when neither carries one; ids are never synthesised, and non-`None` ids are unique within a document.
- `type: Literal["heading", "paragraph", "equation", "figure", "table", "list", "quote", "code", "references"]`: the kind of block (see "Blocks" under "Output contract").
- `part: Literal["abstract", "body", "appendix", "references"]`: the document part the block belongs to (see "Blocks" under "Output contract").
- `level: int | None`: for `"heading"` blocks, the heading level (`1` to `6`), equal to the number of leading `#` characters in `markdown`; `None` for every other `type`.
- `markdown: str`: this block's Markdown, identical to its slice of `Conversion.markdown` (any footnote definitions attached to the block included).
- `entry_ids: tuple[str, ...] = ()`: for `"references"` blocks, the LaTeXML `id` attribute of each rendered `ltx_bibitem` (such as `"bib.bib48"`), in exact 1-to-1 order with the `- ...` list lines in `markdown` (`""` if a malformed entry carries no `id`); `()` for every other `type`.

### `convert_arxiv(paper, *, render_svg=False, figure_prefix="", link_internal_refs=False, timeout=30.0, total_timeout=60.0, max_bytes=25_000_000) -> ArxivConversion`

Downloads one paper's HTML by arXiv id and converts it with `convert`. This is the only part of the package that uses the network.

```python
from paper_parser import convert_arxiv

result = convert_arxiv("2305.18290")
result.arxiv_id  # "2305.18290v3": the version the page states
result.url  # "https://arxiv.org/html/2305.18290": the page fetched
result.markdown
```

| Parameter | Default | Meaning |
|---|---|---|
| `paper` | | A new-style arXiv id, `2305.18290` or `2305.18290v3`, matched exactly as given. Anything else raises `InvalidArxivId` before any request: the `arXiv:` prefix, old-style ids such as `hep-th/9711200`, links, surrounding whitespace, `v0`. |
| `render_svg` | `False` | As for `convert`. With `True` and PyMuPDF not installed, `ImportError` is raised before any request. |
| `figure_prefix` | `""` | As for `convert`. |
| `link_internal_refs` | `False` | As for `convert`. |
| `timeout` | `30.0` | Seconds to wait on each socket operation of a request (connecting, or one read). |
| `total_timeout` | `60.0` | Upper bound in seconds on the whole download: at most two requests and their redirects. |
| `max_bytes` | `25_000_000` | Upper bound on the size of one response body, in bytes as received. |

The three limits must be finite and greater than 0, and the two time limits at most 86 400 (one day); otherwise `ValueError` is raised before any request. None of them can be switched off.

Where it looks, in order:

1. `https://arxiv.org/html/<paper>`. Without a version, arXiv serves the latest one; `arxiv_id` is then read from the page: from its version stamp (`arXiv:2305.18290v3 [cs.LG] ...`), or, on older pages without a stamp, from its `<base href="/html/2503.23058v1/">`. When the page states no version for that paper, `arxiv_id` is the id as given.
2. `https://ar5iv.labs.arxiv.org/html/<paper>`, only when `paper` has no version and arxiv.org has no HTML for it (404) or the request to it failed in any other way (an HTTP error, a timeout, a network error, a refused redirect, a body over `max_bytes`). It is not tried once `total_timeout` has run out. ar5iv ignores the version in its URL and states none on its pages, so it cannot answer for a particular version: a versioned id is looked up on arxiv.org only. A page from ar5iv gives `arxiv_id` without a version and `url` on ar5iv, which is how a caller tells the two sources apart. ar5iv has no paper when it answers 404, redirects away from its `/html/` pages (to the abstract page), or shows its "No content available" page.

It never falls back to the PDF. The page is converted with `base_url` set to its final URL after redirects, which is also `ArxivConversion.url`, so relative image links resolve against it.

Each request sends `User-Agent: paper-parser/<version>` and nothing about the caller, and goes through the proxy that `urllib` finds in the environment, if any. There are no retries and no rate limiting: a caller that fetches many papers should space its requests at least 3 seconds apart.

Limits on what a download may do, so the ids can come from untrusted input:

- **Redirects** are followed one hop at a time, and only to `https://arxiv.org` or `https://ar5iv.labs.arxiv.org` (host compared case-insensitively, no user info, default port 443); a relative `Location` is resolved against the URL that sent it. Any other target, a redirect without a usable `Location`, or more than 5 redirects for one request raises `ArxivError`. The request to arxiv.org must also end under `https://arxiv.org/html/`; ending anywhere else is a failure of that request (`ArxivError`), not "no HTML" (`ArxivHtmlNotFound`), since arxiv.org/html answers a missing paper with 404 rather than a redirect.
- **`max_bytes`**: a response whose `Content-Length` is larger is refused before its body is read; a body without one is counted as it arrives and abandoned once it passes the limit. A body of exactly `max_bytes` is accepted. A body shorter than its `Content-Length` is an error, never converted.
- **`total_timeout`** is one deadline for the whole call, taken from a monotonic clock. No request is started once it has passed, each one opens with `min(timeout, time left)` as its socket timeout, and a body still being read when it passes is abandoned, never returned. The check runs between reads of the body: for a body with a `Content-Length`, which both sites send, the call overruns the deadline by at most one socket operation. It is not a hard bound against a server that stalls on purpose: connecting, the response headers and the framing of a chunked body (chunk-size lines, trailers) are read inside the standard library, where `timeout` bounds each socket operation but nothing bounds how many there are, and DNS lookups ignore socket timeouts altogether. A caller that needs a hard bound runs the call under its own watchdog.

### `ArxivConversion`

A frozen dataclass:

- `markdown: str`, `figures: Mapping[str, bytes]` and `blocks: tuple[Block, ...]`: as in `Conversion`.
- `arxiv_id: str`: the id of the paper converted, with its version when known (see above).
- `url: str`: the final URL of the page fetched, after redirects.

### Errors

- `ArxivError(Exception)`: the base class. Raised as such for any failure other than the two below: a timeout, `total_timeout` running out, a network error, an HTTP error other than 404 (5xx, 403 and so on), a refused redirect or too many of them, a request to arxiv.org that ends outside `/html/`, a body over `max_bytes` or shorter than its `Content-Length`, or a body that cannot be decoded. It names the URL and the cause, and chains the original exception (`__cause__`) when there is one. For an id with a version, such a failure on arxiv.org is raised at once. For an id without one, ar5iv is tried first; when ar5iv fails too or lacks the paper, the error names both URLs and what each answered, and its `__cause__` is the `ArxivError` of the arxiv.org request.
- `ValueError`: `timeout`, `total_timeout` or `max_bytes` is not a finite number greater than 0, or a time limit is over 86 400. The message names the parameter and its value. Raised before any request.
- `InvalidArxivId(ArxivError, ValueError)`: `paper` is not one of the two accepted id forms. The message names the input.
- `ArxivHtmlNotFound(ArxivError)`: neither site has HTML for the paper. The message names the id and every URL tried. It is raised only when arxiv.org itself answered 404: when the request to arxiv.org failed and ar5iv lacks the paper, the error is a plain `ArxivError`, since arxiv.org may still have the page.

Pages are decoded with the charset their `Content-Type` names, else as UTF-8.

## Output contract

The output format is part of the public API: every change to it is recorded in `CHANGELOG.md` with the matching version bump.

### Layout

- The content is the `<article class="ltx_document">` (else `<div class="ltx_page_content">`, `<article>`, `<main>` or `<body>`), in document order.
- Blocks are separated by exactly one blank line, and `Conversion.markdown == "\n\n".join(block.markdown for block in Conversion.blocks)` always holds (empty input gives `markdown == ""` and `blocks == ()`). Lines end in `\n`, carry no trailing whitespace, and the text has no leading or trailing blank lines and no final newline. This holds for each `Block.markdown` and for the whole text, code blocks included.

### Blocks

Each top-level rendered unit of the document becomes one `Block` in `blocks` (empty units are omitted). Footnote definitions stay in the `markdown` of the top-level block that references them.

- **`type`** is taken from HTML tag names and LaTeXML classes alone, never from heading or caption text:
  - `"heading"`: `<h1>`–`<h6>`. `level` equals the number of `#` in `markdown` (so `## Abstract`, rendered from `<h6 class="ltx_title_abstract">`, has `level == 2`).
  - `"paragraph"`: `<p>`, `ltx_keywords` containers (rendered as one inline paragraph with a bold run-in label such as `**Keywords:** ...` or `**Index Terms:** ...`), standalone `ltx_note` elements (`\footnotetext` outside a block), standalone captions, and stray top-level text.
  - `"equation"`: equation tables (`ltx_equation`, `ltx_equationgroup`, `ltx_eqn_table`) and top-level `<math>`.
  - `"table"`: `<figure>` (or `ltx_flex_figure`) carrying `ltx_table`, a panel or table-holding `<figure>` without figure media unwrapped from an `ltx_table` wrapper, and any non-equation `<table>` or `ltx_tabular`.
  - `"code"`: `<pre>`, listings and algorithms (`ltx_listing`, `ltx_lstlisting`, `ltx_algorithm`), and `<figure>` floats carrying `ltx_float_algorithm` or `ltx_float_listing`.
  - `"figure"`: any other `<figure>` or `ltx_flex_figure`, and top-level `<img>`, `<object>` or inline `<svg class="ltx_picture">`.
  - A captionless `<figure>` (or `ltx_flex_figure`) that wraps independent captioned `<figure>` panels (such as side-by-side minipage floats) is unwrapped so each inner float becomes its own top-level block with its own `id` and `type`; inside an unwrapped `ltx_flex_figure`, a row pairing sibling content with one caption-only `<figure>` (such as LaTeXML's `\captionof{table}`) becomes a single block taking that `<figure>`'s `id` and `type`. Likewise, a `<figure>` whose direct children cleanly partition into two or more `[content, caption]` (or `[caption, content]`, for direct `<figcaption>` or `ltx_caption`) pairs splits into one top-level block per pair, taking each slice's `type` from its HTML content and its `id` from its primary content element. A `<figure>` with its own single caption and subpanels (such as `(a)`, `(b)`) stays one block.
  - `"list"`: `<ul>`, `<ol>`, and `<dl>`.
  - `"quote"`: `<blockquote>`.
  - `"references"`: `ltx_bibliography` as a single block for the entire bibliography (entries are not split into individual blocks).
- **`part`** is taken from LaTeXML classes alone, never from heading text:
  - `"appendix"`: blocks inside `ltx_appendix`. An author who writes a heading titled "Appendix" without LaTeX's `\appendix` produces a normal `ltx_section`, so its blocks have `part == "body"`.
  - `"references"`: the `ltx_bibliography` block.
  - `"abstract"`: blocks inside `ltx_abstract`.
  - `"body"`: everything else, including the paper title, keywords and acknowledgements.
  - Do not assume `part` values appear in a fixed order or form single contiguous runs: appendices may sit before or after `references`, and `body` blocks (such as trailing author addresses or statements) may follow `references`.
- **`id`** comes straight from LaTeXML's HTML: the block element's own `id`, or for a heading without one, its parent element's `id` (such as `"S3"` on `<section id="S3">`), else `None`. Non-`None` ids never repeat within a document (a duplicate in malformed HTML becomes `None`). Treat `id` as valid only within the same version of the same paper from the same source: LaTeXML regenerations and different versions renumber elements, and `arxiv.org/html` and `ar5iv` are not guaranteed to assign the same ids.
- Inside a heading, paragraph, list item, table cell or caption, whitespace collapses to single spaces.
- A `<br>` in a paragraph or list item is a CommonMark hard line break: the line ends with `\` and the text goes on on the next line, indented to the item's content in a list item. Breaks in a row count as one; a break at the start or end of the block is dropped. A line after a break that would otherwise start a new block has its marker escaped: `\* item`, `\- item`, `1\. step`, `\# title`, `\> quote`, and so does a line that opens with markup, `<` then a letter, `/`, `!` or `?`: `\<div>`, `\<!-- note -->`. The `<sup>`, `<sub>`, `<u>`, and `<mark>` tags emitted by the converter stay as they are. In a heading, caption or table cell a `<br>` is a space. In inline code or typewriter text it joins the two parts: the break goes, with the newline LaTeXML writes before it and any whitespace after it, while a space before it stays, so `pip install <br>numpy` gives `` `pip install numpy` ``.

### Headings

- An `<hN>` becomes N `#` and the heading text, section number included: `# Title`, `## 1 Introduction`, `### 3.1 Setup`. LaTeXML gives theorem-like titles headings too: `###### Theorem 1.`.
- The abstract heading (`ltx_title_abstract`) is always `## Abstract`.
- LaTeXML font spans (bold, italic, typewriter) in headings stay plain text.

### Paragraphs and inline formatting

- `<strong>`, `<b>` and LaTeXML bold spans become `**bold**`; `<em>`, `<i>` and italic spans become `*italic*`. Bold and italic together, from one LaTeXML span or from nested elements, give `***bold italic***`. Where one covers only part of the other, the markers nest so that CommonMark reads them back: `***Claim I**: text.*` is italic throughout with a bold start, `**Bold *tail***` bold with an italic end. Adjacent emphasis spans with no text between them coalesce into one run (`**+6.0AP**`, `*ab*`, `***ab***`, `**a*b***`), and redundant nested emphasis of the same kind collapses. Spaces around the text stay outside the markers. Literal `*`, `` ` ``, `\`, and non-intraword `_` inside emphasis (outside math and inline code) are escaped (`**\***`, `**a\*b**`). When punctuation (or an atomic inline span such as `$...$`, `` `...` ``, `<sup>...</sup>`, `<u>...</u>`, `<mark>...</mark>`, `[^...]` or an escaped character) at an emphasis edge would fail CommonMark's flanking rules against an adjacent word character, that edge token moves outside the markers (dropping the markers if nothing remains inside): `*latent*-GLAT`, `[MS07]`, `***Definition 3 ($k$-skeleton)***.The`.
- HTML (`<del>`, `<s>`, `<strike>`), LaTeXML (`ltx_ulem_sout` for `\sout{...}`, `ltx_soul_st` for `\st{...}`), and inline CSS `text-decoration: line-through` strikethrough elements become `~~strikethrough~~`, coalescing back-to-back spans with no intervening text, keeping outer whitespace outside the markers and preserving nested emphasis while dropping strikethrough inside inline code or superscripts/subscripts.
- HTML (`<u>`), LaTeXML underline classes (`ltx_underline` for `\underline{...}`, `ltx_ulem_uline`, `ltx_ulem_uuline`, `ltx_ulem_uwave`, `ltx_ulem_dashuline`, `ltx_ulem_dotuline`, `ltx_soul_ul`), and inline CSS `text-decoration: underline` elements become `<u>...</u>`, coalescing back-to-back spans with no intervening text, keeping outer whitespace outside the tags and preserving nested emphasis or inline code (`<u>**25.8**</u>`, `` <u>`fn()`</u> ``) while dropping underline inside inline code or superscripts/subscripts.
- HTML (`<mark>`), LaTeXML highlight classes (`ltx_soul_hl`), and inline phrasing elements with a chromatic CSS background color (`--ltx-bg-color`, `background-color`, or `background`, skipping transparent, white, black, neutral-gray backgrounds, `ltx_rule` bars, and table cell/row shading) become `<mark>...</mark>`. Adjacent same-color highlighted spans separated only by whitespace merge into one `<mark>...</mark>` run while different colors stay separate; outer whitespace stays outside the tags, nested emphasis/underline/code stays intact (`` <mark>`??`</mark> ``), and highlights inside inline code or superscripts/subscripts are dropped.
- LaTeXML superscripts and subscripts in text (`\textsuperscript`, `\textsubscript`: `<sup class="ltx_sup">`, `<sub class="ltx_sub">`) become `<sup>...</sup>` and `<sub>...</sub>` around their plain content: math stays, emphasis is dropped, and `*`, `` ` ``, `\`, and non-intraword `_` outside math are escaped: `SoA.<sup>†</sup>`, `Model<sub>(128)</sub>`, `Alpha<sup>\*</sup>`. A LaTeXML bold or italic span around one closes its markers before it and opens them again after it: `*Qv*<sup>2</sup> *runs*`; `<em>`, `<i>`, `<strong>` and `<b>` keep it inside: `*Qv<sup>2</sup>*`. Footnote marks and scripts inside math are not affected.
- `<code>`, LaTeXML typewriter spans, and inline listing spans (`<span class="... ltx_lstlisting">`, such as `\lstinline`) become a single inline code span, fenced with enough backticks (suppressing nested code or emphasis spans inside). Around a LaTeXML superscript or subscript, the code closes before the script and opens again after it when more text follows: `` `rf+sa-CNN`<sup>∗</sup> ``, `` `rf+sa-CNN`<sup>∗</sup>`(Simul.)` ``; empty code spans are omitted. A typewriter span containing a `<math>` element stays plain (literal `$` text such as `$PATH` stays inline code).
- A link keeps only its text by default. When an `<a>` carries a valid `http://` or `https://` `href` whose visible text is the same URL split by LaTeXML whitespace or line breaks (matching `href` up to a trailing `/`), the clean `href` is emitted instead. With `link_internal_refs=True`, an `<a class="ltx_ref">` whose `href` is a fragment (`#<id>`) targeting an element `id` present in the converted document (outside `<math>`, inline code, and code blocks) becomes `[text](#<id>)` with the LaTeXML `id` kept verbatim (`\`, `(` and `)` percent-encoded if present) and unescaped `[` / `]` (or trailing `\`) in the label escaped; external links, non-`ltx_ref` anchors, and missing targets stay plain text.
- In prose outside math, inline code, fenced code blocks, and URLs (`https://host/~user`), literal `*` characters coming from HTML text nodes are escaped as `\*` (doubling any immediately preceding literal backslashes so `\*` stays literal) across paragraphs, headings, captions, table cells, lists, quotes, footnotes, and references (`27.49\*\*`, `**27.53**\*\*`, `\* and \*\* indicate...`), and literal `~` characters are escaped as `\~` when a paragraph, list item, heading, caption, footnote, or table cell holds `~~`, a strikethrough span, or two or more unescaped `~` characters, avoiding GFM strikethrough (`from \~5 to \~10 layers`, `~~about \~5 layers~~`) while keeping isolated single tildes (`~5 layers`) unescaped.

### Math

- Inline math is `$<latex>$`. The LaTeX comes from the `alttext` attribute, else the TeX annotation, else the element text. `$` or `$$` wrapping it is removed; paired unescaped `$...$` inside it (such as in `\mbox{...}` or `\text{...}`) become `\(...\)` so inline math does not close early, while escaped `\$` and unpaired `$` stay as written and a bare `$$` inside becomes `\$\$`. Standard TeX/textcomp and LaTeXML internal `\lx@*` text-symbol artifacts in math are normalized to Unicode (such as `\textquoteleft`/`\textquoteright` → `‘`/`’`, `\textendash`/`\textemdash` → `–`/`—`, `\textmu` → `µ`, `\textdegree` → `°`, `\textpm` → `±`, `\texttimes` → `×`, `\lx@sectionsign` → `§`, `\lx@paragraphsign` → `¶`, `\lx@dagger` → `†`, and internal no-op `\lx@inpgf@ignorespaces` stripped), `\textsuperscript{...}` / `\textsubscript{...}` become `^{\text{...}}` / `_{\text{...}}` (wrapped in `\(...\)` inside text boxes), raw TeX `\vskip` / `\hskip` glue primitives are stripped (converting interior positive `\hskip <dimen>` separators between tokens to `\hspace{<dimen>}`), non-math TeX/LaTeX page-color and break/paragraph-mode primitives (`\pagecolor{...}` / `\pagecolor[model]{...}`, `\nopagecolor`, `\penalty` with optional signed integer, `\@M`, or blank `\ ` control space, `\nobreak`, `\leavevmode`, `\noindent`, `\indent`, `\unskip`, `\ignorespaces`, and `\linebreak`/`\nolinebreak`/`\pagebreak`/`\nopagebreak` with optional `[0-4]`) are stripped while keeping `\allowbreak` and trailing math/numbers intact, text-mode `\begin{tabular}` / `tabular*` / `tabularx` environments in math become `\begin{cases}...\end{cases}` (when wrapped in `\left\{...\right.` with at most two unruled columns and no `\hline`/`\toprule`/`\midrule`/`\bottomrule`, dropping any trailing `\\`) or `\begin{array}{...}...\end{array}` (normalizing paragraph/spacing column specs such as `p{...}` and `@{...}`, mapping booktabs rules to `\hline`, unwrapping top-level `\(...\)`, and wrapping plain-text fragments in `\text{...}` while keeping existing `\text{...}` boxes intact), and empty optional alignment brackets (`[]` / `[ ]`) immediately after `\begin{<env>}` on optional-argument alignment/matrix environments (`array`, `darray`, `tabular`, `aligned`, `gathered`, `alignedat`, `matrix*`, `pmatrix*`, `bmatrix*`, `Bmatrix*`, `vmatrix*`, `Vmatrix*`, `smallmatrix*`) are removed while keeping non-empty options (`[t]`, `[b]`, `[c]`, `[r]`) and other environments untouched; `xcolor` optional `[model]{spec}` color specifications on `\color`, `\textcolor`, `\mathcolor` (normalized to `\textcolor`), `\colorbox`, and `\fcolorbox` (`rgb`, `RGB`, `HTML`, `gray`, `Gray`, `cmyk`, `cmy`, `hsb`, `HSB`) are converted to `#rrggbb` hex colors (stripping unparseable specs while keeping their content, and leaving plain KaTeX color names/hex untouched); other LaTeX package macros stay verbatim. Adjacent inline math spans with no text between them are separated by a single space (`$\delta_{1}$ $\uparrow$`) so their `$` delimiters never meet as `$$`.
- `<math display="block">` is a display block: `$$`, the LaTeX, `$$`, each on its own line. Inside a paragraph, it splits the paragraph around it: the text before it, the display block and the text after it are separate blocks.
- Equation tables (`ltx_equation`, `ltx_equationgroup`, `ltx_eqn_table`) give one display block per row:
  - the equation number becomes `\tag{<n>}`, without its parentheses and with LaTeX special characters escaped. LaTeX that already has a `\tag` gets none; after a `%` comment on the last line, the tag goes on a new line;
  - a leading `\displaystyle` is removed;
  - short text between formula parts becomes `\text{...}`, joined with `\;`: `a = b\;\text{for all}\;i \in \mathcal{I}. \tag{8}`;
  - text over 48 characters and cells that are mostly prose follow the block as separate paragraphs, and footnote references as one paragraph (see Footnotes);
  - a row without math stays one line of text: `Subject to: x >= 0 (6)`.
- An aligned group (`ltx_eqn_align`) of two or more rows of plain math becomes one block, and so does an equation group whose rows share one equation number (a number cell spanning every row). Each cell becomes a column joined by `&`; a number goes on the last row its cell spans, and unnumbered rows carry no tag:

  ```text
  $$
  \begin{align*}
  f(x) & =(x+1)^{2} \\
   & =x^{2}+2x+1 \tag{1}
  \end{align*}
  $$
  ```

### Tables

- Every other `<table>` (and span-based `ltx_tabular`, including inside `<p>` minipages) becomes a pipe table: a header row, a `| --- |` separator row, then the body rows. Horizontal boundaries between rows combine top rules (`ltx_border_t`, `ltx_border_tt`, `ltx_border_ttt`, ...) on row `r` with bottom rules (`ltx_border_b`, `ltx_border_bb`, `ltx_border_bbb`, ...) on row `r - 1` (never crossing a `rowspan`). When a `<table>` stacks multiple subtables vertically—separated inside the body by a non-numeric row whose every column carries a double or thick horizontal boundary (`>= 2` rules, such as `ltx_border_tt`, `ltx_border_ttt`, or `ltx_border_bb` on the row above) without cutting across a `rowspan`, carrying at least two column labels (or a column-grouping colspan, not a full-width section banner or single-cell group label), and where both sides still hold a column header and at least one distinct body row—it splits into separate pipe tables separated by a blank line inside the same `"table"` block, each with its own header merging and empty-column trimming.
- Markdown has one header row. A table whose leading rows carry only row headers (`ltx_th_row`, no `ltx_th_column`, no `<thead>`, no column-grouping colspan, and no full horizontal boundary below the first row) renders with an empty header row (`|  |  |`) so every row stays in the body. Otherwise the first row is the header; a following row joins it when the row above groups some of the columns under one label (a colspan narrower than the table) and no full horizontal boundary separates the two rows (full-width section banners never join). A table can also draw a full horizontal boundary between grouped header rows, either with a rule above every row at its top or with no top rule on row 0 and a full rule closing the sub-header row below it. So when leading non-numeric non-banner rows sitting under narrower colspans do not cut a `rowspan` at their bottom boundary, and either every such row has a full horizontal boundary above it or a full horizontal boundary sits directly below the last of them, those label rows are the header. When no colspan groups the first row, leading non-numeric unruled rows in an explicit multi-row `<thead>`, or non-numeric rows bounded by a full rule above the first row (other than a full-width title) and the first full horizontal boundary below it, also merge into the header. Joined labels read top-down: grouped levels (a cell spanning multiple columns, or a sub-label under a partial `\cmidrule` boundary in a non-full-rule row) join with ` / ` (`HumanEval / pass@1`, `Context Length / Key Position / 8,000 / 0.2`, `**Class ↑ / ImageNet-1K**`), while same-column wrapped lines join with a space (`Middle Eastern`, `**Tiny / Small**`) or directly across a trailing word hyphen (`**Fine-**` + `**tune**` → `**Fine-tune**`), merging adjacent identical emphasis spans across the join. A label spanning every column titles the rows below it and stays alone in the header.
- Merged cells are expanded (from HTML `colspan`/`rowspan` attributes or LaTeXML `ltx_colspan_N`/`ltx_rowspan_N` classes on span-based tables). A colspan's text fills its first column and leaves the others empty. A rowspan's text repeats in every body row it spans. Spans are capped at 100.
- Short rows are padded with empty cells, all-empty body rows and columns that are empty in both the header and every body row are dropped (a table with no non-empty cells is omitted). A `|` in a cell is escaped as `\|` outside math (including inside inline code spans); inside `$...$` or `$$...$$` math in a table cell, `\|` and `||` become `\Vert` and single `|` becomes `\vert` (keeping delimiter prefixes such as `\left|` → `\left\vert` and `\left\|` → `\left\Vert`).
- A number that LaTeX splits over two columns at its decimal point (`12` and `.5`, columns joined by `@{}`) is joined back into one cell, emphasis included: `**64.08**`.
- Cells keep inline formatting and math.

### Images and captions

- `<img>` and `<object type="image/...">` become `![alt](url)`. The alt text comes from `alt` (`aria-label` or `title` for objects) with `\`, `[` and `]` escaped, and is `Figure` when empty or when it is LaTeXML's placeholder for a missing description, `Refer to caption`.
- Absolute http(s) URLs are kept; relative ones are resolved as described under `base_url`. `\`, `(` and `)` in URLs are percent-encoded. Images with any other scheme (`data:`, `javascript:`, `file:` and so on), protocol-relative URLs (`//host/...`) or unresolvable relative URLs are left out, as are objects that are not images.
- In a subfigure grid (`ltx_flex_figure`), a row of two or more image-only cells puts its images on one line, separated by spaces. `ltx_flex_break` starts a new row.
- A caption (`<figcaption>`, `ltx_caption`) is a paragraph that starts with its bold label: `**Figure 1:** Overview.`, `**Table 2:** Results.`, `**(a)** Subset.`. Without a LaTeXML label, a leading `Figure`, `Fig.`, `Table`, `Algorithm` or `Listing` label is bolded the same way; a caption with no label at all is bold as a whole. Captions stay where LaTeXML puts them: after a figure's images, before or after a table. Stray trailing punctuation (`.`, `,` or `;`, as bare text or a punctuation-only paragraph/wrapper, directly or inside a single-cell `ltx_flex_figure`) immediately following a caption inside a `<figure>` (including split multi-caption slices) attaches to the end of that caption instead of becoming a separate paragraph.

### Inline SVG figures

LaTeXML draws TikZ and pgfplots figures as inline `<svg class="ltx_picture">`.

- Small inline text-decoration `<svg class="ltx_picture">` wrappers inside prose, tables, captions, headings, lists, or footnotes—carrying a single inline-only `<foreignObject>` tightly bounded by a few simple decorative shapes (such as TikZ dashed underlines, circled numbers, or framed badges)—are unwrapped and rendered through the normal inline converter (preserving nested bold, italic, math, links, and scripts) regardless of `render_svg`, without counting toward the figure limit.
- For all other `<svg class="ltx_picture">` figures, with `render_svg=False`, each becomes exactly `*[Inline SVG figure not rendered]*`.
- With `render_svg=True`, each becomes `![Figure](<figure_prefix>svg_<h>.png)`, where `<h>` is the first 16 hex digits of the SHA-256 of the PNG bytes, so identical figures share one file. `Conversion.figures["svg_<h>.png"]` holds the PNG: the sanitised SVG on white, at 220 dpi, at most 1600 px on its longer side.
- At most 40 distinct figures are rendered per document. Later ones, and any figure that cannot be sanitised or rasterised, get the marker.
- Other `<svg>` elements are left out.

### Code and algorithms

- A listing or algorithm (`ltx_listing`, `ltx_lstlisting`, `ltx_algorithm`) becomes its caption paragraph, if any, then a fenced code block.
- The code is the listing's embedded source, verbatim, when its base64 `data:` link (in `ltx_listing_data`) decodes to UTF-8 text. Otherwise it is one line per `ltx_listingline`, with math as `$<latex>$` and a run of two or more em spaces inside a line shortened to one space; failing that, the element text.
- An algorithm (`ltx_algorithm`, or a listing directly inside an `ltx_float_algorithm` figure) without embedded source has one line per `ltx_listingline`: the line number LaTeXML prints, one space, two spaces per nesting level, then the line text with whitespace collapsed. The nesting level is the number of em spaces (U+2003) before the text. A line without a number gets only the indent. Math is `$<latex>$` without a leading `\displaystyle`. There are no blank lines:

  ```text
  4: for $i\leftarrow 1$ to $s$ do
  8:   while $j\leq s$ do
  10:     $j=j+1$
  11:   end while
  ```
- The fence is backticks: at least three, one more than the longest backtick run in the code.
- The info string comes from LaTeXML's classes alone, in order:
  - the language LaTeXML names in an `ltx_lst_language_<name>` class, lowercased with aliases normalized (`c++` / `c++<N>` / `cxx` → `cpp`, `c#` → `csharp`, `f#` → `fsharp`, `python2` / `python3` → `python`, keeping `bash`, `lean`, `caml`, etc.);
  - `algorithm` for algorithms (`ltx_algorithm`, or a listing inside `ltx_algorithm` / `ltx_float_algorithm`);
  - empty otherwise (unannotated code is not guessed from its content or unrelated class substrings).
- `<pre>` becomes a fenced code block with no info string.

### Lists and quotes

- `<ul>` items become `- item`.
- `<ol>` items whose printed LaTeXML label (`ltx_tag_item`) is a plain arabic number (`1`, `1.`, `1)`, `(1)`), and `<ol>` items without a label, become `1. item`, `2. item`, numbered from 1; the printed number is dropped.
- Any other `<ol>` item becomes a `- ` item like those of `<ul>`, so a letter or roman numeral label stays at the start of its text: `- (a) Generate unit tests ...`, `- ii. ...`.
- In `- ` items, LaTeXML's bullet labels (`•`, `◦`, `-`, `*` and the like) are dropped; any other label (`Note:`, `(a)`) stays at the start of the item.
- An item that holds one paragraph or only inline content is one line, apart from hard line breaks. An item that holds more blocks (further paragraphs, a nested list, a display equation, or a code listing / `<pre>`) keeps them as blocks: the first stays on the marker line, and the others follow after a blank line, indented to the item's content (two spaces after `- `, the marker's width after `1. `):

  ```text
  3. For each of these questions:

     - (a) Generate unit tests by prompting Code Llama 7B (Figure 11)
     - (b) Generate ten Python solutions by prompting Code Llama 7B (Figure 12)
  ```

- A list set in columns, whose items LaTeXML puts in one `ltx_minipage` block per column, is one list: its items follow in document order, column after column.
- `<dl>` description lists (`ltx_description`) become `- <term> <definition>` items, preserving `<dt>` inline formatting and indenting multi-block `<dd>` definitions like `<ul>` items.
- Empty items are skipped.
- `<blockquote>` lines start with `> `; blank lines inside it become `>`.

### Footnotes

- A LaTeXML footnote (`ltx_note`) becomes a footnote reference `[^<label>]` right after the text it marks, with no space before it, and a definition `[^<label>]: <text>`. The text is on one line, without the note's mark, its number (`ltx_tag_note`) or its `footnote:` label (`ltx_note_type`).
- The label is the number or mark LaTeXML prints (the note's `ltx_tag_note`, else its `ltx_note_mark`) when that is ASCII letters and digits: `[^1]`, `[^a]`. Any other mark is spelt out character by character, the parts joined by `-`:
  - the usual footnote symbols by name: `∗` and `*` are `ast`, `†` `dagger`, `‡` `ddagger`, `§` `sect`, `¶` `para`, `‖` `Vert`, `⋆` `star`, `♯` `sharp` and `♭` `flat`;
  - any other character as `u` and its code point in lowercase hexadecimal, at least four digits.

  So `†` gives `[^dagger]`, `††` gives `[^dagger-dagger]` and `◊` gives `[^u25ca]`. A note without a printed mark gets `note`.
- A label already used in the document gets `-2`, `-3` and so on: a second footnote printed as 1 is `[^1-2]`, a second `†` is `[^dagger-2]`. Labels that differ only in case count as the same, since GFM matches labels without regard to case: after `[^a]`, a note printed `A` is `[^A-2]`.
- The definitions follow the top-level block that holds the references, after a blank line: the paragraph, or the whole list, table or figure (after its caption), or the display equation. They never go to the end of the document, so they stay in the section of their reference. Several footnotes in one block give one definition per line, in reference order:

  ```text
  ... on this dataset[^4], and the summaries from this source[^5].

  [^4]: https://huggingface.co/...
  [^5]: https://github.com/...
  ```

- A footnote on inline code or typewriter text is referenced after the code: `` `pandas`[^4] ``. In a display equation, the references follow the display block as one paragraph (`[^1]`), and the definitions follow that.
- A `\footnotemark` (`ltx_role_footnotemark`) takes the text of the first `\footnotetext` (`ltx_role_footnotetext`) with the same printed label that no earlier mark took; failing that, it repeats the text of the first footnote with that label, under its own label. A footnotemark with no text keeps its printed mark, with `*` and `_` escaped: `<sup>3</sup>`, `<sup>\*</sup>`.
- A footnotetext no mark takes, and a footnote standing alone between blocks, become a paragraph: the printed label, a space, then the text: `2 Note text.` A placeholder label of `0` (LaTeX's unnumbered footnote mark) is omitted. A footnotetext inside a block follows the top-level block that holds it, after the definitions. When the text opens with a superscript, that superscript is the label, with math in it as `$<latex>$`: `∗ Equal contribution.`, `$\dagger$ Contact for the code.` A label that would open a list item, heading or quote is escaped as after a hard line break: `\* Equal contribution.`

### References

- The bibliography (`ltx_bibliography`) becomes `## References`, whatever its heading says, then one line per entry: `- [16] Jacob Devlin, ... In NAACL, 2019.` or `- Collino and Monk (1998) F. Collino and P. Monk ...`. When an author-year `ltx_tag_bibitem` (not `[...]` or numeric numbering, containing a 4-digit year) duplicates the immediately following `ltx_bibblock`—its first-author surname matches the start or end of the `ltx_bibblock`'s first-author segment and its 4-digit year also appears in the entry body—the duplicated tag is omitted so the entry starts directly with the `ltx_bibblock`: `- Akhbardeh, F., Arkhangorodsky, A., ...` or `- Philip Gage. 1994. ...`; numeric/key tags (`[1]`, `1.`, `[Vaswani+17]`) and non-matching tags (including entries whose year appears only in the tag) stay. Font spans in entries stay plain; `<em>` becomes `*...*`. Bibliography back-reference spans (`ltx_bib_cited`, "Cited by: ...") are left out.
- It stays at its place in the document, so appendices after it follow it.
- A bibliography without LaTeXML entries (`ltx_bibitem`) is left out.
- Citations in the text keep their printed form as plain text by default, or become `[text](#<id>)` links to their LaTeXML `ltx_bibitem` ids (matching `Block.entry_ids` on the `"references"` block) when `link_internal_refs=True`. A paragraph of nothing but citations (a `\nocite` list) is left out.

### Left out

- Page chrome: `<script>`, `<style>`, `<noscript>`, `<nav>`, `<footer>`, `<button>`, and LaTeXML's page header, navigation bar and footer.
- Front matter other than the title and abstract: authors, affiliations and author notes (`ltx_authors`), publication notes (`ltx_pubnotes`, `ltx_pubnote`), dates, subject classification, `\thanks` notes, affiliation/address/front-matter metadata notes (`ltx_note_frontmatter`, `ltx_role_affiliation`, `ltx_role_affiliationnotice`, `ltx_role_address`, `ltx_role_curraddr`, `ltx_role_dedicatory`, `ltx_role_corresp`, `ltx_role_correspondent`, `ltx_role_email`, `ltx_role_orcid`, `ltx_role_newpage`).
- Bibliography back-reference blocks (`ltx_bib_cited`, "Cited by: ...").
- Invisible LaTeX spacing placeholders (`ltx_phantom`).
- LaTeXML undefined-macro / error nodes (`ltx_ERROR`).
- Empty headings, paragraphs, quotes and code blocks.

## Development

```bash
uv sync
git config core.hooksPath .githooks  # once per clone: enforces Conventional Commits and rejects AI attribution
bash scripts/check.sh                # the full gate (Git Bash on Windows)
```

Rules for contributors and coding agents are in `AGENTS.md`.
