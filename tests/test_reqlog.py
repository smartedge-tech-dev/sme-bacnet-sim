"""Request log (issue #21): incoming BACnet requests are recorded with their result and pushed over /ws.

Uses BACnet port 47910 / client port 47911.
"""

import asyncio

from bacpypes3.apdu import SubscribeCOVRequest
from bacpypes3.app import Application
from bacpypes3.local.device import DeviceObject
from bacpypes3.local.networkport import NetworkPortObject
from bacpypes3.pdu import Address
from bacpypes3.primitivedata import ObjectIdentifier
from fastapi.testclient import TestClient

from sme_bacnet_sim import reqlog
from sme_bacnet_sim.config import parse_text
from sme_bacnet_sim.engine import Engine, detect_ip
from sme_bacnet_sim.web import create_app

CONFIG = """
network: {ip: auto, port: 47910, virtual_network: 210, router: {device_id: 4194110}}
simulation: {tick_seconds: 0.2}
devices:
  - {device_id: 2101, name: AC-1, template: split_ac}
  - {device_id: 2102, name: Light-1, template: lighting}
"""


def test_request_log_records_services():
    asyncio.run(_run())


async def _run():
    engine = Engine(parse_text(CONFIG))
    await engine.start()
    q = engine.subscribe()
    ip = detect_ip()
    client = Application.from_object_list([
        DeviceObject(objectIdentifier=("device", 4194210), objectName="test-client", vendorIdentifier=999,
                     maxApduLengthAccepted=1476, segmentationSupported="segmented-both"),
        NetworkPortObject(f"{ip}:47911", objectIdentifier=("network-port", 1), objectName="ip"),
    ])
    try:
        await client.nsap.update_router_references(None, Address(f"{ip.split('/')[0]}:47910"), [210])
        iams = await client.who_is(address=Address("210:*"), timeout=1)
        ac = {i.iAmDeviceIdentifier[1]: i.pduSource for i in iams}[2101]
        await client.read_property(ac, ObjectIdentifier("analog-value,1"), "present-value")
        await client.write_property(ac, ObjectIdentifier("analog-value,1"), "present-value", 21.5, priority=8)
        try:
            await client.read_property(ac, ObjectIdentifier("analog-value,99"), "present-value")
        except BaseException:  # noqa: BLE001 - bacpypes3 errors are BaseException; the answer is what is logged
            pass
        await client.request(SubscribeCOVRequest(
            subscriberProcessIdentifier=1, monitoredObjectIdentifier=ObjectIdentifier("analog-value,1"),
            issueConfirmedNotifications=False, lifetime=60, destination=ac))
        await asyncio.sleep(1.3)  # one push interval

        entries = list(engine.reqlog.entries)
        by = {}
        for e in entries:
            by.setdefault(e["svc"], []).append(e)
        # the remote-broadcast Who-Is reaches both devices but is logged once, as a broadcast
        assert len(by["WhoIs"]) == 1 and by["WhoIs"][0]["dev"] is None and by["WhoIs"][0]["res"] == ""
        rp = by["ReadProperty"]
        assert rp[0]["dev"] == 2101 and rp[0]["obj"] == "analog-value,1" and rp[0]["prop"] == "present-value"
        assert rp[0]["res"] == "ACK"
        assert rp[1]["res"] == "Error object:unknown-object"
        wp = by["WriteProperty"][0]
        assert wp["res"] == "ACK" and wp["prio"] == 8 and wp["val"] == "21.5"
        assert by["SubscribeCOV"][0]["res"] == "ACK" and by["SubscribeCOV"][0]["val"] == "lifetime 60"
        assert "47911" in rp[0]["src"]

        st = engine.snapshot()["requests"]
        assert st["total"] == len(entries) and st["rate60"] == len(entries)
        # the routed Who-Is (SNET/SADR source) says nothing about the client's own port
        assert not any(h["code"] == "port" for h in st["hints"])

        msgs = []
        while not q.empty():
            m = q.get_nowait()
            if m["type"] == "requests":
                msgs.append(m)
        assert msgs and sum(len(m["entries"]) + m["skipped"] for m in msgs) == len(entries)
    finally:
        client.close()
        engine.unsubscribe(q)
        await engine.stop()


def test_push_is_throttled_and_capped():
    asyncio.run(_throttle())


class _FakeApdu:
    def __init__(self, i):
        self.pduSource = Address(f"192.168.0.10:{47808 + i % 2}")
        self.pduDestination = Address("192.168.0.2:47808")
        self.objectIdentifier = ("analog-value", i)
        self.propertyIdentifier = "present-value"


class ReadPropertyRequest(_FakeApdu):
    pass


async def _throttle():
    engine = Engine(parse_text(CONFIG))
    q = engine.subscribe()
    rl = engine.reqlog
    for i in range(reqlog.CAPACITY + 500):
        rl.commit(rl.begin(2101, ReadPropertyRequest(i), res="ACK"))
    assert len(rl.entries) == reqlog.CAPACITY and rl.total == reqlog.CAPACITY + 500
    assert q.empty()  # nothing pushed synchronously
    await asyncio.sleep(reqlog.FLUSH_S + 0.2)
    msgs = [q.get_nowait() for _ in range(q.qsize())]
    assert len(msgs) == 1
    m = msgs[0]
    assert len(m["entries"]) == reqlog.PUSH_MAX and m["skipped"] == reqlog.CAPACITY + 500 - reqlog.PUSH_MAX
    assert m["rate60"] == rl.total
    engine.unsubscribe(q)
    if rl._handle:
        rl._handle.cancel()

    with TestClient(create_app(engine, manage_engine=False)) as tc:
        r = tc.get("/api/requests", params={"since": rl.seq - 5}).json()
        assert len(r["entries"]) == 5 and r["total"] == rl.total
        assert tc.delete("/api/requests").json() == {"ok": True}
        assert tc.get("/api/requests").json()["entries"] == []


class WhoIsRequest:
    deviceInstanceRangeLowLimit = deviceInstanceRangeHighLimit = None

    def __init__(self, port):
        self.pduSource = Address(f"192.168.0.10:{port}")
        self.pduDestination = Address("*")


def test_port_hint():
    engine = Engine(parse_text(CONFIG))
    rl = engine.reqlog
    rl.commit(rl.begin(None, WhoIsRequest(47910)))
    assert rl.port_hint is None
    rl.commit(rl.begin(None, WhoIsRequest(47999)))
    assert rl.port_hint == {"code": "port", "source": "192.168.0.10:47999", "port": "47910"}
    assert rl.entries[-1]["dev"] is None and rl.entries[-1]["res"] == ""


def test_static_hints():
    assert reqlog.static_hints("127.0.0.1/8:47808")[0]["code"] == "loopback"
    assert reqlog.static_hints("0.0.0.0:47808")[0]["code"] == "any"
    assert reqlog.static_hints("192.168.1.5/24:47808") == [] or reqlog.os.path.exists("/.dockerenv")
