from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.chart import BarChart, Reference
import pandas as pd

from .automation_engine import safe_workspace_path


def _load_dataframe(file_path: Path) -> pd.DataFrame:
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    return pd.read_excel(file_path)


def summarize_excel(rel_path: str) -> dict[str, Any]:
    target = safe_workspace_path(rel_path)
    df = _load_dataframe(target)
    missing = {str(k): int(v) for k, v in df.isna().sum().to_dict().items() if int(v) > 0}

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    totals = {str(c): round(float(df[c].sum()), 2) for c in numeric_cols[:8]}

    top_rows = df.head(3).fillna("").to_dict(orient="records")
    bottom_rows = df.tail(3).fillna("").to_dict(orient="records")

    return {
        "ok": True,
        "file": str(target),
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "missing_values": missing,
        "numeric_totals": totals,
        "top_entries": top_rows,
        "bottom_entries": bottom_rows,
    }


def create_pivot_and_chart(
    rel_path: str,
    index_col: str,
    values_col: str,
    out_rel_path: str = "excel/pivot_report.xlsx",
) -> dict[str, Any]:
    src = safe_workspace_path(rel_path)
    out = safe_workspace_path(out_rel_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    df = _load_dataframe(src).dropna(subset=[index_col, values_col])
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
