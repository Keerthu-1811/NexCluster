"""
NexCluster - Visteon BLE GATT v1 Peripheral Service
Implements the exact 16-byte binary telemetry protocol and fragmented navigation
write/acknowledgment protocol over BlueZ D-Bus on Raspberry Pi OS.
Note: When running in --ws integration mode alongside Visteon_proj's FastAPI backend,
FastAPI's backend/app/bluez.py owns BlueZ and this service is not started.
"""

import json
import struct
import threading
import time
from core.vehicle_state import VehicleState
from config import settings


class BLEService:
    def __init__(self, state: VehicleState):
        self.state = state
        self._running = False
        self._thread = None
        self._mainloop = None
        self._tx_sequence = 0
        self._last_ack = struct.pack("<BHB", settings.BLE_PROTOCOL_VERSION, 0, 0)
        self._rx_fragments = {}  # seq -> {count, parts: {idx: bytes}}

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._run_ble_loop, daemon=True)
        self._thread.start()
        print(f"[BLE SERVICE] Starting Visteon GATT v1 Peripheral: '{settings.BLE_DEVICE_NAME}'")
        print(f"              Service UUID: {settings.BLE_SERVICE_UUID}")

    def _run_ble_loop(self):
        try:
            self._run_bluez_gatt_server()
        except Exception as e:
            print(f"[BLE SERVICE] BlueZ GATT server inactive ({e}). Running in simulation mode.")
            self._simulation_loop()

    # -----------------------------------------------------------------
    # BLE GATT v1 Binary Encoders & Fragmented Navigation Reassembly
    # -----------------------------------------------------------------
    def encode_telemetry_packet(self) -> bytes:
        """Packs vehicle state into the exact 16-byte little-endian GATT v1 frame."""
        snap = self.state.snapshot()
        self._tx_sequence = (self._tx_sequence + 1) & 0xFFFF

        flags = 0
        if snap["driving_mode"] == "SPORT":
            flags |= 0x01
        if snap["accelerator_pressed"]:
            flags |= 0x02

        fuel_u16 = 0xFFFF if snap["fuel_level"] is None else max(0, min(10000, int(round(snap["fuel_level"] * 100))))
        batt_u16 = 0xFFFF if snap["battery_voltage"] is None else max(0, min(65534, int(round(snap["battery_voltage"] * 1000))))
        spd_u16 = 0xFFFF if snap["speed"] is None else max(0, min(65534, int(round(snap["speed"] * 100))))

        amb_map = {"bright": 0, "moderate": 1, "dark": 2, "unavailable": 3}
        amb_u8 = amb_map.get(snap["ambient_condition"], 3)

        theme_map = {"DAY": 0, "NIGHT": 1}
        theme_u8 = theme_map.get(snap["display_theme"], 2)

        mono_ms = int(time.monotonic() * 1000) & 0xFFFFFFFF

        return struct.pack(
            "<BHBHHHBB I",
            settings.BLE_PROTOCOL_VERSION,
            self._tx_sequence,
            flags,
            fuel_u16,
            batt_u16,
            spd_u16,
            amb_u8,
            theme_u8,
            mono_ms,
        )

    def handle_navigation_fragment(self, raw_bytes: bytes) -> bytes:
        """
        Reassembles ordered <=20-byte navigation fragments:
        Header: [version: u8, sequence: u16 LE, index: u8, count: u8] + up to 15 JSON bytes.
        Returns 4-byte acknowledgment: [version: u8, sequence: u16 LE, result: u8 (0=ok, 1=err)].
        """
        if len(raw_bytes) < 5:
            return struct.pack("<BHB", settings.BLE_PROTOCOL_VERSION, 0, 1)

        ver, seq, idx, count = struct.unpack("<BHBB", raw_bytes[:5])
        chunk = raw_bytes[5:]

        if ver != settings.BLE_PROTOCOL_VERSION or count == 0 or idx >= count:
            ack = struct.pack("<BHB", settings.BLE_PROTOCOL_VERSION, seq, 1)
            self._last_ack = ack
            return ack

        entry = self._rx_fragments.setdefault(seq, {"count": count, "parts": {}})
        entry["parts"][idx] = chunk

        if len(entry["parts"]) < count:
            # Waiting for remaining fragments
            return self._last_ack

        # Reassemble complete JSON payload
        self._rx_fragments.pop(seq, None)
        try:
            ordered = b"".join(entry["parts"][i] for i in range(count))
            data = json.loads(ordered.decode("utf-8"))
            if data.get("sequence") != seq:
                raise ValueError("Sequence mismatch")

            if not data.get("navigation_active", False):
                self.state.clear_nav()
            else:
                maneuver = str(data.get("maneuver") or "straight").lower()
                dist_m = data.get("distance_to_turn_m")
                dist_str = "--" if dist_m is None else (
                    f"{float(dist_m) / 1000.0:.1f} km" if float(dist_m) >= 1000 else f"{int(round(float(dist_m)))} m"
                )
                instr = str(data.get("instruction") or maneuver.replace("_", " ").title())
                status = "ARRIVED" if maneuver in ("arrive", "destination", "finish") else "ACTIVE"
                self.state.update_nav(maneuver, dist_str, instr, status)

            self.state.set_ble_status(True)
            ack = struct.pack("<BHB", settings.BLE_PROTOCOL_VERSION, seq, 0)
            self._last_ack = ack
            return ack
        except Exception as err:
            print(f"[BLE NAV] Rejected navigation payload (seq={seq}): {err}")
            ack = struct.pack("<BHB", settings.BLE_PROTOCOL_VERSION, seq, 1)
            self._last_ack = ack
            return ack

    # -----------------------------------------------------------------
    # BlueZ D-Bus GATT Server (Raspberry Pi OS)
    # -----------------------------------------------------------------
    def _run_bluez_gatt_server(self):
        import dbus
        import dbus.exceptions
        import dbus.mainloop.glib
        import dbus.service
        from gi.repository import GLib

        BLUEZ_SERVICE = "org.bluez"
        GATT_MANAGER_IFACE = "org.bluez.GattManager1"
        LE_ADV_MANAGER_IFACE = "org.bluez.LEAdvertisingManager1"
        DBUS_OM_IFACE = "org.freedesktop.DBus.ObjectManager"
        DBUS_PROP_IFACE = "org.freedesktop.DBus.Properties"
        GATT_SERVICE_IFACE = "org.bluez.GattService1"
        GATT_CHRC_IFACE = "org.bluez.GattCharacteristic1"
        LE_ADV_IFACE = "org.bluez.LEAdvertisement1"

        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()

        om = dbus.Interface(bus.get_object(BLUEZ_SERVICE, "/"), DBUS_OM_IFACE)
        objects = om.GetManagedObjects()
        adapter_path = next(
            (path for path, ifaces in objects.items() if GATT_MANAGER_IFACE in ifaces),
            None,
        )
        if not adapter_path:
            raise RuntimeError("No Bluetooth adapter with GattManager1 found")

        adapter_props = dbus.Interface(bus.get_object(BLUEZ_SERVICE, adapter_path), DBUS_PROP_IFACE)
        adapter_props.Set("org.bluez.Adapter1", "Powered", dbus.Boolean(True))

        ble_ref = self

        class InvalidArgsException(dbus.exceptions.DBusException):
            _dbus_error_name = "org.freedesktop.DBus.Error.InvalidArgs"

        class Characteristic(dbus.service.Object):
            def __init__(self, bus, index, uuid, flags, service, kind):
                self.path = service.path + f"/char{index}"
                self.uuid = uuid
                self.flags = flags
                self.service = service
                self.kind = kind
                self.notifying = False
                dbus.service.Object.__init__(self, bus, self.path)

            def get_path(self):
                return dbus.ObjectPath(self.path)

            def get_properties(self):
                return {
                    GATT_CHRC_IFACE: {
                        "Service": self.service.get_path(),
                        "UUID": self.uuid,
                        "Flags": self.flags,
                    }
                }

            @dbus.service.method(DBUS_PROP_IFACE, in_signature="s", out_signature="a{sv}")
            def GetAll(self, interface):
                if interface != GATT_CHRC_IFACE:
                    raise InvalidArgsException()
                return self.get_properties()[GATT_CHRC_IFACE]

            @dbus.service.method(GATT_CHRC_IFACE, in_signature="a{sv}", out_signature="ay")
            def ReadValue(self, options):
                if self.kind == "telemetry":
                    raw = ble_ref.encode_telemetry_packet()
                elif self.kind == "nav_ack":
                    raw = ble_ref._last_ack
                elif self.kind == "protocol_ver":
                    raw = bytes([settings.BLE_PROTOCOL_VERSION])
                else:
                    raw = b""
                return [dbus.Byte(b) for b in raw]

            @dbus.service.method(GATT_CHRC_IFACE, in_signature="aya{sv}")
            def WriteValue(self, value, options):
                if self.kind == "nav_cmd":
                    ack = ble_ref.handle_navigation_fragment(bytes(bytearray(value)))
                    ack_chrc.push_bytes(ack)

            @dbus.service.method(GATT_CHRC_IFACE)
            def StartNotify(self):
                self.notifying = True
                ble_ref.state.set_ble_status(True)

            @dbus.service.method(GATT_CHRC_IFACE)
            def StopNotify(self):
                self.notifying = False

            @dbus.service.signal(DBUS_PROP_IFACE, signature="sa{sv}as")
            def PropertiesChanged(self, interface, changed, invalidated):
                pass

            def push_bytes(self, raw: bytes):
                if not self.notifying:
                    return
                val = dbus.Array([dbus.Byte(b) for b in raw], signature="y")
                self.PropertiesChanged(GATT_CHRC_IFACE, {"Value": val}, [])

        class Service(dbus.service.Object):
            def __init__(self, bus, index, uuid):
                self.path = f"/org/visteon/service{index}"
                self.uuid = uuid
                self.characteristics = []
                dbus.service.Object.__init__(self, bus, self.path)

            def add_characteristic(self, chrc):
                self.characteristics.append(chrc)

            def get_path(self):
                return dbus.ObjectPath(self.path)

            def get_properties(self):
                return {
                    GATT_SERVICE_IFACE: {
                        "UUID": self.uuid,
                        "Primary": True,
                        "Characteristics": dbus.Array([c.get_path() for c in self.characteristics], signature="o"),
                    }
                }

            @dbus.service.method(DBUS_PROP_IFACE, in_signature="s", out_signature="a{sv}")
            def GetAll(self, interface):
                if interface != GATT_SERVICE_IFACE:
                    raise InvalidArgsException()
                return self.get_properties()[GATT_SERVICE_IFACE]

        class Application(dbus.service.Object):
            def __init__(self, bus):
                self.path = "/"
                self.services = []
                dbus.service.Object.__init__(self, bus, self.path)

            def add_service(self, service):
                self.services.append(service)

            def get_path(self):
                return dbus.ObjectPath(self.path)

            @dbus.service.method(DBUS_OM_IFACE, out_signature="a{oa{sa{sv}}}")
            def GetManagedObjects(self):
                resp = {}
                for srv in self.services:
                    resp[srv.get_path()] = srv.get_properties()
                    for ch in srv.characteristics:
                        resp[ch.get_path()] = ch.get_properties()
                return resp

        class Advertisement(dbus.service.Object):
            def __init__(self, bus):
                self.path = "/org/visteon/advertisement0"
                dbus.service.Object.__init__(self, bus, self.path)

            def get_path(self):
                return dbus.ObjectPath(self.path)

            def get_properties(self):
                return {
                    LE_ADV_IFACE: {
                        "Type": "peripheral",
                        "ServiceUUIDs": dbus.Array([settings.BLE_SERVICE_UUID], signature="s"),
                        "LocalName": dbus.String(settings.BLE_DEVICE_NAME),
                        "IncludeTxPower": dbus.Boolean(True),
                    }
                }

            @dbus.service.method(DBUS_PROP_IFACE, in_signature="s", out_signature="a{sv}")
            def GetAll(self, interface):
                if interface != LE_ADV_IFACE:
                    raise InvalidArgsException()
                return self.get_properties()[LE_ADV_IFACE]

            @dbus.service.method(LE_ADV_IFACE)
            def Release(self):
                pass

        app = Application(bus)
        srv = Service(bus, 0, settings.BLE_SERVICE_UUID)

        telemetry_chrc = Characteristic(bus, 0, settings.BLE_CHAR_TELEMETRY_UUID, ["read", "notify"], srv, "telemetry")
        nav_cmd_chrc = Characteristic(bus, 1, settings.BLE_CHAR_NAV_CMD_UUID, ["write"], srv, "nav_cmd")
        ack_chrc = Characteristic(bus, 2, settings.BLE_CHAR_NAV_ACK_UUID, ["read", "notify"], srv, "nav_ack")
        ver_chrc = Characteristic(bus, 3, settings.BLE_CHAR_PROTOCOL_VER_UUID, ["read"], srv, "protocol_ver")

        for ch in (telemetry_chrc, nav_cmd_chrc, ack_chrc, ver_chrc):
            srv.add_characteristic(ch)
        app.add_service(srv)

        gatt_manager = dbus.Interface(bus.get_object(BLUEZ_SERVICE, adapter_path), GATT_MANAGER_IFACE)
        adv_manager = dbus.Interface(bus.get_object(BLUEZ_SERVICE, adapter_path), LE_ADV_MANAGER_IFACE)
        adv = Advertisement(bus)

        gatt_manager.RegisterApplication(
            app.get_path(), {},
            reply_handler=lambda: print("[BLE SERVICE] BlueZ GATT v1 registered (4 characteristics)."),
            error_handler=lambda err: print(f"[BLE SERVICE] GATT registration failed: {err}"),
        )
        adv_manager.RegisterAdvertisement(
            adv.get_path(), {},
            reply_handler=lambda: print(f"[BLE SERVICE] Advertising as '{settings.BLE_DEVICE_NAME}'."),
            error_handler=lambda err: print(f"[BLE SERVICE] Advertisement failed: {err}"),
        )

        def on_props(interface, changed, invalidated, path=None):
            if interface == "org.bluez.Device1" and "Connected" in changed:
                self.state.set_ble_status(bool(changed["Connected"]))

        bus.add_signal_receiver(on_props, dbus_interface=DBUS_PROP_IFACE, signal_name="PropertiesChanged", path_keyword="path")

        def push_telemetry():
            if not self._running:
                if self._mainloop:
                    self._mainloop.quit()
                return False
            telemetry_chrc.push_bytes(self.encode_telemetry_packet())
            return True

        GLib.timeout_add(250, push_telemetry)
        self._mainloop = GLib.MainLoop()
        self._mainloop.run()

    def _simulation_loop(self):
        while self._running:
            time.sleep(1.0)

    def stop(self):
        self._running = False
        if self._mainloop:
            try:
                self._mainloop.quit()
            except Exception:
                pass
        self.state.set_ble_status(False)
        print("[BLE SERVICE] Stopped.")
