import asyncio
import math
import time
from datetime import datetime, timezone
from .models import NavigationState, SimulatedSensors, VehicleState
from .speed import next_speed
from .trips import TripMeters


class VehicleStateStore:
    def __init__(self, *, navigation_timeout: float = 15, clock=time.monotonic,
                 trip_path=None, tank_liters=None, economy=None) -> None:
        self._clock = clock
        self._navigation_timeout = navigation_timeout
        self._navigation_deadline = 0.0
        self._state = VehicleState()
        self._simulated: SimulatedSensors | None = None
        self._simulation_sequence = 0
        self._keyboard_tick = None
        self._accelerator_until = 0.0
        self._trip_tick = clock()
        self._last_save = self._trip_tick
        self.trips = TripMeters(trip_path)
        self._tank_liters = tank_liters
        self._economy = economy
        if any(not math.isfinite(value) or value <= 0 for value in (tank_liters, economy) if value is not None):
            raise ValueError("Tank size and fuel economy must be finite positive numbers")
        self._parking = False
        self._selector = None
        self._shift_warning_until = 0.0
        self._lock = asyncio.Lock()
        self._subscribers: set[asyncio.Queue[VehicleState]] = set()

    async def snapshot(self) -> VehicleState:
        async with self._lock:
            return self._snapshot()

    def _snapshot(self) -> VehicleState:
        state = self._state
        if self._simulated is None:
            updates = {}
        else:
            updates = {
                **self._simulated.model_dump(exclude={"instant_km_per_l"}),
                "sequence": self._simulation_sequence,
                "telemetry_source": "simulated",
                "updated_at": datetime.now(timezone.utc),
                "parking_brake": self._parking,
                "parking_warning": self._parking and (
                    self._simulated.accelerator_pressed or self._clock() < self._shift_warning_until
                ),
                "gear": self._display_gear(),
            }
        fuel = updates.get("fuel_percent", state.fuel_percent)
        range_km = None
        if fuel is not None and self._tank_liters is not None and self._economy is not None:
            range_km = fuel / 100 * self._tank_liters * self._economy
        return state.model_copy(deep=True, update={
            **updates, **self.trips.values(),
            "range_km": range_km, "economy_km_per_l": self._economy,
        })

    def _display_gear(self):
        sensors = self._simulated
        if self._selector in ("P", "R", "N"):
            return self._selector
        if self._selector is None and sensors.simulated_speed_kmh <= 0.1:
            return "P"
        speed = sensors.simulated_speed_kmh
        gear = 1 + sum(speed >= threshold for threshold in (30, 55, 85, 115, 145))
        return f"{'S' if sensors.driving_mode == 'sport' else 'D'}{gear}"

    async def advance_trip_meters(self) -> None:
        async with self._lock:
            now = self._clock()
            elapsed = min(now - self._trip_tick, 1.0)
            self._trip_tick = now
            if self._simulated is not None:
                self.trips.step(self._simulated.simulated_speed_kmh, elapsed)
            elif time.time() - self._state.updated_at.timestamp() <= 3:
                self.trips.step(self._state.simulated_speed_kmh, elapsed)
            if self.trips.dirty and now - self._last_save >= 15:
                self.trips.save()
                self._last_save = now

    async def trip_key(self, action: str) -> None:
        async with self._lock:
            if action == "next":
                self.trips.select_next()
            else:
                self.trips.reset()
            self.trips.save()
            self._publish()

    def _publish(self) -> None:
        for queue in self._subscribers:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(self._snapshot())

    async def set_simulation(self, sensors: SimulatedSensors | None) -> VehicleState:
        async with self._lock:
            self._simulated = sensors
            self._parking = False
            self._selector = None
            self._shift_warning_until = 0
            if sensors is not None and sensors.instant_km_per_l is not None:
                instant = max(2, min(40, sensors.instant_km_per_l))
                self._economy = instant if self._economy is None else 0.95 * self._economy + 0.05 * instant
            self._keyboard_tick = None
            self._accelerator_until = 0.0
            self._simulation_sequence += 1
            self._publish()
            return self._snapshot()

    async def simulator_key(self, action: str) -> None:
        async with self._lock:
            now = self._clock()
            sensors = self._simulated or SimulatedSensors()
            changes = {}
            if action in ("fuel_up", "fuel_down"):
                delta = 5 if action == "fuel_up" else -5
                changes["fuel_percent"] = max(0, min(100, (sensors.fuel_percent or 0) + delta))
            elif action == "battery":
                changes["battery_voltage"] = 11.2 if (sensors.battery_voltage or 0) > 12 else 13.2
            elif action == "mode":
                changes["driving_mode"] = "sport" if sensors.driving_mode == "eco" else "eco"
            elif action == "theme":
                night = sensors.display_theme == "day"
                changes.update(display_theme="night" if night else "day",
                               ambient_light_condition="dark" if night else "bright")
            elif action == "parking_brake":
                self._parking = not self._parking
                self._shift_warning_until = 0
            elif action.startswith("gear_"):
                target = {"gear_p": "P", "gear_r": "R", "gear_n": "N", "gear_d": "D"}[action]
                if self._parking and target in ("D", "R"):
                    self._shift_warning_until = now + 3
                elif sensors.simulated_speed_kmh <= 0.1 or target in ("N", self._selector):
                    self._selector = target
            elif action in ("accelerate", "release"):
                self._accelerator_until = now + 0.75 if action == "accelerate" else 0.0
                if self._keyboard_tick is None:
                    self._keyboard_tick = now
                changes["accelerator_pressed"] = action == "accelerate"
            elif action == "navigation":
                current = self._state.navigation
                maneuver = {"continue_straight": "turn_right", "turn_right": "turn_left",
                            "turn_left": "u_turn", "u_turn": "arrive"}.get(
                    current.maneuver if current else "", "continue_straight"
                )
                self._state = self._state.model_copy(update={"navigation": NavigationState(
                    sequence=(self._simulation_sequence + 1) & 0xFFFF,
                    navigation_active=True, maneuver=maneuver,
                    distance_to_turn_m=0 if maneuver == "arrive" else 180,
                    instruction=f"Test: {maneuver.replace('_', ' ')}",
                    timestamp_ms=int(time.time() * 1000),
                )})
                self._navigation_deadline = now + self._navigation_timeout
            self._simulated = SimulatedSensors.model_validate({**sensors.model_dump(), **changes})
            self._simulation_sequence += 1
            self._publish()

    async def advance_keyboard_simulation(self) -> None:
        async with self._lock:
            if self._keyboard_tick is None or self._simulated is None:
                return
            now = self._clock()
            pressed = now < self._accelerator_until
            sensors = self._simulated
            drive_requested = pressed and not self._parking and self._selector not in ("P", "N")
            speed = next_speed(sensors.simulated_speed_kmh, drive_requested, sensors.driving_mode,
                               min(now - self._keyboard_tick, 0.5))
            if self._selector == "R":
                speed = min(20.0, speed)
            self._keyboard_tick = now if pressed or speed else None
            if speed != sensors.simulated_speed_kmh or pressed != sensors.accelerator_pressed:
                self._simulated = sensors.model_copy(update={
                    "simulated_speed_kmh": speed, "accelerator_pressed": pressed,
                })
                self._simulation_sequence += 1
                self._publish()

    async def replace(self, state: VehicleState) -> None:
        async with self._lock:
            self._state = state.model_copy(update={
                "navigation": self._state.navigation,
                "ble_connected": self._state.ble_connected,
            })
            self._publish()

    async def set_ble_connected(self, connected: bool | None) -> None:
        async with self._lock:
            if connected != self._state.ble_connected:
                self._state = self._state.model_copy(update={"ble_connected": connected})
                self._publish()

    async def set_navigation(self, guidance: NavigationState) -> None:
        async with self._lock:
            state = self._state.model_copy(update={"navigation": guidance if guidance.navigation_active else None})
            self._state = state
            self._navigation_deadline = self._clock() + self._navigation_timeout
            self._publish()

    async def expire_navigation(self) -> None:
        async with self._lock:
            if self._state.navigation is not None and self._clock() >= self._navigation_deadline:
                self._state = self._state.model_copy(update={"navigation": None})
                self._publish()

    def subscribe(self) -> asyncio.Queue[VehicleState]:
        queue: asyncio.Queue[VehicleState] = asyncio.Queue(maxsize=1)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[VehicleState]) -> None:
        self._subscribers.discard(queue)
