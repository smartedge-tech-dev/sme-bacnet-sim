"""Import result shape the web UI's "Import result" dialog relies on (issue #24).

The dialog lists every message of ``POST /api/config/import``: on failure the top-level ``errors`` (also in
``detail.errors``), on success ``warnings``; an importer exception has no list, only the ``detail`` text.
Excel messages are split into sheet / row / column by the same pattern as ``parseImportMsg`` in app.js.
"""

import io
import re
import sys

import pytest
from openpyxl import load_workbook

from sme_bacnet_sim.config import parse_text
from sme_bacnet_sim.engine import Engine
from sme_bacnet_sim.web import create_app
from sme_bacnet_sim.xlsx import blank_template

SMALL = """
network: {ip: 127.0.0.1/8, port: 47900}
devices:
  - device_id: 10
    name: Room
    objects:
      - {type: analog-value, instance: 1, name: Temp, value: 21}
"""

# Mirror of parseImportMsg (static/app.js) for Excel messages.
ROW_RE = re.compile(r"^(\S+) row (\d+)(?:, column (['\"])(.*?)\3)?: (.*)$", re.S)
SHEET_RE = re.compile(r"^(\S+): (.*)$", re.S)


def _client():
    try:
        from fastapi.testclient import TestClient
    except (ImportError, RuntimeError):  # TestClient needs httpx (not a runtime dependency)
        pytest.skip("httpx is not installed")
    engine = Engine(parse_text(SMALL))

    async def fake_reload(cfg, text=None):
        engine.config = cfg

    engine.reload = fake_reload
    return TestClient(create_app(engine)), engine


def _points_row(header, **cells):
    row = [None] * len(header)
    for k, v in cells.items():
        row[header.index(k)] = v
    return row


def bad_workbook(n: int = 20) -> bytes:
    """One device and ``n`` Points rows whose ``instance`` is not an integer (data rows start at 3: row 2 is the template hint row)."""
    wb = load_workbook(io.BytesIO(blank_template()))
    wb["Devices"].append([1, "AHU-1"])
    header = [c.value for c in wb["Points"][1]]
    for i in range(n):
        wb["Points"].append(_points_row(header, device_id=1, type="analog-input", instance=f"x{i}", name=f"P{i}"))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def warning_workbook(n: int = 8) -> bytes:
    """A valid workbook with ``n`` unknown Devices columns (one warning each)."""
    wb = load_workbook(io.BytesIO(blank_template()))
    width = wb["Devices"].max_column
    for i in range(n):
        wb["Devices"].cell(1, width + 1 + i, f"note{i}")
    wb["Devices"].append([1, "AHU-1"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_xlsx_errors_all_returned_and_structured():
    client, engine = _client()
    before = engine.config
    r = client.post("/api/config/import", files={"file": ("bad.xlsx", bad_workbook(20))})
    assert r.status_code == 400
    body = r.json()
    assert len(body["errors"]) == 20 and body["detail"]["errors"] == body["errors"]
    assert body["detail"]["message"].startswith("20 error(s)")
    rows = []
    for e in body["errors"]:
        m = ROW_RE.match(e)
        assert m, e
        assert m.group(1) == "Points" and m.group(4) == "instance" and m.group(5)
        rows.append(int(m.group(2)))
    assert rows == list(range(3, 23))
    assert engine.config is before  # nothing applied


def test_xlsx_warnings_all_returned():
    client, engine = _client()
    r = client.post("/api/config/import", files={"file": ("warn.xlsx", warning_workbook(8))})
    assert r.status_code == 200
    warnings = r.json()["warnings"]
    assert len(warnings) == 8
    for i, w in enumerate(warnings):
        m = SHEET_RE.match(w)
        assert m and m.group(1) == "Devices" and f"note{i}" in m.group(2), w
    assert [d.device_id for d in engine.config.devices] == [1]


def test_importer_exception_is_a_detail_text():
    client, _ = _client()
    r = client.post("/api/config/import", files={"file": ("bad.yaml", b"devices: [oops")})
    assert r.status_code == 400
    body = r.json()
    assert isinstance(body["detail"], str) and body["detail"]  # common >= 1.4 also adds errors / error_details
    r = client.post("/api/config/import", files={"file": ("bad.json", b"{not json")})
    assert r.status_code == 400 and isinstance(r.json()["detail"], str)


def test_ede_warnings_name_the_line():
    client, _ = _client()
    csv = ("#Engineering-Data-Exchange - B.I.G.-EU\nPROJECT_NAME,P\nVERSION_OF_LAYOUT,2.3\n"
           "#keyname,device obj.-instance,object-name,object-type,object-instance,description\n"
           "dev,20,Dev,8,20,\n"
           "a,20,AI1,0,1,\n"
           "x,20,Junk,abc,1,\n")  # line 7: unreadable object type -> "line 6: skipped ..."
    r = client.post("/api/config/import", files={"file": ("p.csv", csv.encode())})
    assert r.status_code == 200, r.text
    warnings = r.json()["warnings"]
    assert any(w.startswith("line 7: ") for w in warnings), warnings


if __name__ == "__main__":  # write the sample workbooks for browser testing
    out = sys.argv[1] if len(sys.argv) > 1 else "bad-import.xlsx"
    with open(out, "wb") as f:
        f.write(bad_workbook(20))
    with open(out.replace(".xlsx", "-warnings.xlsx"), "wb") as f:
        f.write(warning_workbook(8))
