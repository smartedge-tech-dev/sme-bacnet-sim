"""#45: a build error shows its device / object prefix once (sme-sim-common#58).
#46: a restored item of a .json config keeps its key order (sme-sim-common#57)."""

import json
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from sme_bacnet_sim.config import parse_text
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.web import create_app

YAML = """\
network:
  port: 47904
devices:
  - device_id: 1001
    name: D1
    objects:
      - {type: analog-value, instance: 2, name: AV2, value: 2.0}
"""
JSON = json.dumps({"network": {"port": 47905}, "devices": [
    {"name": "J1", "device_id": 1001, "description": "first"},
    {"name": "J2", "device_id": 1002, "description": "second"}]}, indent=2) + "\n"


@contextmanager
def _client(text, fmt=None):
    engine = Engine(parse_text(text, fmt), config_text=text)
    with TestClient(create_app(engine, manage_engine=False)) as client:
        client.portal.call(engine.start)
        try:
            yield engine, client
        finally:
            client.portal.call(engine.stop)


DEVICE_BAD = """device_id: 1001
name: D1
objects:
  - {type: analog-value, instance: 2, name: AV2, value: [oops]}
"""


def _check_once(r, what):
    assert r.status_code == 400, f"{what}: {r.text}"
    body = r.json()
    (d,) = body["error_details"]
    assert d["path"] == "devices[D1].objects[AV2]", what
    assert "D1/" not in d["message"] and "AV2:" not in d["message"], (what, d["message"])
    for line in body.get("errors") or [body.get("error") or ""]:  # the text lines too: prefix at most once
        assert "D1/AV2" not in line and line.count("AV2") <= 1, (what, line)


@pytest.mark.parametrize("path", ["device", "config", "import"])
def test_build_error_prefix_once(path):
    bad = YAML.replace("value: 2.0", "value: [oops]")
    with _client(YAML) as (engine, client):
        if path == "device":
            r = client.put("/api/devices/1001/config", content=DEVICE_BAD)
        elif path == "config":
            r = client.put("/api/config", content=bad)
        else:
            r = client.post("/api/config/import", files={"file": ("x.yaml", bad.encode())})
        _check_once(r, path)
        assert engine.config_text == YAML  # kept


def _undo_order(create: bool):
    with _client(JSON, "json") as (engine, client):
        token = client.delete("/api/devices/1001").json()["undo"]
        if create:
            assert client.post("/api/devices", json={"name": "J3"}).status_code == 200
        assert client.post(f"/api/undo/{token}").status_code == 200
        return list(json.loads(engine.config_text)["devices"][0])


def test_json_delete_undo_keeps_key_order():
    assert _undo_order(False) == ["name", "device_id", "description"]


def test_json_delete_edit_undo_keeps_key_order():
    assert _undo_order(True) == ["name", "device_id", "description"]
