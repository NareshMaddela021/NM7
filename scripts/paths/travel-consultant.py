#!/usr/bin/env python3
"""Travel Consultant: writes the roadmap and quiz JSON.

python3 scripts/paths/travel-consultant.py            write both files
python3 scripts/paths/travel-consultant.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "travel-consultant"
TITLE = "Travel Consultant"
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
TOUR = web("Ministry of Tourism, Government of India", "https://tourism.gov.in/")
INCRED = web("Incredible India (official tourism site)", "https://www.incredibleindia.gov.in/")
IRCTC = web("IRCTC (Indian Railways ticketing)", "https://www.irctc.co.in/")
PASSPORT = web("Passport Seva (Ministry of External Affairs)", "https://www.passportindia.gov.in/")
MEA = web("Ministry of External Affairs (travel advisories, visas)", "https://www.mea.gov.in/")
EVISA = web("Indian e-Visa (for foreign visitors to India)", "https://indianvisaonline.gov.in/")
IATA = web("IATA training (travel and tourism courses)", "https://www.iata.org/en/training/")
AMADEUS = web("Amadeus (GDS used by travel agencies)", "https://amadeus.com/en")
MOCA = web("Ministry of Civil Aviation (passenger rights and info)", "https://www.civilaviation.gov.in/")

S = []
S.append(step(1, "Travel industry basics", "1-2 weeks",
    [("Core", ["What a travel consultant does", "Types of travel: leisure, business, pilgrimage, MICE, education", "Travel products: air, rail, hotel, visa, insurance, packages",
               "Travel agency, tour operator and OTA", "B2C and B2B travel businesses", "Suppliers: airlines, hotels, DMCs", "How a travel agency earns: commission and markup"]),
     ("Advanced", ["Corporate travel management", "Inbound, outbound and domestic tourism", "Travel trade bodies in India", "Seasons and peak demand in Indian travel",
                   "Travel jobs: ticketing, holidays, visa, corporate desk"])],
    tips(["Pick one travel company and study what it sells, to whom and at what price.", "Learn the busiest seasons: summer holidays, Diwali, Christmas and wedding dates."],
         ["Thinking travel jobs are only about loving to travel; they are sales and detail work.", "Promising prices or seats before checking live availability."],
         ["Explaining the difference between a tour operator and an OTA in one line", "Knowing which destinations sell in which month"]),
    [TOUR, INCRED, IATA, yt("Think School", "ThinkSchool", "Hindi"), yt("TED-Ed", "TEDEd")],
    note="Travel companies hire freshers with good communication, geography sense and attention to detail; IATA or GDS courses help but are not a must."))
S.append(step(2, "Geography, destinations and itineraries", "2-3 weeks",
    [("Core", ["Indian states, capitals and key tourist circuits", "Popular international destinations for Indians", "Time zones and IST (UTC+5:30)", "Climate and best time to visit",
               "Building a day-by-day itinerary", "Travel time and distances", "Matching trips to budget and traveller type"]),
     ("Advanced", ["Pilgrimage and spiritual circuits", "Adventure and hill-station trips: permits and seasons", "Honeymoon and family trip planning",
                   "Writing destination notes for clients", "Reading maps and transfer times"])],
    tips(["Make one-page notes for 20 destinations: best months, how to reach, 3 must-dos, budget range.", "Always add buffer time for transfers and check-in."],
         ["Packing an itinerary so full the client is tired by day two.", "Selling hill stations in the monsoon without warning about landslides and delays."],
         ["A 5-day Kerala plan that flows without back-tracking", "Converting arrival times across time zones correctly"]),
    [INCRED, TOUR, MEA, yt("TED-Ed", "TEDEd"), yt("Khan Academy", "khanacademy")],
    milestone="Travel Sales Trainee"))
S.append(step(3, "Air ticketing basics", "2-3 weeks",
    [("Core", ["Airline and airport codes", "PNR and booking status", "One-way, return and multi-city trips", "Fare types and fare rules", "Baggage allowance basics",
               "Web check-in and boarding passes", "Cancellations, changes and refunds"]),
     ("Advanced", ["GDS basics: Amadeus, Sabre, Travelport", "Connecting flights and minimum connection time", "Infant, child and senior fares", "Group air bookings",
                   "Airline schedule changes and handling them"])],
    tips(["Read the fare rules before booking; the cheapest fare may have no refund.", "Check names exactly as in the passport or ID before you issue."],
         ["Booking tight connections on separate tickets.", "Issuing a ticket with a misspelt name to save time."],
         ["Saving a client money with a smart multi-city route", "Re-booking a client fast after a flight cancellation"]),
    [IATA, AMADEUS, MOCA, yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(4, "Rail, road and hotel bookings", "2 weeks",
    [("Core", ["IRCTC booking basics", "Train classes: 1A, 2A, 3A, SL, CC", "Waitlist, RAC and confirmed status", "Tatkal concept", "Hotel booking: room types and meal plans",
               "Bus and cab bookings", "Booking vouchers and confirmations"]),
     ("Advanced", ["Railway refunds and cancellation basics", "Hotel contracts and allotments", "Hotel rate types: B2B, B2C, net rates", "Transfers and sightseeing bookings",
                   "Checking supplier reliability"])],
    tips(["Tell clients the train status clearly: confirmed, RAC or waitlisted, and what each means.", "Reconfirm hotel bookings 48 hours before arrival."],
         ["Selling a waitlisted ticket as if it is confirmed.", "Booking a hotel on name only, without checking location and reviews."],
         ["Finding a confirmed train option by changing the boarding station", "A hotel voucher with every detail the client needs"]),
    [IRCTC, INCRED, XL, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(5, "Passports, visas and travel documents", "2 weeks",
    [("Core", ["Passport basics and validity", "Visa types: tourist, business, transit, e-visa", "Visa document checklists", "Visa on arrival vs e-visa vs sticker visa",
               "Schengen visa basics", "Travel insurance basics", "Foreign exchange basics for travellers"]),
     ("Advanced", ["Visa appointment and biometrics process", "Cover letters and itineraries for visa files", "Common reasons for visa refusal", "Travel advisories",
                   "Inbound tourists: Indian e-visa basics"])],
    tips(["Always check the embassy or official site for the latest rules; they change.", "Keep a checklist per country and tick every document before submission."],
         ["Telling a client a visa is guaranteed.", "Submitting a file with a passport that expires soon after the trip."],
         ["A clean visa file that gets no queries", "Spotting a passport validity problem before booking"]),
    [PASSPORT, MEA, EVISA, yt("Kevin Stratvert", "KevinStratvert")],
    milestone="Travel Consultant, Ticketing Executive"))
S.append(step(6, "Holiday packages and costing", "2 weeks",
    [("Core", ["Parts of a holiday package", "Costing per person and per couple", "Markup and margin", "Quoting with inclusions and exclusions", "Taxes on the quote as given by the company",
               "Payment schedule and deposits", "Cancellation policy for packages"]),
     ("Advanced", ["Group tour costing", "Twin-sharing, single supplement and child rates", "Currency conversion in costing", "Comparing supplier quotes", "Package templates in Excel"])],
    tips(["Show the client what is included and what is not, in writing.", "Build the costing in Excel so one change updates the whole quote."],
         ["Quoting a final price before supplier rates are confirmed.", "Forgetting transfers, entry fees or tips in the cost."],
         ["A clear quote that wins against a cheaper but vaguer one", "A group costing that stays profitable after changes"]),
    [XL, INCRED, yt("Leila Gharani", "LeilaGharani"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")]))
S.append(step(7, "Travel sales and customer service", "1-2 weeks",
    [("Core", ["Handling enquiries by phone, WhatsApp and email", "Asking the right questions: dates, budget, travellers, interests", "Following up quotes", "Closing the sale",
               "Upselling insurance, upgrades and add-ons", "Handling complaints", "CRM and lead tracking"]),
     ("Advanced", ["Corporate client handling", "Repeat and referral business", "Online reviews", "Handling price comparison with OTAs", "Sales targets and conversion"])],
    tips(["Reply to a new enquiry within an hour; travellers ask many agents at once.", "Send 2 or 3 clear options, not 10."],
         ["Following up only once and giving up.", "Hiding extra charges until the final payment."],
         ["Winning a client who found a cheaper OTA price with better service", "A follow-up message that gets a reply"]),
    [yt("CustomerServiceTraining", "CustomerServiceTraining"), yt("HubSpot", "HubSpot"), yt("BBC Learning English", "bbclearningenglish"), IATA]))
S.append(step(8, "Travel operations, changes and emergencies", "1-2 weeks",
    [("Core", ["Pre-departure checks and documents", "Amendments and cancellations", "Refund tracking", "Flight delays and missed connections", "Lost baggage basics",
               "Client emergencies abroad", "Supplier coordination"]),
     ("Advanced", ["Travel advisories and safety", "Client data privacy", "Supplier payments and reconciliation", "Feedback after the trip", "Escalation matrix in a travel company"])],
    tips(["Send a pre-departure kit: tickets, vouchers, visa copy, insurance and emergency numbers.", "Keep a refund tracker with dates and follow-ups."],
         ["Being unreachable while a client is travelling.", "Sharing passport copies over unsafe channels."],
         ["Getting a stranded client re-booked and a hotel arranged in an hour", "A refund closed on time with proof"]),
    [MEA, MOCA, XL, yt("CustomerServiceTraining", "CustomerServiceTraining")],
    milestone="Senior Travel Consultant"))

PROJECTS = [
    {"id": "s9-7-day-itinerary-and-quote", "title": "7-day itinerary and quote",
     "brief": "A day-by-day 7-day Rajasthan or Kerala trip for a family of four with hotels, transfers, sightseeing, inclusions, exclusions and a per-person quote."},
    {"id": "s9-package-costing-sheet", "title": "Package costing sheet",
     "brief": "An Excel costing sheet for a Dubai or Singapore package: flights, hotel, transfers, tours, markup, given taxes, twin-sharing and child prices."},
    {"id": "s9-visa-checklist-pack", "title": "Visa checklist pack",
     "brief": "Document checklists and a sample cover letter for tourist visas to 3 countries, based only on the official embassy or government pages."},
    {"id": "s9-enquiry-to-booking-tracker", "title": "Enquiry-to-booking tracker",
     "brief": "A Google Sheets CRM for 40 made-up enquiries with source, status, follow-up dates, conversion rate and a weekly summary."},
]
S.append({"n": 9, "title": "Projects", "time": "2 weeks", "milestone": "Travel Consultant (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use real destinations but made-up clients and prices that look realistic.", "Write quotes the way a client would read them on a phone."],
                       ["Copying an OTA itinerary word for word.", "Visa checklists from blogs instead of official pages."],
                       ["A 2-minute video explaining your itinerary choices", "A costing sheet that updates when you change the hotel"]),
          "resources": [XL, INCRED], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Understand the traveller -> Options -> Costs -> Recommend -> Confirm -> Follow up",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Geography and destination quiz", "Itinerary and costing task", "Sales call role-play",
                                            "Situation questions: cancellations and emergencies", "Explaining your own projects"])]),
          "tips": tips(["Be ready to plan a 3-day trip on paper in 10 minutes.", "Practise converting times across time zones and costing per person."],
                       ["Saying you want the job so you can travel for free.", "Guessing visa rules instead of saying you would check the official source."],
                       ["Handling a cancelled-flight role-play calmly", "Showing a quote you built and why it would win"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Plan trips and book tickets, hotels and visas for customers: destinations and itineraries, air and rail bookings, visa files, package costing, sales and handling changes. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every detail checked, every trip remembered.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BHM, BBA, BA, B.Com, tourism) or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in travel sales, ticketing, hotel or airline customer service", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already books trips or runs a travel desk", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Travel Sales Executive, Holiday Consultant, Ticketing Executive, Visa Executive and Corporate Travel Desk roles. OTAs, tour operators, corporate travel companies and airlines hire freshers in many cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Plan day-by-day itineraries that fit budget and season", "Book flights, trains, hotels and transfers correctly",
               "Prepare visa document checklists from official sources", "Cost and quote holiday packages with clear inclusions",
               "Turn enquiries into bookings with good follow-up", "Handle changes, refunds and emergencies calmly"],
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
QS["s1"] = ("tcbasic", [
    Q("e", "What is the main job of a travel consultant?", "Plan trips and book travel that fits each client's needs and budget",
      ["Fly aircraft and manage airport security for passengers", "Run a hotel kitchen and plan its menus", "Issue passports on behalf of the government"],
      "Consultants plan, advise and book."),
    Q("e", "What does MICE stand for in travel?", "Meetings, incentives, conferences and exhibitions",
      ["Money, insurance, cargo and exports", "Mountains, islands, coasts and estates", "Medical, international, cultural and educational travel"],
      "MICE is business events travel."),
    Q("e", "How is a tour operator different from a travel agent?", "A tour operator builds packages; an agent mainly sells them to travellers",
      ["A tour operator only sells train tickets, while an agent sells everything", "There is no difference at all between them", "An agent owns airlines; an operator owns hotels"],
      "Operators assemble products; agents retail them."),
    Q("e", "What is a DMC?", "A destination management company that handles ground services at a destination",
      ["A digital marketing company that runs online ads for airlines and hotels", "A department of the Ministry of Civil Aviation", "A discount card for frequent travellers"],
      "DMCs arrange local hotels, transfers and tours."),
    Q("m", "A client wants a 4-day Goa trip in July on a tight budget. What should you mention?", "It is monsoon season: lower prices, but rain and some water sports closed",
      ["July is the peak beach season, with the most sunshine and calm seas all month", "Goa is closed to tourists every July", "Prices in July are always the highest of the year"],
      "Advise on season trade-offs honestly."),
    Q("m", "A travel agency earns ₹1,800 commission on a ₹24,000 booking. What is the commission rate?", "7.5%",
      ["13.3%", "18%", "6%"], "1,800 / 24,000 = 7.5%.", chk="F(1800, 24000) * 100"),
    Q("m", "A company asks you to manage all its employees' work trips. What kind of travel is this?", "Corporate travel",
      ["Inbound leisure travel", "Pilgrimage travel", "Adventure travel"], "Corporate desks handle business travel."),
    Q("m", "Which is an example of inbound tourism for India?", "A family from Germany touring Rajasthan",
      ["A Delhi family holidaying in Bali", "A Pune student going to Canada", "A Chennai couple visiting Ooty"], "Inbound means foreigners visiting India."),
    Q("h", "A package costs the agency ₹40,000 and is sold for ₹46,000. What is the markup on cost?", "15%",
      ["13%", "6%", "86.9%"], "6,000 / 40,000 = 15%.", chk="F(6000, 40000) * 100"),
    Q("h", "Holiday enquiries usually spike for summer vacations. When should an agency start promoting summer packages to families?",
      "A few months ahead, so families can book while fares and rooms are good",
      ["Only in the last week before schools close, when families finally decide where to go", "In the middle of summer, after schools close", "Never; families only book at the last minute"],
      "Early promotion catches planners and better rates."),
])
QS["s2"] = ("tcgeo", [
    Q("e", "What is Indian Standard Time (IST) compared with UTC?", "UTC + 5:30",
      ["UTC + 4:00", "UTC - 5:30", "UTC + 6:30"], "IST is five and a half hours ahead of UTC."),
    Q("e", "Which state would you suggest for a backwaters houseboat trip?", "Kerala",
      ["Rajasthan", "Punjab", "Madhya Pradesh"], "Alleppey (Alappuzha) and Kumarakom are known for houseboats."),
    Q("e", "The 'Golden Triangle' tour in India usually covers…", "Delhi, Agra and Jaipur",
      ["Mumbai, Pune and Goa", "Chennai, Madurai and Kochi", "Kolkata, Darjeeling and Gangtok"], "It is one of the most sold tourist circuits."),
    Q("e", "What should a good day-by-day itinerary show?", "Each day's travel, stay, activities and timings",
      ["Only the total price of the whole trip", "Only the hotel names for each city", "Only the airline's logo and its flight number"], "Clients want a clear plan for every day."),
    Q("m", "A flight leaves Delhi at 10:00 IST and takes 3 hours 30 minutes to Dubai (UTC+4). What is the local arrival time in Dubai?", "12:00",
      ["13:30", "15:00", "11:30"], "Arrives 13:30 IST; Dubai is 1.5 hours behind IST, so 12:00.", chk="10 + F(35, 10) - F(15, 10)"),
    Q("m", "A couple wants snow in Himachal Pradesh. Which months suit best?", "December to February",
      ["June to August", "April to May", "September to October"], "Snow is most likely in mid-winter."),
    Q("m", "A family of 5 with 2 young kids asks for a 3-city, 4-day trip. What is the best advice?",
      "Suggest fewer cities with more time each, so the kids are not tired",
      ["Add a fourth city to save money", "Add one more city, since the family is already travelling and it saves money", "Skip hotels and travel every night"], "Pace trips to the travellers."),
    Q("m", "Which is the right way to plan a sightseeing day?", "Group nearby places together and allow time for traffic and meals",
      ["List every famous place in the city in one day, whatever the distance between them", "Start at midnight to beat crowds", "Visit places in alphabetical order"], "Avoid back-tracking and allow buffers."),
    Q("h", "A Singapore (UTC+8) flight leaves at 23:30 local time and lands in Chennai at 01:00 IST the next day. How long is the flight?", "4 hours",
      ["1 hour 30 minutes", "2 hours 30 minutes", "5 hours"], "23:30 Singapore = 21:00 IST; to 01:00 IST is 4 hours.", chk="(24 + 1) - (F(235, 10) - F(25, 10))"),
    Q("h", "A road transfer is 270 km and the cab averages 45 km an hour, with a 30-minute lunch stop. How long should the itinerary allow?", "6.5 hours",
      ["6 hours", "5.5 hours", "7 hours"], "270 / 45 = 6 hours + 0.5 hour = 6.5.", chk="F(270, 45) + F(1, 2)"),
])
QS["s3"] = ("tcair", [
    Q("e", "What is a PNR in air ticketing?", "The booking reference that holds the passenger and flight details",
      ["The seat number and gate number printed on the boarding pass at check-in", "The pilot's name on the flight", "The price of the ticket in rupees"], "PNR = passenger name record."),
    Q("e", "What is the IATA code of Bengaluru's Kempegowda International Airport?", "BLR",
      ["BNG", "BGL", "BLG"], "BLR is Bengaluru."),
    Q("e", "Which is IndiGo's airline code?", "6E",
      ["IG", "AI", "SG"], "6E is IndiGo; AI is Air India; SG is SpiceJet."),
    Q("e", "Why must the passenger's name on a ticket match the ID or passport exactly?", "Airlines may deny boarding if the names do not match",
      ["So the ticket price is lower for the passenger", "So the meal is served on time", "It does not matter at all"], "Name mismatches cause boarding problems and change fees."),
    Q("m", "A client books the cheapest fare and later wants a refund. What decides how much they get back?", "The fare rules of that ticket",
      ["What the agent feels is fair", "The client's age", "The weather on the day"], "Fare rules set change and refund terms."),
    Q("m", "What is a GDS such as Amadeus or Sabre used for?", "Searching and booking flights, hotels and cars across many suppliers",
      ["Tracking the agency's staff attendance, leave and monthly sales incentives", "Printing passports for clients", "Managing the airport's runways"], "A GDS connects agents to supplier inventory."),
    Q("m", "Two separate tickets: Delhi-Mumbai lands at 14:00; Mumbai-London departs at 15:15. What is the main risk?",
      "If the first flight is late, the second airline need not help, as the tickets are separate",
      ["None, because 75 minutes is always enough to change flights at any Indian airport", "The second flight will wait for the client", "The client gets a free upgrade"], "Separate tickets carry no protection on missed connections."),
    Q("m", "A one-way fare is ₹5,400 per adult. An infant (under 2, on lap) pays ₹1,500. What is the total for 2 adults and 1 infant?", "₹12,300",
      ["₹10,800", "₹16,200", "₹13,800"], "2 x 5,400 + 1,500 = 12,300.", chk="2 * 5400 + 1500"),
    Q("h", "A ticket cost ₹9,800. The airline cancellation fee is ₹3,500 and the agency charges ₹300 service fee. How much does the client get back?", "₹6,000",
      ["₹6,300", "₹9,500", "₹3,800"], "9,800 - 3,500 - 300 = 6,000.", chk="9800 - 3500 - 300"),
    Q("h", "The airline changes a client's flight time by 5 hours, and the client cannot travel then. What should you do?",
      "Check the airline's schedule-change options: free change or refund, and offer the client the best choice",
      ["Tell the client nothing can be done, since the airline is allowed to change times at any point", "Charge the client a new full fare", "Wait until the day of travel"], "Schedule changes by the airline usually allow free options."),
])
QS["s4"] = ("tcrail", [
    Q("e", "Which train class is AC 3-tier?", "3A",
      ["SL", "CC", "2S"], "3A is AC three-tier; SL is sleeper; CC is AC chair car."),
    Q("e", "What does RAC mean on an Indian Railways ticket?", "Reservation against cancellation: the passenger can board and shares a berth",
      ["Ticket fully confirmed, with a full berth given to the passenger in an AC coach only", "Ticket cancelled by the railways", "Reserved for air-conditioned coaches only"], "RAC passengers travel and may get a full berth if others cancel."),
    Q("e", "What is a Tatkal ticket?", "A ticket booked at short notice, opening a day before the journey, at a higher fare",
      ["A ticket for senior citizens only, sold at a lower fare from a special counter", "A free ticket for railway staff", "A ticket for travel on festival days only"], "Tatkal is for urgent travel."),
    Q("e", "What should a hotel voucher contain?", "Guest name, hotel, dates, room type, meal plan and booking reference",
      ["Only the hotel's name, a photo of the room and the price the client paid for it", "Only the price the agency paid", "The client's bank details"], "The voucher is the client's proof of booking."),
    Q("m", "A client's train ticket shows WL 12. What should you tell them?", "It is waitlisted; it may confirm if others cancel, but it is not confirmed yet",
      ["It is RAC, so they share a berth and are sure to get a full berth later", "It is confirmed in coach 12, so they can board and sit in any berth there", "It is cancelled and refunded"], "Be clear about waitlist status."),
    Q("m", "Room-only rate ₹5,000 a night; breakfast ₹500 per person per night. What is the cost for 2 people for 3 nights with breakfast?", "₹18,000",
      ["₹16,500", "₹15,000", "₹21,000"], "3 x 5,000 + 2 x 3 x 500 = 18,000.", chk="3 * 5000 + 2 * 3 * 500"),
    Q("m", "Why reconfirm a hotel booking 48 hours before arrival?", "To catch any errors or overbooking while there is time to fix them",
      ["Because hotels cancel all unconfirmed bookings by law", "To get a free upgrade every time", "To change the price upward"], "Early checks prevent arrival-day surprises."),
    Q("m", "A hotel gives the agency a net rate of ₹4,200 and the agency sells at ₹5,040. What is the markup on net?", "20%",
      ["16.7%", "84%", "8.4%"], "840 / 4,200 = 20%.", chk="F(840, 4200) * 100"),
    Q("h", "A train leaves at 22:45 and arrives at 07:15 the next morning. How long is the journey?", "8 hours 30 minutes",
      ["9 hours 30 minutes", "8 hours", "15 hours 30 minutes"], "From 22:45 to 07:15 is 8.5 hours.", chk="(24 + F(725, 100)) - F(2275, 100)"),
    Q("h", "A family needs to reach a town with no confirmed trains on their date. What is the best way to help?",
      "Check nearby boarding stations, other trains and dates, or a flight or bus to a nearby hub",
      ["Book waitlisted tickets and promise confirmation", "Tell them travel is impossible", "Book several waitlisted tickets on different trains and promise one of them will confirm"], "Offer real alternatives."),
])
QS["s5"] = ("tcvisa", [
    Q("e", "Where should you check the latest visa rules for a country?", "That country's embassy or official government visa site",
      ["A popular travel blog that a lot of people have read over the last five years", "A friend who travelled once", "Any social media post"], "Rules change; use official sources."),
    Q("e", "What is a Schengen visa?", "One short-stay visa for travel across the countries of the Schengen area",
      ["A visa for the United Kingdom and Ireland only, valid for long stays", "A work permit for Europe", "A visa that never expires"], "One Schengen visa covers member countries for short stays."),
    Q("e", "Where does an Indian citizen apply for a new passport?", "Through the Passport Seva system of the Ministry of External Affairs",
      ["At the nearest bank branch or post office, using a form bought from the counter", "At the airline's office", "At any bank branch"], "Passports are issued through Passport Seva."),
    Q("e", "What does travel insurance usually help with?", "Medical emergencies, trip cancellation and lost baggage, as per the policy",
      ["Guaranteeing that the visa is approved and that the flight leaves on time", "Paying for shopping abroad", "Upgrading the flight to business class"], "Cover depends on the policy terms."),
    Q("m", "Why do you check passport validity before booking an international trip?", "Many countries need the passport valid for some months beyond the travel dates",
      ["Passports expire automatically after one trip abroad and must be renewed each time", "Airlines charge more for new passports", "Old passports cannot be used for domestic flights"], "Short validity can mean denied boarding."),
    Q("m", "A client is touring France for 4 days and Italy for 6 days. Where do they usually apply for the Schengen visa?", "Italy, the main destination with the longest stay",
      ["France, because it is the first country on the plan", "Any Schengen country they like", "The United Kingdom"], "Apply to the main destination; the first entry rule applies if stays are equal."),
    Q("m", "A client asks you to promise their visa will be approved. What do you say?", "Only the embassy decides; you will help prepare a complete and correct file",
      ["Yes, for an extra fee", "Yes, provided they book the full package with your agency and pay in advance", "Visas are never refused"], "Never promise a visa."),
    Q("m", "A client wants to show false hotel bookings in the visa file to look richer. What should you do?", "Refuse; documents must be genuine, and false papers can lead to refusal and bans",
      ["Help quietly, since many people do it and embassies rarely check hotel bookings", "Make the documents yourself", "Ignore it and submit"], "Honesty protects the client and the agency."),
    Q("h", "Visa fee is 90 euros per adult and 45 euros per child. At ₹92 per euro (as given), what is the visa fee in rupees for 2 adults and 2 children?", "₹24,840",
      ["₹16,560", "₹33,120", "₹12,420"], "(2 x 90 + 2 x 45) x 92 = 270 x 92 = 24,840.", chk="(2 * 90 + 2 * 45) * 92"),
    Q("h", "A tourist visa file comes back with a query asking for more proof of funds. What is the best next step?",
      "Tell the client what is asked, collect genuine statements or letters, and submit by the deadline",
      ["Withdraw the application at once", "Send the same papers again with a request to look at them more carefully this time", "Ask the embassy to skip the query"], "Answer queries fully and on time."),
])
QS["s6"] = ("tccost", [
    Q("e", "What are inclusions in a holiday quote?", "The services covered by the price, such as hotel, breakfast and transfers",
      ["Items the client must pay for separately at the destination, such as tips and entry fees", "The agent's personal notes", "Only the flight timings"], "Clear inclusions avoid disputes."),
    Q("e", "What does 'twin sharing' mean in a package price?", "Price per person when two people share one room",
      ["Price for two rooms booked for one person", "A free room for twins", "Price for the whole family"], "Package prices are often quoted per person on twin sharing."),
    Q("e", "What is a single supplement?", "Extra charge for one person using a room alone",
      ["A discount for solo travellers", "A free meal for one person", "A tax on single tickets"], "Room costs are shared in twin rates; solo travellers pay more."),
    Q("e", "Why build package costing in Excel instead of on paper?", "One change updates every total, and errors are easier to catch",
      ["Excel makes the price cheaper", "Clients prefer Excel files", "Paper quotes are illegal"], "Formulas save time and mistakes."),
    Q("m", "Hotel ₹7,200 a night for a room (2 people), 4 nights; transfers ₹6,000 for the car; tours ₹3,500 per person. What is the cost per person on twin sharing?", "₹20,900",
      ["₹41,800", "₹17,900", "₹23,900"], "Room 28,800 / 2 = 14,400; car 6,000 / 2 = 3,000; tours 3,500; total 20,900.", chk="F(7200 * 4, 2) + F(6000, 2) + 3500"),
    Q("m", "Cost per person is ₹30,000 and the agency adds a 12% markup. What is the selling price before taxes?", "₹33,600",
      ["₹33,000", "₹34,200", "₹36,000"], "30,000 x 1.12 = 33,600.", chk="30000 * F(112, 100)"),
    Q("m", "A client asks why your quote is ₹2,000 higher than another agent's. What is the best answer?",
      "Compare line by line: hotel category, meals, transfers and inclusions, and show the difference",
      ["Say the other agent is cheating", "Say the other agent is probably cheating and cut your own price by ₹5,000 at once to match", "Refuse to discuss it"], "Show value with facts."),
    Q("m", "When should a client pay the full package amount?", "As per the written payment schedule, often a deposit first and the balance before travel",
      ["Only after returning from the trip, once the client is sure they liked every part of it", "Whenever they feel like it", "Never; the agency pays"], "Schedules protect both sides."),
    Q("h", "A group of 20 pays ₹25,000 each. Costs are ₹4,40,000 in total. What is the agency's margin on selling price?", "12%",
      ["13.6%", "60,000%", "88%"], "Revenue 5,00,000; profit 60,000; 60,000 / 5,00,000 = 12%.", chk="F(500000 - 440000, 500000) * 100"),
    Q("h", "A Dubai tour costs 450 dirhams per person. At ₹23 per dirham (as given), what is the cost for a family of 4 in rupees?", "₹41,400",
      ["₹10,350", "₹18,000", "₹46,000"], "450 x 4 x 23 = 41,400.", chk="450 * 4 * 23"),
])
QS["s7"] = ("tcsales", [
    Q("e", "What should you ask first in a new holiday enquiry?", "Dates, number of travellers, budget and interests",
      ["Their salary, job title and which rival agency they last booked with", "Which airline they hate the most", "Whether they have travelled with a rival agency"], "These shape every option."),
    Q("e", "Why reply to enquiries quickly?", "Travellers often ask several agents and book with the first good reply",
      ["Fast replies are required by tourism law for every registered agency", "It makes trips cheaper", "Late replies get extra commission"], "Speed wins travel leads."),
    Q("e", "What is a CRM used for in a travel company?", "Tracking leads, quotes, follow-ups and bookings",
      ["Booking train tickets and printing boarding passes for flights", "Printing boarding passes", "Paying staff salaries"], "A CRM keeps every lead visible."),
    Q("e", "How many options are best to send a client at first?", "Two or three clear options",
      ["Ten or more options to show range", "Only one, with no choice", "No options until they pay"], "Too many choices confuse."),
    Q("m", "Out of 160 enquiries last month, 28 booked. What was the conversion rate?", "17.5%",
      ["28%", "16%", "5.7%"], "28 / 160 = 17.5%.", chk="F(28, 160) * 100"),
    Q("m", "A client has not replied 3 days after your quote. What is a good follow-up?", "A short message with one useful update, such as limited rooms, and a question",
      ["Calling 5 times in one hour", "Calling the client five times in one hour so that they know you are serious", "Waiting until they call back"], "Add value in each follow-up."),
    Q("m", "Which upsell fits a family booking a Europe trip?", "Travel insurance that covers medical costs and lost baggage",
      ["A second set of flights they did not ask for, in case the first one is delayed", "A second visa for the same country", "Extra flights they did not ask for"], "Upsell what protects or improves the trip."),
    Q("m", "A client complains the hotel room did not match the photos. What should you do first?", "Listen, get details and photos, and talk to the hotel for a fix or room change",
      ["Tell them that photos are only for show and they should take it up with the hotel themselves", "Tell them to deal with the hotel", "Offer a full refund at once"], "Act fast while the client is still there."),
    Q("h", "An agent averages 40 enquiries a week, converts 20% and earns ₹3,000 margin per booking. What is the weekly margin?", "₹24,000",
      ["₹12,000", "₹1,20,000", "₹8,000"], "40 x 20% = 8 bookings x 3,000 = 24,000.", chk="40 * F(20, 100) * 3000"),
    Q("h", "A corporate client wants the lowest fares but also needs flexible changes. What should you suggest?",
      "A travel policy with fare classes that allow changes, plus booking early to keep costs down",
      ["Always the cheapest non-refundable fare, and charge the client again each time plans change", "Only business class", "Booking on the day of travel"], "Balance cost and flexibility."),
])
QS["s8"] = ("tcops", [
    Q("e", "What goes into a pre-departure kit for a client?", "Tickets, vouchers, visa copy, insurance and emergency contacts",
      ["Only the final bill and the agency's brochure for their next trip", "Only a city map", "The agency's brochure"], "Everything the client needs in one place."),
    Q("e", "A client's flight is cancelled. What is your first step?", "Check rebooking or refund options with the airline and inform the client",
      ["Wait for the client to call you, since the airline will have informed them already", "Close the file", "Book a new ticket without asking"], "Act fast and keep the client informed."),
    Q("e", "Why keep a refund tracker?", "To follow each refund until the client receives it",
      ["To delay refunds as long as possible so the agency keeps the cash longer", "To delay refunds as long as possible", "Because airlines require spreadsheets"], "Refunds get lost without tracking."),
    Q("e", "Where should Indian travellers check official advisories about safety abroad?", "The Ministry of External Affairs and the Indian embassy for that country",
      ["Comments under travel videos and posts by people who visited recently", "A hotel's booking page", "The airline's meal menu"], "Use official sources."),
    Q("m", "A client's bag did not arrive at the destination. What should they do first?", "Report it at the airline's baggage desk before leaving the airport and keep the report reference",
      ["Leave the airport and email the airline after the trip, once they are home", "Buy a new bag and forget it", "Call the hotel to complain"], "The airport report is the start of any claim."),
    Q("m", "A client stranded abroad has lost their passport. What should you help them do?", "Report it to local police and contact the Indian embassy or consulate for an emergency travel document",
      ["Wait until the visa expires and then ask the airline to let them board without a passport", "Buy a passport online", "Wait until the visa expires"], "The embassy issues emergency documents."),
    Q("m", "A client emails passport scans. How should you store them?", "In a secure company system with limited access, deleted when no longer needed",
      ["On your personal phone, so you can reply to the client quickly when they call", "In a public shared folder", "Printed and pinned on the office board"], "Protect client documents."),
    Q("m", "A supplier hotel keeps failing to honour bookings. What should the agency do?", "Record each case, raise it with the hotel, and move bookings to more reliable hotels",
      ["Keep booking it because it is cheap, and tell clients to complain to the hotel directly", "Blame the clients", "Stop selling that city"], "Use records to manage suppliers."),
    Q("h", "Refunds due last month: 24. Paid within 14 days: 18. What share was paid on time?", "75%",
      ["18%", "25%", "80%"], "18 / 24 = 75%.", chk="F(18, 24) * 100"),
    Q("h", "A delayed flight means the client will miss the first night at a hotel. What should you do?",
      "Inform the hotel so the room is not released as a no-show, and check if the night can be moved",
      ["Do nothing, because hotels always keep rooms for guests who are late", "Cancel the whole hotel booking", "Tell the client to find another hotel"], "Protect the booking and the client's money."),
])
QS["s9"] = ("tcproj", [
    Q("e", "What makes an itinerary project convincing?", "Realistic timings, clear costs and reasons for each choice",
      ["Many beautiful photos of the destination and a list of every attraction in it", "A copied OTA itinerary", "A list of places with no days"], "Show planning skill."),
    Q("m", "Which line about your costing project is strongest?", "Built a Dubai package costing sheet with twin, single and child prices that update with one change",
      ["Made a detailed travel costing project in Excel as part of my tourism coursework", "Know Excel and travel", "Interested in tourism"], "Specific details make it believable."),
    Q("e", "Where should your visa checklist project get its rules?", "Official embassy and government pages, with links",
      ["A popular travel blog that lists visa rules for many countries", "A friend's experience", "Guesswork"], "Visa rules must come from official sources."),
    Q("m", "How should you present your itinerary in an interview?", "Traveller needs -> options -> costs -> recommendation -> confirmation -> follow-up",
      ["Read every line of the itinerary aloud so nothing is missed", "Only show the total price", "Talk only about places you visited"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your Google Sheets CRM would work for a 30-agent team. What is the best answer?",
      "Move to a CRM tool with lead assignment, reminders and reports, keeping the same stages and fields",
      ["Share one sheet with all 30 agents and ask each to colour their own rows", "Say big teams do not need CRMs", "Use WhatsApp only"], "Show you know how tools scale."),
])

TASKS = {
    "s1": ["Pick 3 travel companies (an OTA, a tour operator, a corporate travel company) and write what each sells, to whom and how it earns.",
           "Make a 12-month calendar of Indian travel seasons: school holidays, festivals, weddings and monsoon, with destinations that sell each month."],
    "s2": ["Write one-page notes for 10 destinations (5 India, 5 abroad): best months, how to reach, 3 things to do, budget range.",
           "Plan a 5-day Golden Triangle itinerary with timings, distances and buffers, and convert flight times for one international add-on."],
    "s3": ["Compare 3 fare options for one domestic route on airline websites: price, baggage, change and refund rules; write which you would book for a business traveller and why.",
           "List 20 Indian and international airport codes and 6 Indian airline codes from memory, then check them."],
    "s4": ["Plan a train journey between two cities with 3 options (class, timing, fare) and explain confirmed, RAC and waitlist to a made-up client.",
           "Write a hotel voucher and a reconfirmation email for a made-up 3-night booking."],
    "s5": ["Using only official sites, make a visa document checklist for tourist visas to 2 countries.",
           "Write a sample visa cover letter for a made-up family trip, with an itinerary and list of attached documents."],
    "s6": ["Build a package costing sheet in Excel for a 5-night trip with hotel, transfers, tours, markup and given taxes, showing twin, single and child prices.",
           "Write a client-friendly quote with inclusions, exclusions, payment schedule and cancellation policy."],
    "s7": ["Role-play 3 enquiry calls (honeymoon, family, corporate) with a friend and write the follow-up message for each.",
           "Set up a simple lead tracker with 20 made-up enquiries, follow-up dates and a conversion summary."],
    "s8": ["Make a pre-departure checklist and an emergency contact card for a made-up international trip.",
           "Write how you would handle 3 cases: cancelled flight, lost baggage and a hotel that has no room on arrival."],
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
