# Visual QA & Slide Layout Standards (`v5.14.0`)

Permanent formatting and layout standards automatically enforced on **every future client deck** by `backend/integrations/google_slides_adapter.py`, `backend/reporting/pptx_exporter.py`, and `backend/reporting/sheet_exporter.py`.

## 1. Exact Cogwheel Semantic Badge Palette
| State | Symbol | Background | Text |
| :--- | :--- | :--- | :--- |
| Better (`> +5%` / `> +2 pts AI`) | `▲` | `#E6F0DC` | `#2E6100` |
| Worse (`< −5%` / `< −2 pts AI`) | `▼` | `#F9E3D8` | `#A63A00` |
| Neutral (`±5%` / `±2 pts AI` / `Snapshot` / `N/A`) | `●` | `#ECEBF2` | `#4A4656` |

> Never leave template pill colors unchanged after updating text — `build_badge_color_requests()` automatically recolors every `▲` / `▼` / `●` pill post-update.

## 2. Pill & Narrow Textbox Auto-Fit Rules
- Narrow badge pills (`width < 105 pt`, `len >= 10`) auto-scale to **`10 pt`**.
- `● NOT AVAILABLE` inside narrow pills (`width < 125 pt`) is automatically shortened to **`● N/A`** (`11 pt`) to prevent 2-line overflow.
- Single-line textboxes whose estimated rendered width exceeds `1.12 × box_width` are automatically stepped down cleanly (`build_layout_autofit_requests()`) so numbers (`2,696`, `424`, `28 / 100`) and `N/A` never wrap vertically or overlap neighboring text.

## 3. Slide-Specific Gold Standards
- **Slide 3 (`ORGANIC TREND · DESKTOP`):** Dashed lavender frame enclosing dual SEMrush charts (`Organic Keywords Trend` stacked bar + `Estimated Traffic Trend` area) with full-height purple **`Baseline`** and **`Final`** marker pills; right summary rail with `WHAT THE DATA SHOWS`, Traffic / Brand / Non-brand pills, auto-computed largest single-month swing, and `WHAT DOES THE DATA MEAN`.
- **Slide 6 (`YOUR TRACKED KEYWORDS`):** Max 2-line **`20 pt`** headline well above table; **`10 pt`** table rows; compact single-line `Change` labels (`▲ +N`, `▼ −N`, `● Flat`, `New`); exact landing page paths; absent baselines labeled **`"New"`**.
- **Slide 8 (`LINK AUTHORITY`):** Single-line Referring Domains (`2,696`), neutral `● Snapshot` pills when no baseline exists, right-aligned `N/A` in `FROM OUR OUTREACH`, concise `Outreach log: NOT AVAILABLE` above `Full list →`.
- **Slide 10 (`AI VISIBILITY`):** Single-line `Baseline`, `Reputation`, and `Brand mentions` values; real Visibility Suite date range in footer (never leftover template dates).
- **Footer Date Hygiene:** Always overwrite leftover template dates (`Oct 13, 2025`, `Oct 12, 2026`, etc.) across Slides 6, 9, 10, 11, and 12 with the verified reporting window.

## 4. Reporting & Terminology Standards
- **Default Master Google Slides Template URL:** `https://docs.google.com/presentation/d/1lq1mlpHC79rPtwcV5jxah7D25tc3425I5RP4306TAM0/edit?usp=sharing`
- **Canonical Google Slides File Title:** Always rename every copied deck from `"Copy of ... (dummy data) ..."` to:
  ```text
  Final SEO & AI Visibility Analysis - <Property Name>
  ```
  (e.g., `Final SEO & AI Visibility Analysis - Renaissance Birmingham Ross Bridge Golf Resort & Spa`) via `format_deck_title()`.
- Canonical rules live in `backend/analytics/reporting_rules.py` (`GET /api/reporting-rules`).
- Reporting cycle: **December-to-December** (or 3-month quarterly: month 1 Baseline vs. month 3 Final).
- Prompt update reference date: **November 20**.
- Always use **`Vanity URL` / `Vanity Link`** — never `"Independent"` next to a property URL/link.
