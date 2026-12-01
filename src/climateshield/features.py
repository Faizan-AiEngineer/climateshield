"""Terrain and before-cutoff monthly rainfall climatology features."""

from datetime import date

import numpy as np
import pandas as pd
from rasterio.transform import from_origin
from rasterio.warp import Resampling
from scipy.io import netcdf_file

from .grid import aggregate, mosaic, warp

TERRAIN = ("elevation_m", "slope_deg", "curvature_m_inv", "local_relief_m")
RAIN = ("monsoon_normal_mm",)
FEATURES = TERRAIN + RAIN


def validate_cutoff(end: str, cutoff: str):
    if date.fromisoformat(end) >= date.fromisoformat(cutoff):
        raise ValueError("Feature coverage must end before the frozen cutoff")


def terrain(paths, grid):
    native = grid.refine(5)
    height = mosaic(paths, native)
    dy, dx = np.gradient(height, native.resolution)
    slope = np.degrees(np.arctan(np.hypot(dx, dy)))
    curvature = np.gradient(dx, native.resolution, axis=1)
    curvature += np.gradient(dy, native.resolution, axis=0)
    native_windows = height.reshape(grid.height, 5, grid.width, 5)
    relief = np.max(native_windows, axis=(1, 3)) - np.min(native_windows, axis=(1, 3))
    return np.stack(
        [
            aggregate(height, grid, 5),
            aggregate(slope, grid, 5),
            aggregate(curvature, grid, 5),
            relief,
        ]
    ).astype("float32")


def read_rain(path, cutoff):
    validate_cutoff("2020-12-31", cutoff)
    with netcdf_file(path, mmap=False) as source:
        time = source.variables["time"]
        precip = source.variables["precip"]
        if (
            time.units != b"seconds since 1970-01-01T00:00:00Z"
            or precip.units != b"mm/month"
            or precip.dimensions != ("time", "latitude", "longitude")
        ):
            raise ValueError("Unexpected rainfall variables or units")
        dates = pd.to_datetime(time[:], unit="s", utc=True)
        lat = np.round(source.variables["latitude"][:], 3)
        lon = np.round(source.variables["longitude"][:], 3)
        values = precip[:].astype("float32")
    expected_dates = pd.date_range("1991-01-01", "2020-12-01", freq="MS", tz="UTC")
    if (
        not np.array_equal(dates.to_numpy(), expected_dates.to_numpy())
        or not np.allclose(np.diff(lat), 0.05, atol=0.00001)
        or not np.allclose(np.diff(lon), 0.05, atol=0.00001)
        or values.shape != (360, 22, 23)
    ):
        raise ValueError("Rainfall subset dates or native grid differ from the requested window")
    if (
        not np.isfinite(values).all()
        or (values < 0).any()
        or lat.min() > 26.2
        or lat.max() < 27.2
        or lon.min() > 67.4
        or lon.max() < 68.45
    ):
        raise ValueError("Rainfall subset has invalid values or inadequate coverage")
    jjas = values.reshape(30, 12, len(lat), len(lon))[:, 5:9].sum(axis=1).mean(axis=0)
    transform = from_origin(float(lon[0]) - 0.025, float(lat[-1]) + 0.025, 0.05, 0.05)
    summary = pd.DataFrame(
        {
            "time": dates.strftime("%Y-%m-%d"),
            "month": dates.month,
            "precip": values.mean(axis=(1, 2)),
        }
    )
    return jjas[::-1].copy(), transform, summary


def rainfall(path, grid, cutoff):
    data, transform, summary = read_rain(path, cutoff)
    values = warp(data, transform, "EPSG:4326", grid, Resampling.nearest, "float32", np.nan)
    return values, summary
