import duckdb
import pandas as pd
import pytest

from pesoguard.pipeline.ingest import ContractError, load_raw
from pesoguard.synth.generate import generate


def test_load_raw_counts_match_files(tmp_path):
    raw = tmp_path / "raw"
    counts = generate(raw, n_users=300, seed=3)
    loaded = load_raw(raw, tmp_path / "w.duckdb")
    assert loaded["raw.transactions"] == counts["transactions"]
    assert loaded["ground_truth.fraud_labels"] == counts["labels"]
    with duckdb.connect(str(tmp_path / "w.duckdb"), read_only=True) as con:
        logged = con.execute("select count(*) from raw._load_log").fetchone()[0]
    assert logged == 9


def test_contract_rejects_missing_columns(tmp_path):
    raw = tmp_path / "raw"
    generate(raw, n_users=300, seed=3)
    users = pd.read_parquet(raw / "users.parquet").drop(columns=["signup_device_id"])
    users.to_parquet(raw / "users.parquet", index=False)
    with pytest.raises(ContractError, match="signup_device_id"):
        load_raw(raw, tmp_path / "w.duckdb")
