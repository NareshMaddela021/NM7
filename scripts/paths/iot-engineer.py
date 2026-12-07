#!/usr/bin/env python3
"""IoT Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/iot-engineer.py            write both files
python3 scripts/paths/iot-engineer.py --verify   also run every Python/C question and check the numbers
"""

import json
import re
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

ROLE = "iot-engineer"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, gs):
    return [{"label": label, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in topics]} for label, topics in gs]


NPTEL = web("NPTEL (free IIT courses: Introduction to Internet of Things, Embedded Systems)", "https://nptel.ac.in/")
ARDUINO = web("Arduino documentation", "https://docs.arduino.cc/")
ESPIDF = web("ESP-IDF programming guide (Espressif, ESP32)", "https://docs.espressif.com/projects/esp-idf/en/latest/esp32/")
RNT = web("Random Nerd Tutorials (ESP32, ESP8266, Raspberry Pi projects)", "https://randomnerdtutorials.com/")
SPIESS = yt("Andreas Spiess", "AndreasSpiess")
DRONEBOT = yt("DroneBot Workshop", "Dronebotworkshop")
TECHIESMS = yt("techiesms", "techiesms", "Hindi")
HIVEMQ = web("HiveMQ MQTT Essentials", "https://www.hivemq.com/mqtt/")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Electronics and sensor basics", time="3 weeks",
    note="Get an ESP32 board, a breadboard, jumper wires, a DHT22 or BME280 sensor, a relay module and a multimeter.",
    groups=groups(1, [("Core", ["Voltage, current and Ohm's law", "Breadboards and wiring", "Digital vs analog signals", "Common sensors (temperature, humidity, motion, light)",
                                "Actuators (relays, motors, buzzers)", "Power supplies and batteries", "Using a multimeter"]),
                      ("Advanced", ["Voltage dividers and level shifting", "Transistor and relay driver circuits", "Battery life calculation"])]),
    tips=dict(pro=["Read each sensor's datasheet: supply voltage, interface, accuracy and current draw.", "Measure what your circuit really draws with a multimeter before trusting a battery estimate."],
              avoid=["Switching mains (230 V) loads on a breadboard; use a proper relay board and enclosure, and get help.", "Feeding 5 V signals into 3.3 V ESP32 pins."],
              edge=["Choosing sensors by accuracy and cost for a real product", "Solar charging for field devices"]),
    resources=[NPTEL, yt("GreatScott!", "greatscottlab"), DRONEBOT, yt("ALL ABOUT ELECTRONICS", "ALLABOUTELECTRONICS")]))
S.append(dict(n=2, title="Programming for IoT", time="4 weeks",
    groups=groups(2, [("Core", ["C/C++ for Arduino", "Variables, loops and functions", "Pins, digitalRead and analogRead", "Serial monitor debugging", "Python basics", "Libraries and package managers", "Git basics"]),
                      ("Advanced", ["Non-blocking code with millis()", "Interrupts on microcontrollers", "MicroPython"])]),
    tips=dict(pro=["Learn enough C/C++ for the device and enough Python for the server and scripts.", "Print readings to the serial monitor at every step when something does not work."],
              avoid=["Using delay() everywhere so the board cannot react to anything else.", "Keeping Wi-Fi passwords inside code you push to GitHub."],
              edge=["Writing your own small library for a sensor", "Unit-testing parsing code on your laptop"]),
    resources=[ARDUINO, web("MicroPython documentation", "https://docs.micropython.org/"), web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"),
               yt("CodeWithHarry", "CodeWithHarry", "Hindi"), DRONEBOT]))
S.append(dict(n=3, title="Microcontroller boards", time="4 weeks", milestone="IoT Intern, Embedded/IoT Trainee",
    groups=groups(3, [("Core", ["Arduino Uno", "ESP32 and ESP8266", "Raspberry Pi (Linux board)", "GPIO, PWM and ADC on ESP32", "Wi-Fi on ESP32", "Deep sleep and power saving", "Sensors over I2C and SPI"]),
                      ("Advanced", ["ESP-IDF and FreeRTOS on ESP32", "Raspberry Pi Pico", "Choosing a board for a product"])]),
    tips=dict(pro=["Use the ESP32 for most Wi-Fi projects: cheap, easy to buy in India and well documented.", "Use a Raspberry Pi when you need Linux, a camera or a local database."],
              avoid=["Powering motors from the board's 3.3 V pin.", "Leaving Wi-Fi on all the time in a battery device."],
              edge=["Moving from Arduino core to ESP-IDF for production firmware", "Measuring deep-sleep current in microamps"]),
    resources=[ESPIDF, ARDUINO, web("Raspberry Pi documentation", "https://www.raspberrypi.com/documentation/"), RNT, SPIESS, TECHIESMS]))
S.append(dict(n=4, title="Connectivity: Wi-Fi, BLE, LoRa and cellular", time="4 weeks",
    groups=groups(4, [("Core", ["Wi-Fi", "Bluetooth Low Energy", "LoRa and LoRaWAN", "Cellular IoT (NB-IoT, LTE-M, 4G modules)", "Zigbee and Thread", "Range, power and data-rate trade-offs", "IP addresses and ports basics"]),
                      ("Advanced", ["Gateways and edge devices", "Matter for smart homes", "Mesh networks"])]),
    tips=dict(pro=["Choose the radio from the use case: range, data size, power and who pays for the network.", "Test range in the real place: farms, basements and factories behave very differently."],
              avoid=["Picking Wi-Fi for a farm sensor 2 km from the nearest router.", "Sending big JSON every second over LoRa."],
              edge=["Running your own LoRaWAN gateway", "Using BLE to set up Wi-Fi credentials from a phone"]),
    resources=[web("The Things Network documentation (LoRaWAN)", "https://www.thethingsnetwork.org/docs/"), web("Bluetooth technology overview", "https://www.bluetooth.com/learn-about-bluetooth/tech-overview/"),
               SPIESS, NPTEL]))
S.append(dict(n=5, title="IoT protocols: MQTT, HTTP and more", time="4 weeks",
    groups=groups(5, [("Core", ["HTTP and REST for devices", "MQTT basics (broker, publish, subscribe)", "MQTT topics and wildcards", "MQTT QoS levels", "Retained messages and last will", "JSON payloads", "CoAP overview"]),
                      ("Advanced", ["Modbus for industrial IoT", "WebSockets", "OPC UA overview"])]),
    tips=dict(pro=["Run Mosquitto on your laptop or a Raspberry Pi and watch messages with a desktop MQTT client.", "Plan a clear topic structure early, like site/device/sensor."],
              avoid=["Using QoS 2 everywhere 'to be safe' on weak links.", "Leaving a public broker open with no username, password or TLS."],
              edge=["MQTT 5 features like message expiry", "Bridging Modbus meters to MQTT"]),
    resources=[web("MQTT.org", "https://mqtt.org/"), web("Eclipse Mosquitto (MQTT broker)", "https://mosquitto.org/"), HIVEMQ, SPIESS, TECHIESMS]))
S.append(dict(n=6, title="Cloud, data and dashboards", time="4 weeks", milestone="IoT Developer (fresher)",
    groups=groups(6, [("Core", ["IoT cloud platforms (AWS IoT Core, Azure IoT Hub)", "Device provisioning and certificates", "Storing time-series data (InfluxDB)", "Dashboards (Grafana, Node-RED)",
                                "Rules and alerts", "Mobile and web apps for IoT"]),
                      ("Advanced", ["Edge computing", "Digital twins (concept)", "Data cost and retention planning"])]),
    tips=dict(pro=["Start with Node-RED and Grafana on a Raspberry Pi, then move one project to AWS IoT Core or Azure IoT Hub.", "Store raw readings with timestamps in UTC; convert to IST only on screen."],
              avoid=["Sending every reading to the cloud when an average per minute is enough.", "Hard-coding cloud keys in firmware for all devices."],
              edge=["Sending alerts on WhatsApp or SMS through an approved API", "Down-sampling old data to save cost"]),
    resources=[web("AWS IoT documentation", "https://docs.aws.amazon.com/iot/"), web("Azure IoT documentation (Microsoft Learn)", "https://learn.microsoft.com/en-us/azure/iot/"),
               web("Node-RED documentation", "https://nodered.org/docs/"), web("Grafana documentation", "https://grafana.com/docs/"), web("InfluxDB documentation", "https://docs.influxdata.com/")]))
S.append(dict(n=7, title="Security and reliability", time="3 weeks",
    groups=groups(7, [("Core", ["Device identity and TLS", "Storing credentials safely", "OTA firmware updates", "Watchdogs and auto-recovery", "Network security for devices", "Logging and remote monitoring"]),
                      ("Advanced", ["Secure boot and flash encryption", "Threat modelling for IoT", "Compliance basics (BIS, WPC, DPDP Act)"])]),
    tips=dict(pro=["Give every device its own certificate or key so one leak does not expose all.", "Plan OTA updates from day one, with a way to roll back."],
              avoid=["Default passwords like admin/admin on devices or dashboards.", "OTA updates without checking the image signature."],
              edge=["ESP32 secure boot and flash encryption", "A device health dashboard: uptime, resets, signal strength"]),
    resources=[web("OWASP Internet of Things Project", "https://owasp.org/www-project-internet-of-things/"), ESPIDF, SPIESS]))
S.append(dict(n=8, title="Products, deployment and domains", time="3 weeks",
    groups=groups(8, [("Core", ["From prototype to PCB", "Enclosures and IP ratings", "Field installation and testing", "Smart agriculture and water", "Smart meters and utilities", "Industrial IoT (predictive maintenance)"]),
                      ("Advanced", ["Managing device fleets at scale", "Cost per device (BOM)", "TinyML on microcontrollers"])]),
    tips=dict(pro=["Visit a real site (a farm, a shop, a factory) and talk to the people who will use the device.", "Price the bill of materials in rupees early; it decides whether the product sells."],
              avoid=["Shipping a breadboard prototype to the field.", "Ignoring heat, dust and monsoon humidity in the enclosure design."],
              edge=["Designing for easy battery or SIM replacement in the field", "Edge AI for anomaly detection"]),
    resources=[web("KiCad (free PCB design)", "https://www.kicad.org/"), web("TensorFlow Lite for Microcontrollers", "https://ai.google.dev/edge/litert/microcontrollers/overview"), RNT, SPIESS]))
projects = [
    {"id": "s9-smart-irrigation-system", "title": "Smart irrigation system", "brief": "Soil moisture sensors on an ESP32 switch a pump relay, send data over MQTT and show it on a dashboard, with a manual override from the phone."},
    {"id": "s9-home-energy-monitor", "title": "Home energy monitor", "brief": "A current sensor and ESP32 measure a home's power use; data goes to InfluxDB and a Grafana dashboard with a daily units and rupees estimate."},
    {"id": "s9-lora-farm-weather-station", "title": "LoRa farm weather station", "brief": "A solar-powered node sends temperature, humidity and rain readings over LoRa to a gateway, then to the cloud; shows battery life numbers."},
    {"id": "s9-cold-chain-tracker", "title": "Cold-chain tracker", "brief": "A 4G or GPS tracker logs temperature and location of a medicine or milk box and sends an alert when the temperature crosses a limit."},
]
S.append(dict(n=9, title="Projects", time="5-6 weeks", milestone="IoT Engineer (fresher), IoT Developer",
    note="A project ticks only when you add its GitHub link and a demo video or dashboard link.", demoLabel="Demo video or dashboard link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Show the device, the data flow diagram and the live dashboard in a 2-minute video.", "Add numbers: battery life, message rate, range, cost per device."],
              avoid=["Projects that only blink an LED from a phone app.", "Keys and Wi-Fi passwords in the repo."],
              edge=["Run one device in a real place for a week and share the graphs", "A small PCB for one project"]),
    resources=[web("GitHub", "https://github.com/"), web("Wokwi (online ESP32 and Arduino simulator)", "https://wokwi.com/"), RNT]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Problem -> Sensors and board -> Connectivity -> Cloud and data -> Security -> Power and cost",
    groups=groups(10, [("Rounds", ["Electronics and sensors", "C and Python coding", "Protocols (MQTT, HTTP, BLE)", "Cloud and data design", "Debugging a field issue", "Explaining your own projects"])]),
    tips=dict(pro=["Explain one project end to end with the framework in 3 minutes.", "Be ready to justify every choice: why ESP32, why MQTT, why that sensor."],
              avoid=["Listing every platform name without having used them.", "Ignoring power and cost questions."],
              edge=["Explaining how you would scale from 10 to 10,000 devices", "Talking through an OTA update failure and recovery"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "6-7 months"
road = {
    "id": ROLE,
    "title": "IoT Engineer",
    "line": f"Connect sensors and devices to the internet: electronics and sensors, Arduino and ESP32 programming, Wi-Fi, BLE, LoRa and cellular, MQTT, cloud dashboards, security and real deployments. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "A sensor is only useful when its data reaches someone who acts on it.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Tech/diploma ECE, EEE, CSE or B.Sc student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes or works with electronics", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds connected devices or embedded firmware", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Embedded Trainee, IoT Support Engineer, Field Application Engineer and Smart Meter or Solar Monitoring Engineer roles. Start-ups in agritech, smart meters, EV charging and home automation hire IoT freshers, mostly in Bengaluru, Pune, Hyderabad, Chennai and NCR.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Wire sensors and actuators safely", "Program ESP32 and Arduino boards", "Pick the right radio: Wi-Fi, BLE, LoRa or cellular",
               "Send data with MQTT and HTTP", "Build cloud dashboards and alerts", "Secure devices and update them over the air"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

SLOTS = [1, 3, 2, 0, 0, 2, 1, 3, 3, 0, 2, 1]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


PY = "What does this Python code print?"
QS = {}
QS["s1"] = ("iotelec", [
    Q("easy", "A sensor gives a voltage that can take any value between 0 and 3.3 V. This is…", "an analog signal", ["a digital signal with two fixed levels only", "a PWM signal produced by the sensor's clock", "a serial bus signal like I2C or SPI"], "Read it with the ADC; digital signals are high or low."),
    Q("easy", "Which sensor detects a person moving in a room?", "PIR sensor", ["LDR light sensor placed near the window", "Soil moisture probe pushed into the floor", "Thermocouple fixed on the room wall"], "PIR (passive infrared) sensors see changes in body heat."),
    Q("medium", "A voltage divider has R1 = 10 kilo-ohm (top) and R2 = 20 kilo-ohm (bottom) from 5 V. What is the output?", "3.33 V", ["2.5 V", "1.67 V", "5 V"], "Vout = 5 x 20 / (10 + 20) = 3.33 V; handy for bringing 5 V signals down for an ESP32."),
    Q("medium", "Why use a transistor or relay module between an ESP32 pin and a 12 V pump?", "The pin gives only a few mA at 3.3 V", ["The pump needs a digital signal from the pin", "The relay makes the Wi-Fi range much longer", "The ESP32 pin can only drive analog loads safely"], "The module switches the high-current load; add a flyback diode for coils."),
    Q("easy", "Which actuator turns a 230 V fan on and off from a microcontroller?", "A relay module", ["A temperature sensor", "A light dependent resistor", "A buzzer module"], "Mains wiring needs proper insulation and an enclosure; get an electrician to help."),
    Q("medium", "A device draws 0.5 mA on average from a 2000 mAh battery. Ignoring losses, about how long does it run?", "About 4000 hours (about 5.5 months)", ["About 400 hours (about 17 days)", "About 1000 hours (about 6 weeks)", "About 40,000 hours (about 4.5 years)"], "2000 / 0.5 = 4000 hours. Real life is shorter because of self-discharge and cold."),
    Q("easy", "To measure the current a board draws, the multimeter is connected…", "in series with the supply", ["in parallel across the supply", "across the sensor output pins only", "between two GPIO pins of the board"], "Voltage is measured in parallel; current flows through the meter in series."),
    Q("medium", "A DHT11 reads 29 C when a reference thermometer reads 27 C. What is the honest way to handle it?", "Check the datasheet accuracy and calibrate or pick a better sensor", ["Ignore it, since sensors are always exact", "Subtract a random number in the code each time", "Report the reading as exact on the dashboard"], "DHT11 accuracy is about +/- 2 C; a DHT22 or SHT sensor is more accurate."),
    Q("hard", PY, "301", ["300", "7230", "277"], "Average current = (80 x 2 + 0.01 x 598) / 600 = 0.2766 mA; 2000 / 0.2766 = 7230 h = 301 days.",
      "sleep_ma, active_ma = 0.01, 80\nactive_s, period_s = 2, 600\navg = (active_ma * active_s + sleep_ma * (period_s - active_s)) / period_s\nhours = 2000 / avg\nprint(int(hours // 24))", "python"),
    Q("hard", "A 5 V sensor's digital output must connect to an ESP32 input. What is the right interface?", "A level shifter or a resistor divider down to 3.3 V", ["Connect it straight, since all ESP32 pins are 5 V tolerant", "A capacitor in series with the signal line", "A second 5 V supply connected to the ESP32 pin"], "ESP32 GPIOs are 3.3 V parts and are not rated for 5 V inputs."),
])
QS["s2"] = ("iotprog", [
    Q("easy", "In an Arduino sketch, setup() runs…", "once at power-on or reset", ["again and again forever", "only when a button is pressed", "only after loop() has finished"], "loop() then runs again and again."),
    Q("easy", "digitalRead(pin) returns…", "HIGH or LOW", ["a value from 0 to 4095", "a voltage like 1.65", "the name of the pin"], "analogRead() returns the ADC number."),
    Q("medium", "On an ESP32 with a 12-bit ADC, analogRead() returns values in which range?", "0 to 4095", ["0 to 1023", "0 to 255", "0 to 3.3"], "12 bits = 4096 steps. The Arduino Uno's 10-bit ADC gives 0-1023."),
    Q("medium", "Why use millis() instead of delay() for timing?", "The code keeps running and can check other things", ["millis() makes the processor run at a higher speed", "delay() does not work at all on an ESP32 board", "millis() saves the timing values into flash memory"], "delay() blocks everything; millis() lets you check if enough time has passed."),
    Q("easy", "Your sensor code prints nothing in the serial monitor. What do you check first?", "That the baud rate matches Serial.begin()", ["That the sensor is painted black", "That the laptop has a fast graphics card", "That the Wi-Fi password is long"], "Also check the USB cable, the COM port and the board selection."),
    Q("medium", PY, "28.8", ["28.75", "28.7", "29"], "The average of the three readings is 28.7666…, rounded to one decimal place.",
      "readings = [28.4, 29.1, 28.8]\nprint(round(sum(readings) / len(readings), 1))", "python"),
    Q("medium", PY, "ON 31", ["OFF 31", "ON 30", "OFF 30"], "31 > 30, so the fan turns ON; the temperature is printed as an integer.",
      "temp = 31.4\nlimit = 30\nfan = \"ON\" if temp > limit else \"OFF\"\nprint(fan, int(temp))", "python"),
    Q("easy", "MicroPython lets you…", "write Python code that runs on boards like the ESP32", ["run Arduino C code on a laptop browser", "make any Python program run faster on a PC", "design printed circuit boards by writing short scripts"], "It suits quick prototypes; C/C++ is still common for production firmware."),
    Q("hard", "Why must a variable changed inside an interrupt handler on an Arduino or ESP32 be declared volatile?", "So the compiler re-reads it each time instead of using a cached copy", ["So the variable is saved in flash and survives a reset", "So the interrupt handler always runs at a higher priority than loop()", "So the variable can be sent over Wi-Fi more easily"], "Keep interrupt handlers short; on ESP32 also mark them IRAM_ATTR."),
    Q("hard", PY, "['n2']", ["['n1', 'n2']", "['n3']", "[]"], "Only n2 has a battery below 3.4 V; n3 is missing the key, so get() returns 4.0.",
      "nodes = [{\"id\": \"n1\", \"batt\": 3.9}, {\"id\": \"n2\", \"batt\": 3.2}, {\"id\": \"n3\"}]\nlow = [n[\"id\"] for n in nodes if n.get(\"batt\", 4.0) < 3.4]\nprint(low)", "python"),
])
QS["s3"] = ("iotboard", [
    Q("easy", "Which board has built-in Wi-Fi and Bluetooth?", "ESP32", ["Arduino Uno", "Arduino Nano (classic)", "ATtiny85"], "The ESP8266 has Wi-Fi only."),
    Q("easy", "When is a Raspberry Pi a better choice than an ESP32?", "When you need Linux, a camera or a local database", ["When the device must run for years on a coin cell", "When you need the cheapest possible board for a sensor", "When the device must wake up in a few microseconds"], "The Pi uses far more power but runs a full operating system."),
    Q("medium", "What does ESP32 deep sleep do?", "Turns off most of the chip and wakes on a timer or pin", ["Keeps Wi-Fi connected but dims the board's LED", "Slows the CPU down while all radios stay on", "Erases flash memory so the chip draws less battery power"], "Deep sleep current is in microamps; RAM is lost except RTC memory."),
    Q("easy", "What voltage do ESP32 GPIO pins work at?", "3.3 V", ["5 V", "12 V", "1.2 V"], "Use level shifting for 5 V parts."),
    Q("medium", "An I2C scan on an ESP32 finds nothing. What is a likely cause?", "Wrong SDA/SCL pins or missing pull-up resistors", ["The Wi-Fi network has too many devices on it", "The sensor needs a faster internet connection", "The serial monitor baud rate is set to 9600 instead of 115200"], "Check wiring, supply voltage and pull-ups (many modules have them)."),
    Q("medium", "PWM on an ESP32 is often used to…", "dim LEDs and control motor speed", ["send data to the cloud faster", "measure humidity directly", "store sensor readings in flash memory"], "On ESP32 the LEDC peripheral generates PWM."),
    Q("medium", "Why does ESP32 Wi-Fi sometimes fail when powered from a weak USB port or thin wires?", "Wi-Fi transmit bursts draw high current and the supply dips", ["Wi-Fi needs a 5 V signal on every GPIO pin", "The USB port blocks the Wi-Fi radio signals", "The ESP32 only works with mains power adapters"], "Use a good 3.3 V regulator and add capacitance near the module."),
    Q("easy", "ESP-IDF is…", "Espressif's official framework for ESP32 firmware", ["a cloud dashboard for showing sensor data", "a 3D printer for making enclosures", "a mobile app for setting up Wi-Fi routers at home"], "It includes FreeRTOS, drivers, Wi-Fi and OTA support."),
    Q("hard", "A battery device must send a reading every 15 minutes over Wi-Fi. Which plan saves the most power?", "Deep sleep, wake, connect, send, then sleep again", ["Stay connected and send every 15 minutes", "Light sleep with the Wi-Fi radio kept on all the time", "Send every second and average on the server"], "Wi-Fi connection is the big cost; keep awake time short (static IP and saved channel help)."),
    Q("hard", "An ESP32 reads a sensor on ADC2 pins, and the readings fail once Wi-Fi starts. Why?", "ADC2 is shared with the Wi-Fi driver; use ADC1 pins", ["The sensor stops working when it detects Wi-Fi", "Wi-Fi switches the ADC to 8-bit mode for speed", "ADC pins cannot be read while the CPU is running"], "This is a documented ESP32 limitation."),
])
QS["s4"] = ("iotconn", [
    Q("easy", "Which radio suits a soil sensor 3 km from the farmhouse, sending a few bytes every 15 minutes?", "LoRa / LoRaWAN", ["Wi-Fi", "Bluetooth Classic", "USB"], "LoRa trades low data rate for long range and low power."),
    Q("easy", "Bluetooth Low Energy (BLE) is best for…", "short-range, low-power links with phones, like wearables", ["sending HD video across a whole city from one device", "connecting towers kilometres apart", "replacing fibre internet in a building"], "Range is usually tens of metres."),
    Q("medium", "NB-IoT and LTE-M are…", "cellular technologies made for low-power IoT devices", ["Wi-Fi standards for very fast home internet", "Bluetooth versions made only for headphones and speakers", "wired fieldbus standards used in factories"], "They use mobile operator networks; check coverage where you deploy."),
    Q("medium", "Zigbee and Thread are…", "low-power mesh networks used in smart homes", ["cellular plans sold by mobile operators", "cloud platforms for storing sensor data", "programming languages for small microcontrollers"], "Matter can run over Thread and Wi-Fi."),
    Q("easy", "In IoT radios, more range or lower power usually means…", "a lower data rate", ["a higher data rate", "no change in data rate", "more devices per Wi-Fi router"], "This is the main trade-off when picking a radio."),
    Q("medium", "A LoRaWAN gateway…", "forwards radio packets from nodes to a network server over IP", ["stores all sensor data forever on its SD card", "works as a Wi-Fi hotspot for nearby phones", "charges the batteries of nearby sensor nodes"], "The network server and application server handle the data."),
    Q("medium", "Matter is…", "a smart home standard so devices of different brands work together", ["a cloud billing plan used for IoT data", "a sensor that measures soil moisture levels", "a PCB material used for outdoor devices in rain and heat"], "It works with Thread, Wi-Fi and Ethernet."),
    Q("easy", "A device on your home Wi-Fi gets the IP 192.168.1.40. This address is…", "a private address used inside the local network", ["a public address that anyone on the internet can reach", "a MAC address of the Wi-Fi chip", "an address only for IPv6 devices"], "The router uses NAT to reach the internet."),
    Q("hard", "A cold-chain truck tracker must report location from highways across India. Which link fits best?", "Cellular (4G/LTE-M) with GPS, buffering data where there is no signal", ["Home Wi-Fi with an extender fitted on the truck roof", "Bluetooth Low Energy connected to the driver's laptop", "Zigbee mesh with repeaters along the whole highway"], "Store readings when coverage drops and send them later."),
    Q("hard", "Why can't a LoRa node send a reading every second all day in the 865-867 MHz band?", "Airtime is limited, so each node must send rarely", ["LoRa radios only work at night in India", "LoRa packets in India must each be at least 1 MB in size", "The band is used only for mobile phone calls"], "Low data rate and fair use of a shared band mean small, infrequent messages. Check the current rules and network policies."),
])
QS["s5"] = ("iotmqtt", [
    Q("easy", "In MQTT, devices send messages to…", "a broker, which passes them to subscribers", ["each subscriber directly over Bluetooth, one by one", "a printer attached to the network", "the DNS server of the internet provider"], "Publishers and subscribers never talk directly."),
    Q("easy", "An MQTT topic looks like…", "farm1/field2/soil", ["https://farm1.com/field2", "192.168.1.10:1883", "SELECT * FROM soil"], "Topics are levels separated by slashes."),
    Q("medium", "Which topic does the filter farm1/+/soil match?", "farm1/field2/soil", ["farm1/field2/pump/soil", "farm2/field2/soil", "farm1/soil"], "+ matches exactly one level; # matches any number of levels at the end."),
    Q("medium", "MQTT QoS 1 means…", "delivered at least once, so duplicates are possible", ["delivered at most once with no retries at all", "delivered exactly once, using a four-step handshake", "never delivered unless the device is plugged in"], "QoS 0 is at most once; QoS 2 is exactly once."),
    Q("medium", "Why set a 'last will' message on an MQTT device?", "The broker tells others if the device drops off without warning", ["It deletes the device's data when the user signs out", "It saves the device's firmware on the broker", "It makes the device send messages twice as fast"], "Often used to publish 'offline' on a status topic."),
    Q("easy", "Which port does MQTT use by default without TLS?", "1883", ["8883", "443", "21"], "8883 is MQTT over TLS."),
    Q("medium", PY, "kitchen 24.5", ["kitchen 24", "home 24.5", "temp 24.5"], "split('/') gives ['home', 'kitchen', 'temp']; index 1 is 'kitchen'.",
      "import json\ntopic = \"home/kitchen/temp\"\npayload = '{\"value\": 24.5, \"unit\": \"C\"}'\nroom = topic.split(\"/\")[1]\nprint(room, json.loads(payload)[\"value\"])", "python"),
    Q("hard", PY, "True False True", ["True True True", "False False True", "True False False"], "+ matches one level only, so the 4-level topic does not match the 3-level filter; # matches the rest.",
      "def match(f, t):\n    fp, tp = f.split(\"/\"), t.split(\"/\")\n    for i, part in enumerate(fp):\n        if part == \"#\":\n            return True\n        if i >= len(tp) or (part != \"+\" and part != tp[i]):\n            return False\n    return len(fp) == len(tp)\nprint(match(\"home/+/temp\", \"home/hall/temp\"), match(\"home/+/temp\", \"home/hall/ac/temp\"), match(\"home/#\", \"home/hall/ac/temp\"))", "python"),
    Q("hard", "A dashboard opened today shows the pump state only after the next change, maybe hours later. What fixes it?", "Publish the pump state with the retained flag", ["Change the topic to use the # wildcard", "Lower the QoS on the pump topic to zero", "Send the pump state on the last will topic every hour"], "The broker keeps the last retained message and gives it to new subscribers at once."),
    Q("easy", "Modbus is common in industrial IoT because…", "meters, drives and PLCs in plants already speak it", ["it is the newest protocol for smart phones", "it needs no wires or radio at all", "it is the main protocol used to stream video from cameras"], "A gateway often reads Modbus and publishes over MQTT."),
])
QS["s6"] = ("iotcloud", [
    Q("easy", "Grafana is mainly used to…", "build dashboards and charts from stored data", ["program microcontrollers over USB", "design PCB layouts for sensors", "act as the MQTT broker that devices publish to"], "It reads from databases such as InfluxDB."),
    Q("easy", "InfluxDB is…", "a time-series database for timestamped readings", ["a sensor that measures air flow", "a Wi-Fi standard for long range", "a programming language for ESP32"], "Each point has a time, tags and values."),
    Q("medium", "In AWS IoT Core, each device usually proves who it is with…", "its own X.509 certificate and private key", ["a shared password used by every device", "its MAC address sent as plain text", "a phone number linked to the device owner"], "Policies then decide which topics it may use."),
    Q("medium", "Node-RED is…", "a flow-based tool to wire devices, APIs and logic in a browser", ["a red LED used for showing errors", "a cellular network for IoT devices", "a type of soil moisture sensor"], "Popular on Raspberry Pi for quick prototypes."),
    Q("medium", "Edge computing in IoT means…", "processing data near the devices before sending to the cloud", ["placing all servers at the edge of the city", "running devices only on mains power at the edge", "sending every raw reading to the cloud at once"], "It cuts data cost and delay and keeps working offline."),
    Q("easy", "A cloud rule sends an SMS when a freezer goes above -15 C. This is…", "an alert rule", ["a firmware update", "a device certificate", "a database index"], "Add a delay or repeat count so one bad reading does not alarm everyone."),
    Q("medium", PY, "17280", ["1440", "86400", "8640"], "One reading every 5 seconds = 17,280 a day. Averaging per minute would cut it to 1,440.",
      "seconds_per_day = 24 * 60 * 60\ninterval = 5\nprint(seconds_per_day // interval)", "python"),
    Q("easy", "A digital twin is…", "a live software model of a real device or machine", ["a second copy of the same sensor", "two boards wired in parallel", "a backup battery that keeps a device running in power cuts"], "It mirrors the device's state for monitoring and simulation."),
    Q("hard", "1,000 devices each send 200 bytes every 10 seconds. About how much data is that per day?", "About 1.7 GB", ["About 17 MB", "About 170 GB", "About 17 GB"], "1000 x 200 x 8640 messages = 1.728 x 10^9 bytes."),
    Q("hard", "Readings are stored with the device's local time, and some devices lose time after a reset. What is the better design?", "Sync time with NTP and store UTC timestamps, converting to IST on screen", ["Store no timestamps and use the order of arrival", "Ask users to type in the time on each device", "Let each device use any time zone it likes"], "Server-side arrival time is a fallback when the device clock is unsure."),
])
QS["s7"] = ("iotsec", [
    Q("easy", "Why use TLS for MQTT or HTTP from a device?", "It encrypts data and checks the server's identity", ["It makes the device use less battery", "It removes the need for any passwords or keys", "It makes the Wi-Fi range much longer"], "Use port 8883 for MQTT over TLS."),
    Q("easy", "An OTA update means…", "updating firmware over the network without a cable", ["opening the box to replace the chip", "updating the phone app only", "changing the battery over the air"], "Plan a safe fallback if the update fails."),
    Q("medium", "Why give each device its own key or certificate instead of one shared key?", "One leaked key then exposes only one device", ["Shared keys make devices run much slower", "Cloud platforms ban keys longer than 8 bytes", "Separate keys remove the need for TLS"], "You can also revoke a single device."),
    Q("medium", "Before installing an OTA firmware image, the device should…", "check its signature and keep the old image to roll back", ["delete the old firmware first to save space", "skip all checks so the update finishes much faster", "ask the user to unplug it during the update"], "ESP-IDF supports two OTA slots with rollback."),
    Q("medium", "A watchdog timer in a field device…", "restarts it automatically if the firmware hangs", ["waters the plants when the soil is dry", "stops anyone from opening the device enclosure", "measures signal strength of the Wi-Fi"], "Log the reset reason so you can find the cause later."),
    Q("easy", "A camera ships with the login admin/admin. The right step before deployment is…", "force a unique strong password per device", ["leave it, since nobody guesses admin", "print the password on the device box", "share the password on the company website"], "Default passwords are a top cause of IoT botnets."),
    Q("medium", "Flash encryption on an ESP32 protects against…", "someone reading your firmware and secrets from a stolen device", ["the device losing its Wi-Fi signal in rain", "slow MQTT messages on a weak network", "the battery draining too fast at night"], "Pair it with secure boot so only signed firmware runs."),
    Q("easy", "A wireless device sold in India usually needs which kind of approval for its radio?", "WPC approval (ETA) from the Department of Telecommunications", ["A GST number printed on the PCB", "An FSSAI licence for the enclosure", "A driving licence for the installer"], "Check current DoT/WPC and BIS rules for your product type."),
    Q("hard", "Devices in the field keep rebooting every few hours. What is the best first step?", "Read the reset reasons and logs sent from the devices", ["Replace every device with a new model", "Turn off the watchdog so reboots stop", "Raise the MQTT QoS to 2 on all topics to stop it"], "Brown-out, watchdog and crash resets each point to different causes."),
    Q("hard", "Under India's DPDP Act, 2023, a smart home company collecting users' personal data should…", "collect only what it needs for a clear purpose, with consent, and protect it", ["sell it freely since the device belongs to the company", "store it with no security because it is only sensor data", "ignore it, since the Act covers only banks"], "This is a general concept; legal teams decide specific obligations."),
])
QS["s8"] = ("iotdeploy", [
    Q("easy", "An IP65 enclosure is…", "dust-tight and protected against water jets", ["fully waterproof at 100 m depth", "a box rated for indoor, air-conditioned use only", "a box that blocks all radio signals"], "First digit is dust, second is water."),
    Q("easy", "BOM stands for…", "bill of materials", ["board of manufacturing", "battery operating mode", "broker of messages"], "The BOM cost in rupees decides the selling price."),
    Q("medium", "Predictive maintenance in a factory uses IoT to…", "spot early signs of failure, like vibration or heat, before breakdown", ["replace every machine once a year", "make the workers wear GPS trackers", "turn off machines every night"], "It reduces unplanned downtime."),
    Q("medium", "Smart electricity meters in India send readings to the utility, which enables…", "remote reading and prepaid or time-of-day billing", ["free electricity to every household", "solar panels on every rooftop", "faster home Wi-Fi from the meter"], "Large smart meter rollouts are going on across Indian states."),
    Q("medium", "Why do a pilot with a few devices in the real field before a big rollout?", "Real sites reveal range, power and weather problems a lab hides", ["Pilots are only needed for paperwork", "Lab tests are always wrong", "It makes devices cheaper to buy"], "Fix issues while the cost of change is small."),
    Q("easy", "Moving from a breadboard prototype to a product usually means…", "a custom PCB, a proper enclosure and tested firmware", ["sticking the breadboard inside a lunch box", "adding more jumper wires for strength", "removing all sensors to save money"], "Breadboards fail with vibration and humidity."),
    Q("medium", PY, "250000", ["2500", "300000", "50000"], "Each device saves 300 - 250 = 50 rupees; 50 x 5000 = 2,50,000.",
      "old_bom, new_bom, units = 300, 250, 5000\nprint((old_bom - new_bom) * units)", "python"),
    Q("easy", "TinyML means…", "running small machine learning models on microcontrollers", ["a very small Raspberry Pi model", "a tiny Python package that sends MQTT messages from scripts", "a low-cost cloud hosting plan"], "Used for wake words, gesture or anomaly detection on the device."),
    Q("hard", "Water-level sensors installed in Mumbai work in the dry season but fail during the monsoon. What do you check first?", "Water entry, condensation and corrosion in the enclosure and cables", ["The colour of the dashboard theme", "The MQTT topic naming style", "The font used in the firmware logs"], "Use the right IP rating, cable glands, conformal coating and vents."),
    Q("hard", "You manage 10,000 devices. What do you need that a 10-device project did not?", "Fleet tools: provisioning, grouped OTA updates, health monitoring and alerts", ["A bigger breadboard for each device", "One shared password for all devices", "Manual SSH into each device every day"], "Roll out updates to a small group first, then widen."),
])
QS["s9"] = ("iotproj", [
    Q("easy", "What makes an IoT project convincing in an interview?", "A demo video, a data-flow diagram, code on GitHub and a live dashboard", ["A photo of the parts still in their packets", "A list of every IoT platform, board and protocol you have read about", "A certificate from a one-day workshop"], "Show the full path from sensor to screen."),
    Q("medium", "Which line about an IoT project is strongest?", "ESP32 irrigation node on LoRa, 9 months battery life, cut water use 30% in a 1-acre trial", ["Made an IoT project with sensors and Wi-Fi", "Know ESP32, LoRa, MQTT, AWS, Azure, Grafana, Node-RED, BLE, Zigbee and Matter", "Worked on smart agriculture in college"], "Real numbers from a real trial stand out."),
    Q("easy", "Your project README should include…", "a block diagram, parts list, wiring, setup steps and screenshots", ["only the project title", "your Wi-Fi password for testing", "nothing; the code is enough"], "Someone should be able to rebuild it."),
    Q("medium", "Which order works best to explain an IoT project?", "Problem, sensors and board, connectivity, cloud and data, security, power and cost", ["The cloud bill first, then nothing else", "Each line of code from the top", "Only the dashboard colours"], "It covers every layer an interviewer will ask about."),
    Q("hard", "Your dashboard demo link is public. What should you check before sharing it?", "It is read-only, needs no admin login and shows no personal data", ["The admin password is shown on the page", "Anyone can switch the pump on and off", "The broker accepts writes from anyone"], "Never expose controls or personal data on a public link."),
])

TASKS = {
    "s1": ["Wire a DHT22 or BME280 and a relay module to a board, and measure the board's current in normal and idle states with a multimeter.",
           "Work out the battery life of a node that sleeps at 10 uA and wakes for 3 s at 120 mA every 10 minutes on a 2500 mAh cell."],
    "s2": ["Write an Arduino sketch that reads a sensor every 2 seconds with millis() (no delay()) and blinks an LED at the same time.",
           "Write a Python script that reads a CSV of sensor readings and prints the daily average, minimum and maximum."],
    "s3": ["Connect an ESP32 to Wi-Fi, read a sensor and serve the reading on a small web page on your local network.",
           "Put an ESP32 in deep sleep with a timer wake-up and measure the sleep current; write down the numbers."],
    "s4": ["Compare Wi-Fi, BLE, LoRa and NB-IoT in a table for three use cases (smart home, farm, truck tracker) and pick one for each with reasons.",
           "Send a reading from an ESP32 to your phone over BLE using a free BLE scanner app."],
    "s5": ["Install Mosquitto, publish readings from an ESP32 to a topic and subscribe from your laptop; try QoS 0 and 1, retained messages and a last will.",
           "Design an MQTT topic plan for a building with 5 floors and 4 sensor types, and write down which wildcards each app subscribes to."],
    "s6": ["Store your MQTT readings in InfluxDB and build a Grafana dashboard with a 24-hour chart and an alert.",
           "Connect one device to AWS IoT Core or Azure IoT Hub with its own certificate and see the messages in the console."],
    "s7": ["Enable TLS on your Mosquitto broker with username and password, and connect your ESP32 over port 8883.",
           "Set up OTA updates on an ESP32 and test a rollback by flashing an image that fails on purpose."],
    "s8": ["Make a BOM in rupees for your project from Indian online electronics stores and find two ways to cut the cost by 20%.",
           "Write a field installation checklist for your device: mounting, power, signal test, enclosure sealing and handover."],
}


def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if x["lang"] != "python":
                continue
            res = subprocess.run(["python3", "-I", "-c", x["code"]], capture_output=True, text=True, timeout=20)
            got = " / ".join(line.rstrip() for line in res.stdout.strip().splitlines())
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    checks = [
        round(5 * 20 / 30, 2) == 3.33, F(2000) / F(1, 2) == 4000, 2 ** 12 - 1 == 4095,
        1000 * 200 * (86400 // 10) == 1_728_000_000,
    ]
    for n, c in enumerate(checks):
        if not c:
            bad += 1
            print("BAD number check", n)
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
