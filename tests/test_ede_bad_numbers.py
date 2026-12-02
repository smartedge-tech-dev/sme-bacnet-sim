"""#47: a non-empty EDE numeric cell that cannot be read is an import error (400) naming the CSV (inside a zip:
the main CSV), row and column, like the Excel import; every such cell is listed; an empty cell is "not set"."""

import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from sme_bacnet_sim.config import parse_text
from sme_bacnet_sim.ede import MAIN_FILE, STATE_TEXT_FILE, EdeImportError, export_ede, import_ede, import_ede_files
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.web import create_app

YAML = """\
network:
  port: 47913
devices:
  - device_id: 1001
    name: D1
    objects:
      - {type: analog-value, instance: 1, name: AV1, value: 1.5, units: degrees-celsius}
      - {type: analog-value, instance: 2, name: AV2, value: 2.0}
      - {type: binary-value, instance: 1, name: BV1, value: 1}
      - {type: multi-state-value, instance: 1, name: MSV1, value: 2, states: [A, B, C]}
"""


def _edit(text: str, name: str, column: str, value: str):
    """Set ``column`` of object ``name`` in an EDE main file; returns (text, 1-based line)."""
    lines = text.splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.lstrip("#").strip().lower().startswith("keyname"))
    idx = [c.lstrip("#").strip() for c in lines[head].split(";")].index(column)
    row = next(i for i, ln in enumerate(lines) if i > head and ln.split(";")[2:3] == [name])
    cells = lines[row].split(";")
    cells[idx] = value
    lines[row] = ";".join(cells)
    return "\r\n".join(lines) + "\r\n", row + 1


def _files():
    return export_ede(parse_text(YAML))


def _zip(main: str, st: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(MAIN_FILE, main)
        z.writestr(STATE_TEXT_FILE, st)
    return buf.getvalue()


@pytest.fixture
def client():
    engine = Engine(parse_text(YAML), config_text=YAML)
    with TestClient(create_app(engine, manage_engine=False)) as c:
        c.portal.call(engine.start)
        try:
            yield engine, c
        finally:
            c.portal.call(engine.stop)


def test_zip_bad_present_value_is_400_with_csv_row_column(client):
    engine, c = client
    f = _files()
    main, line = _edit(f[MAIN_FILE], "AV2", "present-value-default", "abc")
    r = c.post("/api/config/import", files={"file": ("ede.zip", _zip(main, f[STATE_TEXT_FILE]))})
    assert r.status_code == 400, r.text
    (d,) = r.json()["error_details"]
    assert (d["sheet"], d["row"], d["column"]) == (MAIN_FILE, line, "present-value-default")
    assert "'abc'" in d["message"]
    assert engine.config.devices[0].objects[1].value == 2.0  # nothing applied


def test_single_csv_lists_every_bad_cell(client):
    engine, c = client
    main = _files()[MAIN_FILE]
    main, l1 = _edit(main, "AV1", "present-value-default", "abc")
    main, l2 = _edit(main, "AV2", "hi-limit", "high")
    main, l3 = _edit(main, "AV1", "unit-code", "degC")
    r = c.post("/api/config/import", files={"file": ("points.csv", main.encode("utf-8"))})
    assert r.status_code == 400, r.text
    got = sorted((d["sheet"], d["row"], d["column"]) for d in r.json()["error_details"])
    assert got == sorted([("points.csv", l1, "present-value-default"), ("points.csv", l2, "hi-limit"),
                          ("points.csv", l3, "unit-code")])


def test_empty_cells_are_not_set_not_errors(client):
    engine, c = client
    main = _files()[MAIN_FILE]
    main, _ = _edit(main, "AV2", "present-value-default", "")
    main, _ = _edit(main, "AV1", "unit-code", "")
    r = c.post("/api/config/import", files={"file": ("points.csv", main.encode("utf-8"))})
    assert r.status_code == 200, r.text
    av1, av2 = engine.config.devices[0].objects[:2]
    assert av2.value is None and av1.value == 1.5


@pytest.mark.parametrize("name,column,value", [
    ("BV1", "present-value-default", "maybe"),
    ("MSV1", "present-value-default", "two"),
    ("MSV1", "state-text-reference", "x"),
    ("AV1", "min-present-value", "low"),
    ("AV1", "max-present-value", "1e999x"),
    ("AV2", "low-limit", "-"),
])
def test_every_numeric_column_is_checked(name, column, value):
    f = _files()
    main, line = _edit(f[MAIN_FILE], name, column, value)
    with pytest.raises(EdeImportError) as e:
        import_ede(main, f[STATE_TEXT_FILE], source="m.csv")
    (m,) = e.value.errors
    assert (m.detail.sheet, m.detail.row, m.detail.column) == ("m.csv", line, column)


def test_binary_words_still_read():
    f = _files()
    main, _ = _edit(f[MAIN_FILE], "BV1", "present-value-default", "inactive")
    cfg, _ = import_ede_files({"main.csv": main.encode(), "st.csv": f[STATE_TEXT_FILE].encode()})
    assert next(o for o in cfg.devices[0].objects if o.name == "BV1").value == 0
