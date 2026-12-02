# 快速开始

有 Python 3.11 以上（Windows / Linux）时，从 PyPI 安装：

```powershell
pip install sme-bacnet-sim
sme-bacnet-sim
```

不带 `-c` 时使用 `~/.sme-bacnet-sim/config.yaml`（首次运行时由内置的演示配置生成）。
从源码检出运行：

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m sme_bacnet_sim --config configs/demo-building.yaml
```

![点位实时值与趋势图](../assets/screenshots/zh/overview.png)

打开 http://127.0.0.1:8080/ 。选项：

| 选项 | 含义 |
|---|---|
| `-c, --config FILE` | YAML/JSON 配置（默认为 `~/.sme-bacnet-sim/config.yaml`，首次启动时从内置的 `configs/demo-building.yaml` 复制，因此保存和网络设置不会改动内置演示配置；Docker 镜像以 `-c configs/demo-building.yaml` 启动） |
| `--ip 192.168.1.10/24` | BACnet/IP 使用的网卡地址（默认：自动检测，前缀长度取自网卡；取不到时为 /24） |
| `--bacnet-port 47808` | BACnet/IP UDP 端口 |
| `--foreign-bbmd 192.168.2.1[:47808]` | 作为 foreign device 注册到该 BBMD（优先于配置文件） |
| `--foreign-ttl 300` | foreign device 的 Time-to-Live（秒，优先于配置文件） |
| `--host 0.0.0.0 --http-port 8080` | Web UI 绑定地址（默认仅限 localhost） |
| `--browser` | 启动时在浏览器中打开 Web UI（默认不打开；默认为 `--no-browser`） |
| `--templates-dir DIR` | 用户设备模板目录（默认：`$SME_BACNET_SIM_TEMPLATES` 或 `~/.sme-bacnet-sim/templates`） |
| `-v, --verbose` | 调试日志 |
| `--version` | 显示版本并退出 |
| `validate CONFIG`（子命令） | 不启动模拟器，只检查配置文件（有错误时退出码为 2） |

## 连接 BACnet 客户端

客户端会在 `<ip>:47808` 看到路由器（`device 4194000`），并通过它路由访问地址形如 `100:1`、`100:2` 的模拟设备（网络 100，MAC 1、2……）。在 Yabe 中：*Add device → BACnet/IP over UDP*，然后执行 *Who-Is*。

> **同一台 PC 的注意事项：** 在 Windows 上，同一台机器上的客户端可能收不到广播回复（Who-Is/I-Am），单播则正常。请把客户端运行在另一台机器上，或让模拟器与客户端绑定不同的网卡，或设置 `network.mode: bbmd` 并将客户端注册为 foreign device。

> **客户端使用其他 UDP 端口：** Who-Is / I-Am 广播发往模拟器的端口（默认 47808）。绑定在其他端口（如 47809）的客户端
> 收不到 I-Am 广播，因此发现不了设备。请让两边使用同一端口，或设置 `network.mode: bbmd` 并把客户端作为 foreign device
> 注册到模拟器（`<模拟器 IP>:47808`），I-Am 应答会转发给客户端。

> 更多原因与解决办法（防火墙、网卡、Docker、端口占用、写入、COV）：[故障排查](troubleshooting.md)。*视图 → 请求日志…* 可查看模拟器收到的每条请求。

## 在 Web 界面设置网络

*编辑 → BACnet 网络…*（或点击状态栏的 BACnet/IP 地址）可以修改网卡（按名称和地址/前缀列出，或选*自动检测*）、UDP 端口、
IP 侧与虚拟网络号、路由器设备 ID 和运行模式（普通 / BBMD / foreign device：BBMD 地址与 TTL）。*应用* 时先校验设置
（是否为本机地址、UDP 端口是否空闲、网络号是否不同、设备 ID 是否唯一），然后无需重启即重新绑定 BACnet/IP，
并把 `network:` 部分写回配置文件（只改写有变化的键，因此 `network:` 内的注释、其他部分和未保存的修改都保持不变）。
`--ip` / `--bacnet-port` 等命令行选项在下次启动时仍然优先。修改后客户端需要重新发现设备。
Not supported：关闭 Read-Property-Multiple 或分段（segmentation）支持（始终开启）。

**未保存的修改**：配置修改（设备和对象的添加 / 删除 / 编辑、配置文本、导入、行为、会保存在配置中的客户端写入，如调度内容）会在页眉显示 *未保存* 标记，并启用 *保存配置*（点击标记也会保存）。有未保存的修改时关闭或刷新页面会先确认。仿真值和对 Present_Value 的写入属于运行时状态，不计入。网络设置的 *应用* 会直接写入自己的部分，因此已保存的配置仍保持已保存状态。

**保存会保留文件排版**：*保存* 把配置修改（Web 界面中的编辑、行为、调度 / 日历 / Notification Class 的编辑、删除及其撤销、粘贴、Excel / EDE 导入、BACnet 客户端通过 CreateObject / DeleteObject 创建或删除的对象）合并进配置文件的当前文本，因此注释、键顺序、引号和 flow / block 风格保持不变，只有修改过的行不同；默认值不会被写出。`.json` 配置保存后仍是 JSON（无法用 JSON 表示的配置，如 NaN、无穷大或非字符串键，会以 400 拒绝）。CRLF 换行和 UTF-8 BOM 会被保留，网络设置写回时也一样。暂停或修改时间倍率不算配置修改，导入未经修改的 Excel 导出文件也不会变为未保存。`--ip` / `--bacnet-port` 等命令行网络覆盖只作用于运行中的协议栈：不会把配置标记为未保存，保存时也保留文件中原有的网络设置值。未指定配置文件启动时，页眉标记显示 *未保存到文件*。

![BACnet 网络设置（无需重启即可生效）](../assets/screenshots/zh/network.png)

## Docker

```bash
docker run --rm --network host -e TZ=Asia/Tokyo ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver>
```

Who-Is / I-Am 广播需要 `--network host`（Linux）。不指定 `TZ` 时容器时钟为 UTC，排程和界面时钟也按 UTC 计算
（镜像已包含 tzdata）。
