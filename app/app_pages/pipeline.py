import streamlit as st

import data

st.title("How it works")
st.markdown(
    '<p class="sub">PesoGuard is a batch pipeline. A generator writes a day-by-day record of a '
    "fictional e-wallet with built-in fraud, DuckDB stores it, dbt turns it into tested models "
    "and detection rules, and this app reads the results.</p>",
    unsafe_allow_html=True,
)

st.graphviz_chart(
    """
    digraph {
      rankdir=TB; bgcolor="transparent"; nodesep=0.45; ranksep=0.55;
      node [shape=box, style="rounded,filled", fillcolor="#8D9AAE14", color="#8D9AAE66",
            fontname="Helvetica", fontsize=15, fontcolor="#8D9AAE", margin="0.2,0.12", width=2.3];
      edge [color="#8D9AAE", arrowsize=0.7];
      orch  [label="Prefect flow\nschedule and retries", style="rounded,dashed", fillcolor="transparent"];
      gen   [label="Generate\nsynthetic wallet data"];
      raw   [label="Raw Parquet files\n9 extracts"];
      ing   [label="Ingest\ncontract checks, load log"];
      duck  [label="DuckDB\nraw schema"];
      stg   [label="dbt staging\ntyped views, tests"];
      int   [label="dbt intermediate\nsequences, flows, rings"];
      mart  [label="dbt marts\nalerts, risk score"];
      app   [label="Streamlit console", fillcolor="#C9A04A", fontcolor="#0F1620", color="#C9A04A"];
      { rank=same; gen; raw; ing; duck; }
      { rank=same; stg; int; mart; app; }
      orch -> gen [style=dashed];
      gen -> raw -> ing -> duck;
      duck -> stg;
      app -> mart -> int -> stg [dir=back];
    }
    """,
    use_container_width=True,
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
st.dataframe(
    stats, hide_index=True, use_container_width=True,
    column_config={
        "table_name": "Table", "row_count": st.column_config.NumberColumn("Rows", format="%,d"),
        "loaded_at": st.column_config.DatetimeColumn("Loaded", format="D MMM YYYY, h:mm a"),
    },
)
st.caption("Source code: github.com/carlojimalegado27/pesoguard-fraud-pipeline")
