"""Per-user preferences shared by the GUI and the CLI (~/.config/lenovo-control/ui.json)."""

from __future__ import annotations

import json
import os

DEFAULTS = {"theme": "system", "color_scheme": "system", "language": "en", "last_page": "dashboard",
            "close_to_tray": "on"}


def _file() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "lenovo-control", "ui.json")


def load() -> dict:
    data = dict(DEFAULTS)
    try:
        with open(_file(), encoding="utf-8") as handle:
            stored = json.load(handle)
        if isinstance(stored, dict):
            data.update({k: v for k, v in stored.items() if k in DEFAULTS and isinstance(v, str)})
    except (OSError, ValueError):
        pass
    return data


def save(data: dict) -> None:
    path = _file()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({k: data.get(k, v) for k, v in DEFAULTS.items()}, handle, indent=2)
    except OSError:
        pass
