"""Isolated execution of the existing algorithms, not replacement implementations.

Each invocation runs in its own killable process. Counting and tracemalloc are
separate from timed repetitions. Char wrappers count the actual clean algorithm's
comparisons, including the duplicate checks in the submitted KMP implementation.
"""
import multiprocessing as mp
import platform
import statistics
import threading
import time
import tracemalloc
from dataclasses import dataclass

from backend.core.algorithms import ALGORITHMS, rabin_karp_search_instrumented

TIMEOUT_SECONDS = 12
MAX_WORK = 20_000_000
SLOTS = threading.BoundedSemaphore(2)


class DemoBusy(Exception):
    pass


def reference_matches(text: str, pattern: str) -> list[int]:
    result, start = [], 0
    while (index := text.find(pattern, start)) != -1:
        result.append(index)
        start = index + 1
    return result


@dataclass
class Counter:
    comparisons: int = 0
    prefix_comparisons: int = 0
    scan_comparisons: int = 0


class Character(str):
    def __new__(cls, value, counter, origin):
        obj = super().__new__(cls, value)
        obj.counter, obj.origin = counter, origin
        return obj

    def count(self, other):
        self.counter.comparisons += 1
        if self.origin == "pattern" and getattr(other, "origin", None) == "pattern":
            self.counter.prefix_comparisons += 1
        else:
            self.counter.scan_comparisons += 1

    def __eq__(self, other):
        self.count(other)
        return str.__eq__(self, other)

    def __ne__(self, other):
        self.count(other)
        return str.__ne__(self, other)


class CountedText(str):
    def __new__(cls, value, counter, origin):
        obj = super().__new__(cls, value)
        obj.counter, obj.origin = counter, origin
        return obj

    def __getitem__(self, key):
        return Character(str.__getitem__(self, key), self.counter, self.origin)


def count_operations(algorithm: str, text: str, pattern: str, modulus: int):
    counter = Counter()
    kwargs = {"modulus": modulus} if algorithm == "rabin_karp" else {}
    matches = ALGORITHMS[algorithm](CountedText(text, counter, "text"), CountedText(pattern, counter, "pattern"), **kwargs)
    result = dict(vars(counter))
    result.update(hash_hits=None, spurious_hits=None)
    if algorithm == "rabin_karp":
        _, stats = rabin_karp_search_instrumented(text, pattern, modulus=modulus)
        result.update(hash_hits=stats.hash_hits, spurious_hits=stats.spurious_hits)
    return matches, result


def workload_reason(algorithm, text, pattern, repeats):
    # Conservative, deterministic limit even when an ordinary input would be cheap.
    work = max(0, len(text) - len(pattern) + 1) * len(pattern) * repeats
    if algorithm in ("naive", "rabin_karp") and work > MAX_WORK:
        return "This configuration exceeds the live demo work limit. Reduce text length, pattern length or repetitions; KMP can still run."
    return None


def _worker(connection, algorithm, text, pattern, repeats, modulus, measure_memory):
    try:
        fn = ALGORITHMS[algorithm]
        kwargs = {"modulus": modulus} if algorithm == "rabin_karp" else {}
        times = []
        for _ in range(repeats):
            start = time.perf_counter_ns()
            matches = fn(text, pattern, **kwargs)
            times.append(time.perf_counter_ns() - start)
        valid = matches == reference_matches(text, pattern)
        stats = None
        # Avoid an expensive traced pass for the large log and heavy adverse cases.
        if len(text) <= 100_000 and max(0, len(text) - len(pattern) + 1) * len(pattern) <= 2_000_000:
            counted, stats = count_operations(algorithm, text, pattern, modulus)
            valid = valid and counted == matches
        peak = None
        if measure_memory:
            tracemalloc.start()
            allocated_matches = fn(text, pattern, **kwargs)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            del allocated_matches
        if not valid:
            raise RuntimeError("Algorithm output disagrees with the reference.")
        connection.send({
            "algorithm": algorithm, "status": "completed", "validated": True,
            "match_count": len(matches), "matches": matches[:200],
            "matches_truncated": len(matches) > 200,
            "runtime_ms": statistics.median(times) / 1_000_000,
            "min_ms": min(times) / 1_000_000, "max_ms": max(times) / 1_000_000,
            "samples_ms": [t / 1_000_000 for t in times], "repeats": repeats,
            "peak_memory_bytes": peak, "metrics": stats,
        })
    except Exception as exc:
        connection.send({"algorithm": algorithm, "status": "error", "reason": str(exc)})
    finally:
        connection.close()


def execute(algorithm, text, pattern, repeats=3, modulus=1_000_000_007, measure_memory=False, trusted_log=False):
    # Only the fixed, bundled case-study log bypasses the conservative work estimate.
    # It still has the same process deadline, and this flag is not a request field.
    reason = None if trusted_log else workload_reason(algorithm, text, pattern, repeats)
    if reason:
        return {"algorithm": algorithm, "status": "skipped", "reason": reason}
    if not SLOTS.acquire(blocking=False):
        raise DemoBusy("Two live runs are already active. Try again when one finishes.")
    context = mp.get_context("spawn")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=_worker, args=(send, algorithm, text, pattern, repeats, modulus, measure_memory), daemon=True)
    try:
        process.start()
        send.close()
        if receive.poll(TIMEOUT_SECONDS):
            try:
                return receive.recv()
            except EOFError:
                return {"algorithm": algorithm, "status": "error", "reason": "The isolated worker stopped unexpectedly."}
        return {"algorithm": algorithm, "status": "timeout", "reason": f"Stopped after {TIMEOUT_SECONDS} seconds. Reduce the input size."}
    finally:
        if process.pid is not None:
            if process.is_alive():
                process.terminate()
            process.join(timeout=2)
        receive.close()
        send.close()
        SLOTS.release()


def environment():
    return {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()}
