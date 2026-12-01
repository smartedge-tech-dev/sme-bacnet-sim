"""Point behaviors: the sme-sim-common behavior engine plus the BACnet point-type rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from sme_sim_common.behaviors import *  # noqa: F401,F403  (re-exported for existing imports)
from sme_sim_common.behaviors import (BEHAVIORS, Behavior, ExpressionError, Replay, ReplayTable,  # noqa: F401
                                      compile_expr, fmt_elapsed, ident, load_table, parse_elapsed, parse_iso)
from sme_sim_common.behaviors import make_behavior as _make_behavior

DISCRETE_PREFIXES = ("binary", "multi-state")


def is_discrete(obj_type: Optional[str]) -> bool:
    """Binary / multi-state objects always step-hold (a replayed state is never interpolated)."""
    return bool(obj_type) and obj_type.startswith(DISCRETE_PREFIXES)


def make_behavior(spec, base_dir: Optional[Path] = None, obj_type: Optional[str] = None) -> Optional[Behavior]:
    """Build a behavior for an object of type ``obj_type`` (``base_dir`` resolves relative replay files)."""
    return _make_behavior(spec, base_dir, discrete=is_discrete(obj_type))


# Parameter schema of the behavior types, served to the web UI behavior editor (GET /api/behaviors).
# sme-sim-common exposes no parameter metadata, so this table is the single place the UI form is built from.
# kind: number (float), expr (a number or an expression over point names / t), text, bool, choice.
# ``default`` mirrors the sme-sim-common default (None = required); tests check the type list against BEHAVIORS.
def _p(name: str, kind: str, default: Any = None, required: Optional[bool] = None, **extra: Any) -> Dict[str, Any]:
    req = default is None if required is None else required
    return {"name": name, "kind": kind, "default": default, "required": req, **extra}


BEHAVIOR_SCHEMA: List[Dict[str, Any]] = [
    {"type": "sine", "params": [_p("min", "number", 0), _p("max", "number", 100), _p("period", "number", 60),
                                _p("phase", "number", 0), _p("noise", "number", 0)]},
    {"type": "random", "params": [_p("min", "number", 0), _p("max", "number", 100)]},
    {"type": "random_walk", "params": [_p("min", "number", 0), _p("max", "number", 100),
                                       _p("step", "number", required=False)]},  # default (max - min) / 50
    {"type": "ramp", "params": [_p("target", "expr"), _p("rate", "expr", 1)]},
    {"type": "follow", "params": [_p("target", "expr"), _p("tau", "number", 60), _p("noise", "number", 0)]},
    {"type": "expr", "params": [_p("expr", "expr")]},
    {"type": "counter", "params": [_p("rate", "expr", 1)]},
    {"type": "pulse", "params": [_p("rate", "expr", 1)]},
    {"type": "replay", "params": [_p("file", "text"), _p("column", "text"),
                                  _p("interpolate", "choice", "linear", choices=["linear", "step"]),
                                  _p("loop", "bool", False), _p("offset", "text", 0)]},
]
