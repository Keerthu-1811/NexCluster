from dataclasses import dataclass
from .models import DrivingMode


@dataclass(frozen=True)
class SpeedConfig:
    eco_acceleration: float = 8.0
    sport_acceleration: float = 14.0
    deceleration: float = 6.0
    maximum_speed: float = 180.0


def next_speed(current: float, accelerator_pressed: bool, mode: DrivingMode, elapsed_seconds: float, config: SpeedConfig = SpeedConfig()) -> float:
    if elapsed_seconds < 0:
        raise ValueError("elapsed_seconds must not be negative")
    acceleration = config.sport_acceleration if mode is DrivingMode.SPORT else config.eco_acceleration
    delta = acceleration * elapsed_seconds if accelerator_pressed else -config.deceleration * elapsed_seconds
    return min(config.maximum_speed, max(0.0, current + delta))
