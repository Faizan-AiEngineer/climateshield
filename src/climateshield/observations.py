"""Interpret GFM archival flags before constructing cell-level labels."""

from __future__ import annotations

import numpy as np
import rasterio as rio

from .grid import aggregate, mosaic

UNKNOWN, DRY, FLOOD, WATER, EXCLUDED, ADVISORY = range(6)
STATE_NAMES = {
    UNKNOWN: "Unknown / outside",
    DRY: "Observed dry",
    FLOOD: "Mapped inundation",
    WATER: "Reference water",
    EXCLUDED: "Excluded",
    ADVISORY: "Advisory flag",
}
LAYERS = ("ensemble_flood_extent", "exclusion_mask", "reference_water_mask", "advisory_flags")


def validate_values(layer, values, allowed):
    codes = set(np.unique(values).tolist())
    if codes - allowed:
        raise ValueError(f"Unexpected {layer} codes: {sorted(codes - allowed)}")
    return sorted(codes)


def classify(flood, exclusion, water, advisory, aoi, *, strict=True):
    """Apply mask priority and withhold cells lacking complete evidence."""
    result = np.zeros(aoi.shape, dtype=np.uint8)
    scene = aoi & (advisory != 255)
    result[scene & (exclusion == 1)] = EXCLUDED
    observed = scene & (exclusion == 0) & (water != 255) & (flood != 255)
    result[observed & ((water == 1) | (water == 2))] = WATER
    land = observed & (water == 0)
    result[land & (flood == 0)] = DRY
    result[land & (flood == 1)] = FLOOD
    if strict:
        result[land & (advisory != 0)] = ADVISORY
    return result


def inspect_alignment(paths):
    metadata = []
    for path in paths:
        with rio.open(path) as src:
            if src.driver != "GTiff" or not src.crs or src.nodata != 255 or src.count != 1:
                raise ValueError(f"Unexpected GFM metadata for {path.name}")
            metadata.append((src.crs, src.transform, src.width, src.height))
    if len(set(metadata)) != 1:
        raise ValueError("GFM mask georeferencing differs from flood extent")


def observed_land(state):
    return (state == DRY) | (state == FLOOD)


def aggregate_observation(state, grid, factor, config):
    known = aggregate(observed_land(state), grid, factor)
    wet = aggregate(state == FLOOD, grid, factor)
    fraction = np.divide(
        wet, known, out=np.full(grid.shape, np.nan, dtype="float32"), where=known > 0
    )
    valid = known >= config["minimum_valid_fraction"]
    labels = np.full(grid.shape, UNKNOWN, dtype="uint8")
    labels[valid & (fraction <= config["dry_maximum"])] = DRY
    labels[valid & (fraction >= config["flood_minimum"])] = FLOOD
    for subtype in (WATER, EXCLUDED, ADVISORY):
        labels[aggregate(state == subtype, grid, factor) >= 0.5] = subtype
    return fraction, known, labels


def read_observation(paths, fine, region):
    inspect_alignment(paths)
    data = [mosaic([path], fine, categorical=True) for path in paths]
    codes = {}
    for kind, values in zip(LAYERS, data, strict=True):
        allowed = {
            "advisory_flags": {0, 1, 2, 3, 255},
            "reference_water_mask": {0, 1, 2, 255},
        }.get(kind, {0, 1, 255})
        codes[kind] = validate_values(kind, values, allowed)
    return (classify(*data, region), classify(*data, region, strict=False), codes)


def change_classes(earlier, later):
    common = observed_land(earlier) & observed_land(later)
    codes = np.zeros(earlier.shape, dtype="uint8")
    codes[common & (earlier == DRY) & (later == DRY)] = 1
    codes[common & (earlier == FLOOD) & (later == FLOOD)] = 2
    codes[common & (earlier == DRY) & (later == FLOOD)] = 3
    codes[common & (earlier == FLOOD) & (later == DRY)] = 4
    return codes
