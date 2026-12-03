"""Recorded laptops (SPEC.md §15): the trees that tests and demo mode run against.

A fixture is a directory `tests/fixtures/sysfs/<vendor>/<name>/` with two files:

* `manifest.toml`: name, description, vendor, `synthetic` (true unless recorded on real hardware),
  where it came from and the kernel;
* `tree.toml`: the recorded files (`[files]`, path -> content), empty directories (`dirs`), symlinks
  (`[links]`, path -> target) and the values of D-Bus services and tools for demo mode (`[demo]`).

The tree is stored as text rather than as real files because sysfs names contain characters
that Git cannot check out on Windows (`VPC2004:00`, `platform::kbd_backlight`, `0000:01:00.0`).
`build()` turns it into a real directory tree that `SysfsRoot` can point at.
"""

from __future__ import annotations

import json
import os
import shutil
import tomllib
from dataclasses import dataclass

from . import paths


@dataclass
class Fixture:
    name: str
    vendor: str
    directory: str
    manifest: dict

    @property
    def description(self) -> str:
        return self.manifest.get("description", "")

    @property
    def synthetic(self) -> bool:
        return bool(self.manifest.get("synthetic", True))

    def tree(self) -> dict:
        with open(os.path.join(self.directory, "tree.toml"), "rb") as handle:
            return tomllib.load(handle)


def available(base: str | None = None) -> dict[str, Fixture]:
    """Every fixture by name, sorted by vendor then name."""
    base = base or paths.FIXTURE_DIR
    found: dict[str, Fixture] = {}
    if not os.path.isdir(base):
        return found
    for vendor in sorted(os.listdir(base)):
        vendor_dir = os.path.join(base, vendor)
        if not os.path.isdir(vendor_dir):
            continue
        for name in sorted(os.listdir(vendor_dir)):
            manifest_path = os.path.join(vendor_dir, name, "manifest.toml")
            if not os.path.isfile(manifest_path):
                continue
            with open(manifest_path, "rb") as handle:
                manifest = tomllib.load(handle)
            found[name] = Fixture(name, vendor, os.path.join(vendor_dir, name), manifest)
    return found


def build(fixture: Fixture, destination: str) -> str:
    """Write the recorded tree into `destination` (replacing it)."""
    tree = fixture.tree()
    if os.path.isdir(destination):
        shutil.rmtree(destination)
    os.makedirs(destination)

    def real(virtual: str) -> str:
        return os.path.join(destination, virtual.lstrip("/"))

    for virtual in tree.get("dirs", []):
        os.makedirs(real(virtual), exist_ok=True)
    for virtual, content in tree.get("files", {}).items():
        os.makedirs(os.path.dirname(real(virtual)), exist_ok=True)
        with open(real(virtual), "w", encoding="utf-8") as handle:
            handle.write(content if content.endswith("\n") or not content else content + "\n")
    for virtual, target in tree.get("links", {}).items():
        os.makedirs(os.path.dirname(real(virtual)), exist_ok=True)
        os.symlink(real(target), real(virtual))
    if tree.get("demo"):
        os.makedirs(real("/demo"), exist_ok=True)
        with open(real("/demo/state.json"), "w", encoding="utf-8") as handle:
            json.dump(tree["demo"], handle, indent=2)
    return destination


# -- writing fixtures (used when converting a capture from `laptux report --capture`) -------------
def _toml_string(text: str) -> str:
    if "\n" in text and "'''" not in text and not text.startswith("\n"):
        return "'''\n" + text + "'''" if text.endswith("\n") else "'''\n" + text + "\n'''"
    return json.dumps(text, ensure_ascii=False)


def _toml_table(name: str, mapping: dict) -> list[str]:
    lines = [f"[{name}]"]
    for key in sorted(mapping):
        lines.append(f"{json.dumps(key, ensure_ascii=False)} = {_toml_string(str(mapping[key]))}")
    return lines + [""]


def dump_manifest(manifest: dict) -> str:
    lines = []
    for key, value in manifest.items():
        if isinstance(value, bool):
            lines.append(f"{key} = {'true' if value else 'false'}")
        else:
            lines.append(f"{key} = {json.dumps(str(value), ensure_ascii=False)}")
    return "\n".join(lines) + "\n"


def dump_tree(files: dict, dirs: list | None = None, links: dict | None = None, demo: dict | None = None) -> str:
    lines = ["# Recorded tree, see laptux/core/fixtures.py.", ""]
    if dirs:
        lines += ["dirs = ["] + [f"  {json.dumps(d)}," for d in sorted(dirs)] + ["]", ""]
    lines += _toml_table("files", files)
    if links:
        lines += _toml_table("links", links)
    if demo:
        lines += _toml_table("demo", demo)
    return "\n".join(lines).rstrip("\n") + "\n"
