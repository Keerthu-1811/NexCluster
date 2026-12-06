# Android mobile setup

Run these commands from `visteon_app` with Flutter and the Android SDK installed.

```sh
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
adb install -r build/app/outputs/flutter-apk/app-debug.apk
```

## Navigation providers

Debug builds default to Photon search, FOSSGIS OSRM driving routes and OpenStreetMap tiles for light development use. Destination text and route coordinates are sent to those services. The settings below override the defaults, and release builds use explicitly configured providers.

Supply HTTPS root URLs without a trailing slash for your Nominatim-compatible search and OSRM-compatible driving services. Optionally supply a licensed raster tile URL template and required attribution. Use infrastructure that permits your expected traffic. Search text goes to the geocoder, while route origin and destination coordinates go to the router. Turn tracking runs in the app using phone GPS and proximity to route maneuvers. Remaining distance and ETA during guidance are approximate. This phase supports foreground navigation and does not verify background or real-road behavior.

```sh
flutter build apk --debug --dart-define=GEOCODER_URL=https://search.example.org --dart-define=ROUTER_URL=https://routes.example.org --dart-define=TILE_URL=https://maps.example.org/{z}/{x}/{y}.png
```

Use query-free HTTPS endpoint base URLs. No provider secret should be embedded in an APK. The example hosts are placeholders. Configure `MAP_ATTRIBUTION` for the selected tile source. Without routing and search configuration the app still supports BLE and GPS location display.

## Direct backend over ADB

Select `--dart-define=TRANSPORT=http` for the bench or `--dart-define=TRANSPORT=ble` for the Pi. Debug defaults to HTTP and release defaults to BLE. Switching requires a fresh build and process, so the previous transport cannot continue publishing into the active UI.

For a bench test, set `VISTEON_ENABLE_SIMULATION=1` in the backend process environment before starting Uvicorn. Keep it bound to loopback. In Swagger at `http://localhost:8000/docs`, expand **Simulation** and use **PUT /api/v1/dev/vehicle/state** to send a complete test snapshot. Use **GET /api/v1/vehicle/state** to read it back or **DELETE /api/v1/dev/vehicle/state** to clear the simulation. The debug Android app reads the same state over HTTP and labels it **Simulated (test)**. A cluster client on the Pi can subscribe to **/ws/vehicle** for snapshots and updates. BLE GATT is a separate phone-to-Pi transport.

From `backend`, install `requirements.txt` and run `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Connect an Android device with USB or wireless debugging and run `adb reverse tcp:8000 tcp:8000`. The debug APK uses that address automatically while ADB forwarding is active. For a separate HTTPS deployment, pass `--dart-define=CLUSTER_BACKEND_URL=https://your-host` at build time. Keep the development API on loopback. It has no client authentication.

Home shows the backend connection separately from actual sensor availability. The app submits guidance to `POST /api/v1/navigation/state` and confirms the matching sequence. This confirms receipt by the backend. Display rendering still depends on a cluster client consuming that state.

## Bluetooth and permissions

Android 12+ requests Nearby devices permissions for BLE and foreground location for GPS. Android 11 and earlier also require location permission for BLE scans. The shared service, characteristics and 16-byte telemetry layout are in [the protocol specification](../protocol/ble-protocol.md).

The phone uses writes with response and a proposed 20-byte maximum fragment format for future Pi integration. Each fragment starts with version uint8, sequence uint16 little-endian, zero-based fragment index uint8 and fragment count uint8. The remaining bytes hold up to 15 bytes of the UTF-8 JSON message described in the shared schema. The receiver should reassemble per connection and sequence and discard incomplete or expired messages. The proposed acknowledgment is four bytes containing version, sequence uint16 little-endian and result uint8 with zero meaning accepted. The mobile UI waits for the matching notification before reporting synchronization.
