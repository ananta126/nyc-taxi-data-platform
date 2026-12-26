"""Generate Excel, CSV, and JSON profiling reports."""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from openpyxl import Workbook

from datasentry.profiler import ProfilingResult

logger = logging.getLogger(__name__)


def generate_reports(
    result: ProfilingResult,
    output_dir: str | Path,
    formats: Iterable[str] | None = None,
) -> dict[str, Path]:
    """Write report artifacts and return paths keyed by format name."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = _report_stem(result.source_path)
    requested = {f.lower() for f in (formats or ("json", "csv", "excel"))}
    paths: dict[str, Path] = {}

    if "json" in requested:
        json_path = out / f"{stem}_profile.json"
        json_path.write_text(json.dumps(result.to_dict(), indent=2, default=str), encoding="utf-8")
        paths["json"] = json_path

    if "csv" in requested:
        csv_path = out / f"{stem}_columns.csv"
        _write_columns_csv(result, csv_path)
        paths["csv"] = csv_path

    if "excel" in requested:
        xlsx_path = out / f"{stem}_profile.xlsx"
        _write_excel_report(result, xlsx_path)
        paths["excel"] = xlsx_path

    logger.info("Reports written to %s", out)
    return paths


def _report_stem(source_path: str) -> str:
    base = Path(source_path).stem
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{base}_{stamp}"


def _write_columns_csv(result: ProfilingResult, path: Path) -> None:
    fieldnames = [
        "name",
        "duckdb_type",
        "null_count",
        "null_pct",
        "distinct_count",
        "min_value",
        "max_value",
        "mean",
        "stddev",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for col in result.columns:
            writer.writerow({key: getattr(col, key) for key in fieldnames})


def _write_excel_report(result: ProfilingResult, path: Path) -> None:
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["Metric", "Value"])
    summary.append(["Source path", result.source_path])
    summary.append(["Row count", result.schema.row_count])
    summary.append(["Column count", len(result.schema.columns)])
    summary.append(["Duplicate rows", result.duplicates.duplicate_rows])
    summary.append(["Duplicate %", result.duplicates.duplicate_pct])
    summary.append(["Quality passed", result.quality.passed])
    summary.append(["Started at (UTC)", result.started_at])
    summary.append(["Finished at (UTC)", result.finished_at])

    cols_sheet = wb.create_sheet("Columns")
    cols_sheet.append(
        [
            "name",
            "duckdb_type",
            "null_count",
            "null_pct",
            "distinct_count",
            "min_value",
            "max_value",
            "mean",
            "stddev",
        ],
    )
    for col in result.columns:
        cols_sheet.append(
            [
                col.name,
                col.duckdb_type,
                col.null_count,
                col.null_pct,
                col.distinct_count,
                col.min_value,
                col.max_value,
                col.mean,
                col.stddev,
            ],
        )

    quality_sheet = wb.create_sheet("Quality")
    quality_sheet.append(["rule", "severity", "column", "message", "affected_rows"])
    for issue in result.quality.issues:
        quality_sheet.append(
            [issue.rule, issue.severity, issue.column, issue.message, issue.affected_rows],
        )

    dup_sheet = wb.create_sheet("Duplicates")
    dup_sheet.append(["total_rows", "distinct_rows", "duplicate_rows", "duplicate_pct"])
    dup_sheet.append(
        [
            result.duplicates.total_rows,
            result.duplicates.distinct_rows,
            result.duplicates.duplicate_rows,
            result.duplicates.duplicate_pct,
        ],
    )

    wb.save(path)