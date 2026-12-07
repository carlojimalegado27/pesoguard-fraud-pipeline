"""Design tokens, chart styling and small HTML components for the console.

Colours for Streamlit itself live in .streamlit/config.toml ([theme.light] and
[theme.dark]). Custom HTML here is written with ``currentColor`` mixes so it
reads correctly in either mode; charts pick their series colours from the
active mode.
"""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

FONT = "Jakarta, Helvetica, Arial, sans-serif"

# Risk bands use the reserved status palette and always ship with a label.
BAND_COLOR = {"Critical": "#dc3c3d", "High": "#f18a59", "Medium": "#f2b01e", "Low": "#0aac23"}
BAND_ORDER = ["Critical", "High", "Medium"]
BAND_EMOJI = {"Critical": "🔴 Critical", "High": "🟠 High", "Medium": "🟡 Medium"}

FAMILY_ORDER = ["Account takeover", "Money mule", "Synthetic identity", "Credit fraud", "AML", "Fraud ring"]
# Validated categorical palette, stepped separately for each mode.
_FAMILY_LIGHT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2"]
_FAMILY_DARK = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#9887ef"]

LANE_ORDER = ["SIM", "Account change", "Login", "Money in", "Money out", "Loan"]

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def is_dark() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def tokens() -> dict[str, str]:
    """Colours for custom chart parts that Streamlit's chart theme does not cover."""
    if is_dark():
        return {
            "accent": "#E2B65E", "ink": "#E6EBF2", "muted": "#8D9AAE", "rule": "#263243",
            "surface": "#0F1620", "panel": "#141C27", "unflagged": "#4A5669", "node": "#C9D2DE",
            "money_in": "#338ced", "money_out": "#e76624", "loan": "#00a888", "login": "#6B7889",
        }
    return {
        "accent": "#8A6417", "ink": "#0F1722", "muted": "#5B6778", "rule": "#DCE1E8",
        "surface": "#FFFFFF", "panel": "#FFFFFF", "unflagged": "#B4BDC8", "node": "#1B2533",
        "money_in": "#257de0", "money_out": "#f47230", "loan": "#00b894", "login": "#9AA5B2",
    }


def family_colors() -> dict[str, str]:
    return dict(zip(FAMILY_ORDER, _FAMILY_DARK if is_dark() else _FAMILY_LIGHT, strict=True))


def style_fig(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    """Layout that leaves text and grid colours to Streamlit's light/dark chart theme."""
    t = tokens()
    fig.update_layout(
        height=height,
        font=dict(family=FONT, size=12.5),
        margin=dict(l=4, r=12, t=8 if not legend else 36, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", traceorder="normal", font=dict(size=12)),
        hoverlabel=dict(font=dict(family=FONT, size=13)),
        bargap=0.32,
    )
    fig.update_xaxes(showline=False, ticks="", title_font=dict(size=12, color=t["muted"]))
    fig.update_yaxes(zeroline=False, title_font=dict(size=12, color=t["muted"]))
    return fig


def chart(fig: go.Figure) -> None:
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG, theme="streamlit")


# ---------------------------------------------------------------------- CSS
def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root { --muted: color-mix(in srgb, currentColor 58%, transparent);
                --hair: color-mix(in srgb, currentColor 13%, transparent);
                --tint: color-mix(in srgb, currentColor 5%, transparent); }
        .block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1320px; }
        h1 { letter-spacing: -0.025em; }
        h2, h3 { letter-spacing: -0.015em; }
        [data-testid="stMetricValue"], [data-testid="stDataFrame"], .num { font-variant-numeric: tabular-nums; }
        [data-testid="stCaptionContainer"] { color: var(--muted); }

        [data-testid="stMarkdownContainer"] p.lede { font-size: 1.45rem; line-height: 1.42; letter-spacing: -0.012em; max-width: 44rem; margin: .1rem 0 .4rem 0; font-weight: 500; }
        [data-testid="stMarkdownContainer"] p.lede b { font-weight: 750; }
        [data-testid="stMarkdownContainer"] p.sub { color: var(--muted); max-width: 44rem; margin: 0 0 .25rem 0; font-size: .95rem; }

        /* KPI strip: one panel, hairline dividers, sparkline under each value */
        .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border: 1px solid var(--hair);
                border-radius: 14px; background: var(--tint); margin: 1.1rem 0 1.4rem 0; overflow: hidden; }
        .kpi { padding: 1rem 1.2rem 1.05rem 1.2rem; border-left: 1px solid var(--hair); min-width: 0; }
        .kpi:first-child { border-left: 0; }
        .kpi .label { color: var(--muted); font-size: .84rem; }
        .kpi .value { font-size: 1.9rem; font-weight: 750; letter-spacing: -0.02em; line-height: 1.15; margin-top: .2rem; font-variant-numeric: tabular-nums; }
        .kpi .note { color: var(--muted); font-size: .8rem; margin-top: .15rem; }
        .kpi svg { display: block; margin-top: .45rem; width: 100%; height: 26px; }
        @media (max-width: 760px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
          .kpi:nth-child(3) { border-left: 0; } .kpi:nth-child(n+3) { border-top: 1px solid var(--hair); } }

        .band { display: inline-flex; align-items: center; gap: .38rem; font-weight: 650; font-size: .86rem;
                padding: .12rem .55rem .12rem .45rem; border-radius: 999px; white-space: nowrap;
                background: color-mix(in srgb, var(--b) 15%, transparent); }
        .band i { width: .5rem; height: .5rem; border-radius: 50%; background: var(--b); display: inline-block; }

        .pick { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: .2rem .8rem;
                padding: .7rem 0; border-top: 1px solid var(--hair); }
        .pick:first-of-type { border-top: 0; }
        .pick .who { font-weight: 650; }
        .pick .why { color: var(--muted); font-size: .86rem; }

        .evidence { border: 1px solid var(--hair); border-left: 3px solid var(--c); border-radius: 10px;
                    padding: .7rem .95rem; margin: 0 0 .65rem 0; background: var(--tint); }
        .evidence .rule { font-weight: 650; display: flex; justify-content: space-between; gap: 1rem; }
        .evidence .rule span { color: var(--muted); font-weight: 500; font-size: .82rem; white-space: nowrap; }
        .evidence .what { margin-top: .15rem; }
        .evidence .meta { color: var(--muted); font-size: .82rem; margin-top: .2rem; }

        .case-head { display: flex; align-items: center; gap: 1.2rem; margin: .4rem 0 1.2rem 0; }
        .case-head .ring { flex: none; }
        .case-head h1 { margin: 0; padding: 0; font-size: 2rem; line-height: 1.15; }
        .case-head .meta { color: var(--muted); margin-top: .35rem; font-size: .92rem; }

        .facts { display: grid; grid-template-columns: auto 1fr; gap: .45rem 1.25rem; margin: .2rem 0 1rem 0; }
        .facts dt { color: var(--muted); }
        .facts dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; text-align: right; }

        .seq { margin: .4rem 0 1.2rem .3rem; border-left: 2px solid var(--accent, #C9A04A); }
        .seq .step { display: grid; grid-template-columns: 4.9rem 4.3rem 1fr; gap: .75rem; padding: .42rem 0 .42rem 1rem; position: relative; }
        .seq .step::before { content: ""; position: absolute; left: -7px; top: .82rem; width: 12px; height: 12px;
                             border-radius: 50%; background: var(--accent, #C9A04A); box-shadow: 0 0 0 3px var(--bg, transparent); }
        .seq .t { font-weight: 700; font-variant-numeric: tabular-nums; }
        .seq .o { color: var(--muted); font-variant-numeric: tabular-nums; }
        @media (max-width: 640px) { .seq .step { grid-template-columns: 4.8rem 1fr; } .seq .o { display: none; } }

        .note-line { color: var(--muted); font-size: .88rem; margin-top: .2rem; }
        .pick-name { font-weight: 650; display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------- components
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
    color = BAND_COLOR.get(band, "#8D9AAE")
    return f'<span class="band" style="--b:{color}"><i></i>{html.escape(band)}</span>'


def sparkline(values: list[float], color: str) -> str:
    """Tiny inline SVG area sparkline (decorative context, value is printed above it)."""
    if not values or max(values) == 0:
        return ""
    w, h = 200, 26
    top = max(values)
    step = w / max(len(values) - 1, 1)
    pts = [(i * step, h - 2 - (v / top) * (h - 4)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"0,{h} {line} {w},{h}"
    return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<polygon points="{area}" fill="{color}" opacity="0.14"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="1.6" '
            f'vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>')


def kpi_strip(items: list[dict]) -> None:
    """items: dicts with label, value, optional note and spark (list) / color."""
    cells = []
    for it in items:
        spark = sparkline(it.get("spark", []), it.get("color", tokens()["accent"])) if it.get("spark") else ""
        note = f'<div class="note">{it["note"]}</div>' if it.get("note") else ""
        cells.append(f'<div class="kpi"><div class="label">{it["label"]}</div>'
                     f'<div class="value">{it["value"]}</div>{note}{spark}</div>')
    st.markdown(f'<div class="kpis">{"".join(cells)}</div>', unsafe_allow_html=True)


def score_ring(score: float, band: str, size: int = 76) -> str:
    """Donut showing the 0-100 risk score in the band colour."""
    color = BAND_COLOR.get(band, "#8D9AAE")
    r = 30
    c = 2 * 3.14159 * r
    filled = c * max(0.0, min(score, 100.0)) / 100
    return (
        f'<svg class="ring" width="{size}" height="{size}" viewBox="0 0 76 76" role="img" '
        f'aria-label="Risk score {score:.0f} of 100">'
        f'<circle cx="38" cy="38" r="{r}" fill="none" stroke="currentColor" stroke-opacity="0.12" stroke-width="7"/>'
        f'<circle cx="38" cy="38" r="{r}" fill="none" stroke="{color}" stroke-width="7" stroke-linecap="round" '
        f'stroke-dasharray="{filled:.1f} {c:.1f}" transform="rotate(-90 38 38)"/>'
        f'<text x="38" y="42" text-anchor="middle" font-size="19" font-weight="750" fill="currentColor" '
        f'font-family="{FONT}">{score:.0f}</text></svg>'
    )
