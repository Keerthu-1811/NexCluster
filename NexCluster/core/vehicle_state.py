"""
NexCluster - Vehicle State Model
Centralized thread-safe data bus for telemetry, hardware inputs, WebSocket snapshots,
BLE GATT state, and UI updates.
"""

from datetime import datetime, timezone
from threading import Lock
import time
from typing import Optional
from PyQt5.QtCore import QObject, pyqtSignal
from config import settings


def _parse_iso_utc(ts_str: Optional[str]) -> Optional[float]:
    """Parse UTC ISO 8601 timestamp into epoch seconds, or return None."""
    if not ts_str or not isinstance(ts_str, str):
        return None
    try:
        normalized = ts_str.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


class VehicleState(QObject):
    mode_changed = pyqtSignal(str)       # "ECO" or "SPORT"
    theme_changed = pyqtSignal(str)      # "DAY" or "NIGHT"
    warning_triggered = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._lock = Lock()

        # Driving Dynamics (None = unavailable from backend)
        self.speed: Optional[float] = 0.0
        self.rpm: float = 850.0
        self.gear: str = "P"                  # "P", "D1"-"D6", "S1"-"S6"
        self.accelerator_pressed: bool = False
        self.drive_mode: str = "ECO"          # "ECO" or "SPORT"

        # Vehicle Health Sensors (None = unavailable)
        self.fuel_level: Optional[float] = 85.0
        self.battery_voltage: Optional[float] = 12.6
        self.ldr_voltage: float = 0.8
        self.ambient_light_pct: int = 24
        self.ambient_condition: str = "dark"  # "bright" | "moderate" | "dark" | "unavailable"
        self.day_night_mode: str = "NIGHT"    # "DAY" or "NIGHT"

        # Integration / Contract v1 Metadata
        self.external_speed_mode: bool = False  # True when driven by WebSocket backend
        self.ws_connected: bool = False
        self.telemetry_source: str = "local"    # "local" | "simulated" | "sensor"
        self.sequence: int = 0
        self.updated_at: str = ""
        self._last_snapshot_mono: float = time.monotonic()
        self._last_updated_epoch: Optional[float] = None

        # Status & Connectivity
        self.turn_signal: str = "NONE"        # "NONE", "LEFT", "RIGHT", "HAZARD"
        self.ble_connected: Optional[bool] = False
        self.protocol_version: int = settings.BLE_PROTOCOL_VERSION

        # Navigation
        self.nav_icon: str = "straight"
        self.nav_distance: str = "--"
        self.nav_road: str = "No Active Route"
        self.nav_route_preview = ()
        self.nav_status: str = "IDLE"         # "IDLE", "ACTIVE", "ARRIVED"
        self.trip_km: float = 18.4
        self.trip_info = {}
        self.center_info_page = 0
        self.reported_gear = None
        self.parking_brake = None
        self.parking_warning = False
        self.nav_eta = None
        self.nav_remaining_km = None

    # -----------------------------------------------------------------
    # Freshness & Derived Helpers
    # -----------------------------------------------------------------
    def is_telemetry_stale(self) -> bool:
        """Per contract: data older than 3s (or WS disconnected) is stale."""
        with self._lock:
            if not self.external_speed_mode:
                return False
            if not self.ws_connected:
                return True
            if self.sequence == 0 and self.speed is None and self.fuel_level is None:
                return True
            age_mono = time.monotonic() - self._last_snapshot_mono
            if age_mono > settings.TELEMETRY_STALE_SECONDS:
                return True
            if self._last_updated_epoch is not None and self.telemetry_source == "sensor":
                if (time.time() - self._last_updated_epoch) > settings.TELEMETRY_STALE_SECONDS:
                    return True
            return False

    def get_vehicle_status(self) -> str:
        with self._lock:
            if self.battery_voltage is not None and self.battery_voltage <= settings.BATTERY_LOW_WARNING:
                return "LOW BATT"
            if self.fuel_level is not None and self.fuel_level <= settings.FUEL_LOW_WARNING:
                return "LOW FUEL"
            if self.speed is not None and self.speed > 0.5:
                return "DRIVING"
            if self.accelerator_pressed:
                return "LAUNCH"
            return "READY"

    # -----------------------------------------------------------------
    # Thread-Safe Local / Hardware Mutators
    # -----------------------------------------------------------------
    def set_accelerator(self, pressed: bool):
        with self._lock:
            self.accelerator_pressed = pressed
            if pressed and self.gear == "P":
                self.gear = "S1" if self.drive_mode == "SPORT" else "D1"

    def toggle_drive_mode(self):
        with self._lock:
            if self.drive_mode == "ECO":
                self.drive_mode = "SPORT"
                if self.gear.startswith("D"):
                    self.gear = "S" + self.gear[1:]
            else:
                self.drive_mode = "ECO"
                if self.gear.startswith("S"):
                    self.gear = "D" + self.gear[1:]
            current_mode = self.drive_mode
        self.mode_changed.emit(current_mode)
        return current_mode

    def update_fuel(self, percent: Optional[float]):
        with self._lock:
            self.fuel_level = None if percent is None else max(0.0, min(100.0, float(percent)))

    def update_battery(self, voltage: Optional[float]):
        with self._lock:
            self.battery_voltage = None if voltage is None else max(0.0, min(20.0, float(voltage)))

    def update_ldr(self, voltage: float):
        theme_to_emit = None
        with self._lock:
            clamped_v = max(0.0, min(3.3, voltage))
            self.ldr_voltage = clamped_v
            self.ambient_light_pct = int(round((clamped_v / 3.3) * 100.0))
            self.ambient_condition = (
                "bright" if self.ambient_light_pct >= 65
                else ("moderate" if self.ambient_light_pct >= 35 else "dark")
            )

            if self.day_night_mode == "NIGHT":
                if clamped_v > (settings.LDR_NIGHT_THRESHOLD_VOLTS + settings.LDR_HYSTERESIS_VOLTS):
                    self.day_night_mode = "DAY"
                    theme_to_emit = "DAY"
            else:
                if clamped_v < settings.LDR_NIGHT_THRESHOLD_VOLTS:
                    self.day_night_mode = "NIGHT"
                    theme_to_emit = "NIGHT"

        if theme_to_emit:
            self.theme_changed.emit(theme_to_emit)

    def set_day_night_mode(self, mode: str):
        mode_u = "DAY" if mode.upper() == "DAY" else "NIGHT"
        with self._lock:
            self.day_night_mode = mode_u
            self.ambient_light_pct = 82 if mode_u == "DAY" else 18
            self.ambient_condition = "bright" if mode_u == "DAY" else "dark"
            self.ldr_voltage = 2.7 if mode_u == "DAY" else 0.6
        self.theme_changed.emit(mode_u)

    def set_turn_signal(self, signal: str):
        with self._lock:
            self.turn_signal = signal

    def update_nav(self, icon: str, distance: str, road: str, status: str = "ACTIVE"):
        with self._lock:
            self.nav_icon = icon
            self.nav_distance = distance
            self.nav_road = road
            self.nav_route_preview = ()
            self.nav_status = status.upper() if status else "ACTIVE"

    def clear_nav(self):
        with self._lock:
            self.nav_icon = "straight"
            self.nav_distance = "--"
            self.nav_road = "No Active Route"
            self.nav_route_preview = ()
            self.nav_status = "IDLE"

    def set_ble_status(self, connected: Optional[bool]):
        with self._lock:
            self.ble_connected = connected

    def set_ws_connected(self, connected: bool):
        with self._lock:
            self.ws_connected = connected
            if not connected and self.external_speed_mode:
                # Reset stale state cleanly on disconnect per contract
                self.sequence = 0

    # -----------------------------------------------------------------
    # Dashboard Integration Contract v1 Snapshot Ingestion
    # -----------------------------------------------------------------
    def apply_ws_snapshot(self, data: dict):
        """Ingests a full JSON snapshot from ws://127.0.0.1:8000/ws/vehicle."""
        mode_to_emit = None
        theme_to_emit = None

        with self._lock:
            self.ws_connected = True
            self._last_snapshot_mono = time.monotonic()
            self.trip_info = {key: data.get(key) for key in (
                "odo_km", "trip_a_km", "trip_b_km", "active_trip", "trip_a_seconds",
                "trip_b_seconds", "average_speed_kmh", "range_km", "economy_km_per_l",
            )}
            self.reported_gear = data.get("gear")
            self.parking_brake = data.get("parking_brake")
            self.parking_warning = data.get("parking_warning") is True

            if "protocol_version" in data and data["protocol_version"] is not None:
                self.protocol_version = int(data["protocol_version"])
            if "sequence" in data and data["sequence"] is not None:
                self.sequence = int(data["sequence"])

            updated_at = data.get("updated_at") or ""
            self.updated_at = updated_at
            self._last_updated_epoch = _parse_iso_utc(updated_at)

            self.telemetry_source = str(data.get("telemetry_source") or "simulated").lower()

            # Nullable telemetry readings (0 is valid, None is unavailable)
            fuel = data.get("fuel_percent")
            self.fuel_level = None if fuel is None else max(0.0, min(100.0, float(fuel)))

            batt = data.get("battery_voltage")
            self.battery_voltage = None if batt is None else max(0.0, min(25.0, float(batt)))

            spd = data.get("simulated_speed_kmh")
            self.speed = None if spd is None else max(0.0, min(260.0, float(spd)))

            # Driving mode ("eco" | "sport")
            raw_mode = str(data.get("driving_mode") or "eco").lower()
            new_mode = "SPORT" if raw_mode == "sport" else "ECO"
            if new_mode != self.drive_mode:
                self.drive_mode = new_mode
                mode_to_emit = new_mode

            accel = data.get("accelerator_pressed")
            self.accelerator_pressed = bool(accel) if accel is not None else False

            # Ambient light & theme
            amb = str(data.get("ambient_light_condition") or "unavailable").lower()
            self.ambient_condition = amb
            if amb == "bright":
                self.ambient_light_pct = 85
            elif amb == "moderate":
                self.ambient_light_pct = 50
            elif amb == "dark":
                self.ambient_light_pct = 15

            raw_theme = str(data.get("display_theme") or "unavailable").lower()
            if raw_theme in ("day", "night"):
                new_theme = raw_theme.upper()
                if new_theme != self.day_night_mode:
                    self.day_night_mode = new_theme
                    theme_to_emit = new_theme

            # BLE connection (True / False / None)
            if "ble_connected" in data:
                ble_val = data["ble_connected"]
                self.ble_connected = None if ble_val is None else bool(ble_val)

            # Navigation guidance (independent of sensor freshness)
            nav = data.get("navigation")
            self.nav_eta = nav.get("nav_eta") if nav and nav.get("navigation_active") else None
            self.nav_remaining_km = nav.get("nav_remaining_km") if nav and nav.get("navigation_active") else None
            if not nav or not nav.get("navigation_active", False):
                self.nav_route_preview = ()
                self.nav_icon = "straight"
                self.nav_distance = "--"
                self.nav_road = "No Active Route"
                self.nav_status = "IDLE"
            else:
                maneuver = str(nav.get("maneuver") or "straight").lower()
                dist_m = nav.get("distance_to_turn_m")
                if dist_m is None:
                    dist_str = "--"
                elif float(dist_m) >= 1000:
                    dist_str = f"{float(dist_m) / 1000.0:.1f} km"
                else:
                    dist_str = f"{int(round(float(dist_m)))} m"
                instruction = str(nav.get("instruction") or maneuver.replace("_", " ").title())
                self.nav_icon = maneuver
                self.nav_distance = dist_str
                self.nav_road = instruction
                preview = nav.get("route_preview_m")
                if isinstance(preview, list) and 2 <= len(preview) <= 10 and all(
                    isinstance(point, list) and len(point) == 2
                    and all(type(value) is int and -500 <= value <= 500 for value in point)
                    for point in preview
                ):
                    self.nav_route_preview = tuple(tuple(point) for point in preview)
                else:
                    self.nav_route_preview = ()
                self.nav_status = "ARRIVED" if maneuver in ("arrive", "destination", "finish") else "ACTIVE"

        if mode_to_emit:
            self.mode_changed.emit(mode_to_emit)
        if theme_to_emit:
            self.theme_changed.emit(theme_to_emit)

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "protocol_version": self.protocol_version,
                "sequence": self.sequence,
                "fuel_level": None if self.fuel_level is None else round(self.fuel_level, 1),
                "battery_voltage": None if self.battery_voltage is None else round(self.battery_voltage, 2),
                "speed": None if self.speed is None else round(self.speed, 1),
                "driving_mode": self.drive_mode,
                "accelerator_pressed": self.accelerator_pressed,
                "ambient_condition": self.ambient_condition,
                "display_theme": self.day_night_mode,
                "telemetry_source": self.telemetry_source,
                "ble_connected": self.ble_connected,
                "nav_status": self.nav_status,
            }
