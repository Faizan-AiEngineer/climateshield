"""Fixed geospatial grids and bounded reprojection."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, floor
from pathlib import Path

import numpy as np
import rasterio as rio
from affine import Affine
from pyproj import Transformer
from rasterio.crs import CRS
from rasterio.features import rasterize
from rasterio.transform import array_bounds, from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds
from shapely import segmentize, transform
from shapely.geometry import box


@dataclass(frozen=True)
class Grid:
    crs: CRS
    transform: Affine
    width: int
    height: int

    @property
    def shape(self):
        return (self.height, self.width)

    @property
    def bounds(self):
        return array_bounds(self.height, self.width, self.transform)

    @property
    def resolution(self):
        return self.transform.a

    def refine(self, factor: int):
        if factor < 1 or self.width * self.height * factor**2 > 25_000_000:
            raise ValueError("Requested grid exceeds resource limit")
        return Grid(
            self.crs,
            self.transform @ Affine.scale(1 / factor),
            self.width * factor,
            self.height * factor,
        )


def pilot_grid(config: dict):
    west, south, east, north = config["bbox"]
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("Invalid WGS84 bounding box")
    crs = CRS.from_string(config["grid_crs"])
    if not crs.is_projected or crs.linear_units != "metre":
        raise ValueError("Pilot grid must be projected in metres")
    projection = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    area = transform(
        segmentize(box(west, south, east, north), 0.01), projection.transform, interleaved=False
    )
    xm, ym, xx, yx = area.bounds
    resolution = config["resolution_m"]
    left = floor(xm / resolution) * resolution
    top = ceil(yx / resolution) * resolution
    width = ceil((xx - left) / resolution)
    height = ceil((top - ym) / resolution)
    if min(width, height) < 1 or width * height > 500_000:
        raise ValueError("Invalid analysis grid dimensions")
    return Grid(crs, from_origin(left, top, resolution, resolution), width, height), area


def mask_geometry(geometry, grid: Grid):
    return rasterize(
        [(geometry, 1)], out_shape=grid.shape, transform=grid.transform, dtype="uint8"
    ).astype(bool)


def read_window(path: Path, grid: Grid, padding: int = 3):
    with rio.open(path) as source:
        if source.driver != "GTiff" or not source.crs or source.count != 1:
            raise ValueError(f"Invalid input GeoTIFF: {path.name}")
        if not (
            source.transform.a > 0 > source.transform.e
            and source.transform.b == source.transform.d == 0
        ):
            raise ValueError("Only north-up source rasters are supported")
        bbox = transform_bounds(grid.crs, source.crs, *grid.bounds, densify_pts=41)
        raw = from_bounds(*bbox, transform=source.transform)
        x = max(0, floor(raw.col_off) - padding)
        y = max(0, floor(raw.row_off) - padding)
        right = min(source.width, ceil(raw.col_off + raw.width) + padding)
        bottom = min(source.height, ceil(raw.row_off + raw.height) + padding)
        if right <= x or bottom <= y:
            return None
        window = Window(x, y, right - x, bottom - y)
        if window.height * window.width > 40_000_000:
            raise ValueError("Input window exceeds resource limit")
        return (
            source.read(1, window=window, masked=True),
            source.window_transform(window),
            source.crs,
        )


def warp(values, transform, crs, grid: Grid, resampling, dtype, nodata, src_nodata=None):
    result = np.full(grid.shape, nodata, dtype=dtype)
    reproject(
        values,
        result,
        src_transform=transform,
        src_crs=crs,
        dst_transform=grid.transform,
        dst_crs=grid.crs,
        src_nodata=src_nodata,
        dst_nodata=nodata,
        resampling=resampling,
        num_threads=1,
        warp_mem_limit=64,
    )
    return result


def mosaic(paths, grid: Grid, *, categorical=False):
    nodata = 255 if categorical else np.nan
    dtype = "uint8" if categorical else "float32"
    method = Resampling.nearest if categorical else Resampling.bilinear
    result = np.full(grid.shape, nodata, dtype=dtype)
    for path in paths:
        payload = read_window(path, grid)
        if payload is None:
            continue
        raw, transform, crs = payload
        if categorical and (
            not np.issubdtype(raw.dtype, np.integer)
            or not np.all((raw.compressed() >= 0) & (raw.compressed() <= 255))
        ):
            raise ValueError(f"Invalid categorical raster {path.name}")
        incoming = warp(
            raw.astype(dtype).filled(nodata), transform, crs, grid, method, dtype, nodata, nodata
        )
        good = incoming != 255 if categorical else np.isfinite(incoming)
        result[good] = incoming[good]
    return result


def write_raster(path: Path, grid: Grid, values, nodata, names=()):
    if values.ndim == 2:
        values = values[None]
    if values.shape[-2:] != grid.shape:
        raise ValueError("Tensor does not match raster grid")
    temporary = path.with_suffix(".tmp.tif")
    with rio.open(
        temporary,
        "w",
        driver="GTiff",
        compress="deflate",
        tiled=True,
        width=grid.width,
        height=grid.height,
        count=len(values),
        dtype=values.dtype,
        transform=grid.transform,
        crs=grid.crs,
        nodata=nodata,
        num_threads=1,
    ) as target:
        target.write(values)
        for i, name in enumerate(names, 1):
            target.set_band_description(i, name)
    temporary.replace(path)


def aggregate(values, parent: Grid, factor: int):
    return values.reshape(parent.height, factor, parent.width, factor).mean(
        axis=(1, 3), dtype=np.float32
    )
