#!/usr/bin/env python3
"""Telecom / Network Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/telecom-engineer.py            write both files
python3 scripts/paths/telecom-engineer.py --verify   also run every Python question and check the RF and link numbers
"""

import json
import math
import re
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

ROLE = "telecom-engineer"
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


NPTEL = web("NPTEL (free IIT courses: Communication Systems, Wireless Communication, Optical Communication)", "https://nptel.ac.in/")
NPTELYT = yt("NPTEL", "nptelhrd")
NESO = yt("Neso Academy", "nesoacademy")
GPP = web("3GPP (4G and 5G standards body)", "https://www.3gpp.org/")
STN = web("ShareTechnote (LTE and 5G NR notes)", "https://www.sharetechnote.com/")
RS = yt("Rohde & Schwarz", "RohdeSchwarz")
TSSC = web("Telecom Sector Skill Council", "https://tsscindia.com/")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Communication fundamentals", time="3 weeks",
    note="These basics are in every telecom interview and in GATE ECE (Communications). Solve numbers on paper.",
    groups=groups(1, [("Core", ["Signals, frequency and wavelength", "Bandwidth and data rate", "Analog and digital modulation (AM, FM, QAM)", "Decibels (dB, dBm, dBi)", "Noise and SNR",
                                "Shannon capacity", "Multiplexing (TDM, FDM)"]),
                      ("Advanced", ["Sampling and Nyquist", "Error control coding basics", "OFDM"])]),
    tips=dict(pro=["Get fluent with dB maths: +3 dB doubles power, +10 dB is ten times, 0 dBm is 1 mW.", "Link each formula to a real case: why 5G needs wide bandwidth, why QAM fails at low SNR."],
              avoid=["Adding dBm values directly as if they were watts.", "Memorising modulation names without knowing bits per symbol."],
              edge=["Constellation diagrams and EVM", "Why higher frequencies travel shorter distances"]),
    resources=[NPTEL, NESO, NPTELYT, yt("ALL ABOUT ELECTRONICS", "ALLABOUTELECTRONICS")]))
S.append(dict(n=2, title="Networking basics for telecom", time="3 weeks",
    groups=groups(2, [("Core", ["OSI and TCP/IP models", "IP addressing and subnetting", "Switching and VLANs basics", "Routing basics", "TCP, UDP and ports", "DNS and DHCP", "Linux commands for telecom engineers"]),
                      ("Advanced", ["MPLS overview", "IPv6 in mobile networks", "QoS basics"])]),
    tips=dict(pro=["Mobile networks are IP networks now; learn subnetting and routing well.", "Practise Linux daily: logs, grep, ssh and tail -f are used in every NOC."],
              avoid=["Thinking telecom is only radio; most faults show up in IP and transport.", "Skipping UDP: voice and GTP tunnels run over it."],
              edge=["Reading a packet capture of a VoIP call", "Cisco CCNA as an extra certification"]),
    resources=[web("Cisco Networking Academy (free courses)", "https://www.netacad.com/"), yt("Practical Networking", "PracticalNetworking"), yt("Gate Smashers", "GateSmashers", "Hindi"),
               web("Wireshark documentation", "https://www.wireshark.org/docs/")]))
S.append(dict(n=3, title="Mobile networks: 2G to 4G", time="4 weeks", milestone="Telecom Trainee, Drive Test Engineer",
    groups=groups(3, [("Core", ["Cellular concept and frequency reuse", "Handover", "2G/3G overview (GSM, UMTS)", "4G LTE architecture (eNodeB, EPC)", "LTE measurements (RSRP, RSRQ, SINR)",
                                "VoLTE basics", "Spectrum bands used in India", "SIM, IMSI and authentication"]),
                      ("Advanced", ["LTE attach call flow", "Carrier aggregation", "MIMO"])]),
    tips=dict(pro=["Draw the LTE architecture from memory: UE, eNodeB, MME, SGW, PGW, HSS.", "Use a free network info app on an Android phone to see RSRP, RSRQ and the band you are on."],
              avoid=["Mixing up RSRP (signal strength) and SINR (signal quality).", "Thinking 2G/3G words no longer matter; many tools and interviews still use them."],
              edge=["Reading an attach call flow message by message", "Why low bands like 700/850/900 MHz cover rural India better"]),
    resources=[STN, GPP, NPTEL, RS, NESO]))
S.append(dict(n=4, title="5G networks", time="4 weeks",
    groups=groups(4, [("Core", ["5G use cases (eMBB, URLLC, mMTC)", "5G NR basics", "NSA vs SA", "5G core (AMF, SMF, UPF)", "mmWave vs mid-band", "Massive MIMO and beamforming", "Network slicing"]),
                      ("Advanced", ["Open RAN", "Private 5G networks", "Cloud-native core (containers)"])]),
    tips=dict(pro=["Compare every 5G part with its 4G match: gNodeB vs eNodeB, AMF vs MME, UPF vs SGW/PGW.", "Learn why mid-band (n78) carries most 5G traffic in India."],
              avoid=["Saying 5G is just faster 4G.", "Using marketing words in interviews without the technical idea behind them."],
              edge=["Running a 5G core lab with Open5GS on a laptop", "Private 5G in ports, mines and factories"]),
    resources=[STN, GPP, web("O-RAN Alliance", "https://www.o-ran.org/"), web("Open5GS (open-source 4G/5G core)", "https://open5gs.org/"), RS, NPTEL]))
S.append(dict(n=5, title="RF and radio planning", time="4 weeks",
    groups=groups(5, [("Core", ["Antennas: gain, beamwidth and tilt", "Path loss and link budget", "VSWR and return loss", "Coverage vs capacity planning", "Interference", "Drive testing", "Site surveys and tower basics"]),
                      ("Advanced", ["RF optimisation KPIs", "Using a spectrum analyser", "Indoor coverage (DAS, small cells)"])]),
    tips=dict(pro=["Build a link budget spreadsheet and play with antenna gain, cable loss and frequency.", "Drive-test data tells the truth: always check logs against what users report."],
              avoid=["Raising transmit power to fix every problem; it often adds interference.", "Ignoring cable and connector losses in the budget."],
              edge=["Planning tools like Atoll or Planet (concepts)", "Optimising tilts and azimuths from drive-test results"]),
    resources=[NPTEL, yt("W2AEW", "w2aew"), RS, STN]))
S.append(dict(n=6, title="Transmission and optical fibre", time="4 weeks",
    groups=groups(6, [("Core", ["Microwave links (line of sight, Fresnel zone)", "Optical fibre basics (single-mode, multi-mode)", "Fibre loss budget", "OTDR testing", "Splicing and connectors",
                                "SDH and DWDM overview", "FTTH and GPON"]),
                      ("Advanced", ["Backhaul and fronthaul", "IP/MPLS backhaul", "Fibre in rural broadband projects (BharatNet)"])]),
    tips=dict(pro=["Learn to read an OTDR trace: events, splice losses and the fibre end.", "Keep connectors clean; dirty connectors cause many 'mystery' fibre faults."],
              avoid=["Looking into a live fibre or connector.", "Planning a microwave hop without checking the Fresnel zone over buildings and trees."],
              edge=["Fibre fault location from OTDR distance and route maps", "Why 5G fronthaul needs fibre"]),
    resources=[NPTEL, web("ITU-T Recommendations (G series for transmission and fibre)", "https://www.itu.int/en/ITU-T/publications/Pages/recs.aspx"), web("BharatNet (Bharat Broadband Network)", "https://bbnl.nic.in/"), NESO]))
S.append(dict(n=7, title="Network operations (NOC)", time="3 weeks", milestone="NOC Engineer, RF Engineer, Transmission Engineer",
    groups=groups(7, [("Core", ["NOC roles and shifts", "Alarms and fault management", "KPIs (call drop rate, availability, throughput)", "Tickets and SLAs", "Change management", "Field team coordination",
                                "Site power (mains, DG, batteries, rectifiers)"]),
                      ("Advanced", ["OSS and BSS overview", "Root cause analysis", "Automating reports with Python"])]),
    tips=dict(pro=["Learn alarm priorities by heart: a site-down alarm beats a minor performance alarm.", "Write ticket notes so the next shift can act without calling you."],
              avoid=["Closing tickets without confirming the KPI is back to normal.", "Making changes outside the approved window."],
              edge=["Correlating many alarms to one common cause", "Daily KPI reports that managers actually read"]),
    resources=[TSSC, web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"), yt("Corey Schafer", "coreyms"), yt("Practical Networking", "PracticalNetworking")]))
S.append(dict(n=8, title="Tools, regulation and careers", time="3 weeks",
    groups=groups(8, [("Core", ["Wireshark for telecom protocols", "Python for logs and KPIs", "Excel for KPI reports", "Regulators and standards (TRAI, DoT, 3GPP)", "Telecom companies in India (operators, vendors, tower companies)",
                                "Site safety (heights, RF exposure)"]),
                      ("Advanced", ["IMS and SIP signalling", "Satellite communication basics", "Government telecom roles (BSNL, ISRO, DRDO-type work)"])]),
    tips=dict(pro=["Know who does what: operators run networks, vendors build equipment, tower companies own sites, DoT and TRAI set rules.", "Automate one daily report with Python and show it in interviews."],
              avoid=["Climbing towers or entering antenna zones without training and permission.", "Ignoring regulation: spectrum and licences shape every network decision."],
              edge=["Reading a TRAI consultation paper", "Satellite broadband and its role in remote India"]),
    resources=[web("TRAI", "https://www.trai.gov.in/"), web("Department of Telecommunications", "https://dot.gov.in/"), web("Telecommunication Engineering Centre (TEC)", "https://www.tec.gov.in/"),
               web("Wireshark documentation", "https://www.wireshark.org/docs/"), GPP]))
projects = [
    {"id": "s9-link-budget-calculator", "title": "Link budget calculator", "brief": "A Python or Excel tool that works out path loss, received power and cell range for different bands, antennas and cable losses, with charts."},
    {"id": "s9-drive-test-kpi-dashboard", "title": "Drive-test KPI dashboard", "brief": "Reads drive-test or phone-logged RSRP, SINR and throughput data, maps it, and flags weak spots and likely interference along a route."},
    {"id": "s9-ftth-plan-for-a-small-town", "title": "FTTH plan for a small town", "brief": "A GPON design with OLT location, splitter levels, fibre routes on a map and a loss budget for the farthest home."},
    {"id": "s9-open-source-4g-5g-core-lab", "title": "Open-source 4G/5G core lab", "brief": "Open5GS with a simulated radio (for example UERANSIM or srsRAN) on a laptop; register a test UE and capture the signalling in Wireshark."},
]
S.append(dict(n=9, title="Projects", time="5-6 weeks", milestone="Telecom Engineer (fresher): RF, NOC or Transmission",
    note="A project ticks only when you add its GitHub or file link and a report, dashboard or video link.", demoLabel="Report, dashboard or video link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Explain every number in your link budget or loss budget.", "Use real band and equipment values, and say where you got them."],
              avoid=["Copying a design without knowing why each part is there.", "Sharing real operator data or customer numbers."],
              edge=["Recording your own phone's signal on a commute and analysing it", "Comparing two design options with cost in rupees"]),
    resources=[web("GitHub", "https://github.com/"), web("Open5GS (open-source 4G/5G core)", "https://open5gs.org/"), web("srsRAN Project (open-source RAN)", "https://www.srsran.com/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Requirement -> Coverage and capacity -> Radio and transmission -> Core and IP -> Testing -> Monitoring",
    groups=groups(10, [("Rounds", ["Communication basics and dB maths", "Networking and IP", "4G and 5G architecture", "RF and transmission", "NOC and fault scenarios", "Explaining your own projects"])]),
    tips=dict(pro=["Practise dB, link budget and loss budget sums out loud.", "Explain a call setup or attach flow step by step."],
              avoid=["Mixing up 4G and 5G node names.", "Guessing KPI targets you are unsure of; explain how you would check."],
              edge=["Talking through a site-down incident from alarm to fix", "Explaining NSA vs SA trade-offs"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "6-7 months"
road = {
    "id": ROLE,
    "title": "Telecom / Network Engineer",
    "line": f"Build and run mobile and data networks: communication basics, IP networking, 4G LTE and 5G, RF planning, microwave and fibre transmission, NOC operations and telecom tools. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "A billion phones in India stay connected because someone keeps the network up.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Tech/diploma ECE, EEE or IT student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in NOC, field or network support", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works on RF, transmission or core networks", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for NOC Engineer, Drive Test Engineer, RF Survey Engineer, Fibre/FTTH Engineer and Field Support roles. Operators, equipment vendors, tower companies and their service partners hire freshers across India; many roles involve shifts or field travel, so ask early.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Do dB, link budget and capacity sums", "Explain 4G and 5G architecture and call flows", "Read RF measurements and find coverage or interference problems",
               "Plan and test microwave and fibre links", "Handle NOC alarms, tickets and KPIs", "Use Wireshark and Python on telecom data"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

SLOTS = [2, 1, 3, 0, 1, 3, 2, 0, 3, 2, 0, 1]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


PY = "What does this Python code print?"
QS = {}
QS["s1"] = ("telfund", [
    Q("easy", "About what is the wavelength of a 3.5 GHz 5G signal?", "8.6 cm", ["86 cm", "0.86 cm", "1.17 m"], "Wavelength = c / f = 3 x 10^8 / 3.5 x 10^9 = 0.0857 m."),
    Q("easy", "How much power is 30 dBm?", "1 W", ["30 mW", "100 mW", "3 W"], "0 dBm = 1 mW; every +10 dB is x10, so 30 dBm = 1000 mW."),
    Q("medium", "A gain of 3 dB means the power is roughly…", "doubled", ["tripled in value", "raised by exactly 3 watts", "multiplied by thirty"], "10 log10(2) = 3.01 dB."),
    Q("medium", "How many bits does each 64-QAM symbol carry?", "6", ["8", "4", "64"], "2^6 = 64 points in the constellation."),
    Q("easy", "SNR compares…", "signal power with noise power", ["upload speed with download speed", "two antennas on the same tower", "the number of users in two cells"], "It is usually given in dB; higher is better."),
    Q("medium", "A channel is 20 MHz wide with an SNR of 15 (linear). This finds its Shannon capacity. What does it print?", "80.0", ["300.0", "60.0", "20.0"], "C = B log2(1 + SNR) = 20 MHz x log2(16) = 80 Mbps.",
      "import math\nB = 20e6\nsnr = 15\nprint(B * math.log2(1 + snr) / 1e6)", "python"),
    Q("medium", "A voice signal has frequencies up to 4 kHz. What is the lowest sampling rate that avoids aliasing?", "8 kHz", ["4 kHz", "2 kHz", "16 kHz"], "Nyquist: sample at least twice the highest frequency."),
    Q("easy", "How do FDM and TDM share a channel?", "FDM gives users frequency bands; TDM gives them time slots", ["FDM gives users time slots; TDM gives them separate frequency bands", "Both give every user the whole channel at all times", "Both work only on fibre, never on radio links"], "OFDMA in LTE and 5G mixes both ideas with subcarriers and time slots."),
    Q("hard", "Telephone voice is sampled at 8 kHz with 8 bits per sample (PCM). What bit rate is that?", "64 kbps", ["8 kbps", "16 kbps", "128 kbps"], "8000 x 8 = 64,000 bits per second, the classic DS0 channel."),
    Q("hard", "Why do LTE and 5G use OFDM?", "It splits data over many narrow orthogonal subcarriers, which copes well with multipath", ["It sends all data on one very wide carrier, so it needs no equaliser", "It removes the need for any error correction coding on the link", "It works only for voice calls and never for mobile data traffic"], "Each subcarrier sees nearly flat fading; a cyclic prefix absorbs echoes."),
])
QS["s2"] = ("telnet", [
    Q("easy", "Which of these is a transport layer protocol?", "UDP", ["IP", "Ethernet", "HTTP"], "IP is network layer, Ethernet is data link, HTTP is application."),
    Q("easy", "A phone opens a website by name. Which service turns that name into an IP address?", "DNS", ["ARP", "DHCP", "NTP"], "ARP maps IP to MAC on a LAN; DHCP hands out addresses; NTP sets the clock."),
    Q("medium", "An operator gives each small cell site a /27 block. How many usable host addresses does each site get?", "30", ["32", "62", "14"], "2^(32 - 27) = 32 addresses, minus network and broadcast."),
    Q("medium", "Why does real-time voice run over UDP instead of TCP?", "Late packets are useless, so resending them would only add delay", ["UDP encrypts every packet end to end so that the calls always stay private", "TCP cannot carry any audio data at all", "UDP packets always arrive in the right order"], "RTP over UDP carries voice; a jitter buffer smooths small delays."),
    Q("medium", "In operator backbones, MPLS…", "forwards packets using short labels set up along a path", ["replaces fibre with radio links between cities", "gives every phone a fixed public IPv4 address for its whole life", "is a Wi-Fi standard used in homes"], "It supports VPNs and traffic engineering for enterprise and mobile backhaul."),
    Q("easy", "Which Linux command shows new lines of a log file as they are written?", "tail -f app.log", ["head -n app.log", "cat -live app.log", "ls -f app.log"], "Combine with grep to watch for errors."),
    Q("medium", "Mobile operators give phones IPv6 addresses. How long is an IPv6 address?", "128 bits", ["32 bits", "48 bits", "64 bits"], "IPv4 is 32 bits; the huge IPv6 space suits millions of phones."),
    Q("easy", "ping uses which protocol?", "ICMP", ["TCP", "SIP", "DHCP"], "Echo request and echo reply messages."),
    Q("hard", PY, "33 34", ["33 35", "2 34", "34 33"], "2 of 6 pings were lost (100 x 2 // 6 = 33); the 4 replies average 138 // 4 = 34 ms.",
      "rtts = [32, 35, None, 31, None, 40]\nok = [r for r in rtts if r is not None]\nloss = 100 * (len(rtts) - len(ok)) // len(rtts)\nprint(loss, sum(ok) // len(ok))", "python"),
    Q("hard", "A VoIP phone's jitter buffer…", "holds packets briefly to smooth out uneven delay, adding a little latency", ["sends every packet twice so none are lost on the network", "compresses the voice so the call uses less bandwidth", "blocks and deletes all packets that arrive later than 1 ms after they were sent"], "Too small a buffer gives choppy audio; too big adds delay."),
])
QS["s3"] = ("telmob", [
    Q("easy", "Frequency reuse lets an operator…", "use the same frequencies again in cells far apart", ["give each phone its own fixed frequency for life, wherever it goes", "send 4G signals over fibre only", "avoid building towers in cities"], "Cell size and spacing keep interference low."),
    Q("easy", "A handover is…", "moving an active call or session from one cell to another without dropping it", ["switching a phone off and on to fix signal", "changing your mobile plan at the shop", "moving a SIM card from one phone to another and keeping the same number"], "Poor handover settings cause call drops."),
    Q("medium", "In LTE, the base station is called…", "eNodeB", ["gNodeB", "BTS", "NodeB"], "BTS is 2G, NodeB is 3G, gNodeB is 5G."),
    Q("medium", "In the LTE core (EPC), which node handles signalling, attach and mobility?", "MME", ["SGW", "PGW", "HSS"], "SGW and PGW carry user data; HSS stores subscriber data."),
    Q("easy", "RSRP in LTE measures…", "the received power of the reference signal, in dBm", ["the number of users in the cell right now", "the battery level of the phone", "the speed of the internet plan"], "RSRQ and SINR describe quality."),
    Q("medium", "Which RSRP value means the best signal?", "-75 dBm", ["-95 dBm", "-110 dBm", "-120 dBm"], "Values closer to zero are stronger; below about -110 dBm is weak."),
    Q("medium", "VoLTE carries voice calls as…", "IP packets over LTE, set up through IMS", ["analog signals on a separate 2G radio", "SMS messages sent every second", "a circuit-switched 3G call only"], "IMS uses SIP for call setup."),
    Q("easy", "The IMSI is…", "the unique subscriber identity stored on the SIM", ["the phone's screen size code", "the tower's GPS location", "the Wi-Fi password saved on the phone for home use"], "The IMEI identifies the handset itself."),
    Q("hard", "LTE-Advanced carrier aggregation…", "combines several component carriers so one user gets more bandwidth", ["joins two operators into one network for all of their users", "adds more towers automatically when traffic grows in a city", "stores data on the phone until a stronger signal is found"], "For example, combining band 3 and band 40 carriers."),
    Q("hard", "With 2x2 MIMO in good radio conditions, peak throughput can roughly…", "double, by sending two data streams on the same frequency", ["halve, because two antennas share the same transmit power", "stay the same, since MIMO only improves battery life", "rise tenfold, because each antenna adds five streams"], "Spatial multiplexing needs good SINR and a rich scattering channel."),
])
QS["s4"] = ("tel5g", [
    Q("easy", "Which 5G use case targets factory robots and remote control that need very low delay?", "URLLC", ["eMBB", "mMTC", "VoLTE"], "eMBB is fast mobile broadband; mMTC is huge numbers of small IoT devices."),
    Q("easy", "In 5G NR, the base station is called…", "gNodeB", ["eNodeB", "BSC", "RNC"], "BSC and RNC are 2G and 3G controllers."),
    Q("medium", "What is the difference between 5G NSA and SA?", "NSA leans on an LTE anchor and 4G core; SA uses the 5G core end to end", ["NSA has no radio at all and SA has no core network", "NSA is only for phones while SA is only for fixed broadband homes and offices", "They are two names for exactly the same 5G set-up"], "Slicing and some low-latency features need SA."),
    Q("medium", "In the 5G core, the UPF…", "carries user data between the radio network and the internet", ["stores the subscriber's SIM keys and profile", "handles registration, paging and mobility signalling for every phone", "decides the price of the user's data plan"], "AMF handles access and mobility; UDM stores subscriber data."),
    Q("medium", "Compared with mid-band, mmWave 5G…", "gives huge capacity but short range and poor wall penetration", ["covers whole districts from one tower with ease", "is used mainly for 2G voice in villages", "needs no line of sight and goes through buildings"], "It suits stadiums, campuses and dense hotspots."),
    Q("easy", "Most 5G traffic in India runs on mid-band n78, which is around…", "3.5 GHz", ["700 MHz", "28 GHz", "60 GHz"], "Low bands like 700 MHz add coverage; 26 GHz mmWave adds capacity in hotspots."),
    Q("medium", "Massive MIMO with beamforming…", "uses many antennas to steer focused beams to users", ["uses one antenna to cover every direction equally", "removes the need for any spectrum licence", "connects towers with copper cables only"], "It raises capacity and coverage at mid-band."),
    Q("easy", "Network slicing means…", "running several virtual networks with different guarantees on one physical network", ["cutting fibre cables into shorter pieces", "dividing a city into equal-sized cells", "limiting each user to a fixed speed so that the network is shared fairly by everyone"], "For example, one slice for public safety, one for consumers."),
    Q("hard", "Open RAN is about…", "open interfaces between radio unit, DU and CU so parts from different vendors work together", ["giving every user free and open access to the radio network with no SIM", "removing all software from the radio site to make it fully hardware based", "a new frequency band opened by the government for 6G use only"], "It aims for more vendor choice and software-based RAN."),
    Q("hard", "5G NR uses subcarrier spacing 15 x 2^mu kHz and a slot of 1 ms / 2^mu. With 30 kHz spacing, how long is a slot?", "0.5 ms", ["1 ms", "0.25 ms", "2 ms"], "30 kHz means mu = 1, so the slot is 1 / 2 = 0.5 ms."),
])
QS["s5"] = ("telrf", [
    Q("easy", "Antenna gain in dBi is gain compared with…", "an ideal isotropic antenna", ["the gain of the tower's height in metres", "the strongest antenna made in the world", "a phone held next to the user's ear"], "dBd compares with a dipole; dBi = dBd + 2.15."),
    Q("easy", "Increasing the downtilt of a sector antenna usually…", "shrinks the cell's coverage and cuts interference to neighbours", ["makes the cell reach much farther into the next town and covers more users", "raises the transmit power of the radio unit", "changes the cell to a different frequency band"], "Tilt is a main tool in RF optimisation."),
    Q("medium", "Free-space path loss = 20 log10(d km) + 20 log10(f MHz) + 32.44. At 1 km and 1800 MHz it is about…", "97.5 dB", ["65.1 dB", "130 dB", "32.4 dB"], "0 + 65.1 + 32.44 = 97.5 dB."),
    Q("medium", "Transmit power 43 dBm, antenna gain 18 dBi, cable loss 3 dB, path loss 130 dB, phone antenna 0 dBi. What power reaches the phone?", "-72 dBm", ["-58 dBm", "-88 dBm", "-66 dBm"], "43 + 18 - 3 - 130 + 0 = -72 dBm. In a link budget, dB values add and subtract."),
    Q("medium", "A feeder that used to show VSWR 1.2 now shows 3.0. What is the likely cause?", "A damaged or water-filled connector or cable", ["Too many users in the cell during peak hour", "A software upgrade on the core network", "The phone models used by customers"], "High VSWR means power is reflected; check connectors, jumpers and weatherproofing."),
    Q("easy", "A drive test means…", "driving with test phones and a scanner to log signal and call quality on roads", ["testing the cars that field engineers use", "checking the hard drives in the core network", "asking taxi drivers about their mobile plans and the signal they get on highways"], "Walk tests do the same indoors."),
    Q("medium", "A busy market area has strong signal but slow data at peak hours. What is the main problem?", "Capacity: add sectors, carriers or small cells", ["Coverage: build a much taller tower in the market", "The phones' screens are too small for video", "The fibre to the city is too long to work"], "Good RSRP with slow speed under load points to capacity."),
    Q("easy", "Low SINR in an area with good RSRP usually means…", "interference", ["no coverage", "a dead battery", "a full SIM"], "Overlapping cells on the same frequency cause it."),
    Q("hard", "Moving a link from 900 MHz to 1800 MHz with the same distance raises free-space path loss by about…", "6 dB", ["3 dB", "9 dB", "900 dB"], "Path loss grows with 20 log10(f); doubling f adds 20 log10(2) = 6.02 dB."),
    Q("hard", "Users near a cell's edge see good RSRP but very poor quality, and the serving cell is 8 km away across a river. What is the likely cause?", "An overshooting cell; increase its downtilt or cut its power", ["The phones need a newer Android version installed", "The local cell's fibre is too short for the traffic", "Users are on the wrong mobile plan for that area"], "Overshooting cells interfere with nearer cells; tilt and power changes fix them."),
])
QS["s6"] = ("teltx", [
    Q("easy", "Single-mode fibre…", "has a tiny core and carries light over long distances", ["has a large core and is used only inside buildings for short links", "carries electricity along with the light signal", "works only with LED light and never with lasers"], "Multi-mode suits short links inside data centres and buildings."),
    Q("easy", "An OTDR is used to…", "find the distance to breaks, bends and splice losses along a fibre", ["measure mobile signal strength on a road", "check the battery voltage at a tower site", "test the speed of a home Wi-Fi router and the broadband line behind it"], "It sends light pulses and measures what comes back."),
    Q("medium", "This works out a fibre link's loss budget. What does it print?", "8.4", ["7.0", "9.4", "7.9"], "20 x 0.35 = 7.0, plus 4 x 0.1 = 0.4, plus 2 x 0.5 = 1.0, total 8.4 dB.",
      "km, loss_per_km = 20, 0.35\nsplices, splice_loss = 4, 0.1\nconnectors, conn_loss = 2, 0.5\ntotal = km * loss_per_km + splices * splice_loss + connectors * conn_loss\nprint(round(total, 1))", "python"),
    Q("medium", "A microwave link needs…", "clear line of sight, including the Fresnel zone, between the dishes", ["only that both towers are of the same height and use the same dish size", "a fibre cable running beside it for power", "rain, which improves the signal strength"], "Trees and new buildings in the path cause fading or outages."),
    Q("easy", "In a GPON FTTH network, a passive splitter…", "shares one fibre from the OLT among many homes", ["boosts the light signal with a power supply", "converts fibre to copper for each phone", "connects mobile towers to satellites"], "1:32 and 1:64 splits are common."),
    Q("medium", "DWDM lets one fibre carry…", "many wavelengths, each with its own signal", ["electricity and light together", "only one signal but at a higher power", "radio waves instead of light"], "It multiplies the capacity of long-haul fibre."),
    Q("medium", "A good fusion splice usually adds about…", "0.05 to 0.1 dB of loss", ["3 dB of loss", "10 dB of loss", "1 dB of loss per metre"], "Mechanical splices and connectors lose more."),
    Q("easy", "Backhaul is…", "the link from a cell site to the operator's core network", ["the antenna cable at the top of the tower", "the phone's connection to its charger", "the billing system that charges prepaid users for their data"], "It can be fibre, microwave or satellite."),
    Q("hard", "First Fresnel zone radius r = 17.32 x sqrt(d1 x d2 / (f x D)) metres (d in km, f in GHz). At the middle of a 10 km, 6 GHz hop, r is about…", "11 m", ["6 m", "17 m", "35 m"], "17.32 x sqrt(5 x 5 / (6 x 10)) = 17.32 x 0.645 = 11.2 m."),
    Q("hard", "5G fronthaul, compared with backhaul…", "links the radio unit to the baseband (DU) and needs very low latency and high capacity", ["links the core network to the internet exchange and has no latency limits at all", "links the phone to the radio unit over the air using millimetre waves only", "links two operators' billing systems over the public internet with VPNs"], "That is why fronthaul usually runs on fibre."),
])
QS["s7"] = ("telnoc", [
    Q("easy", "The main job of a NOC engineer is to…", "watch alarms and KPIs, open tickets and coordinate fixes, often 24x7", ["climb towers and replace antennas and cables at sites every single day", "sell mobile plans to walk-in customers", "design new phones for the operator"], "Field teams do the physical repairs."),
    Q("easy", "A 'site down' alarm comes in. What do you check first?", "Power alarms (mains, DG, batteries) and the transmission link", ["The colour of the antennas on the tower", "The number of tickets closed last month", "The handset models used near the site"], "Most site outages are power or transmission problems."),
    Q("medium", "An SLA promises 99.95% availability in a 30-day month. How much downtime does it allow?", "About 21.6 minutes", ["About 43 minutes", "About 3.6 hours", "About 2 minutes"], "30 x 24 x 60 x 0.0005 = 21.6 minutes."),
    Q("medium", PY, "1.2", ["1.25", "0.12", "12.0"], "Call drop rate = 150 / 12500 x 100 = 1.2%.", "calls, drops = 12500, 150\nprint(round(100 * drops / calls, 2))", "python"),
    Q("easy", "Before a planned network change, a NOC needs…", "an approved change request with a time window and a rollback plan", ["nothing, as long as the engineer is confident", "only a verbal OK from a friend on shift", "a new tower built next to the old one"], "Unplanned changes cause many outages."),
    Q("medium", "When mains power fails at a tower site…", "batteries carry the load until the diesel generator starts and takes over", ["the site always goes down at once", "the phones in the area send power back to keep the site running for hours", "the antennas switch to solar panels instantly"], "Low battery backup is a common cause of outages in long power cuts."),
    Q("medium", "How are OSS and BSS different?", "OSS runs the network (faults, performance); BSS runs the business (billing, customers)", ["OSS is used for 4G networks only, while BSS is used only in the newer 5G networks", "OSS is a type of antenna while BSS is a type of fibre cable", "Both are names for the same tower power system at the site"], "NOC engineers spend most time in OSS tools."),
    Q("easy", "RCA after a major outage stands for…", "root cause analysis", ["radio coverage area", "remote call access", "rated cable amperage"], "It finds why it happened and how to stop it repeating."),
    Q("hard", "Forty sites in one district go down within a minute. What is the most likely cause?", "A failure on a shared transmission ring or aggregation node", ["Forty separate power cuts at the same moment", "All forty sites ran out of fuel together", "A bad SIM batch sold in that district"], "Correlate alarms: a common upstream node explains many site alarms."),
    Q("hard", "KPIs drop in one cluster right after a night software upgrade. What should you do?", "Compare before and after KPIs and roll back as per the change plan if they match the change", ["Wait a month to see if the KPIs improve on their own without any action", "Upgrade every other cluster too so all KPIs look the same", "Close the change ticket as successful because the upgrade finished"], "The rollback plan exists for exactly this case."),
])
QS["s8"] = ("telcareer", [
    Q("easy", "TRAI is…", "India's telecom regulator, which sets rules on tariffs and quality of service", ["a private company that builds and rents out mobile towers in every state of India", "the standards body that writes 5G specifications", "a mobile operator owned by the state"], "DoT handles licences and spectrum; TRAI recommends and regulates."),
    Q("easy", "3GPP is…", "the body that writes the standards for LTE and 5G NR", ["India's mobile phone maker", "a tower company in Mumbai", "a brand of fibre cable"], "Standards come in releases, such as Release 15 for the first 5G."),
    Q("medium", "Who conducts spectrum auctions in India?", "The Department of Telecommunications (DoT)", ["The Reserve Bank of India", "Each mobile operator for itself", "The Election Commission"], "TRAI gives recommendations on pricing and rules."),
    Q("medium", "What do tower companies in India mainly provide?", "Shared passive infrastructure like towers, power and shelters for operators", ["Mobile phones, SIM cards and recharge plans to customers in their own shops", "Spectrum licences to mobile operators", "Internet content and video streaming"], "Sharing towers cuts cost for operators."),
    Q("easy", "In telecom, Wireshark is used to…", "decode captured protocol messages such as SIP, Diameter or GTP", ["climb towers safely with a harness", "measure fibre loss with light", "sell recharge plans online"], "Filters help you follow one call or session."),
    Q("medium", PY, "['site1', 'site3']", ["['site2']", "['site3', 'site1']", "['site1', 'site2', 'site3']"], "site1 (98.7) and site3 (97.9) are below 99, sorted by name.",
      "kpis = {\"site1\": 98.7, \"site2\": 99.6, \"site3\": 97.9}\nbad = sorted(s for s, v in kpis.items() if v < 99)\nprint(bad)", "python"),
    Q("medium", "At a rooftop site, the safe way to work near the antennas is to…", "stay out of the front of the antennas unless they are powered down as per procedure", ["stand in front of the antennas briefly, since RF is always harmless", "climb without a harness if the job is quick", "switch off the whole city's network yourself"], "Follow the site's safety rules and permits."),
    Q("easy", "Geostationary satellites have high delay because…", "they orbit about 36,000 km above the Earth", ["they use copper cables to reach the ground", "they only work at night", "they sit inside the atmosphere"], "Low-earth-orbit satellites are much closer, so delay is lower."),
    Q("hard", "In VoLTE and IMS, SIP is used for…", "setting up, changing and ending calls (signalling), not carrying the voice itself", ["carrying the voice samples between phones during the call", "measuring the RSRP of the cell for handover decisions", "encrypting the radio link between the phone and eNodeB"], "RTP carries the voice; SIP does the call control."),
    Q("hard", "A cloud-native 5G core means…", "network functions run as containers that can be scaled and updated like software", ["the core network sits on a satellite above the clouds", "the core network has no software and is fully hardware", "every phone runs its own copy of the core network"], "Usually on Kubernetes, in the operator's data centres or a cloud."),
])
QS["s9"] = ("telproj", [
    Q("easy", "What makes a telecom project convincing in an interview?", "Clear numbers: the link or loss budget, the method and the results", ["A list of every telecom term and standard you have read about online", "A photo of a tower taken from the road", "A certificate with no project behind it"], "Interviewers check that you can explain each number."),
    Q("medium", "Which line about a telecom project is strongest?", "Built a Python link budget tool for 700, 1800 and 3500 MHz; ranges matched planning tool values within 10%", ["Did a project on 5G technology in college", "Know LTE, 5G, RF, MPLS, DWDM, GPON, IMS, Open RAN, SDH, Wireshark, Python and all the planning tools", "Worked on mobile networks during final year"], "Specific bands and a check against a reference stand out."),
    Q("easy", "A drive-test analysis project should show…", "a map of RSRP and SINR, weak spots found, and the likely causes", ["only the car you drove", "a screenshot of the phone's home screen", "nothing; data speaks for itself"], "Pair each weak spot with a suggested fix."),
    Q("medium", "Which order works best to explain a network design project?", "Requirement, coverage and capacity, radio and transmission, core and IP, testing, monitoring", ["Start with the price of phones in the area", "Read the code from top to bottom", "List the tools used and stop there"], "It follows how real networks are planned."),
    Q("hard", "You used drive-test logs from an internship. What must you do before sharing the project publicly?", "Get permission and remove operator names, site IDs, locations and subscriber data", ["Share everything, since logs are public by law", "Post the raw logs with phone numbers included so others can check your analysis", "Rename the files and keep the data unchanged"], "Operator data is confidential; use your own phone's data if you can."),
])

TASKS = {
    "s1": ["Make a dB cheat sheet: convert 1 mW, 100 mW, 1 W, 20 W and 40 W to dBm, and check each with a small Python script.",
           "Work out Shannon capacity for 5, 10, 20 and 100 MHz channels at SNRs of 0, 10 and 20 dB, and explain the pattern."],
    "s2": ["Capture a few minutes of your laptop's traffic in Wireshark and find DNS, TCP and UDP packets; note their ports.",
           "Subnet 10.20.0.0/22 into /26 blocks for 16 cell sites and list each block's gateway and broadcast address."],
    "s3": ["Use a network info app on an Android phone to log RSRP, RSRQ, SINR and band at 10 places around your home or college.",
           "Draw the LTE attach call flow (UE, eNodeB, MME, HSS, SGW, PGW) and write one line on each message."],
    "s4": ["Make a table comparing 4G and 5G nodes and functions (eNodeB/gNodeB, MME/AMF, SGW-PGW/UPF, HSS/UDM).",
           "Install Open5GS on a Linux machine or VM and get its core functions running; note what each one does."],
    "s5": ["Build a link budget spreadsheet for 700, 1800 and 3500 MHz and find the cell range for a -105 dBm edge target.",
           "From a sample drive-test file (or your own logs), find areas with good RSRP but low SINR and suggest a cause for each."],
    "s6": ["Work out a loss budget for a 15 km fibre link with 6 splices and 2 connectors, and check it against the optical power budget of an SFP datasheet.",
           "Watch an OTDR demo and label a sample trace: launch, splices, a connector, a bend and the fibre end."],
    "s7": ["Write a Python script that reads a CSV of site KPIs and lists sites below 99.5% availability or above 1% call drops.",
           "Write a NOC ticket for a site-down event: alarm time, checks done, field team update, root cause and closure."],
    "s8": ["Read one recent TRAI press release or consultation paper and summarise it in 5 lines.",
           "Make a one-page map of the Indian telecom industry: operators, equipment vendors, tower companies and regulators, with the job roles in each."],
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
        abs(3e8 / 3.5e9 - 0.086) < 0.001, 10 ** (30 / 10) == 1000, abs(10 * math.log10(2) - 3) < 0.02, 2 ** 6 == 64,
        2 * 4 == 8, 8000 * 8 == 64000, 2 ** 5 - 2 == 30, abs(20 * math.log10(1800) + 32.44 - 97.5) < 0.1, 43 + 18 - 3 - 130 == -72,
        abs(20 * math.log10(2) - 6) < 0.05, abs(17.32 * math.sqrt(25 / 60) - 11) < 0.3, F(30 * 24 * 60) * F(5, 10000) == F(216, 10),
        F(1, 2 ** 1) == F(1, 2),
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
