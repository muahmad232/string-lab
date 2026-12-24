"""
Exact String Matching Algorithms: Naïve, Rabin–Karp, and Knuth–Morris–Pratt (KMP).

CS-251 Design and Analysis of Algorithms (Fall 2026) — Group 04, Topic T6
Members:
  - Syed Danish Abbas (463657): Naïve algorithm
  - Muhammad Waleed Younas (461215): Rabin–Karp algorithm
  - Muhammad Ahmad (479599): KMP algorithm

Problem Model:
  Input:  Text T of length n and pattern P of length m (m >= 1) over ASCII/byte alphabet.
  Output: List of all 0-based starting indices i where T[i : i + m] == P,
          including overlapping occurrences, in strictly increasing order.
          If m > n, returns an empty list [].

Implementation Note:
  All three algorithms use only the Python 3 standard library and perform
  explicit character-level comparisons in Python loops so that empirical
  timings reflect algorithmic behavior fairly without mixing C-level slice
  comparisons with Python-level loops.
  Uninstrumented functions are used for pure runtime and peak-memory
  measurements; instrumented counterparts additionally count exact character
  comparisons and Rabin–Karp spurious hash hits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Sequence, Tuple, Union

TextType = Union[str, bytes, bytearray]

DEFAULT_BASE = 256
DEFAULT_MODULUS = 1_000_000_007  # Large prime to minimize spurious hash collisions


@dataclass
class MatchStats:
    """Instrumentation counters collected during a string-matching run."""
    comparisons: int = 0
    hash_hits: int = 0
    spurious_hits: int = 0
    prefix_comparisons: int = 0
    scan_comparisons: int = 0


def _validate_inputs(text: TextType, pattern: TextType) -> Tuple[int, int]:
    """Validate text and pattern types and lengths."""
    if not isinstance(text, (str, bytes, bytearray)) or not isinstance(
        pattern, (str, bytes, bytearray)
    ):
        raise TypeError("text and pattern must both be str, bytes, or bytearray")
    if type(text) is not type(pattern):
        # Allow bytes/bytearray mix, disallow str mixed with bytes
        if isinstance(text, str) != isinstance(pattern, str):
            raise TypeError("text and pattern must both be str or both be bytes-like")
    m = len(pattern)
    if m == 0:
        raise ValueError("Pattern length m must be at least 1.")
    return len(text), m


# =============================================================================
# 1. Naïve String Matching (Syed Danish Abbas — 463657)
# =============================================================================

def naive_search(text: TextType, pattern: TextType) -> List[int]:
    """
    Find all occurrences of `pattern` in `text` using the Naïve algorithm.

    Checks every valid alignment shift s in [0, n - m] by comparing pattern[0..m-1]
    against text[s..s+m-1] from left to right, stopping at the first mismatch.

    Time Complexity:  Worst-case O((n - m + 1) * m) = O(n * m); Best-case Omega(n).
    Space Complexity: O(1) auxiliary space (excluding output list of size O(k)).
    """
    n, m = _validate_inputs(text, pattern)
    if m > n:
        return []

    matches: List[int] = []
    limit = n - m + 1
    for s in range(limit):
        j = 0
        while j < m and text[s + j] == pattern[j]:
            j += 1
        if j == m:
            matches.append(s)
    return matches


def naive_search_instrumented(
    text: TextType, pattern: TextType
) -> Tuple[List[int], MatchStats]:
    """Instrumented Naïve search that also counts exact character comparisons."""
    n, m = _validate_inputs(text, pattern)
    stats = MatchStats()
    if m > n:
        return [], stats

    matches: List[int] = []
    comparisons = 0
    limit = n - m + 1
    for s in range(limit):
        j = 0
        while j < m:
            comparisons += 1
            if text[s + j] != pattern[j]:
                break
            j += 1
        if j == m:
            matches.append(s)

    stats.comparisons = comparisons
    return matches, stats


# =============================================================================
# 2. Rabin–Karp String Matching (Muhammad Waleed Younas — 461215)
# =============================================================================

def rabin_karp_search(
    text: TextType,
    pattern: TextType,
    base: int = DEFAULT_BASE,
    modulus: int = DEFAULT_MODULUS,
) -> List[int]:
    """
    Find all occurrences of `pattern` in `text` using the Rabin–Karp algorithm.

    Uses a rolling polynomial hash modulo a prime `modulus` with radix `base`.
    Whenever the window hash equals the pattern hash, an explicit character-by-
    character verification confirms whether the hit is a true match or a spurious
    collision.

    Time Complexity:
      Preprocessing: O(m)
      Expected matching (with large prime q): O(n + k * m) where k is #matches
      Worst-case matching (all windows collide): O((n - m + 1) * m) = O(n * m)
    Space Complexity: O(1) auxiliary space (excluding output list of size O(k)).
    """
    n, m = _validate_inputs(text, pattern)
    if modulus <= 1:
        raise ValueError("Hash modulus must be an integer > 1.")
    if m > n:
        return []

    is_str = isinstance(text, str)
    # Precompute h = base^(m - 1) mod modulus for O(1) rolling update
    h = pow(base, m - 1, modulus)

    p_hash = 0
    t_hash = 0
    if is_str:
        for i in range(m):
            p_hash = (base * p_hash + ord(pattern[i])) % modulus
            t_hash = (base * t_hash + ord(text[i])) % modulus
    else:
        for i in range(m):
            p_hash = (base * p_hash + pattern[i]) % modulus
            t_hash = (base * t_hash + text[i]) % modulus

    matches: List[int] = []
    last_shift = n - m

    for s in range(last_shift + 1):
        if p_hash == t_hash:
            # Verify character-by-character to eliminate spurious hits
            j = 0
            while j < m and text[s + j] == pattern[j]:
                j += 1
            if j == m:
                matches.append(s)

        if s < last_shift:
            if is_str:
                t_hash = (
                    base * (t_hash - ord(text[s]) * h) + ord(text[s + m])
                ) % modulus
            else:
                t_hash = (
                    base * (t_hash - text[s] * h) + text[s + m]
                ) % modulus

    return matches


def rabin_karp_search_instrumented(
    text: TextType,
    pattern: TextType,
    base: int = DEFAULT_BASE,
    modulus: int = DEFAULT_MODULUS,
) -> Tuple[List[int], MatchStats]:
    """
    Instrumented Rabin–Karp search counting character comparisons, total hash
    hits, and spurious hash hits (false positives).
    """
    n, m = _validate_inputs(text, pattern)
    if modulus <= 1:
        raise ValueError("Hash modulus must be an integer > 1.")
    stats = MatchStats()
    if m > n:
        return [], stats

    is_str = isinstance(text, str)
    h = pow(base, m - 1, modulus)

    p_hash = 0
    t_hash = 0
    if is_str:
        for i in range(m):
            p_hash = (base * p_hash + ord(pattern[i])) % modulus
            t_hash = (base * t_hash + ord(text[i])) % modulus
    else:
        for i in range(m):
            p_hash = (base * p_hash + pattern[i]) % modulus
            t_hash = (base * t_hash + text[i]) % modulus

    matches: List[int] = []
    comparisons = 0
    hash_hits = 0
    spurious_hits = 0
    last_shift = n - m

    for s in range(last_shift + 1):
        if p_hash == t_hash:
            hash_hits += 1
            j = 0
            while j < m:
                comparisons += 1
                if text[s + j] != pattern[j]:
                    break
                j += 1
            if j == m:
                matches.append(s)
            else:
                spurious_hits += 1

        if s < last_shift:
            if is_str:
                t_hash = (
                    base * (t_hash - ord(text[s]) * h) + ord(text[s + m])
                ) % modulus
            else:
                t_hash = (
                    base * (t_hash - text[s] * h) + text[s + m]
                ) % modulus

    stats.comparisons = comparisons
    stats.hash_hits = hash_hits
    stats.spurious_hits = spurious_hits
    return matches, stats


# =============================================================================
# 3. Knuth–Morris–Pratt (KMP) String Matching (Muhammad Ahmad — 479599)
# =============================================================================

def compute_prefix_function(pattern: TextType) -> List[int]:
    """
    Compute the KMP prefix function (failure table) pi[0..m-1].

    pi[q] is the length of the longest proper prefix of pattern[0..q] that is
    also a suffix of pattern[0..q].

    Time Complexity:  Theta(m) (amortized at most 2m - 2 comparisons).
    Space Complexity: Theta(m) for the integer array pi.
    """
    m = len(pattern)
    pi = [0] * m
    k = 0  # length of current longest matching prefix-suffix
    for q in range(1, m):
        while k > 0 and pattern[k] != pattern[q]:
            k = pi[k - 1]
        if pattern[k] == pattern[q]:
            k += 1
        pi[q] = k
    return pi


def kmp_search(text: TextType, pattern: TextType) -> List[int]:
    """
    Find all occurrences of `pattern` in `text` using the KMP algorithm.

    Precomputes the prefix-function array pi of length m in Theta(m) time, then
    scans text left to right without ever backtracking the text index i.

    Time Complexity:  Worst-case Theta(n + m).
    Space Complexity: Theta(m) auxiliary space for the prefix array pi.
    """
    n, m = _validate_inputs(text, pattern)
    if m > n:
        return []

    pi = compute_prefix_function(pattern)
    matches: List[int] = []
    q = 0  # number of characters matched so far

    for i in range(n):
        while q > 0 and pattern[q] != text[i]:
            q = pi[q - 1]
        if pattern[q] == text[i]:
            q += 1
        if q == m:
            matches.append(i - m + 1)
            q = pi[q - 1]  # continue for overlapping matches
    return matches


def kmp_search_instrumented(
    text: TextType, pattern: TextType
) -> Tuple[List[int], MatchStats]:
    """Instrumented KMP search counting prefix-table and scan comparisons."""
    n, m = _validate_inputs(text, pattern)
    stats = MatchStats()
    if m > n:
        return [], stats

    # Prefix function computation with comparison counting
    pi = [0] * m
    prefix_cmp = 0
    k = 0
    for q in range(1, m):
        while k > 0:
            prefix_cmp += 1
            if pattern[k] == pattern[q]:
                break
            k = pi[k - 1]
        if k == 0:
            prefix_cmp += 1
            if pattern[0] == pattern[q]:
                k = 1
        else:
            # Broke out of while loop because pattern[k] == pattern[q]
            k += 1
        pi[q] = k

    # Left-to-right text scan with comparison counting
    matches: List[int] = []
    scan_cmp = 0
    q = 0
    for i in range(n):
        while q > 0:
            scan_cmp += 1
            if pattern[q] == text[i]:
                break
            q = pi[q - 1]
        if q == 0:
            scan_cmp += 1
            if pattern[0] == text[i]:
                q = 1
        else:
            # Broke out of while loop because pattern[q] == text[i]
            q += 1
        if q == m:
            matches.append(i - m + 1)
            q = pi[q - 1]

    stats.prefix_comparisons = prefix_cmp
    stats.scan_comparisons = scan_cmp
    stats.comparisons = prefix_cmp + scan_cmp
    return matches, stats


# Registry for CLI and experiment harness
ALGORITHMS: dict[str, Callable[..., List[int]]] = {
    "naive": naive_search,
    "rabin_karp": rabin_karp_search,
    "kmp": kmp_search,
}

INSTRUMENTED_ALGORITHMS: dict[str, Callable[..., Tuple[List[int], MatchStats]]] = {
    "naive": naive_search_instrumented,
    "rabin_karp": rabin_karp_search_instrumented,
    "kmp": kmp_search_instrumented,
}
