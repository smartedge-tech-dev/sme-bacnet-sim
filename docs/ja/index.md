---
title: 無料の BACnet/IP シミュレータ（Web UI 付き）
description: 無料・オープンソースの BACnet/IP デバイスシミュレータ。Windows / Linux / Docker で動作し、実機なしで BEMS・EMS・ゲートウェイなどの BACnet クライアントを試験できます。
---

# SME BACnetSim


ライブ Web UI を備えた、無料・オープンソース（MIT）の BACnet/IP デバイスシミュレータ（BACnet サーバ
エミュレータ）です。Windows / Linux / Docker で動作します。照明コントローラ、エアコン、AHU、
電力メータ、センサ、PV インバータ、あるいは YAML で記述した任意のデバイスをシミュレートし、実際の BACnet クライアント
（Yabe、Niagara、自作の EMS など）が読み取り・操作している間、その値の変化をブラウザ上で確認できます。

![ポイントのライブ値とトレンドグラフ](../assets/screenshots/ja/live.gif)

[bacpypes3](https://github.com/JoelBender/BACpypes3)（asyncio ベースの BACnet スタックで、BACnet/IP、
IPv6、BACnet/SC をサポート）と FastAPI の上に構築されています。フロントエンドのビルド手順は不要です。

SME BACnetSim は無償の MIT ライセンスで、[smart-edge (智届科技)](https://smartedge-tech.com) が開発しています —
カスタム開発も承っています。[商用サポートとカスタム開発](commercial-support.md) をご覧ください。

## 機能

- **BACnet/IP サーバ + 内蔵ルータ** — 1 つの UDP ポートで多数のデバイスを公開し、1 回の Who-Is で全台を検出。サブネット越えは BBMD / Foreign Device 登録で ([詳細](foreign-device.md))
- **コマンド可能なポイント** — Analog / Binary / Multi-state の Input・Output・Value。16 レベルの Priority Array、relinquish、out-of-service、COV に対応 ([詳細](objects.md))
- **豊富なオブジェクト** — Accumulator、Pulse Converter、Loop、File、Program、Trend Log、Schedule、Calendar、Life Safety Point / Zone ([詳細](objects.md))
- **アラームとイベント** — intrinsic / algorithmic reporting、Notification Class、確認応答、Alarm / Event / Enrollment Summary ([詳細](alarms.md))
- **デバイス管理サービス** — SubscribeCOV(Property)、WritePropertyMultiple、Create / DeleteObject、ReadRange、ファイルアクセス、DeviceCommunicationControl、ReinitializeDevice、時刻同期、TextMessage、PrivateTransfer ([詳細](device-management.md))
- **リアルな挙動** — sine、random walk、式、一次遅れ、積算、パルス、CSV リプレイを倍速可能なシミュレーション時計で駆動 ([詳細](behaviors-templates.md))
- **ライブ Web UI** — WebSocket で値を配信、トレンドグラフ、プロパティインスペクタ、アラーム一覧、イベントログ、再起動不要のネットワーク設定。English / 日本語 / 简体中文、ライト / ダークテーマ ([詳細](quick-start.md))
- **現場をそのまま再現** — YAML / JSON 設定、デバイステンプレート、EDE・Excel ポイントリストのインポート / エクスポート、実機の読み取り専用クローン、リプレイ用の値の記録 ([詳細](cloning.md))
- **自動化に対応** — HTTP + WebSocket API、設定ファイルを検査する `sme-bacnet-sim validate` ([詳細](http-api.md))
- **どこでも動作** — Windows exe、Python 3.11+（Windows / Linux）、マルチアーキテクチャ Docker イメージ（amd64、arm64、arm/v7）とオフライン用アーカイブ ([詳細](quick-start.md))

## 主な用途

- **実機なしで BACnet クライアントを試験。** BEMS、EMS、ゲートウェイ、SCADA ドライバの接続先を、実機の
  コントローラからシミュレータに切り替えるだけです。
- **現場を手元で再現。** [実機デバイスをクローン](cloning.md)するか、[EDE ファイル](ede.md) や
  [Excel ポイントリスト](excel.md) を取り込みます。
- **デモ、教育、自動テスト。** Python または Docker で起動し、[HTTP API](http-api.md) から操作できます。

## smart-edge のシミュレータシリーズ

SME BACnetSim は、smart-edge が公開している無料・MIT ライセンスのプロトコルシミュレータシリーズの 1 つです。
Web UI と操作体系は共通なので、1 つ覚えれば他のシミュレータも同じ感覚で使えます。

| シミュレータ | 対象 | ドキュメント |
|---|---|---|
| **SME BACnetSim**（本プロジェクト） | BACnet/IP デバイスシミュレータ | [ドキュメント](https://smartedge-tech-dev.github.io/sme-bacnet-sim/ja/) |
| [SME ModbusSim](https://github.com/smartedge-tech-dev/sme-modbus-sim) | Modbus TCP / RTU / UDP / TLS スレーブ（サーバー）シミュレーター | [ドキュメント](https://smartedge-tech-dev.github.io/sme-modbus-sim/ja/) |
| [SME OCPPSim](https://github.com/smartedge-tech-dev/sme-ocpp-sim) | OCPP 1.6J / 2.0.1 充電器シミュレーター | [ドキュメント](https://smartedge-tech-dev.github.io/sme-ocpp-sim/ja/) |

smart-edge のオープンソースツール一覧: <https://smartedge-tech.com/open-source/>
