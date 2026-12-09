from __future__ import annotations

from pathlib import Path

from datasentry.column_profiler import profile_columns
from datasentry.schema_discovery import discover_schema


def test_null_detection(fixture_csv: Path, duck_conn) -> None:
    schema = discover_schema(duck_conn, fixture_csv)
    profiles = profile_columns(duck_conn, schema.table_name, schema.columns)
    by_name = {p.name: p for p in profiles}
    assert by_name["id"].null_count == 1
    assert by_name["id"].null_pct == 20.0