"""Whole-paper snapshots: each case's input.html must convert to exactly its output.md.

A snapshot records the converter's current output for one real paper; it does not claim that the
output is correct. Run ``pytest --update-snapshots`` to rewrite every output.md from the current
output, in the commit that changes the behaviour: its diff then shows the change on every paper.
"""

import difflib
from pathlib import Path

import pytest

from paper_parser import convert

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


def _diff(expected: bytes, actual: bytes) -> str:
    lines = list(
        difflib.unified_diff(
            expected.decode("utf-8", errors="replace").splitlines(),
            actual.decode("utf-8").splitlines(),
            "output.md",
            "actual",
            lineterm="",
        )
    )
    if not lines:
        return "The bytes differ but the lines do not: check line endings and encoding."
    hidden = len(lines) - _MAX_DIFF_LINES
    shown = "\n".join(lines[:_MAX_DIFF_LINES])
    return f"{shown}\n... {hidden} more diff lines" if hidden > 0 else shown


@pytest.mark.parametrize("case_dir", _case_dirs(), ids=_case_id)
def test_snapshot_case_converts_to_its_output_markdown(
    case_dir: Path, request: pytest.FixtureRequest
) -> None:
    input_html = case_dir / "input.html"
    output_md = case_dir / "output.md"
    if not input_html.is_file():
        pytest.fail(f"{case_dir} has no input.html", pytrace=False)

    html = input_html.read_bytes().decode("utf-8")
    # SVG rendering stays off: the PNG bytes depend on the PyMuPDF version.
    markdown = convert(html, base_url=_base_url(case_dir), render_svg=False).markdown
    actual = markdown.encode("utf-8")

    if request.config.getoption("--update-snapshots"):
        output_md.write_bytes(actual)
        return
    if not output_md.is_file():
        pytest.fail(f"{case_dir} has no output.md", pytrace=False)
    expected = output_md.read_bytes()
    if actual != expected:
        message = f"{case_dir.name} differs from output.md:\n{_diff(expected, actual)}"
        pytest.fail(message, pytrace=False)
