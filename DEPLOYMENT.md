# Deploy StringLab from one GitHub repository

Deploy **backend on Render** and **frontend on Vercel**. No database, disk,
API key or separate dataset download is required. The two folders are independent
deployment roots; do not upload your local virtual environment or node_modules.

## Repository layout

```text
backend/
  main.py, engine.py, trace.py, models.py, catalog.py, settings.py
  core/                         # byte-identical snapshots of the course Python code
  data/                         # bundled English corpus, log and recorded evidence
  pyproject.toml                # installs the backend package with all runtime files
  requirements.txt              # production entry: pinned runtime + this package
  requirements-runtime.lock.txt
  requirements-dev.txt          # adds test dependencies
  .python-version, .env.example, Procfile
frontend/
  src/, public/, package.json, package-lock.json
  vite.config.ts, vercel.json, .env.example
src/, data/, tests/, results/, report/, presentation/  # original course deliverables
tools/sync_backend_assets.py
render.yaml                     # optional Render Blueprint (backend only)
.github/workflows/deployment-checks.yml
```

The original course material stays in place. Production imports only the bundled
backend code and reads only its bundled datasets. The build does **not** reach
outside the selected root or depend on a symlink. Do commit backend/core and
backend/data, including the full text/log files. They are not secrets or caches.

## 1. Push the repository to GitHub

Commit the source, both lock files, deployment configuration and bundled backend
data. The ignore rules exclude environments, installed packages, local .env files,
build outputs, reports from test runners, caches, credentials and Office temp files.
The course PDFs, PowerPoint, Word script, raw measurements and figures stay tracked.
The .env.example files are templates, not live environment files.

## 2. Backend: Render Web Service

Create a **Web Service**, connect the repository, and use these values:

| Setting | Value |
| --- | --- |
| Root Directory | `backend` |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1` |
| Health Check Path | `/api/health` |
| Environment: `PYTHON_VERSION` | `3.12.16` |
| Environment: `PYTHONUNBUFFERED` | `1` |
| Environment: `CORS_ORIGINS` | Your exact frontend HTTPS origin, e.g. `https://your-project.vercel.app` |

Render provides PORT: leave it provider-managed. One Uvicorn worker preserves the
existing two-process concurrency limit per service instance. Do not use --reload
in production. No persistent disk is needed: the service reads bundled assets.

Alternatively, create a Render Blueprint using the repository-root render.yaml.
It already sets the backend root/build/start/health/runtime settings. Supply
CORS_ORIGINS when prompted. Review the selected service plan before creation;
the Blueprint does not prescribe a paid or free plan.

The first backend deploy can use the anticipated Vercel production origin. If you
do not know it yet, deploy the API first and set CORS_ORIGINS after step 3.
Health/docs can be opened directly before CORS is configured for the frontend.

Check `https://YOUR-API.onrender.com/api/health` for status ok and `/docs` for
interactive API documentation. Copy the HTTPS origin, without a trailing /api.

## 3. Frontend: Vercel

Import the same GitHub repository as a new project:

| Setting | Value |
| --- | --- |
| Root Directory | `frontend` |
| Framework Preset | Vite |
| Install Command | `npm ci` |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Node.js | 22.x (also declared in package.json) |
| Environment: `VITE_API_BASE_URL` | `https://YOUR-API.onrender.com` |

The checked-in vercel.json sets the install/build/output and SPA fallback.
Set VITE_API_BASE_URL for Production and, if needed, Preview before building.
It is a **public, build-time** value, not a secret. Use the origin only: no /api,
path, query or credentials. The build rejects those misconfigurations. Requests,
CSV exports and the API docs link all use this setting. Redeploy the frontend
after changing it; editing a runtime setting cannot change an existing JS bundle.

## 4. Connect the two services

Set Render CORS_ORIGINS to the exact Vercel production origin, without a path.
Multiple allowed origins use commas, for example:
`https://your-project.vercel.app,https://demo.your-domain.com`.
Apply the environment change/redeploy on Render. Do not use *.vercel.app or *.
For a preview deployment, add its specific origin as well, or use a stable preview
domain. The API is public; CORS is browser-origin control, not authentication.

Test in the deployed frontend:

1. Confirm Backend connected.
2. Run the overlap preset: positions [0, 2, 4, 6, 8].
3. Run a small three-algorithm comparison and play a trace.
4. Open Experiment explorer and download a CSV; it must come from Render.
5. Open API docs; it must point to the Render service.
6. Search ERROR 503 with KMP in Server-log case study: 47 validated positions,
   with the first matched record on line 104.

An idle service may need time to wake up depending on the chosen Render plan.
Open /api/health before class and wait for Backend connected. Request timeout is
120 seconds, but each algorithm still has its independent 12-second worker limit.
Hosted CPU timings will differ from the original measurements; recorded evidence
is still labeled separately.

## Optional: frontend on Render instead of Vercel

If you meant both folders on Render, create a **Static Site** for frontend:
root `frontend`, build `npm ci && npm run build`, publish directory `dist`, and
the same VITE_API_BASE_URL environment value. Add a Rewrite from `/*` to
`/index.html`. Add the resulting onrender.com frontend origin to CORS_ORIGINS.
Do not run the Vite development server as a production web service.

## Local development and keeping snapshots current

The existing local launcher and Vite proxy still work. Leave VITE_API_BASE_URL
unset for local development and the optional one-server demo. If you copy the
frontend .env.example to .env.local, replace its example URL (or make it empty).
Python environment values must be exported or set by the host; .env.example is
not automatically loaded by the API.

After changing original code or datasets, run from the repository root:

```powershell
& './backend/.venv/Scripts/python.exe' tools/sync_backend_assets.py
& './backend/.venv/Scripts/python.exe' tools/sync_backend_assets.py --check
```

Commit the refreshed copies together with the original changes. CI checks their
byte equality, builds both apps on Linux and verifies the installed API in isolated
Python mode. A Render root filter only notices changes under backend, so refreshing
and committing the snapshots also triggers the correct backend redeploy.

To recreate the Python environment, run inside backend after creating .venv:
`python -m pip install -r requirements-dev.txt` (use requirements.txt on production).
Run `python -m pytest tests -q` and `python -I tests/standalone_smoke.py` there.
The latter uses the installed package rather than the repository imports. Reinstall
after changing source if testing the installed artifact. The older
requirements.lock.txt remains a full historical local-environment snapshot.

## Platform documentation

- [Render FastAPI deployment](https://render.com/docs/deploy-fastapi)
- [Render monorepo roots](https://render.com/docs/monorepo-support)
- [Render Python version selection](https://render.com/docs/python-version)
- [Vercel Vite configuration](https://vercel.com/docs/frameworks/frontend/vite)
- [Vite build-time environment variables](https://vite.dev/guide/env-and-mode)
