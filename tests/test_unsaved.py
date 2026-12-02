"""Unsaved-changes flag (``dirty`` in the snapshot): set by configuration changes, cleared by Save."""

import shutil
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from sme_bacnet_sim.config import load_file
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
        try:
            yield engine, client, path
        finally:
            client.portal.call(engine.stop)


def _dirty(client) -> bool:
    return client.get("/api/state").json()["dirty"]


def test_fresh_engine_is_clean():
    engine = Engine(load_file(DEMO), config_path=str(DEMO), config_text=DEMO.read_text(encoding="utf-8"))
    assert not engine.dirty and engine.snapshot()["dirty"] is False
    engine.mark_dirty()  # command line overrides
    assert engine.dirty


def test_config_change_sets_dirty_and_save_clears_it(tmp_path):
    with _client(tmp_path) as (engine, client, path):
        original = path.read_text(encoding="utf-8")
        assert not _dirty(client)
        # the same text again: nothing to save
        assert client.put("/api/config", content=original).status_code == 200
        assert not _dirty(client)

        r = client.post("/api/devices", json={"name": "Unsaved-Dev"})
        assert r.status_code == 200, r.text
        assert _dirty(client) and path.read_text(encoding="utf-8") == original

        q = engine.subscribe()
        assert client.post("/api/config/save").status_code == 200
        assert not _dirty(client) and "Unsaved-Dev" in path.read_text(encoding="utf-8")
        msgs = []
        while not q.empty():
            msgs.append(q.get_nowait())
        assert {"type": "dirty", "dirty": False} in msgs


def test_failed_save_keeps_dirty(tmp_path):
    with _client(tmp_path) as (engine, client, path):
        assert client.post("/api/devices", json={"name": "X"}).status_code == 200
        path.unlink()
        path.mkdir()  # the config path is a directory now: the write fails
        assert client.post("/api/config/save").status_code == 400
        assert _dirty(client)


def test_runtime_values_do_not_set_dirty(tmp_path):
    with _client(tmp_path) as (engine, client, path):
        assert client.post("/api/devices", json={"name": "Y"}).status_code == 200  # binds the devices
        assert client.post("/api/config/save").status_code == 200
        dev, p = next((d, p) for d in engine.devices.values() for p in d.points
                      if p.commandable and p.cfg.type.startswith("analog"))
        r = client.put(f"/api/devices/{dev.cfg.device_id}/objects/{p.key}/properties/present-value",
                       json={"value": 42.0, "priority": 8})
        assert r.status_code == 200, r.text
        assert not _dirty(client)


def test_change_kept_in_the_config_sets_dirty(tmp_path):
    """Client writes kept in the config (schedule content, calendar dates, recipient lists) re-dump the config
    text, so Save writes them and the config is dirty."""
    with _client(tmp_path) as (engine, client, path):
        assert client.post("/api/devices", json={"name": "Z"}).status_code == 200
        assert client.post("/api/config/save").status_code == 200
        rt = next(iter(engine.devices.values()))
        p = rt.points[0]
        engine._persist(rt, p.cfg, description="kept by a client write")
        assert _dirty(client) and "kept by a client write" in client.get("/api/config").text


def test_save_keeps_crlf_and_bom(tmp_path):
    """sme-sim-common 1.5.1: a CRLF config file with a UTF-8 BOM stays CRLF / BOM when the UI changes one value and
    saves, and only that line differs."""
    path = tmp_path / "site.yaml"
    original = b"\xef\xbb\xbf" + DEMO.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    path.write_bytes(original)
    # read like __main__ (utf-8-sig: the BOM is not part of the config text)
    engine = Engine(load_file(path), config_path=str(path), config_text=path.read_text(encoding="utf-8-sig"))
    with TestClient(create_app(engine, manage_engine=False)) as client:
        client.portal.call(engine.start)
        try:
            p = next(p for p in engine.devices[1100].points if p.cfg.name == "Speed")
            r = client.put(f"/api/devices/1100/points/{p.key}/behavior",
                           json={"behavior": {"type": "follow", "target": "PumpStatus * SpeedCmd", "tau": 9,
                                              "noise": 0.2}})
            assert r.status_code == 200, r.text
            assert client.post("/api/config/save").status_code == 200
        finally:
            client.portal.call(engine.stop)
    saved = path.read_bytes()
    assert saved.startswith(b"\xef\xbb\xbf") and not saved.startswith(b"\xef\xbb\xbf" * 2)
    assert saved.count(b"\n") == saved.count(b"\r\n") == original.count(b"\r\n")
    old, new = original.split(b"\r\n"), saved.split(b"\r\n")
    diff = [(a, b) for a, b in zip(old, new) if a != b]
    assert len(diff) == 1 and b"tau: 9" in diff[0][1], diff
