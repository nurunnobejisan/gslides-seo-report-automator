# Changelog

## v5.17.0 — Real `New & Lost Referring Domains by Month` (AS 6+) Diverging Chart
- Upgraded `extract_backlinks()` in `auto_build_report.py` to compute real 12-month **`new_lost_monthly`** counts (`AS >= 6`, `baseline_month`, `baseline_count`, `new`, `lost`) directly from SEMrush `First seen` / `Last seen` columns.
- Added `_add_new_lost_ref_domains_chart()` in `backend/reporting/pptx_exporter.py` rendering the exact diverging stacked column chart (`New` positive indigo `#6366F1`, `Lost` negative coral `#F06E6E`, white centered labels) on **Slide 8 (`LINK AUTHORITY`)** for every future client deck.
- Added `tests/test_v517_new_lost_refdomains.py` (87 total tests passing) and bumped `/api/health` to `5.17.0`.

## v5.16.0 — Slide 4 Mobile Dual-Chart SEMrush Trend Template
- Upgraded Slide 4 (`ORGANIC TREND · MOBILE · LAST 24 MONTHS`) in `backend/reporting/pptx_exporter.py` to render the full-width dual SEMrush chart (`Estimated Traffic Trend` area on top + `Organic Keywords Trend` stacked bar on bottom + vertical purple `Baseline` / `Final` markers) whenever `mobile_trend` monthly series are provided.
- Strictly keeps the honest `NOT AVAILABLE` card when no mobile-only export is uploaded (never duplicates desktop traffic onto mobile).
- Added `tests/test_v516_slide4_mobile_dual.py` (85 total tests passing) and bumped `/api/health` to `5.16.0`.

## v5.15.0 — Canonical Google Slides Deck Naming Standard
- Added `format_deck_title(property_name)` in `backend/analytics/reporting_rules.py` enforcing **`Final SEO & AI Visibility Analysis - <Property Name>`** for every deck.
- Wired best-effort Drive title renaming (`PATCH /drive/v3/files/{id}`) and `suggested_deck_title` into `backend/integrations/google_slides_adapter.py` and `backend/api/server.py`.
- Documented the naming rule in `SLIDE_LAYOUT_RULES.md`, added `tests/test_v515_deck_title.py` (83 total tests passing), and bumped `/api/health` to `5.15.0`.

## v5.14.0 — Permanent Visual QA Standards & Automatic Slide Auto-Fit Engine
- Published `SLIDE_LAYOUT_RULES.md` documenting all Cogwheel visual, palette, wrapping, Slide 3/6/8/10 layout, footer date hygiene, and Vanity terminology standards for every future client project.
- Added `build_layout_autofit_requests()` in `backend/integrations/google_slides_adapter.py` and wired it into `apply_replacements_with_oauth_token()` so every future `Generate Slides` run automatically shortens `● NOT AVAILABLE` in narrow pills to `● N/A` and scales down overflowing single-line textboxes/numbers.
- Added `tests/test_v514_autofit.py` (82 total tests passing) and bumped `/api/health` to `5.14.0`.

## v5.13.0 — Automatic Semantic Badge Recoloring (`▲` / `▼` / `●`)
- Added `BADGE_PALETTE` and `build_badge_color_requests()` in `backend/integrations/google_slides_adapter.py` using the exact Cogwheel semantic pill palette (`▲ better`: `#E6F0DC` / `#2E6100`, `▼ worse`: `#F9E3D8` / `#A63A00`, `● within ±5%` / `Snapshot`: `#ECEBF2` / `#4A4656`).
- Wired automatic post-update badge recoloring into `apply_replacements_with_oauth_token()` so every future `Generate Slides` run automatically updates pill colors to match the real data direction.
- Aligned `backend/reporting/pptx_exporter.py` badge colors to the exact same palette.
- Added `tests/test_v513_badge_colors.py` (80 total tests passing) and bumped `/api/health` to `5.13.0`.

## v5.12.0 — Slide 3 Dual SEMrush Trend Chart with Baseline / Final Markers
- Upgraded `extract_overview_trend()` in `auto_build_report.py` to extract up to **24 monthly points** (`months`, `traffic_series`, `keywords_series`, `baseline_idx`, `final_idx`, and stacked `kw_buckets_series` when present).
- Upgraded Slide 3 in `backend/reporting/pptx_exporter.py` to render the **exact SEMrush dual-chart layout** inside a dashed lavender rounded frame: stacked **`Organic Keywords Trend`** column chart + **`Estimated Traffic Trend`** lavender area chart + two full-height Cogwheel purple vertical marker lines with rounded **`Baseline`** and **`Final`** pill badges.
- Added `tests/test_v512_slide3_dual_chart.py` (78 total tests passing) and bumped `/api/health` to `5.12.0`.

## v5.11.0 — Canonical Hospitality SEO & AI Reporting Rules Engine
- Added `backend/analytics/reporting_rules.py` encoding the December-to-December cycle, November 20 prompt update reference date, Mobile + Desktop combined traffic calculation, 3-competitor traffic summation, SoV highest gain/drop extremes, `"New"` labeling for absent SLR baselines, explicit pre-flight missing-slot checks, and mandatory `"Vanity URL"`/`"Vanity Link"` terminology sanitization (never `"Independent"`).
- Wired `reporting_rules` directly into `backend/reporting/sheet_exporter.py` (`INSTRUCTION FOR AI`, SLR `"New"` baseline labeling, `Highest SoV Gain` / `Highest SoV Drop` summary rows, Vanity sanitization).
- Exposed `GET /api/reporting-rules` in `backend/api/server.py` and bumped `/api/health` to `5.11.0`.
- Added `tests/test_v511_reporting_rules.py` (77 total tests passing).

## v5.10.0 — Full 7-Section Analysis Sheet Parity (`COPY_TO_AI` + `Raw_Data_Sources`)
- Upgraded `backend/reporting/sheet_exporter.py` to generate **all 7 sections** for every project matching the Hotel La Jolla reference Google Sheet 1:1 (`FINAL AT A GLANCE`, `ORGANIC TREND`, `KEYWORD PORTFOLIO` with `Total` + `Top 10` auto-SUMs, `TOP 10 US ORGANIC KEYWORDS` with `Q1–Q3` + rank delta formula, `AI VISIBILITY & SENTIMENT BY PLATFORM` with `Diff vs Comp` formula, `AI SHARE OF VOICE & COMPETITORS` with `Avg Pos` + `100%` SUM check, and `DATA SOURCES & MISSING ITEMS`).
- Updated `tests/test_v59_sheet_exporter.py`, `tests/test_api_v24.py`, `README.md`, `index.html`, and bumped `/api/health` to `5.10.0`.

## v5.9.0 — 1-Click `COPY_TO_AI` Analysis Sheet (`.xlsx`) Generator
- Added `backend/reporting/sheet_exporter.py` (`build_analysis_sheet_bytes(...)`) generating the 2-tab **`COPY_TO_AI` + `Raw_Data_Sources`** Excel workbook matching the reference `Final Analysis data` Google Sheet structure, with live formulas (`=C-B`, `=IFERROR`, `=SUM`, keyword position change formulas), Cogwheel purple headers, frozen panes, zero `#ERROR!` tokens, and zero fabricated metrics.
- Wired `POST /api/export-sheet` into `backend/api/server.py` and bumped `/api/health` to `5.9.0`.
- Added **`Download Analysis Sheet (.xlsx)`** button (`#downloadSheetBtn`) in `index.html` right next to `Download .pptx`, reusing per-file extraction (`POST /api/extract-file`).
- Added `tests/test_v59_sheet_exporter.py` (72 total tests passing) and updated `tests/test_api_v24.py`.

## v5.8.0 — 39-Deck Master Knowledge Base & SERP-Feature Reconciliation Formula
- Published `MASTER_KNOWLEDGE_BASE.md` and `data/master_corpus_report.json` from the complete read-only audit of **39 unique Google Slides presentations** (40 links submitted, 39/39 accessible, 100% independently verified).
- Upgraded `reconcile_keyword_buckets(..., serp_features=0)` and `audit_deck_calculations(...)` in `backend/analytics/report_calculator.py` to support SEMrush's `+ SERP features` keyword total formula (`Coachman #2`, `Embassy Suites Asheville #35`, `Homewood Suites Greenville #36`).
- Added `tests/test_v58_serp_features.py` (70 total tests passing) and bumped `/api/health` to `5.8.0`.

## v5.7.0 — Visibility Suite `.mhtml` Extraction, Full Multi-Source Dedup & Real Competitor SoV
- Added `extract_visibility_suite_html(...)` and `extract_visibility_suite_mhtml(...)` in `auto_build_report.py` parsing real **Visibility Suite** `.mhtml` single-file exports (AI Visibility `%`, Δ pts, rank, Share of Voice `%`, citation share, mentions, Prompt Wins, Reputation/Sentiment by platform You vs Comp, and full Competitor SoV table summing to 100%).
- Honestly flags empty React SPA `.html` shells (`empty_spa_shell: true`) and oversized image-only PDFs (e.g. 27 MB `visibility-overview-...pdf`) with actionable `.mhtml` guidance.
- Wired `vs_mhtml` slot through `/api/extract-file`, `/api/generate-slides`, `auto_build_report.py` `build_scoped_replacements(...)`, and `backend/reporting/pptx_exporter.py` (Slides 2, 9, 10, 12 with native Competitor SoV column chart, and Slide 15 A2).
- Updated `index.html` to accept `.mhtml`/`.mht`/`.html`, auto-deduplicate uploads (`name + size`), and fix `guessCategory()` for Search Performance, Technical Site Audit, Screaming Frog, and Visibility Suite exports.
- Added `tests/test_v57_visibility_mhtml.py` (68 total tests passing).

## v5.6.0 — Full 15-Slide Cogwheel-Parity `.pptx` Export with Native Editable Charts
- Upgraded `backend/reporting/pptx_exporter.py` from 6 slides to the **full 15-slide Cogwheel Final SEO & AI Visibility Analysis structure** matching all 8 trained reference decks (Cover, Final at a Glance with 8 KPI tiles + Biggest Gains / Below Target, Desktop Trend with native editable column chart, Mobile notice, Keyword Portfolio with bucket reconciliation + native column chart, Top 10 Keywords 10-column table, Secondary Keywords notice, Link Authority + Authority Score + Quality/Outreach tables, Comp Set Benchmark, AI Visibility with 4-platform Mentions/Cited Pages table, AI by Topic, AI Share of Voice, Work Completed timeline + table, Appendix A1 definitions, Appendix A2 data provenance).
- Reuses `report_calculator.py` (`format_delta_badge`, `reconcile_keyword_buckets`) enforcing strict `±5%` / `±2 pts` neutral badges, sign/direction lock, flat border styling (zero default drop shadows), and zero fabricated data.
- Updated `index.html` to pass `brand_line` into `.pptx` export and bumped `/api/health` to `5.6.0`.

## v5.5.0 — Reference Deck Training (8/10 Accessible), Dynamic Slide Resolver & Calculation Auditor
- Audited 10 provided reference presentations read-only (8 accessible, 2 permission denied: `1GRhQsBhZtxj44f3gWLqxK_RifYIeSnmVSYq_T42w8WA` and `1-ZDFy5ZiKSMRgLe1_zbsjbmC3WFqgy9orKuKo7VmIbM`); updated `REFERENCE_ANALYSIS.md` with exact slide-ID styles and every real calculation defect observed.
- Upgraded `backend/reporting/template_intelligence.py` with `standard_17_split_keywords`, `detect_slide_role(...)`, `resolve_slide_roles_from_texts(...)`, `extract_slide_texts_from_presentation_json(...)`, and `remap_scoped_ops_to_deck(...)` so scoped `Generate Slides` updates work on **both** `p1..p16` decks and custom random `h...` template IDs.
- Wired dynamic slide-ID remapping into `backend/integrations/google_slides_adapter.py` (for both OAuth 2.0 and Service Account paths).
- Added `backend/analytics/report_calculator.py` enforcing sign/direction lock, `±5%` / `±2 pts` neutral thresholds, keyword bucket reconciliation, work-completed triple matching, and `audit_deck_calculations(...)` catching every real defect found across the 8 decks.
- Added `POST /api/audit-calculations` in `backend/api/server.py` (bumped `/api/health` to `5.5.0`).
- Added `tests/test_reference_training_v55.py` (65 total tests passing).

## v5.4.0 — Collision-Free Slide-Scoped Engine, PDF AI/Authority Extraction & Complete Docs
- Added `build_scoped_replacements(...)` in `auto_build_report.py` emitting slide-scoped Google Slides API `pageObjectIds` ops so short numbers (e.g. `96`, `71`, `64`) never corrupt unrelated values such as `2,696` or Sentiment scores.
- Extended `extract_domain_overview_pdf(...)` to extract `authority_score`, `authority_label`, and per-platform AI mentions/cited pages (`ChatGPT`, `AI Overview`, `AI Mode`, `Gemini`) strictly from the SEMrush PDF.
- Added comprehensive cleanup of leftover Sheraton/Fort Worth dummy values across Slides 2–15 (`p2`–`p16`) including real bucket `%` deltas, Slide 4 mobile notice, Slide 7 Fort Worth keywords, Slide 8 link quality/outreach/authority, Slides 9–12 comp set/AI/SoV, Slide 13 work completed, and Slide 16 appendix methods.
- Added fuzzy Screaming Frog filename matching (`internal_all*.csv` / `intsernal_all*.csv`) across CLI, API, and UI.
- Updated `backend/integrations/google_slides_adapter.py` and `backend/api/server.py` to execute `pageObjectIds`-scoped `batchUpdate` requests.
- Refreshed `README.md`, `API_DOCUMENTATION.md`, and `BACKEND_DEPLOYMENT.md` to accurately reflect `v5.4.0`.
- Added `tests/test_zero_dummy_leaks_v54.py` (61 total tests passing).

## v5.3.0 — Direct `.pptx` Export, Vercel Python API, Per-File Extraction & Google OAuth 2.0
- Added `api/index.py` and updated `vercel.json` to run Python `@vercel/python` at `/api/*` alongside `@vercel/static` `index.html`.
- Added `POST /api/extract-file` to process each SEO export individually and avoid Vercel's 4.5 MB single-request limit.
- Added `backend/reporting/pptx_exporter.py` and `POST /api/export-pptx` (6-slide widescreen `.pptx` with real keyword buckets, 4-column Top Keywords table, flat cards, and zero Google auth required).
- Added Google OAuth 2.0 (`apply_replacements_with_oauth_token`, `GOOGLE_OAUTH_CLIENT_ID`, synchronous GSI preload, and automatic full-page redirect fallback when `window.open` is blocked).
- Added `tests/test_vercel_entrypoint.py` and `tests/test_pptx_and_oauth_v53.py`.

## v5.2.0 — Team-Wide Google Slides REST API Adapter & Generate Slides Button
- Added `backend/integrations/google_slides_adapter.py`: official Google Slides REST API v1 adapter using `GOOGLE_SERVICE_ACCOUNT_JSON` env var (no hardcoded secrets, honest `503` when unconfigured).
- Added `POST /api/generate-slides` in `backend/api/server.py` accepting `client`, `domain`, `brand`, `target_url`, and base64-encoded CSV/XLSX/PDF uploads processed through `auto_build_report.py`.
- Added live `Generate Slides` button in `index.html` wired to `${API_BASE_URL}/api/generate-slides`.
- Added `tests/test_gslides_adapter_v52.py` (54 total tests passing).

## v5.1.0 — Reusable One-Command Multi-File Auto Builder
- Added `auto_build_report.py`: automatically scans any client folder (`~/Downloads` or `--data-dir`) for SEMrush `overview-trend`, `organic.Positions`, `backlinks_refdomains`, GSC `Performance-on-Search`, Screaming Frog `internal_all.csv`, `Domain Overview.pdf`, and `Site Audit.pdf`, computes verified metrics (never fabricating missing revenue/comp set), populates any copied 15-slide Cogwheel deck via `--target-url`, and verifies with `verify_deck.py`.
- Added `tests/test_auto_build_v51.py` (52 total tests passing).

## v5.0.0 — Production-Ready End-to-End SEO Reporting Platform
- Finalized `v5.0.0` release across ingestion, analytics, intelligence, narrative, template profiles, SQLite persistence, PostgreSQL DDL, migration exporter, export service, HTTP API, and animated white SaaS UI.
- Bumped `/api/health` to `5.0.0` and sidebar release badge to `v5.0.0 / 51 automated tests passing`.

## v4.4.0 — Advanced Report Generation, Preview & Export Workflow
- Added `backend/reporting/export_service.py`: JSON, CSV summary, and HTML preview exports (with HTML escaping).
- Added `GET /api/templates` and `POST /api/report/export` to `backend/api/server.py`.
- Added `tests/test_export_v44.py` (51 total tests passing).

## v4.3.0 — Presentation Template Intelligence
- Added `backend/reporting/template_intelligence.py` defining `standard_16_final` and `compact_10_11` reusable deck blueprints.
- Added `tests/test_template_intelligence_v43.py` (50 total tests passing).

## v4.2.0 — Reporting Intelligence & Narrative Engine
- Added `backend/intelligence/narrative_engine.py` and `backend/intelligence/executive_summary.py`.
- Added `tests/test_narrative_v42.py` (49 total tests passing).

## v4.1.0 — Advanced SEO & AI Visibility Calculation Engine
- Added `backend/analytics/ai_visibility.py`: prompt-weighted AI visibility & percentage-point change (`final_pct - baseline_pct`).
- Added `backend/analytics/link_authority.py`: net domain growth & link authority summary reusing `metrics.compute_change`.
- Added `backend/analytics/keyword_intelligence.py`: keyword movement classifier (lower position = improvement; missing never treated as rank `0`).
- Added `tests/test_calculation_engine_v41.py` (47 total tests passing).

## v4.0.0 — Integrated Client API & Release Milestone
- Wired `GET /api/clients` and `POST /api/clients` into `backend/api/server.py` backed by `ClientService` and `SQLiteReportRepository`.
- Added `tests/test_api_clients_v40.py` (44 total tests passing).
- Bumped `/api/health` version to `4.0.0`.

## v3.8.0 — Migration Tooling & Production Readiness
- Added `backend/storage/sqlite_to_postgres.py`: read-only SQLite snapshot export with count reconciliation for safe PostgreSQL/Supabase migration.
- Added `tests/test_migration_v38.py` (43 total tests passing).
- Bumped `/api/health` version to `3.8.0`.

## v3.7.0 — Client Management Service
- Added `backend/clients/service.py`: `ClientService` backed by persistent `SQLiteReportRepository`.
- Added `tests/test_clients_v37.py` (42 total tests passing).

## v3.6.0 — Motion System & Toast Feedback
- Added `ANIMATION_SYSTEM.md` documenting motion tokens and reduced-motion rules.
- Added animated toast notification system (`#toastBox` / `showToast`) in `index.html`.

## v3.5.0 — Premium Animation & SVG Motion Upgrade
- Added staggered KPI entrance animations (`kpiRise`), live pulsing status indicator (`livePulse`), glowing drag-over state (`.drag-active`), and animated inline SVG SEO intelligence sparkline (`spark-line` draw + `float-slow`) in `index.html`.
- Zero external GIF/CDN dependencies; full `prefers-reduced-motion` support preserved.

## v3.4.0 — PostgreSQL Production Schema & Deployment Readiness
- Added `backend/storage/postgres_schema.sql`: PostgreSQL / Supabase DDL (`clients`, `reports`, `normalized_metrics`, `background_jobs`, indexes, FK constraints).
- Bumped `/api/health` version to `3.4.0` (41 total tests passing).

## v3.3.0 — AI SEO Intelligence, Opportunities & Recommendations
- Added `backend/intelligence/opportunity_engine.py`: deterministic opportunity & anomaly detection (`CTR_OPTIMIZATION`, `STRIKING_DISTANCE_KEYWORD`, `TRAFFIC_DECLINE_ANOMALY`, `BACKLINK_DROP`).
- Added `tests/test_intelligence_v33.py` (41 total tests passing).

## v3.2.0 — Advanced SEO Analytics & Historical Comparison
- Added `backend/analytics/seo_analytics.py`: `compute_ctr`, `compute_weighted_average_position`, and `compare_periods` using canonical `metrics.compute_change`.
- Added `tests/test_analytics_v32.py` (39 total tests passing).

## v3.1.0 — Persistent SQLite Storage & Multi-Client Isolation
- Added `backend/storage/sqlite_repository.py`: zero-dependency persistent repository (`clients` & `reports` tables, parameterized SQL, FK constraints, client-level isolation).
- Added `tests/test_persistence_v31.py` verifying persistence across restarts and strict cross-client isolation (36 total tests passing).
- Bumped `/api/health` version to `3.1.0`.

## v3.0.0 — Complete Release Baseline
- Consolidated all v2.0.0–v2.11.2 modules into the `v3.0.0` release baseline.
- Updated `README.md` and bumped `/api/health` version to `3.0.0`.
- Verified **35/35** automated tests passing (including 7-file E2E client acceptance test).

## v2.11.1 — Premium White UI & Advanced Motion System
- Transformed `index.html` to a clean white/light enterprise SaaS palette (`#FFFFFF`, `#F7F8FC`, `#F1F3F9`, `#182230`, `#64748B`, `#E6EAF0`, `#6558D3`, `#4385F5`, `#16A36A`, `#E9A23B`, `#DC5555`).
- Added reusable CSS motion tokens (`--transition-fast`, `--transition-normal`, `--transition-smooth`, `--transition-slow`) and smooth hover/focus/page transitions while preserving `prefers-reduced-motion`.
- Preserved all v2.11.0 backend functionality, uploader, and auto-updating SEO data checklist.

## v2.11.0 — End-to-End SEO Data Processing & Intelligence Engine
- Added `tests/test_e2e_v211.py`: full 7-file client acceptance test verifying real CSV/XLSX extraction, smart checklist (`5/5 required DONE`, `100%`), duplicate-safe merging, `POST /api/report`, and `GET /api/report/{report_id}`.
- Bumped API health version to `2.11.0` (35 total tests passing).

## v2.10.0 — Integrated Auto-Updating SEO Data Checklist
- Added **SEO DATA REQUIREMENTS & UPLOAD STATUS** checklist directly below the drag-and-drop uploader and above `Client Data (JSON)` in `index.html`.
- Automatically updates required/optional counts, progress bar, and per-item status (`MATCHED` / `MISSING` / `OPTIONAL`) whenever files are dropped, selected, or removed.

## v2.9.0 — SEO Report Data Requirements & Smart File Checklist
- Added `backend/ingestion/file_requirements.py`: central registry covering 5 required and 5 optional/conditional SEO file requirements across 9 categories, with `evaluate_checklist()`.
- Added `GET /api/requirements` to `backend/api/server.py` (bumped health version to `2.9.0`).
- Added `FILE_REQUIREMENTS.md` and `tests/test_v29_requirements.py` (34 total tests passing).

## v2.8.0 — Complete File Extraction & Ingestion Pipeline
- Added `backend/ingestion/excel_parser.py`: real multi-sheet `.xlsx` parser via `openpyxl` (`read_only=True, data_only=True`; reports legacy `.xls` as `UNSUPPORTED` without `xlrd`).
- Added `backend/ingestion/pdf_parser.py`: real PDF text parser via PyMuPDF (`fitz`) with page numbers and scanned-PDF detection (`REQUIRES_OCR`).
- Added `backend/ingestion/extraction_engine.py`: unified dispatcher across CSV, XLSX, PDF, JSON, and TXT with classification and column mapping.
- Updated `requirements.txt` with `openpyxl` and `PyMuPDF`.
- Added `tests/test_v28_extraction.py` with real in-memory XLSX/PDF fixtures (32 total tests passing).

## v2.7.0 — Multi-Source SEO Data Import & Automated JSON Builder
- Added `backend/ingestion/` package: `file_classifier.py`, `csv_parser.py`, `json_parser.py`, `text_parser.py`, `column_mapper.py`, and `data_merger.py` (prevents double-counting and flags conflicts).
- Added multi-file drag-and-drop uploader (`.csv`, `.xlsx`, `.xls`, `.pdf`, `.json`, `.txt`) to **New Report** in `index.html` with auto-category detection and instant `.json` loading.
- Added `tests/test_ingestion_v27.py` (29 total tests passing).

## v2.6.0 — End-to-End Integration & Storage Abstraction
- Added `backend/storage/repository.py` (`ReportRepository` protocol + `InMemoryReportRepository`) ready for PostgreSQL/Supabase swap.
- Added `API_DOCUMENTATION.md` with Mermaid architecture diagram and storage limitations.
- Bumped API health version to `2.6.0`.

## v2.5.0 — P0 Security Fixes & Backend API Hardening
- Fixed XSS escaping in `index.html` (`renderHistory()` and `validationList()`) using `escapeHtml()`.
- Replaced open CORS wildcard (`*`) in `backend/api/server.py` with explicit `ALLOWED_ORIGINS` allowlist.
- Added `GET /api/report/{report_id}` and `GET /api/jobs/{job_id}` endpoints backed by `REPORT_STORE` and `JOB_MANAGER`.
- Added `BACKEND_DEPLOYMENT.md` documenting start command, health check, and environment variables.
- Expanded API tests (25 total tests passing).

## v2.4.0 — Zero-Dependency Backend API Server & UI Integration Readiness
- Added `backend/api/server.py`: pure-Python HTTP API exposing `/api/health`, `/api/metrics/dictionary`, `/api/blueprint`, `/api/history`, `POST /api/validate`, and `POST /api/report` with CORS and upload size limits.
- Added `tests/test_api_v24.py` covering full API validation, `422` safety-gate blocking, `200` report generation, and history retrieval (24 total tests passing).

## v2.3.0 — Reference-Based Intelligence & Backend Enhancement
- Inspected all 8 reference presentations (6 accessible, 2 returning 403 Permission Denied) and documented findings in `REFERENCE_ANALYSIS.md`.
- Added `backend/metrics/metric_dictionary.py`: centralized 10-metric SEO & AI Visibility dictionary.
- Added `backend/reporting/report_blueprint.py`: configurable slide blueprint system supporting 10–16 slide variants.
- Added `backend/intelligence/insight_engine.py`: deterministic, evidence-backed insight generator.
- Added `backend/reporting/report_builder.py`: stable `schema_version: 2.3.0` report-ready JSON output builder.
- Added `tests/test_v23_modules.py` (22 total tests passing).

## v2.2.0 — Enterprise Backend Core Upgrade
- Added modular `backend/` architecture (`core/`, `processing/`, `integrations/`, `orchestration/`).
- Added SSRF-safe URL validation, upload filename sanitization, and secret redaction (`backend/core/security.py`).
- Added canonical metric alias normalization (`backend/processing/normalizer.py`).
- Added provider-independent `BaseProviderAdapter`, `MockSEOAdapter`, and `AdapterRegistry` (`backend/integrations/`).
- Added idempotent `JobManager`, `WorkflowState`, and `run_backend_pipeline()` (`backend/orchestration/`).
- Added `INTEGRATION_GUIDE.md` and `tests/test_backend_v22.py` (20 total tests passing).

## v2.1.0 — Advanced Data Intelligence & Source Verification
- Added `source_verifier.py`: compares reported metrics against authoritative source records (`VERIFIED`, `SOURCE_CONFLICT`, `MISSING_SOURCE`, `AI_UNVERIFIED`) and computes source coverage %.
- Added `ai_insight_validator.py`: enforces supporting metric citations and checks directional consistency between AI narratives and verified metric directions.
- Added `historical_validator.py`: detects duplicate historical periods and flags unusual period-over-period swings (`REQUIRES_REVIEW`) without auto-rejecting legitimate business changes.
- Added `tests/test_v21_modules.py` (16 total tests passing).

## v2.0.0 — Data Accuracy, Validation & Verification Engine
- Added `metrics.py`: single-source-of-truth calculation engine (null/div-by-zero safe, prevents `-0 pts` / `-0%`, computes work totals and SoV sums).
- Added `data_provenance.py`: source traceability ledger separating `VERIFIED DATA`, `CALCULATED DATA`, `UNVERIFIED DATA`, `AI-GENERATED INTERPRETATIONS`, and `MANUAL INPUT`.
- Added `data_validator.py`: multi-layer validation engine with `APPROVED_FOR_GENERATION` / `VALIDATION_FAILED` safety gate.
- Added `cross_slide_validator.py`: detects `$00`, `79.%`, `-0 pts`, contradictory badges (`▲ +0.9k(-12.2%)`), unreplaced placeholders, and Slide 14 headline-vs-table mismatches.
- Added `verify_deck.py`: read-only post-generation Google Slides verifier.
- Added `tests/` pytest suite (13 tests passing).
- Integrated pre-generation safety gate and post-generation verifier into `generate_report.py`.
