# Navigation protocol v1

The same navigation fields go to development HTTP and BLE. See [navigation JSON schema](../protocol/protocol-schema.json) and [binary vectors](../protocol/vectors.json).

- `sequence` is a wrapping uint16, used for acknowledgment correlation.
- `navigation_active` false clears guidance, including after ending or arriving.
- `maneuver` is the documented enum; `distance_to_turn_m` is null or a whole number of meters. `instruction` has at most 160 Unicode characters.
- `timestamp_ms` is the sender's Unix epoch in milliseconds. The Pi measures expiry from receipt using its monotonic clock. The sender clock is not trusted for timeout decisions.

BLE writes with response carry up to 20 bytes. The five-byte header is version, sequence (uint16 little endian), zero-based index and total fragment count. Up to 15 UTF-8 bytes follow. Send strictly in order. The server rejects malformed, expired, inconsistent and oversized assemblies. An assembly expires 5 seconds after its first fragment. A new index-zero fragment starts a replacement.

The acknowledgment notification is four bytes: version, uint16 little-endian sequence, result. Zero means stored; one means rejected. The phone checks the matching sequence and reports timeout if an acknowledgment does not arrive. The HTTP response returns the accepted sequence. Neither acknowledgment certifies dashboard rendering.

## Optional mini-map

Active guidance can include `route_preview_m`, an array of 2–10 `[east, north]` integer pairs in meters relative to the phone at `[0, 0]`. Each offset is within ±500 m. The phone selects up to 350 m of route ahead. The dashboard draws a north-up route and current-location marker without tiles. Missing or null preview data leaves text guidance in place. Inactive or expired guidance clears the mini-map.

The readable version characteristic retains version 1 as byte 0. Optional byte 1 bit 0 advertises route-preview support. A one-byte response or a failed read disables preview transmission on that BLE link. HTTP bench clients should update the backend before sending the optional field. UUIDs, the 16-byte telemetry frame and acknowledgment format remain as before.

Optional capability bit 1 advertises route progress. Active guidance can include `nav_eta` (up to 16 characters, typically an estimated duration such as “12 min”) and `nav_remaining_km` (remaining distance in kilometers). Old BLE peers still receive their existing fields. The dashboard hides these values when no guidance is active.
