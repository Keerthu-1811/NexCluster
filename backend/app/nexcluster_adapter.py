"""NexCluster sensor bridge. Only instantiated in hardware mode."""
import asyncio
import logging
import os
import tomllib
from contextlib import ExitStack
from dataclasses import fields
from pathlib import Path

from .hardware import Calibration, RawSample

LOGGER = logging.getLogger(__name__)


class NexClusterAdapter:
    def __init__(self, config, adc_factory, button_factory):
        self.calibration = Calibration(**{field.name: config[field.name] for field in fields(Calibration)})
        self.channels = tuple(config[key] for key in (
            "fuel_adc_channel", "battery_adc_channel", "ldr_adc_channel"
        ))
        if any(type(channel) is not int or not 0 <= channel <= 3 for channel in self.channels):
            raise ValueError("ADS1115 channels must be integers from 0 to 3")
        self._resources = ExitStack()
        self._lock = asyncio.Lock()
        try:
            self.adc = adc_factory(config["adc_bus"], config["adc_address"])
            self._resources.callback(self.adc.close)
            self.buttons = []
            for name in ("accelerator", "mode_button"):
                active_high = config[f"{name}_active_high"]
                if type(active_high) is not bool:
                    raise ValueError(f"{name}_active_high must be a boolean")
                button = button_factory(config[f"{name}_bcm_gpio"], pull_up=not active_high)
                self._resources.callback(button.close)
                self.buttons.append(button)
        except BaseException:
            self._resources.close()
            raise

    def _read(self, getter):
        try:
            return getter()
        except OSError:
            LOGGER.warning("NexCluster sensor read failed", exc_info=True)
            return None

    def _sample_sync(self):
        volts = [self._read(lambda: self.adc.read_voltage(channel)) for channel in self.channels]
        buttons = [self._read(lambda: button.is_pressed) for button in self.buttons]
        return RawSample(*volts, *buttons)

    async def sample(self):
        async with self._lock:
            operation = asyncio.create_task(asyncio.to_thread(self._sample_sync))
            try:
                return await asyncio.shield(operation)
            except asyncio.CancelledError:
                await operation
                raise

    async def close(self):
        async with self._lock:
            await asyncio.to_thread(self._resources.close)


def create_adapter():
    from hal.ads1115 import SMBusADS1115
    from gpiozero import Button

    path = Path(os.environ["VISTEON_HARDWARE_CONFIG"])
    with path.open("rb") as source:
        config = tomllib.load(source)
    if config.get("adc_model") != "ADS1115" or config.get("adc_interface") != "I2C":
        raise ValueError("NexCluster adapter requires adc_model=ADS1115 and adc_interface=I2C")
    return NexClusterAdapter(config, SMBusADS1115, Button)
