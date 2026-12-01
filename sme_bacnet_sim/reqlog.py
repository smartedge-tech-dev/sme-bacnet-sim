"""BACnet request log: every service request the simulator receives, for the web UI (issue #21).

The hook sits at the application service dispatch: ``RequestLogMixin.indication`` wraps bacpypes3's
``Application.indication`` (which calls the ``do_<Service>Request`` helpers) and ``response`` records the answer
(ACK / Error / Reject / Abort) of the request being handled. bacpypes3 has no hook of its own there.

Cost per request is a dict with a few ``str()`` calls; the WebSocket gets at most one ``requests`` message per
second with at most ``PUSH_MAX`` entries (the rest are counted as ``skipped`` and stay readable with
``GET /api/requests``), so a client polling hundreds of points per second does not flood the browser.
"""

from __future__ import annotations

import asyncio
import contextvars
import ipaddress
import os
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional, Tuple

from bacpypes3.apdu import AbortPDU, ComplexAckPDU, ConfirmedRequestPDU, Error, ErrorPDU, RejectPDU, SimpleAckPDU
from bacpypes3.pdu import Address
from bacpypes3.primitivedata import TagClass

CAPACITY = 2000      # ring buffer size
PUSH_MAX = 100       # entries per WebSocket message
FLUSH_S = 1.0        # WebSocket push interval while requests arrive
DECAY_S = 5.0        # push interval of the 60 s counter after requests stopped
DEDUP_S = 0.3        # one broadcast request reaches the router and every device: log it once

_BROADCAST = (Address.localBroadcastAddr, Address.remoteBroadcastAddr, Address.globalBroadcastAddr)
_CURRENT: contextvars.ContextVar[Optional[Dict[str, Any]]] = contextvars.ContextVar("reqlog_entry", default=None)


def _oid(v: Any) -> str:
    try:
        return f"{v[0]},{v[1]}"
    except Exception:  # noqa: BLE001
        return str(v)


def _src(addr: Any) -> str:
    """Source address; a routed BACnet/IP station (SNET + 6-byte SADR) as ``net:ip:port``."""
    net, mac = getattr(addr, "addrNet", None), getattr(addr, "addrAddr", None)
    if net is not None and mac and len(mac) == 6:
        return f"{net}:{'.'.join(str(b) for b in mac[:4])}:{int.from_bytes(mac[4:6], 'big')}"
    return str(addr)


def _value(any_value: Any) -> Optional[str]:
    """First application-tagged value of a WriteProperty ``Any`` (constructed values: a short marker)."""
    try:
        tags = [t for t in any_value.tagList.tagList if t.tag_class == TagClass.application]
        if len(tags) == 1:
            v = tags[0].app_to_object()
            return str(v.value if hasattr(v, "value") and not isinstance(v, (str, int, float)) else v)
        return f"({len(tags)} values)"
    except Exception:  # noqa: BLE001
        return None


def _details(svc: str, apdu: Any) -> Dict[str, Any]:
    """Object / property / value / priority of the common services ("" when the service has none)."""
    d: Dict[str, Any] = {}
    oid = (getattr(apdu, "objectIdentifier", None) or getattr(apdu, "monitoredObjectIdentifier", None)
           or getattr(apdu, "eventObjectIdentifier", None))
    if oid is not None:
        d["obj"] = _oid(oid)
    prop = getattr(apdu, "propertyIdentifier", None)
    if prop is None and getattr(apdu, "monitoredPropertyIdentifier", None) is not None:
        prop = apdu.monitoredPropertyIdentifier.propertyIdentifier
    if prop is not None:
        idx = getattr(apdu, "propertyArrayIndex", None)
        d["prop"] = str(prop) + (f"[{idx}]" if idx is not None else "")
    if svc == "WriteProperty":
        d["val"] = _value(apdu.propertyValue)
        if apdu.priority:
            d["prio"] = int(apdu.priority)
    elif svc == "ReadPropertyMultiple":
        specs = apdu.listOfReadAccessSpecifications or []
        if specs:
            first = specs[0]
            props = [str(r.propertyIdentifier) for r in first.listOfPropertyReferences or []]
            d["obj"] = _oid(first.objectIdentifier) + (f" (+{len(specs) - 1})" if len(specs) > 1 else "")
            d["prop"] = ", ".join(props[:3]) + (" …" if len(props) > 3 else "")
    elif svc == "WritePropertyMultiple":
        specs = apdu.listOfWriteAccessSpecifications or []
        if specs:
            d["obj"] = _oid(specs[0].objectIdentifier) + (f" (+{len(specs) - 1})" if len(specs) > 1 else "")
    elif svc == "WhoIs":
        lo, hi = apdu.deviceInstanceRangeLowLimit, apdu.deviceInstanceRangeHighLimit
        if lo is not None:
            d["val"] = f"{lo}-{hi}"
    elif svc == "WhoHas":
        o = apdu.object
        d["val"] = str(o.objectName) if o.objectName is not None else _oid(o.objectIdentifier)
    elif svc in ("SubscribeCOV", "SubscribeCOVProperty"):
        d["val"] = "cancel" if apdu.issueConfirmedNotifications is None else f"lifetime {apdu.lifetime or 0}"
    elif svc == "DeviceCommunicationControl":
        d["val"] = str(apdu.enableDisable)
    return d


def _result(apdu: Any) -> str:
    if isinstance(apdu, (SimpleAckPDU, ComplexAckPDU)):
        return "ACK"
    if isinstance(apdu, RejectPDU):
        return f"Reject {apdu.apduAbortRejectReason}"
    if isinstance(apdu, AbortPDU):
        return f"Abort {apdu.apduAbortRejectReason}"
    if isinstance(apdu, Error):
        return f"Error {apdu.errorClass}:{apdu.errorCode}"
    if isinstance(apdu, ErrorPDU):  # service-specific error sequences (WritePropertyMultipleError ...)
        try:
            e = apdu.errorType
            return f"Error {e.errorClass}:{e.errorCode}"
        except Exception:  # noqa: BLE001
            return "Error"
    return type(apdu).__name__


def static_hints(bind: str) -> List[Dict[str, str]]:
    """Setup problems visible without any traffic (info only; the UI shows them while nothing has arrived)."""
    hints: List[Dict[str, str]] = []
    ip = bind.split("/")[0].rsplit(":", 1)[0] if bind else ""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return hints
    if addr.is_loopback:
        hints.append({"code": "loopback", "ip": ip})
    elif addr.is_unspecified:
        hints.append({"code": "any", "ip": ip})
    # Docker's bridge networks use 172.16.0.0/12; with network_mode: host the container sees the host's addresses
    if os.path.exists("/.dockerenv") and addr in ipaddress.ip_network("172.16.0.0/12"):
        hints.append({"code": "docker", "ip": ip})
    return hints


class RequestLog:
    def __init__(self, engine: Any) -> None:
        self.engine = engine
        self.entries: Deque[Dict[str, Any]] = deque(maxlen=CAPACITY)
        self.total = 0
        self.seq = 0
        self.started = time.time()
        self.port_hint: Optional[Dict[str, str]] = None
        self._pending: List[Dict[str, Any]] = []
        self._buckets: Deque[List[int]] = deque()  # [second, count] for the last 60 s
        self._dedup: Dict[Tuple[str, str], float] = {}
        self._handle: Optional[asyncio.TimerHandle] = None
        self._last_rate = -1

    # ---- recording

    def begin(self, dev: Optional[int], apdu: Any, res: Optional[str] = None) -> Optional[Dict[str, Any]]:
        now = time.time()
        svc = type(apdu).__name__
        svc = svc[:-7] if svc.endswith("Request") else svc
        src = _src(apdu.pduSource)
        dest = apdu.pduDestination
        if not isinstance(apdu, ConfirmedRequestPDU) and dest is not None and dest.addrType in _BROADCAST:
            key = (src, svc)
            if now - self._dedup.get(key, 0.0) < DEDUP_S:
                return None
            if len(self._dedup) > 256:
                self._dedup.clear()
            self._dedup[key] = now
            dev = None  # broadcast: every device got it
            if svc == "WhoIs":
                self._check_port(apdu.pduSource)
        try:
            det = _details(svc, apdu)
        except Exception:  # noqa: BLE001 - logging must never break request handling
            det = {}
        e: Dict[str, Any] = {"t": now, "src": src, "dev": dev, "svc": svc, **det}
        if res is not None:
            e["res"] = res
        elif not isinstance(apdu, ConfirmedRequestPDU):
            e["res"] = ""
        return e

    def commit(self, e: Optional[Dict[str, Any]]) -> None:
        if e is None:
            return
        e.setdefault("res", "no response")
        self.seq += 1
        self.total += 1
        e["seq"] = self.seq
        self.entries.append(e)
        self._pending.append(e)
        sec = int(e["t"])
        if self._buckets and self._buckets[-1][0] == sec:
            self._buckets[-1][1] += 1
        else:
            self._buckets.append([sec, 1])
        self._schedule(FLUSH_S)

    def _check_port(self, src: Any) -> None:
        tup = getattr(src, "addrTuple", None)
        if self.port_hint is not None or not tup or getattr(src, "addrNet", None) is not None:
            return
        port = self.engine.config.network.port
        if tup[1] != port:
            self.port_hint = {"code": "port", "source": str(src), "port": str(port)}

    # ---- counters / push

    def rate60(self) -> int:
        cut = int(time.time()) - 60
        while self._buckets and self._buckets[0][0] <= cut:
            self._buckets.popleft()
        return sum(c for _, c in self._buckets)

    def hints(self) -> List[Dict[str, str]]:
        out = static_hints(self.engine.bind_address)
        if self.port_hint:
            out.append(self.port_hint)
        return out

    def stats(self) -> Dict[str, Any]:
        return {"total": self.total, "rate60": self.rate60(), "uptime": round(time.time() - self.started, 1),
                "capacity": CAPACITY, "hints": self.hints()}

    def _schedule(self, delay: float) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:  # no loop (tests calling commit directly)
            return
        if self._handle is not None:
            if self._handle.when() <= loop.time() + delay:
                return
            self._handle.cancel()  # a slow counter-decay push is due: new entries go out sooner
        self._handle = loop.call_later(delay, self._flush)

    def _flush(self) -> None:
        self._handle = None
        batch, self._pending = self._pending, []
        rate = self.rate60()
        if batch or rate != self._last_rate:
            self._last_rate = rate
            self.engine.publish({"type": "requests", "entries": batch[-PUSH_MAX:],
                                 "skipped": max(0, len(batch) - PUSH_MAX), **self.stats()})
        if rate:
            self._schedule(DECAY_S)

    def clear(self) -> None:
        self.entries.clear()
        self._pending.clear()


class RequestLogMixin:
    """Mix into a bacpypes3 ``Application`` (before it in the bases) whose ``engine`` has a ``reqlog``."""

    engine: Any

    def log_device_id(self) -> Optional[int]:
        return getattr(self, "sim_device_id", None)

    async def indication(self, apdu) -> None:
        e = self.engine.reqlog.begin(self.log_device_id(), apdu)
        token = _CURRENT.set(e)
        try:
            await super().indication(apdu)  # type: ignore[misc]
        finally:
            _CURRENT.reset(token)
            self.engine.reqlog.commit(e)

    async def response(self, apdu) -> None:
        e = _CURRENT.get()
        if e is not None and "res" not in e:
            e["res"] = _result(apdu)
        await super().response(apdu)  # type: ignore[misc]
