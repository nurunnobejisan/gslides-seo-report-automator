import json

from backend.ingestion.column_mapper import map_columns
from backend.ingestion.csv_parser import parse_csv_bytes
from backend.ingestion.data_merger import merge_metric_records
from backend.ingestion.file_classifier import classify_file
from backend.ingestion.json_parser import parse_json_bytes
from backend.ingestion.text_parser import parse_text_bytes


def test_file_classifier():
    assert classify_file("organic-traffic-2026.csv") == "Organic Traffic"
    assert classify_file("backlinks_export.xlsx") == "Backlink Analysis"
    assert classify_file("ai_visibility_report.pdf") == "AI Visibility"
    assert classify_file("random_notes.txt") == "Other"


def test_csv_parser_and_column_mapper():
    raw = b"Organic Traffic,Referring Domains,Custom Note\n7400,186,ok\n8300,241,good\n"
    parsed = parse_csv_bytes(raw, "organic_traffic.csv")
    assert parsed["row_count"] == 2
    assert parsed["headers"] == ["Organic Traffic", "Referring Domains", "Custom Note"]

    mappings = map_columns(parsed["headers"])
    assert mappings[0]["canonical_metric"] == "organic_traffic"
    assert mappings[1]["canonical_metric"] == "referring_domains"
    assert mappings[2]["needs_review"] is True


def test_json_and_text_parsers():
    raw_json = json.dumps({"meta": {"hotel_name": "H"}, "extra_field": 123}).encode("utf-8")
    j = parse_json_bytes(raw_json, "client.json")
    assert j["is_client_schema"] is True
    assert j["unknown_fields"] == ["extra_field"]

    raw_txt = b"Organic Traffic: 8300\nReferring Domains = 241\nnot a metric line\n"
    t = parse_text_bytes(raw_txt, "summary.txt")
    assert len(t["extracted_pairs"]) == 2


def test_data_merger_prevents_double_counting_and_flags_conflicts():
    records = [
        {"metric": "organic_traffic", "period": "2026-01", "value": 10000, "source": "a.csv"},
        {"metric": "organic_traffic", "period": "2026-01", "value": 10000, "source": "b.csv"},
        {"metric": "organic_traffic", "period": "2026-02", "value": 11000, "source": "a.csv"},
        {"metric": "organic_traffic", "period": "2026-02", "value": 12500, "source": "b.csv"},
    ]
    res = merge_metric_records(records)
    assert res["merged_count"] == 2
    assert len(res["duplicates"]) == 1
    assert res["has_conflicts"] is True
    assert len(res["conflicts"]) == 1
