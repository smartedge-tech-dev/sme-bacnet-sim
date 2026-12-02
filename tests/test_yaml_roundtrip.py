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
        # undo with nothing changed since: the text from before the delete comes back byte for byte, comments of
        # the deleted device included (sme-sim-common 2.0, #28), and the config is not dirty
        r = client.post(f"/api/undo/{r.json()['undo']}")
        assert r.status_code == 200, r.text
        assert engine.config_text == DEMO_TEXT and not engine.dirty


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


# ---- #42: protocol-side create / delete, runtime persistence, bulk delete undo, donor


def test_protocol_create_then_delete_gives_back_the_text(tmp_path):
    with _client(tmp_path) as (engine, client):
        client.portal.call(engine.create_object, 1100, "analog-value", None, [], "test")
        added = _changed(DEMO_TEXT, engine.config_text)
        assert added and all(ln.startswith("+") for ln in added) and len(added) == 3, added
        assert _comments(engine.config_text) == _comments(DEMO_TEXT) and engine.dirty
        p = engine.devices[1100].points[-1]
        client.portal.call(engine.delete_object, 1100, p.obj.objectIdentifier, "test")
        assert engine.config_text == DEMO_TEXT and not engine.dirty


def test_behavior_edit_changes_one_line(tmp_path):
    with _client(tmp_path) as (engine, client):
        p = next(p for p in engine.devices[1100].points if p.cfg.name == "Speed")
        engine.set_behavior(1100, p.key, {"type": "follow", "target": "PumpStatus * SpeedCmd", "tau": 9, "noise": 0.2})
        diff = _changed(DEMO_TEXT, engine.config_text)
        assert len(diff) == 2 and "tau: 9" in diff[1], diff
        assert _comments(engine.config_text) == _comments(DEMO_TEXT)


def test_bulk_delete_undo_restores_the_text(tmp_path):
    """Nothing changed since the delete: the undo gives back the text byte for byte and the config is not dirty."""
    with _client(tmp_path) as (engine, client):
        keys = [p.key for p in engine.devices[1100].points if p.cfg.name in ("OperationMode", "SpeedCmd")]
        r = client.post("/api/devices/1100/objects/bulk", json={"action": "delete", "keys": keys}).json()
        assert sorted(r["done"]) == sorted(keys)
        assert all(ln.startswith("-") for ln in _changed(DEMO_TEXT, engine.config_text))
        assert client.post(f"/api/undo/{r['undo']}").status_code == 200
        assert engine.config_text == DEMO_TEXT and not engine.dirty


def test_bulk_delete_edit_undo_copies_the_old_lines(tmp_path):
    """Other edits since the delete: they are kept and the objects come back as written (flow style, type alias)."""
    with _client(tmp_path) as (engine, client):
        key = next(p.key for p in engine.devices[1100].points if p.cfg.name == "OperationMode")
        r = client.post("/api/devices/1100/objects/bulk", json={"action": "delete", "keys": [key]}).json()
        sp = next(p for p in engine.devices[1100].points if p.cfg.name == "Speed")
        engine.set_behavior(1100, sp.key, {"type": "follow", "target": "PumpStatus * SpeedCmd", "tau": 7,
                                           "noise": 0.2})
        assert client.post(f"/api/undo/{r['undo']}").status_code == 200
        diff = _changed(DEMO_TEXT, engine.config_text)
        assert len(diff) == 2 and "tau: 7" in diff[1], diff
        assert _same(engine.config_text, engine.config)


def test_device_delete_edit_undo_restores_the_block(tmp_path):
    """sme-sim-common#52: another device changed since the delete; the deleted device comes back as written,
    its comment lines and the blank line above included, and only the other edit differs."""
    with _client(tmp_path) as (engine, client):
        r = client.delete("/api/devices/1004").json()
        sp = next(p for p in engine.devices[1100].points if p.cfg.name == "Speed")
        engine.set_behavior(1100, sp.key, {"type": "follow", "target": "PumpStatus * SpeedCmd", "tau": 7,
                                           "noise": 0.2})
        assert client.post(f"/api/undo/{r['undo']}").status_code == 200
        diff = _changed(DEMO_TEXT, engine.config_text)
        assert len(diff) == 2 and "tau: 7" in diff[1], diff
        assert _comments(engine.config_text) == _comments(DEMO_TEXT)
        assert _same(engine.config_text, engine.config)


def test_render_config_text_takes_a_donor():
    """sme-sim-common#28: a list item that comes back is copied from the donor text with its comment lines."""
    import yaml
    engine = _engine(DEMO_TEXT)
    raw = yaml.safe_load(DEMO_TEXT)  # the data as written (the validated form does not equal the old lines)
    gone = {**raw, "devices": [d for d in raw["devices"] if d["device_id"] != 1004]}
    engine.config_text = engine.render_config_text(gone)
    assert "device_id: 1004" not in engine.config_text and "PID loop" not in engine.config_text
    assert engine.render_config_text(raw) != DEMO_TEXT  # without the donor the comments of 1004 are lost
    out = engine.render_config_text(raw, donor=DEMO_TEXT)
    assert _comments(out) == _comments(DEMO_TEXT)
    assert out == DEMO_TEXT  # the blank separator line above comes back too (sme-sim-common#52)


PERSIST_TEXT = """# runtime persistence keeps the comments (#42)
network: {ip: auto, port: 47990}
devices:
  - device_id: 2901
    name: WB-Dev   # own objects
    objects:
      - {type: bo, name: Light, value: 0}
      # holidays
      - {type: cal, name: Holidays, dates: ["2026-12-25"]}
      # light schedule
      - {type: sch, name: Light_Sch, priority_for_writing: 12, default: 0, targets: [Light],
         weekly: {daily: [{time: "08:00", value: 1}]}}
  # template device
  - {device_id: 2902, name: AHU, template: ahu}
"""


def test_runtime_persistence_keeps_comments():
    """Calendar dates, schedule content and template NC recipients written by a client change only their node."""
    from types import SimpleNamespace

    from sme_bacnet_sim.config import RecipientConfig
    from sme_bacnet_sim.engine import expand_device
    engine = _engine(PERSIST_TEXT)
    own, ahu = engine.config.devices
    by = {o.name: o for o in own.objects}
    engine._persist(SimpleNamespace(cfg=own), by["Holidays"], dates=["2026-12-25", "*-01-01"])
    engine._persist(SimpleNamespace(cfg=own), by["Light_Sch"], default=1)
    nc = next(o for o in expand_device(ahu) if o.type == "notification-class")
    engine._persist(SimpleNamespace(cfg=ahu), nc, recipients=[RecipientConfig(device=2901)])
    text = engine.config_text
    assert _comments(text) == _comments(PERSIST_TEXT), text
    assert _same(text, engine.config) and engine.dirty
    diff = _changed(PERSIST_TEXT, text)
    assert [ln for ln in diff if ln.startswith("-")] == [
        '-      - {type: cal, name: Holidays, dates: ["2026-12-25"]}',
        '-      - {type: sch, name: Light_Sch, priority_for_writing: 12, default: 0, targets: [Light],',
        '-  - {device_id: 2902, name: AHU, template: ahu}'], diff
