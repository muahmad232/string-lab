"""
Case Study: Searching a Web-Server Log for Security & Reliability Incident Signatures.

CS-251 Fall 2026 — Group 04, Topic T6
Owner: Muhammad Waleed Younas (461215)

Description:
  - Generates a realistic 50,000-line web-server / auth log (`data/server_log.txt`)
    using fixed seed 251 with planted occurrences of incident signatures:
      1. "ERROR 503"
      2. "Failed password for root"
      3. "SQLSTATE[42000]"
      4. "OutOfMemoryError: Java heap space"
  - Keeps planted counts, line numbers, and exact byte offsets as ground truth.
  - Reads the log as one contiguous text T, searches each signature with Naïve,
    Rabin–Karp, and KMP, and maps byte offsets to 1-based line numbers.
  - Validates all three algorithms against:
      (a) planted ground truth,
      (b) cross-algorithm agreement,
      (c) system `grep -ob -F` output, and
      (d) a 30-line hand-checkable excerpt (`data/server_log_excerpt_30.txt`).
"""

from __future__ import annotations

import bisect
import json
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms import ALGORITHMS, INSTRUMENTED_ALGORITHMS

SEED = 251
NUM_LINES = 50_000
REPEATS = 7

INCIDENT_SIGNATURES: Dict[str, int] = {
    "ERROR 503": 47,
    "Failed password for root": 31,
    "SQLSTATE[42000]": 19,
    "OutOfMemoryError: Java heap space": 11,
}

NORMAL_ENDPOINTS = [
    "/api/v1/users",
    "/api/v1/orders",
    "/api/v1/products",
    "/static/app.js",
    "/static/styles.css",
    "/healthz",
    "/login",
    "/dashboard",
    "/search?q=algorithms",
    "/docs/index.html",
]

NORMAL_METHODS = ["GET", "POST", "PUT", "HEAD"]
NORMAL_STATUSES = [200, 200, 200, 200, 201, 204, 301, 304, 404]


def generate_server_log(
    log_path: Path,
    ground_truth_path: Path,
    excerpt_path: Path,
    num_lines: int = NUM_LINES,
    seed: int = SEED,
) -> Dict:
    """
    Generate a 50,000-line server log with planted incident signatures at
    deterministic random line indices and save ground truth + 30-line excerpt.
    """
    rng = random.Random(seed)
    base_time = datetime(2026, 11, 20, 0, 0, 0)

    # Choose disjoint line numbers for planted incidents (1-based)
    # Guarantee a few incidents appear inside the 30-line excerpt (lines 101..130)
    excerpt_start_line = 101
    excerpt_end_line = 130

    planted_by_line: Dict[int, str] = {}
    # Reserve 4 specific lines inside the 30-line hand-check excerpt (one per signature)
    reserved_excerpt_lines = {
        104: "ERROR 503",
        112: "Failed password for root",
        119: "SQLSTATE[42000]",
        126: "OutOfMemoryError: Java heap space",
    }
    planted_by_line.update(reserved_excerpt_lines)

    available_lines = [
        ln
        for ln in range(1, num_lines + 1)
        if not (excerpt_start_line <= ln <= excerpt_end_line)
    ]
    rng.shuffle(available_lines)

    cursor = 0
    for sig, total_count in INCIDENT_SIGNATURES.items():
        remaining = total_count - sum(
            1 for s in reserved_excerpt_lines.values() if s == sig
        )
        chosen = available_lines[cursor : cursor + remaining]
        cursor += remaining
        for ln in chosen:
            planted_by_line[ln] = sig

    lines: List[str] = []
    ground_truth: Dict[str, Dict] = {
        sig: {"expected_count": cnt, "line_numbers": [], "byte_offsets": []}
        for sig, cnt in INCIDENT_SIGNATURES.items()
    }

    current_offset = 0
    for ln in range(1, num_lines + 1):
        ts = (base_time + timedelta(seconds=ln * 1.7)).strftime("%Y-%m-%d %H:%M:%S")
        ip = f"10.{rng.randint(0, 255)}.{rng.randint(1, 254)}.{rng.randint(1, 254)}"

        if ln in planted_by_line:
            sig = planted_by_line[ln]
            if sig == "ERROR 503":
                line = f"{ts} [nginx] {ip} GET /api/v1/checkout -> ERROR 503 Service Unavailable upstream=pool-2"
            elif sig == "Failed password for root":
                port = rng.randint(30000, 65000)
                line = f"{ts} [sshd] Failed password for root from {ip} port {port} ssh2"
            elif sig == "SQLSTATE[42000]":
                line = f"{ts} [db-proxy] {ip} query rejected: SQLSTATE[42000] syntax error near UNION SELECT"
            else:
                line = f"{ts} [worker-04] FATAL java.lang.OutOfMemoryError: Java heap space pid={rng.randint(1000,9999)}"
            sig_col = line.index(sig)
            ground_truth[sig]["line_numbers"].append(ln)
            ground_truth[sig]["byte_offsets"].append(current_offset + sig_col)
        else:
            method = rng.choice(NORMAL_METHODS)
            ep = rng.choice(NORMAL_ENDPOINTS)
            status = rng.choice(NORMAL_STATUSES)
            latency_ms = rng.randint(2, 185)
            line = f"{ts} [nginx] {ip} {method} {ep} status={status} latency={latency_ms}ms"

        lines.append(line)
        current_offset += len(line.encode("ascii")) + 1  # +1 for '\n'

    log_content = "\n".join(lines) + "\n"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(log_content, encoding="ascii")

    # Save 30-line hand-checkable excerpt (lines 101..130)
    excerpt_lines = [
        f"{ln:5d}: {lines[ln - 1]}"
        for ln in range(excerpt_start_line, excerpt_end_line + 1)
    ]
    excerpt_path.write_text("\n".join(excerpt_lines) + "\n", encoding="ascii")

    gt_payload = {
        "seed": seed,
        "num_lines": num_lines,
        "total_bytes": len(log_content.encode("ascii")),
        "excerpt_line_range": [excerpt_start_line, excerpt_end_line],
        "excerpt_planted": {
            str(ln): sig for ln, sig in sorted(reserved_excerpt_lines.items())
        },
        "signatures": ground_truth,
    }
    ground_truth_path.write_text(json.dumps(gt_payload, indent=2), encoding="utf-8")
    return gt_payload


def build_line_starts(text: str) -> List[int]:
    """Return 0-based byte/char offset of the start of each line."""
    starts = [0]
    pos = text.find("\n")
    while pos != -1:
        starts.append(pos + 1)
        pos = text.find("\n", pos + 1)
    return starts


def offset_to_line_number(offset: int, line_starts: List[int]) -> int:
    """Convert a 0-based byte/char offset to a 1-based line number in O(log L)."""
    return bisect.bisect_right(line_starts, offset)


def run_grep_validation(log_path: Path, signature: str) -> List[int]:
    """Run system `grep -ob -F` to independently verify match byte offsets."""
    proc = subprocess.run(
        ["grep", "-ob", "-F", signature, str(log_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"grep failed: {proc.stderr}")
    offsets: List[int] = []
    for line in proc.stdout.splitlines():
        if ":" in line:
            off_str = line.split(":", 1)[0]
            offsets.append(int(off_str))
    return offsets


def run_case_study(data_dir: Path) -> Dict:
    """Generate the server log, run all 3 algorithms on all signatures, and validate."""
    log_path = data_dir / "server_log.txt"
    gt_path = data_dir / "server_log_ground_truth.json"
    excerpt_path = data_dir / "server_log_excerpt_30.txt"
    validation_path = data_dir / "case_study_validation.json"

    gt_payload = generate_server_log(log_path, gt_path, excerpt_path)
    text = log_path.read_text(encoding="ascii")
    line_starts = build_line_starts(text)

    results: Dict[str, Dict] = {}
    all_valid = True

    for sig, gt_info in gt_payload["signatures"].items():
        grep_offsets = run_grep_validation(log_path, sig)
        sig_entry: Dict = {
            "pattern": sig,
            "pattern_length_m": len(sig),
            "ground_truth_count": gt_info["expected_count"],
            "grep_count": len(grep_offsets),
            "grep_matches_ground_truth": grep_offsets == gt_info["byte_offsets"],
            "sample_line_numbers": gt_info["line_numbers"][:10],
            "sample_byte_offsets": gt_info["byte_offsets"][:10],
            "algorithms": {},
        }

        for algo_name, algo_fn in ALGORITHMS.items():
            times_ns: List[int] = []
            matches: List[int] = []
            for _ in range(REPEATS):
                t0 = time.perf_counter_ns()
                matches = algo_fn(text, sig)
                t1 = time.perf_counter_ns()
                times_ns.append(t1 - t0)
            times_ns.sort()
            median_ns = times_ns[len(times_ns) // 2]

            inst_matches, stats = INSTRUMENTED_ALGORITHMS[algo_name](text, sig)
            line_nums = [offset_to_line_number(off, line_starts) for off in matches]

            matches_gt = (
                matches == gt_info["byte_offsets"]
                and line_nums == gt_info["line_numbers"]
                and matches == inst_matches
                and matches == grep_offsets
            )
            if not matches_gt:
                all_valid = False

            sig_entry["algorithms"][algo_name] = {
                "match_count": len(matches),
                "median_time_ms": round(median_ns / 1_000_000, 4),
                "comparisons": stats.comparisons,
                "spurious_hits": stats.spurious_hits if algo_name == "rabin_karp" else 0,
                "validated_against_gt_and_grep": matches_gt,
            }

        results[sig] = sig_entry

    summary = {
        "log_file": str(log_path.name),
        "num_lines": gt_payload["num_lines"],
        "text_length_n": len(text),
        "repeats": REPEATS,
        "all_validations_passed": all_valid,
        "excerpt_file": str(excerpt_path.name),
        "excerpt_line_range": gt_payload["excerpt_line_range"],
        "excerpt_planted": gt_payload["excerpt_planted"],
        "signatures": results,
    }
    validation_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    out = run_case_study(project_root / "data")
    print(f"Case study complete. Log size: {out['text_length_n']:,} chars ({out['num_lines']:,} lines)")
    print(f"All validations passed (Ground Truth + grep -ob + 3-algo agreement): {out['all_validations_passed']}")
    for sig, info in out["signatures"].items():
        print(f"  Pattern '{sig}' (m={info['pattern_length_m']}): count={info['ground_truth_count']}")
        for algo, ainfo in info["algorithms"].items():
            print(
                f"    {algo:11s}: {ainfo['median_time_ms']:8.3f} ms | "
                f"cmp={ainfo['comparisons']:10,d} | valid={ainfo['validated_against_gt_and_grep']}"
            )
