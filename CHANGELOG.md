# Changelog

## v2.0.0 — Data Accuracy, Validation & Verification Engine
- Added `metrics.py`: single-source-of-truth calculation engine (null/div-by-zero safe, prevents `-0 pts` / `-0%`, computes work totals and SoV sums).
- Added `data_provenance.py`: source traceability ledger separating `VERIFIED DATA`, `CALCULATED DATA`, `UNVERIFIED DATA`, `AI-GENERATED INTERPRETATIONS`, and `MANUAL INPUT`.
- Added `data_validator.py`: multi-layer validation engine with `APPROVED_FOR_GENERATION` / `VALIDATION_FAILED` safety gate.
- Added `cross_slide_validator.py`: detects `$00`, `79.%`, `-0 pts`, contradictory badges (`▲ +0.9k(-12.2%)`), unreplaced placeholders, and Slide 14 headline-vs-table mismatches.
- Added `verify_deck.py`: read-only post-generation Google Slides verifier.
- Added `tests/` pytest suite (13 tests passing).
- Integrated pre-generation safety gate and post-generation verifier into `generate_report.py`.
