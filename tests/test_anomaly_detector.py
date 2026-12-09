from __future__ import annotations

from pathlib import Path

from datasentry.anomaly_detector import detect_iqr_outliers
from datasentry.schema_discovery import discover_schema


def test_outlier_detection(fixture_csv: Path, duck_conn) -> None:
    schema = discover_schema(duck_conn, fixture_csv)
    result = detect_iqr_outliers(duck_conn, schema.table_name, "amount")
    assert result["outlier_count"] >= 1