import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data
import theme

PAPER_BG = theme.SURFACE

risk = data.accounts_at_risk()
options = risk["user_id"].tolist()
labels = dict(zip(risk["user_id"], risk["full_name"] + " (" + risk["user_id"] + ")", strict=True))

default = st.session_state.get("case_user_id", options[0])
index = options.index(default) if default in options else 0
pick_col, _ = st.columns([1, 2])
user_id = pick_col.selectbox("Account", options, index=index, format_func=labels.get,
                             help="Only flagged accounts are listed. Type to search.")
st.session_state["case_user_id"] = user_id

acct = data.account(user_id)
row = risk.set_index("user_id").loc[user_id]
acct_alerts = data.account_alerts(user_id)
timeline = data.account_timeline(user_id)

# ------------------------------------------------------------------ header
st.title(acct["full_name"])
st.markdown(
    f"{theme.band_html(row['risk_band'])}, risk score **{row['risk_score']:.0f}** of 100 "
    f"&nbsp;&nbsp; <span style='color:{theme.INK_MUTED}'>{user_id}, {acct['kyc_level'].lower()} KYC, "
    f"{acct['city']}, account opened {acct['signup_ts']:%-d %b %Y}</span>",
    unsafe_allow_html=True,
)

left, right = st.columns([1.6, 1], gap="large")

with left:
    st.subheader("Why it was flagged")
    for a in acct_alerts.itertuples():
        color = theme.FAMILY_COLOR.get(a.fraud_family, theme.RULE)
        st.markdown(
            f'<div class="evidence" style="--c:{color}">'
            f'<div class="rule">{a.rule_code} {a.rule_name}</div>'
            f'<div class="what">{a.evidence}</div>'
            f'<div class="meta">{a.fraud_family}, {a.severity.lower()} severity, '
            f'{a.alert_ts:%-d %b %Y %-I:%M %p}</div></div>',
            unsafe_allow_html=True,
        )

with right:
    st.subheader("Account facts")
    facts = [
        ("Money in", theme.peso(acct["total_in"])),
        ("Money out", theme.peso(acct["total_out"])),
        ("Transactions", f"{acct['txn_count']:,}"),
        ("Phones used", f"{acct['devices_used']}"),
        ("Loans taken", f"{acct['loans_taken']}"),
        ("Loans defaulted", f"{acct['loans_defaulted']}"),
        ("Account age", f"{acct['account_age_days']} days"),
    ]
    st.markdown('<dl class="facts">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts) + "</dl>",
                unsafe_allow_html=True)
    if isinstance(acct["ring_id"], str):
        st.markdown(f"Linked to **{acct['ring_id']}**, a group of {int(acct['ring_size'])} accounts "
                    "that share phones or signup IPs.")
        if st.button("Open this ring", icon=":material/hub:"):
            st.session_state["ring_id"] = acct["ring_id"]
            st.switch_page("app_pages/rings.py")

# ---------------------------------------------------------------- timeline
st.divider()
st.subheader("What happened")

key = acct_alerts.sort_values(["weight", "alert_ts"], ascending=[False, True]).iloc[0]
span = st.segmented_control(
    "Time range", ["Key moment", "Around the alerts", "All activity"], default="Key moment",
    label_visibility="collapsed",
    help="Key moment zooms to the hours around the strongest alert.",
)
if span == "Key moment":
    nearby = acct_alerts[(acct_alerts["alert_ts"] - key["alert_ts"]).abs() <= pd.Timedelta(hours=24)]
    t0 = nearby["alert_ts"].min() - pd.Timedelta(hours=1)
    t1 = nearby["alert_ts"].max() + pd.Timedelta(hours=3)
elif span == "Around the alerts":
    t0 = acct_alerts["alert_ts"].min() - pd.Timedelta(days=2)
    t1 = acct_alerts["alert_ts"].max() + pd.Timedelta(days=2)
else:
    t0, t1 = timeline["ts"].min(), timeline["ts"].max()
view = timeline[(timeline["ts"] >= t0) & (timeline["ts"] <= t1)]
if span == "Key moment":
    st.caption(f"{key['alert_ts']:%-d %b %Y}: the hours around {key['rule_code']} {key['rule_name']}.")

if view.empty:
    st.info("No recorded activity in this range. Switch to All activity.")
else:
    lanes = [lane for lane in theme.LANE_ORDER if lane in set(view["lane"])]
    lane_y = {lane: i for i, lane in enumerate(reversed(lanes))}
    fig = go.Figure()
    styles = {
        "Login": dict(symbol="circle", color="#8C99A4"),
        "Account change": dict(symbol="diamond", color=theme.BRAND),
        "SIM": dict(symbol="star", color=theme.BRAND),
        "Money in": dict(symbol="circle", color="#257de0"),
        "Money out": dict(symbol="circle", color="#f47230"),
        "Loan": dict(symbol="square", color="#00b894"),
    }
    for lane in lanes:
        part = view[view["lane"] == lane]
        amount = part["amount"].fillna(0)
        size = np.where(amount > 0, 8 + 14 * np.sqrt(amount / max(view["amount"].max() or 1, 1)), 11)
        hover = np.where(
            part["amount"].notna(),
            part["detail"] + "<br><b>" + part["amount"].map(lambda v: theme.peso(v)) + "</b>",
            part["detail"],
        )
        notable = part["notable"].fillna(False).astype(bool)
        fig.add_scatter(
            x=part["ts"], y=[lane_y[lane]] * len(part), mode="markers", name=lane,
            marker=dict(symbol=styles[lane]["symbol"], color=styles[lane]["color"], size=size,
                        line=dict(color=np.where(notable, theme.INK, theme.SURFACE), width=1.5),
                        opacity=0.9),
            customdata=hover, hovertemplate="%{x|%-d %b %Y, %-I:%M %p}<br>%{customdata}<extra></extra>",
            showlegend=False,
        )
    # Alerts that fire close together share one marker line and label.
    shown = acct_alerts[(acct_alerts["alert_ts"] >= t0) & (acct_alerts["alert_ts"] <= t1)]
    shown = shown.sort_values("alert_ts")
    gap = (t1 - t0) / 40
    groups: list[list] = []
    for a in shown.itertuples():
        if groups and a.alert_ts - groups[-1][-1].alert_ts <= gap:
            groups[-1].append(a)
        else:
            groups.append([a])
    for i, group in enumerate(groups):
        x = group[0].alert_ts
        fig.add_vline(x=x, line=dict(color=theme.INK_MUTED, width=1, dash="dot"))
        fig.add_annotation(x=x, y=len(lanes) - 0.45 + 0.32 * (i % 2), text=", ".join(a.rule_code for a in group),
                           showarrow=False, font=dict(size=12, color=theme.INK), bgcolor=PAPER_BG,
                           yanchor="bottom")
    fig.update_yaxes(tickvals=list(lane_y.values()), ticktext=list(lane_y.keys()),
                     range=[-0.6, len(lanes) - 0.1], gridcolor="#EDF0F2")
    fig.update_layout(height=130 + 52 * len(lanes), margin=dict(l=8, r=8, t=44, b=8),
                      hovermode="closest")
    if span == "Key moment":
        fig.update_xaxes(range=[t0, t1], tickformat="%-I:%M %p<br>%-d %b")
    st.plotly_chart(fig, use_container_width=True, config=theme.PLOTLY_CONFIG)
    st.caption("Dotted lines mark when each rule fired. Outlined markers are the notable events: "
               "new devices, credential changes and amounts of ₱5,000 or more. Bigger circles move more money.")

    notable = view[view["notable"].fillna(False).astype(bool)]
    if span == "Key moment" and not notable.empty:
        st.markdown("**Sequence**")
        first = notable["ts"].iloc[0]
        steps = []
        for ev in notable.head(12).itertuples():
            offset = int((ev.ts - first).total_seconds() // 60)
            when = "start" if offset == 0 else f"+{offset} min" if offset < 120 else f"+{offset / 60:.1f} h"
            amount = f", <b>{theme.peso(ev.amount)}</b>" if ev.amount == ev.amount and ev.amount else ""
            steps.append(f"<div class='step'><span class='t'>{ev.ts:%-I:%M %p}</span><span class='o'>{when}</span>"
                         f"<span>{ev.detail}{amount}</span></div>")
        st.markdown(f"<div class='seq'>{''.join(steps)}</div>", unsafe_allow_html=True)

    with st.expander(f"Event log ({len(view):,} events)"):
        log = view[["ts", "lane", "detail", "amount", "device_id", "ip_address"]]
        st.dataframe(
            log, hide_index=True, use_container_width=True,
            column_config={
                "ts": st.column_config.DatetimeColumn("When", format="D MMM YYYY, h:mm a"),
                "lane": "Type", "detail": "What happened",
                "amount": st.column_config.NumberColumn("Amount", format="₱%,.0f"),
                "device_id": "Device", "ip_address": "IP address",
            },
        )
