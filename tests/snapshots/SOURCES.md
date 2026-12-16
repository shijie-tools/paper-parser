# Snapshot sources

Every snapshot case: where it came from, its license, and what it covers. Only CC BY, CC BY-SA, CC0 or public-domain papers are used, so every case is committed and every change to its output shows in `git diff`.

Cases are chosen for the LaTeXML structures they cover. The cases are added together with the converter.

arXiv regenerates its HTML with newer LaTeXML releases, so a fresh download of the same version may differ from these inputs. Record the LaTeXML version whenever a case is added or refreshed.

## Cases

Each `input.html` is a whole page, not trimmed, downloaded on 2026-12-14 (UTC) from `https://arxiv.org/html/<case>` unless a note below says otherwise. The version in each case name is the one the page carries. LaTeXML is LaTeXML oxide unless the table says otherwise.

| Case | Short title | License | Source, LaTeXML | Size | Covers |
|---|---|---|---|---|---|
| `1701.06639v1` | On the complexity of generalized chromatic polynomials | CC0 1.0 | ar5iv, oxide 0.8.0 | 713 KB | ar5iv markup; theorems and proofs; a description list (`<dl>`); `\thanks` and address notes; footnote marks without their text (`ltx_role_footnotemark`); TikZ figures; item labels such as `(ii.a)` in `<ol>` |
| `2112.12750v1` | SLIP | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 401 KB | tables with cells spanning rows and numeric column headers under group labels; bold cells with a medium-weight part (`38.3 (+5.6)`); an unnumbered algorithm; a Python listing with its source embedded (`ltx_listing_data`); SVG figure files (`<object>`); subfigure grids |
| `2312.10275v2` | Sustainable Data Management | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 53 KB | footnotes in a caption and in typewriter text; numbered equations; an SVG figure file |
| `2402.18614v1` | Deep Neural Network Models Trained With A Fixed Random Classifier Transfer Better Across Domains | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 136 KB | an inline pgfplots figure (`svg.ltx_picture`); an address note after the abstract (`ltx_role_address`); `1.` item labels; table cells spanning rows |
| `2402.19173v1` | StarCoder 2 and The Stack v2 | CC BY-SA 4.0 | arxiv.org/html, oxide 0.7.6 | 813 KB | tables built from spans (`span.ltx_tabular`); side-by-side minipage tables in a captionless `ltx_table` (`#A2.T27`); inline enumerations; `<code>`, `<pre>` and verbatim text; Python listings with embedded source; notes in table cells; subscripts; LaTeXML column headers (`ltx_th_column`); a TikZ figure |
| `2405.11943v2` | Chow ring of the stack of plane nodal curves | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 711 KB | aligned and gathered equation groups; equations in list items; a footnote inside an equation; TikZ figures with math in `foreignObject`; a paragraph of nothing but an unresolved citation (`*`); `ltx_nopad` cells that split no number; proofs |
| `2406.07843v3` | Self-Attention-Based Contextual Modulation Improves Neural System Identification | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 242 KB | a footnote text standing alone (`ltx_role_footnotetext`); a line break in a caption; image-only subfigure rows; typewriter text; author-year citations; SVG figure files |
| `2409.00921v1` | Statically Contextualizing Large Language Models with Typed Holes | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 341 KB | OCaml listings (`ltx_lst_language_caml`) with embedded source; typewriter text holding math; SVG `<polygon>`; publication notes and dates |
| `2409.18172v2` | Casimirs of the Virasoro Algebra | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 298 KB | equation groups whose number spans several rows (`ltx_tag_equationgroup`); an acknowledgements section |
| `2412.18716v2` | Design and Evaluation of Privacy-Preserving Protocols for Agent-Facilitated Mobile Money Services in Kenya | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 350 KB | quotes (`ltx_quote`, `<blockquote>`); proofs; SVG `<text>`; upright spans inside italic text; LaTeXML column headers |
| `2502.19069v1` | Hermite's letters to Francisco Gomes Teixeira | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 196 KB | `eqnarray` groups; quotes; typewriter text holding math; SVG `<circle>` and `<line>`; line breaks in bibliography entries |
| `2503.11470v1` | Topological Dictionary Learning | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 451 KB | numbered algorithms with nested blocks and math in their lines; spans both bold and italic; aligned equation groups; a `\thanks` note; SVG figure files |
| `2503.23058v1` | Statistical complexity of software systems represented as multi-layer networks | CC BY 4.0 | arxiv.org/html, LaTeXML 0.8.8 | 223 KB | a `<base href>`; undefined macros (`ltx_ERROR`); subject classification; an address note; left-aligned equations (`ltx_eqn_left_padleft`); image-only subfigure rows |
| `2505.03349v1` | Stochastic scheduling with Bernoulli-type jobs through policy stratification | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 1381 KB | equation tables set as spans inside a paragraph (`span.ltx_eqn_table` in a `<p>`), so display `<math>` inside a paragraph; short text inside equation rows; theorem and lemma headings; aligned equation groups; TikZ figures with math in `foreignObject` |
| `2505.23833v1` | Benchmarking Abstract and Reasoning Abilities Through A Theoretical Perspective | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 588 KB | an affiliation notice (`ltx_role_affiliationnotice`); table cells spanning rows; nested SVG (`ltx_nestedsvg`); verbatim blocks (`<pre>`); `ltx_nopad` cells that split no number |
| `2506.13124v1` | Parameter Recovery Study on IZI | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 249 KB | `eqnarray` groups with text in their rows; `\citeauthor`; a table footer (`<tfoot>`); dates, publication notes and a `\thanks` note; left-aligned equations |
| `2512.17369v3` | Generalized Kerr-Schild gauge | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 206 KB | no `<h1>` title; a table of contents; `eqnarray` groups; `\phantom` |
| `2602.00735v1` | Massively parallel Schwarz methods for the high frequency Helmholtz equation | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 179 KB | an algorithm (`ltx_algorithm`) whose listing has no embedded source; undefined macros (`ltx_ERROR`); typed bibliography entries (`ltx_bib_*`) and back-references (`ltx_bib_cited`); an inline quote; `(i)` item labels in a `<ul>` |
| `2605.01940v1` | Mid-infrared photo-induced force microscopy (IR-PiFM/PiF-IR) | CC BY 4.0 | arxiv.org/html, oxide 0.7.6 | 208 KB | a bibliography headed "Notes and references", with author-year entries and back-references (`ltx_bib_cited`); footnote texts standing alone; text superscripts; no `<h1>` title |

Notes:

- `1701.06639v1` came from ar5iv, `https://ar5iv.labs.arxiv.org/html/1701.06639`, retrieved 2026-12-14 02:19 UTC. Its `base_url.txt` holds that URL, so the snapshot resolves its images as the page does.
- `2402.18614v1` and `2402.19173v1` were fetched without a version in the URL (`https://arxiv.org/html/2402.18614`, `https://arxiv.org/html/2402.19173`); both pages are version 1. `2402.19173v1` was saved on 2026-12-13 at 23:02 UTC.
- For `2112.12750v1`, neither the exact URL nor the time of the download on 2026-12-14 was recorded; for `2402.18614v1`, the time was not.

## Not shown by any case

- A number split over two table columns at its decimal point (an `ltx_nopad_r` cell `12` next to an `ltx_nopad_l` cell `.5`), so the rule that joins such numbers changes no snapshot. It was seen in arXiv 2205.07459v1, whose license forbids committing it. `ltx_nopad` cells occur in 2405.11943v2 and 2505.23833v1, but none of them splits a number.
- LaTeXML's page header (`ltx_page_header`).
- `<b>`, `<i>` and `<strong>` in the converted content. arXiv's page footer has `<strong>`, but it lies outside the article.
- A C++ listing: the listings are Python, OCaml and pseudo-code.
- SVG `<ellipse>`, `<polyline>` and `<tspan>` in inline figures.
- Display `<math>` outside an equation table: the only display math outside a `<table>` equation (two formulas in 2505.03349v1) sits in span-based equation tables inside a paragraph.
- SVG rasterising (`render_svg=True`): snapshots always convert with SVG rendering off, because the PNG bytes depend on the PyMuPDF version, so the rasterising rule changes no snapshot. Unit tests cover it.
- Bibliography citation linking (`link_citations=True`): snapshots convert with the default `link_citations=False`, so citation linking changes no snapshot. Unit tests cover it (including real snapshot inputs in `tests/test_references.py`).
- A `\captionof{table}` sibling caption-only `<figure class="ltx_table">` paired with a resized tabular inside an unwrapped `ltx_flex_figure` row (seen in arXiv 2512.14480 #S4.F3.fig2). Unit tests cover it.
- A `<figure>` whose direct children alternate between float bodies and multiple `<figcaption>` elements (seen in arXiv 2103.00020v1 #A1.F22 and #A6.T20.fig1, whose license forbids committing it), and an explicit multi-row `<thead>` without `colspan`. Unit tests cover both.

Until a case covers them, unit tests use short snippets.
