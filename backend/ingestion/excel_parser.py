"""Excel (.xlsx) parser using openpyxl in read-only, data-only mode (no formula/macro execution)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List


def parse_excel_bytes(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract sheets, headers, and rows from an .xlsx workbook."""
    ext = Path(filename or "").suffix.lower()
    if ext == ".xls":
        return {
            "filename": filename,
            "format": "xls",
            "status": "UNSUPPORTED",
            "error": "Legacy .xls format requires optional dependency 'xlrd'. Convert to .xlsx.",
            "sheets": [],
        }

    try:
        import openpyxl
    except ImportError:
        return {
            "filename": filename,
            "format": "xlsx",
            "status": "UNSUPPORTED",
            "error": "openpyxl is not installed.",
            "sheets": [],
        }

    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
    except Exception as exc:
        return {
            "filename": filename,
            "format": "xlsx",
            "status": "FAILED",
            "error": f"Unable to open workbook: {exc}",
            "sheets": [],
        }

    sheets_out: List[Dict[str, Any]] = []
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_raw = [
                list(row)
                for row in ws.iter_rows(values_only=True)
                if any(cell is not None and str(cell).strip() != "" for cell in row)
            ]
            if not rows_raw:
                sheets_out.append({"sheet": sheet_name, "headers": [], "row_count": 0, "rows": []})
                continue

            headers = [str(c).strip() if c is not None else f"col_{i}" for i, c in enumerate(rows_raw[0])]
            dict_rows = [
                {headers[i]: (row[i] if i < len(row) else None) for i in range(len(headers))}
                for row in rows_raw[1:]
            ]
            sheets_out.append(
                {
                    "sheet": sheet_name,
                    "headers": headers,
                    "row_count": len(dict_rows),
                    "rows": dict_rows,
                }
            )
    finally:
        wb.close()

    return {
        "filename": filename,
        "format": "xlsx",
        "status": "OK",
        "sheet_count": len(sheets_out),
        "sheets": sheets_out,
    }
