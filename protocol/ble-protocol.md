# Visteon cluster BLE protocol

Protocol version: `1`. Multi-byte integers are little-endian. The Raspberry Pi is the GATT peripheral and the phone is the central.

The Pi advertises as `Visteon` with the service UUID. Discover by UUID, since advertising length and Android name caching can affect the displayed name. Navigation writes require an encrypted link and the configured phone identity address on the Pi.

## Service and characteristics

| Name | UUID | Properties |
|---|---|---|
| Instrument cluster service | `7b110001-94b0-4c7d-aed1-2c616869636c` | service |
| Consolidated telemetry | `7b110002-94b0-4c7d-aed1-2c616869636c` | read, notify |
| Navigation write | `7b110003-94b0-4c7d-aed1-2c616869636c` | write |
| Navigation acknowledgement | `7b110004-94b0-4c7d-aed1-2c616869636c` | read, notify |
| Protocol version | `7b110005-94b0-4c7d-aed1-2c616869636c` | read |

## Telemetry frame

Exactly 16 bytes. The Pi checks for updates at 10 Hz, emits a snapshot on subscribe, and sends a heartbeat once a second when the payload is unchanged.

| Offset | Size | Type | Meaning |
|---:|---:|---|---|
| 0 | 1 | uint8 | protocol version |
| 1 | 2 | uint16 | wrapping sequence number |
| 3 | 1 | flags | bit 0 Sport mode; bit 1 accelerator pressed |
| 4 | 2 | uint16 | fuel percent × 100 |
| 6 | 2 | uint16 | battery volts × 1000 |
| 8 | 2 | uint16 | simulated speed km/h × 100 |
| 10 | 1 | enum | light: 0 bright, 1 moderate, 2 dark, 3 unavailable |
| 11 | 1 | enum | display: 0 day, 1 night, 2 unavailable |
| 12 | 4 | uint32 | monotonic milliseconds modulo 2³² |

For any unavailable 16-bit sensor reading, the value is `0xFFFF`. Receivers mark telemetry stale after 3 seconds without a valid frame.

## Navigation transport

Navigation uses an application message split into ATT-safe chunks no larger than 20 bytes. Each chunk begins with protocol version, message sequence, chunk index, and total chunks. The reassembled body is UTF-8 JSON validated against `protocol-schema.json`. A successful GATT write only acknowledges transport; the Pi separately notifies the acknowledgement characteristic after validation and state application.

Navigation becomes stale after 15 seconds without an update. An inactive navigation message explicitly clears displayed guidance.

Valid measurement limits are 0–100 percent, 0–60 volts and 0–300 km/h. A null speed indicates unavailable accelerator-derived speed, and the Android decoder treats the accelerator bit as unavailable in that case. Mode has no unavailable sentinel in v1. Unknown version, wrong frame length, reserved flags and out-of-range fields are rejected by the Android decoder. Retry by reconnecting if notifications stop. See [navigation framing and acknowledgments](../integration/navigation-protocol.md) and [cross-language vectors](vectors.json).
