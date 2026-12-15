import os

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help=(
            "Rewrite each snapshot case's output.md and blocks.jsonl from the current output "
            "instead of comparing."
        ),
    )


def pytest_configure(config: pytest.Config) -> None:
    # A snapshot diff is a change in behaviour that a person must review; CI must never accept it.
    if config.getoption("--update-snapshots") and "CI" in os.environ:
        raise pytest.UsageError("--update-snapshots refuses to run when the CI variable is set.")
