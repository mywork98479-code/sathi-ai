from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.chart import BarChart, Reference
import pandas as pd

from .automation_engine import safe_workspace_path

MAX_EXCEL_BYTES = 15 * 1024 * 1024
MAX_EXCEL_ROWS = 50_000


def _load_dataframe(file_path: Path, sheet_name: str = "") -> tuple[pd.DataFrame, list[str]]:
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(file_path, nrows=MAX_EXCEL_ROWS), ["CSV"]
    xl = pd.ExcelFile(file_path)
    sheets = [str(s) for s in xl.sheet_names]
    chosen = sheet_name if sheet_name and sheet_name in sheets else sheets[0]
    df = pd.read_excel(xl, sheet_name=chosen, nrows=MAX_EXCEL_ROWS)
    return df, sheets


def save_uploaded_excel(raw_bytes: bytes, filename: str) -> dict[str, Any]:
    if len(raw_bytes) > MAX_EXCEL_BYTES:
        raise ValueError("Excel/CSV file exceeds 15 MB limit")
    ext = Path(filename).suffix.lower()
    if ext not in (".xlsx", ".xls", ".csv"):
        raise ValueError("Only .xlsx, .xls, or .csv files are supported")
    if ext == ".xlsx" and not raw_bytes.startswith(b"PK"):
        raise ValueError("Invalid .xlsx file content")
    safe_name = "".join(c if c.isalnum() or c in "-_." else "_" for c in Path(filename).name)
    target = safe_workspace_path(f"excel/{safe_name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw_bytes)
    return {"ok": True, "rel_path": f"excel/{safe_name}", "bytes": len(raw_bytes)}


def summarize_excel(rel_path: str, sheet_name: str = "") -> dict[str, Any]:
    target = safe_workspace_path(rel_path)
    df, sheets = _load_dataframe(target, sheet_name=sheet_name)
    missing = {str(k): int(v) for k, v in df.isna().sum().to_dict().items() if int(v) > 0}

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    totals = {str(c): round(float(df[c].sum()), 2) for c in numeric_cols[:8]}

    top_rows = df.head(3).fillna("").to_dict(orient="records")
    bottom_rows = df.tail(3).fillna("").to_dict(orient="records")

    totals_str = ", ".join(f"{k}: {v}" for k, v in totals.items()) or "none"
    missing_str = ", ".join(f"{k}: {v}" for k, v in missing.items()) or "none"
    natural_summary = (
        f"File '{target.name}' has {len(df)} rows and {len(df.columns)} columns "
        f"({', '.join(str(c) for c in df.columns[:6])}). "
        f"Numeric totals -> {totals_str}. Missing values -> {missing_str}."
    )

    return {
        "ok": True,
        "file": str(target),
        "sheets": sheets,
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "missing_values": missing,
        "numeric_totals": totals,
        "top_entries": top_rows,
        "bottom_entries": bottom_rows,
        "natural_summary": natural_summary,
    }


def create_pivot_and_chart(
    rel_path: str,
    index_col: str,
    values_col: str,
    out_rel_path: str = "excel/pivot_report.xlsx",
    sheet_name: str = "",
) -> dict[str, Any]:
    src = safe_workspace_path(rel_path)
    out = safe_workspace_path(out_rel_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    df, _ = _load_dataframe(src, sheet_name=sheet_name)
    df = df.dropna(subset=[index_col, values_col])
    pivot = pd.pivot_table(df, index=index_col, values=values_col, aggfunc="sum").reset_index()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "PivotSummary"
    ws.append([str(c) for c in pivot.columns])
    for row in pivot.itertuples(index=False):
        ws.append(list(row))

    if len(pivot) > 0:
        chart = BarChart()
        chart.title = f"{values_col} by {index_col}"
        data_ref = Reference(ws, min_col=2, min_row=1, max_row=len(pivot) + 1)
        cats_ref = Reference(ws, min_col=1, min_row=2, max_row=len(pivot) + 1)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, "D2")

    wb.save(out)
    return {
        "ok": True,
        "output_file": str(out),
        "groups": int(len(pivot)),
    }
