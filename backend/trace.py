"""Small educational traces, cross-checked against the submitted algorithms."""
from backend.core.algorithms import ALGORITHMS, compute_prefix_function


def build_trace(algorithm: str, text: str, pattern: str, modulus: int = 13):
    events, matches = [], []
    n, m = len(text), len(pattern)

    def emit(kind, i, j, alignment, message, **extra):
        events.append({"kind": kind, "text_index": i, "pattern_index": j,
                       "alignment": alignment, "message": message, "matches": matches.copy(), **extra})

    prefix = compute_prefix_function(pattern) if algorithm == "kmp" else []
    if m <= n:
        if algorithm in ("naive", "rabin_karp"):
            h = pow(256, m - 1, modulus)
            p_hash, t_hash = 0, 0
            if algorithm == "rabin_karp":
                for i in range(m):
                    p_hash = (256 * p_hash + ord(pattern[i])) % modulus
                    t_hash = (256 * t_hash + ord(text[i])) % modulus
            for shift in range(n - m + 1):
                verify = True
                if algorithm == "rabin_karp":
                    verify = p_hash == t_hash
                    emit("hash_hit" if verify else "hash_miss", shift, 0, shift,
                         f"Window hash {t_hash}, pattern hash {p_hash}. " + ("Verify characters." if verify else "Skip this window."),
                         window_hash=t_hash, pattern_hash=p_hash)
                if verify:
                    j = 0
                    while j < m:
                        equal = text[shift + j] == pattern[j]
                        emit("equal" if equal else "mismatch", shift + j, j, shift,
                             f"Compare text[{shift+j}] = {text[shift+j]!r} with pattern[{j}] = {pattern[j]!r}.")
                        if not equal:
                            break
                        j += 1
                    if j == m:
                        matches.append(shift)
                        emit("match", shift, m - 1, shift, f"Match at index {shift}. Keep overlaps.")
                if algorithm == "rabin_karp" and shift < n - m:
                    t_hash = (256 * (t_hash - ord(text[shift]) * h) + ord(text[shift + m])) % modulus
        else:
            q = 0
            for i in range(n):
                while q > 0:
                    equal = pattern[q] == text[i]
                    emit("equal" if equal else "mismatch", i, q, i - q, f"Check prefix length {q} against text[{i}].")
                    if equal:
                        break
                    previous = q
                    q = prefix[q - 1]
                    emit("fallback", i, q, i - q, f"Reuse the border: prefix length {previous} falls back to {q}.")
                # Reflect the additional if comparison in the actual clean implementation.
                equal = pattern[q] == text[i]
                emit("equal" if equal else "mismatch", i, q, i - q, f"Compare text[{i}] with pattern[{q}].")
                if equal:
                    q += 1
                if q == m:
                    matches.append(i - m + 1)
                    emit("match", i, m - 1, i - m + 1, f"Match at index {i-m+1}. Resume at prefix length {prefix[q-1]}.")
                    q = prefix[q - 1]
    kwargs = {"modulus": modulus} if algorithm == "rabin_karp" else {}
    assert matches == ALGORITHMS[algorithm](text, pattern, **kwargs)
    emit("done", max(0, n - 1), 0, 0, f"Finished. Found {len(matches)} match(es).")
    return {"algorithm": algorithm, "text": text, "pattern": pattern,
            "prefix": prefix, "matches": matches, "events": events, "validated": True}
