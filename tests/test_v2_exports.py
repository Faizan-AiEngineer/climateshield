from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from climateshield import CASE_STUDY_MANIFEST

ROOT = Path(__file__).resolve().parents[1]


def test_reports_workspace_renders_after_v2_navigation_upgrade(monkeypatch):
    if not (ROOT / "data/processed/quality.json").is_file():
        pytest.skip("This integration check uses verified local explorer artifacts")
    monkeypatch.syspath_prepend(str(ROOT / "app"))
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=40).run()
    app.radio[0].set_value("Research and reports").run()
    assert not app.exception
    assert app.title[0].value == "Research and reports"
    names = [x.label for x in app.get("download_button")]
    assert "District boundaries (GeoJSON)" in names
    if (ROOT / CASE_STUDY_MANIFEST).exists():
        assert "Research case study (PDF)" in names
