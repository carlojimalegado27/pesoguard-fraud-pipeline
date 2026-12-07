"""Honest customer behaviour, including the legit 'noise' that looks risky."""

from __future__ import annotations

from datetime import timedelta

import numpy as np

from .world import World

# (mean, sigma) of log-amount per transaction type, in pesos.
AMOUNT_PROFILE = {
    "CASH_IN": (np.log(2500), 0.8),
    "P2P_SEND": (np.log(800), 0.9),
    "MERCHANT_PAY": (np.log(350), 0.8),
    "BILLS_PAY": (np.log(1600), 0.6),
    "CASH_OUT": (np.log(1500), 0.8),
}
TXN_MIX = (
    ["CASH_IN", "P2P_SEND", "MERCHANT_PAY", "BILLS_PAY", "CASH_OUT"],
    [0.20, 0.24, 0.31, 0.15, 0.10],
)
CHANNEL_FOR = {
    "CASH_IN": ["AGENT", "BANK_TRANSFER", "AGENT", "OTC"],
    "CASH_OUT": ["AGENT", "BANK_TRANSFER"],
    "MERCHANT_PAY": ["QR"],
    "BILLS_PAY": ["APP"],
    "P2P_SEND": ["APP"],
}


def amount_for(world: World, txn_type: str) -> float:
    mu, sigma = AMOUNT_PROFILE[txn_type]
    value = float(world.rng.lognormal(mu, sigma))
    return float(np.clip(round(value, -1) if value > 200 else round(value), 20, 40_000))


def build_population(world: World) -> list[dict]:
    """Create honest users and simulate 91 days of their activity."""
    cfg, rng = world.cfg, world.rng
    honest: list[dict] = []

    i = 0
    while i < cfg.n_users:
        # Households occasionally share a single phone (legit device sharing).
        household = 1
        if rng.random() < cfg.share_family_device_rate:
            household = int(rng.integers(2, 4))
        household = min(household, cfg.n_users - i)

        if rng.random() < 0.72:
            signup = cfg.start - timedelta(days=int(rng.integers(30, 420)),
                                           seconds=int(rng.integers(0, 86400)))
        else:
            signup = world.ts_on_day(int(rng.integers(0, cfg.days - 10)))

        device = world.new_device(signup)
        home_ip = world.new_ip()
        for _ in range(household):
            user = world.new_user(signup + timedelta(minutes=int(rng.integers(0, 600))),
                                  device, home_ip,
                                  kyc_level="FULL" if rng.random() < 0.8 else "BASIC")
            user["_device"] = device
            user["_home_ip"] = home_ip
            honest.append(user)
        i += household

    all_ids = [u["user_id"] for u in honest]
    for user in honest:
        user["_contacts"] = [world.choice(all_ids) for _ in range(int(rng.integers(3, 12)))]
        _simulate_user(world, user)
    return honest


def _simulate_user(world: World, user: dict) -> None:
    cfg, rng = world.cfg, world.rng
    uid = user["user_id"]
    first_day = max(0, world.day_of(user["signup_ts"]))
    if user["signup_ts"] >= cfg.start:
        world.add_login(uid, user["signup_ts"], user["_device"], user["_home_ip"])

    rate = float(rng.lognormal(np.log(0.55), 0.6))
    device = user["_device"]

    # Some honest users switch phones and reset their password: a deliberate
    # false-positive pattern for the "new device + credential change" rule.
    switch_day = None
    if rng.random() < cfg.legit_new_phone_rate:
        switch_day = int(rng.integers(first_day + 1, cfg.days)) if first_day + 1 < cfg.days else None

    for day in range(first_day, cfg.days):
        if switch_day is not None and day == switch_day:
            ts = world.ts_on_day(day)
            device = world.new_device(ts)
            ip = world.choice(world.carrier_ips)
            world.add_login(uid, ts, device, ip)
            if rng.random() < 0.6:
                world.add_event(uid, ts + timedelta(minutes=int(rng.integers(1, 30))),
                                "PASSWORD_RESET", device, ip)

        n = int(rng.poisson(rate))
        if n == 0:
            continue
        for _ in range(n):
            ts = world.ts_on_day(day)
            ip = user["_home_ip"] if rng.random() < 0.55 else world.choice(world.carrier_ips)
            if rng.random() < 0.5:
                world.add_login(uid, ts - timedelta(minutes=int(rng.integers(0, 5))), device, ip)
            txn_type = str(rng.choice(TXN_MIX[0], p=TXN_MIX[1]))
            amount = amount_for(world, txn_type)
            channel = world.choice(CHANNEL_FOR[txn_type])
            if txn_type == "P2P_SEND":
                receiver = world.choice(user["_contacts"])
                if receiver != uid:
                    world.add_p2p(uid, receiver, ts, amount, device, ip)
            else:
                world.add_txn(uid, ts, txn_type, amount, device, ip, channel=channel)

    _simulate_loans(world, user, first_day)


def _simulate_loans(world: World, user: dict, first_day: int) -> None:
    """About a third of users borrow; most repay, a few honestly default."""
    cfg, rng = world.cfg, world.rng
    if rng.random() > 0.33 or first_day > cfg.days - 30:
        return
    uid, device, ip = user["user_id"], user["_device"], user["_home_ip"]
    day = int(rng.integers(first_day, min(first_day + 25, cfg.days - 20)))
    principal = float(rng.choice([1000, 1500, 2000, 3000, 5000]))
    while day < cfg.days - 15:
        term = int(rng.choice([15, 30]))
        disbursed = world.ts_on_day(day)
        loan_id = world.add_loan(uid, disbursed, principal, term, device, ip)
        due_day = day + term
        if due_day >= cfg.days:
            break  # still running at snapshot, partially repaid maybe
        if rng.random() < cfg.legit_default_rate:
            # Honest default: usually some partial repayment first.
            if rng.random() < 0.7:
                world.add_repayment(loan_id, uid, world.ts_on_day(day + term // 2),
                                    round(principal * float(rng.uniform(0.2, 0.6)), 2), device, ip)
            break
        total_due = principal * 1.05
        installments = int(rng.integers(1, 3))
        for k in range(installments):
            pay_day = min(due_day - 1, day + int((k + 1) * term / installments) - int(rng.integers(0, 3)))
            world.add_repayment(loan_id, uid, world.ts_on_day(max(day + 1, pay_day)),
                                round(total_due / installments, 2), device, ip)
        day = due_day + int(rng.integers(3, 20))
        principal = min(25_000.0, round(principal * float(rng.uniform(1.1, 1.5)), -2))
