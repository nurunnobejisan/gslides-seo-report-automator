# API Documentation (`v5.4.0`)

## Architecture
```mermaid
flowchart LR
  User --> UI["Vercel Static UI (index.html)"]
  UI -->|"POST /api/extract-file (per file)"| API["Vercel Python API (api/index.py -> backend/api/server.py)"]
  UI -->|"POST /api/generate-slides (OAuth or Service Account)"| API
  UI -->|"POST /api/export-pptx (zero Google auth)"| API
  API --> Extract["auto_build_report.py + backend/ingestion/*"]
  API --> Slides["Google Slides REST API v1 (pageObjectIds scoped)"]
  API --> PPTX["python-pptx (backend/reporting/pptx_exporter.py)"]
  API --> Pipeline["metrics.py + validation + insights"]
```

## Endpoints
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns `status`, `version` (`5.4.0`), `env`, `gslides_configured`, `oauth_configured`, and public `google_oauth_client_id`. |
| `POST` | `/api/extract-file` | Parses a single base64-encoded CSV/XLSX/PDF export (`{ name, content_b64 }`) and returns `{ ok, name, slot, data }`. Avoids Vercel's 4.5 MB combined payload limit. |
| `POST` | `/api/generate-slides` | Applies collision-free `pageObjectIds`-scoped Google Slides updates using `google_access_token` (OAuth 2.0) or `GOOGLE_SERVICE_ACCOUNT_JSON`. Accepts `extracted` metrics and/or `files`. Supports `dry_run: true`. Returns `503` honestly if no auth is provided/configured. |
| `POST` | `/api/export-pptx` | Generates and returns a 6-slide widescreen `.pptx` deck (`content_b64`, `filename`, `slides_count`) from `extracted` metrics. Requires zero Google credentials. |
| `GET` | `/api/requirements` | Returns central SEO file requirements checklist (5 required + 5 optional). |
| `GET` | `/api/metrics/dictionary` | Canonical SEO & AI Visibility metric dictionary. |
| `GET` | `/api/templates` | Presentation template profiles (`standard_16_final`, `compact_10_11`). |
| `GET` | `/api/blueprint` | Slide blueprint list. |
| `GET` / `POST` | `/api/clients` | List or create clients (`SQLiteReportRepository`). |
| `GET` | `/api/history` | List validated report summaries in current runtime. |
| `POST` | `/api/validate` | Run multi-layer data validation engine without generating a report. |
| `POST` | `/api/report` | Validate + compute + build report-ready JSON (`422` if critical errors block). |
| `POST` | `/api/report/export` | Export report payload as `json`, `csv`, or escaped `html`. |
| `GET` | `/api/report/{report_id}` | Fetch stored report JSON (`404` if missing). |
| `GET` | `/api/jobs/{job_id}` | Fetch job state and execution logs (`404` if missing). |

## Storage Note
In serverless Vercel deployments, `SQLITE_DB_PATH` defaults to `:memory:` (`check_same_thread=False`), so history resets across cold starts. For durable multi-client storage, attach a PostgreSQL/Supabase instance using `backend/storage/postgres_schema.sql`.
