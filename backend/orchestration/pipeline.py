"""End-to-end backend pipeline (independent of external Google API execution)."""

from __future__ import annotations

from typing import Dict

from backend.orchestration.job_manager import JobManager
from backend.orchestration.workflow_state import WorkflowState
from data_validator import validate_report_data
from metrics import compute_change, sum_work_completed


def run_backend_pipeline(payload: Dict[str, object], job_manager: JobManager | None = None) -> Dict[str, object]:
    """Run RECEIVED -> VALIDATING -> ANALYZING -> REPORT_READY / REQUIRES_REVIEW."""
    jm = job_manager or JobManager()
    job = jm.create_or_get(payload)

    jm.transition(job.job_id, WorkflowState.VALIDATING, "Running multi-layer validation.")
    validation = validate_report_data(payload)

    if not validation["can_generate"]:
        jm.transition(job.job_id, WorkflowState.REQUIRES_REVIEW, "Critical validation errors found.")
        return {
            "job": jm.to_dict(job.job_id),
            "validation": validation,
            "report_ready": False,
        }

    jm.transition(job.job_id, WorkflowState.ANALYZING, "Computing canonical metrics.")
    kpi = payload.get("kpi_glance") if isinstance(payload.get("kpi_glance"), dict) else {}
    work = payload.get("work_completed") if isinstance(payload.get("work_completed"), dict) else {}

    computed = {
        "organic_revenue": compute_change(
            kpi.get("organic_revenue_baseline"), kpi.get("organic_revenue_final")
        ).__dict__,
        "organic_traffic": compute_change(
            kpi.get("organic_traffic_baseline"), kpi.get("organic_traffic_final")
        ).__dict__,
        "work_completed_total": sum_work_completed(work),
    }

    jm.transition(job.job_id, WorkflowState.REPORT_READY, "Report-ready JSON payload built.")
    return {
        "job": jm.to_dict(job.job_id),
        "validation": validation,
        "computed_metrics": computed,
        "report_ready": True,
    }
