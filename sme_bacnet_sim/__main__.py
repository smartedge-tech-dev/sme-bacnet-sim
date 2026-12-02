"""Command line entry point: ``python -m sme_bacnet_sim [--config FILE]``."""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
from pathlib import Path
from typing import Optional

from sme_sim_common.cli import add_common_args, run_validate, run_web
from sme_sim_common.yaml_merge import config_data

from . import __version__
from .config import ForeignDeviceConfig, SimConfig, load_file
from .engine import Engine
from .templates import REGISTRY
from .web import create_app

APP_NAME = "sme-bacnet-sim"
#: Bundled demo config (the source tree, the pip package's parent directory, or ``sys._MEIPASS/configs``).
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "configs" / "demo-building.yaml"
#: File name of the per-user default config (``~/.sme-bacnet-sim/config.yaml``).
USER_CONFIG_NAME = "config.yaml"

log = logging.getLogger(__name__)

# Company website contact page (the site's default language, ja, is served at "/").
CONTACT_URL = "https://smartedge-tech.com/contact/"


def print_banner() -> None:
    """Print the one-line startup banner; never fail on consoles that can't encode CJK (cp932/cp936...)."""
    text = f"SME BACnetSim v{__version__} by smart-edge (智届科技) — custom development: {CONTACT_URL}"
    ascii_text = f"SME BACnetSim v{__version__} by smart-edge - custom development: {CONTACT_URL}"
    out = sys.stdout
    if out is None:  # e.g. pythonw: no console at all
        return
    try:
        enc = getattr(out, "encoding", None) or "ascii"
        text.encode(enc)
    except (UnicodeEncodeError, LookupError):
        text = ascii_text
    try:
        print(text, flush=True)
    except (UnicodeEncodeError, OSError):
        try:
            print(ascii_text, flush=True)
        except OSError:
            pass


def apply_cli_overrides(cfg: SimConfig, args: argparse.Namespace) -> None:
    """Command line options win over the config file."""
    if args.ip:
        cfg.network.ip = args.ip
    if args.bacnet_port:
        cfg.network.port = args.bacnet_port
    if args.foreign_bbmd or args.foreign_ttl is not None:
        fd = cfg.network.foreign_device
        if not args.foreign_bbmd and fd is None:
            raise ValueError("--foreign-ttl needs --foreign-bbmd or network.foreign_device in the config")
        bbmd = args.foreign_bbmd or fd.bbmd
        ttl = args.foreign_ttl if args.foreign_ttl is not None else (fd.ttl if fd else 300)
        if cfg.network.mode == "bbmd":
            raise ValueError("--foreign-bbmd cannot be combined with network.mode: bbmd")
        cfg.network.foreign_device = ForeignDeviceConfig(bbmd=bbmd, ttl=ttl)


def user_data_dir() -> Path:
    """Per-user data directory ``~/.sme-bacnet-sim``: user templates (``templates/``, see sme-sim-common) and
    the default config file (``config.yaml``, see :func:`default_config_path`)."""
    try:
        home = Path.home()
    except RuntimeError as e:  # no home directory: OSError, as sme-sim-common's user_data_dir (2.0)
        raise OSError(f"cannot determine the home directory: {e}") from e
    return home / f".{APP_NAME}"


def default_config_path() -> Optional[Path]:
    """Config file used when started without ``-c``: the per-user ``~/.sme-bacnet-sim/config.yaml``.

    On the first run it is created as a copy of the bundled demo config, so Save and the network dialog never
    write back to the bundled file: neither to the source tree / pip package (``configs/demo-building.yaml``) nor
    to the temporary extraction directory of the Windows executable (``sys._MEIPASS``, deleted when the exe
    exits). The Docker image passes ``-c configs/demo-building.yaml`` explicitly and is not affected.
    """
    user = user_data_dir() / USER_CONFIG_NAME
    if not user.exists() and DEFAULT_CONFIG.exists():
        user.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DEFAULT_CONFIG, user)
        log.info("created %s from the bundled %s", user, DEFAULT_CONFIG.name)
    return user if user.exists() else None


def load_user_templates(args: argparse.Namespace) -> None:
    """User templates from --templates-dir / the environment variable / ~/.sme-bacnet-sim/templates."""
    for err in REGISTRY.load_user_templates(getattr(args, "templates_dir", None)):
        print(f"template error: {err.get('path')}: {err.get('error')}", file=sys.stderr)


def _check(cfg: SimConfig, path: Path) -> None:
    """``validate``: build the device runtimes once (templates, behaviors, schedules ...) without binding."""
    engine = Engine(cfg, config_path=str(path))
    engine._prepare(cfg)


def main(argv=None) -> int:
    rest = sys.argv[1:] if argv is None else list(argv)
    if rest[:1] == ["clone"]:  # subcommand; without it the options below are unchanged
        from .clone import main as clone_main
        return clone_main(rest[1:])
    if rest[:1] == ["record"]:
        from .record import main as record_main
        return record_main(rest[1:])
    if rest[:1] == ["validate"]:
        return run_validate(rest[1:], prog="sme-bacnet-sim", load=load_file, build=_check,
                            before=load_user_templates, summary=lambda c: f"{len(c.devices)} devices")
    ap = argparse.ArgumentParser(prog=APP_NAME,
                                 description="BACnet/IP device simulator with a web UI; default config: the bundled "
                                             "~/.sme-bacnet-sim/config.yaml, created from the bundled "
                                             "configs/demo-building.yaml on the first run")
    # -c/--config (default: see default_config_path), --host, --http-port (alias --port),
    # --browser / --no-browser (0.4.0 behaviour: the browser is opened only with --browser), --version, -v,
    # --templates-dir
    add_common_args(ap, default_http_port=8080, app_name="sme-bacnet-sim", version=__version__, open_browser=False)
    ap.add_argument("--ip", help='BACnet bind address, e.g. "192.168.1.10/24" (overrides config)')
    ap.add_argument("--bacnet-port", type=int, help="BACnet/IP UDP port (overrides config, default 47808)")
    ap.add_argument("--foreign-bbmd", metavar="HOST[:PORT]",
                    help="register as a foreign device with this BBMD (IPv4, default port 47808; overrides config)")
    ap.add_argument("--foreign-ttl", type=int, metavar="SECONDS",
                    help="foreign device Time-to-Live in seconds (default 300; overrides config)")
    args = ap.parse_args(rest)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load_user_templates(args)

    path = args.config
    if path is None:
        try:
            default = default_config_path()
        except OSError as e:
            print(f"config error: cannot create the default config: {e}", file=sys.stderr)
            return 2
        path = str(default) if default else None
    try:
        cfg = load_file(path) if path else SimConfig()
        text = Path(path).read_text(encoding="utf-8-sig") if path else None  # .json too: it stays JSON (#43)
    except Exception as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2
    before = config_data(cfg.network)
    try:
        apply_cli_overrides(cfg, args)
    except ValueError as e:
        print(f"argument error: {e}", file=sys.stderr)
        return 2
    after = config_data(cfg.network)
    # command line overrides apply to the running stack only: the config text stays the file's text, so the
    # config is not unsaved and Save keeps the file's comments and its own network values (#51)
    overrides = {k: v for k, v in after.items() if before.get(k) != v}

    engine = Engine(cfg, config_path=path, config_text=text)
    engine.set_cli_network(overrides)
    try:  # a BACnet port held by another program: fail now instead of bacpypes3 retrying forever (#55)
        engine.check_bind(cfg)
    except ValueError as e:
        print(f"BACnet port error: {e}", file=sys.stderr)
        return 1
    print_banner()
    run_web(create_app(engine), args, name="SME BACnetSim")
    return 0


if __name__ == "__main__":
    sys.exit(main())
