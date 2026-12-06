from app.hardware import Calibration, Processor, RawSample
from app.models import DrivingMode


def test_processing_calibration_hysteresis_and_missing_values():
    fixture = Calibration(
        fuel_min=0, fuel_max=1023, battery_ratio=4, battery_offset=0,
        ambient_min=0, ambient_max=100, night_at=20, day_at=60,
        poll_seconds=0.1, debounce_seconds=0.05, smoothing=1,
    )
    processor = Processor(fixture)
    first = processor.update(RawSample(0, 3, 70, False, False), 0)
    assert first.fuel_percent == 0
    assert first.battery_voltage == 12
    assert first.display_theme == "day"
    processor.update(RawSample(512, 3, 40, True, False), 0.1)
    middle = processor.update(RawSample(512, 3, 40, True, True), 0.2)
    assert middle.display_theme == "day"
    assert middle.accelerator_pressed
    assert middle.simulated_speed_kmh > 0
    last = processor.update(RawSample(None, float("nan"), 10, None, True), 0.3)
    assert last.display_theme == "night"
    assert last.driving_mode == DrivingMode.SPORT
    assert last.fuel_percent is None and last.battery_voltage is None
    assert last.simulated_speed_kmh is None
