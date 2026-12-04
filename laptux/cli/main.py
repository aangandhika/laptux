"""`laptux`: command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap

from .. import __version__
from ..backends.generic import firmware_attributes
from ..backends.generic.battery import CHARGE_MODE_TEXT, describe_thresholds, parse_thresholds
from ..backends.generic.gpu import list_gpus
from ..backends.generic.power_supply import ac_online, batteries
from ..backends.generic.sensors import read_sensors
from ..core import conflicts, curves, demo, doctor, i18n, prefs, privileged, registry, report, sysfs
from ..core.commands import CommandError
from ..core.device import device_info, system_info
from ..core.features import CURVE, RANGE
from ..core.i18n import N_, _
from ..core.model import END_THRESHOLD, START_THRESHOLD
from ..core.summary import battery_state, format_duration, health_label

# Short commands: name -> (feature id, {argument: value})
SHORTCUTS = {
    "conservation": ("battery.charge_mode", {"on": "conservation", "off": "standard"}),
    "rapid": ("battery.charge_mode", {"on": "rapid", "off": "standard"}),
    "threshold": (END_THRESHOLD, None),  # sets both thresholds, see cmd_thresholds
    "profile": ("power.profile", None),
    "mode": ("power.profile", None),
    "fnlock": ("keyboard.fn_lock", None),
    "usb": ("usb.always_on", None),
    "kbd": ("keyboard.backlight", None),
    "touchpad": ("input.touchpad", None),
    "camera": ("camera.power", None),
    "mic": ("audio.mic_mute", None),
    "fan": ("fan.mode", None),
    "gpu": ("gpu.mode", None),
}

# What `laptux --help` shows for each shortcut: (command, values, title, note).
# Values are the common ones; some models accept more (`laptux list` shows them).
SHORTCUT_HELP = [
    ("conservation", "on|off", N_("Conservation mode"), N_("stops charging below 100% while plugged in")),
    ("rapid", "on|off", N_("Rapid Charge"), N_("faster charging; turns Conservation mode off")),
    ("threshold", "STOP|START-STOP", N_("Charge thresholds"), N_("for example 80 or 75-80")),
    ("profile", "quiet|balanced|performance", N_("Power mode"), N_("alias: mode")),
    ("fnlock", "on|off", N_("Fn Lock"), None),
    ("usb", "on|off", N_("Always-on USB"), None),
    ("kbd", "off|low|high|0-N", N_("Keyboard backlight"), None),
    ("touchpad", "on|off|auto", N_("Touchpad"), N_("auto = off while a mouse is connected")),
    ("camera", "on|off", N_("Camera"), None),
    ("mic", "on|off", N_("Mute microphone"), N_("on = muted")),
    ("fan", "silent|standard|dust|cooling", N_("Fan mode"), N_("depends on the laptop")),
    ("gpu", "hybrid|nvidia|integrated", N_("GPU mode"), N_("applies after a restart")),
]
# Settings without a shortcut, changed with `laptux set ID VALUE`.
OTHER_SETTINGS_HELP = [
    ("battery.charge_behaviour", "auto|inhibit-charge|force-discharge", N_("Charge behaviour")),
    ("fan.boost", "on|off", N_("Fan boost")),
    ("fan.cpu_boost", "0-100", N_("CPU fan boost")),
    ("fan.gpu_boost", "0-100", N_("GPU fan boost")),
    ("fan.cpu_curve", "firmware|30:0,40:10,…", N_("CPU fan curve")),
    ("fan.gpu_curve", "firmware|30:0,40:10,…", N_("GPU fan curve")),
    ("fan.mid_curve", "firmware|30:0,40:10,…", N_("Middle fan curve")),
    ("keyboard.fn_win_swap", "left|right", N_("Fn key position")),
    ("power.on_lid_open", "on|off", N_("Power on when opened")),
    ("privacy.block_recording", "on|off", N_("Block camera and microphone")),
]
EXAMPLES = [
    "laptux conservation on",
    "laptux rapid off",
    "laptux profile performance",
    "laptux threshold 75-80",
    "laptux kbd high",
    "laptux set battery.charge_behaviour inhibit-charge",
    "laptux status --json",
    "laptux --demo status",
]

CATEGORY_TITLES = {
    "battery": N_("Battery"),
    "power": N_("Performance"),
    "gpu": N_("Graphics"),
    "input": N_("Keyboard & touchpad"),
    "device": N_("Devices"),
}


class Style:
    def __init__(self, enabled: bool):
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, text): return self._wrap("1", text)
    def dim(self, text): return self._wrap("2", text)
    def green(self, text): return self._wrap("32", text)
    def yellow(self, text): return self._wrap("33", text)
    def red(self, text): return self._wrap("31", text)
    def cyan(self, text): return self._wrap("36", text)


def _value(feature):
    try:
        return feature.get()
    except Exception:  # noqa: BLE001
        return None


def feature_dict(feature) -> dict:
    value = _value(feature)
    data = {
        "id": feature.id,
        "title": _(feature.title),
        "value": None if value is None else feature.to_str(value),
        "label": feature.describe_value(value),
        "kind": feature.kind,
        "tier": feature.tier,
        "backend": feature.backend,
        "privileged": feature.privileged,
        "needs_reboot": feature.needs_reboot,
    }
    if feature.choices():
        data["choices"] = [c.value for c in feature.choices()]
    return data


def battery_dicts() -> list[dict]:
    result = []
    for bat in batteries():
        entry = {k: v for k, v in bat.__dict__.items()}
        entry["health_percent"] = None if bat.health_percent is None else round(bat.health_percent, 1)
        entry["hours_remaining"] = None if bat.hours_remaining is None else round(bat.hours_remaining, 2)
        result.append(entry)
    return result


def cmd_status(args, style: Style) -> int:
    detected = registry.detect()
    found = conflicts.find({f.id: f for f in detected}, slow=False)
    if args.json:
        dev = device_info()
        print(json.dumps({
            "device": {**dev.__dict__, "model": dev.model, "series": dev.series},
            "ac_online": ac_online(),
            "batteries": battery_dicts(),
            "features": [feature_dict(f) for f in detected],
            "sensors": sensor_dicts(),
            "conflicts": [{"tool": c.tool, "title": c.title, "detail": c.detail, "features": list(c.features),
                           "level": c.level} for c in found],
        }, indent=2, ensure_ascii=False))
        return 0

    dev = device_info()
    head = style.bold(dev.display_name)
    extra = [x for x in (dev.machine_type, f"BIOS {dev.bios_version}" if dev.bios_version else "") if x]
    print(head + (style.dim("  ·  " + "  ·  ".join(extra)) if extra else ""))

    charge = next((f for f in detected if f.id == "battery.charge_mode"), None)
    mode = _value(charge) if charge else None
    for bat in batteries():
        headline, detail = battery_state(bat, ac_online(), mode,
                                         registry.choice_label(charge, mode, "") if mode else None)
        parts = [style.bold(f"{bat.capacity}%") if bat.capacity is not None else "?", headline]
        if bat.health_percent is not None:
            parts.append(_("health {pct:.0f}% ({rating})").format(pct=bat.health_percent, rating=health_label(bat)))
        if bat.cycle_count is not None:
            parts.append(_("{count} cycles").format(count=bat.cycle_count))
        print(f"{_('Battery')} {bat.name}: " + "  ·  ".join(parts))
        if detail:
            print("  " + style.dim(detail))
    print()

    if not detected:
        print(style.yellow(_("No supported hardware controls were found. Run `laptux doctor` for details.")))
        return 1
    current = None
    width = max(len(_(f.title)) for f in detected) + 2
    for feature in detected:
        if feature.category != current:
            current = feature.category
            print(style.bold(_(CATEGORY_TITLES.get(current, current))))
        value = _value(feature)
        label = f"{feature.describe_value(value):<30}"
        label = style.green(label) if value not in (None, False, "0", "standard", "off", curves.FIRMWARE) else label
        hint = feature.id + (" " + style.dim("(" + _("needs reboot") + ")") if feature.needs_reboot else "")
        print(f"  {_(feature.title):<{width}} {label} {style.dim(hint)}")
        if feature.kind == CURVE and curves.summary(value):
            print(f"  {'':<{width}} {style.dim(curves.summary(value))}")
    readings = read_sensors()
    if readings:
        print(style.bold(_("Sensors")))
        column = max(len(r.label) for r in readings) + 2
        for reading in readings:
            print(f"  {reading.label:<{column}} {reading.text()}")
    if found:
        print(style.bold(_("Other tools that change these settings")))
        for conflict in found:
            print("  " + style.yellow("⚠ " + conflict.title))
            print("    " + style.dim(conflict.detail))
    return 0


def sensor_dicts() -> list[dict]:
    return [{"id": r.id, "chip": r.chip, "label": r.label, "value": r.value, "unit": r.unit} for r in read_sensors()]


def cmd_list(args, style: Style) -> int:
    detected = registry.detect()
    if args.json:
        print(json.dumps([feature_dict(f) for f in detected], indent=2, ensure_ascii=False))
        return 0
    for feature in detected:
        print(style.bold(feature.id) + "  " + _(feature.title))
        print("  " + _("value") + ":   " + feature.describe_value(_value(feature)))
        if feature.kind == RANGE:
            low, high, _step = feature.bounds()
            print("  " + _("values") + ":  " + f"{low}–{high}")
        elif feature.kind == CURVE:
            print("  " + _("values") + ":  " + _("firmware, or {count} points TEMPERATURE:SPEED (°C and %) from "
                                                "cool to hot").format(count=feature.curve_size()))
        elif feature.choices():
            print("  " + _("values") + ":  " + ", ".join(c.value for c in feature.choices()))
        else:
            print("  " + _("values") + ":  on, off")
        print("  " + _("tier") + ":    " + feature.tier)
        print("  " + _("backend") + ": " + feature.backend + ("" if feature.privileged else "  " + style.dim(_("(no root needed)"))))
    return 0


def cmd_battery(args, style: Style) -> int:
    if args.json:
        print(json.dumps({"ac_online": ac_online(), "batteries": battery_dicts()}, indent=2, ensure_ascii=False))
        return 0
    bats = batteries()
    if not bats:
        print(_("No battery found."))
        return 1
    online = ac_online()
    print(f"{_('Adapter')}: " + (_("connected") if online else _("not connected") if online is False else _("unknown")))
    for bat in bats:
        print()
        print(style.bold(f"{_('Battery')} {bat.name}") + (f"  {bat.manufacturer} {bat.model}".rstrip()))
        rows = [
            (_("Charge"), f"{bat.capacity}%" if bat.capacity is not None else "?"),
            (_("Status"), _(bat.status)),
            (_("Health"), f"{bat.health_percent:.1f}% ({health_label(bat)})" if bat.health_percent else "?"),
            (_("Full charge capacity"), f"{bat.energy_full_wh:.1f} Wh" if bat.energy_full_wh else "?"),
            (_("Design capacity"), f"{bat.energy_design_wh:.1f} Wh" if bat.energy_design_wh else "?"),
            (_("Cycle count"), str(bat.cycle_count) if bat.cycle_count is not None else _("not reported")),
            (_("Power"), f"{bat.power_w:.1f} W" if bat.power_w else "0 W"),
            (_("Voltage"), f"{bat.voltage_v:.2f} V" if bat.voltage_v else "?"),
            (_("Technology"), bat.technology or "?"),
        ]
        remaining = format_duration(bat.hours_remaining)
        if remaining:
            rows.append((_("Time to full") if bat.is_charging else _("Time remaining"), remaining))
        width = max(len(r[0]) for r in rows) + 2
        for label, value in rows:
            print(f"  {label:<{width}} {value}")
    return 0


def _resolve(feature_id: str, style: Style):
    if feature_id not in registry.FEATURE_IDS:
        print(style.red(_("Unknown setting: {id}").format(id=feature_id)), file=sys.stderr)
        print(_("Known settings: {ids}").format(ids=", ".join(registry.FEATURE_IDS)), file=sys.stderr)
        return None
    feature = registry.resolve(feature_id)
    if feature is None and not registry.experimental() and registry.resolve(feature_id, experimental=True):
        print(style.yellow(_("{id} is an experimental setting on this machine. Turn on Experimental features in "
                             "Settings, or add --experimental.").format(id=feature_id)), file=sys.stderr)
    elif feature is None:
        print(style.yellow(_("{id} is not supported on this machine.").format(id=feature_id)), file=sys.stderr)
    return feature


def cmd_get(args, style: Style) -> int:
    feature = _resolve(args.id, style)
    if feature is None:
        return 4
    value = _value(feature)
    print(feature.to_str(value) if value is not None else "")
    return 0


def apply_value(feature, raw: str, style: Style) -> int:
    try:
        value = feature.parse(raw)
    except ValueError as exc:
        print(style.red(str(exc)), file=sys.stderr)
        return 3
    try:
        privileged.apply(feature, value)
    except (privileged.PrivilegedError, sysfs.SysfsError, CommandError, OSError) as exc:
        print(style.red(str(exc)), file=sys.stderr)
        return 5
    print(f"{_(feature.title)}: {style.green(feature.describe_value(value))}")
    if feature.needs_reboot:
        print(style.yellow(_("Restart the computer to apply this change.")))
    warning = feature.warning(value)
    if warning:
        print(style.yellow(warning))
    return 0


def cmd_set(args, style: Style) -> int:
    feature = _resolve(args.id, style)
    if feature is None:
        return 4
    return apply_value(feature, args.value, style)


def cmd_thresholds(args, style: Style) -> int:
    """`laptux threshold [STOP|START-STOP]`: both charge thresholds, written in a safe order."""
    end = _resolve(END_THRESHOLD, style)
    if end is None:
        return 4
    start = registry.resolve(START_THRESHOLD)
    if args.value is None:
        print(describe_thresholds(_value(start) if start else None, _value(end)))
        return 0
    try:
        values = parse_thresholds(args.value, start is not None, _value(start) if start else None)
    except ValueError as exc:
        print(style.red(str(exc)), file=sys.stderr)
        return 3
    items = [(end, values[END_THRESHOLD])]
    if start is not None and START_THRESHOLD in values:
        items.append((start, values[START_THRESHOLD]))
    try:
        privileged.apply_many(items)
    except (privileged.PrivilegedError, sysfs.SysfsError, CommandError, OSError) as exc:
        print(style.red(str(exc)), file=sys.stderr)
        return 5
    shown = describe_thresholds(values.get(START_THRESHOLD), values[END_THRESHOLD])
    print(f"{_('Charge thresholds')}: {style.green(shown)}")
    return 0


def cmd_shortcut(args, style: Style) -> int:
    if args.command == "threshold":
        return cmd_thresholds(args, style)
    feature_id, mapping = SHORTCUTS[args.command]
    feature = _resolve(feature_id, style)
    if feature is None:
        return 4
    if args.value is None:
        value = _value(feature)
        if mapping:  # conservation / rapid: report as on/off
            on = mapping["on"]
            print("on" if value == on else "off")
        else:
            print(feature.describe_value(value))
        return 0
    raw = args.value
    if mapping:  # conservation / rapid
        word = raw.strip().lower()
        if word in ("1", "true", "yes", "enable", "enabled"):
            word = "on"
        elif word in ("0", "false", "no", "disable", "disabled"):
            word = "off"
        if word not in mapping:
            print(style.red(_("Expected on or off, got “{value}”.").format(value=raw)), file=sys.stderr)
            return 3
        mode = mapping["on"]
        name = _(registry.choice_label(feature, mode, CHARGE_MODE_TEXT[mode][0]))
        if word == "off" and _value(feature) != mode:
            # Only leave this mode; never switch off the *other* one
            # (`rapid off` must not turn Conservation mode off).
            print(style.dim(_("{name} is already off.").format(name=name)))
            print(f"{_(feature.title)}: {style.green(feature.describe_value(_value(feature)))}")
            return 0
        if word == "on" and mode not in [c.value for c in feature.choices()]:
            print(style.yellow(_("{id} is not supported on this machine.").format(id=name)), file=sys.stderr)
            return 4
        raw = mapping[word]
    return apply_value(feature, raw, style)


def cmd_report(args, style: Style) -> int:
    if args.capture:
        path = report.capture(args.capture)
        print(_("Saved {path}").format(path=path))
        print(style.yellow(_("Check what it contains before you attach it to an issue: tar -tzvf {path}")
                           .format(path=path)))
        return 0
    if args.json:
        print(json.dumps(report.as_dict(), indent=2, ensure_ascii=False))
        return 0
    print(report.text())
    return 0


def cmd_doctor(args, style: Style) -> int:
    if args.report:
        print(report.text())
        return 0
    marks = {"ok": style.green("✔"), "info": style.cyan("ℹ"), "warn": style.yellow("⚠"), "error": style.red("✖")}
    worst = 0
    for check in doctor.run_checks():
        print(f"{marks[check.level]} {check.title}")
        if check.detail:
            print("   " + style.dim(check.detail))
        if check.url:
            print("   " + style.dim(check.url))
        worst = max(worst, {"ok": 0, "info": 0, "warn": 1, "error": 2}[check.level])
    return worst


def bios_dicts(search: str = "") -> list[dict]:
    devices = []
    for device in firmware_attributes.read_devices():
        settings = [{
            "name": s.name, "display_name": s.display_name, "type": s.type, "current_value": s.current,
            "readable": s.readable, "default_value": s.default, "choices": list(s.choices), "min": s.minimum,
            "max": s.maximum, "step": s.step, "min_length": s.min_length, "max_length": s.max_length,
            "group": s.group,
        } for s in device.settings if firmware_attributes.matches(s, search)]
        devices.append({"name": device.name, "vendor": device.vendor, "driver": device.driver,
                        "pending_reboot": device.pending_reboot, "settings": settings})
    return devices


def cmd_bios(args, style: Style) -> int:
    if args.json:
        print(json.dumps({"devices": bios_dicts(args.search or "")}, indent=2, ensure_ascii=False))
        return 0
    devices = firmware_attributes.read_devices()
    if not devices:
        print(_("This laptop's firmware exposes no BIOS settings to Linux."))
        return 0
    print(style.bold(_("BIOS settings (read-only)")))
    hidden = False
    for device in devices:
        shown = [s for s in device.settings if firmware_attributes.matches(s, args.search or "")]
        source = ", ".join(part for part in (device.vendor, device.driver) if part)
        print()
        print(style.bold(device.name) + "  " + style.dim(_("{source} · {count} settings").format(
            source=source, count=len(device.settings))))
        width = max((len(s.display_name) for s in shown), default=0) + 2
        group = None
        for setting in shown:  # read_devices() sorts them by group
            if setting.group != group:
                group = setting.group
                print("  " + style.bold(firmware_attributes.group_title(group)))
            value = setting.label(setting.current) if setting.readable else "?"
            hidden = hidden or not setting.readable
            print(f"    {setting.display_name:<{width}} {value or '—'}   " + style.dim(firmware_attributes.details(setting)))
        if device.pending_reboot:
            print("  " + _("Changes wait for a restart of the computer."))
    if hidden:
        print()
        print(_("Values shown as “?” only root may read: sudo laptux bios"))
    return 0


def cmd_info(args, style: Style) -> int:
    dev, info = device_info(), system_info()
    rows = [
        (_("Model"), dev.display_name), (_("Machine type"), dev.machine_type or "-"),
        (_("BIOS"), f"{dev.bios_version} ({dev.bios_date})"), (_("EC firmware"), dev.ec_version or "-"),
        (_("Operating system"), info.os_name), (_("Kernel"), info.kernel),
        (_("Processor"), f"{info.cpu} ({info.cpu_threads} threads)"), (_("Memory"), f"{info.memory_gib:.1f} GiB"),
    ]
    for gpu in list_gpus():
        state = _("sleeping") if gpu.sleeping else _("active")
        rows.append((_("Graphics"), f"{gpu.name} [{gpu.driver or '-'}, {state}]"))
    width = max(len(r[0]) for r in rows) + 2
    for label, value in rows:
        print(f"{label:<{width}} {value}")
    return 0


def _rows(rows, width: int = 34) -> list[str]:
    """Two-column help lines; a long left column gets its own line."""
    lines = []
    for left, right in rows:
        if not right:
            lines.append("  " + left)
        elif len(left) + 2 > width:
            lines.append("  " + left)
            lines.append(" " * (width + 2) + right)
        else:
            lines.append("  " + left.ljust(width) + right)
    return lines


def _shortcut_line(title, note) -> str:
    return f"{_(title)}: {_(note)}" if note else _(title)


def help_text() -> str:
    """The command reference shown by `laptux --help` (before the options)."""
    commands = [
        ("status [--json]", _("overview of the battery and all settings")),
        ("battery [--json]", _("detailed battery health")),
        ("info", _("device and system information")),
        ("list [--json]", _("list settings with their ids and accepted values")),
        ("get ID", _("print one setting")),
        ("set ID VALUE", _("change one setting")),
        ("report [--json] [--capture DIR]", _("everything Laptux sees, for bug and hardware reports")),
        ("doctor", _("check drivers and conflicts")),
        ("bios [--json] [SEARCH]", _("BIOS settings the firmware shows to Linux, read-only")),
    ]
    settings = [(f"{name} {values}", _shortcut_line(title, note)) for name, values, title, note in SHORTCUT_HELP]
    others = [(f"set {fid} VALUE", f"{_(title)}: {values}") for fid, values, title in OTHER_SETTINGS_HELP]
    parts = [_("Control laptop hardware features on Linux."), "",
             _("commands") + ":", *_rows(commands), "",
             _("settings") + ":", *_rows(settings),
             "  " + _("Without a value, prints the current setting."), "",
             _("other settings") + ":", *_rows(others)]
    return "\n".join(parts)


def epilog_text() -> str:
    lines = [_("examples") + ":"] + ["  " + example for example in EXAMPLES] + [""]
    note = _("Only the settings that your hardware and kernel support are available, and some models accept "
             "extra values (for example the Legion power modes). Run “laptux list” to see exactly what "
             "yours accepts.")
    # Keep the command in one piece when wrapping (textwrap does not split at a no-break space).
    lines.append(textwrap.fill(note.replace("laptux list", "laptux\u00a0list"), width=88)
                 .replace("laptux\u00a0list", "laptux list"))
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="laptux", usage="%(prog)s [OPTIONS] [COMMAND [VALUE]]", description=help_text(),
        epilog=epilog_text(), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"laptux {__version__}")
    parser.add_argument("--demo", action="store_true", help=_("use a simulated laptop instead of the real hardware"))
    parser.add_argument("--demo-profile", metavar="NAME",
                        help=_("simulated laptop to use: {names}").format(names=", ".join(demo.PROFILES)))
    parser.add_argument("--demo-reset", action="store_true", help=_("rebuild the simulated laptop"))
    parser.add_argument("--lang", metavar="CODE",
                        help=_("interface language: {codes} (default: the one chosen in the app, otherwise English)")
                        .format(codes=", ".join(i18n.LANGUAGES)))
    parser.add_argument("--no-color", action="store_true", help=_("disable colors"))
    parser.add_argument("--experimental", action="store_true",
                        help=_("also use experimental settings (drivers outside the official kernel) for this "
                               "command; by default the choice made in the app's Settings applies"))
    # The command list is written by hand in help_text(), so argparse's own listing is hidden.
    sub = parser.add_subparsers(dest="command", metavar="COMMAND", help=argparse.SUPPRESS)

    def add(name, summary, usage_args=""):
        return sub.add_parser(name, description=summary, formatter_class=argparse.RawDescriptionHelpFormatter,
                              usage=f"laptux {name} {usage_args}".rstrip())

    p = add("status", _("overview of the battery and all settings"), "[--json]")
    p.add_argument("--json", action="store_true")
    p = add("list", _("list settings with their ids and accepted values"), "[--json]")
    p.add_argument("--json", action="store_true")
    p = add("battery", _("detailed battery health"), "[--json]")
    p.add_argument("--json", action="store_true")
    add("info", _("device and system information"))
    p = add("get", _("print one setting"), "ID")
    p.add_argument("id", metavar="ID")
    p = add("set", _("change one setting"), "ID VALUE")
    p.add_argument("id", metavar="ID")
    p.add_argument("value", metavar="VALUE")
    p = add("report", _("everything Laptux sees, for bug and hardware reports"), "[--json] [--capture DIR]")
    p.add_argument("--json", action="store_true")
    p.add_argument("--capture", metavar="DIR",
                   help=_("save the allowed sysfs files as an archive in DIR, without serial numbers, UUIDs or "
                          "MAC addresses"))
    p = add("bios", _("BIOS settings the firmware shows to Linux, read-only"), "[--json] [SEARCH]")
    p.add_argument("--json", action="store_true")
    p.add_argument("search", nargs="?", metavar="SEARCH", help=_("only settings whose name or value contains it"))
    p = add("doctor", _("check drivers and conflicts"))
    p.add_argument("--report", action="store_true", help=argparse.SUPPRESS)  # same as `laptux report`
    shortcut_help = {name: (values, title, note) for name, values, title, note in SHORTCUT_HELP}
    shortcut_help["mode"] = shortcut_help["profile"]
    for name, (fid, _mapping) in SHORTCUTS.items():
        values, title, note = shortcut_help[name]
        summary = f"{_shortcut_line(title, note)}\n{_('Without a value, prints the current setting.')}\n({fid})"
        p = add(name, summary, f"[{values}]")
        p.add_argument("value", nargs="?", metavar=values)
    return parser


def main(argv: list[str] | None = None) -> int:
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--lang")
    known, _rest = pre.parse_known_args(argv)
    i18n.setup(known.lang or prefs.load().get("language") or i18n.DEFAULT_LANGUAGE)

    parser = build_parser()
    args = parser.parse_args(argv)
    style = Style(sys.stdout.isatty() and not args.no_color and "NO_COLOR" not in os.environ)
    if args.demo or args.demo_profile:
        profile = args.demo_profile or demo.DEFAULT_PROFILE
        if profile not in demo.PROFILES:
            parser.error(_("unknown demo profile {name}").format(name=profile))
        demo.activate(profile, reset=args.demo_reset)
    registry.set_experimental(args.experimental or prefs.experimental())
    command = args.command or "status"
    if command == "status" and not hasattr(args, "json"):
        args.json = False
    handlers = {"status": cmd_status, "list": cmd_list, "battery": cmd_battery, "info": cmd_info,
                "get": cmd_get, "set": cmd_set, "report": cmd_report, "doctor": cmd_doctor, "bios": cmd_bios}
    try:
        if command in SHORTCUTS:
            return cmd_shortcut(args, style)
        return handlers[command](args, style)
    except BrokenPipeError:  # e.g. `laptux status | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
