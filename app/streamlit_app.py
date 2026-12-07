"""PesoGuard fraud operations console (Streamlit entry point)."""

import streamlit as st

st.set_page_config(page_title="PesoGuard fraud console", page_icon=":material/shield:", layout="wide")

import data  # noqa: E402
import theme  # noqa: E402

theme.inject_css()
data.ensure_warehouse()

pages = {
    "Monitor": [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/monitoring:", default=True),
        st.Page("app_pages/queue.py", title="Alert queue", icon=":material/inbox:"),
    ],
    "Investigate": [
        st.Page("app_pages/case_file.py", title="Case file", icon=":material/folder_open:"),
        st.Page("app_pages/rings.py", title="Fraud rings", icon=":material/hub:"),
    ],
    "Measure": [
        st.Page("app_pages/rules.py", title="Rule performance", icon=":material/rule:"),
        st.Page("app_pages/pipeline.py", title="How it works", icon=":material/account_tree:"),
    ],
}

st.logo(str(data.ROOT / "app" / "static" / "logo.svg"), size="large",
        icon_image=str(data.ROOT / "app" / "static" / "logo-icon.svg"))
with st.sidebar:
    st.caption("Fraud console for a fictional e-wallet and lending app. All data is synthetic.")
    st.caption("Light or dark: open the ⋮ menu at the top right, then Settings.")

st.navigation(pages).run()
