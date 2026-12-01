from pathlib import Path

import numpy as np
import rasterio as rio
from affine import Affine
from PIL.ImageColor import getrgb
from rasterio.transform import array_bounds, from_origin

from climateshield.registry import sha256

ROOT = Path(__file__).resolve().parents[1]


def test_observation_preview_preserves_bounds_classes_and_display_budget(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "app"))
    from cartography import raster_preview

    path = tmp_path / "observations.tif"
    transform = from_origin(250, 2000, 25, 25)
    values = np.zeros((45, 1000), dtype=np.uint8)
    values[:, :500] = 2
    values[:, -200:] = 5
    with rio.open(
        path,
        "w",
        driver="GTiff",
        width=1000,
        height=45,
        count=1,
        dtype=values.dtype,
        crs="EPSG:32642",
        transform=transform,
        nodata=255,
    ) as target:
        target.write(values, 1)
    preview, affine, crs = raster_preview(path, sha256(path))
    assert max(preview.shape) == 840
    assert set(np.unique(preview)) == {0, 2, 5}
    assert np.allclose(
        array_bounds(*preview.shape, Affine(*affine)), array_bounds(*values.shape, transform)
    )
    assert rio.crs.CRS.from_wkt(crs).to_epsg() == 32642


def test_observation_and_change_palettes_do_not_alias_unknown_and_flood(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "app"))
    from cartography import CHANGE_LEGEND, OBSERVATION_LEGEND, blend_classes

    source = np.array([[0, 1, 2, 255]], dtype=np.uint8)
    for legend in (OBSERVATION_LEGEND, CHANGE_LEGEND):
        rendered = blend_classes(source, legend)
        np.testing.assert_array_equal(rendered[0, 0], getrgb(legend[0][1]))
        np.testing.assert_array_equal(rendered[0, 2], getrgb(legend[2][1]))
        assert len(np.unique(rendered[0], axis=0)) == 4


def test_cross_event_chart_shows_verified_scores_and_observed_prevalence(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "app"))
    from v2_workspaces import benchmark_comparison

    reported = {
        "dadu-aug24": {
            "status": "Supported",
            "metrics": {
                "Logistic regression": {"average_precision": 0.09, "sample_prevalence": 0.06},
                "Terrain heuristic": {"average_precision": 0.24, "sample_prevalence": 0.06},
                "Prevalence": {"average_precision": 0.06},
            },
            "paired_logistic_vs_terrain": {"delta": -0.15},
        },
        "larkana-sep25": {
            "status": "Exploratory",
            "metrics": {
                "Logistic regression": {"average_precision": 0.008, "sample_prevalence": 0.014}
            },
        },
    }
    chart, table = benchmark_comparison(reported)
    assert list(chart.data[0].y) == [0.09, 0.008]
    assert list(chart.data[1].y) == [0.24, None]
    assert list(chart.data[2].y) == [0.06, 0.014]
    assert table.loc[0, "Paired Δ AP"] == -0.15
