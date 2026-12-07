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
_FAMILY_LIGHT = ["#3F74D8", "#D0702F", "#1E9C80", "#B08A2E", "#C2608C", "#7A68E0"]
_FAMILY_DARK = ["#5B8DEF", "#D9773A", "#2AA286", "#C0962F", "#D2608F", "#9A8AF0"]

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
            "accent": "#D4AE57", "ink": "#E6EBF2", "muted": "#9AA4B2", "rule": "#33415A",
            "surface": "#0F1620", "panel": "#141C27", "panel_border": "#253142", "unflagged": "#4A5669", "node": "#C9D2DE",
            "money_in": "#338ced", "money_out": "#e76624", "loan": "#00a888", "login": "#6B7889",
        }
    return {
        "accent": "#8A6417", "ink": "#0F1722", "muted": "#5B6472", "rule": "#C9D1DB",
        "surface": "#FFFFFF", "panel": "#FFFFFF", "panel_border": "#E1E5EB", "unflagged": "#B4BDC8", "node": "#1B2533",
        "money_in": "#257de0", "money_out": "#f47230", "loan": "#00b894", "login": "#9AA5B2",
    }


def family_colors() -> dict[str, str]:
    return dict(zip(FAMILY_ORDER, _FAMILY_DARK if is_dark() else _FAMILY_LIGHT, strict=True))


def style_fig(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    """Layout that leaves text and grid colours to Streamlit's light/dark chart theme."""
    t = tokens()
    fig.update_layout(
        height=height,
        font=dict(family=FONT, size=13, color=t["muted"]),
        margin=dict(l=4, r=12, t=8 if not legend else 36, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", traceorder="normal", font=dict(size=12)),
        hoverlabel=dict(font=dict(family=FONT, size=13)),
        bargap=0.32,
    )
    fig.update_xaxes(showline=False, ticks="", tickfont=dict(size=13, color=t["muted"]),
                     title_font=dict(size=13, color=t["muted"]))
    fig.update_yaxes(zeroline=False, tickfont=dict(size=13, color=t["muted"]),
                     title_font=dict(size=13, color=t["muted"]))
    return fig


def chart(fig: go.Figure) -> None:
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG, theme="streamlit")


# ---------------------------------------------------------------------- CSS
def inject_css() -> None:
    t = tokens()
    st.markdown(
        f"<style>:root {{ --panel: {t['panel']}; --panel-border: {t['panel_border']}; "
        f"--accent: {t['accent']}; --muted-c: {t['muted']}; --ink: {t['ink']}; }}</style>",
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        :root { --muted: var(--muted-c, color-mix(in srgb, currentColor 68%, transparent));
                --hair: color-mix(in srgb, currentColor 13%, transparent);
                --tint: color-mix(in srgb, currentColor 5%, transparent); }
        .block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1320px; }
        h1 { letter-spacing: -0.025em; }
        h2, h3 { letter-spacing: -0.015em; }
        [data-testid="stMetricValue"], [data-testid="stDataFrame"], .num { font-variant-numeric: tabular-nums; }
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; font-size: .88rem; }

        [data-testid="stMarkdownContainer"] p.lede { font-size: 1.45rem; line-height: 1.42; letter-spacing: -0.012em; max-width: 44rem; margin: .1rem 0 .4rem 0; font-weight: 500; }
        [data-testid="stMarkdownContainer"] p.lede b { font-weight: 750; }
        [data-testid="stMarkdownContainer"] p.sub { color: var(--muted); max-width: 44rem; margin: 0 0 .25rem 0; font-size: .95rem; }

        /* KPI strip: one panel, hairline dividers, sparkline under each value */
        .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border: 1px solid var(--panel-border);
                border-radius: 14px; background: var(--panel); margin: 1.1rem 0 1.4rem 0; overflow: hidden; }
        .kpi { padding: 1rem 1.2rem 1.05rem 1.2rem; border-left: 1px solid var(--panel-border); min-width: 0; }
        .kpi:first-child { border-left: 0; }
        .kpi .label { color: var(--muted); font-size: .84rem; }
        .kpi .value { font-size: 1.9rem; font-weight: 750; letter-spacing: -0.02em; line-height: 1.15; margin-top: .2rem; font-variant-numeric: tabular-nums; }
        .kpi .note { color: var(--muted); font-size: .8rem; margin-top: .15rem; }
        .kpi svg { display: block; margin-top: .45rem; width: 100%; height: 26px; }
        .kpi .meter { height: 6px; border-radius: 3px; background: var(--hair); margin-top: .9rem; overflow: hidden; }
        .kpi .meter i { display: block; height: 100%; background: var(--accent); border-radius: 3px; }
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

        .evidence { border: 1px solid var(--panel-border); border-left: 3px solid var(--c); border-radius: 10px;
                    padding: .7rem .95rem; margin: 0 0 .65rem 0; background: var(--panel); }
        .evidence .rule { font-weight: 650; display: flex; justify-content: space-between; gap: 1rem; }
        .evidence .rule span { color: var(--muted); font-weight: 500; font-size: .82rem; white-space: nowrap; }
        .evidence .what { margin-top: .15rem; }
        .evidence .meta { color: var(--muted); font-size: .82rem; margin-top: .2rem; }

        .case-head { display: flex; align-items: center; gap: 1.2rem; margin: .4rem 0 1.2rem 0; }
        .case-head .ring { flex: none; }
        .case-head h1 { margin: 0; padding: 0; font-size: 2rem; line-height: 1.15; }
        .case-head .meta { color: var(--muted); margin-top: .4rem; font-size: .9rem; display: flex; align-items: center;
                           gap: .5rem; flex-wrap: wrap; }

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

        /* Clickable list rows (overview "Start here", mobile queue) */
        .rowlink { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: .2rem 1rem;
                    padding: .72rem .15rem; border-top: 1px solid var(--hair); text-decoration: none !important;
                    color: inherit !important; }
        .rowlink:first-child { border-top: 0; }
        .rowlink:hover .nm { color: var(--accent); }
        .rowlink .nm { font-weight: 650; display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; }
        .rowlink .sub2 { color: var(--muted); font-size: .86rem; margin-top: .15rem; }
        .rowlink .end { text-align: right; font-variant-numeric: tabular-nums; }
        .rowlink .end b { font-size: 1.05rem; display: block; }
        .rowlink .end span { color: var(--muted); font-size: .8rem; }
        .rowlink .chev { color: var(--muted); margin-left: .5rem; }
        .rowlist { margin-top: .2rem; }
        .linkout { color: var(--accent) !important; font-weight: 600; text-decoration: none !important; }

        .banner { border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent); border-left: 3px solid var(--accent);
                  background: color-mix(in srgb, var(--accent) 10%, transparent); border-radius: 10px;
                  padding: .65rem .9rem; margin: .2rem 0 1rem 0; }

        /* Streamlit widgets in the brand */
        a[data-testid="stSidebarNavLink"][aria-current="page"] { box-shadow: inset 3px 0 0 var(--accent); }
        a[data-testid="stSidebarNavLink"][aria-current="page"] span { color: var(--accent) !important; }
        [data-testid="stMarkdownContainer"] code { color: var(--accent); background: color-mix(in srgb, var(--accent) 12%, transparent); }
        [data-testid="stMultiSelect"] span[data-tag][aria-label="Critical"] { background: color-mix(in srgb, #dc3c3d 22%, transparent) !important; }
        [data-testid="stMultiSelect"] span[data-tag][aria-label="High"] { background: color-mix(in srgb, #f18a59 22%, transparent) !important; }
        [data-testid="stMultiSelect"] span[data-tag][aria-label="Medium"] { background: color-mix(in srgb, #f2b01e 24%, transparent) !important; }
        [data-testid="stMultiSelect"] span[data-tag], [data-testid="stMultiSelect"] span[data-tag] span,
        [data-testid="stMultiSelect"] span[data-tag] button { color: var(--ink) !important; }

        /* Equal-height paired panels */
        .st-key-pair_a, .st-key-pair_b { min-height: 0; }
        .members-count { color: var(--muted); font-size: .84rem; font-weight: 500; margin-left: .4rem; }
        .st-key-members { mask-image: linear-gradient(to bottom, #000 90%, transparent); }

        /* HTML tables that wrap (rule definitions) */
        table.defs { width: 100%; border-collapse: collapse; font-size: .9rem; }
        table.defs th { text-align: left; font-weight: 600; color: var(--muted); font-size: .86rem; padding: .55rem .6rem;
                        border-bottom: 1px solid var(--panel-border); }
        table.defs td { padding: .7rem .6rem; border-bottom: 1px solid var(--panel-border); vertical-align: top; }
        table.defs .n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
        table.defs .code { font-weight: 650; white-space: nowrap; }
        table.defs .bar { display: inline-block; width: 46px; height: 6px; border-radius: 3px; background: var(--hair);
                          margin-right: .5rem; vertical-align: middle; overflow: hidden; }
        table.defs .bar i { display: block; height: 100%; background: var(--accent); }

        /* Mobile bar list (replaces horizontal bar charts on phones) */
        .hbar { padding: .45rem 0; }
        .hbar .lbl { display: flex; justify-content: space-between; font-size: .9rem; }
        .hbar .lbl b { font-variant-numeric: tabular-nums; }
        .hbar .trk { height: 8px; border-radius: 4px; background: var(--hair); margin-top: .3rem; overflow: hidden; }
        .hbar .trk i { display: block; height: 100%; border-radius: 4px; }

        /* Pipeline flow (HTML, readable at any width) */
        .flow { margin: 1rem 0 1.4rem 0; }
        .flow .orch { border: 1px dashed var(--panel-border); border-radius: 10px; padding: .55rem .9rem; margin-bottom: .8rem;
                      display: flex; gap: .6rem; align-items: baseline; flex-wrap: wrap; }
        .flow .orch b { font-weight: 650; }
        .flow .orch span { color: var(--muted); font-size: .88rem; }
        .flow .row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 2rem; position: relative; }
        .flow .row + .row { margin-top: 2rem; }
        .flow .nd { background: var(--panel); border: 1px solid var(--panel-border); border-radius: 10px; padding: .8rem .95rem;
                    position: relative; }
        .flow .nd .tt { font-weight: 650; font-size: 1rem; }
        .flow .nd .ss { color: var(--muted); font-size: .86rem; margin-top: .2rem; }
        .flow .nd:not(:last-child)::after { content: "→"; position: absolute; right: -1.45rem; top: 50%; transform: translateY(-50%);
                                            color: var(--muted); font-size: 1.1rem; }
        .flow .nd.end { background: var(--accent); border-color: var(--accent); }
        .flow .nd.end .tt, .flow .nd.end .ss { color: var(--panel); }
        .flow .turn { color: var(--muted); font-size: .9rem; text-align: right; margin: .5rem 0 -1.3rem 0; padding-right: 2.5rem; }

        .rulecard { border: 1px solid var(--panel-border); background: var(--panel); border-radius: 10px; padding: .8rem .95rem;
                    margin-bottom: .7rem; }
        .rulecard .hd { font-weight: 650; }
        .rulecard .bd2 { font-size: .9rem; margin: .25rem 0 .45rem 0; }
        .rulecard .mt { color: var(--muted); font-size: .84rem; }
        .rulecard .trk { height: 4px; border-radius: 2px; background: var(--hair); margin-top: .45rem; overflow: hidden; }
        .rulecard .trk i { display: block; height: 100%; background: var(--accent); }
        * { hyphens: none; }

        @media (min-width: 641px) { .seq .step span:last-child { white-space: nowrap; } }

        .desktop-text { display: block; }
        .mobile-only { display: none; }
        @media (max-width: 640px) {
          .mobile-only { display: block; }
          .st-key-desktop_only, [class*="st-key-desktop_chart"], .desktop-text { display: none !important; }
          .st-key-pair_a, .st-key-pair_b, .st-key-members,
          [data-testid="stLayoutWrapper"]:has(> .st-key-pair_a), [data-testid="stLayoutWrapper"]:has(> .st-key-pair_b),
          [data-testid="stLayoutWrapper"]:has(> .st-key-members) { height: auto !important; max-height: none !important;
            overflow: visible !important; }
          .st-key-members { mask-image: none; }
          [data-testid="stColumn"] + [data-testid="stColumn"] { margin-top: .5rem; }
          [data-testid="stHorizontalBlock"] { gap: .6rem !important; }
          .evidence .rule { flex-direction: column; gap: .1rem; }
          .case-head { align-items: flex-start; }
          .case-head h1 { font-size: 1.6rem; }
          .flow .row { grid-template-columns: 1fr; gap: 1.6rem; }
          .flow .row + .row { margin-top: 1.6rem; }
          .flow .nd:not(:last-child)::after { content: "↓"; right: auto; left: 50%; top: auto; bottom: -1.35rem; transform: none; }
          .flow .turn { text-align: center; margin: -.4rem 0 1.5rem 0; padding-right: 0; }
          table.defs { display: none; }
        }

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
    """items: dicts with label, value, optional note, spark (list) / color, or meter (0-1)."""
    cells = []
    for it in items:
        spark = sparkline(it.get("spark", []), it.get("color", tokens()["accent"])) if it.get("spark") else ""
        if it.get("meter") is not None:
            spark = f'<div class="meter"><i style="width:{it["meter"] * 100:.0f}%"></i></div>'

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


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"


def row_link(user_id: str, name: str, band: str, sub: str, score: float, extra: str = "") -> str:
    """One clickable account row that opens the case file (works on phone and desktop)."""
    return (f'<a class="rowlink" href="case_file?account={user_id}" target="_self">'
            f'<div><div class="nm">{html.escape(name)} {band_html(band)}</div>'
            f'<div class="sub2">{html.escape(sub)}</div></div>'
            f'<div class="end"><b>{score:.0f}<span class="chev">›</span></b><span>{extra}</span></div></a>')


def hbar_list(items: list[tuple[str, float, str]], max_value: float, suffix: str = "") -> str:
    """Phone-friendly bar list: (label, value, color)."""
    rows = "".join(
        f'<div class="hbar"><div class="lbl"><span>{html.escape(lbl)}</span><b>{v:,.0f}{suffix}</b></div>'
        f'<div class="trk"><i style="width:{100 * v / max_value:.1f}%;background:{c}"></i></div></div>'
        for lbl, v, c in items)
    return f'<div class="mobile-only">{rows}</div>'
