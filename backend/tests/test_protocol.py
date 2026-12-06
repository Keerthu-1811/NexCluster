from app.models import DrivingMode, VehicleState
from app.protocol import encode_telemetry
from app.speed import next_speed


def test_protocol_matches_dart_vector():
    state = VehicleState(sequence=42, fuel_percent=74, battery_voltage=12.6, simulated_speed_kmh=67, driving_mode=DrivingMode.ECO, accelerator_pressed=True, ambient_light_condition="bright", display_theme="night")
    assert encode_telemetry(state, 0) == bytes([1, 42, 0, 2, 232, 28, 56, 49, 44, 26, 0, 1, 0, 0, 0, 0])


def test_speed_uses_elapsed_time_and_mode():
    assert next_speed(0, True, DrivingMode.ECO, 0.5) == 4
    assert next_speed(0, True, DrivingMode.SPORT, 0.5) == 7
    assert next_speed(2, False, DrivingMode.ECO, 1) == 0
