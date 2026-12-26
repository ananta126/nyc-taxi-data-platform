"""Configurable data-quality rules (baseline checks for milestone 1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import duckdb


@dataclass
class QualityIssue:
    rule: str
    severity: str
    column: str | None
    message: str
    affected_rows: int = 0


@dataclass
class QualityReport:
    issues: list[QualityIssue] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(issue.severity.upper() == "ERROR" for issue in self.issues)


def run_quality_checks(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    config: dict[str, Any],
) -> QualityReport:
    """
    Evaluate required fields and allowed value lists from config.

    Additional rule types are added in later milestones.
    """
    report = QualityReport()
    quality_cfg = config.get("quality", {})

    for field_name in quality_cfg.get("required_fields", []):
        sql = f'''
            SELECT COUNT(*) FROM {table_name}
            WHERE "{field_name}" IS NULL
        '''
        try:
            nulls = int(conn.execute(sql).fetchone()[0])
        except Exception:
            report.issues.append(
                QualityIssue(
                    rule="required_fields",
                    severity="ERROR",
                    column=field_name,
                    message=f"Column '{field_name}' not found for required-field check.",
                ),
            )
            continue
        if nulls > 0:
            report.issues.append(
                QualityIssue(
                    rule="required_fields",
                    severity="ERROR",
                    column=field_name,
                    message=f"Required field has {nulls} NULL values.",
                    affected_rows=nulls,
                ),
            )

    for column, allowed in quality_cfg.get("allowed_values", {}).items():
        if not allowed:
            continue
        placeholders = ", ".join(["?"] * len(allowed))
        sql = f"""
            SELECT COUNT(*) FROM {table_name}
            WHERE "{column}" IS NOT NULL
              AND "{column}" NOT IN ({placeholders})
        """
        try:
            invalid = int(conn.execute(sql, list(allowed)).fetchone()[0])
        except Exception:
            report.issues.append(
                QualityIssue(
                    rule="allowed_values",
                    severity="ERROR",
                    column=column,
                    message=f"Column '{column}' not found for allowed-values check.",
                ),
            )
            continue
        if invalid > 0:
            report.issues.append(
                QualityIssue(
                    rule="allowed_values",
                    severity="WARNING",
                    column=column,
                    message=f"{invalid} rows have values outside the allowed set.",
                    affected_rows=invalid,
                ),
            )

    return report