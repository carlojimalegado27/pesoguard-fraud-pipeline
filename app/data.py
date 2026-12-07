"""Read-only access to the DuckDB warehouse, cached for the Streamlit session."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pesoguard.pipeline import run  # noqa: E402

DB_PATH = run.DB_PATH


def ensure_warehouse() -> None:
    """Build the warehouse on first launch (e.g. a fresh Streamlit Cloud deploy)."""
    if _warehouse_ready():
        return
    with st.status("Building the demo warehouse. This takes about a minute the first time.",
                   expanded=True) as status:
        # Each step runs in its own process so no write connection to the
        # DuckDB file stays open inside the app, which only reads.
        for message, step in [
            ("Generating 91 days of synthetic wallet and lending activity", "step_generate"),
            ("Loading raw files into DuckDB", "step_ingest"),
            ("Running dbt models and data tests", "step_transform"),
        ]:
            st.write(message)
            subprocess.run(
                [sys.executable, "-c", f"from pesoguard.pipeline import run; run.{step}()"],
                cwd=ROOT, check=True,
            )
        status.update(label="Warehouse ready", state="complete", expanded=False)
    st.cache_data.clear()


def _warehouse_ready() -> bool:
    if not DB_PATH.exists():
        return False
    try:
        with duckdb.connect(str(DB_PATH), read_only=True) as con:
            con.execute("select 1 from analytics.fct_account_risk limit 1")
        return True
    except duckdb.Error:
        return False


@st.cache_data(show_spinner=False)
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql, list(params)).df()


def accounts_at_risk() -> pd.DataFrame:
    return query("select * from analytics.fct_account_risk order by risk_score desc, amount_at_risk desc")


def alerts() -> pd.DataFrame:
    return query("select * from analytics.fct_alerts")


def daily_kpis() -> pd.DataFrame:
    return query("select * from analytics.fct_daily_kpis order by activity_date")


def rule_catalog() -> pd.DataFrame:
    return query("select * from analytics.rule_catalog order by rule_code")


def account(user_id: str) -> pd.Series | None:
    df = query("select * from analytics.dim_accounts where user_id = ?", (user_id,))
    return None if df.empty else df.iloc[0]


def account_alerts(user_id: str) -> pd.DataFrame:
    return query("select * from analytics.fct_alerts where user_id = ? order by alert_ts", (user_id,))


def account_timeline(user_id: str) -> pd.DataFrame:
    """Every event on the account, in one long table with plain-language details."""
    return query("""
        select login_ts as ts, 'Login' as lane,
               case when is_new_device then 'Login from new device ' || device_id
                    else 'Login on ' || device_id end as detail,
               null::double as amount, device_id, ip_address, is_new_device as notable
        from intermediate.int_logins_enriched where user_id = ?
        union all
        select event_ts, 'Account change',
               case event_type
                   when 'PASSWORD_RESET' then 'Password reset'
                   when 'PHONE_CHANGE' then 'Phone number changed'
                   when 'EMAIL_CHANGE' then 'Email changed'
                   when 'OTP_RESET' then 'OTP reset'
                   else event_type end || ' on ' || device_id,
               null, device_id, ip_address, true
        from staging.stg_account_events where user_id = ?
        union all
        select s.event_ts, 'SIM', 'SIM swap ' || case s.channel when 'ONLINE' then 'requested online'
                                                     else 'done at a store' end,
               null, null, null, true
        from staging.stg_sim_events s
        join staging.stg_users u on u.msisdn = s.msisdn
        where u.user_id = ?
        union all
        select txn_ts,
               case when txn_type like 'LOAN%' then 'Loan'
                    when direction = 'IN' then 'Money in' else 'Money out' end,
               case txn_type
                   when 'P2P_SEND' then 'Sent to ' || counterparty_user_id
                   when 'P2P_RECEIVE' then 'Received from ' || counterparty_user_id
                   when 'CASH_IN' then 'Cash-in via ' || lower(replace(channel, '_', ' '))
                   when 'CASH_OUT' then 'Cash-out via ' || lower(replace(channel, '_', ' '))
                   when 'MERCHANT_PAY' then 'QR payment to a merchant'
                   when 'BILLS_PAY' then 'Bills payment'
                   when 'LOAN_DISBURSEMENT' then 'Loan disbursed'
                   when 'LOAN_REPAYMENT' then 'Loan repayment'
                   else txn_type end,
               amount::double, device_id, ip_address, amount >= 5000
        from staging.stg_transactions where user_id = ?
        order by ts
    """, (user_id, user_id, user_id, user_id))


def ring_members(ring_id: str) -> pd.DataFrame:
    return query("""
        select a.user_id, a.full_name, a.signup_ts, a.kyc_level, a.loans_defaulted,
               r.risk_score, r.risk_band, r.top_reason
        from analytics.dim_accounts a
        left join analytics.fct_account_risk r using (user_id)
        where a.ring_id = ?
        order by r.risk_score desc nulls last
    """, (ring_id,))


def ring_links(ring_id: str) -> pd.DataFrame:
    return query("""
        select e.user_id, e.entity_type, e.entity_id, e.accounts_sharing, e.is_emulator
        from intermediate.int_shared_entities e
        join intermediate.int_account_rings r using (user_id)
        where r.ring_id = ? and e.accounts_sharing >= 2
          and not (e.entity_type = 'SIGNUP_IP' and e.accounts_sharing > 15)
    """, (ring_id,))


def rings_summary() -> pd.DataFrame:
    return query("""
        select r.ring_id, any_value(r.ring_size) as accounts,
               any_value(r.shared_devices) as shared_devices,
               any_value(r.shared_ips) as shared_ips,
               bool_or(r.uses_emulator) as uses_emulator,
               count(f.user_id) as flagged_accounts,
               coalesce(sum(f.amount_at_risk), 0) as amount_at_risk,
               sum(a.loans_defaulted) as loans_defaulted
        from intermediate.int_account_rings r
        join analytics.dim_accounts a using (user_id)
        left join analytics.fct_account_risk f using (user_id)
        group by 1
        having count(*) >= 3
        order by flagged_accounts desc, accounts desc
    """)


def rule_performance() -> pd.DataFrame:
    return query("""
        select p.*, c.fraud_family, c.severity, c.description
        from analytics.eval_rule_performance p
        join analytics.rule_catalog c using (rule_code)
        order by rule_code
    """)


def flagged_accuracy() -> pd.Series:
    """Account-level counts: flagged accounts that were and were not planted fraud."""
    return query("""
        select count(*) as flagged,
               count(l.user_id) as fraud,
               count(*) - count(l.user_id) as honest
        from analytics.fct_account_risk r
        left join (select distinct user_id from ground_truth.fraud_labels) l using (user_id)
    """).iloc[0]


def detection_recall() -> pd.DataFrame:
    return query("select * from analytics.eval_detection_recall")


def pipeline_stats() -> pd.DataFrame:
    return query("""
        select table_name, row_count, loaded_at
        from raw._load_log
        qualify row_number() over (partition by table_name order by loaded_at desc) = 1
        order by table_name
    """)
