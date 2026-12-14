# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/). The output format is part of the public API, so every output change gets an entry.

## [Unreleased]

### Changed

- The package is licensed under the MIT License (`LICENSE`); it was marked proprietary before.

## [0.1.0] - 2026-12-14

### Added

- `convert(html, *, base_url=None, render_svg=False, figure_prefix="")`: converts one LaTeXML-generated HTML document (arXiv HTML, ar5iv) into Markdown: headings, paragraphs and inline formatting, inline and display math as LaTeX, tables with merged cells expanded, images with captions, code and algorithms, footnotes and references. The README's "Output contract" documents every structure.
- `Conversion`, the result of `convert`: `markdown`, and `figures` (PNG bytes by filename).
- Inline SVG figures (`ltx_picture`) become the marker `*[Inline SVG figure not rendered]*`. With `render_svg=True` (the `svg` extra), they are rasterised to PNG, returned in `Conversion.figures` and linked as `![Figure](<figure_prefix>svg_<16 hex digits>.png)`. Without PyMuPDF, `render_svg=True` raises `ImportError` naming `paper-parser[svg]`.
- `convert_arxiv(paper, *, render_svg=False, figure_prefix="", timeout=30.0)`: downloads one paper's HTML by new-style arXiv id (`2305.18290` or `2305.18290v3`) from `https://arxiv.org/html/`, falling back to `https://ar5iv.labs.arxiv.org/html/` for ids without a version, and converts it. Never falls back to PDF; no retries or rate limiting. Uses only the standard library's `urllib`.
- `ArxivConversion`, the result of `convert_arxiv`: `markdown`, `figures`, `arxiv_id` (with the version the page states, when it states one) and `url` (the final URL of the page fetched, also the `base_url` it was converted with).
- Errors for `convert_arxiv`: `ArxivError` (any download failure), and its subclasses `InvalidArxivId` (also a `ValueError`) and `ArxivHtmlNotFound` (neither site has the paper's HTML).
