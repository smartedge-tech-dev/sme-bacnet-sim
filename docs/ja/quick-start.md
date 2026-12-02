# クイックスタート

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

![ポイントのライブ値とトレンドグラフ](../assets/screenshots/ja/overview.png)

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

## BACnet クライアントの接続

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

> その他の原因と対処（ファイアウォール、アダプター選択、Docker、ポート使用中、書き込み、COV）: [トラブルシューティング](troubleshooting.md)。*表示 → リクエストログ…* で受信したリクエストを確認できます。

## Web UI でのネットワーク設定

*編集 → BACnet ネットワーク…*（またはステータスバーの BACnet/IP アドレスをクリック）で、ネットワークアダプター
（名前とアドレス/プレフィックスの一覧、または*自動検出*）、UDP ポート、IP 側・仮想ネットワーク番号、ルーターのデバイス ID、
動作モード（通常 / BBMD / Foreign Device：BBMD アドレスと TTL）を変更できます。*適用* で設定を検証し（このコンピューターの
アドレスか、UDP ポートが空いているか、ネットワーク番号が異なるか、デバイス ID が一意か）、再起動せずに BACnet/IP を再バインドして、
設定ファイルの `network:` セクションに書き戻します（変更したキーだけを書き換えるため、`network:` 内のコメント、他のセクション、未保存の変更はそのままです）。
`--ip` / `--bacnet-port` などのコマンドラインオプションは次回起動時も優先されます。変更後はクライアント側でデバイスを再検出してください。
Not supported：Read-Property-Multiple やセグメンテーション対応のオフ（常にオン）。

**未保存の変更**：設定の変更（デバイス・オブジェクトの追加 / 削除 / 編集、設定テキスト、インポート、ビヘイビア、スケジュール内容など設定に保持されるクライアントからの書き込み）があると、ヘッダーに *未保存* マーカーが表示され、*設定を保存* が有効になります（マーカーのクリックでも保存）。未保存の変更があるままページを閉じる / 再読み込みすると確認されます。シミュレーション値や Present_Value への書き込みは実行時の状態なので対象外です。ネットワーク設定の *適用* は自分のセクションを直接書き込むため、保存済みの設定は保存済みのままです。

**保存はファイルの体裁を保ちます**：*保存* は設定の変更（Web UI での編集、ビヘイビア、スケジュール / カレンダー / Notification Class の編集、削除とその元に戻す、貼り付け、Excel / EDE インポート、BACnet クライアントによる CreateObject / DeleteObject）を設定ファイルの現在のテキストにマージするため、コメント、キーの順序、クォート、フロー / ブロックスタイルはそのままで、変更した行だけが変わります。デフォルト値は書き出されません。`.json` の設定は JSON のまま保存されます（NaN、無限大、文字列以外のキーなど JSON で表せない設定は 400 で拒否されます）。CRLF 改行と UTF-8 BOM は、ネットワーク設定の書き戻しでも保たれます。一時停止やタイムスケールの変更は設定の変更ではなく、変更していない Excel エクスポートをインポートしても未保存になりません。`--ip` / `--bacnet-port` などのコマンドラインによるネットワーク設定の上書きは動作中のスタックにだけ適用されます。設定は未保存にならず、保存してもファイル側のネットワーク設定の値が保たれます。設定ファイルなしで起動した場合、ヘッダーのマーカーは *ファイル未保存* と表示されます。

![BACnet ネットワーク設定（再起動なしで適用）](../assets/screenshots/ja/network.png)

## Docker

```bash
docker run --rm --network host -e TZ=Asia/Tokyo ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver>
```

Who-Is / I-Am のブロードキャストには `--network host`（Linux）が必要です。`TZ` を指定しないとコンテナの時計は UTC になり、
スケジュールと UI の時計もそれに従います（イメージには tzdata が入っています）。
