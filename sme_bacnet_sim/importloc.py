"""Import error location (#44): map the config path of an import error (``devices[D1].objects[AV2].value``) to
the sheet / row / column (Excel) or line (EDE) the importer read it from.

The importers fill a ``locations`` dict while they parse one upload, and the import hook returns
:func:`make_locator` of it as its 4th item (sme-sim-common ``locate``, #55), so each import has its own mapping
and concurrent imports never share one:

* ``"devices"``: ``{device name: (sheet, row, None)}``
* ``"objects"``: ``{(device name, object name): (sheet, row, None)}``
* ``"settings"``: ``{"network.<key>" / "simulation.<key>": (sheet, row, column)}``
* ``"columns"``: ``{sheet: {config field: column name}}``
* ``"sheet"``: the sheet used when an entry has none (EDE: the main CSV inside a zip)
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, Optional

_PATH = re.compile(r"^devices\[(?P<d>[^\]]+)\](?:\.objects\[(?P<o>[^\]]+)\])?(?:\.(?P<f>.+))?$")
_LOC = re.compile(r"^devices\.(?P<d>\d+)(?:\.objects\.(?P<o>\d+))?(?:\.(?P<f>.+))?$")


def make_locator(locations: Dict[str, Any], config: Any = None) -> Callable[[Any], Optional[Dict[str, Any]]]:
    """sme-sim-common import ``locate(located_error)`` over ``locations`` of one import (``config``: what it
    built, to resolve index paths such as ``devices.0.objects.1``)."""
    def locate(err: Any) -> Optional[Dict[str, Any]]:
        return find(locations, getattr(err, "path", "") or "", getattr(err, "loc_path", "") or "", config)
    return locate


def _column(columns: Dict[str, str], field: Optional[str]) -> Optional[str]:
    if not field:
        return None
    parts = re.split(r"[.\[]", field)
    return columns.get(field) or columns.get(".".join(parts[:2])) or columns.get(parts[0])


def find(locations: Dict[str, Any], path: str, loc_path: str = "", config: Any = None) -> Optional[Dict[str, Any]]:
    """``{sheet?, row, column?}`` of a config path in ``locations``, else ``None``."""
    m = _PATH.match(path)
    if m:
        dev, obj, field = m["d"], m["o"], m["f"]
    else:
        m = _LOC.match(loc_path)
        if m and config is not None:
            try:
                d = config.devices[int(m["d"])]
                dev = str(d.name)
                obj = str(d.objects[int(m["o"])].name) if m["o"] is not None else None
            except (AttributeError, IndexError, TypeError, ValueError):
                return None
            field = m["f"]
        else:
            key = path or loc_path
            settings = locations.get("settings") or {}
            hit = settings.get(key) or next((v for k, v in settings.items() if key.startswith(k + ".")), None)
            return _result(locations, hit)
    columns = locations.get("columns") or {}
    hit = (locations.get("objects") or {}).get((dev, obj)) if obj is not None else None
    if hit is not None:
        return _result(locations, (hit[0], hit[1], _column(columns.get(hit[0] or "", {}), field)))
    hit = (locations.get("devices") or {}).get(dev)
    if hit is not None and obj is None:
        hit = (hit[0], hit[1], _column(columns.get(hit[0] or "", {}), field))
    return _result(locations, hit)


def _result(locations: Dict[str, Any], hit: Any) -> Optional[Dict[str, Any]]:
    if not hit or hit[1] is None:
        return None
    sheet, row, column = hit
    out: Dict[str, Any] = {"row": row}
    sheet = sheet or locations.get("sheet")
    if sheet:
        out["sheet"] = sheet
    if column:
        out["column"] = column
    return out
