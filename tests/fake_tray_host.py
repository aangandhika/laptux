"""A minimal StatusNotifierWatcher, standing in for a desktop tray in tests."""

import sys

from gi.repository import Gio, GLib

XML = """
<node><interface name="org.kde.StatusNotifierWatcher">
  <method name="RegisterStatusNotifierItem"><arg name="service" type="s" direction="in"/></method>
  <method name="RegisterStatusNotifierHost"><arg name="service" type="s" direction="in"/></method>
  <property name="RegisteredStatusNotifierItems" type="as" access="read"/>
  <property name="IsStatusNotifierHostRegistered" type="b" access="read"/>
  <property name="ProtocolVersion" type="i" access="read"/>
</interface></node>
"""
items = []


def on_call(_bus, sender, _path, _iface, method, params, invocation):
    if method == "RegisterStatusNotifierItem":
        items.append(params.unpack()[0])
        print(f"registered {params.unpack()[0]} from {sender}", flush=True)
    invocation.return_value(None)


def on_property(_bus, _sender, _path, _iface, name):
    return {"RegisteredStatusNotifierItems": GLib.Variant("as", items),
            "IsStatusNotifierHostRegistered": GLib.Variant("b", True),
            "ProtocolVersion": GLib.Variant("i", 0)}.get(name)


def on_bus(bus, _name):
    info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
    bus.register_object("/StatusNotifierWatcher", info, on_call, on_property, None)


def on_name(_bus, _name):
    print("ready", flush=True)


Gio.bus_own_name(Gio.BusType.SESSION, "org.kde.StatusNotifierWatcher", Gio.BusNameOwnerFlags.NONE,
                 on_bus, on_name, lambda *_a: sys.exit(1))
GLib.MainLoop().run()
