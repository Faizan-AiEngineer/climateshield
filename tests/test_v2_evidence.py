import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from climateshield.evidence import (
    additive_explanation,
    paired_ap,
    relative_elevation,
    require_equal_area,
    risk_coverage,
    validate_event_split,
)


def test_equal_area_and_event_cutoff():
    require_equal_area("EPSG:6933")
    with pytest.raises(ValueError, match="equal-area"):
        require_equal_area("EPSG:32642")
    with pytest.raises(ValueError, match="share"):
        validate_event_split({"2022"}, {"2022"}, "2022-06-01", ["2022-09-11"])
    with pytest.raises(ValueError, match="cutoff"):
        validate_event_split({"2022"}, {"2014"}, "2022-06-01", ["2014-08-30"])


def test_paired_blocks_preserve_exact_positive_and_null_differences():
    y = np.tile([0, 1], 6)
    block = np.repeat(np.arange(6), 2)
    first = paired_ap(y, y, 1 - y, block, draws=49)
    assert first["delta"] == pytest.approx(0.5)
    assert first["interval"] == pytest.approx([0.5, 0.5])
    assert paired_ap(y, y, y, block, draws=49)["interval"] == [0, 0]


def test_relative_elevation_uses_complete_neighbourhood():
    surface = np.zeros((5, 5))
    surface[2, 2] = 9
    result = relative_elevation(surface, 3)
    assert result[2, 2] == pytest.approx(8)
    assert np.isnan(result[0, 0])
    surface[1, 1] = np.nan
    assert np.isnan(relative_elevation(surface, 3)[2, 2])


def test_abstention_report_keeps_class_denominators():
    y = np.array([0, 0, 1, 1])
    curve = risk_coverage(y, np.array([0.1, 0.2, 0.9, 0.3]), np.arange(4), np.arange(4), 0.5)
    assert curve[0]["balanced_error"] == 0.25
    assert curve[-1]["flood_retention"] == 0
    assert curve[-1]["balanced_error"] is None


def test_explanation_adds_to_linear_model_output():
    grid = np.array([[0, 0], [1, 0], [2, 1], [3, 1]])
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(grid, [0, 0, 1, 1])
    explanation = additive_explanation(model, grid[1], ["slope", "elevation"])
    assert explanation["model_score"] == pytest.approx(model.predict_proba(grid[1:2])[0, 1])
