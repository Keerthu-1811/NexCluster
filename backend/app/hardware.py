"""Board adapter supplies raw ADC readings and normalized button levels."""
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import import_module
from math import isfinite
from time import monotonic
from typing import Protocol

from .models import DrivingMode, VehicleState
from .speed import next_speed
from .state import VehicleStateStore


@dataclass(frozen=True)
class RawSample:
    fuel: float | None
    battery_adc_volts: float | None
    ambient: float | None
    accelerator: bool | None
    mode_button: bool | None
    parking_brake: bool | None = None
    trip_button: bool | None = None
    gear_p: bool | None = None
    gear_r: bool | None = None
    gear_n: bool | None = None
    gear_d: bool | None = None


@dataclass(frozen=True)
class Calibration:
    fuel_min: float
    fuel_max: float
    battery_ratio: float
    battery_offset: float
    ambient_min: float
    ambient_max: float
    night_at: float
    day_at: float
    poll_seconds: float
    debounce_seconds: float
    smoothing: float

    def __post_init__(self):
        if (not all(isfinite(value) for value in vars(self).values()) or
                self.fuel_max <= self.fuel_min or self.ambient_max <= self.ambient_min or
                self.battery_ratio <= 0 or not 0 <= self.night_at < self.day_at <= 100 or
                self.poll_seconds <= 0 or self.debounce_seconds < 0 or not 0 < self.smoothing <= 1):
            raise ValueError("Invalid vehicle calibration or timing")


class SensorAdapter(Protocol):
    calibration: Calibration

    async def sample(self) -> RawSample: ...
    async def close(self) -> None: ...


def percent(value, low, high):
    if value is None or not isfinite(value):
        return None
    return max(0.0, min(100.0, 100 * (value - low) / (high - low)))


class Debounce:
    def __init__(self):
        self.value = None
        self.pending = None
        self.since = 0.0

    def update(self, value, now, delay):
        if value != self.pending:
            self.pending, self.since = value, now
        if value is None or now - self.since >= delay:
            self.value = value
        return self.value


class Processor:
    def __init__(self, config: Calibration):
        self.config = config
        self.previous = VehicleState()
        self.accelerator = Debounce()
        self.mode_button = Debounce()
        self.parking_brake = Debounce()
        self.trip_button = Debounce()
        self.gear_debouncers = {key: Debounce() for key in ("P", "R", "N", "D")}
        self.last = None
        self._selector: str | None = None
        self._has_gear_hardware = False
        self._shift_warning_until = 0.0
        self._parking_state: bool | None = None
        self._trip_pressed_at: float | None = None
        self._trip_long_fired = False
        self.pending_trip_action: str | None = None

    def _update_gear_selector(self, raw: RawSample, now: float, speed: float | None, parking: bool | None) -> tuple[str | None, bool]:
        c = self.config
        gear_inputs = {"P": raw.gear_p, "R": raw.gear_r, "N": raw.gear_n, "D": raw.gear_d}
        self._has_gear_hardware |= any(val is not None for val in gear_inputs.values())
        active = [
            key for key, val in gear_inputs.items()
            if self.gear_debouncers[key].update(val, now, c.debounce_seconds) is True
        ]
        target = active[0] if len(active) == 1 else None

        if target is not None and target != self._selector:
            if parking is True and target in ("D", "R"):
                self._shift_warning_until = now + 3.0
            elif (speed or 0.0) <= 0.1 or target == "N":
                self._selector = target

        return self._selector, target is not None and target == self._selector

    def _display_gear(self, speed: float | None, mode: DrivingMode, has_gear_hardware: bool) -> str | None:
        if not has_gear_hardware and self._selector is None:
            return None
        if self._selector in ("P", "R", "N"):
            return self._selector
        current_speed = speed or 0.0
        if self._selector is None:
            return "P"
        gear = 1 + sum(current_speed >= threshold for threshold in (30, 55, 85, 115, 145))
        return f"{'S' if mode == DrivingMode.SPORT else 'D'}{gear}"

    def _update_trip_button(self, raw_trip: bool | None, now: float) -> str | None:
        pressed = self.trip_button.update(raw_trip, now, self.config.debounce_seconds)
        if pressed is True:
            if self._trip_pressed_at is None:
                self._trip_pressed_at = now
                self._trip_long_fired = False
                return None
            if not self._trip_long_fired and now - self._trip_pressed_at >= 1.5:
                self._trip_long_fired = True
                return "reset"
            return None
        if pressed is False and self._trip_pressed_at is not None:
            action = None if self._trip_long_fired else "next"
            self._trip_pressed_at = None
            self._trip_long_fired = False
            return action
        return None

    def update(self, raw: RawSample, now: float) -> VehicleState:
        c, previous = self.config, self.previous
        elapsed = 0 if self.last is None else min(now - self.last, 2 * c.poll_seconds)
        self.last = now
        fuel = percent(raw.fuel, c.fuel_min, c.fuel_max)
        battery = None if raw.battery_adc_volts is None else raw.battery_adc_volts * c.battery_ratio + c.battery_offset
        if battery is not None and not 0 <= battery <= 60:
            battery = None
        light = percent(raw.ambient, c.ambient_min, c.ambient_max)
        theme = previous.display_theme
        condition = "unavailable"
        if light is None:
            theme = "unavailable"
        elif light <= c.night_at:
            theme, condition = "night", "dark"
        elif light >= c.day_at:
            theme, condition = "day", "bright"
        else:
            condition = "moderate"
        old_button = self.mode_button.value
        new_button = self.mode_button.update(raw.mode_button, now, c.debounce_seconds)
        mode = previous.driving_mode
        if old_button is False and new_button is True:
            mode = DrivingMode.SPORT if mode == DrivingMode.ECO else DrivingMode.ECO
        pressed = self.accelerator.update(raw.accelerator, now, c.debounce_seconds)
        old_parking = self.parking_brake.value
        new_parking = self.parking_brake.update(raw.parking_brake, now, c.debounce_seconds)
        if new_parking is None:
            parking = None
        else:
            if self._parking_state is None:
                self._parking_state = False
            if old_parking is False and new_parking is True:
                self._parking_state = not self._parking_state
            parking = self._parking_state
        selector, selector_confirmed = self._update_gear_selector(raw, now, previous.simulated_speed_kmh, parking)
        drive_requested = bool(pressed) and not parking and (
            not self._has_gear_hardware or (selector_confirmed and selector in ("D", "R"))
        )
        speed = None if pressed is None else next_speed(previous.simulated_speed_kmh or 0, drive_requested, mode, elapsed)
        if speed is not None and selector == "R":
            speed = min(20.0, speed)
        self.pending_trip_action = self._update_trip_button(raw.trip_button, now)

        def filter_value(value, old):
            return value if value is None or old is None else old + c.smoothing * (value - old)

        self.previous = VehicleState(
            sequence=previous.sequence + 1, updated_at=datetime.now(timezone.utc),
            fuel_percent=filter_value(fuel, previous.fuel_percent),
            battery_voltage=filter_value(battery, previous.battery_voltage),
            simulated_speed_kmh=speed,
            driving_mode=mode, accelerator_pressed=pressed,
            ambient_light_condition=condition, display_theme=theme,
            parking_brake=parking,
            parking_warning=bool(parking) and (bool(pressed) or now < self._shift_warning_until),
            gear=self._display_gear(speed, mode, self._has_gear_hardware),
        )
        return self.previous


async def hardware_loop(store: VehicleStateStore, adapter_spec: str, ready):
    module, factory = adapter_spec.split(":", 1)
    adapter: SensorAdapter = getattr(import_module(module), factory)()
    try:
        processor = Processor(adapter.calibration)
        while True:
            try:
                readings = await adapter.sample()
            except OSError:
                logging.getLogger(__name__).exception("Hardware sample unavailable")
                readings = RawSample(None, None, None, None, None)
            await store.replace(processor.update(readings, monotonic()))
            if processor.pending_trip_action is not None:
                await store.trip_key(processor.pending_trip_action)
            ready.set()
            await asyncio.sleep(adapter.calibration.poll_seconds)
    finally:
        await adapter.close()
