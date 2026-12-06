# **Visteon Smart Digital Instrument Cluster**

## **Project overview, Android application, architecture and integration plan**

## **1. Project overview**

The Visteon Smart Digital Instrument Cluster is an automotive embedded systems project that integrates a Raspberry Pi-based digital instrument cluster with an Android companion application through Bluetooth Low Energy (BLE).

The system is designed to collect vehicle-related information from physical sensors, process it through a centralized Python backend, and display the information on both a digital instrument cluster and a smartphone application.

Additionally, the smartphone acts as a navigation provider, transmitting real-time turn-by-turn navigation instructions to the instrument cluster.

The project combines several engineering domains:

- Embedded systems and sensor interfacing.
- Automotive Human-Machine Interface (HMI).
- Android application development.
- Bluetooth Low Energy communication.
- Backend software development.
- Real-time data synchronization.
- GPS and navigation systems.
- Hardware and software integration.

The primary architectural objective is to develop a modular system in which the hardware, backend, mobile application and instrument cluster dashboard can be developed independently and integrated through standardized communication interfaces.

## **2. Visteon Companion — Android application**

The Android application, **Visteon Companion**, acts as a smartphone extension of the vehicle's digital instrument cluster.

It is developed using Flutter and Dart, providing a modern, responsive interface for monitoring vehicle information and providing navigation guidance to the instrument cluster.

Conceptual representation of the application — not an actual screenshot

#### **VISTEON**

Vehicle overview

Simulated (test)

Battery voltage

# **12.6 V**

Vehicle speed

# **48 km/h**

Driving mode

ECO

Start navigation

#### **VISTEON**

Vehicle overview

Simulated (test)

Battery voltage

# **12.6 V**

Vehicle speed

# **48 km/h**

Driving mode

ECO

Start navigation

Light mode

Dark mode

### **2.1 Application design philosophy**

The application follows a minimal, professional automotive design language inspired by Visteon's digital cockpit products.

**White — Primary light theme**

Clean and minimal daytime interface

\#FFFFFF

**Black — Primary dark theme**

Low-distraction nighttime interface

\#000000

**Visteon orange — Secondary color**

Primary actions, gauges and highlights

\#F58220

**Blue — Tertiary color**

Connectivity and supporting information

Representative shade

The design emphasizes smooth transitions, clear typography, responsive layouts, intuitive controls and minimal visual clutter.

### **2.2 Vehicle monitoring**

The application is designed to receive and display the following vehicle parameters.

| Parameter          | Description                     | Final data source              |
| ------------------ | ------------------------------- | ------------------------------ |
| Fuel level         | Remaining fuel percentage       | Potentiometer through ADC      |
| Battery voltage    | Measured voltage in volts       | Voltage sensor through ADC     |
| Vehicle speed      | Simulated vehicle speed in km/h | Accelerator processing logic   |
| Driving mode       | Eco or Sport                    | Physical mode button           |
| Accelerator status | Pressed or released             | Physical push button           |
| Ambient light      | Surrounding light condition     | LDR sensor                     |
| Cluster theme      | Day or night                    | Backend light-processing logic |
| Connection status  | Communication availability      | HTTP or BLE transport          |

The application is designed to consume vehicle information rather than independently calculate sensor readings.

The Raspberry Pi backend will ultimately be responsible for processing and validating these values.

### **2.3 Navigation system**

The smartphone serves as the navigation processing unit of the complete instrument cluster system.

The navigation subsystem is intended to support:

- Smartphone GPS location.
- Interactive Google Maps.
- Destination search and selection.
- Route calculation and preview.
- Turn-by-turn navigation.
- Upcoming maneuver information.
- Distance to the next turn.
- Route recalculation.
- Navigation start and end status.
- Remaining distance and ETA, where available from the navigation provider.

The smartphone processes navigation information and transmits the relevant instructions to the Raspberry Pi.

Upcoming maneuver

# **250 m**

**Turn right**

Smartphone

Cluster

Illustrative navigation message for the final integrated system.

The instrument cluster does not need to independently run Google Maps or calculate navigation routes. It only needs to receive and display the relevant guidance information.

This reduces the computational workload on the Raspberry Pi 3B+.

You have reported that the Android application is completed. However, the individual navigation functions and their transmission to the backend have not been independently verified here.

# **3. Complete system architecture**

The project follows a modular, layered architecture with a centralized backend acting as the single source of truth.

FINAL SYSTEM ARCHITECTURE

**Physical hardware layer**

Fuel potentiometer

Voltage sensor

LDR sensor

**External ADC**

Analog-to-digital conversion

Accelerator button

Eco/Sport button

ADC interface + GPIO

**Raspberry Pi 3B+**

Central processing unit

**Hardware abstraction layer**

Sensor drivers and GPIO interfaces

**Vehicle processing layer**

Calibration · Filtering · Speed simulation · Theme logic

**Central vehicle and navigation state**

Single source of truth

**BlueZ GATT**

BLE peripheral

**FastAPI**

Local WebSocket

Wireless BLE

**Android application**

Flutter / Dart

Vehicle monitoring

GPS and navigation

BLE central

Local WebSocket

**Instrument cluster**

Python GUI

Vehicle instrumentation

Navigation guidance

5-inch display

This is the planned final architecture, not a representation of hardware that has already been integrated.

## **4. Technology stack**

| Component                         | Technology                               |
| --------------------------------- | ---------------------------------------- |
| Mobile application                | Flutter                                  |
| Mobile programming language       | Dart                                     |
| State management                  | Riverpod — selected architecture         |
| Mobile BLE communication          | flutter_blue_plus                        |
| Navigation                        | Google Maps / Navigation SDK integration |
| Backend programming language      | Python                                   |
| Backend framework                 | FastAPI                                  |
| API testing                       | Swagger UI                               |
| Development communication         | HTTP REST API                            |
| Dashboard communication           | WebSocket                                |
| Production wireless communication | Bluetooth Low Energy                     |
| Raspberry Pi Bluetooth stack      | BlueZ and D-Bus                          |
| Embedded computer                 | Raspberry Pi 3B+                         |
| Instrument cluster GUI            | Python-based GUI                         |
| Hardware interfaces               | GPIO and external ADC                    |
| Development environment           | Windows, PowerShell and VS Code          |
| AI-assisted development           | Codex                                    |
| Android deployment                | APK and ADB                              |

The system does not require cloud infrastructure, a database or a remote server for vehicle telemetry communication.

Internet connectivity may still be required by the smartphone's navigation provider.

# **5. Android application software architecture**

The application architecture is intended to separate presentation, application logic, communication and external services.

**Presentation layer**

Home · Vehicle information · Navigation · SettingsFlutter widgets, themes and animations

**Application and state management layer**

Riverpod · Connection state · Telemetry state · Navigation state

**Repository and domain layer**

Shared vehicle models · Navigation models · Transport abstraction

**HTTP adapter**

Development mode

**BLE adapter**

Production mode

**External systems**

FastAPI backend · Raspberry Pi · GPS · Navigation provider

### **Why this architecture is important**

The application UI should not need to know whether vehicle data originates from a laptop simulation or actual Raspberry Pi sensors.

Both communication transports should provide the same normalized vehicle state to the application.

Consequently, when transitioning from development to production, only the communication transport needs to change. The user interface and application logic can remain unchanged.

This transport-independent architecture is a key objective of the integration-readiness phase.

# **6. Current development architecture — completed so far**

Since the Raspberry Pi and physical sensors are not currently available, the Windows laptop temporarily acts as the vehicle backend.

You have already established a simulation-based development environment that allows vehicle parameters to be modified manually through Swagger.

CURRENT DEVELOPMENT SYSTEM

**Windows laptop**

**Swagger UI**

[http://localhost:8000/docs](http://localhost:8000/docs?utm_source=chatgpt.com)Manual simulated vehicle inputs

PUT request

**Python FastAPI backend**

Simulation mode

**Shared vehicle state**

Fuel · Voltage · Speed · Mode · Theme

HTTP REST API

WebSocket

ADB reverse

**Visteon Companion**

Android smartphone

Development path established

/ws/vehicle

**Python dashboard**

Teammate's application

Integration planned

### **6.1 Simulation backend**

The backend runs in simulation mode and provides a centralized vehicle state that can be modified through HTTP requests.

The latest reported simulation state contains:

Fuel level

# **74%**

Battery

# **12.6 V**

Speed

# **48**

km/h

Driving mode

## **Eco**

Ambient light

## **Bright**

Cluster theme

## **Day**

These are explicitly simulated test values, not physical vehicle measurements.

### **6.2 Existing API endpoints**

| Method    | Endpoint                    | Purpose                             |
| --------- | --------------------------- | ----------------------------------- |
| GET       | `/api/v1/vehicle/state`     | Retrieve current vehicle state      |
| PUT       | `/api/v1/dev/vehicle/state` | Modify simulated vehicle state      |
| DELETE    | `/api/v1/dev/vehicle/state` | Clear simulated test values         |
| WebSocket | `/ws/vehicle`               | Stream vehicle state to subscribers |
| GET       | `/docs`                     | Swagger interactive documentation   |

### **6.3 Current vehicle data structure**

The existing simulation API accepts the following JSON structure:

```
{
  "fuel_percent": 74,
  "battery_voltage": 12.6,
  "simulated_speed_kmh": 48,
  "driving_mode": "eco",
  "accelerator_pressed": false,
  "ambient_light_condition": "bright",
  "display_theme": "day"
}
```

This structure represents the common vehicle information that the mobile application and instrument cluster dashboard are intended to consume.

The final WebSocket schema may include additional metadata such as timestamps, availability and navigation state. Its exact structure must be confirmed from the backend implementation.

### **6.4 Current Android communication**

The smartphone communicates with the backend using HTTP through Android Debug Bridge reverse port forwarding.

```
adb reverse tcp:8000 tcp:8000
```

This allows the Android application to access the backend running on the laptop through the phone's localhost address.

The application periodically polls the vehicle state endpoint and updates its displayed values.

The updated APK also includes a **Simulated (test)** indicator to distinguish simulated data from actual hardware readings.

According to your latest development report, backend readback and Android port forwarding have been verified. Actual rendering of the updated simulation values on the smartphone remains to be checked.

# **7. Bluetooth Low Energy communication**

BLE is the intended production communication mechanism between the smartphone and Raspberry Pi.

Unlike the current HTTP-based development communication, the final system will not require a USB cable or ADB forwarding.

### **BLE device roles**

| Raspberry Pi                 | Android smartphone           |
| ---------------------------- | ---------------------------- |
| BLE peripheral               | BLE central                  |
| GATT server                  | GATT client                  |
| Advertises vehicle service   | Scans for compatible devices |
| Publishes telemetry          | Receives telemetry           |
| Receives navigation messages | Sends navigation messages    |
| Generates acknowledgments    | Processes acknowledgments    |

### **Bidirectional communication**

**Raspberry Pi**

GATT server

**Android**

GATT client

### **7.1 Vehicle telemetry protocol**

The existing project reportedly defines a compact **16-byte BLE telemetry packet** with stable service and characteristic UUIDs.

The binary protocol is intended to minimize communication overhead compared with transmitting large JSON messages over Bluetooth.

The backend encodes the processed vehicle state into the binary packet, and the mobile application decodes it into the shared vehicle model.

The exact byte offsets, scaling factors, UUIDs and field definitions must be preserved and documented during integration preparation.

### **7.2 Navigation communication protocol**

The navigation protocol will operate in the opposite direction.

The smartphone sends the upcoming maneuver, distance to the maneuver and navigation status to the Raspberry Pi.

The Raspberry Pi validates the message, updates the central navigation state and forwards the updated state to the dashboard through WebSocket.

Application-level acknowledgments are planned so that the smartphone can distinguish between a successful Bluetooth write and successful acceptance of the navigation message by the backend.

### **7.3 Current BLE implementation status**

Mobile-side BLE scanning, permissions, connection handling, service discovery and telemetry notification handling were previously reported as implemented.

The Raspberry Pi-side BlueZ GATT server and physical end-to-end BLE communication still require implementation or verification during the integration phase.

# **8. Python backend architecture**

The backend is the central coordination component of the complete project.

It is responsible for receiving vehicle information, processing it, maintaining the current state and distributing it to connected interfaces.

**Simulation adapter**

Currently used

**Hardware adapter**

Future implementation

**Vehicle processing**

Validation · Calibration · Speed logic · Mode logic · Light classification

**Central state store**

Vehicle state + Navigation state

**HTTP**

Development

**WebSocket**

Dashboard

**BLE**

Production

### **Single source of truth**

One of the most important architectural decisions is maintaining a single authoritative vehicle state.

The Android application and Python dashboard should not independently calculate fuel percentage, battery voltage, vehicle speed or driving mode.

Instead, both should consume the processed values from the common backend.

This ensures that the same vehicle information is displayed consistently across both interfaces.

### **Simulation and hardware modes**

| Feature                    | Simulation mode          | Hardware mode          |
| -------------------------- | ------------------------ | ---------------------- |
| Input source               | Swagger API              | Physical sensors       |
| Operating platform         | Windows or Linux         | Raspberry Pi           |
| Physical sensors required  | No                       | Yes                    |
| Manual state modification  | Enabled                  | Disabled               |
| Data source                | Explicitly simulated     | Physical hardware      |
| Mobile communication       | HTTP development adapter | BLE production adapter |
| Dashboard communication    | WebSocket                | WebSocket              |
| Central state architecture | Shared                   | Shared                 |

The transition between these modes should not require rewriting the Android application or dashboard.

# **9. Instrument cluster dashboard**

The instrument cluster dashboard is being developed independently by your teammate using Python.

It will eventually run on the Raspberry Pi and display information on a 5-inch screen.

#### **VISTEON**

ECO

Fuel

**74%**

Battery

**12.6 V**

## **250 m**

Turn right

SIMULATION PREVIEW

Illustrative instrument cluster concept, not your teammate's actual dashboard.

### **Dashboard communication**

The dashboard is planned to connect to:

```
ws://127.0.0.1:8000/ws/vehicle
```

Because the backend and dashboard will run on the same Raspberry Pi, they can communicate locally without depending on Wi-Fi or Bluetooth.

The dashboard is expected to receive vehicle and navigation information in real time through WebSocket messages.

### **Separation of responsibilities**

| Your development scope             | Teammate's development scope         |
| ---------------------------------- | ------------------------------------ |
| Android companion application      | Python dashboard GUI                 |
| Navigation processing              | Speedometer visualization            |
| Mobile BLE communication           | Fuel and battery visualization       |
| Backend communication architecture | Driving mode indicators              |
| Shared data models                 | Day/night dashboard appearance       |
| Integration protocol               | Navigation instruction visualization |
| Backend simulation environment     | Dashboard animations and layout      |

Both applications can be developed independently because they share a common backend communication contract.

# **10. Planned hardware architecture**

The Raspberry Pi 3B+ will act as the main embedded processing unit.

[Raspberry Pi 3 Model B+ - The Pi Hut](https://images.openai.com/static-rsc-4/HDFr-uWGru0moY_7_SU5imsBNIhLMEpDVmHJa_3LusxgVYOSVlXXECXUDv4pHc_NGCA-w7KRSbv0jRW1Loi618e-X4Iw71tXttYuN8T0f3jebNA0FPHWfziJMOxXARZchpXf3xtjTfzwvgdRE2406S5DZZxcBeZ73szl_G04uQw?purpose=inline)

**Raspberry Pi 3B+**

Central processing, sensor interfacing, backend execution, BLE communication and dashboard execution.

[5" Resistive Touch Screen LCD for Raspberry Pi - RobotShop](https://images.openai.com/static-rsc-4/B8Q8ArOX7H-dZNI7mN6t-u4ukToBv7NFTIp0idObwarF-7IyXA5MrLp0E18psgd_ZMQ269N9x_4fO4alA_32JVSoRvdL492D457lxtlwHtIXUGBhC4N4EEh6LTmC_Pd7pbhdAfzLLYwZMB5wVlPOIctkwk6STFv5NNeC2mMFtQA?purpose=inline)

**5-inch display**

Displays the Python-based instrument cluster. The proposed resolution is 800 × 480, subject to the actual display specifications.

[ADS1115 ADC Module 16Bit 4 channels for Raspberry Pi](https://images.openai.com/static-rsc-4/ihWt59WmHNMhInmoL8CIHhGJYpJJjOnA0Zegfkp8_-872qDmHrROvAv8-_-WRAsQ17lkSsW83WFFiKu2gVS7MT7Mi_95R4VRhLI2McHjiUR8REibTDMP02LALIP2CJL42jNQRKrnkSDRIhrrh-rc138duWMMSVG4bo7tXVNSLE8?purpose=inline)

**External ADC**

Converts analog sensor signals into digital values. The exact ADC model is yet to be confirmed.

[WH148 Rotary Potentiometer 3pin -suitable for volume control](https://images.openai.com/static-rsc-4/lZceDJouWSGzN8yh6O1ZETPm_JHEEOQlpJdL3b-aAMKTQPGIk8lm-xAg-pN7SlQIjaJGEfnjuHKL6xkRoNppEQ6uXxVJDd8Q8W6yIfPzxDD_31YXArlcB01iVzd4fDeWNaZM3Ilab74WjWoXW4fLWr1JZTFuVWeaGJREbXoCrh4?purpose=inline)

**Fuel potentiometer**

Represents varying fuel levels through an analog signal.

[DIYables Voltage Sensor DC 0-25V for Arduino, ESP32, ESP8266, Raspberry Pi](https://images.openai.com/static-rsc-4/bKY3kz2rQh704Aa8KKSp5P6bgfNcPngWdRhHEU7V3i78QV370lVDDnLuA69SpJR3_PgARRxLlaLusTP4XS18x53g5GDyPxAwqCrz-h1QzIUCPEGRDUDna8r3rLsgZF86ILi2I-1NL615dZUAI1LyM0YMVyGZNVtPQObLp4oruNs?purpose=inline)

**Battery voltage sensor**

Measures battery voltage through a suitably scaled analog input.

[Photoresistor (LDR): Structure, Types, Working Principle, and Specifications](https://images.openai.com/static-rsc-4/Nc4x8XuTndH1NI3T9EfMm4-A-3hvCz5hUbfVx_-lCRzql4bJVbpeyF27VOlYMvif63rUiNvJlZ21PvfEw6SdoRpJDvw2qnW4nHErIgEd6l2khNvoWspa_b-VADU05Y_F8gmqBuFcDNGId97iimd4fPn5k-gYDjUzAU-_Z5ls8q4?purpose=inline)

**Light-dependent resistor**

Detects ambient light conditions for automatic day/night instrument cluster switching.

[Buy 12x12x4mm Tactile Push Button at electronifyindia.com – ElectronifyIndia](https://images.openai.com/static-rsc-4/jzZfuv29dVYwDTEuIyGwmgwZ4yEf-humgRcXhniTV1sXTZrgru04PaHiWgoVgPXZe-SDeDXMhYA83X254rrYrr0pX_bGTupj0lmKpsc45PYOA6a5xZifEyF_MgCiZbZS7sx0dTkRpSHn8pfjpWBakkROJUt7b0yeRESITS1mUMM?purpose=inline)

**Push buttons**

One button simulates accelerator input, while another switches between Eco and Sport driving modes.

The hardware images are representative references, not confirmed component selections.

### **Hardware processing responsibilities**

| Input              | Processing                               | Output          |
| ------------------ | ---------------------------------------- | --------------- |
| Fuel potentiometer | ADC conversion and calibration           | Fuel percentage |
| Voltage sensor     | ADC conversion and voltage scaling       | Battery voltage |
| Accelerator button | Debouncing and speed simulation          | Vehicle speed   |
| Mode button        | Debouncing and mode switching            | Eco/Sport       |
| LDR                | Light classification and threshold logic | Day/night theme |

The Raspberry Pi does not contain native analog input pins, so an external ADC is necessary for analog sensor acquisition.

GPIO assignments, ADC channels, voltage scaling and calibration parameters will be determined during physical hardware integration.

# **11. End-to-end operational workflow**

## **Scenario A — Vehicle telemetry**

1. Physical sensors generate analog and digital signals.
2. The external ADC and GPIO interfaces acquire the signals.
3. The Raspberry Pi processes and validates the readings.
4. The central backend updates the vehicle state.
5. The backend encodes telemetry into the BLE packet.
6. The smartphone receives the packet through BLE notifications.
7. The Python dashboard receives the same state through WebSocket.
8. Both interfaces display consistent vehicle information.

## **Scenario B — Smartphone navigation**

1. The user selects a destination in Visteon Companion.
2. The smartphone obtains its location and calculates a route.
3. The navigation engine generates the upcoming maneuver and distance.
4. The smartphone transmits navigation information through BLE.
5. The Raspberry Pi receives and validates the navigation message.
6. The backend updates the central navigation state.
7. The Python dashboard receives the updated state through WebSocket.
8. The instrument cluster displays the upcoming turn and distance.

## **Scenario C — Current simulation testing**

1. The developer opens Swagger on the Windows laptop.
2. Simulated vehicle parameters are modified through the PUT endpoint.
3. The FastAPI backend updates the central vehicle state.
4. The Android application polls the backend through ADB reverse forwarding.
5. The application is expected to update its vehicle information.
6. The dashboard can independently subscribe to the same backend through WebSocket.

# **12. Project development progress**

Based on your reported implementation progress, the project currently stands at the following stage.

| Component                              | Status                    |
| -------------------------------------- | ------------------------- |
| Project concept and requirements       | Completed                 |
| Overall system architecture            | Defined                   |
| Android UI/UX design                   | Completed                 |
| Flutter application development        | Reported complete         |
| Light and dark themes                  | Implemented               |
| Mobile BLE client                      | Reported implemented      |
| Shared 16-byte telemetry protocol      | Defined                   |
| Python FastAPI backend                 | Implemented               |
| Central vehicle state                  | Implemented               |
| Swagger simulation API                 | Implemented               |
| Backend state readback                 | Verified                  |
| Android ADB reverse communication      | Verified                  |
| Simulation data source label           | Implemented               |
| Android APK generation                 | Completed                 |
| Actual simulated readings on phone     | Verification pending      |
| Navigation end-to-end verification     | Not confirmed             |
| Dashboard WebSocket endpoint           | Reported available        |
| Final dashboard integration contract   | Preparation planned       |
| Python instrument cluster dashboard    | Teammate's responsibility |
| Hardware abstraction layer             | Preparation planned       |
| Raspberry Pi BlueZ GATT server         | Pending                   |
| Physical sensor drivers                | Pending                   |
| Raspberry Pi deployment                | Pending                   |
| Complete hardware-software integration | Pending                   |

The master integration-readiness prompt has been prepared for Codex, but its requested changes should not be considered completed until Codex implements and tests them.

# **13. Future integration plan**

1. **Phase 1 — Android application development**

   Reported complete

   Develop the Flutter application, vehicle monitoring interface, themes, navigation functionality and mobile communication capabilities.
2. **Phase 2 — Backend simulation environment**

   Implemented

   Establish the FastAPI backend, shared vehicle state, Swagger simulation controls and HTTP communication with the smartphone.
3. **Phase 3 — Integration readiness**

   Current phase

   Finalize communication adapters, shared data contracts, BLE protocols, hardware abstraction, navigation transmission, automated tests and deployment documentation.
4. **Phase 4 — Independent dashboard integration**

   Connect the teammate's Python dashboard to the existing simulation backend. Verify consistent telemetry and navigation data between the smartphone and dashboard.
5. **Phase 5 — Raspberry Pi hardware integration**

   Connect the ADC, fuel potentiometer, voltage sensor, LDR and push buttons. Implement and calibrate physical sensor drivers.
6. **Phase 6 — Production BLE communication**

   Deploy the BlueZ GATT server on the Raspberry Pi. Establish real Bluetooth communication with the smartphone and verify bidirectional data transmission.
7. **Phase 7 — Final system integration**

   Run the backend and Python dashboard on the Raspberry Pi. Switch the Android application to production BLE transport and verify the complete system.
8. **Phase 8 — Validation and demonstration**

   Test sensor accuracy, speed simulation, mode switching, automatic themes, navigation guidance, disconnection recovery, system performance and automatic startup.

# **14. Transition from development to production**

The primary advantage of the current architecture is that the majority of software development can be completed before the physical hardware becomes available.

**Current system**

Software development

Swagger simulation

Windows backend

HTTP / ADB

Flutter app

**Final system**

Hardware deployment

Physical sensors

Raspberry Pi backend

BLE GATT

Same Flutter app

| Component               | What changes during integration?                |
| ----------------------- | ----------------------------------------------- |
| Android UI              | No major changes expected                       |
| Navigation engine       | No major changes expected                       |
| Mobile communication    | HTTP replaced by BLE                            |
| Backend platform        | Windows replaced by Raspberry Pi OS             |
| Vehicle data source     | Simulation replaced by physical sensors         |
| Central vehicle state   | Same architecture                               |
| Dashboard communication | Same WebSocket interface                        |
| Dashboard GUI           | Same independently developed Python application |
| Hardware processing     | Actual drivers and calibration added            |

This is the intended benefit of separating the hardware input layer, communication layer and presentation layer.

# **15. Final project objectives**

The completed system should demonstrate:

- A functional Raspberry Pi-based digital instrument cluster.
- Real-time physical sensor acquisition and processing.
- Wireless vehicle telemetry communication using BLE.
- A professional Android companion application.
- Smartphone-based turn-by-turn navigation on the instrument cluster.
- Automatic day/night theme switching.
- Eco/Sport driving mode selection.
- Accelerator-based vehicle speed simulation.
- Consistent vehicle information across the smartphone and dashboard.
- Reliable communication and disconnection handling.
- Modular hardware and software architecture.
- Independent development and integration of multiple software components.

# **16. Project abstract**

The following description can be used in your project report, presentation or technical documentation.

## Visteon Smart Digital Instrument Cluster with Android Companion Application

The Visteon Smart Digital Instrument Cluster is an embedded automotive Human-Machine Interface system designed to integrate vehicle telemetry, smartphone connectivity and navigation guidance into a unified digital cockpit platform.

The proposed system utilizes a Raspberry Pi 3B+ as its central processing unit, interfacing with physical sensors and digital inputs to acquire vehicle parameters such as fuel level, battery voltage, simulated vehicle speed, driving mode and ambient light conditions. A Python-based backend developed using FastAPI processes these inputs and maintains a centralized vehicle state that serves as the authoritative source of information for the entire system.

An Android companion application, Visteon Companion, has been developed using Flutter and Dart. The application provides a modern automotive-inspired user interface with light and dark themes, vehicle monitoring capabilities and smartphone-based navigation functionality. The production architecture utilizes Bluetooth Low Energy for bidirectional communication between the smartphone and Raspberry Pi. Vehicle telemetry is transmitted from the Raspberry Pi to the smartphone, while navigation instructions generated by the smartphone are transmitted to the instrument cluster.

The instrument cluster dashboard is independently developed using Python and communicates with the centralized backend through a local WebSocket interface. This architecture enables consistent vehicle information to be displayed across both the smartphone application and instrument cluster without duplicating vehicle processing logic.

At the current development stage, the Android application and simulation-based FastAPI backend have been developed. A Swagger-based simulation interface allows vehicle parameters to be modified and tested without requiring the Raspberry Pi or physical sensors. The smartphone communicates with the development backend through HTTP using Android Debug Bridge reverse port forwarding.

The system follows a modular architecture that separates hardware acquisition, vehicle processing, communication protocols and user interfaces. This enables independent development and testing of the Android application, backend and instrument cluster dashboard before physical hardware integration.

The remaining development phase involves finalizing the communication contracts, integrating physical sensor drivers, deploying the backend and BLE GATT server on the Raspberry Pi, connecting the Python dashboard and validating complete end-to-end system functionality.

The project aims to demonstrate a scalable, efficient and interconnected automotive digital cockpit solution that combines embedded systems, wireless communication, mobile application development and real-time navigation assistance.

## **17. Your individual contribution so far**

Your work is not limited to developing an Android application. You have also been establishing the software integration architecture for the entire instrument cluster system.

Your contribution includes the mobile application, automotive UI/UX design, backend simulation environment, vehicle communication architecture, mobile BLE implementation, shared telemetry protocol, navigation integration planning and preparation of the communication interface for your teammate's dashboard.

**Your current achievement is establishing a software-first development environment in which the mobile application and backend can be developed and tested without waiting for the physical hardware.**

The next objective is to convert this development environment into a hardware-integrated embedded automotive system while preserving the existing software architecture.

**Documentation limitations:** This overview is based on our project discussions and your reported Codex implementation results, rather than a direct inspection of your repository. The application illustrations are conceptual, the hardware selections are provisional, and the proposed integration improvements, physical BLE communication, navigation synchronization and final sensor integration must still be verified.