"""
Correctness Test Suite for CS-251 Group 04 — Topic T6 (String Matching).
Owner: Syed Danish Abbas (463657)

Covers:
  1. Hand-checkable unit tests (overlapping matches "aa" in "aaaa", match at
     start and end, no match, m = 1, m = n, m > n, case sensitivity, bytes).
  2. Prefix-function hand-checked traces for KMP.
  3. Cross-algorithm agreement (Naïve == Rabin–Karp == KMP == str.find) across
     randomized and adversarial inputs.
  4. Forced hash-collision tests with tiny moduli (q = 2, 7, 13, 101) confirming
     Rabin–Karp reports zero false positives in its final output.
  5. Instrumented vs uninstrumented output parity.
  6. CLI (`run_algorithm`) smoke test.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.algorithms import (
    ALGORITHMS,
    INSTRUMENTED_ALGORITHMS,
    compute_prefix_function,
    kmp_search,
    naive_search,
    rabin_karp_search,
    rabin_karp_search_instrumented,
)
from src.datasets import generate_random_text
from src.experiments import reference_find_all


# =============================================================================
# 1. Hand-checkable test cases (explicitly listed in the proposal)
# =============================================================================

HAND_CHECKABLE_CASES = [
    # (description, text, pattern, expected_indices)
    ("overlapping_aa_in_aaaa", "aaaa", "aa", [0, 1, 2]),
    ("overlapping_aba_in_ababa", "ababa", "aba", [0, 2]),
    ("match_at_start_and_end", "abc---abc", "abc", [0, 6]),
    ("no_match", "abcdefghij", "xyz", []),
    ("m_equals_1", "banana", "a", [1, 3, 5]),
    ("m_equals_n_match", "exact", "exact", [0]),
    ("m_equals_n_mismatch", "exact", "exacT", []),
    ("m_greater_than_n", "short", "longer_pattern", []),
    ("case_sensitive", "Error ERROR error", "ERROR", [6]),
    ("single_char_text_match", "x", "x", [0]),
    ("single_char_text_nomatch", "x", "y", []),
    ("repeated_prefix_tricky", "aaabaaabaaac", "aaabaaac", [4]),
    ("adverse_unary_mismatch", "aaaaaaaaaa", "aaaab", []),
    ("adverse_unary_all_match", "aaaaaa", "aaa", [0, 1, 2, 3]),
]


@pytest.mark.parametrize("algo_name", ["naive", "rabin_karp", "kmp"])
@pytest.mark.parametrize(
    "desc,text,pattern,expected",
    HAND_CHECKABLE_CASES,
    ids=[c[0] for c in HAND_CHECKABLE_CASES],
)
def test_hand_checkable_cases(algo_name: str, desc: str, text: str, pattern: str, expected: list[int]):
    fn = ALGORITHMS[algo_name]
    assert fn(text, pattern) == expected

    inst_fn = INSTRUMENTED_ALGORITHMS[algo_name]
    inst_matches, stats = inst_fn(text, pattern)
    assert inst_matches == expected
    assert stats.comparisons >= 0


def test_empty_pattern_raises():
    for fn in ALGORITHMS.values():
        with pytest.raises(ValueError):
            fn("hello", "")


def test_bytes_alphabet_support():
    text = b"GET /index.html HTTP/1.1\r\nERROR 503\r\nERROR 503"
    pattern = b"ERROR 503"
    expected = [26, 37]
    for fn in ALGORITHMS.values():
        assert fn(text, pattern) == expected


# =============================================================================
# 2. Hand-checked KMP prefix function traces
# =============================================================================

def test_kmp_prefix_function_traces():
    # Classic CLRS example: "ababaca" -> [0, 0, 1, 2, 3, 0, 1]
    assert compute_prefix_function("ababaca") == [0, 0, 1, 2, 3, 0, 1]
    assert compute_prefix_function("aaaa") == [0, 1, 2, 3]
    assert compute_prefix_function("abcd") == [0, 0, 0, 0]
    assert compute_prefix_function("aaabaaac") == [0, 1, 2, 0, 1, 2, 3, 0]


# =============================================================================
# 3. Forced hash-collision verification for Rabin–Karp
# =============================================================================

@pytest.mark.parametrize("tiny_modulus", [2, 3, 7, 13, 101])
def test_rabin_karp_forced_collisions(tiny_modulus: int):
    text = generate_random_text(5000, "ACGT", seed=251)
    pattern = text[1234:1254]  # guaranteed match of length 20
    expected = reference_find_all(text, pattern)

    matches_clean = rabin_karp_search(text, pattern, modulus=tiny_modulus)
    matches_inst, stats = rabin_karp_search_instrumented(text, pattern, modulus=tiny_modulus)

    assert matches_clean == expected
    assert matches_inst == expected
    # With tiny modulus q <= 101 over 5000 windows, spurious hits MUST occur
    assert stats.spurious_hits > 0


# =============================================================================
# 4. Cross-algorithm agreement against Python str.find on diverse inputs
# =============================================================================

@pytest.mark.parametrize("alphabet", ["ab", "ACGT", "abcdefghijklmnopqrstuvwxyz"])
@pytest.mark.parametrize("m", [1, 5, 20, 50])
def test_cross_algorithm_agreement(alphabet: str, m: int):
    text = generate_random_text(2000, alphabet, seed=251 + len(alphabet) + m)
    # Successful search
    pat_hit = text[777 : 777 + m]
    ref_hit = reference_find_all(text, pat_hit)
    assert naive_search(text, pat_hit) == ref_hit
    assert rabin_karp_search(text, pat_hit) == ref_hit
    assert kmp_search(text, pat_hit) == ref_hit

    # Unsuccessful search
    pat_miss = alphabet[0] * (m - 1) + "!"
    assert naive_search(text, pat_miss) == []
    assert rabin_karp_search(text, pat_miss) == []
    assert kmp_search(text, pat_miss) == []


# =============================================================================
# 5. CLI smoke test
# =============================================================================

@pytest.mark.parametrize("algo_name", ["naive", "rabin_karp", "kmp"])
def test_cli_execution(algo_name: str, tmp_path: Path):
    sample_file = tmp_path / "sample.json"
    sample_file.write_text(
        json.dumps({"pattern": "aa", "text": "aaaa"}), encoding="utf-8"
    )
    proc = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "src" / "run_algorithm.py"),
            "--algorithm",
            algo_name,
            "--input",
            str(sample_file),
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["algorithm"] == algo_name
    assert out["match_count"] == 3
    assert out["matches"] == [0, 1, 2]
