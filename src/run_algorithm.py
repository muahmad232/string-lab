#!/usr/bin/env python3
"""
Standard Command-Line Interface for CS-251 Group 04 — Topic T6 (String Matching).
Owner: Syed Danish Abbas (463657)

Usage:
    run_algorithm --algorithm <naive|rabin_karp|kmp> --input <file>
    run_algorithm --algorithm kmp --input data/server_log.txt --pattern "ERROR 503"

Input file formats supported:
  1. JSON file with {"pattern": "...", "text": "..."} (or "text_file": "...")
  2. Plain-text file where line 1 is the pattern (optionally prefixed with
     "PATTERN:") and lines 2..end are the text T.
  3. Any raw text file when --pattern <PATTERN> is explicitly supplied.

Timing uses time.perf_counter_ns() and strictly excludes file loading and
output formatting. Peak auxiliary memory is measured in a separate tracemalloc
run so tracing overhead never affects reported runtime.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Tuple

# Allow running both as `python -m src.run_algorithm` and `python src/run_algorithm.py`
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms import (
    ALGORITHMS,
    DEFAULT_MODULUS,
    INSTRUMENTED_ALGORITHMS,
)


def load_input(input_path: Path, explicit_pattern: str | None = None) -> Tuple[str, str]:
    """Load (text, pattern) from `input_path`."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if explicit_pattern is not None:
        text = input_path.read_text(encoding="utf-8", errors="replace")
        return text, explicit_pattern

    raw = input_path.read_text(encoding="utf-8", errors="replace")

    if input_path.suffix.lower() == ".json":
        payload = json.loads(raw)
        pattern = payload["pattern"]
        if "text" in payload:
            text = payload["text"]
        elif "text_file" in payload:
            text_file = (input_path.parent / payload["text_file"]).resolve()
            text = text_file.read_text(encoding="utf-8", errors="replace")
        else:
            raise ValueError("JSON input must contain 'text' or 'text_file'.")
        return text, pattern

    # Plain-text two-part format: first line is pattern, rest is text
    lines = raw.splitlines(keepends=False)
    if not lines:
        raise ValueError("Input file is empty.")
    first = lines[0]
    if first.startswith("PATTERN:"):
        pattern = first[len("PATTERN:") :]
    else:
        pattern = first
    # Preserve exact newlines in the remaining text
    first_nl = raw.find("\n")
    text = raw[first_nl + 1 :] if first_nl != -1 else ""
    return text, pattern


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="run_algorithm",
        description="CS-251 Group 04 (T6): Exact String Matching CLI",
    )
    parser.add_argument(
        "--algorithm",
        "-a",
        required=True,
        choices=sorted(ALGORITHMS.keys()),
        help="String matching algorithm to run: naive, rabin_karp, or kmp.",
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        type=Path,
        help="Path to input file (.json or plain text).",
    )
    parser.add_argument(
        "--pattern",
        "-p",
        default=None,
        help="Optional pattern override; treats entire --input file as text T.",
    )
    parser.add_argument(
        "--modulus",
        "-q",
        type=int,
        default=DEFAULT_MODULUS,
        help=f"Hash modulus for rabin_karp (default: {DEFAULT_MODULUS}).",
    )
    parser.add_argument(
        "--repeats",
        "-r",
        type=int,
        default=1,
        help="Number of timed repetitions; reports median runtime (default: 1).",
    )
    parser.add_argument(
        "--show-all",
        action="store_true",
        help="Print all match offsets instead of truncating to the first 20.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Emit structured JSON output.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    text, pattern = load_input(args.input, args.pattern)

    algo_fn = ALGORITHMS[args.algorithm]
    inst_fn = INSTRUMENTED_ALGORITHMS[args.algorithm]

    kwargs = {"modulus": args.modulus} if args.algorithm == "rabin_karp" else {}

    # 1. Pure timed runs (excluding I/O, instrumentation, and tracemalloc)
    times_ns: list[int] = []
    matches: list[int] = []
    for _ in range(max(1, args.repeats)):
        t0 = time.perf_counter_ns()
        matches = algo_fn(text, pattern, **kwargs)
        t1 = time.perf_counter_ns()
        times_ns.append(t1 - t0)

    times_ns.sort()
    median_ns = times_ns[len(times_ns) // 2]

    # 2. Separate peak memory measurement using tracemalloc
    tracemalloc.start()
    _ = algo_fn(text, pattern, **kwargs)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # 3. Separate instrumented run for comparison & collision counters
    inst_matches, stats = inst_fn(text, pattern, **kwargs)
    assert inst_matches == matches, "Instrumented and clean runs diverged!"

    summary = {
        "algorithm": args.algorithm,
        "input_file": str(args.input),
        "text_length_n": len(text),
        "pattern_length_m": len(pattern),
        "match_count": len(matches),
        "matches": matches if args.show_all else matches[:20],
        "matches_truncated": (not args.show_all) and len(matches) > 20,
        "execution_time_ns": median_ns,
        "execution_time_ms": round(median_ns / 1_000_000, 4),
        "repeats": max(1, args.repeats),
        "peak_memory_bytes": peak_bytes,
        "comparisons": stats.comparisons,
        "spurious_hits": stats.spurious_hits if args.algorithm == "rabin_karp" else None,
    }

    if args.json_output:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Algorithm        : {summary['algorithm']}")
        print(f"Input file       : {summary['input_file']}")
        print(f"Input size       : n = {summary['text_length_n']:,}, m = {summary['pattern_length_m']:,}")
        print(f"Match count      : {summary['match_count']:,}")
        if summary["matches_truncated"]:
            print(f"First 20 offsets : {summary['matches']} ... (+{len(matches) - 20} more)")
        else:
            print(f"Match offsets    : {summary['matches']}")
        print(f"Execution time   : {summary['execution_time_ms']:.4f} ms ({median_ns:,} ns, median of {summary['repeats']})")
        print(f"Peak memory      : {peak_bytes:,} bytes ({peak_bytes / 1024:.2f} KiB)")
        print(f"Comparisons      : {stats.comparisons:,}")
        if args.algorithm == "rabin_karp":
            print(f"Spurious hits    : {stats.spurious_hits:,} (modulus q = {args.modulus})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
