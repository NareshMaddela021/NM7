#!/usr/bin/env python3
"""VLSI Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/vlsi-engineer.py            write both files
python3 scripts/paths/vlsi-engineer.py --verify   also run every Python question and check the digital-logic numbers

Verilog/Tcl output questions cannot be run here (no simulator or tclsh); they are hand-checked: vlsiverilog-4, vlsiverilog-5, vlsitools-5.
"""

import json
import math
import re
import subprocess
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

ROLE = "vlsi-engineer"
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


NPTEL = web("NPTEL (free IIT courses: Digital Circuits, CMOS VLSI Design, VLSI Physical Design)", "https://nptel.ac.in/")
NPTELYT = yt("NPTEL", "nptelhrd")
NESO = yt("Neso Academy", "nesoacademy")
VSD = yt("VLSI System Design", "VLSISystemDesign")
CHIPV = web("ChipVerify (Verilog, SystemVerilog and UVM tutorials)", "https://www.chipverify.com/")
EDAP = web("EDA Playground (free online Verilog/SystemVerilog simulator)", "https://www.edaplayground.com/")
VA = web("Verification Academy (Siemens, free courses)", "https://verificationacademy.com/")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Digital electronics foundations", time="4 weeks",
    note="Digital electronics is asked in every VLSI interview and in GATE ECE. Solve problems on paper daily.",
    groups=groups(1, [("Core", ["Number systems and codes", "Boolean algebra and K-maps", "Combinational circuits (mux, decoder, adder)", "Latches and flip-flops",
                                "Counters and shift registers", "Finite state machines (Moore, Mealy)", "Timing basics (setup, hold, propagation delay)"]),
                      ("Advanced", ["Two's complement arithmetic", "Carry-lookahead adders", "Gray code and its uses", "Static hazards"])]),
    tips=dict(pro=["Work through a standard digital design textbook's problems, not just videos.", "Draw timing diagrams by hand for every flip-flop circuit you study."],
              avoid=["Mixing up latches (level) and flip-flops (edge).", "Memorising K-map answers without the grouping rules."],
              edge=["Designing a sequence detector both as Moore and as Mealy", "Max clock frequency from flip-flop and gate delays"]),
    resources=[NPTEL, NESO, NPTELYT, yt("ALL ABOUT ELECTRONICS", "ALLABOUTELECTRONICS")]))
S.append(dict(n=2, title="CMOS and device basics", time="3 weeks",
    groups=groups(2, [("Core", ["MOSFET operation", "CMOS inverter", "NAND and NOR gates in CMOS", "Dynamic and leakage power", "Delay and fan-out", "Technology nodes"]),
                      ("Advanced", ["Transmission gates", "Latch-up", "Noise margins", "Process corners (PVT)", "Semiconductor fab flow overview"])]),
    tips=dict(pro=["Sketch the transistor circuit for each gate and reason about which transistors are on.", "Remember P = a x C x V x V x f: voltage matters most for dynamic power."],
              avoid=["Skipping device physics completely; interviewers ask why PMOS is wider.", "Thinking a '5 nm' node has one 5 nm feature."],
              edge=["FinFET vs planar transistors (concept)", "How Indian fab and packaging plants fit in the chain"]),
    resources=[NPTEL, NPTELYT, NESO, VSD]))
S.append(dict(n=3, title="Verilog HDL", time="5 weeks",
    groups=groups(3, [("Core", ["Modules and ports", "Data types (wire, reg, logic)", "Continuous assignment (assign)", "always blocks", "Blocking vs non-blocking",
                                "Writing combinational logic", "Writing sequential logic", "Testbenches and simulation", "Writing an FSM in Verilog"]),
                      ("Advanced", ["Parameters and generate", "Synthesisable vs non-synthesisable code", "Latch inference", "Tasks and functions"])]),
    tips=dict(pro=["Think hardware first: draw the circuit, then write the Verilog that describes it.", "Simulate everything in EDA Playground or Icarus Verilog and look at the waveforms."],
              avoid=["Writing Verilog like C with loops that do not map to hardware.", "Mixing blocking and non-blocking assignments in one always block."],
              edge=["Reading Cliff Cummings' papers on non-blocking assignments and CDC", "Writing parameterised, reusable modules"]),
    resources=[CHIPV, EDAP, web("Icarus Verilog (free simulator)", "https://steveicarus.github.io/iverilog/"), web("GTKWave (waveform viewer)", "https://gtkwave.sourceforge.net/"),
               web("Sunburst Design papers (Cliff Cummings)", "http://www.sunburst-design.com/papers/"), NESO, VSD]))
S.append(dict(n=4, title="RTL design and FPGA", time="4 weeks", milestone="FPGA Intern, RTL Design Trainee",
    groups=groups(4, [("Core", ["RTL design flow", "Synchronous FIFOs", "Clock dividers and enables", "Reset strategies", "FPGA architecture (LUTs, flip-flops, BRAM)",
                                "Synthesis and implementation in Vivado", "Constraints (XDC/SDC)", "Running a design on an FPGA board"]),
                      ("Advanced", ["Clock domain crossing (CDC)", "Asynchronous FIFO", "Pipelining", "AXI and APB bus basics"])]),
    tips=dict(pro=["Get a low-cost FPGA board and see your design run: an LED, a UART, a VGA pattern.", "Read the synthesis report for latches, warnings and resource use."],
              avoid=["Making clocks from logic or counters instead of using clock enables.", "Crossing clock domains with no synchroniser."],
              edge=["Open-source FPGA flow with Yosys", "Reading an AXI timing diagram"]),
    resources=[web("AMD Vivado design tools", "https://www.xilinx.com/products/design-tools/vivado.html"), web("Yosys open synthesis suite", "https://yosyshq.net/yosys/"),
               web("ZipCPU blog (FPGA design and verification)", "https://zipcpu.com/"), CHIPV, VSD]))
S.append(dict(n=5, title="SystemVerilog and verification", time="5 weeks",
    groups=groups(5, [("Core", ["Verification plan", "SystemVerilog data types", "Classes and OOP", "Constrained random stimulus", "Functional coverage",
                                "Assertions (SVA)", "Interfaces and modports", "Self-checking testbenches"]),
                      ("Advanced", ["UVM overview (agents, sequences)", "Code coverage", "Scoreboards and reference models", "Formal verification overview"])]),
    tips=dict(pro=["Most VLSI fresher openings in India are in design verification; SystemVerilog and UVM basics pay off.", "Write the verification plan before the testbench: features, checks, coverage."],
              avoid=["Testbenches that only print values without checking them.", "Chasing 100% code coverage while features stay untested."],
              edge=["Writing a small UVM environment for an APB slave", "Assertions that catch protocol errors early"]),
    resources=[VA, CHIPV, EDAP, web("Accellera UVM standard", "https://www.accellera.org/downloads/standards/uvm"), VSD]))
S.append(dict(n=6, title="Synthesis and static timing analysis", time="4 weeks",
    groups=groups(6, [("Core", ["Logic synthesis basics", "Setup and hold checks", "Slack and critical path", "Clock skew and jitter", "Timing constraints (create_clock, I/O delay)",
                                "False and multicycle paths", "Fixing timing violations"]),
                      ("Advanced", ["On-chip variation (OCV)", "Low-power design (clock and power gating)", "Multi-voltage design and UPF (concept)"])]),
    tips=dict(pro=["Solve setup and hold slack questions by hand until they are quick.", "Read real timing reports line by line: launch, capture, arrival, required."],
              avoid=["Slowing the clock to fix a hold violation (it does not help).", "Adding false paths just to hide violations."],
              edge=["Useful skew to fix setup", "Timing at multiple corners and modes"]),
    resources=[NPTEL, VSD, web("OpenSTA (open-source timing analyser)", "https://github.com/The-OpenROAD-Project/OpenSTA"), NPTELYT]))
S.append(dict(n=7, title="Physical design flow", time="4 weeks", milestone="Physical Design Trainee, Design Verification Trainee",
    groups=groups(7, [("Core", ["Floorplanning", "Placement", "Clock tree synthesis (CTS)", "Routing", "DRC and LVS", "Parasitic extraction", "Sign-off overview"]),
                      ("Advanced", ["IR drop and electromigration", "Open-source flow (OpenROAD, SkyWater PDK)", "DFT basics (scan chains, ATPG)", "Tape-out and post-silicon"])]),
    tips=dict(pro=["Run a small design through an open-source flow to see each stage's output.", "Learn the words: utilisation, congestion, skew, DRC, LVS, antenna."],
              avoid=["Ignoring congestion maps until routing fails.", "Treating sign-off checks as a last-day formality."],
              edge=["Tiny Tapeout: getting a tiny design made on a real shared chip", "Reading DEF/LEF files"]),
    resources=[web("The OpenROAD Project", "https://theopenroadproject.org/"), web("SkyWater 130 nm open PDK docs", "https://skywater-pdk.readthedocs.io/"),
               web("Tiny Tapeout", "https://tinytapeout.com/"), VSD, NPTEL]))
S.append(dict(n=8, title="Scripting, tools and the chip industry", time="3 weeks",
    groups=groups(8, [("Core", ["Linux for VLSI engineers", "Shell scripting", "Tcl for EDA tools", "Python for automation", "Git", "Reading specs and waveforms"]),
                      ("Advanced", ["Perl in older flows", "Indian semiconductor ecosystem (design centres, fabs, OSAT)", "GATE ECE, M.Tech and PSU routes", "Analog and mixed-signal overview"])]),
    tips=dict(pro=["Automate one boring task: running regressions, parsing reports, collecting coverage.", "Know where your role sits: architecture, RTL, DV, DFT, PD, analog or post-silicon validation."],
              avoid=["Clicking through GUIs for tasks a 10-line script can do.", "Believing every paid 'VLSI course' guarantees a job; check what you will build."],
              edge=["Following India Semiconductor Mission news: fabs, ATMP/OSAT units and design schemes", "Regular expressions for log parsing"]),
    resources=[web("India Semiconductor Mission", "https://ism.gov.in/"), web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"),
               web("Tcl documentation", "https://www.tcl.tk/doc/"), yt("Corey Schafer", "coreyms"), VSD]))
projects = [
    {"id": "s9-uart-on-fpga", "title": "UART transmitter and receiver on FPGA", "brief": "A UART with baud-rate generator, TX and RX in Verilog, tested in simulation and on an FPGA board talking to a PC terminal."},
    {"id": "s9-sync-and-async-fifo", "title": "Synchronous and asynchronous FIFO", "brief": "Both FIFOs in Verilog with Gray-code pointers for the async one, a SystemVerilog testbench, assertions and coverage."},
    {"id": "s9-simple-risc-v-or-8-bit-cpu", "title": "Simple RISC-V or 8-bit CPU", "brief": "A single-cycle or pipelined CPU running a small test program, with a testbench that checks register values."},
    {"id": "s9-apb-slave-with-uvm-testbench", "title": "APB slave with a UVM-style testbench", "brief": "An APB register block with a driver, monitor, scoreboard and coverage, plus a test plan and coverage report."},
]
S.append(dict(n=9, title="Projects", time="6-8 weeks", milestone="VLSI Engineer (fresher): RTL, DV or PD",
    note="A project ticks only when you add its GitHub link and a waveform, report or video link.", demoLabel="Waveform, report or video link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Add waveforms, synthesis and timing reports, and coverage numbers to every README.", "Pick projects that match the role you want: DV projects for DV jobs, timing work for PD."],
              avoid=["Copying a CPU from GitHub without understanding each stage.", "Uploading licensed tool or PDK files to a public repo."],
              edge=["Submitting a design to Tiny Tapeout", "Running a design through OpenROAD to GDS"]),
    resources=[web("GitHub", "https://github.com/"), EDAP, web("Tiny Tapeout", "https://tinytapeout.com/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2-3 weeks", framework="Spec -> Micro-architecture -> RTL -> Verification -> Synthesis and timing -> Sign-off",
    groups=groups(10, [("Rounds", ["Digital electronics", "Verilog coding on paper", "CMOS and timing (STA)", "Verification concepts (SystemVerilog, UVM)", "Domain round (RTL, DV or PD)", "Explaining your own projects"])]),
    tips=dict(pro=["Write Verilog on paper and draw the hardware it makes.", "Solve 5 setup/hold slack problems a day in the last two weeks."],
              avoid=["Listing every EDA tool name without having used them.", "Mixing up setup and hold fixes under pressure."],
              edge=["Explaining a bug your testbench caught", "Talking through a CDC design choice"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "7-9 months"
road = {
    "id": ROLE,
    "title": "VLSI Engineer",
    "line": f"Design and verify the chips inside phones, cars and servers: digital electronics, CMOS, Verilog, RTL and FPGA, SystemVerilog verification, timing analysis, physical design and EDA scripting. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every transistor counts. Every bug found before tape-out saves crores.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Tech/M.Tech ECE or EEE student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already knows digital electronics and some Verilog", "time": "4-5 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works in RTL, DV, PD or FPGA", "time": "2-3 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for FPGA Engineer, Design Verification Trainee, Physical Design Trainee and Post-silicon Validation roles. Most VLSI jobs are in Bengaluru, Hyderabad and Noida. Many companies hire M.Tech graduates, so a good GATE ECE score helps, but strong projects with code and reports also get B.Tech freshers in.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Solve digital electronics problems quickly", "Write synthesisable Verilog for real blocks", "Run designs on an FPGA",
               "Verify designs with SystemVerilog, assertions and coverage", "Read timing reports and fix setup and hold", "Explain the full chip design flow"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

SLOTS = [0, 2, 3, 1, 3, 1, 0, 2, 1, 3, 0, 2]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


QS = {}
QS["s1"] = ("vlsidig", [
    Q("easy", "A + A.B simplifies to…", "A", ["B", "A.B", "A + B"], "Absorption law: A + AB = A(1 + B) = A."),
    Q("easy", "How many select lines does an 8-to-1 multiplexer need?", "3", ["8", "2", "4"], "2^3 = 8 inputs."),
    Q("medium", "What is -20 in 8-bit two's complement?", "11101100", ["00010100", "11101011", "10010100"], "Invert 00010100 to get 11101011, then add 1. 11101011 is one's complement; 10010100 is sign-magnitude."),
    Q("medium", "What is the Gray code for binary 0110?", "0101", ["0111", "0100", "1001"], "Gray = b XOR (b >> 1) = 0110 XOR 0011 = 0101."),
    Q("easy", "In a Moore machine, the outputs depend on…", "the current state only", ["the current state and inputs", "the inputs only, not the state", "the next state and the clock"], "Mealy outputs depend on the state and the inputs, so they can react in the same cycle."),
    Q("medium", "F(A, B, C) = sum of minterms (0, 1, 2, 3). What is the simplest form?", "NOT A", ["NOT B", "NOT A AND NOT B", "C"], "Minterms 0-3 are exactly the rows where A = 0."),
    Q("medium", "A ripple counter made of 4 toggle flip-flops divides the input clock frequency by…", "16", ["4", "8", "32"], "Each stage divides by 2: 2^4 = 16."),
    Q("easy", "The setup time of a flip-flop is…", "how long data must be stable before the clock edge", ["how long data must stay stable after the clock edge", "the delay from clock edge to the output change", "the time the flip-flop needs to power up"], "Stable time after the edge is the hold time; clock to output is tclk-q."),
    Q("hard", "Clock-to-Q is 1 ns, the logic between two flip-flops takes 6 ns and setup time is 1 ns. What is the maximum clock frequency?", "125 MHz", ["166.7 MHz", "142.9 MHz", "100 MHz"], "Minimum period = 1 + 6 + 1 = 8 ns, so f = 1 / 8 ns = 125 MHz."),
    Q("hard", "An FSM has 6 states. How many flip-flops does it need with one-hot and with binary encoding?", "6 one-hot, 3 binary", ["3 one-hot, 6 binary", "6 one-hot, 6 binary", "4 one-hot, 3 binary"], "One-hot uses one flip-flop per state; binary needs ceil(log2 6) = 3."),
])
QS["s2"] = ("vlsicmos", [
    Q("easy", "In a CMOS inverter with the input high…", "the NMOS is on, the PMOS is off and the output is low", ["the PMOS is on, the NMOS is off and the output is high", "both transistors are on and current flows all the time", "both transistors are off and the output floats"], "Only one network conducts in steady state, so static current is tiny."),
    Q("easy", "How many transistors does a standard 2-input CMOS NAND gate use?", "4", ["2", "6", "8"], "Two NMOS in series and two PMOS in parallel."),
    Q("medium", "Supply voltage drops from 1.0 V to 0.8 V with everything else the same. Dynamic power becomes about…", "64% of before", ["80% of before", "36% of before", "50% of before"], "Dynamic power goes with V squared: 0.8 x 0.8 = 0.64."),
    Q("medium", "Why is NAND usually preferred over NOR in CMOS?", "NOR puts the slower PMOS transistors in series", ["NAND gates need no PMOS transistors at all", "NOR gates cannot be built in CMOS", "NAND gates use no power at all while their inputs are switching"], "Holes are slower than electrons, so series PMOS makes NOR slower or forces bigger transistors."),
    Q("easy", "Leakage power is the power that…", "flows even when the circuit is not switching", ["flows only while the clock is toggling", "is used only by the I/O pads when they drive signals off chip", "is zero in every modern chip"], "It grows at smaller nodes; power gating cuts it."),
    Q("medium", "PVT in chip design stands for…", "process, voltage and temperature", ["power, voltage and timing", "placement, verification and testing", "pins, vias and tracks"], "Designs are checked across PVT corners such as slow, typical and fast."),
    Q("medium", "Latch-up in CMOS is…", "a parasitic path that shorts supply to ground", ["a latch that synthesis infers from badly written Verilog code", "a flip-flop that holds its value", "a timing check done after routing"], "Guard rings and well taps prevent it."),
    Q("easy", "Today, node names like '7 nm' are best described as…", "a label for a process generation, not one exact size", ["the exact gate length of every transistor", "the thickness of the whole silicon wafer before it is cut into dies", "the width of the widest metal wire"], "Different features on the chip have different sizes."),
    Q("hard", "Which order matches the basic steps used again and again in a fab to build each layer?", "Deposit or oxidise, lithography, etch, then implant or clean", ["Etch, test, package, then lithography", "Package, lithography, deposit, then etch, and finally grow the wafer crystal", "Implant, package, test, then deposit"], "Packaging and final test (ATMP/OSAT) come after the wafer is finished."),
    Q("hard", "Why is a PMOS usually made about 2-3 times wider than the NMOS in an inverter?", "Holes move slower than electrons, so PMOS needs more width", ["PMOS transistors leak less, so they need to be bigger", "Wider PMOS lowers the supply voltage of the chip", "Foundry rules forbid PMOS and NMOS of equal width"], "Matching drive strength gives similar rise and fall times."),
])
QS["s3"] = ("vlsiverilog", [
    Q("easy", "Which Verilog keyword starts a design block?", "module", ["entity", "class", "component"], "entity and component are VHDL words."),
    Q("easy", "A continuous assign statement models…", "combinational logic that drives a wire all the time", ["a flip-flop that changes on the clock", "a loop that runs only in simulation and never becomes real hardware", "a memory that keeps data after power off"], "For example: assign y = a & b;"),
    Q("medium", "In a clocked always @(posedge clk) block, you should normally use…", "non-blocking assignments (<=)", ["blocking assignments (=)", "assign statements", "initial blocks"], "Non-blocking updates all registers together at the edge, like real flip-flops."),
    Q("medium", "Before a clock edge a = 1 and b = 0. What are a and b after one edge?", "a = 0, b = 1", ["a = 0, b = 0", "a = 1, b = 1", "a = 1, b = 0"], "Non-blocking assignments read old values first, so the two registers swap.", "always @(posedge clk) begin\n    a <= b;\n    b <= a;\nend", "verilog"),
    Q("hard", "Same start (a = 1, b = 0), now with blocking assignments. What are a and b after one edge?", "a = 0, b = 0", ["a = 0, b = 1", "a = 1, b = 1", "a = 1, b = 0"], "a = b sets a to 0 at once; then b = a copies the new 0.", "always @(posedge clk) begin\n    a = b;\n    b = a;\nend", "verilog"),
    Q("medium", "Which code makes synthesis infer an unwanted latch?", "An always @(*) block with if but no else for an output", ["An always @(posedge clk) block with a reset", "An assign statement that uses a ternary operator to pick between two inputs", "A case statement with a default branch"], "When no branch assigns the output, it must keep its old value, which needs a latch."),
    Q("easy", "A testbench is…", "code that drives the design's inputs and checks outputs in simulation", ["the part of the chip that tests itself after tape-out", "a board used to hold the FPGA during tests", "the synthesis script that maps the RTL code to standard cell gates for the chip"], "It is not synthesised; it can use delays, files and $display."),
    Q("medium", "What is 4'b1010 & 4'b0110?", "4'b0010", ["4'b1110", "4'b1100", "4'b0100"], "Bitwise AND keeps 1 only where both bits are 1. 1110 is OR and 1100 is XOR."),
    Q("hard", "Which of these is not synthesisable for an ASIC?", "A #10 delay inside an always block", ["A case statement in always @(*)", "A parameter that sets a bus width", "A generate loop making 8 adders"], "Delays are simulation-only; synthesis ignores or rejects them."),
    Q("easy", "reg [7:0] data; declares…", "an 8-bit variable with bit 7 as the most significant", ["eight separate 1-bit wires that are each declared as a net of type wire", "a memory of 8 words", "a 7-bit bus with a sign bit"], "A memory would be reg [7:0] mem [0:N-1]."),
])
QS["s4"] = ("vlsifpga", [
    Q("easy", "FPGA logic is built mainly from…", "LUTs, flip-flops, block RAM and DSP blocks", ["fixed NAND gates wired at the factory", "analog op-amps and capacitors", "small CPUs running C code"], "Programmable routing joins these blocks as your design needs."),
    Q("easy", "Compared with an ASIC, an FPGA…", "can be reprogrammed, but costs more per unit at high volume", ["is always faster and uses less power than an ASIC built on the same node", "cannot hold any memory blocks", "needs a new mask set for every change"], "ASICs win on speed, power and unit cost at volume; FPGAs win on flexibility and no mask cost."),
    Q("medium", "A 100 MHz FPGA board must blink an LED at 1 Hz (toggle every 0.5 s). How many clock cycles between toggles?", "50,000,000", ["100,000,000", "25,000,000", "1,000,000"], "0.5 s x 100,000,000 cycles per second."),
    Q("medium", "What is the smallest counter width that can count up to 50,000,000?", "26 bits", ["25 bits", "24 bits", "32 bits"], "2^25 = 33.5 million is too small; 2^26 = 67.1 million is enough."),
    Q("medium", "A single control bit crosses from one clock domain to another. What is the usual fix?", "A two-flip-flop synchroniser in the receiving domain", ["A longer wire between the two blocks", "A blocking assignment in the sender", "Running both clock domains at exactly the same speed and hoping for the best"], "It cuts the chance that metastability spreads; multi-bit buses need a FIFO or handshake."),
    Q("hard", "Why do asynchronous FIFOs pass their pointers across domains in Gray code?", "Only one bit changes per step, so a sampled pointer is never far off", ["Gray code uses fewer bits than binary for the same depth", "Gray code makes the FIFO memory run at twice the speed", "Gray code removes the need for any synchroniser flops"], "A binary pointer can change many bits at once and be sampled as a wrong value."),
    Q("easy", "An XDC or SDC constraints file tells the tools…", "clock periods, pin locations and I/O timing", ["which simulator to use for tests", "how many engineers worked on it", "the order to read the Verilog files"], "Without clock constraints, timing analysis has nothing to check against."),
    Q("medium", "Adding a pipeline stage to a long data path mainly…", "allows a faster clock, at the cost of one more cycle of latency", ["removes all need for timing checks", "reduces the number of flip-flops and the area used by the design overall", "makes the design asynchronous"], "Shorter logic between registers means a shorter minimum period."),
    Q("hard", "On an AXI channel, when does a transfer happen?", "On a clock edge where both VALID and READY are high", ["Whenever VALID goes high, even if READY is low", "Only after an interrupt from the master", "On every clock edge after reset is released"], "The source holds data stable with VALID until the sink shows READY."),
    Q("easy", "How is a synchronous reset different from an asynchronous one?", "It acts only on a clock edge; an async reset acts at once", ["It works without any clock in the design, so it suits power-on reset only", "It resets only the memory blocks", "It is used only in simulation"], "Async resets are usually asserted at once and released synchronously."),
])
QS["s5"] = ("vlsidv", [
    Q("easy", "The main goal of design verification is to…", "find bugs by checking the design against the spec before tape-out", ["make the chip layout smaller and cheaper to produce at the chosen foundry", "choose the foundry and technology node", "write the user manual for the chip"], "A bug found after tape-out can cost a new mask set and months."),
    Q("easy", "The SystemVerilog logic type…", "can replace most uses of reg and wire, with a single driver", ["is only for analog signals", "can hold only one bit", "cannot be used in testbenches, only inside synthesisable RTL modules"], "Use wire (or tri) when several drivers share a net."),
    Q("medium", "Why use constrained random stimulus?", "Random values inside rules reach corner cases that hand tests miss", ["It removes the need for any checking", "It makes the simulation run without needing any seed or checker at all", "It always gives the same test every run"], "Fix the seed to repeat a failing run."),
    Q("medium", "Functional coverage tells you…", "which features and value combinations the tests really hit", ["which lines and branches of the RTL code were executed during the run", "how much power the design uses", "how many gates synthesis produced"], "Line and branch coverage are code coverage."),
    Q("medium", "What does this assertion check?", "Every cycle req is high, ack must come 1 to 3 cycles later", ["ack must be high in the same cycle as req", "req and ack must never be high together", "req must stay high for exactly 3 cycles"], "|-> is overlapping implication; ##[1:3] is a delay of 1 to 3 cycles.", "assert property (@(posedge clk) req |-> ##[1:3] ack);", "sv"),
    Q("easy", "In UVM, the driver…", "turns transactions into pin-level activity on the interface", ["compares the design outputs with the expected values from the model", "collects coverage from the monitor", "writes the RTL for the design"], "The monitor watches pins; the scoreboard checks results."),
    Q("medium", "A scoreboard in a testbench…", "compares the design's outputs with values from a reference model", ["drives clock and reset into the design", "stores the waveform files on disk", "picks random seeds for each test"], "It is where pass or fail is decided."),
    Q("hard", "Which values can x take with this constraint?", "2 and 4", ["2, 3, 4 and 5", "3 and 5", "0, 2 and 4"], "inside {[2:5]} allows 2-5; x % 2 == 0 keeps the even ones.", "rand bit [3:0] x;\nconstraint c { x inside {[2:5]}; x % 2 == 0; }", "sv"),
    Q("hard", "Code coverage is 100% but a bug is found in the lab. How is that possible?", "Every line ran, but not every feature or corner case was checked", ["Code coverage tools always count each executed line twice in their reports", "Lab bugs can never be caught in simulation", "100% code coverage means no checks were run"], "Pair code coverage with functional coverage and good checkers."),
    Q("easy", "Formal verification…", "proves properties hold for all inputs using maths", ["runs a design on an FPGA board", "measures chip power in the lab", "checks the layout against DRC rules"], "It suits control logic and protocols; simulation still covers big data paths."),
])
QS["s6"] = ("vlsista", [
    Q("easy", "In a timing report, negative slack means…", "the path fails timing", ["the path has spare time", "the path is a false path", "the clock is turned off"], "Slack = required time - arrival time."),
    Q("medium", "Clock period 5 ns, data arrives at 4.2 ns, setup time 0.3 ns, no skew. What is the setup slack?", "0.5 ns", ["-0.5 ns", "0.8 ns", "1.1 ns"], "Required = 5 - 0.3 = 4.7 ns; slack = 4.7 - 4.2 = 0.5 ns."),
    Q("medium", "How is a hold violation fixed?", "Add delay on the short data path", ["Lower the clock frequency", "Raise the clock frequency", "Remove the clock buffers"], "Hold checks do not depend on the clock period, so changing frequency does not help."),
    Q("easy", "The critical path is…", "the path with the worst slack, which limits clock speed", ["the path with the most flip-flops in a row between the input and output pins", "the path that is checked first", "the path from the reset pin"], "Improving it raises the maximum frequency."),
    Q("easy", "create_clock -period 2.5 [get_ports clk] (in ns) defines a clock of…", "400 MHz", ["250 MHz", "25 MHz", "2.5 GHz"], "1 / 2.5 ns = 400 MHz."),
    Q("medium", "set_false_path is used for…", "paths that never matter in real operation, so timing skips them", ["paths that fail timing and must be hidden from the final sign-off report", "paths that need two clock cycles", "paths inside one flip-flop"], "Use it carefully; a wrong false path hides real bugs."),
    Q("easy", "Logic synthesis turns…", "RTL into a gate-level netlist of standard cells", ["a gate-level netlist straight into the final GDS layout with routing", "C code into Verilog", "a layout into a schematic"], "Placement and routing then turn the netlist into a layout."),
    Q("medium", "Clock gating saves power by…", "stopping the clock to registers that are idle", ["raising the supply voltage", "removing all flip-flops", "running the chip at a higher clock"], "It cuts dynamic power, which comes from switching."),
    Q("hard", "The capture clock arrives later than the launch clock (positive skew). What does this do?", "Helps setup but makes hold harder", ["Helps hold but makes setup harder", "Helps both setup and hold", "Has no effect on timing"], "The capturing flip-flop gets more time for setup but must hold old data longer."),
    Q("hard", "A path is designed to take 2 clock cycles. How is it usually constrained?", "set_multicycle_path 2 -setup, with -hold 1", ["set_false_path on the whole path", "create_clock -period 2 on the path", "set_max_delay 0 on the path"], "Without the hold adjustment, the hold check moves too and becomes too strict."),
])
QS["s7"] = ("vlsipd", [
    Q("easy", "Which order follows the physical design flow?", "Floorplan, placement, clock tree synthesis, routing, sign-off", ["Routing, floorplan, placement, sign-off, clock tree", "Placement, routing, floorplan, clock tree, sign-off", "Sign-off, routing, placement, floorplan, clock tree"], "Each step needs the one before it."),
    Q("easy", "A DRC check makes sure…", "the layout follows the foundry's width and spacing rules", ["the RTL matches the specification written by the architecture team", "the chip meets its power budget", "the testbench reaches full coverage"], "DRC = design rule check."),
    Q("medium", "An LVS check compares…", "the layout with the schematic or netlist", ["the RTL with the testbench", "the timing report with the clock", "two versions of the spec"], "LVS = layout versus schematic."),
    Q("medium", "The main goal of clock tree synthesis is to…", "deliver the clock to all flip-flops with low skew", ["remove all clock buffers from the chip", "turn the clock off when not needed", "route signals before the clock"], "Transition and insertion delay also matter."),
    Q("medium", "IR drop on the power grid…", "lowers the voltage cells see, making them slower", ["raises the clock frequency on its own", "only affects the I/O pads", "is fixed by adding more flip-flops"], "A stronger grid (wider straps, more vias) reduces it."),
    Q("easy", "Floorplanning decides…", "die size, macro placement, I/O pins and the power plan", ["the RTL coding style of the team", "the random seeds for simulation", "the name of the final chip"], "A poor floorplan causes congestion and timing trouble later."),
    Q("medium", "Electromigration is…", "metal atoms moving under high current, which can break wires over time", ["a standard cell moving to a new spot during the placement step of the flow", "a clock skew that grows with heat", "a test that checks the package"], "Wider wires and more vias lower current density."),
    Q("easy", "Scan chains (DFT) connect flip-flops into shift registers so that…", "testers can load and read states to find manufacturing faults", ["the chip runs faster in normal mode", "the layout uses fewer metal layers", "the RTL needs no simulation"], "ATPG tools create the test patterns."),
    Q("hard", "After placement, a region shows heavy routing congestion. A sensible first fix is…", "lower the local cell density and revisit nearby macro placement", ["add more cells to the congested region", "remove the power grid from that region", "turn off DRC checks in that region"], "Placement blockages and better macro channels also help."),
    Q("hard", "An antenna violation means…", "a long metal wire can collect charge in the fab and damage a gate", ["the chip's radio antenna is too short", "a wire is shorter than the minimum width", "two clock domains share one buffer"], "Fixes: antenna diodes or jumping to a higher metal layer."),
])
QS["s8"] = ("vlsitools", [
    Q("easy", "Most EDA tools in chip companies run on…", "Linux", ["Android", "iOS", "MS-DOS"], "Learn the shell, file permissions, grep, sed and editors like vim."),
    Q("easy", "Tcl is used in VLSI mainly for…", "scripting EDA tools like synthesis, STA and P&R", ["writing the chip's RTL code in place of Verilog and SystemVerilog", "drawing schematics by hand", "making mobile apps"], "Most tool commands are Tcl commands."),
    Q("medium", "This Python reads slacks from a timing report. What does it print?", "2 -0.2", ["2 -0.05", "1 -0.2", "4 0.3"], "Two slacks are negative; the smallest is -0.20, printed as -0.2.",
      "report = \"\"\"path1 slack 0.12\npath2 slack -0.05\npath3 slack -0.20\npath4 slack 0.30\"\"\"\nslacks = [float(l.split()[-1]) for l in report.splitlines()]\nfails = [s for s in slacks if s < 0]\nprint(len(fails), min(slacks))", "python"),
    Q("medium", "Which command counts the lines that contain VIOLATED in timing.rpt?", "grep -c VIOLATED timing.rpt", ["wc VIOLATED timing.rpt", "cat -n VIOLATED timing.rpt", "find VIOLATED timing.rpt"], "grep -c prints the number of matching lines."),
    Q("medium", "What does this Tcl print?", "10", ["5", "$a * 2", "52"], "expr works out $a * 2 = 10, and puts prints it.", "set a 5\nset b [expr {$a * 2}]\nputs $b", "tcl"),
    Q("easy", "The India Semiconductor Mission is…", "a government programme to bring fabs, packaging and design to India", ["a private chip company in Bengaluru", "an exam for VLSI engineers", "a list of banned chip imports kept by the commerce ministry"], "It supports fabs, display fabs, ATMP/OSAT units and chip design."),
    Q("medium", "Micron's plant in Sanand, Gujarat is an ATMP unit. ATMP covers…", "assembly, testing, marking and packaging of chips", ["designing the chip's RTL code", "mining and refining raw silicon", "selling phones to customers"], "OSAT and ATMP happen after the wafer is made in a fab."),
    Q("easy", "Most VLSI jobs in Bengaluru, Hyderabad and Noida today are in…", "chip design and verification, not wafer fabrication", ["running wafer fabs inside the city", "repairing phones and laptops", "selling EDA tool licences"], "Global and Indian companies run large design centres in these cities."),
    Q("hard", "This adds up cell area. What does it print?", "450.0", ["460.0", "450", "465.0"], "120 x 1.0 + 40 x 4.5 + 300 x 0.5 = 120 + 180 + 150 = 450.0 (a float).",
      "cells = {\"NAND2\": 120, \"DFF\": 40, \"INV\": 300}\narea = {\"NAND2\": 1.0, \"DFF\": 4.5, \"INV\": 0.5}\nprint(sum(cells[c] * area[c] for c in cells))", "python"),
    Q("hard", "In a typical ASIC project, which order does the design move through?", "Architecture, RTL and verification, synthesis, physical design, sign-off, tape-out", ["Tape-out, sign-off, RTL, architecture, synthesis, physical design", "Physical design, architecture, tape-out, RTL, synthesis, sign-off", "Synthesis, tape-out, architecture, sign-off, RTL, physical design"], "Verification runs alongside RTL; DFT is added around synthesis."),
])
QS["s9"] = ("vlsiproj", [
    Q("easy", "What should a VLSI project repo show?", "RTL, testbench, waveforms, synthesis and timing reports and a README", ["only the final bitstream file", "a list of EDA tools you have heard of", "a course certificate and a long list of tools, without any code"], "Interviewers look for proof that it was simulated and checked."),
    Q("medium", "Which line about a VLSI project is strongest?", "Async FIFO with Gray pointers, 100% functional coverage, meets 200 MHz on Artix-7", ["Did a project on Verilog in my final year", "Know Verilog, SystemVerilog, UVM, STA, PD, DFT, Tcl, Perl, Python and all EDA tools", "Worked on FPGA and some digital design"], "Numbers and specifics lead to good follow-up questions."),
    Q("easy", "Why add waveform screenshots to the README?", "They show the design behaving correctly at a glance", ["They make the repo larger", "They replace the testbench", "They are needed to synthesise the RTL"], "Label the key signals and events."),
    Q("medium", "Which order works best to explain a design project?", "Spec, micro-architecture, RTL, verification, timing, results", ["Read the RTL line by line from the top", "Show the waveform and stop there", "List the tools and skip the design"], "It follows the real chip flow."),
    Q("hard", "Your project used a foundry PDK under an academic licence. What should you do before making the repo public?", "Leave out licensed PDK and tool files; share only your own RTL and reports", ["Upload the PDK so others can rerun it", "Share the licence file in the repo too", "Nothing; PDK files are always public"], "Open PDKs like SkyWater 130 nm can be shared freely."),
])

TASKS = {
    "s1": ["Design a 4-bit adder-subtractor on paper with full adders, then check it against a truth table you generate in Python.",
           "Draw the state diagrams of a 1011 sequence detector as a Moore and as a Mealy machine, and count the states of each."],
    "s2": ["Draw CMOS transistor circuits for an inverter, a 2-input NAND and a 2-input NOR, and mark which transistors are on for each input.",
           "Work out dynamic power for a block at 1 GHz, 0.9 V, 10 pF switched and activity 0.1; repeat at 0.8 V and compare."],
    "s3": ["Write a 4-bit up/down counter with reset in Verilog and simulate it in EDA Playground or Icarus Verilog with a testbench.",
           "Write the 1011 sequence detector FSM in Verilog and check its waveform in GTKWave or EDA Playground."],
    "s4": ["Build a UART transmitter in Verilog and run it on an FPGA board (or in simulation) sending 'HELLO' to a PC terminal.",
           "Write a synchronous FIFO with full and empty flags and test it with a self-checking testbench."],
    "s5": ["Write a SystemVerilog class-based testbench with constrained random stimulus and functional coverage for your FIFO.",
           "Add 3 SVA assertions to your FIFO (no write when full, no read when empty, count always in range) and break the RTL to see them fire."],
    "s6": ["Synthesise your counter or FIFO in Vivado or Yosys and read the timing report: note the critical path and its slack.",
           "Work out setup and hold slack by hand for 5 paths with given delays, then check your answers with a small Python script."],
    "s7": ["Run a small design through the OpenROAD flow scripts with the SkyWater 130 nm PDK and note area, timing and DRC results.",
           "Sketch a floorplan for a block with 2 memory macros and explain your pin, macro and power-grid choices."],
    "s8": ["Write a Python script that reads a timing report and lists all failing paths sorted by slack.",
           "Write a shell script that runs your simulation for 5 tests and prints pass or fail for each."],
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
    f_ok = all((m in (0, 1, 2, 3)) == (a == 0) for m, (a, b, c) in enumerate(product((0, 1), repeat=3)))
    checks = [
        format(256 - 20, "08b") == "11101100", format(0b0110 ^ (0b0110 >> 1), "04b") == "0101", f_ok, 2 ** 4 == 16,
        F(1000, 1 + 6 + 1) == 125, math.ceil(math.log2(6)) == 3, F(8, 10) ** 2 == F(64, 100),
        format(0b1010 & 0b0110, "04b") == "0010", F(1, 2) * 100_000_000 == 50_000_000,
        2 ** 25 < 50_000_000 <= 2 ** 26, (5 - F(3, 10)) - F(42, 10) == F(1, 2), F(1000, F(5, 2)) == 400,
        [x for x in range(16) if 2 <= x <= 5 and x % 2 == 0] == [2, 4], 2 ** 3 == 8,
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
