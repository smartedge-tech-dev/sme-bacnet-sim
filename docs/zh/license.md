# 许可证

SME BACnetSim 的版权归 smartedge-tech.com 所有（Copyright (c) 2026 smartedge-tech.com），以 [MIT License](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/LICENSE) 发布。

PyPI 包依赖第三方组件（bacpypes3、sme-sim-common、FastAPI、uvicorn、Python 本身等），Windows 可执行文件和
Docker 镜像内含这些组件。由以下两个文件说明：

- [THIRD-PARTY-NOTICES](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/THIRD-PARTY-NOTICES)：概要，列出各组件的许可证和主页、PyInstaller
  bootloader 例外，以及 Docker 基础镜像源码的获取方式。随 Windows 可执行文件、Docker 镜像
  （`/app/THIRD-PARTY-NOTICES`）、PyPI 包和 Release 附件分发。
- `THIRD-PARTY-LICENSES.txt`：所有内含组件（包括 CPython 的许可证）的许可证全文和版权声明。构建 Windows 可执行文件和
  Docker 镜像时生成并随之分发（镜像中为 `/app/THIRD-PARTY-LICENSES.txt`），也作为 Release 附件。

BACnet 是 ASHRAE 的注册商标。SME BACnetSim 与 ASHRAE 无关，也未获得 ASHRAE 的认可。
