"""Read a bounded ADM2 member directly and create disjoint pilot districts."""

import json
import re
import zipfile

import numpy as np
from pyproj import Transformer
from rasterio.features import rasterize
from shapely import make_valid, transform
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

MAX_MEMBER = 95 * 1024**2


def read_district_member(path):
    with zipfile.ZipFile(path) as archive:
        members = [
            item
            for item in archive.infolist()
            if re.search(r"(?:adm2|admin2|district).*\.geojson$", item.filename, re.IGNORECASE)
        ]
        if len(members) != 1 or len(archive.infolist()) > 25:
            raise ValueError("Expected one ADM2 GeoJSON member with a bounded archive")
        member = members[0]
        segments = member.filename.replace("\\", "/").split("/")
        if ".." in segments or ":" in member.filename or member.filename.startswith(("/", "\\")):
            raise ValueError("Unsafe district archive member")
        if not 0 < member.file_size <= MAX_MEMBER:
            raise ValueError("ADM2 member exceeds permitted size")
        with archive.open(member) as file:
            raw = file.read(MAX_MEMBER + 1)
        if len(raw) != member.file_size:
            raise ValueError("Incomplete ADM2 member")
    dataset = json.loads(raw)
    if dataset.get("type") != "FeatureCollection" or not 1 <= len(dataset["features"]) <= 500:
        raise ValueError("Unexpected district feature collection")
    return dataset["features"]


def load_districts(path, area, grid):
    to_grid = Transformer.from_crs("EPSG:4326", grid.crs, always_xy=True)
    to_lonlat = Transformer.from_crs(grid.crs, "EPSG:4326", always_xy=True)
    districts = []
    if path.suffix == ".geojson":
        if not 0 < path.stat().st_size <= 8 * 1024**2:
            raise ValueError("District GeoJSON exceeds size limit")
        collection = json.loads(path.read_text(encoding="utf-8"))
        if (
            collection.get("type") != "FeatureCollection"
            or not 1 <= len(collection.get("features", [])) <= 500
        ):
            raise ValueError("Unexpected district feature collection")
        records = collection["features"]
    else:
        records = read_district_member(path)
    for feature in records:
        attrs = {key.lower(): value for key, value in feature["properties"].items()}
        id_ = attrs.get("adm2_pcode") or attrs.get("adm2_pcod")
        name = attrs.get("adm2_name") or attrs.get("adm2_en") or attrs.get("adm2alt1en")
        if not id_ or not name:
            raise ValueError(f"Missing expected district identifiers: {sorted(attrs)}")
        polygon = make_valid(shape(feature["geometry"]))
        clipped = make_valid(transform(polygon, to_grid.transform, interleaved=False)).intersection(
            area
        )
        if clipped.area >= 100_000:
            districts.append((id_, name, clipped))
    districts.sort(key=lambda row: row[0])
    if not districts or len({row[0] for row in districts}) != len(districts):
        raise ValueError("Duplicate or absent district identifiers in pilot")
    covered = unary_union([district[2] for district in districts])
    overlap = sum(district[2].area for district in districts) - covered.area
    if overlap > area.area * 0.001:
        raise ValueError(f"District polygons overlap by {overlap / 1e6:.3f} km²")
    index = rasterize(
        [(row[2], i) for i, row in enumerate(districts, 1)],
        out_shape=grid.shape,
        transform=grid.transform,
        dtype="uint8",
    )
    shapes = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": mapping(transform(polygon, to_lonlat.transform, interleaved=False)),
                "properties": {"district_id": id_, "district": name, "index": i},
            }
            for i, (id_, name, polygon) in enumerate(districts, 1)
        ],
    }
    lookup = {0: {"district_id": "unassigned", "district": "Unassigned boundary area"}}
    lookup.update({i: f["properties"] for i, f in enumerate(shapes["features"], 1)})
    return index, shapes, lookup, float(max(overlap, 0))


def area_by_district(indices, mask, size, pixel_area):
    return np.bincount(indices[mask], minlength=size) * pixel_area
