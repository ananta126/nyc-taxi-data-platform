"""Orchestrates end-to-end profiling for CSV and Parquet datasets."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from datasentry.anomaly_detector import AnomalyReport, detect_anomalies
from datasentry.column_profiler import ColumnProfile, profile_columns
from datasentry.config_manager import load_config
from datasentry.duplicate_detector import DuplicateStats, detect_duplicates
from datasentry.quality_engine import QualityReport, run_quality_checks
from datasentry.schema_discovery import SchemaInfo, discover_schema

logger = logging.getLogger(__name__)


@dataclass
class ProfilingResult:
    started_at: str
    finished_at: str
    source_path: str
    schema: SchemaInfo
    columns: list[ColumnProfile]
    duplicates: DuplicateStats
    quality: QualityReport
    anomalies: AnomalyReport

    def to_dict(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "source_path": self.source_path,
            "schema": {
                "source_path": self.schema.source_path,
                "table_name": self.schema.table_name,
                "row_count": self.schema.row_count,
                "columns": [
                    {"name": c.name, "duckdb_type": c.duckdb_type} for c in self.schema.columns
                ],
            },
            "columns": [asdict(c) for c in self.columns],
            "duplicates": asdict(self.duplicates),
            "quality": {
                "passed": self.quality.passed,
                "issues": [asdict(i) for i in self.quality.issues],
            },
            "anomalies": {
                "enabled": self.anomalies.enabled,
                "findings": [asdict(f) for f in self.anomalies.findings],
            },
        }


@dataclass
class DataProfiler:
    config_path: Path | None = None
    table_name: str = "dataset"
    _conn: duckdb.DuckDBPyConnection | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self.config = load_config(self.config_path)

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        if self._conn is None:
            self._conn = duckdb.connect(database=":memory:")
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def profile_file(self, path: str | Path) -> ProfilingResult:
        """Profile one CSV or Parquet file."""
        source = Path(path)
        started = datetime.now(timezone.utc).isoformat()
        logger.info("Profiling %s", source)

        schema = discover_schema(self.conn, source, self.table_name)
        top_n = int(self.config.get("dataset", {}).get("sample_top_values_limit", 10))
        dup_sample = int(self.config.get("dataset", {}).get("duplicate_sample_limit", 20))

        columns = profile_columns(self.conn, self.table_name, schema.columns, top_n=top_n)
        duplicates = detect_duplicates(
            self.conn,
            self.table_name,
            sample_limit=dup_sample,
        )
        quality = run_quality_checks(self.conn, self.table_name, self.config)
        anomalies = detect_anomalies(self.conn, self.table_name, self.config)

        finished = datetime.now(timezone.utc).isoformat()
        return ProfilingResult(
            started_at=started,
            finished_at=finished,
            source_path=str(source.resolve()),
            schema=schema,
            columns=columns,
            duplicates=duplicates,
            quality=quality,
            anomalies=anomalies,
        )