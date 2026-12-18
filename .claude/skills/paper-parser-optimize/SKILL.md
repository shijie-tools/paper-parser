---
name: paper-parser-optimize
description: Use when auditing paper-parser conversion quality across real snapshot papers, or benchmarking, profiling, and optimizing converter runtime speed or Python memory. Not for routine single-bug fixes or features (use paper-parser-conventions), standalone code cleanup or deduplication (use code-simplifier), adding dependencies, or changing agent rules.
---

# paper-parser Optimize

Systematic, evidence-driven optimization for `paper-parser` in two mutually exclusive primary modes — **Mode A: Quality Audit** (output-changing) and **Mode B: Perf Pass** (behavior-preserving) — plus an optional gated `code-simplifier` post-pass.

`AGENTS.md` and `paper-parser-conventions` remain authoritative for architecture, converter rules, snapshots, and releases; pair with `developing-test-first` and `verification-before-completion`. **Violating the letter of these rules violates their spirit.**

```text
IRON LAW: ONE MODE PER COMMIT — NEVER MIX OUTPUT/QUALITY CHANGES WITH PERF OR REFACTORING
```

## When NOT to Use

- **Routine single-bug fix or feature work:** use `paper-parser-conventions` + `developing-test-first`.
- **Standalone cleanup, deduplication, or structural refactor** (outside an optimization pass): use `code-simplifier`.
- **Adding or upgrading dependencies:** forbidden without explicit user approval (`AGENTS.md`).
- **Tuning AI/agent process rules:** those live in `AGENTS.md`.

## Mode Selection & Proposal Gate

Pick **one** primary mode per pass. When asked for both quality and perf, run them sequentially in separate commits (default: Quality Audit first so Perf Pass benchmarks the updated output rules).

**Never edit source, test, or snapshot files before single-reply user scope confirmation.** Every proposal must contain these items in order:

1. **Selected mode & baseline evidence** — snapshot-scan findings (Mode A) or `scripts/bench.py` baseline figures (Mode B).
2. **Impact-ranked candidates** — using the mode-specific table below.
3. **Optional `code-simplifier` post-pass recommendation** — default `yes` for multi-rule or multi-file changes; `skip` for a single tiny fix. The user confirms or overrides both scope and post-pass in one reply.

## Mode A — Quality Audit (Output-Changing)

### 1. Discover & Cluster

- Scan `tests/snapshots/*/output.md` and `tests/snapshots/*/blocks.jsonl` across real papers. When auditing citation linking, also inspect `convert(..., link_citations=True)` on real snapshot `input.html` files (snapshots run with `link_citations=False`).
- Read `tests/snapshots/SOURCES.md` ("Not shown by any case") first so documented coverage gaps are not misreported as converter bugs.
- Cluster defects by generic LaTeXML structure / root cause (classes, nesting, DOM pattern). Drop single-paper special cases.
- Flag whether each candidate changes `README.md` ("Output contract") or is a breaking change.

### 2. Propose

Present an impact-ranked table with columns: `Root cause (LaTeXML structure)`, `Affected cases (arXiv ids)`, `Generic fix`, `Output contract / breaking?`, followed by the post-pass recommendation. Wait for user confirmation.

### 3. Execute Confirmed Items

Follow `paper-parser-conventions` ("Adding or changing a conversion rule") and `developing-test-first`:

1. Confirm the LaTeXML markup in real HTML and cite its arXiv id in code comments.
2. Write a failing unit test first using a trimmed real HTML snippet and watch it fail (`uv run pytest -q tests/test_<area>.py`).
3. Implement the generic fix and verify targeted unit tests pass.
4. Run `uv run pytest -q tests/test_snapshots.py`; if output changed, regenerate with `uv run pytest tests/test_snapshots.py --update-snapshots` and review **every changed line** in `tests/snapshots/*/output.md` and `blocks.jsonl` to confirm zero unintended regressions.
5. Update `CHANGELOG.md` under `## [Unreleased]` (creating it if absent) with a short `before → after` example per output change, and update `README.md` if "Output contract" changed.

### 4. Verify & Commit

Run `bash scripts/check.sh` once and confirm fresh exit-0 output. Commit as `fix(...)` (or `feat(...)`), explaining every snapshot diff line.

## Mode B — Perf Pass (Behavior-Preserving)

### 1. Baseline First

Capture baseline measurements before proposing or editing anything:

- Standard baseline: `uv run python scripts/bench.py --mode both --profile`
- Python heap focus: add `--memory` (`tracemalloc` tracks Python heap only, excluding `lxml` C allocations)
- Focused iteration: `--case <id>` (repeatable); machine-readable diffs: `--json` (run `--help` for `--runs`, `--warmup`, `--profile-sort`, `--profile-lines`)

Record: median total ms (`default` and `citations`), slowest cases, `default` vs `citations` delta, top profile hotspots (and peak Python MiB if `--memory` was used).

### 2. Propose

Present an impact-ranked table with columns: `Hotspot function(s)`, `Cause`, `Proposed change`, `Expected gain`, `Risk`, followed by the post-pass recommendation. Wait for user confirmation.

### 3. Execute Confirmed Items

1. Preserve the strict one-way converter import DAG (`paper-parser-conventions`), public API, and zero new dependencies.
2. Re-run `scripts/bench.py` with **identical flags** to prove measurable improvement; discard noise-level tweaks or complexity that does not pay for itself.
3. Assert **zero snapshot diff**: run `uv run pytest -q tests/test_snapshots.py` and confirm `git diff tests/snapshots/` is empty. **NEVER run `--update-snapshots` in Mode B.** If an optimization exposes a real output bug, revert the behavior change and log the bug for a separate Mode A pass.

### 4. Verify & Commit

Run `bash scripts/check.sh` once and confirm fresh exit-0 output. Commit as `perf(...)` with `baseline → after` benchmark figures (and memory delta when targeted).

## Optional Post-Pass — Gated `code-simplifier` Handoff

Run only when confirmed in the user's scope reply. Four strict guardrails apply:

1. **Separate commit (Two Hats):** Start ONLY after the Mode A or Mode B commit is verified and committed. Produces a separate `refactor(...)` commit with zero snapshot diff (`git diff tests/snapshots/` empty; never `--update-snapshots`).
2. **Scoped to touched diff:** Hand off ONLY the files and directly coupled helpers modified in the primary pass (`code-simplifier` Default / Targeted scope) — never an unprompted repo-wide audit.
3. **No-op fast path:** If `code-simplifier` reports no worthwhile simplifications, stop immediately — no commit and no extra `bash scripts/check.sh` run.
4. **Perf regression guard:** After Mode B, explicitly forbid reverting measured hot-path optimizations (caches, fast paths, pre-checks). If `code-simplifier` edits any file after Mode B, re-run `scripts/bench.py` with the same flags to confirm no speed regression before running `bash scripts/check.sh` and committing.

## Red Flags & Rationalization Prevention

| Excuse | Reality |
|---|---|
| "Fix this small Markdown bug while optimizing speed" | Violates One Mode Per Commit; log it for a separate Mode A commit. |
| "Perf tweak changed one whitespace line — run `--update-snapshots`" | Forbidden in Mode B. Perf Pass requires 0 snapshot diff. |
| "The hotspot is obvious — skip baseline `bench.py`" | Never optimize blind. Always capture baseline and compare with identical flags. |
| "1–2% speedup from complex caching is still faster" | Reject noise-level wins or complexity that does not pay for itself. |
| "Fix a couple of obvious snapshot bugs first, then ask" | Never edit before single-reply user scope confirmation. |
| "Coverage gap isn't in snapshots — report it as a bug" | Check `tests/snapshots/SOURCES.md` ("Not shown by any case") first. |
| "While running `code-simplifier`, clean up the rest of the repo" | Scope strictly to the primary pass's touched diff. |
| "`code-simplifier` cleaned up the hot path — skip re-benchmarking" | Any post-Mode-B edit requires re-running `scripts/bench.py` to prove zero regression. |
