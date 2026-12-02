"""Command line network overrides (--ip, --bacnet-port, --foreign-bbmd / --foreign-ttl) are run-time only (#51):
the config text keeps the file's text, the config is not unsaved, and Save keeps the comments and the file's own
network values. Uses BACnet ports 47944-47946 and virtual network 241."""

import asyncio
import difflib
import sys

import sme_bacnet_sim.__main__ as cli
from sme_bacnet_sim.config import load_file, parse_text
from sme_bacnet_sim.engine import detect_ip
from sme_bacnet_sim.netsettings import apply_network

CONFIG = """\
# header comment
network:
  ip: auto              # pick the NIC
  port: 47944           # file port
  virtual_network: 241
  router: {device_id: 4194241}

# simulation section
simulation: {tick_seconds: 0.1}   # fast
devices:
  - device_id: 2411     # the only device
    name: AC-1
    template: split_ac
    objects:            # overrides
      - name: SetPoint
        type: av
        value: 24.0     # comfort
        commandable: true
"""


def _changed(a: str, b: str):
    return [d for d in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
            if d[:1] in "+-" and not d.startswith(("+++", "---"))]


def _start(tmp_path, monkeypatch, *argv):
    path = tmp_path / "sim.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    seen = {}
    monkeypatch.setattr(cli, "create_app", lambda engine: engine)
    monkeypatch.setattr(cli, "run_web", lambda app, args, name: seen.setdefault("engine", app))
    monkeypatch.setattr(cli, "print_banner", lambda: None)
    monkeypatch.setattr(sys, "argv", ["sme-bacnet-sim"])
    assert cli.main(["-c", str(path), *argv]) == 0
    return path, seen["engine"]


def test_override_is_not_dirty_and_save_keeps_file(tmp_path, monkeypatch):
    path, engine = _start(tmp_path, monkeypatch, "--bacnet-port", "47945", "--foreign-bbmd", "192.0.2.1")
    assert engine.config.network.port == 47945 and engine.config.network.foreign_device.bbmd == "192.0.2.1:47808"
    assert engine.cli_network == {"port": 47945, "foreign_device": {"bbmd": "192.0.2.1:47808", "ttl": 300}}
    assert engine.config_text == CONFIG and not engine.dirty

    engine.config.devices[0].objects[0].value = 25.0  # change one object
    engine.config_changed()
    assert engine.dirty
    assert _changed(CONFIG, engine.config_text) == ["-        value: 24.0     # comfort",
                                                    "+        value: 25.0     # comfort"]
    assert engine.config.network.port == 47945  # the override still runs


def test_override_of_a_key_missing_in_the_file(tmp_path, monkeypatch):
    path, engine = _start(tmp_path, monkeypatch, "--ip", "127.0.0.1/8")
    engine.config.devices[0].objects[0].value = 26.0
    engine.config_changed()
    assert "ip: auto              # pick the NIC" in engine.config_text
    assert load_file(path).network.ip == "auto" and parse_text(engine.config_text).network.ip == "auto"


def test_reload_from_text_keeps_override(tmp_path, monkeypatch):
    path, engine = _start(tmp_path, monkeypatch, "--bacnet-port", "47945")

    async def run():
        await engine.start()
        try:
            text = CONFIG.replace("value: 24.0", "value: 23.0")
            await engine.reload(parse_text(text), text)  # PUT /api/config
            assert engine.bind_address.endswith(":47945") and engine.config_text == text
        finally:
            await engine.stop()
    asyncio.run(run())


def test_network_dialog_after_override(tmp_path, monkeypatch):
    """#51 x #52: the dialog shows and saves the running settings; they replace the override, only the changed
    network lines of the file differ and the config is not unsaved."""
    path, engine = _start(tmp_path, monkeypatch, "--bacnet-port", "47945")

    async def run():
        await engine.start()
        try:
            data = {**engine.config.network.model_dump(exclude_none=True), "port": 47946}
            res = await apply_network(engine, data)
            assert res["saved"] == str(path) and engine.bind_address.endswith(":47946")
            assert engine.cli_network == {} and not engine.dirty
            saved = path.read_text(encoding="utf-8")
            assert _changed(CONFIG, saved) == ["-  port: 47944           # file port",
                                               "+  port: 47946           # file port"]
            assert engine.config_text == saved
        finally:
            await engine.stop()
    detect_ip()
    asyncio.run(run())
