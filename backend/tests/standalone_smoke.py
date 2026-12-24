"""Run with `python -I tests/standalone_smoke.py` after installing backend/.

Isolated mode deliberately excludes the checkout from Python's import path.
This exercises the installed package, bundled data and spawned algorithm workers.
"""
import os

os.environ["CORS_ORIGINS"] = "https://stringlab.example.com"


def main():
    from fastapi.testclient import TestClient
    from backend.main import app
    from backend import catalog

    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    assert len(client.get("/api/experiments").json()["rows"]) == 300
    assert client.get("/api/experiments/collisions").status_code == 200
    assert client.get("/api/experiments/memory").status_code == 200
    response = client.get("/api/experiments/download/timing")
    assert response.status_code == 200 and "attachment" in response.headers["content-disposition"]
    response = client.post("/api/compare", json={"text": "ababa", "pattern": "aba", "repeats": 1})
    assert response.status_code == 200, response.text
    assert all(r["validated"] and r["matches"] == [0, 2] for r in response.json()["results"])
    generated = client.post("/api/datasets/generate", json={"family": "natural_english", "n": 1000, "m": 20})
    assert generated.status_code == 200, generated.text
    assert client.get("/api/case-study").status_code == 200
    case = client.post("/api/case-study/run", json={"signature": "ERROR 503", "algorithms": ["kmp"]})
    assert case.status_code == 200, case.text
    assert case.json()["results"][0]["ground_truth_validated"]
    assert case.json()["results"][0]["match_count"] == 47
    trace = client.post("/api/trace", json={"algorithm": "rabin_karp", "text": "cbab", "pattern": "ab", "modulus": 2})
    assert trace.status_code == 200 and trace.json()["matches"] == [2]
    for origin, expected in [("https://stringlab.example.com", 200), ("https://unrelated.example.com", 400)]:
        preflight = client.options("/api/compare", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
        assert preflight.status_code == expected
        if expected == 200:
            assert preflight.headers["access-control-allow-origin"] == origin
    print(f"Standalone installed API passed: data={catalog.DATA}; all algorithms, evidence, log, trace and CORS verified.")


if __name__ == "__main__":
    main()
