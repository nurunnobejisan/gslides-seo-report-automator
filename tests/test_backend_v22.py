import pytest

from backend.core.exceptions import AdapterNotFoundError, SecurityError
from backend.core.security import redact_secrets, validate_external_url, validate_upload_filename
from backend.integrations.base_adapter import AdapterConfig, MockSEOAdapter
from backend.integrations.registry import AdapterRegistry
from backend.orchestration.job_manager import JobManager
from backend.orchestration.pipeline import run_backend_pipeline
from backend.processing.normalizer import canonicalize_metric_name


def test_security_ssrf_and_filename_and_redaction():
    assert validate_external_url("https://example.com/report") == "https://example.com/report"
    with pytest.raises(SecurityError):
        validate_external_url("http://127.0.0.1/admin")
    with pytest.raises(SecurityError):
        validate_external_url("file:///etc/passwd")

    assert validate_upload_filename("../data/client.csv", (".csv", ".xlsx")) == "client.csv"
    with pytest.raises(SecurityError):
        validate_upload_filename("malware.exe", (".csv", ".xlsx"))

    assert "[REDACTED]" in redact_secrets("api_key=sk_live_123456")


def test_normalizer_aliases():
    assert canonicalize_metric_name("Est. Organic Traffic") == "organic_traffic"
    assert canonicalize_metric_name("Referring Domains") == "referring_domains"
    assert canonicalize_metric_name("Unknown Custom Metric") is None


def test_adapter_registry_mock():
    reg = AdapterRegistry()
    reg.register("mock_seo", MockSEOAdapter(AdapterConfig(provider_name="mock_seo")))
    assert reg.list_adapters() == ["mock_seo"]
    out = reg.get("mock_seo").fetch_metrics({"domain": "example.com"})
    assert out["mode"] == "mock"
    with pytest.raises(AdapterNotFoundError):
        reg.get("missing")


def test_pipeline_idempotent_and_validation_gate():
    jm = JobManager()
    good_payload = {
        "meta": {
            "hotel_name": "Grand Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-01-05",
            "ai_final_week": "2026-12-21",
        },
        "kpi_glance": {
            "organic_revenue_baseline": 38100,
            "organic_revenue_final": 44200,
            "organic_traffic_baseline": 7400,
            "organic_traffic_final": 8300,
        },
        "work_completed": {"pages": 10, "links": 5},
    }
    res1 = run_backend_pipeline(good_payload, job_manager=jm)
    res2 = run_backend_pipeline(good_payload, job_manager=jm)
    assert res1["report_ready"] is True
    assert res1["job"]["state"] == "REPORT_READY"
    assert res1["job"]["job_id"] == res2["job"]["job_id"]  # idempotent
    assert res1["computed_metrics"]["organic_traffic"]["pct_change"] == 12.16
    assert res1["computed_metrics"]["work_completed_total"] == 15

    bad_payload = {
        "meta": {
            "hotel_name": "Bad Hotel",
            "program_period": "2026-01-01 to 2026-12-31",
            "baseline_date": "2026-01-01",
            "final_date": "2026-12-31",
            "ai_baseline_week": "2026-09-07",
            "ai_final_week": "2026-09-07",
        }
    }
    res_bad = run_backend_pipeline(bad_payload, job_manager=jm)
    assert res_bad["report_ready"] is False
    assert res_bad["job"]["state"] == "REQUIRES_REVIEW"
