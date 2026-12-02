# NexCluster Functional & Integration Test Plan

| ID | Test Case | Mode | Expected Result |
|---|---|---|---|
| **TC-01** | 5-inch HDMI Boot & Resolution | Pi OS | Boots via USB to desktop/kiosk filling 100% of 5-inch screen cleanly |
| **TC-02** | Ignition Boot Animation | All | Laser scanline, ring trace, welcome flash, LED chase, and needle sweep complete in ~2.3s |
| **TC-03** | Fuel Gauge Dynamic Update | `--sim` / `--hw` / `--ws` | Left sub-gauge LEDs & `%` update smoothly; $\le 15\%$ triggers amber warning |
| **TC-04** | Battery Voltage Monitoring | `--sim` / `--hw` / `--ws` | Right sub-gauge LEDs & `V` update smoothly; $\le 11.8\text{V}$ triggers low-voltage alert |
| **TC-05** | Accelerator & Speed Simulation | `--sim` / `--hw` | Holding button/Space accelerates smoothly, shifts `D1–D6`/`S1–S6`, coasts when released |
| **TC-06** | Driving Mode Toggle (`ECO` / `SPORT`) | All | Switches accents between Cyan/Blue (`ECO`) and Crimson (`SPORT`) and updates pill |
| **TC-07** | Automatic Day / Night Switching | `--hw` / `--ws` / `--sim` | LDR hysteresis or `display_theme` switches cleanly between dark and daylight palettes |
| **TC-08** | WebSocket Integration (`/ws/vehicle`) | `--ws` | Connects to FastAPI, shows `SIM` tag when simulated, handles `null` as `--`, dims on disconnect/stale `>3s` |
| **TC-09** | BLE Navigation Guidance | `--ws` / BLE | Displays `turn_left`, `turn_right`, `uturn`, `arrive`, distance, and clears when `navigation: null` |
| **TC-10** | Standalone BLE GATT v1 | `--hw` | Packs 16B little-endian telemetry frame and reassembles $\le 20\text{B}$ navigation fragments with 4B ack |
