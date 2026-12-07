#!/usr/bin/env python3
"""Embedded Systems Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/embedded-engineer.py            write both files
python3 scripts/paths/embedded-engineer.py --verify   also compile and run every C question with gcc and check numbers
"""

import json
import re
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

ROLE = "embedded-engineer"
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


NPTEL = web("NPTEL (free IIT courses: Embedded Systems, Digital Circuits, Microcontrollers)", "https://nptel.ac.in/")
NPTELYT = yt("NPTEL", "nptelhrd")
NESO = yt("Neso Academy", "nesoacademy")
AAE = yt("ALL ABOUT ELECTRONICS", "ALLABOUTELECTRONICS")
PHIL = yt("Phil's Lab", "PhilsLab")
SORBER = yt("Jacob Sorber", "JacobSorber")
DIGIKEY = yt("DigiKey", "digikey")
ST = web("STM32CubeIDE (free IDE from ST)", "https://www.st.com/en/development-tools/stm32cubeide.html")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Electronics basics for firmware engineers", time="3-4 weeks",
    note="Buy a basic kit early: breadboard, resistors, LEDs, a multimeter and an Arduino or STM32 'Blue Pill' / Nucleo board.",
    groups=groups(1, [("Core", ["Ohm's law and Kirchhoff's laws", "Resistors, capacitors and inductors", "Diodes and LEDs", "Transistors as switches (BJT, MOSFET)",
                                "Number systems (binary, hex)", "Logic gates", "Flip-flops and counters", "Reading a datasheet"]),
                      ("Advanced", ["Voltage regulators (LDO vs buck)", "Pull-up and pull-down resistors", "Op-amp basics", "Multimeter and oscilloscope use"])]),
    tips=dict(pro=["Work out every circuit on paper first (current, voltage, power), then build it and measure.", "Keep a datasheet folder and read the pinout, electrical limits and timing tables of every part you use."],
              avoid=["Connecting a motor or relay straight to an MCU pin.", "Ignoring 'absolute maximum ratings' in datasheets."],
              edge=["Reading schematics of open hardware boards", "Power budget of a battery device"]),
    resources=[NPTEL, AAE, NESO, yt("GreatScott!", "greatscottlab"), NPTELYT]))
S.append(dict(n=2, title="C programming for embedded", time="5 weeks",
    groups=groups(2, [("Core", ["Data types and sizeof", "Fixed-width types (stdint.h)", "Operators and precedence", "Control flow and functions", "Arrays and strings",
                                "Pointers and pointer arithmetic", "Structs and unions", "Bitwise operations and bit masks"]),
                      ("Advanced", ["volatile and const", "Storage classes (static, extern)", "Function pointers and callbacks", "Preprocessor macros", "Endianness"])]),
    tips=dict(pro=["Practise C on your laptop with gcc first; most embedded interviews start with pointers and bit operations.", "Use uint8_t, uint16_t and uint32_t instead of plain int when the size matters."],
              avoid=["Writing macros without brackets around every argument.", "Using malloc freely on small MCUs with a few KB of RAM."],
              edge=["Reading compiler warnings with -Wall -Wextra and fixing all of them", "Looking at the assembly gcc makes with -S"]),
    resources=[web("C reference (cppreference)", "https://en.cppreference.com/w/c"), web("GCC online documentation", "https://gcc.gnu.org/onlinedocs/"),
               SORBER, NESO, yt("CodeWithHarry", "CodeWithHarry", "Hindi"), yt("freeCodeCamp", "freecodecamp")]))
S.append(dict(n=3, title="Microcontroller fundamentals", time="4 weeks", milestone="Embedded Trainee, Firmware Intern",
    groups=groups(3, [("Core", ["Microcontroller vs microprocessor", "CPU, flash, RAM and registers", "Memory map and peripherals", "GPIO input and output",
                                "Clock tree and reset", "From Arduino to register-level code", "Build flow (compile, link, flash)", "Startup code and linker script basics"]),
                      ("Advanced", ["ARM Cortex-M architecture", "Harvard vs von Neumann", "Debugging with JTAG/SWD and GDB", "Low-power modes"])]),
    tips=dict(pro=["Start with Arduino to see results fast, then move to STM32 and write the same program with registers.", "Keep the reference manual open: every peripheral is just a set of registers."],
              avoid=["Staying only on Arduino libraries without knowing what they do underneath.", "Forgetting to enable a peripheral's clock before using it."],
              edge=["Reading the map file to see where code and data sit", "Writing your own minimal startup file"]),
    resources=[web("Arduino documentation", "https://docs.arduino.cc/"), web("Arm Developer documentation (Cortex-M)", "https://developer.arm.com/documentation"), ST, PHIL, DIGIKEY, NPTEL]))
S.append(dict(n=4, title="Timers, interrupts, ADC and PWM", time="4 weeks",
    groups=groups(4, [("Core", ["Interrupts and ISRs", "NVIC and interrupt priority", "Timers and counters", "PWM", "ADC and resolution", "DAC basics", "Watchdog timer", "Polling vs interrupts"]),
                      ("Advanced", ["DMA", "Debouncing switches", "Input capture", "Real-time clock (RTC)"])]),
    tips=dict(pro=["Keep ISRs short: set a flag or copy data, then do the work in the main loop or a task.", "Check timer periods on a scope or logic analyser instead of trusting the maths."],
              avoid=["Calling printf or long delays inside an ISR.", "Sharing variables with an ISR without volatile and without protecting multi-byte updates."],
              edge=["ADC with DMA in circular mode", "Measuring frequency with input capture"]),
    resources=[ST, yt("Shawn Hymel", "ShawnHymel"), DIGIKEY, PHIL, NESO]))
S.append(dict(n=5, title="Communication protocols", time="4 weeks",
    groups=groups(5, [("Core", ["UART and baud rate", "SPI (modes, chip select)", "I2C (addresses, ACK, pull-ups)", "RS-232 and RS-485 levels", "CAN bus basics",
                                "Reading a logic analyser trace", "USB basics"]),
                      ("Advanced", ["CAN frames and arbitration", "Modbus RTU", "LIN bus", "Ring buffers for serial data", "Bluetooth Low Energy basics"])]),
    tips=dict(pro=["Capture every protocol you learn with a cheap logic analyser and decode it bit by bit.", "Read the sensor's datasheet timing diagram before writing a driver."],
              avoid=["Mixing 5 V and 3.3 V logic without a level shifter.", "Forgetting pull-ups on I2C or termination on CAN."],
              edge=["CAN in cars and Modbus in factories: where each is used", "Writing a driver that works with both polling and DMA"]),
    resources=[web("SparkFun: Serial communication tutorial", "https://learn.sparkfun.com/tutorials/serial-communication"), web("SparkFun: I2C tutorial", "https://learn.sparkfun.com/tutorials/i2c"),
               web("SparkFun: SPI tutorial", "https://learn.sparkfun.com/tutorials/serial-peripheral-interface-spi"), web("Modbus Organization", "https://modbus.org/"), yt("Ben Eater", "BenEater"), NESO]))
S.append(dict(n=6, title="RTOS and firmware design", time="4 weeks", milestone="Embedded Software Engineer (fresher)",
    groups=groups(6, [("Core", ["Super loop vs RTOS", "Tasks and scheduling", "Priorities and preemption", "Semaphores and mutexes", "Queues", "Priority inversion", "State machines", "Stack sizing"]),
                      ("Advanced", ["FreeRTOS on STM32 or ESP32", "Zephyr RTOS overview", "Bootloaders and firmware updates (OTA)", "Embedded Linux overview (Yocto, device tree)"])]),
    tips=dict(pro=["Draw tasks, queues and priorities on paper before writing code.", "Use state machines for anything with modes: chargers, meters, menus."],
              avoid=["Sharing a global between tasks without a mutex.", "Giving every task the same high priority."],
              edge=["Measuring CPU load and stack high-water marks", "A/B firmware slots for safe updates"]),
    resources=[web("FreeRTOS (official site and docs)", "https://www.freertos.org/"), web("Zephyr Project documentation", "https://docs.zephyrproject.org/latest/"),
               yt("Shawn Hymel", "ShawnHymel"), SORBER, NPTEL]))
S.append(dict(n=7, title="Debugging, testing and code quality", time="3 weeks",
    groups=groups(7, [("Core", ["Oscilloscope and logic analyser debugging", "UART logging", "Unit testing C code (Unity, Ceedling)", "MISRA C basics", "Static analysis", "Git for firmware", "Code reviews"]),
                      ("Advanced", ["Hardware-in-the-loop testing", "Fault handlers (HardFault)", "Stack overflow and memory checks", "Version tagging and release builds"])]),
    tips=dict(pro=["Change one thing at a time and write down what you saw.", "Test logic on your PC with unit tests and keep only the hardware layer on the board."],
              avoid=["Debugging with random delays added everywhere.", "Shipping a build nobody can rebuild because it was never tagged."],
              edge=["Reading the fault registers after a HardFault", "Running tests in CI on every push"]),
    resources=[web("Throw The Switch (Unity, CMock, Ceedling)", "https://www.throwtheswitch.org/"), web("MISRA", "https://misra.org.uk/"),
               web("GDB documentation", "https://sourceware.org/gdb/documentation/"), PHIL, SORBER]))
S.append(dict(n=8, title="Hardware, domains and standards", time="3 weeks",
    groups=groups(8, [("Core", ["Automotive ECUs and AUTOSAR", "ISO 26262 functional safety overview", "Medical and industrial devices", "Consumer electronics and wearables",
                                "Schematics and PCB basics (KiCad)", "EMI/EMC basics"]),
                      ("Advanced", ["Motor control basics (BLDC)", "Defence and space electronics (ISRO, DRDO-type work)", "GATE ECE, M.Tech and PSU routes", "Embedded security (secure boot)"])]),
    tips=dict(pro=["Pick one domain (automotive, consumer, industrial, defence) and learn its standards and words.", "Design one small PCB yourself; it changes how you read schematics."],
              avoid=["Ignoring EMC until the product fails certification.", "Claiming AUTOSAR or ISO 26262 experience from one video."],
              edge=["Reading a car's CAN data with a USB-CAN adapter", "Following Indian space and defence electronics news and tenders"]),
    resources=[web("KiCad (free PCB design)", "https://www.kicad.org/"), web("AUTOSAR", "https://www.autosar.org/"), web("ISRO", "https://www.isro.gov.in/"), PHIL, NPTEL]))
projects = [
    {"id": "s9-stm32-energy-meter", "title": "STM32 energy meter", "brief": "Measures voltage and current with the ADC, works out power and units (kWh) and sends readings over UART to a PC dashboard."},
    {"id": "s9-i2c-thermometer-with-oled", "title": "I2C thermometer with OLED display", "brief": "Reads a temperature sensor over I2C, shows it on an OLED over I2C or SPI and raises an alarm above a set limit, with a debounced button menu."},
    {"id": "s9-two-node-can-dashboard", "title": "Two-node CAN dashboard", "brief": "One board sends speed and temperature frames on CAN, a second shows them; includes the CAN IDs, bit timing and a logic analyser capture."},
    {"id": "s9-freertos-data-logger", "title": "FreeRTOS data logger", "brief": "Tasks for sensor reading, SD card logging and a UART command line, joined with queues and a mutex; low-power sleep between readings."},
]
S.append(dict(n=9, title="Projects", time="5-6 weeks", milestone="Embedded Engineer (fresher), Firmware Engineer",
    note="A project ticks only when you add its GitHub link and a demo video or photo link.", demoLabel="Demo video or photo link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Show the board working in a short video, and add the schematic and a block diagram to the README.", "Add numbers: sample rate, current draw, accuracy against a reference meter."],
              avoid=["Arduino sketches copied from a tutorial with nothing changed.", "Code with Wi-Fi passwords or keys pushed to GitHub."],
              edge=["A custom PCB for one of the projects", "Unit tests that run on your laptop in CI"]),
    resources=[web("GitHub", "https://github.com/"), web("Wokwi (online Arduino, ESP32 and STM32 simulator)", "https://wokwi.com/"), web("KiCad (free PCB design)", "https://www.kicad.org/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Requirement -> Block diagram -> MCU and peripherals -> Firmware design -> Testing on hardware -> Power and cost",
    groups=groups(10, [("Rounds", ["C and pointers round", "Bit manipulation", "Microcontrollers and peripherals", "Protocols (UART, SPI, I2C, CAN)", "RTOS concepts", "Explaining your own projects"])]),
    tips=dict(pro=["Write C answers on paper without a compiler; interviews often do the same.", "Explain each project with the same framework in 3 minutes, holding the board if you can."],
              avoid=["Saying you know CAN or RTOS when you only watched videos.", "Guessing outputs of tricky C code instead of tracing it line by line."],
              edge=["Explaining a bug you found with a logic analyser", "Talking about cost and power trade-offs of your MCU choice"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "6-8 months"
road = {
    "id": ROLE,
    "title": "Embedded Systems Engineer",
    "line": f"Program the microcontrollers inside cars, meters, medical devices and gadgets: electronics basics, embedded C, microcontrollers, timers and interrupts, UART/SPI/I2C/CAN, RTOS, debugging and industry standards. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Code that touches the real world has to work every time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Tech/diploma ECE, EEE or EIE student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already writes C or works with electronics", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already writes firmware at work", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Embedded Trainee, Firmware Engineer, Embedded Test Engineer and Field Application Engineer roles while you learn. Bengaluru, Hyderabad, Pune, Chennai and Noida have the most embedded jobs. A good GATE ECE score also opens M.Tech and PSU routes.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Write clean embedded C with pointers and bit operations", "Program microcontrollers at register level", "Use timers, interrupts, ADC and PWM",
               "Talk to sensors over UART, SPI, I2C and CAN", "Build multi-task firmware with an RTOS", "Debug boards with a scope, logic analyser and debugger"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", lang="") -- the correct option is placed by SLOTS so answers spread.
# lang "c": the code is compiled with gcc and run; a snippet without main() is wrapped in main() with stdio.h and stdint.h.

SLOTS = [3, 1, 0, 2, 2, 0, 3, 1, 0, 3, 2, 1]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


P = "What does this C code print?"
QS = {}
QS["s1"] = ("embelec", [
    Q("easy", "A 330 ohm resistor carries 10 mA. What is the voltage across it?", "3.3 V", ["0.33 V", "33 V", "30 V"], "V = I x R = 0.01 A x 330 ohm = 3.3 V."),
    Q("easy", "What is 0x3F in decimal?", "63", ["47", "36", "73"], "3 x 16 + 15 = 63."),
    Q("medium", "An LED drops 2 V and should run at 10 mA from a 5 V pin. Which series resistor fits?", "300 ohm", ["500 ohm", "200 ohm", "50 ohm"], "R = (5 - 2) / 0.01 = 300 ohm; use the nearest standard value, 330 ohm."),
    Q("medium", "Why does a push button on an MCU input need a pull-up (or pull-down) resistor?", "So the pin reads a fixed level when the button is open", ["So the pin can drive more current into the button", "So the MCU clock runs at a steadier frequency", "So the button contacts never wear out over time"], "A floating input picks up noise and reads random values."),
    Q("easy", "Which part goes across a relay coil that a transistor switches?", "A flyback diode", ["A pull-up resistor", "A quartz crystal", "A ceramic fuse"], "When the coil turns off it makes a voltage spike; the diode gives that current a safe path."),
    Q("medium", "As an 8-bit two's complement number, 0xFF means…", "-1", ["255", "-127", "-128"], "Invert and add one: 0xFF -> 0x00 + 1 = 1, so the value is -1."),
    Q("medium", "An LDO makes 3.3 V from 5 V and supplies 200 mA. About how much power turns into heat in it?", "0.34 W", ["0.66 W", "1.0 W", "0.17 W"], "(5 - 3.3) x 0.2 = 0.34 W. A buck converter wastes much less."),
    Q("easy", "When does the output of an edge-triggered D flip-flop change?", "On the active clock edge, taking the value of D", ["Whenever the D input changes", "Only once, when power is applied", "During the whole time the clock is high"], "A latch is level-sensitive; a flip-flop samples only on the edge."),
    Q("hard", "A non-inverting op-amp amplifier has Rf = 9 kilo-ohm and Rg = 1 kilo-ohm. What is its gain?", "10", ["9", "11", "0.1"], "Gain = 1 + Rf/Rg = 1 + 9 = 10. An inverting stage would give -9."),
    Q("hard", "A 4-bit binary up-counter starts at 0000. What does it show after 21 clock pulses?", "0101", ["1010", "0110", "1111"], "It rolls over every 16 counts: 21 mod 16 = 5 = 0101."),
])
QS["s2"] = ("embc", [
    Q("easy", P, "3 1", ["3.5 1", "3 0", "4 1"], "Integer division drops the fraction; % gives the remainder.", "int a = 7, b = 2;\nprintf(\"%d %d\\n\", a / b, a % b);", "c"),
    Q("easy", P, "2 4", ["4 4", "2 2", "16 32"], "uint16_t is 16 bits (2 bytes) and uint32_t is 32 bits (4 bytes) on every compiler.", "printf(\"%zu %zu\\n\", sizeof(uint16_t), sizeof(uint32_t));", "c"),
    Q("medium", P, "0x8E", ["0x8F", "0x0E", "0x7E"], "|= sets bit 7 (0x0F -> 0x8F); &= ~ clears bit 0 (0x8F -> 0x8E).", "uint8_t reg = 0x0F;\nreg |= (1u << 7);\nreg &= ~(1u << 0);\nprintf(\"0x%02X\\n\", reg);", "c"),
    Q("medium", P, "30 20", ["20 10", "40 30", "30 40"], "p moves 2 elements forward to arr[2]; p - 1 points to arr[1].", "int arr[] = {10, 20, 30, 40};\nint *p = arr;\np += 2;\nprintf(\"%d %d\\n\", *p, *(p - 1));", "c"),
    Q("easy", "Why mark a flag shared between an ISR and main() as volatile?", "So the compiler reads it from memory every time it is used", ["So the flag is stored in flash instead of in RAM", "So the ISR runs faster and needs no stack space", "So no other function in the program is ever allowed to change it"], "Without volatile, the optimiser may keep an old copy in a register and never see the ISR's change."),
    Q("hard", "On a little-endian MCU such as an ARM Cortex-M, what does this print?", "0x44", ["0x11", "0x22", "0x33"], "Little-endian stores the lowest byte first, so bytes[0] is 0x44.", "union { uint32_t word; uint8_t bytes[4]; } u;\nu.word = 0x11223344;\nprintf(\"0x%02X\\n\", u.bytes[0]);", "c"),
    Q("medium", P, "1 2 3", ["1 1 1", "0 1 2", "3 3 3"], "A static local keeps its value between calls and is set to 0 only once.", "#include <stdio.h>\n\nvoid count(void) {\n    static int n = 0;\n    n++;\n    printf(\"%d \", n);\n}\n\nint main(void) {\n    count(); count(); count();\n    printf(\"\\n\");\n    return 0;\n}", "c"),
    Q("hard", P, "11", ["25", "13", "10"], "The macro expands to 2 + 3 * 2 + 3 = 11. Write #define SQUARE(x) ((x) * (x)).", "#define SQUARE(x) x * x\nprintf(\"%d\\n\", SQUARE(2 + 3));", "c"),
    Q("medium", P, "4", ["260", "255", "0"], "uint8_t holds 0-255, so 260 wraps to 260 - 256 = 4.", "uint8_t x = 250;\nx = x + 10;\nprintf(\"%u\\n\", (unsigned)x);", "c"),
    Q("easy", P, "16 25", ["8 50", "16 50", "4 25"], "Shifting left by 4 multiplies by 16; shifting right by 2 divides by 4.", "printf(\"%d %d\\n\", 1 << 4, 100 >> 2);", "c"),
])
QS["s3"] = ("embmcu", [
    Q("easy", "How is a microcontroller different from a microprocessor?", "It has the CPU, memory and peripherals on one chip", ["It always runs a full desktop operating system", "It has no flash, so it loads code from a disk", "It cannot handle interrupts from outside pins"], "A microprocessor needs external RAM, storage and peripherals."),
    Q("easy", "Where does the firmware normally live on an MCU like an STM32?", "In on-chip flash memory", ["In RAM only, loaded at power-on", "In the CPU registers", "On an SD card next to the chip"], "Code runs from flash; variables live in RAM."),
    Q("medium", "To use a GPIO pin as an output on an STM32 at register level, you first…", "enable the port clock, then set the pin's mode bits", ["write 1 to the output data register only", "change the linker script to map the pin", "set the pin's interrupt priority to the lowest"], "A peripheral without its clock enabled ignores writes."),
    Q("medium", "Which order does a C firmware build follow?", "Preprocess, compile, assemble, link, then flash", ["Link, compile, preprocess, assemble, then flash", "Compile, link, preprocess, assemble, then flash", "Assemble, preprocess, link, compile, then flash"], "The linker joins object files and places them using the linker script."),
    Q("medium", "What does the linker script tell the linker?", "Where flash and RAM are, their sizes, and where each section goes", ["Which compiler warnings and optimisation levels to use for the build", "How fast the CPU clock must run after reset", "Which pins are inputs and which are outputs"], "It places .text in flash and .data and .bss in RAM."),
    Q("easy", "The .bss section holds…", "global and static variables that start at zero", ["constant text strings only", "the machine code of the program", "local variables of the current function"], "Initialised globals go in .data; locals live on the stack."),
    Q("medium", "Before main() runs on a Cortex-M, the startup code usually…", "sets the stack, copies .data to RAM and clears .bss", ["erases the whole flash and reloads it", "connects to the PC over USB first", "turns on every peripheral clock at once"], "Then it calls SystemInit (clock set-up) and main()."),
    Q("easy", "An SWD or JTAG debugger lets you…", "flash the chip, set breakpoints and read memory", ["power the board from mains electricity", "replace the MCU's crystal oscillator", "send Wi-Fi packets to the board"], "Tools like ST-LINK with GDB or the IDE debugger use it."),
    Q("hard", "This sets GPIO pin 5 to output mode (01) in a 2-bits-per-pin mode register. What does it print?", "0xFFFFF7FF", ["0xFFFFF3FF", "0xFFFFFBFF", "0xFFFFFFDF"], "Bits 10-11 belong to pin 5: clearing gives 0xFFFFF3FF, then setting bit 10 gives 0xFFFFF7FF.", "unsigned int moder = 0xFFFFFFFF;\nint pin = 5;\nmoder &= ~(3u << (pin * 2));\nmoder |= (1u << (pin * 2));\nprintf(\"0x%08X\\n\", moder);", "c"),
    Q("hard", "A battery sensor node must read a sensor once a minute for two years. What is the best approach?", "Sleep in a low-power stop mode and wake on an RTC alarm", ["Count to one minute in a busy loop at full speed", "Stay at full clock speed but switch off the LED", "Let the watchdog reset the chip every minute"], "The MCU then draws microamps most of the time instead of milliamps."),
])
QS["s4"] = ("embperiph", [
    Q("easy", "A good interrupt service routine (ISR) should be…", "short: set a flag or copy data, then return", ["long, so all the work finishes inside it", "full of printf calls for easy debugging", "written to wait for the next interrupt"], "Long ISRs delay other interrupts and the rest of the program."),
    Q("medium", "A timer runs from a 16 MHz clock with a divide-by-16 prescaler and overflows every 1000 counts. What is the overflow period?", "1 ms", ["10 ms", "0.1 ms", "16 ms"], "16 MHz / 16 = 1 MHz, so each count is 1 us; 1000 counts = 1 ms."),
    Q("easy", "A 5 V PWM signal has a 25% duty cycle. What is its average voltage?", "1.25 V", ["2.5 V", "0.25 V", "3.75 V"], "Average = duty x high level = 0.25 x 5 V."),
    Q("medium", "A 12-bit ADC has a 3.3 V reference. About how big is one step (1 LSB)?", "about 0.8 mV", ["about 3.2 mV", "about 12.9 mV", "about 0.2 mV"], "3.3 V / 4096 = 0.81 mV. A 10-bit ADC gives about 3.2 mV."),
    Q("medium", "A 12-bit ADC reading is turned into volts. What does this print?", "1.65", ["1.64", "2.05", "3.30"], "2048 x 3.3 / 4095 = 1.6504, printed with 2 decimals.", "int raw = 2048;\nfloat v = raw * 3.3f / 4095;\nprintf(\"%.2f\\n\", v);", "c"),
    Q("easy", "What does a watchdog timer do?", "Resets the MCU if the firmware hangs and stops refreshing it", ["Measures room temperature for the firmware", "Counts how many times a button is pressed", "Keeps the real-time clock running from the backup battery when power fails"], "Refresh it from the main loop only when the system is healthy."),
    Q("medium", "Why use DMA for a fast ADC or UART stream?", "It moves data to memory without the CPU copying each byte", ["It makes the ADC more accurate by itself", "It encrypts the data before storing it", "It lets the MCU run without any clock"], "The CPU is free for other work and gets an interrupt when a block is done."),
    Q("easy", "One press of a button is counted as 3 or 4 presses. What is the likely cause?", "Contact bounce; debounce in software or with an RC filter", ["The MCU clock is far too slow for buttons", "The ADC reference voltage is set wrong", "The flash memory is almost full"], "Mechanical contacts make several edges for a few milliseconds."),
    Q("hard", "On an 8-bit MCU, main() does counter++ on a 16-bit variable that an ISR also changes. What is the risk?", "The update is not atomic, so a change can be lost; guard it", ["None, because ++ on any variable is always a single machine instruction", "The compiler will turn counter into a float", "The ISR will stop firing after 255 counts"], "Disable interrupts briefly (or use an atomic block) around the read-modify-write."),
    Q("hard", "On a Cortex-M, a UART interrupt (priority 1) and a timer interrupt (priority 3) become pending together. Which runs first?", "The UART, since a lower number is a higher priority", ["The timer, since a higher number is a higher priority", "Both run at the same time on the one core", "Whichever one was enabled first in the code"], "On ARM Cortex-M, priority 0 is the most urgent."),
])
QS["s5"] = ("embproto", [
    Q("easy", "UART at 8N1 sends how many bits on the wire for each data byte?", "10", ["8", "9", "11"], "1 start bit + 8 data bits + 1 stop bit."),
    Q("medium", "At 115200 baud with 8N1, about how many bytes per second can a UART send at most?", "11520", ["14400", "115200", "12800"], "Each byte takes 10 bits: 115200 / 10 = 11520."),
    Q("easy", "Which signal lines does I2C use, apart from ground?", "Two: SDA and SCL", ["Four: MOSI, MISO, SCK and CS", "One: a single data wire", "Three: TX, RX and a clock"], "Many devices share the two lines, each with its own address."),
    Q("easy", "How does an SPI master pick which slave to talk to?", "It pulls that slave's chip-select (CS) line low", ["It sends a 7-bit address before the data", "It changes the baud rate for each slave", "It waits for the slave's ID on the MISO line"], "Each slave usually has its own CS line."),
    Q("medium", "An I2C device has the 7-bit address 0x48. What does this print for the write and read address bytes?", "0x90 0x91", ["0x48 0x49", "0x24 0x25", "0x90 0x48"], "The address is shifted left by one; bit 0 is 0 for write and 1 for read.", "uint8_t addr = 0x48;\nprintf(\"0x%02X 0x%02X\\n\", addr << 1, (addr << 1) | 1);", "c"),
    Q("hard", "Two CAN nodes start sending together with IDs 0x120 and 0x0A5. Which frame wins arbitration?", "0x0A5, because the lower ID wins", ["0x120, because the higher ID wins", "Neither; both frames are dropped", "The node nearer the bus end wins"], "Dominant 0 bits override recessive 1 bits, so the lower ID keeps the bus without losing any time."),
    Q("medium", "Why is RS-485 used instead of RS-232 on factory floors?", "Its differential pair suits long cables and many nodes", ["It needs no ground or reference at all", "It is faster because it uses light", "It works only between two devices"], "RS-485 runs hundreds of metres with up to 32 standard loads; RS-232 is point to point and short."),
    Q("medium", "A high-speed CAN bus is normally terminated with…", "a 120 ohm resistor at each end", ["a 4.7 kilo-ohm pull-up on each node", "one 1 kilo-ohm resistor in the middle", "nothing; CAN needs no termination"], "Two 120 ohm ends give about 60 ohm between CAN-H and CAN-L when measured with power off."),
    Q("hard", "In this ring buffer, what does the code print?", "3 3", ["3 11", "5 3", "3 0"], "head - tail = 3 bytes used; after 5 more bytes head wraps: (6 + 5) % 8 = 3.", "#define SIZE 8\nunsigned head = 6, tail = 3;\nunsigned used = (head - tail) % SIZE;\nhead = (head + 5) % SIZE;\nprintf(\"%u %u\\n\", used, head);", "c"),
    Q("medium", "Modbus RTU on an RS-485 line usually works as…", "a master that polls slaves one by one by address", ["every device sending whenever it likes", "a broker passing messages between apps", "a wireless mesh with no wires at all"], "Energy meters, drives and PLCs in Indian plants often use it."),
])
QS["s6"] = ("embrtos", [
    Q("easy", "What does an RTOS give you over a simple super loop?", "Tasks with priorities, so urgent work can preempt slow work", ["A faster CPU clock with no change to the code", "A built-in file system and web browser", "Freedom from ever needing interrupts"], "The scheduler switches tasks based on priority and events."),
    Q("easy", "A mutex in an RTOS is used to…", "let only one task use a shared resource at a time", ["make a task run twice as fast as before", "pass large data blocks between two boards", "turn the scheduler off for good"], "For example, two tasks printing on the same UART."),
    Q("medium", "Priority inversion is usually fixed with…", "priority inheritance on the mutex", ["a bigger stack for every task", "a faster UART baud rate", "a longer tick period"], "The low task holding the mutex is raised to the high task's priority until it releases it."),
    Q("medium", "What is the safe way to pass sensor readings from an ISR to a task?", "An RTOS queue, using its from-ISR send call", ["A global array with no protection at all", "Calling the task function from the ISR", "A long delay inside the ISR until the task runs"], "In FreeRTOS that is xQueueSendFromISR()."),
    Q("easy", "A task waiting for a semaphore that nobody has given yet is in which state?", "Blocked", ["Running", "Ready", "Deleted"], "Blocked tasks use no CPU until the event comes or the timeout ends."),
    Q("hard", "This is a small state machine. What does it print?", "0", ["2", "1", "3"], "IDLE stays IDLE, then RUN, stays RUN, then DONE, and DONE goes back to IDLE (0).", "#include <stdio.h>\n\nenum state { IDLE, RUN, DONE };\n\nenum state next(enum state s, int event) {\n    switch (s) {\n    case IDLE: return event ? RUN : IDLE;\n    case RUN:  return event ? DONE : RUN;\n    default:   return IDLE;\n    }\n}\n\nint main(void) {\n    enum state s = IDLE;\n    int events[] = {0, 1, 0, 1, 1};\n    for (int i = 0; i < 5; i++) s = next(s, events[i]);\n    printf(\"%d\\n\", s);\n    return 0;\n}", "c"),
    Q("medium", "A task crashes at random or corrupts nearby variables after a new feature. A common cause is…", "a stack overflow; raise its stack and turn on overflow checks", ["a wrong baud rate set on the debug UART port of the new board version", "too few comments in the new source file", "the IDE theme being set to dark mode"], "FreeRTOS can check stacks with configCHECK_FOR_STACK_OVERFLOW and report high-water marks."),
    Q("easy", "A bootloader is…", "a small program that runs first and can update the firmware", ["a special USB cable and adapter used to flash the chip from a PC", "a test that runs only inside the factory", "a section of RAM kept for local variables"], "It enables firmware updates over UART, USB or the air (OTA)."),
    Q("hard", "In FreeRTOS, which call should an ISR use to wake a task waiting on a semaphore?", "xSemaphoreGiveFromISR(), then yield if asked", ["xSemaphoreTake() with a long timeout", "vTaskDelay() for one tick inside the ISR", "printf() so the task sees the message"], "Only FromISR API calls are safe in an ISR, and they must not block."),
    Q("medium", "Three periodic tasks run every 10 ms, 50 ms and 200 ms. Under rate-monotonic scheduling, which gets the highest priority?", "The 10 ms task", ["The 200 ms task", "All three get the same", "The task created first"], "Rate-monotonic gives the shortest period the highest priority."),
])
QS["s7"] = ("embdebug", [
    Q("easy", "A logic analyser is best for…", "seeing and decoding digital signals like SPI, I2C and UART", ["measuring the exact analog noise on a supply", "flashing new firmware onto the chip", "checking the board's temperature"], "Many cheap analysers with free software decode protocols."),
    Q("easy", "An oscilloscope shows things a logic analyser cannot, such as…", "real voltage levels, rise times, noise and ringing", ["the C source line that is running", "the names of the variables in RAM", "the Git commit of the firmware"], "Use it for power rails, analog signals and signal quality."),
    Q("medium", "MISRA C is…", "a set of C coding rules for safe embedded code, common in automotive", ["a C compiler sold only for 8-bit chips", "a real-time operating system made only for safety-critical car systems", "a file format for firmware images"], "It bans risky constructs such as unchecked pointer maths and implicit conversions."),
    Q("medium", "Why run unit tests of firmware modules on a PC?", "Logic is tested fast and often, with hardware calls replaced by mocks", ["PCs run firmware faster than any MCU can", "It removes the need to ever test the firmware on the real hardware boards", "It makes the final binary smaller on flash"], "Tools like Unity and Ceedling build and run the tests with gcc."),
    Q("medium", "This adds bytes into an 8-bit checksum. What does it print?", "0x20", ["0x120", "0x1F", "0xF0"], "0x10 + 0x20 + 0xF0 = 0x120; an 8-bit variable keeps only 0x20.", "uint8_t data[] = {0x10, 0x20, 0xF0};\nuint8_t sum = 0;\nfor (int i = 0; i < 3; i++) sum += data[i];\nprintf(\"0x%02X\\n\", sum);", "c"),
    Q("easy", "Why tag each firmware release in Git?", "So you can rebuild exactly what is running in the field", ["So the binary runs faster on the board", "So the compiler skips its warnings", "So the flash memory lasts longer"], "When a customer reports a bug, you check out that tag and debug the same code."),
    Q("medium", "Common causes of a HardFault on a Cortex-M are…", "bad or null pointer access, stack overflow, or illegal memory access", ["a missing comment block at the top of main.c", "a slow UART baud rate set on the debug port while the program is running", "a long variable name in a header file"], "Read the fault status registers and the stacked PC to find the line."),
    Q("easy", "Static analysis tools for C find…", "bugs like null pointers and out-of-bounds access without running code", ["the fastest safe clock speed and voltage settings for your microcontroller", "noise on the power supply rails", "the best PCB layer stack-up"], "Examples are cppcheck, clang-tidy and MISRA checkers."),
    Q("hard", P, "4", ["3", "5", "8"], "x &= x - 1 clears the lowest set bit each loop; 0xB4 = 1011 0100 has 4 ones.", "unsigned x = 0xB4, n = 0;\nwhile (x) {\n    x &= x - 1;\n    n++;\n}\nprintf(\"%u\\n\", n);", "c"),
    Q("hard", "A board works on the bench but resets in the field whenever the motor starts. What do you suspect first?", "Supply dips or motor noise causing a brown-out reset", ["A spelling mistake in a log message", "The Git tag of the installed firmware", "The colour of the status LED on the board"], "Check the rail with a scope at motor start; add bulk capacitance, filtering and separate grounds."),
])
QS["s8"] = ("embdomain", [
    Q("easy", "In a car, an ECU is…", "an electronic control unit that runs one part of the vehicle", ["an energy cell unit that stores battery charge", "an external cable used only for charging", "an engine cooling unit with no electronics"], "A modern car has dozens of ECUs talking over CAN and other buses."),
    Q("medium", "AUTOSAR is…", "a standard software architecture for automotive ECUs", ["a car brand from Germany", "a type of CAN transceiver chip", "a free PCB design tool"], "Indian automotive software teams in Bengaluru and Pune work on AUTOSAR stacks."),
    Q("medium", "ISO 26262 is about…", "functional safety of electrical and electronic systems in road vehicles", ["data privacy, consent and security for mobile apps, websites and cloud services", "environmental management in factories", "radio rules for Wi-Fi and Bluetooth"], "It defines ASIL levels from A (lowest) to D (highest)."),
    Q("easy", "KiCad is…", "a free, open-source tool for schematics and PCB layout", ["a real-time operating system for MCUs", "a C compiler for ARM chips", "a cloud service for IoT data"], "Many Indian start-ups and students use it for their boards."),
    Q("medium", "A board fails its EMC test. Which change usually helps most?", "A solid ground plane, short fast traces and filters on cables", ["Adding more comments to the firmware code", "Raising the CPU clock to the maximum", "Using longer, unshielded wires between the boards to spread out the noise"], "Fast edges and long loops radiate; good layout and filtering cut emissions."),
    Q("easy", "IEC 62304 is a standard for…", "the software life cycle of medical devices", ["car engine control units", "railway signalling cables", "phone charger plugs"], "Medical device makers follow it along with quality systems like ISO 13485."),
    Q("medium", "With secure boot…", "the bootloader checks a signature so only the maker's firmware runs", ["the firmware boots faster by skipping all checks", "the device always boots from an SD card", "anyone can flash any firmware image over USB without needing a password or key"], "It stops tampered or copied firmware from running."),
    Q("easy", "Why do many ECE graduates write GATE?", "Its score is used for M.Tech admission and by many PSUs for hiring", ["It is a compulsory exam for every private embedded and VLSI job in India", "It replaces the B.Tech degree certificate", "It is a certificate in Arduino programming"], "Private companies mostly test skills directly in their own rounds."),
    Q("hard", "An MCU drives a brushless (BLDC) motor in an e-scooter. What does the firmware mainly do?", "Switch the three phases in sequence with PWM, using hall sensors or back-EMF", ["Turn a single relay on and off once each second", "Send the motor speed and battery level over Wi-Fi to the rider's phone every second", "Change the battery chemistry during the ride"], "Advanced drives use field-oriented control (FOC) for smooth, efficient torque."),
    Q("hard", "Why do satellite electronics, like those in ISRO missions, use ECC memory and radiation-tolerant parts?", "Radiation can flip bits, so errors must be found and corrected", ["It makes the satellite lighter for launch", "Flash and RAM chips do not work at all in space without these special parts", "It lets the satellite connect to home Wi-Fi"], "Single-event upsets are common in orbit; designs add ECC, watchdogs and redundancy."),
])
QS["s9"] = ("embproj", [
    Q("easy", "What makes an embedded project convincing in an interview?", "A demo video, the schematic, code on GitHub and measured results", ["A photo of the board box with the parts list", "A list of every MCU you have heard of", "A course certificate with no project behind it"], "Show that it works and that you know why."),
    Q("medium", "Which line about an embedded project is strongest?", "STM32 energy meter sampling at 1 kHz, error under 2% against a reference meter", ["Did a project on microcontrollers in college", "Know Arduino, STM32, ESP32, Raspberry Pi, embedded C, RTOS, CAN, SPI and I2C", "Worked with sensors and some C programming"], "Specific numbers invite good follow-up questions."),
    Q("easy", "A good embedded project README includes…", "a block diagram, parts, pin connections, build and flash steps and test results", ["only the project title and a single photo", "the full datasheets of every part copied in, plus links to every video you watched", "nothing; the code explains itself"], "Someone else should be able to rebuild it."),
    Q("medium", "Which order works best to walk an interviewer through your project?", "Requirement, block diagram, MCU choice, firmware design, testing, improvements", ["Start with the code line by line and skip the rest", "Talk only about the parts you bought online", "Show the video and say nothing more about it"], "A clear story shows clear engineering thinking."),
    Q("hard", "Before making your firmware repo public, you should…", "remove Wi-Fi passwords, API keys and signing keys from the code and history", ["add the device's private signing key and Wi-Fi details so others can test it easily", "commit the build folder with all binaries", "nothing, because firmware code is harmless"], "Secrets left in old commits are still public; rewrite history or rotate the keys."),
])

TASKS = {
    "s1": ["Build an LED circuit on a breadboard with the right series resistor; measure the current with a multimeter and compare it with your calculation.",
           "Read the datasheet of one MCU (for example STM32F103 or ATmega328P) and note its supply range, flash, RAM, GPIO current limit and package."],
    "s2": ["Write C functions to set, clear, toggle and test a bit in a uint32_t, and test them with gcc on your laptop.",
           "Write a C program that stores 5 sensor readings in an array of structs and prints the average, minimum and maximum."],
    "s3": ["Blink an LED on an STM32 or Arduino board by writing the GPIO registers directly (no library), then measure the blink period.",
           "Open the map file of your build and note the sizes of .text, .data and .bss; explain what is in each."],
    "s4": ["Use a timer interrupt to toggle an LED every 500 ms and check the period on an oscilloscope or logic analyser.",
           "Read a potentiometer with the ADC and set an LED's brightness with PWM; add a debounced button that switches modes."],
    "s5": ["Send sensor readings from your board to a PC over UART at 115200 baud and view them in a serial terminal.",
           "Read a sensor over I2C (for example BMP280 or LM75), capture the bus with a logic analyser and label the address, ACK and data bytes."],
    "s6": ["Create two FreeRTOS tasks (one blinks an LED, one reads a sensor) and pass the readings between them with a queue.",
           "Build a small demo of priority inversion, then fix it with a mutex that has priority inheritance and show the difference in timing."],
    "s7": ["Write unit tests with Unity for your bit functions and a ring buffer module, and run them on your laptop.",
           "Cause a HardFault on purpose (write through a null pointer), then use the debugger and fault registers to find the faulting line."],
    "s8": ["Draw the schematic of your sensor board in KiCad and lay out a 2-layer PCB.",
           "Write a one-page note comparing embedded work in automotive, consumer and defence/space companies in India: products, skills and standards."],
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


def run_c(code):
    if "main(" not in code:
        body = "\n".join("    " + line for line in code.splitlines())
        code = f"#include <stdio.h>\n#include <stdint.h>\n\nint main(void) {{\n{body}\n    return 0;\n}}\n"
    with tempfile.TemporaryDirectory() as d:
        src, exe = Path(d) / "q.c", Path(d) / "q"
        src.write_text(code)
        cc = subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-o", str(exe), str(src)], capture_output=True, text=True)
        if cc.returncode:
            return "COMPILE ERROR: " + cc.stderr
        if cc.stderr.strip():
            print("   warning:", cc.stderr.strip().splitlines()[0])
        res = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
        return " / ".join(line.rstrip() for line in res.stdout.strip().splitlines())


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if x["lang"] != "c":
                continue
            got = run_c(x["code"])
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    # numbers in non-code questions
    checks = [
        F(330) * F(1, 100) == F(33, 10), 0x3F == 63, (F(5) - 2) / F(1, 100) == 300, (5 - F(33, 10)) * F(2, 10) == F(34, 100),
        1 + F(9, 1) == 10, 21 % 16 == 0b0101, F(16_000_000, 16) == 1_000_000 and F(1000, 1_000_000) == F(1, 1000),
        F(25, 100) * 5 == F(5, 4), abs(3.3 / 4096 * 1000 - 0.8) < 0.01, 115200 // 10 == 11520, (-1) & 0xFF == 0xFF,
        "{:.2f}".format(2048 * 3.3 / 4095) == "1.65",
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
