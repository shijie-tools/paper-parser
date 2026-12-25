# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/). The output format is part of the public API, so every output change gets an entry.

## [0.9.9] - 2026-12-25

### Fixed

- Escaped literal `*` characters from source HTML text nodes as `\*` (doubling any immediately preceding literal backslashes) across paragraphs, headings, captions, table cells, lists, quotes, footnotes, and references—outside math, inline code, fenced code blocks, and `http(s)://` URLs—so statistical-significance markers and plain-text asterisks no longer collide with adjacent `**bold**` delimiters, trigger accidental emphasis, or open bullet lists: e.g. `**27.53****` → `**27.53**\*\*`, `**31.44***` → `**31.44**\*`, `27.49**` → `27.49\*\*`, `* and ** indicate...` → `\* and \*\* indicate...`.
- Coalesced adjacent inline emphasis spans with no intervening text (identical `*`/`**`/`***` runs, partially overlapping bold/italic runs, and redundant nested identical emphasis) as well as back-to-back `~~...~~` strikethrough and `<u>...</u>` underline spans at the inline sentinel layer—leaving spaces, inline code, fenced code, and math untouched—so LaTeXML split bold numbers/units no longer emit broken CommonMark `****` delimiters: e.g. `**+6.0****AP**` → `**+6.0AP**`, `**218****M**` → `**218M**`, `*a**b*` → `*ab*`, `<u>a</u><u>b</u>` → `<u>ab</u>`, `~~a~~~~b~~` → `~~ab~~`.

## [0.9.8] - 2026-12-25

### Fixed

- Stripped non-math TeX/LaTeX page-color and break/paragraph-mode primitives leaked by LaTeXML into math `alttext` (`\pagecolor{...}` / `\pagecolor[model]{...}`, `\nopagecolor`, `\penalty` with optional integer, `\@M`, or blank `\ ` control space without consuming trailing numeric math/prose, `\nobreak`, `\leavevmode`, `\noindent`, `\indent`, `\unskip`, `\ignorespaces`, and `\linebreak`/`\nolinebreak`/`\pagebreak`/`\nopagebreak` with optional `[0-4]`, keeping KaTeX-supported `\allowbreak` intact): e.g. `\hbox{\pagecolor{rosewater}EXTRACT\_...}` → `\hbox{EXTRACT\_...}`, `\pm\penalty\ 0.015` → `\pm 0.015`, `h_{\penalty\ \tau}^{\mu}` → `h_{\tau}^{\mu}`.
- Normalized `xcolor` optional `[model]{spec}` color specifications in math (including inside text boxes such as `\textbf{...}`) across `\color`, `\textcolor`, `\mathcolor` (emitted as `\textcolor`), `\colorbox`, and `\fcolorbox` for standard `xcolor` models (`rgb`, `RGB`, `HTML`, `gray`, `Gray`, `cmyk`, `cmy`, `hsb`, `HSB`) to KaTeX-compatible `#rrggbb` hex colors—stripping unparseable `[model]{spec}` commands safely while keeping their content and leaving plain KaTeX colors untouched: e.g. `\textbf{{\color[rgb]{0.4,0.55,0.4}+6.17}}` → `\textbf{{\color{#668c66}+6.17}}`, `\textcolor[RGB]{0,128,255}{x}` → `\textcolor{#0080ff}{x}`.

## [0.9.7] - 2026-12-25

### Changed

- Reduced converter CPU overhead (~13% faster median wall time and ~28% fewer Python calls across the 19-paper snapshot suite, 0.83 MiB peak Python heap) by caching inline/preprocess/table class flags and fast-pathing plain inline/text/DOM hot paths, and split `_equations.py` and `_inline.py` along one-way responsibility boundaries into `_math.py` + `_equations.py` and `_styles.py` + `_inline.py` while deduplicating float traversal, URL escaping, and TeX boundary helpers; public API, `Block` schema, and conversion output are unchanged by these performance and refactor changes.

### Fixed

- Unwrapped inline single-`<foreignObject>` text-decoration `<svg class="ltx_picture">` elements (such as TikZ dashed-underlined table scores, circled numbers, and framed inline badges inside tables, captions, paragraphs, headings, lists, or footnotes) into their converted inline Markdown content regardless of `render_svg`—preserving nested formatting, math, scripts, and internal links without counting against the SVG figure limit—while keeping genuine vector diagrams and standalone figures on the SVG figure path: e.g. `| FeatUp | *[Inline SVG figure not rendered]* |` → `| FeatUp | 61.95 |`, `Part *[Inline SVG figure not rendered]*` → `Part **1**`.
- Generalized seven narrow converter rules across math, inline formatting, figures, tables, SVG labels, and listings: stripped LaTeXML's internal `\lx@inpgf@ignorespaces` no-op macro in math and extended math-mode tabular normalization to `tabular*`/`tabularx` and booktabs rules (`\toprule`/`\midrule`/`\bottomrule` → `\hline`); propagated font state across nested HTML emphasis tags (`<b>`/`<strong>`/`<i>`/`<em>`, honoring `ltx_font_medium`/`ltx_font_upright`) and decorated `<span>` wrappers inside LaTeXML font spans; skipped `ltx_note` subtrees when locating caption labels; generalized trailing caption punctuation wrappers and unlabeled `ltx_table` subfloat classification beyond `ltx_figure_panel`; recognized slash-separated (`0.59 / 0.48`) and scientific-notation (`1.2e-3`, `$1.2 \times 10^{-3}$`) numeric table cells and blocked full-width section banners from ungrouped ruled headers; expanded rasterized SVG MathML `<mover>` accents to standard combining marks (`\dot`, `\ddot`, `\vec`, `\check`, `\acute`, `\grave`, `\breve`); and extended listing language aliases (`c++<N>`, `c#`, `f#`, `python2`) plus `<math>`-aware fallback code extraction: e.g. `*... is an *ahead type* if ...*` → `*... is an* ahead type *if ...*`, `{\lx@inpgf@ignorespaces\alpha_{1}}` → `{\alpha_{1}}`.

## [0.9.6] - 2026-12-25

### Fixed

- Normalized text-mode `\begin{tabular}{...}...\end{tabular}` environments inside extracted math LaTeX to `\begin{cases}...\end{cases}` (when wrapped in `\left\{...\right.` with at most two unruled columns and no `\hline`, dropping any trailing `\\`) or `\begin{array}{...}...\end{array}` (mapping `p`/`m`/`b`/`X` columns to `l`, dropping `@{...}`/`!{...}`/`>{...}`/`<{...}` modifiers, expanding `*{n}{...}`, unwrapping top-level `\(...\)`, and wrapping plain-text cell runs in `\text{...}` while preserving existing `\text{...}` boxes and their inner `\(...\)`): e.g. `\left\{\begin{tabular}{@{}p{0.5cm}p{1.8cm}}\(1\)&\(q(x)\leq p(x)\)\\ \end{tabular}\right.` → `\begin{cases}1&q(x)\leq p(x)\end{cases}`, `\begin{tabular}{l}\text{if \(h'\in...\)}\end{tabular}` → `\begin{array}{l}\text{if \(h'\in...\)}\end{array}`.
- Normalized raw TeX `\vskip` / `\hskip` glue primitives leaked by LaTeXML into math `alttext`: stripped `\vskip <glue>` and non-positive or leading/trailing `\hskip <glue>` (preserving token boundaries when an adjacent control word meets a following letter, and leaving comments, escaped `\\vskip`/`\\hskip`, longer command names, and non-dimension uses untouched), while rewriting interior positive `\hskip <dimen>` separators to standard `\hspace{<dimen>}`: e.g. `\vskip-5.69054ptc_{i,z_{i}}` → `c_{i,z_{i}}`, `\hskip-5.0pt\mathcal{L}` → `\mathcal{L}`, `A_{\beta}\hskip 28.45274pt\text{with}` → `A_{\beta}\hspace{28.45274pt}\text{with}`.

## [0.9.5] - 2026-12-24

### Fixed

- Stripped empty optional alignment brackets (`[]` / `[ ]`) after `\begin{<env>}` on optional-argument LaTeX math alignment/matrix environments (`array`, `darray`, `tabular`, `aligned`, `gathered`, `alignedat`, `matrix*`, `pmatrix*`, `bmatrix*`, `Bmatrix*`, `vmatrix*`, `Vmatrix*`, `smallmatrix*`) for KaTeX compatibility while preserving non-empty options, `%` comments, escaped `\\begin`, and other environments: e.g. `\begin{array}[]{ll}` → `\begin{array}{ll}`, `\begin{tabular}[]{l}` → `\begin{tabular}{l}`.
- Preserved HTML `<u>`, LaTeXML underline spans (`ltx_underline`, `ltx_ulem_uline`, `ltx_ulem_uuline`, `ltx_ulem_uwave`, `ltx_ulem_dashuline`, `ltx_ulem_dotuline`, `ltx_soul_ul`), and inline CSS `text-decoration: underline` / `line-through` decorations as `<u>...</u>` (and `~~...~~`), keeping outer whitespace outside the markers, nesting cleanly with bold/italic/strikethrough/code, recognizing underlined numeric table cells and split decimals, and exempting `<u>` from hard-break HTML escaping: e.g. `<span class="ltx_text ltx_underline ltx_font_bold">25.8</span>` `**25.8**` → `<u>**25.8**</u>`.
- Preserved inline semantic highlights (`<mark>`, `ltx_soul_hl`, and chromatic inline `--ltx-bg-color` / `background-color` / `background` spans, filtering out transparent, white, black, neutral-gray backgrounds, `ltx_rule` bars, and table cell/row shading) as `<mark>...</mark>`, merging adjacent same-color highlight spans separated only by whitespace while keeping different colors separate: e.g. consecutive `#FFFF00` token spans `departure of the French` → `<mark>departure of the French</mark>`, `<span style="--ltx-bg-color:#FADC78;">??</span>` `` `??` `` → `` <mark>`??`</mark> ``.

## [0.9.4] - 2026-12-22

### Fixed

- Merged multi-row grouped table headers that omit a top rule on row 0 when a full horizontal boundary separates the grouped sub-header row(s) from the body (and avoided pulling full-width section banner rows or `rowspan`-crossing body rows into grouped headers): e.g. `|  | ResNet-50 |  | ResNet-101 |  |` + body `| share features? | AP<sub>@0.5</sub> | AP | AP<sub>@0.5</sub> | AP |` → `| share features? | ResNet-50 / AP<sub>@0.5</sub> | ResNet-50 / AP | ResNet-101 / AP<sub>@0.5</sub> | ResNet-101 / AP |`.

## [0.9.3] - 2026-12-22

### Fixed

- Generalized table horizontal-rule detection to combine top rules (`ltx_border_t+`) on row `r` with bottom rules (`ltx_border_b+`) on row `r - 1` by thickness (never crossing a `rowspan`), unifying multi-row header merging, partial `\cmidrule` separators, and stacked subtable splitting (`>= 2` rules such as `ltx_border_tt`, `ltx_border_ttt`, or `ltx_border_bb`): e.g. a bottom-ruled subtable boundary now splits cleanly into two pipe tables, and bottom-ruled wrapped headers merge into `| Model | Vision / Top-1 | Training Epochs |`.
- Generalized table numeric body-row detection to recognize math-wrapped numbers (`$80.1$`, `$75.0\%$`), `±` uncertainties (`$91.2 \pm 0.3$`, `81.5 ± 0.4`), parenthesized deltas (`38.3 (+5.6)`), and footnote/script-annotated values (`74.2<sup>†</sup>`), preventing numeric body rows from merging into guessed headers or splitting subtables: e.g. `| Method Ours | Acc $91.2 \pm 0.3$ |` → header `| Method | Acc |` + body `| Ours | $91.2 \pm 0.3$ |`.
- Expanded LaTeXML math text-symbol normalization from 3 hardcoded commands to the standard TeX/textcomp and `\lx@*` text-symbol set (`\textquoteleft`/`\textquoteright`, `\textendash`/`\textemdash`, `\textdegree`, `\textpm`, `\texttimes`, `\lx@paragraphsign`, `\lx@dagger`, etc.) and matched all LaTeXML equation layout pad classes (`ltx_eqn_left_padleft/right`, `ltx_eqn_right_padleft/right`, etc.): e.g. `$\text{90\textdegree}$` → `$\text{90°}$`, and left-aligned `align*` groups no longer emit extra empty `&` columns.
- Checked DOM `<math>` presence instead of string `$` search when keeping LaTeXML typewriter spans plain, supported general HTML/LaTeXML strikethrough (`<del>`, `<s>`, `<strike>`, `ltx_soul_st`, `ltx_ulem_sout`), and fixed nested `ltx_tag` spans inside captions so labels are not duplicated: e.g. `<span class="ltx_font_typewriter">$PATH</span>` `$PATH` → `` `$PATH` ``, `<del>old</del>` `old` → `~~old~~`.
- Generalized multi-caption `<figure>` splitting to recognize direct `ltx_caption` elements (not only `<figcaption>`) and attach trailing punctuation panels/text in split slices too, extracted listing fence languages strictly from `ltx_lst_language_*` with alias normalization (`c++`/`cxx` → `cpp`, `python3` → `python`), counted em-quad `\u2001` algorithm indentation and separated adjacent math in listing lines, stripped additional unambiguous front-matter metadata classes (`ltx_note_frontmatter`, `ltx_role_curraddr`, `ltx_role_dedicatory`, `ltx_role_corresp`/`correspondent`, `ltx_role_email`, `ltx_role_orcid`, `ltx_role_newpage`), and added SVG `foreignObject` `<msubsup>` rendering plus viewBox-scaled white backdrops.

## [0.9.2] - 2026-12-20

### Fixed

- Rewrote vertical bars inside `$...$` / `$$...$$` math in table cells as `\vert` / `\Vert` (`\|` and `||` → `\Vert`, single `|` → `\vert`, preserving delimiter prefixes such as `\left|` → `\left\vert` and `\left\|` → `\left\Vert`) instead of escaping every `|` in a cell to `\|`, while still escaping `|` outside math (including inside inline code spans): e.g. `| $\|\Theta\|$ |` → `| $\vert\Theta\vert$ |`, `| $\|\|W_{q}\|\|_{F}=61.95$ |` → `| $\Vert W_{q}\Vert_{F}=61.95$ |`.
- Omitted the `"0"` placeholder label on unreferenced `footnotetext` and standalone footnote paragraphs (LaTeX's `\blfootnote` / `\footnotetext[0]` mark) while keeping symbol and positive integer labels: e.g. `0 Compared to V1, this draft...` → `Compared to V1, this draft...`.
- Recognized LaTeXML's thick top-rule class (`ltx_border_ttt`, emitted for booktabs `\toprule`) alongside `ltx_border_t` and `ltx_border_tt` when merging multi-row table headers: e.g. `| Model&Method | # Trainable | WikiSQL |` + body `|  | Parameters | Acc. (%) |` → `| Model&Method | # Trainable Parameters | WikiSQL / Acc. (%) |`.

## [0.9.1] - 2026-12-18

### Fixed

- Kept row-header-only tables (`ltx_th_row` without `ltx_th_column`, `<thead>`, column-grouping `colspan`, or a full rule below the first row) headerless with an empty Markdown header row (`|  |  |`) instead of merging rows above the first internal divider into one header row: e.g. `| Document Summary REINA 1 REINA 2 | ... |` → `|  |  |\n| --- | --- |\n| Document | ... |\n| Summary | ... |`.
- Parsed LaTeXML `ltx_colspan_N` and `ltx_rowspan_N` classes on span-based tables (`<span class="ltx_tabular">`), aligning spanned columns and merging multi-row headers the same way as HTML `colspan`/`rowspan` attributes: e.g. `|  | WMT14 | IWSLT14 |  |  |  |` + `| **Models** | En-De | De-En | De-En | Latency | Speedup |` → `| **Models** | WMT14 / En-De | WMT14 / De-En | IWSLT14 De-En | Latency | Speedup |`.
- Stopped splitting tables on full-width or single-cell group-label rows carrying `ltx_border_tt` (requiring stacked subtable boundaries to define multiple columns or a column-grouping colspan and keep a distinct column header and body row on both sides): e.g. `*End-to-end Object Detectors*` now stays a body row inside the single table while genuine stacked subtables (`Model | **Perl** | ...`) still split.
- Stripped LaTeXML `ltx_ERROR` undefined-macro nodes (omitting blocks left empty while keeping sibling text): e.g. stray `\@titlefont` and `\@tabular` paragraphs removed.
- Stripped front-matter publication metadata (`ltx_pubnotes`, `ltx_pubnote`: conference, booktitle, ISBN, DOI, CCS, journal, volume) instead of emitting them as body paragraphs between the title and abstract, while keeping `ltx_keywords` (`**Keywords:** ...`) intact.
- Escaped literal `*`, `` ` ``, `\`, and non-intraword `_` inside Markdown bold/italic emphasis spans (outside math and inline code), and preserved header emphasis merging across escaped trailing `\*`: e.g. `<span class="ltx_text ltx_font_bold">*</span>` `*****` → `**\***`.

## [0.9.0] - 2026-12-18

### Added

- Added opt-in `link_internal_refs: bool = False` to `convert()` and `convert_arxiv()` to emit `[text](#<LaTeXML-id>)` Markdown links for internal `<a class="ltx_ref" href="#...">` references (citations and figure/table/equation/section cross-references) whose target `id` exists in the document, while keeping external links, missing targets, math, code, and the default (`False`) output plain text: e.g. `Li et al. (2021a)` → `[Li et al. (2021a)](#bib.bib48)`, `Figure 1` → `[Figure 1](#S1.F1)`.
- Added `Block.entry_ids: tuple[str, ...] = ()` listing each rendered `ltx_bibitem`'s LaTeXML `id` in exact Markdown list order on `"references"` blocks (and `()` on all other block types), without changing Markdown output.

### Fixed

- Rendered LaTeXML `ulem` strikethrough spans (`ltx_ulem_sout`, `\sout{...}`) as GFM `~~...~~` (keeping outer whitespace outside the markers, preserving nested/combined emphasis and color wrappers, and escaping any literal `~` in the same prose unit): e.g. `deleted tokens with red strikethrough` → `deleted tokens with ~~red strikethrough~~`.
- Attached punctuation-only (`.`, `,`, `;`) `ltx_figure_panel` paragraphs immediately following a caption inside a `<figure>` (including single-cell `ltx_flex_figure` wrappers) to the end of that caption instead of emitting a standalone punctuation paragraph: e.g. `**Figure 3:** ... ~~red strikethrough~~\n\n.` → `**Figure 3:** ... ~~red strikethrough~~.`.

## [0.8.0] - 2026-12-18

### Changed

- **Breaking:** Rendered LaTeXML `ltx_keywords` containers as a single `"paragraph"` block (`**Keywords:** ...` / `**Index Terms:** ...`) instead of an H6 `"heading"` block followed by one or more `"paragraph"` blocks, fixing shattered inline spans inside keywords without a `<p>` wrapper: e.g. `###### Keywords:\n\ngalaxies: ... (ISM:)\n\nH\n\nii\n\nregions` → `**Keywords:** galaxies: ... (ISM:) H ii regions`.

### Fixed

- Repaired non-flanking emphasis boundaries per CommonMark §6.2 by moving edge punctuation (or an edge atomic inline span such as `$...$`, `` `...` ``, `<sup>...</sup>`, `[^...]`, or `\X`, plus any newly exposed edge whitespace) outside `*` / `**` / `***` markers and dropping markers left empty: e.g. `*latent-*GLAT` → `*latent*-GLAT`, `*[*MS07*]*` → `[MS07]`, `***Definition 3 ($k$-skeleton).***The` → `***Definition 3 ($k$-skeleton)***.The`.
- Improved multi-row/multi-column table header merging: column groups (`colspan > 1`, or 1-column sub-labels separated by a partial `\cmidrule` in a non-full-rule row) now join with ` / `, same-column wrapped labels keep a space or join directly across trailing word hyphens (`**Fine-**` + `**tune**` → `**Fine-tune**`), and adjacent header fragments with matching emphasis merge into one span instead of leaving fragmented `** **` boundaries: e.g. `| **Python** **EM** |` → `| **Python / EM** |`, `| **Tiny /** **Small** |` → `| **Tiny / Small** |`, `| ***Cityscapes*** (mIoU$\uparrow$) **DINO** **v3-S** |` → `| ***Cityscapes*** (mIoU$\uparrow$) / **DINO / v3-S** |`.
- Normalized LaTeXML's private `\lx@sectionsign` macro to `§` in extracted math LaTeX (scanning `@` inside control words while keeping `\@` spacing and longer command names untouched): e.g. `Section ($\lx@sectionsign$ 4.3)` → `Section ($§$ 4.3)`.

## [0.7.0] - 2026-12-18

### Changed

- **Breaking:** Removed the `link_citations` parameter and `[label](#ref-<N>)` citation-anchor rewriting from `convert()` and `convert_arxiv()` (standard Markdown renderers do not generate `#ref-<N>` targets on `## References` list items, so inline citations always stay plain text): e.g. `convert(html, link_citations=True)` is removed; citations render as `[34]` / `(Mora et al., 2014)`.
- **Breaking:** Kept LaTeX package macros verbatim in extracted math instead of rewriting them for KaTeX (`\mbox`, `\textsc`, `\mathbbm`, `\mathds`, `\xlongrightarrow`, `\sslash`), while keeping normalization of LaTeXML text-expansion artifacts (`\textquoteright` → `’`, `\textmu` → `µ`, `\textsuperscript`/`\textsubscript`): e.g. `$\Delta_{\text{num}}$` → `$\Delta_{\textsc{num}}$`, `$\mathbb{1}_{\ell}$` → `$\mathds{1}_{\ell}$`, `$X\xrightarrow{\widetilde{q}_{2}}Y\mathbin{/\!/} G$` → `$X\xlongrightarrow{\widetilde{q}_{2}}Y\sslash G$`.
- Removed heuristic code-language guessing (`python` / `cpp` / `algorithm` regexes) for fenced code blocks; fence info strings now come strictly from LaTeXML semantic classes (`ltx_lst_language_<name>`, `ltx_algorithm`, `ltx_float_algorithm`), leaving unannotated listings bare: e.g. ```` ```python ```` on an unannotated listing → ```` ``` ````.
- Removed the static-TLD plain-text URL joiner; broken URLs inside `<a href="http(s)://...">` elements whose visible text matches their `href` are still repaired from `href`.
- Restricted `## Abstract` heading normalization strictly to `ltx_title_abstract` elements rather than matching arbitrary headings whose text happens to be `"Abstract"`: e.g. `<h3 class="ltx_title_subsection">Abstract</h3>` now stays `### Abstract` (`level == 3`) instead of becoming `## Abstract` (`level == 2`).
- Reduced converter CPU overhead and Python peak heap without changing output byte for byte: switched HTML parsing to `etree.HTMLParser` with C-level `ElementDefaultClassLookup(element=HtmlElement)` and 64 KiB chunked UTF-8 feeding, cached parsed `class` frozensets, fast-pathed `_tag_name` / `_render_inline` / `_render_link_text` / `_strip_wrapping_math_delimiters` / `normalize_lines`, and indexed block-span `<p>` elements during preprocessing.

### Fixed

- Threaded `figure_collector` through equation tables, data tables, lists, headings, captions, and footnotes so inline `<svg class="ltx_picture">` diagrams inside those containers rasterise when `render_svg=True` instead of emitting `*[Inline SVG figure not rendered]*` (e.g. all 9 TikZ diagrams in arXiv 2405.11943v2 now render to PNGs).
- Rendered LaTeXML span-based tables (`<span class="ltx_tabular">`) and minipage subfigures (`<span class="ltx_figure">` with `<span class="ltx_caption">`) inside `<p>` as structured Markdown tables, separated subfigures, and bold captions instead of flattening them into a single prose line: e.g. `Table 21: WinoBias. **Model** **Avg** StarCoder2-3B 0.27` → `**Table 21:** WinoBias.\n\n| **Model** | **Avg** |\n| --- | --- |\n| StarCoder2-3B | 0.27 |`, and `![Figure](a.png) (a) First ![Figure](b.png) (b) Second` → separated image and `**(a)** First` / `**(b)** Second` caption blocks.
- Rendered `<dl>` description lists (`ltx_description`) as `"list"` blocks (`- <term> <definition>`, preserving `<dt>` formatting and multi-block `<dd>` indentation) instead of splitting `<dt>` and `<dd>` into detached plain paragraphs: e.g. `(A)\n\nFor all $k$...` → `- **(A)** For all $k$...`.
- Dropped all-empty table body rows (such as trailing `ltx_border_tt` horizontal-rule rows): e.g. trailing `|  |  |  |  |` removed.
- Stripped invisible LaTeX spacing placeholders (`ltx_phantom`, `\phantom`/`\hphantom`/`\vphantom`) while preserving trailing text: e.g. `hep-ph/***FTUAM-21-xx` → `FTUAM-21-xx`.

## [0.6.7] - 2026-12-18

### Fixed

- Repaired LaTeXML whitespace-broken URLs in both `<a href="http(s)://...">` elements whose visible text is the split URL (returning the clean `href`, while keeping descriptive links and non-`http(s)` links plain text) and plain-text `http(s)://` hostnames outside code and math (without merging sentence-ending periods): e.g. `https://arxiv. org/abs/2303.09540` → `https://arxiv.org/abs/2303.09540`, `https://vicuna. lmsys. org` → `https://vicuna.lmsys.org`.
- Normalized LaTeXML math artifacts and unambiguous package aliases in extracted LaTeX with control-word boundary and brace-aware parsing for KaTeX/MathJax compatibility: `\mbox` / `\textsc` → `\text`, `\textquoteright` → `’`, `\textmu` → `µ`, `\textsuperscript{...}` / `\textsubscript{...}` → `^{\text{...}}` / `_{\text{...}}` (or `\(^{\text{...}}\)` / `\(_{\text{...}}\)` inside text boxes), `\mathbbm` / `\mathds` → `\mathbb`, `\xlongrightarrow` → `\xrightarrow`, and `\sslash` → `\mathbin{/\!/}`: e.g. `$\text{Euler\textquoteright s}$` → `$\text{Euler’s}$`, `$\sum_{j}\mbox{\(x\)}$` → `$\sum_{j}\text{\(x\)}$`.
- Escaped literal `~` as `\~` in rendered prose when a paragraph, list item, heading, caption, footnote, or table cell contains `~~` or two or more unescaped `~` characters outside math, inline code, fenced code, and URLs, preventing GFM strikethrough while keeping single isolated tildes clean: e.g. `from ~5 to ~10 layers` → `from \~5 to \~10 layers`, while `~5 layers` and `https://host/~user` stay unchanged.
- Stopped applying the `algorithm` pseudo-code language heuristic to source code decoded from `ltx_listing_data` (or raw text fallbacks), restricting `algorithm` detection to LaTeXML algorithm environments (`ltx_algorithm`, `ltx_float_algorithm`) and `ltx_listingline` DOM pseudo-code so real source listings (such as shell scripts containing `for ... do` and `$VAR`) are not mislabeled ```` ```algorithm ````.
- Fixed shattered code in list items and inline `\lstinline` spans: block listings (`ltx_listing`, `ltx_lstlisting`, `ltx_algorithm`) and `<pre>` inside `<li>` now render as indented fenced code blocks instead of falling back to inline rendering (which leaked `⬇` download icons and shattered tokens), and inline `<span class="... ltx_lstlisting">` spans now render as a single inline code span without nested backticks or bolded keywords: e.g. `` `declare`**function**`_``<T>(): T` `` → `` `declare function _<T>(): T` ``.

## [0.6.6] - 2026-12-18

### Fixed

- Unified author-year `ltx_tag_bibitem` deduplication so both surname-first and `"Firstname Surname"` bibliography blocks match the tag's full first-author surname against the start or end of the `ltx_bibblock`'s first-author segment and require the tag's 4-digit year to appear in the entry body, preserving tags whose year appears only in the tag or whose multi-word surname only partially matches: e.g. `- Mora et al. (2014) Mora, H. et al. Notes on sparse queues.` now stays intact instead of dropping `(2014)`.
- Adjacent inline math spans with no intervening text are now separated by a single space so their `$` delimiters do not meet as `$$` and break Markdown math parsers: e.g. `***Trimap* $\delta_{1}$$\uparrow$**` → `***Trimap* $\delta_{1}$ $\uparrow$**`.
- When a document has multiple `ltx_bibliography` sections whose entries render identically (such as a merged main paper and supplementary material where LaTeXML points every `<cite>` at the later copy), `link_citations=True` now aliases later duplicate entries to the first bibliography's `#ref-<N>` while keeping distinct entries in later bibliographies at their own 1-based positions: e.g. `[Chambon et al. 2026](#ref-40)` → `[Chambon et al. 2026](#ref-2)`.

## [0.6.5] - 2026-12-17

### Changed

- Split internal converter modules into `_footnotes.py`, `_references.py`, and `_figures.py` while keeping a strict one-way import DAG, cached rendered `ltx_bibitem` strings across citation preparation and bibliography rendering, and streamlined hot-path class checks and plain-text leaf spans in `_render_inline`. The public API, `Block` schema, and conversion output (`markdown`, `blocks`, and `figures`) are unchanged byte for byte, while whole-paper conversion is ~18–32% faster across the 19-paper snapshot suite.

## [0.6.4] - 2026-12-17

### Fixed

- Author-year `ltx_tag_bibitem` deduplication now also covers ACL/EMNLP-style `"Firstname Surname"` bibliography blocks when the tag's surname (including hyphenated, accented, and multi-word surnames) ends the `ltx_bibblock`'s first-author segment and the tag's 4-digit year also appears in the entry body, while still preserving bracketed tags, non-matching tags, entries whose year appears only in the tag, and `#ref-<N>` citation numbering: e.g. `- Al-Rfou et al. (2019) Rami Al-Rfou, ... 2019.` → `- Rami Al-Rfou, ... 2019.`.
- Vertically stacked subtables inside a single `<table>` separated by full-width double top rules (`ltx_border_tt` on every column, not cutting a `rowspan`, on a non-empty non-numeric header row with valid header + body rows on both sides) now split into separate Markdown tables separated by a blank line inside the same `"table"` block, each with its own header merging and empty-column trimming: e.g. a stacked `X-En` / `Vocab Size (K)` or `Model | **Perl** | ...` row now opens a new pipe table with its own `| --- |` separator instead of degrading into a body row.

## [0.6.3] - 2026-12-17

### Fixed

- Redundant author-year `ltx_tag_bibitem` labels (containing a 4-digit year, not `[...]` or numeric numbering) whose leading author word matches the start of the immediately following `ltx_bibblock` are now omitted instead of repeating the author and year at the start of bibliography entries, while preserving numeric/key tags (`[1]`, `1.`, `[Vas17]`), non-matching tags, and `#ref-<N>` citation numbering: e.g. `- Akhbardeh et al. (2021) Akhbardeh, F., ...` → `- Akhbardeh, F., ...`.
- Line breaks (`<br>`, including `<br class="ltx_break">` with surrounding whitespace or em-spaces) inside captions (`<figcaption>` / `ltx_caption`) now collapse into a single space like headings and table cells instead of emitting CommonMark hard line breaks (`\`): e.g. `**Algorithm 1** ... Pytorch-like\\\nParallel Pseudocode` → `**Algorithm 1** ... Pytorch-like Parallel Pseudocode`. Paragraphs and list items keep hard line breaks.

## [0.6.2] - 2026-12-17

### Fixed

- Multi-row `<thead>` merging without a row-0 `colspan` now stops before any full horizontal rule (`ltx_border_t` / `ltx_border_tt`) or numeric row and keeps full-width title rows alone, so body rows pulled into `<thead>` by LaTeXML's `ltx_guessed_headers` stay in the table body: e.g. `| **Metric** Total words | **CLIP** 992 | **SuperCLIP** 992 |` → `| **Metric** | **CLIP** | **SuperCLIP** |` followed by body row `| Total words | 992 | 992 |`.

## [0.6.1] - 2026-12-17

### Fixed

- Multi-row table headers without a `colspan` in the first row (wrapped single-column headers bounded by `\toprule` and the first `\midrule`, headers whose second row carries a shared `colspan` sub-label, and explicit multi-row `<thead>` blocks) now merge into the single Markdown header row instead of dropping the second header row into the body: e.g. `|  | Middle |` + body `| Model | Eastern |` → `| Model | Middle Eastern |`, and `| **Descriptive Instructions** | **Lazy Instructions** |` + body `| **Pass@1** |  |` → `| **Descriptive Instructions** **Pass@1** | **Lazy Instructions** **Pass@1** |`.
- Table normalization now drops completely empty spacer columns (empty in both the header and every body row) and omits strut-only tables whose cells are all empty: e.g. `| CLIP-RN | 50 |  | 86.4 |` → `| CLIP-RN | 50 | 86.4 |`, and 1×1 empty rule tables (`|  |\n| --- |`) are omitted.
- A `<figure>` whose direct children cleanly partition into two or more `[content, <figcaption>]` (or `[<figcaption>, content]`) pairs (such as multiple tables or a table and a figure sharing one float environment) now splits into separate top-level `Block` items with each slice's own `type`, primary content `id` and footnotes, keeping `Conversion.markdown` unchanged except that footnotes inside a split slice now follow that slice's own block: e.g. one `Block(id="A1.F22", type="table")` holding a table and a figure → `Block(id="A1.F22.2", type="table")` and `Block(id="A1.F22.g1", type="figure")`.

## [0.6.0] - 2026-12-16

### Changed

- **Breaking:** Bibliography citation linking (`[label](#ref-<N>)`) is now opt-in via `convert(..., link_citations=False)` and `convert_arxiv(..., link_citations=False)` instead of always on. By default (`link_citations=False`), citations stay plain text: e.g. `Following [[34](#ref-34)]` → `Following [34]`, `Queues ([Mora et al., 2014](#ref-2))` → `Queues (Mora et al., 2014)`, `reflection.<sup>[36](#ref-36)</sup>` → `reflection.<sup>36</sup>`. Pass `link_citations=True` to keep the `v0.5.0` `#ref-<N>` Markdown links.

## [0.5.0] - 2026-12-16

### Changed

- **Breaking:** Bibliography links inside `<cite>` elements that target a rendered `ltx_bibitem` in the same document now render as Markdown links `[label](#ref-<N>)` instead of plain text, where `N` is the target entry's 1-based position across the document's rendered `## References` list items (matching printed order even when LaTeXML's HTML `id` differs, and working uniformly for author-year and non-numeric bibliographies): e.g. `Following [34]` → `Following [[34](#ref-34)]`, `Radford et al. (2021)` → `[Radford et al. (2021)](#ref-68)`, `Queues (Mora et al., 2014)` → `Queues ([Mora et al., 2014](#ref-2))`. Citations inside code spans, listings or bibliographies, as well as broken, external or non-citation links, still stay plain text.

### Fixed

- Bibliography back-reference spans (`ltx_bib_cited`, e.g. `Cited by: §1, §1, Table 1.`) are now stripped from `ltx_bibitem` entries instead of rendering as dead plain-text references at the end of bibliography lines: `- [18] S. Y. Gadre et al. DataComp, 2023. Cited by: §1, §1.` → `- [18] S. Y. Gadre et al. DataComp, 2023.`.
- Captionless outer `<figure>` and `ltx_flex_figure` layout wrappers that hold independent captioned `<figure>` panels (such as side-by-side minipage floats or mixed figures and `\captionof{table}` tables) now split into separate top-level `Block` items with their own `id` and `type`, keeping `Conversion.markdown` unchanged except that footnotes inside an unwrapped panel now follow that panel's own block, while captioned `<figure>` elements with `(a)`/`(b)` subpanels remain a single block: e.g. one `Block(id="A2.T27", type="table")` wrapping two minipage tables → `Block(id="A2.T27.fig1", type="table")` and `Block(id="A2.T27.fig2", type="table")`.

## [0.4.0] - 2026-12-15

### Changed

- Replaced `beautifulsoup4` with `lxml` (`lxml>=6.2.1`) for HTML parsing and DOM traversal, merged tree preprocessing into a single pass skipping `<math>` and `<svg>` subtrees, and short-circuited footnote scanning and duplicate block normalization. The public API and conversion output (`markdown`, `blocks`, and `figures`) are unchanged byte for byte, while whole-paper conversion is roughly 10× faster.

## [0.3.1] - 2026-12-15

### Fixed

- Paired unescaped `$...$` inside math expressions (such as in `\mbox{...}` or `\text{...}`) are now rewritten as `\(...\)` after stripping outer delimiters, instead of leaving raw `$` inside `$...$` where Markdown math parsers close the formula early: `$\sum_{j}\mbox{${\mathbb{E}}[\,C_{j}\,]$}$` → `$\sum_{j}\mbox{\({\mathbb{E}}[\,C_{j}\,]\)}$`. Escaped `\$` and unpaired `$` stay untouched, and bare `$$` still escapes to `\$\$`.
- Inline code (`<code>` and LaTeXML typewriter spans) now closes its backticks before a LaTeXML superscript or subscript (`<sup class="ltx_sup">`, `<sub class="ltx_sub">`) and reopens them after when more text follows, instead of trapping HTML script tags inside backticks: `` `rf+sa-CNN<sup>∗</sup>(Simul.)` `` → `` `rf+sa-CNN`<sup>∗</sup>`(Simul.)` ``. Literal `<sup>` text in code stays inside backticks.

## [0.3.0] - 2026-12-15

### Added

- `Block`, `Conversion.blocks` and `ArxivConversion.blocks`: every conversion now also returns `blocks: tuple[Block, ...]` in document order, where each frozen `Block` carries `id: str | None` (the LaTeXML element `id`, or the parent element's `id` for a heading without one), `type` (`"heading"`, `"paragraph"`, `"equation"`, `"figure"`, `"table"`, `"list"`, `"quote"`, `"code"` or `"references"`), `part` (`"abstract"`, `"body"`, `"appendix"` or `"references"`), `level: int | None` (the number of `#` in `markdown` for headings, else `None`) and `markdown: str`. `result.markdown` is unchanged byte for byte and equals `"\n\n".join(block.markdown for block in result.blocks)`.

## [0.2.0] - 2026-12-14

### Added

- `convert_arxiv(..., total_timeout=60.0, max_bytes=25_000_000)`: `total_timeout` bounds the whole download (both requests and their redirects) with one deadline; `max_bytes` bounds the size of one response body. Both, like `timeout`, must be finite and greater than 0, and the two time limits at most 86 400 s (one day), else `ValueError` before any request.

### Changed

- The package is licensed under the MIT License (`LICENSE`); it was marked proprietary before.
- `convert_arxiv` now limits every download by default, and raises `ArxivError` where it used to carry on: a redirect to anything but `https://arxiv.org` or `https://ar5iv.labs.arxiv.org` on port 443, a redirect without a usable `Location`, more than 5 redirects for one request, a request to arxiv.org that ends outside `https://arxiv.org/html/`, a body over 25 MB (`max_bytes`) or shorter than its `Content-Length`, and a download still running after 60 s (`total_timeout`). Before, it followed any redirect urllib followed, read a body of any size and ran as long as each socket operation stayed under `timeout`. The documentation of `timeout` now says what it always did: it bounds each socket operation, not each request.
- `ArxivConversion.arxiv_id` now carries the version for arxiv.org pages that have no version stamp but name the version in their `<base href>` (older pages, such as arXiv 2503.23058): `convert_arxiv("2503.23058").arxiv_id` was `"2503.23058"` and is now `"2503.23058v1"`.
- `convert_arxiv` with an id without a version now tries ar5iv when the request to arxiv.org fails in any way, not only when it answers 404: before, an HTTP error other than 404, a timeout or a network error on arxiv.org raised `ArxivError` at once. A result from ar5iv has `url` on ar5iv and `arxiv_id` without a version. When ar5iv fails too or lacks the paper, the `ArxivError` names both URLs and what each answered, and is never `ArxivHtmlNotFound`. An id with a version still raises at once, and nothing more is requested once `total_timeout` has run out.

## [0.1.0] - 2026-12-14

### Added

- `convert(html, *, base_url=None, render_svg=False, figure_prefix="")`: converts one LaTeXML-generated HTML document (arXiv HTML, ar5iv) into Markdown: headings, paragraphs and inline formatting, inline and display math as LaTeX, tables with merged cells expanded, images with captions, code and algorithms, footnotes and references. The README's "Output contract" documents every structure.
- `Conversion`, the result of `convert`: `markdown`, and `figures` (PNG bytes by filename).
- Inline SVG figures (`ltx_picture`) become the marker `*[Inline SVG figure not rendered]*`. With `render_svg=True` (the `svg` extra), they are rasterised to PNG, returned in `Conversion.figures` and linked as `![Figure](<figure_prefix>svg_<16 hex digits>.png)`. Without PyMuPDF, `render_svg=True` raises `ImportError` naming `paper-parser[svg]`.
- `convert_arxiv(paper, *, render_svg=False, figure_prefix="", timeout=30.0)`: downloads one paper's HTML by new-style arXiv id (`2305.18290` or `2305.18290v3`) from `https://arxiv.org/html/`, falling back to `https://ar5iv.labs.arxiv.org/html/` for ids without a version, and converts it. Never falls back to PDF; no retries or rate limiting. Uses only the standard library's `urllib`.
- `ArxivConversion`, the result of `convert_arxiv`: `markdown`, `figures`, `arxiv_id` (with the version the page states, when it states one) and `url` (the final URL of the page fetched, also the `base_url` it was converted with).
- Errors for `convert_arxiv`: `ArxivError` (any download failure), and its subclasses `InvalidArxivId` (also a `ValueError`) and `ArxivHtmlNotFound` (neither site has the paper's HTML).
