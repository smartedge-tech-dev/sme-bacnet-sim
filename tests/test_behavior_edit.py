"""Behavior editor API (sme-sim-common routes, BACnet apply hook): GET /api/behaviors and
PUT /api/devices/{id}/points/{key}/behavior (0.6 alias: .../objects/{key}/behavior)."""

import shutil
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from sme_sim_common.behaviors import BEHAVIOR_SCHEMA

from sme_bacnet_sim.behaviors import BEHAVIORS
from sme_bacnet_sim.config import load_file
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.templates import expand_device
from sme_bacnet_sim.web import create_app

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "configs" / "demo-building.yaml"


@contextmanager
def _client(tmp_path):
    path = tmp_path / "site.yaml"
    shutil.copyfile(DEMO, path)
    engine = Engine(load_file(path), config_path=str(path), config_text=path.read_text(encoding="utf-8"))
    with TestClient(create_app(engine, manage_engine=False)) as client:
        client.portal.call(engine.start)
        try:
            yield engine, client, path
        finally:
            client.portal.call(engine.stop)


def _behavior_point(engine, device_id=1006):
    """A template object of the device that has a behavior."""
    return next(p for p in engine.devices[device_id].points if p.cfg.behavior)


def _saved_behavior(path, device_id, name):
    dev = next(d for d in load_file(path).devices if d.device_id == device_id)
    return next(o for o in expand_device(dev) if o.name == name).behavior


def test_schema_covers_every_behavior_type():
    assert {s["type"] for s in BEHAVIOR_SCHEMA} == set(BEHAVIORS)


def test_get_schema(tmp_path):
    with _client(tmp_path) as (_, client, _p):
        r = client.get("/api/behaviors")
        assert r.status_code == 200 and r.json()["editable"] is True
        assert {s["type"] for s in r.json()["types"]} == set(BEHAVIORS)


def test_set_behavior_applies_marks_dirty_and_saves(tmp_path):
    with _client(tmp_path) as (engine, client, path):
        p = _behavior_point(engine)
        url = f"/api/devices/1006/points/{p.key}/behavior"
        r = client.put(url, json={"behavior": {"type": "sine", "min": 10, "max": 20, "period": 30, "noise": ""}})
        assert r.status_code == 200, r.text
        assert r.json()["behavior"] == {"type": "sine", "min": 10, "max": 20, "period": 30}  # "" dropped
        assert type(p.behavior).__name__ == "Sine"
        assert client.get("/api/state").json()["dirty"]
        assert client.post("/api/config/save").status_code == 200
        assert not engine.dirty
        assert _saved_behavior(path, 1006, p.cfg.name)["type"] == "sine"


def test_remove_behavior_on_template_object_persists(tmp_path):
    with _client(tmp_path) as (engine, client, path):
        p = _behavior_point(engine)
        r = client.put(f"/api/devices/1006/points/{p.key}/behavior", json={"behavior": None})
        assert r.status_code == 200, r.text
        assert p.behavior is None and p.cfg.behavior == {"type": "none"}
        client.post("/api/config/save")
        assert _saved_behavior(path, 1006, p.cfg.name) == {"type": "none"}  # template behavior does not come back


def test_yaml_mode(tmp_path):
    with _client(tmp_path) as (engine, client, _p):
        p = _behavior_point(engine)
        r = client.put(f"/api/devices/1006/points/{p.key}/behavior",
                       json={"yaml": 'type: ramp\ntarget: "50"\nrate: 2\n'})
        assert r.status_code == 200, r.text
        assert type(p.behavior).__name__ == "Ramp"
        assert client.put(f"/api/devices/1006/points/{p.key}/behavior", json={"yaml": "type: [x"}).status_code == 400


def test_invalid_behavior_changes_nothing(tmp_path):
    with _client(tmp_path) as (engine, client, _p):
        p = _behavior_point(engine)
        before, spec = p.behavior, dict(p.cfg.behavior)
        url = f"/api/devices/1006/points/{p.key}/behavior"
        for body in ({"behavior": {"type": "nope"}}, {"behavior": {"type": "ramp"}},
                     {"behavior": {"type": "expr", "expr": "1 +"}}):  # no "type" = no behavior (common)
            assert client.put(url, json=body).status_code == 400, body
        assert p.behavior is before and p.cfg.behavior == spec
        assert not client.get("/api/state").json()["dirty"]
        assert client.put("/api/devices/1006/points/analog-value:999/behavior",
                          json={"behavior": None}).status_code == 404


def test_stateful_behavior_continues_from_current_value(tmp_path):
    """Switching behavior leaves the present value alone; a stateful type (ramp) continues from it."""
    with _client(tmp_path) as (engine, client, _p):
        p = _behavior_point(engine)
        client.put(f"/api/devices/1006/points/{p.key}/behavior",
                   json={"behavior": {"type": "ramp", "target": "100", "rate": 1}})
        assert p.behavior.step({"t": 0}, 42.0, 1.0) == 43.0


def test_deprecated_objects_path_still_works(tmp_path):
    with _client(tmp_path) as (engine, client, _p):
        p = _behavior_point(engine)
        r = client.put(f"/api/devices/1006/objects/{p.key}/behavior", json={"yaml": "type: random\nmin: 1\nmax: 2"})
        assert r.status_code == 200, r.text
        assert r.json()["behavior"]["type"] == "random" and type(p.behavior).__name__ == "Random"
        assert client.put(f"/api/devices/1006/objects/{p.key}/behavior",
                          json={"behavior": {"type": "nope"}}).status_code == 400
