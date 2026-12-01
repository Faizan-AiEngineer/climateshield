import io
import zipfile

import numpy as np
import pytest
from rasterio.crs import CRS
from rasterio.transform import from_origin

from climateshield.boundaries import read_district_member
from climateshield.features import validate_cutoff
from climateshield.grid import Grid, aggregate, pilot_grid, read_window, write_raster
from climateshield.observations import (
    ADVISORY,
    DRY,
    EXCLUDED,
    FLOOD,
    UNKNOWN,
    WATER,
    aggregate_observation,
    change_classes,
    classify,
)
from climateshield.registry import REQUIRED, download, sha256, validate_source


def grid():
    return Grid(CRS.from_epsg(6933), from_origin(0, 500, 250, 250), 2, 2)


def test_grid_nesting_and_metric_projection():
    config = {"bbox": [67.45, 26.25, 68.4, 27.15], "grid_crs": "EPSG:6933", "resolution_m": 250}
    result, area = pilot_grid(config)
    assert 9e9 < area.area < 10e9
    assert result.refine(10).bounds == result.bounds
    assert result.refine(10).resolution == 25
    with pytest.raises(ValueError, match="Invalid WGS84"):
        pilot_grid(config | {"bbox": [0, 0, -1, 2]})


def test_geotiff_round_trip_and_window(tmp_path):
    path = tmp_path / "valid.tif"
    target = grid()
    values = np.array([[1, 2], [3, 255]], dtype="uint8")
    write_raster(path, target, values, 255)
    raw, transform, crs = read_window(path, target)
    assert transform == target.transform and crs == target.crs
    assert raw.mask[1, 1]
    np.testing.assert_array_equal(raw.compressed(), [1, 2, 3])
    with pytest.raises(ValueError, match="does not match"):
        write_raster(path, target, np.zeros((4, 4)), np.nan)


def test_mask_priority_and_no_dry_inference():
    region = np.ones((1, 8), dtype=bool)
    inputs = (
        np.array([[0, 1, 0, 255, 0, 1, 1, 0]]),
        np.array([[0, 0, 0, 0, 1, 0, 0, 255]]),
        np.array([[0, 0, 2, 0, 0, 0, 255, 0]]),
        np.array([[0, 0, 0, 255, 0, 2, 0, 0]]),
    )
    result = classify(*inputs, region)
    assert result.tolist() == [[DRY, FLOOD, WATER, UNKNOWN, EXCLUDED, ADVISORY, UNKNOWN, UNKNOWN]]
    assert classify(*inputs, region, strict=False)[0, 5] == FLOOD


def test_aggregation_distinguishes_valid_support_and_flood_fraction():
    data = np.array(
        [
            [FLOOD, DRY, DRY, DRY],
            [WATER, UNKNOWN, DRY, DRY],
            [FLOOD, FLOOD, FLOOD, DRY],
            [FLOOD, FLOOD, DRY, DRY],
        ]
    )
    config = {"minimum_valid_fraction": 0.9, "dry_maximum": 0.05, "flood_minimum": 0.5}
    fraction, support, labels = aggregate_observation(data, grid(), 2, config)
    assert fraction[0, 0] == 0.5 and support[0, 0] == 0.5 and labels[0, 0] == UNKNOWN
    assert labels[0, 1] == DRY and labels[1, 0] == FLOOD
    assert labels[1, 1] == UNKNOWN
    assert aggregate(data == FLOOD, grid(), 2)[1, 0] == 1


def test_change_excludes_unobserved_pixels():
    earlier = np.array([[FLOOD, FLOOD, FLOOD, DRY, DRY, WATER]])
    later = np.array([[UNKNOWN, FLOOD, DRY, FLOOD, DRY, DRY]])
    np.testing.assert_array_equal(change_classes(earlier, later), [[0, 2, 4, 3, 1, 0]])


def test_temporal_cutoff_strict():
    validate_cutoff("2020-12-31", "2022-06-01")
    with pytest.raises(ValueError, match="cutoff"):
        validate_cutoff("2022-06-01", "2022-06-01")


def mock_source(**fields):
    return (
        dict.fromkeys(REQUIRED, "metadata")
        | {"id": "example", "url": "https://data.example/test", "suffix": ".tif", "max_bytes": 64}
        | fields
    )


def test_registry_rejects_path_traversal_and_unapproved_host():
    with pytest.raises(ValueError, match="identifier"):
        validate_source(mock_source(id="../outside"), {"data.example"})
    with pytest.raises(ValueError, match="HTTPS"):
        validate_source(mock_source(url="https://other.example/test"), {"data.example"})


class Response(io.BytesIO):
    def __init__(self, data, expected_size=None):
        super().__init__(data)
        self.headers = {"Content-Length": str(expected_size or len(data))}


class Opener:
    def __init__(self, body, expected_size=None):
        self.body = body
        self.expected_size = expected_size

    def open(self, _request, **_options):
        return Response(self.body, self.expected_size)


def test_download_checks_magic_length_and_digest(tmp_path):
    hosts = {"data.example"}
    source = mock_source()
    with pytest.raises(ValueError, match="signature"):
        download(source, tmp_path, hosts, Opener(b"<html>"))
    with pytest.raises(ConnectionError, match="Incomplete"):
        download(source, tmp_path, hosts, Opener(b"II*\x00short", 32))
    with pytest.raises(ValueError, match="limit"):
        download(source, tmp_path, hosts, Opener(b"II*\x00short", 100))
    with pytest.raises(ValueError, match="checksum"):
        download(source | {"sha256": "0" * 64}, tmp_path, hosts, Opener(b"II*\x00data"))
    assert not any(tmp_path.iterdir())
    path = download(source, tmp_path, hosts, Opener(b"II*\x00data"))
    frozen = source | {"sha256": sha256(path)}
    assert download(frozen, tmp_path, hosts, Opener(b"<html>")) == path


def test_archive_traversal_is_refused(tmp_path):
    path = tmp_path / "boundary.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("../adm2.geojson", '{"type":"FeatureCollection"}')
    with pytest.raises(ValueError, match="Unsafe"):
        read_district_member(path)
