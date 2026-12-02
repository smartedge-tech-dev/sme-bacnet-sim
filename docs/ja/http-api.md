# HTTP API

| メソッド | パス | |
|---|---|---|
| GET | `/api/version` | `{name, version, common_version}` |
| GET | `/api/state` | 全体のスナップショット（`dirty`：実行中の設定に未保存の変更がある） |
| WS | `/ws` | スナップショット + 値の変化 + ログイベント + 保存後の `{"type": "dirty", "dirty": false}` + `{"type": "requests", ...}`（リクエストログ、最大 1 秒に 1 回） |
| GET | `/api/requests?since=0` | リクエストログ: `seq` > `since` の受信 BACnet リクエスト（2000 件のリングバッファ）と `total`、`rate60`（直近 60 秒）、`uptime`、`hints` |
| DELETE | `/api/requests` | リクエストログをクリア |
| POST | `/api/devices/{id}/objects/{type:instance}/write` | `{"value": 1, "priority": 8}` |
| POST | `.../relinquish`, `.../oos` | `{"priority": 8}`, `{"out_of_service": true}` |
| POST | `/api/devices/{id}/objects/bulk` | `{"action": "write", "keys": ["analog-value:1", ...], "value": 21, "priority": 8}`。`action` = `write` / `relinquish`（`priority`）/ `oos`（`out_of_service`）/ `delete` / `behavior`（`behavior`）。合わないポイントはスキップ: `{"done": [キー], "skipped": [{key, name, reason}], "undo": トークンまたは null}`（delete 後に `undo`） |
| POST | `/api/undo/{token}` | デバイス削除（`DELETE /api/devices/{id}` は `{"ok": true, "undo": トークン}` を返す）、インポート（`POST /api/config/import` も `undo` を返す）、一括ポイント削除を元に戻す: `{"ok": true, "runtime_restored": bool}`。デバイスは値ごと元のリスト位置に戻ります（その ID が再使用されていれば 409）。インポートの取り消しはインポート前の設定テキストに戻します（その後に設定が変わっていれば 409）。一括ポイント削除は `restored` を返し、名前 / ID が再使用されたポイントは `conflicts` に列挙。トークンは 1 回限りで 2 分後に失効（404） |
| PUT | `/api/devices/{id}/points/{type:instance}/behavior` | `{"behavior": {"type": "sine", "min": 18, "max": 26, "period": 3600}}` または `{"yaml": "type: ramp\ntarget: SetPoint"}`。`null` / `{"type": "none"}` で解除。`GET /api/behaviors` のスキーマで検証され（未知のパラメータ、有限でない数値、`sine.period <= 0`、`min > max` は 400）、即時反映され、設定に保持されます（未保存の変更）。0.6 のパス `/api/devices/{id}/objects/{type:instance}/behavior` も引き続き使えます（非推奨） |
| GET | `/api/behaviors` | `{"types": [{type, params: [{name, kind, default, required, min, max, choices, path}]}], "editable": true}`: behavior の種類とパラメータ（sme-sim-common） |
| POST | `/api/devices/{id}/objects/{type:instance}/ack` | オブジェクトのアラームの未確認遷移をすべて acknowledge |
| POST | `/api/devices/{id}/dcc` | `{"state": "enable"}`（または `disable` / `disable-initiation`） |
| POST | `/api/simulation` | `{"running": true, "time_scale": 60, "set_time": "2026-11-23T08:00:00"}`（すべて任意。タイムゾーンなしの時刻 = ローカル）。`running` は JSON の真偽値、`time_scale` は JSON の数値でなければ 400 |
| GET/PUT | `/api/config` | 設定全体（PUT は YAML または JSON テキストを受け付けます）。空・空白だけ・コメントだけのテキスト、2 回書かれたキー（行番号付き。そのようなファイルは起動時にも読み込まれません）、未知のビヘイビアパラメータ（did-you-mean のヒント付き）、有限でない数値、`sine.period <= 0`、`min > max` は 400 で、稼働中の設定は保持されます。構築エラーはデバイス / オブジェクトと設定内の行を示します |
| POST | `/api/config/save` | 稼働中の設定を `-c` のファイルへ書き込み（`-c` なしの場合はデフォルトの設定ファイル、クイックスタート参照。それもなければ 400）。`{ok, path}` を返す。変更はファイルのテキストにマージされます（コメントと体裁を保持、`.json` は JSON のまま） |
| GET/PUT | `/api/network` | ネットワーク設定とローカルの IPv4 インターフェース（`{network, bind, config_path, interfaces}`）。PUT `{ip, port, network_number, virtual_network, mode, router, foreign_device}` で検証・再バインドし、`network:` セクションを書き戻します → `{ok, bind, saved, save_error}` |
| POST | `/api/config/import` | multipart アップロード: YAML / JSON / Excel（`.xlsx`）ファイル 1 つ、または EDE の CSV ファイル / zip（フィールド `file`、複数指定可）。それ以外のファイル形式は 400 `unsupported file type` |
| GET | `/api/config/export?format=yaml\|json\|ede` | ダウンロード（`ede` = メイン CSV + ステートテキスト CSV の zip。Excel は `GET /api/config/xlsx`） |
| GET | `/api/config/xlsx` | 稼働中の設定を Excel ポイントリストとしてダウンロード |
| GET | `/api/config/xlsx-template` | 空の Excel ポイントリストテンプレート |
| GET | `/api/templates` | テンプレートカタログ |
| POST | `/api/templates/reload` | ユーザーテンプレートを再読み込み。`{dir, loaded, errors, templates}` を返す |
| POST | `/api/templates/from-device/{id}` | `{"name": "my-ahu", "title": ..., "description": ..., "overwrite": false}` でデバイスをユーザーテンプレートとして保存。`{ok, name, path}` を返す（既存なら 409） |
| POST/PUT/DELETE | `/api/devices`, `/api/devices/{id}/config`, `/api/devices/{id}` | デバイスの追加（POST `/api/devices`）/ 編集（PUT `/api/devices/{id}/config`）/ 削除（DELETE `/api/devices/{id}`）。`device_id` なしの POST `/api/devices` は 1001 以降の最初の空き ID を使い、`{ok, name, device}` を返す（ID が存在すれば 409）。`GET /api/devices/{id}/config` はデバイスを YAML で返す |
| POST | `/api/devices/{id}/duplicate` | デバイスの複製（任意で `{"device_id"}`、なければ次の空き ID。名前は `Name (copy)`）。`{ok, name, device}` を返す（`name` = 新しいデバイス ID、`device` = 複製） |
| GET | `/api/devices/{id}/objects/config?keys=analog-value:1,...` | コピー用のオブジェクト設定（テンプレートのオブジェクトも展開） |
| POST | `/api/devices/{id}/objects/paste` | `{"objects": [オブジェクト設定, ...]}` → `{"pasted": [{name, key}], "rejected": [{name, reason}]}` |
| GET | `/api/devices/{id}/objects/{type:instance}/properties` | 全プロパティ（`device:{id}` = デバイスオブジェクト）: `[{id, name, value, datatype, writable, editable, kind}]` |
| PUT | `/api/devices/{id}/objects/{type:instance}/properties/{property}` | `{"value": 21.5, "priority": 8}`（基本型のみ。`null` + priority で解除） |
| GET | `/api/history/{id}/{type:instance}` | トレンドサンプル |
| GET | `/api/devices/{id}/trendlog/{instance}` | Trend Log バッファ `[[timestamp, value], ...]`（シミュレーション時計） |
| POST | `/api/devices/{id}/trendlog/{instance}/enable` | `{"enabled": true}` |
| POST | `/api/devices/{id}/program/{instance}/change` | `{"request": "halt"}`（load / run / halt / restart / unload / ready） |
| POST | `/api/devices/{id}/text-message` | `{"message": "...", "address": "100:2", "priority": "normal", "message_class": 5, "confirmed": false}`（address の既定はグローバルブロードキャスト） |
| POST | `/api/devices/{id}/life-safety/{type:instance}/state` | `{"state": "alarm"}`（Life Safety Point の Tracking_Value） |

エラーは `{"detail": ..., "error": message}` を返します。インポート失敗時はトップレベルに `errors`（行ごとのメッセージ）と `error_details`（`[{sheet, row, column, message, path, line}]`。Excel のシート、EDE の CSV ファイル名、または YAML / JSON 設定の場合は `config` と行番号）も含まれます。
