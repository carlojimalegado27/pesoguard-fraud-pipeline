"""Load raw Parquet extracts into the DuckDB warehouse.

Each file lands in the ``raw`` schema unchanged, plus two audit columns
(``_loaded_at`` and ``_source_file``). Ground-truth labels go to a separate
``ground_truth`` schema so detection models cannot read them by accident.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import duckdb

# Minimal data contract: columns each raw extract must have.
CONTRACT: dict[str, set[str]] = {
    "users": {"user_id", "signup_ts", "signup_device_id", "signup_ip", "msisdn", "kyc_level"},
    "devices": {"device_id", "device_model", "os", "is_emulator"},
    "logins": {"login_id", "user_id", "login_ts", "device_id", "ip_address", "success"},
    "account_events": {"event_id", "user_id", "event_ts", "event_type", "device_id"},
    "sim_events": {"sim_event_id", "msisdn", "event_ts", "event_type"},
    "transactions": {"txn_id", "user_id", "txn_ts", "txn_type", "direction", "amount"},
    "loans": {"loan_id", "user_id", "disbursed_ts", "principal", "due_ts"},
    "repayments": {"repayment_id", "loan_id", "repaid_ts", "amount"},
    "labels": {"user_id", "fraud_type", "role"},
}


class ContractError(ValueError):
    """Raised when a raw file is missing required columns."""


def check_contract(con: duckdb.DuckDBPyConnection, name: str, path: Path) -> None:
    cols = {row[0] for row in con.execute(
        "DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]).fetchall()}
    missing = CONTRACT[name] - cols
    if missing:
        raise ContractError(f"{path.name} is missing columns: {sorted(missing)}")


def load_raw(raw_dir: str | Path, db_path: str | Path) -> dict[str, int]:
    raw_dir, db_path = Path(raw_dir), Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    batch_id = uuid.uuid4().hex[:12]
    counts: dict[str, int] = {}

    with duckdb.connect(str(db_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute("CREATE SCHEMA IF NOT EXISTS ground_truth")
        con.execute("""
            CREATE TABLE IF NOT EXISTS raw._load_log (
                batch_id VARCHAR, table_name VARCHAR, source_file VARCHAR,
                row_count BIGINT, loaded_at TIMESTAMP)
        """)
        for name in CONTRACT:
            path = raw_dir / f"{name}.parquet"
            if not path.exists():
                raise FileNotFoundError(path)
            check_contract(con, name, path)
            target = "ground_truth.fraud_labels" if name == "labels" else f"raw.{name}"
            con.execute(
                f"""CREATE OR REPLACE TABLE {target} AS
                    SELECT *, current_timestamp::TIMESTAMP AS _loaded_at,
                           ? AS _source_file
                    FROM read_parquet(?)""",
                [path.name, str(path)],
            )
            n = con.execute(f"SELECT count(*) FROM {target}").fetchone()[0]
            con.execute("INSERT INTO raw._load_log VALUES (?, ?, ?, ?, current_timestamp)",
                        [batch_id, target, path.name, n])
            counts[target] = n
    return counts
