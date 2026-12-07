"""Generate the synthetic PesoGuard dataset and write it as Parquet files.

Usage:
    python -m pesoguard.synth.generate --out data/raw --users 4000 --seed 42
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import pandas as pd

from .config import GenConfig
from .lookalikes import plant_lookalikes
from .population import build_population
from .scenarios import plant_all
from .world import World

TABLES = (
    "users", "devices", "logins", "account_events", "sim_events",
    "transactions", "loans", "repayments", "labels",
)


def build_world(cfg: GenConfig | None = None) -> World:
    world = World(cfg or GenConfig())
    honest = build_population(world)
    plant_all(world, honest)
    labelled = {row["user_id"] for row in world.labels}
    plant_lookalikes(world, [u for u in honest if u["user_id"] not in labelled])
    return world


def to_frames(world: World) -> dict[str, pd.DataFrame]:
    def clean(rows: list[dict]) -> list[dict]:
        return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]

    frames = {
        "users": pd.DataFrame(clean(world.users)),
        "devices": pd.DataFrame(list(world.devices.values())),
        "logins": pd.DataFrame(world.logins),
        "account_events": pd.DataFrame(world.account_events),
        "sim_events": pd.DataFrame(world.sim_events),
        "transactions": pd.DataFrame(world.transactions),
        "loans": pd.DataFrame(world.loans),
        "repayments": pd.DataFrame(world.repayments),
        "labels": pd.DataFrame(world.labels),
    }
    # Records dated after the snapshot would leak the future; drop them.
    end = world.cfg.end
    for name, col in [("logins", "login_ts"), ("account_events", "event_ts"),
                      ("sim_events", "event_ts"), ("transactions", "txn_ts"),
                      ("repayments", "repaid_ts")]:
        df = frames[name]
        frames[name] = df[df[col] < end].sort_values(col).reset_index(drop=True)
    frames["transactions"]["txn_ts"] = frames["transactions"]["txn_ts"].astype("datetime64[us]")
    return frames


def write(frames: dict[str, pd.DataFrame], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in frames.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)


def generate(out_dir: str | Path = "data/raw", n_users: int | None = None,
             seed: int | None = None) -> dict[str, int]:
    cfg = GenConfig()
    if n_users is not None:
        cfg = replace(cfg, n_users=n_users)
    if seed is not None:
        cfg = replace(cfg, seed=seed)
    frames = to_frames(build_world(cfg))
    write(frames, Path(out_dir))
    return {name: len(df) for name, df in frames.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/raw")
    parser.add_argument("--users", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()
    counts = generate(args.out, args.users, args.seed)
    for name, n in counts.items():
        print(f"{name:<16}{n:>10,}")


if __name__ == "__main__":
    main()
