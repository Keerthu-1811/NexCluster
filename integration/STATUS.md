# Integration status

NexCluster is cloned locally and its Qt dashboard runs against Visteon using `--ws`. The live loopback smoke test exercises simulation telemetry, navigation set/clear and Qt rendering. Run it from the project venv with `python integration/test_nexcluster_loopback.py` after installing PyQt5 and the backend test dependencies. The local NexCluster changes include the shared raw ADS1115 reader, clean WS-only startup and simulator-input guards. Carry those local changes when deploying.

The Windows bench path uses simulation mode and Android HTTP over ADB. A single backend state store publishes the same snapshots to HTTP and the dashboard WebSocket. Development and production transport selection is compile-time. Separate builds are used to avoid retaining subscriptions or stale data across transport changes.

The backend has a board-adapter interface and platform-independent processing. Hardware mode is fail-closed when the adapter configuration or Linux prerequisites are absent. The BlueZ D-Bus peripheral and v1 reassembly are implemented. Actual ADC/GPIO drivers, the final hardware configuration, BlueZ registration, bonding, radio tests and dashboard performance checks require the board and phone.

The v1 BLE packet does not encode a separate mode availability bit or relative ambient percentage. The dashboard receives authorized-peer link status when BlueZ reports it. The independent Python dashboard is integrated by its owner through the supplied client and schema.
