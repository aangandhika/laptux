"""Settings remembered by the system so they can be re-applied at boot/resume.

Stored as JSON at /var/lib/laptux/state.json, writable only by root
(through the helper). Keys: `settings` (feature ID to value), `restore`
(re-apply them), `full_charge_off` and `lifted` (laptux.core.offcharge).
"""

from __future__ import annotations

import json
import os
import tempfile

from . import sysfs

STATE_FILE = "/var/lib/laptux/state.json"


def _path() -> str:
    return sysfs.path(STATE_FILE)


def load() -> dict:
    try:
        with open(_path(), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("version", 1)
    data.setdefault("restore", True)
    data.setdefault("full_charge_off", False)
    for key in ("settings", "lifted"):
        if not isinstance(data.get(key), dict):
            data[key] = {}
    return data


def save(data: dict) -> None:
    path = _path()
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o755, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".state-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def remember(feature_id: str, value: str) -> None:
    data = load()
    data["settings"][feature_id] = value
    save(data)


def forget(feature_id: str) -> None:
    data = load()
    if data["settings"].pop(feature_id, None) is not None:
        save(data)


def set_restore(enabled: bool) -> None:
    data = load()
    data["restore"] = bool(enabled)
    save(data)


def set_full_charge_off(enabled: bool) -> None:
    """Charge to full while off (laptux.core.offcharge): lift the charging mode at power off."""
    data = load()
    data["full_charge_off"] = bool(enabled)
    save(data)


def lift(feature_id: str, value: str) -> None:
    """Remember the value the power off lifted, for the next start to put back."""
    data = load()
    data["lifted"][feature_id] = value
    save(data)


def put_back(feature_ids) -> None:
    """These lifted values are back (or will never be): forget them."""
    data = load()
    removed = [data["lifted"].pop(feature_id, None) for feature_id in list(feature_ids)]
    if any(value is not None for value in removed):
        save(data)
