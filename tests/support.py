"""Plain helpers shared by several test modules.

pytest's default ``prepend`` import mode puts ``tests/`` on ``sys.path``, so every test module can
``import support``.
"""

from pathlib import Path

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def read_fixture(name: str) -> str:
    """Return the text of the data file ``tests/fixtures/<name>``."""
    return (_FIXTURES / name).read_text(encoding="utf-8")
