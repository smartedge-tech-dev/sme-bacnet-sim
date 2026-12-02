"""A BACnet/IP UDP port held by another program (#55): start fails with ip:port and the reason, a rebind to it
(PUT /api/network, PUT /api/config) is a 400 that keeps the running binding, the config and the file.

Uses BACnet ports 47952-47954 and virtual network 252 so it does not clash with a running simulator or other tests.
"""

import asyncio
import os
import socket
import time
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from sme_bacnet_sim import __main__ as cli
from sme_bacnet_sim import netsettings
from sme_bacnet_sim.config import load_file, parse_text
from sme_bacnet_sim.engine import Engine, detect_ip
from sme_bacnet_sim.web import create_app

CONFIG = """\
# port busy test
network:
  ip: auto
  port: 47952           # running port
  virtual_network: 252
  router: {device_id: 4194252}
simulation: {tick_seconds: 0.1}
devices:
  - {device_id: 2521, name: AC-1, template: split_ac}
"""


def _ip() -> str:
    return detect_ip().split("/")[0]


@contextmanager
def _blocked(port: int, reuse_port: bool = False):
    """Hold the UDP port; ``reuse_port`` sets SO_REUSEPORT like bacpypes3 off Windows (another simulator)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if reuse_port:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    s.bind((_ip(), port))
    try:
        yield
    finally:
        s.close()


def _held(port: int) -> bool:
    """A plain bind (no SO_REUSEADDR / SO_REUSEPORT) fails while any socket holds the port."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind((_ip(), port))
    except OSError:
        return True
    finally:
        s.close()
    return False


def test_start_on_busy_port_fails():
    async def run():
        engine = Engine(parse_text(CONFIG.replace("47952", "47954")))
        with pytest.raises(ValueError, match=rf"UDP {_ip()}:47954 is in use"):
            await engine.start()
        assert engine.router_app is None
    with _blocked(47954):
        asyncio.run(run())


def test_start_port_taken_after_the_probe_fails(monkeypatch):
    """The probe passed but the bind does not: the first bind result is waited for and the retry is cancelled."""
    async def run():
        engine = Engine(parse_text(CONFIG.replace("47952", "47954")))
        with pytest.raises(ValueError, match=rf"UDP {_ip()}:47954 is in use"):
            await engine.start()
        assert engine.router_app is None
    monkeypatch.setattr(netsettings, "check_port_free", lambda ip, port: None)
    with _blocked(47954):
        asyncio.run(run())
    monkeypatch.undo()
    time.sleep(1.5)  # bacpypes3 retries a failed bind every second
    assert not _held(47954)  # no bind retry left behind


def test_cli_exits_on_busy_port(tmp_path, capsys):
    path = tmp_path / "sim.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    with _blocked(47954):
        assert cli.main(["-c", str(path), "--bacnet-port", "47954"]) == 1
    err = capsys.readouterr().err
    assert f"BACnet port error: network.port: UDP {_ip()}:47954 is in use" in err


@pytest.mark.parametrize("probe", [True, False], ids=["probe", "taken-after-probe"])
def test_rebind_to_busy_port_is_400(tmp_path, monkeypatch, probe):
    path = tmp_path / "sim.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    engine = Engine(load_file(path), config_path=str(path), config_text=CONFIG)
    with TestClient(create_app(engine)) as client:
        assert engine.bind_address.endswith(":47952") and _held(47952)
        dirty, text = engine.dirty, engine.config_text
        if not probe:
            monkeypatch.setattr(netsettings, "check_port_free", lambda ip, port: None)
        with _blocked(47953):
            net = {**engine.config.network.model_dump(exclude_none=True), "port": 47953}
            r = client.put("/api/network", json=net)
            assert r.status_code == 400 and f"{_ip()}:47953 is in use" in r.json()["detail"]
            r = client.put("/api/config", content=CONFIG.replace("47952", "47953"),
                           headers={"Content-Type": "text/plain"})
            assert r.status_code == 400 and f"{_ip()}:47953 is in use" in r.text
        monkeypatch.undo()
        assert engine.bind_address.endswith(":47952") and engine.config.network.port == 47952
        assert _held(47952) and engine.router_app is not None  # the old binding is (back) in place
        assert engine.dirty == dirty and engine.config_text == text
        assert path.read_text(encoding="utf-8") == CONFIG
        time.sleep(1.5)  # bacpypes3 retries a failed bind every second
        assert not _held(47953)  # no bind retry left behind on the busy port


REUSE_PORT = pytest.mark.skipif(not hasattr(socket, "SO_REUSEPORT") or os.name == "nt",
                                reason="SO_REUSEPORT port sharing is a Linux / macOS behavior")


@REUSE_PORT
def test_start_on_port_shared_with_reuse_port_fails():
    """Another program that bound with SO_REUSEPORT (as bacpypes3 does) would share the port with ours: an error."""
    async def run():
        engine = Engine(parse_text(CONFIG.replace("47952", "47954")))
        with pytest.raises(ValueError, match=rf"UDP {_ip()}:47954 is in use"):
            await engine.start()
        assert engine.router_app is None
    with _blocked(47954, reuse_port=True):
        asyncio.run(run())


@REUSE_PORT
def test_rebind_to_port_shared_with_reuse_port_is_400(tmp_path):
    path = tmp_path / "sim.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    engine = Engine(load_file(path), config_path=str(path), config_text=CONFIG)
    with TestClient(create_app(engine)) as client:
        with _blocked(47953, reuse_port=True):
            r = client.put("/api/network", json={**engine.config.network.model_dump(exclude_none=True), "port": 47953})
            assert r.status_code == 400 and f"{_ip()}:47953 is in use" in r.json()["detail"]
            r = client.put("/api/config", content=CONFIG.replace("47952", "47953"),
                           headers={"Content-Type": "text/plain"})
            assert r.status_code == 400 and f"{_ip()}:47953 is in use" in r.text
        assert engine.bind_address.endswith(":47952") and engine.router_app is not None
        assert path.read_text(encoding="utf-8") == CONFIG


def test_rebind_keeps_own_port(tmp_path):
    """Our own socket is not probed: the same port on the same address, and back to the previous port, rebind."""
    path = tmp_path / "sim.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    engine = Engine(load_file(path), config_path=str(path), config_text=CONFIG)
    with TestClient(create_app(engine)) as client:
        net = engine.config.network.model_dump(exclude_none=True)
        assert client.put("/api/network", json={**net, "ip": _ip()}).status_code == 200  # auto -> same address
        assert client.put("/api/network", json={**net, "port": 47953}).status_code == 200
        assert client.put("/api/network", json={**net, "port": 47952}).status_code == 200  # back to the old port
        assert engine.bind_address.endswith(":47952") and not _held(47953)
