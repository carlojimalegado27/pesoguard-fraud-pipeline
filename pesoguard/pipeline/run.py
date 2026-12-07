"""Plain-Python pipeline steps: generate -> ingest -> transform (dbt build).

These functions have no orchestration dependency, so the Streamlit app and
the tests can call them directly. ``flow.py`` wraps them in a Prefect flow.
"""

from __future__ import annotations

import os
from pathlib import Path

from pesoguard.pipeline.ingest import load_raw
from pesoguard.synth.generate import generate

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = Path(os.environ.get("PESOGUARD_DB", ROOT / "data" / "warehouse.duckdb"))
DBT_DIR = ROOT / "dbt"


class TransformError(RuntimeError):
    """dbt build finished with failed models or tests."""


def step_generate(n_users: int | None = None, seed: int | None = None,
                  raw_dir: Path = RAW_DIR) -> dict[str, int]:
    return generate(raw_dir, n_users=n_users, seed=seed)


def step_ingest(raw_dir: Path = RAW_DIR, db_path: Path = DB_PATH) -> dict[str, int]:
    return load_raw(raw_dir, db_path)


def step_transform(db_path: Path = DB_PATH) -> int:
    """Run ``dbt build`` (models + tests). Returns the number of nodes run."""
    from dbt.cli.main import dbtRunner

    os.environ["PESOGUARD_DB"] = str(Path(db_path).resolve())
    result = dbtRunner().invoke([
        "build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR), "--quiet",
    ])
    if not result.success:
        failed = []
        for node in (result.result or []):
            if str(node.status).lower() in {"error", "fail"}:
                failed.append(node.node.name)
        raise TransformError(f"dbt build failed: {failed or result.exception}")
    return len(result.result)


def run_all(n_users: int | None = None, seed: int | None = None,
            raw_dir: Path = RAW_DIR, db_path: Path = DB_PATH) -> None:
    step_generate(n_users, seed, raw_dir)
    step_ingest(raw_dir, db_path)
    step_transform(db_path)
