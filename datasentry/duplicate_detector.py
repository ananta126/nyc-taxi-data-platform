"""Duplicate row detection using DuckDB."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import duckdb


@dataclass(frozen=True)
class DuplicateStats:
    total_rows: int
    distinct_rows: int
    duplicate_rows: int
    duplicate_pct: float
    sample_groups: list[dict[str, Any]]


def detect_duplicates(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    sample_limit: int = 20,
) -> DuplicateStats:
    """Count full-row duplicates and return a small sample of duplicate groups."""
    total_rows = int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])
    distinct_rows = int(
        conn.execute(f"SELECT COUNT(*) FROM (SELECT DISTINCT * FROM {table_name})").fetchone()[0],
    )
    duplicate_rows = total_rows - distinct_rows
    duplicate_pct = (duplicate_rows / total_rows * 100.0) if total_rows else 0.0

    sample_groups: list[dict[str, Any]] = []
    if duplicate_rows > 0 and sample_limit > 0:
        dup_sql = f"""
            SELECT *, COUNT(*) AS _duplicate_count
            FROM {table_name}
            GROUP BY ALL
            HAVING COUNT(*) > 1
            ORDER BY _duplicate_count DESC
            LIMIT ?
        """
        rows = conn.execute(dup_sql, [sample_limit]).fetchall()
        description = [d[0] for d in conn.description or []]
        for row in rows:
            sample_groups.append({description[i]: row[i] for i in range(len(description))})

    return DuplicateStats(
        total_rows=total_rows,
        distinct_rows=distinct_rows,
        duplicate_rows=duplicate_rows,
        duplicate_pct=round(duplicate_pct, 4),
        sample_groups=sample_groups,
    )