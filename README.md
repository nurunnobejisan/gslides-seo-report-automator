# GSlides SEO Report Automator (`v3.0.0`)

[![ci](https://github.com/nurunnobejisan/gslides-seo-report-automator/actions/workflows/ci.yml/badge.svg)](https://github.com/nurunnobejisan/gslides-seo-report-automator/actions/workflows/ci.yml)

Enterprise-grade **SEO Intelligence & Report Automation Platform** with a white/light SaaS UI deployed on Vercel and a modular, zero-credential Python backend ready for external API and Google Slides connections.

- **Live Frontend:** [gslides-seo-report-automator.vercel.app](https://gslides-seo-report-automator.vercel.app/)
- **Repository:** [nurunnobejisan/gslides-seo-report-automator](https://github.com/nurunnobejisan/gslides-seo-report-automator)

## Core Capabilities (Verified)
- **Data Accuracy Engine:** `metrics.py` (single source of truth), `data_provenance.py`, `data_validator.py`, `cross_slide_validator.py`, `verify_deck.py`.
- **Intelligence & Verification:** `source_verifier.py`, `ai_insight_validator.py`, `historical_validator.py`, `backend/intelligence/insight_engine.py`.
- **Multi-Source Ingestion:** `csv_parser.py`, `json_parser.py`, `text_parser.py`, `excel_parser.py` (`openpyxl`), `pdf_parser.py` (`PyMuPDF` with scanned-PDF detection), `column_mapper.py`, `data_merger.py`, `extraction_engine.py`, and `file_requirements.py` (5 required + 5 optional across 9 categories).
- **HTTP API (`backend/api/server.py`):** `/api/health`, `/api/requirements`, `/api/metrics/dictionary`, `/api/blueprint`, `/api/history`, `/api/validate`, `/api/report`, `/api/report/{id}`, `/api/jobs/{id}` with explicit `ALLOWED_ORIGINS` CORS.
- **White Enterprise SaaS UI (`index.html`):** Light theme (`#FFFFFF` / `#F7F8FC`), motion tokens, `prefers-reduced-motion`, XSS escaping, multi-file drag-and-drop uploader, and auto-updating SEO Data Checklist directly below the uploader.

## One-Command Client Report Builder (`v5.1.0`)
```bash
python3 auto_build_report.py \
  --client "Hotel La Jolla" \
  --domain "hotellajolla.com" \
  --brand "CURIO COLLECTION BY HILTON" \
  --data-dir ~/Downloads \
  --target-url "https://docs.google.com/presentation/d/<COPY_ID>/edit"
```

## Local Development & Tests
```bash
pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest -v
python3 -m backend.api.server --host 127.0.0.1 --port 8000
```

## Remaining External Setup (Manual)
- Host `backend/api/server.py` on Render/Railway/Fly.io (see `BACKEND_DEPLOYMENT.md`).
- Swap `InMemoryReportRepository` (`backend/storage/repository.py`) for PostgreSQL/Supabase for persistent storage.
- Connect live SEO provider APIs and Google Slides OAuth via `backend/integrations/base_adapter.py`.
