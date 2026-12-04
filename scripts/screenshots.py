"""Regenerate the README / docs screenshots.

Starts the simulator on the demo config (slightly tuned so the curves move), drives the web UI with
Playwright and writes PNGs (plus one animated GIF) to docs/assets/screenshots/<lang>/.

Dev-only tool, not a runtime dependency:

    pip install playwright pillow packaging
    python -m playwright install chromium
    python scripts/screenshots.py            # all languages
    python scripts/screenshots.py --lang en  # one language
    python scripts/screenshots.py --wide-only  # only the 1600x960 website shot
"""

from __future__ import annotations

import argparse
import io
import os
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from importlib import metadata
from pathlib import Path

import yaml
from packaging.requirements import Requirement
from PIL import Image
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "screenshots"
LANGS = ("en", "ja", "zh")
# Docs images must stay <= MAX_WIDTH px wide: full-page shots are rendered at VIEWPORT (wide enough for the
# header status not to be clipped) and scaled down on write; dialogs are shot on their own.
MAX_WIDTH = 1024
VIEWPORT = {"width": 1280, "height": 880}


def check_deps() -> None:
    """Refuse to shoot with an environment that does not match pyproject.toml.

    The UI chrome (footer, About, brand) comes from sme-sim-common, so a stale install silently
    produces screenshots of an older UI.
    """
    deps = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    problems = []
    for dep in deps:
        req = Requirement(dep)
        if req.marker and not req.marker.evaluate():
            continue
        try:
            installed = metadata.version(req.name)
        except metadata.PackageNotFoundError:
            problems.append(f"{req.name}: not installed (need {req.specifier or 'any'})")
            continue
        if not req.specifier.contains(installed, prereleases=True):
            problems.append(f"{req.name}: {installed} installed, need {req.specifier}")
    if problems:
        lines = ["environment out of sync with pyproject.toml:", *(f"  {p}" for p in problems),
                 f'fix: "{sys.executable}" -m pip install -e .']
        raise SystemExit("\n".join(lines))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


HTTP_PORT = free_port()
# Loopback bind: the status bar shows the bind address, and screenshots must not show a LAN address.
BACNET_IP = "127.0.0.1/8"
BACNET_PORT = 47851  # not the standard 47808, so a real BACnet stack on this host is left alone


def demo_config(tmp: Path) -> Path:
    """The demo building, with a faster clock and the east AC switched on so its room cools down."""
    cfg = yaml.safe_load((ROOT / "configs" / "demo-building.yaml").read_text(encoding="utf-8"))
    cfg["simulation"].update({"tick_seconds": 0.5, "time_scale": 120})
    # in the file, not as --ip / --bacnet-port: command line overrides mark the config unsaved
    cfg["network"].update({"ip": BACNET_IP, "port": BACNET_PORT})
    for dev in cfg["devices"]:
        if dev["device_id"] == 1002:
            dev.setdefault("objects", []).append({"name": "OnOff", "type": "bo", "value": 1})
        if dev["device_id"] == 1100:
            next(o for o in dev["objects"] if o["name"] == "PumpCmd")["value"] = 1
        for o in dev.get("objects", []):
            if o.get("name") == "RoomTempWatch":  # tighter band so the alarm list has something to show
                o.update(description="Room temperature outside 18-22 degC", time_delay=0,
                         event_parameters={"low_limit": 18, "high_limit": 22, "deadband": 0.5})
    path = tmp / "demo-building.yaml"
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def start_sim(config: Path) -> subprocess.Popen:
    proc = subprocess.Popen(
        # relative config path: the network dialog shows it, and a temp path would leak the user name
        [sys.executable, "-m", "sme_bacnet_sim", "-c", config.name, "--http-port", str(HTTP_PORT),
         "--host", "127.0.0.1", "--no-browser"],
        cwd=config.parent, env={**os.environ, "PYTHONPATH": str(ROOT)},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{HTTP_PORT}/", timeout=1)
            return proc
        except OSError:
            if proc.poll() is not None:
                raise SystemExit("simulator exited during startup")
            time.sleep(0.5)
    proc.kill()
    raise SystemExit("simulator did not come up")


def open_ui(page: Page, lang: str, theme: str = "light") -> None:
    page.add_init_script(
        f"localStorage.setItem('sme-bacnet-sim.lang', '{lang}');"
        f"localStorage.setItem('sme-bacnet-sim.theme', '{theme}');")
    page.goto(f"http://127.0.0.1:{HTTP_PORT}/")
    page.wait_for_selector("#devList li")
    page.wait_for_timeout(800)


def select(page: Page, device_id: int) -> None:
    page.evaluate(f"selectDevice({device_id})")
    page.wait_for_timeout(600)


def point_row(page: Page, name: str):
    return page.locator("#points tr").filter(has=page.locator(f"td:text-is('{name}')")).first


def close_dialogs(page: Page) -> None:
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")


def shoot(page: Page, lang: str, name: str, locator=None, max_width: int | None = MAX_WIDTH) -> None:
    path = OUT / lang / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    (locator or page).screenshot(path=str(path))
    img = Image.open(path)
    if max_width and img.width > max_width:  # README/docs shots: keep the layout, shrink the pixels
        img.resize((max_width, img.height * max_width // img.width), Image.LANCZOS).save(path, optimize=True)
        img = Image.open(path)
    print("wrote", path.relative_to(ROOT), f"{img.width}x{img.height}", f"{path.stat().st_size // 1024} KiB")


def gif(page: Page, lang: str, name: str, frames: int = 16, interval_ms: int = 500) -> None:
    """Live-values animation: the point table and trend chart updating, downscaled to keep the file small."""
    images = []
    for _ in range(frames):
        img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        img = img.resize((img.width * 3 // 4, img.height * 3 // 4), Image.LANCZOS)
        images.append(img.quantize(colors=128, method=Image.MEDIANCUT))
        page.wait_for_timeout(interval_ms)
    path = OUT / lang / f"{name}.gif"
    images[0].save(path, save_all=True, append_images=images[1:], duration=interval_ms, loop=0, optimize=True)
    print("wrote", path.relative_to(ROOT), f"{path.stat().st_size // 1024} KiB")


def wide_shot(browser) -> None:
    """Japanese 1600x960 shot for the company website's open-source page.

    The website registers this file at exactly 1600x960, so it is not shrunk to MAX_WIDTH.
    """
    page = browser.new_page(viewport={"width": 1600, "height": 960})
    open_ui(page, "ja")
    select(page, 1002)
    point_row(page, "RoomTemp").click()
    page.wait_for_timeout(1500)
    shoot(page, "ja", "overview-wide", max_width=None)
    page.close()


def run_lang(browser, lang: str) -> None:
    page = browser.new_page(viewport=VIEWPORT)
    open_ui(page, lang)

    # 1. overview: device list, live points, trend chart of a cooling room
    select(page, 1002)
    point_row(page, "RoomTemp").click()
    page.wait_for_timeout(1500)
    shoot(page, lang, "overview")
    gif(page, lang, "live")

    # 2. a richer device: event enrollment in alarm, notification class, life safety
    select(page, 1006)
    point_row(page, "Temperature").click()
    page.wait_for_timeout(1500)
    shoot(page, lang, "objects")

    # 3. a device built from scratch (expression and follow behaviors)
    select(page, 1100)
    point_row(page, "Flow").click()
    page.wait_for_timeout(1500)
    shoot(page, lang, "custom-device")

    # 4. property inspector
    page.evaluate("openProps(1002, 'device:1002', 'AC-1F-East')")
    page.wait_for_selector("#propsBody tr", state="attached")
    page.wait_for_timeout(500)
    shoot(page, lang, "properties", page.locator("#dlgProps"))
    close_dialogs(page)

    # 5. alarm list
    page.evaluate("openAlarms()")
    page.wait_for_timeout(600)
    shoot(page, lang, "alarms", page.locator("#dlgAlarms"))
    close_dialogs(page)

    # 6. network settings
    page.evaluate("openNetwork()")
    page.wait_for_selector("#netIp option", state="attached")
    page.wait_for_timeout(400)
    shoot(page, lang, "network", page.locator("#dlgNet"))
    close_dialogs(page)
    page.close()

    if lang == "ja":
        wide_shot(browser)

    if lang == "en":
        page = browser.new_page(viewport=VIEWPORT, color_scheme="dark")
        open_ui(page, lang, theme="dark")
        select(page, 1002)
        point_row(page, "RoomTemp").click()
        page.wait_for_timeout(1500)
        shoot(page, lang, "overview-dark")
        page.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lang", choices=LANGS, action="append")
    ap.add_argument("--wide-only", action="store_true", help="only retake the 1600x960 website shot (ja/overview-wide.png)")
    ap.add_argument("--warmup", type=float, default=20, help="seconds of simulation before the first shot")
    args = ap.parse_args()
    check_deps()
    with tempfile.TemporaryDirectory() as tmp:
        proc = start_sim(demo_config(Path(tmp)))
        try:
            time.sleep(args.warmup)
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                if args.wide_only:
                    wide_shot(browser)
                else:
                    for lang in args.lang or LANGS:
                        run_lang(browser, lang)
                browser.close()
        finally:
            proc.terminate()
            proc.wait(10)


if __name__ == "__main__":
    main()
