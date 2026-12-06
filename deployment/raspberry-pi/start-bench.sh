#!/bin/sh
set -eu

peer=${1:-${VISTEON_BLE_PEER_ADDRESS:-}}
if ! printf '%s\n' "$peer" | grep -Eq '^([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}$'; then
    echo "Usage: sh $0 PHONE_BLUETOOTH_ADDRESS" >&2
    exit 2
fi
if [ "$(id -u)" -eq 0 ]; then
    echo "Run as the Pi desktop user. The script uses sudo only for the backend." >&2
    exit 2
fi

python=/opt/visteon/.venv/bin/python
dashboard="$HOME/visteon/NexCluster/main.py"
url=http://127.0.0.1:8000
backend_unit=visteon-ble-bench
dashboard_unit=nexcluster-dashboard
health() { curl -fsS --max-time 2 "$url/health" >/dev/null 2>&1; }

test -r "$dashboard" || { echo "Dashboard missing: $dashboard" >&2; exit 1; }
sudo test -x "$python" || { echo "Backend Python missing: $python" >&2; exit 1; }

desktop=$(systemctl --user show-environment)
if printf '%s\n' "$desktop" | grep -q '^WAYLAND_DISPLAY=.'; then
    platform=wayland
elif printf '%s\n' "$desktop" | grep -q '^DISPLAY=.'; then
    platform=xcb
else
    echo "Log into the Pi graphical desktop as $(id -un), then retry over SSH." >&2
    exit 1
fi

if ! systemctl is-active --quiet "$backend_unit"; then
    if health; then
        echo "Port 8000 already serves a backend. Stop the old foreground bench process before running this script." >&2
        exit 1
    fi
    sudo systemctl start bluetooth
    sudo systemd-run --unit="$backend_unit" --collect --property=StateDirectory=visteon --setenv=VEHICLE_SOURCE=simulation --setenv=VISTEON_SIMULATION_BLE=1 --setenv=VISTEON_TRIP_FILE=/var/lib/visteon/bench-trips.json --setenv="VISTEON_TANK_LITERS=${VISTEON_TANK_LITERS:-45}" --setenv="VISTEON_ECONOMY_KM_PER_L=${VISTEON_ECONOMY_KM_PER_L:-14}" --setenv="VISTEON_BLE_PEER_ADDRESS=$peer" "$python" -m uvicorn app.main:app --app-dir /opt/visteon/backend --host 127.0.0.1 --port 8000
fi

attempt=0
until health; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ] || ! systemctl is-active --quiet "$backend_unit"; then
        sudo journalctl -u "$backend_unit" -n 25 --no-pager >&2
        exit 1
    fi
    sleep 1
done

state=$(curl -fsS --max-time 3 "$url/api/v1/vehicle/state")
if printf '%s' "$state" | /usr/bin/python3 -c 'import json, sys; sys.exit(json.load(sys.stdin).get("sequence") != 0)'; then
    curl -fsS --max-time 3 -X PUT "$url/api/v1/dev/vehicle/state" -H 'Content-Type: application/json' -d '{"fuel_percent":74,"battery_voltage":12.6,"simulated_speed_kmh":48,"driving_mode":"eco","display_theme":"day"}' >/dev/null
fi

if ! systemctl --user is-active --quiet "$dashboard_unit"; then
    systemd-run --user --unit="$dashboard_unit" --collect --setenv="QT_QPA_PLATFORM=$platform" /usr/bin/python3 "$dashboard" --ws --kiosk
fi

echo "BLE bench backend is ready. Scan for Visteon on the phone."
echo "Dashboard log: journalctl --user -u $dashboard_unit -n 30 --no-pager"
echo "Backend log: sudo journalctl -u $backend_unit -n 30 --no-pager"
