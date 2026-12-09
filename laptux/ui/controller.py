"""Talks to the hardware layer without blocking the UI.

Reads happen on a worker thread; results are delivered on the GTK main loop.
Privileged writes run the helper through pkexec asynchronously.
"""

from __future__ import annotations

import threading

from gi.repository import Gio, GLib, GObject

from ..backends.generic.gpu import list_gpus, nvidia_telemetry
from ..backends.generic.power_supply import ac_online, batteries
from ..backends.generic.sensors import read_sensors
from ..core import doctor, privileged, registry, state, sysfs
from ..core.commands import CommandError
from ..core.device import device_info, system_info
from ..core.features import EXPERIMENTAL, Feature
from ..core.i18n import _


def run_in_thread(work, done=None):
    def target():
        try:
            result, error = work(), None
        except Exception as exc:  # noqa: BLE001
            result, error = None, exc
        if done:
            # Default priority, not idle: while GTK keeps drawing, idle callbacks can wait a long time.
            GLib.idle_add(lambda: (done(result, error), False)[1], priority=GLib.PRIORITY_DEFAULT)

    threading.Thread(target=target, daemon=True).start()


class Controller(GObject.Object):
    __gsignals__ = {
        "detected": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "refreshed": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "sensors": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self):
        super().__init__()
        self.features: dict[str, Feature] = {}
        self.values: dict[str, object] = {}
        self.choices: dict[str, list] = {}
        self.batteries = []
        self.ac = None
        self.gpus = []
        self.telemetry = {}
        self.device = None
        self.system = None
        self.restore_enabled = True
        #: Charge to full while off (laptux.core.offcharge).
        self.full_charge_off = False
        self.busy: set[str] = set()
        self.want_telemetry = False  # nvidia-smi keeps the GPU awake: only while its page is shown
        self._refreshing = False
        self.sensors: list = []
        self.explained: dict[str, list[tuple[str, str]]] = {}
        #: Vendor checks for the dashboard (laptux.core.doctor.notices).
        self.notices: list = []
        #: Experimental settings this laptop offers, whether or not they are turned on.
        self.experimental_features: list[Feature] = []
        self._reading_sensors = False
        #: Counts the start and the end of every write. A refresh that overlapped one must not bring back an
        #: old or half-read value: its values are dropped and it reads again.
        self._generation = 0

    # -- detection & refresh ----------------------------------------------
    def detect(self) -> None:
        def work():
            found = {f.id: f for f in registry.detect()}
            explained = {fid: registry.explain(fid) for fid in registry.FEATURE_IDS}
            experimental = [f for f in registry.detect(experimental=True) if f.tier == EXPERIMENTAL]
            return found, device_info(), system_info(), explained, doctor.notices(), experimental

        def done(result, error):
            if result:
                (self.features, self.device, self.system, self.explained, self.notices,
                 self.experimental_features) = result
            self._read_into_self(self._read_all(full=True))
            self.emit("detected")

        run_in_thread(work, done)

    def _read_all(self, full: bool = False) -> dict:
        values, choices = {}, {}
        for fid, feature in list(self.features.items()):
            if not full and not feature.volatile:
                continue
            try:
                values[fid] = feature.get()
                if full:
                    choices[fid] = feature.choices()
            except Exception:  # noqa: BLE001
                values[fid] = None
                if full:
                    choices[fid] = []
        gpus = list_gpus()
        telemetry = {}
        if self.want_telemetry:
            telemetry = {g.address: nvidia_telemetry(g) for g in gpus if not g.sleeping and g.vendor == "NVIDIA"}
        return {
            "values": values, "choices": choices, "batteries": batteries(), "ac": ac_online(),
            "gpus": gpus, "telemetry": telemetry, "state": state.load(),
        }

    def _read_into_self(self, data: dict, values: bool = True) -> None:
        for fid, value in data["values"].items() if values else ():
            if fid not in self.busy:
                self.values[fid] = value
        self.choices.update(data["choices"])
        self.batteries = data["batteries"]
        self.ac = data["ac"]
        self.gpus = data["gpus"]
        self.telemetry = data["telemetry"]
        self.restore_enabled = data["state"].get("restore", True)
        self.full_charge_off = data["state"].get("full_charge_off", False)

    def refresh_sensors(self) -> None:
        """Read hwmon in a thread; the window calls this every 2 seconds while it is visible."""
        if self._reading_sensors:
            return
        self._reading_sensors = True

        def done(result, _error):
            self._reading_sensors = False
            if result is not None:
                self.sensors = result
                self.emit("sensors")

        run_in_thread(read_sensors, done)

    def refresh(self, full: bool = False) -> None:
        if self._refreshing or not self.features and self.device is None:
            return
        self._refreshing = True
        generation = self._generation

        def done(result, error):
            self._refreshing = False
            if result:
                current = generation == self._generation
                self._read_into_self(result, values=current)
                self.emit("refreshed")
                if not current:
                    self.refresh(full)  # read again: something was written while this read ran

        run_in_thread(lambda: self._read_all(full), done)

    # -- writes -------------------------------------------------------------
    def apply(self, feature_id: str, value, callback=None) -> None:
        """Apply a value. `callback(ok: bool, message: str)` runs on the main loop."""
        feature = self.features.get(feature_id)
        if feature is None:
            return
        self.busy.add(feature_id)
        self._generation += 1

        def finish(ok: bool, message: str = ""):
            self.busy.discard(feature_id)
            self._generation += 1  # a read that overlapped the write may have seen a half-written file
            if ok:
                self.values[feature_id] = value
            if callback:
                callback(ok, message)
            self.refresh()

        if privileged.needs_helper(feature):
            self._run_helper(privileged.set_command(feature, value), finish)
            return

        def work():
            privileged.apply_many([(feature, value)])  # also writes remembered fan curves again (SPEC.md §16)

        def done(_result, error):
            if error is None:
                finish(True)
            elif isinstance(error, (privileged.PrivilegedError, sysfs.SysfsError, CommandError, OSError,
                                    ValueError)):
                finish(False, str(error))
            else:
                finish(False, _("Unexpected error: {error}").format(error=error))

        run_in_thread(work, done)

    def apply_many(self, values: dict, callback=None) -> None:
        """Apply several settings at once (one password prompt), in an order the kernel accepts."""
        items = [(self.features[fid], value) for fid, value in values.items() if fid in self.features]
        if not items:
            return
        ids = [feature.id for feature, _value in items]
        self.busy.update(ids)
        self._generation += 1

        def done(_result, error):
            for fid in ids:
                self.busy.discard(fid)
            self._generation += 1
            if error is None:
                for feature, value in items:
                    self.values[feature.id] = value
            if callback:
                if error is None:
                    callback(True, "")
                elif isinstance(error, (privileged.PrivilegedError, sysfs.SysfsError, CommandError, OSError,
                                        ValueError)):
                    callback(False, str(error))
                else:
                    callback(False, _("Unexpected error: {error}").format(error=error))
            self.refresh()

        run_in_thread(lambda: privileged.apply_many(items), done)

    def set_restore(self, enabled: bool, callback=None) -> None:
        def remember():
            self.restore_enabled = enabled

        self._set_state_flag("set-restore", state.set_restore, enabled, remember, callback)

    def set_full_charge_off(self, enabled: bool, callback=None) -> None:
        def remember():
            self.full_charge_off = enabled

        self._set_state_flag("set-full-charge-off", state.set_full_charge_off, enabled, remember, callback)

    def _set_state_flag(self, command: str, setter, enabled: bool, remember, callback=None) -> None:
        """An on/off flag of state.json: through the helper, or directly as root and in demo mode."""
        def finish(ok, message=""):
            if ok:
                remember()
            if callback:
                callback(ok, message)

        if privileged.is_root() or sysfs.is_fake():
            try:
                setter(enabled)
                finish(True)
            except OSError as exc:
                finish(False, str(exc))
            return
        self._run_helper(privileged.helper_command(command, "on" if enabled else "off"), finish)

    def _run_helper(self, argv: list[str], finish) -> None:
        try:
            proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as exc:
            finish(False, _("Could not start pkexec: {error}").format(error=exc.message))
            return

        def on_done(process, result):
            try:
                _ok, _out, err = process.communicate_utf8_finish(result)
            except GLib.Error as exc:
                finish(False, exc.message)
                return
            code = process.get_exit_status()
            if code == 0:
                finish(True)
            else:
                finish(False, privileged.explain_exit(code, err or ""))

        proc.communicate_utf8_async(None, None, on_done)
