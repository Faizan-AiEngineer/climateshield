"""Bounded, resumable public GFM asset acquisition for versioned atlas inputs."""

from __future__ import annotations

import re
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from .processing import read_json
from .registry import MAGIC, SourceRedirects, sha256

CAP = 35 * 1024**2


def acquire_one(directory: Path, asset: dict, opener):
    name = asset["file"]
    if not re.fullmatch(r"[a-z0-9_-]{1,80}\.tif", name):
        raise ValueError("Invalid atlas asset filename")
    size = asset["bytes"]
    if not isinstance(size, int) or not 0 < size <= CAP:
        raise ValueError("Atlas asset exceeds bounded download")
    digest = asset["sha256"]
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Missing pinned atlas asset SHA-256")
    url = asset["url"]
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or not parts.hostname.endswith(".eodc.eu")
        or parts.username
        or parts.password
        or parts.port not in (None, 443)
        or parts.query
    ):
        raise ValueError("Atlas asset origin is outside public EODC HTTPS")
    path = directory / name
    existing = path.is_file() and not path.is_symlink()
    if existing and path.stat().st_size == size and sha256(path) == digest:
        return "cached"
    partial = path.with_suffix(".part")
    if partial.is_symlink() or path.is_symlink():
        raise ValueError("Atlas destination cannot be a symbolic link")
    for attempt in range(7):
        offset = partial.stat().st_size if partial.exists() else 0
        if offset == size:
            break
        if offset > size:
            raise ValueError("Partial atlas asset exceeds declared size")
        headers = {"User-Agent": "ClimateShield-AI/2.0", "Accept-Encoding": "identity"}
        if offset:
            headers["Range"] = f"bytes={offset}-{size - 1}"
        try:
            request = Request(url, headers=headers)  # noqa: S310 - restricted public HTTPS origin
            with opener.open(request, timeout=25) as response, partial.open("ab") as stream:
                if (
                    offset
                    and response.headers.get("Content-Range") != f"bytes {offset}-{size - 1}/{size}"
                ):
                    raise ValueError("Provider did not honor the requested resume range")
                if asset.get("etag") and response.headers.get("ETag") != asset["etag"]:
                    raise ValueError("Atlas asset ETag changed")
                while block := response.read1(64 * 1024):
                    if offset + len(block) > size:
                        raise ValueError("Atlas asset exceeds declared size")
                    if offset == 0 and not block.startswith(MAGIC[".tif"]):
                        raise ValueError("Unexpected atlas asset file signature")
                    stream.write(block)
                    offset += len(block)
        except (URLError, OSError) as err:
            if attempt == 6:
                raise OSError(f"Unable to download {name}: {type(err).__name__}") from None
            sleep(1)
    if not partial.is_file() or partial.stat().st_size != size or sha256(partial) != digest:
        raise ValueError(f"Incomplete or changed atlas asset: {name}")
    partial.replace(path)
    return "acquired"


def acquire_atlas(root: Path):
    catalog = read_json(root / "configs/acquisitions-v2.json")
    if len(catalog) > 12 or any(len(item["assets"]) != 4 for item in catalog.values()):
        raise ValueError("Atlas catalogue exceeds the bounded batch")
    dest = root / "data/raw/v2"
    dest.mkdir(parents=True, exist_ok=True)
    for item in catalog.values():
        for asset in item["assets"].values():
            opener = build_opener(SourceRedirects({urlsplit(asset["url"]).hostname}))
            print(acquire_one(dest, asset, opener), asset["file"], flush=True)
