"""The World holds every synthetic record and the helpers that create them.

Normal behaviour lives in ``population.py`` and fraud scenarios live in
``scenarios.py``; both write into a single ``World`` so IDs stay consistent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

from .config import GenConfig

FIRST_NAMES = [
    "Juan", "Maria", "Jose", "Ana", "Mark", "Angelica", "John Paul", "Kristine",
    "Jerome", "Joy", "Rafael", "Patricia", "Carlo", "Camille", "Miguel", "Bea",
    "Paolo", "Nicole", "Christian", "Jasmine", "Joshua", "Andrea", "Kevin",
    "Rhea", "Ramon", "Liza", "Gabriel", "Trisha", "Daniel", "Mae", "Vincent",
    "Erika", "Jericho", "Hazel", "Noel", "Grace", "Adrian", "Marites", "Enzo",
    "Lourdes",
]
LAST_NAMES = [
    "Santos", "Reyes", "Cruz", "Bautista", "Ocampo", "Garcia", "Mendoza",
    "Torres", "Tomas", "Andrada", "Castillo", "Flores", "Villanueva", "Ramos",
    "Castro", "Rivera", "Aquino", "Navarro", "Salazar", "Mercado", "Dela Cruz",
    "De Leon", "Gonzales", "Lopez", "Pascual", "Soriano", "Domingo", "Manalo",
    "Fernandez", "Valdez", "Gutierrez", "Aguilar", "Lim", "Tan", "Sy",
]
CITIES = [
    ("Quezon City", "NCR"), ("Manila", "NCR"), ("Makati", "NCR"),
    ("Pasig", "NCR"), ("Taguig", "NCR"), ("Caloocan", "NCR"),
    ("San Juan", "NCR"), ("Antipolo", "Region IV-A"), ("Bacoor", "Region IV-A"),
    ("Calamba", "Region IV-A"), ("Angeles", "Region III"),
    ("San Fernando", "Region III"), ("Cebu City", "Region VII"),
    ("Mandaue", "Region VII"), ("Davao City", "Region XI"),
    ("Iloilo City", "Region VI"), ("Bacolod", "Region VI"),
    ("Cagayan de Oro", "Region X"), ("Baguio", "CAR"), ("Naga", "Region V"),
]
DEVICE_MODELS = [
    ("Samsung Galaxy A15", "Android"), ("Samsung Galaxy A55", "Android"),
    ("Xiaomi Redmi 13", "Android"), ("realme C67", "Android"),
    ("OPPO A79", "Android"), ("vivo Y28", "Android"), ("Infinix Hot 40", "Android"),
    ("iPhone 13", "iOS"), ("iPhone 15", "iOS"), ("iPhone 11", "iOS"),
]


@dataclass
class World:
    cfg: GenConfig
    rng: np.random.Generator = field(init=False)

    users: list[dict] = field(default_factory=list)
    devices: dict[str, dict] = field(default_factory=dict)
    logins: list[dict] = field(default_factory=list)
    account_events: list[dict] = field(default_factory=list)
    sim_events: list[dict] = field(default_factory=list)
    transactions: list[dict] = field(default_factory=list)
    loans: list[dict] = field(default_factory=list)
    repayments: list[dict] = field(default_factory=list)
    labels: list[dict] = field(default_factory=list)

    # Shared mobile-carrier IPs (CGNAT): thousands of honest users can sit
    # behind the same public IP, which is a classic false-positive trap.
    carrier_ips: list[str] = field(default_factory=list)

    _seq: dict[str, int] = field(default_factory=dict)
    _used_ips: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.cfg.seed)
        self.carrier_ips = [self.new_ip() for _ in range(60)]

    # ------------------------------------------------------------------ ids
    def next_id(self, prefix: str, width: int = 6) -> str:
        n = self._seq.get(prefix, 0) + 1
        self._seq[prefix] = n
        return f"{prefix}{n:0{width}d}"

    # ------------------------------------------------------------- helpers
    def choice(self, seq):
        return seq[int(self.rng.integers(len(seq)))]

    def ts_on_day(self, day: int, hour_lo: int = 7, hour_hi: int = 23) -> datetime:
        """A timestamp on simulation day ``day`` between the given hours."""
        seconds = self.rng.integers(hour_lo * 3600, hour_hi * 3600)
        return self.cfg.start + timedelta(days=int(day), seconds=int(seconds))

    def day_of(self, ts: datetime) -> int:
        return (ts - self.cfg.start).days

    def new_ip(self) -> str:
        # Documentation ranges (RFC 5737) and the shared carrier block
        # 100.64.0.0/10 (RFC 6598) keep every address obviously synthetic.
        while True:
            block = self.choice(["192.0.2", "198.51.100", "203.0.113"])
            ip = f"{block}.{int(self.rng.integers(1, 255))}"
            if self.rng.random() < 0.7:
                ip = (
                    f"100.{int(self.rng.integers(64, 128))}."
                    f"{int(self.rng.integers(0, 256))}.{int(self.rng.integers(1, 255))}"
                )
            if ip not in self._used_ips:
                self._used_ips.add(ip)
                return ip

    def new_msisdn(self) -> str:
        # "555" in the middle marks the numbers as fictional.
        return f"09{int(self.rng.integers(10, 99))}555{int(self.rng.integers(0, 10000)):04d}"

    def new_device(self, first_seen: datetime) -> str:
        device_id = self.next_id("D")
        model, os_name = self.choice(DEVICE_MODELS)
        self.devices[device_id] = {
            "device_id": device_id,
            "device_model": model,
            "os": os_name,
            "first_seen_ts": first_seen,
            "is_emulator": False,
        }
        return device_id

    def new_user(
        self,
        signup_ts: datetime,
        device_id: str,
        ip: str,
        kyc_level: str = "FULL",
        name: tuple[str, str] | None = None,
        birth_date: datetime | None = None,
    ) -> dict:
        user_id = self.next_id("U")
        first, last = name or (self.choice(FIRST_NAMES), self.choice(LAST_NAMES))
        city, region = self.choice(CITIES)
        if birth_date is None:
            age_days = int(self.rng.integers(19 * 365, 62 * 365))
            birth_date = self.cfg.start - timedelta(days=age_days)
        slug = f"{first}.{last}".lower().replace(" ", "")
        user = {
            "user_id": user_id,
            "full_name": f"{first} {last}",
            "birth_date": birth_date.date(),
            "msisdn": self.new_msisdn(),
            "email": f"{slug}{int(self.rng.integers(1, 999))}@example.com",
            "city": city,
            "region": region,
            "signup_ts": signup_ts,
            "signup_device_id": device_id,
            "signup_ip": ip,
            "kyc_level": kyc_level,
        }
        self.users.append(user)
        return user

    def add_login(self, user_id, ts, device_id, ip, success=True) -> None:
        self.logins.append(
            {
                "login_id": self.next_id("L", 8),
                "user_id": user_id,
                "login_ts": ts,
                "device_id": device_id,
                "ip_address": ip,
                "success": success,
            }
        )

    def add_event(self, user_id, ts, event_type, device_id, ip) -> None:
        self.account_events.append(
            {
                "event_id": self.next_id("E", 7),
                "user_id": user_id,
                "event_ts": ts,
                "event_type": event_type,
                "device_id": device_id,
                "ip_address": ip,
            }
        )

    def add_sim_event(self, user: dict, ts, event_type, channel) -> None:
        self.sim_events.append(
            {
                "sim_event_id": self.next_id("S", 6),
                "msisdn": user["msisdn"],
                "event_ts": ts,
                "event_type": event_type,
                "channel": channel,
            }
        )

    def add_txn(
        self,
        user_id: str,
        ts: datetime,
        txn_type: str,
        amount: float,
        device_id: str | None,
        ip: str | None,
        channel: str = "APP",
        counterparty: str | None = None,
        transfer_id: str | None = None,
    ) -> None:
        direction = "IN" if txn_type in {
            "CASH_IN", "P2P_RECEIVE", "LOAN_DISBURSEMENT"
        } else "OUT"
        self.transactions.append(
            {
                "txn_id": self.next_id("T", 8),
                "transfer_id": transfer_id,
                "user_id": user_id,
                "txn_ts": ts,
                "txn_type": txn_type,
                "direction": direction,
                "amount": round(float(amount), 2),
                "counterparty_user_id": counterparty,
                "channel": channel,
                "device_id": device_id,
                "ip_address": ip,
            }
        )

    def add_p2p(self, sender, receiver, ts, amount, device_id, ip) -> None:
        """A wallet-to-wallet transfer, written as two ledger rows."""
        transfer_id = self.next_id("X", 7)
        self.add_txn(sender, ts, "P2P_SEND", amount, device_id, ip,
                     counterparty=receiver, transfer_id=transfer_id)
        self.add_txn(receiver, ts, "P2P_RECEIVE", amount, None, None,
                     counterparty=sender, transfer_id=transfer_id)

    def add_loan(self, user_id, disbursed_ts, principal, term_days, device_id, ip) -> str:
        loan_id = self.next_id("N", 6)
        fee = round(principal * 0.05, 2)
        self.loans.append(
            {
                "loan_id": loan_id,
                "user_id": user_id,
                "disbursed_ts": disbursed_ts,
                "principal": round(float(principal), 2),
                "fee": fee,
                "term_days": int(term_days),
                "due_ts": disbursed_ts + timedelta(days=int(term_days)),
            }
        )
        self.add_txn(user_id, disbursed_ts, "LOAN_DISBURSEMENT", principal,
                     device_id, ip, channel="LENDING")
        return loan_id

    def add_repayment(self, loan_id, user_id, ts, amount, device_id, ip) -> None:
        self.repayments.append(
            {
                "repayment_id": self.next_id("R", 6),
                "loan_id": loan_id,
                "repaid_ts": ts,
                "amount": round(float(amount), 2),
            }
        )
        self.add_txn(user_id, ts, "LOAN_REPAYMENT", amount, device_id, ip,
                     channel="LENDING")

    def label(self, user_id, fraud_type, role, ts) -> None:
        self.labels.append(
            {
                "user_id": user_id,
                "fraud_type": fraud_type,
                "role": role,
                "fraud_start_ts": ts,
            }
        )
