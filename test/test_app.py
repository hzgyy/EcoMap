import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from ecomap.preprocessing import prepare_dataset

APP = Path(__file__).resolve().parents[1] / "src/ecomap/app.py"


def start(monkeypatch, config_path, output):
    monkeypatch.setenv("ECOMAP_CONFIG", str(config_path))
    monkeypatch.setenv("ECOMAP_DATA_DIR", str(output))
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.query_params["trail"] = "wallace-falls"
    app.run()
    assert not app.exception
    return app


def test_app_filters_map_table_and_empty_state(monkeypatch, prepared):
    _, config_path, output, _ = prepared
    app = start(monkeypatch, config_path, output)
    assert app.metric[0].value == "4"
    assert len(app.dataframe[0].value) == 4
    # First run already includes a basemap; opening help or clicking is unnecessary.
    chart = json.loads(app.get("deck_gl_json_chart")[0].proto.json)
    assert chart["mapStyle"] == "app/static/osm-style.json"
    assert chart["initialViewState"]["zoom"] > 10
    assert not app.session_state["offline-basemap"]
    next(widget for widget in app.checkbox if widget.label == "All months").uncheck().run()
    next(widget for widget in app.slider if widget.label == "Month").set_value(10).run()
    assert not app.exception
    assert app.metric[0].value == "2"
    app.multiselect[0].set_value([]).run()
    assert app.metric[0].value == "0"
    assert app.dataframe[0].value.empty
    assert len(app.get("deck_gl_json_chart")) == 1
    assert any("No observations match" in message.value for message in app.info)


def test_missing_data_and_single_year(monkeypatch, prepared, rows, write_csv):
    raw, config_path, output, _ = prepared
    app = start(monkeypatch, config_path, output / "missing")
    assert app.metric[0].value == "0"
    assert any("No real data" in message.value for message in app.info)
    write_csv(raw / "first.csv", rows[:1])
    prepare_dataset(raw, config_path, output)
    app = start(monkeypatch, config_path, output)
    assert all(widget.label != "Year range" for widget in app.slider)
    assert app.metric[0].value == "1"


def test_casual_only_never_silently_relaxes_default(monkeypatch, prepared, rows, write_csv):
    raw, config_path, output, _ = prepared
    write_csv(raw / "first.csv", [rows[6]])
    prepare_dataset(raw, config_path, output)
    app = start(monkeypatch, config_path, output)
    assert app.metric[0].value == "0"
    app.multiselect[1].set_value(["casual"]).run()
    assert app.metric[0].value == "1"


def test_only_unknown_dates(monkeypatch, prepared, rows, write_csv):
    raw, config_path, output, _ = prepared
    write_csv(raw / "first.csv", [rows[3]])
    prepare_dataset(raw, config_path, output)
    app = start(monkeypatch, config_path, output)
    assert app.metric[0].value == "1"
    assert not app.slider
    next(widget for widget in app.checkbox if widget.label == "All months").uncheck().run()
    assert app.metric[0].value == "0"


def test_area_switch_and_snapshot_refresh(monkeypatch, prepared, rows, write_csv):
    raw, config_path, output, _ = prepared
    config = json.loads(config_path.read_text())
    write_csv(raw / "second.csv", [{**rows[0], "id": "100", "latitude": "48.2", "longitude": "-122.2"}])
    config["sources"].append({"source_id": "second", "file": "second.csv"})
    config["areas"].append({"area_id": "second", "name": "Second synthetic area", "source_ids": ["second"], "bounds": [-122.3, 48.1, -122.1, 48.3]})
    config_path.write_text(json.dumps(config))
    prepare_dataset(raw, config_path, output)
    app = start(monkeypatch, config_path, output)
    first_view = json.loads(app.get("deck_gl_json_chart")[0].proto.json)["initialViewState"]
    app.selectbox[0].set_value("second").run()
    assert not app.exception
    assert app.metric[0].value == "1"
    assert app.multiselect[0].value == ["Plantae"]
    second_view = json.loads(app.get("deck_gl_json_chart")[0].proto.json)["initialViewState"]
    assert first_view != second_view
    write_csv(raw / "second.csv", [{**rows[0], "id": "100"}, {**rows[1], "id": "101"}])
    prepare_dataset(raw, config_path, output)
    app.run()
    assert not app.exception
    assert app.metric[0].value == "2"
    assert len(app.dataframe[0].value) == 2


def test_invalid_config_is_actionable(monkeypatch, tmp_path):
    config_path = tmp_path / "trails.json"
    config_path.write_text('{"sources": [], "areas": []}')
    app = start(monkeypatch, config_path, tmp_path)
    assert any("Cannot load configuration" in message.value for message in app.error)
    assert not app.metric
