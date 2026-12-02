"""Bulk point actions (POST /api/devices/{id}/objects/bulk) and undo of deletions (POST /api/undo/{token})."""

import shutil
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from sme_bacnet_sim.config import BINARY_TYPES, load_file
from sme_bacnet_sim.engine import Engine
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
            yield engine, client
        finally:
            client.portal.call(engine.stop)


def _pick(engine, pred):
    for d, rt in engine.devices.items():
        for p in rt.points:
            if pred(p):
                return d, p
    raise AssertionError("no such point in the demo config")


def _unreferenced(engine, d, p):
    rt = engine.devices[d]
    return (p.cfg.type != "loop" and not any(tl.target is p for tl in rt.trendlogs)
            and not any(p in sc.targets for r in engine.devices.values() for sc in r.schedules)
            and not any(p in c.refs for c in rt.controls) and not any(e.target is p for e in rt.ees))


def test_bulk_write_skips_incompatible_points(tmp_path):
    with _client(tmp_path) as (engine, client):
        d, binp = _pick(engine, lambda p: p.cfg.type in BINARY_TYPES and p.commandable)
        rt = engine.devices[d]
        analog = next((p for p in rt.points if p.cfg.type == "analog-value" and p.commandable), None)
        keys = [binp.key] + ([analog.key] if analog else []) + ["trend-log:999"]
        r = client.post(f"/api/devices/{d}/objects/bulk", json={"action": "write", "keys": keys, "value": 21.5,
                                                                "priority": 8})
        assert r.status_code == 200, r.text
        body = r.json()
        skipped = {s["key"] for s in body["skipped"]}
        assert binp.key in skipped and "trend-log:999" in skipped
        if analog:
            assert body["done"] == [analog.key]
            assert float(analog.obj.presentValue) == 21.5


def test_bulk_oos_and_relinquish(tmp_path):
    with _client(tmp_path) as (engine, client):
        d, cmd = _pick(engine, lambda p: p.commandable)
        noncmd = next((p for p in engine.devices[d].points if not p.commandable), None)
        keys = [cmd.key] + ([noncmd.key] if noncmd else [])
        r = client.post(f"/api/devices/{d}/objects/bulk", json={"action": "oos", "keys": keys, "out_of_service": True})
        assert r.json()["done"] == keys
        assert all(engine.devices[d].by_key[k].obj.outOfService for k in keys)
        r = client.post(f"/api/devices/{d}/objects/bulk", json={"action": "relinquish", "keys": keys, "priority": 8})
        assert r.json()["done"] == [cmd.key]
        assert [s["key"] for s in r.json()["skipped"]] == ([noncmd.key] if noncmd else [])
        assert client.post(f"/api/devices/{d}/objects/bulk", json={"action": "oos", "keys": keys}).status_code == 400


def test_bulk_delete_and_undo_restores_config_and_values(tmp_path):
    with _client(tmp_path) as (engine, client):
        d, p = _pick(engine, lambda p: p.commandable and p.cfg.type not in BINARY_TYPES
                     and _unreferenced(engine, p.device_id, p))
        client.post(f"/api/devices/{d}/objects/{p.key}/write", json={"value": 3, "priority": 5})
        key, name = p.key, p.cfg.name
        r = client.post(f"/api/devices/{d}/objects/bulk", json={"action": "delete", "keys": [key]})
        body = r.json()
        assert body["done"] == [key] and body["undo"]
        assert key not in engine.devices[d].by_key
        assert client.get("/api/state").json()["dirty"]
        r = client.post(f"/api/undo/{body['undo']}")
        assert r.status_code == 200, r.text
        assert r.json()["restored"] == [name]
        q = engine.devices[d].by_key[key]
        assert float(q.obj.presentValue) == 3.0
        assert q.obj.currentCommandPriority.unsigned == 5
        assert client.post(f"/api/undo/{body['undo']}").status_code == 404  # one shot


def test_bulk_delete_refuses_referenced_points(tmp_path):
    with _client(tmp_path) as (engine, client):
        d, p = _pick(engine, lambda p: not _unreferenced(engine, p.device_id, p))
        r = client.post(f"/api/devices/{d}/objects/bulk", json={"action": "delete", "keys": [p.key]})
        assert r.json()["done"] == [] and r.json()["undo"] is None
        assert p.key in engine.devices[d].by_key


def test_device_delete_undo_restores_values(tmp_path):
    """sme-sim-common's device delete undo with the BACnet capture / restore hooks: the values come back."""
    with _client(tmp_path) as (engine, client):
        d, p = _pick(engine, lambda p: not p.commandable and p.cfg.type in ("analog-input", "analog-value"))
        client.post(f"/api/devices/{d}/objects/{p.key}/oos", json={"out_of_service": True})
        client.post(f"/api/devices/{d}/objects/{p.key}/write", json={"value": 42})
        n = len(engine.config.devices)
        r = client.delete(f"/api/devices/{d}")
        assert r.status_code == 200 and r.json()["undo"]
        r = client.post(f"/api/undo/{r.json()['undo']}")
        assert r.json() == {"ok": True, "runtime_restored": True}
        assert len(engine.config.devices) == n
        q = engine.devices[d].by_key[p.key]
        assert q.obj.outOfService and float(q.obj.presentValue) == 42.0


def test_device_delete_undo_id_taken_is_a_conflict(tmp_path):
    with _client(tmp_path) as (engine, client):
        d = engine.config.devices[0].device_id
        token = client.delete(f"/api/devices/{d}").json()["undo"]
        assert client.post("/api/devices", json={"device_id": d, "name": "Other", "template": "custom"}).status_code == 200
        assert client.post(f"/api/undo/{token}").status_code == 409
        assert client.delete("/api/devices/4194001").status_code == 404


def test_import_answers_an_undo_token(tmp_path):
    with _client(tmp_path) as (engine, client):
        before = engine.config_text
        text = before.replace("devices:", "# imported\ndevices:", 1)
        r = client.post("/api/config/import", files={"file": ("x.yaml", text.encode(), "application/x-yaml")})
        assert r.status_code == 200 and r.json()["undo"], r.text
        assert engine.config_text == text
        assert client.post(f"/api/undo/{r.json()['undo']}").status_code == 200
        assert engine.config_text == before
