---
title: Free BACnet/IP device simulator with a web UI
description: Free, open-source BACnet/IP device simulator (BACnet server emulator) with a live web UI for Windows, Linux and Docker. Test a BMS, EMS or gateway without real BACnet devices.
---

# SME BACnetSim


A free, open-source BACnet/IP device simulator (a BACnet server / device emulator) with a live web UI,
for Windows, Linux and Docker. Simulate lighting controllers, air conditioners, AHUs,
power meters, sensors, PV inverters — or any device you describe in YAML — and watch their values change
in the browser while a real BACnet client (Yabe, Niagara, your own EMS…) reads and commands them.

![Live point values and trend chart](../assets/screenshots/en/live.gif)

Built on [bacpypes3](https://github.com/JoelBender/BACpypes3) (asyncio BACnet stack, supports BACnet/IP,
IPv6 and BACnet/SC) and FastAPI. No front-end build step.

SME BACnetSim is free and MIT-licensed, developed by [smart-edge (智届科技)](https://smartedge-tech.com) —
custom development is available, see [Commercial support & custom development](commercial-support.md).

## Features

- **BACnet/IP server with a built-in router** — many simulated devices on one UDP port, all found with one Who-Is; BBMD and foreign-device registration for other subnets ([details](foreign-device.md))
- **Commandable points** — analog / binary / multi-state inputs, outputs and values with a 16-level priority array, relinquish, out-of-service and COV ([details](objects.md))
- **More object types** — accumulators, pulse converters, loops, files, programs, trend logs, schedules, calendars and life safety points / zones ([details](objects.md))
- **Alarms and events** — intrinsic and algorithmic reporting, notification classes, acknowledge, alarm / event / enrollment summaries ([details](alarms.md))
- **Device management services** — SubscribeCOV(Property), WritePropertyMultiple, Create / DeleteObject, ReadRange, file access, DeviceCommunicationControl, ReinitializeDevice, time sync, text messages, private transfer ([details](device-management.md))
- **Realistic behaviors** — sine, random walk, expressions, first-order lag, counters, pulses and CSV replay on a scalable simulated clock ([details](behaviors-templates.md))
- **Live web UI** — values over WebSocket, trend charts, property inspector, alarm list, event log, network settings applied without a restart; English / 日本語 / 简体中文, light and dark theme ([details](quick-start.md))
- **Bring your site** — YAML / JSON config, device templates, EDE and Excel point-list import / export, read-only cloning of real devices and recording values for replay ([details](cloning.md))
- **Automation-ready** — HTTP + WebSocket API, `sme-bacnet-sim validate` for config files ([details](http-api.md))
- **Runs anywhere** — Windows exe, Python 3.11+ on Windows / Linux, multi-arch Docker image (amd64, arm64, arm/v7) with offline archives ([details](quick-start.md))

## Typical uses

- **Test a BACnet client without hardware.** Point your BMS, EMS, gateway or SCADA driver at the simulator
  instead of real controllers.
- **Reproduce a site on your desk.** [Clone real devices](cloning.md), or import an [EDE file](ede.md) or an
  [Excel point list](excel.md).
- **Demos, training and automated tests.** Run it with Python or Docker and drive it through the
  [HTTP API](http-api.md).

## More simulators from smart-edge

SME BACnetSim is one of a series of free, MIT-licensed protocol simulators by smart-edge. They share the
same web UI and conventions, so what you learn in one carries over to the others.

| Simulator | What it simulates | Docs |
|---|---|---|
| **SME BACnetSim** (this project) | BACnet/IP device simulator | [Docs](https://smartedge-tech-dev.github.io/sme-bacnet-sim/) |
| [SME ModbusSim](https://github.com/smartedge-tech-dev/sme-modbus-sim) | Modbus TCP / RTU / UDP / TLS slave (server) simulator | [Docs](https://smartedge-tech-dev.github.io/sme-modbus-sim/) |
| [SME OCPPSim](https://github.com/smartedge-tech-dev/sme-ocpp-sim) | OCPP 1.6J / 2.0.1 charging station (charge point) simulator | [Docs](https://smartedge-tech-dev.github.io/sme-ocpp-sim/) |

All open-source tools from smart-edge: <https://smartedge-tech.com/open-source/>
