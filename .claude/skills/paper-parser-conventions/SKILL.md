---
name: paper-parser-conventions
description: Use when writing, testing or reviewing code in paper-parser, the LaTeXML-HTML-to-Markdown library - where code goes, how to add a conversion rule, unit and snapshot tests, the arXiv download layer, the optional svg extra, the output contract, version bumps and releases. Takes precedence over python-library-conventions and python-house-style where they conflict.
---

# paper-parser Conventions

Project-specific rules only. `AGENTS.md` overrides this skill; for everything not covered here, follow the `python-library-conventions` and `python-house-style` skills.

## Toolchain

- Python 3.13 only: `requires-python = ">=3.13"`, `.python-version`, and the version mypy checks against.
- Full gate: `bash scripts/check.sh`.
- Deviations from the house style:
  - ruff RUF001-003 are off project-wide, because conversion rules match real Unicode punctuation (bullets, dashes);
  - no pytest-xdist: the suite is small.

## Layout

```text
src/paper_parser/
├── __init__.py      # the public API: imports, __all__, __version__
├── py.typed
└── _*.py            # private modules
tests/
├── test_public_api.py   # pins __all__
├── test_<module>.py     # unit tests, one file per private module
├── fixtures/            # small HTML snippets used by unit tests
├── test_snapshots.py    # whole-paper snapshots: each case's output.md and blocks.jsonl
├── snapshots/
│   ├── SOURCES.md       # provenance, license and coverage of every case
│   └── <case>/          # input.html, output.md, blocks.jsonl
```

The converter is planned as private modules that import one way: `_dom.py` (class lookup, page chrome to strip, the base URL) → `_images.py`, `_footnotes.py` and `_figures.py` → `_inline.py` (emphasis, code, links, math, scripts, captions) → `_tables.py`, `_listings.py` and `_references.py` → `_blocks.py` (the document walk) → `_convert.py` (`convert` itself). Any of them may import `_equations.py` (math), `_svg.py` (inline SVG sanitising and rasterising) and `_text.py` (whitespace and Markdown normalising, code fences). The arXiv layer comes after the converter, as `_arxiv.py`. Converter modules never import `_arxiv.py`.

## Adding or changing a conversion rule

1. Find the LaTeXML structure (classes, nesting) in at least one real paper, and name that paper (arXiv id) in the comment.
2. Put class sets and regexes in module constants, with a comment that shows the real text they match.
3. Write a unit test first, using a trimmed real snippet, and watch it fail.
4. Run the snapshot tests and regenerate the snapshots. Every changed line of an `output.md` is an output change: the commit that makes it explains it, then follow "Output contract" below.
5. Never special-case one paper or one caller.

## Snapshot tests

- A snapshot records the converter's current output for one real paper. It does not claim the output is correct; it makes every change visible: each commit that changes output shows, in its diff of `output.md`, exactly what changed on real papers.
- A case directory is named after the arXiv id with its version, e.g. `2112.12750v1`.
- Each case converts `input.html` with `base_url` set to the page's own URL, `https://arxiv.org/html/<case>` unless the case holds a `base_url.txt` (an ar5iv page, for example), and SVG rendering off (rasterised PNG bytes depend on the PyMuPDF version), checks `markdown == "\n\n".join(b.markdown for b in blocks)` and unique non-`None` block ids, then compares the Markdown byte for byte with `output.md` and the per-block metadata (`id`, `type`, `part`, `level`, one JSON line per block) byte for byte with `blocks.jsonl`. A mismatch shows a unified diff. A case missing any file fails.
- `pytest --update-snapshots` rewrites `output.md` and `blocks.jsonl`. It refuses to run when `CI` is set. Run it in the same commit as the code change, so that commit's diff shows the change on every paper.
- Unit tests pin intended behaviour; snapshots show every change. A fix needs a unit test even when a snapshot already shows it.
- Cases are chosen for the LaTeXML structures they cover, not for their topic, and so that every conversion rule changes at least one snapshot. `SOURCES.md` says what each case covers, and which structures and rules no case shows yet. A new case must add coverage. ar5iv pages are LaTeXML output too and are covered the same way.

## Test fixtures and licensing

- Commit only synthetic snippets, or real text under CC BY, CC BY-SA, CC0 or public domain.
- Record every snapshot case in `tests/snapshots/SOURCES.md`: URL, version, license, retrieval date, LaTeXML version, trimmed or not.

## The arXiv layer

- Standard library only (`urllib.request`): no HTTP client dependency. It is the only module that may use the network.
- Accept exactly two id forms, matched on the string as given: new-style `2305.18290` and `2305.18290v3`. Reject anything else (the `arXiv:` prefix, old-style ids, links, surrounding whitespace, `v0`) with `InvalidArxivId` naming the input, before any request.
- Try `https://arxiv.org/html/<id>` first. A request without a version returns the latest version directly, without a redirect: read the version from the page's watermark stamp, or on an older page without one from its `<base href="/html/<id>v<N>/">`, and report it with the result; when the page states neither, report the id as requested.
- Fall back to `https://ar5iv.labs.arxiv.org/html/<id>` only when the id has no version, and then whenever arxiv.org has no HTML (404) or its request fails in any other way, unless `total_timeout` has run out. ar5iv ignores the version in its URL (every version, even a nonexistent one, gets the same page) and states none on[_images.py](../../../src/paper_parser/_images.py) the page, so it cannot answer for a particular version. ar5iv lacks a paper when it answers 404, redirects away from its `/html/` path, or shows its "No content available" page.
- Never fall back to PDF. When arxiv.org answers 404 and ar5iv lacks the paper, raise `ArxivHtmlNotFound` naming the id and every URL tried. Any other failure (timeout, network error, another HTTP status, an undecodable body, a broken limit) raises `ArxivError` naming the URL, chained to the cause. When arxiv.org failed and ar5iv fails too or lacks the paper, the `ArxivError` names both and is chained to the arxiv.org failure; it is never `ArxivHtmlNotFound`, since arxiv.org did not say it has no HTML.
- Convert with `base_url` set to the final URL of the page actually fetched, so relative image links resolve.
- The request to arxiv.org must end under `https://arxiv.org/html/`. Live arxiv.org/html never redirects (it answers 200, or 404 for a missing paper or version), so ending anywhere else is an `ArxivError`, not "not found".
- Send `User-Agent: paper-parser/<version>` on every hop. No retries, no rate limiting; callers that fetch many papers space out their own requests.
- Every download is limited, so ids can come from untrusted input; each limit is finite and > 0, the two time limits at most one day (else `ValueError` before any request), and none can be switched off:
  - `timeout` bounds each socket operation;
  - `total_timeout` is one deadline from `monotonic` for the whole call: checked before each hop and after every body read, the one that finds the end included, and each hop opens with `min(timeout, time left)`. It is not a hard bound: headers and chunked framing are read inside `http.client`, a limit the README states;
  - `max_bytes` bounds one body: refused on a larger `Content-Length` before reading, else counted while reading with `read1` (never `read(n)`, which waits for n bytes); a body shorter than its `Content-Length` is an error;
  - redirects are followed hop by hop in `_fetch`, only to `https://arxiv.org` or `https://ar5iv.labs.arxiv.org` on port 443 without user info, at most 5 per request.
- All network access goes through `_fetch`, and every socket through one single-hop function, `_open`, whose opener follows no redirects. Tests patch `_fetch` with a fake that records its calls; they test `_fetch` itself by patching `_open` with a fake that answers each hop with a real `http.client.HTTPResponse` parsed from fake bytes, and replace the clock by patching `_arxiv.monotonic`. No test reaches the network or sleeps.

## The svg extra

- PyMuPDF is imported only inside the function that rasterises. Without it, the package still imports and converts; asking for SVG rendering raises an error that names `paper-parser[svg]`.
- Test the missing-extra path by making the import fail (`monkeypatch.setitem(sys.modules, "pymupdf", None)`), not with a second environment.

## Output contract

- The "Output contract" section of `README.md` is the source of truth. Any change to the documented output is an output change.
- No caller-specific text, URLs or language in the output. A marker for something not rendered is a fixed English string documented in the README; callers translate or rewrite it themselves.
- Until the first release tag, `[Unreleased]` describes the package as it stands. Revising behaviour that was never released updates those entries; it adds no Changed, Fixed or Breaking entry.
- After the first release, pick the version bump with the table in `python-library-conventions`. While on 0.y, a structural change is a minor bump flagged **Breaking** in the CHANGELOG.
- After the first release, every output change gets a CHANGELOG entry with a short before -> after example.

## Release

1. In one commit `chore(release): vX.Y.Z`: rename `[Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`, bump `project.version`, run `uv lock`.
2. Tag `vX.Y.Z` on that commit. Tagging and pushing need the user's confirmation.
