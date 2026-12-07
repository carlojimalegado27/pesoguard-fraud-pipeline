"""End-to-end: generate -> ingest -> dbt build, then check detection quality."""

import duckdb
import pytest

pytestmark = pytest.mark.slow


def q(db, sql):
    with duckdb.connect(str(db)) as con:
        return con.execute(sql).fetchall()


def test_every_rule_fires(small_warehouse):
    fired = {r[0] for r in q(small_warehouse, "select distinct rule_code from analytics.fct_alerts")}
    assert fired == {"R01", "R02", "R03", "R04", "R05", "R06", "R07"}


def test_overall_recall_is_reasonable(small_warehouse):
    (planted, detected), = q(small_warehouse, """
        select count(*), count(r.user_id)
        from ground_truth.fraud_labels l
        left join analytics.fct_account_risk r using (user_id)""")
    assert detected / planted >= 0.85


def test_precision_is_not_suspiciously_perfect(small_warehouse):
    """Planted look-alikes should create some false positives."""
    (fp,), = q(small_warehouse, "select sum(false_positives) from analytics.eval_rule_performance")
    assert fp > 0


def test_risk_scores_bounded(small_warehouse):
    (lo, hi), = q(small_warehouse, "select min(risk_score), max(risk_score) from analytics.fct_account_risk")
    assert 0 < lo and hi <= 100


def test_labels_never_used_by_detection_models():
    """Only eval_* models may read the ground-truth source."""
    from pathlib import Path

    models = Path(__file__).resolve().parents[1] / "dbt" / "models"
    for path in models.rglob("*.sql"):
        if path.stem.startswith("eval_"):
            continue
        assert "ground_truth" not in path.read_text(), path.name
