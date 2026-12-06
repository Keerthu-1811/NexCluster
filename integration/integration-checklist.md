# Integration checklist

## Run without the Pi

- Start Windows simulation and enter a complete sensor snapshot in Swagger.
- Compare HTTP readback, Python listener, and Android Home. Verify simulation label, zero readings, invalid inputs and clearing.
- Start, update and end Android navigation. Confirm the WebSocket receives guidance and then null. Stop guidance updates and confirm expiry.
- Stop and restart the backend to check disconnect and reconnect. Verify that BLE builds do not poll HTTP.
- Run backend tests, Flutter analysis and tests, and the shared wire vectors.

## Run after hardware arrives

1. Record Pi OS and BlueZ versions. Verify powered LE advertising and GATT peripheral support.
2. Confirm the ADC part and interface, channel assignments, GPIO numbers, wiring and logic levels, voltage divider, and measured calibration. Set thresholds, hysteresis and timing.
3. Install dependencies and the board adapter. Enable explicit hardware mode and start the local service.
4. Compare local raw sensor measurements with processed HTTP and dashboard readings. Unplug one sensor at a time and confirm unavailable values.
5. Connect the Python dashboard to the loopback WebSocket. Verify initialization, update, idle, restart and reconnection behavior.
6. Verify the Pi advertises the service UUID. Scan and connect from the BLE Android build. Verify characteristics, subscription, packet values and data age.
7. Pair an authorized phone. Start navigation and compare upcoming maneuver and distance with the dashboard. Verify acknowledgment, ending guidance and stale expiry. Verify unauthorized navigation writes are rejected.
8. Toggle Bluetooth, disconnect and reconnect. Ensure the dashboard and sensor processing continue, and confirm guidance resynchronizes.
9. Reboot and verify backend/dashboard startup. Measure loop timing, memory and CPU on the Pi 3B+ and display.
