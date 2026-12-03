<p align="center"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/logo.svg" width="112" alt="SME BACnetSim logo"></p>

<h1 align="center">SME BACnetSim</h1>

<p align="center"><strong>ノート PC 1 台で、ビルの BACnet デバイスをまるごと再現。</strong><br>照明・空調・AHU・メータ・センサ・PV を 1 つの UDP ポートで、ライブ Web UI 付き。</p>

<p align="center"><a href="https://smartedge-tech.com/open-source/#bacnet-sim"><b>Web サイト</b></a> · <a href="https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/"><b>ドキュメント</b></a> · <a href="https://github.com/smartedge-tech-dev/sme-bacnet-sim/releases/latest"><b>ダウンロード</b></a></p>

<p align="center"><a href="https://github.com/smartedge-tech-dev/sme-bacnet-sim/actions/workflows/ci.yml"><img src="https://github.com/smartedge-tech-dev/sme-bacnet-sim/actions/workflows/ci.yml/badge.svg" alt="CI"></a> <a href="https://github.com/smartedge-tech-dev/sme-bacnet-sim/releases/latest"><img src="https://img.shields.io/github/v/release/smartedge-tech-dev/sme-bacnet-sim" alt="release"></a> <a href="https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-5b5bd6" alt="license MIT"></a> <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20Docker-0a7bbb" alt="platform"> <img src="https://img.shields.io/badge/python-3.11%2B-3776ab" alt="python 3.11+"></p>

<p align="center"><a href="README.md">English</a> | <strong>日本語</strong> | <a href="README.zh-CN.md">简体中文</a></p>

<p align="center"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/live.gif" alt="ポイントのライブ値とトレンドグラフ" width="100%"></p>

ライブ Web UI を備えた、無料・オープンソース（MIT）の BACnet/IP デバイスシミュレータ（BACnet サーバ
エミュレータ）です。Windows / Linux / Docker で動作します。照明コントローラ、エアコン、AHU、
電力メータ、センサ、PV インバータ、あるいは YAML で記述した任意のデバイスをシミュレートし、実際の BACnet クライアント
（Yabe、Niagara、自作の EMS など）が読み取り・操作している間、その値の変化をブラウザ上で確認できます。

[bacpypes3](https://github.com/JoelBender/BACpypes3)（asyncio ベースの BACnet スタックで、BACnet/IP、
IPv6、BACnet/SC をサポート）と FastAPI の上に構築されています。フロントエンドのビルド手順は不要です。

SME BACnetSim は無償の MIT ライセンスで、[smart-edge (智届科技)](https://smartedge-tech.com) が開発しています —
カスタム開発も承っています。[商用サポートとカスタム開発](#商用サポートとカスタム開発) をご覧ください。

## 機能

- **BACnet/IP サーバ + 内蔵ルータ** — 1 つの UDP ポートで多数のデバイスを公開し、1 回の Who-Is で全台を検出。サブネット越えは BBMD / Foreign Device 登録で ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/foreign-device/))
- **コマンド可能なポイント** — Analog / Binary / Multi-state の Input・Output・Value。16 レベルの Priority Array、relinquish、out-of-service、COV に対応 ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/objects/))
- **豊富なオブジェクト** — Accumulator、Pulse Converter、Loop、File、Program、Trend Log、Schedule、Calendar、Life Safety Point / Zone ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/objects/))
- **アラームとイベント** — intrinsic / algorithmic reporting、Notification Class、確認応答、Alarm / Event / Enrollment Summary ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/alarms/))
- **デバイス管理サービス** — SubscribeCOV(Property)、WritePropertyMultiple、Create / DeleteObject、ReadRange、ファイルアクセス、DeviceCommunicationControl、ReinitializeDevice、時刻同期、TextMessage、PrivateTransfer ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/device-management/))
- **リアルな挙動** — sine、random walk、式、一次遅れ、積算、パルス、CSV リプレイを倍速可能なシミュレーション時計で駆動 ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/behaviors-templates/))
- **ライブ Web UI** — WebSocket で値を配信、トレンドグラフ、プロパティインスペクタ、アラーム一覧、イベントログ、再起動不要のネットワーク設定。English / 日本語 / 简体中文、ライト / ダークテーマ ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/quick-start/))
- **現場をそのまま再現** — YAML / JSON 設定、デバイステンプレート、EDE・Excel ポイントリストのインポート / エクスポート、実機の読み取り専用クローン、リプレイ用の値の記録 ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/cloning/))
- **自動化に対応** — HTTP + WebSocket API、設定ファイルを検査する `sme-bacnet-sim validate` ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/http-api/))
- **どこでも動作** — Windows exe、Python 3.11+（Windows / Linux）、マルチアーキテクチャ Docker イメージ（amd64、arm64、arm/v7）とオフライン用アーカイブ ([詳細](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/quick-start/))

## スクリーンショット

<table>
  <tr>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/objects.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/objects.png" alt="アラーム中の Event Enrollment、Notification Class、Life Safety"></a><br><sub>アラーム中の Event Enrollment、Notification Class、Life Safety</sub></td>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/custom-device.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/custom-device.png" alt="YAML で一から定義したデバイス（expr / follow behavior）"></a><br><sub>YAML で一から定義したデバイス（expr / follow behavior）</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/alarms.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/alarms.png" alt="アラーム一覧と確認（Ack）"></a><br><sub>アラーム一覧と確認（Ack）</sub></td>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/properties.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/properties.png" alt="プロパティインスペクタ：任意のプロパティを読み書き"></a><br><sub>プロパティインスペクタ：任意のプロパティを読み書き</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/network.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/ja/network.png" alt="BACnet ネットワーク設定（再起動なしで適用）"></a><br><sub>BACnet ネットワーク設定（再起動なしで適用）</sub></td>
    <td width="50%"><a href="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/en/overview-dark.png"><img src="https://raw.githubusercontent.com/smartedge-tech-dev/sme-bacnet-sim/main/docs/assets/screenshots/en/overview-dark.png" alt="ダークテーマ"></a><br><sub>ダークテーマ</sub></td>
  </tr>
</table>

## クイックスタート

Python 3.11 以上（Windows / Linux）があれば PyPI からインストールできます:

```powershell
pip install sme-bacnet-sim
sme-bacnet-sim
```

`-c` なしでは `~/.sme-bacnet-sim/config.yaml`（初回起動時に同梱のデモ設定から作成）で動作します。
ソースのチェックアウトから動かす場合:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m sme_bacnet_sim --config configs/demo-building.yaml
```

http://127.0.0.1:8080/ を開きます。オプション:

| オプション | 意味 |
|---|---|
| `-c, --config FILE` | YAML/JSON 設定ファイル（デフォルトは `~/.sme-bacnet-sim/config.yaml`。初回起動時に同梱の `configs/demo-building.yaml` からコピーされるため、保存やネットワーク設定の変更で同梱デモが書き換わることはありません。Docker イメージは `-c configs/demo-building.yaml` で起動します） |
| `--ip 192.168.1.10/24` | BACnet/IP 用の NIC アドレス（デフォルト: 自動検出、プレフィックス長はインタフェースのもの。取得できなければ /24） |
| `--bacnet-port 47808` | BACnet/IP の UDP ポート |
| `--foreign-bbmd 192.168.2.1[:47808]` | この BBMD に Foreign Device として登録（設定ファイルより優先） |
| `--foreign-ttl 300` | Foreign Device の Time-to-Live（秒、設定ファイルより優先） |
| `--host 0.0.0.0 --http-port 8080` | Web UI のバインドアドレス（デフォルトは localhost のみ） |
| `--browser` | 起動時に Web UI をブラウザで開く（既定では開きません。既定は `--no-browser`） |
| `--templates-dir DIR` | ユーザーデバイステンプレートのディレクトリ（既定: `$SME_BACNET_SIM_TEMPLATES` または `~/.sme-bacnet-sim/templates`） |
| `-v, --verbose` | デバッグログ |
| `--version` | バージョンを表示して終了 |
| `validate CONFIG`（サブコマンド） | シミュレータを起動せずに設定ファイルを検査（エラー時は終了コード 2） |

### BACnet クライアントの接続

クライアントからは、ルータ（`device 4194000`）が `<ip>:47808` に、シミュレートされたデバイスがそのルータ経由の
`100:1`、`100:2`（ネットワーク 100、MAC 1、2…）といったアドレスに見えます。Yabe では
*Add device → BACnet/IP over UDP* を選び、続けて *Who-Is* を実行します。

> **同一 PC での注意:** Windows では、同じマシン上のクライアントがブロードキャスト応答
> （Who-Is/I-Am）を受信できないことがあります（ユニキャストは動作します）。クライアントを別のマシンで実行するか、シミュレータをクライアントとは別の NIC
> にバインドするか、`network.mode: bbmd` を設定してクライアントを Foreign Device として登録してください。

> **別の UDP ポートのクライアント:** Who-Is / I-Am のブロードキャストはシミュレータのポート（既定 47808）宛てです。
> 別のポート（例: 47809）にバインドしたクライアントは I-Am を受信できず、デバイスが見つかりません。両者を同じポートにするか、
> `network.mode: bbmd` にしてクライアントをシミュレータ（`<シミュレータの IP>:47808`）に Foreign Device として登録してください。
> I-Am の応答がクライアントに転送されます。

> その他の原因と対処（ファイアウォール、アダプター選択、Docker、ポート使用中、書き込み、COV）: [トラブルシューティング](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/troubleshooting/)。*表示 → リクエストログ…* で受信したリクエストを確認できます。

### Web UI でのネットワーク設定

*編集 → BACnet ネットワーク…*（またはステータスバーの BACnet/IP アドレスをクリック）で、ネットワークアダプター
（名前とアドレス/プレフィックスの一覧、または*自動検出*）、UDP ポート、IP 側・仮想ネットワーク番号、ルーターのデバイス ID、
動作モード（通常 / BBMD / Foreign Device：BBMD アドレスと TTL）を変更できます。*適用* で設定を検証し（このコンピューターの
アドレスか、UDP ポートが空いているか、ネットワーク番号が異なるか、デバイス ID が一意か）、再起動せずに BACnet/IP を再バインドして、
設定ファイルの `network:` セクションに書き戻します（変更したキーだけを書き換えるため、`network:` 内のコメント、他のセクション、未保存の変更はそのままです）。
`--ip` / `--bacnet-port` などのコマンドラインオプションは次回起動時も優先されます。変更後はクライアント側でデバイスを再検出してください。
Not supported：Read-Property-Multiple やセグメンテーション対応のオフ（常にオン）。

**未保存の変更**：設定の変更（デバイス・オブジェクトの追加 / 削除 / 編集、設定テキスト、インポート、ビヘイビア、スケジュール内容など設定に保持されるクライアントからの書き込み）があると、ヘッダーに *未保存* マーカーが表示され、*設定を保存* が有効になります（マーカーのクリックでも保存）。未保存の変更があるままページを閉じる / 再読み込みすると確認されます。シミュレーション値や Present_Value への書き込みは実行時の状態なので対象外です。ネットワーク設定の *適用* は自分のセクションを直接書き込むため、保存済みの設定は保存済みのままです。

**保存はファイルの体裁を保ちます**：*保存* は設定の変更（Web UI での編集、ビヘイビア、スケジュール / カレンダー / Notification Class の編集、削除とその元に戻す、貼り付け、Excel / EDE インポート、BACnet クライアントによる CreateObject / DeleteObject）を設定ファイルの現在のテキストにマージするため、コメント、キーの順序、クォート、フロー / ブロックスタイルはそのままで、変更した行だけが変わります。デフォルト値は書き出されません。`.json` の設定は JSON のまま保存されます（NaN、無限大、文字列以外のキーなど JSON で表せない設定は 400 で拒否されます）。CRLF 改行と UTF-8 BOM は、ネットワーク設定の書き戻しでも保たれます。一時停止やタイムスケールの変更は設定の変更ではなく、変更していない Excel エクスポートをインポートしても未保存になりません。`--ip` / `--bacnet-port` などのコマンドラインによるネットワーク設定の上書きは動作中のスタックにだけ適用されます。設定は未保存にならず、保存してもファイル側のネットワーク設定の値が保たれます。設定ファイルなしで起動した場合、ヘッダーのマーカーは *ファイル未保存* と表示されます。

### Docker

```bash
docker run --rm --network host -e TZ=Asia/Tokyo ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver>
```

Who-Is / I-Am のブロードキャストには `--network host`（Linux）が必要です。`TZ` を指定しないとコンテナの時計は UTC になり、
スケジュールと UI の時計もそれに従います（イメージには tzdata が入っています）。

### Foreign Device 登録（サブネット越え）

別サブネットのクライアントから使う場合、ルーターのポートを既存の BBMD に Foreign Device として登録できます：
`network.foreign_device: {bbmd: "<ipv4>[:port]", ttl: <秒>}` または `--foreign-bbmd` / `--foreign-ttl`
（コマンドラインが優先。TTL の既定は 300 秒、ポートは 47808）。登録は bacpypes3 の foreign リンク層を使い、
TTL ごとに更新、応答がない間は再試行し、停止・再読み込み時に解除（TTL 0）します。結果（登録済み / NAK /
10 秒以内に応答なし / 期限切れ）はイベントログに記録され、ステータスバーに `FD → <bbmd> (…)` と表示されます。
スナップショット API では `network.foreign_device` で取得できます。

Not supported：`foreign_device` と `mode: bbmd` の併用、BBMD のホスト名指定（IPv4 アドレスのみ）、
BBMD のテーブルの読み書き（Read-Broadcast-Distribution-Table、Read-Foreign-Device-Table など）。

## 設定

```yaml
network:
  ip: auto                # or "192.168.1.10/24"
  port: 47808
  network_number: 1       # IP-side network number
  virtual_network: 100    # network number of the simulated devices
  mode: normal            # or bbmd
  # foreign_device: {bbmd: "192.168.2.1:47808", ttl: 300}   # register with an external BBMD
  router: {device_id: 4194000, name: SME-BACnetSim-Router}

simulation:
  tick_seconds: 1.0
  time_scale: 1.0         # 60 = 1 simulated minute per second
  history_size: 600       # trend samples kept per point

devices:
  - device_id: 1002
    name: AC-1F-East
    template: split_ac             # optional
    params: {rated_kw: 2.8}        # template parameters
    objects:                       # add objects, or override template objects by name
      - {name: SetPoint, type: av, value: 24.0, commandable: true}
```

### オブジェクト

| キー | 備考 |
|---|---|
| `type` | `ai ao av bi bo bv msi mso msv acc pc loop file prog tl sch cal nc ee lsp lsz`（または `analog-input`、`trend-log`、`schedule`、`calendar`、`notification-class`、`event-enrollment`、`life-safety-point`、`life-safety-zone` などの正式名） |
| `instance` | 任意。タイプごとに自動採番 |
| `name`, `description` | `name` は式の中の変数名にもなります |
| `units` | BACnet の engineering units（例: `degrees-celsius`、`kilowatts`、`percent`） |
| `value` | 初期値（バイナリ: 0/1、マルチステート: 1 始まりのインデックス） |
| `states` | マルチステートのテキスト |
| `active_text`, `inactive_text` | バイナリのテキスト（`"ON"`/`"OFF"` は引用符で囲んでください — YAML では真偽値として解釈されます） |
| `commandable` | `av/bv/msv` 用。出力オブジェクトは常にコマンド可能です |
| `min`, `max`, `cov_increment` | アナログの上下限と COV increment |
| `behavior` | 値のシミュレーション方法（後述） |
| `log_object`, `log_property`, `log_interval`, `logging_type`, `client_cov_increment`, `buffer_size`, `enabled` | Trend Log 専用（後述） |
| `weekly`, `exceptions`, `default`, `targets`, `priority_for_writing`, `effective_period` | Schedule 専用（後述） |
| `dates` | Calendar 専用（後述） |
| `scale`, `prescale` | Accumulator 専用（後述） |
| `scale_factor`, `input_object` | Pulse Converter 専用（後述） |
| `controlled_object`, `manipulated_object`, `setpoint`, `setpoint_object`, `proportional_constant`, `integral_constant`, `derivative_constant`, `bias`, `action`, `update_interval` | Loop 専用（後述） |
| `file_type`, `access`, `content`, `path`, `read_only`, `program_state`, `instance_of`, `program_location` | File / Program 専用（後述） |
| `monitored_object`, `event_type`, `event_parameters`, `notification_class`, `event_enable`, `notify_type`, `time_delay`, `time_delay_normal` | Event Enrollment 専用（後述） |
| `mode`, `accepted_modes`, `operation_expected`, `silenced`, `zone_members` | Life Safety Point / Zone 専用、[Life Safety](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/life-safety/) 参照（`zone_members` は Zone のみ） |

#### Accumulator、Pulse Converter、Loop

```yaml
- {type: acc, name: EnergyPulses, units: kilowatt-hours, scale: 0.01, max: 99999999,
   behavior: {type: pulse, rate: "ActivePower * 100 / 3600"}}
- {type: pc, name: EnergyFromPulses, input_object: EnergyPulses, scale_factor: 0.01, units: kilowatt-hours}
- type: loop
  name: SupplyTempLoop
  controlled_object: SupplyTemp      # controlled-variable-reference (present-value)
  manipulated_object: CoolValve      # manipulated-variable-reference (present-value)
  setpoint_object: SupplyTempSP      # or a fixed setpoint: 16
  proportional_constant: 8
  integral_constant: 0.2
  min: 0                             # minimum-output
  max: 100                           # maximum-output
  units: percent                     # output-units
  priority_for_writing: 10
```

| タイプ | キー |
|---|---|
| `acc`（Accumulator、23） | `value`（unsigned のカウント）、`units`、`scale`（Scale、float scale、既定 1）、`max`（Max_Pres_Value、既定 4294967295。超えるとカウントは 0 に戻る）、`prescale`（`[multiplier, modulo_divide]`） |
| `pc`（Pulse Converter、24） | `value`、`units`、`scale_factor`（既定 1）、`input_object`（同一デバイスの Accumulator → Input_Reference）、`cov_increment` |
| `loop`（Loop、12） | `controlled_object`、`manipulated_object`、`setpoint` または `setpoint_object`、`proportional_constant`（既定 1）、`integral_constant`（1/s、既定 0）、`derivative_constant`（s、既定 0）、`bias`（既定 0）、`action`（`direct` / `reverse`、既定 `direct`）、`update_interval`（シミュレーション秒、既定 1。Update_Interval プロパティは ms）、`min` / `max`（出力上下限、既定 0 / 100）、`units`（Output_Units）、`priority_for_writing`（既定 16）、`cov_increment` |

- **Accumulator**: 任意の behavior で駆動できます。`pulse` behavior は毎秒 `rate` パルスを加算します。
- **Pulse Converter**（`input_object` あり）: 毎 tick、Accumulator のカウント増分（回り込みを考慮）×
  Scale_Factor を Present_Value に加算し、Count に Accumulator のカウントを表示します。`input_object` が
  なければ通常の Real 値オブジェクトです（behavior が使えます）。
- **Loop**（教科書的な PID、シミュレーション時計で Update_Interval ごと）: `e = PV − setpoint`（direct）
  または `setpoint − PV`（reverse）、`output = bias + Kp·e + Ki·∫e dt + Kd·de/dt` を Minimum_Output ..
  Maximum_Output に制限し、出力飽和中は積分を止めます（anti-windup）。出力は Loop の Present_Value と操作量
  オブジェクト（コマンド可能なら Priority_For_Writing の priority array、そうでなければ present value）に
  書き込まれます。定数、setpoint、action、上下限、更新周期、書き込み優先度は WriteProperty で変更できます。
  `setpoint_object` がある場合、Setpoint はそのオブジェクトの値に追従します。Out of service 中は演算も出力
  書き込みも行いません。UI には出力と PV / SP が表示されます。
- **COV**: bacpypes3 の定義どおり、Pulse Converter は COV increment 基準、Loop は汎用基準
  （present-value / status-flags）を使います。bacpypes3 には Accumulator の COV 基準がないため、
  Accumulator への SubscribeCOV は利用できません（SubscribeCOVProperty は使えます）。
- **CreateObject** で Accumulator と Pulse Converter（input reference なし）を作成できます。Loop は設定
  ファイルでのみ宣言できます。**DeleteObject** は Pulse Converter や Loop から参照されているオブジェクトを
  拒否します。
- **EDE**: Accumulator と Pulse Converter はエクスポート（単位コード。Accumulator の `max` 列は
  Max_Pres_Value）/ インポートされます。Loop はエクスポートされますが、インポート時は警告付きでスキップされます
  （EDE は参照や PID 定数を持たないため）。

Not supported: Prescale の適用（値を保持するのみ）、Accumulator の Value_Set / Value_Before_Change /
Value_Change_Time / Logging_Record / Pulse_Rate とリミット監視、Pulse Converter の Adjust_Value の意味論
（通常の書き込み可能プロパティとして扱い、Count と Present_Value は調整しません）、Count_Before_Change /
Count_Change_Time / Update_Time、COV_Period による定期通知、これら 3 タイプの intrinsic reporting
（`alarm` はエラー）、他デバイスや Present_Value 以外のプロパティへの参照。

#### File と Program

```yaml
- {type: program, name: AHU-Sequence, instance_of: AHU-Seq-v2, program_state: running}
- type: file
  name: MaintenanceLog
  file_type: text/plain            # File_Type (MIME type)
  access: record                   # stream (default) | record
  content: |-                      # or: path: logs/maintenance.txt (relative to the config file)
    2026-04-01 filter replaced
    2026-10-01 belt tension checked
- {type: file, name: Firmware, file_type: application/octet-stream, path: fw.bin, read_only: true}
```

| 種別 | キー |
|---|---|
| `file`（File, 10） | `file_type`（既定 `text/plain`）、`access`（`stream` / `record`）、`content`（テキスト）または `path`（起動時に読み込むファイル、設定ファイルからの相対パス）、`read_only`（既定 false） |
| `program`（Program, 16） | `program_state`（初期値 `idle` / `running` / `halted`、既定 `idle`）、`instance_of`（既定はオブジェクト名）、`program_location` |

ファイル内容はメモリ上に保持します。stream アクセスはバイト列、record アクセスは 1 行を 1 レコード（改行は含まない）
として扱います。File_Size はバイト数（record アクセスではレコード長の合計）、Record_Count はレコード数です。
**AtomicReadFile / AtomicWriteFile** は両アクセス方式に対応します。開始位置 / レコード `-1` は末尾への追記、末尾を
超える開始位置は `services / invalid-file-start-position`、アクセス方式の不一致は `invalid-file-access-method`、
Read_Only のファイルは `file-access-denied`、File 以外のオブジェクトは `inconsistent-object-type`、存在しない
オブジェクトは `object / unknown-object` を返します。書き込みで File_Size / Record_Count と Modification_Date
（シミュレーション時計）を更新します。`content` で定義したファイルへの書き込み内容は設定に反映されるため、**Save** /
エクスポートで保存されます（UTF-8 として有効な場合のみ）。`path` のファイルはメモリ上でのみ変更され、ディスク上の
ファイルには書き込みません。File_Size、Modification_Date、File_Access_Method、Record_Count、Read_Only は
クライアントから書き込めません（`write-access-denied`）。

Program：Program_Change への書き込みは即座に適用され、`ready` に戻ります。`load`・`run`・`restart` → `running`、
`halt` → `halted`（Reason_For_Halt `normal`、Description_Of_Halt "halted by request"）、`unload` → `idle`、
`ready` → 変化なし。どの状態でもすべての要求を受け付けます。UI には状態と Program_Change メニュー
（`POST /api/devices/{id}/program/{instance}/change`）を表示します。Program_State、Reason_For_Halt、
Description_Of_Halt、Instance_Of はクライアントから書き込めません。

EDE はファイル内容・ファイル種別・アクセス方式を持たないため、インポートしたファイルは空の stream ファイルになります
（警告あり）。Program は名前のみインポートします。

Not supported：過渡状態 `loading`・`waiting`・`unloading`、現在の状態で無効な要求の拒否、実際のプログラム実行や
異常（`normal` 以外の Reason_For_Halt）、File_Size 書き込みによる切り詰め、Archive の意味づけ（単なる書き込み可能
フラグ）、AtomicWriteFile の Record_Count と送信レコード数の整合チェック。これらの厳密な規定は有償の ASHRAE 135
原文にしかありません。

#### Trend Log

`type: tl`（または `trend-log`）は、**同一デバイス**内の別オブジェクトをログ記録する（ポーリングまたは変化時）BACnet Trend Log オブジェクトを作成し、
サンプルをリングバッファに保持します（最も古いレコードから破棄され、
`stop-when-full` は false です）:

```yaml
- {type: tl, name: RoomTemp_Log, log_object: RoomTemp, log_interval: 60, buffer_size: 1000}
- {type: tl, name: RoomTemp_Cov, log_object: RoomTemp, logging_type: cov, client_cov_increment: 0.5}
```

| キー | デフォルト | 備考 |
|---|---|---|
| `log_object` | （必須） | ログ対象オブジェクトの名前。デバイス内に存在する必要があります |
| `log_property` | `present-value` | 対象の任意の数値 / 列挙 / ブール型プロパティ |
| `log_interval` | `60` | **シミュレーション時間**の秒（BACnet の `log-interval` は 1/100 秒単位で報告されます）。ポーリングモードのみ |
| `logging_type` | `polled` | `polled` または `cov`（BACnet の `logging-type`） |
| `client_cov_increment` | 対象の `cov-increment` | `cov` モードのみ。ログ記録される実数値の最小変化量 |
| `buffer_size` | `1000` | リングバッファのサイズ |
| `enabled` | `true` | `enable` プロパティの初期値（BACnet 経由および UI からも書き込み可能） |

サンプルはシミュレーション時計で取得され、シミュレーションの日時のタイムスタンプが付与されるため、
`time_scale: 3600` なら実時間 1 時間で、設定した間隔の 1 日分の履歴が得られます。1 回の tick
が `log_interval` より長い場合、取りこぼした間隔は 1 つのサンプルにまとめられます。バッファは
**ReadRange**（位置指定、シーケンス番号指定、時刻指定、または範囲なしでレスポンスに収まる全件）で読み取ります。`log-buffer` は ReadProperty では読み取れません。
`record-count` に `0` を書き込むとログがクリアされます。
`split_ac` と `power_meter` のテンプレートにはそれぞれ Trend Log が 1 つ含まれています。EDE のエクスポート / インポートは Trend Log を引き継ぎます
（後述の EDE を参照）。

**COV ログ**（`logging_type: cov`）: 一定間隔でサンプリングする代わりに、ログ対象の値が前回のレコードから
increment 以上変化したとき（`client_cov_increment` が設定されていればそれ（読み戻しは `client-cov-increment`）、なければ present value をログする場合は対象の `cov-increment`、
それもなければ任意の変化。ブール / 列挙 / 整数値は任意の変化でログされます）、
または対象の status flags が変化したときにレコードが追加されます。最初のレコードは、バッファが空の状態でログが有効化されると直ちに（クリア後も同様に）取得されます。
変化はシミュレーションの tick ごとに 1 回検出され、シミュレーション時計でタイムスタンプが付与されます。`log-interval` は 0 と読み取れます。
サポートしていません: `triggered` ロギングタイプ、他デバイスのオブジェクトのログ記録（したがって
それらへの COV サブスクリプション / `cov-resubscription-interval` も）、およびバッファ内の log-status / time-change レコード。

#### Schedule と Calendar

`type: sch`（または `schedule`）は、同一デバイスまたは**他のシミュレートされたデバイス**のオブジェクトに値を書き込む BACnet Schedule オブジェクトを作成します。
`type: cal`（または `calendar`）は、列挙した日付で `present-value` が true になる Calendar オブジェクトを作成します。

```yaml
- {type: cal, name: Holidays, dates: ["2026-12-25", {from: "2026-12-29", to: "2027-01-03"}, "*-01-01"]}
- type: sch
  name: Light_Sch
  targets:                      # written via list-of-object-property-references
    - Zone1_Cmd                 # object of this device
    - {device: AHU-1, object: Fan_Cmd}            # object of another simulated device (name or device id)
    - {device: 300100, object: "binary-value:4"}  # device outside the simulator: listed, never written
  priority_for_writing: 16
  default: "OFF"                # schedule-default
  weekly:
    weekdays: [{time: "08:00", value: "ON"}, {time: "18:00", value: "OFF"}]
    sat: [{time: "09:00", value: "ON"}, {time: "12:00", value: null}]   # null = back to default
  exceptions:
    - {calendar: Holidays, priority: 10, times: [{time: "00:00", value: "OFF"}]}
    - {date: "2026-11-03", priority: 5, times: [{time: "10:00", value: "ON"}]}
    - {date: {from: "2026-08-10", to: "2026-08-14"}, priority: 6, times: [{time: "00:00", value: "OFF"}]}
    - {date: {weeknday: ["*", 6, 5]}, priority: 8, times: [{time: "13:00", value: "OFF"}]}  # last Friday
  effective_period: {from: "2026-01-01", to: "2027-12-31"}   # optional, default always
```

| キー | デフォルト | 備考 |
|---|---|---|
| `weekly` | — | キーは `mon`..`sun`、または `weekdays` / `weekend` / `daily`。それぞれ `{time: "HH:MM[:SS]", value}` のリスト |
| `exceptions` | — | 特殊イベント: `date`（Calendar の `dates` と同じ形式: `*` ワイルドカード付きの `YYYY-MM-DD`、`{from, to}` 範囲、または `{weeknday: [...]}`）か `calendar`（Calendar オブジェクト名）のいずれか 1 つ、`priority` 1–16（1 が優先）、`times` |
| `default` | 0 / `OFF` / 1 | schedule-default。`weekly` / `exceptions` の少なくとも一方が必要です |
| `targets` | なし | 出力または値オブジェクト（すべて同種）: 名前（このデバイス）または `{device, object}`。`device` はシミュレートされたデバイスの名前または ID、`object` は名前または `type:instance`（`av:3`、`binary-output:1`）。シミュレータにない device ID には `object: type:instance` が必要です。`list-of-object-property-references` には `deviceIdentifier` 付きで現れますが、スキップされ（起動時に 1 回ログ出力）、ネットワーク経由では書き込まれません |
| `priority_for_writing` | `16` | コマンド可能な対象に使用する priority-array のスロット |
| `effective_period` | 常時 | `{from, to}`。期間外では Schedule は値を保持したまま何も書き込みません |
| `dates`（Calendar） | `[]` | 日付、`{from, to}` 範囲、または `{weeknday: [month, week-of-month, day-of-week]}`（`*` = 任意。month 13 / 14 = 奇数月 / 偶数月。week 1–5 = 1–7 日 … 29–31 日、6 = 月の最後の 7 日間、7–9 = それより前の 7 日ブロック。day 1 = 月曜日） |

値の型は対象に従います。アナログ → REAL、バイナリ → ENUMERATED（`0/1`、`true/false`、`ON/OFF`、
`active/inactive`、または対象のテキスト）、マルチステート → UNSIGNED の状態番号。対象がない場合、
値は REAL になります。時刻は引用符で囲んでください（`"18:00"`）。引用符がないと YAML 1.1 は `18:00` を数値 1080 として解釈します
（それでも理解はされますが、引用符を付けた方が明確です）。

Schedule は**シミュレーション時計**で動作するため、`time_scale` で早送りできます。bacpypes3 自身の Schedule
インタプリタは実時計と asyncio タイマーを使うため、シミュレータは Schedule オブジェクトと
評価ルールを維持しつつ、シミュレーションの日時から tick ごとに再評価します。値が変化したとき、または
weekly / exception スケジュールの時刻エントリに達したとき（値が同じでも。これによりスケジュールされた動作がオペレータの変更を上書きします）、
Schedule の `present-value` が設定され、その値が各対象に
`priority_for_writing` で書き込まれます（コマンド不可の値オブジェクトには `present-value` を直接設定）。スケジュールされた
動作の間には何も書き込まれません。したがって、クライアントからの relinquish は通常どおり動作し、Schedule は
次の時刻エントリで再び書き込みます。他のシミュレートされたデバイス内の対象には、そのデバイスのオブジェクトへ直接書き込まれます。
対象のデバイスの ReinitializeDevice は、スケジュールされた値を再コマンドします。COV サブスクリプションは維持されます。`weekly-schedule`、`exception-schedule`、
`schedule-default` は BACnet 経由で書き込み可能で、次の tick で反映されます（型が誤った値は
`reliability` を `configuration-error` にします）。例外エントリには日付、日付範囲、weekNDay、
Calendar 参照を使用できます。書き込まれた内容は設定の `weekly` / `exceptions` / `default` として保持されます（Save / Export。binary の値は 0 / 1、変更されたキーだけを書き換え、テンプレートの Schedule は上書きエントリとして保持）。設定で表せない内容（型の誤り、このデバイスの Calendar ではない Calendar 参照、対象が受け付けない値）は保持されず、設定には最後の有効な内容が残ります。`exception-schedule` は配列なので、Add/RemoveListElement は `property-is-not-a-list` を返します。Calendar の `date-list` も書き込み可能です。`list-of-object-property-references` を書き込むと対象が変わります（このデバイスまたは他のシミュレートされたデバイスにある Schedule と同種の出力 / 値オブジェクトの present-value、またはシミュレータ外のデバイス。それ以外は `value-out-of-range`）。どちらも設定に保持されます（Save / Export）。Schedule 自身の
`present-value` へのクライアント書き込み（Schedule のデータ型であること。そうでなければ `invalid-data-type`）は、すべての対象へ
`priority_for_writing` で転送され、次のスケジュール時刻エントリまで保持されます。`out-of-service` の設定有無にかかわらず受け付けられます。

サポートしていません: シミュレータ外のデバイス上の対象への書き込み（ネットワーク WriteProperty なし）。

`lighting` テンプレートには `Zone1_Cmd` を切り替える Schedule（平日 08:00 ON、18:00 OFF）があり、
`split_ac` テンプレートには `OnOff` 用の Schedule（平日 09:00–18:00）があります。テンプレートパラメータ
`schedule: false` で無効にできます。UI では Schedule と Calendar が現在値と次の遷移とともに一覧表示され、
行をクリックすると weekly / exception の表が表示されます。EDE エクスポートではオブジェクトタイプ 17 / 6 として出力され、EDE インポートでは
スキップされます。

#### アラーム（intrinsic reporting）

`type: nc`（または `notification-class`）は Notification Class オブジェクトを作成します。その `instance` が
通知クラス番号です。Web UI はデバイスのオブジェクト一覧に通知クラスを表示します（読み取り専用:
優先度、ack-required フラグ、受信先。編集は設定ファイルで行います）。

| キー | 意味 |
|---|---|
| `priority` | `[to-offnormal, to-fault, to-normal]`、デフォルトは `[100, 100, 200]` |
| `ack_required` | 3 つのフラグ、デフォルトは `[true, true, false]` |
| `recipients` | `{device: <id>` および/または `address: "<net>:<mac>" \| "<ip>:<port>", process_id, confirmed, transitions: [3 flags], from_time, to_time, days}` のリスト |

`device` のみで指定された受信先は Who-Is で解決されます（他のシミュレートされたデバイスなら直接。それ以外の場合、
Who-Is はルータ経由で送出されるため、受信先はシミュレータの UDP ポートで待ち受けている必要があり、通常は
別ホスト上の BMS です）。`address`（`"<ip>:<port>"` は BACnet/IP 側のステーションを意味します）を指定すると検索は省略されます。

任意の値オブジェクトに、intrinsic reporting を有効にする `alarm` ブロックを持たせることができます:

```yaml
- type: ai
  name: RoomTemp
  alarm: {notification_class: NC1, high_limit: 30, low_limit: 15, deadband: 0.5, time_delay: 60}
- {type: bi, name: FilterAlarm, alarm: {notification_class: 1, alarm_value: active}}
- {type: msi, name: Status, states: [Stopped, Running, Fault], alarm: {notification_class: 1, fault_values: [Fault]}}
```

| キー | 意味 |
|---|---|
| `notification_class` | 同一デバイス内の notification-class オブジェクトの名前またはインスタンス |
| `high_limit`, `low_limit`, `deadband`, `limit_enable` | アナログ（OUT_OF_RANGE）。`limit_enable` `[low, high]` のデフォルトは設定されている上下限 |
| `alarm_value` | バイナリ（CHANGE_OF_STATE）: `active` / `inactive` |
| `alarm_values`, `fault_values` | マルチステート: 状態番号またはテキスト。fault 値になるとオブジェクトは `fault` になります |
| `time_delay`, `time_delay_normal` | **シミュレーション時間**の秒（デフォルトは 0 / `time_delay`） |
| `event_enable` | `[to-offnormal, to-fault, to-normal]`、デフォルトはすべて true |
| `notify_type` | `alarm`（デフォルト）または `event` |

イベント状態はシミュレーション時計で評価されます（時間遅延は速度に従い、一時停止中は止まります。
書き込みは即座に評価されます）。遷移は Event_State、Event_Time_Stamps、Acked_Transitions、
および in-alarm ステータスフラグを更新し、受信先へ Confirmed / UnconfirmedEventNotification として送信され、イベントログにも
表示されます。シミュレータは AcknowledgeAlarm、GetEventInformation、GetAlarmSummary、
GetEnrollmentSummary に応答します（オブジェクトの通知クラスの受信先 + プロセス識別子による enrollment フィルタを含むすべてのフィルタ）。Web UI には行ごとのアラームバッジ、
**確認** ボタン、ヘッダーのアクティブアラーム数、および 表示 → アラーム が用意されています。`split_ac`、`ahu`、
`power_meter` テンプレートは `NC1`（受信先なし）といくつかのアラームを追加します。除外するにはテンプレートパラメータ
`alarms: false` を設定してください。`split_ac` の RoomTemp の上限（テンプレートパラメータ `high_limit`、
デフォルト 35 °C）は、テンプレートの外気温ピーク（33 °C）を上回るオーバーヒートアラームであるため、エアコンがスケジュールに従っている間、デモはアラームなしで起動・動作します。
アラームを確認するには、クライアントから `high-limit`（例: 28）を書き込んでください。

`event-enable`、`limit-enable`、`high-limit`、
`low-limit`、`deadband`、`time-delay`、`time-delay-normal`、`notification-class`（デバイスの notification-class
オブジェクトである必要があります）、`alarm-value` / `alarm-values` への BACnet 書き込み（WriteProperty / WritePropertyMultiple）は
反映され、設定にも書き込まれるため、
保存 / エクスポートでも維持されます。`acked-transitions` は読み取り専用です（WriteProperty は `write-access-denied` を返します）。

WritePropertyMultiple はまずすべての項目を検証し（オブジェクトの存在、プロパティの存在、配列インデックス、データ型、上記の
アラームプロパティのルール、コマンド可能なオブジェクトの Priority_Array）、1 つでも失敗した場合は何も書き込みません。
エラーは最初に失敗したオブジェクト / プロパティを示します。オブジェクト自身の書き込みフック内でのみ行われる値チェック
（例: Trend Log / Schedule の範囲チェック）は書き込み中に実行されるため、そのような失敗では、リクエストの先行する
項目が適用されたままになることがあります。

bacpypes3 0.1.0 は、リストが空の GetAlarmSummary / GetEnrollmentSummary ACK（何にも一致しないフィルタ）をデコードできず、
`invalid-tag` として報告します。シミュレータ自身は空の ACK を正しくエンコードし、
同一プロセス内で動作する bacpypes3 クライアント向けにデコーダへパッチを当てます（`sme_bacnet_sim/alarm.py`）。
他の bacpypes3 0.1.0 クライアントは、同じ修正を適用するまで同じエラーになります。
すでに `offnormal` のマルチステートオブジェクトが別のアラーム値に変化すると、`time_delay` の後に新しい
`offnormal -> offnormal` 遷移（および通知）が発生します。

制限事項: bacpypes3 自身の intrinsic reporting アルゴリズムは実時計で動作するため、シミュレータは
独自のものを使用します（`sme_bacnet_sim/alarm.py` を参照）。

サポートしていません: acknowledgment notification（通知タイプ `ack-notification`）。AcknowledgeAlarm には応答し、
Acked_Transitions も更新しますが、受信先への通知は送信されません。また、上記の事前検証を超える WritePropertyMultiple の厳密な all-or-nothing セマンティクス（適用済みの書き込みのロールバック）にも対応していません。SME BACnetSim は無償で、
公開情報のみから構築されています。有償の ASHRAE 135 の本文からしか仕様を確定できない挙動は対象外としています。

#### イベントエンロールメント（algorithmic reporting）

`type: ee`（または `event-enrollment`）は Event Enrollment オブジェクトを作成します。同じデバイスの別の値オブジェクトの
present-value を監視し、Notification Class 経由で通知するため、`alarm` ブロックを持たないポイント（テンプレートの温度など）でも
アラームを出せます：

```yaml
- type: ee
  name: RoomTempWatch
  monitored_object: Temperature
  event_type: out-of-range
  event_parameters: {low_limit: 18, high_limit: 28, deadband: 0.5}
  notification_class: RoomAlarms
  time_delay: 60
- {type: ee, name: ModeWatch, monitored_object: OperationMode, event_type: change-of-state,
   event_parameters: {alarm_values: [Maintenance]}, notification_class: 1, notify_type: event}
```

| キー | 意味 |
|---|---|
| `monitored_object` | 同じデバイスの値オブジェクト名（Object_Property_Reference = その present-value） |
| `event_type` | `out-of-range`（アナログ、Accumulator を除く）または `change-of-state`（バイナリ / マルチステート） |
| `event_parameters` | out-of-range：`low_limit`、`high_limit`（両方必須・常に有効）、`deadband`；change-of-state：`alarm_values`（状態番号またはテキスト、バイナリは `active` / `inactive`） |
| `notification_class` | 同じデバイスの notification-class オブジェクトの名前またはインスタンス |
| `time_delay`、`time_delay_normal` | **シミュレーション**秒（既定 0 / `time_delay`）；`time_delay` は Event_Parameters の Time_Delay |
| `event_enable` | `[to-offnormal, to-fault, to-normal]`、既定はすべて true |
| `notify_type` | `alarm`（既定）または `event` |

イベントエンロールメントは intrinsic reporting と同じイベント状態遷移、通知、AcknowledgeAlarm、
GetEventInformation / GetAlarmSummary / GetEnrollmentSummary、Web UI（バッジと **確認** ボタン付きの行、表示 → アラーム）を使います。
`event-parameters`（同じイベントタイプ）、`event-enable`、`notify-type`、`time-delay-normal`、`notification-class` への
BACnet 書き込みは反映され、設定にも書き戻されます。`acked-transitions` は読み取り専用です。デモ設定の `Room-Sensor-101` に
1 つあります。EDE エクスポートにはイベントエンロールメント（オブジェクトタイプ 9）が出力されます。EDE インポートでは
警告付きでスキップします（EDE は監視対象やパラメータを持たないため）。

Not supported：イベントタイプ `floating-limit`、`change-of-value` およびその他すべて（正確なアルゴリズムは ASHRAE 135 にのみ
規定）、イベントエンロールメントの故障検出（`fault` 状態 / change-of-reliability なし）、他デバイスのオブジェクトや
present-value 以外のプロパティの監視、BACnet 書き込みによる `event-type` / `object-property-reference` の変更、
CreateObject / DeleteObject によるイベントエンロールメントの作成 / 削除。イベントエンロールメントが監視している値オブジェクトは
削除できません。

#### Life Safety Point と Life Safety Zone

```yaml
      - {type: lsp, name: Smoke-101, description: Smoke detector}   # life-safety-point (object type 21)
      - type: lsp
        name: Heat-101
        value: quiet               # initial state (BACnetLifeSafetyState: quiet, pre-alarm, alarm, fault, ...)
        mode: "on"                 # BACnetLifeSafetyMode (default on; quote on / off in YAML)
        accepted_modes: ["on", "off", test]   # default [off, on, test]
        operation_expected: none   # BACnetLifeSafetyOperation, read-only (default none)
        silenced: unsilenced       # initial BACnetSilencedState
        behavior: {type: random_alarm, probability: 0.001, state: alarm}  # optional, per sim second
      - {type: lsz, name: Zone-101, zone_members: [Smoke-101, Heat-101]}  # life-safety-zone (object type 22)
```

完全な状態遷移は ASHRAE 135 にしか規定されていないため、シミュレーターは簡略化したモデルを使います。

- **Tracking_Value** は検知器の現在状態です。UI（行の検知状態メニュー、
  `POST /api/devices/{id}/life-safety/{type:instance}/state`）または任意の `random_alarm` behavior（ランダムに
  `state` になり、次の tick で `quiet` に戻る）で設定します。BACnet クライアントからは読み取り専用です。
- **Present_Value** は Tracking_Value が `quiet` 以外の間それに追従し、`quiet` に戻っても reset まで
  **ラッチ**されます。present-value への BACnet 書き込みは out-of-service 中のみ受け付けます。
- **Zone** の Tracking_Value は、Zone_Members の順で最初に `quiet` でないメンバーの present value
  （全員 `quiet` なら `quiet`）です。これは簡略化で、状態間の重大度の順序は適用しません。
- **LifeSafetyOperation**：`silence` / `silence-audible` / `silence-visual` は Silenced の audible / visible
  部分をセットし、`unsilence*` はクリアします。`reset` / `reset-alarm` / `reset-fault`（ここではすべて同じ）は
  Tracking_Value を Present_Value にコピーして unsilence します。`none` は何もしません。Zone への操作は
  メンバーにも適用され、object identifier なしの場合はデバイスの全 Life Safety オブジェクトに適用されます。
  ベンダー固有の操作は `services` / `optional-functionality-not-supported`、他のオブジェクト種別は `object` /
  `unsupported-object-type` を返します。すべての操作はイベントログに記録されます。
- **mode** は書き込み可能ですが accepted-modes のいずれかである必要があります（違反時 `property` /
  `value-out-of-range`）。**zone-members** は書き込み可能（WriteProperty、AddListElement / RemoveListElement）で、
  メンバー名として設定に書き戻されます（他デバイスへの参照は無視）。
- ReinitializeDevice で設定どおりの状態に戻ります。EDE エクスポートに含まれ（object type 21 / 22、値は状態番号）、
  EDE インポートでは種別・名前・状態を保持します。

非対応：change-of-life-safety イベント通知（alarm-values、life-safety-alarm-values、fault-values とイベント
プロパティは評価しません）、状態の重大度順序とモード依存の遷移、maintenance-required / direct-reading /
setting の動作、CreateObject / DeleteObject による Life Safety オブジェクトの作成 / 削除。

### デバイス管理サービス

各シミュレートデバイスは以下も提供します（bacpypes3 0.1.0 はこれらの多くをサーバ側で未実装または不完全なままにしているため、
シミュレータが `sme_bacnet_sim/engine.py` / `sme_bacnet_sim/devmgmt.py` で実装しています）:

- **COV increment のデフォルト**（`cov_increment` のないアナログオブジェクト）: `behavior` を持つポイント（毎 tick 変化する）には、
  そのスパンの 1 %（オブジェクトの `min` / `max`、なければ behavior の `min` / `max`）が設定され、それ以外は
  単位ごとのデフォルト（°C / kW / kWh / A は 0.1、% / %RH / V / m³/h は 0.5、W / Pa は 1、ppm / lx / W/m² は 5、
  Hz は 0.01。`sme_bacnet_sim/engine.py` の `_UNIT_COV` を参照）、それもなければ `0` になります。behavior のないポイントは `0`（= 任意の変化）のままです。
  上書きするには `cov_increment` を明示的に設定してください。
- **SubscribeCOV**（confirmed / unconfirmed、lifetime 付き）を Accumulator 以外のすべての値オブジェクトで（Accumulator は SubscribeCOVProperty のみ、[Accumulator](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/accumulators-loops/) を参照）: presentValue が
  `covIncrement`（アナログ）以上変化したときに通知されます（behavior、BACnet 書き込み、UI のいずれによる変化でも）。また status flags
  （alarm、fault、out-of-service）が変化したときにも通知されます。**SubscribeCOVProperty** は任意のプロパティに対して、クライアントの COV increment
  （デフォルト: present-value ではオブジェクトの `covIncrement`）で動作し、通知にはプロパティと
  status flags が含まれます。
- 値オブジェクト（AI/AO/AV/BI/BO/BV/MSI/MSO/MSV、Accumulator、Pulse Converter）に対する **CreateObject / DeleteObject**: オブジェクトタイプ（最初の空き
  インスタンス）またはオブジェクト識別子で指定でき、任意の初期値を指定できます: object-name、present-value、description、
  units / cov-increment（アナログ）、active-text / inactive-text（バイナリ）、state-text（マルチステート、デフォルトは
  `State 1`、`State 2`）、out-of-service。作成されたオブジェクトは実行中の設定のデバイスの `objects` に追加され
  （保存 / エクスポートでも維持されます）、UI にも即座に表示されます。削除すると `objects` から取り除かれます。
  オブジェクトがテンプレート由来の場合、その名前はデバイスの `removed` リストに追加され、テンプレート展開時にスキップされます
  （テンプレートのオブジェクトを戻すには `removed` から名前を削除します。同名のオブジェクトを作成した場合も
  `removed` から外れます）。削除できないもの（`object` / `object-deletion-not-permitted`）:
  Device オブジェクト、Network Port、Trend Log、Schedule、Calendar、Notification Class、File、Program、Loop（設定ファイルでのみ定義）、
  Event Enrollment、Life Safety Point / Zone、および Trend Log にログ記録されている、Schedule から書き込まれている、
  Pulse Converter / Loop から参照されている、または Event Enrollment で監視されている値オブジェクト。作成時のエラーは、失敗した
  要素番号付きの CreateObject-Error を使用します（`dynamic-creation-not-supported`、`object-identifier-already-exists`、`duplicate-name`、
  その他のプロパティには `write-access-denied`、`invalid-data-type`、`value-out-of-range`）。
- **TimeSynchronization / UTCTimeSynchronization**（デバイス宛て、またはルータ / ブロードキャスト宛て）: シミュレーション時計を
  受信した時刻を示すように移動します（UTC はホストのタイムゾーンで変換されます）。経過したシミュレーション時間は進み続け、Schedule は即座に再評価され、
  Trend Log は新しい時計で継続します。*シミュレーション → PC の時計に合わせる*（または `POST /api/simulation {"set_time": ...}`）は、UI から同じ操作を行います。
- **DeviceCommunicationControl** の enable / disable / disable-initiation（分単位の任意の継続時間付き）。継続時間は**実時計**で
  計測されます（標準では継続時間は実世界のタイムアウトであり、シミュレーション速度とは無関係です）。disable 中は、
  デバイスは DeviceCommunicationControl と ReinitializeDevice 以外をすべて無視し、何も送信しません（I-Am、COV、イベント通知なし）。
  disable-initiation はリクエストと Who-Is には応答しますが、それ以外の送信は行いません。UI のデバイスヘッダーには
  *通信を有効にする* ボタン付きで状態が表示されます。
- **ReinitializeDevice** の warmstart: 値は設定された初期値に戻り、priority array は
  relinquish され、out-of-service は解除され、behavior とアラームはリセットされ（イベント状態は normal、すべて acknowledge 済み）、
  通信は再有効化されます。Coldstart: 同じ処理に加えて Trend Log のバッファがクリアされます。その他の状態は
  `services` / `optional-functionality-not-supported` を返します。

これらのサービス用のデバイスキー:

```yaml
  - device_id: 1002
    name: AC-1F-East
    dcc_password: secret      # DeviceCommunicationControl password (default: none = not checked)
    reinit_password: boot     # ReinitializeDevice password (default: none = not checked)
    removed: [FilterAlarm]    # template objects deleted with DeleteObject (written by the simulator)
```

パスワードが誤っている場合は `security` / `password-failure` が返されます。

### TextMessage、PrivateTransfer、リスト要素サービス

- シミュレートデバイスが受信した **ConfirmedTextMessage / UnconfirmedTextMessage** はイベントログ（種別
  `text-message`：送信元アドレスとデバイス、priority、message class、本文）に記録されます。シミュレートデバイス
  からの送信は `POST /api/devices/{id}/text-message`
  `{"message": "...", "address": "100:2", "priority": "normal", "message_class": 5, "confirmed": false}`
  （`address` の既定はグローバルブロードキャスト `*:*` で、confirmed にはできません。`message_class` は数値または文字列）。
- **ConfirmedPrivateTransfer / UnconfirmedPrivateTransfer** はイベントログ（種別 `private-transfer`）に記録されます。
  confirmed 要求にはデバイスの `private_transfer` リストの宣言どおり応答します。`result: echo`（既定）は
  service parameters をそのまま result block として返し、`null` は result block なし、文字列 / 整数 / 実数 /
  真偽値はその値を返します。該当エントリがない場合は ConfirmedPrivateTransfer-Error `services` /
  `optional-functionality-not-supported` を返します。デバイスはサービス自体をサポートしており、その vendor /
  service number だけが未対応なので、サービス全体の欠如を意味する `unrecognized-service` reject ではなくこの
  エラーを使います。
- **AddListElement / RemoveListElement** は書き込み可能な任意のリスト型プロパティ（例：Notification Class の
  recipient-list、Calendar の date-list、Schedule の list-of-object-property-references、Life Safety Zone の
  zone-members）に対応します。要素は bacpypes3 のプロパティ型でデコードされ、新しいリストはリスト全体の
  WriteProperty とまったく同じように書き込まれます（同じチェックと後処理）。追加時、既存要素は無視します。
  エラー（Add/RemoveListElement-Error）：未知のオブジェクト / プロパティ、`services` / `property-is-not-a-list`
  （リストでない）、`property` / `property-is-not-an-array`（配列インデックス指定）、`write-access-denied`、
  `invalid-data-type`、削除時にリストにない要素は `services` / `list-element-not-found`（最初の該当要素の
  1 始まりの番号付き）。設定への書き戻し（WriteProperty と同様。テンプレート由来のオブジェクトは上書きエントリとして保持）：
  zone-members、recipient-list（通知送信にも即反映）、date-list、list-of-object-property-references（Schedule は新しい対象へ書き込みます）。

```yaml
  - device_id: 1006
    name: Room-Sensor-101
    private_transfer:
      - {vendor_id: 999, service_number: 1}              # result: echo (default)
      - {vendor_id: 999, service_number: 2, result: 42}  # fixed value
```

非対応：PrivateTransfer パラメータのベンダー固有の意味（デコードしません）、ルーターデバイスでの TextMessage、
上記チェック以外に ASHRAE 135 が個々のプロパティについてのみ定める AddListElement / RemoveListElement の規則。

### Behavior

| `type` | パラメータ | 例 |
|---|---|---|
| `sine` | `min max period phase noise` | 日周期や周期的な変動 |
| `random` | `min max` | 一様ノイズ |
| `random_walk` | `min max step` | ドリフトするセンサ |
| `expr` | `expr` | `"Zone1_Cmd"`、`"1.732 * Voltage * Current * PowerFactor / 1000"` |
| `follow` | `target tau noise` | 目標値への一次遅れ: `"SetPoint if OnOff else 30"` |
| `ramp` | `target rate` | 目標値へシミュレーション時間 1 秒あたり最大 `rate`（既定 1）ずつ近づく: `"PowerSetpoint"` |
| `counter` | `rate` | 単位/秒を積算: `"Power / 3600"` → kWh |
| `pulse` | `rate` | Accumulator のパルス数/秒（端数は繰り越し）: `"ActivePower * 100 / 3600"` |
| `replay` | `file column interpolate loop offset` | CSV 時系列の再生（下記） |

**CSV 再生**（`replay`）: CSV の 1 列目がタイムスタンプ（経過時間 `HH:MM:SS` または秒、あるいは ISO 日時）、
残りの列が値の系列です。各ポイントが `file` と `column` を指定するので、1 つの CSV で複数ポイントを駆動できます
（ファイルは 1 回だけ解析）。相対パスは設定ファイルのディレクトリ基準です。再生時刻 0 は先頭行で、シミュレーション
時計に従って進む（`simulation.time_scale` に追従）。`interpolate: linear`（既定）または `step`（直前の行を保持）。
バイナリ / マルチステートは常に step 保持（`active` / `inactive` / `1` / `0`、状態番号）。`offset` で途中から開始
（`"06:00:00"`、秒、ISO CSV なら ISO 日時）、`loop: true` で繰り返し、そうでなければ最終値を保持。空セルは直前の値を
保持します。不正なタイムスタンプ・逆行する行・存在しない列は設定読込時にエラーになります。ポイント行に再生位置
（例 `replay 06:12:30 (26%)`）を表示。例: `configs/replay-example.yaml` と `configs/data/day-profile.csv`:

```csv
time,oat,rh,occupied,mode
00:00:00,13.8,71,inactive,1
08:00:00,17.2,64,active,2
19:00:00,20.2,56,inactive,1
24:00:00,13.8,71,inactive,1
```

```yaml
- {type: ai, name: OutdoorTemp, units: degreesCelsius,
   behavior: {type: replay, file: data/day-profile.csv, column: oat, loop: true, offset: "06:00:00"}}
- {type: bi, name: Occupied,
   behavior: {type: replay, file: data/day-profile.csv, column: occupied, loop: true, offset: "06:00:00"}}
```

式はサンドボックス化された Python の式です。使用できる名前: デバイスのオブジェクト名、`t`（シミュレーション秒）、
`dt`、`hour`（シミュレーション時計、0–24）、他のデバイスを読み取る `pv("Device", "Object")`、および
`sin cos tan exp log sqrt pi abs min max round int float bool sum clamp random uniform noise gauss`。

**out of service** のオブジェクトは behavior に従わなくなります。これを利用して固定値やフォールトを注入できます。
UI からシミュレートされた入力に書き込むと、自動的に out of service になります。

### テンプレート

`lighting`、`split_ac`、`ahu`、`power_meter`、`env_sensor`、`pv_inverter`、`custom` — 詳細は
[sme_bacnet_sim/templates.py](sme_bacnet_sim/templates.py) を参照してください。独自のテンプレートは約 20 行の関数で追加できます。

### EDE のインポート / エクスポート

SME BACnetSim は EDE ファイル（B.I.G.-EU Engineering Data Exchange、レイアウト 2.3）を読み書きできます。これは
多くの BACnet ツールやインテグレータがやり取りする CSV 形式のポイントリストです。

- **エクスポート**: `EDE` ボタン（`GET /api/config/export?format=ede`）で、メインファイル
  `sme-bacnet-sim-ede.csv`（オブジェクトごとに 1 行、加えてオブジェクトタイプ 8 のデバイス行 1 行。オブジェクトタイプと
  単位は数値コード。テンプレートは展開済み）と、ステートテキストファイル `sme-bacnet-sim-ede-statetexts.csv`
  （バイナリオブジェクト: Text 1 = inactive、Text 2 = active。マルチステートオブジェクト: 状態 1..N）を含む zip をダウンロードします。
- **インポート**: メイン CSV を選択します。必要に応じてステートテキスト CSV（またはエクスポートした zip）も一緒に選択します。
  ステートテキストファイルはヘッダーで識別されます。区切り文字はセミコロンまたはカンマ、UTF-8（BOM の有無を問わない）と
  cp1252 が受け付けられます。行はデバイスインスタンスごとに 1 つのデバイスにグループ化されます（名前はデバイス行から取得、
  なければ `Device-<id>`）。AV/BV/MSV で `settable = Y` の場合、そのオブジェクトはコマンド可能になります。シミュレータが
  サポートしていないオブジェクトタイプはスキップされ、イベントログに警告として報告されます。実行中の設定のネットワーク設定と
  シミュレーション設定は維持されます。インポートされたオブジェクトは静的です（behavior なし）。
- **Trend Log**（オブジェクトタイプ 20）: エクスポートでは、Trend Log の設定が `vendor-specific-address`
  列に `|` で区切った `key=value` のペアとして書き込まれます（例: `log_object=RoomTemp|log_interval=60|logging_type=cov`。
  キーは YAML と同じ）。そのため、エクスポートしたファイルは Trend Log ごと再インポートできます。他のツールのファイルにはログ対象
  オブジェクトの参照がないため、インポート時には、`<name>_Log` という名前の Trend Log に対して `<name>` が存在すればそれをログ対象とし、
  存在しなければデバイスの最初のアナログ / バイナリ / マルチステートオブジェクトをログ対象にして（ポーリング、60 秒）、警告を出します。
- **Accumulator / Pulse Converter / Loop**（オブジェクトタイプ 23 / 24 / 12）: 上の「オブジェクト」を参照してください。
- **hi-limit / low-limit** は、アナログオブジェクトの `alarm.high_limit` / `alarm.low_limit` にマップされます。インポート時、アラームは
  デバイスの最初の Notification Class を使用します。ファイルにない場合は `NC-1`（インスタンス 1、受信先なし）が
  作成されます。Notification Class はデフォルトの優先度・受信先なしでインポートされます（EDE にはそのための列がありません）。
  その他のアラーム設定（deadband、time delay、バイナリ / マルチステートのアラーム値）は EDE では引き継がれません。

- **チェック**: 数値のセル（`present-value-default`、`min-present-value`、`max-present-value`、`hi-limit`、
  `low-limit`、`unit` など）が空でなく読み取れない場合、インポートは失敗します（400、何も適用されません）。
  エラーには CSV ファイル名、行、列が示されます（*インポート結果* ダイアログではシート列にファイル名）。
  binary オブジェクトの present value は `0`、`1`、`true`、`false`、`on`、`off`、`active`、`inactive` または
  数値のみ受け付けます。

### Excel ポイントリスト

ファイル → **空の Excel テンプレートをダウンロード**（`GET /api/config/xlsx-template`）で空の `.xlsx` ポイントリスト、
ファイル → エクスポート → **Excel ポイントリスト**（`GET /api/config/xlsx`）で稼働中の設定を出力し、
ファイル → インポートで `.xlsx` を読み込めます。シート: `Devices`（1 行 1 デバイス: `device_id`, `name`, `template`,
`params`, ベンダー / 設置場所 / パスワード）、`Points`（1 行 1 オブジェクト: `device_id`, `type`, `instance`, `name`,
`units`, `value`, `commandable`, `min` / `max`, `cov_increment`, `state_texts`, active / inactive テキスト, `behavior`,
`alarm_class` / `alarm_high_limit` / `alarm_low_limit` / `alarm_deadband` / `alarm_values` / `alarm_time_delay`）、
`StateTexts`（`ref`, `text_1..N`）、任意の `Network` シート（`key` / `value`）。列名は英語で、ヘッダー直下の
`#` コメント行に日本語 / 中国語の説明があります。専用列のない設定は `extra` 列に YAML の flow マッピングで入るため、
エクスポート → インポートで元に戻ります。インポートエラーにはシート・行・列が付き
（`Points row 12, column 'instance': not an integer`）、警告はイベントログに出ます。詳細: [docs/ja/excel.md](docs/ja/excel.md)。

### 実機デバイスのクローン

`sme-bacnet-sim clone` は実機の BACnet デバイスを（読み取り専用で）読み取り、シミュレータの設定を書き出します。以後のテストは
オフラインで行えます。詳細: `docs/ja/cloning.md`。

- **事前にお客様の許可を得てください**。非稼働時間帯を推奨します。まず狭い `--who-is` 範囲で試し、`--rate` は既定値
  （5 要求/秒）のままにしてください。MS/TP やローエンドのコントローラは負荷がかかりやすいためです。
- **読み取り専用の保証**: クローンのクライアントが送れるのは Who-Is、ReadProperty、ReadPropertyMultiple だけです
  （それ以外の APDU はコードで拒否し、テストで確認）。他のデバイスからの要求には応答しません。
- **ゲートウェイ（Moxa など ARM）では Docker を使います**。Who-Is / I-Am のため `--network host` が必須です:

  ```sh
  docker load -i sme-bacnet-sim-<ver>-linux-<arch>.tar.gz      # オフライン。または: docker pull ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver>
  docker run --rm --network host --user "$(id -u):$(id -g)" -v "$PWD":/out \
    ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver> sme-bacnet-sim clone --who-is 1000-1010 -o /out/site.yaml
  ```

  イメージは `linux/amd64` / `linux/arm64` / `linux/arm/v7`（`uname -m` が `armv7l` の Moxa など）。オフラインの
  ゲートウェイでは GitHub Release から `sme-bacnet-sim-<ver>-linux-<arch>.tar.gz`（`amd64` / `arm64` / `arm-v7`）を
  ダウンロードし、FTP などで転送してそのまま `docker load -i` します（gunzip 不要）。詳細は `docs/ja/cloning.md`。

  Python 3.11 以上があれば、チェックアウトから `pip install .`（venv または `pip install --user .`）。PyInstaller 実行ファイルは
  x86-64 の Windows 向けのみです（Linux / macOS / ARM 向けはありません）。
- **対象**: `--who-is LOW-HIGH`（ローカルブロードキャスト）、`--address IP[:PORT]`（ユニキャスト。`--devices ID` と併用すると
  Who-Is なし）、`--network N`（`--address` と併用でネットワーク N へのルータ）、`--devices ID,...`。いずれかが必須です。
- **サブネット越え**: `--foreign-bbmd HOST[:PORT]`（と `--foreign-ttl`）で BBMD にフォーリンデバイスとして登録し、ブロードキャストの
  I-Am 応答を受け取ります。例: `clone --foreign-bbmd 192.168.251.8 --who-is 0-4194302`。
- **その他のオプション**: `--ip`、`--port`（既定 47808）、`--client-device-id`（既定 4194300）、`--rate`、`--timeout`、
  `--retries`、`--no-rpm`、`--object-list-file`（object-list を読めないデバイスのオブジェクト表）、`--no-keep-ids`、
  `--resume`、`-o OUT.yaml`。
- object-list は配列インデックスで読み取ります（セグメンテーション不要）。RPM は ReadProperty にフォールバックし、要求は
  デバイスの max-apdu に収まるようにします。YAML はデバイスごとに書き直され（Ctrl+C でも読み取り済みは残る）、
  `OUT.yaml.log.jsonl` にすべての要求・応答・エラー・警告を記録します。
- クローンされる内容: デバイス情報、対応する全オブジェクトタイプの名前・単位・ステートテキスト・COV 増分・commandable・
  アラームパラメータ、Notification Class、Schedule、Calendar、Trend Log、その他対応オブジェクトの設定。クローンされないもの:
  ファイルの内容、アドレス指定の受信者、他デバイスへの参照（ログに警告）。
- **ゲートウェイ上の既存 BACnet クライアントとの共存**（例: 47808 の BAC0）: `--port 47809` を使います。I-Am は 47808 宛てに
  なることがあるため `--address <デバイス IP> --devices <id>` を使い、4194300 が衝突する場合は `--client-device-id` を指定します。
- **オフライン**: 現場で何も実行できない場合は、お客様のツールから EDE をエクスポートして EDE インポートを使います。
- **replay 用の値の記録**: `sme-bacnet-sim record` が present-value をポーリング（RPM、失敗時は ReadProperty）して `replay`
  Behavior 用の CSV に書き出します。`--trend-log` では Trend Log のバッファを ReadRange で読みます。clone と同様に読み取り専用で、
  `--duration` / `--count` / Ctrl-C で停止し、`--resume` で追記します。詳細は `docs/ja/cloning.md`。

  ```sh
  sme-bacnet-sim record -c site.yaml --address 192.168.1.50 --interval 60 --duration 8h -o data/site.csv
  ```

### コピー / 貼り付けとプロパティグリッド

- **デバイス**: デバイスヘッダーの「コピー」（または一覧のデバイスを右クリック、ポイント未選択時の Ctrl+C）の後、
  「貼り付け」（ヘッダーのボタン、「編集 → 貼り付け」、Ctrl+V）で複製を追加します。デバイス ID はコピー元の次の空き番号、
  名前は `Name (copy)` です。「デバイスを追加」と同様に設定へ反映されます。
- **ポイント**: Ctrl / Shift クリックで行を選択して Ctrl+C（または「編集 → コピー」）、デバイス（同じでも別でも可）を
  選択して Ctrl+V。貼り付けたオブジェクトは型ごとの次の空きインスタンス番号を使い、名前が重なると `(copy)` を付けます。
  参照（`log_object`、スケジュールの `targets` / 例外の `calendar`、`input_object`、ループの `*_object`、
  `monitored_object`、`notification_class`、`alarm.notification_class`）は名前のまま保持し、同じ貼り付けに含まれる
  オブジェクトへの参照は名前を変えたコピーを指します。参照先の名前が貼り付け先デバイスに無いオブジェクトは貼り付けず、
  理由を表示してイベントログに記録します。Ctrl+C / Ctrl+V はテキスト入力やダイアログにフォーカスが無いときだけ働きます。
  クリップボードはページ内メモリです。
- **プロパティ**: 行の ⚙ ボタン（デバイスオブジェクトはヘッダーの「プロパティ」）で BACnet オブジェクトの全プロパティを
  プロパティ識別子順に、値・データ型・書き込み可否とともに表示します。書き込みは BACnet WriteProperty 要求と同じ経路を
  通ります（同じチェック、アラームプロパティの設定への書き戻し）。コマンダブルな Present_Value は優先度を選んで書き込み、
  または解除できます。編集できるのは基本型（real、double、unsigned、integer、boolean、enumerated、character string）
  のみで、構造型（配列・リスト・シーケンス）は JSON で表示し UI からは読み取り専用です。Object_Identifier・Object_Type・
  Property_List は UI から書き込みません。

## HTTP API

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

## 開発

```powershell
.venv\Scripts\pip install pytest
.venv\Scripts\python -m pytest -q
```

エンドツーエンドテストは UDP 47900 でシミュレータを起動し、bacpypes3 クライアントからルータ経由で
通信します。

## smart-edge のシミュレータシリーズ

SME BACnetSim は、smart-edge が公開している無料・MIT ライセンスのプロトコルシミュレータシリーズの 1 つです。
Web UI と操作体系は共通なので、1 つ覚えれば他のシミュレータも同じ感覚で使えます。

| シミュレータ | 対象 | ドキュメント |
|---|---|---|
| **SME BACnetSim**（本プロジェクト） | BACnet/IP デバイスシミュレータ | [ドキュメント](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/) |
| [SME ModbusSim](https://github.com/smartedge-tech-dev/sme-modbus-sim) | Modbus TCP / RTU / UDP / TLS スレーブ（サーバー）シミュレーター | [ドキュメント](https://smartedge-tech-dev.github.io/sme-modbus-sim/ja/) |
| [SME OCPPSim](https://github.com/smartedge-tech-dev/sme-ocpp-sim) | OCPP 1.6J / 2.0.1 充電器シミュレーター | [ドキュメント](https://smartedge-tech-dev.github.io/sme-ocpp-sim/ja/) |

smart-edge のオープンソースツール一覧: <https://smartedge-tech.com/open-source/>

## 商用サポートとカスタム開発

SME BACnetSim は **smart-edge** — 南京智届科技有限公司（Nanjing Smart-Edge Technology Co., Ltd.、智届科技）が開発しています。
同社は 2023 年の創業以来、太陽光、蓄電池、EV などの分散型エネルギーリソース向けに、機器制御から
クラウド、電力市場までのエンドツーエンドのソフトウェアを開発してきました。製品には、
AERIS RA プラットフォーム（リソースアグリゲーター向け）と、日本の電力市場向けの AC システム（アグリゲーションコーディネーター）が
あります。チームは日本語でプロジェクトをサポートしており、要件定義から
設計、実装、運用・保守まで対応します。

サービス:

- エネルギーマネジメントシステム（EMS）、クラウドおよびオンサイト
- 電力市場向けの RA / AC システム（JEPX、EPRX、OCCTO）
- エッジ IoT および機器制御ソフトウェア
- 機器連携: Modbus、MQTT、BACnet、ECHONET Lite、OpenADR 2.0b
- エネルギー予測とデータ分析
- クラウドインフラの設計・構築・運用

SME BACnetSim への機能追加や、お使いのデバイスまたは EMS との連携支援が必要ですか？ お気軽にお問い合わせください:

- Web サイト: <https://smartedge-tech.com>
- お問い合わせページ: <https://smartedge-tech.com/contact/>
- E-mail: [business@smartedge-tech.com](mailto:business@smartedge-tech.com)

## ライセンス

[MIT](LICENSE)、Copyright (c) 2026 smartedge-tech.com。第三者コンポーネント（bacpypes3、sme-sim-common、FastAPI、
uvicorn、Python など）とそのライセンスの概要は [THIRD-PARTY-NOTICES](THIRD-PARTY-NOTICES) にまとめています（Windows
実行ファイル、Docker イメージ、PyPI パッケージに同梱）。ライセンス全文は `THIRD-PARTY-LICENSES.txt` にあり、Windows
実行ファイルと Docker イメージのビルド時に生成して同梱します（GitHub リリースにも添付）。

BACnet は ASHRAE の登録商標です。本プロジェクトは ASHRAE とは関係がなく、ASHRAE の承認を受けたものではありません。
