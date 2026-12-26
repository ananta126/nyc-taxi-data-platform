from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_csv(tmp_path: Path) -> Path:
    path = FIXTURES / "sample.csv"
    if not path.exists():
        df = pd.DataFrame(
            {
                "id": [1, 2, 2, 3, None],
                "category": ["A", "B", "B", "C", "A"],
                "amount": [10.5, -1.0, 20.0, 100.0, 5.0],
            },
        )
        FIXTURES.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
    return path


@pytest.fixture
def fixture_parquet(fixture_csv: Path, tmp_path: Path) -> Path:
    path = tmp_path / "sample.parquet"
    pd.read_csv(fixture_csv).to_parquet(path, index=False)
    return path


@pytest.fixture
def duck_conn() -> duckdb.DuckDBPyConnection:
    conn = duckdb.connect(database=":memory:")
    yield conn
    conn.close()