"""
NexCluster - Mock Hardware Abstraction Layer
Runs on PC development environments. Inputs are controlled via keyboard or simulated timers.
"""

from hal.base_hal import BaseHAL
from core.vehicle_state import VehicleState

class MockHAL(BaseHAL):
    def __init__(self, state: VehicleState):
        super().__init__(state)
        print("[MOCK HAL] Initialized. Keyboard shortcuts active for testing:")
        print("           [SPACE]   Hold to Accelerate (Accelerator push button)")
        print("           [M]       Toggle Drive Mode (Eco / Sport)")
        print("           [L]       Toggle Day / Night Mode (LDR sensor simulation)")
        print("           [B]       Toggle Battery Voltage (12.8V <-> 11.2V alert)")
        print("           [UP/DOWN] Adjust Fuel Level (+/- 5%)")
        print("           [N]       Cycle Navigation Directions & Status")
        print("           [C]       Toggle BLE Connected Indicator")
        print("           [LEFT/RIGHT] Turn Signals")

    def start(self):
        self._running = True
        print("[MOCK HAL] Started.")

    def stop(self):
        self._running = False
        print("[MOCK HAL] Stopped.")
