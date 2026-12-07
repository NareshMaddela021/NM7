#!/usr/bin/env python3
"""Technical Support Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/technical-support-executive.py            write both files
python3 scripts/paths/technical-support-executive.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "technical-support-executive"
TITLE = "Technical Support Executive"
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


def step(n, title, time, gs, tips, resources, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, gs), "tips": tips, "resources": resources,
            "id": f"s{n}", "milestone": milestone, "note": note}


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}


NM7 = [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
       nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]


def projects_step(time, milestone, projects, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp, "resources": NM7, "id": "s10", "milestone": "", "note": ""}


def proj(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression that must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)


QS = {}


# ---------------------------------------------------------------- roadmap

WIN = web("Windows help and learning (Microsoft)", "https://support.microsoft.com/en-us/windows")
MSL = web("Microsoft Learn (free training)", "https://learn.microsoft.com/en-us/training/")
GITS = web("Google IT Support Professional Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-it-support")
APLUS = web("CompTIA A+ certification (exam objectives)", "https://www.comptia.org/certifications/a")
NETACAD = web("Cisco Networking Academy (free courses)", "https://www.netacad.com/")
CF = web("Cloudflare Learning Center (networking basics)", "https://www.cloudflare.com/learning/")
M365 = web("Microsoft 365 admin documentation", "https://learn.microsoft.com/en-us/microsoft-365/admin/")
GWS = web("Google Workspace Admin Help", "https://support.google.com/a/")
ITSM = web("Atlassian ITSM guides (incidents, changes, ITIL)", "https://www.atlassian.com/itsm")
CERTIN = web("CERT-In (Indian Computer Emergency Response Team)", "https://www.cert-in.org.in/")
CSK = web("Cyber Swachhta Kendra (botnet cleaning and security tips)", "https://www.csk.gov.in/")
PM = yt("Professor Messer", "professormesser")
PC = yt("PowerCert Animated Videos", "PowerCertAnimatedVideos")
NC = yt("NetworkChuck", "NetworkChuck")
TG = yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")
GCC = yt("Google Career Certificates", "googlecareercertificates")

S = []
S.append(step(1, "Computer and operating system basics", "2 weeks",
    [("Core", ["Computer hardware parts", "Booting, BIOS and UEFI", "Windows basics and settings", "Files, folders and storage", "Installing and updating software",
               "Drivers", "Task Manager"]),
     ("Advanced", ["macOS and Linux basics", "Windows Event Viewer", "Safe mode and recovery", "Disk health and cleanup", "Command Prompt and PowerShell basics"])],
    tips(["Practise on an old PC or a free virtual machine: install Windows, add drivers and break and fix things.",
          "Learn keyboard shortcuts and the Settings app well; you will guide customers through them every day."],
         ["Telling customers to reinstall Windows as the first fix.", "Changing settings on a customer's PC without telling them."],
         ["Finding a failing disk from Event Viewer and SMART data", "Guiding someone through safe mode over the phone"]),
    [WIN, GITS, PM, PC, TG],
    note="Technical support jobs reward people who stay calm, ask good questions, explain simply and write clear ticket notes."))
S.append(step(2, "Networking basics", "2-3 weeks",
    [("Core", ["IP addresses and subnets", "DHCP", "DNS", "Router, switch and modem", "Wi-Fi troubleshooting", "ping, ipconfig, tracert and nslookup",
               "Ports and common protocols"]),
     ("Advanced", ["Public and private IP addresses", "NAT", "VPN basics", "Firewall basics", "OSI and TCP/IP models"])],
    tips(["Run ipconfig /all, ping and nslookup on your own PC and explain every line of output.", "Draw your home network: modem, router, devices and IP addresses."],
         ["Restarting the router as the answer to every network problem.", "Mixing up DNS problems with no-internet problems."],
         ["Finding that a 169.254 address means DHCP failed", "Fixing a website that loads by IP but not by name"]),
    [CF, NETACAD, PM, NC, yt("Practical Networking", "PracticalNetworking")],
    milestone="IT Helpdesk Trainee, L1 Support (fresher)"))
S.append(step(3, "Troubleshooting method", "2 weeks",
    [("Core", ["Asking the right questions", "Reproducing the problem", "Isolating hardware, software or network", "One change at a time", "Reading logs and error messages",
               "Searching the knowledge base", "Documenting the fix"]),
     ("Advanced", ["Root cause or workaround", "Remote support tools", "Common printer problems", "Diagnosing a slow computer", "Escalating with full details"])],
    tips(["Start every case with: what changed, when did it start, who else is affected, what is the exact error.", "Write steps you tried in the ticket as you go."],
         ["Changing many things at once, so you never learn what fixed it.", "Escalating with 'customer has issue, please check'."],
         ["Solving a problem by spotting a pattern across tickets", "An escalation note L2 can act on without calling you"]),
    [GITS, APLUS, PM, GCC]))
S.append(step(4, "Customer communication", "2 weeks",
    [("Core", ["Call opening and closing", "Active listening", "Explaining tech in simple words", "Empathy statements", "Writing chat and email replies",
               "Setting expectations", "Handling angry customers"]),
     ("Advanced", ["Hold and transfer etiquette", "De-escalation", "Clear voice and pace", "Avoiding jargon", "Customer satisfaction (CSAT)"])],
    tips(["Repeat the problem back to the customer in one sentence before you start fixing it.", "Tell the customer what you are doing and how long it will take."],
         ["Blaming the customer ('you must have clicked something').", "Long silences on a call while you search."],
         ["Turning an angry caller into a 5-star rating", "A chat reply so clear the customer fixes it alone"]),
    [web("HubSpot Academy: customer service courses", "https://academy.hubspot.com/courses/customer-service"), yt("CallCentreHelper", "CallCentreHelper"),
     web("BBC Learning English", "https://www.bbc.co.uk/learningenglish/"), yt("Customer Service Training", "CustomerServiceTraining")]))
S.append(step(5, "Ticketing, ITIL and SLAs", "2 weeks",
    [("Core", ["Ticketing tools: Freshdesk, Zendesk, ServiceNow, Jira Service Management", "Incidents and service requests", "Priority and severity",
               "SLAs and response times", "Writing ticket notes", "L1, L2 and L3 support", "Knowledge articles"]),
     ("Advanced", ["ITIL 4 basics", "Problem management", "Change management", "Major incident process", "Ticket quality checks"])],
    tips(["Set the right priority from impact and urgency, not from how loud the customer is.", "Update the ticket every time you act and before every handover."],
         ["Closing tickets without the customer confirming the fix.", "Letting tickets breach SLA without warning anyone."],
         ["A knowledge article that cuts repeat tickets", "Spotting a major incident from five similar tickets"]),
    [ITSM, web("Freshdesk support", "https://support.freshdesk.com/"), web("Zendesk help", "https://support.zendesk.com/"), yt("Atlassian", "Atlassian")],
    milestone="Technical Support Executive, IT Helpdesk Executive"))
S.append(step(6, "Accounts, email and Microsoft 365 / Google Workspace support", "2 weeks",
    [("Core", ["User accounts and passwords", "Password resets and MFA", "Outlook and Gmail problems", "Microsoft 365 admin basics", "Google Workspace admin basics",
               "Active Directory basics", "Shared drives and permissions"]),
     ("Advanced", ["Group Policy basics", "Setting up phones for work email", "Licences", "Teams and Meet issues", "Backup and restore"])],
    tips(["Verify the user's identity by your process before any password reset.", "Give the least access that lets people do their work."],
         ["Resetting passwords for callers you have not verified.", "Giving 'full access' to a shared drive because it is quicker."],
         ["Fixing a mail flow problem by reading message headers", "Setting up a new joiner's accounts in 15 minutes"]),
    [M365, GWS, MSL, PM]))
S.append(step(7, "Security basics for support", "1-2 weeks",
    [("Core", ["Phishing", "Malware and antivirus", "Verifying a caller's identity", "Strong passwords and MFA", "Updates and patches", "Safe remote access",
               "Data privacy"]),
     ("Advanced", ["Social engineering", "First steps after ransomware", "Least privilege", "Reporting security incidents", "Device encryption: BitLocker"])],
    tips(["When in doubt about a request, verify it through a second channel.", "Report suspected phishing and security incidents at once, as your process says."],
         ["Asking customers to read out their passwords or OTPs.", "Turning off antivirus to 'fix' an app problem."],
         ["Spotting a fake 'CEO' request for gift cards", "Isolating an infected PC before it spreads"]),
    [CERTIN, CSK, web("CompTIA Security+ (exam objectives)", "https://www.comptia.org/certifications/security"), PM, NC]))
S.append(step(8, "Support metrics, quality and growth", "1-2 weeks",
    [("Core", ["First contact resolution (FCR)", "Average handle time (AHT)", "CSAT", "SLA compliance", "Backlog", "Quality audits", "Shift handover"]),
     ("Advanced", ["Certifications: CompTIA A+ and Google IT Support", "Moving to L2, system admin or cloud", "Knowledge articles that work", "Reducing repeat tickets",
                   "Weekly reports"])],
    tips(["Track your own FCR and CSAT weekly and read your low-rated tickets.", "Turn every repeat problem into a knowledge article."],
         ["Rushing calls to cut AHT and hurting FCR.", "Handing over a shift with no list of open critical tickets."],
         ["Cutting a team's repeat tickets with one article", "A handover note the next shift needs no call to understand"]),
    [GITS, APLUS, MSL, GCC],
    milestone="Senior Technical Support Executive, L2 Support Engineer"))

PROJECTS = [
    proj("Home network troubleshooting guide",
         "Map your home or hostel network (modem, router, devices, IP addresses) and write a step-by-step guide for 5 common problems with ipconfig, ping and nslookup screenshots."),
    proj("Knowledge base of 10 articles",
         "Write 10 short how-to and fix articles (printer offline, Outlook not syncing, Wi-Fi connected but no internet, password reset, and more) with steps and screenshots."),
    proj("Ticket handling simulation with SLA tracker",
         "Log 30 made-up tickets in a free helpdesk trial or a Google Sheet with priority, SLA due time, notes and resolution, and a dashboard of SLA met and FCR."),
    proj("Windows set-up and security checklist",
         "Set up Windows in a virtual machine for a new employee: accounts, updates, antivirus, BitLocker, browser and email, and write the checklist with screenshots."),
]
S.append(projects_step("2-3 weeks", "Technical Support Executive (fresher)", PROJECTS,
    tips(["Use screenshots from your own PC or virtual machine, with personal details hidden.", "Write each article for a non-technical reader."],
         ["Screenshots that show passwords, keys or personal data.", "Articles copied from vendor sites without testing the steps."],
         ["A 2-minute screen recording fixing a problem from your guide", "A friend following one of your articles successfully"]),
    [WIN, ITSM]))
S.append(interview_step("1 week", "Listen -> Ask -> Isolate -> Fix -> Confirm -> Document",
    ["HR and self-introduction", "Communication and English round", "Computer and Windows basics", "Networking basics", "Troubleshooting role-play",
     "Explaining your own projects"],
    tips(["Practise 3 role-plays out loud: no internet, Outlook not opening, printer offline.", "Explain DNS, DHCP and IP addresses in simple words."],
         ["Jumping to a fix before asking questions.", "Using jargon the interviewer-as-customer will not understand."],
         ["Explaining how you would handle 20 calls about the same outage", "Showing a knowledge article you wrote"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Fix customers' tech problems by phone, chat and email: computers and Windows, networking, a troubleshooting method, customer communication, tickets and SLAs, accounts and email, and security basics. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Listen first, fix right, write it down.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate or diploma holder (BCA, B.Sc, B.Tech, diploma) or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in customer support, BPO or desktop support", "time": "2 months", "quick": ["s1", "s4"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles L1 or L2 technical tickets", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for IT Helpdesk, Desktop Support, L1 Support, Service Desk Analyst and Technical Customer Support roles. IT services companies, BPOs with tech processes and SaaS companies hire freshers in Bengaluru, Hyderabad, Pune, Noida, Chennai and Kolkata.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Fix common Windows and PC problems", "Troubleshoot home and office networks", "Follow a clear troubleshooting method",
               "Talk to customers calmly and simply", "Work tickets within SLAs and write good notes", "Support accounts and email safely"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("tsebasic", [
    Q("e", "Which part stores files even when the computer is switched off?", "SSD or hard disk", ["RAM", "CPU cache", "Graphics card fan"],
      "RAM is cleared on shutdown; disks keep data."),
    Q("e", "Which Windows tool shows running apps and how much CPU and memory they use?", "Task Manager", ["Paint", "Notepad", "Snipping Tool"],
      "Ctrl + Shift + Esc opens it."),
    Q("e", "What is a device driver?", "Software that lets Windows talk to a piece of hardware",
      ["A cable that connects the printer to the wall socket", "A type of virus", "The person who repairs PCs"], "Drivers control hardware."),
    Q("e", "BIOS or UEFI runs...", "When the computer starts, before Windows loads",
      ["Only after Windows has fully loaded and the user logs in", "Only when printing", "Only on phones"], "It checks hardware and starts the boot."),
    Q("m", "A customer's PC became slow after installing a new app. What is a good first step?", "Check Task Manager for what is using CPU, memory or disk",
      ["Reinstall Windows straight away to be sure every problem is gone", "Buy more RAM", "Replace the monitor"],
      "Find the cause before big fixes."),
    Q("m", "A new printer is not recognised after plugging it in. What is the likely fix?", "Install or update the printer driver",
      ["Change the desktop wallpaper and restart", "Format the hard disk", "Change the keyboard"], "Missing drivers are common."),
    Q("m", "Which Windows tool helps you see past errors, such as an app crashing at 10:42?", "Event Viewer", ["Calculator", "Magnifier", "Character Map"],
      "Event Viewer stores system and app logs."),
    Q("m", "Windows keeps crashing after a driver update. Which option lets you start it with minimal drivers to fix it?", "Safe mode",
      ["Airplane mode", "Tablet mode", "Dark mode"], "Safe mode loads only basic drivers."),
    Q("h", "A laptop has 8 GB RAM. Task Manager shows 7.6 GB in use. What percentage of memory is in use?", "95%", ["76%", "90%", "105%"],
      "7.6 / 8 = 95%.", chk="F(76, 80) * 100"),
    Q("h", "A customer's C: drive is 256 GB with 243 GB used. Roughly what share is free?", "About 5%", ["About 13%", "About 95%", "About 50%"],
      "13 / 256 = 5.1%.", chk="F(256 - 243, 256) * 100"),
])
QS["s2"] = ("tsenet", [
    Q("e", "In simple words, what job does DNS do on a network?", "Turns names like example.com into IP addresses",
      ["Gives each device on the network its IP address automatically", "Encrypts passwords", "Charges the laptop"], "DNS is the internet's phone book."),
    Q("e", "What does DHCP do?", "Gives devices an IP address automatically",
      ["Turns website names into IP addresses for the browser", "Blocks viruses", "Speeds up the CPU"], "DHCP hands out addresses."),
    Q("e", "Which command shows a Windows PC's IP address?", "ipconfig", ["chkdsk", "notepad", "diskpart"], "ipconfig shows network settings."),
    Q("e", "What does ping test?", "Whether a device can reach another device, and how fast",
      ["How much free disk space a computer has left", "Whether the printer has enough ink and paper for a job", "Screen brightness"], "Ping sends echo requests."),
    Q("m", "A PC shows the IP address 169.254.10.5. What does this usually mean?", "It could not get an address from DHCP",
      ["It is connected to the internet through a fast fibre line", "It has a static public IP", "DNS is working"], "169.254.x.x is a self-assigned address."),
    Q("m", "A user can open a website by its IP address but not by its name. What is the likely problem?", "DNS", ["The monitor", "The keyboard", "The power cable"],
      "Name lookup is failing."),
    Q("m", "Which address is a private IP address?", "192.168.1.20", ["8.8.8.8", "142.250.183.14", "1.1.1.1"], "192.168.x.x is a private range."),
    Q("m", "HTTPS normally uses which port?", "443", ["21", "25", "8080"], "HTTP uses 80; HTTPS uses 443."),
    Q("h", "An office LAN uses a /26 subnet. How many devices can get a usable address?", "62", ["64", "30", "126"], "2^6 = 64 addresses minus network and broadcast = 62.",
      chk="2 ** (32 - 26) - 2"),
    Q("h", "Which command shows each hop on the path to a website from a Windows PC?", "tracert", ["ipconfig /release", "dir", "cls"],
      "tracert lists the routers along the path."),
])
QS["s3"] = ("tsetrbl", [
    Q("e", "What is the first step in troubleshooting?", "Understand the problem by asking clear questions",
      ["Restart every device in the office to see what changes", "Escalate it", "Close the ticket"], "Know the problem before fixing it."),
    Q("e", "Why change only one thing at a time?", "So you know which change fixed it", ["To make the call last longer", "Because tools allow one", "Because ticket tools allow only one note per call"],
      "One change, one test."),
    Q("e", "Which question helps most at the start?", "'What changed just before this started?'", ["'Do you like your laptop?'", "'Which colour is it?'", "'Which brand and colour is your laptop, and when did you buy it?'"],
      "Recent changes often cause problems."),
    Q("e", "A workaround is...", "A temporary way around a problem until the real fix",
      ["The permanent fix for the root cause of the problem", "A type of cable", "A ticket priority"], "Workarounds keep people working."),
    Q("m", "Only one user in an office cannot reach the internet; others can. Where do you start?", "That user's device and its connection",
      ["The internet provider's main line, since the whole office is affected", "The company website", "The email server"],
      "One user affected points to that device."),
    Q("m", "A printer shows 'offline' for everyone. Which check comes first?", "Whether the printer is on, connected and has a network address",
      ["Reinstall Windows on every PC that prints", "Buy a new printer", "Change everyone's passwords"], "Check the shared device first."),
    Q("m", "Which escalation note is best?", "Issue, impact, steps tried with results, logs attached and customer contact",
      ["'Customer has issue, please check urgently.'", "'Not working.'", "'Same as before.'"], "L2 should not have to repeat your work."),
    Q("m", "You fixed a problem with a workaround. What else should you do?", "Note it in the ticket and raise the root cause for a permanent fix",
      ["Close the ticket and forget about it, since it works now", "Tell no one", "Delete the logs"], "Workarounds need follow-up."),
    Q("h", "20 users report email failing within 10 minutes. What is the best approach?", "Treat it as one incident, check the service status and inform users",
      ["Fix each of the 20 tickets one by one in the order they arrived", "Ask users to restart", "Wait for more tickets"],
      "Many similar tickets suggest one cause."),
    Q("h", "A laptop boots to a black screen, but an external monitor works. What is the likely area?", "The laptop's own screen, cable or display driver",
      ["The router", "The email account and the password saved in the browser", "The keyboard"], "External display works, so the system runs."),
])
QS["s4"] = ("tsecomm", [
    Q("e", "On a support call, active listening means...", "Paying full attention and confirming you understood",
      ["Typing the answer while the customer is still explaining the problem", "Talking more than the customer", "Muting the call"],
      "Customers feel heard and you get the facts."),
    Q("e", "Which is a good empathy statement?", "'I understand how frustrating this is; let's fix it together.'",
      ["'That's not my problem.'", "'You must have done something wrong.'", "'Calm down.'"], "Acknowledge feelings, then act."),
    Q("e", "How should you explain DNS to a non-technical customer?", "Like a phone book that finds a website's number from its name",
      ["As a hierarchical distributed naming system using UDP port 53", "Don't explain anything", "Tell them to search online"], "Use simple comparisons."),
    Q("e", "A caller must wait while you check something. Before you put them on hold, you should...", "Ask permission and say how long it will take",
      ["Put them on hold quickly without saying anything to them", "Hang up", "Transfer them"], "Respect their time."),
    Q("m", "A caller is shouting about a repeat problem. What is the best first response?", "Let them finish, apologise for the trouble and confirm the issue",
      ["Interrupt them to explain the company's policy in detail", "Shout back", "Put them on hold at once"], "De-escalate before fixing."),
    Q("m", "A fix will take 2 days. What should you tell the customer?", "The honest timeline, what you will do and when you will update them",
      ["That it will be fixed in 10 minutes", "Nothing", "Ask them to call another company that can fix it faster"], "Set honest expectations."),
    Q("m", "Which chat reply is best?", "Short numbered steps, one action each, and a check that it worked",
      ["One long paragraph with every possible fix you can think of", "Only a link", "'Try restarting'"], "Clear steps are easy to follow."),
    Q("m", "Which word choice helps a non-technical user most?", "'Click the Wi-Fi symbol at the bottom right of your screen.'",
      ["'Open the WLAN adapter's properties in ncpa.cpl.'", "'Check your NIC.'", "'Flush the ARP cache.'"], "Describe what they see."),
    Q("h", "Of 400 survey replies, 340 rated the support 4 or 5 out of 5. What is CSAT if it counts 4-5 ratings?", "85%", ["80%", "88%", "34%"],
      "340 / 400 = 85%.", chk="F(340, 400) * 100"),
    Q("h", "A customer asks for something your company does not support. What is best?", "Say so politely, explain why and offer the closest option",
      ["Try it anyway on their machine and hope that it works out fine", "Hang up", "Pretend it is supported"], "Be honest and helpful."),
])
QS["s5"] = ("tseitil", [
    Q("e", "An incident is...", "An unplanned break or drop in a service", ["A planned upgrade", "A new user request", "A request from a user for a new mouse or keyboard"],
      "Incidents restore service."),
    Q("e", "A service request is...", "A user asking for something standard, such as new software",
      ["An outage that stops the whole office from working", "A hardware failure", "A virus attack"], "Requests are planned, routine work."),
    Q("e", "SLA in support stands for...", "Service level agreement", ["System login access", "Support line answer", "Secure line agreement for calls"],
      "SLAs set response and resolution times."),
    Q("e", "L1 support usually...", "Handles first contact and common issues, escalating the rest",
      ["Writes the product's source code and fixes deep bugs", "Approves budgets", "Signs contracts"], "L2 and L3 handle deeper issues."),
    Q("m", "Priority is usually set from...", "Impact and urgency", ["The customer's tone of voice", "The time of day only", "The agent's mood"],
      "Impact and urgency decide priority."),
    Q("m", "A ticket was raised at 10:15 with a 4-hour resolution SLA (24x7). When is it due?", "14:15", ["13:15", "14:00", "18:15"],
      "10:15 + 4 hours = 14:15."),
    Q("m", "Problem management aims to...", "Find and remove the root cause of repeat incidents",
      ["Close as many tickets as possible each day to meet targets", "Hire more staff", "Write the SLA"], "It prevents repeats."),
    Q("m", "Before closing a ticket you should...", "Confirm with the customer that the fix worked and update notes",
      ["Close it as soon as you have tried one fix", "Delete the notes", "Lower its priority so it does not count against the team's SLA"], "Confirm, then close."),
    Q("h", "Your team resolved 470 of 500 tickets within SLA this month. What is SLA compliance?", "94%", ["96%", "90%", "47%"],
      "470 / 500 = 94%.", chk="F(470, 500) * 100"),
    Q("h", "A ticket with an 8-business-hour SLA (09:00 to 18:00, Monday to Friday) is raised Friday at 16:00. When is it due?", "Monday 15:00",
      ["Friday 24:00", "Saturday 00:00", "Monday 17:00"], "2 hours on Friday, 6 more from 09:00 Monday = 15:00.", chk="9 + (8 - (18 - 16))"),
])
QS["s6"] = ("tseacct", [
    Q("e", "MFA means...", "Using more than one proof of identity, such as password plus OTP",
      ["Using one very long password that never needs to be changed", "A type of email", "A Wi-Fi standard"], "MFA blocks many attacks."),
    Q("e", "Before resetting a password on a call you must...", "Verify the caller's identity by the approved process",
      ["Reset it at once, since the caller sounds polite and in a hurry", "Ask for their old password", "Email it to anyone"], "Verify first."),
    Q("e", "In a company's Windows network, Active Directory is used to...", "Manage users, computers and access in a Windows network",
      ["Edit photos and videos for marketing teams", "Browse websites", "Make phone calls"], "AD is the central directory."),
    Q("e", "When setting up folder access, the 'least privilege' rule means...", "Giving users only the access they need", ["Giving everyone admin rights", "Removing all access until the manager asks for it by email", "Sharing one login"],
      "Less access, less risk."),
    Q("m", "Outlook says 'Disconnected' but the internet works. What is a good first check?", "Whether Outlook is in offline mode or the mail service is down",
      ["Replace the laptop battery and charger with new ones", "Format the PC", "Change the monitor"], "Check the app and service state."),
    Q("m", "A user cannot open a shared folder they used yesterday. What should you check?", "Their group membership and the folder's permissions",
      ["The colour settings on their monitor and the brightness level", "Their keyboard", "Their mouse"], "Access depends on permissions."),
    Q("m", "A new joiner needs email, Teams and Office apps. In Microsoft 365, what must the account have?", "A licence that includes those apps",
      ["A Gmail address linked to it", "An admin role", "A personal Microsoft account linked to the work email address"], "Licences enable services."),
    Q("m", "A user lost their phone with the authenticator app. What is the safe approach?", "Verify identity, reset their MFA methods and help register a new device",
      ["Turn off MFA for their account permanently so it does not happen again", "Give them another user's codes", "Ignore it"], "Restore access securely."),
    Q("h", "A company has 120 Microsoft 365 licences; 112 are assigned and 9 new joiners start Monday. How many more licences are needed?", "1",
      ["9", "8", "0"], "Free = 8; need 9; short by 1.", chk="9 - (120 - 112)"),
    Q("h", "A shared mailbox must let 5 people read and send as the team. What is the best set-up?", "Give those 5 users access to the shared mailbox",
      ["Share one password among all 5", "Forward all mail to personal emails", "Make all 5 global admins"], "Use proper delegated access."),
])
QS["s7"] = ("tsesec", [
    Q("e", "In security awareness training, 'phishing' refers to...", "Fake messages that trick people into giving data or clicking bad links",
      ["A way to speed up a slow internet connection at home", "A backup method", "A printer setting"], "Phishing is social engineering."),
    Q("e", "A caller says they are from the bank and asks for an OTP. What should the user do?", "Never share it; hang up and call the bank's official number",
      ["Share it, since the caller knows their name and account details", "Share half", "Post it online"], "Banks never ask for OTPs."),
    Q("e", "Why install updates and patches?", "They fix security holes and bugs", ["They change the wallpaper", "They slow down the PC on purpose", "They delete files"],
      "Unpatched systems get attacked."),
    Q("e", "BitLocker is used to...", "Encrypt a drive so data is safe if the laptop is lost",
      ["Speed up startup by removing unused programs", "Block websites", "Clean the screen"], "Encryption protects lost devices."),
    Q("m", "A user says their files have strange extensions and a ransom note appeared. What is the first step?", "Disconnect the PC from the network and report it",
      ["Pay the ransom quickly so the files come back before anyone notices", "Restart it many times", "Copy files to a USB"],
      "Isolate first to stop the spread."),
    Q("m", "An email from the 'CEO' asks you to buy gift cards urgently. What should you do?", "Verify through a known phone number and report it",
      ["Buy them fast, since the CEO is busy and asked politely", "Reply asking for more details", "Forward to friends"], "Classic business email scam."),
    Q("m", "A customer asks you to turn off their antivirus so an app installs. What is best?", "Check the app is safe and approved, then follow the process",
      ["Turn it off permanently so this never blocks anything again", "Tell them to delete Windows", "Install another antivirus"], "Never weaken security casually."),
    Q("m", "Where can Indian organisations report cyber security incidents?", "CERT-In", ["SEBI", "FSSAI", "Local police station only"], "CERT-In is the national agency."),
    Q("h", "Which password is strongest?", "A long passphrase like 'mango-river-blue-tiger-42'", ["Password@123", "Rahul1998", "A short word with symbols, like 'R@hul#98!', changed every week"],
      "Length and randomness beat short complex words."),
    Q("h", "During remote support, the customer steps away from the PC. What should you do?", "Pause, not browse their files, and wait or end the session",
      ["Look around their files to find other problems you can fix", "Install extra tools", "Change their wallpaper"], "Respect privacy and consent."),
])
QS["s8"] = ("tsemet", [
    Q("e", "First contact resolution (FCR) means...", "The issue is solved in the first contact with no follow-up",
      ["The first call of the day was answered before 9 AM", "The first ticket was closed", "The first agent logged in"], "FCR saves customers time."),
    Q("e", "In support team reports, AHT stands for...", "Average handle time", ["Automatic help ticket", "Agent holiday tracker", "Advanced hardware test"],
      "Talk, hold and wrap-up time per contact."),
    Q("e", "A ticket backlog is...", "Open tickets waiting to be resolved", ["Closed tickets", "Deleted emails", "Tickets closed last month and kept only for the monthly report"], "A growing backlog is a warning."),
    Q("e", "Which certificate is a common entry point for IT support jobs?", "CompTIA A+", ["CA Foundation", "NEET", "CAT"], "A+ covers support fundamentals."),
    Q("m", "An agent handled 120 contacts and 96 were solved on first contact. What is FCR?", "80%", ["96%", "20%", "75%"], "96 / 120 = 80%.",
      chk="F(96, 120) * 100"),
    Q("m", "Talk time is 6 min, hold 1 min and wrap-up 2 min per call on average. What is AHT?", "9 minutes", ["6 minutes", "8 minutes", "7 minutes"],
      "6 + 1 + 2 = 9.", chk="6 + 1 + 2"),
    Q("m", "Your AHT is low but FCR is also low. What does that suggest?", "Calls may be rushed, so problems come back",
      ["You are the fastest and best agent on the whole team", "Nothing", "SLA is perfect"], "Speed without fixes costs more later."),
    Q("m", "Which belongs in a shift handover note?", "Open critical tickets, their status, next steps and owners",
      ["Your lunch plans and the canteen menu for the next shift", "Customer passwords", "Gossip"], "The next shift should act without calling you."),
    Q("h", "Backlog was 240 tickets. This week 600 came in and 660 were resolved. What is the new backlog?", "180", ["300", "60", "240"],
      "240 + 600 - 660 = 180.", chk="240 + 600 - 660"),
    Q("h", "50 of 400 tickets this month were about the same VPN error. What share is that?", "12.5%", ["5%", "8%", "50.0%"], "50 / 400 = 12.5%.",
      chk="F(50, 400) * 100"),
])
QS["s9"] = ("tseproj", [
    Q("e", "What makes a support project convincing in an interview?", "Tested steps, clear screenshots and plain language",
      ["Many technical terms copied from vendor documentation", "Only a certificate", "A copied article"], "Show you can help real users."),
    Q("m", "Which line about your knowledge base project is strongest?", "Wrote 10 tested fix articles; a friend fixed Wi-Fi alone with one",
      ["Know troubleshooting well", "Interested in IT support", "Made some documents about common IT problems for my friends"], "Specific, tested results are believable."),
    Q("e", "What should screenshots in your projects avoid?", "Passwords, keys and personal data", ["The Start menu", "Error messages", "Desktop icons, the taskbar and the Windows version screen"],
      "Protect sensitive data."),
    Q("m", "How should you explain your ticket simulation?", "Listen, ask, isolate, fix, confirm and document, with SLA numbers",
      ["Read every ticket aloud from the first to the thirtieth", "Talk only about the tool's colours", "Skip the numbers"], "Use the framework."),
    Q("h", "The interviewer asks how your home network guide would change for a 50-person office. What is the best answer?",
      "Add switches, DHCP and DNS servers, Wi-Fi planning and a ticket process",
      ["Nothing; one home router works for any office size", "Buy faster laptops", "Ask staff to use mobile data"], "Show how scale changes the set-up."),
])

TASKS = {
    "s1": ["Install Windows or Linux in a free virtual machine, then list every driver and update you added.",
           "Write a one-page guide to Task Manager, Event Viewer and safe mode for a new support agent."],
    "s2": ["Run ipconfig /all, ping, tracert and nslookup on your PC and explain each line of output in simple words.",
           "Draw your home or hostel network with each device's IP address and the router's DHCP range."],
    "s3": ["Pick 3 problems (slow PC, printer offline, no internet) and write a decision tree for each.",
           "Write an escalation note for a made-up issue with impact, steps tried, results and logs."],
    "s4": ["Record yourself explaining DNS and a password reset to a non-technical friend; note what to improve.",
           "Write chat replies for 3 cases with numbered steps and a check that the fix worked."],
    "s5": ["Log 15 made-up tickets in a sheet with category, priority from impact and urgency, and SLA due time.",
           "Write a knowledge article for 'Wi-Fi connected but no internet' with steps and screenshots."],
    "s6": ["Write a password reset and MFA reset procedure with identity checks.",
           "Make a new joiner IT checklist: accounts, licences, email, shared drives and device set-up."],
    "s7": ["Collect 3 phishing examples (from training sites or your spam folder, with personal details hidden) and mark the warning signs.",
           "Write a first-response checklist for a suspected ransomware infection."],
    "s8": ["Build a support dashboard in a sheet from 50 made-up tickets: FCR, AHT, SLA compliance and backlog.",
           "Write a shift handover note for 6 open tickets, including 2 critical ones."],
}


# ---------------------------------------------------------------- build and check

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


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def add_days(d, n):
    return d + timedelta(days=n)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            got = F(eval(c, {"F": F, "date": date, "add_days": add_days}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                if wn is not None and abs(wn - got) <= tol and same_unit:
                    ok = False
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {float(got)!r} want {x['correct']!r}")
    return bad


def self_check(quiz):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "₹…"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    assert len(QS["s9"][1]) == 5
    longest = 0
    total = 0
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            total += 1
            longest += len(x["correct"]) > max(len(w) for w in x["wrong"])
    assert longest <= 0.4 * total, f"right answer is the longest in {longest}/{total}"
    return longest, total


if __name__ == "__main__":
    quiz = build_quiz()
    lg, tot = self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS, "longest-right", f"{lg}/{tot}")
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
