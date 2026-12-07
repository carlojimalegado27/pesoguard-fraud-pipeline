"""Prefect flow that orchestrates the PesoGuard pipeline.

Run once locally:
    python -m pesoguard.pipeline.flow

Serve on a daily schedule (keeps a process running):
    python -m pesoguard.pipeline.flow --serve
"""

from __future__ import annotations

import sys

from prefect import flow, task
from prefect.logging import get_run_logger

from pesoguard.pipeline import run


@task(name="generate-synthetic-data", retries=1)
def generate_task(n_users: int | None, seed: int | None) -> dict[str, int]:
    return run.step_generate(n_users, seed)


@task(name="ingest-raw-to-duckdb", retries=2, retry_delay_seconds=10)
def ingest_task() -> dict[str, int]:
    return run.step_ingest()


@task(name="dbt-build")
def transform_task() -> int:
    return run.step_transform()


@flow(name="pesoguard-daily-pipeline", log_prints=True)
def pesoguard_pipeline(n_users: int | None = None, seed: int | None = None) -> None:
    logger = get_run_logger()
    counts = generate_task(n_users, seed)
    logger.info("Generated %s transactions for %s accounts",
                f"{counts['transactions']:,}", f"{counts['users']:,}")
    loaded = ingest_task()
    logger.info("Loaded %d raw tables into DuckDB", len(loaded))
    nodes = transform_task()
    logger.info("dbt build OK: %d models, seeds and tests", nodes)


if __name__ == "__main__":
    if "--serve" in sys.argv:
        pesoguard_pipeline.serve(name="daily", cron="0 6 * * *")
    else:
        pesoguard_pipeline()
