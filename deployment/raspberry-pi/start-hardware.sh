#!/bin/sh
set -eu

if [ "$(id -u)" -eq 0 ]; then
    echo "Run as the Pi desktop user." >&2
    exit 2
fi

desktop=$(systemctl --user show-environment)
if printf '%s\n' "$desktop" | grep -q '^WAYLAND_DISPLAY=.'; then
    platform=wayland
elif printf '%s\n' "$desktop" | grep -q '^DISPLAY=.'; then
    platform=xcb
else
    echo "Log into the Pi graphical desktop as $(id -un), then retry over SSH." >&2
    exit 1
fi

sudo systemctl start visteon.service
attempt=0
until curl -fsS --max-time 2 http://127.0.0.1:8000/api/v1/vehicle/state |
    /usr/bin/python3 -c 'import json, sys; v = json.loads(sys.stdin.read() or "{}"); sys.exit(v.get("telemetry_source") != "sensor" or not v.get("sequence"))'
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        sudo journalctl -u visteon.service -n 30 --no-pager >&2
        exit 1
    fi
    sleep 1
done

if ! systemctl --user is-active --quiet nexcluster-dashboard.service; then
    systemd-run --user --unit=nexcluster-dashboard --collect --setenv="QT_QPA_PLATFORM=$platform" \
        /usr/bin/python3 "$HOME/visteon/NexCluster/main.py" --hardware-only --kiosk
fi
