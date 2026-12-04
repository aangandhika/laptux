#!/usr/bin/env python3
"""List the roadmap work packages (docs/roadmap/packages/*.md) with their status.

Usage: python3 tools/packages.py          # table, then the suggested next package
       python3 tools/packages.py --json   # the same data as JSON

`/lanjut-paket` without an argument shows this table. The status lives only in each package file
(SPEC.md §17); this script reads the front matter and writes nothing.
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE_DIR = os.path.join(ROOT, "docs", "roadmap", "packages")

FIELDS = ("id", "title", "size", "status", "depends_on")
SIZES = ("S", "M", "L")
STATUSES = ("todo", "in-progress", "blocked", "done")
SECTIONS = ("Scope", "Sources", "Steps", "Done when", "Session log")


def parse_front_matter(text: str) -> dict:
    """The `key: value` lines between the leading `---` lines. Lists are written as [A, B]."""
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("no front matter")
    data: dict = {}
    for line in match.group(1).splitlines():
        line = line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"not a key: value line: {line!r}")
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            data[key.strip()] = [item.strip() for item in value[1:-1].split(",") if item.strip()]
        else:
            data[key.strip()] = value
    return data


def sections(text: str) -> list[str]:
    return re.findall(r"^## (.+?)\s*$", text, re.M)


def steps(text: str) -> tuple[int, int]:
    """(ticked, total) checklist items."""
    return len(re.findall(r"^- \[[xX]\] ", text, re.M)), len(re.findall(r"^- \[[ xX]\] ", text, re.M))


def load(directory: str = PACKAGE_DIR) -> list[dict]:
    packages = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(directory, name), encoding="utf-8") as handle:
            text = handle.read()
        data = parse_front_matter(text)
        done, total = steps(text)
        data.update(file=name, sections=sections(text), steps_done=done, steps_total=total)
        packages.append(data)
    return packages


def problems(packages: list[dict]) -> list[str]:
    """Format errors: missing fields, unknown size or status, dangling dependencies, missing sections."""
    found = []
    ids = {package.get("id") for package in packages}
    for package in packages:
        where = package["file"]
        for field in FIELDS:
            if field not in package:
                found.append(f"{where}: missing {field}")
        if package.get("id") and package["file"] != f"{package['id']}.md":
            found.append(f"{where}: id {package['id']} does not match the file name")
        if package.get("size") not in SIZES:
            found.append(f"{where}: size must be one of {', '.join(SIZES)}")
        if package.get("status") not in STATUSES:
            found.append(f"{where}: status must be one of {', '.join(STATUSES)}")
        if not isinstance(package.get("depends_on", []), list):
            found.append(f"{where}: depends_on must be a list, for example [PK-X01]")
        for dependency in package.get("depends_on", []) or []:
            if dependency not in ids:
                found.append(f"{where}: unknown dependency {dependency}")
        if [s for s in package["sections"] if s in SECTIONS] != list(SECTIONS):
            found.append(f"{where}: sections must be {', '.join(SECTIONS)}, in this order")
    return found


def suggestion(packages: list[dict]) -> dict | None:
    """A `todo` package whose dependencies are all done, smallest first, then by ID."""
    status = {package["id"]: package["status"] for package in packages}
    ready = [p for p in packages if p["status"] == "todo" and all(status.get(d) == "done" for d in p["depends_on"])]
    return min(ready, key=lambda p: (SIZES.index(p["size"]), p["id"]), default=None)


def table(packages: list[dict]) -> str:
    rows = [("ID", "Package", "Size", "Status", "Steps", "Depends on")]
    for p in packages:
        rows.append((p["id"], p["title"], p["size"], p["status"], f"{p['steps_done']}/{p['steps_total']}",
                     ", ".join(p["depends_on"]) or "-"))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = ["  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip() for row in rows]
    lines.insert(1, "  ".join("-" * width for width in widths))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    packages = load()
    errors = problems(packages)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps([{k: p[k] for k in (*FIELDS, "steps_done", "steps_total")} for p in packages], indent=2))
        return 0
    print(table(packages))
    nxt = suggestion(packages)
    print()
    if nxt is None:
        print("No package is ready: every todo package waits for a dependency.")
    else:
        print(f"Suggested next: {nxt['id']} ({nxt['title']}, size {nxt['size']}).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
