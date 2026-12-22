import os
from pathlib import Path

import duckdb
import pytest

DB = Path(os.environ.get("LAKEHOUSE_DB", "build/lakehouse.duckdb"))


@pytest.fixture(scope="session")
def lakehouse():
    if not DB.exists():
        pytest.fail(f"{DB} not found. Run `make build` first.")
    with duckdb.connect(str(DB), read_only=True) as connection:
        yield connection
