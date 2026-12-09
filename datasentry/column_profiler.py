"""Per-column statistical profiling using DuckDB aggregations."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import duckdb

from datasentry.schema_discovery import ColumnSchema

logger = logging.getLogger(__name__)

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class ColumnProfile:
    name: str
    duckdb_type: str
    null_count: int
    null_pct: float
    distinct_count: int
    min_value: Any | None = None
    max_value: Any | None = None
    mean: float | None = None
    stddev: float | None = None
    top_values: list[dict[str, Any]] = field(default_factory=list)


def _quote_identifier(name: str) -> str:
    if _IDENT_RE.match(name):
        return f'"{name}"'
    escaped = name.replace('"', '""')
    return f'"{escaped}"'


def _is_numeric_type(duckdb_type: str) -> bool:
    upper = duckdb_type.upper()
    return any(
        token in upper
        for token in ("INT", "UINT", "FLOAT", "DOUBLE", "DECIMAL", "NUMERIC", "HUGEINT", "REAL")
    )


def profile_columns(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    columns: list[ColumnSchema],
    top_n: int = 10,
) -> list[ColumnProfile]:
    """Profile each column with SQL aggregates (no full-table Pandas load)."""
    profiles: list[ColumnProfile] = []
    total_rows = int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])

    for col in columns:
        profiles.append(
            _profile_single_column(conn, table_name, col, total_rows, top_n),
        )
    return profiles


def _profile_single_column(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    col: ColumnSchema,
    total_rows: int,
    top_n: int,
) -> ColumnProfile:
    quoted = _quote_identifier(col.name)
    base_sql = f"""
        SELECT
            COUNT(*) FILTER (WHERE {quoted} IS NULL) AS null_count,
            COUNT(DISTINCT {quoted}) AS distinct_count
        FROM {table_name}
    """
    null_count, distinct_count = conn.execute(base_sql).fetchone()
    null_count = int(null_count or 0)
    distinct_count = int(distinct_count or 0)
    null_pct = (null_count / total_rows * 100.0) if total_rows else 0.0

    min_val = max_val = mean = stddev = None
    if _is_numeric_type(col.duckdb_type):
        stats_sql = f"""
            SELECT
                MIN({quoted}),
                MAX({quoted}),
                AVG(CAST({quoted} AS DOUBLE)),
                STDDEV_POP(CAST({quoted} AS DOUBLE))
            FROM {table_name}
        """
        min_val, max_val, mean, stddev = conn.execute(stats_sql).fetchone()
        if mean is not None:
            mean = float(mean)
        if stddev is not None:
            stddev = float(stddev)
    else:
        bounds_sql = f"SELECT MIN({quoted}), MAX({quoted}) FROM {table_name}"
        try:
            min_val, max_val = conn.execute(bounds_sql).fetchone()
        except Exception as exc:  # noqa: BLE001 — DuckDB may reject MIN/MAX on complex types
            logger.debug("Skipping min/max for %s: %s", col.name, exc)

    top_values: list[dict[str, Any]] = []
    if total_rows > 0 and distinct_count <= max(top_n * 100, 10_000):
        top_sql = f"""
            SELECT {quoted} AS value, COUNT(*) AS frequency
            FROM {table_name}
            GROUP BY 1
            ORDER BY frequency DESC
            LIMIT ?
        """
        for value, frequency in conn.execute(top_sql, [top_n]).fetchall():
            top_values.append({"value": value, "frequency": int(frequency)})

    return ColumnProfile(
        name=col.name,
        duckdb_type=col.duckdb_type,
        null_count=null_count,
        null_pct=round(null_pct, 4),
        distinct_count=distinct_count,
        min_value=min_val,
        max_value=max_val,
        mean=mean,
        stddev=stddev,
        top_values=top_values,
    )