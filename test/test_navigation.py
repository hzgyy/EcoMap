from pathlib import Path

from streamlit.testing.v1 import AppTest

from ecomap.site import landing_page_html

APP = Path(__file__).resolve().parents[1] / "src/ecomap/app.py"


def test_home_renders_landing_page():
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    assert not app.metric
    page = landing_page_html()
    assert "Beyond" in page
    assert "trailUrl" in page
    assert 'target="_top"' in page


def test_trails_open_matching_study_area(monkeypatch, tmp_path):
    monkeypatch.delenv("ECOMAP_CONFIG", raising=False)
    monkeypatch.setenv("ECOMAP_DATA_DIR", str(tmp_path))
    for slug, area in [
        ("mount-si", "mount_si"),
        ("twin-falls", "twin_falls"),
        ("rattlesnake", "rattlesnake_ledge"),
        ("wallace-falls", "wallace_falls"),
    ]:
        app = AppTest.from_file(str(APP))
        app.query_params["trail"] = slug
        app.run()
        assert not app.exception
        assert app.selectbox[0].value == area
