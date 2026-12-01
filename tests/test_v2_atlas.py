from pathlib import Path

import numpy as np
import pytest

from climateshield.atlas import comparison
from climateshield.atlas_acquire import acquire_one
from climateshield.evidence import approved_artifact
from climateshield.observations import ADVISORY, DRY, FLOOD, UNKNOWN, WATER


def test_common_coverage_retains_only_reliable_land():
    earlier = np.array([[FLOOD, FLOOD, DRY, FLOOD, UNKNOWN, WATER]])
    later = np.array([[FLOOD, DRY, FLOOD, ADVISORY, DRY, DRY]])
    states, summary = comparison(earlier, later, 0.0625)
    assert states.tolist() == [[2, 4, 3, 0, 0, 0]]
    assert summary["common_land_km2"] == 0.1875
    assert summary["flood_iou_on_common_land"] == pytest.approx(1 / 3)


def test_cache_contract_denies_traversal_and_input_limit(tmp_path):
    with pytest.raises(ValueError, match="outside"):
        approved_artifact(tmp_path, "../file.tif", {"../file.tif": "0" * 64})
    with pytest.raises(ValueError, match="bounded"):
        acquire_one(tmp_path, {"file": "a.tif", "bytes": 250 * 1024**2}, None)
    with pytest.raises(ValueError, match="filename"):
        acquire_one(tmp_path, {"file": "../a.tif"}, None)


def test_pinned_cog_cache_and_wrong_header(tmp_path):
    from climateshield.registry import sha256

    file = Path(tmp_path) / "scene.tif"
    file.write_bytes(b"II*\x00abc")
    marker = {
        "file": file.name,
        "bytes": 7,
        "sha256": sha256(file),
        "url": "https://objects.eodc.eu/public/scene.tif",
    }
    assert acquire_one(tmp_path, marker, None) == "cached"
    with pytest.raises(ValueError, match="origin"):
        acquire_one(tmp_path, marker | {"url": "file:///local/scene.tif"}, None)
