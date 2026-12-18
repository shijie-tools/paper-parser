# paper-parser Agent Rules

## The task

paper-parser is a small, generic library that converts LaTeXML-generated paper HTML (arXiv HTML, ar5iv) into clean Markdown and ordered top-level blocks.

- **Input:** one HTML string, or an arXiv id (downloaded from `arxiv.org/html`, falling back to `ar5iv`).
- **Output:** Markdown (headings, paragraphs, inline/display LaTeX math, tables, images with captions, code/algorithms, footnotes, references) plus the ordered `Block` tuple (`id`, `type`, `part`, `level`, `markdown`) whose items join with `"\n\n"` into that Markdown. On request, inline SVG figures rasterise to PNG (the `svg` extra).
- **Two layers:** the converter is a pure function of the HTML string and never touches the network; `_arxiv.py` is the only module allowed to use the network (standard library only).
- **Out of scope:** PDF (including PDF fallback), sources other than `arxiv.org/html` and `ar5iv`, file storage, section classification, author/affiliation metadata, and caller-specific text, URLs, or language.
- **Public API includes the output format.** `README.md` documents it; output changes follow the version rules in `paper-parser-conventions`.
- **Stay generic and grounded.** Never shape code, output, or docs around one caller, and ground every conversion rule in real LaTeXML output (never special-case one paper).

## Rule precedence

This file > the project skills in `.claude/skills/` (`paper-parser-conventions` for rules/layout/releases; `paper-parser-optimize` for snapshot quality audits and perf passes) > the `python-library-conventions` and `python-house-style` skills > vendor skills.

## Verification

- **Inner loop:** run scoped checks on changed files using the commands in `paper-parser-conventions` / `python-house-style`.
- **Full gate:** `bash scripts/check.sh` (on Windows PowerShell, `& "C:\Program Files\Git\bin\bash.exe" scripts/check.sh`, since `bash` may hit WSL without `uv`). Whoever commits runs it once before each code commit; CI runs it after a push. A `chore(release)` commit touching only `pyproject.toml`, `CHANGELOG.md`, and `uv.lock` right after a passing gate needs only `uv lock --check` and `uv build`.
- Quote fresh verification output before claiming completion.

## All agents

- Never add or upgrade dependencies, or commit secrets, tokens, or credentials.
- Tests never touch the network; `_arxiv.py` tests inject a fake transport.
- Commit only synthetic fixtures or CC BY, CC BY-SA, CC0, or public-domain papers, and record every snapshot case in `tests/snapshots/SOURCES.md`.
- A snapshot diff is a behaviour change: regenerate snapshots only in the commit that changes behaviour, and explain every changed line.
- Subagents never run git write or history commands.
- When scope or requirements are unclear, stop and report instead of guessing.

## Primary agent

- Confirm the scope of each step with the user once at its start; inside that scope, proceed through implementation, diff review, one full gate run, and local commit. When a request changes the public API or output format, or its scope is unsettled, read only `README.md` (and `src/paper_parser/__init__.py` if needed) to align on scope before deep-reading implementation files or fetching sample papers.
- Ask the user first before: adding or upgrading a dependency; changing the public API or output format; pushing or tagging; deleting files or rewriting history; anything involving tokens or credentials.
- Route work by agent cost (an agent rereads files, so default to writing directly):
  - **Write directly, test-first** when the files are already read in this session or the change is under ~150 lines of non-test code in 1–2 modules (most conversion-rule fixes).
  - **`python-builder`** when scope is settled and the change spans 3+ modules or several hundred unread lines, or independent pieces can run in parallel. One task gets one builder; never split a confirmed task into sequential builder stages.
  - **`python-reviewer`** once after implementation, on the risky diff only: untrusted input or network handling (`_arxiv.py`, SVG sanitising) or breaking public API / `Block` changes. Skip for routine single-rule fixes and additive opt-in options/fields covered by unit tests and snapshots.
- Brief a subagent with exact scope, acceptance criteria, target files, and the `paper-parser-conventions` skill. Between unrelated commits in the same session, suggest `/compact` or a fresh conversation to avoid carrying stale context.

## Commits

Conventional Commits (`type(scope): summary`), with no AI attribution lines. Enable `.githooks/commit-msg` once per clone: `git config core.hooksPath .githooks`.
