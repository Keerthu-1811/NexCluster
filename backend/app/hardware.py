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
        self.last = None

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

        def filter_value(value, old):
            return value if value is None or old is None else old + c.smoothing * (value - old)

        self.previous = VehicleState(
            sequence=previous.sequence + 1, updated_at=datetime.now(timezone.utc),
            fuel_percent=filter_value(fuel, previous.fuel_percent),
            battery_voltage=filter_value(battery, previous.battery_voltage),
            simulated_speed_kmh=None if pressed is None else next_speed(previous.simulated_speed_kmh or 0, pressed, mode, elapsed),
            driving_mode=mode, accelerator_pressed=pressed,
            ambient_light_condition=condition, display_theme=theme,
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
            ready.set()
            await asyncio.sleep(adapter.calibration.poll_seconds)
    finally:
        await adapter.close()
