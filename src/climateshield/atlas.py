"""Versioned single-acquisition atlas on the existing equal-area footprint."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio

from . import grid, observations
from .evidence import approved_artifact, relative_elevation, require_equal_area
from .processing import location_columns, read_json, source_grid
from .registry import sha256, write_json

DADU = "dadu"
REGIONS = {DADU: "Dadu–Manchar Lake", "larkana": "Larkana floodplain window"}
LARKANA = [67.98, 27.31, 68.42, 27.72]
CHANGE = {1: "dry_both", 2: "persistent", 3: "newly_mapped", 4: "no_longer_mapped"}


def stage_dir(root, name):
    p = root / "artifacts" / "v2" / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def stage_key(paths, payload):
    local = {str(i): sha256(path) for i, path in enumerate(paths)}
    return hashlib.sha256(json.dumps([local, payload], sort_keys=True).encode()).hexdigest()


def valid_cache(directory, name, fingerprint):
    record = directory / name
    if not record.is_file():
        return None
    try:
        prior = read_json(record)
        if prior["fingerprint"] == fingerprint:
            for filename in prior["outputs"]:
                approved_artifact(directory, filename, prior["outputs"])
            return prior
    except (OSError, ValueError, KeyError):
        return None
    return None


def store_table(table, path):
    temporary = path.with_suffix(".tmp.parquet")
    table.to_parquet(temporary, compression="zstd", index=False)
    temporary.replace(path)


def assets_for(root, scene):
    assets = scene["assets"]
    if set(assets) != set(observations.LAYERS):
        raise ValueError("Observation requires four named GFM assets")
    if not re.fullmatch(r"ENSEMBLE_FLOOD_\d{8}T\d{6}_VV_AS020M_[A-Z0-9]+", scene["item_id"]):
        raise ValueError("Unexpected GFM item identifier")
    if scene["item_id"][15:23] != scene["date"].replace("-", ""):
        raise ValueError("GFM scene identifier and observation date conflict")
    return [
        approved_artifact(
            root / "data/raw/v2",
            assets[layer]["file"],
            {item["file"]: item["sha256"] for item in assets.values()},
            35 * 1024**2,
        )
        for layer in observations.LAYERS
    ]


def pixel_counts(state, region, fine):
    counts = np.bincount(state[region], minlength=6)
    unit = fine.resolution**2 / 1e6
    return {label: float(counts[i] * unit) for i, label in observations.STATE_NAMES.items()}


def atlas_status(strict, region):
    valid = observations.observed_land(strict)
    return "Supported" if np.any(valid & region) else "Insufficient evidence"


def comparison(before, after, km2):
    codes = observations.change_classes(before, after)
    counts = np.bincount(codes.ravel(), minlength=5)
    support = int(counts[1:].sum())
    result = {
        "status": "Supported" if support else "Insufficient evidence",
        "common_land_km2": float(support * km2),
        "areas_km2": {name: float(counts[code] * km2) for code, name in CHANGE.items()},
    }
    if not support:
        result["reason"] = "The requested acquisitions have no common reliable observed land"
    denominator = counts[2:].sum()
    result["flood_iou_on_common_land"] = float(counts[2] / denominator) if denominator else None
    return codes, result


def pack_cells(state, parent, fine, region, config):
    factor = int(parent.resolution / fine.resolution)
    fractions, reliable, labels = observations.aggregate_observation(state, parent, factor, config)
    inside = grid.aggregate(region, parent, factor) > 0
    dominant = np.zeros(parent.shape, dtype=np.uint8)
    highest = np.zeros(parent.shape, dtype=np.float32)
    for code in observations.STATE_NAMES:
        score = grid.aggregate(state == code, parent, factor)
        select = score > highest
        dominant[select] = code
        highest[select] = score[select]
    positions = location_columns(parent)
    table = pd.DataFrame(
        positions
        | {
            "flood_fraction": fractions.ravel(),
            "valid_fraction": reliable.ravel(),
            "dominant": dominant.ravel(),
            "label": labels.ravel(),
        }
    )
    return table[inside.ravel()].copy()


def grid_meta(parent):
    return {
        "width": parent.width,
        "height": parent.height,
        "crs": parent.crs.to_wkt(),
        "transform": list(parent.transform)[:6],
    }


def run_atlas(root: Path):
    source = root / "data/processed"
    source_quality = read_json(source / "quality.json")
    manifest = root / "configs/acquisitions-v2.json"
    acquired = read_json(manifest)
    if len(acquired) > 12:
        raise ValueError("Observation batch exceeds the local atlas resource budget")
    config = source_quality["config"]
    require_equal_area(config["grid_crs"])
    original = read_json(root / "configs/sources.json")
    entries = {e["id"]: e for e in original["sources"]}
    legacy = {}
    for key, date in (("dadu-aug22", config["primary"]), ("dadu-sep06", config["secondary"])):
        fname = f"observation_{date}.tif"
        asset = entries[f"{date}_ensemble_flood_extent"]
        legacy[key] = {
            "date": date,
            "region": DADU,
            "event": "indus-2022",
            "timestamp": asset["temporal"],
            "version": asset["version"],
            "source": asset["attribution"],
            "legacy": fname,
        }
    scenes = legacy | acquired
    files = {}
    for key, item in scenes.items():
        if not re.fullmatch("[a-z][a-z0-9-]{1,30}", key) or item["region"] not in REGIONS:
            raise ValueError("Invalid atlas scene key or region")
        files[key] = (
            [approved_artifact(source, item["legacy"], source_quality["outputs"])]
            if "legacy" in item
            else assets_for(root, item)
        )
    target = stage_dir(root, "atlas")
    fingerprint = stage_key(
        [Path(__file__), manifest, source / "quality.json"],
        {
            "assets": {k: [sha256(path) for path in group] for k, group in files.items()},
            "contract": 2,
        },
    )
    cached = valid_cache(target, "atlas.json", fingerprint)
    if cached:
        print("Atlas cache verified", flush=True)
        return cached
    metadata = {
        "fingerprint": fingerprint,
        "source_fingerprint": source_quality["fingerprint"],
        "regions": {},
        "observations": {},
        "comparison": {},
        "union": {},
        "outputs": {},
    }
    outputs = metadata["outputs"]
    for region_id, region_name in REGIONS.items():
        region_cfg = config if region_id == DADU else config | {"bbox": LARKANA}
        parent, extent = grid.pilot_grid(region_cfg)
        fine = parent.refine(config["resolution_m"] // config["observation_resolution_m"])
        region = grid.mask_geometry(extent, fine)
        metadata["regions"][region_id] = {
            "name": region_name,
            "grid": grid_meta(parent),
            "area_km2": float(region.sum() * fine.resolution**2 / 1e6),
        }
        groups = [(key, item) for key, item in scenes.items() if item["region"] == region_id]
        area = fine.resolution**2 / 1e6
        for key, item in groups:
            print("Reading acquisition", key, flush=True)
            if "legacy" in item:
                src_grid = source_grid(files[key][0])
                if src_grid != fine:
                    raise ValueError("Legacy observation does not align to the atlas")
                with rio.open(files[key][0]) as src:
                    strict, relaxed = src.read()
                codes = source_quality["observations"][item["date"]]["source_codes"]
            else:
                strict, relaxed, codes = observations.read_observation(files[key], fine, region)
            state_file, table_file = f"{key}.tif", f"{key}.parquet"
            grid.write_raster(
                target / state_file,
                fine,
                np.stack((strict, relaxed)),
                255,
                ("strict", "advisory_inclusive"),
            )
            table = pack_cells(strict, parent, fine, region, config)
            store_table(table, target / table_file)
            outputs[state_file] = sha256(target / state_file)
            outputs[table_file] = sha256(target / table_file)
            numbers = pixel_counts(strict, region, fine)
            strict_land = numbers["Observed dry"] + numbers["Mapped inundation"]
            total = metadata["regions"][region_id]["area_km2"]
            metadata["observations"][key] = item | {
                "status": atlas_status(strict, region),
                "classes_km2": numbers,
                "coverage": strict_land / total,
                "reliable_land_km2": strict_land,
                "model_class_cells": {
                    label: int(table.label.eq(code).sum())
                    for label, code in (("dry", observations.DRY), ("flood", observations.FLOOD))
                },
                "codes": codes,
                "state": state_file,
                "table": table_file,
            }
        event_groups = {item["event"] for _, item in groups}
        for event in sorted(event_groups):
            ids = [key for key, item in groups if item["event"] == event]
            seen = np.zeros(fine.shape, bool)
            wet = np.zeros(fine.shape, bool)
            for key in ids:
                with rio.open(target / metadata["observations"][key]["state"]) as src:
                    state = src.read(1)
                seen |= observations.observed_land(state)
                wet |= state == observations.FLOOD
            metadata["union"][f"{region_id}/{event}"] = {
                "observations": ids,
                "ever_reliable_land_km2": float(seen.sum() * area),
                "ever_mapped_flood_km2": float(wet.sum() * area),
            }
        if region_id == DADU:
            for other in ("dadu-sep06", "dadu-sep22"):
                if other not in metadata["observations"]:
                    continue
                with rio.open(target / metadata["observations"]["dadu-aug22"]["state"]) as src:
                    before = src.read(1)
                with rio.open(target / metadata["observations"][other]["state"]) as src:
                    after = src.read(1)
                changes, result = comparison(before, after, area)
                name = f"change-{other}.tif"
                grid.write_raster(target / name, fine, changes, 255)
                outputs[name] = sha256(target / name)
                metadata["comparison"][other] = result | {"file": name, "first": "dadu-aug22"}

    features_tif = approved_artifact(source, "features.tif", source_quality["outputs"])
    with rio.open(features_tif) as ds:
        baseline = ds.read(1)
    rel = relative_elevation(baseline)
    rel_path = target / "dadu-relative-elevation.tif"
    grid.write_raster(rel_path, source_grid(features_tif), rel, np.nan, ("relative_elevation_m",))
    outputs[rel_path.name] = sha256(rel_path)
    write_json(target / "atlas.json", metadata)
    return metadata
