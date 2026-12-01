"""Bulk point actions and a minimal undo for deletions (web UI, issue #23).

``bulk_action`` runs one action (write / relinquish / oos / delete / behavior) on many points of a device; points
the action does not fit are skipped and reported, the rest still happen. A bulk point delete and a device delete
(``DELETE /api/devices/{id}``, see :class:`UndoTracker`) leave an undo entry: the deleted config fragment plus the
run-time values (present value or priority array, out-of-service). ``POST /api/undo/{token}`` puts it back. There is
no undo stack: entries expire after :data:`UNDO_TTL` seconds and only the last :data:`UNDO_MAX` are kept.
"""

from __future__ import annotations

import json
import secrets
import time
from typing import Any, Dict, List, Optional, Tuple

from bacpypes3.errors import ExecutionError

from .config import BINARY_TYPES, MULTISTATE_TYPES, SimConfig, dump_yaml
from .engine import Engine, Point

UNDO_TTL = 120.0  # seconds an undo entry stays valid on the server (the web UI offers it for 10 s)
UNDO_MAX = 20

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
                                extra: Optional[Dict[Tuple[int, str], Dict[str, Any]]] = None) -> None:
    """Reload ``cfg`` and put the run-time values of all points back (a reload alone resets them), plus ``extra``
    (the values of the objects an undo brings back)."""
    states = capture_all(engine)
    states.update(extra or {})
    await engine.reload(cfg)
    await restore_all(engine, states)


# ---- undo entries

class UndoStore:
    def __init__(self) -> None:
        self._entries: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def put(self, entry: Dict[str, Any]) -> str:
        now = time.monotonic()
        self._entries = {k: v for k, v in self._entries.items() if v[0] > now}
        while len(self._entries) >= UNDO_MAX:
            self._entries.pop(next(iter(self._entries)))
        token = secrets.token_hex(8)
        self._entries[token] = (now + UNDO_TTL, entry)
        return token

    def pop(self, token: str) -> Optional[Dict[str, Any]]:
        item = self._entries.pop(token, None)
        return item[1] if item and item[0] > time.monotonic() else None


def used_device_ids(engine: Engine) -> set:
    cfg = engine.config
    used = {d.device_id for d in cfg.devices}
    if cfg.network.router.device_id is not None:
        used.add(cfg.network.router.device_id)
    return used


def free_device_id(engine: Engine, start: int = 1001) -> int:
    used, n = used_device_ids(engine), start
    while n in used:
        n += 1
    return n


def capture_device(engine: Engine, device_id: int) -> Optional[Dict[str, Any]]:
    """Undo entry for a device about to be deleted (None: no such device)."""
    devs = engine.config.devices
    i = next((i for i, d in enumerate(devs) if d.device_id == device_id), None)
    if i is None:
        return None
    rt = engine.devices.get(device_id)
    values = {p.key: capture_point(p) for p in rt.points} if rt is not None else {}
    return {"kind": "device", "index": i, "device": devs[i].model_dump(exclude_none=True), "values": values}


async def undo(engine: Engine, entry: Dict[str, Any]) -> Dict[str, Any]:
    """Apply an undo entry; raises ValueError when it cannot be applied at all."""
    data = engine.config.model_dump(exclude_none=True)
    if entry["kind"] == "device":
        dev = dict(entry["device"])
        old = dev["device_id"]
        new = old if old not in used_device_ids(engine) else free_device_id(engine)
        dev["device_id"] = new
        data["devices"].insert(min(entry["index"], len(data["devices"])), dev)
        cfg = SimConfig.model_validate(data)
        await reload_keeping_values(engine, cfg, {(new, k): st for k, st in entry["values"].items()})
        engine.log("config", f"device {dev['name']} restored (undo)" + (f" as {new}, id {old} is taken" if new != old else ""))
        return {"ok": True, "kind": "device", "device_id": new, "renumbered": new != old}
    device_id = entry["device_id"]
    d = next((x for x in data["devices"] if x["device_id"] == device_id), None)
    if d is None:
        raise ValueError(f"device {device_id} no longer exists")
    rt = engine.devices[device_id]  # the live objects (template expansion ignores ``removed``)
    names = {p.cfg.name for p in rt.points}
    keys = set(rt.by_key)
    restored, conflicts, extra = [], [], {}
    for o in entry["objects"]:
        if o["name"] in names or o["key"] in keys:
            conflicts.append({"name": o["name"], "reason": "name or object id is in use again"})
            continue
        d["objects"] = [*d.get("objects", []), *o["entries"]]
        if d.get("removed"):
            d["removed"] = [n for n in d["removed"] if n != o["name"]] or None
        restored.append(o["name"])
        extra[(device_id, o["key"])] = o["values"]
    if restored:
        cfg = SimConfig.model_validate(data)
        await reload_keeping_values(engine, cfg, extra)
        engine.log("config", f"device {device_id}: restored {', '.join(restored)} (undo)")
    return {"ok": True, "kind": "points", "device_id": device_id, "restored": restored, "conflicts": conflicts}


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
        was = engine.dirty
        engine.config_text = dump_yaml(engine.config)  # the deletions are config changes (Save keeps them)
        if engine.dirty != was:
            engine.publish({"type": "dirty", "dirty": engine.dirty})
        engine.publish({"type": "reload"})
        token = store.put({"kind": "points", "device_id": device_id, "objects": deleted})
    if skipped:
        detail = "; ".join(f"{s['name']}: {s['reason']}" for s in skipped[:5])
        engine.log("ui-write", f"device {device_id} bulk {action}: {len(done)} done, {len(skipped)} skipped ({detail})")
    return {"ok": True, "action": action, "done": done, "skipped": skipped, "undo": token}


# ---- DELETE /api/devices/{id} with an undo token

class UndoTracker:
    """ASGI middleware: a successful ``DELETE /api/devices/{id}`` (a sme-sim-common route) keeps an undo entry and
    adds its token to the JSON answer (``{"ok": true, "undo": "<token>"}``)."""

    def __init__(self, app: Any, engine: Engine, store: UndoStore) -> None:
        self.app = app
        self.engine = engine
        self.store = store

    async def __call__(self, scope: Dict[str, Any], receive: Any, send: Any) -> None:
        parts = scope.get("path", "").strip("/").split("/")
        if scope["type"] != "http" or scope["method"] != "DELETE" or len(parts) != 3 \
                or parts[:2] != ["api", "devices"] or not parts[2].isdigit():
            await self.app(scope, receive, send)
            return
        entry = capture_device(self.engine, int(parts[2]))
        start: Dict[str, Any] = {}
        body = bytearray()

        async def wrap(msg: Dict[str, Any]) -> None:
            if msg["type"] == "http.response.start":
                start.update(msg)
                return
            body.extend(msg.get("body", b""))
            if msg.get("more_body"):
                return
            data = bytes(body)
            if start.get("status") == 200 and entry is not None:
                try:
                    obj = json.loads(data)
                    obj["undo"] = self.store.put(entry)
                    data = json.dumps(obj).encode()
                except ValueError:
                    pass
            headers = [(k, v) for k, v in start.get("headers", []) if k.lower() != b"content-length"]
            headers.append((b"content-length", str(len(data)).encode()))
            await send({**start, "headers": headers})
            await send({"type": "http.response.body", "body": data})

        await self.app(scope, receive, wrap)
