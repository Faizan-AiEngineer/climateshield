import numpy as np
import pandas as pd
import pytest
from rasterio.crs import CRS
from rasterio.transform import from_origin

from climateshield.exposure import (
    allocate_population,
    model_cell_footprint,
    population_fraction,
    relative_thresholds,
)
from climateshield.grid import Grid
from climateshield.observations import DRY, FLOOD, UNKNOWN


def test_weighted_population_and_mass_conservation():
    population = np.array([[100.0, 60.0], [40.0, 10.0]])
    west = np.array([[0.25, 1.0], [0.75, 0]])
    east = 1 - west
    assert allocate_population(population, west) == 115
    assert (
        allocate_population(population, west) + allocate_population(population, east)
        == population.sum()
    )
    with pytest.raises(ValueError, match="overlap"):
        allocate_population(population, np.full((2, 2), 1.1))


def test_fractional_overlap_preserves_lattice_partition():
    crs = CRS.from_epsg(6933)
    source = Grid(crs, from_origin(0, 100, 25, 25), 4, 4)
    target = Grid(crs, from_origin(0, 100, 100, 100), 1, 1)
    mask = np.zeros((4, 4), bool)
    mask[:, 0] = True
    west = population_fraction(mask, source, target, "area_weighted")
    east = population_fraction(~mask, source, target, "area_weighted")
    assert west[0, 0] == pytest.approx(0.25)
    assert west[0, 0] + east[0, 0] == pytest.approx(1.0)


def test_threshold_never_turns_unknown_into_observed_area():
    scene = np.array([[FLOOD, DRY, FLOOD, UNKNOWN], [FLOOD, DRY, FLOOD, UNKNOWN]])
    footprint = model_cell_footprint(scene, (1, 2), 0.5)
    assert np.all(footprint[:, :2])
    assert not np.any(footprint[:, 2:])


def test_relative_thresholds_count_only_supported_cells():
    frame = pd.DataFrame({"row": [0, 1, 2], "col": [0, 0, 0], "score": [0.3, np.nan, 0.9]})
    low, _, high, _ = relative_thresholds(frame, 250)
    assert low["supported_grid_area_km2"] == pytest.approx(0.125)
    assert high["above_threshold_grid_area_km2"] == pytest.approx(0.0625)
