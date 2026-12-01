import numpy as np
import pandas as pd
import pytest

from climateshield.models import (
    blocks,
    paired_intervals,
    score_metric,
    scored_support,
    select_holdout,
)


def test_spatial_holdout_preserves_buffer_and_blocks():
    xx, yy = np.meshgrid(np.arange(-45_000, 50_000, 5000), np.arange(-45_000, 50_000, 5000))
    data = pd.DataFrame({"x": xx.ravel(), "y": yy.ravel(), "target": np.arange(xx.size) % 2})
    edge, dev, test = select_holdout(data, np.ones(len(data), dtype=bool), minimum_class=8)
    assert edge == "north"
    assert data.y.iloc[dev].max() < 25_000
    assert data.y.iloc[test].min() >= 30_000
    groups = blocks(data, 20_000)
    assert not set(groups[dev]).intersection(groups[test])


def test_spatial_support_failure_is_explicit():
    data = pd.DataFrame({"x": [0, 100], "y": [0, 100], "target": [0, 1]})
    assert select_holdout(data, np.ones(len(data), dtype=bool)) is None
    assert (
        paired_intervals(np.array([0, 1]), {"x": np.array([0.1, 0.7])}, np.array(["a", "a"]), 0.5)[
            "supported"
        ]
        is False
    )


def test_metrics_and_feature_withholding():
    metrics = score_metric(np.array([0, 1, 1, 0]), np.array([0.1, 0.8, 0.7, 0.2]), 0.5)
    assert metrics["average_precision"] == pytest.approx(1)
    assert metrics["confusion_matrix"] == [[2, 0], [0, 2]]
    assert metrics["brier_skill"] > 0
    reason = scored_support(np.array([[0.0], [np.nan], [1.0]]), np.array([-0.5]), np.array([0.5]))
    assert reason.tolist() == [
        "Supported",
        "Missing critical feature",
        "Outside development feature range",
    ]
