---
name: paper-parser-conventions
description: Use when writing, editing, testing, reviewing, or releasing code in paper-parser (converter rules, snapshots, _arxiv.py, svg extra, or output contract); not for pure doc reading or unrelated repositories.
---

# paper-parser Conventions

Project-specific rules only. `AGENTS.md` overrides this skill; for everything not covered here, follow the `python-library-conventions` and `python-house-style` skills.

## Toolchain

- Python 3.13 (`requires-python = ">=3.13"`, `.python-version`, mypy target).
- Scoped inner-loop checks on changed files (chain into one shell call after edits to avoid extra tool turns):
  - Edit-time lint, format, types, and targeted tests: `uv run ruff check --fix <files>`, then `uv run ruff format <files>`, then `uv run mypy <files>`, then `uv run pytest -q tests/test_<area>.py`
  - Whole-paper snapshots (once unit tests pass): `uv run pytest -q tests/test_snapshots.py`
- Full gate (run once before each code commit): `bash scripts/check.sh` (on Windows PowerShell: `& "C:\Program Files\Git\bin\bash.exe" scripts/check.sh`).
- Deviations from `python-house-style`:
  - ruff `RUF001`–`RUF003` are off project-wide because conversion rules match real Unicode punctuation (bullets, dashes);
  - no `pytest-xdist` (the suite is small).

## Layout

```text
src/paper_parser/
├── __init__.py      # public API: imports, __all__, __version__
├── py.typed
└── _*.py            # private modules
tests/
├── conftest.py      # --update-snapshots option (refuses when CI is set)
├── support.py       # shared test helpers
├── test_public_api.py   # pins __all__
├── test_*.py        # unit tests by area (note: _equations.py is tested in test_math.py)
├── fixtures/        # small HTML snippets used by unit tests
├── test_snapshots.py    # whole-paper snapshot suite
└── snapshots/
    ├── SOURCES.md   # provenance, license, and coverage of every case
    └── <case>/      # input.html, output.md, blocks.jsonl, optional base_url.txt
```

Converter private modules import one way: `_dom.py` (class lookup, chrome stripping, base URL) → `_images.py`, `_footnotes.py`, `_figures.py` → `_inline.py` (emphasis, code, links, math, scripts, captions) → `_tables.py`, `_listings.py`, `_references.py` → `_blocks.py` (document walk) → `_convert.py` (`convert`). Any of them may import `_equations.py` (math), `_svg.py` (inline SVG sanitising and rasterising), and `_text.py` (whitespace/Markdown normalising, code fences). `_arxiv.py` sits after the converter; converter modules never import `_arxiv.py`.

## Adding or changing a conversion rule

1. Confirm the LaTeXML structure (classes, nesting) in at least one real paper and cite its arXiv id in a comment.
2. Put class sets and compiled regexes in module constants, with a comment showing the real text they match.
3. Write a failing unit test first using a trimmed real snippet and watch it fail (`uv run pytest -q tests/test_<area>.py`).
4. Once unit tests pass, run `uv run pytest -q tests/test_snapshots.py` and regenerate with `uv run pytest tests/test_snapshots.py --update-snapshots` if output changed. Explain every changed snapshot line in the commit and follow "Output contract" below.
5. Never special-case one paper or one caller.

## Snapshot tests and fixtures

- A snapshot records current output for one real paper so every output change shows in `git diff`; it does not by itself prove correctness, so fixes still require a unit test.
- Each case directory is named after the versioned arXiv id (`2112.12750v1`). `test_snapshots.py` converts `input.html` with `base_url` from `base_url.txt` (else `https://arxiv.org/html/<case>`) and `render_svg=False` (PyMuPDF PNG bytes vary by version), asserts `markdown == "\n\n".join(b.markdown for b in blocks)` and unique non-`None` block ids, and compares `output.md` and `blocks.jsonl` (`id`, `type`, `part`, `level` per JSON line) byte for byte.
- Regenerate only via `uv run pytest tests/test_snapshots.py --update-snapshots` in the same commit as the code change.
- New cases must add LaTeXML coverage listed as missing in `tests/snapshots/SOURCES.md` (ar5iv pages count too), use only CC BY, CC BY-SA, CC0, or public-domain papers, and record URL, version, license, retrieval date, LaTeXML version, and whether trimmed in `SOURCES.md`. Unit fixtures may use synthetic snippets or redistributable excerpts.

## The arXiv layer

- The public contract (accepted id forms, arxiv.org → ar5iv fallback, version detection, redirect/size/timeout limits, `User-Agent`, and `ArxivError` / `InvalidArxivId` / `ArxivHtmlNotFound` semantics) is defined in `README.md` (`convert_arxiv` and `Errors`). Keep code and `README.md` in sync.
- Implementation and test invariants:
  - Standard library only (`urllib.request`); `_arxiv.py` is the only module allowed to touch the network. No retries or rate limiting.
  - All network access goes through `_fetch`, and every socket goes through single-hop `_open` (whose opener follows no redirects).
  - Read bodies with `read1` (never `read(n)`, which blocks waiting for `n` bytes), check `total_timeout` via `monotonic` before each hop and after every body read (including the read that finds EOF), and follow at most 5 redirects hop by hop only to `https://arxiv.org` or `https://ar5iv.labs.arxiv.org` on port 443 with no userinfo.
  - Tests never touch the network or sleep: patch `_fetch` with a recording fake for callers, or test `_fetch` itself by patching `_open` with real `http.client.HTTPResponse` objects parsed from fake bytes and patching `_arxiv.monotonic`.

## The svg extra

- Import `pymupdf` lazily inside the rasterising function only. Without it, the package still imports and converts; `render_svg=True` raises `ImportError` naming `paper-parser[svg]` before converting or fetching.
- Test the missing-extra path via `monkeypatch.setitem(sys.modules, "pymupdf", None)`, not a second environment.

## Output contract and releases

- `README.md` ("Output contract") is the source of truth; any change to documented output is an output change.
- Keep output caller-neutral: markers for unrendered content are fixed English strings documented in `README.md`.
- Pick version bumps using the table in `python-library-conventions` (while on `0.y.z`, structural changes are minor bumps flagged **Breaking**). Every output change gets a `CHANGELOG.md` entry with a short `before → after` example.
- Release in one commit `chore(release): vX.Y.Z`: turn `## [Unreleased]` into `## [X.Y.Z] - YYYY-MM-DD`, bump `project.version`, run `uv lock`, verify with `uv lock --check` and `uv build`, then create annotated tag `vX.Y.Z` (tagging and pushing need user confirmation).
