# paper-parser Agent Rules

## The task

paper-parser is a small, generic library: it converts LaTeXML-generated paper HTML (arXiv HTML, ar5iv) into clean Markdown, so projects that need paper text do not each write their own converter or downloader.

- **Input:** one HTML document as a string, or an arXiv id. For an id, the library downloads the paper's HTML from arxiv.org/html, falling back to ar5iv.
- **Output:** Markdown with heading levels, paragraphs, inline and display math as LaTeX, tables, images with captions, code and algorithms, footnotes and references, together with the ordered top-level `Block` tuple (`id`, `type`, `part`, `level`, `markdown`) that joins with `"\n\n"` into that Markdown. On request, inline SVG figures are rasterised to PNG and returned with the Markdown (the `svg` extra).
- **Two layers.** The converter is a pure function of the HTML string and never touches the network. The arXiv layer only resolves the id, downloads the HTML and hands it to the converter; it is the only code that may use the network.
- **Out of scope:** PDF (including a PDF fallback when a paper has no HTML), sources other than arxiv.org/html and ar5iv, storing files, classifying sections, author and affiliation metadata, and any text, URL or language that belongs to one particular application.
- **The output format is part of the public API.** `README.md` documents it. Every change to it follows the version rules in the `paper-parser-conventions` skill.
- **Stay generic.** Never shape code, output or docs around a particular caller. What a caller needs differently (URLs, language, storage) is a documented parameter or the caller's own post-processing.
- **Ground every conversion rule in real LaTeXML output.** Never add a rule just to make one paper look right.

## Rule precedence

This file > the `paper-parser-conventions` skill (`.claude/skills/`) > the `python-library-conventions` and `python-house-style` skills > vendor skills.

## Full gate

`bash scripts/check.sh` (Git Bash on Windows). The agent that commits runs it once before each code commit; a `chore(release)` commit that only updates `pyproject.toml`, `CHANGELOG.md` and `uv.lock` right after a passing gate only needs `uv lock --check` and `uv build`. CI runs the full gate after a push.

## All agents

- Never add or upgrade dependencies, or commit secrets, tokens or credentials.
- Network access belongs only in the arXiv layer, through the standard library. Tests never touch the network: they give the arXiv layer a fake transport.
- Snapshot cases are only CC BY, CC BY-SA, CC0 or public-domain papers: never commit a paper, or text from one, whose license forbids redistribution. `tests/snapshots/SOURCES.md` records every paper's license.
- A snapshot diff is a change in behaviour: regenerate snapshots only in the commit that changes the behaviour, and explain every changed line in it.
- Subagents never run git write or history commands.
- Run fresh verification and quote its output before claiming completion.
- When the scope or the requirements are unclear, stop and report instead of guessing.

## Primary agent

- The user confirms the scope of each step once, at its start. Inside that scope the primary agent proceeds: write the change or brief the builder, review the diff, run the full gate once, commit locally.
- Ask the user first before:
  - adding or upgrading a dependency;
  - changing the public API or the output format;
  - pushing or tagging;
  - deleting files or rewriting history;
  - anything involving tokens or credentials.
- Route work by what an agent costs, not only by the kind of change. An agent rereads the code it works on, so the default is to write the change directly:
  - **Write it directly, test-first**, when the files are already read in this session, or the change is under about 150 lines of non-test code in one or two modules. Most conversion-rule fixes are this.
  - **`python-builder`** when the scope is settled and either the change spans three or more modules or several hundred lines of code that the primary agent has no need to read first, or independent pieces can be built in parallel. One task gets one builder: never split a confirmed task into stages that each start their own agents.
  - **`python-reviewer`**, once, after the change is written by either route, on the diff of the risky part only: code that handles untrusted input or the network (`_arxiv.py`, SVG sanitising), a breaking change to the public API or `Block` schema, or a cross-module refactor. Routine single-rule converter fixes (under ~150 lines in one or two modules) covered by unit tests and the snapshot suite do not need one.
  - Whoever wrote the change, the primary agent reviews the diff and runs the required gate before each commit.
- Brief a subagent with the exact scope, the acceptance criteria, the files, and the `paper-parser-conventions` skill.

## Commits

Conventional Commits (`type(scope): summary`), with no AI attribution lines. `.githooks/commit-msg` enforces this once enabled per clone: `git config core.hooksPath .githooks`.
