#!/usr/bin/env python3
"""Hotel Front Office Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/hotel-front-office-executive.py            write both files
python3 scripts/paths/hotel-front-office-executive.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "hotel-front-office-executive"
TITLE = "Hotel Front Office Executive"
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



# ---------------------------------------------------------------- roadmap

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
OPERA = web("Oracle Hospitality: hotel property management (OPERA)", "https://www.oracle.com/hospitality/hotel-property-management/")
TOUR = web("Ministry of Tourism, Government of India", "https://tourism.gov.in/")
NCHM = web("NCHMCT (National Council for Hotel Management)", "https://nchm.gov.in/")
SWAYAM = web("SWAYAM free courses (search: hospitality, tourism)", "https://swayam.gov.in/")
FRRO = web("Bureau of Immigration: Form C for hotels (foreign guests)", "https://indianfrro.gov.in/frro/FormC")
FSSAI = web("FSSAI (food safety in hotels)", "https://www.fssai.gov.in/")

S = []
S.append(step(1, "Hospitality and front office basics", "1-2 weeks",
    [("Core", ["What a front office executive does", "Hotel departments and how they connect", "Front office sections: reception, reservations, bell desk, concierge",
               "Types of hotels: business, resort, budget, heritage", "Room types and bed types", "Grooming and body language", "Telephone etiquette at the front desk"]),
     ("Advanced", ["Hotel star classification in India", "Hotel chains and brands in India", "Meal plans: EP, CP, MAP, AP", "Front office shifts and handover log",
                   "Hospitality words every new joiner hears"])],
    tips(["Walk through a hotel lobby and note every touchpoint from the gate to the room.", "Learn room types, rates and meal plans of one real hotel by heart."],
         ["Treating the front desk as a data-entry counter; it is the face of the hotel.", "Using slang or first names with guests who have not asked for it."],
         ["Greeting a returning guest by name before they say it", "A handover log the next shift can act on without a call"]),
    [TOUR, NCHM, SWAYAM, yt("CustomerServiceTraining", "CustomerServiceTraining"), yt("Spoken English Guru", "SpokenEnglishGuru", "Hindi")],
    note="BHM and hotel management diplomas help, but hotels also hire any graduate with good English, grooming and a calm manner."))
S.append(step(2, "Reservations and room inventory", "2 weeks",
    [("Core", ["Reservation sources: direct, phone, website, OTA, travel agent", "Room rates: rack, BAR, corporate, package", "Guaranteed and non-guaranteed bookings",
               "Cancellation and no-show policies", "Group and corporate bookings", "Booking confirmation and vouchers", "Room availability and inventory control"]),
     ("Advanced", ["OTAs and commission", "Channel manager basics", "Overbooking and walking a guest", "Rate parity", "Waitlists and allotments"])],
    tips(["Repeat dates, room type, rate and meal plan back to the caller before you confirm.", "Check the OTA extranet and the PMS match every morning."],
         ["Confirming a room that the channel manager has not updated.", "Quoting a rate without saying whether taxes and breakfast are included."],
         ["Turning a price enquiry into a confirmed direct booking", "Catching a double booking before the guest arrives"]),
    [OPERA, web("Booking.com Partner Hub (how OTAs work for hotels)", "https://partner.booking.com/"), XL, yt("Kevin Stratvert", "KevinStratvert")],
    milestone="Front Office Trainee, Reservations Assistant"))
S.append(step(3, "Property management system (PMS) skills", "2 weeks",
    [("Core", ["What a PMS does", "Guest profiles and history", "Creating and modifying reservations", "Room rack and room status in the PMS", "Guest folio basics",
               "Posting charges to a room", "Common Indian PMS names: OPERA, IDS, eZee"]),
     ("Advanced", ["Routing charges between folios", "Rate codes and packages in the PMS", "Profiles for companies and travel agents", "PMS reports", "Data privacy in guest records"])],
    tips(["Practise on a free trial or demo of a cloud PMS and make 20 test bookings.", "Fill guest profiles fully; good data makes the next stay easy."],
         ["Creating a new profile every visit instead of searching first.", "Sharing PMS logins between shifts."],
         ["Finding a past guest's preferences in seconds", "Splitting a company bill correctly with routing"]),
    [OPERA, XL, yt("Leila Gharani", "LeilaGharani"), yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(4, "Check-in, check-out and the guest cycle", "2 weeks",
    [("Core", ["Guest cycle: pre-arrival, arrival, stay, departure", "Pre-arrival checks and room blocking", "Check-in steps and ID verification", "Registration card",
               "Key cards and key control", "Check-out steps and settling the bill", "Early check-in and late check-out"]),
     ("Advanced", ["Foreign guest registration (Form C) basics", "VIP and repeat guest arrivals", "Express and online check-in", "Room change and upgrade handling",
                   "Walk-in guests"])],
    tips(["Pre-assign rooms for the next day's arrivals the night before.", "Check every ID against the person standing in front of you."],
         ["Telling a guest their room number out loud in a busy lobby.", "Handing a key before the registration card is signed."],
         ["A 3-minute check-in for a guest with a pre-filled card", "Turning a late check-out request into paid extra hours"]),
    [FRRO, OPERA, TOUR, yt("CustomerServiceTraining", "CustomerServiceTraining")]))
S.append(step(5, "Billing, cashiering and payments", "2 weeks",
    [("Core", ["Guest folio and invoice", "Advance and deposit handling", "Card pre-authorisation", "UPI, card and cash payments", "Bill to company (BTC)",
               "Taxes on the invoice as given by the hotel", "Shift cash closing and float"]),
     ("Advanced", ["City ledger and credit accounts", "Refunds and corrections", "Foreign currency payments: basics", "Paid-outs and allowances", "Avoiding payment fraud at the desk"])],
    tips(["Show the folio to the guest before they leave and explain every line.", "Count the float at the start and end of every shift with a witness."],
         ["Correcting a posted charge without a reason and approval.", "Accepting a card without matching the name to the guest."],
         ["A cash drawer that tallies to the rupee every shift", "Settling a group bill split four ways without errors"]),
    [web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), web("NPCI: UPI", "https://www.npci.org.in/"), XL, yt("Tally Education", "TallySolutions")],
    milestone="Front Office Associate, Guest Service Associate"))
S.append(step(6, "Guest service and complaint handling", "1-2 weeks",
    [("Core", ["First impressions and greeting", "Listening and empathy", "Complaint handling with the LEARN steps", "Upselling rooms and services", "Concierge requests",
               "Handling guest requests through the shift", "Writing polite emails and messages"]),
     ("Advanced", ["Service recovery", "Handling difficult and drunk guests", "Online reviews and replies", "Guest loyalty programmes", "Serving guests with special needs"])],
    tips(["Own the problem: tell the guest what you will do and by when.", "Log every complaint so the pattern reaches the manager."],
         ["Arguing about who is at fault in front of the guest.", "Offering a free night without your manager's approval."],
         ["Turning a noisy-room complaint into a 5-star review", "Upselling a suite with a clear benefit, not pressure"]),
    [yt("CustomerServiceTraining", "CustomerServiceTraining"), yt("CallCentreHelper", "CallCentreHelper"), yt("Spoken English Guru", "SpokenEnglishGuru", "Hindi"), SWAYAM]))
S.append(step(7, "Night audit, reports and revenue basics", "2 weeks",
    [("Core", ["What the night audit does", "Occupancy percentage", "ADR (average daily rate)", "RevPAR", "Arrival, departure and in-house reports", "No-show and cancellation reports",
               "Daily revenue report"]),
     ("Advanced", ["Forecasting occupancy", "Revenue management basics", "Market segments", "Reading OTA performance", "Closing the business day in the PMS"])],
    tips(["Check that every occupied room has its room charge before closing the day.", "Know today's occupancy and ADR when the GM asks."],
         ["Rolling the date with open folios or unposted charges.", "Comparing ADR across months without looking at occupancy."],
         ["Spotting a sleeper or skipper during the night audit", "A daily report the GM reads in one minute"]),
    [OPERA, XL, yt("Leila Gharani", "LeilaGharani"), yt("MyOnlineTrainingHub", "MyOnlineTrainingHub")]))
S.append(step(8, "Safety, security and teamwork", "1-2 weeks",
    [("Core", ["Room status codes with housekeeping", "Coordinating with housekeeping, F&B and maintenance", "Lost and found", "Key and guest privacy rules", "Fire safety and evacuation",
               "Handling emergencies and medical calls", "Wake-up calls and messages"]),
     ("Advanced", ["Security of cash and documents", "Handling unwanted visitors", "Incident reports", "Training new front desk staff", "Leading a front desk shift"])],
    tips(["Never confirm whether a guest is staying with you to an unknown caller; take a message instead.", "Learn the fire exits and assembly point of your hotel on day one."],
         ["Giving a duplicate key without checking ID.", "Selling a room before housekeeping marks it clean and inspected."],
         ["Calm, clear action during a fire drill", "A lost-and-found log that returns a guest's ring"]),
    [web("National Disaster Management Authority", "https://ndma.gov.in/"), FSSAI, TOUR, yt("CustomerServiceTraining", "CustomerServiceTraining")],
    milestone="Front Office Executive, Shift Leader"))

PROJECTS = [
    {"id": "s9-front-desk-sop-and-checklist", "title": "Front desk SOP and checklists",
     "brief": "Write SOPs for check-in, check-out, room change and lost and found for a made-up 60-room business hotel in Pune, with a one-page checklist for each."},
    {"id": "s9-reservation-tracker", "title": "Reservation and room tracker",
     "brief": "A Google Sheets tracker for 30 rooms over 14 days: bookings by source, room status, no-shows and a colour-coded availability chart."},
    {"id": "s9-daily-revenue-report", "title": "Daily revenue report",
     "brief": "From made-up data for one month, build a report with occupancy, ADR, RevPAR, revenue by source and a 3-line summary for the GM."},
    {"id": "s9-guest-service-scripts", "title": "Guest service scripts and role-plays",
     "brief": "Write phone and desk scripts for 6 situations (booking enquiry, overbooking, complaint, late check-out, upsell, VIP arrival) and record 2 role-plays."},
]
S.append({"n": 9, "title": "Projects", "time": "2 weeks", "milestone": "Front Office Executive (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up guests, rooms and rupee rates; never real guest data.", "Keep SOPs short enough to read at the desk."],
                       ["Copying a hotel SOP from the internet without changes.", "Reports with numbers but no summary."],
                       ["A 2-minute video walking through your tracker", "A recorded role-play that shows calm complaint handling"]),
          "resources": [XL, OPERA], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Greet -> Listen -> Understand -> Act -> Confirm -> Follow up",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Grooming and communication check", "Front desk role-play", "Reservation and PMS questions",
                                            "Situation questions: complaints and overbooking", "Explaining your own projects"])]),
          "tips": tips(["Practise a 60-second self-introduction in English, standing, with eye contact.", "Prepare 3 stories of helping a customer, using the framework."],
                       ["Saying 'I love travelling' as the reason you want a hotel job.", "Arriving for the interview without formal grooming."],
                       ["Handling an angry-guest role-play calmly", "Explaining occupancy, ADR and RevPAR with numbers"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Welcome guests and run the front desk of a hotel: reservations and OTAs, PMS skills, check-in and check-out, billing, guest service, night audit and safety. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every guest leaves happier than they arrived.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "BHM or hotel management diploma, or any graduate with good English", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in a hotel, restaurant, airline or customer service job", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works at a front desk or runs a shift", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Guest Service Associate, Reservations Executive, Front Office Trainee and Guest Relations Executive roles. Hotel chains, resorts, hospitals and corporate offices with front desks hire freshers in many cities, and an industrial training stint counts.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Take and manage bookings from every source, including OTAs", "Use a PMS for reservations, folios and room status",
               "Check guests in and out quickly and correctly", "Handle payments, deposits and company bills",
               "Turn complaints into good reviews", "Run a night audit and report occupancy, ADR and RevPAR"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, chk=None, code="")
# chk: a Python expression that must equal the number in the correct option, or ("sql", setup, query) whose rows must equal it.

LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)



QS = {}
QS["s1"] = ("hfobasic", [
    Q("e", "Which hotel department is usually the first point of contact for an arriving guest?", "Front office",
      ["Housekeeping", "Engineering", "Accounts"], "The front office receives and registers guests."),
    Q("e", "A booking says 'CP' meal plan. What does the guest get with the room?", "Breakfast",
      ["Breakfast and dinner", "All three meals", "No meals at all"], "CP (Continental Plan) is room with breakfast; EP is room only."),
    Q("e", "Which of these is the bell desk's main job?", "Carrying luggage and escorting guests to rooms",
      ["Preparing the night audit report", "Cleaning rooms after check-out", "Taking phone reservations"], "The bell desk handles luggage and guest movement."),
    Q("e", "A caller asks for the reservations team. What is the best way to answer the phone?", "Greet, give the hotel and your name, and offer help",
      ["Say 'Hello?' and wait for them to speak", "Ask them to call back during office hours", "Put them on hold before saying anything"],
      "A clear greeting with the hotel name sets the tone."),
    Q("m", "A guest booked MAP. Which meals are included?", "Breakfast and one main meal (lunch or dinner)",
      ["Only breakfast, nothing else", "Breakfast, lunch and dinner", "Only dinner, no breakfast"], "MAP (Modified American Plan) = breakfast + one main meal; AP = all meals."),
    Q("m", "At 11 PM you hand over to the night shift. What should the handover log contain?",
      "Pending arrivals, open requests, issues and who owns each",
      ["Only the cash total of your shift", "A list of guests you liked", "The duty roster for next month"], "The next shift should act without calling you."),
    Q("m", "A guest asks for a 'twin' room. What do they want?", "A room with two separate single beds",
      ["A room with one king-size bed", "Two rooms next to each other", "A room for two nights only"], "Twin = two single beds; double = one big bed."),
    Q("m", "Which departments does the front desk speak with most often during a shift?", "Housekeeping, F&B and maintenance",
      ["Legal, payroll and marketing", "Only the general manager", "Purchase and the company auditor"], "Room status, food orders and repairs all pass through the desk."),
    Q("h", "A guest arrives at 6 AM for a booking that starts today; check-in time is 2 PM and the hotel is full. What is the best response?",
      "Offer to store luggage, a lounge or breakfast, and call when a room is ready",
      ["Tell them politely that check-in is only at 2 PM and ask them to come back then", "Give them any dirty vacant room", "Cancel the booking and refund"], "Look after the guest while you wait for a clean room."),
    Q("h", "A 40-room hotel has 12 deluxe, 20 standard and the rest suites. How many suites does it have?", "8 suites",
      ["12 suites", "20 suites", "28 suites"], "40 - 12 - 20 = 8.", chk="40 - 12 - 20"),
])
QS["s2"] = ("hforesv", [
    Q("e", "What is a guaranteed reservation?", "A booking secured by payment or card, so the room is held even for a late arrival",
      ["A booking the guest may cancel any time for free", "A booking made only by a travel agent", "A booking held only until 6 PM on the arrival day, then released if the guest is late"],
      "Guaranteed bookings are secured by a deposit, card or company guarantee."),
    Q("e", "What is a 'no-show'?", "A guest with a booking who neither arrives nor cancels",
      ["A guest who checks out early", "A walk-in guest without a booking", "A room that is out of order"], "No-shows may be charged as per the policy."),
    Q("e", "What is an OTA?", "An online travel agency such as MakeMyTrip or Booking.com",
      ["A hotel's own front desk team", "A government tourism office", "A type of room key card"], "OTAs sell hotel rooms online for a commission."),
    Q("e", "What does a channel manager do?", "Keeps rates and room availability in sync across OTAs and the hotel website",
      ["Manages the in-room TV channels and the movie packages that are offered to guests", "Hires staff for the front office", "Cleans rooms between bookings"], "It updates every channel when a room is sold."),
    Q("m", "An OTA charges 18% commission on a booking of ₹6,500. How much does the hotel receive?", "₹5,330",
      ["₹1,170", "₹6,320", "₹5,500"], "Commission = 6,500 x 18% = 1,170; 6,500 - 1,170 = 5,330.", chk="6500 - F(18, 100) * 6500"),
    Q("m", "Before confirming a phone booking, what should you repeat back to the caller?", "Dates, room type, rate, meal plan, taxes and cancellation policy",
      ["Only the guest's name and phone number", "Only the guest's name, phone number and the total amount, rounded off", "The hotel's history and awards"], "Read-back avoids disputes at check-in."),
    Q("m", "Why does a hotel try to keep rate parity across channels?", "So the same room is not cheaper on one channel, which protects trust and contracts",
      ["So every room type costs exactly the same", "So that OTA bookings are exempt from taxes and the hotel saves on the commission costs", "So staff need not quote any rates"], "Parity keeps channels and guests fair."),
    Q("m", "The hotel is overbooked by one room tonight. What does 'walking' a guest mean?",
      "Moving them to a similar nearby hotel at your cost, with transport, and an apology",
      ["Asking the guest to wait in the lobby until some room frees up, however late that is", "Cancelling the booking with no notice", "Giving them a room that is out of order"],
      "Walking means arranging and paying for a comparable room elsewhere."),
    Q("h", "A hotel has 80 rooms. 76 are booked tonight and past data shows a 5% no-show rate. About how many no-shows can it expect?", "3.8, so about 4 rooms",
      ["5 rooms", "8 rooms", "0.4 rooms"], "76 x 5% = 3.8.", chk="76 * F(5, 100)"),
    Q("h", "A group books 15 rooms for 3 nights at ₹4,200 per room per night (taxes extra). What is the room revenue before taxes?", "₹1,89,000",
      ["₹63,000", "₹12,600", "₹2,10,000"], "15 x 3 x 4,200 = 1,89,000.", chk="15 * 3 * 4200"),
])
QS["s3"] = ("hfopms", [
    Q("e", "What is a PMS in a hotel?", "Software that runs reservations, room status, guest folios and reports",
      ["The hotel's printed menu and service list", "A payment machine at the desk that accepts cards, UPI and wallet payments from guests", "The parking management system only"],
      "The property management system is the core front office software."),
    Q("e", "What is a guest folio?", "The running account of a guest's charges and payments during the stay",
      ["The guest's passport copy", "A booking request that arrives from an OTA with the guest's dates and room type", "The list of rooms on each floor"], "Every charge and payment posts to the folio."),
    Q("e", "Before creating a new guest profile in the PMS, what should you do?", "Search for an existing profile to avoid duplicates",
      ["Delete old profiles with the same name", "Ask the guest to fill a paper form instead", "Create two profiles to be safe"], "One profile per guest keeps history and preferences together."),
    Q("e", "Which of these is a PMS used by hotels in India?", "OPERA",
      ["Tally Prime", "AutoCAD", "Photoshop"], "OPERA, IDS and eZee are common hotel PMS names."),
    Q("m", "A company pays for room and breakfast, and the guest pays for the minibar. How should you set this up in the PMS?",
      "Route room and breakfast to the company folio and extras to the guest folio",
      ["Post everything to the guest and fix it at check-out", "Make two separate bookings for the same room", "Post everything to the company folio and ask the company to recover extras from the guest"],
      "Routing sends each charge to the right folio automatically."),
    Q("m", "Which detail in a guest profile helps you most on the next visit?", "Preferences such as a high floor, a pillow type or a newspaper",
      ["The colour of their car last time", "Which staff member served them and how much they tipped on the last visit", "Their political views"], "Recorded preferences let you personalise the stay."),
    Q("m", "A colleague asks to use your PMS login to finish a booking. What should you do?", "Refuse politely; each person must use their own login",
      ["Share it just for this booking", "Write it on a sticky note at the desk", "Change it to a simple common password"], "Logins create an audit trail of who did what."),
    Q("m", "A guest's minibar charge of ₹450 was posted to the wrong room. What is the right fix?",
      "Move or reverse it with a reason in the PMS and post it to the correct room",
      ["Delete it without telling anyone", "Leave it on the wrong room and adjust both bills by hand when the guests check out", "Ask the guest to pay cash instead"], "Corrections must be traceable."),
    Q("h", "A guest folio shows room ₹3,500, dinner ₹1,200, laundry ₹300 and an advance of ₹2,000 already paid. What balance is due, before any taxes?", "₹3,000",
      ["₹5,000", "₹7,000", "₹2,700"], "3,500 + 1,200 + 300 - 2,000 = 3,000.", chk="3500 + 1200 + 300 - 2000"),
    Q("h", "Guest records in the PMS hold phone numbers, IDs and card details. Which practice protects them best?",
      "Give each person only the access their job needs and never export data to personal devices",
      ["Let every staff member see full card numbers", "Print all profiles weekly as a backup", "Let every staff member see all guest details, so that anyone at the desk can help any guest quickly"], "Least access protects guest privacy."),
])
QS["s4"] = ("hfocheck", [
    Q("e", "Which is the right order of the guest cycle?", "Pre-arrival, arrival, stay, departure",
      ["Arrival, departure, pre-arrival, stay", "Stay, arrival, departure, pre-arrival", "Departure, stay, arrival, pre-arrival"], "Service starts before the guest arrives."),
    Q("e", "What does a guest sign at check-in?", "The registration card with stay details and hotel terms",
      ["The hotel's staff attendance register", "The housekeeping checklist", "A purchase order for room supplies"], "The registration card is the guest's record of the stay."),
    Q("e", "Why does the front desk check a photo ID at check-in?", "To confirm the guest's identity and keep the record hotels must keep",
      ["To find out the guest's salary", "To decide which room rate and discount to quote based on the city they come from", "To share the ID with the travel agent"], "ID checks are part of safe, lawful registration."),
    Q("e", "When telling a guest their room number in a busy lobby, what is best?", "Write it on the key card holder and do not say it aloud",
      ["Announce it loudly so the bellboy hears", "Write it on a board in the lobby", "Tell the guests standing behind them"], "This protects guest safety and privacy."),
    Q("m", "A foreign national checks in. What extra step does an Indian hotel follow?",
      "Record passport and visa details and report the stay online to immigration (Form C)",
      ["Ask for an Aadhaar card instead of a passport", "Ask for a local guarantor and keep the passport at the desk until the guest checks out", "Refuse the booking without a local guarantor"],
      "Hotels report foreign guests' stays to immigration through Form C."),
    Q("m", "Check-out time is 12 noon. A guest asks to stay till 4 PM and the room is not needed. What should you do?",
      "Offer late check-out, free or at the hotel's set charge, and update the PMS",
      ["Refuse because the rule says 12 noon", "Agree verbally without telling housekeeping", "Refuse, because the check-out time is fixed for every guest and no exceptions are allowed"],
      "Flexibility with a clear charge and system update keeps guests and teams happy."),
    Q("m", "A guest booked a standard room and the hotel has free deluxe rooms. When is an upgrade a good idea?",
      "For a VIP, a loyal guest or service recovery, within the hotel's policy",
      ["For anyone who asks politely at check-in", "Never, even when the deluxe rooms are empty", "Only when the guest agrees to pay the full rack rate of the deluxe room for every night"],
      "Free upgrades are a tool, used by policy."),
    Q("m", "Which task belongs to pre-arrival?", "Blocking rooms and noting special requests for tomorrow's arrivals",
      ["Settling the guest's bill", "Collecting the room key", "Posting the guest's dinner charge"], "Pre-arrival work makes check-in fast."),
    Q("h", "A guest at check-in says the name on the booking is spelt differently from the ID. What should you do?",
      "Check the booking source and other details, fix the spelling and note it, or call the booker if unsure",
      ["Refuse check-in straight away", "Ignore it and give the room", "Refuse check-in until the guest asks the booker to cancel and re-make the booking with the exact spelling on the ID"], "Small mismatches need checks, not panic."),
    Q("h", "Check-in is at 2 PM and check-out at 12 noon. A guest checks in Monday 2 PM and checks out Thursday 12 noon. How many room nights are charged?", "3",
      ["4", "2", "3.5"], "Monday, Tuesday and Wednesday nights = 3.", chk="3"),
])
QS["s5"] = ("hfobill", [
    Q("e", "What is a card pre-authorisation at check-in?", "Blocking an amount on the guest's card to cover the stay, charged only at settlement",
      ["Charging the full stay amount to the card at check-in and refunding any balance after check-out", "Asking the bank for the guest's address", "Checking the card's colour and design"],
      "A pre-auth holds funds; the final charge is made at check-out."),
    Q("e", "What does 'bill to company' (BTC) mean?", "The company pays the bill later as agreed, so the guest does not pay at check-out",
      ["The guest pays at check-out and later claims the amount back from their company as expenses", "The hotel bills its own staff for meals", "The bill is sent to the travel agent's bank"],
      "BTC needs a confirmed letter or agreement from the company."),
    Q("e", "At the end of your shift, what must the cash drawer match?", "The float plus the cash payments posted in the PMS",
      ["The total room revenue for the day", "The number of guests in-house", "The previous day's closing balance"], "Cash in hand should tally with system postings."),
    Q("e", "Which payment is easiest for a guest to verify instantly on their phone?", "A UPI payment",
      ["A cheque", "A demand draft", "A bank transfer next week"], "UPI payments show a reference number at once."),
    Q("m", "A bill is ₹8,000 before tax and the hotel's applicable GST rate given on the bill is 5%. What is the total?", "₹8,400",
      ["₹8,050", "₹8,500", "₹8,960"], "8,000 x 5% = 400; total 8,400.", chk="8000 * F(105, 100)"),
    Q("m", "A guest disputes a ₹600 laundry charge they say they never used. What should you do first?",
      "Check the laundry slip and records politely, then correct it with approval if it is wrong",
      ["Insist they pay because it is in the system", "Remove it at once because the guest is always right, and note it as a complaint for the manager", "Ask them to talk to housekeeping themselves"],
      "Check facts, then correct with a trail."),
    Q("m", "What is the city ledger?", "Accounts of companies and agents who settle bills after the guest leaves",
      ["A list of all hotels in the city", "The cash book of the front desk", "A register of city tax payments"], "It holds credit balances owed to the hotel."),
    Q("m", "A guest pays ₹1,000 too much by mistake. What is the right step?",
      "Record a refund or credit with a receipt and approval, and give the money back",
      ["Keep it as a tip for the shift", "Add it to the cash drawer quietly", "Keep it in the drawer as an advance and adjust it against their next stay at the hotel, if any"], "Every rupee must be accounted for."),
    Q("h", "A group bill of ₹14,800 is split equally among 4 friends. One friend already paid a ₹2,000 advance for the group, which comes off the bill first. How much does each friend pay now?", "₹3,200",
      ["₹3,700", "₹3,000", "₹2,700"], "14,800 - 2,000 = 12,800; 12,800 / 4 = 3,200.", chk="F(14800 - 2000, 4)"),
    Q("h", "Your float is ₹5,000. Cash payments posted today total ₹23,500 and a paid-out of ₹1,200 was made for a guest's taxi. How much cash should be in the drawer?", "₹27,300",
      ["₹28,500", "₹29,700", "₹22,300"], "5,000 + 23,500 - 1,200 = 27,300.", chk="5000 + 23500 - 1200"),
])
QS["s6"] = ("hfoserv", [
    Q("e", "In the LEARN method for complaints, what does the 'L' stand for?", "Listen",
      ["Leave", "Lower the price", "Look at the bill"], "Listen, Empathise, Apologise, React, Notify."),
    Q("e", "What is upselling at the front desk?", "Offering a better room or extra service that adds real value for the guest",
      ["Raising the price after the guest has agreed", "Selling the same room twice", "Pushing guests to pay in cash"], "Good upselling helps both guest and hotel."),
    Q("e", "A guest asks for a good local restaurant. Which team in a large hotel usually handles this?", "Concierge",
      ["Night auditor", "Laundry", "Purchase"], "The concierge helps with local information and bookings."),
    Q("e", "A guest is upset and raising their voice at the desk. What should you do first?", "Stay calm, listen fully and move them to a quieter spot if possible",
      ["Raise your voice to match theirs", "Call security at once", "Walk away until they calm down"], "Calm listening lowers the temperature."),
    Q("m", "A guest complains the AC is not cooling at 11 PM. What is the best response?",
      "Apologise, send maintenance at once, and offer a room change if it cannot be fixed fast",
      ["Tell them the maintenance team starts at 9 AM and log a ticket so it is fixed first thing in the morning", "Give them a table fan and close the case", "Say the AC works fine for other guests"], "Fix it fast or move the guest."),
    Q("m", "A guest posts a 2-star review about a slow check-in. How should the hotel reply?",
      "Thank them, apologise for the wait, say what has changed, and invite them back",
      ["Explain in detail that the hotel was very busy that day and the delay was not the staff's fault", "Ask them to delete the review", "Ignore it because it is only one review"], "Public replies are read by future guests."),
    Q("m", "Which upsell line is best for a couple celebrating an anniversary?",
      "Our sea-view room has a balcony and costs ₹1,500 more a night; shall I arrange it?",
      ["Everyone upgrades, you should too", "The standard room is very small and bad", "You must take the suite for anniversaries"], "Give a clear benefit and price, then let them choose."),
    Q("m", "What is service recovery?", "Fixing a service failure and doing a little extra so the guest leaves satisfied",
      ["Collecting unpaid bills from guests", "Recovering unpaid amounts from guests who left the hotel without settling their bills fully", "Repairing broken furniture"], "Good recovery can create loyal guests."),
    Q("h", "Last month the front desk logged 120 complaints: 54 about Wi-Fi, 30 about noise, 24 about check-in delay and 12 others. What share were about Wi-Fi?", "45%",
      ["54%", "40%", "25%"], "54 / 120 = 45%.", chk="F(54, 120) * 100"),
    Q("h", "A guest who uses a wheelchair has booked a standard room on the 4th floor. What should you do before arrival?",
      "Call to confirm needs and assign an accessible room near the lift, with the team briefed",
      ["Wait until they arrive, then look for any free ground-floor room and move them if one is clean", "Cancel the booking as the room is not suitable", "Put them on the top floor for quiet"], "Plan access needs before arrival."),
])
QS["s7"] = ("hfoaudit", [
    Q("e", "What is occupancy percentage?", "Rooms sold divided by rooms available, times 100",
      ["Guests in the hotel divided by staff on duty", "Revenue divided by number of guests", "Rooms cleaned divided by rooms dirty"], "It shows how full the hotel is."),
    Q("e", "What does ADR stand for?", "Average daily rate",
      ["Annual daily revenue", "Average departure report", "Advance deposit received"], "ADR = room revenue / rooms sold."),
    Q("e", "What is RevPAR?", "Room revenue per available room",
      ["Revenue per arriving resident", "Reservations per average room", "Refunds per paid reservation"], "RevPAR = room revenue / rooms available."),
    Q("e", "Which report lists guests expected to check in today?", "Arrival report",
      ["Departure report", "Night audit summary", "Lost and found register"], "Arrivals help plan rooms and staff."),
    Q("m", "A 120-room hotel sold 96 rooms last night. What was the occupancy?", "80%",
      ["96%", "75%", "24%"], "96 / 120 = 80%.", chk="F(96, 120) * 100"),
    Q("m", "Room revenue was ₹4,32,000 from 96 rooms sold. What is the ADR?", "₹4,500",
      ["₹3,600", "₹4,320", "₹5,000"], "4,32,000 / 96 = 4,500.", chk="F(432000, 96)"),
    Q("m", "The same hotel has 120 rooms and room revenue of ₹4,32,000. What is the RevPAR?", "₹3,600",
      ["₹4,500", "₹4,320", "₹1,200"], "4,32,000 / 120 = 3,600 (also ADR 4,500 x 80% occupancy).", chk="F(432000, 120)"),
    Q("m", "What does the night auditor do before rolling the business date?", "Posts room charges, checks open folios and balances the day's revenue",
      ["Cleans the lobby and sets breakfast", "Calls every guest to wish good night", "Deletes the day's no-show bookings so that the occupancy figures look better in reports"], "The audit closes the day accurately."),
    Q("h", "Hotel A: ADR ₹6,000 and occupancy 60%. Hotel B: ADR ₹5,000 and occupancy 75%. Which has the higher RevPAR, and what is it?", "Hotel B, ₹3,750",
      ["Hotel A, ₹3,600", "Hotel B, ₹3,600", "Both equal at ₹3,750"], "A = 6,000 x 60% = 3,600; B = 5,000 x 75% = 3,750.", chk="5000 * F(75, 100)"),
    Q("h", "During the night audit the PMS shows room 305 occupied, but housekeeping reports it vacant with no luggage and the bill is unpaid. What is this most likely?",
      "A skipper: the guest left without paying",
      ["A sleeper: a room shown vacant that is occupied", "A normal early check-out", "A room under maintenance"], "A skipper leaves without settling; follow the hotel's process."),
])
QS["s8"] = ("hfosafe", [
    Q("e", "In room status codes, what does 'VC' mean?", "Vacant clean",
      ["Very comfortable", "Visitor checked", "Vacant closed"], "VC rooms are ready to sell after inspection."),
    Q("e", "What does 'OOO' (out of order) mean for a room?", "It cannot be sold, for example due to major repairs",
      ["It is occupied by an important guest", "It is ready and inspected for sale", "It is booked by an OTA"], "OOO rooms are taken out of inventory."),
    Q("e", "An unknown caller asks if Mr Sharma is staying at the hotel. What should you say?", "Offer to take a message without confirming whether he is staying",
      ["Confirm and give his room number", "Give his mobile number", "Say yes and transfer straight to his room"], "Guest privacy and safety come first."),
    Q("e", "A guest's ring is found in a room after check-out. What should happen?", "Log it in the lost and found register and keep it safe until claimed",
      ["The finder keeps it", "Throw it away after a day", "Give it to anyone who asks about it"], "Logged items can be returned safely."),
    Q("m", "A guest says they lost their key card and asks for a new one. What should you do?", "Check ID against the room registration, then issue a new key and cancel the old one",
      ["Give a new key to anyone who knows the room number", "Ask them to wait for housekeeping to open the door", "Ask them the room number and name, then make a new key straight away so they are not kept waiting"],
      "Key control prevents room break-ins."),
    Q("m", "The fire alarm goes off. What is the front desk's role?", "Follow the fire plan: print the in-house list, guide guests to exits and the assembly point",
      ["Stay at the desk, keep the lobby calm and keep checking in new arrivals until told to stop by the manager", "Wait at the desk until the alarm stops", "Use the lift to reach upper floors fast"], "The in-house list helps account for everyone."),
    Q("m", "A guest calls the desk at 2 AM saying they feel very unwell. What should you do?", "Stay calm, alert the duty manager and call the hotel doctor or an ambulance",
      ["Tell them to wait till morning", "Give them tablets from the desk", "Give them common tablets from the first-aid box and check on them again in an hour"], "Get trained help fast; do not give medicines."),
    Q("m", "A room shows 'VD' in the PMS and a walk-in guest wants it now. What should you do?", "Ask housekeeping to clean and inspect it first, and offer the guest a short wait",
      ["Give the room as it is", "Mark it VC yourself in the PMS and sell it, then ask housekeeping to clean it while the guest waits", "Turn the guest away"], "Never sell a vacant dirty room."),
    Q("h", "A hotel has 150 rooms, 6 OOO and 2 OOS. OOO rooms are removed from inventory; OOS rooms are not. How many rooms are available to sell?", "144",
      ["142", "150", "148"], "150 - 6 = 144 (OOS rooms stay in inventory).", chk="150 - 6"),
    Q("h", "A visitor insists on going to a guest's room and says he is a relative. The guest has not left any note. What should you do?",
      "Call the guest's room, ask if they will meet the visitor, and follow their answer",
      ["Give the visitor the room number", "Send him up with a spare key", "Let him wait near the lift and send him up when the guest comes down, since he says he is family"], "The guest decides who visits."),
])
QS["s9"] = ("hfoproj", [
    Q("e", "What makes a front office SOP project convincing?", "Clear steps, a checklist and timings that a new joiner could follow",
      ["A long essay on hotel history", "Photos of a hotel lobby only", "An SOP copied from a website"], "Show something usable at a real desk."),
    Q("m", "Which line about your revenue report project is strongest?", "Built a monthly report for a 60-room hotel showing occupancy, ADR and RevPAR by source",
      ["Did a detailed hotel revenue project in college as part of my final-year hotel management coursework", "Know about revenue in hotels", "Interested in front office work"], "Specific details make it believable."),
    Q("e", "What data should your reservation tracker use?", "Made-up but realistic bookings, with a note saying so",
      ["Real guests' names from a hotel you trained at", "A friend's hotel booking list", "No data, just empty columns"], "Never share real guest data."),
    Q("m", "How should you present your guest service role-play in an interview?", "Greet -> listen -> understand -> act -> confirm -> follow up",
      ["Read the script aloud quickly", "Show only the final page", "Talk only about your grooming"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your 30-room tracker would work for a 300-room hotel. What is the best answer?",
      "Explain that a PMS and channel manager would replace it, and your tracker logic shows you understand the flow",
      ["Say the same sheet would work at any size because Google Sheets can hold many thousands of rows of data easily", "Say big hotels do not need trackers", "Say you have not thought about it"], "Show you know how tools change with scale."),
])

TASKS = {
    "s1": ["Visit or video-call a hotel front desk (or watch a hotel tour video) and list every guest touchpoint from the gate to the room, with who handles each.",
           "Write and record a 60-second self-introduction and a phone greeting for a made-up hotel; listen back and improve tone and clarity."],
    "s2": ["Make a rate card for a made-up 40-room hotel in Jaipur with 3 room types, EP/CP/MAP rates and a cancellation policy.",
           "Role-play 3 booking calls with a friend (corporate, family holiday, group of 10) and write the confirmation email for each."],
    "s3": ["Sign up for a free demo or trial of a cloud hotel PMS (or use a spreadsheet mock-up) and create 10 bookings, 2 room changes and one routed company bill.",
           "Design a guest profile form with the fields you would keep and the ones you would avoid for privacy, with a reason for each."],
    "s4": ["Write a check-in and check-out checklist with timings for a business hotel, including steps for a foreign guest.",
           "Role-play an early arrival, a late check-out request and a name mismatch at check-in; note what you said."],
    "s5": ["Build a guest folio in Excel with room, food, laundry, advance and taxes at a given rate, and a split bill for 3 guests.",
           "Make a shift cash-closing sheet with float, cash, card and UPI totals, paid-outs and a difference column."],
    "s6": ["Write replies to 3 made-up online reviews (5-star, 3-star, 1-star) for a hotel.",
           "Role-play 3 complaints (noisy room, wrong bill, late room) using the LEARN steps and record what you would do differently."],
    "s7": ["From 30 days of made-up data for a 50-room hotel, calculate daily occupancy, ADR and RevPAR in Excel and chart them.",
           "Write a one-page night audit checklist and a 3-line daily summary for the GM from your data."],
    "s8": ["Make a room status board for 20 rooms with VC, VD, OC, OOO and OOS codes and write how each one changes during a day.",
           "Write a short emergency plan for a front desk: fire, medical call and a lost child, with who to call and what to do first."],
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


def workday(d, n):
    """Like Excel WORKDAY without holidays: n weekdays after date d."""
    while n:
        d += timedelta(days=1)
        n -= d.weekday() < 5
    return d


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def fmt(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            if isinstance(c, tuple) and c[0] == "sql":
                db = sqlite3.connect(":memory:")
                db.executescript(c[1])
                got = ", ".join(" ".join(fmt(v) for v in r) for r in db.execute(c[2]).fetchall())
                ok = got == x["correct"] and got not in x["wrong"]
            else:
                got = F(eval(c, {"F": F, "date": date, "timedelta": timedelta, "workday": workday}))  # noqa: S307 - our own constant expressions
                want, dp = first_num(x["correct"])
                tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
                ok = want is not None and abs(got - want) <= tol
                for w in x["wrong"]:
                    wn, _ = first_num(w)
                    same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                    if wn is not None and wn == want and same_unit:
                        ok = False
                got = float(got)
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {got!r} want {x['correct']!r}")
    return bad


def self_check(quiz):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "\u20b9\u2026"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    assert len(QS["s9"][1]) == 5
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]


if __name__ == "__main__":
    quiz = build_quiz()
    self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
