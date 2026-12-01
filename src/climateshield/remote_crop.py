"""Reproducibly acquire a native window from an explicitly configured public COG."""

import json
import math
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

import rasterio as rio
from rasterio.windows import Window


def windows(source, bounds):
    """Round the native window consistently on every replay."""
    clip = (
        source.window(*bounds)
        .round_offsets()
        .round_lengths()
        .intersection(Window(0, 0, source.width, source.height))
    )
    if not 0 < clip.width * clip.height <= 130_000_000:
        raise ValueError("Oversized source clip")
    return clip


def open_address(source):
    url = source["url"]
    if source.get("raster_access") != "planetary":
        return url
    ticket = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?" + urlencode({"href": url})
    with urlopen(ticket, timeout=25) as response:  # noqa: S310 - fixed HTTPS signer
        signed = json.loads(response.read(24_000))["href"]
    base, result = urlsplit(url), urlsplit(signed)
    if (
        result.scheme != "https"
        or base.hostname != result.hostname
        or base.path != result.path
        or result.username
        or result.password
        or result.port not in (None, 443)
    ):
        raise ValueError("Unexpected signed COG destination")
    return signed


def download_window(source, target):
    bounds = source["raster_window"]
    if (
        len(bounds) != 4
        or not all(math.isfinite(x) for x in bounds)
        or not -180 <= bounds[0] < bounds[2] <= 180
        or not -90 <= bounds[1] < bounds[3] <= 90
    ):
        raise ValueError("Invalid native window bounds")
    with rio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        GDAL_HTTP_TIMEOUT="38",
        GDAL_HTTP_MAX_RETRY="3",
        GDAL_HTTP_RETRY_DELAY="1",
        GDAL_HTTP_MULTIRANGE="SERIAL",
        VSI_CACHE="FALSE",
        CPL_VSIL_CURL_CHUNK_SIZE="65536",
        CPL_VSIL_CURL_CACHE_SIZE="4194304",
    ):
        with rio.open("/vsicurl/" + open_address(source)) as remote:
            if not remote.crs or remote.crs.to_epsg() != 4326 or remote.count != 1:
                raise ValueError("Unexpected remote raster metadata")
            clip = windows(remote, bounds)
            with rio.open(
                target,
                "w",
                driver="GTiff",
                width=int(clip.width),
                height=int(clip.height),
                count=1,
                crs=remote.crs,
                transform=remote.window_transform(clip),
                dtype=remote.dtypes[0],
                nodata=remote.nodata,
                compress="deflate",
                tiled=True,
            ) as local:
                for _, block in local.block_windows(1):
                    window = Window(
                        clip.col_off + block.col_off,
                        clip.row_off + block.row_off,
                        block.width,
                        block.height,
                    )
                    local.write(remote.read(1, window=window), 1, window=block)
                    if target.stat().st_size > source["max_bytes"]:
                        raise ValueError("Clipped COG exceeds its size limit")
