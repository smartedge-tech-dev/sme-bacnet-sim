"""Config text round-trip (#40, sme-sim-common 1.5 merge_yaml_text): regenerating ``config_text`` after a change
rewrites only the changed nodes, so comments and layout of the rest of the file survive."""

import difflib
import re
import shutil
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from sme_bacnet_sim.config import load_file, parse_text
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.web import create_app

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "configs" / "demo-building.yaml"
DEMO_TEXT = DEMO.read_text(encoding="utf-8")


def _engine(text: str) -> Engine:
    return Engine(parse_text(text), config_text=text)


def _comments(text: str):
    return [ln.split("#", 1)[1] for ln in text.splitlines() if "#" in ln]


def _changed(a: str, b: str):
    """The removed / added lines of a line diff."""
    return [ln for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


def _same(text: str, cfg) -> bool:
    return parse_text(text).model_dump() == cfg.model_dump()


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


def test_one_field_changes_one_line():
    engine = _engine(DEMO_TEXT)
    sp = next(o for d in engine.config.devices if d.device_id == 1003 for o in d.objects if o.name == "SetPoint")
    sp.value = 25.0
    engine.config_changed()
    assert _changed(DEMO_TEXT, engine.config_text) == ["-        value: 24.0", "+        value: 25.0"]
    assert _comments(engine.config_text) == _comments(DEMO_TEXT)
    assert _same(engine.config_text, engine.config) and engine.dirty


def test_pause_and_speed_stay_out_of_the_text():
    """running / time_scale changed at run time are not configuration (no ``running: false`` in the text)."""
    engine = _engine(DEMO_TEXT)
    engine.set_simulation(running=False, time_scale=60)
    engine.config_changed()
    assert engine.config_text == DEMO_TEXT and not engine.dirty
    assert not re.search(r"^\s*running:", engine.render_config_text(engine.config), re.M)


def test_delete_middle_device_and_undo_keep_comments(tmp_path):
    with _client(tmp_path) as (engine, client):
        r = client.delete("/api/devices/1004")
        assert r.status_code == 200, r.text
        text = engine.config_text
        assert "device_id: 1004" not in text and "PID loop" not in text and "maintenance log" not in text
        lines = text.splitlines()
        i1006, i1007 = lines.index("  - device_id: 1006"), lines.index("  - device_id: 1007")
        assert any("Algorithmic reporting" in ln for ln in lines[i1006:i1007])
        assert any("Life safety" in ln for ln in lines[i1006:i1007])
        assert lines[lines.index("  - device_id: 1100") - 1] == "  # A fully custom device: objects are declared one by one."
        # nothing but the AHU block went away
        assert all(ln.startswith("-") for ln in _changed(DEMO_TEXT, text))
        assert _same(text, engine.config)
        # undo brings the device back; the comments of every other device stay in place (the comments inside the
        # deleted block went with it: the undo re-adds the device from its config, not from the old text)
        r = client.post(f"/api/undo/{r.json()['undo']}")
        assert r.status_code == 200, r.text
        assert _comments(engine.config_text) == _comments(text)
        assert all(ln.startswith("+") for ln in _changed(text, engine.config_text))
        assert parse_text(engine.config_text).model_dump() == parse_text(DEMO_TEXT).model_dump()


def test_bulk_delete_undo_keeps_comments(tmp_path):
    with _client(tmp_path) as (engine, client):
        rt = engine.devices[1100]
        key = next(p.key for p in rt.points if p.cfg.name == "OperationMode")
        r = client.post("/api/devices/1100/objects/bulk", json={"action": "delete", "keys": [key]})
        assert r.json()["done"] == [key]
        assert "OperationMode" not in engine.config_text
        assert _comments(engine.config_text) == _comments(DEMO_TEXT)
        assert client.post(f"/api/undo/{r.json()['undo']}").status_code == 200
        assert _comments(engine.config_text) == _comments(DEMO_TEXT)
        assert parse_text(engine.config_text).model_dump() == parse_text(DEMO_TEXT).model_dump()


def test_template_override_stays_minimal(tmp_path):
    """A client write to a template object adds an override entry with only the changed field."""
    with _client(tmp_path) as (engine, client):
        rt = engine.devices[1002]  # split_ac, no objects in the file
        p = next(p for p in rt.points if p.cfg.name == "SetPoint")
        engine._persist(rt, p.cfg, description="kept by a client write")
        added = _changed(DEMO_TEXT, engine.config_text)
        assert all(ln.startswith("+") for ln in added) and len(added) <= 4, added
        body = "\n".join(added)
        assert "description: kept by a client write" in body and "name: SetPoint" in body
        assert "units" not in body and "commandable" not in body and "vendor_id" not in body
        assert _comments(engine.config_text) == _comments(DEMO_TEXT)
        assert _same(engine.config_text, engine.config)


SEMANTIC = """\
# semantic round-trip: YAML 1.1 booleans, schedule times, calendar dates
network: {ip: auto, port: 47921, virtual_network: 221, router: {device_id: 4194121}}
simulation: {tick_seconds: 0.5}
devices:
  - device_id: 2301
    name: Sem
    objects:
      # life safety: unquoted on / off are YAML booleans
      - {type: lsp, name: Smoke1, value: quiet}
      - {type: lsp, name: Smoke2, accepted_modes: [on, off]}
      - {type: lsz, name: Zone1, zone_members: [Smoke1]}
      - {type: bo, name: Light, value: 0, active_text: "ON", inactive_text: "OFF"}
      - {type: cal, name: Holidays, dates: [2026-12-02, {from: 2026-12-29, to: 2027-01-03}]}  # unquoted dates
      - type: sch
        name: Light_Sch
        default: "OFF"
        targets: [Light]
        weekly:
          weekdays: [{time: "08:30", value: "ON"}, {time: "18:00", value: "OFF"}]   # quoted times
        exceptions:
          - {calendar: Holidays, priority: 10, times: [{time: "00:00", value: "OFF"}]}
      - {type: av, name: Note, value: 1}
"""


def test_semantics_survive_save_and_reload():
    engine = _engine(SEMANTIC)
    before = parse_text(SEMANTIC).model_dump()
    note = next(o for o in engine.config.devices[0].objects if o.name == "Note")
    note.value = 2
    engine.config_changed()
    text = engine.config_text
    changed = _changed(SEMANTIC, text)
    assert "-      - {type: av, name: Note, value: 1}" in changed and "+      - {type: av, name: Note, value: 2}" in changed
    # besides Note only the unquoted on / off (booleans in the text, strings in the config) may be re-quoted
    assert all("Note" in ln or "accepted_modes" in ln for ln in changed), changed
    assert _comments(text) == _comments(SEMANTIC)
    after = parse_text(text).model_dump()
    before["devices"][0]["objects"][-1]["value"] = 2
    assert after == before
    assert "2026-12-29" in text and '"08:30"' in text
