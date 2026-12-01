"""Separate observed-date masks from fixed-vintage inventory overlap."""

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio

from . import atlas, grid
from .evidence import approved_artifact
from .exposure import crop_zone_counts, exposure_rows, population_total
from .observations import FLOOD, observed_land
from .processing import raw_path, read_json, source_grid
from .registry import sha256, write_json

VINTAGE = "WorldPop 2022 and ESA WorldCover 2021 fixed inventories"


def prioritize(rows):
    eligible = [r for r in rows if r["observed_km2"] >= 50 and r["district_id"] != "unassigned"]
    output = sorted(
        eligible, key=lambda r: (-r["potentially_exposed_population"], r["district_id"])
    )
    return [
        {
            "district": r["district"],
            "relative_order": i + 1,
            "overlap_modelled_people": r["potentially_exposed_population"],
            "observed_km2": r["observed_km2"],
        }
        for i, r in enumerate(output)
    ]


def run_exposure_v2(root: Path):
    dirs = atlas.stage_dir(root, "atlas")
    source = root / "data/processed"
    target = atlas.stage_dir(root, "exposure")
    scenes = read_json(dirs / "atlas.json")
    quality = read_json(source / "quality.json")
    sources = read_json(root / "data/raw/registry.json")
    if scenes["source_fingerprint"] != quality["fingerprint"]:
        raise ValueError("Exposure and atlas source versions differ")
    source_files = {
        k: raw_path(root, k, sources) for k in ("population", "land_n24e066", "land_n27e066")
    }
    key = atlas.stage_key(
        [
            Path(__file__),
            Path(__file__).with_name("exposure.py"),
            dirs / "atlas.json",
            source / "quality.json",
            *source_files.values(),
        ],
        {"inventory": VINTAGE},
    )
    existing = atlas.valid_cache(target, "exposure.json", key)
    if existing:
        print("Exposure cache verified", flush=True)
        return existing
    districts = approved_artifact(source, "districts.tif", quality["outputs"])
    fine = source_grid(districts)
    with rio.open(districts) as src:
        zones = src.read(1)
    names = read_json(approved_artifact(source, "district_lookup.json", quality["outputs"]))
    counts, transform, crs = grid.read_window(source_files["population"], fine)
    counts = counts.astype(np.float32).filled(np.nan)
    native = grid.Grid(crs, transform, counts.shape[1], counts.shape[0])
    cover = [source_files[k] for k in ("land_n24e066", "land_n27e066")]
    all_rows, results, outputs = [], {}, {}
    for id_, item in scenes["observations"].items():
        if item["region"] != "dadu":
            results[id_] = {
                "status": "Unsupported",
                "reason": "Pinned inventories do not cover the Larkana window.",
            }
            continue
        if not item["coverage"]:
            results[id_] = {
                "status": "Insufficient evidence",
                "reason": "No reliable observed land.",
            }
            continue
        path = approved_artifact(dirs, item["state"], scenes["outputs"])
        if source_grid(path) != fine:
            raise ValueError("District and observed-evidence grids differ")
        print("Reconciling inventory overlap", id_, flush=True)
        with rio.open(path) as r:
            strict, relaxed = r.read()
        wet, land = strict == FLOOD, observed_land(strict)
        wet_relaxed, land_relaxed = relaxed == FLOOD, observed_land(relaxed)
        crops = crop_zone_counts(cover, fine, zones, land, wet, len(names))
        rows = exposure_rows(
            item["date"],
            "Strict observed land",
            land,
            wet,
            zones,
            names,
            fine,
            (counts, native, "area_weighted"),
            crops,
        )
        loose = crop_zone_counts(cover, fine, zones, land_relaxed, wet_relaxed, len(names))
        area_unit = fine.resolution**2 / 1e6
        for values, extent in [(crops[1], wet), (loose[1], wet_relaxed)]:
            if values.sum() > extent.sum() * area_unit + 1e-6:
                raise ValueError("Cropland classes exceed mapped inundation")
        strict_pop = sum(r["potentially_exposed_population"] for r in rows)
        independent = population_total(counts, wet, fine, native, "area_weighted")
        if not np.isclose(strict_pop, independent, atol=0.1, rtol=0.0015):
            raise ValueError("Whole-footprint and district overlap do not reconcile")
        all_rows.extend([r | {"acquisition": id_, "inventory": VINTAGE} for r in rows])
        results[id_] = {
            "status": "Supported" if item["event"] == "indus-2022" else "Exploratory",
            "inventory": VINTAGE,
            "reconciliation_error_people": strict_pop - independent,
            "strict": {
                "observed_km2": float(land.sum() * area_unit),
                "mapped_km2": float(wet.sum() * area_unit),
                "modelled_people": strict_pop,
                "cropland_km2": float(crops[1, :, 40].sum()),
            },
            "advisory_inclusive": {
                "observed_km2": float(land_relaxed.sum() * area_unit),
                "mapped_km2": float(wet_relaxed.sum() * area_unit),
                "modelled_people": population_total(
                    counts, wet_relaxed, fine, native, "area_weighted"
                ),
                "cropland_km2": float(loose[1, :, 40].sum()),
            },
            "population_cell_center": population_total(counts, wet, fine, native, "cell_centre"),
            "district_screen": prioritize(rows),
            "screen_definition": "Districts with at least 50 km² strictly observed land, ordered by fixed-inventory overlap for research follow-up.",
        }
    if all_rows:
        file = target / "district-overlap.csv"
        pd.DataFrame(all_rows).to_csv(file, index=False)
        outputs[file.name] = sha256(file)
    result = {
        "fingerprint": key,
        "atlas_fingerprint": scenes["fingerprint"],
        "observations": results,
        "inventory": VINTAGE,
        "outputs": outputs,
        "interpretation": "Fixed-inventory overlap and mask sensitivity. These are scenarios, not statistical exposure bounds or impact estimates.",
    }
    write_json(target / "exposure.json", result)
    return result
