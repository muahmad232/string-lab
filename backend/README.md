# StringLab API

For algorithm explanations, dataset provenance and every website control, see the
[complete algorithms and website guide](../ALGORITHMS_AND_WEBSITE_README.md).

FastAPI companion to the CS-251 string-matching project. This folder is a
self-contained installable Python package: `core/` contains byte-identical copies
of the original algorithms/generators and `data/` bundles the required evidence.
It does not regenerate experiments at runtime. See [deployment instructions](../DEPLOYMENT.md)
for Render and the configurable CORS origins.

## Start the installed environment

From the **project root**, in PowerShell:

```powershell
& './backend/.venv/Scripts/python.exe' backend/run.py --reload
```

API: <http://127.0.0.1:8000/api/health>  
Interactive Swagger documentation: <http://127.0.0.1:8000/docs>  
OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

The launcher also works from another directory with absolute paths. For production,
install this folder first, then run `uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1`.
The package installation makes imports independent of the working directory.

## Recreate on another machine

Use native CPython 3.11 or newer (3.12 recommended), not the MSYS interpreter.

```powershell
py -3.12 -m venv backend/.venv
Push-Location backend
& './.venv/Scripts/python.exe' -m pip install -r requirements-dev.txt
Pop-Location
```

Linux/macOS equivalents:

```bash
python3 -m venv backend/.venv
(cd backend && .venv/bin/python -m pip install -r requirements-dev.txt)
backend/.venv/bin/python backend/run.py --reload
```

The installed local Python distribution in `.python` is only a bootstrap for this
machine. It and `.venv` are ignored and should not be submitted or copied between
machines. `requirements.txt` installs the pinned runtime closure and this package;
`requirements-dev.txt` adds the test tools. `requirements.lock.txt` preserves the
older full local environment snapshot. Conda is not needed for this demo.

## Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Readiness and live interpreter |
| GET | `/api/algorithms` | Algorithm descriptions and bounds |
| GET | `/api/datasets` | Available input families and limits |
| POST | `/api/datasets/generate` | Reproducible synthetic or English input |
| POST | `/api/run` | Execute one algorithm |
| POST | `/api/compare` | Compare selected algorithms on identical input |
| POST | `/api/trace` | Verified character-level educational trace |
| GET | `/api/experiments` | Recorded runtime rows; optional `family`, `experiment`, `outcome` filters |
| GET | `/api/experiments/collisions` | Recorded Rabin–Karp collision sweep |
| GET | `/api/experiments/memory` | Recorded auxiliary memory sweep |
| GET | `/api/experiments/download/{kind}` | CSV export: `timing`, `collisions`, `memory` |
| GET | `/api/case-study` | Original log metadata, signatures and validation |
| POST | `/api/case-study/run` | Live search of the fixed full server log |
| GET | `/api/case-study/lines?start=101&count=30` | Bounded log window |

### Custom search

```json
{
  "algorithm": "kmp",
  "text": "ababa",
  "pattern": "aba",
  "repeats": 3
}
```

Send to `/api/run`. Indices `[0, 2]` include overlaps. A pattern longer than the
text or empty text produces no matches. Empty patterns are rejected.

### Generated comparison

```json
{
  "algorithms": ["naive", "rabin_karp", "kmp"],
  "dataset": {
    "family": "adverse_unary",
    "n": 10000,
    "m": 100,
    "outcome": "unsuccessful",
    "seed": 251
  },
  "repeats": 3,
  "modulus": 1000000007,
  "measure_memory": true
}
```

Send to `/api/compare`. Provide a dataset **or** custom `text` and `pattern`.
Responses retain the input configuration (or full custom text) so exported JSON
can reproduce the search as well as preserve its results.

## Measurement and execution limits

- Timings use `perf_counter_ns`, report an actual median, and exclude process
  startup, input preparation, I/O, reference checking, counting and tracemalloc.
- A separate counting pass wraps the original clean functions. Unlike the old
  report's optimized KMP instrumentation, it counts the duplicate comparisons in
  the actual timed implementation. The original algorithm code remains unchanged.
- Counts are omitted above 100,000 characters or a two-million window-work estimate.
- Optional live memory means **peak Python allocation including the output list**.
  The recorded empty-output memory sweep isolates auxiliary allocations instead.
- Inputs are ASCII, up to one million characters and 2,000 pattern characters.
  Requests are at most 2 MB. Traces allow 160 text and 32 pattern characters.
- Each algorithm has its own killable child process and a 12-second deadline.
  At most two run processes execute at once; overload returns HTTP 429.
- For custom/generated input, quadratic algorithms are skipped when
  `(n-m+1) * m * repeats > 20,000,000`. A comparison still runs eligible algorithms.
  The fixed bundled server log bypasses this conservative estimate, but not the
  process deadline. Users cannot supply arbitrary paths or change that exemption.
- Returned offsets are limited to the first 200, with the true full match count.
- Live case-study results are checked against planted positions. The recorded
  evidence also includes the original independent GNU grep validation.
- This is an unauthenticated teaching/demo API. Local launch defaults to loopback;
  Render binds to 0.0.0.0. CORS_ORIGINS is an exact comma-separated frontend origin
  allowlist, not authentication. No database or API keys are required.

## Tests

From the root:

```powershell
& './backend/.venv/Scripts/python.exe' -m pytest backend/tests -q
```
