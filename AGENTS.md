# Visteon project

The current phase is software integration readiness. Preserve the Android design, backend endpoints, version 1 wire format and UUIDs. The teammate owns the dashboard GUI. Maintain the handoff under `integration/` and verify Pi hardware separately.

The app uses Riverpod for BLE and telemetry state, GoRouter for persistent Home and Navigation tabs, and Android location services through Geolocator. Navigation uses Nominatim-compatible search, OSRM-compatible routing and optional raster tiles through Flutter Map. See the mobile README for provider settings, permissions, build commands and the proposed guidance frame.

Production Android defaults to BLE. Debug defaults to HTTP over ADB and may display explicitly labeled simulation. Backend hardware mode is opt-in and requires a board adapter and an authorized BLE peer. Guidance synchronization requires a matching application acknowledgment. Verify changes with Python integration tests, Flutter analysis and tests, and an APK build.
