# Backend Deployment Guide (`v5.4.0`)

`gslides-seo-report-automator` runs **both** its static UI (`index.html`) and its Python backend (`api/index.py` → `backend/api/server.py`) together on **Vercel** (`@vercel/static` + `@vercel/python`). No separate Render/Railway host is required.

- **Production URL:** `https://gslides-seo-report-automator.vercel.app`
- **Health Check:** `GET /api/health` → `200 {"status": "ok", "version": "5.4.0", "env": "production", "oauth_configured": true, ...}`

## Environment Variables (Vercel or Standalone Host)
| Variable | Purpose | Required? |
| :--- | :--- | :--- |
| `APP_ENV` | Runtime environment (`production` / `development`) | Optional |
| `GOOGLE_OAUTH_CLIENT_ID` | Public Google OAuth 2.0 Web Client ID for browser **`Sign in with Google`** | Required for OAuth Slides editing |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Optional Google Service Account JSON key for unattended server-side editing | Optional (alternative to OAuth) |
| `ALLOWED_ORIGINS` | Comma-separated CORS allowlist (defaults to Vercel prod + localhost) | Optional |
| `SQLITE_DB_PATH` | SQLite file path for standalone hosts (defaults to `:memory:` on serverless) | Optional |
| `MAX_UPLOAD_BYTES` | Max JSON request body size on standalone server (`15728640` default) | Optional |

## Google OAuth 2.0 Setup Checklist
1. Enable **Google Slides API** in Google Cloud Console.
2. Create an **OAuth client ID** (`Web application`).
3. Add `https://gslides-seo-report-automator.vercel.app` under **Authorized JavaScript origins** AND **Authorized redirect URIs** (supports popup-free redirect fallback).
4. Add team Gmail addresses under **Audience → Test users** (or publish the app).
5. Save the public Client ID as `GOOGLE_OAUTH_CLIENT_ID` in Vercel and redeploy.

## Optional Standalone Host (Render / Railway / Fly.io)
```bash
pip install -r requirements.txt
python3 -m backend.api.server --host 0.0.0.0 --port ${PORT:-8000}
```
