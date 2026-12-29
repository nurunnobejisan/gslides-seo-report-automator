"""Multi-layer data validation engine for SEO & AI Visibility report inputs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, List, Optional

from metrics import check_share_of_voice_totals, compute_change, sum_work_completed


@dataclass(frozen=True)
class ValidationResult:
    validation_id: str
    field: str
    source_location: str
    expected: str
    actual: str
    severity: str  # "CRITICAL", "WARNING", "INFO"
    status: str    # "PASS", "WARNING", "FAIL", "NOT_VERIFIED", "REQUIRES_REVIEW"
    explanation: str
    recommended_fix: str


def _parse_date(date_str: object) -> Optional[datetime]:
    if not isinstance(date_str, str) or not date_str.strip():
        return None
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None


def validate_report_data(data: Dict[str, object]) -> Dict[str, object]:
    """Run all validation layers and determine report generation safety state.

    States:
      - APPROVED_FOR_GENERATION: Zero CRITICAL failures.
      - VALIDATION_FAILED: One or more CRITICAL failures block final generation.
      - DRAFT: Input missing required core metadata.
    """
    results: List[ValidationResult] = []
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    kpi = data.get("kpi_glance") if isinstance(data.get("kpi_glance"), dict) else {}
    sov = data.get("ai_share_of_voice") if isinstance(data.get("ai_share_of_voice"), list) else []
    work = data.get("work_completed") if isinstance(data.get("work_completed"), dict) else {}

    # 1. Required metadata validation
    for required_key in ("hotel_name", "program_period", "baseline_date", "final_date"):
        val = meta.get(required_key)
        if not val or not str(val).strip():
            results.append(
                ValidationResult(
                    validation_id=f"META_{required_key.upper()}",
                    field=f"meta.{required_key}",
                    source_location="client_data.json",
                    expected="Non-empty string",
                    actual=repr(val),
                    severity="CRITICAL",
                    status="FAIL",
                    explanation=f"Required metadata field 'meta.{required_key}' is missing.",
                    recommended_fix=f"Provide verified value for meta.{required_key}.",
                )
            )
        else:
            results.append(
                ValidationResult(
                    validation_id=f"META_{required_key.upper()}",
                    field=f"meta.{required_key}",
                    source_location="client_data.json",
                    expected="Non-empty string",
                    actual=str(val),
                    severity="INFO",
                    status="PASS",
                    explanation=f"Field meta.{required_key} is present.",
                    recommended_fix="None.",
                )
            )

    # 2. Reporting period & date comparison validation
    b_dt = _parse_date(meta.get("baseline_date"))
    f_dt = _parse_date(meta.get("final_date"))
    if b_dt and f_dt and b_dt >= f_dt:
        results.append(
            ValidationResult(
                validation_id="DATE_ORDER_CHECK",
                field="meta.baseline_date / meta.final_date",
                source_location="client_data.json",
                expected="baseline_date < final_date",
                actual=f"{meta.get('baseline_date')} >= {meta.get('final_date')}",
                severity="CRITICAL",
                status="FAIL",
                explanation="Baseline date must precede Final date.",
                recommended_fix="Correct baseline_date or final_date from authoritative source records.",
            )
        )

    ai_b = str(meta.get("ai_baseline_week") or "").strip()
    ai_f = str(meta.get("ai_final_week") or "").strip()
    if ai_b and ai_f and ai_b.lower() == ai_f.lower():
        results.append(
            ValidationResult(
                validation_id="AI_WEEK_IDENTICAL",
                field="meta.ai_baseline_week / meta.ai_final_week",
                source_location="Slide 16 (Appendix A2)",
                expected="Distinct baseline and final AI weeks",
                actual=f"Both are '{ai_b}'",
                severity="CRITICAL",
                status="FAIL",
                explanation="Identical baseline and final AI weeks invalidate period-over-period comparison.",
                recommended_fix="Verify actual Visibility Suite baseline week or label as single-snapshot only.",
            )
        )

    # 3. Missing-as-zero check for organic revenue
    rev_b = kpi.get("organic_revenue_baseline")
    rev_f = kpi.get("organic_revenue_final")
    if rev_b == 0 and rev_f == 0:
        results.append(
            ValidationResult(
                validation_id="REVENUE_ZERO_PLACEHOLDER",
                field="kpi_glance.organic_revenue_*",
                source_location="Slide 2 (KPI Glance)",
                expected="Verified non-zero revenue or null (NOT AVAILABLE)",
                actual="baseline=0, final=0",
                severity="WARNING",
                status="REQUIRES_REVIEW",
                explanation="Both baseline and final organic revenue are 0; this often indicates missing data disguised as $00.",
                recommended_fix="Set missing revenue to null and mark tile as NOT AVAILABLE or remove it.",
            )
        )

    # 4. KPI numeric change validation (division by zero / missing)
    for prefix in ("organic_traffic", "ranking_keywords", "top10_keywords", "referring_domains", "backlinks"):
        m = compute_change(kpi.get(f"{prefix}_baseline"), kpi.get(f"{prefix}_final"))
        if m.status == "DIVISION_BY_ZERO":
            results.append(
                ValidationResult(
                    validation_id=f"KPI_DIV0_{prefix.upper()}",
                    field=f"kpi_glance.{prefix}",
                    source_location="Slide 2 (KPI Glance)",
                    expected="Non-zero baseline for percentage calculation",
                    actual=f"baseline={m.baseline}, final={m.final}",
                    severity="WARNING",
                    status="WARNING",
                    explanation=f"Cannot compute percentage change for {prefix} when baseline is 0.",
                    recommended_fix="Display absolute change only or verify baseline value.",
                )
            )

    # 5. Share of Voice column sum validation
    if sov:
        sov_check = check_share_of_voice_totals(sov)
        for col in ("baseline", "final"):
            ok = sov_check[f"{col}_ok"]
            val = sov_check[f"{col}_sum"]
            if not ok:
                results.append(
                    ValidationResult(
                        validation_id=f"SOV_SUM_{col.upper()}",
                        field=f"ai_share_of_voice.{col}_pct",
                        source_location="Slide 13 (AI Share of Voice)",
                        expected="≈ 100.0% (±0.5%)",
                        actual=f"{val}%",
                        severity="WARNING",
                        status="REQUIRES_REVIEW",
                        explanation=f"AI Share of Voice {col} column totals {val}%, not 100%. Check rounding or missing competitors.",
                        recommended_fix="Verify source Visibility Suite shares before publishing.",
                    )
                )

    # 6. Work completed total check
    if work:
        total = sum_work_completed(work)
        results.append(
            ValidationResult(
                validation_id="WORK_TOTAL_COMPUTED",
                field="work_completed",
                source_location="Slide 14 (Work Completed)",
                expected="Calculated sum from detail rows",
                actual=str(total),
                severity="INFO",
                status="PASS",
                explanation=f"Computed exact optimization total: {total}.",
                recommended_fix="Ensure slide headline matches this exact computed total.",
            )
        )

    critical_failures = sum(1 for r in results if r.severity == "CRITICAL" and r.status == "FAIL")
    warnings = sum(1 for r in results if r.status in ("WARNING", "REQUIRES_REVIEW"))
    passed = sum(1 for r in results if r.status == "PASS")

    state = "VALIDATION_FAILED" if critical_failures > 0 else "APPROVED_FOR_GENERATION"

    return {
        "state": state,
        "can_generate": critical_failures == 0,
        "summary": {
            "total_checks": len(results),
            "passed": passed,
            "warnings": warnings,
            "critical_failures": critical_failures,
        },
        "results": [asdict(r) for r in results],
    }
