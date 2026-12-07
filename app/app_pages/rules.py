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
    {"label": "Rules", "value": f"{len(perf)}", "note": "each alert explains itself"},
])

left, right = st.columns(2, gap="large")
with left, st.container(border=True):
    st.subheader("Precision by rule")
    st.caption("Share of each rule's flagged accounts that were planted fraud.")
    p = perf.sort_values("precision")
    fig = go.Figure(go.Bar(
        y=p["rule_code"] + " " + p["rule_name"], x=p["precision"], orientation="h",
        marker=dict(color=[colors[f] for f in p["fraud_family"]]),
        text=[f"{v:.0%}" for v in p["precision"]], textposition="outside", cliponaxis=False,
        customdata=p[["true_positives", "false_positives"]],
        hovertemplate="%{y}<br>%{customdata[0]} correct, %{customdata[1]} honest accounts flagged<extra></extra>",
    ))
    theme.style_fig(fig, 320)
    fig.update_layout(bargap=0.45)
    fig.update_xaxes(range=[0, 1.2], tickformat=".0%", showgrid=True)
    fig.update_yaxes(showgrid=False)
    theme.chart(fig)

with right, st.container(border=True):
    st.subheader("Recall by fraud type")
    st.caption("Share of each planted fraud type flagged by at least one rule.")
    r = recall.sort_values("recall")
    nice = {
        "ACCOUNT_TAKEOVER": "Account takeover", "SIM_SWAP_TAKEOVER": "SIM swap takeover",
        "MONEY_MULE": "Money mule", "SYNTHETIC_IDENTITY": "Synthetic identity",
        "BUST_OUT": "Bust-out", "STRUCTURING": "Structuring",
    }
    fig = go.Figure(go.Bar(
        y=r["fraud_type"].map(nice), x=r["recall"], orientation="h", marker=dict(color=t["muted"]),
        text=[f"{v:.0%}" for v in r["recall"]], textposition="outside", cliponaxis=False,
        customdata=r[["detected_accounts", "planted_accounts"]],
        hovertemplate="%{y}<br>%{customdata[0]} of %{customdata[1]} caught<extra></extra>",
    ))
    theme.style_fig(fig, 320)
    fig.update_layout(bargap=0.45)
    fig.update_xaxes(range=[0, 1.2], tickformat=".0%", showgrid=True)
    fig.update_yaxes(showgrid=False)
    theme.chart(fig)

st.subheader("Rule definitions")
defs = perf.assign(precision=perf["precision"].map("{:.0%}".format))[
    ["rule_code", "rule_name", "description", "accounts_flagged", "false_positives", "precision"]]
defs.columns = ["Rule", "Name", "Fires when", "Flagged", "Honest flagged", "Precision"]
st.table(defs.set_index("Rule"))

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
