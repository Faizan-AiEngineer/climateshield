import numpy as np
import pytest
from rasterio.crs import CRS
from rasterio.transform import from_origin

from climateshield.evidence import block_brier_skill
from climateshield.exposure import crop_zone_counts
from climateshield.grid import Grid, write_raster
from climateshield.transfer import outside_buffer, separation


def test_calibration_split_is_buffered_and_spatially_disjoint():
    # Eight well-separated groups with exactly 100 examples of each class per group.
    group = np.repeat(np.arange(8), 200)
    labels = np.tile(np.arange(200) % 2, 8)
    points = np.column_stack((group * 20000, np.tile(np.arange(200), 8)))
    train, cal = separation(labels, points, group)
    assert len(train) > 0 and len(cal) > 0
    assert set(group[train]).isdisjoint(group[cal])
    assert outside_buffer(points[train], points[cal], 5000).all()


def test_spatial_brier_skill_known_reference_and_perfect_scores():
    y = np.tile([0, 1], 6)
    group = np.repeat(np.arange(6), 2)
    assert block_brier_skill(y, y, group, 0.5, draws=51)["interval"] == [1, 1]
    assert block_brier_skill(y, np.full(len(y), 0.5), group, 0.5, draws=51)["interval"] == [0, 0]


def test_cropland_area_reconciles_on_independent_four_cell_fixture(tmp_path):
    crs = CRS.from_epsg(6933)
    fine = Grid(crs, from_origin(0, 50, 25, 25), 2, 2)
    source = fine.refine(2)
    source_path = tmp_path / "cover.tif"
    # One upper-left 25 m square is entirely crop. Lower-left is dry crop.
    land = np.array(
        [[40, 40, 60, 60], [40, 40, 60, 60], [40, 40, 60, 60], [40, 40, 60, 60]], dtype="uint8"
    )
    write_raster(source_path, source, land, 255)
    district = np.array([[0, 1], [0, 1]], dtype="uint8")
    observed = np.ones((2, 2), bool)
    flood = np.array([[True, False], [False, False]])
    zones = crop_zone_counts([source_path], fine, district, observed, flood, 2)
    assert zones[0, 0, 40] == pytest.approx(1250 / 1e6)
    assert zones[1, 0, 40] == pytest.approx(625 / 1e6)
    assert zones[1].sum() == pytest.approx(625 / 1e6)
