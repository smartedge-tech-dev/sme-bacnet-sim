# 复制 / 粘贴与属性面板

- **设备**：在设备头部点「复制」（或在列表中右键点击设备、未选中点位时按 Ctrl+C），再点「粘贴」（头部按钮、
  「编辑 → 粘贴」或 Ctrl+V）即添加一个副本：设备 ID 为源设备之后第一个空闲号，名称为 `Name (copy)`，
  与「添加设备」一样写入配置。
- **点位**：Ctrl / Shift 点击选择多行，按 Ctrl+C（或「编辑 → 复制」），选中一个设备（同一个或另一个）后按 Ctrl+V。
  粘贴的对象使用该类型下一个空闲 instance，名称冲突时加 `(copy)` 后缀。引用（`log_object`、schedule 的 `targets` /
  例外中的 `calendar`、`input_object`、loop 的 `*_object`、`monitored_object`、`notification_class`、
  `alarm.notification_class`）按名称保留；引用同一批粘贴中的对象时指向改名后的副本。被引用的名称在目标设备中不存在时，
  该对象不粘贴，原因会提示并写入事件日志。Ctrl+C / Ctrl+V 仅在焦点不在输入框或对话框时生效；剪贴板为页面内存。
- **属性**：点位行上的 ⚙ 按钮（设备对象用头部的「属性」）按属性标识符顺序列出 BACnet 对象的全部属性，显示值、数据类型
  及是否可写。写入走与 BACnet WriteProperty 请求相同的路径（相同校验、报警属性写回配置）；可命令的 Present_Value 可选择
  优先级写入或释放。仅基本类型（real、double、unsigned、integer、boolean、enumerated、character string）可编辑；构造类型
  （数组、列表、序列）以 JSON 显示，在 UI 中只读。Object_Identifier、Object_Type、Property_List 不从 UI 写入。

![属性查看器：读写任意属性](../assets/screenshots/zh/properties.png)

## 快速筛选与事件日志

- **快速筛选**：点位表上方的标签只显示*报警中*（Event_State 不是 normal）、*Out of service*、*被覆盖*（可命令点位在高于
  优先级 16 即 Relinquish_Default 的优先级上被命令）或*有行为*的点位。启用的标签之间、以及与左侧的文本筛选（设备名 / ID、
  点位名）按 AND 组合。批量操作只作用于已选中且正在显示的点位。
- **事件日志**：日志栏标题里的类型菜单按类型（`config`、`bacnet-write`、`alarm`、`error` 等）显示 / 隐藏事件；
  *导出 CSV* 下载当前显示的事件（时间、级别、类型、消息；最近 200 条）。以 `=`、`+`、`-`、`@` 开头的单元格会像 Excel 导出一样加上前导 `'`。

## 批量操作与撤销

- **批量操作**：选中一个或多个点位（Ctrl / Shift 点击）后，点位表上方出现操作栏：*写入*（输入框中的值；可命令点位
  使用设备标题栏所选的优先级）、*Relinquish*（同一优先级）、*OOS 开* / *OOS 关* 和 *删除*。只发一次请求
  （`POST /api/devices/{id}/objects/bulk`）；不适用的点位（给 binary 点位写数值、对不可命令点位 relinquish、
  被 trend log / schedule / loop 引用的点位）会被跳过并在提示中列出，其余点位照常执行。
- **撤销**：删除设备或点位后，*撤销* 栏保留 10 秒。撤销会恢复配置和值（present value 或 priority array、
  out-of-service）；如果设备 ID 在此期间已被占用，则无法撤销。导入（YAML / JSON、Excel、EDE，都会替换
  设备）后，该栏在 30 秒内提供恢复导入前的配置。不支持多步撤销。在其他编辑之后撤销设备删除，设备会带着注释恢复（`.json` 配置还会恢复键顺序）；在删除仍可
  撤销期间，新建设备不会使用被删除设备的 ID。批量删除点位后若未做其他修改，撤销会逐字节恢复配置文本。
