# API Documentation (v2.6.0)

## Architecture
```mermaid
flowchart LR
  User --> Frontend["Vercel Frontend (index.html)"]
  Frontend --> Backend["Python Backend (backend/api/server.py)"]
  Backend --> Pipeline["Validation / Metrics / Insights Pipeline"]
  Pipeline --> Repo["ReportRepository (InMemory -> Future Postgres/Supabase)"]
  Pipeline --> JSON["Report-Ready JSON (v2.3.0 schema)"]
  JSON -.-> FutureSlides["Future Google Slides Automation"]
  Adapters["Future SEO Provider Adapters"] -.-> Backend
```

## Endpoints
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check & version (`2.6.0`). |
| `GET` | `/api/metrics/dictionary` | Canonical 10-metric SEO & AI dictionary. |
| `GET` | `/api/blueprint` | Configurable slide blueprint list. |
| `GET` | `/api/history` | List generated report summaries. |
| `POST` | `/api/validate` | Run multi-layer validation engine without generating a report. |
| `POST` | `/api/report` | Validate + compute + build report-ready JSON (`422` if critical errors). |
| `GET` | `/api/report/{report_id}` | Fetch stored report JSON (`404` if missing). |
| `GET` | `/api/jobs/{job_id}` | Fetch job state and execution logs (`404` if missing). |

## Storage Limitation
Currently uses `InMemoryReportRepository` (`backend/storage/repository.py`). Data does **not** survive backend restarts. Swap in a PostgreSQL/Supabase implementation of `ReportRepository` for production persistence.
