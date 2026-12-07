"""Honest customers whose normal behaviour looks like fraud.

Real fraud teams spend most of their time clearing these. Planting them keeps
the evaluation honest: the rules should not score a perfect 100%.
"""

from __future__ import annotations

from datetime import timedelta

from .world import World


def plant_lookalikes(world: World, honest: list[dict]) -> None:
    pool = [u for u in honest if world.day_of(u["signup_ts"]) < 10]
    world.rng.shuffle(pool)
    groups = {"paluwagan": 25, "new_phone_big_payment": 15, "store_deposits": 8, "hardship": 10}
    cursor = 0
    for kind, n in groups.items():
        chosen = pool[cursor:cursor + n]
        cursor += n
        for user in chosen:
            {
                "paluwagan": _paluwagan_organizer,
                "new_phone_big_payment": _new_phone_big_payment,
                "store_deposits": _store_deposits,
                "hardship": _hardship_default,
            }[kind](world, user, honest)


def _paluwagan_organizer(world: World, user: dict, honest: list[dict]) -> None:
    """Rotating savings group: members chip in, the pot goes to one member."""
    rng = world.rng
    members = [world.choice(honest) for _ in range(int(rng.integers(5, 10)))]
    contribution = float(rng.choice([1000, 1500, 2000, 2500, 3000]))
    for cycle_day in range(int(rng.integers(10, 20)), world.cfg.days - 2, 15):
        collected = 0.0
        for member in members:
            if member["user_id"] == user["user_id"]:
                continue
            t = world.ts_on_day(cycle_day)
            world.add_p2p(member["user_id"], user["user_id"], t, contribution,
                          member["_device"], member["_home_ip"])
            collected += contribution
        payout_to = world.choice(members)
        world.add_p2p(user["user_id"], payout_to["user_id"],
                      world.ts_on_day(cycle_day, 21, 24), collected,
                      user["_device"], user["_home_ip"])


def _new_phone_big_payment(world: World, user: dict, honest: list[dict]) -> None:
    """New phone, password reset, then rent or tuition sent the same evening."""
    rng = world.rng
    day = int(rng.integers(12, world.cfg.days - 2))
    t0 = world.ts_on_day(day, 8, 20)
    device = world.new_device(t0)
    ip = user["_home_ip"]
    world.add_login(user["user_id"], t0, device, ip)
    world.add_event(user["user_id"], t0 + timedelta(minutes=int(rng.integers(1, 20))),
                    "PASSWORD_RESET", device, ip)
    payee = world.choice(user["_contacts"])
    world.add_p2p(user["user_id"], payee, t0 + timedelta(minutes=int(rng.integers(30, 150))),
                  round(float(rng.uniform(6000, 20000)), -2), device, ip)
    user["_device"] = device


def _store_deposits(world: World, user: dict, honest: list[dict]) -> None:
    """Sari-sari store owner depositing a week of sales, a few times."""
    rng = world.rng
    thr = world.cfg.reporting_threshold
    day = int(rng.integers(5, world.cfg.days - 10))
    for k in range(3):
        world.add_txn(user["user_id"], world.ts_on_day(day + 2 * k, 17, 21), "CASH_IN",
                      round(float(rng.uniform(0.9, 0.99)) * thr, -1), user["_device"],
                      user["_home_ip"], channel="OTC")


def _hardship_default(world: World, user: dict, honest: list[dict]) -> None:
    """First loan withdrawn at once for an emergency, then never repaid."""
    rng = world.rng
    day = int(rng.integers(5, world.cfg.days - 35))
    t = world.ts_on_day(day)
    principal = float(rng.choice([3000, 5000]))
    world.add_loan(user["user_id"], t, principal, 30, user["_device"], user["_home_ip"])
    world.add_txn(user["user_id"], t + timedelta(minutes=int(rng.integers(20, 240))), "CASH_OUT",
                  principal, user["_device"], user["_home_ip"], channel="AGENT")
