# paper-parser

Convert LaTeXML-generated paper HTML (arXiv HTML, ar5iv) into clean Markdown: heading levels, paragraphs, inline and display math as LaTeX, tables, images with captions, code and algorithms, footnotes and references. Optionally, inline SVG figures are rasterised to PNG and returned with the Markdown.

Give it either an HTML string or an arXiv id. For an id, it downloads the paper's HTML from arxiv.org/html, falling back to ar5iv; the converter itself never touches the network. It does not read PDFs or store files: it returns text (and figure bytes when asked).

**Status:** 0.1.0 is in development. The converter lands first, then the arXiv id input. The public API and the output contract below are filled in as they land.

## Install

This is a private package. Pin a release tag in the consuming project's `pyproject.toml`:

```toml
[project]
dependencies = ["paper-parser"]

[tool.uv.sources]
paper-parser = { git = "https://github.com/shijie-tools/paper-parser", tag = "vX.Y.Z" }
```

Rasterising inline SVG figures needs the `svg` extra (PyMuPDF): `paper-parser[svg]`.

## Public API

None yet.

## Output contract

The output format is part of the public API. This section will document every structure the Markdown contains and how it is marked; every change to it is recorded in `CHANGELOG.md` with the matching version bump.

## Development

```bash
uv sync
git config core.hooksPath .githooks  # once per clone: rejects AI attribution lines in commit messages
bash scripts/check.sh                # the full gate (Git Bash on Windows)
```

Rules for contributors and coding agents are in `AGENTS.md`.
