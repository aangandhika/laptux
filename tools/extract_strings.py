#!/usr/bin/env python3
"""Extract translatable strings (_("...") and N_("...")) into po/laptux.pot.

Usage: python3 tools/extract_strings.py                # write the .pot
       python3 tools/extract_strings.py --check        # merge gate (CI): Indonesian must be complete,
                                                       # other languages only get a coverage report
       python3 tools/extract_strings.py --check --all  # release gate: every language must be complete

English is the source language (the msgids), so it is complete by definition.
"""

import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# Catalogs that must be complete before a pull request can be merged (SPEC.md §14).
REQUIRED_LANGUAGES = ("id",)


def device_strings(device: dict) -> list[str]:
    """The translatable texts of one [[device]] in a devices.toml: notes, label titles and choice names."""
    texts = list(device.get("notes", []))
    for labels in device.get("labels", {}).values():
        texts += [labels[key] for key in ("title", "subtitle") if labels.get(key)]
        for names in labels.get("choices", {}).values():
            texts += [name for name in names if name]
    return texts


def extract() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    package = os.path.join(ROOT, "laptux")
    for directory, _dirs, files in sorted(os.walk(package)):
        if os.path.basename(directory).startswith("_") and os.path.basename(os.path.dirname(directory)) == "vendors":
            continue  # vendors/_template is never loaded; its strings count once it is copied to a real vendor
        for name in sorted(files):
            path = os.path.join(directory, name)
            if name == "devices.toml":  # model notes and labels of vendor plugins (laptux/core/devices.py)
                import tomllib

                with open(path, "rb") as handle:
                    for device in tomllib.load(handle).get("device", []):
                        for text in device_strings(device):
                            found.setdefault(text, []).append(os.path.relpath(path, ROOT))
                continue
            if not name.endswith(".py"):
                continue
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
    path = os.path.join(ROOT, "po", "laptux.pot")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return path


def check(found, require_all: bool = False, po_dir: str | None = None) -> int:
    """Report translation coverage. Fails when a required catalog misses strings."""
    from laptux.core.i18n import parse_po

    status = 0
    po_dir = po_dir or os.path.join(ROOT, "po")
    catalogs = sorted(name for name in os.listdir(po_dir) if name.endswith(".po"))
    # English is the default language and the language of the source code, so it is always complete.
    print(f"en (source and default language): {len(found)}/{len(found)} strings (100%)")
    for code in REQUIRED_LANGUAGES:
        if f"{code}.po" not in catalogs:
            print(f"{code}.po: missing, but this language is required")
            status = 1
    for name in catalogs:
        code = name[:-3]
        required = require_all or code in REQUIRED_LANGUAGES
        translated = parse_po(os.path.join(po_dir, name))
        missing = [m for m in found if m not in translated]
        unused = [m for m in translated if m not in found]
        done = len(found) - len(missing)
        percent = 100 * done // len(found) if found else 100
        note = "" if required else "  (report only)"
        print(f"{name}: {done}/{len(found)} translated ({percent}%), {len(unused)} unused{note}")
        if required:
            for message in missing:
                print(f"  missing: {message!r}")
            if missing:
                status = 1
        for message in unused:
            print(f"  unused:  {message!r}")
    return status


if __name__ == "__main__":
    strings = extract()
    if "--check" in sys.argv:
        sys.exit(check(strings, require_all="--all" in sys.argv))
    print(write_pot(strings), len(strings), "strings")
