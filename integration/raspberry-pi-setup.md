# Raspberry Pi deployment preparation

## Bench test without sensors

The backend can expose the existing v1 BLE link while running in simulation mode. After pairing the phone, run this from `/opt/visteon/backend` with the phone identity address substituted:

```sh
VEHICLE_SOURCE=simulation VISTEON_SIMULATION_BLE=1 \
VISTEON_BLE_PEER_ADDRESS=AA:BB:CC:DD:EE:FF \
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Launch NexCluster in the Pi desktop with `/usr/bin/python3 /opt/visteon/NexCluster/main.py --ws --kiosk`. Use the Android debug APK built with `--dart-define=TRANSPORT=ble --dart-define=BLE_BENCH=true` so the phone identifies the test readings as simulated. This build flag labels the phone display and does not modify v1 packet bytes.

```sh
curl -fsS -X PUT http://127.0.0.1:8000/api/v1/dev/vehicle/state \
  -H 'Content-Type: application/json' \
  -d '{"fuel_percent":74,"battery_voltage":12.6,"simulated_speed_kmh":48,"driving_mode":"eco","accelerator_pressed":false,"ambient_light_condition":"bright","display_theme":"day"}'
```

In `--ws` bench mode, focus the dashboard and use Space, Up/Down, M, L, B or N. The dashboard submits the simulator action to the simulation-only backend, and both displays receive the resulting state. The original `--sim --kiosk` mode remains available as a separate local keyboard test.

## Hardware deployment

### Trip and bench controls

In the focused dashboard, press **I** to cycle the center strip, **T** to select Trip A/B and **X** to reset the selected trip. **K** toggles the simulated parking brake, **1–4** select P/R/N/D (S in Sport), and **Space** applies simulated throttle. These gear and brake controls are bench inputs. They do not operate physical brakes or a transmission.

The Pi bench launcher stores simulated trip counters at `/var/lib/visteon/bench-trips.json`. The hardware service stores its own counters at `/var/lib/visteon/trips.json`. The backend saves every 15 seconds while moving and immediately on selection or reset. Set `VISTEON_TANK_LITERS` and `VISTEON_ECONOMY_KM_PER_L` to measured values for hardware range. The bench launcher uses illustrative 45 L and 14 km/L defaults. Simulation PUT can supply `instant_km_per_l` to update the smoothed economy estimate.

Install Raspberry Pi OS and record its version, Python version, BlueZ version and adapter capabilities. Use the `visteon` service account with the permissions needed by BlueZ and the selected ADC/GPIO interfaces. Keep the application in `/opt/visteon` and the service unprivileged. Restrict D-Bus permissions to the service account and required BlueZ registration calls if distro policy requires a change.

```sh
sudo apt install bluez python3-venv python3-pyqt5 python3-gpiozero python3-smbus
sudo systemctl enable --now bluetooth
bluetoothctl show
bluetoothctl power on
cd /opt/visteon
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r backend/requirements-pi.txt
```

Enable I²C with `raspi-config` after confirming the ADS1115 wiring. The NexCluster adapter reuses its raw SMBus ADC driver and supplies GPIO button levels to Visteon. Confirm the proposed channels, pinouts and measured calibration before enabling hardware mode. The backend performs filtering, debouncing and unit conversion.

Copy `deployment/raspberry-pi/hardware.toml.example` to `/etc/visteon/hardware.toml`, populate it with the measured board configuration, and copy `visteon.env.example` to `/etc/visteon/visteon.env`. The environment template selects `app.nexcluster_adapter:create_adapter`. Pair the test phone before starting Visteon. In a controlled setup, use the BlueZ pairing agent and enable adapter pairing/discovery temporarily, then pair from Android Settings and turn discovery off. Set `VISTEON_BLE_PEER_ADDRESS` to the paired identity address shown by BlueZ. Verify the identity path, especially for phones using private addresses. The peripheral exports read/notify telemetry and accepts navigation writes only from the allowlisted identity over an encrypted link. Pairing and bonding behavior must be verified on the chosen BlueZ release.

```sh
sudo install -m 644 deployment/raspberry-pi/visteon.service /etc/systemd/system/visteon.service
sudo systemctl daemon-reload
sudo systemctl enable --now visteon
sudo journalctl -u visteon -f
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/vehicle/state
```

Start the teammate's GUI from the Pi graphical session with `/usr/bin/python3 /opt/visteon/NexCluster/main.py --ws --kiosk`. In this mode the GUI subscribes to the shared backend and does not open GPIO or advertise its standalone GATT service. Keep one Uvicorn worker. Build the phone app with `--dart-define=TRANSPORT=ble`; configure routing separately for release as described in the mobile setup. Include the local NexCluster integration changes when copying both directories to the Pi.

If hardware mode fails, check adapter imports and configuration, access to device files, BlueZ and D-Bus privileges, and the advertised UUID. Check that the selected adapter exposes both GATT and LE advertising managers. If navigation writes are rejected, confirm encrypted pairing and the configured identity address. Registration, timing and device permissions remain unverified on the Pi 3B+.
