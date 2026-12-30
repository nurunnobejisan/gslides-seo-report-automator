# Reference Presentations Analysis (`v5.5.0`)

## Accessibility Summary
- **Total reference presentations provided:** 10
- **Successfully inspected (read-only):** 8
- **Inaccessible (permission denied for `jisanjomadder@gmail.com`):** 2

| # | Presentation | ID | Slides | Slide ID Style | Status |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | The Alexandrian Old Town Alexandria | `1knUwbGVKqeB6qwkEeqa89pcB6x33kkAhcunJ6U7C8J4` | 17 | `p1..p16` + 3 custom | Accessible |
| 2 | Hotel La Jolla (vanity) | `18qWHnIFPjsqUD3B7uoCwzuhBkULTKJ_HPK0p5JZgiCE` | 16 | `p1..p16` + 2 custom | Accessible |
| 3 | Renaissance Birmingham Ross Bridge | `1MAyGdsuW52L8e50gMiik7JrtYlr_432N_mmP9bX3zCQ` | 16 | Random `h2758764...` | Accessible |
| 4 | Presentation #4 | `1GRhQsBhZtxj44f3gWLqxK_RifYIeSnmVSYq_T42w8WA` | — | — | **Permission Denied** |
| 5 | The Nines Hotel Portland | `1B4Eklvn2kPy6fbjrXCs-VXNo2F8AtC6ErsQYKM2fTZE` | 17 | Random `h70bf227...` | Accessible |
| 6 | Presentation #6 | `1-ZDFy5ZiKSMRgLe1_zbsjbmC3WFqgy9orKuKo7VmIbM` | — | — | **Permission Denied** |
| 7 | Hotel Fauchère | `1TB7bCErKSGlP0mvieEZF6vWDAjE5yBRi-ORS5-R2U_s` | 17 | Random `h5c70d80...` | Accessible |
| 8 | Example (dummy data) Sheraton Fort Worth | `1lq1mlpHC79rPtwcV5jxah7D25tc3425I5RP4306TAM0` | 16 | `p1..p16` + 1 custom | Accessible |
| 9 | Moxy Denver Cherry Creek | `1CIzJGI7TOZwe3cmLWWmUrasEtjTDTylG90wyI0q5KVQ` | 16 | Random `h2068c1a...` | Accessible |
| 10 | OLD BASELINE (dummy data) Sheraton | `1kVWqcJLwxsPbpk6oSXebqrK1vtASkW0HRldZsD1ShUE` | 16 | `p1..p16` + `ob_rules` | Accessible |

## Structural Findings
- **3 canonical variants:** 16-slide Standard Final, 17-slide Split Tracked Keywords (when >10 tracked keywords span 2 slides: Alexandrian, Hotel Fauchère, The Nines), and compact 10–11 slide decks.
- **4 of 8 accessible decks use non-`p1..p16` random slide IDs** (`h2758764...`, `h70bf227...`, `h5c70d80...`, `h2068c1a...`). `backend/reporting/template_intelligence.py` (`resolve_slide_roles_from_texts` + `remap_scoped_ops_to_deck`) resolves slide IDs dynamically from slide kickers so `Generate Slides` works on **every** template variant.

## Real Calculation Defects Caught Across the 8 Accessible Decks
| Deck | Real Defect Observed | Guard Added in `report_calculator.py` |
| :--- | :--- | :--- |
| The Alexandrian | `$00` typo (`3×`), AI SoV sums to `98.0%` | `ZERO_DOLLAR_TYPO`, `SOV_SUM_DRIFT` |
| Hotel La Jolla (vanity) | Traffic Cost `$13.1K → $5.9K` labeled `▲ +$7.2K (+55%)`; ref domains `13 → 225` vs `29 → 214 (+638%)`; Work Completed `rows=465, headline=465, table=405` | `SIGN_DIRECTION_CONFLICT`, `WORK_COMPLETED_MISMATCH` |
| Ross Bridge | Work Completed `rows=574, table=574, headline=571`; Top 10 `606` vs `605`; `48%` vs `48.24%` precision drift | `WORK_COMPLETED_MISMATCH`, `CROSS_SLIDE_TOP10_MISMATCH` |
| The Nines | Top 10 baseline `1,167` vs `427+741=1,168`; `▼ -4%` within `±5%` neutral band; S10 rank `1st` vs S13 `3rd` | `NEUTRAL_THRESHOLD_VIOLATION`, `reconcile_keyword_buckets` |
| Hotel Fauchère | `▼ -3%` on Rank `#4–10` (`75 → 73`, `−2.7%`) violates `±5% = ●` rule | `NEUTRAL_THRESHOLD_VIOLATION` |
| Moxy Denver | Slide 2 Ranking keywords `484` vs Slide 5 sum `479`; Baseline `389` vs `359`; `▼ -3%` within `±5%`; SoV Final `99.0%` | `CROSS_SLIDE_TOTAL_KW_MISMATCH`, `NEUTRAL_THRESHOLD_VIOLATION` |
| Both Sheraton templates | Unreplaced `[insert of VERY short analysis...]` (`3×`) | `UNREPLACED_PLACEHOLDER` |

*(Bucket sums `b1_3 + b4_10 + b11_20 + b21_100 == Slide 5 total` passed on all 8/8 accessible decks.)*
