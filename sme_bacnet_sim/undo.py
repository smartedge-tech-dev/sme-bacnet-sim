"""Bulk point actions and the BACnet parts of the undo for deletions (web UI, issue #23).

``bulk_action`` runs one action (write / relinquish / oos / delete / behavior) on many points of a device; points
the action does not fit are skipped and reported, the rest still happen. A bulk point delete leaves an entry in
sme-sim-common's :class:`~sme_sim_common.undo.UndoStore` (the deleted config fragment plus the run-time values:
present value or priority array, out-of-service); ``POST /api/undo/{token}`` (a sme-sim-common route) puts it back.
The device delete undo is sme-sim-common's; :func:`capture_device` / :func:`restore_device` are its hooks that keep
the deleted device's run-time values.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

import yaml
from bacpypes3.errors import ExecutionError
from sme_sim_common.undo import UndoConflict, UndoStore
from sme_sim_common.yaml_merge import config_data

from .config import BINARY_TYPES, MULTISTATE_TYPES, SimConfig, parse_text
from .engine import Engine, Point

_BIN_WORDS = {"0", "1", "true", "false", "on", "off", "active", "inactive"}
_PV_CHOICES = ("real", "enumerated", "unsigned", "integer", "boolean", "double")


# ---- run-time values of a point

def capture_point(p: Point) -> Dict[str, Any]:
    """Present value (or the priority array of a commandable object) and out-of-service, JSON friendly."""
    st: Dict[str, Any] = {"oos": bool(p.obj.outOfService)}
    if p.commandable:
        slots: List[Any] = []
        for e in p.obj.priorityArray or []:
            v = None
            if e is not None and getattr(e, "null", None) is None:
                v = next((getattr(e, a) for a in _PV_CHOICES if getattr(e, a, None) is not None), None)
            slots.append(None if v is None else (str(v) if p.cfg.type in BINARY_TYPES else float(v)))
        st["priority_array"] = slots
    else:
        st["value"] = p.read() if p.cfg.type not in BINARY_TYPES else str(p.obj.presentValue)
    return st


async def apply_point(p: Point, st: Dict[str, Any]) -> None:
    """Put captured values back on a (re-built) point; values the object no longer accepts are left alone."""
    try:
        if p.commandable:
            for prio, v in enumerate(st.get("priority_array") or [], start=1):
                if v is not None:
                    await p.obj.write_property("presentValue", p.typed(p.coerce(v)), priority=prio)
        elif "value" in st:
            p.obj.presentValue = p.coerce(st["value"])
        p.obj.outOfService = bool(st.get("oos"))
    except Exception:  # noqa: BLE001 - a changed object type / range: keep the config default
        pass


def capture_all(engine: Engine) -> Dict[Tuple[int, str], Dict[str, Any]]:
    return {(d, p.key): capture_point(p) for d, rt in engine.devices.items() for p in rt.points}


async def restore_all(engine: Engine, states: Dict[Tuple[int, str], Dict[str, Any]]) -> None:
    for (d, k), st in states.items():
        rt = engine.devices.get(d)
        if rt is not None and k in rt.by_key:
            await apply_point(rt.by_key[k], st)
    engine.request_scan()


async def reload_keeping_values(engine: Engine, cfg: SimConfig,
                                extra: Optional[Dict[Tuple[int, str], Dict[str, Any]]] = None,
                                text: Optional[str] = None) -> None:
    """Reload ``cfg`` and put the run-time values of all points back (a reload alone resets them), plus ``extra``
    (the values of the objects an undo brings back). ``text``: the config text to keep (default: re-rendered)."""
    states = capture_all(engine)
    states.update(extra or {})
    await engine.reload(cfg, text)
    await restore_all(engine, states)


# ---- undo entries

def capture_device(engine: Engine, device_id: int) -> Dict[str, Any]:
    """sme-sim-common ``device_capture_hook``: run-time values of a device about to be deleted.  The id is
    remembered so that a new device does not take it while the delete can still be undone (#43)."""
    engine.__dict__.setdefault("_deleted_ids", {})[device_id] = time.monotonic()
    rt = engine.devices.get(device_id)
    return {p.key: capture_point(p) for p in rt.points} if rt is not None else {}


async def restore_device(engine: Engine, device_id: int, values: Dict[str, Any]) -> None:
    """sme-sim-common ``device_restore_hook``: put the values back once the undo reloaded the device."""
    await restore_all(engine, {(device_id, k): st for k, st in (values or {}).items()})


def _raw_entries(text: Optional[str], device_id: int, name: str) -> Optional[List[Dict[str, Any]]]:
    """The config entries of object ``name`` of a device as written in ``text`` (the text before a delete): put
    back as they were, they equal the old lines and the merge copies those lines with their comments (#42)."""
    try:
        data = yaml.safe_load(text) if text else None
    except yaml.YAMLError:
        return None
    devs = data.get("devices") if isinstance(data, dict) else None
    d = next((x for x in devs or [] if isinstance(x, dict) and x.get("device_id") == device_id), None)
    objs = d.get("objects") if isinstance(d, dict) else None
    return [o for o in objs or [] if isinstance(o, dict) and o.get("name") == name] or None


async def undo_points(engine: Engine, entry: Dict[str, Any]) -> Dict[str, Any]:
    """Undo a bulk point delete; :class:`UndoConflict` (409) when the device is gone."""
    data = config_data(engine.config)  # set fields only: the merged config text stays minimal (#40)
    device_id = entry["device_id"]
    d = next((x for x in data["devices"] if x["device_id"] == device_id), None)
    if d is None:
        raise UndoConflict(f"device {device_id} no longer exists")
    rt = engine.devices[device_id]  # the live objects (template expansion ignores ``removed``)
    names = {p.cfg.name for p in rt.points}
    keys = set(rt.by_key)
    restored, conflicts, extra = [], [], {}
    for o in entry["objects"]:
        if o["name"] in names or o["key"] in keys:
            conflicts.append({"name": o["name"], "reason": "name or object id is in use again"})
            continue
        d["objects"] = [*d.get("objects", []), *(_raw_entries(entry.get("text_before"), device_id, o["name"])
                                                  or o["entries"])]
        if d.get("removed"):
            d["removed"] = [n for n in d["removed"] if n != o["name"]] or None
        restored.append(o["name"])
        extra[(device_id, o["key"])] = o["values"]
    if restored:
        before, after = entry.get("text_before"), entry.get("text_after")
        if not conflicts and before is not None and engine.config_text == after:
            # nothing changed since the delete: the text from before it comes back byte for byte (comments
            # included, not dirty when it was saved), like the device / import undo of sme-sim-common (#42)
            cfg = parse_text(before)
            text = before
        else:
            try:
                cfg = SimConfig.model_validate(data)
            except ValueError as e:  # pydantic ValidationError
                raise UndoConflict(str(e)) from None
            # other edits since: keep them; the objects come back from their old lines (``donor``, #42). The data
            # is rendered, not ``cfg``: the entries as written equal the donor's items, their validated form does not
            text = engine.render_config_text(data, donor=before)
        await reload_keeping_values(engine, cfg, extra, text)
        engine.log("config", f"device {device_id}: restored {', '.join(restored)} (undo)")
    return {"kind": "points", "device_id": device_id, "restored": restored, "conflicts": conflicts,
            "runtime_restored": bool(restored)}


# ---- bulk actions

def _check_value(p: Point, value: Any) -> Optional[str]:
    """Why ``value`` does not fit the point (None: it does)."""
    t = p.cfg.type
    if t in BINARY_TYPES:
        if isinstance(value, bool):
            return None
        s = str(value).strip().lower()
        ok = s in _BIN_WORDS or s in {(p.cfg.active_text or "").lower(), (p.cfg.inactive_text or "").lower()} - {""}
        return None if ok else f"{value!r} is not a binary value (0 / 1, active / inactive)"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return f"{value!r} is not a number"
    if t in MULTISTATE_TYPES:
        n = len(p.cfg.states or [1])
        if v != int(v) or not 1 <= v <= n:
            return f"{value!r} is not a state number 1..{n}"
    return None


async def bulk_action(engine: Engine, store: UndoStore, device_id: int, action: str, keys: List[str],
                      value: Any = None, priority: Optional[int] = None, out_of_service: Optional[bool] = None,
                      behavior: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    rt = engine.devices.get(device_id)
    if rt is None:
        raise KeyError(f"device {device_id} not found")
    done: List[str] = []
    skipped: List[Dict[str, str]] = []
    deleted: List[Dict[str, Any]] = []
    text_before = engine.config_text  # for the undo of a delete (#42)

    def skip(k: str, reason: str) -> None:
        p = rt.by_key.get(k)
        skipped.append({"key": k, "name": p.cfg.name if p else k, "reason": reason})

    for k in dict.fromkeys(keys):
        p = rt.by_key.get(k)
        if p is None:
            skip(k, "not a value object")
            continue
        try:
            if action == "write":
                why = _check_value(p, value)
                if why:
                    skip(k, why)
                    continue
                await engine.write(device_id, k, value, priority)
            elif action == "relinquish":
                if not p.commandable:
                    skip(k, "not commandable")
                    continue
                await engine.relinquish(device_id, k, priority)
            elif action == "oos":
                engine.set_oos(device_id, k, bool(out_of_service))
            elif action == "behavior":
                engine.set_behavior(device_id, k, behavior)
            elif action == "delete":
                entries = [o.model_dump(exclude_none=True) for o in rt.cfg.objects if o.name == p.cfg.name]
                values = capture_point(p)
                async with engine._lock:
                    engine.delete_object(device_id, p.obj.objectIdentifier, "web UI", notify=False)
                deleted.append({"name": p.cfg.name, "key": k, "entries": entries, "values": values})
            else:
                raise ValueError(f"unknown action {action!r}")
        except ExecutionError:
            skip(k, "deletion not permitted (a loop, or referenced by a trend log, schedule, loop or "
                    "event enrollment)")
            continue
        except ValueError as e:
            if str(e).startswith("unknown action"):
                raise
            skip(k, str(e))
            continue
        done.append(k)
    token = None
    if deleted:
        engine.config_changed()  # the deletions are config changes (Save keeps them)
        engine.publish({"type": "reload"})
        entry = {"device_id": device_id, "objects": deleted, "text_before": text_before,
                 "text_after": engine.config_text}
        token = store.put(lambda: undo_points(engine, entry),
                          f"device {device_id}: deleted {', '.join(o['name'] for o in deleted)}")
    if skipped:
        detail = "; ".join(f"{s['name']}: {s['reason']}" for s in skipped[:5])
        engine.log("ui-write", f"device {device_id} bulk {action}: {len(done)} done, {len(skipped)} skipped ({detail})")
    return {"ok": True, "action": action, "done": done, "skipped": skipped, "undo": token}
