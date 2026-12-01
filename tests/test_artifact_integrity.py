import numpy as np
import pytest

from climateshield.exposure import population_total
from climateshield.registry import checked_output, sha256


def test_artifact_validation_rejects_changed_output(tmp_path):
    asset = tmp_path / "scores.csv"
    asset.write_text("valid", encoding="utf-8")
    original = sha256(asset)
    assert checked_output(asset, original) == asset
    asset.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="stale"):
        checked_output(asset, original)


def test_no_observed_district_has_exactly_zero_population():
    cells = np.array([[100, 200]])
    assert population_total(cells, np.zeros((4, 8), bool), None, None, "area_weighted") == 0.0
