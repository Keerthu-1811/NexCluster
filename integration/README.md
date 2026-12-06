# Dashboard integration contract v1

The dashboard connects to `ws://127.0.0.1:8000/ws/vehicle` on the same host as FastAPI. Use [vehicle-state.schema.json](vehicle-state.schema.json) as the exact JSON schema. [Example payloads](example-payloads/snapshots.json) illustrate the documented states. The teammate owns rendering and GUI-thread integration. The platform team owns the backend, Android, BLE and hardware adapter.

## Windows bench setup

The local `NexCluster/` checkout runs as the dashboard with `.\scripts\run_dashboard.ps1`. It uses `--ws` and the shared Visteon server. Open Swagger to change simulator values while Android and NexCluster are running. On the Pi, the backend reuses NexCluster's raw ADS1115 reader and reads GPIO through the configured adapter. Run only the Visteon GATT peripheral in this setup.

From the repository root, create `.venv-visteon` with Python 3.11 or 3.12 if needed and install `backend/requirements-test.txt`. Run `.\scripts\start_backend.ps1` and `.\scripts\connect_android.ps1`. Open [Swagger](http://127.0.0.1:8000/docs) and submit a complete simulation snapshot under **Simulation**. Start navigation on Android to send maneuver guidance, or submit a navigation request in Swagger.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Backend process health |
| GET | `/docs`, `/redoc`, `/openapi.json` | API documentation |
| GET | `/api/v1/vehicle/state` | Full current snapshot |
| PUT | `/api/v1/dev/vehicle/state` | Replace simulation inputs, simulation mode only |
| DELETE | `/api/v1/dev/vehicle/state` | Remove simulation inputs, simulation mode only |
| GET | `/api/v1/navigation/state` | Active navigation or null |
| POST | `/api/v1/navigation/state` | Development guidance; returns sequence; hardware mode returns 403 |
| POST | `/api/v1/trips/action?action=next` or `action=reset` | Select the other trip or reset the active trip |
| WebSocket | `/ws/vehicle` | Initial snapshot, changes and idle heartbeat |

## Vehicle snapshots

All WebSocket frames are complete JSON snapshots. A new connection gets a snapshot immediately. The server sends changes promptly, coalescing intermediate updates for slow clients, and sends a heartbeat after about one second of inactivity. On reconnect, discard the old snapshot and use the initial snapshot. The Python client provides bounded reconnect backoff.

| Field | Meaning |
|---|---|
| `protocol_version`, `sequence` | Version 1 and integer source update sequence. A heartbeat can repeat a sequence. Reset sequence assumptions on reconnect, restart or source changes. Sequence zero with no readings indicates the initial unavailable state. |
| `updated_at` | UTC ISO 8601 vehicle timestamp. Hardware data older than 3 seconds should display as stale. An active manual simulation refreshes this timestamp while retaining its source marker. |
| `fuel_percent`, `battery_voltage`, `simulated_speed_kmh` | Percent, volts, km/h. null means unavailable; zero is a reading. Speed is accelerator-derived or manually entered. |
| `driving_mode`, `accelerator_pressed` | `eco` or `sport`, and true/false/null. Eco is the initial mode; do not infer sensor availability from it. |
| `ambient_light_condition`, `display_theme` | `bright`, `moderate`, `dark`, `unavailable`; theme `day`, `night`, `unavailable`. |
| `telemetry_source` | `sensor` or `simulated`. Show simulated state explicitly. Sensor source can still have unavailable readings. |
| `navigation` | An active guidance object or null. See [navigation format](navigation-protocol.md). Render independently of vehicle sensor freshness. |
| `ble_connected` | Whether the authorized central is linked to BlueZ. Null when link status is unknown, including in Windows simulation. |
| `odo_km`, `trip_a_km`, `trip_b_km`, `active_trip` | Integrated distance in km and selected trip, A or B |
| `trip_a_seconds`, `trip_b_seconds`, `average_speed_kmh` | Moving time per trip and active-trip average |
| `range_km`, `economy_km_per_l` | Estimate and its economy input. Null if required data is missing. |
| `gear`, `parking_brake`, `parking_warning` | Bench selector state and launch warning. Null gear or brake means it is not reported by that source. |

A BLE disconnect does not stop Pi telemetry or the dashboard connection. Guidance expires server-side after 15 seconds without an update. For WebSocket disconnects, clear or gray the display until a fresh snapshot arrives.

## Python GUI hook

Install `integration/requirements.txt` and run `python integration/example_listener.py`. To integrate, use `DashboardClient.start()`, call `latest()` from a GUI-thread timer, and call `close()` during shutdown. A Qt timer, Pygame main loop, or Tkinter `after` callback can pull the snapshot without blocking. Check `snapshot.stale()` for telemetry and inspect `snapshot.state["navigation"]` separately. Copy the state before modifying it.

The Pi uses the same URI and contract. Confirm the ADC, GPIO wiring and calibration and complete the [Pi setup](raspberry-pi-setup.md) before enabling hardware mode.
