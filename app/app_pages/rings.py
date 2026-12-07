import networkx as nx
import plotly.graph_objects as go
import streamlit as st

import data
import theme

rings = data.rings_summary()

st.title("Fraud rings")
st.markdown(
    '<p class="sub">Accounts that used the same phone or signed up from the same IP are linked. '
    "Carrier IPs shared by thousands of strangers are ignored.</p>",
    unsafe_allow_html=True,
)

if rings.empty:
    st.info("No rings of three or more accounts in this dataset.")
    st.stop()

ids = rings["ring_id"].tolist()
default = st.session_state.get("ring_id", ids[0])


def ring_label(rid: str) -> str:
    r = rings.set_index("ring_id").loc[rid]
    return f"{rid}: {int(r.accounts)} accounts, {int(r.flagged_accounts)} flagged"


pick_col, _ = st.columns([1, 2])
ring_id = pick_col.selectbox("Ring", ids, index=ids.index(default) if default in ids else 0,
                       format_func=ring_label)
st.session_state["ring_id"] = ring_id
summary = rings.set_index("ring_id").loc[ring_id]
members = data.ring_members(ring_id)
links = data.ring_links(ring_id)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Accounts", int(summary.accounts))
c2.metric("Flagged", int(summary.flagged_accounts))
c3.metric("Shared phones", int(summary.shared_devices),
          help="Includes emulators when one was used." if summary.uses_emulator else None)
c4.metric("Loans defaulted", int(summary.loans_defaulted or 0))
mix = members["top_reason"].fillna("No rule fired").value_counts()
st.markdown(
    "Main reasons in this ring: " + ", ".join(f"{reason} ({n})" for reason, n in mix.items()) + ".",
)
if summary.uses_emulator:
    st.warning("At least one account in this ring was opened on an Android emulator, not a real phone.",
               icon=":material/warning:")

graph_col, list_col = st.columns([1.25, 1], gap="large")

with graph_col:
    g = nx.Graph()
    for link in links.itertuples():
        g.add_edge(link.user_id, f"{link.entity_type}:{link.entity_id}")
    pos = nx.spring_layout(g, seed=4, k=0.9)
    band = members.set_index("user_id")["risk_band"].to_dict()
    names = members.set_index("user_id")["full_name"].to_dict()

    edge_x, edge_y = [], []
    for a, b in g.edges():
        edge_x += [pos[a][0], pos[b][0], None]
        edge_y += [pos[a][1], pos[b][1], None]
    fig = go.Figure(go.Scatter(x=edge_x, y=edge_y, mode="lines", hoverinfo="skip",
                               line=dict(color="#C4CDD4", width=1.2), showlegend=False))

    accounts = [n for n in g.nodes if ":" not in n]
    groups = {
        "Critical": [n for n in accounts if band.get(n) == "Critical"],
        "High": [n for n in accounts if band.get(n) == "High"],
        "Medium": [n for n in accounts if band.get(n) == "Medium"],
        "Not flagged": [n for n in accounts if not isinstance(band.get(n), str)],
    }
    for label, nodes in groups.items():
        if not nodes:
            continue
        fig.add_scatter(
            x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers", name=label,
            marker=dict(size=16, color=theme.BAND_COLOR.get(label, theme.UNFLAGGED),
                        line=dict(color=theme.SURFACE, width=2)),
            customdata=[f"{names.get(n, n)} ({n})" for n in nodes],
            hovertemplate="%{customdata}<br>" + label + "<extra></extra>",
        )
    for kind, symbol, title in [("DEVICE", "square", "Shared phone"), ("SIGNUP_IP", "diamond", "Shared signup IP")]:
        nodes = [n for n in g.nodes if n.startswith(kind + ":")]
        if nodes:
            fig.add_scatter(
                x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers", name=title,
                marker=dict(size=12, symbol=symbol, color=theme.INK, line=dict(color=theme.SURFACE, width=2)),
                customdata=[n.split(":", 1)[1] for n in nodes],
                hovertemplate=title + " %{customdata}<extra></extra>",
            )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=470, margin=dict(l=8, r=8, t=36, b=8))
    st.plotly_chart(fig, use_container_width=True, config=theme.PLOTLY_CONFIG)

with list_col:
    st.subheader("Members")
    table = members.assign(
        band=members["risk_band"].map(theme.BAND_EMOJI).fillna("⚪ Not flagged"),
        reason=members["top_reason"].fillna("No rule fired"),
    )[["full_name", "band", "reason"]]
    event = st.dataframe(
        table, hide_index=True, use_container_width=True, height=min(36 * len(table) + 40, 470),
        on_select="rerun", selection_mode="single-row",
        column_config={"full_name": "Name", "band": st.column_config.TextColumn("Band", width="small"),
                       "reason": "Main reason"},
    )
    if event.selection.rows:
        picked = table.iloc[event.selection.rows[0]].copy()
        picked["user_id"] = members.iloc[event.selection.rows[0]]["user_id"]
        if picked["band"].startswith("⚪"):
            st.caption(f"{picked['full_name']} has no alerts of its own, so it has no case file.")
        elif st.button(f"Open case file for {picked['full_name']}", type="primary",
                       icon=":material/folder_open:"):
            st.session_state["case_user_id"] = picked["user_id"]
            st.switch_page("app_pages/case_file.py")
    else:
        st.caption("Pick a member to open their case file.")

with st.expander("All rings"):
    st.dataframe(
        rings, hide_index=True, use_container_width=True,
        column_config={
            "ring_id": "Ring", "accounts": "Accounts", "shared_devices": "Shared phones",
            "shared_ips": "Shared signup IPs", "uses_emulator": "Emulator used",
            "flagged_accounts": "Flagged",
            "amount_at_risk": st.column_config.NumberColumn("Amount flagged", format="₱%,.0f"),
            "loans_defaulted": "Loans defaulted",
        },
    )
