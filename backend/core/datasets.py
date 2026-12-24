"""
Controlled Dataset Generators and Natural-Text Loader for Topic T6.

CS-251 Fall 2026 — Group 04 (String Matching: Naïve, Rabin–Karp, KMP)
Seed: 251 (reproducible across all runs)

Input Families (per Proposal):
  1. Natural English text: Herman Melville, "Moby-Dick; or, The Whale"
     (Project Gutenberg eBook #2701, public domain, normalized to ASCII).
  2. Random text over alphabets of size |Sigma| in {2, 4, 26}:
       - Binary (|Sigma| = 2): "ab"
       - DNA    (|Sigma| = 4): "ACGT"
       - Lower  (|Sigma| = 26): "a".."z"
  3. Adverse inputs:
       - Unary text a^n with unsuccessful pattern a^(m-1)b
       - Unary text a^n with all-matching pattern a^m
  4. Repeated-prefix patterns:
       - Text composed of repeated "aaab" blocks; pattern with long
         overlapping prefix-suffix structure (both successful and unsuccessful).
  5. Forced hash-collision inputs:
       - Tested with small prime moduli q in {7, 13, 101, 1009, 1_000_000_007}.
"""

from __future__ import annotations

import random
import string
from pathlib import Path
from typing import Dict, List, Tuple

SEED = 251

# Five log-spaced text sizes from 10^4 to 10^6
TEXT_SIZES: List[int] = [10_000, 31_623, 100_000, 316_228, 1_000_000]

# Four pattern lengths per proposal
PATTERN_LENGTHS: List[int] = [5, 20, 100, 500]

ALPHABETS: Dict[str, str] = {
    "random_sigma2": "ab",
    "random_sigma4": "ACGT",
    "random_sigma26": string.ascii_lowercase,
}


def load_natural_english(book_path: Path, n: int) -> str:
    """
    Load the first `n` ASCII characters of the cited public-domain English book.
    Normalizes non-ASCII punctuation to ASCII equivalents so the alphabet is
    strictly 7-bit ASCII (0..127).
    """
    if not book_path.exists():
        raise FileNotFoundError(
            f"Public-domain book not found at {book_path}. "
            "See README.md for download instructions."
        )
    raw = book_path.read_text(encoding="utf-8", errors="ignore")
    # Strip Project Gutenberg header if present to start at body text
    start_marker = "*** START OF THE PROJECT GUTENBERG EBOOK"
    idx = raw.find(start_marker)
    if idx != -1:
        nl = raw.find("\n", idx)
        if nl != -1:
            raw = raw[nl + 1 :]
    # Keep strictly ASCII characters
    ascii_text = raw.encode("ascii", errors="ignore").decode("ascii")
    if len(ascii_text) < n:
        raise ValueError(
            f"Natural text length ({len(ascii_text)}) is smaller than requested n={n}."
        )
    return ascii_text[:n]


def generate_random_text(n: int, alphabet: str, seed: int = SEED) -> str:
    """Generate a deterministic uniform-random string of length `n` over `alphabet`."""
    rng = random.Random(seed)
    return "".join(rng.choices(alphabet, k=n))


def extract_successful_pattern(text: str, m: int, position_frac: float = 0.7) -> str:
    """
    Extract a pattern of length `m` guaranteed to occur in `text`
    (taken at ~70% into the text so it is not trivially at index 0).
    """
    n = len(text)
    if m > n:
        raise ValueError(f"Pattern length m={m} exceeds text length n={n}.")
    start = min(int(n * position_frac), n - m)
    return text[start : start + m]


def make_unsuccessful_pattern(
    family: str, text: str, m: int, seed: int = SEED
) -> str:
    """
    Construct a pattern of length `m` guaranteed NOT to occur in `text`,
    while remaining realistic for the alphabet.
    """
    if family == "natural_english":
        # Natural English text contains no '~' or 'qzxj' sequences
        base = "qzxjv"
        pat = (base * ((m // len(base)) + 1))[:m]
        if pat not in text:
            return pat
        return "#" * m

    if family == "random_sigma2":
        # Flip last bit of a pattern not present, or construct one with a sentinel
        # For m=5 on large n=10^6 binary text, all 32 5-bit strings occur!
        # Use a character 'c' at the end so it is genuinely unsuccessful even for small m,
        # while sharing an (m-1)-char valid binary prefix.
        rng = random.Random(seed + m + 999)
        prefix = "".join(rng.choices("ab", k=max(0, m - 1)))
        return prefix + "c"

    if family == "random_sigma4":
        rng = random.Random(seed + m + 999)
        if m >= 12:
            for attempt in range(20):
                cand = "".join(rng.choices("ACGT", k=m))
                if cand not in text:
                    return cand
        prefix = "".join(rng.choices("ACGT", k=max(0, m - 1)))
        return prefix + "N"

    if family == "random_sigma26":
        rng = random.Random(seed + m + 999)
        for attempt in range(50):
            cand = "".join(rng.choices(string.ascii_lowercase, k=m))
            if cand not in text:
                return cand
        return "z" * (m - 1) + "!"

    if family == "adverse_unary":
        return "a" * (m - 1) + "b"

    if family == "repeated_prefix":
        # Text is repeated "aaab" blocks; pattern matches (m-1) chars of "aaab..." then mismatches with 'c'
        block = "aaab"
        prefix = (block * ((m // len(block)) + 1))[: max(0, m - 1)]
        return prefix + "c"

    raise ValueError(f"Unknown dataset family: {family}")


def generate_dataset(
    family: str,
    n: int,
    m: int,
    outcome: str = "successful",
    book_path: Path | None = None,
    seed: int = SEED,
) -> Tuple[str, str]:
    """
    Generate a (text, pattern) pair for the specified input family, sizes (n, m),
    and search outcome ('successful' or 'unsuccessful').
    """
    if outcome not in ("successful", "unsuccessful"):
        raise ValueError("outcome must be 'successful' or 'unsuccessful'")

    if family == "natural_english":
        if book_path is None:
            raise ValueError("book_path is required for natural_english family")
        text = load_natural_english(book_path, n)
        pattern = (
            extract_successful_pattern(text, m)
            if outcome == "successful"
            else make_unsuccessful_pattern(family, text, m, seed)
        )
        return text, pattern

    if family in ALPHABETS:
        alphabet = ALPHABETS[family]
        text = generate_random_text(n, alphabet, seed=seed + len(alphabet))
        pattern = (
            extract_successful_pattern(text, m)
            if outcome == "successful"
            else make_unsuccessful_pattern(family, text, m, seed)
        )
        return text, pattern

    if family == "adverse_unary":
        text = "a" * n
        pattern = "a" * m if outcome == "successful" else "a" * (m - 1) + "b"
        return text, pattern

    if family == "repeated_prefix":
        # Text composed of repeated "aaab" motif (rich partial prefix matches)
        block = "aaab"
        text = (block * ((n // len(block)) + 1))[:n]
        if outcome == "successful":
            pattern = (block * ((m // len(block)) + 1))[:m]
        else:
            pattern = make_unsuccessful_pattern(family, text, m, seed)
        return text, pattern

    raise ValueError(f"Unknown dataset family: {family}")
