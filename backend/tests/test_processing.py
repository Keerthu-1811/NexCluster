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


def test_processing_parking_brake_gear_selector_and_trip_button():
    fixture = Calibration(
        fuel_min=0, fuel_max=100, battery_ratio=1, battery_offset=0,
        ambient_min=0, ambient_max=100, night_at=20, day_at=60,
        poll_seconds=0.1, debounce_seconds=0.05, smoothing=1,
    )
    processor = Processor(fixture)
    # Initial state with buttons unpressed
    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=True, gear_r=False, gear_n=False, gear_d=False), 0.0)
    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=True, gear_r=False, gear_n=False, gear_d=False), 0.1)

    # Press parking brake push button -> toggles ON; press accelerator -> speed stays 0 with warning
    processor.update(RawSample(50, 12, 80, True, False, parking_brake=True, trip_button=False, gear_p=True, gear_r=False, gear_n=False, gear_d=False), 0.2)
    guarded = processor.update(RawSample(50, 12, 80, True, False, parking_brake=True, trip_button=False, gear_p=True, gear_r=False, gear_n=False, gear_d=False), 0.3)
    assert guarded.parking_brake is True
    assert guarded.parking_warning is True
    assert guarded.gear == "P"
    assert guarded.simulated_speed_kmh == 0

    # Release parking brake button (stays ON), then press again to toggle OFF, and press D
    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 0.4)
    still_on = processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 0.5)
    assert still_on.parking_brake is True

    processor.update(RawSample(50, 12, 80, True, False, parking_brake=True, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=True), 0.6)
    driving = processor.update(RawSample(50, 12, 80, True, False, parking_brake=True, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=True), 0.7)
    assert driving.parking_brake is False
    assert driving.parking_warning is False
    assert driving.gear == "D1"
    assert driving.simulated_speed_kmh > 0

    # Short-press release on trip_button triggers "next"
    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 0.8)
    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=False, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 0.9)
    assert processor.pending_trip_action == "next"

    # Mode push button: press toggles ECO -> SPORT, release keeps SPORT
    processor.update(RawSample(50, 12, 80, False, True, parking_brake=False, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 1.0)
    sport = processor.update(RawSample(50, 12, 80, False, True, parking_brake=False, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 1.1)
    assert sport.driving_mode == DrivingMode.SPORT
    assert processor.pending_trip_action is None

    processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 2.5)
    still_sport = processor.update(RawSample(50, 12, 80, False, False, parking_brake=False, trip_button=True, gear_p=False, gear_r=False, gear_n=False, gear_d=False), 2.7)
    assert still_sport.driving_mode == DrivingMode.SPORT
    assert processor.pending_trip_action == "reset"


def test_ambiguous_gear_inputs_do_not_request_acceleration():
    processor = Processor(Calibration(
        fuel_min=0, fuel_max=100, battery_ratio=1, battery_offset=0,
        ambient_min=0, ambient_max=100, night_at=20, day_at=60,
        poll_seconds=0.1, debounce_seconds=0, smoothing=1,
    ))
    drive = RawSample(50, 12, 80, True, False, gear_p=False, gear_d=True)
    processor.update(drive, 0.0)
    moving = processor.update(drive, 0.1)
    assert moving.simulated_speed_kmh > 0

    conflicting = RawSample(50, 12, 80, True, False, gear_p=True, gear_d=True)
    guarded = processor.update(conflicting, 0.2)
    assert guarded.gear == moving.gear
    assert guarded.simulated_speed_kmh < moving.simulated_speed_kmh
