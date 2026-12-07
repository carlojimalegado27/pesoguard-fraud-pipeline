import streamlit as st

import data

st.title("How it works")
st.markdown(
    '<p class="sub">PesoGuard is a batch pipeline. A generator writes a day-by-day record of a '
    "fictional e-wallet with built-in fraud, DuckDB stores it, dbt turns it into tested models "
    "and detection rules, and this app reads the results.</p>",
    unsafe_allow_html=True,
)



def nd(title: str, sub: str, cls: str = "") -> str:
    return f'<div class="nd {cls}"><div class="tt">{title}</div><div class="ss">{sub}</div></div>'


st.markdown(
    '<div class="flow">'
    '<div class="orch"><b>Prefect flow</b><span>runs every step below on a schedule, with retries</span></div>'
    '<div class="row">'
    + nd("Generate", "synthetic wallet data") + nd("Raw Parquet", "9 extracts")
    + nd("Ingest", "contract checks, load log") + nd("DuckDB", "raw schema")
    + '</div><div class="turn">↓ then dbt takes over</div><div class="row">'
    + nd("dbt staging", "typed views and tests") + nd("dbt intermediate", "sequences, flows, rings")
    + nd("dbt marts", "alerts and risk score") + nd("Streamlit console", "this app", "end")
    + "</div></div>",
    unsafe_allow_html=True,
)

st.subheader("The layers")
st.markdown(
    "1. **Generate.** `pesoguard/synth` simulates about 4,000 customers over 91 days: logins, "
    "transfers, bills, cash-ins, loans and SIM changes. It plants six fraud scenarios and four kinds "
    "of honest behaviour that look suspicious, then writes Parquet files plus a separate label file.\n"
    "2. **Ingest.** Each file is checked against a column contract, loaded into DuckDB's `raw` schema "
    "with audit columns, and logged. Labels go to a separate `ground_truth` schema.\n"
    "3. **Transform.** dbt builds typed staging views, then intermediate models that find event "
    "sequences (new device, credential change, drain), money flows, loan outcomes and shared-device "
    "rings (a dbt Python model using networkx).\n"
    "4. **Detect.** Seven rules write explainable alerts, which combine into a 0 to 100 risk score.\n"
    "5. **Evaluate.** Separate models compare alerts with the planted labels. A test makes sure no "
    "detection model reads the labels.\n"
    "6. **Serve.** This Streamlit app reads the marts. A Prefect flow runs the whole chain."
)

st.subheader("Latest load")
stats = data.pipeline_stats()
st.caption(f"Loaded {stats['loaded_at'].max():%-d %b %Y, %-I:%M %p}. One row per table.")
st.dataframe(
    stats[["table_name", "row_count"]], hide_index=True, use_container_width=True,
    column_config={
        "table_name": st.column_config.TextColumn("Table", width="medium"),
        "row_count": st.column_config.NumberColumn("Rows", format="%,d", width="small", alignment="right"),
    },
)
st.markdown('<a class="linkout" href="https://github.com/carlojimalegado27/pesoguard-fraud-pipeline" '
            'target="_blank">View the source code on GitHub ›</a>', unsafe_allow_html=True)
