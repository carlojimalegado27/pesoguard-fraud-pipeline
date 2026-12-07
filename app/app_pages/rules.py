import html

import plotly.graph_objects as go
import streamlit as st

import data
import theme

t = theme.tokens()
colors = theme.family_colors()
perf = data.rule_performance()
recall = data.detection_recall()

st.title("Rule performance")
st.markdown(
    '<p class="sub">Because the data is generated, we know which accounts were planted as fraud. '
    "That lets us score each rule the way a fraud team would after investigations close: how "
    "many of its flags were right, and how much of each fraud type it caught.</p>",
    unsafe_allow_html=True,
)

acc = data.flagged_accuracy()
overall_recall = recall["detected_accounts"].sum() / recall["planted_accounts"].sum()
theme.kpi_strip([
    {"label": "Flagged accounts that were fraud", "value": f"{acc.fraud / acc.flagged:.0%}",
     "note": f"{int(acc.fraud)} of {int(acc.flagged)} flagged"},
    {"label": "Planted fraud caught", "value": f"{overall_recall:.0%}",
     "note": f"{int(recall['detected_accounts'].sum())} of {int(recall['planted_accounts'].sum())} planted"},
    {"label": "Honest accounts flagged", "value": f"{int(acc.honest)}", "note": "look-alikes an analyst clears"},
    {"label": "Alerts raised", "value": f"{int(data.alerts().shape[0]):,}",
     "note": f"by {len(perf)} rules, each with written evidence"},
])

left, right = st.columns(2, gap="large")
with left, st.container(border=True):
    st.subheader("Precision by rule")
    st.caption("Share of each rule's flagged accounts that were planted fraud.")
    p = perf.sort_values("precision")
    fig = go.Figure(go.Bar(
        y=p["rule_code"] + " " + p["rule_name"], x=p["precision"], orientation="h",
        marker=dict(color=t["accent"]),
        text=[f"{v:.0%}" for v in p["precision"]], textposition="outside", cliponaxis=False,
        customdata=p[["true_positives", "false_positives"]],
        hovertemplate="%{y}<br>%{customdata[0]} correct, %{customdata[1]} honest accounts flagged<extra></extra>",
    ))
    theme.style_fig(fig, 320)
    fig.update_layout(bargap=0.45)
    fig.update_layout(margin=dict(l=4, r=48, t=8, b=4))
    fig.update_xaxes(range=[0, 1.12], tickformat=".0%", showgrid=True)
    fig.update_yaxes(showgrid=False)
    with st.container(key="desktop_chart_prec"):
        theme.chart(fig)
    st.markdown(theme.hbar_list([(f"{x.rule_code} {x.rule_name}", x.precision * 100, t["accent"])
                                 for x in p.iloc[::-1].itertuples()], 100.0, "%"),
                unsafe_allow_html=True)

with right, st.container(border=True):
    st.subheader("Recall by fraud type")
    st.caption("Share of each planted fraud type flagged by at least one rule.")
    r = recall.sort_values(["recall", "fraud_type"], ascending=[True, False])
    nice = {
        "ACCOUNT_TAKEOVER": "Account takeover", "SIM_SWAP_TAKEOVER": "SIM swap takeover",
        "MONEY_MULE": "Money mule", "SYNTHETIC_IDENTITY": "Synthetic identity",
        "BUST_OUT": "Bust-out", "STRUCTURING": "Structuring",
    }
    fig = go.Figure(go.Bar(
        y=r["fraud_type"].map(nice), x=r["recall"], orientation="h", marker=dict(color=t["accent"]),
        text=[f"{v:.0%}" for v in r["recall"]], textposition="outside", cliponaxis=False,
        customdata=r[["detected_accounts", "planted_accounts"]],
        hovertemplate="%{y}<br>%{customdata[0]} of %{customdata[1]} caught<extra></extra>",
    ))
    theme.style_fig(fig, 320)
    fig.update_layout(bargap=0.45)
    fig.update_layout(margin=dict(l=4, r=48, t=8, b=4))
    fig.update_xaxes(range=[0, 1.12], tickformat=".0%", showgrid=True)
    fig.update_yaxes(showgrid=False)
    with st.container(key="desktop_chart_rec"):
        theme.chart(fig)
    st.markdown(theme.hbar_list([(nice[x.fraud_type], x.recall * 100, t["accent"])
                                 for x in r.iloc[::-1].itertuples()], 100.0, "%"),
                unsafe_allow_html=True)

st.subheader("Rule definitions")
rows = "".join(
    f"<tr><td class='code'>{r.rule_code}</td><td>{html.escape(r.rule_name)}</td>"
    f"<td>{html.escape(r.description)}</td><td class='n'>{r.accounts_flagged}</td>"
    f"<td class='n'>{r.false_positives}</td>"
    f"<td class='n'><span class='bar'><i style='width:{r.precision * 100:.0f}%'></i></span>{r.precision:.0%}</td></tr>"
    for r in perf.itertuples())
st.markdown(
    "<table class='defs'><thead><tr><th>Rule</th><th>Name</th><th>Fires when</th><th class='n'>Flagged</th>"
    f"<th class='n'>False pos.</th><th class='n'>Precision</th></tr></thead><tbody>{rows}</tbody></table>",
    unsafe_allow_html=True,
)
cards = "".join(
    f"<div class='rulecard'><div class='hd'>{r.rule_code} {html.escape(r.rule_name)}</div>"
    f"<div class='bd2'>{html.escape(r.description)}</div>"
    f"<div class='mt'>{r.accounts_flagged} flagged, {r.false_positives} false positives, "
    f"{r.precision:.0%} precision</div>"
    f"<div class='trk'><i style='width:{r.precision * 100:.0f}%'></i></div></div>"
    for r in perf.itertuples())
st.markdown(f"<div class='mobile-only'>{cards}</div>", unsafe_allow_html=True)

st.subheader("What the rules miss, and why")
st.markdown(
    "- **Slow takeovers.** About 1 in 6 attackers wait several hours before moving money, which falls "
    "outside R01's 3-hour window. Most are still caught by R04, because attackers reuse the same phones "
    "across victims.\n"
    "- **Patient bust-outs.** Fraudsters who grow their final loan less than 2.5x past their previous "
    "maximum stay under R06.\n"
    "- **Honest look-alikes.** Paluwagan organisers collect from many members and pay out the pot "
    "(R03), store owners deposit sales near the threshold (R07), and some borrowers default on a first "
    "loan after an emergency (R05). These are the false positives an analyst clears."
)
