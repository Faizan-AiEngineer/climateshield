"""Bounded acquisition and immutable source fingerprints."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CHUNK = 1024 * 1024
TIFF = (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
MAGIC = {
    ".tif": TIFF,
    ".zip": (b"PK\x03\x04",),
    ".tif.gz": (b"\x1f\x8b",),
    ".csv": (b"time,",),
    ".nc": (b"CDF\x01", b"CDF\x02"),
    ".geojson": (b"{",),
}
REQUIRED = {
    "id",
    "url",
    "version",
    "licence",
    "attribution",
    "resolution",
    "temporal",
    "crs",
    "coverage",
    "history",
    "limitations",
    "suffix",
    "max_bytes",
}


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_output(path: Path, digest: str, limit=128 * 1024**2) -> Path:
    if (
        path.is_symlink()
        or not path.is_file()
        or not 0 < path.stat().st_size <= limit
        or not re.fullmatch(r"[a-f0-9]{64}", digest)
        or sha256(path) != digest
    ):
        raise ValueError(f"Invalid or stale analytical artifact: {path.name}")
    return path


def check_url(url: str, hosts: set[str]) -> None:
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.hostname not in hosts
        or parts.username
        or parts.password
        or parts.port not in (None, 443)
    ):
        raise ValueError("Only configured public HTTPS hosts are accepted")


def validate_source(source: dict, hosts: set[str]) -> None:
    if not REQUIRED <= source.keys():
        raise ValueError(f"Incomplete source manifest: {sorted(REQUIRED - source.keys())}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,95}", source["id"]):
        raise ValueError("Invalid source identifier")
    if source["suffix"] not in MAGIC or not 0 < source["max_bytes"] <= 1024**3:
        raise ValueError("Invalid source type or size limit")
    check_url(source["url"], hosts)
    if "sha256" in source and not re.fullmatch(r"[a-f0-9]{64}", source["sha256"]):
        raise ValueError("Invalid SHA-256")


class SourceRedirects(HTTPRedirectHandler):
    def __init__(self, hosts: set[str]):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_range(url, opener, start, last):
    request = Request(  # noqa: S310 - validated by download
        url,
        headers={
            "Range": f"bytes={start}-{last}",
            "User-Agent": "ClimateShield-AI/1.0",
            "Accept-Encoding": "identity",
        },
    )
    for attempt in range(4):
        try:
            with opener.open(request, timeout=45) as response:
                match = re.fullmatch(
                    r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
                )
                if response.status != 206 or not match:
                    raise ValueError("Server did not confirm the requested byte range")
                got_start, got_last, total = map(int, match.groups())
                if got_start != start or got_last != min(last, total - 1):
                    raise ValueError("Unexpected byte range or asset length")
                length = got_last - got_start + 1
                payload = response.read(length + 1)
                if len(payload) != length:
                    raise ConnectionError("Incomplete range response")
                return payload, total
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 3:
                raise
            time.sleep(attempt + 1)


def ranged_download(source, opener, temporary):
    offset = 0
    total = None
    with temporary.open("wb") as file:
        while total is None or offset < total:
            last = offset + 4 * CHUNK - 1
            payload, size = read_range(source["url"], opener, offset, last)
            if size > source["max_bytes"] or (total is not None and size != total):
                raise ValueError("Ranged source size is inconsistent or over limit")
            if not offset and not payload.startswith(MAGIC[source["suffix"]]):
                raise ValueError("Unexpected source file signature")
            total = size
            offset += len(payload)
            file.write(payload)


def download(source: dict, raw: Path, hosts: set[str], opener=None) -> Path:
    validate_source(source, hosts)
    path = raw / (source["id"] + source["suffix"])
    if path.is_symlink():
        raise ValueError("A raw asset path is a symbolic link")
    expected = source.get("sha256")
    if path.is_file() and expected and sha256(path) == expected:
        return path
    opener = opener or build_opener(SourceRedirects(hosts))
    with NamedTemporaryFile(dir=raw, suffix=".part", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        headers = {"User-Agent": "ClimateShield-AI/1.0"}
        if source.get("accept_gzip"):
            headers["Accept-Encoding"] = "gzip"
        request = Request(source["url"], headers=headers)  # noqa: S310 - validated above
        if "raster_window" in source:
            from .remote_crop import download_window

            download_window(source, temporary)
            if not 0 < temporary.stat().st_size <= source["max_bytes"]:
                raise ValueError("Clipped COG exceeds its size limit")
            if expected and sha256(temporary) != expected:
                raise ValueError("Clipped COG checksum differs from pinned content")
            temporary.replace(path)
            return path
        if source.get("use_ranges"):
            ranged_download(source, opener, temporary)
            if expected and sha256(temporary) != expected:
                raise ValueError("Source checksum differs from the pinned manifest")
            temporary.replace(path)
            return path
        with opener.open(request, timeout=35) as response, temporary.open("wb") as file:
            header = response.headers.get("Content-Length")
            if header and int(header) > source["max_bytes"]:
                raise ValueError("Declared source size exceeds configured limit")
            digest = hashlib.sha256()
            size = 0
            stream = response
            if response.headers.get("Content-Encoding") == "gzip":
                stream = gzip.GzipFile(fileobj=response)
                header = None
            for chunk in iter(lambda: stream.read(CHUNK), b""):
                if not size and not chunk.startswith(MAGIC[source["suffix"]]):
                    raise ValueError("Unexpected source file signature")
                size += len(chunk)
                if size > source["max_bytes"]:
                    raise ValueError("Source size exceeds configured limit")
                digest.update(chunk)
                file.write(chunk)
            if not size or (header and size != int(header)):
                raise ConnectionError(f"Incomplete source file ({size} of {header} bytes)")
            if expected and digest.hexdigest() != expected:
                raise ValueError("Source checksum differs from the pinned manifest")
        temporary.replace(path)
        return path
    finally:
        temporary.unlink(missing_ok=True)


def acquire(root: Path) -> dict:
    manifest = json.loads((root / "configs" / "sources.json").read_text(encoding="utf-8"))
    raw = root / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    index = raw / "registry.json"
    records = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    hosts = set(manifest["hosts"])
    sources = manifest["sources"]
    if len({source["id"] for source in sources}) != len(sources):
        raise ValueError("Duplicate source identifiers")
    for source in sources:
        previous = records.get(source["id"], {})
        if not source.get("sha256") and previous.get("url") == source["url"]:
            source = source | {"sha256": previous["sha256"]}
        print(f"Acquiring {source['id']}", flush=True)
        for attempt in range(3):
            try:
                path = download(source, raw, hosts)
                break
            except (URLError, TimeoutError, ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        digest = sha256(path)
        records[source["id"]] = source | {
            "file": path.name,
            "sha256": digest,
            "bytes": path.stat().st_size,
            "acquired_utc": (
                previous.get("acquired_utc")
                if previous.get("sha256") == digest
                else datetime.now(UTC).isoformat()
            ),
        }
        write_json(index, records)
    return records
