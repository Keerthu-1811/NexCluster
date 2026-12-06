# Visteon Smart Digital Instrument Cluster

The Android companion and Python instrument cluster share one backend vehicle state. The Windows bench setup uses HTTP over ADB for Android. The Pi deployment uses BlueZ GATT for Android and the same local WebSocket for the independent dashboard.

- [Dashboard handoff and endpoint contract](integration/README.md)
- [Android setup](visteon_app/MOBILE_SETUP.md)
- [BLE format and vectors](protocol/ble-protocol.md)
- [Pi deployment](integration/raspberry-pi-setup.md)
- [Integration checklist](integration/integration-checklist.md)
- [Implementation status](integration/STATUS.md)

From the repository root on Windows:

```powershell
.\scripts\start_backend.ps1
.\scripts\connect_android.ps1
.\scripts\test_integration.ps1
# Optional: install and run through Flutter, with hot reload
.\scripts\run_android.ps1
```

Use `-Device SERIAL` on the Android scripts when more than one ADB transport is listed.
