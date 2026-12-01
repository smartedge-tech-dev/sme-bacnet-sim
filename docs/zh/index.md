---
title: 免费 BACnet/IP 设备模拟器（仿真软件）
description: 免费开源的 BACnet/IP 设备模拟器（BACnet 仿真软件），带实时 Web UI，支持 Windows、Linux 和 Docker。无需真实设备即可测试 BMS、EMS 或网关等 BACnet 客户端。
---

# SME BACnetSim


一个免费开源（MIT）、带实时 Web UI 的 BACnet/IP 设备模拟器（BACnet 仿真软件），支持 Windows、Linux 和 Docker。可以模拟照明控制器、空调、AHU、电能表、传感器、光伏逆变器，或任何用 YAML 描述的设备，并在浏览器中观察它们的数值变化，同时由真实的 BACnet 客户端（Yabe、Niagara、你自己的 EMS……）读取和控制这些设备。

![点位实时值与趋势图](../assets/screenshots/zh/live.gif)

基于 [bacpypes3](https://github.com/JoelBender/BACpypes3)（asyncio BACnet 协议栈，支持 BACnet/IP、IPv6 和 BACnet/SC）和 FastAPI 构建。无需前端构建步骤。

SME BACnetSim 免费且采用 MIT 许可证，由 [smart-edge (智届科技)](https://smartedge-tech.com) 开发——可提供定制开发，详见 [商业支持与定制开发](commercial-support.md)。

## 功能特性

- **BACnet/IP 服务器 + 内置路由器** — 一个 UDP 端口承载多台设备，一次 Who-Is 即可全部发现；跨子网用 BBMD / Foreign Device 注册 ([详情](foreign-device.md))
- **可命令的点位** — Analog / Binary / Multi-state 的 Input、Output、Value，支持 16 级优先级数组、relinquish、out-of-service 和 COV ([详情](objects.md))
- **丰富的对象类型** — Accumulator、Pulse Converter、Loop、File、Program、Trend Log、Schedule、Calendar、Life Safety Point / Zone ([详情](objects.md))
- **报警与事件** — intrinsic / algorithmic reporting、Notification Class、确认、Alarm / Event / Enrollment Summary ([详情](alarms.md))
- **设备管理服务** — SubscribeCOV(Property)、WritePropertyMultiple、Create / DeleteObject、ReadRange、文件访问、DeviceCommunicationControl、ReinitializeDevice、时间同步、TextMessage、PrivateTransfer ([详情](device-management.md))
- **逼真的行为** — sine、random walk、表达式、一阶滞后、累计、脉冲和 CSV 回放，由可加速的模拟时钟驱动 ([详情](behaviors-templates.md))
- **实时 Web UI** — 数值经 WebSocket 推送、趋势图、属性面板、报警列表、事件日志、无需重启即可生效的网络设置；English / 日本語 / 简体中文，浅色 / 深色主题 ([详情](quick-start.md))
- **复现真实现场** — YAML / JSON 配置、设备模板、EDE 与 Excel 点表导入 / 导出、只读克隆真实设备、录制数值用于回放 ([详情](cloning.md))
- **便于自动化** — HTTP + WebSocket API，`sme-bacnet-sim validate` 检查配置文件 ([详情](http-api.md))
- **随处运行** — Windows exe、Python 3.11+（Windows / Linux）、多架构 Docker 镜像（amd64、arm64、arm/v7）及离线镜像包 ([详情](quick-start.md))

## 典型用途

- **无需硬件即可测试 BACnet 客户端。** 把 BMS、EMS、网关或 SCADA 驱动的连接目标从真实控制器换成模拟器即可。
- **在桌面上复现现场。** [克隆真实设备](cloning.md)，或导入 [EDE 文件](ede.md)、[Excel 点表](excel.md)。
- **演示、培训与自动化测试。** 用 Python 或 Docker 启动，并通过 [HTTP API](http-api.md) 驱动。

## smart-edge 模拟器系列

SME BACnetSim 是 smart-edge 免费、MIT 许可的协议模拟器系列之一。各模拟器共用同一套 Web UI 和操作方式，学会一个即可上手其他几个。

| 模拟器 | 模拟对象 | 文档 |
|---|---|---|
| **SME BACnetSim**（本项目） | BACnet/IP 设备模拟器 | [文档](https://smartedge-tech-dev.github.io/sme-bacnet-sim/zh/) |
| [SME ModbusSim](https://github.com/smartedge-tech-dev/sme-modbus-sim) | Modbus TCP / RTU / UDP / TLS 从站（Slave）模拟器 | [文档](https://smartedge-tech-dev.github.io/sme-modbus-sim/zh/) |
| [SME OCPPSim](https://github.com/smartedge-tech-dev/sme-ocpp-sim) | OCPP 1.6J / 2.0.1 充电桩模拟器 | [文档](https://smartedge-tech-dev.github.io/sme-ocpp-sim/zh/) |

smart-edge 全部开源工具：<https://smartedge-tech.com/zh/open-source/>
