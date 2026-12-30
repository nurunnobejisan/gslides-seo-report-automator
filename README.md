# GSlides SEO Report Automator (`v5.17.0`)

[![ci](https://github.com/nurunnobejisan/gslides-seo-report-automator/actions/workflows/ci.yml/badge.svg)](https://github.com/nurunnobejisan/gslides-seo-report-automator/actions/workflows/ci.yml)

Production **SEO & AI Visibility Reporting Automation Platform** deployed end-to-end on **Vercel** (`@vercel/static` frontend + `@vercel/python` serverless API) with **Google OAuth 2.0**, **direct `.pptx` export**, and a **collision-free, slide-scoped Google Slides update engine** — zero fabricated metrics.

- **Live App:** [gslides-seo-report-automator.vercel.app](https://gslides-seo-report-automator.vercel.app/)
- **Live Health Check:** [gslides-seo-report-automator.vercel.app/api/health](https://gslides-seo-report-automator.vercel.app/api/health)
- **Repository:** [nurunnobejisan/gslides-seo-report-automator](https://github.com/nurunnobejisan/gslides-seo-report-automator)

## Core Capabilities (Verified)
- **Built-in Vercel Python API (`api/index.py` → `backend/api/server.py`):** Same-origin `/api/*` endpoints requiring zero separate backend hosting.
- **Per-File Export Extraction (`POST /api/extract-file`):** Uploads and parses each supported CSV/XLSX/PDF export individually, avoiding Vercel's 4.5 MB single-request limit.
- **Google OAuth 2.0 Sign-In (`Sign in with Google`):** Uses Google Identity Services (with automatic full-page redirect fallback when `window.open` is blocked) to edit copied Google Slides decks directly via the user's Google account — no Service Account JSON key required.
- **Direct PowerPoint Export (`POST /api/export-pptx`):** Instant **15-slide Cogwheel-parity** widescreen `.pptx` download (`python-pptx`) with native editable column charts, 8 KPI tiles, bucket reconciliation, 10-column Top Keywords table, Authority Score, 4-platform AI mentions/cited pages, Appendices A1 & A2, and zero Google credentials required.
- **1-Click Analysis Sheet Export (`POST /api/export-sheet`):** Instant multi-tab **`.xlsx` workbook** (`COPY_TO_AI` + `Raw_Data_Sources`) with live Excel/Google Sheets formulas (`=C-B`, `=IFERROR((C-B)/B,"")`, `=SUM(...)`, keyword rank delta formulas, zero `#ERROR!`), Cogwheel purple styling, Visibility Suite competitor SoV reconciliation, and zero fabricated metrics.
- **Zero-Collision Slide-Scoped Engine (`auto_build_report.py` + `google_slides_adapter.py`):** Uses Google Slides API `pageObjectIds` so short numbers (e.g. `96`, `71`, `64`) never corrupt unrelated slides or values like `2,696` or Sentiment scores; extracts `Authority Score` and per-platform AI mentions/cited pages from SEMrush `Domain Overview.pdf`; accepts fuzzy Screaming Frog CSV names (`internal_all*.csv` / `intsernal_all*.csv`).
- **Data Accuracy & Verification:** `metrics.py`, `data_provenance.py`, `data_validator.py`, `cross_slide_validator.py`, `verify_deck.py`, `source_verifier.py`, `ai_insight_validator.py`, and `historical_validator.py`.
- **Analytics & Intelligence:** `backend/analytics/*` (`seo_analytics`, `ai_visibility`, `link_authority`, `keyword_intelligence`), `backend/intelligence/*` (`insight_engine`, `opportunity_engine`, `narrative_engine`, `executive_summary`), and `backend/reporting/*` (`report_blueprint`, `report_builder`, `template_intelligence`, `export_service`, `pptx_exporter`).
- **Multi-Source Ingestion & Smart Checklist:** `backend/ingestion/*` (`csv`, `json`, `text`, `excel`/`openpyxl`, `pdf`/`PyMuPDF` with OCR detection, `file_requirements.py` with 5 required + 5 optional checks).
- **White Enterprise SaaS UI (`index.html`):** Light theme, XSS escaping, live `/api/health` badge, drag-and-drop uploader, auto-updating SEO checklist, live JSON sync, and **Generate Slides / Download .pptx / Sign in with Google** actions.

## Supported SEO Exports
| File | Platform | Extracted Metrics |
| :--- | :--- | :--- |
| `*overview-trend*.xlsx` | SEMrush | Baseline & final organic traffic, organic keywords, period labels |
| `*organic.Positions*.xlsx` | SEMrush | Total organic keywords, Top 10, rank buckets (`#1–3`, `#4–10`, `#11–20`, `#21–100`), Top 10 keywords by volume |
| `*backlinks_refdomains*.xlsx` | SEMrush | Referring domains count, total backlinks sum |
| `*Performance-on-Search*.xlsx` | Google Search Console | Baseline & latest full-month organic clicks |
| `internal_all*.csv` | Screaming Frog | Total crawled URLs, HTML URLs, indexable HTML URLs |
| `*Domain Overview*.pdf` | SEMrush | AI Visibility %, mentions, cited pages, per-platform mentions/cited, Authority Score |
| `*Site Audit*.pdf` | SEMrush | Site Health %, broken pages count |

Missing exports (e.g. Organic Revenue, Competitor Set SoV, Position Tracking Q1–Q3, ClickUp Work Completed) are explicitly labeled **`N/A`** / **`NOT AVAILABLE`** and are never fabricated.

## Local CLI Usage
```bash
pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest -v

# Populate a copied Google Slides deck locally
python3 auto_build_report.py \
  --client "Hotel La Jolla" \
  --domain "hotellajolla.com" \
  --brand "CURIO COLLECTION BY HILTON" \
  --data-dir ~/Downloads \
  --target-url "https://docs.google.com/presentation/d/<COPY_ID>/edit"

# Or run the local API server
python3 -m backend.api.server --host 127.0.0.1 --port 8000
```

## Architecture & Honest Limits
- **Persistence:** Serverless Vercel uses in-memory SQLite (`SQLITE_DB_PATH=:memory:`). `backend/storage/sqlite_repository.py` persists locally; `backend/storage/postgres_schema.sql` provides a PostgreSQL/Supabase migration schema (live Postgres driver not yet wired).
- **Serverless Payload Cap:** Per-file extraction via `/api/extract-file` bypasses the 4.5 MB combined upload limit; any single file >3.2 MB raw is skipped with an explicit notice (use local CLI for oversized files).
- **Environment Variables:** See [BACKEND_DEPLOYMENT.md](BACKEND_DEPLOYMENT.md) and [API_DOCUMENTATION.md](API_DOCUMENTATION.md).
