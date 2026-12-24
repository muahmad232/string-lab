import random
import pytest
from fastapi.testclient import TestClient

from backend.engine import count_operations, execute
from backend.main import app
from backend.trace import build_trace
from backend.core.algorithms import ALGORITHMS

client = TestClient(app)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_live_overlap_and_actual_metrics(algorithm):
    response = client.post("/api/run", json={"algorithm": algorithm, "text": "ababa", "pattern": "aba", "repeats": 2})
    assert response.status_code == 200
    result = response.json()["results"][0]
    assert result["matches"] == [0, 2]
    assert result["validated"]
    assert len(result["samples_ms"]) == 2
    assert result["metrics"]["comparisons"] > 0
    assert response.json()["input"] == {"kind": "custom", "text": "ababa", "pattern": "aba"}


def test_actual_kmp_comparisons_count_duplicate_checks():
    matches, metrics = count_operations("kmp", "a" * 100, "a" * 20, 13)
    assert len(matches) == 81
    assert metrics["comparisons"] == 236


@pytest.mark.parametrize("payload", [
    {"text": "hello", "pattern": ""},
    {"text": "hello", "pattern": "e", "repeats": 0},
    {"text": "hello", "pattern": "e", "algorithms": ["kmp", "kmp"]},
    {"text": "hello", "pattern": "e", "modulus": 1},
    {"text": "café", "pattern": "é"},
    {"dataset": {"n": 2, "m": 3}},
    {"text": "a", "pattern": "a", "dataset": {"n": 2, "m": 1}},
])
def test_reject_invalid_inputs(payload):
    assert client.post("/api/compare", json=payload).status_code == 422


def test_empty_text_and_pattern_longer_than_text():
    response = client.post("/api/run", json={"text": "", "pattern": "a"})
    assert response.json()["results"][0]["matches"] == []


def test_dataset_reproducible_and_successful():
    body = {"family": "random_sigma4", "n": 1000, "m": 20, "seed": 251}
    first = client.post("/api/datasets/generate", json=body).json()
    assert first == client.post("/api/datasets/generate", json=body).json()
    assert first["pattern"] in first["text"]


def test_bounded_work_does_not_prevent_kmp():
    body = {"dataset": {"family": "adverse_unary", "n": 50_000, "m": 500}, "repeats": 1}
    result = client.post("/api/compare", json=body).json()
    assert [r["status"] for r in result["results"]] == ["skipped", "skipped", "completed"]


def test_recorded_evidence_and_exports():
    result = client.get("/api/experiments?family=natural_english&experiment=scale_n").json()
    assert result["source"] == "recorded"
    assert len(result["rows"]) == 30
    assert len(client.get("/api/experiments/memory").json()["rows"]) == 18
    assert client.get("/api/experiments/download/timing").headers["content-type"].startswith("text/csv")
    assert client.get("/api/experiments/download/../../README.md").status_code == 404


def test_case_study_live_ground_truth():
    result = client.post("/api/case-study/run", json={"signature": "ERROR 503", "algorithms": ["kmp"]}).json()
    assert result["results"][0]["match_count"] == 47
    assert result["results"][0]["ground_truth_validated"]
    assert result["samples"][0]["line_number"] == 104
    assert client.post("/api/case-study/run", json={"signature": "unknown"}).status_code == 422


def test_trace_parity_on_random_and_adverse_inputs():
    rng = random.Random(251)
    for algorithm in ALGORITHMS:
        for _ in range(50):
            text = "".join(rng.choices("ab", k=rng.randrange(0, 50)))
            pattern = "".join(rng.choices("ab", k=rng.randrange(1, 10)))
            trace = build_trace(algorithm, text, pattern, 3)
            assert trace["matches"] == ALGORITHMS[algorithm](text, pattern)
            assert len(trace["events"]) > 0


def test_request_size_limit():
    response = client.post("/api/run", content=b"x" * 2_000_001, headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_trace_endpoint_forced_collisions():
    response = client.post("/api/trace", json={"algorithm": "rabin_karp", "text": "abcabcabc", "pattern": "ab", "modulus": 2})
    assert response.status_code == 200
    assert response.json()["matches"] == [0, 3, 6]


def test_timeout_terminates_worker_and_releases_capacity(monkeypatch):
    import backend.engine as engine
    monkeypatch.setattr(engine, "TIMEOUT_SECONDS", 0.0001)
    result = engine.execute("kmp", "abc", "b", repeats=1)
    assert result["status"] == "timeout"
    assert engine.SLOTS.acquire(blocking=False)
    engine.SLOTS.release()
    assert client.get("/api/health").status_code == 200
