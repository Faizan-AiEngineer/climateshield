from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_webapp_starts_and_handles_missing_or_present_artifacts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "app"))
    app = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    if (ROOT / "data" / "processed" / "quality.json").exists():
        assert app.title[0].value == "Dadu–Manchar flood study"
        assert app.metric[0].label == "Pilot extent"
        assert app.metric[1].label == "Reliable observed land"
    else:
        assert "unavailable" in app.info[0].value
        assert app.title[0].value == (
            "ClimateShield — Geospatial Climate Risk & Disaster Intelligence Platform"
        )


def test_generated_report_header_on_real_artifacts():
    path = ROOT / "output" / "pdf" / "dadu-manchar-2022.pdf"
    if not path.exists():
        pytest.skip("Run the real-data report stage first")
    data = path.read_bytes()
    assert data.startswith(b"%PDF-")
    assert len(data) > 5000
    assert b"/Type /Pages" in data
