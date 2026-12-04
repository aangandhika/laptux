"""Firmware attributes: BIOS settings in `/sys/class/firmware-attributes/<device>/attributes/<name>/`.

A standard kernel class (Documentation/ABI/testing/sysfs-class-firmware-attributes) through which
drivers such as samsung-galaxybook, think-lmi, dell-wmi-sysman and hp-bioscfg expose firmware
settings. Each attribute is a directory with `type`, `current_value` and, for enumerations,
`possible_values` (separated by `;`).

Which attribute means which setting depends on the driver, so vendor plugins subclass the backends
here and name the device and the attribute. Firmware keeps these values itself, so they are never
re-applied at boot.

`read_devices()` reads every device and setting for the read-only BIOS settings viewer (roadmap
PK-X01). It never reads `authentication/` (BIOS passwords), skips settings whose name looks like a
password, serial number, asset or ownership tag, UUID or CT number, and scrubs UUIDs and MAC addresses
from values. think-lmi and dell-wmi-sysman let only root read `current_value`: such values are marked
unreadable instead.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from ...core import sysfs
from ...core.features import TOGGLE, Feature
from ...core.i18n import N_, _

FIRMWARE_ATTRIBUTES = "/sys/class/firmware-attributes"


def attribute_path(device: str, name: str, field: str = "current_value") -> str:
    """The path of one field as the kernel documents it (for write manifests)."""
    return f"{FIRMWARE_ATTRIBUTES}/{device}/attributes/{name}/{field}"


def attribute_dir(device: str, name: str) -> str | None:
    candidate = sysfs.path(f"{FIRMWARE_ATTRIBUTES}/{device}/attributes/{name}")
    return candidate if os.path.isdir(candidate) else None


class FirmwareAttributeToggle(Feature):
    """An `enumeration` attribute whose possible values are exactly 0 and 1."""

    kind = TOGGLE
    privileged = True
    persist = False  # the firmware keeps it
    DEVICE = ""
    NAME = ""

    def _field(self, field: str) -> str | None:
        directory = attribute_dir(self.DEVICE, self.NAME)
        return os.path.join(directory, field) if directory else None

    def available(self) -> bool:
        if sysfs.read(self._field("type")) != "enumeration":
            return False
        values = (sysfs.read(self._field("possible_values"), "") or "").split(";")
        return sorted(v.strip() for v in values if v.strip()) == ["0", "1"] and self.get() is not None

    def get(self):
        value = sysfs.read(self._field("current_value"))
        return None if value not in ("0", "1") else value == "1"

    def set(self, value) -> None:
        sysfs.write(self._field("current_value"), "1" if value else "0")


# -- the read-only viewer (PK-X01) -------------------------------------------------------------------
#: Which driver creates each device (Documentation/ABI/testing/sysfs-class-firmware-attributes users).
DEVICE_DRIVERS = {
    "thinklmi": ("Lenovo", "think-lmi"),
    "lenovo-wmi-other": ("Lenovo", "lenovo-wmi-other"),
    "dell-wmi-sysman": ("Dell", "dell-wmi-sysman"),
    "hp-bioscfg": ("HP", "hp-bioscfg"),
    "samsung-galaxybook": ("Samsung", "samsung-galaxybook"),
    "asus-armoury": ("ASUS", "asus-armoury"),
    "coreboot-cfr": ("coreboot", "coreboot-cfr"),
}
TYPE_NAMES = {
    "enumeration": N_("Choice"),
    "integer": N_("Number"),
    "string": N_("Text"),
    "ordered-list": N_("Ordered list"),
}
#: Parts of a setting's name (letters only, lower case) that mark data no report may show.
SECRET_WORDS = ("password", "passwd", "pwd", "serialnumber", "serialno", "asset", "ownership", "uuid", "servicetag",
                "servicecode", "ctnumber", "endorsementkey", "signingkey", "privatekey")
FIELDS = ("type", "current_value", "default_value", "display_name", "possible_values", "elements", "min_value",
          "max_value", "lower_bound", "upper_bound", "scalar_increment", "min_length", "max_length")


def is_secret(*names: str) -> bool:
    key = re.sub(r"[^a-z]", "", " ".join(names).casefold())
    return any(word in key for word in SECRET_WORDS)


@dataclass(frozen=True)
class FirmwareSetting:
    name: str
    display_name: str
    type: str
    #: None when the file is there but only root may read it.
    current: str | None
    default: str | None = None
    #: possible_values of an enumeration, elements of an ordered list.
    choices: tuple[str, ...] = ()
    minimum: int | None = None
    maximum: int | None = None
    step: int | None = None
    min_length: int | None = None
    max_length: int | None = None

    @property
    def readable(self) -> bool:
        return self.current is not None


@dataclass(frozen=True)
class FirmwareDevice:
    name: str
    vendor: str
    driver: str
    pending_reboot: bool = False
    settings: tuple[FirmwareSetting, ...] = field(default_factory=tuple)

    @property
    def unreadable(self) -> int:
        return sum(1 for s in self.settings if not s.readable)


def _split(text: str | None) -> tuple[str, ...]:
    return tuple(part.strip() for part in (text or "").split(";") if part.strip())


def _int(text: str | None) -> int | None:
    try:
        return int((text or "").strip())
    except ValueError:
        return None


def _setting(directory: str) -> FirmwareSetting | None:
    from ...core.report import scrub  # late: the report imports the registry, which imports this package

    def read(name: str) -> str | None:
        return sysfs.read(os.path.join(directory, name))

    name = os.path.basename(directory)
    if is_secret(name):
        return None  # nothing of it is read
    kind = read("type")
    if kind not in TYPE_NAMES:
        return None  # not a setting: HP's Sure_Start audit log (`sure-start`), for example
    display = read("display_name") or name
    if is_secret(display):
        return None
    current_path = os.path.join(directory, "current_value")
    current = read("current_value")
    if current is None and not sysfs.exists(current_path):
        current = ""
    default = read("default_value")
    return FirmwareSetting(
        name=name, display_name=display, type=kind,
        current=None if current is None else scrub(current),
        default=None if default is None else scrub(default),
        choices=_split(read("possible_values") if kind != "ordered-list" else read("elements")),
        # hp-bioscfg names the range lower_bound/upper_bound instead of the ABI's min_value/max_value.
        minimum=_int(read("min_value") or read("lower_bound")), maximum=_int(read("max_value") or read("upper_bound")),
        step=_int(read("scalar_increment")),
        min_length=_int(read("min_length")), max_length=_int(read("max_length")),
    )


_SETTING_PATH = re.compile(r"/firmware-attributes/[^/]+/attributes/([^/]+)/[^/]+$")


def secret_path(real_path: str) -> bool:
    """A file of a report capture that must stay out: anything in authentication/, and every file of a
    setting whose name or display name looks like a secret."""
    if "/firmware-attributes/" not in real_path:
        return False
    if "/authentication/" in real_path:
        return True
    match = _SETTING_PATH.search(real_path)
    if not match:
        return False
    if is_secret(match.group(1)):
        return True
    display = sysfs.read(os.path.join(os.path.dirname(real_path), "display_name")) or ""
    return is_secret(display)


def type_name(setting: FirmwareSetting) -> str:
    return _(TYPE_NAMES[setting.type]) if setting.type in TYPE_NAMES else setting.type


def limits(setting: FirmwareSetting) -> str:
    """What the setting accepts, in words: its options, range or length."""
    if setting.choices:
        return ", ".join(setting.choices)
    if setting.minimum is not None and setting.maximum is not None:
        text = _("{low} to {high}").format(low=setting.minimum, high=setting.maximum)
        return text if not setting.step or setting.step == 1 else _("{range}, steps of {step}").format(
            range=text, step=setting.step)
    if setting.max_length:
        return _("up to {count} characters").format(count=setting.max_length)
    return ""


def matches(setting: FirmwareSetting, search: str) -> bool:
    text = search.strip().casefold()
    return not text or any(text in (part or "").casefold()
                           for part in (setting.name, setting.display_name, setting.current))


def device_driver(name: str) -> tuple[str, str]:
    """(vendor, driver) of a device name such as `thinklmi` or `lenovo-wmi-other-0`."""
    base = re.sub(r"-\d+$", "", name)
    return DEVICE_DRIVERS.get(base, ("", base))


def read_devices() -> list[FirmwareDevice]:
    """Every firmware-attributes device with its settings, sorted by display name. Never `authentication/`."""
    devices = []
    for device_dir in sysfs.glob(f"{FIRMWARE_ATTRIBUTES}/*"):
        name = os.path.basename(device_dir)
        attributes = os.path.join(device_dir, "attributes")
        found = sysfs.glob(f"{FIRMWARE_ATTRIBUTES}/{name}/attributes/*")
        settings = [s for s in (_setting(d) for d in found if os.path.isdir(d)) if s]
        settings.sort(key=lambda s: s.display_name.casefold())
        vendor, driver = device_driver(name)
        pending = sysfs.read(os.path.join(attributes, "pending_reboot")) == "1"
        devices.append(FirmwareDevice(name, vendor, driver, pending, tuple(settings)))
    return devices
