#!/bin/sh
set -eu
: "${VEHICLE_SOURCE:?Set VEHICLE_SOURCE=hardware for Pi deployment}"
test "$VEHICLE_SOURCE" = hardware
# lgpio creates its notification files relative to the working directory.
cd "${STATE_DIRECTORY:-/var/lib/visteon}"
exec /opt/visteon/.venv/bin/python -m uvicorn app.main:app --app-dir /opt/visteon/backend --host 127.0.0.1 --port 8000 --workers 1
