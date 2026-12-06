"""
NexCluster - Vehicle Physics & Dynamic Acceleration Engine
Simulates vehicle inertia, throttle response, gear shifts, and RPM curves.
In external_speed_mode (WebSocket backend), preserves backend-supplied speed
and derives realistic RPM, gear, and trip odometer values.
"""

from config import settings
from core.vehicle_state import VehicleState


class PhysicsEngine:
    def __init__(self, state: VehicleState):
        self.state = state
        self._gear_ratios = [
            (0.0, 30.0, 1),
            (30.0, 55.0, 2),
            (55.0, 85.0, 3),
            (85.0, 115.0, 4),
            (115.0, 145.0, 5),
            (145.0, 300.0, 6),
        ]

    def update(self, dt: float):
        """Advance physics by dt seconds."""
        is_sport = (self.state.drive_mode == "SPORT")

        if self.state.external_speed_mode:
            if self.state.is_telemetry_stale():
                return
            current_speed = 0.0 if self.state.speed is None else self.state.speed
            if self.state.speed is not None and current_speed > 0:
                self.state.trip_km += (current_speed / 3600.0) * dt
            self._calculate_rpm_and_gear(current_speed, is_sport)
            if self.state.reported_gear:
                self.state.gear = self.state.reported_gear
                if self.state.gear in ("P", "N") and self.state.accelerator_pressed:
                    self.state.rpm = min(3500, self.state.rpm + 1800)
            return

        max_speed = settings.MAX_SPEED_SPORT if is_sport else settings.MAX_SPEED_ECO
        accel_rate = settings.ACCEL_RATE_SPORT if is_sport else settings.ACCEL_RATE_ECO
        decel_rate = settings.DECEL_RATE_COAST

        current_speed = 0.0 if self.state.speed is None else self.state.speed

        if self.state.accelerator_pressed:
            drag_factor = max(0.15, 1.0 - (current_speed / max_speed) ** 2)
            current_speed += accel_rate * drag_factor * dt
            if current_speed > max_speed:
                current_speed = max_speed
        else:
            if current_speed > 0:
                current_speed -= decel_rate * dt
                if current_speed < 0:
                    current_speed = 0.0

        self.state.speed = current_speed

        if current_speed > 0:
            self.state.trip_km += (current_speed / 3600.0) * dt

        self._calculate_rpm_and_gear(current_speed, is_sport)

    def _calculate_rpm_and_gear(self, speed: float, is_sport: bool):
        if speed <= 0.1:
            self.state.rpm = 850.0
            if not self.state.accelerator_pressed:
                self.state.gear = "P"
            return

        current_gear = 6
        gear_min = 145.0
        gear_max = 260.0
        for low, high, g in self._gear_ratios:
            if low <= speed < high:
                current_gear = g
                gear_min = low
                gear_max = high
                break

        rpm_idle = 1200.0
        rpm_redline = 6800.0 if is_sport else 5400.0

        fraction = (speed - gear_min) / max(1.0, (gear_max - gear_min))
        simulated_rpm = rpm_idle + fraction * (rpm_redline - rpm_idle)

        if self.state.accelerator_pressed:
            simulated_rpm += 350.0

        self.state.rpm = min(7200.0, simulated_rpm)
        self.state.gear = f"S{current_gear}" if is_sport else f"D{current_gear}"
