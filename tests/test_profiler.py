from __future__ import annotations

from pathlib import Path

from datasentry.profiler import DataProfiler


def test_csv_profiling(fixture_csv: Path) -> None:
    profiler = DataProfiler()
    try:
        result = profiler.profile_file(fixture_csv)
        assert result.schema.row_count == 5
        assert len(result.schema.columns) == 3
    finally:
        profiler.close()


def test_parquet_profiling(fixture_parquet: Path) -> None:
    profiler = DataProfiler()
    try:
        result = profiler.profile_file(fixture_parquet)
        assert result.schema.row_count == 5
    finally:
        profiler.close()