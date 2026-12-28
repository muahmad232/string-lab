# StringLab React demo

For every page, control, input-family selection and result metric, read the
[complete algorithms and website guide](../ALGORITHMS_AND_WEBSITE_README.md).

React + TypeScript + Vite, with Recharts, Lucide icons and bundled font assets.
All algorithm execution happens in FastAPI, not in JavaScript. The app has no
external service, API-key or Google Fonts dependency.

## Deployment

Use this folder as the Vercel project root. The included vercel.json configures
`npm ci`, `npm run build`, `dist` output and SPA fallback. Set
`VITE_API_BASE_URL=https://YOUR-API.onrender.com` **before building**, then set
Render CORS_ORIGINS to this frontend's exact HTTPS origin. The URL must not include
/api. See [DEPLOYMENT.md](../DEPLOYMENT.md) for the complete Render/Vercel setup
and the optional Render Static Site alternative. Never put secrets in VITE_ values.

## Development

Start the backend using [its instructions](../backend/README.md), then:

```powershell
cd frontend
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api`, `/docs` and `/openapi.json` to
FastAPI on port 8000. Keep both terminals running. The workspace also includes
VS Code tasks for each service.

## One-server demo

```powershell
npm --prefix frontend run build
& './backend/.venv/Scripts/python.exe' backend/run.py
```

These commands run from the project root. Open <http://127.0.0.1:8000>.
Build before starting FastAPI, or restart it after building, so its assets mount
is registered. The production build is ignored and reproducible with `npm ci`.

## Demo flow

1. **Matching playground:** choose an algorithm, use the overlap preset, run it,
   inspect positions and play the trace. Text files can be loaded locally.
2. **Live comparison:** compare selected algorithms, then switch from English
   prose to an adverse near match. Change n, m, seed, outcome, repetitions, hash
   modulus and optional memory measurement. Export JSON or revisit session runs.
3. **Experiment explorer:** inspect recorded runtime scaling, collision behaviour
   and memory. Filter family/outcome/size dimension and download the original CSV.
4. **Server-log case study:** choose one of four planted signatures and any subset
   of algorithms. Run against the full 50,000-line log and inspect matched records.

Live times are not interchangeable with original recorded measurements. A fastest
result in one run is not a universal ranking. Limits/skips/errors are shown rather
than replaced with fabricated results.

## Checks

```powershell
npm run build
npm run test:e2e
```

Browser tests require the API and Vite servers already running. The Playwright
configuration uses installed Google Chrome to avoid requiring a bundled browser.
Desktop and mobile projects cover a real search, trace controls, comparison,
recorded charts and full-log validation.
