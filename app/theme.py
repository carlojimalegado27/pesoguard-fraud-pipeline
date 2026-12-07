"""Visual tokens, Plotly template and small presentation helpers."""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

INK = "#15232D"
INK_MUTED = "#5A6A76"
RULE = "#D8DEE3"
SURFACE = "#FFFFFF"
PAPER = "#F3F5F7"
BRAND = "#3A2E6E"
UNFLAGGED = "#A9B4BD"

# Risk bands use the reserved status palette and always ship with a text label.
BAND_COLOR = {"Critical": "#dc3c3d", "High": "#f18a59", "Medium": "#fbb315", "Low": "#0aac23"}
BAND_ORDER = ["Critical", "High", "Medium"]

# Fraud families take categorical slots in a fixed order (validated palette).
FAMILY_ORDER = ["Account takeover", "Money mule", "Synthetic identity", "Credit fraud", "AML", "Fraud ring"]
FAMILY_COLOR = dict(zip(FAMILY_ORDER,
                        ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"], strict=True))

LANE_ORDER = ["SIM", "Account change", "Login", "Money in", "Money out", "Loan"]

FONT = "Jakarta, Helvetica, Arial, sans-serif"


def _template() -> go.layout.Template:
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family=FONT, size=13, color=INK),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=RULE, font=dict(family=FONT, color=INK, size=13)),
        legend=dict(traceorder="normal", orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", font=dict(color=INK_MUTED, size=12)),
        xaxis=dict(showgrid=False, linecolor=RULE, tickcolor=RULE, ticks="outside",
                   tickfont=dict(color=INK_MUTED, size=12), title_font=dict(color=INK_MUTED, size=12)),
        yaxis=dict(gridcolor="#EDF0F2", zeroline=False, linecolor="rgba(0,0,0,0)",
                   tickfont=dict(color=INK_MUTED, size=12), title_font=dict(color=INK_MUTED, size=12)),
        bargap=0.25,
    )
    return t


pio.templates["pesoguard"] = _template()
pio.templates.default = "pesoguard"

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def inject_css() -> None:
    st.markdown(
        """
        <style>
        [data-testid="stMetricValue"], [data-testid="stDataFrame"], .num { font-variant-numeric: tabular-nums; }
        [data-testid="stMetricValue"] { font-weight: 700; letter-spacing: -0.01em; }
        h1 { letter-spacing: -0.02em; }
        .block-container { padding-top: 2.5rem; }
        [data-testid="stMarkdownContainer"] p.lede { font-size: 1.4rem; line-height: 1.45; color: #15232D; max-width: 46rem; margin: 0 0 0.25rem 0; }
        .lede b { font-weight: 700; }
        [data-testid="stMarkdownContainer"] p.sub { color: #5A6A76; max-width: 46rem; margin-bottom: 0.5rem; }
        .band { display:inline-flex; align-items:center; gap:.4rem; font-weight:600; }
        .band i { width:.65rem; height:.65rem; border-radius:50%; display:inline-block; }
        .evidence { border-left: 3px solid var(--c, #D8DEE3); padding: .35rem 0 .35rem .85rem; margin: .5rem 0 .9rem 0; }
        .evidence .rule { font-weight: 600; }
        .evidence .what { color: #15232D; }
        .evidence .meta { color: #5A6A76; font-size: .85rem; }
        .seq { margin: .25rem 0 1rem .35rem; padding: 0; border-left: 2px solid #3A2E6E; }
        .seq .step { display: grid; grid-template-columns: 5.5rem 5rem 1fr; gap: .75rem; padding: .3rem 0 .3rem .9rem; position: relative; }
        .seq .step::before { content: ""; position: absolute; left: -6px; top: .75rem; width: 10px; height: 10px; border-radius: 50%; background: #3A2E6E; border: 2px solid #F3F5F7; }
        .seq .t { font-weight: 600; font-variant-numeric: tabular-nums; }
        .seq .o { color: #5A6A76; font-variant-numeric: tabular-nums; }
        .pick { line-height: 1.35; }
        .pick .who { font-weight: 600; }
        .pick .why { color: #5A6A76; font-size: .9rem; }
        .facts { display: grid; grid-template-columns: auto 1fr; gap: .35rem 1.25rem; margin: .25rem 0 1rem 0; }
        .facts dt { color: #5A6A76; }
        .facts dd { margin: 0; font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def peso(value: float | None, digits: int = 0) -> str:
    if value is None or value != value:
        return "–"
    return f"₱{value:,.{digits}f}"


def compact_peso(value: float) -> str:
    if value >= 1_000_000:
        return f"₱{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"₱{value / 1_000:.0f}K"
    return f"₱{value:,.0f}"


def band_html(band: str) -> str:
    return f'<span class="band"><i style="background:{BAND_COLOR.get(band, UNFLAGGED)}"></i>{band}</span>'


BAND_EMOJI = {"Critical": "🔴 Critical", "High": "🟠 High", "Medium": "🟡 Medium"}
