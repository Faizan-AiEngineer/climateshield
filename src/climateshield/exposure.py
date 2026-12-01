"""Allocate population and class areas within validated observation footprints."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from affine import Affine
from rasterio.warp import Resampling

from . import grid as spatial
from .observations import FLOOD, observed_land
from .processing import raw_path, read_json, source_grid
from .registry import checked_output, sha256, write_json

LAND_CLASSES = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare or sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}
ALLOCATIONS = {"area_weighted": Resampling.average, "cell_centre": Resampling.nearest}


def allocate_population(counts, fractions):
    if counts.shape != fractions.shape:
        raise ValueError("Population and fraction grids disagree")
    if np.any(counts[np.isfinite(counts)] < 0):
        raise ValueError("Negative population count")
    if not np.isfinite(fractions).all() or np.any((fractions < 0) | (fractions > 1)):
        raise ValueError("Invalid overlap fractions")
    return float(np.nansum(counts * fractions, dtype=np.float64))


def population_fraction(footprint, source, target, mode):
    # A zero border covers partial native pixels straddling the target extent.
    padded = np.pad(footprint.astype(np.float32), 16)
    transform = source.transform @ Affine.translation(-16, -16)
    fractions = spatial.warp(padded, transform, source.crs, target, ALLOCATIONS[mode], "float32", 0)
    return np.clip(fractions, 0, 1)


def population_total(counts, footprint, fine, native, mode):
    if not footprint.any():
        return 0.0
    overlap = population_fraction(footprint, fine, native, mode)
    return allocate_population(counts, overlap)


def zone_group(lookup, zone):
    return lookup[str(zone)]["district_id"], lookup[str(zone)]["district"]


def crop_zone_counts(paths, fine, districts, stable, flooded, zones):
    """Approximate class areas on a nested 12.5 m equal-area lattice in 512-cell tiles."""
    output = np.zeros((2, zones, 256), dtype=np.float64)
    for row in range(0, fine.height, 512):
        for col in range(0, fine.width, 512):
            width, height = min(512, fine.width - col), min(512, fine.height - row)
            section = np.s_[row : row + height, col : col + width]
            if not stable[section].any():
                continue
            tile = spatial.Grid(
                fine.crs, fine.transform @ Affine.translation(col, row), width, height
            ).refine(2)
            land = spatial.mosaic(paths, tile, categorical=True)
            unexpected = set(np.unique(land)) - (set(LAND_CLASSES) | {0, 255})
            if unexpected:
                raise ValueError(f"Unexpected WorldCover codes: {sorted(unexpected)}")
            group = np.repeat(np.repeat(districts[section], 2, axis=0), 2, axis=1)
            combined = group.astype(np.int32) * 256 + land
            for i, mask in enumerate((stable, flooded)):
                valid = np.repeat(np.repeat(mask[section], 2, axis=0), 2, axis=1)
                output[i] += np.bincount(combined[valid], minlength=zones * 256).reshape(zones, 256)
    return output * (fine.resolution / 2) ** 2 / 1e6


def model_cell_footprint(state, shape, threshold, valid_fraction=0.9):
    factor = state.shape[0] // shape[0]
    if factor < 1 or state.shape != (shape[0] * factor, shape[1] * factor):
        raise ValueError("Observation grid is not nested within the analysis grid")
    known = observed_land(state).reshape(shape[0], factor, shape[1], factor)
    wet = (state == FLOOD).reshape(shape[0], factor, shape[1], factor)
    support = known.mean(axis=(1, 3))
    fraction = np.divide(
        wet.mean(axis=(1, 3)), support, out=np.zeros(shape, dtype=np.float32), where=support > 0
    )
    selected = (support >= valid_fraction) & (fraction >= threshold)
    return (known & selected[:, None, :, None]).reshape(state.shape)


def exposure_rows(date, scenario, stable, wet, district_grid, lookup, fine, population, land=None):
    counts, native, allocation = population if population is not None else (None, None, None)
    zones = len(lookup)
    area = fine.resolution**2 / 1e6
    rows = []
    for group in range(zones):
        mask = district_grid == group
        coverage = stable & mask
        flood = wet & mask
        key, name = zone_group(lookup, group)
        row = {
            "date": date,
            "scenario": scenario,
            "district_id": key,
            "district": name,
            "observed_km2": float(coverage.sum() * area),
            "mapped_footprint_km2": float(flood.sum() * area),
            "modelled_population_observed": None,
            "potentially_exposed_population": None,
            "observed_cropland_km2": None,
            "potentially_exposed_cropland_km2": None,
        }
        if population is not None:
            row["modelled_population_observed"] = population_total(
                counts, coverage, fine, native, allocation
            )
            row["potentially_exposed_population"] = population_total(
                counts, flood, fine, native, allocation
            )
        if land is not None:
            row["observed_cropland_km2"] = float(land[0, group, 40])
            row["potentially_exposed_cropland_km2"] = float(land[1, group, 40])
        rows.append(row)

    return rows


def relative_thresholds(ranking, resolution):
    if ranking.duplicated(["row", "col"]).any():
        raise ValueError("Duplicate model cells in sensitivity table")
    scores = ranking.score.dropna()
    if scores.empty:
        return []
    if not scores.between(0, 1).all() or resolution <= 0:
        raise ValueError("Invalid relative ranking grid")
    scale = resolution**2 / 1e6
    return [
        {
            "relative_score_at_least": threshold,
            "supported_cells": int(len(scores)),
            "cells_above_threshold": int(scores.ge(threshold).sum()),
            "supported_grid_area_km2": float(len(scores) * scale),
            "above_threshold_grid_area_km2": float(scores.ge(threshold).sum() * scale),
            "interpretation": "Relative model score sensitivity on support; no observed footprint",
        }
        for threshold in (0.15, 0.25, 0.35, 0.5)
    ]


def run_exposure(root: Path):
    data = root / "data" / "processed"
    target = root / "artifacts"
    quality = read_json(data / "quality.json")
    config = quality["config"]
    registry = read_json(root / "data" / "raw" / "registry.json")
    lookup = read_json(data / "district_lookup.json")
    district_path = checked_output(data / "districts.tif", quality["outputs"]["districts.tif"])
    fine = source_grid(district_path)
    with rio.open(district_path) as source:
        districts = source.read(1)
    products = {}
    if "population" in registry:
        payload = spatial.read_window(raw_path(root, "population", registry), fine)
        counts, native_transform, native_crs = payload
        counts = counts.astype(np.float32).filled(np.nan)
        native = spatial.Grid(native_crs, native_transform, counts.shape[1], counts.shape[0])
        products["population"] = (counts, native, "area_weighted")
    cover_paths = [
        raw_path(root, name, registry)
        for name in ("land_n24e066", "land_n27e066")
        if name in registry
    ]
    profile = []
    scenarios = []
    land_rows = []
    declined = {}
    reconciliation = []
    analysis_shape = (quality["grid"]["height"], quality["grid"]["width"])

    for date in quality["observations"]:
        name = f"observation_{date}.tif"
        path = checked_output(data / name, quality["outputs"][name])
        with rio.open(path) as obs:
            state, inclusive = obs.read()
        stable, wet = observed_land(state), state == FLOOD
        if not stable.any():
            declined[date] = "No reliable observed land within the pilot. Exposure withheld."
            continue
        land_metrics = (
            crop_zone_counts(cover_paths, fine, districts, stable, wet, len(lookup))
            if cover_paths
            else None
        )
        if land_metrics is not None:
            fine_area = fine.resolution**2 / 1e6
            if (
                land_metrics[0].sum() > stable.sum() * fine_area + 1e-6
                or land_metrics[1].sum() > wet.sum() * fine_area + 1e-6
            ):
                raise ValueError("Land-cover areas exceed the corresponding footprint")
            for index in range(len(lookup)):
                district_id, district = zone_group(lookup, index)
                for code, title in LAND_CLASSES.items():
                    land_rows.append(
                        {
                            "date": date,
                            "district": district,
                            "district_id": district_id,
                            "class_code": code,
                            "land_cover": title,
                            "observed_km2": float(land_metrics[0, index, code]),
                            "within_inundation_km2": float(land_metrics[1, index, code]),
                        }
                    )
        base = exposure_rows(
            date,
            "Strict observed extent",
            stable,
            wet,
            districts,
            lookup,
            fine,
            products.get("population"),
            land_metrics,
        )
        profile.extend(base)
        if "population" in products:
            independent = population_total(counts, wet, fine, native, "area_weighted")
            allocated = sum(item["potentially_exposed_population"] for item in base)
            residual = allocated - independent
            if not np.isclose(allocated, independent, rtol=0.0015, atol=0.1):
                raise ValueError("District totals do not reconcile with whole-pilot allocation")
            reconciliation.append(
                {
                    "date": date,
                    "district_sum": allocated,
                    "direct_total": independent,
                    "difference_people": residual,
                }
            )

        def add_scenario(title, support, footprint, mode, *, date=date):
            area = fine.resolution**2 / 1e6
            people = (
                population_total(counts, footprint, fine, native, mode)
                if "population" in products
                else None
            )
            scenarios.append(
                {
                    "date": date,
                    "scenario": title,
                    "observed_km2": float(support.sum() * area),
                    "mapped_footprint_km2": float(footprint.sum() * area),
                    "potentially_exposed_population": people,
                }
            )

        add_scenario("Strict observed extent", stable, wet, "area_weighted")
        add_scenario("Population cell-centre allocation", stable, wet, "cell_centre")
        add_scenario(
            "Include advisory flags", observed_land(inclusive), inclusive == FLOOD, "area_weighted"
        )
        add_scenario(
            "Within matched districts only",
            stable & (districts > 0),
            wet & (districts > 0),
            "area_weighted",
        )
        for threshold in (0.25, 0.50, 0.75):
            candidate = model_cell_footprint(
                state, analysis_shape, threshold, config["minimum_valid_fraction"]
            )
            add_scenario(
                f"250 m flood fraction at least {threshold:.0%}", stable, candidate, "area_weighted"
            )

    changes = None
    change_path = data / "change.tif"
    if quality["common_observed_land_km2"]:
        with rio.open(checked_output(change_path, quality["outputs"]["change.tif"])) as src:
            change = src.read(1)
        change_labels = {1: "dry_both", 2: "persistent", 3: "newly_mapped", 4: "no_longer_mapped"}
        changes = {}
        for code, label in change_labels.items():
            footprint = change == code
            changes[label] = {
                "km2": float(footprint.sum() * fine.resolution**2 / 1e6),
                "modelled_population": (
                    population_total(counts, footprint, fine, native, "area_weighted")
                    if "population" in products
                    else None
                ),
            }
    else:
        declined["change"] = (
            "Comparison withheld because the validated footprints share no observed land."
        )

    writes = {"exposure.csv": profile, "scenarios.csv": scenarios, "land_cover.csv": land_rows}
    benchmark_path = target / "benchmark.json"
    if benchmark_path.is_file():
        benchmark = read_json(benchmark_path)
        name = "relative_scores.parquet"
        if (
            benchmark.get("data_fingerprint") == quality["fingerprint"]
            and benchmark.get("ranking_supported")
            and name in benchmark.get("artifacts", {})
        ):
            path = checked_output(target / name, benchmark["artifacts"][name])
            writes["relative-thresholds.csv"] = relative_thresholds(
                pd.read_parquet(path), config["resolution_m"]
            )
    checksums = {}
    for name, rows in writes.items():
        if rows:
            pd.DataFrame(rows).to_csv(target / name, index=False)
            checksums[name] = sha256(target / name)
    result = {
        "data_fingerprint": quality["fingerprint"],
        "refusals": declined,
        "change": changes,
        "population_reconciliation": reconciliation,
        "outputs": checksums,
    }
    write_json(target / "exposure.json", result)
    print("Exposure", result, flush=True)
    return result
