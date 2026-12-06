from fastapi.testclient import TestClient

from app.main import app


def test_direct_guidance_is_acknowledged_and_can_be_cleared():
    payload = {
        "protocol_version": 1,
        "sequence": 42,
        "navigation_active": True,
        "maneuver": "turn_left",
        "distance_to_turn_m": 180,
        "instruction": "Turn left",
        "timestamp_ms": 123,
    }
    with TestClient(app) as client:
        assert client.post("/api/v1/navigation/state", json=payload).json() == {
            "sequence": 42
        }
        state = client.get("/api/v1/vehicle/state").json()
        assert state["navigation"] == {**payload, "route_preview_m": None, "nav_eta": None, "nav_remaining_km": None}
        assert state["fuel_percent"] is None

        rejected = client.post(
            "/api/v1/navigation/state", json={**payload, "maneuver": "invalid"}
        )
        assert rejected.status_code == 422
        assert client.get("/api/v1/navigation/state").json() == {**payload, "route_preview_m": None, "nav_eta": None, "nav_remaining_km": None}

        preview = [[0, 0], [0, 180], [-90, 180]]
        assert client.post("/api/v1/navigation/state", json={
            **payload, "route_preview_m": preview, "nav_eta": "12 min", "nav_remaining_km": 6.4
        }).status_code == 200
        assert client.get("/api/v1/navigation/state").json()["route_preview_m"] == preview
        assert client.get("/api/v1/navigation/state").json()["nav_remaining_km"] == 6.4
        assert client.post("/api/v1/navigation/state", json={
            **payload, "route_preview_m": [[0], [501, 0]]
        }).status_code == 422

        assert client.post(
            "/api/v1/navigation/state",
            json={**payload, "sequence": 43, "navigation_active": False},
        ).json() == {"sequence": 43}
        assert client.get("/api/v1/navigation/state").json() is None
