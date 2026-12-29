import pytest
from data_provenance import ProvenanceLedger


def test_provenance_ledger_tracks_classes_and_counts():
    ledger = ProvenanceLedger()
    ledger.record(
        "organic_traffic_final",
        8300,
        original_source="SEMrush",
        source_reference="semrush_export_2026.csv",
        reporting_period="2026-12",
        verification_status="PASS",
        data_class="VERIFIED DATA",
    )
    ledger.record(
        "organic_traffic_pct",
        12.16,
        original_source="metrics.compute_change",
        data_class="CALCULATED DATA",
        calculation_method="((8300 - 7400) / 7400) * 100",
    )
    counts = ledger.summary_counts()
    assert counts["total"] == 2
    assert counts["verified"] == 1
    assert counts["calculated"] == 1
    assert counts["unverified"] == 0


def test_provenance_rejects_invalid_data_class():
    ledger = ProvenanceLedger()
    with pytest.raises(ValueError):
        ledger.record("x", 1, original_source="src", data_class="GUESS")
