"""Whole-paper snapshots: each case's input.html must convert to its output.md and blocks.jsonl.

A snapshot records the converter's current output for one real paper; it does not claim that the
output is correct. Run ``pytest --update-snapshots`` to rewrite every output.md and blocks.jsonl
from the current output, in the commit that changes the behaviour: its diff then shows the change
on every paper.
"""

import difflib
import json
from pathlib import Path

import pytest

from paper_parser import Block, convert

_SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"
_MAX_DIFF_LINES = 60


def _case_dirs() -> list[Path]:
    return [case for case in sorted(_SNAPSHOTS.iterdir()) if case.is_dir()]


def _case_id(case_dir: Path) -> str:
    return case_dir.name


def _base_url(case_dir: Path) -> str:
    # The page's own URL, so relative image links resolve as they do on the page: an ar5iv page,
    # for example, names its URL in base_url.txt.
    base_url_file = case_dir / "base_url.txt"
    if base_url_file.is_file():
        return base_url_file.read_text(encoding="utf-8").strip()
    return f"https://arxiv.org/html/{case_dir.name}"


def _diff(expected: bytes, actual: bytes, label: str) -> str:
    lines = list(
        difflib.unified_diff(
            expected.decode("utf-8", errors="replace").splitlines(),
            actual.decode("utf-8").splitlines(),
            label,
            "actual",
            lineterm="",
        )
    )
    if not lines:
        return "The bytes differ but the lines do not: check line endings and encoding."
    hidden = len(lines) - _MAX_DIFF_LINES
    shown = "\n".join(lines[:_MAX_DIFF_LINES])
    return f"{shown}\n... {hidden} more diff lines" if hidden > 0 else shown


def _serialize_blocks(blocks: tuple[Block, ...]) -> bytes:
    lines = [
        json.dumps(
            {"id": block.id, "type": block.type, "part": block.part, "level": block.level},
            ensure_ascii=False,
        )
        for block in blocks
    ]
    return ("\n".join(lines) + "\n").encode("utf-8") if lines else b""


@pytest.mark.parametrize("case_dir", _case_dirs(), ids=_case_id)
def test_snapshot_case_converts_to_its_output_markdown(
    case_dir: Path, request: pytest.FixtureRequest
) -> None:
    input_html = case_dir / "input.html"
    output_md = case_dir / "output.md"
    blocks_jsonl = case_dir / "blocks.jsonl"
    if not input_html.is_file():
        pytest.fail(f"{case_dir} has no input.html", pytrace=False)

    html = input_html.read_bytes().decode("utf-8")
    # SVG rendering stays off: the PNG bytes depend on the PyMuPDF version.
    result = convert(html, base_url=_base_url(case_dir), render_svg=False)

    assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)
    non_none_ids = [block.id for block in result.blocks if block.id is not None]
    assert len(non_none_ids) == len(set(non_none_ids))
    for block in result.blocks:
        if block.type == "references":
            entry_lines = [line for line in block.markdown.splitlines() if line.startswith("- ")]
            assert len(block.entry_ids) == len(entry_lines)
        else:
            assert block.entry_ids == ()

    actual_md = result.markdown.encode("utf-8")
    actual_blocks = _serialize_blocks(result.blocks)

    if request.config.getoption("--update-snapshots"):
        output_md.write_bytes(actual_md)
        blocks_jsonl.write_bytes(actual_blocks)
        return

    for path, actual in ((output_md, actual_md), (blocks_jsonl, actual_blocks)):
        if not path.is_file():
            pytest.fail(f"{case_dir} has no {path.name}", pytrace=False)
        expected = path.read_bytes()
        if actual != expected:
            message = (
                f"{case_dir.name} differs from {path.name}:\n{_diff(expected, actual, path.name)}"
            )
            pytest.fail(message, pytrace=False)
