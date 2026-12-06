#!/bin/sh
set -eu
: "${VEHICLE_SOURCE:?Set VEHICLE_SOURCE=hardware for Pi deployment}"
test "$VEHICLE_SOURCE" = hardware
cd /opt/visteon/backend
exec /opt/visteon/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
