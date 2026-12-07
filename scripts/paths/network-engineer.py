#!/usr/bin/env python3
"""Network Engineer (CCNA): writes the roadmap and quiz JSON.

python3 scripts/paths/network-engineer.py            write both files
python3 scripts/paths/network-engineer.py --verify   also run every code question and check its answer
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROLE = "network-engineer"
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


NETACAD = web("Cisco Networking Academy (free courses and Packet Tracer)", "https://www.netacad.com/")
JEREMY = yt("Jeremy's IT Lab (free CCNA course)", "JeremysITLab")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Networking fundamentals", time="3 weeks",
    note="Install Cisco Packet Tracer (free with a Cisco Networking Academy account) and build every lab in it.",
    groups=groups(1, [("Core", ["LAN, WAN and the internet", "OSI model (7 layers)", "TCP/IP model", "Network devices (switch, router, firewall, access point)", "Cables and connectors (copper, fibre)", "MAC addresses", "Ethernet frames", "TCP vs UDP and port numbers"]),
                      ("Advanced", ["Encapsulation", "Duplex and speed", "Network topologies", "Wireshark basics", "Bandwidth, latency and jitter"])]),
    tips=dict(pro=["Learn what happens at each layer when you open a website; it is a favourite interview question.", "Capture your own traffic in Wireshark and find the TCP handshake."],
              avoid=["Memorising the OSI layers without knowing which devices and protocols live in each.", "Skipping labs and only watching videos."],
              edge=["Reading packet headers field by field", "Knowing common port numbers by heart"]),
    resources=[NETACAD, JEREMY, yt("Practical Networking", "PracticalNetworking"), yt("Neso Academy", "nesoacademy"), yt("Gate Smashers", "GateSmashers", "Hindi"),
               web("Wireshark documentation", "https://www.wireshark.org/docs/")]))
S.append(dict(n=2, title="IP addressing and subnetting", time="3 weeks", milestone="NOC trainee, L1 Network Support",
    groups=groups(2, [("Core", ["IPv4 classes and private ranges", "Subnet masks and CIDR", "Subnetting a network", "Network, broadcast and host addresses", "Default gateway", "ARP", "DHCP", "DNS"]),
                      ("Advanced", ["VLSM", "Route summarisation", "IPv6 addressing", "IPv6 address types (global, link-local)", "NAT and PAT"])]),
    tips=dict(pro=["Subnet on paper every day until a /27 or /29 takes under 30 seconds.", "Make an IP plan sheet for an imaginary office with 4 departments."],
              avoid=["Relying on online subnet calculators in practice; interviews are on paper.", "Forgetting the network and broadcast addresses when counting hosts."],
              edge=["IPv6 shortening rules", "Supernetting to cut routing table size"]),
    resources=[NETACAD, JEREMY, yt("Practical Networking", "PracticalNetworking"), web("Practical Networking: subnetting lessons", "https://www.practicalnetworking.net/"),
               yt("Professor Messer", "professormesser"), yt("Gate Smashers", "GateSmashers", "Hindi")]))
S.append(dict(n=3, title="Switching", time="4 weeks",
    groups=groups(3, [("Core", ["How a switch learns MAC addresses", "VLANs", "Trunks (802.1Q)", "Inter-VLAN routing", "Spanning Tree Protocol (STP)", "Cisco IOS basics (modes, show commands)", "Saving and backing up configs"]),
                      ("Advanced", ["Rapid PVST+", "EtherChannel (LACP)", "Port security", "DTP and VTP risks", "CDP and LLDP"])]),
    tips=dict(pro=["Type every command yourself in Packet Tracer; speed with show commands matters in NOC work.", "Draw each lab before you build it."],
              avoid=["Leaving unused ports in VLAN 1 and enabled.", "Forgetting to save the config before a reload."],
              edge=["Choosing the STP root bridge on purpose", "Using 'do' to run show commands from config mode"]),
    resources=[NETACAD, JEREMY, yt("David Bombal", "davidbombal"), yt("Gate Smashers", "GateSmashers", "Hindi")]))
S.append(dict(n=4, title="Routing", time="4 weeks", milestone="Network Support Engineer, Junior Network Engineer",
    groups=groups(4, [("Core", ["How routers forward packets", "Routing tables", "Static and default routes", "OSPF single area", "Administrative distance and metrics", "Router setup basics", "First hop redundancy (HSRP)"]),
                      ("Advanced", ["OSPF neighbour states and DR/BDR", "Floating static routes", "BGP basics", "EIGRP overview", "Route redistribution overview"])]),
    tips=dict(pro=["Explain longest prefix match with an example; it is asked in almost every interview.", "Break your OSPF lab on purpose (wrong area, wrong timers) and fix it."],
              avoid=["Adding static routes everywhere instead of learning a routing protocol.", "Ignoring the return path when a ping fails."],
              edge=["Reading 'show ip ospf neighbor' and 'show ip route' fluently", "How ISPs in India hand over internet links with BGP or static routes"]),
    resources=[NETACAD, JEREMY, yt("Practical Networking", "PracticalNetworking"), web("Cloudflare Learning: What is BGP?", "https://www.cloudflare.com/learning/security/glossary/what-is-bgp/")]))
S.append(dict(n=5, title="Wireless and network services", time="3 weeks",
    groups=groups(5, [("Core", ["Wi-Fi standards (Wi-Fi 5, Wi-Fi 6)", "2.4 GHz vs 5 GHz and channels", "Wireless security (WPA2, WPA3)", "Wireless LAN controllers and access points", "NTP", "Syslog", "SNMP"]),
                      ("Advanced", ["QoS basics", "Guest Wi-Fi and captive portals", "Wi-Fi site surveys", "Power over Ethernet (PoE)", "DHCP relay"])]),
    tips=dict(pro=["Use NTP and syslog in every lab so all devices log with the same time.", "Plan Wi-Fi channels on a floor map before placing access points."],
              avoid=["Using WEP or WPA with TKIP anywhere.", "Running SNMP v1/v2c with the default 'public' community."],
              edge=["SNMPv3 with authentication and encryption", "Marking voice traffic for QoS"]),
    resources=[NETACAD, JEREMY, web("Wi-Fi Alliance", "https://www.wi-fi.org/"), yt("David Bombal", "davidbombal")]))
S.append(dict(n=6, title="Network security and firewalls", time="4 weeks",
    groups=groups(6, [("Core", ["Standard and extended ACLs", "Device hardening (SSH, passwords, unused ports)", "AAA (RADIUS, TACACS+)", "Firewalls and zones", "Site-to-site VPN (IPsec)", "Remote access VPN", "Common attacks (DHCP spoofing, ARP poisoning, DoS)"]),
                      ("Advanced", ["Next-generation firewalls (Fortinet, Palo Alto)", "DHCP snooping and Dynamic ARP Inspection", "802.1X port security", "Segmentation and DMZ"])]),
    tips=dict(pro=["Write ACLs on paper first, rule by rule, and remember the hidden deny at the end.", "Fortinet firewalls are common in Indian offices and banks; their free training is worth doing."],
              avoid=["Telnet or plain-text passwords on any device.", "Applying an ACL to the wrong interface or direction."],
              edge=["Zone-based firewall policies", "Logging ACL hits to find unused rules"]),
    resources=[NETACAD, web("Fortinet free training (NSE)", "https://training.fortinet.com/"), JEREMY, yt("David Bombal", "davidbombal")]))
S.append(dict(n=7, title="Troubleshooting and monitoring", time="3 weeks", milestone="Network Engineer, NOC Engineer",
    groups=groups(7, [("Core", ["Layer-by-layer troubleshooting", "ping and traceroute", "show interface and error counters", "Packet capture with Wireshark", "Monitoring tools (PRTG, Zabbix, SolarWinds)", "Network diagrams and documentation", "Tickets and escalation"]),
                      ("Advanced", ["SLAs and uptime maths", "NetFlow", "Change windows and rollback plans", "Root cause analysis"])]),
    tips=dict(pro=["Use the same order every time: physical, data link, network, transport, application.", "Write clear ticket notes: what you saw, what you checked, what you changed."],
              avoid=["Changing many things at once, so you never know what fixed it.", "Making changes outside the approved window."],
              edge=["Comparing configs before and after an outage", "Baselines: knowing what 'normal' traffic looks like"]),
    resources=[web("Wireshark User's Guide", "https://www.wireshark.org/docs/wsug_html_chunked/"), web("Zabbix documentation", "https://www.zabbix.com/documentation/current/en/manual"),
               yt("Chris Greer", "ChrisGreer"), yt("Practical Networking", "PracticalNetworking")]))
S.append(dict(n=8, title="Automation, SD-WAN and cloud networking", time="3 weeks",
    groups=groups(8, [("Core", ["Why network automation", "Python basics for network engineers", "Netmiko for SSH to devices", "REST APIs and JSON", "Ansible for network devices", "Controller-based networking (SDN)"]),
                      ("Advanced", ["SD-WAN", "Cloud networking (AWS VPC, Azure VNet)", "Config backups in Git", "Data centre design (spine-leaf)"])]),
    tips=dict(pro=["Start by automating read-only tasks like 'show' commands and config backups.", "Test scripts on lab devices, never first on production."],
              avoid=["Pushing config to 50 devices from an untested script.", "Saving device passwords inside scripts."],
              edge=["Cisco DevNet sandboxes for free API practice on real gear", "Templates with Jinja2"]),
    resources=[web("Cisco DevNet (free learning labs)", "https://developer.cisco.com/"), web("Netmiko on GitHub", "https://github.com/ktbyers/netmiko"),
               web("Ansible network automation docs", "https://docs.ansible.com/ansible/latest/network/index.html"), yt("David Bombal", "davidbombal"), yt("NetworkChuck", "NetworkChuck")]))
projects = [
    {"id": "s9-small-office-network", "title": "Small office network", "brief": "Packet Tracer lab for a 3-floor office: a VLAN per department, inter-VLAN routing, DHCP, guest Wi-Fi and an IP plan sheet."},
    {"id": "s9-multi-branch-ospf-network", "title": "Multi-branch OSPF network", "brief": "A head office in Hyderabad and 2 branches linked with OSPF, HSRP at the head office and a backup default route."},
    {"id": "s9-secure-edge-with-acls-and-vpn", "title": "Secure edge with ACLs and VPN", "brief": "An edge router or firewall with NAT, extended ACLs, a site-to-site IPsec VPN and SSH-only device access."},
    {"id": "s9-python-config-backup-tool", "title": "Python config backup tool", "brief": "A Netmiko script that logs in to lab devices, saves each running config with a date and commits the files to Git."},
]
S.append(dict(n=9, title="Projects", time="4-5 weeks", milestone="Network Engineer (fresher), Network Support Engineer",
    note="A project ticks only when you add its GitHub link and a lab file, diagram or video link.", demoLabel="Lab file, diagram or video link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Share the Packet Tracer file, a topology diagram and the IP plan together.", "Add test results: ping, traceroute and show outputs proving it works."],
              avoid=["Labs copied step by step from a video with nothing changed.", "Real passwords or public IPs in the files."],
              edge=["A 3-minute video showing failover when you shut a link", "A one-page write-up of a fault you injected and fixed"]),
    resources=[web("GitHub", "https://github.com/"), NETACAD, web("GNS3 (free network emulator)", "https://www.gns3.com/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Requirement -> Topology -> IP plan -> Switching and routing -> Security -> Testing -> Monitoring",
    groups=groups(10, [("Rounds", ["Networking basics and OSI", "Subnetting on paper", "Switching and VLANs", "Routing and OSPF", "Security and troubleshooting scenarios", "Explaining your own labs"])]),
    tips=dict(pro=["Practise explaining what happens when you type a website address, layer by layer.", "Solve subnetting questions out loud, showing each step."],
              avoid=["Guessing commands you have never typed.", "Jumping to the firewall before checking the cable and IP."],
              edge=["Explaining a failover test from your lab", "Talking through a change plan with rollback"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "6-7 months"
road = {
    "id": ROLE,
    "title": "Network Engineer (CCNA)",
    "line": f"Set up and fix office and data centre networks: networking basics, subnetting, switching, routing, Wi-Fi, security, firewalls, troubleshooting and automation, following the Cisco CCNA. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "When the network is down, everything is down. Be the one who brings it back.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in IT support, desktop support or NOC", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already configures switches and routers", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for NOC Engineer, L1 Network Support, Desktop Support and Field Network Engineer roles while you learn. Many NOC jobs run 24x7 shifts, so ask about timings. The Cisco CCNA (200-301) is the certification Indian employers ask for most.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Plan IP addresses and subnets for an office", "Set up VLANs, trunks and STP on switches", "Configure static routing and OSPF",
               "Secure networks with ACLs, firewalls and VPNs", "Troubleshoot layer by layer with the right tools", "Automate simple network tasks with Python"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", lang="") -- the correct option is placed by SLOTS so answers spread.

SLOTS = [2, 0, 3, 1, 1, 3, 0, 2, 3, 1, 0, 2]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


QS = {}
QS["s1"] = ("netfund", [
    Q("easy", "At which OSI layer do IP addresses and routers work?", "Layer 3 (Network)", ["Layer 2 (Data link)", "Layer 4 (Transport)", "Layer 7 (Application)"], "Switches mostly work at Layer 2 with MAC addresses."),
    Q("easy", "A switch forwards frames using…", "MAC addresses", ["IP addresses only", "Port numbers", "Host names"], "It learns which MAC address sits behind each port."),
    Q("medium", "Which protocol opens a connection with a three-way handshake (SYN, SYN-ACK, ACK)?", "TCP", ["UDP", "ICMP", "ARP"], "UDP sends without a connection, which suits voice and DNS queries."),
    Q("medium", "Which port does SSH use by default?", "22", ["23", "443", "3389"], "23 is Telnet (not secure), 443 is HTTPS, 3389 is Windows RDP."),
    Q("medium", "How long is a MAC address?", "48 bits, written as 12 hex digits", ["32 bits", "128 bits", "16 bits"], "IPv4 is 32 bits and IPv6 is 128 bits."),
    Q("easy", "Which cable suits a 2 km link between two buildings on a campus?", "Single-mode fibre", ["Cat6 copper", "Cat5e copper", "A coaxial patch cord"], "Copper Ethernet is rated to about 100 m."),
    Q("medium", "Which device separates broadcast domains?", "A router", ["A hub", "An unmanaged switch", "A repeater"], "VLANs on a switch also split broadcast domains."),
    Q("hard", "A link shows many late collisions and input errors. A classic cause is…", "A duplex mismatch (one side full, the other half)", ["A wrong DNS server", "An expired licence", "Too many VLANs"], "Set both ends to auto, or both to the same fixed speed and duplex."),
    Q("medium", "Voice calls sound choppy although bandwidth is fine. Which measure matters most?", "Jitter (variation in delay)", ["Free disk space", "Number of switches", "Cable colour"], "Voice needs steady, low delay; QoS helps."),
    Q("hard", "What does this print?", "001a2b", ["00:1a:2", "001A2B", "3c4d5e"], "The first 6 hex digits (the OUI) identify the maker of the network card.", "mac = \"00:1A:2B:3C:4D:5E\"\nprint(mac.replace(\":\", \"\").lower()[:6])", "python"),
])
QS["s2"] = ("subnet", [
    Q("easy", "Which of these is a private IPv4 address?", "172.16.5.10", ["8.8.8.8", "172.32.1.1", "11.0.0.1"], "Private ranges: 10.0.0.0/8, 172.16.0.0/12 (172.16-172.31) and 192.168.0.0/16."),
    Q("easy", "/24 is the same as which subnet mask?", "255.255.255.0", ["255.255.0.0", "255.255.255.128", "255.0.0.0"], "24 bits set to 1: three full octets."),
    Q("medium", "What is the broadcast address of 192.168.10.64/27?", "192.168.10.95", ["192.168.10.127", "192.168.10.63", "192.168.10.96"], "A /27 block is 32 addresses: .64 to .95."),
    Q("medium", "What does this print?", "1022", ["1024", "510", "254"], "A /22 has 1024 addresses; minus network and broadcast leaves 1022 hosts.", "import ipaddress\nnet = ipaddress.ip_network(\"10.1.0.0/22\")\nprint(net.num_addresses - 2)", "python"),
    Q("easy", "Which protocol finds the MAC address for a known IPv4 address on the LAN?", "ARP", ["DNS", "DHCP", "ICMP"], "IPv6 uses Neighbor Discovery instead."),
    Q("medium", "The DHCP steps, in order, are…", "Discover, Offer, Request, Acknowledge", ["Request, Offer, Discover, Acknowledge", "Offer, Discover, Acknowledge, Request", "Discover, Request, Offer, Acknowledge"], "Remember DORA."),
    Q("medium", "A laptop shows the IP 169.254.20.5. What does this tell you?", "It could not reach a DHCP server, so it gave itself an APIPA address", ["It has a public IP", "DNS is working", "It is using IPv6"], "Check the cable, the VLAN and the DHCP server or relay."),
    Q("hard", "From 192.168.1.0/24 you need subnets for 100, 50 and 20 hosts with VLSM. Which masks fit best?", "/25, /26, /27", ["/24, /25, /26", "/26, /27, /28", "/25, /25, /25"], "100 hosts need 126 (/25), 50 need 62 (/26), 20 need 30 (/27)."),
    Q("medium", "Which IPv6 address type starts with FE80 and works only on the local link?", "Link-local", ["Global unicast", "Multicast", "Loopback"], "Global unicast addresses usually start with 2 or 3."),
    Q("hard", "What does this print?", "192.168.0.0/23", ["192.168.0.0/22", "192.168.0.0/24", "192.168.1.0/23"], "Two neighbouring /24s that line up on a /23 boundary summarise into one /23.", "import ipaddress\na = ipaddress.ip_network(\"192.168.0.0/24\")\nb = ipaddress.ip_network(\"192.168.1.0/24\")\nprint(list(ipaddress.collapse_addresses([a, b]))[0])", "python"),
])
QS["s3"] = ("switch", [
    Q("easy", "A VLAN is used to…", "split one physical switch into separate logical networks", ["make cables longer", "speed up the CPU", "give every PC a public IP"], "Each VLAN is its own broadcast domain and usually its own subnet."),
    Q("easy", "Which IOS command lists the VLANs and the ports in each?", "show vlan brief", ["show ip route", "show clock", "show version"], "Trunk ports do not appear in this list; use show interfaces trunk."),
    Q("medium", "A switch gets a frame for a MAC address that is not in its table. It…", "floods it out of every port in that VLAN except the one it came in on", ["drops the frame", "sends it to the router only", "asks the DNS server"], "When the reply comes back, the switch learns that MAC address."),
    Q("medium", "802.1Q trunking works by…", "adding a VLAN tag to frames on the trunk link", ["encrypting frames", "using one cable per VLAN", "changing MAC addresses"], "The native VLAN is sent untagged."),
    Q("medium", "Spanning Tree Protocol exists to…", "stop Layer 2 loops by blocking redundant paths", ["route between VLANs", "hand out IP addresses", "encrypt traffic"], "A loop without STP causes a broadcast storm in seconds."),
    Q("medium", "Which command saves the running config so it survives a reload?", "copy running-config startup-config", ["save all", "write erase", "reload"], "'write memory' does the same; 'write erase' wipes the saved config."),
    Q("hard", "In STP, which switch becomes the root bridge?", "The one with the lowest bridge ID (priority first, then MAC address)", ["The one with the highest MAC address", "The newest switch", "The switch with the most ports"], "Set the priority on purpose so a core switch wins, not an old access switch."),
    Q("medium", "Port security with 'maximum 1' and 'violation shutdown' does what when a second device is plugged in?", "Puts the port into err-disabled state", ["Lets both devices work", "Only sends an email", "Moves the port to another VLAN"], "Bring it back with shutdown and no shutdown, after removing the device."),
    Q("easy", "EtherChannel (LACP) bundles…", "several physical links into one logical link for more bandwidth and backup", ["two VLANs into one", "two routers into one", "IPv4 and IPv6"], "STP then sees one link, so none of the members is blocked."),
    Q("hard", "PCs in VLAN 10 and VLAN 20 on one switch cannot talk to each other. What is needed?", "Inter-VLAN routing: router-on-a-stick subinterfaces or SVIs on a Layer 3 switch", ["A longer cable", "STP on every port", "A second DHCP server"], "Each VLAN needs a gateway that can route between them."),
])
QS["s4"] = ("route", [
    Q("easy", "Which command shows the routing table on a Cisco router?", "show ip route", ["show vlan", "show mac address-table", "show users"], "Codes such as C, S and O mark connected, static and OSPF routes."),
    Q("easy", "A default route on a Cisco router is written as…", "ip route 0.0.0.0 0.0.0.0 <next hop>", ["ip route 255.255.255.255 0.0.0.0 <next hop>", "ip default 1.1.1.1 only", "route add all"], "It matches any destination with no better route."),
    Q("medium", "A router has routes to 10.0.0.0/8 and 10.1.1.0/24. A packet goes to 10.1.1.20. Which route is used?", "10.1.1.0/24, the longest prefix match", ["10.0.0.0/8, the first route", "Both, one after the other", "Neither; it is dropped"], "The most specific matching route always wins."),
    Q("medium", "OSPF picks the best path using…", "cost, based on link bandwidth", ["hop count only", "the router's name", "the number of VLANs"], "RIP uses hop count."),
    Q("medium", "Which route source has the lowest (most trusted) default administrative distance of these?", "Static route (1)", ["OSPF (110)", "RIP (120)", "External BGP (20)"], "Directly connected routes are 0."),
    Q("medium", "HSRP gives…", "a shared virtual gateway IP, so hosts keep working if one router fails", ["faster Wi-Fi", "encryption between routers", "dynamic IPs for hosts"], "VRRP is the open-standard version."),
    Q("hard", "Two OSPF routers never become neighbours. Which mismatch can cause this?", "Different hello/dead timers or area IDs on the link", ["Different hostnames", "Different router models", "Different login banners"], "Subnet mask, authentication and MTU mismatches also block or stall adjacency."),
    Q("easy", "BGP is mainly used for…", "routing between organisations and ISPs on the internet", ["routing inside a small office LAN only", "assigning VLANs", "Wi-Fi roaming"], "It is the routing protocol of the internet."),
    Q("medium", "A floating static route is…", "a backup static route with a higher administrative distance than the main route", ["a route that changes every minute", "a route on a Wi-Fi router", "a route with no next hop"], "It enters the table only when the main route disappears."),
    Q("hard", "What does this print?", "10.1.0.0/16", ["10.1.1.0/24", "10.0.0.0/8", "0.0.0.0/0"], "10.1.1.0/24 does not contain 10.1.2.9; of the rest, /16 is the longest match.", "import ipaddress\nroutes = [\"10.0.0.0/8\", \"10.1.0.0/16\", \"10.1.1.0/24\", \"0.0.0.0/0\"]\ndst = ipaddress.ip_address(\"10.1.2.9\")\nnets = [ipaddress.ip_network(r) for r in routes]\nbest = max((n for n in nets if dst in n), key=lambda n: n.prefixlen)\nprint(best)", "python"),
])
QS["s5"] = ("wifi", [
    Q("easy", "Which Wi-Fi security standard is the newest and strongest?", "WPA3", ["WEP", "WPA", "WPA2 with TKIP"], "Use WPA3, or WPA2 with AES if devices are old."),
    Q("easy", "Compared with 2.4 GHz, the 5 GHz band gives…", "more speed and channels, but shorter range through walls", ["longer range and less speed", "exactly the same", "a band that only works outdoors"], "2.4 GHz travels further but is crowded."),
    Q("medium", "Which 2.4 GHz channels do not overlap?", "1, 6 and 11", ["1, 2 and 3", "3, 4 and 5", "2, 7 and 12"], "Neighbouring access points should use different ones of these."),
    Q("medium", "Why does NTP matter on routers and switches?", "Logs from all devices then have matching times for troubleshooting", ["It speeds up routing", "It encrypts traffic", "It hands out IP addresses"], "Certificates and AAA also depend on correct time."),
    Q("medium", "SNMP is used to…", "monitor devices (CPU, interfaces, errors) from a central tool", ["transfer files", "route packets", "issue IP addresses"], "Use SNMPv3 for authentication and encryption."),
    Q("medium", "A Wireless LAN Controller (WLC) lets you…", "manage many access points and their settings from one place", ["replace all switches", "make cables wireless", "give PCs public IPs"], "Cloud-managed Wi-Fi does the same from a web dashboard."),
    Q("medium", "Syslog severity level 0 means…", "Emergency: the system is unusable", ["Debug", "Informational", "Notice"], "Levels go from 0 (emergency) to 7 (debug)."),
    Q("hard", "Voice packets are often marked DSCP EF so that…", "routers send them first from a priority queue, keeping delay and jitter low", ["they are encrypted", "they skip the firewall", "they use more bandwidth"], "EF means Expedited Forwarding; mark traffic near the source."),
    Q("easy", "PoE lets a switch port…", "send power and data on one Ethernet cable to IP phones, cameras and access points", ["charge laptops over Wi-Fi", "double the speed", "work without electricity"], "Check the switch's total PoE budget in watts."),
    Q("hard", "Clients in VLAN 30 get no IP address; the DHCP server is in another subnet. What is the usual fix?", "Configure ip helper-address (DHCP relay) on the VLAN 30 gateway interface", ["Put a DHCP server in every room", "Turn off STP", "Give everyone static public IPs"], "DHCP Discover is a broadcast, and routers do not forward broadcasts on their own."),
])
QS["s6"] = ("netsec", [
    Q("easy", "Why use SSH instead of Telnet to manage devices?", "SSH encrypts the session; Telnet sends passwords as plain text", ["Telnet is faster and safer", "SSH needs no password", "They are the same"], "Also set 'transport input ssh' on the vty lines."),
    Q("medium", "Where should an extended ACL normally be placed?", "Close to the source of the traffic", ["Close to the destination", "Only on the internet router", "Anywhere; it does not matter"], "Standard ACLs match only the source, so they go close to the destination."),
    Q("medium", "Every ACL ends with a hidden rule that…", "denies everything not permitted", ["permits everything", "logs everything", "reloads the router"], "An ACL with only deny lines blocks all traffic."),
    Q("medium", "A DMZ is used to…", "host public-facing servers in a zone separate from the internal network", ["store backups at home", "speed up Wi-Fi", "replace the firewall"], "If a web server is hacked, the internal LAN stays protected."),
    Q("easy", "A site-to-site IPsec VPN connects…", "two office networks securely over the internet", ["a laptop to a printer", "two VLANs on one switch", "a phone to Wi-Fi only"], "A remote access VPN connects single users."),
    Q("medium", "How does TACACS+ differ from RADIUS?", "It encrypts the whole packet and keeps authentication, authorisation and accounting separate", ["It is only for Wi-Fi", "It needs no server", "It sends passwords as plain text"], "TACACS+ suits device admin logins; RADIUS suits network access like Wi-Fi and VPN."),
    Q("medium", "DHCP snooping protects against…", "rogue DHCP servers handing out fake gateways", ["slow Wi-Fi", "STP loops", "expired licences"], "Only trusted ports (towards the real server) may send DHCP offers."),
    Q("hard", "What does this print?", "deny permit deny", ["permit permit deny", "deny permit permit", "permit deny deny"], "Rules are checked top-down and the first match wins; no match hits the hidden deny.", "import ipaddress\nacl = [(\"deny\", \"10.1.1.0/24\"), (\"permit\", \"10.1.0.0/16\")]\ndef check(ip):\n    for action, net in acl:\n        if ipaddress.ip_address(ip) in ipaddress.ip_network(net):\n            return action\n    return \"deny\"\nprint(check(\"10.1.1.7\"), check(\"10.1.9.9\"), check(\"192.168.1.1\"))", "python"),
    Q("medium", "802.1X on switch ports means…", "a device must authenticate (for example through RADIUS) before the port lets its traffic in", ["ports run at 1 Gbps", "VLANs are removed", "the port is always open"], "Common in offices that must stop unknown devices plugging in."),
    Q("hard", "Users report the gateway's MAC address keeps changing and traffic is slow. The likely attack and fix are…", "ARP poisoning; enable Dynamic ARP Inspection with DHCP snooping", ["A DNS outage; restart DNS", "An STP loop; remove all trunks", "A bad cable; replace the patch cord"], "DAI checks ARP replies against the DHCP snooping table."),
])
QS["s7"] = ("netops", [
    Q("easy", "traceroute shows…", "each router hop on the path and the delay to it", ["the MAC address table", "the DHCP lease", "the VLAN list"], "On Windows the command is tracert."),
    Q("easy", "Troubleshooting 'bottom up' starts with…", "the physical layer: cable, link lights and interface status", ["the application", "the user's password", "the firewall licence"], "Many 'network is down' tickets are loose cables or wrong ports."),
    Q("medium", "'show interfaces' shows CRC errors rising on a port. The most likely cause is…", "a bad cable or connector, or electrical noise on the link", ["a wrong DNS server", "a full routing table", "a badly named VLAN"], "Swap the cable or optic and watch the counters."),
    Q("medium", "An interface shows 'up, line protocol down'. This usually means…", "Layer 1 is fine but Layer 2 has a problem, like an encapsulation or keepalive mismatch", ["everything is working", "the cable is unplugged", "the router is switched off"], "'down, down' points to Layer 1; 'administratively down' means someone shut it."),
    Q("medium", "Which Wireshark display filter shows only DNS traffic?", "dns", ["show dns", "filter:53", "port == dns.only"], "Display filters use protocol names; capture filters use BPF syntax like 'port 53'."),
    Q("medium", "99.9% uptime over a 30-day month allows about how much downtime?", "43 minutes", ["4 minutes", "7 hours", "1 day"], "30 x 24 x 60 x 0.001 = 43.2 minutes."),
    Q("hard", "Before a night change window to replace a core switch, the most important thing to prepare is…", "a tested rollback plan, config backups and an approved change ticket", ["a new hostname", "a longer cable", "nothing; fix issues as they come"], "If it fails at 2 a.m. you must be able to go back quickly."),
    Q("medium", "NetFlow tells you…", "who is talking to whom and how much traffic each flow uses", ["the cable length", "the device serial number", "the Wi-Fi password"], "Great for finding what is filling a WAN link."),
    Q("easy", "Why keep network diagrams and the IP plan up to date?", "Anyone on shift can troubleshoot faster without guessing", ["They make devices faster", "They are needed only once for an audit", "They replace monitoring"], "NOC teams hand over between shifts; good documents make that smooth."),
    Q("hard", "A branch can reach the internet but not the head office servers. Ping to 8.8.8.8 works; ping to the HO gateway fails. Where do you look first?", "The site-to-site VPN tunnel status and the routes to the HO subnets", ["The users' screens", "The DNS record for google.com", "The guest Wi-Fi password"], "Internet works, so the local LAN and ISP link are fine; the path to HO is the problem."),
])
QS["s8"] = ("netauto", [
    Q("easy", "Netmiko is a Python library used to…", "log in to network devices over SSH and run commands", ["draw network diagrams", "replace routers", "host websites"], "It handles the prompts and paging of many vendors' CLIs."),
    Q("easy", "JSON is…", "a text format for structured data, used by most network APIs", ["a routing protocol", "a cable type", "a firewall brand"], "Python reads it with the json module."),
    Q("medium", "What does this print?", "5", ["2", "3", "4"], "sw1 has 2 VLANs and sw2 has 3.", "devices = [{\"name\": \"sw1\", \"vlans\": [10, 20]}, {\"name\": \"sw2\", \"vlans\": [10, 30, 40]}]\nprint(sum(len(d[\"vlans\"]) for d in devices))", "python"),
    Q("medium", "What does this print?", "UP 1", ["up 1", "UP 0", "Gi0/1 1"], "json.loads gives a dict; .upper() changes the text and 0 + 1 is 1.", "import json\ndata = json.loads('{\"interface\": \"Gi0/1\", \"status\": \"up\", \"errors\": 0}')\nprint(data[\"status\"].upper(), data[\"errors\"] + 1)", "python"),
    Q("medium", "What does this print?", "['Gi0/2', 'Gi0/3']", ["['Gi0/2']", "['Gi0/3']", "['Gi0/1']"], "The third column is the line protocol; Gi0/2 and Gi0/3 are not up.", "output = \"Gi0/1 up up\\nGi0/2 down down\\nGi0/3 up down\"\nbad = [l.split()[0] for l in output.splitlines() if l.split()[2] != \"up\"]\nprint(bad)", "python"),
    Q("medium", "SD-WAN helps a company with many branches by…", "steering traffic over several links (broadband, 4G, MPLS) from a central controller", ["removing the need for any internet link", "replacing Wi-Fi", "only adding VLANs"], "Popular with retail chains and banks that have hundreds of small branches."),
    Q("hard", "In SDN, the control plane and the data plane are…", "separated: a controller decides paths and devices forward packets", ["merged into one chip", "both removed", "used only in Wi-Fi"], "Cisco DNA Center and ACI are controller-based examples."),
    Q("easy", "Which HTTP method normally reads data from a REST API without changing it?", "GET", ["POST", "DELETE", "PUT"], "POST creates, PUT or PATCH change, DELETE removes."),
    Q("medium", "In AWS, a security group acts like…", "a stateful firewall attached to an instance's network interface", ["a VLAN trunk", "a routing protocol", "a DHCP server"], "Network ACLs are the stateless, subnet-level filter."),
    Q("hard", "What does this print?", "['interface Gi0/1']", ["['interface Gi0/0']", "[' shutdown']", "[]"], "The line before ' shutdown' is the interface it belongs to.", "cfg = [\"hostname R1\", \"interface Gi0/0\", \" ip address 10.0.0.1 255.255.255.0\", \"interface Gi0/1\", \" shutdown\"]\nshut = [cfg[i - 1] for i, line in enumerate(cfg) if line.strip() == \"shutdown\"]\nprint(shut)", "python"),
])
QS["s9"] = ("netproj", [
    Q("easy", "What makes a networking lab project convincing in an interview?", "A topology diagram, an IP plan, the config files and test results such as ping and show outputs", ["A screenshot of Packet Tracer's start screen", "A list of Cisco commands", "A course certificate alone"], "Show the design and the proof that it works."),
    Q("medium", "Which networking lab description is strongest?", "Built a 3-site OSPF lab with HSRP and an IPsec VPN; failover to the backup router took under 3 seconds in tests", ["Know routing", "Did CCNA labs", "Worked on networks"], "Specific, measured and easy to ask follow-up questions about."),
    Q("easy", "Your IP plan sheet should show…", "each VLAN with its subnet, gateway, DHCP range and purpose", ["only device colours", "every device password", "nothing; devices remember it"], "It is the first thing a new engineer asks for."),
    Q("medium", "The best way to walk through a lab in an interview is…", "requirement -> topology -> IP plan -> switching and routing -> security -> testing -> monitoring", ["read the config line by line", "talk only about the cables", "show the file without explaining"], "A clear order shows clear thinking."),
    Q("hard", "Before pushing device configs to a public GitHub repo you should…", "remove or mask passwords, secrets, SNMP communities and real public IPs", ["keep the enable secret so others can log in", "add the office VPN keys", "do nothing; configs are harmless"], "Even hashed passwords and type 7 strings can be cracked."),
])

TASKS = {
    "s1": ["In Packet Tracer, connect 2 PCs through a switch, ping between them and use simulation mode to note what happens at each layer.",
           "Capture your laptop's traffic in Wireshark while opening a website; find the DNS query, the TCP handshake and the TLS start, and screenshot each."],
    "s2": ["Make an IP plan for an office with 4 departments (60, 30, 25 and 10 users) from 192.168.50.0/24 using VLSM: subnet, mask, gateway and broadcast for each.",
           "Do 20 subnetting questions on paper (hosts, broadcast, network) and time yourself; repeat until each takes under 30 seconds."],
    "s3": ["Build 2 switches with VLANs 10, 20 and 30, a trunk between them and router-on-a-stick inter-VLAN routing; prove PCs in different VLANs can ping.",
           "Add a third switch to make a loop, watch STP block a port, then set the root bridge on purpose and note the change."],
    "s4": ["Connect 3 routers with OSPF in area 0 and check the neighbours and routes; then break one link and watch the routes change.",
           "Add a floating static backup route and HSRP between two routers; shut the main router and show the PCs still reach the internet."],
    "s5": ["In Packet Tracer, set up an access point or WLC with a WPA2/WPA3 staff network and a separate guest VLAN.",
           "Configure NTP, syslog to a server and SNMP on your lab devices, then find a link-down message in the syslog server."],
    "s6": ["Write an extended ACL that lets only the IT VLAN SSH to devices and blocks the guest VLAN from internal servers; test both.",
           "Build a site-to-site IPsec VPN between two routers in Packet Tracer or GNS3 and show traffic crossing the tunnel."],
    "s7": ["Ask a friend to break your lab in 3 ways (wrong VLAN, shut port, wrong route); find each fault and write a short ticket note for it.",
           "Set up a free monitoring tool (Zabbix or PRTG trial) on a few lab or home devices and create an alert for a link going down."],
    "s8": ["Write a Python script with Netmiko that runs 'show ip interface brief' on lab devices (or a Cisco DevNet sandbox) and prints only interfaces that are down.",
           "Call a REST API from Python with the requests library, read the JSON reply and print three fields from it."],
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
            if not x["lang"]:
                continue
            cmd = ["bash", "-c", x["code"]] if x["lang"] == "bash" else ["python3", "-I", "-c", x["code"]]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            got = " / ".join(line.rstrip() for line in res.stdout.strip().splitlines())
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    # facts in non-code subnetting questions
    import ipaddress
    assert str(ipaddress.ip_network("192.168.10.64/27").broadcast_address) == "192.168.10.95"
    assert ipaddress.ip_address("172.16.5.10").is_private and not any(ipaddress.ip_address(a).is_private for a in ("8.8.8.8", "172.32.1.1", "11.0.0.1"))
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
