#!/usr/bin/env bash
# The full gate: run once before every commit, and by CI after a push. Stops at the first failure.
# Usage (from anywhere; on Windows use Git Bash): bash scripts/check.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

echo "==> lockfile matches pyproject.toml"
uv lock --check

echo "==> project skills"
uv run python - <<'PY'
import json
import re
import sys
from pathlib import Path

errors: list[str] = []
allowed_keys = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
name_re = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
link_re = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
inline_code_re = re.compile(r"`[^`]*`")
glued_link_re = re.compile(r"[A-Za-z0-9]\[[^\]]+\]\([^)]+\)")

skills_json = Path(".agents/skills.json")
if skills_json.is_file():
    data = json.loads(skills_json.read_text(encoding="utf-8"))
    for entry in data.get("entries", []):
        target = Path(entry.get("path", ""))
        if not target.is_dir():
            errors.append(f"{skills_json}: missing skills path '{target}'")

for skill_dir in sorted(p for p in Path(".claude/skills").iterdir() if p.is_dir()):
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{skill_dir}: missing SKILL.md")
        continue
    raw = skill_md.read_bytes()
    if len(raw) >= 20_000:
        errors.append(f"{skill_md}: {len(raw)} bytes (limit 20000)")
    text = raw.decode("utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"{skill_md}: missing YAML frontmatter")
        continue
    try:
        end = lines.index("---", 1)
    except ValueError:
        errors.append(f"{skill_md}: unterminated YAML frontmatter")
        continue

    fm: dict[str, str] = {}
    current_key: str | None = None
    for line in lines[1:end]:
        if re.match(r"^[A-Za-z0-9_-]+:", line):
            key, _, val = line.partition(":")
            if key not in allowed_keys:
                errors.append(f"{skill_md}: unexpected frontmatter key '{key}'")
            fm[key] = val.strip().strip('"').strip("'")
            current_key = key
        elif current_key and line.startswith((" ", "\t")):
            fm[current_key] = f"{fm[current_key]} {line.strip()}".strip()

    expected_name = skill_md.parent.name
    name = fm.get("name", "")
    if name != expected_name or not name_re.match(name) or len(name) > 64:
        errors.append(f"{skill_md}: invalid or mismatched name '{name}'")

    desc = fm.get("description", "")
    if not desc:
        errors.append(f"{skill_md}: empty description")
    elif len(desc) > 1024:
        errors.append(f"{skill_md}: description exceeds 1024 chars ({len(desc)})")
    elif not desc.startswith("Use when "):
        errors.append(f"{skill_md}: description must start with 'Use when '")
    if "<" in desc or ">" in desc:
        errors.append(f"{skill_md}: description contains angle brackets")

    in_fence = False
    for lineno, line in enumerate(lines[end + 1 :], start=end + 2):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        cleaned = inline_code_re.sub("", line)
        if glued_link_re.search(cleaned):
            errors.append(f"{skill_md}:{lineno}: markdown link glued to preceding text")
        for match in link_re.finditer(cleaned):
            href = match.group(1)
            if href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            rel = href.split("#", 1)[0]
            if rel and not (skill_md.parent / rel).exists():
                errors.append(f"{skill_md}:{lineno}: broken relative link '{href}'")

if errors:
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)
    sys.exit(1)
PY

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
