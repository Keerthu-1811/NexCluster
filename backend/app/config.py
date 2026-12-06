import os
import sys


def vehicle_source() -> str:
    source = os.getenv("VEHICLE_SOURCE")
    if source is None:
        return "simulation" if os.getenv("VISTEON_ENABLE_SIMULATION") == "1" else "unavailable"
    if source not in {"simulation", "hardware"}:
        raise ValueError("VEHICLE_SOURCE must be simulation or hardware")
    return source


def hardware_adapter() -> str:
    if sys.platform != "linux":
        raise RuntimeError("Hardware mode requires Raspberry Pi OS/Linux")
    adapter = os.getenv("VISTEON_HARDWARE_ADAPTER", "")
    if ":" not in adapter:
        raise RuntimeError("Set VISTEON_HARDWARE_ADAPTER=module:factory after configuring the board")
    return adapter
