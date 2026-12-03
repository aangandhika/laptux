"""Tray icon (StatusNotifierItem + DBusMenu) implemented directly over D-Bus.

GTK 4 has no tray API, and AppIndicator libraries need GTK 3, which cannot be
loaded next to GTK 4. The StatusNotifierItem protocol is what KDE Plasma,
Ubuntu's AppIndicator extension (on by default in Ubuntu and its derivatives),
Cinnamon, XFCE, Budgie and waybar all understand, so we speak it ourselves.

On desktops without a tray (stock GNOME without the AppIndicator extension)
`available()` is False and closing the window quits the app as usual.
"""

from __future__ import annotations

import os

from gi.repository import Gio, GLib

from .. import APP_ID, APP_NAME
from ..core import paths
from ..core.i18n import _, is_rtl
from ..core.summary import battery_state

WATCHER = "org.kde.StatusNotifierWatcher"
ITEM_PATH = "/StatusNotifierItem"
MENU_PATH = "/MenuBar"

SNI_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="WindowId" type="i" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="OverlayIconName" type="s" access="read"/>
    <property name="AttentionIconName" type="s" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <method name="ContextMenu"><arg name="x" type="i" direction="in"/><arg name="y" type="i" direction="in"/></method>
    <method name="Activate"><arg name="x" type="i" direction="in"/><arg name="y" type="i" direction="in"/></method>
    <method name="SecondaryActivate"><arg name="x" type="i" direction="in"/><arg name="y" type="i" direction="in"/></method>
    <method name="Scroll"><arg name="delta" type="i" direction="in"/><arg name="orientation" type="s" direction="in"/></method>
    <signal name="NewTitle"/>
    <signal name="NewIcon"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus"><arg name="status" type="s"/></signal>
  </interface>
</node>
"""

MENU_XML = """
<node>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <property name="TextDirection" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconThemePath" type="as" access="read"/>
    <method name="GetLayout">
      <arg type="i" name="parentId" direction="in"/>
      <arg type="i" name="recursionDepth" direction="in"/>
      <arg type="as" name="propertyNames" direction="in"/>
      <arg type="u" name="revision" direction="out"/>
      <arg type="(ia{sv}av)" name="layout" direction="out"/>
    </method>
    <method name="GetGroupProperties">
      <arg type="ai" name="ids" direction="in"/>
      <arg type="as" name="propertyNames" direction="in"/>
      <arg type="a(ia{sv})" name="properties" direction="out"/>
    </method>
    <method name="GetProperty">
      <arg type="i" name="id" direction="in"/>
      <arg type="s" name="name" direction="in"/>
      <arg type="v" name="value" direction="out"/>
    </method>
    <method name="Event">
      <arg type="i" name="id" direction="in"/>
      <arg type="s" name="eventId" direction="in"/>
      <arg type="v" name="data" direction="in"/>
      <arg type="u" name="timestamp" direction="in"/>
    </method>
    <method name="EventGroup">
      <arg type="a(isvu)" name="events" direction="in"/>
      <arg type="ai" name="idErrors" direction="out"/>
    </method>
    <method name="AboutToShow">
      <arg type="i" name="id" direction="in"/>
      <arg type="b" name="needUpdate" direction="out"/>
    </method>
    <method name="AboutToShowGroup">
      <arg type="ai" name="ids" direction="in"/>
      <arg type="ai" name="updatesNeeded" direction="out"/>
      <arg type="ai" name="idErrors" direction="out"/>
    </method>
    <signal name="ItemsPropertiesUpdated">
      <arg type="a(ia{sv})" name="updatedProps"/>
      <arg type="a(ias)" name="removedProps"/>
    </signal>
    <signal name="LayoutUpdated">
      <arg type="u" name="revision"/>
      <arg type="i" name="parent"/>
    </signal>
  </interface>
</node>
"""

ID_STATUS, ID_OPEN, ID_CONSERVATION, ID_RAPID, ID_POWER, ID_QUIT = 1, 2, 10, 11, 12, 99
ID_PROFILE_BASE = 100


class MenuItem:
    def __init__(self, item_id: int, label: str = "", *, kind: str = "", toggle: str = "", state: int = 0,
                 enabled: bool = True, children=None, action=None):
        self.id = item_id
        self.label = label
        self.kind = kind          # "" or "separator"
        self.toggle = toggle      # "", "checkmark" or "radio"
        self.state = state
        self.enabled = enabled
        self.children = children or []
        self.action = action

    def props(self) -> dict:
        props = {}
        if self.kind == "separator":
            props["type"] = GLib.Variant("s", "separator")
            return props
        props["label"] = GLib.Variant("s", self.label)
        props["enabled"] = GLib.Variant("b", self.enabled)
        if self.toggle:
            props["toggle-type"] = GLib.Variant("s", self.toggle)
            props["toggle-state"] = GLib.Variant("i", self.state)
        if self.children:
            props["children-display"] = GLib.Variant("s", "submenu")
        return props

    def variant(self, depth: int) -> GLib.Variant:
        children = [c.variant(depth - 1) for c in self.children] if depth != 0 else []
        return GLib.Variant("(ia{sv}av)", (self.id, self.props(), children))


class Tray:
    """Owns the D-Bus objects; the application supplies callbacks."""

    def __init__(self, app):
        self.app = app
        self.bus: Gio.DBusConnection | None = None
        self.service_name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
        self.revision = 1
        self.root = MenuItem(0, children=[])
        self._items: dict[int, MenuItem] = {}
        self._registrations = []
        self._owner_id = 0
        self._watch_id = 0
        self.registered = False
        self.tooltip = ""

    # -- availability --------------------------------------------------------
    @staticmethod
    def available() -> bool:
        """Is there a tray host (StatusNotifierWatcher) on the session bus?"""
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            result = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                   "NameHasOwner", GLib.Variant("(s)", (WATCHER,)), GLib.VariantType("(b)"),
                                   Gio.DBusCallFlags.NONE, 1000, None)
            return bool(result.unpack()[0])
        except GLib.Error:
            return False

    # -- lifecycle -----------------------------------------------------------
    def start(self) -> None:
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            return
        item_info = Gio.DBusNodeInfo.new_for_xml(SNI_XML).interfaces[0]
        menu_info = Gio.DBusNodeInfo.new_for_xml(MENU_XML).interfaces[0]
        self._registrations.append(self.bus.register_object(
            ITEM_PATH, item_info, self._on_item_call, self._on_item_property, None))
        self._registrations.append(self.bus.register_object(
            MENU_PATH, menu_info, self._on_menu_call, self._on_menu_property, None))
        self._owner_id = Gio.bus_own_name_on_connection(self.bus, self.service_name, Gio.BusNameOwnerFlags.NONE,
                                                        None, None)
        # Register now and again whenever the tray host (re)starts, e.g. after a shell restart.
        self._watch_id = Gio.bus_watch_name_on_connection(self.bus, WATCHER, Gio.BusNameWatcherFlags.NONE,
                                                          self._on_watcher_appeared, self._on_watcher_vanished)
        self.rebuild()

    def stop(self) -> None:
        if not self.bus:
            return
        for reg in self._registrations:
            self.bus.unregister_object(reg)
        self._registrations.clear()
        if self._owner_id:
            Gio.bus_unown_name(self._owner_id)
        if self._watch_id:
            Gio.bus_unwatch_name(self._watch_id)
        self._owner_id = self._watch_id = 0
        self.registered = False

    def _on_watcher_appeared(self, bus, _name, _owner) -> None:
        bus.call(WATCHER, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem",
                 GLib.Variant("(s)", (self.service_name,)), None, Gio.DBusCallFlags.NONE, 3000, None,
                 self._on_registered)

    def _on_registered(self, bus, result) -> None:
        try:
            bus.call_finish(result)
            self.registered = True
        except GLib.Error:
            self.registered = False

    def _on_watcher_vanished(self, *_args) -> None:
        self.registered = False

    # -- content -------------------------------------------------------------
    def rebuild(self) -> None:
        """Rebuild menu and tooltip from the current hardware state."""
        controller = self.app.controller()
        items = []
        status_text = APP_NAME
        if controller is not None and controller.batteries:
            bat = controller.batteries[0]
            mode = controller.values.get("battery.charge_mode")
            labels = {c.value: c.label for c in controller.choices.get("battery.charge_mode", [])}
            headline, _detail = battery_state(bat, controller.ac, mode, labels.get(mode))
            status_text = f"{_('Battery')} {bat.capacity}% · {headline}" if bat.capacity is not None else headline
        items.append(MenuItem(ID_STATUS, status_text, enabled=False))
        items.append(MenuItem(-1, kind="separator"))
        items.append(MenuItem(ID_OPEN, _("Open Laptux"), action=self.app.show_window))

        if controller is not None:
            charge = controller.features.get("battery.charge_mode")
            names = {c.value: _(c.label) for c in controller.choices.get("battery.charge_mode", [])}
            current = controller.values.get("battery.charge_mode")
            toggles = []
            if charge is not None and "conservation" in names:
                toggles.append(MenuItem(ID_CONSERVATION, names["conservation"], toggle="checkmark",
                                        state=int(current == "conservation"),
                                        action=lambda: self._toggle_charge("conservation")))
            if charge is not None and "rapid" in names:
                toggles.append(MenuItem(ID_RAPID, names["rapid"], toggle="checkmark",
                                        state=int(current == "rapid"),
                                        action=lambda: self._toggle_charge("rapid")))
            profile = controller.features.get("power.profile")
            if profile is not None:
                current_profile = controller.values.get("power.profile")
                children = []
                for index, choice in enumerate(controller.choices.get("power.profile", [])):
                    children.append(MenuItem(ID_PROFILE_BASE + index, _(choice.label), toggle="radio",
                                             state=int(choice.value == current_profile),
                                             action=lambda v=choice.value: self._apply("power.profile", v)))
                if children:
                    toggles.append(MenuItem(ID_POWER, _("Power mode"), children=children))
            if toggles:
                items.append(MenuItem(-2, kind="separator"))
                items.extend(toggles)

        items.append(MenuItem(-3, kind="separator"))
        items.append(MenuItem(ID_QUIT, _("Quit"), action=self.app.quit_from_tray))

        # Separators need unique ids too.
        next_free = 1000
        for item in items:
            if item.id < 0:
                item.id, next_free = next_free, next_free + 1
        self.root = MenuItem(0, children=items)
        self._items = {}
        stack = [self.root]
        while stack:
            node = stack.pop()
            self._items[node.id] = node
            stack.extend(node.children)
        self.revision += 1
        changed_tooltip = status_text != self.tooltip
        self.tooltip = status_text
        if self.bus:
            self.bus.emit_signal(None, MENU_PATH, "com.canonical.dbusmenu", "LayoutUpdated",
                                 GLib.Variant("(ui)", (self.revision, 0)))
            if changed_tooltip:
                self.bus.emit_signal(None, ITEM_PATH, "org.kde.StatusNotifierItem", "NewToolTip", None)

    def _apply(self, feature_id: str, value) -> None:
        controller = self.app.controller()
        if controller is not None:
            controller.apply(feature_id, value, lambda ok, message: self.rebuild())

    def _toggle_charge(self, mode: str) -> None:
        controller = self.app.controller()
        if controller is None:
            return
        current = controller.values.get("battery.charge_mode")
        self._apply("battery.charge_mode", "standard" if current == mode else mode)

    # -- org.kde.StatusNotifierItem ---------------------------------------------
    def _on_item_property(self, _bus, _sender, _path, _iface, name):
        icon_path = os.path.join(paths.ICON_DIR) if os.path.isdir(paths.ICON_DIR) else ""
        values = {
            "Category": GLib.Variant("s", "Hardware"),
            "Id": GLib.Variant("s", self.app.get_application_id() or APP_ID),
            "Title": GLib.Variant("s", APP_NAME),
            "Status": GLib.Variant("s", "Active"),
            "WindowId": GLib.Variant("i", 0),
            "IconName": GLib.Variant("s", APP_ID),
            "IconThemePath": GLib.Variant("s", icon_path),
            "OverlayIconName": GLib.Variant("s", ""),
            "AttentionIconName": GLib.Variant("s", ""),
            "ToolTip": GLib.Variant("(sa(iiay)ss)", (APP_ID, [], APP_NAME, self.tooltip)),
            "ItemIsMenu": GLib.Variant("b", False),
            "Menu": GLib.Variant("o", MENU_PATH),
        }
        return values.get(name)

    def _on_item_call(self, _bus, _sender, _path, _iface, method, _params, invocation):
        if method in ("Activate", "SecondaryActivate"):
            self.app.toggle_window()
        elif method == "ContextMenu":
            self.app.refresh_now()
        invocation.return_value(None)

    # -- com.canonical.dbusmenu ----------------------------------------------
    def _on_menu_property(self, _bus, _sender, _path, _iface, name):
        values = {
            "Version": GLib.Variant("u", 3),
            "TextDirection": GLib.Variant("s", "rtl" if is_rtl() else "ltr"),
            "Status": GLib.Variant("s", "normal"),
            "IconThemePath": GLib.Variant("as", []),
        }
        return values.get(name)

    def _on_menu_call(self, _bus, _sender, _path, _iface, method, params, invocation):
        if method == "GetLayout":
            parent_id, depth, _names = params.unpack()
            node = self._items.get(parent_id, self.root)
            layout = node.variant(depth)
            invocation.return_value(GLib.Variant.new_tuple(GLib.Variant("u", self.revision), layout))
        elif method == "GetGroupProperties":
            ids, _names = params.unpack()
            result = [(i, self._items[i].props()) for i in (ids or self._items) if i in self._items]
            invocation.return_value(GLib.Variant("(a(ia{sv}))", (result,)))
        elif method == "GetProperty":
            item_id, name = params.unpack()
            item = self._items.get(item_id)
            value = item.props().get(name) if item else None
            invocation.return_value(GLib.Variant("(v)", (value or GLib.Variant("s", ""),)))
        elif method == "Event":
            item_id, event_id, _data, _timestamp = params.unpack()
            self._handle_event(item_id, event_id)
            invocation.return_value(None)
        elif method == "EventGroup":
            (events,) = params.unpack()
            errors = []
            for item_id, event_id, _data, _timestamp in events:
                if item_id in self._items:
                    self._handle_event(item_id, event_id)
                else:
                    errors.append(item_id)
            invocation.return_value(GLib.Variant("(ai)", (errors,)))
        elif method == "AboutToShow":
            if params.unpack()[0] == 0:
                self.app.refresh_now()
            invocation.return_value(GLib.Variant("(b)", (False,)))
        elif method == "AboutToShowGroup":
            invocation.return_value(GLib.Variant("(aiai)", ([], [])))
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method)

    def _handle_event(self, item_id: int, event_id: str) -> None:
        item = self._items.get(item_id)
        if event_id == "clicked" and item is not None and item.action is not None:
            # Run after the D-Bus reply has been sent.
            GLib.idle_add(lambda: (item.action(), False)[1])
