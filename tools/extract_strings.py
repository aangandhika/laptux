#!/usr/bin/env python3
"""Extract translatable strings (_("...") and N_("...")) into po/lenovo-control.pot.

Usage: python3 tools/extract_strings.py            # write the .pot
       python3 tools/extract_strings.py --check    # exit 1 if a .po misses strings
"""

import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def extract() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    package = os.path.join(ROOT, "lenovo_control")
    for directory, _dirs, files in sorted(os.walk(package)):
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            path = os.path.join(directory, name)
            tree = ast.parse(open(path, encoding="utf-8").read(), path)
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "N_")
                        and node.args and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str) and node.args[0].value):
                    ref = f"{os.path.relpath(path, ROOT)}:{node.lineno}"
                    found.setdefault(node.args[0].value, []).append(ref)
    return found


def quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def write_pot(found) -> str:
    lines = ['msgid ""', 'msgstr ""', '"Content-Type: text/plain; charset=UTF-8\\n"', ""]
    for msgid, refs in sorted(found.items(), key=lambda item: item[1][0]):
        lines.append("#: " + " ".join(refs[:3]))
        lines.append(f"msgid {quote(msgid)}")
        lines.append('msgstr ""')
        lines.append("")
    path = os.path.join(ROOT, "po", "lenovo-control.pot")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return path


def check(found) -> int:
    from lenovo_control.i18n import parse_po

    status = 0
    po_dir = os.path.join(ROOT, "po")
    for name in sorted(os.listdir(po_dir)):
        if not name.endswith(".po"):
            continue
        translated = parse_po(os.path.join(po_dir, name))
        missing = [m for m in found if m not in translated]
        unused = [m for m in translated if m not in found]
        print(f"{name}: {len(found) - len(missing)}/{len(found)} translated, {len(unused)} unused")
        for message in missing:
            print(f"  missing: {message!r}")
        for message in unused:
            print(f"  unused:  {message!r}")
        if missing:
            status = 1
    return status


if __name__ == "__main__":
    strings = extract()
    if "--check" in sys.argv:
        sys.exit(check(strings))
    print(write_pot(strings), len(strings), "strings")
