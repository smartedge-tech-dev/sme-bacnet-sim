# PyInstaller spec (onefile). Build from the repo root:
#   pyinstaller packaging/sme-bacnet-sim.spec --noconfirm
# SPECPATH is the directory of this spec file (packaging/).
import os
import subprocess
import sys

from PyInstaller.utils.hooks import collect_submodules, collect_data_files

root = os.path.abspath(os.path.join(SPECPATH, ".."))

# Full license texts of everything the exe bundles: this product and its requirement closure in the build
# environment, the PyInstaller bootloader and CPython (incl. OpenSSL / libffi ... of the Windows build).
# Regenerated on every build so it never lags behind the dependencies (sme-sim-common CHECKLIST.md section 4).
third_party_licenses = os.path.join(root, "build", "third-party", "THIRD-PARTY-LICENSES.txt")
subprocess.run(
    [sys.executable, "-m", "sme_sim_common.third_party_licenses",
     "--dist", "sme-bacnet-sim", "--extra-dist", "pyinstaller",
     "--name", "SME BACnetSim", "-o", third_party_licenses],
    check=True,
)

datas = [
    (os.path.join(root, "sme_bacnet_sim", "static"), "sme_bacnet_sim/static"),
    # __main__ resolves configs/ relative to the package's parent directory
    (os.path.join(root, "configs", "demo-building.yaml"), "configs"),
    # MIT license, third-party notices (hand-written summary) and full license texts (generated above),
    # at the root of the bundle
    (os.path.join(root, "LICENSE"), "."),
    (os.path.join(root, "THIRD-PARTY-NOTICES"), "."),
    (third_party_licenses, "."),
]
datas += collect_data_files("bacpypes3")

hiddenimports = (
    # sme-sim-common's PyInstaller hook (pyinstaller40 entry point) adds its static files and the uvicorn /
    # multipart hidden imports.
    collect_submodules("bacpypes3")
    + ["yaml", "h11", "websockets", "httptools"]
)

a = Analysis(
    [os.path.join(root, "packaging", "entry.py")],
    pathex=[root],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="sme-bacnet-sim",
    console=True,
    upx=False,
)
