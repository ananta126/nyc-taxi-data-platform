"""Dataset schema and row-count discovery via DuckDB."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import duckdb


@dataclass(frozen=True)
class ColumnSchema:
    name: str
    duckdb_type: str


@dataclass(frozen=True)
class SchemaInfo:
    source_path: str
    table_name: str
    row_count: int
    columns: list[ColumnSchema]


def register_dataset(conn: duckdb.DuckDBPyConnection, path: Path, table_name: str = "dataset") -> str:
    """Load a CSV or Parquet file into DuckDB without copying the source file."""
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Dataset not found: {resolved}")

    suffix = resolved.suffix.lower()
    if suffix == ".parquet":
        conn.execute(
            f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_parquet(?)",
            [str(resolved)],
        )
    elif suffix == ".csv":
        conn.execute(
            f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto(?)",
            [str(resolved)],
        )
    else:
        raise ValueError(f"Unsupported file type '{suffix}'. Use .csv or .parquet.")

    return table_name


def discover_schema(
    conn: duckdb.DuckDBPyConnection,
    source_path: Path,
    table_name: str = "dataset",
) -> SchemaInfo:
    """Return column names, types, and total row count for a registered table."""
    register_dataset(conn, source_path, table_name)

    rows = conn.execute(f"DESCRIBE {table_name}").fetchall()
    columns = [ColumnSchema(name=row[0], duckdb_type=row[1]) for row in rows]
    row_count = int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])

    return SchemaInfo(
        source_path=str(source_path.resolve()),
        table_name=table_name,
        row_count=row_count,
        columns=columns,
    )