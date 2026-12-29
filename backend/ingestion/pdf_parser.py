"""PDF text parser using PyMuPDF (fitz) with scanned-PDF / OCR-required detection."""

from __future__ import annotations

from typing import Any, Dict, List


def parse_pdf_bytes(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract text per page from a PDF and flag image-only/scanned documents."""
    try:
        import fitz
    except ImportError:
        return {
            "filename": filename,
            "format": "pdf",
            "status": "UNSUPPORTED",
            "error": "PyMuPDF (fitz) is not installed.",
            "pages": [],
        }

    try:
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        return {
            "filename": filename,
            "format": "pdf",
            "status": "FAILED",
            "error": f"Unable to read PDF: {exc}",
            "pages": [],
        }

    pages: List[Dict[str, Any]] = []
    total_chars = 0
    try:
        for idx, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            total_chars += len(text)
            pages.append({"page": idx, "char_count": len(text), "text": text})
    finally:
        doc.close()

    is_scanned = len(pages) > 0 and total_chars == 0
    return {
        "filename": filename,
        "format": "pdf",
        "status": "REQUIRES_OCR" if is_scanned else "OK",
        "page_count": len(pages),
        "total_chars": total_chars,
        "requires_ocr": is_scanned,
        "pages": pages,
    }
