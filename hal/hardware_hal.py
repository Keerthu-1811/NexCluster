"""
NexCluster - Physical Hardware Abstraction Layer
Interfaces with ADS1115 ADC (I2C) and Raspberry Pi GPIO for buttons.
Supports both Adafruit CircuitPython ADS1x15 and native python3-smbus I2C fallback.
Includes exponential moving average (EMA) signal filtering to prevent sensor jitter.
"""

import time
import threading
from hal.base_hal import BaseHAL
from core.vehicle_state import VehicleState
from config import settings


class _SMBusADS1115:
    """Lightweight pure-Python ADS1115 driver over standard Linux smbus/smbus2."""

    def __init__(self, bus_num: int, address: int):
        try:
            import smbus2 as smbus
        except ImportError:
            import smbus
        self.bus = smbus.SMBus(bus_num)
        self.address = address

    def read_voltage(self, channel: int) -> float:
        # Single-shot, +/-4.096V PGA (001), 128 SPS, comparator disabled
        config = 0x8000 | ((0x04 + channel) << 12) | 0x0200 | 0x0100 | 0x0080 | 0x0003
        self.bus.write_i2c_block_data(self.address, 0x01, [(config >> 8) & 0xFF, config & 0xFF])
        time.sleep(0.01)
        data = self.bus.read_i2c_block_data(self.address, 0x00, 2)
        raw = (data[0] << 8) | data[1]
        if raw > 0x7FFF:
            raw -= 0x10000
        return raw * (4.096 / 32768.0)


class HardwareHAL(BaseHAL):
    def __init__(self, state: VehicleState):
        super().__init__(state)
        self._thread = None

        # Exponential Moving Average (EMA) filter states (alpha = 0.25)
        self.alpha = 0.25
        self.filtered_fuel = 80.0
        self.filtered_battery = 12.6
        self.filtered_ldr = 0.8

        # Hardware drivers
        self._adc_mode = None  # "adafruit" | "smbus" | None
        self.ads = None
        self.smbus_adc = None
        self.btn_accel = None
        self.btn_mode = None

    def start(self):
        self._running = True
        self._init_hardware()
        self._thread = threading.Thread(target=self._sensor_poll_loop, daemon=True)
        self._thread.start()
        print("[HARDWARE HAL] Active: ADS1115 and GPIO listening.")

    def _init_hardware(self):
        # 1. Initialize GPIO Buttons via gpiozero
        try:
            from gpiozero import Button
            self.btn_accel = Button(settings.ACCELERATOR_BUTTON_PIN, pull_up=True, bounce_time=0.05)
            self.btn_mode = Button(settings.DRIVE_MODE_BUTTON_PIN, pull_up=True, bounce_time=0.1)

            self.btn_accel.when_pressed = lambda: self.state.set_accelerator(True)
            self.btn_accel.when_released = lambda: self.state.set_accelerator(False)
            self.btn_mode.when_pressed = lambda: self.state.toggle_drive_mode()
            print(
                f"[HARDWARE HAL] GPIO Buttons ready (Accel=GPIO{settings.ACCELERATOR_BUTTON_PIN}, "
                f"Mode=GPIO{settings.DRIVE_MODE_BUTTON_PIN})."
            )
        except Exception as e:
            print(f"[HARDWARE HAL] Warning: Could not initialize GPIO buttons: {e}")

        # 2. Initialize ADS1115 I2C ADC (Adafruit first, then native smbus fallback)
        try:
            import board
            import busio
            import adafruit_ads1x15.ads1115 as ADS
            from adafruit_ads1x15.analog_in import AnalogIn

            i2c = busio.I2C(board.SCL, board.SDA)
            self.ads = ADS.ADS1115(i2c, address=settings.ADS1115_I2C_ADDRESS)
            self.ads.gain = settings.ADS1115_GAIN

            channels = [ADS.P0, ADS.P1, ADS.P2, ADS.P3]
            self.chan_fuel = AnalogIn(self.ads, channels[settings.ADC_CHANNEL_FUEL])
            self.chan_batt = AnalogIn(self.ads, channels[settings.ADC_CHANNEL_BATTERY])
            self.chan_ldr = AnalogIn(self.ads, channels[settings.ADC_CHANNEL_LDR])
            self._adc_mode = "adafruit"
            print(f"[HARDWARE HAL] ADS1115 initialized via adafruit_ads1x15 (0x{settings.ADS1115_I2C_ADDRESS:02X}).")
        except Exception as e_ada:
            try:
                self.smbus_adc = _SMBusADS1115(settings.I2C_BUS, settings.ADS1115_I2C_ADDRESS)
                # Quick probe read on fuel channel to confirm chip responds
                _ = self.smbus_adc.read_voltage(settings.ADC_CHANNEL_FUEL)
                self._adc_mode = "smbus"
                print(f"[HARDWARE HAL] ADS1115 initialized via native smbus I2C (0x{settings.ADS1115_I2C_ADDRESS:02X}).")
            except Exception as e_smb:
                self._adc_mode = None
                print(f"[HARDWARE HAL] Warning: ADS1115 not detected (ada={e_ada}; smbus={e_smb}).")

    def _read_channels(self):
        if self._adc_mode == "adafruit":
            return (
                self.chan_fuel.voltage,
                self.chan_batt.voltage,
                self.chan_ldr.voltage,
            )
        if self._adc_mode == "smbus":
            return (
                self.smbus_adc.read_voltage(settings.ADC_CHANNEL_FUEL),
                self.smbus_adc.read_voltage(settings.ADC_CHANNEL_BATTERY),
                self.smbus_adc.read_voltage(settings.ADC_CHANNEL_LDR),
            )
        return None

    def _sensor_poll_loop(self):
        """Polls ADC at ~20 Hz and applies EMA noise filtering."""
        while self._running:
            if self._adc_mode:
                try:
                    readings = self._read_channels()
                    if readings is not None:
                        raw_v_fuel, raw_v_batt, raw_v_ldr = readings

                        # 1. Fuel Sensor (A0) - 0.0V to 3.3V mapped to 0-100%
                        v_fuel = max(0.0, min(3.3, raw_v_fuel))
                        raw_fuel_pct = (v_fuel / 3.3) * 100.0
                        self.filtered_fuel = (self.alpha * raw_fuel_pct) + ((1.0 - self.alpha) * self.filtered_fuel)
                        self.state.update_fuel(self.filtered_fuel)

                        # 2. Battery Voltage (A1) - Scaled 0.0V - 3.3V to 10.0V - 15.0V
                        v_batt = max(0.0, min(3.3, raw_v_batt))
                        v_range = settings.BATTERY_MAX_VOLTAGE - settings.BATTERY_MIN_VOLTAGE
                        raw_batt_v = settings.BATTERY_MIN_VOLTAGE + (v_batt / 3.3) * v_range
                        self.filtered_battery = (self.alpha * raw_batt_v) + ((1.0 - self.alpha) * self.filtered_battery)
                        self.state.update_battery(self.filtered_battery)

                        # 3. LDR Sensor (A2) - Voltage reading with Day/Night hysteresis
                        v_ldr = max(0.0, min(3.3, raw_v_ldr))
                        self.filtered_ldr = (self.alpha * v_ldr) + ((1.0 - self.alpha) * self.filtered_ldr)
                        self.state.update_ldr(self.filtered_ldr)

                except Exception as err:
                    print(f"[HARDWARE HAL] ADC read exception: {err}")

            time.sleep(0.05)

    def stop(self):
        self._running = False
        if self.btn_accel:
            self.btn_accel.close()
        if self.btn_mode:
            self.btn_mode.close()
        print("[HARDWARE HAL] Resources released.")
