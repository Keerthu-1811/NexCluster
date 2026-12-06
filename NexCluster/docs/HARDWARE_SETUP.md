# Hardware Setup & Wiring Guide

## 1. Raspberry Pi 3B+ & 5-Inch HDMI Display

### Display Configuration (`config.txt` on `bootfs`)
For standard 5-inch 800×480 HDMI displays, append the following to `/boot/firmware/config.txt`:

```ini
dtparam=i2c_arm=on

hdmi_force_hotplug=1
max_usb_current=1
hdmi_group=2
hdmi_mode=87
hdmi_cvt 800 480 60 6 0 0 0
hdmi_drive=1
```

### USB Boot Notes
- Raspberry Pi 3B+ supports USB mass-storage boot natively out of the factory without an SD card.
- Use a reliable **5V / 2.5A+** power supply when powering both the USB drive and 5-inch display.

---

## 2. ADS1115 16-Bit ADC (I2C) Wiring

> [!CAUTION]
> Always power the ADS1115 from **3.3V** (Pin 1) and keep all analog input voltages within **0V–3.3V**. Never connect a 12V battery directly to the ADS1115 or Raspberry Pi GPIO.

| ADS1115 Pin | Raspberry Pi 3B+ Pin | Function |
|---|---|---|
| `VDD` | Pin 1 (`3.3V`) | Logic & ADC supply |
| `GND` | Pin 9 (`GND`) | Common ground |
| `SCL` | Pin 5 (`GPIO 3 / SCL`) | I2C clock |
| `SDA` | Pin 3 (`GPIO 2 / SDA`) | I2C data |
| `ADDR` | Pin 9 (`GND`) | Selects I2C address `0x48` |

### Analog Sensor Channels
| Channel | Component | Circuit Notes |
|---|---|---|
| `A0` | Potentiometer 1 (Fuel) | Outer pins to `3.3V` and `GND`; wiper to `A0` |
| `A1` | Potentiometer 2 / Battery Sensor | Outer pins to `3.3V` and `GND` (or scaled voltage divider $\le 3.3\text{V}$ for DC supply) |
| `A2` | LDR (Ambient Light) | Voltage divider: `3.3V` $\rightarrow$ LDR $\rightarrow$ `A2` $\rightarrow$ `10 kΩ` $\rightarrow$ `GND` |

Verify I2C detection on the Pi:
```bash
i2cdetect -y 1
# Expected: address '48' visible in grid
```

---

## 3. Digital Push Buttons (GPIO)

Both buttons use internal pull-ups (`pull_up=True` in `gpiozero`), so pressing connects the pin to `GND`:

| Input | BCM GPIO | Physical Pin | Other Leg |
|---|---|---|---|
| Accelerator (Momentary) | `GPIO 17` | Pin 11 | `GND` (Pin 9 / 14) |
| Driving Mode (`ECO` / `SPORT`) | `GPIO 27` | Pin 13 | `GND` (Pin 9 / 14) |

---

## 4. Kiosk Autostart on Boot

Create `~/.config/autostart/nexcluster.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=NexCluster
Exec=/usr/bin/python3 /home/pi/NexCluster/main.py --ws --kiosk
Terminal=false
```
*(Replace `--ws` with `--hw` if running standalone without FastAPI).*
