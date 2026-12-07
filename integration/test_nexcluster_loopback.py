"""Run from the project venv: python integration/test_nexcluster_loopback.py."""
import os
from pathlib import Path
import socket
import sys
import threading
import time

import httpx
import uvicorn


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root / "backend"), str(root / "NexCluster")]
    os.environ["VEHICLE_SOURCE"] = "simulation"
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    from PyQt5.QtTest import QTest
    from app.main import app
    from core.vehicle_state import VehicleState
    from core.physics_engine import PhysicsEngine
    from hal.ws_hal import WebSocketHAL
    from ui.main_window import ClusterMainWindow

    qt = QApplication([])
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(target=lambda: server.run(sockets=[listener]), daemon=True)
        thread.start()

        def wait_for(predicate):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                qt.processEvents()
                if predicate():
                    return
                time.sleep(0.02)
            raise AssertionError("Expected integration state was not received")

        state = VehicleState()
        hal = WebSocketHAL(state, f"ws://127.0.0.1:{port}/ws/vehicle")
        window = ClusterMainWindow(state, PhysicsEngine(state), simulator_url=hal.ws_url)
        try:
            wait_for(lambda: server.started)
            window.show()
            hal.start()
            wait_for(lambda: state.ws_connected and state.fuel_level is None)
            with httpx.Client(base_url=f"http://127.0.0.1:{port}") as client:
                client.put("/api/v1/dev/vehicle/state", json={
                    "fuel_percent": 31, "battery_voltage": 12.1,
                    "simulated_speed_kmh": 49, "driving_mode": "sport",
                    "display_theme": "day",
                }).raise_for_status()
                wait_for(lambda: state.fuel_level == 31 and state.speed == 49)
                assert state.drive_mode == "SPORT" and state.day_night_mode == "DAY"
                assert state.battery_voltage == 12.1 and state.telemetry_source == "simulated"
                hardware_state = VehicleState()
                hardware_hal = WebSocketHAL(hardware_state, hal.ws_url, hardware_only=True)
                rejected = threading.Event()
                set_connected = hardware_state.set_ws_connected

                def record_disconnect(connected):
                    set_connected(connected)
                    if not connected:
                        rejected.set()

                hardware_state.set_ws_connected = record_disconnect
                hardware_hal.start()
                try:
                    assert rejected.wait(5), "Hardware dashboard did not reject simulated telemetry"
                    assert not hardware_state.ws_connected
                    assert hardware_state.telemetry_source == "sensor"
                finally:
                    hardware_hal.stop()
                QTest.keyClick(window, Qt.Key_Up)
                wait_for(lambda: state.fuel_level == 36)
                assert client.get("/api/v1/vehicle/state").json()["fuel_percent"] == 36
                QTest.keyClick(window, Qt.Key_L)
                wait_for(lambda: state.day_night_mode == "NIGHT")
                QTest.keyPress(window, Qt.Key_Space)
                wait_for(lambda: state.accelerator_pressed and state.speed > 49)
                QTest.keyRelease(window, Qt.Key_Space)
                wait_for(lambda: not state.accelerator_pressed)
                QTest.keyClick(window, Qt.Key_I)
                assert state.center_info_page == 1
                QTest.keyClick(window, Qt.Key_T)
                wait_for(lambda: state.trip_info.get("active_trip") == "B")
                QTest.keyClick(window, Qt.Key_X)
                wait_for(lambda: state.trip_info.get("trip_b_km", 1) < 0.01)
                QTest.keyClick(window, Qt.Key_K)
                wait_for(lambda: state.parking_brake is True)
                QTest.keyPress(window, Qt.Key_Space)
                wait_for(lambda: state.parking_warning)
                QTest.keyRelease(window, Qt.Key_Space)
                QTest.keyClick(window, Qt.Key_K)
                wait_for(lambda: state.parking_brake is False)
                guidance = {"sequence": 19, "timestamp_ms": 0, "navigation_active": True,
                            "maneuver": "turn_left", "distance_to_turn_m": 180,
                            "route_preview_m": [[0, 0], [0, 180], [-90, 180]],
                            "nav_eta": "12 min", "nav_remaining_km": 6.4}
                assert client.post("/api/v1/navigation/state", json=guidance).json() == {"sequence": 19}
                wait_for(lambda: state.nav_icon == "turn_left" and state.nav_distance == "180 m")
                assert state.nav_route_preview == ((0, 0), (0, 180), (-90, 180))
                assert state.nav_eta == "12 min" and state.nav_remaining_km == 6.4
                assert not window.grab().isNull()
                client.post("/api/v1/navigation/state", json=dict(guidance, navigation_active=False)).raise_for_status()
                wait_for(lambda: state.nav_status == "IDLE")
                assert not state.nav_route_preview
                assert state.nav_eta is None and state.nav_remaining_km is None
                client.delete("/api/v1/dev/vehicle/state").raise_for_status()
                wait_for(lambda: state.fuel_level is None)
            print("NexCluster Qt render, telemetry and navigation loopback passed")
        finally:
            hal.stop()
            window.close()
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    main()
