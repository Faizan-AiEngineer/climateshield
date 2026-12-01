"""Artifact rendering shared by the Streamlit research workspaces."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from affine import Affine
from pyproj import Transformer
from rasterio.features import rasterize
from shapely import transform as reproject_geom
from shapely.geometry import mapping, shape

INK = "#193934"
TEAL = "#197b70"
MUTED = "#5b7470"
BG = "#f0f6f3"
OUTLINE = "#4b6962"
FLOOD_SCALE = [[0, "#e8f0e4"], [0.18, "#adcebb"], [0.5, "#4eab9a"], [1, "#06544c"]]
COVERAGE_SCALE = [[0, "#e4e9e9"], [0.45, "#aac1b5"], [1, "#416c5c"]]

STYLE = """
<style>
[data-testid="stAppViewContainer"] { background:#f5f8f5; }
[data-testid="stHeader"] {background:#f5f8f5;}
[data-testid="stAppDeployButton"] {display:none;}
[data-testid="stMainBlockContainer"] { max-width:1350px; padding-top:2rem; padding-bottom:3rem; }
[data-testid="stSidebar"] { background:#e8f2ec; border-right:1px solid #d4e2da; }
[data-testid="stSidebar"] label { color:#23453d; }
[data-testid="stMetric"] { padding:0.85rem 1rem; color:#193934; min-height:6.6rem; }
[data-testid="stMetricLabel"] { color:#405d54; font-size:.85rem; }
[data-testid="stMetricValue"] { color:#183d34; font-size:1.7rem; }
[data-testid="stSidebarContent"] [role="radiogroup"] { gap:.5rem; }
.welcome { background:#173c33; color:#fff; border-radius:17px; padding:1.9rem 2.1rem 2.0rem; margin:.2rem 0 .75rem; }
.welcome strong { font-size:.78rem; color:#d2e9db; letter-spacing:.1em; text-transform:uppercase; }
.welcome h1 { color:#fff; font-size:clamp(1.9rem, 4vw, 3.55rem); line-height:1.10; margin:.38rem 0 .45rem; padding:0; letter-spacing:-.045em; }
.welcome p { color:#e8f3ed; font-size:.96rem; margin:0; max-width:54ch; }
.sidebar-mark { width:2.45rem; height:2.45rem; background:#1a5144; color:white; border-radius:11px; display:grid; place-items:center; font-weight:800; letter-spacing:-.07em; }
.brand-name { color:#193934; font-size:1.1rem; font-weight:750; letter-spacing:-.035em; margin:.55rem 0 .15rem; }
.brand-detail { color:#456357; font-size:.79rem; margin-bottom:.9rem; }
@media (max-width:720px) {
  [data-testid="stMainBlockContainer"] { padding:1rem .8rem 2rem; }
  .welcome { border-radius:12px; padding:1.2rem; }
}
</style>
"""


def get_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def theme(figure, height=420, showlegend=False):
    figure.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=8, r=10, t=15, b=12),
        font=dict(family="Arial, sans-serif", color=INK, size=12),
        showlegend=showlegend,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=BG,
        hoverlabel=dict(font_size=12),
    )
    return figure


def district_geometry(quality, districts):
    project = Transformer.from_crs("EPSG:4326", quality["grid"]["crs"], always_xy=True)
    groups = {}
    for feature in districts["features"]:
        geo = reproject_geom(shape(feature["geometry"]), project.transform, interleaved=False)
        groups[feature["properties"]["district"]] = geo
    return groups


def map_figure(table, quality, geometries, value, *, district, mode="flood"):
    height, width = quality["grid"]["height"], quality["grid"]["width"]
    affine = Affine(*quality["grid"]["transform"])
    shape_ = (height, width)
    x = (affine.c + (np.arange(width) + 0.5) * affine.a) / 1000
    y = (affine.f + (np.arange(height) + 0.5) * affine.e) / 1000
    z = np.full(shape_, np.nan, dtype=np.float32)
    z[table.row.to_numpy(), table.col.to_numpy()] = table[value].to_numpy(dtype=np.float32)
    if district in geometries:
        valid = rasterize(
            [(mapping(geometries[district]), 1)], out_shape=shape_, transform=affine, dtype="uint8"
        )
        z[valid != 1] = np.nan
    colors = COVERAGE_SCALE if mode == "coverage" else FLOOD_SCALE
    title = {
        "coverage": "Observed land",
        "rank": "Relative score",
        "flood": "Flood fraction",
    }[mode]
    tick = ".0%" if mode != "rank" else ".2f"
    f = go.Figure(
        go.Heatmap(
            x=x,
            y=y,
            z=z,
            zmin=0,
            zmax=1,
            colorscale=colors,
            colorbar=dict(
                title=dict(text=title, side="right"), tickformat=tick, len=0.62, thickness=11
            ),
            hovertemplate=f"x %{{x:.1f}} km · y %{{y:.1f}} km<br>{title} %{{z:{tick}}}<extra></extra>",
            hoverongaps=False,
        )
    )
    for name, area in geometries.items():
        outline = area.boundary
        lines = list(outline.geoms) if hasattr(outline, "geoms") else [outline]
        for line in lines:
            coords = np.asarray(line.coords) / 1000
            f.add_scatter(
                x=coords[:, 0],
                y=coords[:, 1],
                mode="lines",
                line=dict(color=OUTLINE, width=1.15 if name == district else 0.75),
                text=name,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
    f.update_xaxes(title="Easting (km)", showgrid=False, zeroline=False)
    f.update_yaxes(
        title="Northing (km)", scaleanchor="x", scaleratio=1, showgrid=False, zeroline=False
    )
    if district in geometries:
        lo_x, lo_y, hi_x, hi_y = geometries[district].bounds
        f.update_xaxes(range=[lo_x / 1000 - 3, hi_x / 1000 + 3])
        f.update_yaxes(range=[lo_y / 1000 - 3, hi_y / 1000 + 3])
    f.update_layout(dragmode="pan")
    return theme(f, height=530)


def horizontal_bars(frame: pd.DataFrame, value, names, label, *, height=315, color=TEAL):
    table = frame.sort_values(value, ascending=True)
    figure = go.Figure(
        go.Bar(
            x=table[value],
            y=table[names],
            orientation="h",
            marker_color=color,
            hovertemplate="%{y}<br>%{x:,.2f}<extra></extra>",
        )
    )
    figure.update_xaxes(title=label, gridcolor="#e0ebe4")
    return theme(figure, height=height)
