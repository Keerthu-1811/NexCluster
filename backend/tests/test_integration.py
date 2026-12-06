import asyncio
import json
import struct
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.config import vehicle_source
from app.models import NavigationState, VehicleState
from app.protocol import NavigationDecoder, encode_ack, encode_telemetry
from app.state import VehicleStateStore


def test_simulation_websocket_and_http(monkeypatch):
    import importlib
    from app import main

    try:
        with monkeypatch.context() as env:
            env.setenv("VEHICLE_SOURCE", "simulation")
            app = importlib.reload(main).app
            with TestClient(app) as client, client.websocket_connect("/ws/vehicle") as socket:
                assert socket.receive_json()["fuel_percent"] is None
                response = client.put("/api/v1/dev/vehicle/state", json={"fuel_percent": 0})
                assert response.status_code == 200
                update = socket.receive_json()
                assert update["fuel_percent"] == 0
                assert update["telemetry_source"] == "simulated"
                assert client.get("/api/v1/vehicle/state").json()["fuel_percent"] == 0
                assert client.put("/api/v1/dev/vehicle/state", json={"fuel_percent": 101}).status_code == 422

                guidance = {"sequence": 7, "navigation_active": True, "timestamp_ms": 0}
                assert client.post("/api/v1/navigation/state", json=guidance).json() == {"sequence": 7}
                assert socket.receive_json()["navigation"]["sequence"] == 7
                client.post("/api/v1/navigation/state", json={**guidance, "navigation_active": False})
                assert socket.receive_json()["navigation"] is None
                client.delete("/api/v1/dev/vehicle/state")
                assert socket.receive_json()["fuel_percent"] is None
    finally:
        importlib.reload(main)


def test_navigation_expiry_uses_backend_clock():
    async def scenario():
        now = [10.0]
        store = VehicleStateStore(clock=lambda: now[0])
        await store.set_navigation(NavigationState(sequence=2, navigation_active=True, timestamp_ms=0))
        await store.replace(VehicleState(sequence=10))
        assert (await store.snapshot()).navigation.sequence == 2
        now[0] = 26
        await store.expire_navigation()
        assert (await store.snapshot()).navigation is None

    asyncio.run(scenario())


def test_route_preview_survives_stationary_heartbeats_and_expires_after_they_stop():
    async def scenario():
        now = [0.0]
        store = VehicleStateStore(clock=lambda: now[0])
        route = [[0, 0], [0, 150], [50, 150]]
        for sequence, tick in enumerate(range(0, 25, 4)):
            now[0] = tick
            await store.expire_navigation()
            if sequence:
                assert (await store.snapshot()).navigation.route_preview_m == route
            await store.set_navigation(NavigationState(
                sequence=sequence, navigation_active=True, timestamp_ms=0,
                route_preview_m=route,
            ))
        now[0] += 16
        await store.expire_navigation()
        assert (await store.snapshot()).navigation is None

    asyncio.run(scenario())


def test_configuration_and_model_validation(monkeypatch):
    monkeypatch.setenv("VISTEON_ENABLE_SIMULATION", "1")
    monkeypatch.setenv("VEHICLE_SOURCE", "hardware")
    assert vehicle_source() == "hardware"
    monkeypatch.setenv("VEHICLE_SOURCE", "typo")
    with pytest.raises(ValueError):
        vehicle_source()
    with pytest.raises(ValidationError):
        VehicleState(fuel_percent=-1)


def test_hardware_mode_has_no_simulation_routes(monkeypatch):
    import importlib
    from app import main

    try:
        with monkeypatch.context() as env:
            env.setenv("VEHICLE_SOURCE", "hardware")
            env.setenv("VISTEON_ENABLE_SIMULATION", "1")
            app = importlib.reload(main).app
            client = TestClient(app)
            assert client.put("/api/v1/dev/vehicle/state", json={}).status_code == 404
            assert client.post("/api/v1/navigation/state", json={
                "sequence": 1, "timestamp_ms": 0,
            }).status_code == 403
    finally:
        importlib.reload(main)


def test_shared_vectors():
    root = Path(__file__).resolve().parents[2]
    vectors = json.loads((root / "protocol" / "vectors.json").read_text())
    for vector in vectors["telemetry"]:
        assert encode_telemetry(VehicleState(**vector["input"]), 0).hex() == vector["hex"]
    decoder = NavigationDecoder()
    for packet in vectors["navigation"]["fragments"]:
        result = decoder.feed(bytes.fromhex(packet), now=0)
    assert result.model_dump(exclude={"route_preview_m", "nav_eta", "nav_remaining_km"}) == vectors["navigation"]["body"]
    assert encode_ack(result.sequence).hex() == vectors["navigation"]["ack"]
    with pytest.raises(ValueError):
        decoder.feed(bytes.fromhex(vectors["navigation"]["fragments"][1]), now=0)
    body = {**vectors["navigation"]["body"], "route_preview_m": [[0, 0], [0, 180], [-90, 180]]}
    encoded = json.dumps(body, separators=(",", ":")).encode()
    chunks = [encoded[i:i + 15] for i in range(0, len(encoded), 15)]
    for index, chunk in enumerate(chunks):
        result = decoder.feed(struct.pack("<BHBB", 1, body["sequence"], index, len(chunks)) + chunk, now=1)
    assert result.model_dump(exclude={"nav_eta", "nav_remaining_km"}) == body


def test_dashboard_schema_matches_model():
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "integration" / "vehicle-state.schema.json").read_text())
    assert schema == VehicleState.model_json_schema(mode="serialization")
