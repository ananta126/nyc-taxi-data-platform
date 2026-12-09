from __future__ import annotations

from pathlib import Path

from datasentry.quality_engine import run_quality_checks
from datasentry.schema_discovery import discover_schema


def test_invalid_allowed_values(fixture_csv: Path, duck_conn) -> None:
    schema = discover_schema(duck_conn, fixture_csv)
    config = {
        "quality": {
            "required_fields": ["id"],
            "allowed_values": {"category": ["A", "B"]},
        },
    }
    report = run_quality_checks(duck_conn, schema.table_name, config)
    allowed_issue = [i for i in report.issues if i.rule == "allowed_values"]
    assert len(allowed_issue) == 1
    assert allowed_issue[0].affected_rows == 1