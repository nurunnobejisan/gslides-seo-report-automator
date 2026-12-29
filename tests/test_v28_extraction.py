import io

import fitz
import openpyxl

from backend.ingestion.extraction_engine import extract_file


def _make_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Traffic"
    ws.append(["Organic Traffic", "Referring Domains"])
    ws.append([7400, 186])
    ws.append([8300, 241])
    ws2 = wb.create_sheet("Summary")
    ws2.append(["AI Visibility"])
    ws2.append([79])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _make_pdf_bytes(text: str = "") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_extract_xlsx_multi_sheet():
    raw = _make_xlsx_bytes()
    res = extract_file(raw, "organic_traffic.xlsx")
    assert res["category"] == "Organic Traffic"
    assert res["parsed"]["status"] == "OK"
    assert res["parsed"]["sheet_count"] == 2
    mapped = {m["canonical_metric"] for m in res["column_mappings"] if m["canonical_metric"]}
    assert "organic_traffic" in mapped
    assert "referring_domains" in mapped
    assert "ai_visibility" in mapped


def test_extract_pdf_text_and_scanned_detection():
    text_pdf = _make_pdf_bytes("Organic Traffic: 8300\nAI Visibility: 79%")
    res_ok = extract_file(text_pdf, "ai_report.pdf")
    assert res_ok["parsed"]["status"] == "OK"
    assert res_ok["parsed"]["requires_ocr"] is False
    assert "8300" in res_ok["parsed"]["pages"][0]["text"]

    blank_pdf = _make_pdf_bytes("")
    res_ocr = extract_file(blank_pdf, "scanned_audit.pdf")
    assert res_ocr["parsed"]["status"] == "REQUIRES_OCR"
    assert res_ocr["parsed"]["requires_ocr"] is True


def test_extract_malformed_files_gracefully():
    bad_xlsx = extract_file(b"not-an-excel-file", "broken.xlsx")
    assert bad_xlsx["parsed"]["status"] == "FAILED"

    bad_pdf = extract_file(b"not-a-pdf-file", "broken.pdf")
    assert bad_pdf["parsed"]["status"] == "FAILED"

    legacy_xls = extract_file(b"fake", "old.xls")
    assert legacy_xls["parsed"]["status"] == "UNSUPPORTED"
