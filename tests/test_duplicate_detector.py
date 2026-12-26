from __future__ import annotations

from pathlib import Path

from datasentry.duplicate_detector import detect_duplicates
from datasentry.schema_discovery import discover_schema


def test_duplicate_detection(fixture_csv: Path, duck_conn) -> None:
    schema = discover_schema(duck_conn, fixture_csv)
    stats = detect_duplicates(duck_conn, schema.table_name)
    assert stats.total_rows == 5
    assert stats.duplicate_rows == 1
    assert stats.distinct_rows == 4