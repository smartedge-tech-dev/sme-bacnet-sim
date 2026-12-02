"""Web UI and REST/WebSocket API: the sme-sim-common standard app plus the BACnet routes.

sme-sim-common (``make_base_app``) serves ``/``, ``/static``, ``/sme-sim-common``, ``/api/version``, ``/api/state``,
``GET|PUT /api/config`` (YAML text), ``/api/config/save``, the xlsx routes (``/api/config/xlsx``,
``/api/config/xlsx-template``, ``/api/config/import``), ``/api/simulation``, the device-template routes, the
device routes (``POST /api/devices``, ``.../duplicate``, ``DELETE``, ``GET|PUT .../config``, keyed by the integer
``device_id``), ``POST /api/undo/{token}``, ``GET /api/behaviors``, ``PUT /api/devices/{id}/points/{key}/behavior``
and ``/ws``; its ``SaveTracker`` middleware clears the unsaved-changes flag after a save. This module supplies the
BACnet hooks (free device ids, ``set_time``, EDE / YAML / JSON import, device values for the undo, behavior apply)
and adds the BACnet routes through an ``APIRouter``.
"""

from __future__ import annotations

import asyncio
import datetime
import time
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple, Union

import yaml
from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, ValidationError
from sme_sim_common.behaviors import validate_behavior
from sme_sim_common.undo import UNDO_TTL, UndoStore
from sme_sim_common.web import make_base_app
from sme_sim_common.yaml_merge import config_data

from . import __version__
from .clipboard import duplicate_hook, paste_objects
from .config import DeviceConfig, SimConfig, dump_yaml, parse_text
from .ede import EdeImportError, export_ede_zip, import_ede_files
from .importloc import make_locator
from .engine import Engine, locate_build_error
from .netsettings import apply_network, list_interfaces, network_view
from .templates import REGISTRY, expand_device
from .undo import bulk_action, capture_device, restore_device
from .xlsx import SCHEMA, import_xlsx_located

STATIC = Path(__file__).parent / "static"
#: Placeholder in ``static/index.html`` replaced by the product version: ``?v=`` cache busting of the product's own
#: assets (sme-sim-common's ``GET /`` only substitutes the common version).
PRODUCT_VERSION_TOKEN = "__SME_BACNET_SIM_VERSION__"


class WriteReq(BaseModel):
    value: Any
    priority: Optional[int] = None


class BehaviorReq(BaseModel):
    behavior: Optional[Dict[str, Any]] = None  # None / {"type": "none"} = no behavior
    yaml: Optional[str] = None  # alternative: the behavior mapping as YAML text (the editor's advanced mode)


class RelinquishReq(BaseModel):
    priority: Optional[int] = None


class OosReq(BaseModel):
    out_of_service: bool


class EnableReq(BaseModel):
    enabled: bool


class ProgramReq(BaseModel):
    request: Literal["ready", "load", "run", "halt", "restart", "unload"]


class BulkReq(BaseModel):
    action: Literal["write", "relinquish", "oos", "delete", "behavior"]
    keys: List[str]  # object keys "type:instance"
    value: Any = None  # write
    priority: Optional[int] = None  # write / relinquish (commandable objects)
    out_of_service: Optional[bool] = None  # oos
    behavior: Optional[Dict[str, Any]] = None  # behavior (None / {"type": "none"} removes it)


class PasteReq(BaseModel):
    objects: List[Dict[str, Any]]  # object configs as returned by GET /api/devices/{id}/objects/config


class DccReq(BaseModel):
    state: str  # enable / disable / disable-initiation


class TextMessageReq(BaseModel):
    message: str
    address: Optional[str] = None  # "<net>:<mac>" / "<ip>:<port>" ...; default: global broadcast
    priority: Literal["normal", "urgent"] = "normal"
    message_class: Optional[Union[int, str]] = None
    confirmed: bool = False


class LifeSafetyReq(BaseModel):
    state: str  # BACnetLifeSafetyState, e.g. quiet / alarm / pre-alarm / fault


def _bad(e: Exception) -> HTTPException:
    if isinstance(e, ValidationError):
        parts = []
        for err in e.errors():
            loc, text = ".".join(str(x) for x in err["loc"]), str(err["msg"]).removeprefix("Value error, ")
            parts.append(f"{loc}: {text}" if loc else text)
        msg = "; ".join(parts)
    else:
        msg = str(e)
    return HTTPException(status_code=400, detail=msg)


def bacnet_router(engine: Engine, undo_store: Optional[UndoStore] = None) -> APIRouter:
    """The BACnet-specific routes; ``undo_store`` is sme-sim-common's (``app.state.undo``) for the bulk delete."""
    r = APIRouter()
    store = undo_store if undo_store is not None else UndoStore()

    async def apply(cfg: SimConfig) -> Dict[str, Any]:
        try:
            await engine.reload(cfg)
        except (ValueError, ValidationError) as e:
            raise _bad(e)
        return {"ok": True}

    def cfg_copy() -> Dict[str, Any]:
        return config_data(engine.config)  # set fields only: the merged config text stays minimal (#40)

    def device_cfg(device_id: int) -> DeviceConfig:
        dev = next((d for d in engine.config.devices if d.device_id == device_id), None)
        if dev is None:
            raise HTTPException(404, "device not found")
        return dev

    # ---- state

    @r.get("/api/history/{device_id}/{key}")
    async def history(device_id: int, key: str):
        try:
            return engine.history(device_id, key)
        except KeyError as e:
            raise HTTPException(404, str(e))

    @r.get("/api/devices/{device_id}/trendlog/{instance}")
    async def trendlog(device_id: int, instance: int):
        """Logged buffer of a trend log as [[timestamp (simulated clock, epoch s), value], ...]."""
        try:
            return engine.trendlog(device_id, instance).data()
        except KeyError as e:
            raise HTTPException(404, str(e))

    @r.post("/api/devices/{device_id}/trendlog/{instance}/enable")
    async def trendlog_enable(device_id: int, instance: int, req: EnableReq):
        try:
            engine.set_trendlog_enable(device_id, instance, req.enabled)
        except KeyError as e:
            raise HTTPException(404, str(e))
        return {"ok": True}

    @r.post("/api/devices/{device_id}/program/{instance}/change")
    async def program_change(device_id: int, instance: int, req: ProgramReq):
        async with engine._lock:
            try:
                engine.program_change(device_id, instance, req.request)
            except KeyError as e:
                raise HTTPException(404, str(e))
        return {"ok": True}

    @r.post("/api/devices/{device_id}/text-message")
    async def text_message(device_id: int, req: TextMessageReq):
        try:
            dest = await engine.send_text_message(device_id, req.message, req.address, req.priority,
                                                  req.message_class, req.confirmed)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise HTTPException(400, f"{type(e).__name__}: {e}")
        return {"ok": True, "destination": dest}

    @r.post("/api/devices/{device_id}/life-safety/{key}/state")
    async def life_safety_state(device_id: int, key: str, req: LifeSafetyReq):
        from bacpypes3.basetypes import LifeSafetyState
        try:
            state = str(LifeSafetyState(req.state))
            if state.isdigit():
                raise ValueError(f"unknown state {req.state!r}")
        except Exception as e:
            raise HTTPException(400, str(e))
        async with engine._lock:
            try:
                engine.set_life_safety(device_id, key, state)
            except KeyError as e:
                raise HTTPException(404, str(e))
            except ValueError as e:
                raise HTTPException(400, str(e))
        return {"ok": True}

    # ---- point operations

    @r.post("/api/devices/{device_id}/objects/{key}/write")
    async def write(device_id: int, key: str, req: WriteReq):
        try:
            await engine.write(device_id, key, req.value, req.priority)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise _bad(e)
        return {"ok": True}

    @r.post("/api/devices/{device_id}/objects/{key}/relinquish")
    async def relinquish(device_id: int, key: str, req: RelinquishReq):
        try:
            await engine.relinquish(device_id, key, req.priority)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise _bad(e)
        return {"ok": True}

    @r.post("/api/devices/{device_id}/objects/{key}/oos")
    async def oos(device_id: int, key: str, req: OosReq):
        try:
            engine.set_oos(device_id, key, req.out_of_service)
        except KeyError as e:
            raise HTTPException(404, str(e))
        return {"ok": True}

    @r.post("/api/devices/{device_id}/objects/bulk")
    async def bulk(device_id: int, req: BulkReq):
        """One action on many points; points it does not fit are skipped and listed, the rest still happen."""
        if req.action == "oos" and req.out_of_service is None:
            raise HTTPException(400, "out_of_service is required for action oos")
        if req.action == "write" and req.value is None:
            raise HTTPException(400, "value is required for action write")
        try:
            async with engine.config_lock:  # reads, changes and reloads the config (sme-sim-common#42)
                return await bulk_action(engine, store, device_id, req.action, req.keys, value=req.value,
                                         priority=req.priority, out_of_service=req.out_of_service,
                                         behavior=req.behavior)
        except KeyError as e:
            raise HTTPException(404, str(e))

    @r.put("/api/devices/{device_id}/objects/{key}/behavior", deprecated=True)
    async def put_behavior(device_id: int, key: str, req: BehaviorReq):
        """Deprecated alias of sme-sim-common's ``PUT /api/devices/{id}/points/{key}/behavior`` (0.6 path)."""
        spec = req.behavior
        if req.yaml is not None:
            try:
                spec = yaml.safe_load(req.yaml) if req.yaml.strip() else None
            except yaml.YAMLError as e:
                raise HTTPException(400, f"YAML: {e}")
        try:
            spec = validate_behavior(spec)
            async with engine.config_lock:  # as the common behavior PUT (sme-sim-common#42)
                return {"ok": True, **await behavior_apply_hook(engine, device_id, key, spec)}
        except KeyError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise _bad(e)

    @r.get("/api/devices/{device_id}/objects/{key}/properties")
    async def get_properties(device_id: int, key: str):
        """All properties of an object (key ``type:instance``; ``device:<id>`` for the device object)."""
        try:
            return engine.properties(device_id, key)
        except KeyError as e:
            raise HTTPException(404, str(e))

    @r.put("/api/devices/{device_id}/objects/{key}/properties/{prop}")
    async def put_property(device_id: int, key: str, prop: str, req: WriteReq):
        """Write one basic-typed property through the same path as a BACnet WriteProperty."""
        async with engine._lock:
            try:
                await engine.write_property(device_id, key, prop, req.value, req.priority)
            except KeyError as e:
                raise HTTPException(404, str(e))
            except Exception as e:
                raise _bad(e)
        return {"ok": True}

    @r.post("/api/devices/{device_id}/objects/{key}/ack")
    async def acknowledge(device_id: int, key: str):
        try:
            engine.acknowledge(device_id, key)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise _bad(e)
        return {"ok": True}

    @r.post("/api/devices/{device_id}/dcc")
    async def dcc(device_id: int, req: DccReq):
        try:
            engine.set_dcc(device_id, req.state)
        except KeyError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise _bad(e)
        return {"ok": True}

    # ---- request log (incoming BACnet requests; /ws pushes {"type": "requests", ...} at most once a second)

    @r.get("/api/requests")
    async def requests(since: int = 0):
        rl = engine.reqlog
        return {"entries": [e for e in rl.entries if e["seq"] > since], **rl.stats()}

    @r.delete("/api/requests")
    async def requests_clear():
        engine.reqlog.clear()
        return {"ok": True}

    # ---- configuration (GET|PUT /api/config, save and the xlsx routes are sme-sim-common's)

    @r.get("/api/config/export")
    async def export(format: str = "yaml"):
        if format == "json":
            body, mt, ext = engine.config.model_dump_json(indent=2, exclude_none=True), "application/json", "json"
        elif format == "ede":
            try:
                body = export_ede_zip(engine.config)
            except ValueError as e:
                raise _bad(e)
            mt, ext = "application/zip", "ede.zip"
        elif format == "yaml":
            body, mt, ext = dump_yaml(engine.config), "application/x-yaml", "yaml"
        else:
            raise HTTPException(400, f"unknown format {format!r} (yaml, json, ede; Excel: GET /api/config/xlsx)")
        return Response(body, media_type=mt,
                        headers={"Content-Disposition": f'attachment; filename="sme-bacnet-sim-config.{ext}"'})

    @r.get("/api/network")
    async def get_network():
        return {**network_view(engine), "interfaces": await asyncio.to_thread(list_interfaces)}

    @r.put("/api/network")
    async def put_network(data: Dict[str, Any] = Body(...)):
        try:
            async with engine.config_lock:  # reads, changes, reloads and writes the config (sme-sim-common#42)
                return await apply_network(engine, data)
        except (ValueError, ValidationError) as e:
            raise _bad(e)

    # ---- objects of a device (add / duplicate / delete / edit of devices: the common routes)

    @r.get("/api/devices/{device_id}/objects/config")
    async def objects_config(device_id: int, keys: str = ""):
        """Expanded object configs (template objects included), optionally only ``keys`` (comma separated)."""
        want = [k for k in keys.split(",") if k]
        objs = {f"{o.type}:{o.instance}": o for o in expand_device(device_cfg(device_id))}
        missing = [k for k in want if k not in objs]
        if missing:
            raise HTTPException(404, f"no object {', '.join(missing)} on device {device_id}")
        return [objs[k].model_dump(exclude_none=True) for k in (want or objs)]

    @r.post("/api/devices/{device_id}/objects/paste")
    async def paste(device_id: int, req: PasteReq):
        async with engine.config_lock:  # reads, changes and reloads the config (sme-sim-common#42)
            return await _paste(device_id, req)

    async def _paste(device_id: int, req: PasteReq):
        dev = device_cfg(device_id)
        try:
            new, rejected = paste_objects(dev, req.objects)
        except ValueError as e:
            raise _bad(e)
        for x in rejected:
            engine.log("error", f"paste to device {device_id}: {x['name']} rejected: {x['reason']}")
        if new:
            data = cfg_copy()
            d = next(x for x in data["devices"] if x["device_id"] == device_id)
            d["objects"] = [*d.get("objects", []), *(o.model_dump(exclude_none=True) for o in new)]
            names = {o.name for o in new}
            if d.get("removed"):
                d["removed"] = [n for n in d["removed"] if n not in names] or None
            try:
                cfg = SimConfig.model_validate(data)
            except ValidationError as e:
                raise _bad(e)
            await apply(cfg)
            engine.log("config", f"device {device_id}: pasted {', '.join(o.name for o in new)}")
        return {"ok": True, "pasted": [{"name": o.name, "key": f"{o.type}:{o.instance}"} for o in new],
                "rejected": rejected}

    return r


# ---- sme-sim-common hooks

def _used_ids(engine: Engine) -> set:
    cfg = engine.config
    used = {d.device_id for d in cfg.devices}
    if cfg.network.router.device_id is not None:
        used.add(cfg.network.router.device_id)
    return used


def create_hook(engine: Engine, body: Dict[str, Any]) -> Dict[str, Any]:
    """``POST /api/devices`` without a ``device_id``: the first free id from 1001, skipping the ids of devices
    deleted within the undo period (their undo would conflict with the new device, #43)."""
    if body.get("device_id"):
        return body
    deleted = engine.__dict__.get("_deleted_ids") or {}
    now = time.monotonic()
    for k in [k for k, t in deleted.items() if now - t > UNDO_TTL]:
        del deleted[k]
    used, n = _used_ids(engine) | set(deleted), 1001
    while n in used:
        n += 1
    return {**body, "device_id": n}


def simulation_hook(engine: Engine, rest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """``POST /api/simulation`` ``{"set_time": ISO 8601}`` (naive = local time) moves the simulated clock."""
    unknown = sorted(set(rest) - {"set_time"})
    if unknown:
        raise ValueError(f"unknown field(s): {', '.join(unknown)} (running, time_scale, set_time)")
    if "set_time" not in rest:
        return None
    ts = datetime.datetime.fromisoformat(str(rest["set_time"]).replace("Z", "+00:00")).timestamp()
    engine.set_clock(ts, "web UI")
    return {k: v for k, v in engine.config.simulation.model_dump().items() if k not in ("running", "time_scale")}


def import_ede(engine: Engine, files: Dict[str, bytes]) -> Tuple[Optional[SimConfig], List[Any], None, Any]:
    """EDE import: main CSV (+ state-text CSV) or a zip of both. The 4th item locates an error of the imported
    configuration at its CSV line (sme-sim-common ``locate``, #44)."""
    locations: Dict[str, Any] = {}
    try:
        cfg, warnings = import_ede_files(files, base=engine.config, locations=locations)
    except EdeImportError as e:  # #47: unreadable numeric cells -> 400 with CSV / row / column per cell
        return None, list(e.errors), None, None
    return cfg, warnings, None, make_locator(locations, cfg)


def import_workbook(engine: Engine, files: Dict[str, bytes]) -> Tuple[Optional[SimConfig], List[Any], None, Any]:
    """Excel import (the first file, like sme-sim-common's own): the 4th item locates an error of the imported
    configuration at its sheet / row / column (sme-sim-common ``locate``, #44)."""
    cfg, messages, locations = import_xlsx_located(next(iter(files.values())), engine.config)
    return cfg, messages, None, make_locator(locations, cfg)


def import_text(engine: Engine, files: Dict[str, bytes]) -> Tuple[SimConfig, List[str], str]:
    """YAML / JSON import: the file text becomes the config text (comments kept)."""
    if len(files) != 1:
        raise ValueError("YAML / JSON import takes a single file")
    (name, data), = files.items()
    text = data.decode("utf-8-sig")
    return parse_text(text, "json" if name.lower().endswith(".json") else None), [], text


IMPORT_HOOKS = {".xlsx": import_workbook, ".csv": import_ede, ".zip": import_ede, ".yaml": import_text, ".yml": import_text,
                ".json": import_text}


async def behavior_apply_hook(engine: Engine, device_id: int, key: str, spec: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """sme-sim-common ``PUT /api/devices/{id}/points/{type:instance}/behavior``: replace an object's behavior at run
    time; kept in the config (Save persists it)."""
    async with engine._lock:
        engine.set_behavior(device_id, key, spec)
    return {"behavior": engine.point(device_id, key).cfg.behavior}


def create_app(engine: Engine, *, manage_engine: bool = True):
    store = UndoStore()  # shared with sme-sim-common: device delete / import undo there, bulk point delete here
    app = make_base_app(engine, static_dir=STATIC, product_routers=[bacnet_router(engine, store)],
                         title="SME BACnetSim", version=__version__, config_model=SimConfig,
                         xlsx=SCHEMA, templates=REGISTRY, devices_attr="devices", device_key="device_id",
                         key_type=int, create_hook=create_hook, duplicate_hook=duplicate_hook,
                         simulation_hook=simulation_hook, import_hooks=IMPORT_HOOKS, manage_engine=manage_engine,
                         undo_store=store, device_capture_hook=capture_device, device_restore_hook=restore_device,
                         behavior_apply_hook=behavior_apply_hook,
                         config_errors={"locate": locate_build_error})
    _product_version_index(app)
    return app


def _product_version_index(app) -> None:
    """Wrap sme-sim-common's ``GET /`` so the page also gets :data:`PRODUCT_VERSION_TOKEN` replaced by the product
    version; an upgrade then changes the ``/static/...?v=`` URLs and the browser fetches the new app.js / style.css
    (#36). The page itself is already served with ``Cache-Control: no-cache``."""
    from starlette.responses import HTMLResponse
    from starlette.routing import Route

    for route in app.router.routes:
        if isinstance(route, Route) and route.path == "/" and "GET" in (route.methods or ()):
            common_index = route.endpoint

            async def index(request):
                resp = await common_index(request)
                if not isinstance(resp, HTMLResponse):
                    return resp
                html = resp.body.decode("utf-8").replace(PRODUCT_VERSION_TOKEN, __version__)
                return HTMLResponse(html, headers={"Cache-Control": resp.headers.get("cache-control", "no-cache")})

            app.router.routes.insert(0, Route("/", index, methods=["GET"]))
            return
