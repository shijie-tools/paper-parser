#!/usr/bin/env bash
# The full gate: run once before every commit, and by CI after a push. Stops at the first failure.
# Usage (from anywhere; on Windows use Git Bash): bash scripts/check.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

echo "==> lockfile matches pyproject.toml"
uv lock --check

echo "==> lint, format, types, tests"
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q

echo "==> package builds"
dist="$(mktemp -d)"
trap 'rm -rf "$dist"' EXIT
uv build --quiet --out-dir "$dist"

echo "All checks passed."
