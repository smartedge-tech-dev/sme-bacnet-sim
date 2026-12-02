"""#44: an error of an imported Excel / EDE configuration is located at its sheet / row / column (EDE: CSV line),
from this import's own parse (sme-sim-common import hook ``locate``, #55)."""

import io
import re
import zipfile
from contextlib import contextmanager

import openpyxl
from fastapi.testclient import TestClient

from sme_bacnet_sim.config import parse_text
from sme_bacnet_sim.ede import export_ede_zip
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.importloc import find
from sme_bacnet_sim.web import create_app, import_workbook
from sme_bacnet_sim.xlsx import export_xlsx

YAML = """\
network:
  port: 47903
devices:
  - device_id: 1001
    name: D1
    objects:
      - {type: analog-value, instance: 1, name: AV1, value: 1.5}
      - {type: analog-value, instance: 2, name: AV2, value: 2.0}
  - device_id: 1002
    name: D2
    objects:
      - {type: analog-value, instance: 2, name: AV2, value: 3.0}
"""


@contextmanager
def _client(monkeypatch, fail: str):
    engine = Engine(parse_text(YAML), config_text=YAML)
    with TestClient(create_app(engine, manage_engine=False)) as client:
        client.portal.call(engine.start)
        try:
            def prepare(self, config):
                raise ValueError(f"{fail}: boom")
            monkeypatch.setattr(Engine, "_prepare", prepare)
            yield engine, client
        finally:
            monkeypatch.undo()
            client.portal.call(engine.stop)


def _changed_cfg():
    cfg = parse_text(YAML)
    cfg.devices[1].objects[0].value = 30.0  # what the import brings: _prepare fails on it
    return cfg


def _points_row(wb_bytes: bytes, dev_id: int, name: str, sheet: str = "Points") -> int:
    ws = openpyxl.load_workbook(io.BytesIO(wb_bytes))[sheet]
    head = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        v = {h: c.value for h, c in zip(head, row)}
        if v.get("device_id") == dev_id and v.get("name") == name:
            return row[0].row
    raise AssertionError(name)


def test_xlsx_import_error_has_sheet_row(monkeypatch):
    data, _ = export_xlsx(_changed_cfg())
    with _client(monkeypatch, "D2/AV2") as (engine, client):
        r = client.post("/api/config/import", files={"file": ("p.xlsx", data)})
        assert r.status_code == 400, r.text
        (d,) = r.json()["error_details"]
        assert d["path"] == "devices[D2].objects[AV2]"
        assert d["sheet"] == "Points" and d["row"] == _points_row(data, 1002, "AV2")
        assert engine.config_text == YAML  # kept


def test_xlsx_device_error_has_devices_row(monkeypatch):
    data, _ = export_xlsx(_changed_cfg())
    with _client(monkeypatch, "D2") as (engine, client):
        r = client.post("/api/config/import", files={"file": ("p.xlsx", data)})
        (d,) = r.json()["error_details"]
        assert d["path"] == "devices[D2]" and d["sheet"] == "Devices" and d["row"] == _points_row(data, 1002, "D2", "Devices")


def _main_line(zip_bytes: bytes, name: str, inst: str):
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for n in z.namelist():
            text = z.read(n).decode("utf-8-sig")
            if "state" in n.lower():
                continue
            for i, line in enumerate(text.splitlines(), 1):
                cells = [c.strip().strip('"') for c in re.split(r"[;,]", line)]
                if name in cells and "1002" in cells:
                    return n, i
    raise AssertionError(name)


def test_ede_import_error_has_csv_line(monkeypatch):
    data = export_ede_zip(_changed_cfg())
    main, line = _main_line(data, "AV2", "2")
    with _client(monkeypatch, "D2/AV2") as (engine, client):
        r = client.post("/api/config/import", files={"file": ("ede.zip", data)})
        assert r.status_code == 400, r.text
        (d,) = r.json()["error_details"]
        assert d["path"] == "devices[D2].objects[AV2]" and d["sheet"] == main and d["row"] == line
        with zipfile.ZipFile(io.BytesIO(data)) as z:  # a single CSV: the sheet stays the upload's name
            csv_bytes = z.read(main)
        r = client.post("/api/config/import", files={"file": ("main.csv", csv_bytes)})
        (d,) = r.json()["error_details"]
        assert d["sheet"] == "main.csv" and d["row"] == line


def test_each_import_has_its_own_locator():
    a, _ = export_xlsx(_changed_cfg())
    cfg = _changed_cfg()
    cfg.devices.reverse()  # D2's AV2 now on another row
    b, _ = export_xlsx(cfg)
    engine = Engine(parse_text(YAML), config_text=YAML)
    *_, loc_a = import_workbook(engine, {"a.xlsx": a})
    *_, loc_b = import_workbook(engine, {"b.xlsx": b})

    class Err:
        path, loc_path = "devices[D2].objects[AV2].value", ""
    assert loc_a(Err) == {"sheet": "Points", "row": _points_row(a, 1002, "AV2"), "column": "value"}
    assert loc_b(Err)["row"] == _points_row(b, 1002, "AV2") != loc_a(Err)["row"]


def test_find_settings_and_unknown():
    loc = {"settings": {"network.port": ("Network", 4, "value")}, "devices": {"D1": ("Devices", 2, None)}}
    assert find(loc, "network.port") == {"sheet": "Network", "row": 4, "column": "value"}
    assert find(loc, "devices[D9]") is None
    assert find(loc, "devices[D1].objects[X]") == {"sheet": "Devices", "row": 2}  # not mapped: its device
