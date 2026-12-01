import numpy as np
import pandas as pd
import pytest

from climateshield.observations import ADVISORY, DRY, FLOOD, UNKNOWN
from climateshield.transfer import outside_buffer, safe_labels, same_cell_contrast


def test_buffer_enforces_minimum_distance_even_across_border():
    assert outside_buffer([[0, 0], [3, 4], [6, 0]], [[0, 0]], 5).tolist() == [False, True, True]


def test_unknown_and_advisory_are_never_training_negatives():
    records = safe_labels(pd.DataFrame({"label": [UNKNOWN, DRY, FLOOD, ADVISORY]}))
    assert records.target.tolist() == [0, 1]


def test_comparison_uses_only_shared_eligible_cells():
    before = pd.DataFrame(
        {
            "row": [1, 2, 3],
            "col": [10, 10, 10],
            "target": [0, 1, 0],
            "block": ["a", "b", "c"],
            "model_score": [0.2, 0.8, 0.1],
        }
    )
    after = pd.DataFrame(
        {
            "row": [1, 2, 4],
            "col": [10, 10, 10],
            "target": [1, 0, 1],
            "block": ["a", "b", "d"],
            "model_score": [0.2, 0.8, 0.7],
        }
    )
    result = same_cell_contrast(before, after)
    assert result["n"] == 2
    assert result["ap_delta"] == pytest.approx(-0.5)
    assert result["status"] == "Exploratory"


def test_duplicate_keys_refused_in_common_cell_comparison():
    a = pd.DataFrame({"row": [1, 1], "col": [2, 2], "target": np.array([0, 1])})
    with pytest.raises(pd.errors.MergeError):
        same_cell_contrast(a, a)
