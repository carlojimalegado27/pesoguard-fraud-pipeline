from pathlib import Path

import pytest

from pesoguard.pipeline import run


@pytest.fixture(scope="session")
def small_warehouse(tmp_path_factory) -> Path:
    """A full pipeline run on a small population, shared by the slow tests."""
    base = tmp_path_factory.mktemp("pesoguard")
    raw, db = base / "raw", base / "warehouse.duckdb"
    run.run_all(n_users=900, seed=7, raw_dir=raw, db_path=db)
    return db
