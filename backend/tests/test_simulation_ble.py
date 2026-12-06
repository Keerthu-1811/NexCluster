import importlib
import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient


def test_simulation_can_start_ble_without_a_hardware_adapter(monkeypatch):
    from app import main

    started = []

    async def peripheral(store, ready, *, allow_simulation):
        started.append((store, allow_simulation))
        ready.set()

    try:
        with monkeypatch.context() as env:
            env.setenv("VEHICLE_SOURCE", "simulation")
            env.setenv("VISTEON_SIMULATION_BLE", "1")
            env.setitem(sys.modules, "app.bluez", SimpleNamespace(peripheral=peripheral))
            app = importlib.reload(main).app
            with TestClient(app) as client:
                assert client.get("/health").json() == {"status": "ok"}
                assert started == [(main.store, True)]
                assert client.put("/api/v1/dev/vehicle/state", json={"fuel_percent": 74}).status_code == 200
    finally:
        importlib.reload(main)
