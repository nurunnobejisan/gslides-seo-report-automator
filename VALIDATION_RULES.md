# Validation Rules & Safety Gate

All reports pass through `metrics.py`, `data_validator.py`, `data_provenance.py`, `cross_slide_validator.py`, and `verify_deck.py`.

## Report States
- `APPROVED_FOR_GENERATION` — Zero CRITICAL failures; safe to generate.
- `VALIDATION_FAILED` — One or more CRITICAL failures; blocks live generation (exit code `2`).

## Key Rules
| ID | Severity | Condition |
| :--- | :--- | :--- |
| `META_*` | CRITICAL | Required metadata (`hotel_name`, `program_period`, `baseline_date`, `final_date`) must be non-empty. |
| `DATE_ORDER_CHECK` | CRITICAL | `baseline_date` must precede `final_date`. |
| `AI_WEEK_IDENTICAL` | CRITICAL | Baseline and Final AI weeks must differ for period comparisons. |
| `REVENUE_ZERO_PLACEHOLDER` | WARNING | Flags `baseline=0, final=0` revenue as likely missing data disguised as `$00`. |
| `SOV_SUM_*` | WARNING | Flags Share of Voice columns that deviate from `100.0%` by more than `±0.5%`. |
| `MISSING_REVENUE_ZERO_DOLLAR` | CRITICAL | Blocks `$00` on generated slides. |
| `CONTRADICTORY_DIRECTION_BADGE` | CRITICAL | Blocks mixed upward-arrow + negative percentage badges (e.g. `▲ +0.9k(-12.2%)`). |
| `WORK_TOTAL_HEADLINE_MISMATCH` | CRITICAL | Blocks Slide 14 (`p13`) when headline count does not equal table total. |
| `UNREPLACED_PLACEHOLDER` | CRITICAL | Blocks `EXAMPLE · DUMMY DATA`, `DUMMY DATA`, and placeholder prompt text. |
| `MALFORMED_PERCENTAGE` | WARNING | Flags trailing decimal percentages such as `79.%`. |
| `NEGATIVE_ZERO_PTS` | WARNING | Flags `-0 pts`. |
