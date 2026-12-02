# NexCluster — Smart Digital Instrument Cluster

An automotive digital instrument cluster prototype developed for the **Visteon Scholar Program**, built on a **Raspberry Pi 3B+** driving a **5-inch 800×480 HDMI display** with **PyQt5**, **ADS1115 ADC**, **GPIO inputs**, **FastAPI WebSocket integration**, and **Bluetooth Low Energy (BLE GATT v1)** smartphone connectivity.

---

## Key Features

- **OEM Dual-Dial Cockpit UI (800×480 responsive fullscreen):**
  - **Speedometer (0–260 km/h)** + **10-segment LED Fuel Level sub-gauge** (`%` + low-fuel alert).
  - **Tachometer (0–8000 RPM)** + **10-segment LED Battery Voltage sub-gauge** (`10V–15V` + low-voltage alert).
  - **Center Multi-Information Display (MID):** Digital speed, gear indicator (`P`, `D1–D6`, `S1–S6`), ADAS perspective lane horizon, dynamic 3D turn-by-turn navigation arrows (`straight`, `turn_left`, `turn_right`, `slight_left`, `slight_right`, `uturn`, `arrive`), trip odometer, estimated range, and `ECO` / `SPORT` mode selector.
  - **Ignition Boot Sequence:** Laser scanline, progressive neon dial ring trace, welcome hazard double-flash, LED segment chase, and dual-needle sweep.
  - **Automatic Day / Night Themes:** High-contrast daylight palette and dark cockpit night palette switched automatically via ambient light (LDR with hysteresis) or backend theme state.
- **Three Operating Modes:**
  1. **`--ws` (FastAPI WebSocket Integration):** Connects to `ws://127.0.0.1:8000/ws/vehicle` per the Visteon Dashboard Integration Contract v1.
  2. **`--sim` (Standalone PC/Pi Simulator):** Interactive keyboard controls for testing without hardware or backend.
  3. **`--hw` (Standalone Raspberry Pi Hardware):** Direct ADS1115 I2C ADC + GPIO push buttons + BlueZ BLE GATT v1 peripheral.

---

## System Architecture

```text
  +---------------------------+        BLE GATT v1        +-------------------------------+
  |  Visteon Companion (App)  | <-----------------------> |  Raspberry Pi 3B+             |
  |  Flutter / Android        |   16B Telemetry + Nav     |  - FastAPI / BlueZ (:8000)    |
  +---------------------------+                           |  - OR Standalone NexCluster   |
                                                          +---------------+---------------+
                                                                          |
                                                          ws://127.0.0.1:8000/ws/vehicle
                                                                          |
                                                                          v
  +---------------------------+      ADS1115 (I2C)        +-------------------------------+
  |  Potentiometers / LDR /   | ------------------------> |  NexCluster Python Cockpit    |
  |  Accel & Mode Buttons     |      GPIO 17 & 27         |  PyQt5 (60 FPS, 800x480)      |
  +---------------------------+                           +-------------------------------+
```

---

## Repository Structure

```text
NexCluster/
├── main.py                                    # Application entry point (--ws / --sim / --hw / --kiosk)
├── requirements.txt                           # Python dependencies
├── config/
│   └── settings.py                            # GPIO pinout, ADS1115 config, physics, WS & BLE v1 UUIDs
├── core/
│   ├── vehicle_state.py                       # Thread-safe state bus & WebSocket snapshot ingestion
│   └── physics_engine.py                      # Acceleration, drag, gear ratios, RPM curves
├── hal/
│   ├── base_hal.py                            # Abstract HAL interface
│   ├── ws_hal.py                              # Zero-dependency RFC 6455 WebSocket client HAL
│   ├── hardware_hal.py                        # ADS1115 (Adafruit + smbus fallback) & GPIO buttons
│   └── mock_hal.py                            # Keyboard simulator HAL
├── comms/
│   └── ble_service.py                         # BlueZ D-Bus GATT v1 peripheral (16B binary + fragmented nav)
├── ui/
│   ├── main_window.py                         # Master window, 60 FPS timer & simulator shortcuts
│   ├── themes.py                              # Eco / Sport x Day / Night color palettes
│   └── components/
│       └── realistic_cluster.py               # Responsive dual-dial OEM vector cockpit renderer
└── docs/
    ├── HARDWARE_SETUP.md                      # Pi USB boot, 5" HDMI config, ADS1115 & GPIO wiring
    └── TEST_PLAN.md                           # Functional & integration test checklist
```

---

## Quick Start

### 1. Standalone Simulator (Windows / Linux / Pi)
```bash
pip install PyQt5
python main.py --sim
```

**Keyboard Shortcuts (`--sim` mode):**
| Key | Action |
|---|---|
| **<kbd>Space</kbd> (Hold)** | Accelerator pedal (speed & RPM climb, gear shifts) |
| **<kbd>M</kbd>** | Toggle Driving Mode (`ECO` $\leftrightarrow$ `SPORT`) |
| **<kbd>L</kbd>** | Toggle Display Theme (`NIGHT` $\leftrightarrow$ `DAY`) |
| **<kbd>Up</kbd> / <kbd>Down</kbd>** | Adjust Fuel Level ($\pm 5\%$) |
| **<kbd>B</kbd>** | Toggle Battery Voltage (`13.2V` $\leftrightarrow$ `11.2V` alert) |
| **<kbd>N</kbd>** | Cycle Navigation Maneuvers & Status |
| **<kbd>C</kbd>** | Toggle BLE Paired Indicator |
| **<kbd>R</kbd>** | Replay Ignition Boot Animation |
| **<kbd>$\leftarrow$</kbd> / <kbd>$\rightarrow$</kbd>** | Left / Right Turn Signals |
| **<kbd>F11</kbd> / <kbd>Esc</kbd>** | Toggle Fullscreen |

### 2. WebSocket Integration Mode (with `Visteon_proj` FastAPI Backend)
```bash
python main.py --ws
# Custom backend host:
python main.py --ws --ws-url ws://127.0.0.1:8000/ws/vehicle
```

### 3. Raspberry Pi 3B+ Deployment
Install system packages on Raspberry Pi OS:
```bash
sudo apt update && sudo apt install -y \
  python3-pyqt5 python3-pyqt5.qtsvg i2c-tools python3-smbus \
  python3-gpiozero python3-rpi.gpio python3-dbus python3-gi bluez
```

Launch in fullscreen kiosk mode:
```bash
# With FastAPI backend:
python3 main.py --ws --kiosk

# With direct ADS1115 + GPIO hardware:
python3 main.py --hw --kiosk

# UI-only simulator on Pi:
python3 main.py --sim --kiosk
```

---

## Communication Contracts

### WebSocket (`/ws/vehicle`)
- Connects to `ws://127.0.0.1:8000/ws/vehicle` with bounded reconnect backoff.
- Supports `null` unavailable readings (`--%`, `--.-V`, `--`), `telemetry_source` (`simulated` vs `sensor`), `>3s` stale detection, and independent `navigation` rendering.

### BLE GATT v1 (`Visteon`)
- **Service UUID:** `7b110001-94b0-4c7d-aed1-2c616869636c`
- **Telemetry (`7b110002`, Read/Notify):** 16-byte little-endian frame (`version`, `sequence`, `flags`, `fuel*100`, `voltage*1000`, `speed*100`, `ambient`, `theme`, `monotonic_ms`).
- **Navigation Command (`7b110003`, Write):** Ordered $\le 20$-byte UTF-8 JSON fragments `[ver, seq, idx, count, ...15B]`.
- **Navigation Ack (`7b110004`, Read/Notify):** 4-byte `[ver, seq, result]` (`0` = accepted, `1` = rejected).
- **Protocol Version (`7b110005`, Read):** `1`.

---

## Further Documentation
- [Hardware Setup & Wiring Guide](docs/HARDWARE_SETUP.md)
- [Integration & Functional Test Plan](docs/TEST_PLAN.md)
- [Visteon Project Overview & Architecture](Visteon_Project_Overview_and_Architecture.md)
- [Visteon Raspberry Pi Integration Guide](Visteon_Raspberry_Pi_Integration_Guide.md)
