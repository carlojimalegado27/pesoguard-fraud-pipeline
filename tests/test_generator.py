from dataclasses import replace

import pandas as pd

from pesoguard.synth.config import GenConfig
from pesoguard.synth.generate import build_world, to_frames

SMALL = replace(GenConfig(), n_users=400, seed=11)


def test_generator_is_deterministic():
    a = to_frames(build_world(SMALL))
    b = to_frames(build_world(SMALL))
    for name in a:
        pd.testing.assert_frame_equal(a[name], b[name])


def test_every_scenario_is_planted():
    frames = to_frames(build_world(SMALL))
    planted = set(frames["labels"]["fraud_type"])
    assert planted == {
        "ACCOUNT_TAKEOVER", "SIM_SWAP_TAKEOVER", "MONEY_MULE",
        "SYNTHETIC_IDENTITY", "BUST_OUT", "STRUCTURING",
    }


def test_p2p_transfers_balance():
    txn = to_frames(build_world(SMALL))["transactions"]
    p2p = txn[txn["transfer_id"].notna()]
    sides = p2p.groupby("transfer_id")["txn_type"].apply(sorted)
    assert all(s == ["P2P_RECEIVE", "P2P_SEND"] for s in sides)
    amounts = p2p.groupby("transfer_id")["amount"].nunique()
    assert (amounts == 1).all()


def test_no_records_after_snapshot():
    cfg = SMALL
    frames = to_frames(build_world(cfg))
    assert frames["transactions"]["txn_ts"].max() < cfg.end
    assert frames["logins"]["login_ts"].max() < cfg.end


def test_amounts_are_positive():
    txn = to_frames(build_world(SMALL))["transactions"]
    assert (txn["amount"] > 0).all()
