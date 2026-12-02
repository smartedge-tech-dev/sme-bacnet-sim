# HTTP API

| 方法 | 路径 | |
|---|---|---|
| GET | `/api/version` | `{name, version, common_version}` |
| GET | `/api/state` | 完整快照（`dirty`：运行中的配置有未保存的修改） |
| WS | `/ws` | 快照 + 数值变化 + 日志事件 + 保存后的 `{"type": "dirty", "dirty": false}` + `{"type": "requests", ...}`（请求日志，每秒最多一次） |
| GET | `/api/requests?since=0` | 请求日志：`seq` > `since` 的已接收 BACnet 请求（2000 条环形缓冲）以及 `total`、`rate60`（最近 60 秒）、`uptime`、`hints` |
| DELETE | `/api/requests` | 清空请求日志 |
| POST | `/api/devices/{id}/objects/{type:instance}/write` | `{"value": 1, "priority": 8}` |
| POST | `.../relinquish`, `.../oos` | `{"priority": 8}`, `{"out_of_service": true}` |
| POST | `/api/devices/{id}/objects/bulk` | `{"action": "write", "keys": ["analog-value:1", ...], "value": 21, "priority": 8}`；`action` = `write` / `relinquish`（`priority`）/ `oos`（`out_of_service`）/ `delete` / `behavior`（`behavior`）。不适用的点位被跳过：`{"done": [键], "skipped": [{key, name, reason}], "undo": token 或 null}`（delete 后带 `undo`） |
| POST | `/api/undo/{token}` | 撤销设备删除（`DELETE /api/devices/{id}` 返回 `{"ok": true, "undo": token}`）、导入（`POST /api/config/import` 也返回 `undo`）或批量删除点位：返回 `{"ok": true, "runtime_restored": bool}`。设备连同值回到原来的列表位置（其 ID 已被再次使用时 409）；撤销导入会恢复导入前的配置文本（之后配置有改动时 409）；批量删除点位返回 `restored`，名称 / ID 已被再次使用的点位列在 `conflicts`。token 只能用一次，2 分钟后失效（404） |
| PUT | `/api/devices/{id}/points/{type:instance}/behavior` | `{"behavior": {"type": "sine", "min": 18, "max": 26, "period": 3600}}` 或 `{"yaml": "type: ramp\ntarget: SetPoint"}`；`null` / `{"type": "none"}` 表示去掉。按 `GET /api/behaviors` 的 schema 校验（未知参数、非有限数值、`sine.period <= 0`、`min > max` 返回 400），立即生效并保存在配置中（计入未保存修改）。0.6 的路径 `/api/devices/{id}/objects/{type:instance}/behavior` 仍可用（已弃用） |
| GET | `/api/behaviors` | `{"types": [{type, params: [{name, kind, default, required, min, max, choices, path}]}], "editable": true}`：behavior 类型及其参数（sme-sim-common） |
| POST | `/api/devices/{id}/objects/{type:instance}/ack` | 确认该对象报警的所有未确认转换 |
| POST | `/api/devices/{id}/dcc` | `{"state": "enable"}`（或 `disable` / `disable-initiation`） |
| POST | `/api/simulation` | `{"running": true, "time_scale": 60, "set_time": "2026-11-23T08:00:00"}`（均可选；不带时区的时间 = 本地时间）；`running` 必须是 JSON 布尔值、`time_scale` 必须是 JSON 数字，否则 400 |
| GET/PUT | `/api/config` | 整个配置（PUT 接受 YAML 或 JSON 文本）。空、仅空白或仅注释的文本、重复的键（附行号；这样的文件启动时也不会加载）、未知的行为参数（附 did-you-mean 提示）、非有限数值、`sine.period <= 0` 或 `min > max` 时 PUT 返回 400，运行中的配置保持不变；构建错误会指出设备 / 对象及其在配置中的行 |
| POST | `/api/config/save` | 把运行中的配置写入 `-c` 指定的文件（未带 `-c` 时写入默认配置文件，见快速开始；没有配置文件时返回 400），返回 `{ok, path}`。修改会合并进文件文本（保留注释与排版；`.json` 文件仍为 JSON） |
| GET/PUT | `/api/network` | 网络设置与本机 IPv4 网卡（`{network, bind, config_path, interfaces}`）；PUT `{ip, port, network_number, virtual_network, mode, router, foreign_device}` 校验、重新绑定并写回 `network:` 部分 → `{ok, bind, saved, save_error}` |
| POST | `/api/config/import` | multipart 上传：一个 YAML / JSON / Excel（`.xlsx`）文件，或 EDE CSV 文件 / zip（字段 `file`，可重复）；其他文件类型返回 400 `unsupported file type` |
| GET | `/api/config/export?format=yaml\|json\|ede` | 下载（`ede` = 主 CSV + 状态文本 CSV 的 zip；Excel 用 `GET /api/config/xlsx`） |
| GET | `/api/config/xlsx` | 把运行中的配置下载为 Excel 点表 |
| GET | `/api/config/xlsx-template` | 空白 Excel 点表模板 |
| GET | `/api/templates` | 模板目录 |
| POST | `/api/templates/reload` | 重新加载用户模板，返回 `{dir, loaded, errors, templates}` |
| POST | `/api/templates/from-device/{id}` | `{"name": "my-ahu", "title": ..., "description": ..., "overwrite": false}` 把设备保存为用户模板，返回 `{ok, name, path}`（已存在则 409） |
| POST/PUT/DELETE | `/api/devices`, `/api/devices/{id}/config`, `/api/devices/{id}` | 添加（POST `/api/devices`）/ 编辑（PUT `/api/devices/{id}/config`）/ 删除（DELETE `/api/devices/{id}`）设备；不带 `device_id` 的 POST `/api/devices` 取 1001 起第一个空闲 ID，返回 `{ok, name, device}`（ID 已存在则 409）；`GET /api/devices/{id}/config` 以 YAML 返回该设备 |
| POST | `/api/devices/{id}/duplicate` | 复制设备（可选 `{"device_id"}`，否则取下一个空闲 ID；名称 `Name (copy)`），返回 `{ok, name, device}`（`name` = 新设备 ID，`device` = 副本） |
| GET | `/api/devices/{id}/objects/config?keys=analog-value:1,...` | 用于复制的对象配置（模板对象已展开） |
| POST | `/api/devices/{id}/objects/paste` | `{"objects": [对象配置, ...]}` → `{"pasted": [{name, key}], "rejected": [{name, reason}]}` |
| GET | `/api/devices/{id}/objects/{type:instance}/properties` | 全部属性（`device:{id}` = 设备对象）：`[{id, name, value, datatype, writable, editable, kind}]` |
| PUT | `/api/devices/{id}/objects/{type:instance}/properties/{property}` | `{"value": 21.5, "priority": 8}`（仅基本类型；`null` + priority 为释放） |
| GET | `/api/history/{id}/{type:instance}` | 趋势采样 |
| GET | `/api/devices/{id}/trendlog/{instance}` | Trend Log 缓冲区 `[[timestamp, value], ...]`（仿真时钟） |
| POST | `/api/devices/{id}/trendlog/{instance}/enable` | `{"enabled": true}` |
| POST | `/api/devices/{id}/program/{instance}/change` | `{"request": "halt"}`（load / run / halt / restart / unload / ready） |
| POST | `/api/devices/{id}/text-message` | `{"message": "...", "address": "100:2", "priority": "normal", "message_class": 5, "confirmed": false}`（address 默认为全局广播） |
| POST | `/api/devices/{id}/life-safety/{type:instance}/state` | `{"state": "alarm"}`（Life Safety Point 的 Tracking_Value） |

错误返回 `{"detail": ..., "error": message}`；导入失败时顶层还带有 `errors` 列表（逐行消息）和 `error_details`（`[{sheet, row, column, message, path, line}]`：Excel 工作表、EDE 的 CSV 文件名，或 YAML / JSON 配置时为 `config` 加行号）。
