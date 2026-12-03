# License

SME BACnetSim is Copyright (c) 2026 smartedge-tech.com and released under the [MIT License](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/LICENSE).

The PyPI package depends on, and the Windows executable and the Docker image bundle, third-party components
(bacpypes3, sme-sim-common, FastAPI, uvicorn, Python itself and others). Two files cover them:

- [THIRD-PARTY-NOTICES](https://github.com/smartedge-tech-dev/sme-bacnet-sim/blob/main/THIRD-PARTY-NOTICES): a summary with each component's license and home page,
  the PyInstaller bootloader exception and where to get the source of the Docker base image. Included in the
  Windows executable, the Docker image (`/app/THIRD-PARTY-NOTICES`), the PyPI package and the release assets.
- `THIRD-PARTY-LICENSES.txt`: the full license texts and copyright notices of everything that is bundled
  (including CPython's license). Generated when the Windows executable and the Docker image are built, and
  shipped inside them (`/app/THIRD-PARTY-LICENSES.txt` in the image) and as a release asset.

BACnet is a registered trademark of ASHRAE. SME BACnetSim is not affiliated with or endorsed by ASHRAE.
