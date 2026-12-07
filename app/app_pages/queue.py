import streamlit as st

import data
import theme

risk = data.accounts_at_risk()
catalog = data.rule_catalog()

st.title("Alert queue")
st.markdown('<p class="sub desktop-text">Every flagged account, ranked. Select a row to open its case file.</p>'
            '<p class="sub mobile-only">Every flagged account, ranked. Tap an account to open its case file.</p>',
            unsafe_allow_html=True)

f1, f2, f3 = st.columns([1.7, 2, 1.3])
bands = f1.multiselect("Risk band", theme.BAND_ORDER, default=theme.BAND_ORDER)
rule_labels = {r.rule_code: f"{r.rule_code} {r.rule_name}" for r in catalog.itertuples()}
rules = f2.multiselect("Rule fired", list(rule_labels), format_func=rule_labels.get, placeholder="Any rule")
search = f3.text_input("Find account", placeholder="Name or account ID")

sort_by = st.segmented_control("Sort by", ["Risk score", "Amount flagged", "Newest alert"],
                               default="Risk score", label_visibility="collapsed")
order = {"Risk score": (["risk_score", "amount_at_risk"], [False, False]),
         "Amount flagged": (["amount_at_risk", "risk_score"], [False, False]),
         "Newest alert": (["first_alert_ts", "risk_score"], [False, False])}[sort_by or "Risk score"]

view = risk[risk["risk_band"].isin(bands)]
if rules:
    view = view[view["rule_codes"].apply(lambda codes: any(r in codes.split(", ") for r in rules))]
if search:
    s = search.strip().lower()
    view = view[view["full_name"].str.lower().str.contains(s) | view["user_id"].str.lower().str.contains(s)]
view = view.sort_values(order[0], ascending=order[1])

if view.empty:
    st.info("No accounts match these filters. Clear a filter to see more.")
    st.stop()


table = view[["user_id", "full_name", "risk_band", "risk_score", "top_reason", "rule_codes",
              "amount_at_risk", "first_alert_ts", "account_age_days"]].reset_index(drop=True)


def band_style(value: str) -> str:
    band = value.split(" ", 1)[-1]
    return f"color: {theme.BAND_COLOR.get(band, 'inherit')}; font-weight: 650"


table["risk_band"] = "● " + table["risk_band"]


with st.container(key="desktop_only"):
    st.caption(f"{len(view):,} of {len(risk):,} flagged accounts. Scroll the table for more.")
    event = st.dataframe(
        table.style.map(band_style, subset=["risk_band"]),
        hide_index=True,
        use_container_width=True,
        row_height=36,
        height=36 * min(len(table), 17) + 38,
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "user_id": st.column_config.TextColumn("Account", width="small"),
            "full_name": st.column_config.TextColumn("Name", width=150),
            "risk_band": st.column_config.TextColumn("Band", width="small"),
            "risk_score": st.column_config.NumberColumn("Score", format="%d", width="small"),
            "top_reason": st.column_config.TextColumn("Main reason", width=165),
            "rule_codes": st.column_config.TextColumn("Rules", width=105),
            "amount_at_risk": st.column_config.NumberColumn("Amount", format="₱%,.0f", width="small"),
            "first_alert_ts": st.column_config.DatetimeColumn("First alert", format="D MMM, h:mm A", width=130),
            "account_age_days": st.column_config.NumberColumn("Age (d)", format="%d", width="small"),
        },
    )
    selected = event.selection.rows
    if selected:
        picked = table.iloc[selected[0]]
        if st.button(f"Open case file for {picked['full_name']}", type="primary", icon=":material/folder_open:"):
            st.session_state["case_user_id"] = picked["user_id"]
            st.switch_page("app_pages/case_file.py")

# Phone layout: a tappable list instead of a wide table.
mobile_rows = "".join(
    theme.row_link(r.user_id, r.full_name, r.risk_band, r.top_reason, r.risk_score,
                   theme.compact_peso(r.amount_at_risk))
    for r in view.head(40).itertuples())
count = f'<p class="note-line">Showing {min(len(view), 40)} of {len(view):,} flagged accounts.</p>'
more = '<p class="note-line">Use the filters above to narrow the list.</p>' if len(view) > 40 else ""
st.markdown(f'<div class="mobile-only rowlist">{count}{mobile_rows}{more}</div>', unsafe_allow_html=True)

st.download_button("Download this list as CSV", view.to_csv(index=False).encode(),
                   file_name="pesoguard_alert_queue.csv", mime="text/csv", icon=":material/download:")
