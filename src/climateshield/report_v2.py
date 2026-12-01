"""Generate an attributed three-page v2 research report from checked artifacts."""

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from . import CASE_STUDY, CASE_STUDY_MANIFEST, PROJECT_TITLE, atlas
from .evidence import approved_artifact
from .processing import read_json
from .registry import sha256, write_json
from .report import MUTED, paragraph, text

COLORS = np.array(
    [
        [225, 232, 228],
        [191, 218, 200],
        [6, 84, 76],
        [97, 146, 177],
        [213, 167, 107],
        [183, 134, 158],
    ],
    dtype=np.uint8,
)
LABELS = ("Unknown", "Dry", "Flood", "Reference water", "Excluded", "Advisory")
REPOSITORY = "https://github.com/Faizan-AiEngineer/climateshield"


def source_link(c, x, y, label, url):
    text(c, x, y, label, size=8.5, color="#186257")
    c.linkURL(url, (x, y - 2, x + c.stringWidth(label, "Helvetica", 8.5), y + 8))


def map_pixels(frame, metadata):
    image = np.full((metadata["height"], metadata["width"], 3), [239, 243, 239], dtype=np.uint8)
    image[frame.row.to_numpy(), frame.col.to_numpy()] = COLORS[frame.dominant.to_numpy()]
    return Image.fromarray(image)


def page(c, number, header, title, subtitle):
    width, height = A4
    c.setFillColor(HexColor("#f7faf7"))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setFillColor(HexColor("#173c33"))
    c.rect(0, height - 155, width, 155, fill=1, stroke=0)
    text(c, 42, height - 48, header, size=10, color="#d6ebdf", face="Helvetica-Bold")
    text(c, 42, height - 90, title, size=26, color="#ffffff", face="Helvetica-Bold")
    text(c, 42, height - 120, subtitle, size=10.5, color="#e1eee7")
    c.setStrokeColor(HexColor("#cadbd0"))
    c.line(42, 50, width - 42, 50)
    text(c, 42, 31, "ClimateShield | Historical flood research case study", size=9, color=MUTED)
    text(c, width - 56, 31, str(number), size=9, color=MUTED)


def fmt(value, digits=1):
    return "Withheld" if value is None else f"{value:,.{digits}f}"


def item(c, x, y, value, label):
    text(c, x, y, value, size=18, face="Helvetica-Bold")
    text(c, x, y - 15, label, size=8.5, color=MUTED)


def run_report_v2(root: Path):
    a = atlas.stage_dir(root, "atlas")
    b = atlas.stage_dir(root, "benchmark")
    e = atlas.stage_dir(root, "exposure")
    atr, bench, exp = (
        read_json(p) for p in (a / "atlas.json", b / "benchmark.json", e / "exposure.json")
    )
    if (
        bench["atlas_fingerprint"] != atr["fingerprint"]
        or exp["atlas_fingerprint"] != atr["fingerprint"]
    ):
        raise ValueError("Report evidence refers to different atlas generations")
    output = root / CASE_STUDY
    output.parent.mkdir(parents=True, exist_ok=True)
    build = atlas.stage_key(
        [Path(__file__), a / "atlas.json", b / "benchmark.json", e / "exposure.json"], {}
    )
    marker = root / CASE_STUDY_MANIFEST
    marker.parent.mkdir(parents=True, exist_ok=True)
    if marker.is_file() and output.is_file():
        old = read_json(marker)
        if old["fingerprint"] == build and old["sha256"] == sha256(output):
            print("Research report cache verified", flush=True)
            return old
    before = atr["observations"]["dadu-aug22"]
    after = atr["observations"].get("dadu-sep22")
    open_file = output.with_suffix(".tmp.pdf")
    c = canvas.Canvas(str(open_file), pagesize=A4)
    c.setTitle(PROJECT_TITLE)
    c.setAuthor("ClimateShield project")
    c.setSubject("Historical SAR flood observations, exposure and independent-event validation")
    page(
        c,
        1,
        PROJECT_TITLE,
        "Flood evidence in Dadu-Manchar",
        "Sindh, Pakistan | Historical Sentinel-1 observations on a fixed equal-area grid",
    )
    item(c, 42, 650, fmt(atr["regions"]["dadu"]["area_km2"], 0) + " km2", "Pilot area")
    item(c, 212, 650, fmt(before["coverage"] * 100) + "%", "August observed land")
    item(
        c,
        382,
        650,
        fmt(before["classes_km2"]["Mapped inundation"]) + " km2",
        "August mapped inundation",
    )
    for i, key in enumerate(("dadu-aug22", "dadu-sep22")):
        x = 42 + i * 260
        metadata = atr["observations"].get(key)
        if not metadata:
            text(c, x, 593, "September candidate unavailable", face="Helvetica-Bold")
            continue
        table = pd.read_parquet(approved_artifact(a, metadata["table"], atr["outputs"]))
        image = map_pixels(table, atr["regions"]["dadu"]["grid"])
        text(c, x, 593, metadata["date"], size=12, face="Helvetica-Bold")
        c.drawImage(ImageReader(image), x, 338, 250, 240, preserveAspectRatio=True, anchor="sw")
    for i, label in enumerate(LABELS):
        x = 42 + i * 86
        color = COLORS[i]
        c.setFillColorRGB(*(color / 255))
        c.rect(x, 315, 10, 9, fill=1, stroke=0)
        text(c, x + 14, 316, label, size=8)
    y = paragraph(
        c,
        42,
        286,
        "Maps show the dominant observation-quality class per 250 m display cell. "
        "Area comes from 25 m observation pixels. Extent 67.45-68.40 E, 26.25-27.15 N.",
    )
    comparison = atr["comparison"].get("dadu-sep22", {})
    if comparison.get("status") == "Supported":
        values = comparison["areas_km2"]
        y = paragraph(
            c,
            42,
            y - 12,
            f"August versus {after['date']} on {fmt(comparison['common_land_km2'])} km2 of common observed land. "
            f"Persistent {fmt(values['persistent'])} km2, newly mapped {fmt(values['newly_mapped'])} km2, "
            f"no longer mapped {fmt(values['no_longer_mapped'])} km2. "
            "The comparison describes two acquisitions in the same 2022 episode.",
        )
    else:
        y = paragraph(
            c,
            42,
            y - 12,
            comparison.get("reason", "September comparison withheld pending qualified pixels."),
        )
    y = paragraph(
        c,
        42,
        y - 10,
        "Maps generated using Copernicus Emergency Management Service information (2022), "
        "Global Flood Monitoring, European Union. Display classes are aggregated to 250 m. "
        "Unknown cells are excluded from temporal inference.",
    )
    source_link(
        c,
        42,
        y - 11,
        "Copernicus GFM attribution terms",
        "https://ads.atmosphere.copernicus.eu/licences/cems-floods",
    )
    c.showPage()

    page(
        c,
        2,
        "EXPOSURE / FIXED INVENTORIES",
        "People and cropland overlap",
        "WorldPop 2022 and ESA WorldCover 2021 inventories | Coverage and sensitivity",
    )
    labels = ["Acquisition", "Status", "Observed km2", "People", "Cropland km2"]
    col = [42, 140, 263, 359, 466]
    for x, label in zip(col, labels, strict=True):
        text(c, x, 647, label, size=9, face="Helvetica-Bold")
    y = 626
    for key, row in exp["observations"].items():
        item_ = atr["observations"][key]
        summary = row.get("strict", {})
        vals = [
            item_["date"] + (" / LK" if item_["region"] == "larkana" else ""),
            row["status"],
            fmt(summary.get("observed_km2")),
            fmt(summary.get("modelled_people"), 0),
            fmt(summary.get("cropland_km2")),
        ]
        for x, value in zip(col, vals, strict=True):
            text(c, x, y, value, size=8.7)
        y -= 25
    y = paragraph(
        c,
        42,
        y - 12,
        "People are modelled residents allocated fractionally to the footprint. Cropland is a mapped land "
        "class. Later observations use fixed inventories for comparison. These scenarios cannot identify "
        "people present on the day or measure damage, displacement or crop loss.",
    )
    detail = exp["observations"]["dadu-aug22"]
    y = paragraph(
        c,
        42,
        y - 15,
        f"For August 2022, advisory-inclusive overlap is {fmt(detail['advisory_inclusive']['modelled_people'], 0)} "
        f"people and {fmt(detail['advisory_inclusive']['cropland_km2'])} km2 of cropland. "
        f"The cell-centre population alternative is {fmt(detail['population_cell_center'], 0)}. "
        "Both quantify sensitivity to assumptions. They are not probabilistic uncertainty bounds.",
    )
    y = paragraph(
        c,
        42,
        y - 15,
        "Larkana is outside the pinned inventories and has no exposure estimate. District sums "
        "were checked against a whole-footprint calculation. Research follow-up screens by land support before sorting overlap.",
    )
    y = paragraph(
        c,
        42,
        y - 12,
        "Inventory credit: WorldPop, University of Southampton (CC BY 4.0; Baobab COG mirror). "
        "ESA WorldCover project 2021 (CC BY 4.0). Contains modified Copernicus Sentinel data (2021).",
        size=9,
    )
    source_link(c, 42, y - 12, "WorldPop dataset", "https://doi.org/10.5258/SOTON/WP00839")
    source_link(c, 128, y - 12, "ESA WorldCover", "https://esa-worldcover.org/en/data-access")
    source_link(c, 220, y - 12, "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
    c.showPage()

    page(
        c,
        3,
        "VALIDATION / MODEL AND CALIBRATION",
        "What transfers across events",
        "Validation of 2022-trained models | Average precision (AP)",
    )
    labels = ["Test scene", "Status", "Logistic AP", "Terrain AP", "Prevalence"]
    col = [42, 185, 290, 379, 469]
    for x, label in zip(col, labels, strict=True):
        text(c, x, 647, label, size=9, face="Helvetica-Bold")
    y = 625
    names = {
        "dadu-aug22": "Dadu 2022 geographic holdout",
        "dadu-aug24": "Dadu 2024 independent episode",
        "dadu-sep25": "Dadu 2025 version-shift check",
        "larkana-sep25": "Larkana 2025 terrain-only check",
    }
    for key, row in bench["tests"].items():
        scores = row.get("metrics", {})
        logistic = scores.get("Logistic regression", {})
        terrain = scores.get("Terrain heuristic", {})
        vals = [
            names.get(key, key),
            row["status"],
            fmt(logistic.get("average_precision"), 3),
            fmt(terrain.get("average_precision"), 3),
            fmt(logistic.get("sample_prevalence"), 3),
        ]
        for x, value in zip(col, vals, strict=True):
            text(c, x, y, value, size=8.7)
        y -= 24
    y = paragraph(
        c,
        42,
        y - 18,
        "The 2022 north holdout was known before v2. Independent-event tests exclude 2022 "
        "development cells and their 5 km buffer. A v4.0.0 GFM version shift affects the 2025 comparison. "
        "The Larkana logistic model uses terrain only. Different prevalences and eligible masks limit cross-event AP comparisons.",
    )
    paired = bench["tests"]["dadu-aug22"].get("paired_logistic_vs_terrain", {})
    interval = paired.get("interval")
    if interval:
        y = paragraph(
            c,
            42,
            y - 9,
            f"Paired AP difference on the 2022 north holdout {fmt(paired['delta'], 3)}, "
            f"95% block interval [{fmt(interval[0], 3)}, {fmt(interval[1], 3)}].",
        )
    external = bench["tests"]["dadu-aug24"]
    paired_external = external.get("paired_logistic_vs_terrain", {})
    if external_interval := paired_external.get("interval"):
        y = paragraph(
            c,
            42,
            y - 9,
            f"On the independent 2024 episode, logistic minus terrain AP was {paired_external['delta']:+.3f} "
            f"(95% block interval {external_interval[0]:+.3f} to {external_interval[1]:+.3f}).",
        )
    if "calibrated_diagnostic" in external:
        skill = external["calibrated_diagnostic"]["brier_skill"]
        interval2 = external.get("brier_skill_blocks", {}).get("interval")
        suffix = (
            f" (95% block interval {interval2[0]:+.3f} to {interval2[1]:+.3f})"
            if interval2
            else " (block interval withheld)"
        )
        y = paragraph(
            c,
            42,
            y - 8,
            f"2024 diagnostic Brier skill: {skill:+.3f}{suffix}. "
            "Calibration metrics concern agreement with observed SAR labels.",
        )
    y = paragraph(
        c,
        42,
        y - 9,
        "Calibration used a separate buffered 2022 partition. Numeric flood probabilities "
        "remain withheld. GFM is a satellite reference with retrieval errors. Operational forecasts require "
        "authoritative sources and independently validated targets.",
    )
    y = paragraph(
        c,
        42,
        y - 12,
        "Inputs include Copernicus GFM v3.1.0/v4.0.0, GLO-30 elevation, 1991-2020 CHIRPS "
        "v2 rainfall, WFP/OCHA district boundaries, and the inventory vintages on page 2.",
    )
    y = paragraph(
        c,
        42,
        y - 10,
        "Replay: install requirements-lock.txt, restore verified v1 inputs, then run "
        "python -m climateshield v2-acquire, v2-atlas, v2-benchmark, v2-exposure and v2-report.",
    )
    source_link(
        c,
        42,
        y - 8,
        "Reproduction guide and source terms",
        f"{REPOSITORY}/blob/v2.0.1/DATA_SOURCES.md",
    )
    text(
        c,
        42,
        max(62, y - 22),
        "Generated " + datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        size=8,
        color=MUTED,
    )
    c.showPage()
    c.save()
    open_file.replace(output)
    result = {
        "fingerprint": build,
        "atlas_fingerprint": atr["fingerprint"],
        "sha256": sha256(output),
        "file": output.name,
        "pages": 3,
        "source": "European Union, Copernicus EMS GFM",
    }
    write_json(marker, result)
    return result
