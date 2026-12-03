# ライセンス

SME BACnetSim は Copyright (c) 2026 smartedge-tech.com で、[MIT License](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/LICENSE) で公開しています。

PyPI パッケージは第三者コンポーネント（bacpypes3、sme-sim-common、FastAPI、uvicorn、Python 本体など）に依存し、
Windows 実行ファイルと Docker イメージはそれらを同梱しています。次の 2 つのファイルで扱います。

- [THIRD-PARTY-NOTICES](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/THIRD-PARTY-NOTICES)：各コンポーネントのライセンスとホームページ、
  PyInstaller ブートローダー例外、Docker ベースイメージのソース入手方法をまとめた概要。Windows 実行ファイル、
  Docker イメージ（`/app/THIRD-PARTY-NOTICES`）、PyPI パッケージ、リリースアセットに含まれます。
- `THIRD-PARTY-LICENSES.txt`：同梱物すべて（CPython のライセンスを含む）のライセンス全文と著作権表示。Windows
  実行ファイルと Docker イメージのビルド時に生成し、それぞれに同梱します（イメージでは
  `/app/THIRD-PARTY-LICENSES.txt`）。リリースアセットにも添付します。

BACnet は ASHRAE の登録商標です。SME BACnetSim は ASHRAE とは関係がなく、ASHRAE の承認を受けたものではありません。
