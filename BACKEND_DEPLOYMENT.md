# Backend Deployment Guide (v2.5.0)

`gslides-seo-report-automator` deploys its static SaaS UI on **Vercel** (`@vercel/static`), while the Python backend runs on any Python 3.9+ host (Render, Railway, Fly.io, or local).

## Start Command
```bash
python3 -m backend.api.server --host 0.0.0.0 --port ${PORT:-8000}
```

## Health Check
```text
GET /api/health  ->  200 {"status": "ok", "version": "2.5.0"}
```

## Environment Variables
| Variable | Description | Default |
| :--- | :--- | :--- |
| `APP_ENV` | Runtime environment (`development` / `production`) | `development` |
| `PORT` | HTTP listen port | `8000` |
| `ALLOWED_ORIGINS` | Comma-separated CORS allowlist | `https://gslides-seo-report-automator.vercel.app,http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000` |
| `MAX_UPLOAD_BYTES` | Maximum POST JSON body size | `15728640` (15 MB) |
