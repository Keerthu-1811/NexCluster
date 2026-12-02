"""
NexCluster - Configuration Settings
Defines hardware pinouts, display parameters, physics tuning, WebSocket endpoint,
and Visteon BLE GATT v1 UUIDs.
"""

# Display Specifications
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 480
TARGET_FPS = 60
UI_UPDATE_INTERVAL_MS = int(1000 / TARGET_FPS)  # ~16ms for 60 FPS

# Hardware Pin Assignments (Raspberry Pi BCM GPIO)
ACCELERATOR_BUTTON_PIN = 17    # Pin 11, Pull-up (active LOW to GND)
DRIVE_MODE_BUTTON_PIN = 27     # Pin 13, Pull-up (momentary toggle Eco/Sport)

# ADS1115 ADC Settings (I2C)
I2C_BUS = 1
ADS1115_I2C_ADDRESS = 0x48
ADS1115_GAIN = 1               # +/-4.096V range (safe for 0-3.3V Pi inputs)

ADC_CHANNEL_FUEL = 0           # Potentiometer 1 (0-100% fuel level)
ADC_CHANNEL_BATTERY = 1        # Potentiometer 2 / DC Supply (Battery voltage)
ADC_CHANNEL_LDR = 2            # LDR Ambient Light Sensor

# Battery Calibration
BATTERY_MIN_VOLTAGE = 10.0
BATTERY_MAX_VOLTAGE = 15.0
BATTERY_LOW_WARNING = 11.8

# Fuel Calibration
FUEL_LOW_WARNING = 15.0        # Percent

# LDR Ambient Light Calibration
LDR_NIGHT_THRESHOLD_VOLTS = 1.4
LDR_HYSTERESIS_VOLTS = 0.35

# Vehicle Dynamics Tuning
ACCEL_RATE_ECO = 24.0          # km/h per second
ACCEL_RATE_SPORT = 48.0        # km/h per second
DECEL_RATE_COAST = 18.0        # km/h per second
MAX_SPEED_ECO = 140.0          # km/h
MAX_SPEED_SPORT = 220.0        # km/h

# Dashboard Integration Contract v1 (FastAPI WebSocket)
WS_VEHICLE_URL = "ws://127.0.0.1:8000/ws/vehicle"
TELEMETRY_STALE_SECONDS = 3.0
NAV_EXPIRE_SECONDS = 15.0

# ---------------------------------------------------------------------
# BLE GATT v1 Specification (Matches Visteon_proj Companion App)
# ---------------------------------------------------------------------
BLE_DEVICE_NAME = "Visteon"
BLE_PROTOCOL_VERSION = 1

BLE_SERVICE_UUID           = "7b110001-94b0-4c7d-aed1-2c616869636c"
BLE_CHAR_TELEMETRY_UUID    = "7b110002-94b0-4c7d-aed1-2c616869636c"  # Read, Notify (16 bytes LE)
BLE_CHAR_NAV_CMD_UUID      = "7b110003-94b0-4c7d-aed1-2c616869636c"  # Write with response (20B fragments)
BLE_CHAR_NAV_ACK_UUID      = "7b110004-94b0-4c7d-aed1-2c616869636c"  # Read, Notify (4 bytes)
BLE_CHAR_PROTOCOL_VER_UUID = "7b110005-94b0-4c7d-aed1-2c616869636c"  # Read
