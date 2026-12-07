import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data
import theme

t = theme.tokens()
colors = theme.family_colors()

risk = data.accounts_at_risk()
options = risk["user_id"].tolist()
labels = dict(zip(risk["user_id"], risk["full_name"] + "  (" + risk["user_id"] + ")", strict=True))

# A link like case_file?account=U001234 opens that account directly.
linked = st.query_params.get("account")
if linked in options:
    st.session_state["case_user_id"] = linked
default = st.session_state.get("case_user_id", options[0])
index = options.index(default) if default in options else 0

st.title("Case file")
pick_col, _ = st.columns([1, 2])
user_id = pick_col.selectbox("Flagged account", options, index=index, format_func=labels.get,
                             placeholder="Type a name or account ID")
st.session_state["case_user_id"] = user_id
if st.query_params.get("account") != user_id:
    st.query_params["account"] = user_id

acct = data.account(user_id)
row = risk.set_index("user_id").loc[user_id]
acct_alerts = data.account_alerts(user_id)
timeline = data.account_timeline(user_id)

# ------------------------------------------------------------------ header
st.markdown(
    f'<div class="case-head">{theme.score_ring(row["risk_score"], row["risk_band"])}'
    f'<div><h1>{html.escape(acct["full_name"])}</h1>'
    f'<div class="meta">{theme.band_html(row["risk_band"])}<span>Risk score {row["risk_score"]:.0f} of 100. '
    f'{user_id}, {acct["kyc_level"].lower()} KYC, {acct["city"]}, opened {acct["signup_ts"]:%-d %b %Y}.</span></div>'
    f"</div></div>",
    unsafe_allow_html=True,
)

left, right = st.columns([1.65, 1], gap="large")

with left:
    st.subheader("Why it was flagged")
    for a in acct_alerts.itertuples():
        st.markdown(
            f'<div class="evidence" style="--c:{colors.get(a.fraud_family, t["muted"])}">'
            f'<div class="rule">{a.rule_code} {a.rule_name}<span>{a.alert_ts:%-d %b, %-I:%M %p}</span></div>'
            f'<div class="what">{html.escape(a.evidence)}</div>'
            f'<div class="meta">{a.fraud_family}, {a.severity.lower()} severity</div></div>',
            unsafe_allow_html=True,
        )

with right, st.container(border=True):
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
        if st.button("Open this ring", icon=":material/hub:", use_container_width=True):
            st.session_state["ring_id"] = acct["ring_id"]
            st.switch_page("app_pages/rings.py")

# ---------------------------------------------------------------- timeline
st.subheader("What happened")
key = acct_alerts.sort_values(["weight", "alert_ts"], ascending=[False, True]).iloc[0]
span = st.segmented_control(
    "Time range", ["Key moment", "Around the alerts", "All activity"], default="Key moment",
    label_visibility="collapsed",
)
span = span or "Key moment"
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

if view.empty:
    st.info("No activity was recorded in this range. Choose All activity to see the full history.")
    st.stop()

seq_col, chart_col = st.columns([5, 6], gap="large") if span == "Key moment" else (None, st.container())

notable = view[view["notable"].fillna(False).astype(bool)]
if seq_col is not None:
    with seq_col:
        st.caption(f"{key['alert_ts']:%-d %b %Y}, the hours around {key['rule_code']} {key['rule_name']}")
        if notable.empty:
            st.caption("No notable events in this window.")
        else:
            first = notable["ts"].iloc[0]
            steps = []
            for ev in notable.head(12).itertuples():
                offset = int((ev.ts - first).total_seconds() // 60)
                when = "start" if offset == 0 else f"+{offset} min" if offset < 120 else f"+{offset / 60:.1f} h"
                amount = f", <b>{theme.peso(ev.amount)}</b>" if ev.amount == ev.amount and ev.amount else ""
                steps.append(f"<div class='step'><span class='t'>{ev.ts:%-I:%M %p}</span>"
                             f"<span class='o'>{when}</span><span>{html.escape(ev.detail)}{amount}</span></div>")
            st.markdown(f"<div class='seq' style='--accent:{t['accent']}'>{''.join(steps)}</div>",
                        unsafe_allow_html=True)

with chart_col:
    lanes = [lane for lane in theme.LANE_ORDER if lane in set(view["lane"])]
    lane_y = {lane: i for i, lane in enumerate(reversed(lanes))}
    styles = {
        "Login": ("circle", t["login"]), "Account change": ("diamond", t["accent"]),
        "SIM": ("star", t["accent"]), "Money in": ("circle", t["money_in"]),
        "Money out": ("circle", t["money_out"]), "Loan": ("square", t["loan"]),
    }
    biggest = max(float(view["amount"].max() or 0), 1.0)
    fig = go.Figure()
    for lane in lanes:
        part = view[view["lane"] == lane]
        amount = part["amount"].fillna(0)
        size = np.where(amount > 0, 8 + 14 * np.sqrt(amount / biggest), 12)
        hover = np.where(part["amount"].notna(),
                         part["detail"] + "<br><b>" + part["amount"].map(theme.peso) + "</b>", part["detail"])
        is_notable = part["notable"].fillna(False).astype(bool)
        fig.add_scatter(
            x=part["ts"], y=[lane_y[lane]] * len(part), mode="markers", name=lane, showlegend=False,
            marker=dict(symbol=styles[lane][0], color=styles[lane][1], size=size, opacity=0.95,
                        line=dict(color=np.where(is_notable, t["ink"], "rgba(0,0,0,0)"), width=1.5)),
            customdata=hover, hovertemplate="%{x|%-d %b %Y, %-I:%M %p}<br>%{customdata}<extra></extra>",
        )
    shown = acct_alerts[(acct_alerts["alert_ts"] >= t0) & (acct_alerts["alert_ts"] <= t1)].sort_values("alert_ts")
    gap = (t1 - t0) / 40
    groups: list[list] = []
    for a in shown.itertuples():
        if groups and a.alert_ts - groups[-1][-1].alert_ts <= gap:
            groups[-1].append(a)
        else:
            groups.append([a])
    for i, group in enumerate(groups):
        x = group[0].alert_ts
        fig.add_vline(x=x, line=dict(color=t["muted"], width=1, dash="dot"))
        fig.add_annotation(x=x, y=len(lanes) - 0.45 + 0.34 * (i % 2), yanchor="bottom", showarrow=False,
                           text=", ".join(a.rule_code for a in group), font=dict(size=12, color=t["ink"]))
    theme.style_fig(fig, 140 + 50 * len(lanes))
    fig.update_layout(margin=dict(l=4, r=12, t=44, b=4), hovermode="closest")
    short = {"Account change": "Account"}
    fig.update_yaxes(tickvals=list(lane_y.values()), ticktext=[short.get(k, k) for k in lane_y],
                     range=[-0.6, len(lanes) - 0.1], showgrid=True)
    fig.update_xaxes(nticks=6)
    if span == "Key moment":
        fig.update_xaxes(range=[t0, t1], tickformat="%-I %p")
    theme.chart(fig)
    st.caption("Dotted lines mark when rules fired. Outlined markers are notable: new devices, credential "
               "changes and amounts of ₱5,000 or more. Bigger circles mean more money.")

with st.expander(f"Event log, {len(view):,} events"):
    st.dataframe(
        view[["ts", "lane", "detail", "amount", "device_id", "ip_address"]],
        hide_index=True, use_container_width=True,
        column_config={
            "ts": st.column_config.DatetimeColumn("When", format="D MMM YYYY, h:mm A"),
            "lane": "Type", "detail": "What happened",
            "amount": st.column_config.NumberColumn("Amount", format="₱%,.0f"),
            "device_id": "Device", "ip_address": "IP address",
        },
    )
