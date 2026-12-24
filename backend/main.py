"""FastAPI endpoints plus optional serving of the built React interface.

Run from the project root: backend/.venv/Scripts/python -m uvicorn backend.main:app
"""
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import catalog
from backend.engine import DemoBusy, TIMEOUT_SECONDS, environment, execute
from backend.models import CompareRequest, DatasetRequest, LogRequest, RunRequest, SearchRequest, TraceRequest
from backend.trace import build_trace
from backend.core.datasets import generate_dataset
from backend.settings import cors_origins

app = FastAPI(title="StringLab API", version="1.0.0", description="CS-251 Group 04: exact string matching, controlled live comparisons and original experimental evidence.")
app.add_middleware(CORSMiddleware, allow_origins=cors_origins(), allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@app.middleware("http")
async def body_limit(request: Request, call_next):
    # Enforce the limit while reading, including chunked requests without a length.
    if request.method == "POST":
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 2_000_000:
                return JSONResponse(status_code=413, content={"detail": "Request too large. Limit: 2 MB."})
        request._body = bytes(body)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(status_code=422, content={"detail": [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]})


@app.exception_handler(DemoBusy)
async def busy(request, exc):
    return JSONResponse(status_code=429, content={"detail": str(exc)}, headers={"Retry-After": "3"})


def generated(config: DatasetRequest):
    try:
        return generate_dataset(config.family, config.n, config.m, config.outcome, catalog.DATA / "moby_dick.txt", config.seed)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def resolve_input(body: SearchRequest):
    if body.dataset:
        return generated(body.dataset)
    return body.text, body.pattern


def comparison(body: SearchRequest, algorithms: list[str]):
    text, pattern = resolve_input(body)
    results = [execute(a, text, pattern, body.repeats, body.modulus, body.measure_memory) for a in algorithms]
    completed = [r for r in results if r["status"] == "completed"]
    fastest = min(completed, key=lambda r: r["runtime_ms"])["algorithm"] if completed else None
    return {"source": "live", "text_length": len(text), "pattern_length": len(pattern), "pattern": pattern,
            "input": {"kind": "generated", "dataset": body.dataset.model_dump()} if body.dataset else {"kind": "custom", "text": text, "pattern": pattern},
            "text_preview": text[:400], "results": results, "fastest": fastest,
            "all_completed": len(completed) == len(results), "environment": environment(),
            "protocol": {"timer": "perf_counter_ns", "aggregation": "median", "timeout_seconds": TIMEOUT_SECONDS,
                         "timing_excludes": "generation, I/O, process startup, validation, counters and memory tracing",
                         "memory_note": "Peak Python allocations include the returned match list, not auxiliary space alone.",
                         "counter_note": "Separate pass through the actual clean implementation. Omitted for large workloads."}}


@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok", "project": "CS-251 Group 04 / T6", "environment": environment()}


@app.get("/api/algorithms", tags=["Catalog"])
def algorithms():
    return {"algorithms": catalog.ALGORITHMS, "space_note": "Auxiliary bounds exclude the O(k) output list."}


@app.get("/api/datasets", tags=["Catalog"])
def datasets():
    return {"families": catalog.FAMILIES, "max_text_length": 1_000_000, "max_pattern_length": 2_000}


@app.post("/api/datasets/generate", tags=["Inputs"])
def generate(body: DatasetRequest):
    text, pattern = generated(body)
    return {"text": text, "pattern": pattern, "config": body.model_dump()}


@app.post("/api/run", tags=["Live execution"])
def run(body: RunRequest):
    return comparison(body, [body.algorithm])


@app.post("/api/compare", tags=["Live execution"])
def compare(body: CompareRequest):
    return comparison(body, body.algorithms)


@app.post("/api/trace", tags=["Live execution"])
def trace(body: TraceRequest):
    return build_trace(body.algorithm, body.text, body.pattern, body.modulus)


@app.get("/api/experiments", tags=["Recorded evidence"])
def experiments(family: str | None = None, experiment: str | None = None, outcome: str | None = None):
    rows = catalog.read_csv("raw_timing_results.csv")
    rows = [r for r in rows if (family is None or r["family"] == family) and (experiment is None or r["experiment"] == experiment) and (outcome is None or r["outcome"] == outcome)]
    return {"source": "recorded", "rows": rows, "environment": catalog.read_json("environment_info.json"),
            "notes": ["Original submitted measurements, not current-machine live timings.", "299 configurations have seven repetitions; one Rabin–Karp unary all-match case has three.", "The original harness checks its stopping threshold after a call returns. The live API uses a killable worker."]}


@app.get("/api/experiments/collisions", tags=["Recorded evidence"])
def collisions():
    return {"source": "recorded", "rows": catalog.read_csv("raw_collision_results.csv")}


@app.get("/api/experiments/memory", tags=["Recorded evidence"])
def memory():
    return {"source": "recorded", "rows": catalog.read_csv("raw_memory_results.csv"), "note": "Unsuccessful searches with empty output lists isolate auxiliary allocations."}


@app.get("/api/experiments/download/{kind}", tags=["Recorded evidence"])
def download(kind: str):
    files = {"timing": "raw_timing_results.csv", "collisions": "raw_collision_results.csv", "memory": "raw_memory_results.csv"}
    if kind not in files:
        raise HTTPException(404, "Unknown export.")
    return FileResponse(catalog.DATA / files[kind], media_type="text/csv", filename=files[kind])


@app.get("/api/case-study", tags=["Case study"])
def case_study():
    gt = catalog.read_json("server_log_ground_truth.json")
    return {"source": "recorded", "num_lines": gt["num_lines"], "total_bytes": gt["total_bytes"],
            "signatures": [{"pattern": p, "expected_count": v["expected_count"]} for p, v in gt["signatures"].items()],
            "excerpt": (catalog.DATA / "server_log_excerpt_30.txt").read_text(encoding="ascii"),
            "validation": catalog.read_json("case_study_validation.json")}


@app.post("/api/case-study/run", tags=["Case study"])
def run_case(body: LogRequest):
    gt = catalog.read_json("server_log_ground_truth.json")
    if body.signature not in gt["signatures"]:
        raise HTTPException(422, "Choose one of the four planted incident signatures.")
    text = catalog.server_log()
    results = [execute(a, text, body.signature, body.repeats, trusted_log=True) for a in body.algorithms]
    truth = gt["signatures"][body.signature]
    for result in results:
        if result["status"] == "completed":
            result["ground_truth_validated"] = result["matches"] == truth["byte_offsets"] and result["match_count"] == truth["expected_count"]
    samples = []
    lines = text.splitlines()
    completed = next((r for r in results if r["status"] == "completed"), None)
    for offset in (completed["matches"][:12] if completed else []):
        line = text.count("\n", 0, offset) + 1
        samples.append({"offset": offset, "line_number": line, "text": lines[line - 1]})
    return {"source": "live", "signature": body.signature, "results": results, "expected_count": truth["expected_count"],
            "text_length": len(text), "samples": samples,
            "note": "Live outputs are checked against planted ground truth. GNU grep validation belongs to the recorded case study."}


@app.get("/api/case-study/lines", tags=["Case study"])
def log_lines(start: int = Query(default=101, ge=1, le=50_000), count: int = Query(default=30, ge=1, le=100)):
    lines = catalog.server_log().splitlines()
    return {"lines": [{"number": i + 1, "text": lines[i]} for i in range(start - 1, min(start - 1 + count, len(lines)))]}


# Build once with `npm run build` in frontend to serve the whole demo on port 8000.
DIST = catalog.ROOT.parent / "frontend" / "dist"
if DIST.is_dir():
    assets = DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")


@app.get("/", include_in_schema=False)
def frontend():
    if not (DIST / "index.html").is_file():
        return {"message": "StringLab API is ready. Start the React dev server on port 5173, or build frontend to serve it here.", "docs": "/docs"}
    return FileResponse(DIST / "index.html", media_type="text/html")
