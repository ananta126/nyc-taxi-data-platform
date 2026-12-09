from __future__ import annotations

from pathlib import Path

from datasentry.profiler import DataProfiler
from datasentry.report_generator import generate_reports


def test_report_generation(fixture_csv: Path, tmp_path: Path) -> None:
    profiler = DataProfiler()
    try:
        result = profiler.profile_file(fixture_csv)
        paths = generate_reports(result, tmp_path)
        assert paths["json"].is_file()
        assert paths["csv"].is_file()
        assert paths["excel"].is_file()
    finally:
        profiler.close()