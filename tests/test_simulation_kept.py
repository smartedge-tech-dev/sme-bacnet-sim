"""sme-sim-common #17: pause / time_scale survive device delete / duplicate / undo (fixed in common 1.4.1)."""

from contextlib import contextmanager
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from sme_bacnet_sim.config import load_file
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.web import create_app

DEMO = Path(__file__).resolve().parents[1] / "configs" / "demo-building.yaml"


@contextmanager
def _client(tmp_path, keep_simulation_block):
    data = yaml.safe_load(DEMO.read_text(encoding="utf-8"))
    if not keep_simulation_block:
        data.pop("simulation")
    path = tmp_path / "site.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    engine = Engine(load_file(path), config_path=str(path), config_text=path.read_text(encoding="utf-8"))
    with TestClient(create_app(engine, manage_engine=False)) as client:
        client.portal.call(engine.start)
        try:
            yield engine, client
        finally:
            client.portal.call(engine.stop)


@pytest.mark.parametrize("keep", [False, True], ids=["no-simulation-block", "simulation-block"])
def test_device_actions_keep_pause_and_time_scale(tmp_path, keep):
    with _client(tmp_path, keep) as (engine, client):
        r = client.post("/api/simulation", json={"running": False, "time_scale": 5})
        assert r.status_code == 200, r.text

        def paused():
            assert (engine.running, engine.time_scale) == (False, 5.0)

        paused()
        first, second = list(engine.devices)[:2]
        r = client.delete(f"/api/devices/{second}")
        assert r.status_code == 200, r.text
        paused()
        assert client.post(f"/api/undo/{r.json()['undo']}").status_code == 200
        paused()
        assert second in engine.devices
        r = client.post(f"/api/devices/{first}/duplicate", json={})
        assert r.status_code == 200, r.text
        paused()
