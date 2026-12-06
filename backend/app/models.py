from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field


class DrivingMode(str, Enum):
    ECO = "eco"
    SPORT = "sport"


class NavigationState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    protocol_version: Literal[1] = 1
    sequence: int = Field(ge=0, le=65535)
    navigation_active: bool = False
    maneuver: Literal["unknown", "continue_straight", "turn_left", "turn_right", "slight_left", "slight_right", "u_turn", "roundabout", "arrive"] = "unknown"
    distance_to_turn_m: int | None = Field(default=None, ge=0, le=1_000_000)
    instruction: str = Field(default="", max_length=160)
    timestamp_ms: int = Field(ge=0)
    nav_eta: str | None = Field(default=None, max_length=16)
    nav_remaining_km: float | None = Field(default=None, ge=0, le=100000)
    route_preview_m: list[Annotated[
        list[Annotated[int, Field(ge=-500, le=500)]], Field(min_length=2, max_length=2)
    ]] | None = Field(
        default=None, min_length=2, max_length=10
    )


class VehicleState(BaseModel):
    protocol_version: Literal[1] = 1
    sequence: int = Field(default=0, ge=0)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    fuel_percent: float | None = Field(default=None, ge=0, le=100)
    battery_voltage: float | None = Field(default=None, ge=0, le=60)
    simulated_speed_kmh: float | None = Field(default=None, ge=0, le=300)
    driving_mode: DrivingMode = DrivingMode.ECO
    accelerator_pressed: bool | None = None
    ambient_light_condition: Literal["bright", "moderate", "dark", "unavailable"] = "unavailable"
    display_theme: Literal["day", "night", "unavailable"] = "unavailable"
    navigation: NavigationState | None = None
    telemetry_source: Literal["sensor", "simulated"] = "sensor"
    ble_connected: bool | None = None
    odo_km: float = 0
    trip_a_km: float = 0
    trip_b_km: float = 0
    trip_a_seconds: float = 0
    trip_b_seconds: float = 0
    active_trip: Literal["A", "B"] = "A"
    average_speed_kmh: float | None = None
    range_km: float | None = None
    economy_km_per_l: float | None = None
    parking_brake: bool | None = None
    parking_warning: bool = False
    gear: str | None = None


class SimulatedSensors(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {
        "fuel_percent": 74, "battery_voltage": 12.6,
        "simulated_speed_kmh": 48, "driving_mode": "eco",
        "accelerator_pressed": False, "ambient_light_condition": "bright",
        "display_theme": "day",
    }})
    fuel_percent: float | None = Field(default=None, ge=0, le=100)
    battery_voltage: float | None = Field(default=None, ge=0, le=60)
    simulated_speed_kmh: float = Field(default=0, ge=0, le=300)
    driving_mode: DrivingMode = DrivingMode.ECO
    accelerator_pressed: bool = False
    instant_km_per_l: float | None = Field(default=None, gt=0, le=100)
    ambient_light_condition: Literal["bright", "moderate", "dark", "unavailable"] = "unavailable"
    display_theme: Literal["day", "night", "unavailable"] = "unavailable"
