"""
NexCluster - Master Application Entry Point
Supports three execution modes:
  --ws       Connect to Visteon_proj FastAPI backend via WebSocket (ws://127.0.0.1:8000/ws/vehicle)
  --sim      Standalone virtual keyboard simulator
  --hw       Standalone Raspberry Pi ADS1115 + GPIO hardware mode
"""

import sys
import os
import argparse
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from config import settings
from core.vehicle_state import VehicleState
from core.physics_engine import PhysicsEngine
from ui.main_window import ClusterMainWindow


def is_raspberry_pi() -> bool:
    """Detect if running on a physical Raspberry Pi hardware platform."""
    try:
        if os.path.exists('/proc/device-tree/model'):
            with open('/proc/device-tree/model', 'r') as f:
                return 'Raspberry Pi' in f.read()
    except Exception:
        pass
    return False


def main():
    parser = argparse.ArgumentParser(description="NexCluster - Smart Digital Instrument Cluster")
    parser.add_argument("--kiosk", action="store_true", help="Launch in fullscreen frameless kiosk mode")
    parser.add_argument("--hardware-only", action="store_true", help="Accept only sensor telemetry from the shared backend")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--ws", action="store_true", help="Connect to FastAPI backend over WebSocket (/ws/vehicle)")
    parser.add_argument("--ws-url", default=settings.WS_VEHICLE_URL, help="WebSocket URL (default: ws://127.0.0.1:8000/ws/vehicle)")
    modes.add_argument("--sim", action="store_true", help="Force standalone keyboard simulator HAL")
    modes.add_argument("--hw", action="store_true", help="Force standalone physical hardware HAL")
    args = parser.parse_args()
    on_pi = is_raspberry_pi()
    hardware_only = args.hardware_only or on_pi
    if hardware_only and (args.sim or args.hw):
        parser.error("Hardware deployment uses the shared GPIO backend over WebSocket")
    args.ws = args.ws or hardware_only

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)

    state = VehicleState()
    physics = PhysicsEngine(state)

    ble = None

    if args.ws:
        print(f"[INIT] WebSocket integration mode enabled ({args.ws_url}).")
        from hal.ws_hal import WebSocketHAL
        hal = WebSocketHAL(state, ws_url=args.ws_url, hardware_only=hardware_only)
    elif args.hw:
        print("[INIT] Raspberry Pi detected. Loading standalone HardwareHAL...")
        from hal.hardware_hal import HardwareHAL
        hal = HardwareHAL(state)
    else:
        print("[INIT] Standalone simulator mode. Loading MockHAL...")
        from hal.mock_hal import MockHAL
        hal = MockHAL(state)

    if not args.ws:
        from comms.ble_service import BLEService
        ble = BLEService(state)

    hal.start()
    if ble is not None:
        ble.start()

    run_kiosk = args.kiosk or on_pi
    window = ClusterMainWindow(
        state, physics, is_kiosk=run_kiosk,
        simulator_url=args.ws_url if args.ws and not hardware_only else None,
        hardware_only=hardware_only,
    )
    window.show()

    def cleanup():
        print("[EXIT] Shutting down NexCluster cleanly...")
        hal.stop()
        if ble is not None:
            ble.stop()

    app.aboutToQuit.connect(cleanup)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
