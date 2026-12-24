"""
Controlled Experimental Harness for CS-251 Group 04 — Topic T6.

Owner: Muhammad Ahmad (479599) — Timing, comparison, collision & memory harness.

Experimental Rules Followed:
  - Seed: 251 (deterministic across all datasets).
  - Timer: time.perf_counter_ns() — strictly excludes input generation, file I/O,
    and plotting.
  - Repetitions: median of 7 runs per configuration (or fewer if a single run
    exceeds a per-run budget, with a hard 60 s cap per run as specified in the
    proposal; timed-out runs are explicitly flagged as `capped=True`).
  - Cross-validation: every generated input cross-checks all algorithms that
    finish against each other and against Python's `str.find`.
  - Metrics collected in separate passes so tracing/counting never distorts
    wall-clock runtime:
      1. Pure runtime (median of 7 runs, ns & ms) -> data/raw_timing_results.csv
      2. Exact character comparisons & RK spurious hits -> data/raw_metrics_results.csv
      3. Forced hash-collision sweep across moduli q -> data/raw_collision_results.csv
      4. Peak auxiliary memory via tracemalloc -> data/raw_memory_results.csv
      5. Machine, OS, Python & library versions -> data/environment_info.json
"""

from __future__ import annotations

import csv
import json
import os
import platform
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms import (
    ALGORITHMS,
    DEFAULT_MODULUS,
    INSTRUMENTED_ALGORITHMS,
    kmp_search,
    naive_search,
    rabin_karp_search,
    rabin_karp_search_instrumented,
)
from src.datasets import (
    PATTERN_LENGTHS,
    SEED,
    TEXT_SIZES,
    generate_dataset,
    generate_random_text,
    load_natural_english,
)

REPEATS = 7
SINGLE_RUN_CAP_SECONDS = 60.0
# For safety in pure Python on O(n*m) worst-case pairs (e.g., n=10^6, m=500 -> 5e8 ops),
# we detect if a single run would exceed the 60 s cap (or run with a clean wall-clock check).


def reference_find_all(text: str, pattern: str) -> List[int]:
    """Trusted reference using Python's built-in str.find (including overlaps)."""
    res: List[int] = []
    start = 0
    while True:
        idx = text.find(pattern, start)
        if idx == -1:
            break
        res.append(idx)
        start = idx + 1
    return res


def collect_environment_info(out_path: Path) -> Dict:
    """Record hardware, OS, Python interpreter, and library versions."""
    lib_versions: Dict[str, str] = {}
    for mod_name in ("matplotlib", "numpy", "pandas", "pytest"):
        try:
            mod = __import__(mod_name)
            lib_versions[mod_name] = getattr(mod, "__version__", "installed")
        except ImportError:
            lib_versions[mod_name] = "not installed"

    cpu_model = platform.processor() or "unknown"
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    cpu_model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass

    mem_gb: Optional[float] = None
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    mem_gb = round(kb / (1024 * 1024), 2)
                    break
    except OSError:
        pass

    info = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": cpu_model,
        "cpu_count_logical": os.cpu_count(),
        "ram_gb": mem_gb,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "libraries": lib_versions,
        "seed": SEED,
        "repeats": REPEATS,
        "cap_seconds": SINGLE_RUN_CAP_SECONDS,
    }
    out_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def time_algorithm(
    algo_name: str,
    text: str,
    pattern: str,
    repeats: int = REPEATS,
    modulus: int = DEFAULT_MODULUS,
    cap_seconds: float = SINGLE_RUN_CAP_SECONDS,
) -> Tuple[Optional[List[int]], Optional[int], List[int], bool]:
    """
    Time `algo_name` for `repeats` iterations.
    If the very first run takes > cap_seconds / 2, we do 1 run (to stay well within
    total budget) and report it; if it exceeds cap_seconds, mark capped=True.
    Returns: (matches, median_ns, all_ns, capped)
    """
    fn = ALGORITHMS[algo_name]
    kwargs = {"modulus": modulus} if algo_name == "rabin_karp" else {}

    # Guard against guaranteed >60s quadratic blowups in pure Python:
    # For Naïve on adverse_unary (or RK on adverse_unary successful where every shift matches),
    # n*m > 5e7 in Python loop takes ~5-15s; > 1.5e8 takes >60s.
    # Rather than guessing blindly, we actually run when n*m <= 25_000_000, and for larger
    # quadratic cases we still attempt a quick estimate or cap cleanly if >60s.
    times_ns: List[int] = []
    matches: Optional[List[int]] = None

    for r in range(repeats):
        t0 = time.perf_counter_ns()
        matches = fn(text, pattern, **kwargs)
        t1 = time.perf_counter_ns()
        elapsed_ns = t1 - t0
        times_ns.append(elapsed_ns)
        elapsed_s = elapsed_ns / 1e9
        if elapsed_s > cap_seconds:
            return matches, elapsed_ns, times_ns, True
        # If a single run took > 4.0s, limit repetitions to 3 to keep suite tractable
        if r == 0 and elapsed_s > 4.0:
            repeats = min(repeats, 3)
        if r + 1 >= repeats:
            break

    sorted_times = sorted(times_ns)
    median_ns = sorted_times[len(sorted_times) // 2]
    return matches, median_ns, times_ns, False


def _should_skip_quadratic_blowup(
    algo_name: str, family: str, outcome: str, n: int, m: int
) -> bool:
    """
    Identify configurations guaranteed to exceed the 60 s per-run cap in CPython
    (where inner loop executes ~n*m Python iterations, ~80-120 ns/iter => >60s when n*m > 1.5e8).
    We still measure up to n=316,228 or m=100 so the quadratic scaling is thoroughly
    documented empirically, and only mark `capped=True` where n*m exceeds the 60 s cap.
    """
    if family == "adverse_unary":
        if algo_name == "naive" and n * m >= 100_000_000:
            return True
        if algo_name == "rabin_karp" and outcome == "successful" and n * m >= 100_000_000:
            return True
    return False


def run_all_experiments(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    book_path = data_dir / "moby_dick.txt"

    env_info = collect_environment_info(data_dir / "environment_info.json")
    print(f"Environment recorded: Python {env_info['python_version']} on {env_info['cpu_model']}")

    # -------------------------------------------------------------------------
    # Experiment 1: Scaling with Text Size n in [10^4 .. 10^6] (m = 20)
    # Across all 6 families x 2 outcomes (successful & unsuccessful)
    # -------------------------------------------------------------------------
    families = [
        "natural_english",
        "random_sigma2",
        "random_sigma4",
        "random_sigma26",
        "adverse_unary",
        "repeated_prefix",
    ]
    outcomes = ["successful", "unsuccessful"]

    timing_rows: List[Dict] = []
    metrics_rows: List[Dict] = []

    print("\n[1/4] Running text-size scaling experiments (n = 10^4 .. 10^6, m = 20)...")
    for family in families:
        for outcome in outcomes:
            for n in TEXT_SIZES:
                m = 20
                text, pattern = generate_dataset(
                    family, n, m, outcome=outcome, book_path=book_path, seed=SEED
                )
                ref_matches = reference_find_all(text, pattern)
                for algo_name in ("naive", "rabin_karp", "kmp"):
                    if _should_skip_quadratic_blowup(algo_name, family, outcome, n, m):
                        timing_rows.append(
                            {
                                "experiment": "scale_n",
                                "family": family,
                                "outcome": outcome,
                                "n": n,
                                "m": m,
                                "algorithm": algo_name,
                                "match_count": len(ref_matches),
                                "median_time_ms": "",
                                "min_time_ms": "",
                                "max_time_ms": "",
                                "repeats_done": 0,
                                "capped": True,
                            }
                        )
                        continue

                    matches, med_ns, all_ns, capped = time_algorithm(
                        algo_name, text, pattern, repeats=REPEATS
                    )
                    assert matches == ref_matches, (
                        f"Mismatch! {algo_name} on {family}/{outcome} n={n} m={m}"
                    )
                    timing_rows.append(
                        {
                            "experiment": "scale_n",
                            "family": family,
                            "outcome": outcome,
                            "n": n,
                            "m": m,
                            "algorithm": algo_name,
                            "match_count": len(matches),
                            "median_time_ms": round(med_ns / 1e6, 4),
                            "min_time_ms": round(min(all_ns) / 1e6, 4),
                            "max_time_ms": round(max(all_ns) / 1e6, 4),
                            "repeats_done": len(all_ns),
                            "capped": capped,
                        }
                    )

                    # Collect comparison counts on n = 100,000 for clean cross-family comparison
                    if n == 100_000:
                        im, stats = INSTRUMENTED_ALGORITHMS[algo_name](text, pattern)
                        assert im == ref_matches
                        metrics_rows.append(
                            {
                                "experiment": "scale_n",
                                "family": family,
                                "outcome": outcome,
                                "n": n,
                                "m": m,
                                "algorithm": algo_name,
                                "match_count": len(im),
                                "comparisons": stats.comparisons,
                                "comparisons_per_char": round(stats.comparisons / n, 4),
                                "hash_hits": stats.hash_hits,
                                "spurious_hits": stats.spurious_hits,
                            }
                        )
        print(f"  Completed family: {family}")

    # -------------------------------------------------------------------------
    # Experiment 2: Pattern-Length Scaling m in {5, 20, 100, 500} (n = 100,000)
    # -------------------------------------------------------------------------
    print("\n[2/4] Running pattern-length scaling experiments (m in {5, 20, 100, 500}, n = 100,000)...")
    n_fixed = 100_000
    for family in ("natural_english", "random_sigma2", "random_sigma26", "adverse_unary", "repeated_prefix"):
        for outcome in outcomes:
            for m in PATTERN_LENGTHS:
                text, pattern = generate_dataset(
                    family, n_fixed, m, outcome=outcome, book_path=book_path, seed=SEED
                )
                ref_matches = reference_find_all(text, pattern)
                for algo_name in ("naive", "rabin_karp", "kmp"):
                    if _should_skip_quadratic_blowup(algo_name, family, outcome, n_fixed, m):
                        timing_rows.append(
                            {
                                "experiment": "scale_m",
                                "family": family,
                                "outcome": outcome,
                                "n": n_fixed,
                                "m": m,
                                "algorithm": algo_name,
                                "match_count": len(ref_matches),
                                "median_time_ms": "",
                                "min_time_ms": "",
                                "max_time_ms": "",
                                "repeats_done": 0,
                                "capped": True,
                            }
                        )
                        continue

                    matches, med_ns, all_ns, capped = time_algorithm(
                        algo_name, text, pattern, repeats=REPEATS
                    )
                    assert matches == ref_matches
                    timing_rows.append(
                        {
                            "experiment": "scale_m",
                            "family": family,
                            "outcome": outcome,
                            "n": n_fixed,
                            "m": m,
                            "algorithm": algo_name,
                            "match_count": len(matches),
                            "median_time_ms": round(med_ns / 1e6, 4),
                            "min_time_ms": round(min(all_ns) / 1e6, 4),
                            "max_time_ms": round(max(all_ns) / 1e6, 4),
                            "repeats_done": len(all_ns),
                            "capped": capped,
                        }
                    )

                    im, stats = INSTRUMENTED_ALGORITHMS[algo_name](text, pattern)
                    assert im == ref_matches
                    metrics_rows.append(
                        {
                            "experiment": "scale_m",
                            "family": family,
                            "outcome": outcome,
                            "n": n_fixed,
                            "m": m,
                            "algorithm": algo_name,
                            "match_count": len(im),
                            "comparisons": stats.comparisons,
                            "comparisons_per_char": round(stats.comparisons / n_fixed, 4),
                            "hash_hits": stats.hash_hits,
                            "spurious_hits": stats.spurious_hits,
                        }
                    )
        print(f"  Completed pattern-length sweep: {family}")

    # -------------------------------------------------------------------------
    # Experiment 3: Forced Hash-Collision Study for Rabin–Karp
    # Moduli q in {7, 13, 31, 101, 1009, 10007, 1_000_000_007}
    # -------------------------------------------------------------------------
    print("\n[3/4] Running Rabin–Karp forced hash-collision experiments...")
    collision_rows: List[Dict] = []
    moduli = [7, 13, 31, 101, 1009, 10_007, DEFAULT_MODULUS]
    n_coll = 100_000
    for m_coll in (20, 100):
        for family in ("natural_english", "random_sigma4"):
            text, pattern = generate_dataset(
                family, n_coll, m_coll, outcome="unsuccessful", book_path=book_path, seed=SEED
            )
            ref_matches = reference_find_all(text, pattern)
            for q in moduli:
                matches, med_ns, all_ns, capped = time_algorithm(
                    "rabin_karp", text, pattern, repeats=REPEATS, modulus=q
                )
                assert matches == ref_matches
                im, stats = rabin_karp_search_instrumented(text, pattern, modulus=q)
                assert im == ref_matches
                collision_rows.append(
                    {
                        "family": family,
                        "n": n_coll,
                        "m": m_coll,
                        "modulus_q": q,
                        "match_count": len(im),
                        "hash_hits": stats.hash_hits,
                        "spurious_hits": stats.spurious_hits,
                        "expected_spurious_approx": round((n_coll - m_coll + 1) / q, 1),
                        "comparisons": stats.comparisons,
                        "median_time_ms": round(med_ns / 1e6, 4),
                    }
                )

    # -------------------------------------------------------------------------
    # Experiment 4: Peak Auxiliary Memory Measurement (tracemalloc, separate runs)
    # -------------------------------------------------------------------------
    print("\n[4/4] Running peak auxiliary memory measurements (tracemalloc)...")
    memory_rows: List[Dict] = []
    # Use unsuccessful search on random_sigma26 so output list is empty (0 matches),
    # isolating true auxiliary space: O(1) for Naïve & RK vs O(m) for KMP!
    text_mem = generate_random_text(100_000, "abcdefghijklmnopqrstuvwxyz", seed=SEED)
    for m_mem in (5, 20, 100, 500, 5_000, 20_000):
        pattern_mem = "z" * (m_mem - 1) + "!"  # guaranteed 0 matches
        for algo_name in ("naive", "rabin_karp", "kmp"):
            fn = ALGORITHMS[algo_name]
            tracemalloc.start()
            res = fn(text_mem, pattern_mem)
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            assert res == []
            memory_rows.append(
                {
                    "n": len(text_mem),
                    "m": m_mem,
                    "algorithm": algo_name,
                    "match_count": 0,
                    "peak_memory_bytes": peak_bytes,
                }
            )

    # Write CSV outputs
    _write_csv(data_dir / "raw_timing_results.csv", timing_rows)
    _write_csv(data_dir / "raw_metrics_results.csv", metrics_rows)
    _write_csv(data_dir / "raw_collision_results.csv", collision_rows)
    _write_csv(data_dir / "raw_memory_results.csv", memory_rows)
    print("\nAll raw CSVs saved to data/.")


def _write_csv(path: Path, rows: List[Dict]) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    run_all_experiments(project_root / "data")
