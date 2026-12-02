# HTTP API

| Method | Path | |
|---|---|---|
| GET | `/api/version` | `{name, version, common_version}` |
| GET | `/api/state` | full snapshot (`dirty`: the running config has unsaved changes) |
| WS | `/ws` | snapshot + value changes + log events + `{"type": "dirty", "dirty": false}` after Save + `{"type": "requests", ...}` (request log, at most once a second) |
| GET | `/api/requests?since=0` | request log: received BACnet requests with `seq` > `since` (ring buffer of 2000) plus `total`, `rate60` (last 60 s), `uptime`, `hints` |
| DELETE | `/api/requests` | clear the request log |
| POST | `/api/devices/{id}/objects/{type:instance}/write` | `{"value": 1, "priority": 8}` |
| POST | `.../relinquish`, `.../oos` | `{"priority": 8}`, `{"out_of_service": true}` |
| POST | `/api/devices/{id}/objects/bulk` | `{"action": "write", "keys": ["analog-value:1", ...], "value": 21, "priority": 8}`; `action` = `write` / `relinquish` (`priority`) / `oos` (`out_of_service`) / `delete` / `behavior` (`behavior`). Points the action does not fit are skipped: `{"done": [keys], "skipped": [{key, name, reason}], "undo": token or null}` (`undo` after a delete) |
| POST | `/api/undo/{token}` | undo a device delete (`DELETE /api/devices/{id}` answers `{"ok": true, "undo": token}`), an import (`POST /api/config/import` answers `undo` too) or a bulk point delete: `{"ok": true, "runtime_restored": bool}`. A device comes back with its values at its old list position (409 when its ID is taken again); an import undo restores the configuration text from before it (409 once the configuration changed since); a bulk point delete answers `restored` and lists points whose name / ID is in use again in `conflicts`. Tokens are single-use and expire after 2 minutes (404) |
| PUT | `/api/devices/{id}/points/{type:instance}/behavior` | `{"behavior": {"type": "sine", "min": 18, "max": 26, "period": 3600}}` or `{"yaml": "type: ramp\ntarget: SetPoint"}`; `null` / `{"type": "none"}` removes it. Checked against the schema of `GET /api/behaviors` (400 for unknown parameters, non-finite numbers, `sine.period <= 0`, `min > max`), applies at once and is kept in the config (unsaved change). The 0.6 path `/api/devices/{id}/objects/{type:instance}/behavior` still works (deprecated) |
| GET | `/api/behaviors` | `{"types": [{type, params: [{name, kind, default, required, min, max, choices, path}]}], "editable": true}`: behavior types and their parameters (sme-sim-common) |
| POST | `/api/devices/{id}/objects/{type:instance}/ack` | acknowledge all unacknowledged transitions of the object's alarm |
| POST | `/api/devices/{id}/dcc` | `{"state": "enable"}` (or `disable` / `disable-initiation`) |
| POST | `/api/simulation` | `{"running": true, "time_scale": 60, "set_time": "2026-11-23T08:00:00"}` (all optional; naive time = local); `running` must be a JSON boolean and `time_scale` a JSON number, else 400 |
| GET/PUT | `/api/config` | whole config (PUT accepts YAML or JSON text). PUT answers 400 and keeps the running config for an empty, blank or comment-only text, a key given twice (with its line; such a file does not load at startup either), unknown behavior parameters (with a did-you-mean hint), non-finite numbers, `sine.period <= 0` or `min > max`; build errors name the device / object and its line in the config |
| POST | `/api/config/save` | write the running config to the `-c` file (without `-c`: the default config file, see Quick start; 400 if there is none); returns `{ok, path}`. The changes are merged into the file's text (comments and layout kept; a `.json` file stays JSON) |
| GET/PUT | `/api/network` | network settings + local IPv4 interfaces (`{network, bind, config_path, interfaces}`); PUT `{ip, port, network_number, virtual_network, mode, router, foreign_device}` validates, rebinds and writes the `network:` section back → `{ok, bind, saved, save_error}` |
| POST | `/api/config/import` | multipart upload: one YAML / JSON / Excel (`.xlsx`) file, or EDE CSV files / zip (field `file`, repeatable); another file type is 400 `unsupported file type` |
| GET | `/api/config/export?format=yaml\|json\|ede` | download (`ede` = zip of main + state-text CSV; Excel: `GET /api/config/xlsx`) |
| GET | `/api/config/xlsx` | download the running config as an Excel point list |
| GET | `/api/config/xlsx-template` | blank Excel point-list template |
| GET | `/api/templates` | template catalog |
| POST | `/api/templates/reload` | reload user templates; returns `{dir, loaded, errors, templates}` |
| POST | `/api/templates/from-device/{id}` | `{"name": "my-ahu", "title": ..., "description": ..., "overwrite": false}` saves the device as a user template; returns `{ok, name, path}` (409 if it exists) |
| POST/PUT/DELETE | `/api/devices`, `/api/devices/{id}/config`, `/api/devices/{id}` | add (POST `/api/devices`) / edit (PUT `/api/devices/{id}/config`) / delete (DELETE `/api/devices/{id}`) device; POST `/api/devices` without `device_id` takes the first free ID from 1001 and returns `{ok, name, device}` (409 if the ID exists); `GET /api/devices/{id}/config` returns the device as YAML |
| POST | `/api/devices/{id}/duplicate` | copy of the device (optional `{"device_id"}`, else next free ID; name `Name (copy)`); returns `{ok, name, device}` (`name` = new device ID, `device` = the copy) |
| GET | `/api/devices/{id}/objects/config?keys=analog-value:1,...` | object configs (template objects expanded) for copying |
| POST | `/api/devices/{id}/objects/paste` | `{"objects": [object config, ...]}` → `{"pasted": [{name, key}], "rejected": [{name, reason}]}` |
| GET | `/api/devices/{id}/objects/{type:instance}/properties` | all properties (`device:{id}` = device object): `[{id, name, value, datatype, writable, editable, kind}]` |
| PUT | `/api/devices/{id}/objects/{type:instance}/properties/{property}` | `{"value": 21.5, "priority": 8}` (basic types only; `null` + priority relinquishes) |
| GET | `/api/history/{id}/{type:instance}` | trend samples |
| GET | `/api/devices/{id}/trendlog/{instance}` | trend-log buffer `[[timestamp, value], ...]` (simulated clock) |
| POST | `/api/devices/{id}/trendlog/{instance}/enable` | `{"enabled": true}` |
| POST | `/api/devices/{id}/program/{instance}/change` | `{"request": "halt"}` (load / run / halt / restart / unload / ready) |
| POST | `/api/devices/{id}/text-message` | `{"message": "...", "address": "100:2", "priority": "normal", "message_class": 5, "confirmed": false}` (address default: global broadcast) |
| POST | `/api/devices/{id}/life-safety/{type:instance}/state` | `{"state": "alarm"}` (Tracking_Value of a life safety point) |

Errors return `{"detail": ..., "error": message}`; import failures also carry a top-level `errors` list (per-row messages) and `error_details` (`[{sheet, row, column, message, path, line}]`: the Excel sheet, the EDE CSV file name, or `config` with the line of a YAML / JSON config).
