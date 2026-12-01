"""Rebuild audited pilot artifacts without training or app-side processing."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from pyproj import Transformer

from . import boundaries, features, observations
from . import grid as spatial
from .registry import sha256, write_json


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(config, sources):
    modules = ("processing", "grid", "features", "observations", "boundaries")
    code_hash = {}
    for name in modules:
        code = Path(__file__).with_name(name + ".py").read_text(encoding="utf-8")
        code_hash[name] = hashlib.sha256((code.rstrip("\n") + "\n").encode()).hexdigest()
    payload = {
        "pilot": config,
        "sources": {k: v["sha256"] for k, v in sources.items()},
        "implementation": code_hash,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def raw_path(root, name, records):
    record = records[name]
    expected = name + record["suffix"]
    if expected != record["file"] or Path(expected).name != expected:
        raise ValueError("Unexpected raw filename in registry")
    path = root / "data" / "raw" / expected
    if not path.is_file() or path.is_symlink() or sha256(path) != record["sha256"]:
        raise ValueError(f"Raw asset missing or changed: {name}")
    return path


def location_columns(grid):
    rows, cols = np.indices(grid.shape, dtype=np.int32)
    x = grid.transform.c + (cols + 0.5) * grid.resolution
    y = grid.transform.f - (rows + 0.5) * grid.resolution
    to_wgs = Transformer.from_crs(grid.crs, "EPSG:4326", always_xy=True)
    lon, lat = to_wgs.transform(x, y)
    return {
        "row": rows.ravel(),
        "col": cols.ravel(),
        "x": x.ravel(),
        "y": y.ravel(),
        "lon": lon.ravel(),
        "lat": lat.ravel(),
    }


def prepare(root: Path, *, allow_incomplete=False):
    config = read_json(root / "configs" / "pilot.json")
    supplied = read_json(root / "data" / "raw" / "registry.json")
    manifest = read_json(root / "configs" / "sources.json")
    missing = sorted(source["id"] for source in manifest["sources"] if source["id"] not in supplied)
    mandatory = {"districts"} | {f"{config['primary']}_{name}" for name in observations.LAYERS}
    if missing and (not allow_incomplete or mandatory.intersection(missing)):
        raise ValueError(f"Required source files unavailable: {', '.join(missing)}")
    registry = {
        entry["id"]: supplied[entry["id"]]
        for entry in manifest["sources"]
        if entry["id"] in supplied
    }
    for entry in manifest["sources"]:
        if entry["id"] not in registry:
            continue
        record = registry[entry["id"]]
        if record["url"] != entry["url"] or record["sha256"] != entry.get(
            "sha256", record["sha256"]
        ):
            raise ValueError("Local source registry does not match the frozen manifest")
    paths = {key: raw_path(root, key, registry) for key in registry}
    target = root / "data" / "processed"
    target.mkdir(parents=True, exist_ok=True)
    quality_path = target / "quality.json"
    key = fingerprint(config, registry)
    if quality_path.exists():
        prior = read_json(quality_path)
        if prior["fingerprint"] == key and all(
            (target / name).is_file() and sha256(target / name) == digest
            for name, digest in prior["outputs"].items()
        ):
            return prior
    grid, boundary = spatial.pilot_grid(config)
    factor = config["resolution_m"] // config["observation_resolution_m"]
    if factor * config["observation_resolution_m"] != config["resolution_m"]:
        raise ValueError("Observation scale must exactly divide the analysis scale")
    fine = grid.refine(factor)
    region = spatial.mask_geometry(boundary, fine)
    region_fraction = spatial.aggregate(region, grid, factor)
    print(
        f"Analysis grid {grid.width}×{grid.height} · observation grid {fine.width}×{fine.height}",
        flush=True,
    )
    index, geojson, district_lookup, overlap = boundaries.load_districts(
        paths["districts"], boundary, fine
    )
    spatial.write_raster(target / "districts.tif", fine, index, 255)
    spatial.write_raster(target / "pilot.tif", fine, region.astype(np.uint8), 255)
    write_json(target / "districts.geojson", geojson)
    write_json(target / "district_lookup.json", district_lookup)

    dem_paths = [p for k, p in paths.items() if k.startswith("dem_")]
    topography = features.terrain(dem_paths, grid)
    processed = [
        "districts.tif",
        "districts.geojson",
        "district_lookup.json",
        "pilot.tif",
        "features.tif",
        "observations.parquet",
    ]
    if "rain_climatology" in paths:
        rain, rain_series = features.rainfall(paths["rain_climatology"], grid, config["cutoff"])
        rain_series.to_csv(target / "rainfall_monthly.csv", index=False)
        processed.append("rainfall_monthly.csv")
    else:
        rain = np.full(grid.shape, np.nan, dtype="float32")
    values = np.concatenate((topography, rain[None]))
    values[:, region_fraction == 0] = np.nan
    spatial.write_raster(target / "features.tif", grid, values, np.nan, features.FEATURES)
    quality = {
        "fingerprint": key,
        "config": config,
        "grid": {
            "width": grid.width,
            "height": grid.height,
            "crs": grid.crs.to_wkt(),
            "transform": list(grid.transform)[:6],
        },
        "pilot_km2": float(region.sum() * fine.resolution**2 / 1e6),
        "boundary_overlap_km2": overlap / 1e6,
        "critical_feature_missing_cells": int(
            ((region_fraction > 0) & ~np.isfinite(values).all(axis=0)).sum()
        ),
        "observations": {},
        "missing_sources": missing,
        "feature_coverage": {
            feature: float(
                (np.isfinite(v) & (region_fraction > 0)).sum() / (region_fraction > 0).sum()
            )
            for feature, v in zip(features.FEATURES, values, strict=True)
        },
    }
    frames = []
    states = []
    locations = location_columns(grid)
    for date in (config["primary"], config["secondary"]):
        if not all(f"{date}_{kind}" in paths for kind in observations.LAYERS):
            continue
        print(f"Validating GFM masks for {date}", flush=True)
        state, relaxed, codes = observations.read_observation(
            [paths[f"{date}_{kind}"] for kind in observations.LAYERS], fine, region
        )
        frac, support, label = observations.aggregate_observation(state, grid, factor, config)
        name = f"observation_{date}.tif"
        spatial.write_raster(
            target / name, fine, np.stack((state, relaxed)), 255, ("strict", "advisory_inclusive")
        )
        processed.append(name)
        states.append(state)
        categories, totals = np.unique(state[region], return_counts=True)
        quality["observations"][date] = {
            "state_area_km2": {
                observations.STATE_NAMES[int(cat)]: float(total * fine.resolution**2 / 1e6)
                for cat, total in zip(categories, totals, strict=True)
            },
            "source_codes": codes,
            "label_flooded_cells": int((label == observations.FLOOD).sum()),
            "label_dry_cells": int((label == observations.DRY).sum()),
            "reliable_land_fraction": float(observations.observed_land(state).sum() / region.sum()),
        }
        frame = pd.DataFrame(
            locations
            | {
                "date": date,
                "fraction_flooded": frac.ravel(),
                "valid_fraction": support.ravel(),
                "label": label.ravel(),
                "in_pilot": region_fraction.ravel() > 0,
            }
            | {
                feature: value.ravel()
                for feature, value in zip(features.FEATURES, values, strict=True)
            }
        )
        frames.append(frame[frame.in_pilot].copy())
    full = pd.concat(frames, ignore_index=True)
    if full.duplicated(["date", "row", "col"]).any():
        raise ValueError("Duplicate observation and cell keys")
    full.to_parquet(target / "observations.parquet", index=False)
    quality["common_observed_land_km2"] = None
    if len(states) == 2:
        change = observations.change_classes(*states)
        spatial.write_raster(target / "change.tif", fine, change, 255)
        processed.append("change.tif")
        quality["common_observed_land_km2"] = float((change > 0).sum() * fine.resolution**2 / 1e6)
    quality["outputs"] = {name: sha256(target / name) for name in processed}
    write_json(quality_path, quality)
    return quality


def source_grid(path):
    with rio.open(path) as src:
        if not src.crs or src.count < 1:
            raise ValueError(f"Missing raster CRS or data: {path.name}")
        return spatial.Grid(src.crs, src.transform, src.width, src.height)
