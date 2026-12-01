"""Generate a short, attributed case-study PDF from validated release artifacts."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from textwrap import wrap

import numpy as np
import pandas as pd
from affine import Affine
from PIL import Image
from pyproj import Transformer
from rasterio.features import rasterize
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from shapely import transform
from shapely.geometry import shape

from .processing import read_json
from .registry import checked_output, sha256, write_json

INK, TEAL, LIGHT, MUTED = "#183b33", "#197b70", "#e8f2ec", "#485f58"
DISCLAIMER = "Historical research only. Operational decisions require authoritative forecasts and local expertise."


def checked_artifact(path, fingerprint):
    result = read_json(path)
    if result.get("data_fingerprint") != fingerprint:
        raise ValueError(f"{path.name} must be rebuilt for the current data foundation")
    return result


def overview_image(frame, quality, district_shapes):
    grid = quality["grid"]
    size = (grid["height"], grid["width"])
    image = np.full((*size, 3), [224, 232, 229], dtype=np.uint8)
    fractions = frame.fraction_flooded.to_numpy()
    valid = np.isfinite(fractions)
    x, y = frame.row.to_numpy()[valid], frame.col.to_numpy()[valid]
    fraction = fractions[valid, None]
    lo, hi = np.array([207, 231, 218]), np.array([5, 91, 82])
    image[x, y] = np.round(lo + fraction * (hi - lo)).astype("uint8")
    projection = Transformer.from_crs("EPSG:4326", grid["crs"], always_xy=True)
    district_bounds = [
        transform(shape(item["geometry"]), projection.transform, interleaved=False).boundary
        for item in district_shapes["features"]
    ]
    outline = rasterize(
        district_bounds,
        out_shape=size,
        transform=Affine(*grid["transform"]),
        dtype="uint8",
        all_touched=True,
    )
    image[outline == 1] = [93, 119, 108]
    return Image.fromarray(image)


def text(c, x, y, value, *, size=10, color=INK, face="Helvetica"):
    c.setFont(face, size)
    c.setFillColor(HexColor(color))
    c.drawString(x, y, value)


def paragraph(c, x, y, data, *, chars=91, size=10, leading=15):
    for line in wrap(data, chars, break_long_words=False):
        text(c, x, y, line, size=size)
        y -= leading
    return y


def base(c, page):
    _, height = A4
    c.setFillColor(HexColor("#f6f9f7"))
    c.rect(0, 0, A4[0], height, fill=1, stroke=0)
    text(c, 42, height - 42, "CLIMATESHIELD AI", size=10, color=TEAL, face="Helvetica-Bold")
    c.setStrokeColor(HexColor("#cadbd0"))
    c.line(42, 53, A4[0] - 42, 53)
    text(c, 42, 35, "Dadu-Manchar  |  Research case study", size=9, color=MUTED)
    text(c, A4[0] - 54, 35, str(page), size=9, color=MUTED)


def render_pdf(output, quality, exposure, benchmark, rows, image, sources, generated):
    width, height = A4
    c = canvas.Canvas(str(output), pagesize=A4)
    c.setTitle("ClimateShield AI | Dadu-Manchar 2022")
    c.setAuthor("ClimateShield AI project")
    primary, secondary = quality["config"]["primary"], quality["config"]["secondary"]
    primary_qa = quality["observations"][primary]
    inundated = primary_qa["state_area_km2"].get("Mapped inundation", 0)
    base(c, 1)
    text(c, 42, height - 90, "Dadu-Manchar flood case study", size=25, face="Helvetica-Bold")
    text(c, 42, height - 114, "Sindh, Pakistan  |  August-September 2022", size=12, color=MUTED)
    c.setFillColor(HexColor(LIGHT))
    c.roundRect(42, 613, width - 84, 83, 9, fill=1, stroke=0)
    population = rows.potentially_exposed_population.sum(min_count=1)
    cropland = rows.potentially_exposed_cropland_km2.sum(min_count=1)
    data = [
        (f"{inundated:,.1f} km2", "Mapped inundation"),
        (
            f"{population:,.0f}" if pd.notna(population) else "Unavailable",
            "Potential population exposure",
        ),
        (
            f"{cropland:,.1f} km2" if pd.notna(cropland) else "Unavailable",
            "Potential cropland exposure",
        ),
    ]
    for n, (value, label) in enumerate(data):
        x = 55 + n * 165
        text(c, x, 654, value, size=19, face="Helvetica-Bold")
        text(c, x, 630, label, size=9, color=MUTED)
    text(c, 42, 580, "Observed flood fraction | 30 August 2022", size=13, face="Helvetica-Bold")
    c.drawImage(ImageReader(image), 42, 239, 316, 326, preserveAspectRatio=True, anchor="sw")
    x = 380
    text(c, x, 531, "Pilot coverage", size=12, face="Helvetica-Bold")
    bullets = [
        f"{quality['pilot_km2']:,.1f} km2 analysis region",
        f"{primary_qa['reliable_land_fraction']:.1%} reliable observed land",
        "Projection: local LAEA",
        "Display cells: 250 m",
        "District lines: WFP COD-AB",
    ]
    for i, line in enumerate(bullets):
        text(c, x, 508 - i * 18, line, size=9)
    for n, (color, label) in enumerate(
        (("#e0e8e5", "No reliable pixels"), ("#cfe7da", "0% flooded"), ("#055b52", "100% flooded"))
    ):
        c.setFillColor(HexColor(color))
        c.rect(x, 386 - n * 19, 13, 10, fill=1, stroke=0)
        text(c, x + 20, 388 - n * 19, label, size=9)
    y = paragraph(
        c,
        42,
        210,
        "The map shows the fraction of reliable observed land classified as flood. "
        "Exposure uses the finer 25 m equal-area footprint. Reference water, exclusions, "
        "advisory flags and unobserved land are omitted in the strict footprint.",
    )
    notice = exposure["refusals"].get("change", "The dates are views of the same flood episode.")
    y = paragraph(c, 42, y - 7, f"Second observation ({secondary}): {notice}")
    y = paragraph(c, 42, y - 8, DISCLAIMER)
    text(
        c,
        42,
        y - 5,
        "Source: European Union, Copernicus EMS Global Flood Monitoring (2022).",
        size=8,
        color=MUTED,
    )
    c.showPage()

    base(c, 2)
    text(c, 42, 749, "Methods and evidence", size=24, face="Helvetica-Bold")
    y = paragraph(
        c,
        42,
        719,
        f"Study extent 67.45-68.40 E and 26.25-27.15 N. Observation dates {primary} and {secondary}. "
        "Area calculations use a fixed equal-area grid. WorldPop totals are apportioned by "
        "observed overlap under a uniform within-cell assumption. WorldCover cropland describes mapped land use.",
    )
    if benchmark.get("experiments"):
        selected = next(
            row for row in benchmark["experiments"] if row["id"] == benchmark["selected"]
        )
        metrics = selected["test"]
        y = paragraph(
            c,
            42,
            y - 12,
            f"Model benchmark: {selected['model']} using {selected['feature_set'].replace('_', ' ')}. "
            f"Held-out average precision {metrics['average_precision']:.3f}. "
            f"Holdout prevalence {benchmark['split']['holdout_prevalence']:.3f}. "
            f"Calibrated Brier skill {benchmark['calibrated_test']['brier_skill']:.3f}. "
            "Numeric flood probabilities are withheld. This is a same-event geographic evaluation.",
        )
    else:
        y = paragraph(c, 42, y - 12, benchmark.get("refusal", "Model evaluation unavailable."))
    y -= 15
    text(c, 42, y, "Data and versions", size=13, face="Helvetica-Bold")
    for name, source in sources:
        y -= 20
        text(c, 42, y, name, size=9, face="Helvetica-Bold")
        text(c, 205, y, source["version"], size=9)
    y -= 33
    text(c, 42, y, "Limitations", size=13, face="Helvetica-Bold")
    y = paragraph(
        c,
        42,
        y - 20,
        "Flood labels are satellite-derived and can miss inundation. Estimates represent overlap with mapped "
        "inundation. They do not measure displacement, crop loss or casualties. Population and cropland "
        "inputs have independent mapping errors. The study includes no hydrodynamic simulation.",
    )
    if quality["missing_sources"]:
        y = paragraph(
            c, 42, y - 8, "Missing planned inputs: " + ", ".join(quality["missing_sources"]) + "."
        )
    y -= 13
    text(
        c, 42, y, "Source manifests and checksums accompany the local release.", size=9, color=MUTED
    )
    text(c, 42, y - 18, "Generated " + generated, size=9, color=MUTED)
    c.showPage()
    c.save()


def build_report(root: Path):
    data, results = root / "data" / "processed", root / "artifacts"
    quality = read_json(data / "quality.json")
    exposure = checked_artifact(results / "exposure.json", quality["fingerprint"])
    benchmark = checked_artifact(results / "benchmark.json", quality["fingerprint"])
    path = checked_output(data / "observations.parquet", quality["outputs"]["observations.parquet"])
    observations = pd.read_parquet(path)
    primary = quality["config"]["primary"]
    image = overview_image(
        observations[observations.date.eq(primary)], quality, read_json(data / "districts.geojson")
    )
    figure = results / "observed-flood-map.png"
    image.save(figure, optimize=True)
    rows = pd.read_csv(
        checked_output(results / "exposure.csv", exposure["outputs"]["exposure.csv"])
    )
    rows = rows[rows.date.eq(primary)]
    registry = read_json(root / "data" / "raw" / "registry.json")
    source_ids = [
        ("Copernicus GFM", f"{primary}_ensemble_flood_extent"),
        ("Copernicus DEM", "dem_n26_00_e067_00"),
        ("CHIRPS", "rain_climatology"),
        ("ESA WorldCover", "land_n24e066"),
        ("WorldPop", "population"),
        ("WFP District Boundaries", "districts"),
    ]
    source_rows = [(name, registry[key]) for name, key in source_ids if key in registry]
    target = root / "output" / "pdf" / "dadu-manchar-2022.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    temporary = target.with_suffix(".tmp.pdf")
    render_pdf(temporary, quality, exposure, benchmark, rows, image, source_rows, timestamp)
    temporary.replace(target)
    write_json(
        results / "report.json",
        {
            "data_fingerprint": quality["fingerprint"],
            "generated_utc": timestamp,
            "pdf_sha256": sha256(target),
            "figure_sha256": sha256(figure),
        },
    )
    return target
