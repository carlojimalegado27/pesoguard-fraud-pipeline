import streamlit as st

import data
import theme

risk = data.accounts_at_risk()
catalog = data.rule_catalog()

st.title("Alert queue")
st.markdown('<p class="sub">Accounts ranked by risk score. Pick a row to open its case file.</p>',
            unsafe_allow_html=True)

f1, f2, f3 = st.columns([1.7, 2, 1.3])
bands = f1.multiselect("Risk band", theme.BAND_ORDER, default=theme.BAND_ORDER)
rule_labels = {r.rule_code: f"{r.rule_code} {r.rule_name}" for r in catalog.itertuples()}
rules = f2.multiselect("Rule fired", list(rule_labels), format_func=rule_labels.get,
                       placeholder="Any rule")
search = f3.text_input("Find account", placeholder="Name or account ID")

view = risk[risk["risk_band"].isin(bands)]
if rules:
    view = view[view["rule_codes"].apply(lambda codes: any(r in codes.split(", ") for r in rules))]
if search:
    s = search.strip().lower()
    view = view[view["full_name"].str.lower().str.contains(s) | view["user_id"].str.lower().str.contains(s)]

st.caption(f"{len(view):,} of {len(risk):,} flagged accounts")

if view.empty:
    st.info("No accounts match these filters. Clear a filter to see more.")
    st.stop()

table = view[["user_id", "full_name", "risk_band", "risk_score", "top_reason", "rule_codes",
              "amount_at_risk", "first_alert_ts", "account_age_days", "kyc_level"]].copy()
table["risk_band"] = table["risk_band"].map(theme.BAND_EMOJI)

event = st.dataframe(
    table,
    hide_index=True,
    use_container_width=True,
    height=36 * min(len(table), 18) + 40,
    on_select="rerun",
    selection_mode="single-row",
    column_config={
        "user_id": st.column_config.TextColumn("Account", width="small"),
        "full_name": st.column_config.TextColumn("Name"),
        "risk_band": st.column_config.TextColumn("Band", width="small"),
        "risk_score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100,
                                                      format="%.0f", width="small"),
        "top_reason": st.column_config.TextColumn("Main reason"),
        "rule_codes": st.column_config.TextColumn("Rules"),
        "amount_at_risk": st.column_config.NumberColumn("Amount flagged", format="₱%,.0f"),
        "first_alert_ts": st.column_config.DatetimeColumn("First alert", format="D MMM, h:mm a"),
        "account_age_days": st.column_config.NumberColumn("Age (days)", format="%d", width="small"),
        "kyc_level": st.column_config.TextColumn("KYC", width="small"),
    },
)

selected = event.selection.rows
if selected:
    user_id = table.iloc[selected[0]]["user_id"]
    name = table.iloc[selected[0]]["full_name"]
    if st.button(f"Open case file for {name}", type="primary", icon=":material/folder_open:"):
        st.session_state["case_user_id"] = user_id
        st.switch_page("app_pages/case_file.py")

st.download_button("Download this list as CSV", view.to_csv(index=False).encode(),
                   file_name="pesoguard_alert_queue.csv", mime="text/csv",
                   icon=":material/download:")
