"""Benchmark `paper_parser.convert` across the real-paper snapshot corpus.

Uses only the Python standard library and loads `tests/snapshots/` with the same
`base_url` rules as `tests/test_snapshots.py`. HTML inputs are read into memory
before timing so numbers reflect converter CPU/memory work rather than disk I/O.

Usage:
    uv run python scripts/bench.py
    uv run python scripts/bench.py --mode both --profile
    uv run python scripts/bench.py --mode default --runs 5 --top 10
    uv run python scripts/bench.py --case 2505.03349v1 --profile --memory
    uv run python scripts/bench.py --json
"""

from __future__ import annotations

import argparse
import cProfile
import io
import json
import pstats
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from paper_parser import convert

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SNAPSHOTS_DIR = _REPO_ROOT / "tests" / "snapshots"
_BYTES_PER_KIB = 1024.0
_BYTES_PER_MIB = 1024.0 * 1024.0

ModeName = Literal["default", "citations"]


@dataclass(frozen=True)
class SnapshotCase:
    case_id: str
    html: str
    base_url: str
    size_bytes: int


@dataclass(frozen=True)
class CaseTiming:
    case_id: str
    size_bytes: int
    median_ms: float
    min_ms: float


@dataclass(frozen=True)
class ModeResult:
    mode: ModeName
    runs: int
    total_median_ms: float
    total_min_ms: float
    total_bytes: int
    cases: tuple[CaseTiming, ...]
    peak_python_bytes: int | None
    profile_text: str | None


def _base_url(case_dir: Path) -> str:
    base_url_file = case_dir / "base_url.txt"
    if base_url_file.is_file():
        return base_url_file.read_text(encoding="utf-8").strip()
    return f"https://arxiv.org/html/{case_dir.name}"


def _load_cases(selected: set[str]) -> list[SnapshotCase]:
    if not _SNAPSHOTS_DIR.is_dir():
        msg = f"Snapshots directory not found: {_SNAPSHOTS_DIR}"
        raise FileNotFoundError(msg)

    cases: list[SnapshotCase] = []
    available: set[str] = set()
    for case_dir in sorted(p for p in _SNAPSHOTS_DIR.iterdir() if p.is_dir()):
        input_html = case_dir / "input.html"
        if not input_html.is_file():
            continue
        case_id = case_dir.name
        available.add(case_id)
        if selected and case_id not in selected:
            continue
        raw = input_html.read_bytes()
        cases.append(
            SnapshotCase(
                case_id=case_id,
                html=raw.decode("utf-8"),
                base_url=_base_url(case_dir),
                size_bytes=len(raw),
            )
        )

    missing = sorted(selected - available)
    if missing:
        msg = f"Unknown snapshot case(s): {', '.join(missing)}"
        raise ValueError(msg)
    if not cases:
        msg = f"No snapshot cases found in {_SNAPSHOTS_DIR}"
        raise ValueError(msg)
    return cases


def _run_case(case: SnapshotCase, *, link_citations: bool) -> None:
    convert(case.html, base_url=case.base_url, render_svg=False, link_citations=link_citations)


def _measure_memory(cases: list[SnapshotCase], *, link_citations: bool) -> int:
    tracemalloc.start()
    try:
        for case in cases:
            _run_case(case, link_citations=link_citations)
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak_bytes


def _capture_profile(
    cases: list[SnapshotCase],
    *,
    link_citations: bool,
    sort_by: str,
    lines: int,
) -> str:
    profiler = cProfile.Profile()
    profiler.enable()
    for case in cases:
        _run_case(case, link_citations=link_citations)
    profiler.disable()

    buffer = io.StringIO()
    stats = pstats.Stats(profiler, stream=buffer)
    stats.strip_dirs().sort_stats(sort_by).print_stats(lines)
    return buffer.getvalue().rstrip()


def _benchmark_mode(
    cases: list[SnapshotCase],
    *,
    mode: ModeName,
    warmup: int,
    runs: int,
    with_memory: bool,
    with_profile: bool,
    profile_sort: str,
    profile_lines: int,
) -> ModeResult:
    link_citations = mode == "citations"
    for _ in range(warmup):
        for case in cases:
            _run_case(case, link_citations=link_citations)

    per_case_samples: dict[str, list[float]] = {case.case_id: [] for case in cases}
    total_samples: list[float] = []
    for _ in range(runs):
        run_total_ms = 0.0
        for case in cases:
            t0 = time.perf_counter()
            _run_case(case, link_citations=link_citations)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            per_case_samples[case.case_id].append(elapsed_ms)
            run_total_ms += elapsed_ms
        total_samples.append(run_total_ms)

    case_timings = tuple(
        CaseTiming(
            case_id=case.case_id,
            size_bytes=case.size_bytes,
            median_ms=statistics.median(per_case_samples[case.case_id]),
            min_ms=min(per_case_samples[case.case_id]),
        )
        for case in cases
    )
    peak_bytes = _measure_memory(cases, link_citations=link_citations) if with_memory else None
    profile_text = (
        _capture_profile(
            cases,
            link_citations=link_citations,
            sort_by=profile_sort,
            lines=profile_lines,
        )
        if with_profile
        else None
    )
    return ModeResult(
        mode=mode,
        runs=runs,
        total_median_ms=statistics.median(total_samples),
        total_min_ms=min(total_samples),
        total_bytes=sum(case.size_bytes for case in cases),
        cases=case_timings,
        peak_python_bytes=peak_bytes,
        profile_text=profile_text,
    )


def _format_mode_report(result: ModeResult, *, top: int) -> str:
    total_mib = result.total_bytes / _BYTES_PER_MIB
    throughput = (
        total_mib / (result.total_median_ms / 1000.0) if result.total_median_ms > 0 else 0.0
    )
    label = "link_citations=True" if result.mode == "citations" else "link_citations=False"
    lines = [
        f"=== Mode: {result.mode} ({label}) ===",
        (
            f"Corpus: {len(result.cases)} cases, {total_mib:.2f} MiB | "
            f"runs={result.runs} | median={result.total_median_ms:.1f} ms | "
            f"min={result.total_min_ms:.1f} ms | throughput={throughput:.2f} MiB/s"
        ),
    ]
    if result.peak_python_bytes is not None:
        peak_mib = result.peak_python_bytes / _BYTES_PER_MIB
        lines.append(f"Python peak heap (tracemalloc, excludes lxml C allocs): {peak_mib:.2f} MiB")

    if top > 0:
        slowest = sorted(result.cases, key=lambda item: item.median_ms, reverse=True)[:top]
        lines.append(f"Slowest {len(slowest)} cases:")
        for item in slowest:
            kib = item.size_bytes / _BYTES_PER_KIB
            ms_per_mib = item.median_ms / (item.size_bytes / _BYTES_PER_MIB)
            lines.append(
                f"  {item.case_id:<14} {item.median_ms:7.1f} ms "
                f"(min {item.min_ms:6.1f} ms) | {kib:7.1f} KiB | {ms_per_mib:6.1f} ms/MiB"
            )

    if result.profile_text is not None:
        lines.append("")
        lines.append(result.profile_text)

    return "\n".join(lines)


def _format_delta(results: list[ModeResult]) -> str | None:
    by_mode = {res.mode: res for res in results}
    if "default" not in by_mode or "citations" not in by_mode:
        return None
    base = by_mode["default"].total_median_ms
    cited = by_mode["citations"].total_median_ms
    delta = cited - base
    pct = (delta / base * 100.0) if base > 0 else 0.0
    return f"Citations overhead (median): {delta:+.1f} ms ({pct:+.1f}%)"


def _to_json_payload(results: list[ModeResult]) -> dict[str, object]:
    modes_payload: dict[str, object] = {}
    for res in results:
        modes_payload[res.mode] = {
            "runs": res.runs,
            "case_count": len(res.cases),
            "total_bytes": res.total_bytes,
            "total_median_ms": round(res.total_median_ms, 3),
            "total_min_ms": round(res.total_min_ms, 3),
            "peak_python_bytes": res.peak_python_bytes,
            "cases": [
                {
                    "case_id": item.case_id,
                    "size_bytes": item.size_bytes,
                    "median_ms": round(item.median_ms, 3),
                    "min_ms": round(item.min_ms, 3),
                }
                for item in sorted(res.cases, key=lambda c: c.median_ms, reverse=True)
            ],
        }
    return {"modes": modes_payload}


def _positive_int(raw: str) -> int:
    value = int(raw)
    if value < 1:
        msg = "must be >= 1"
        raise argparse.ArgumentTypeError(msg)
    return value


def _non_negative_int(raw: str) -> int:
    value = int(raw)
    if value < 0:
        msg = "must be >= 0"
        raise argparse.ArgumentTypeError(msg)
    return value


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Benchmark paper_parser.convert on tests/snapshots/."
    )
    parser.add_argument(
        "--mode",
        choices=("default", "citations", "both"),
        default="both",
        help="Conversion mode(s) to time (default: both).",
    )
    parser.add_argument(
        "--runs",
        type=_positive_int,
        default=3,
        help="Number of timed runs per mode (default: 3).",
    )
    parser.add_argument(
        "--warmup",
        type=_non_negative_int,
        default=1,
        help="Unmeasured warmup runs per mode (default: 1).",
    )
    parser.add_argument(
        "--top",
        type=_non_negative_int,
        default=5,
        help="Number of slowest cases to list per mode (default: 5).",
    )
    parser.add_argument(
        "--case",
        action="append",
        default=[],
        help="Snapshot case id to run (repeatable; default: all cases).",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Capture one cProfile pass per mode and print top hotspots.",
    )
    parser.add_argument(
        "--profile-sort",
        choices=("cumtime", "tottime"),
        default="cumtime",
        help="Sort key for --profile output (default: cumtime).",
    )
    parser.add_argument(
        "--profile-lines",
        type=_positive_int,
        default=25,
        help="Number of functions to print with --profile (default: 25).",
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        help="Capture one tracemalloc pass per mode (Python heap only).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of text tables.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    cases = _load_cases(set(args.case))
    modes: tuple[ModeName, ...] = ("default", "citations") if args.mode == "both" else (args.mode,)
    results = [
        _benchmark_mode(
            cases,
            mode=mode,
            warmup=args.warmup,
            runs=args.runs,
            with_memory=args.memory,
            with_profile=args.profile,
            profile_sort=args.profile_sort,
            profile_lines=args.profile_lines,
        )
        for mode in modes
    ]

    if args.json:
        sys.stdout.write(json.dumps(_to_json_payload(results), indent=2) + "\n")
        return 0

    blocks = [_format_mode_report(res, top=args.top) for res in results]
    delta = _format_delta(results)
    if delta is not None:
        blocks.append(delta)
    sys.stdout.write("\n\n".join(blocks) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
