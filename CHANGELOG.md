# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/). The output format is part of the public API, so every output change gets an entry.

## [Unreleased]

### Added

- `convert(html, *, base_url=None, render_svg=False, figure_prefix="")`: converts one LaTeXML-generated HTML document (arXiv HTML, ar5iv) into Markdown: headings, paragraphs and inline formatting, inline and display math as LaTeX, tables with merged cells expanded, images with captions, code and algorithms, footnotes and references. The README's "Output contract" documents every structure.
- `Conversion`, the result of `convert`: `markdown`, and `figures` (PNG bytes by filename).
- Inline SVG figures (`ltx_picture`) become the marker `*[Inline SVG figure not rendered]*`. With `render_svg=True` (the `svg` extra), they are rasterised to PNG, returned in `Conversion.figures` and linked as `![Figure](<figure_prefix>svg_<16 hex digits>.png)`. Without PyMuPDF, `render_svg=True` raises `ImportError` naming `paper-parser[svg]`.
