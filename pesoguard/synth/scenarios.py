"""Planted fraud scenarios.

Each scenario writes ordinary-looking rows (logins, transfers, loans) into the
World and records a ground-truth label. The detection layer never reads the
labels; they exist only to measure how well the rules work.
"""

from __future__ import annotations

from datetime import timedelta

from .world import World


class FraudInfra:
    """Devices and IPs controlled by the fraud groups."""

    def __init__(self, world: World):
        start = world.cfg.start
        self.attacker_devices = [world.new_device(start) for _ in range(14)]
        for device_id in self.attacker_devices[:4]:
            world.devices[device_id]["is_emulator"] = True
        self.attacker_ips = [world.new_ip() for _ in range(18)]


def plant_all(world: World, honest: list[dict]) -> None:
    infra = FraudInfra(world)
    mules = plant_mules(world, infra)
    victims_pool = [u for u in honest if world.day_of(u["signup_ts"]) < 5]
    world.rng.shuffle(victims_pool)
    n_ato = world.cfg.scenarios.ato_victims
    n_sim = world.cfg.scenarios.sim_swap_victims
    plant_ato(world, infra, victims_pool[:n_ato], mules)
    plant_sim_swap(world, infra, victims_pool[n_ato:n_ato + n_sim], mules)
    plant_synthetic_rings(world, infra)
    plant_bust_outs(world)
    plant_structuring(world, mules)
    _mule_cash_outs(world, infra, mules)


# --------------------------------------------------------------------- mules
def plant_mules(world: World, infra: FraudInfra) -> list[dict]:
    """New, thin accounts recruited to receive and quickly cash out funds.

    Mule herders often onboard several mules from one handset.
    """
    rng, cfg = world.rng, world.cfg
    mules: list[dict] = []
    remaining = cfg.scenarios.mule_accounts
    while remaining > 0:
        group = min(remaining, int(rng.integers(2, 6)))
        herder_device = world.new_device(cfg.start)
        herder_ip = world.choice(infra.attacker_ips)
        day = int(rng.integers(0, 40))
        for _ in range(group):
            ts = world.ts_on_day(day + int(rng.integers(0, 4)))
            user = world.new_user(ts, herder_device, herder_ip, kyc_level="BASIC")
            user["_device"] = herder_device
            user["_ip"] = herder_ip
            world.add_login(user["user_id"], ts, herder_device, herder_ip)
            # A little cover activity so the account is not completely empty.
            for _ in range(int(rng.integers(0, 4))):
                t = world.ts_on_day(int(rng.integers(world.day_of(ts), cfg.days)))
                world.add_txn(user["user_id"], t, "CASH_IN",
                              float(rng.choice([100, 200, 300, 500])),
                              herder_device, herder_ip, channel="AGENT")
            world.label(user["user_id"], "MONEY_MULE", "PERPETRATOR", ts)
            mules.append(user)
        remaining -= group
    return mules


def _mule_cash_outs(world: World, infra: FraudInfra, mules: list[dict]) -> None:
    """Mules empty most of what they receive within hours."""
    rng = world.rng
    mule_ids = {m["user_id"]: m for m in mules}
    inbound = [t for t in world.transactions
               if t["user_id"] in mule_ids and t["txn_type"] == "P2P_RECEIVE"]
    for txn in inbound:
        mule = mule_ids[txn["user_id"]]
        # Most mules cash out within hours; some wait a day or two.
        if rng.random() < 0.15:
            delay = timedelta(hours=int(rng.integers(26, 60)))
        else:
            delay = timedelta(minutes=int(rng.integers(15, 6 * 60)))
        share = float(rng.uniform(0.85, 0.99))
        world.add_txn(mule["user_id"], txn["txn_ts"] + delay, "CASH_OUT",
                      round(txn["amount"] * share, -1), mule["_device"],
                      world.choice(infra.attacker_ips),
                      channel=world.choice(["AGENT", "BANK_TRANSFER"]))


# ----------------------------------------------------------- account takeover
def plant_ato(world: World, infra: FraudInfra, victims: list[dict], mules: list[dict]) -> None:
    """New device + new IP login, credential change, then a fast drain."""
    rng = world.rng
    for victim in victims:
        uid = victim["user_id"]
        day = int(rng.integers(10, world.cfg.days - 3))
        t0 = world.ts_on_day(day, 0, 24)
        device = world.choice(infra.attacker_devices)
        ip = world.choice(infra.attacker_ips)
        for k in range(int(rng.integers(0, 4))):  # failed password guesses
            world.add_login(uid, t0 - timedelta(minutes=3 * (k + 1)), device, ip, success=False)
        world.add_login(uid, t0, device, ip)
        t1 = t0 + timedelta(minutes=int(rng.integers(2, 15)))
        world.add_event(uid, t1, world.choice(["PASSWORD_RESET", "PHONE_CHANGE", "EMAIL_CHANGE"]),
                        device, ip)
        # About 1 in 6 attackers wait several hours before moving money,
        # which slips past a tight time window (an honest miss).
        lag = timedelta(hours=int(rng.integers(4, 11))) if rng.random() < 0.17 else timedelta(0)
        _drain(world, uid, t1 + lag, device, ip, mules)
        world.label(uid, "ACCOUNT_TAKEOVER", "VICTIM", t0)


def plant_sim_swap(world: World, infra: FraudInfra, victims: list[dict], mules: list[dict]) -> None:
    """SIM swap at a store or online, OTP reset from a new phone, then drain."""
    rng = world.rng
    for victim in victims:
        uid = victim["user_id"]
        day = int(rng.integers(10, world.cfg.days - 3))
        t_swap = world.ts_on_day(day, 9, 20)
        world.add_sim_event(victim, t_swap, "SIM_SWAP", world.choice(["RETAIL_STORE", "ONLINE"]))
        device = world.choice(infra.attacker_devices)
        ip = world.choice(infra.attacker_ips)
        t_reset = t_swap + timedelta(minutes=int(rng.integers(10, 120)))
        world.add_event(uid, t_reset, "OTP_RESET", device, ip)
        world.add_login(uid, t_reset + timedelta(minutes=1), device, ip)
        _drain(world, uid, t_reset, device, ip, mules)
        world.label(uid, "SIM_SWAP_TAKEOVER", "VICTIM", t_swap)


def _drain(world: World, uid: str, after, device, ip, mules: list[dict]) -> None:
    rng = world.rng
    total = float(rng.uniform(6_000, 60_000))
    parts = int(rng.integers(1, 4))
    t = after
    for _ in range(parts):
        t = t + timedelta(minutes=int(rng.integers(3, 25)))
        mule = world.choice(mules)
        world.add_p2p(uid, mule["user_id"], t, round(total / parts, -1), device, ip)


# --------------------------------------------------------- synthetic identity
def plant_synthetic_rings(world: World, infra: FraudInfra) -> None:
    """Fake identities onboarded from the same phones, borrow, never repay."""
    rng, sc = world.rng, world.cfg.scenarios
    for _ in range(sc.synthetic_rings):
        size = int(rng.integers(sc.ring_size_min, sc.ring_size_max + 1))
        ring_devices = [world.choice(infra.attacker_devices[:4])]  # emulators
        ring_devices.append(world.new_device(world.cfg.start))
        ring_ip = world.choice(infra.attacker_ips)
        base_day = int(rng.integers(3, 35))
        base_birth = world.cfg.start - timedelta(days=int(rng.integers(22 * 365, 30 * 365)))
        for _ in range(size):
            signup = world.ts_on_day(base_day + int(rng.integers(0, 5)), 0, 24)
            # Some ring members use a fresh handset, so they do not link up.
            device = world.choice(ring_devices) if rng.random() > 0.2 else world.new_device(signup)
            user = world.new_user(
                signup, device, ring_ip, kyc_level="BASIC",
                birth_date=base_birth + timedelta(days=int(rng.integers(0, 120))),
            )
            uid = user["user_id"]
            world.add_login(uid, signup, device, ring_ip)
            world.add_txn(uid, signup + timedelta(hours=int(rng.integers(1, 48))), "CASH_IN",
                          float(rng.choice([100, 200, 500])), device, ring_ip, channel="AGENT")
            loan_day = world.day_of(signup) + int(rng.integers(2, 9))
            disbursed = world.ts_on_day(loan_day, 0, 24)
            principal = float(rng.choice([3000, 4000, 5000, 7000, 8000]))
            world.add_loan(uid, disbursed, principal, int(rng.choice([15, 30])), device, ring_ip)
            world.add_txn(uid, disbursed + timedelta(minutes=int(rng.integers(5, 180))),
                          "CASH_OUT", round(principal * 0.97, -1), device, ring_ip,
                          channel="AGENT")
            world.label(uid, "SYNTHETIC_IDENTITY", "PERPETRATOR", signup)


# ------------------------------------------------------------------ bust-out
def plant_bust_outs(world: World) -> None:
    """Borrowers who build a clean record, then take a big loan and vanish."""
    rng, cfg = world.rng, world.cfg
    for _ in range(cfg.scenarios.bust_out_accounts):
        signup = cfg.start - timedelta(days=int(rng.integers(20, 200)))
        device = world.new_device(signup)
        ip = world.new_ip()
        user = world.new_user(signup, device, ip, kyc_level="FULL")
        uid = user["user_id"]
        day = int(rng.integers(0, 5))
        principal = float(rng.choice([1000, 1500, 2000]))
        for _ in range(int(rng.integers(3, 5))):
            disbursed = world.ts_on_day(day)
            loan_id = world.add_loan(uid, disbursed, principal, 15, device, ip)
            world.add_login(uid, disbursed, device, ip)
            pay_day = day + int(rng.integers(6, 14))
            world.add_repayment(loan_id, uid, world.ts_on_day(pay_day), principal * 1.05, device, ip)
            # Light cover spending keeps the account looking healthy.
            for _ in range(int(rng.integers(2, 6))):
                world.add_txn(uid, world.ts_on_day(int(rng.integers(day, pay_day + 1))),
                              "MERCHANT_PAY", float(rng.integers(100, 900)), device, ip, channel="QR")
            day = pay_day + int(rng.integers(1, 4))
            previous = principal
            principal = round(principal * float(rng.uniform(1.6, 2.2)), -2)
        final_day = min(day + int(rng.integers(1, 6)), cfg.days - 20)
        disbursed = world.ts_on_day(final_day)
        if rng.random() < 0.2:
            big = previous * float(rng.uniform(1.4, 2.2))  # a patient fraudster
        else:
            big = max(principal, 15_000.0) * float(rng.uniform(1.5, 2.5))
        big = round(min(big, 40_000.0), -2)
        world.add_loan(uid, disbursed, big, 15, device, ip)
        world.add_txn(uid, disbursed + timedelta(minutes=int(rng.integers(10, 120))), "CASH_OUT",
                      round(big * 0.98, -1), device, ip, channel="BANK_TRANSFER")
        world.label(uid, "BUST_OUT", "PERPETRATOR", disbursed)


# --------------------------------------------------------------- structuring
def plant_structuring(world: World, mules: list[dict]) -> None:
    """Repeated cash-ins just below an (illustrative) reporting threshold."""
    rng, cfg = world.rng, world.cfg
    threshold = cfg.reporting_threshold
    for _ in range(cfg.scenarios.structuring_accounts):
        signup = cfg.start - timedelta(days=int(rng.integers(10, 300)))
        device = world.new_device(signup)
        ip = world.new_ip()
        user = world.new_user(signup, device, ip, kyc_level="FULL")
        uid = user["user_id"]
        day = int(rng.integers(5, cfg.days - 12))
        stamps = []
        for _ in range(int(rng.integers(5, 13))):
            ts = world.ts_on_day(day + int(rng.integers(0, 8)))
            stamps.append(ts)
            amount = round(float(rng.uniform(0.9, 0.9999)) * threshold, -1)
            world.add_txn(uid, ts, "CASH_IN", min(amount, threshold - 10), device, ip,
                          channel=world.choice(["AGENT", "OTC", "AGENT"]))
        # Funds are moved on to a few accounts soon after.
        for _ in range(int(rng.integers(2, 5))):
            ts = world.ts_on_day(day + int(rng.integers(8, 11)))
            world.add_p2p(uid, world.choice(mules)["user_id"], ts,
                          round(float(rng.uniform(40_000, 120_000)), -2), device, ip)
        world.label(uid, "STRUCTURING", "PERPETRATOR", min(stamps))
