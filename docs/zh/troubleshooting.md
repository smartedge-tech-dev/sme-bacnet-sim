# 故障排查

先确认请求有没有到达。状态栏的 **请求/60秒** 是最近 60 秒收到的 BACnet 请求数；*视图 → 请求日志…* 列出每条
请求的来源、目标设备、服务、对象 / 属性和结果（ACK、Error class:code、Reject、Abort）。如果客户端在运行却什么
都没显示，说明报文没有到达模拟器，请按下面"找不到设备"逐项检查。启动几分钟后仍未收到任何请求时，状态栏会显示
指向本页的提示链接（没有客户端时这是正常状态）。

## 找不到设备（Who-Is 没有 I-Am 回复）

- **客户端在同一台 PC 上**：在 Windows 上，同一台机器上的客户端可能收不到广播回复（Who-Is / I-Am），单播则正常。
  请把客户端运行在另一台机器上，或让模拟器与客户端绑定不同的网卡，或设置 `network.mode: bbmd` 并将客户端注册为
  foreign device。
- **UDP 端口不同**：Who-Is / I-Am 广播发往模拟器的端口（默认 47808）。绑定在其他端口（如 47809）的客户端收不到
  I-Am 广播。请两端使用同一端口，或把客户端注册为模拟器的 foreign device（`network.mode: bbmd`）。收到来自其他
  端口的 Who-Is 时，状态栏会显示该客户端。
- **防火墙**：放行模拟器的 UDP 47808（或所配置的端口）入站（在 Windows 上，首次启动时关掉防火墙询问框会导致被
  阻止）。Web UI 端口（8080）是 TCP，与此无关。
- **网卡选错**：`ip: auto` 会选择默认路由所在的网卡。有多块网卡的机器（VPN、Wi-Fi + 有线、Hyper-V / WSL 虚拟
  交换机）请在 *编辑 → BACnet 网络…* 或用 `--ip` 选对网卡。状态栏显示当前绑定地址；回环地址（`127.0.0.1`）
  只有本机能访问。
- **Docker**：默认 bridge 网络下，局域网的广播到不了容器。请使用 `network_mode: host`（Linux），见
  [快速开始](quick-start.md#docker)。
- **网络号**：模拟设备位于路由器设备后面的虚拟网络（默认 100）上，客户端必须支持经路由的设备（`100:1`、
  `100:2` …）。忽略路由器的客户端只能看到路由器设备。

## 跨网段

广播不会穿过 IP 路由器。可以在每个网段放一个 BBMD（模拟器设 `network.mode: bbmd`，对端配置 BDT），或把客户端
注册为模拟器的 foreign device，或把模拟器注册为现有 BBMD 的 foreign device，见 [Foreign device](foreign-device.md)。

## 端口被占用

同一个地址上的 UDP 47808 只能被一个程序绑定（另一个模拟器、绑定 47808 的 BACnet 客户端、网关上的 BACnet 协议栈等）。

- **Web UI**（*编辑 → BACnet 网络…*）：对话框在应用前检查端口，并报告"UDP ... is in use or cannot be bound"；
  运行中的协议栈不变。
- **命令行**：以退出码 1 中止启动，并输出
  `BACnet port error: network.port: UDP <ip>:<port> is in use or cannot be bound (...)`。用 SO_REUSEPORT 共享端口的
  其他程序（如 Linux / macOS 上同一地址和端口的第二个模拟器）也会被检出。请用
  `--bacnet-port 47809` 换端口，或先停掉占用端口的程序。
- **HTTP API**：`PUT /api/network`、`PUT /api/config` 和导入以同样的消息返回 400，并保留运行中的绑定、配置和文件。
- `clone` 会以明确的错误停止，见 [克隆](cloning.md#bacnet)。

## 写入不生效

请求日志会显示写入是否到达以及模拟器的回复。

- **优先级数组**：可命令对象的 Present_Value 取优先级最高的非 NULL 槽位。优先级 16 的写入胜不过已有的优先级 8
  的值；请释放（写 NULL）更高的槽位，或用更高的优先级写入。
- **Out_Of_Service**：为 false 时，输入由行为驱动，写入的值会在下一个 tick 被覆盖；请先设 Out_Of_Service = true。
- **DeviceCommunicationControl disable**：设备会忽略除 DeviceCommunicationControl 和 ReinitializeDevice 以外的
  一切请求；请求日志显示 `ignored (DCC disable)`。见 [设备管理](device-management.md)。
- **Error / Reject**：结果列显示 class 和 code（如 `property:write-access-denied`）。

## 收不到 COV 通知

- **COV 增量**：模拟量只有变化量达到 COV_Increment 时才通知；默认值见 [设备管理](device-management.md)，
  可按对象设置 `cov_increment`。
- **订阅寿命**：订阅在 lifetime 到期后结束，客户端需要续订（请求日志里每条 SubscribeCOV 显示 `lifetime N` 或 `cancel`）。
- **仿真暂停或值不变**：没有变化就没有通知（订阅后的首次通知除外）。
- **DCC disable / disable-initiation** 期间通知停止。
