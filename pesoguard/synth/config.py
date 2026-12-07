"""Configuration for the synthetic PesoGuard world.

Every number here is invented for the simulation. None of it comes from a
real wallet, bank or telco.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class ScenarioCounts:
    """How many fraud cases of each type to plant in the data."""

    ato_victims: int = 60  # account takeover via new device + credential reset
    sim_swap_victims: int = 30  # SIM swap -> OTP reset -> drain
    mule_accounts: int = 45  # pass-through accounts that receive stolen funds
    synthetic_rings: int = 4  # rings of fake identities sharing devices
    ring_size_min: int = 5
    ring_size_max: int = 11
    bust_out_accounts: int = 25  # build credit, max it out, vanish
    structuring_accounts: int = 20  # repeated cash-ins just under a threshold


@dataclass(frozen=True)
class GenConfig:
    """Top-level knobs for the generator."""

    n_users: int = 4000
    start: datetime = datetime(2026, 9, 1)
    days: int = 91  # Sep 1 -> Nov 30
    seed: int = 42
    scenarios: ScenarioCounts = field(default_factory=ScenarioCounts)

    # Illustrative internal reporting threshold used by the structuring
    # scenario. It is a made-up number for the demo, not a regulatory value.
    reporting_threshold: float = 50_000.0

    # Legit "noise" that makes detection harder (and the demo honest).
    share_family_device_rate: float = 0.04  # households sharing one phone
    legit_new_phone_rate: float = 0.06  # users who switch phones mid-period
    legit_default_rate: float = 0.06  # honest borrowers who still default

    @property
    def end(self) -> datetime:
        from datetime import timedelta

        return self.start + timedelta(days=self.days)
