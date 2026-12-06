Now that you have the Raspberry Pi, you can move from software development to **actual hardware and software integration**.

Since your Android application and simulation backend are already developed, I recommend getting the Raspberry Pi to communicate with your phone **before connecting any sensors**. This way, you can isolate Bluetooth, backend and hardware problems instead of debugging everything simultaneously.

# **1. Integration roadmap**

**Integration progress**

0 of 10 completed

**Set up Raspberry Pi**

Install OS, configure Wi-Fi and enable SSH.

**Connect laptop to Raspberry Pi**

Use SSH and VS Code for remote development.

**Deploy existing Python backend**

Run your current backend in simulation mode on the Pi.

**Establish BLE communication**

Connect your Android app to the Raspberry Pi.

**Verify vehicle telemetry**

Transmit simulated readings from Pi to smartphone over BLE.

**Verify navigation transmission**

Send navigation instructions from smartphone to Pi.

**Integrate Python dashboard**

Connect your teammate's GUI to the local WebSocket.

**Connect physical sensors**

Configure ADC, potentiometer, voltage sensor, LDR and buttons.

**Switch to hardware mode**

Replace Swagger inputs with physical sensor readings.

**Final system testing**

Verify the entire system and automatic startup.

# **2. Set up your Raspberry Pi**

## **What you need right now**

[Raspberry Pi 3 Model B+ - The Pi Hut](https://images.openai.com/static-rsc-4/HDFr-uWGru0moY_7_SU5imsBNIhLMEpDVmHJa_3LusxgVYOSVlXXECXUDv4pHc_NGCA-w7KRSbv0jRW1Loi618e-X4Iw71tXttYuN8T0f3jebNA0FPHWfziJMOxXARZchpXf3xtjTfzwvgdRE2406S5DZZxcBeZ73szl_G04uQw?purpose=inline)

**Raspberry Pi 3B+**

Your main embedded processing unit.

[SanDisk Ultra® microSDXC™ UHS-I card 32GB SDSQUNR-032G-GN3MN – Joebz Computer Sales and Services](https://images.openai.com/static-rsc-4/3VQ1Wy00op9Wo89smWBKie0e3aZUysD4NVayImNfiOe3vbuMH9p-943M-885WgTuZWyMkXUfnfZUPwNtcJkwN1vA--kvqhExCDrV9quNihQoIsnuJbJnPd77nMZ-Fn6NaKuZp7l6uf1xiZaAAQAD5CYArrdLVpO3AHDSqVwaa3A?purpose=inline)

**MicroSD card**

16 GB minimum recommended, preferably 32 GB.

[Official RPi 12.5W (5V/2.5A) PSU microB UK Plug-White](https://images.openai.com/static-rsc-4/mPmCTGbQT8MnL1bu22JYjPKWu13OAN94hfAe5X4a6mbuD-I_AKosG8cKJA5A-FE1FeAkp2WB7xSUPbl_drti8YsWzbaK0QHtlds1CVgcgPgAKPkVhs4ZSo9HMWeJWMo3TYfUf4fK2wutYNoDnuI_CxDVCeLxEpBQkZvkI_yWbHw?purpose=inline)

**Power supply**

Reliable 5 V, 2.5 A Micro-USB power supply.

[Vention USB Card Reader 2.0 3.0 TF SD Micro Type C OTG Converter For Smartphone PC Laptop Office | Shopee Philippines](https://images.openai.com/static-rsc-4/QG_O0AGqxRHSCVBZlf7O5hhEo366Txxozgh2jbY15Mz4hOZQ8gg9sj6XXLU2kioprAmSb0bTr5AFIqB7KqYHrtACWrWLQtSqJKyhdV6MkLF68SlHzzroZg7YFATlAla4idtMsyTVV8jBK6yNyPIvVOmpzPdCI3aDm8kiU_2SEsE?purpose=inline)

**MicroSD card reader**

For installing Raspberry Pi OS from your Windows laptop.

You don't need the 5-inch display, keyboard, mouse or sensors for the initial setup. You can control the Pi remotely from your laptop.

## **Step 1 — Install Raspberry Pi OS**

Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/?utm_source=chatgpt.com) on your Windows laptop.

[How to Use Your Raspberry Pi Headlessly with VS Code and SSH (No Monitor Needed)](https://images.openai.com/static-rsc-4/kbikrMBKCdYHqOpaftAu8diWHAKECyWC14YkfBCvNhrVARj-zUUikJuZkNq4kpO3Wmoh1LbzvZncCYWei1uh0Z9cKPJolCKWaFSp9Sm_GJy28NJWOExXSWAU8JIl7xk9xMoOUnERJClNDuvjmXtxArwbojtFDj4F8Vafv3Dmng0?purpose=inline)

[freecodecamp.org](https://www.freecodecamp.org/news/how-to-use-your-raspberry-pi-headlessly-with-vs-code-and-ssh/?utm_source=chatgpt.com)

Insert your microSD card and configure the following:

| Setting          | Recommended selection                 |
| ---------------- | ------------------------------------- |
| Device           | Raspberry Pi 3                        |
| Operating system | Raspberry Pi OS with desktop (64-bit) |
| Storage          | Your microSD card                     |
| Hostname         | `visteon-pi`                          |
| Username         | `visteon`                             |
| Password         | Your preferred password               |
| Wi-Fi            | Same network as your laptop           |
| Wireless country | India                                 |
| Time zone        | Asia/Kolkata                          |
| SSH              | Enabled                               |

I recommend the standard desktop edition because your teammate's Python GUI will eventually run on the Pi. Avoid the heavier full software edition.

If the SD card already contains a working OS, don't format it unnecessarily. Check the existing installation first.

## **Step 2 — Boot the Raspberry Pi**

Insert the microSD card into the Pi, connect the power supply and wait a few minutes for the first boot.

# **3. Connect your laptop to the Raspberry Pi**

Your development setup will look like this:

**Windows laptop**

VS Code · Codex · PowerShell

Wi-Fi / SSH

**Raspberry Pi 3B+**

Python backend · BlueZ · WebSocket

Bluetooth Low Energy

**Android smartphone**

Visteon Companion

Open PowerShell on your laptop and run:

```
ping visteon-pi.local
```

Then:

```
ssh visteon@visteon-pi.local
```

Enter the password you configured during installation.

If successful, your terminal should look something like:

```
visteon@visteon-pi:~ $
```

You are now executing commands directly on the Raspberry Pi from your laptop.

If the hostname doesn't resolve, use the Pi's IP address from your router's connected-device list.

# **4. Prepare the Raspberry Pi development environment**

Run these commands inside the Raspberry Pi SSH terminal.

### **Update the system**

```
sudo apt update
sudo apt upgrade -y
```

### **Install required tools**

```
sudo apt install -y python3 python3-pip python3-venv git bluez bluetooth
```

### **Verify the Raspberry Pi**

```
cat /proc/device-tree/model
echo
cat /etc/os-release
uname -m
free -h
hostname -I
```

### **Verify Bluetooth**

```
sudo systemctl enable --now bluetooth
systemctl status bluetooth --no-pager
```

Then:

```
bluetoothctl show
```

Check whether the Bluetooth controller is detected and powered.

```
bluetoothctl power on
```

The Raspberry Pi 3B+ has built-in BLE-capable Bluetooth hardware, so you should not need an external Bluetooth module for this project.

# **5. Connect VS Code directly to the Raspberry Pi**

Install the **Remote - SSH** extension in VS Code on your laptop.

[Remote development over SSH](https://images.openai.com/static-rsc-4/6ivAu2KX0nX-4Im1MV7EVbCV8z_f16RCMUNe6er47kFkwxYKJOg27OLPuU1oYP2A9BRstR8Ff9zG5pJtD3h6B9uYB3USU51NRD9_-KwIn-dzpncFS_GXZoRSTIAxbwk07oACdPIAMgqOmo23dV_pOmaqnKnqT6Hin0lz-LUeY5Y?purpose=inline)

[code.visualstudio.com](https://code.visualstudio.com/docs/remote/ssh-tutorial?utm_source=chatgpt.com)

Press `Ctrl + Shift + P` and select:

```
Remote-SSH: Connect to Host
```

Enter:

```
visteon@visteon-pi.local
```

Once connected, you can edit Raspberry Pi files, use its terminal and run Python code directly from your laptop.

This will be particularly useful for developing the BlueZ GATT server and hardware drivers.

# **6. Transfer your existing backend to the Raspberry Pi**

Your current project is located at:

```
C:\Users\mu2ce\Documents\ACADEMICS\Visteon_proj
```

You do not need to transfer the entire Flutter application to the Raspberry Pi.

| Component                     | Where it should run |
| ----------------------------- | ------------------- |
| Flutter source code           | Windows laptop      |
| Android APK                   | Smartphone          |
| FastAPI backend               | Raspberry Pi        |
| BLE GATT server               | Raspberry Pi        |
| Sensor drivers                | Raspberry Pi        |
| Python dashboard              | Raspberry Pi        |
| Shared protocol documentation | Both environments   |

Use Git or SCP to transfer the backend source code and integration files.

For example, if your backend directory is named `backend`, run this from Windows PowerShell:

```
cd "C:\Users\mu2ce\Documents\ACADEMICS\Visteon_proj"

scp -r .\backend visteon@visteon-pi.local:/home/visteon/
```

On the Raspberry Pi:

```
cd ~/backend

python3 -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

pip install -r requirements.txt
```

The directory name and dependency file must match your actual repository. Do not copy your Windows `.venv-visteon` virtual environment to Linux.

# **7. Run the backend on Raspberry Pi in simulation mode first**

This is the most important intermediate stage.

Do not connect physical sensors yet. Use your existing Swagger simulation values to verify that the backend works on the Raspberry Pi.

Your architecture should temporarily become:

**Swagger simulation**

74% fuel · 12.6 V · 48 km/h

**Raspberry Pi**

**Existing FastAPI backend**

Central vehicle state

**BlueZ GATT server**

BLE telemetry notifications

Real Bluetooth communication

**Existing Android app**

Simulated values received through real BLE

The exact backend startup command depends on your existing FastAPI entry point. A typical example is:

```
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Use the existing simulation-mode configuration from your repository.

From your laptop, open:

```
http://visteon-pi.local:8000/docs
```

Modify the simulated vehicle state using your existing PUT endpoint.

The network-accessible binding is for development testing. The final production backend can be restricted to localhost.

# **8. Establish real BLE communication**

Previously, your smartphone communicated with the laptop through HTTP and ADB reverse.

Now you can begin testing the actual production communication mechanism.

| Component                     | BLE responsibility         |
| ----------------------------- | -------------------------- |
| Raspberry Pi                  | Peripheral and GATT server |
| Smartphone                    | Central and GATT client    |
| Telemetry characteristic      | Pi → Phone                 |
| Navigation characteristic     | Phone → Pi                 |
| Acknowledgment characteristic | Pi → Phone, if implemented |

Your existing 16-byte telemetry packet and UUID definitions should be reused.

The BlueZ GATT server must read the same central vehicle state that Swagger modifies.

Once connected, changing fuel from 74% to 30% through Swagger should update the Android application through Bluetooth, without ADB reverse forwarding.

That will be your **first major hardware integration milestone**.

# **9. Give Codex this prompt now**

Use your existing Codex project conversation.

# Visteon Project — Raspberry Pi Integration Phase

I now have physical access to the Raspberry Pi 3B+.

The Android Flutter application and Python FastAPI simulation backend have already been developed.

The current backend supports:

- GET /api/v1/vehicle/state
- PUT /api/v1/dev/vehicle/state
- DELETE /api/v1/dev/vehicle/state
- WebSocket /ws/vehicle
- Swagger documentation at /docs

The Android application currently supports HTTP-based development communication through ADB reverse and has an existing BLE client implementation.

The project also has an existing shared 16-byte BLE telemetry protocol.

My Windows project directory is:

C:\Users\mu2ce\Documents\ACADEMICS\Visteon_proj

## Current objective

Deploy the existing backend to the Raspberry Pi and establish real bidirectional BLE communication between the Raspberry Pi and Android application.

Do not integrate physical sensors yet.

First, use the existing simulation backend running on the Raspberry Pi to verify the entire Bluetooth communication pipeline.

## Tasks

1. Inspect the complete existing repository and determine the actual implementation status of the backend, BLE client, BLE server, navigation protocol and integration preparation.
2. Identify the exact backend files and dependencies required for Raspberry Pi deployment.
3. Prepare Raspberry Pi-compatible installation instructions and deployment scripts.
4. Preserve the existing Windows development environment and Swagger simulation endpoints.
5. Ensure the backend can run on Raspberry Pi OS in simulation mode without requiring physical sensors.
6. Implement or complete the production BlueZ D-Bus GATT peripheral server using the existing BLE service UUIDs, characteristic UUIDs and 16-byte telemetry protocol.
7. Ensure the Raspberry Pi advertises the correct BLE service so that the existing Android application can discover it.
8. Connect the GATT telemetry characteristic to the existing authoritative backend vehicle state.
9. Ensure that modifying simulated vehicle values through Swagger automatically produces updated BLE telemetry notifications.
10. Verify compatibility between Python telemetry encoding and Dart telemetry decoding.
11. Ensure the Flutter application can explicitly select BLE production transport instead of the HTTP development transport.
12. Preserve the existing Flutter UI, navigation engine and simulation data source indication.
13. Implement or finalize the BLE navigation write characteristic and application-level acknowledgment mechanism.
14. Ensure navigation messages received from the smartphone update the central backend navigation state.
15. Publish the updated vehicle and navigation state through the existing /ws/vehicle endpoint for my teammate's Python dashboard.
16. Implement appropriate connection lifecycle management, stale data handling, reconnection and invalid packet handling.
17. Provide exact Windows PowerShell commands for transferring the backend to the Raspberry Pi using SSH or SCP.
18. Provide exact Raspberry Pi terminal commands for installing dependencies, configuring Bluetooth and starting the backend and BLE GATT service.
19. Provide instructions for connecting VS Code to the Raspberry Pi using Remote SSH.
20. Provide a step-by-step physical testing procedure for connecting the Android application to the Raspberry Pi.

## Required first integration test

The following pipeline must work before physical sensor integration:

Swagger simulation input → Raspberry Pi FastAPI backend → Central vehicle state → BLE GATT notification → Android Flutter application.

Use these initial simulation values:

- Fuel: 74%
- Battery voltage: 12.6 V
- Simulated speed: 48 km/h
- Driving mode: Eco
- Accelerator: Released
- Ambient light: Bright
- Display theme: Day

The Android application must clearly identify these readings as simulated, even though they are received through a real Bluetooth connection.

## Required second integration test

Smartphone navigation engine → BLE navigation write → Raspberry Pi GATT server → Central navigation state → WebSocket output.

Verify that upcoming maneuver, distance to next turn and navigation status can be transmitted correctly.

## Required third integration test

Connect a standalone Python WebSocket test client to the Raspberry Pi backend and verify that it receives the same vehicle and navigation state.

This will prepare the interface for my teammate's independently developed Python instrument cluster dashboard.

## Restrictions

- Do not redesign the Android application.
- Do not remove the existing HTTP development transport.
- Do not change existing BLE UUIDs unnecessarily.
- Do not create a separate dashboard.
- Do not introduce React, cloud services or databases.
- Do not connect physical sensors yet.
- Do not invent GPIO pin assignments or ADC specifications.
- Do not claim hardware verification unless the relevant test has actually been performed.
- Do not make simulated readings appear as real physical measurements.

## Expected output

Perform the actual implementation wherever possible.

Provide:

- Files created and modified.
- Raspberry Pi deployment instructions.
- Exact backend startup command.
- Exact BLE server startup command.
- Android BLE transport selection instructions.
- Updated APK if necessary.
- BLE protocol compatibility results.
- WebSocket integration instructions.
- Physical testing checklist.
- Remaining blockers.

If direct access to the Raspberry Pi is unavailable from your execution environment, prepare the necessary code and give me the exact commands to execute through SSH.

The immediate goal is to achieve real Bluetooth communication between my Raspberry Pi and Android application while continuing to use simulated vehicle inputs.

Physical sensor integration will be the next phase.

# **10. What to do after BLE works**

Once the simulated data is successfully received over Bluetooth, begin connecting your hardware individually.

Planned hardware connections — not a wiring diagram

I would integrate the sensors in this order:

| Order | Component              | Test                            |
| ----- | ---------------------- | ------------------------------- |
| 1     | Accelerator button     | GPIO input and speed simulation |
| 2     | Eco/Sport button       | Driving mode switching          |
| 3     | External ADC           | Verify analog readings          |
| 4     | Fuel potentiometer     | Calibrate 0–100%                |
| 5     | LDR                    | Automatic day/night switching   |
| 6     | Battery voltage sensor | Voltage scaling and calibration |
| 7     | Display                | Run teammate's Python dashboard |

Never connect a 12 V battery signal directly to the Raspberry Pi GPIO or ADC. The voltage sensor's output range, ADC input limits and grounding must be verified before wiring.

# **11. Your immediate target**

For now, concentrate on these four things:

**Raspberry Pi accessible through SSH**

Control the Pi from your laptop.

**Swagger backend running on Raspberry Pi**

Existing simulation environment migrated.

**Android application connected through BLE**

No USB or ADB forwarding required for telemetry.

**Simulated vehicle readings updating on your phone**

Proof that the production communication architecture works.

I have deliberately prioritized Bluetooth integration before sensor integration. The actual backend entry point, BlueZ implementation status, ADC model and hardware pin assignments still need confirmation.

**Before we start, does your Raspberry Pi already have Raspberry Pi OS installed on its microSD card, or have you just received the board?**

Based on that, we can proceed step by step from your actual current setup without doing unnecessary work.