import asyncio

from app.nexcluster_adapter import NexClusterAdapter


def test_nexcluster_adapter_returns_independent_readings_and_closes_devices():
    config = {
        "fuel_min": 0, "fuel_max": 3.3, "battery_ratio": 1, "battery_offset": 0,
        "ambient_min": 0, "ambient_max": 3.3, "night_at": 20, "day_at": 60,
        "poll_seconds": 0.1, "debounce_seconds": 0.03, "smoothing": 0.5,
        "adc_bus": 1, "adc_address": 0x48, "fuel_adc_channel": 0,
        "battery_adc_channel": 1, "ldr_adc_channel": 2,
        "accelerator_bcm_gpio": 17, "mode_button_bcm_gpio": 27,
        "accelerator_active_high": False, "mode_button_active_high": True,
    }
    closed = []

    class Adc:
        def __init__(self, bus, address):
            assert (bus, address) == (1, 0x48)

        def read_voltage(self, channel):
            if channel == 1:
                raise OSError("Sensor unavailable")
            return float(channel)

        def close(self):
            closed.append("ADC")

    class Button:
        def __init__(self, pin, pull_up):
            self.pin = pin
            assert pull_up == (pin == 17)
            self.is_pressed = pin == 17

        def close(self):
            closed.append(self.pin)

    async def scenario():
        adapter = NexClusterAdapter(config, Adc, Button)
        sample = await adapter.sample()
        assert sample.fuel == 0 and sample.battery_adc_volts is None
        assert sample.ambient == 2 and sample.accelerator and not sample.mode_button
        await adapter.close()

    asyncio.run(scenario())
    assert closed == [27, 17, "ADC"]


def test_nexcluster_adapter_supports_optional_gpio_buttons():
    config = {
        "fuel_min": 0, "fuel_max": 3.3, "battery_ratio": 1, "battery_offset": 0,
        "ambient_min": 0, "ambient_max": 3.3, "night_at": 20, "day_at": 60,
        "poll_seconds": 0.1, "debounce_seconds": 0.03, "smoothing": 0.5,
        "adc_bus": 1, "adc_address": 0x48, "fuel_adc_channel": 0,
        "battery_adc_channel": 1, "ldr_adc_channel": 2,
        "accelerator_bcm_gpio": 17, "mode_button_bcm_gpio": 27,
        "accelerator_active_high": False, "mode_button_active_high": False,
        "parking_brake_bcm_gpio": 24, "trip_button_bcm_gpio": 23,
        "gear_p_bcm_gpio": 5, "gear_d_bcm_gpio": 19,
    }
    closed = []

    class Adc:
        def __init__(self, bus, address):
            pass

        def read_voltage(self, channel):
            return 1.0

        def close(self):
            closed.append("ADC")

    class Button:
        def __init__(self, pin, pull_up):
            assert pull_up is True
            self.pin = pin
            self.is_pressed = pin in (24, 19)

        def close(self):
            closed.append(self.pin)

    async def scenario():
        adapter = NexClusterAdapter(config, Adc, Button)
        sample = await adapter.sample()
        assert sample.parking_brake is True
        assert sample.trip_button is False
        assert sample.gear_p is False
        assert sample.gear_d is True
        assert sample.gear_r is None and sample.gear_n is None
        await adapter.close()

    asyncio.run(scenario())
    assert closed == [19, 5, 23, 24, 27, 17, "ADC"]
