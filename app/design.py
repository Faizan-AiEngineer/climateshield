"""Shared Streamlit dashboard styles and compact evidence components."""

from html import escape

import streamlit as st

STYLE = """
<style>
:root {
  --cs-ink:#102d2a; --cs-muted:#506660; --cs-teal:#00665b;
  --cs-line:#dce7e2; --cs-surface:#fff; --cs-page:#f4f7f6;
}
[data-testid="stAppViewContainer"] {background:var(--cs-page)}
[data-testid="stHeader"] {background:transparent}
[data-testid="stHeader"],[data-testid="stHeader"] * {pointer-events:none!important}
[data-testid="stHeader"] button,[data-testid="stHeader"] a,
[data-testid="stSidebarCollapsedControl"] {pointer-events:auto!important}
[data-testid="stAppDeployButton"] {display:none}
[data-testid="stMainBlockContainer"] {max-width:1760px;padding:1rem 1.65rem 2.5rem}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap:1rem}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3 {
  color:var(--cs-ink); font-family:"Segoe UI",system-ui,sans-serif; letter-spacing:-.026em;
}
[data-testid="stMain"] h1 {font-size:clamp(1.9rem,3vw,2.65rem);line-height:1.11;padding:.12rem 0 .22rem}
[data-testid="stMain"] h2,[data-testid="stMain"] h3 {font-size:1.15rem;line-height:1.25;padding:.04rem 0 .15rem}
[data-testid="stMain"] [data-testid="stCaptionContainer"] {color:var(--cs-muted)}
[data-testid="stSidebar"] {
  background:linear-gradient(165deg,#09483e 0%,#06372f 44%,#032e28 100%);
  border-right:1px solid #083d33;
}
[data-testid="stSidebarHeader"], [data-testid="stSidebarContent"], [data-testid="stSidebarNav"] {
  background:transparent;
}
[data-testid="stSidebarHeader"] {padding:.9rem .8rem .55rem 1rem; min-height:5.1rem}
[data-testid="stSidebarLogo"] {width:13.5rem!important;height:3.65rem!important;max-width:100%!important;object-fit:contain;object-position:left center}
[data-testid="stSidebarNav"] {padding:.15rem .56rem .4rem;max-height:none}
[data-testid="stSidebarNavItems"] {max-height:none}
[data-testid="stSidebarNavSeparator"] {border-color:#2e5f54}
[data-testid="stSidebarNav"] a {color:#f3fffa;border-radius:.55rem;min-height:2.34rem;padding:.33rem .62rem;font-family:"Segoe UI",system-ui,sans-serif;font-weight:560}
[data-testid="stSidebarNav"] a [data-testid="stMarkdownContainer"] p {color:inherit}
[data-testid="stSidebarNavLink"] span:not([data-testid="stIconMaterial"]) {
  white-space:normal!important;text-overflow:clip!important;overflow:visible!important
}
[data-testid="stSidebarNav"] a:hover {background:#1c5a4d;color:#fff}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:#226c5c;color:#fff;font-weight:700}
[data-testid="stSidebarNav"] [data-testid*="Section"] {color:#bce0ce}
[data-testid="stSidebar"] button {color:#e1f8eb}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.58rem}
.cs-study {border-top:1px solid #2e6155;padding:.8rem 0;color:#e2f7ee;font-size:.86rem;line-height:1.55}
.cs-study strong {color:#fff;display:block}
.cs-study small {display:block;color:#b5d8c8;margin-top:.45rem}
.cs-toolbar {display:flex;gap:.55rem;flex-wrap:wrap;align-items:center}
.cs-chip {display:inline-flex;align-items:center;gap:.42rem;border:1px solid #dce7e2;color:#203f39;
  background:#edf5f2;border-radius:7px;font-size:.82rem;font-weight:650;padding:.36rem .64rem;white-space:normal}
.cs-chip small {color:#516a61;font-size:.72rem;font-weight:650;text-transform:uppercase;letter-spacing:.055em}
.st-key-dashboard-toolbar {border-bottom:1px solid var(--cs-line);padding:0 2.85rem .42rem 0}
.st-key-dashboard-toolbar [data-testid="stPageLink"] a {background:#fff;border:1px solid var(--cs-line);border-radius:.48rem}
[data-testid="stMain"] [data-testid="stCaptionContainer"] p {color:#4b635c;opacity:1}
[data-testid="stMetric"] {background:linear-gradient(145deg,#f7fcf9,#eaf3ef);border:1px solid #dae7e1;
  padding:.55rem .65rem!important;border-radius:.75rem;color:var(--cs-ink);min-height:4.85rem;}
[data-testid="stMetricLabel"] p {color:#2d4d44;font-size:.83rem;font-weight:650;white-space:normal}
[data-testid="stMetricValue"] {color:#0b3b32;font-size:clamp(1.25rem,2vw,2rem);font-weight:720;letter-spacing:-.04em;line-height:1.17}
[data-testid="stMetricDelta"] {font-size:.78rem}
[data-testid="stMetric"] [data-testid="stIconMaterial"] {color:#057568}
[class*="st-key-panel-"][data-testid="stVerticalBlock"] {gap:.63rem}
[data-testid="stVerticalBlockBorderWrapper"]:has(> [class*="st-key-panel-"]),
[class*="st-key-panel-"][data-testid="stVerticalBlock"] {
  background:var(--cs-surface);border-color:var(--cs-line);border-radius:.86rem;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(> [class*="st-key-panel-"]) {
  box-shadow:0 1px 2px #072b2710,0 3px 12px #1b453a06;
}
.cs-panel-title {display:flex;justify-content:space-between;align-items:baseline;gap:.8rem;color:var(--cs-ink);
  padding:.12rem 0 .36rem;border-bottom:1px solid var(--cs-line);margin-bottom:.11rem}
.cs-panel-title h2 {margin:0;font-size:1.12rem!important;line-height:1.3}
.cs-panel-title small {color:#49675c;font-size:.76rem;font-weight:650}
.cs-map-title {background:linear-gradient(95deg,#075045,#126756);color:#fff;margin:0;padding:.57rem .72rem;
  border-radius:.5rem;align-items:center;border:0}
.cs-map-title h2,.cs-map-title small {color:#effcf5!important}
.cs-facts {padding:0!important;list-style:none!important;margin:0!important}
.cs-facts-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:.85rem}
.cs-facts li {display:grid;grid-template-columns:.77rem 1fr auto;gap:.55rem;
  align-items:center;padding:.42rem 0;border-bottom:1px solid #e8efec;color:#284642;font-size:.84rem}
.cs-facts li:last-child {border-bottom:0}
.cs-swatch {width:.66rem;height:.66rem;display:inline-block;border-radius:3px;border:1px solid #17372b20}
.cs-facts strong {font-size:.81rem;white-space:nowrap;font-variant-numeric:tabular-nums}
[data-testid="stDataFrame"] {border-radius:.45rem;overflow:hidden}
[data-testid="stPlotlyChart"] {border-radius:.46rem;overflow:hidden}
[data-testid="stPlotlyChart"] .modebar {margin:.25rem;border-radius:.38rem}
[data-testid="stExpander"] details {border-color:var(--cs-line);border-radius:.56rem;background:#fff}
@media (max-width:850px) {
  [data-testid="stMainBlockContainer"] {padding:1rem .8rem 1.7rem}
  [data-testid="stMetric"] {min-height:4.85rem}
  [data-testid="stMetricValue"] {font-size:1.44rem}
  .cs-panel-title {flex-wrap:wrap;gap:.12rem}
}
@media (max-width:640px) {
  [data-testid="stMainBlockContainer"] {padding-top:3.85rem}
  [data-testid="stHorizontalBlock"] {flex-wrap:wrap;gap:.55rem}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width:min(100%,13.2rem);flex:1 1 100%}
  .st-key-dashboard-toolbar {padding:0 0 .42rem}
  .cs-facts-grid {grid-template-columns:repeat(2,minmax(0,1fr))}
  .cs-chip {font-size:.76rem} .cs-map-title {padding:.43rem .55rem}
}
</style>
"""


def panel_title(title, detail="", *, map_header=False):
    styles = "cs-panel-title cs-map-title" if map_header else "cs-panel-title"
    st.html(f'<div class="{styles}"><h2>{escape(title)}</h2><small>{escape(detail)}</small></div>')


def fact_list(rows, *, compact=False):
    values = "".join(
        f'<li><span class="cs-swatch" style="background:{color}"></span>'
        f"<span>{escape(label)}</span><strong>{escape(value)}</strong></li>"
        for label, color, value in rows
    )
    classes = "cs-facts cs-facts-grid" if compact else "cs-facts"
    st.html(f'<ul class="{classes}">{values}</ul>')


def toolbar(section, scope, reports):
    with st.container(key="dashboard-toolbar"):
        details, action = st.columns([5, 1], vertical_alignment="center")
        details.html(
            '<div class="cs-toolbar">'
            f'<span class="cs-chip"><small>Workspace</small> {escape(section)}</span>'
            f'<span class="cs-chip"><small>Study</small> {escape(scope)}</span>'
            "</div>"
        )
        action.page_link(reports, label="Exports", icon=":material/download:", width="stretch")
