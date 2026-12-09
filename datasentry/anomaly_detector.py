"""Statistical anomaly detection (placeholder for milestone 2+)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import duckdb


@dataclass
class AnomalyFinding:
    column: str
    method: str
    severity: str
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnomalyReport:
    findings: list[AnomalyFinding] = field(default_factory=list)
    enabled: bool = False


def detect_anomalies(
    conn: duckdb.DuckDBPyConnection,  # noqa: ARG001
    table_name: str,  # noqa: ARG001
    config: dict[str, Any],
) -> AnomalyReport:
    """Return an empty report when anomaly detection is disabled (milestone 1 default)."""
    enabled = bool(config.get("anomaly", {}).get("enabled", False))
    return AnomalyReport(enabled=enabled)


def detect_iqr_outliers(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    column: str,
    multiplier: float = 1.5,
) -> dict[str, Any]:
    """
    IQR-based outlier counts for numeric columns.

    Exposed for unit tests; wired into full profiling in a later milestone.
    """
    quoted = f'"{column}"'
    q1, q3 = conn.execute(
        f"""
        SELECT
            quantile_cont(CAST({quoted} AS DOUBLE), 0.25),
            quantile_cont(CAST({quoted} AS DOUBLE), 0.75)
        FROM {table_name}
        WHERE {quoted} IS NOT NULL
        """,
    ).fetchone()
    if q1 is None or q3 is None:
        return {"column": column, "outlier_count": 0, "lower": None, "upper": None}
    iqr = q3 - q1
    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr
    outlier_count = int(
        conn.execute(
            f"""
            SELECT COUNT(*) FROM {table_name}
            WHERE {quoted} IS NOT NULL
              AND (CAST({quoted} AS DOUBLE) < ? OR CAST({quoted} AS DOUBLE) > ?)
            """,
            [lower, upper],
        ).fetchone()[0],
    )
    return {
        "column": column,
        "outlier_count": outlier_count,
        "lower": lower,
        "upper": upper,
    }