"""Render bounded previews of validated observation and land-cover rasters."""

from base64 import b64encode
from io import BytesIO

import numpy as np
import plotly.graph_objects as go
import rasterio as rio
import streamlit as st
from affine import Affine
from PIL import Image, ImageColor
from presentation import theme
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import box

from climateshield.processing import raw_path, read_json
from climateshield.registry import checked_output

OBSERVATION_LEGEND = (
    ("Unknown / outside", "#bccbcc"),
    ("Observed dry", "#b6e2bf"),
    ("Mapped inundation", "#006d71"),
    ("Reference water", "#359bd3"),
    ("Excluded", "#f0a234"),
    ("Advisory flag", "#b66ac7"),
)
CHANGE_LEGEND = (
    ("Outside common land", "#bdcccc"),
    ("Dry on both dates", "#c5dec6"),
    ("Persistent inundation", "#006365"),
    ("Newly mapped inundation", "#25a5d3"),
    ("No longer mapped", "#f1a32c"),
)
LAND_NAMES = ("land_n24e066", "land_n27e066")
LAND_COLORS = {
    10: "#35634b",
    20: "#827b54",
    30: "#a1a779",
    40: "#7f9459",
    50: "#baaa9d",
    60: "#c5b898",
    70: "#edeae3",
    80: "#517f8d",
    90: "#708f73",
    95: "#537d61",
    100: "#a5a88d",
}
MAP_CONFIG = {
    "displaylogo": False,
    "displayModeBar": True,
    "scrollZoom": True,
    "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"],
    "modeBarButtonsToAdd": ["zoomIn2d", "zoomOut2d", "resetScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}


@st.cache_data(max_entries=10, show_spinner=False)
def raster_preview(path, digest):
    with rio.open(checked_output(path, digest)) as source:
        factor = min(1, 840 / max(source.width, source.height))
        height = max(1, round(source.height * factor))
        width = max(1, round(source.width * factor))
        data = source.read(1, out_shape=(height, width), resampling=Resampling.nearest)
        transform = source.transform @ Affine.scale(source.width / width, source.height / height)
        return data, tuple(transform)[:6], source.crs.to_wkt()


@st.cache_data(max_entries=4, show_spinner=False)
def worldcover_context(root, signatures, affine, crs, width, height):
    transform = Affine(*affine)
    registry = read_json(root / "data/raw/registry.json")
    data = np.full((height, width), 255, dtype=np.uint8)
    for name, digest in zip(LAND_NAMES, signatures, strict=True):
        if registry[name]["sha256"] != digest:
            raise ValueError("Land-cover registry changed")
        path = raw_path(root, name, registry)
        with (
            rio.open(path) as source,
            WarpedVRT(
                source,
                crs=crs,
                transform=transform,
                width=width,
                height=height,
                nodata=255,
                resampling=Resampling.nearest,
            ) as preview,
        ):
            layer = preview.read(1, masked=True)
            valid = ~np.ma.getmaskarray(layer) & (layer.data != 0)
            data[valid] = layer.data[valid]
    return data


def blend_classes(values, legend, context=None):
    base = np.full((*values.shape, 3), ImageColor.getrgb("#eef3ef"), dtype=np.uint8)
    if context is not None:
        for code, color in LAND_COLORS.items():
            base[context == code] = ImageColor.getrgb(color)
    for code, (_, color) in enumerate(legend):
        selected = values == code
        opacity = (0.26 if code == 0 else 0.78 if code == 1 else 0.96) if context is not None else 1
        rgb = np.array(ImageColor.getrgb(color))
        base[selected] = np.rint(base[selected] * (1 - opacity) + rgb * opacity).astype(np.uint8)
    return base


def observation_map(root, path, digest, shapes, legend, *, use_context=False, height=500):
    values, affine, crs = raster_preview(path, digest)
    transform = Affine(*affine)
    if set(np.unique(values)) - (set(range(len(legend))) | {255}):
        raise ValueError("Observation preview has unrecognized classes")
    ny, nx = values.shape
    context = None
    if use_context:
        try:
            registry = read_json(root / "data/raw/registry.json")
            signatures = tuple(registry[name]["sha256"] for name in LAND_NAMES)
            context = worldcover_context(root, signatures, affine, crs, nx, ny)
        except (OSError, ValueError, KeyError, rio.errors.RasterioError):
            st.caption("Pinned WorldCover context unavailable. Showing observation classes alone.")
    buffer = BytesIO()
    Image.fromarray(blend_classes(values, legend, context)).save(buffer, format="PNG")
    image = "data:image/png;base64," + b64encode(buffer.getvalue()).decode("ascii")
    x0, y0 = transform.c / 1000, transform.f / 1000
    dx, dy = transform.a / 1000, transform.e / 1000
    x1, y1 = x0 + dx * nx, y0 + dy * ny
    figure = go.Figure(
        go.Image(
            source=image,
            x0=x0 + dx / 2,
            y0=y0 + dy / 2,
            dx=dx,
            dy=dy,
            hovertemplate="Easting %{x:.1f} km<br>Northing %{y:.1f} km<extra></extra>",
        )
    )
    bounds = box(x0 * 1000, y1 * 1000, x1 * 1000, y0 * 1000)
    for name, shape in shapes.items():
        outline = shape.boundary.intersection(bounds).simplify(100)
        lines = outline.geoms if hasattr(outline, "geoms") else [outline]
        for line in lines:
            if line.geom_type != "LineString" or line.is_empty:
                continue
            xy = np.asarray(line.coords) / 1000
            figure.add_scatter(
                x=xy[:, 0],
                y=xy[:, 1],
                mode="lines",
                line=dict(color="#163b34", width=1.3),
                text=name,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
        district = shape.intersection(bounds)
        if district.area > bounds.area * 0.10:
            center = district.representative_point()
            figure.add_annotation(
                x=center.x / 1000,
                y=center.y / 1000,
                text=name,
                showarrow=False,
                bgcolor="#f4faf1",
                borderpad=3,
                font=dict(size=11, color="#173c32"),
            )
    scale = 20 if x1 - x0 > 70 else 10
    origin, baseline = x0 + 3, y1 + 4
    figure.add_shape(
        type="line",
        x0=origin,
        x1=origin + scale,
        y0=baseline,
        y1=baseline,
        line=dict(color="#07372e", width=3),
    )
    figure.add_annotation(
        x=origin + scale / 2,
        y=baseline + 2,
        text=f"{scale} km",
        showarrow=False,
        bgcolor="#f4faf1",
        borderpad=2,
        font=dict(size=11, color="#173c32"),
    )
    figure.add_annotation(
        x=x0 + 4,
        y=y0 - 5,
        text="▲ N",
        showarrow=False,
        bgcolor="#103d35",
        borderpad=4,
        font=dict(size=12, color="#ffffff"),
        hovertext="Projected grid north",
    )
    figure.update_xaxes(visible=False, range=[x0, x1], constrain="domain")
    figure.update_yaxes(
        visible=False, range=[y1, y0], scaleanchor="x", scaleratio=1, constrain="domain"
    )
    figure.update_layout(dragmode="pan", margin=dict(l=0, r=0, t=0, b=0))
    figure = theme(figure, height)
    figure.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        plot_bgcolor="#edf3ee",
        modebar=dict(bgcolor="rgba(250,255,251,.94)", color="#315e51", activecolor="#0c7160"),
    )
    return figure, context is not None
