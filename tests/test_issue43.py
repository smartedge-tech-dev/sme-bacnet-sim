"""sme-bacnet-sim#43: Excel round trip keeps the config clean, build errors are located, a .json config starts
with its own text, a new device does not take the id of a device whose delete can still be undone."""

import json
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from sme_bacnet_sim import __main__ as main
from sme_bacnet_sim.config import load_file
from sme_bacnet_sim.engine import Engine, locate_build_error
from sme_bacnet_sim.web import create_app

YAML = """\
# site comment
network:
  port: 47901
  router: {device_id: 4194000}
devices:
  # the first device
  - device_id: 1001
    name: D1
    objects:
      - {type: analog-value, instance: 1, name: AV1, value: 1.5}  # first point
      - type: analog-value
        instance: 2
        name: AV2
        value: 2.0
"""


@contextmanager
def _client(tmp_path, text=YAML, name="site.yaml"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    engine = Engine(load_file(path), config_path=str(path), config_text=text)
    with TestClient(create_app(engine, manage_engine=False)) as client:
        try:
            yield engine, client
        finally:
            client.portal.call(engine.stop)


def test_xlsx_export_import_unchanged_is_not_dirty(tmp_path):
    with _client(tmp_path) as (engine, client):
        assert client.post("/api/config/save").status_code == 200
        xlsx = client.get("/api/config/xlsx").content
        r = client.post("/api/config/import", files={"file": ("back.xlsx", xlsx)})
        assert r.status_code == 200, r.text
        assert engine.config_text == YAML
        assert client.get("/api/state").json()["dirty"] is False


DEVICE_BAD = """\
device_id: 1001
name: D1
objects:
  - {type: analog-value, instance: 1, name: AV1, value: 1.5}
  - type: analog-value
    instance: 2
    name: AV2
    value: [oops]
"""


def test_build_error_of_device_put_and_import_is_located(tmp_path):
    with _client(tmp_path) as (engine, client):
        r = client.put("/api/devices/1001/config", content=DEVICE_BAD)
        assert r.status_code == 400, r.text
        (d,) = r.json()["error_details"]
        assert d["path"] == "devices[D1].objects[AV2]" and d["line"] == 5
        bad = YAML.replace("value: 2.0", "value: [oops]")
        r = client.post("/api/config/import", files={"file": ("x.yaml", bad.encode())})
        assert r.status_code == 400, r.text
        (d,) = r.json()["error_details"]
        assert d["path"] == "devices[D1].objects[AV2]" and d["line"] == 11
        assert engine.config_text == YAML  # kept


@pytest.mark.xfail(strict=True, reason="sme-sim-common#53: PUT /api/config does not locate reload errors")
def test_build_error_has_path_and_line(tmp_path):
    with _client(tmp_path) as (engine, client):
        bad = YAML.replace("value: 2.0", "value: [oops]")
        r = client.put("/api/config", content=bad)
        assert r.status_code == 400, r.text
        body = r.json()
        (d,) = body["error_details"]
        assert d["path"] == "devices[D1].objects[AV2]" and d["line"] == 11
        assert "line 11" in body["errors"][0]
        assert engine.config_text == YAML  # kept


def test_locate_build_error():
    data = {"devices": [{"name": "D1", "objects": [{"name": "AV1"}]}, {"name": "D1x"}]}
    assert locate_build_error("D1/AV1: bad", data) == ("devices", 0, "objects", 0)
    assert locate_build_error("D1/T5: from a template", data) == ("devices", 0)
    assert locate_build_error("D1x: bad", data) == ("devices", 1)
    assert locate_build_error("something else", data) == ()


def test_json_config_starts_with_its_text(tmp_path, monkeypatch):
    text = json.dumps({"network": {"port": 47902}, "devices": [{"device_id": 1001, "name": "J1"}]}, indent=4) + "\n"
    path = tmp_path / "site.json"
    path.write_text(text, encoding="utf-8")
    seen = {}
    monkeypatch.setattr(main, "run_web", lambda app, args, name: seen.setdefault("engine", app.state.engine))
    assert main.main(["-c", str(path)]) == 0
    engine = seen["engine"]
    assert engine.config_text == text and not engine.dirty
    engine.config.devices[0].location = "Room 1"
    engine.config_changed()
    assert json.loads(engine.config_text)["devices"][0]["location"] == "Room 1"  # still JSON


def test_new_device_skips_id_deleted_within_undo(tmp_path):
    with _client(tmp_path) as (engine, client):
        r = client.delete("/api/devices/1001")
        assert r.status_code == 200, r.text
        token = r.json()["undo"]
        r = client.post("/api/devices", json={"name": "New"})
        assert r.status_code == 200, r.text
        assert all(d.device_id != 1001 for d in engine.config.devices if d.name == "New")
        r = client.post(f"/api/undo/{token}")
        assert r.status_code == 200, r.text
        assert {d.name for d in engine.config.devices} == {"D1", "New"}


def test_user_data_dir_without_home_is_oserror(monkeypatch):
    def no_home():
        raise RuntimeError("Could not determine home directory.")
    monkeypatch.setattr(main.Path, "home", staticmethod(no_home))
    with pytest.raises(OSError):
        main.user_data_dir()
