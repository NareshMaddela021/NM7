#!/usr/bin/env python3
"""Logistics Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/logistics-executive.py            write both files
python3 scripts/paths/logistics-executive.py --verify   also check every number question by computing it
"""

import json
import re
import sys
from fractions import Fraction as F
from pathlib import Path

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


def projects_step(projects, time, milestone, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


def project(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression (exact fractions via F) that must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk)


ROLE = "logistics-executive"
TITLE = "Logistics Executive"
SHIFT = 0

# ---------------------------------------------------------------- roadmap

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
RUTGERS = web("Supply Chain Management Specialization (Rutgers, Coursera, free to audit)", "https://www.coursera.org/specializations/supply-chain-management")
MITX = web("MITx MicroMasters in Supply Chain Management (edX, free to audit)", "https://www.edx.org/masters/micromasters/mitx-supply-chain-management")
EWB = web("E-way bill system (GST)", "https://ewaybillgst.gov.in/")
GSTT = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")
ICC = web("ICC: Incoterms rules", "https://iccwbo.org/business-solutions/incoterms-rules/")
LSC = web("Logistics Sector Skill Council (LSC)", "https://lsc-india.com/")
NPTEL = web("NPTEL: free courses from IITs (search logistics and supply chain)", "https://nptel.ac.in/")
ULIP = web("ULIP: Unified Logistics Interface Platform", "https://goulip.in/")
PBI = web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")
SAPL = web("SAP Learning (free courses)", "https://learning.sap.com/")

S = []
S.append(step(1, "Logistics basics", "2 weeks",
    [("Core", ["What logistics is", "Inbound, outbound and reverse logistics", "Logistics vs supply chain", "Who does what: shipper, carrier, consignee",
               "Lead time and transit time", "Service vs cost trade-off", "Logistics in FMCG, pharma, auto and e-commerce"]),
     ("Advanced", ["3PL and 4PL", "Logistics cost as a share of sales", "National Logistics Policy and PM Gati Shakti (awareness)", "Incoterms 2020 basics for domestic teams",
                   "Logistics risk: delays, damage, theft"])],
    tips(["Follow one order from the plant to the customer and note every hand-off.", "Learn the daily words: LR, POD, TAT, FTL, PTL, e-way bill, detention."],
         ["Thinking logistics is only booking trucks.", "Ignoring the customer's delivery window."],
         ["Explaining one shipment's full cost in rupees", "Knowing who carries risk at each hand-off"]),
    [RUTGERS, NPTEL, LSC, yt("NPTEL", "nptelhrd")],
    note="Logistics Executives plan, book and track the movement of goods so that the right stock reaches the right place on time and at a fair cost."))
S.append(step(2, "Transport modes and vehicles", "2 weeks",
    [("Core", ["Road, rail, air, sea and coastal", "FTL and PTL loads", "Common truck sizes: LCV, 14 ft, 19 ft, 32 ft", "Open body vs container trucks",
               "Payload and volume limits", "Courier and express cargo", "Choosing a mode: cost, time, risk"]),
     ("Advanced", ["Rail freight and container trains", "Multimodal moves", "Cold chain and reefer trucks", "Hazardous goods handling basics",
                   "Over-dimensional cargo"])],
    tips(["Match the truck to both weight and volume; light bulky goods fill space before weight.", "Keep a sheet of vehicle sizes and payloads you use often."],
         ["Booking a big truck for a small load to 'be safe'.", "Sending fragile goods in an open body truck without cover."],
         ["Picking rail for a long, steady lane to cut cost", "Planning a cold chain move without breaks in temperature"]),
    [RUTGERS, web("Indian Railways freight (FOIS)", "https://www.fois.indianrail.gov.in/"), LSC, NPTEL]))
S.append(step(3, "Shipping documents: invoice, e-way bill, LR and POD", "2 weeks",
    [("Core", ["Tax invoice and delivery challan", "GSTIN, HSN and place of supply on an invoice", "CGST plus SGST vs IGST", "E-way bill: Part A and Part B",
               "Lorry receipt (LR) or consignment note", "Proof of delivery (POD)", "Packing list"]),
     ("Advanced", ["E-way bill extension and vehicle change", "E-invoice and IRN (awareness)", "Stock transfer documents between branches", "Insurance and claims papers",
                   "Document checks before a truck leaves"])],
    tips(["Check invoice, e-way bill and LR match on quantity, value and vehicle number before dispatch.", "File PODs the same day; billing and claims depend on them."],
         ["Letting a truck leave with a wrong vehicle number on the e-way bill.", "Losing signed PODs in WhatsApp chats."],
         ["Fixing a document mismatch before the truck is stopped", "Getting clean PODs within 48 hours of delivery"]),
    [EWB, GSTT, web("CBIC: GST information", "https://www.cbic.gov.in/"), yt("NPTEL", "nptelhrd")],
    milestone="Logistics Coordinator"))
S.append(step(4, "Freight costing and carrier management", "3 weeks",
    [("Core", ["Rate per trip, per kg and per km", "Freight cost per unit", "Actual, volumetric and chargeable weight", "Fuel surcharge", "Loading, unloading and detention charges",
               "Transporter rate cards", "Comparing quotes from transporters"]),
     ("Advanced", ["FTL vs PTL break-even", "Freight audit before payment", "Lane-wise contracts and tenders", "Transporter scorecards", "Negotiating rates with data"])],
    tips(["Always compare transporters on cost per kg or per unit, not trip cost alone.", "Audit every freight bill against the agreed rate card."],
         ["Paying detention without checking who caused the delay.", "Choosing a transporter only because the rate is lowest."],
         ["Finding the load size where FTL becomes cheaper than PTL", "Cutting freight cost without hurting on-time delivery"]),
    [RUTGERS, XL, MITX, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(5, "Dispatch planning, routing and tracking", "2 weeks",
    [("Core", ["Daily dispatch plan", "Load planning and truck fill", "Route planning", "Milk runs", "Vehicle tracking with GPS", "Delay alerts to customers",
               "Delivery appointments and time windows"]),
     ("Advanced", ["Transport management systems (TMS)", "FASTag and toll costs", "Consolidating loads across customers", "Night driving and driver safety rules",
                   "Handling breakdowns and accidents"])],
    tips(["Plan dispatch the evening before; confirm vehicles by morning.", "Tell the customer about a delay before they call you."],
         ["Planning routes without checking city entry timings for trucks.", "Overloading trucks to save one trip."],
         ["Combining small orders into one milk run", "Keeping a backup transporter for peak days"]),
    [ULIP, web("FASTag (NPCI NETC)", "https://www.npci.org.in/what-we-do/netc-fastag/product-overview"), MITX, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(6, "Warehouse and inventory basics for logistics", "2 weeks",
    [("Core", ["Inbound receiving and GRN", "Putaway and storage", "Picking and packing", "Dispatch staging", "FIFO and FEFO", "Stock transfer between warehouses",
               "Cycle counts"]),
     ("Advanced", ["Cross-docking", "Warehouse management systems (WMS)", "Dock scheduling", "Packaging to cut damage", "Pallets and unitised loads"])],
    tips(["Coordinate truck arrival times with the warehouse dock plan.", "Use FEFO for goods with expiry dates."],
         ["Booking trucks before the goods are packed and invoiced.", "Shipping near-expiry stock to a far-off customer."],
         ["Cutting truck waiting time at the dock", "Using cross-docking to skip storage"]),
    [RUTGERS, SAPL, LSC, NPTEL]))
S.append(step(7, "E-commerce, courier, last mile and returns", "2 weeks",
    [("Core", ["Courier and express partners", "Last-mile delivery", "Cash on delivery (COD) and remittance", "NDR: non-delivery reports", "RTO: return to origin",
               "Reverse pickup", "Pincode serviceability"]),
     ("Advanced", ["Hub and spoke networks", "Same-day and next-day delivery", "Dark stores and quick commerce", "Returns grading and refurbishing",
                   "Customer delivery experience"])],
    tips(["Track RTO rate by pincode and courier; fix the worst first.", "Reconcile COD remittance from couriers every week."],
         ["Leaving NDR cases untouched for days.", "Ignoring returns until stock is lost in the system."],
         ["Cutting RTO by calling customers before dispatch", "Choosing the courier per pincode on data"]),
    [RUTGERS, ULIP, MITX, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(8, "Excel, ERP and logistics KPIs", "3 weeks",
    [("Core", ["Excel: SUMIFS, XLOOKUP, pivot tables", "Dispatch and freight trackers", "ERP basics: sales order, delivery, invoice", "On-time delivery (OTD)",
               "Freight cost per kg and as % of sales", "Damage and short delivery %", "Truck fill rate"]),
     ("Advanced", ["SAP SD and MM delivery flow (awareness)", "Power BI dashboards for transport", "Carbon emissions from transport", "Monthly MIS for managers",
                   "Certifications: LSC courses and supply chain certificates"])],
    tips(["Build one tracker everyone updates, instead of five private sheets.", "Report KPIs with targets and the top reasons for misses."],
         ["Reporting on-time delivery without saying how it is measured.", "Cutting freight cost while damages quietly rise."],
         ["A weekly KPI page that takes 10 minutes to update", "Turning delay reasons into fixes with owners"]),
    [XL, PBI, SAPL, yt("Leila Gharani", "LeilaGharani"), yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")],
    milestone="Logistics Executive, Transport Executive"))

PROJECTS = [
    project("Freight rate comparison for 3 lanes",
            "Make up quotes from 4 transporters for 3 lanes (say Hyderabad-Chennai, Pune-Ahmedabad, Delhi-Lucknow), compare cost per kg, transit time and past on-time %, and pick one per lane with reasons."),
    project("Weekly dispatch plan for a distributor",
            "For 40 made-up orders across 8 cities, group orders into trucks by weight and volume, plan routes and dispatch days, and show truck fill % and cost per kg."),
    project("Shipping document checklist and sample set",
            "Prepare a made-up tax invoice, e-way bill details, LR and POD for one shipment, plus a one-page checklist of what must match before dispatch."),
    project("Logistics KPI dashboard",
            "From 3 months of made-up shipment data, build an Excel or Power BI dashboard with OTD %, freight per kg, damage % and RTO % by transporter, with a one-page summary."),
]
S.append(projects_step(PROJECTS, "3-4 weeks", "Logistics Executive (entry level)",
    tips(["Use made-up but realistic data: Indian cities, truck sizes, rupee rates.", "End each project with a decision and its cost or service effect."],
         ["Real customer names, invoices or rates from an employer.", "Sheets with numbers but no conclusion."],
         ["A short video walking through your dispatch plan", "A what-if: diesel price up 10%, what happens to cost per kg?"]),
    [XL, PBI]))
S.append(interview_step("Situation -> Data -> Options -> Cost and time -> Decision -> Follow-up",
    ["Logistics basics round", "Freight calculation questions", "Documents and e-way bill scenarios", "Transporter and delay scenarios", "Excel test",
     "Explaining your own projects"],
    tips(["Practise cost per kg, chargeable weight and break-even maths until it is quick.", "Answer delay scenarios with who you inform, what you do, and how you prevent repeats."],
         ["Guessing rules you are not sure of; say how you would check.", "Blaming the transporter without data."],
         ["Showing a tracker or dashboard you built", "Giving a clear order of steps when a truck breaks down"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Plan, book and track shipments: transport modes, e-way bill and shipping papers, freight costing, dispatch planning, courier and returns, Excel and logistics KPIs. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "On time, in full, at the right cost.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate: B.Com, BBA, B.Sc, engineering or a logistics diploma", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in dispatch, stores, courier or transport", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already plans transport or handles shipments at work", "time": "1-2 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: start as Logistics Coordinator, Dispatch Executive, Transport Executive or Operations Trainee at a 3PL, courier, e-commerce, FMCG or manufacturing company; learn the documents and freight maths well and you grow fast.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Pick the right mode and vehicle for a load", "Check invoice, e-way bill, LR and POD before and after dispatch",
               "Calculate freight per kg, chargeable weight and break-even loads", "Plan daily dispatch and routes and track every truck",
               "Handle courier deliveries, NDR, RTO and returns", "Report OTD, freight cost and damage KPIs in Excel or Power BI"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("lgbase", [
    Q("e", "Moving finished goods from your warehouse to customers is called...", "Outbound logistics",
      ["Inbound logistics", "Reverse logistics", "Production planning"], "Inbound is from suppliers; reverse is returns."),
    Q("e", "In a shipment, the consignee is...", "The party that receives the goods",
      ["The party that sends and invoices the goods", "The truck driver on the trip", "The insurer of the cargo"], "The consignor sends; the consignee receives."),
    Q("e", "What does a 3PL company do?", "Runs logistics work such as transport or warehousing for other firms",
      ["Makes the products it ships out under its own brand name", "Only sells trucks to transporters", "Collects GST for the government"], "Third-party logistics providers are outside partners."),
    Q("e", "Transit time means...", "The time goods spend on the way from pickup to delivery",
      ["The time to print an invoice", "The time a customer takes to pay after the goods arrive", "The time goods sit in storage"], "Lead time can include order processing too; transit is the journey."),
    Q("m", "A customer wants delivery tomorrow, but the cheapest option takes 4 days. What should a logistics executive do first?",
      "Check how urgent it is and the cost of faster options, then agree with sales",
      ["Book the cheapest option without telling anyone", "Refuse the order because it costs more", "Send it by air without checking the cost"],
      "Service and cost are a trade-off; agree it with the people who own the customer."),
    Q("m", "Returns from customers moving back to the seller are part of...", "Reverse logistics",
      ["Inbound logistics", "Cross-docking", "Line haul"], "Reverse logistics covers returns, repairs and recycling."),
    Q("m", "Logistics cost is ₹45 lakh in a year on sales of ₹9 crore. What is logistics cost as % of sales?", "5%",
      ["0.5%", "2%", "20%"], "45 lakh / 900 lakh = 5%.", chk="F(45, 900) * 100"),
    Q("m", "Which pair of risks does a logistics executive deal with most often?", "Delays and damage in transit",
      ["Interest rates and inflation", "Software bugs and hacking", "Exam results and admissions"], "Most daily work is about time and condition of goods."),
    Q("h", "A plant in Pune ships to 300 dealers. Each dealer orders small loads every day, and freight cost is rising. What is the best first idea?",
      "Fix delivery days per region so orders can be combined into fuller trucks",
      ["Ask dealers to stop ordering for a month until costs settle down", "Send every order by air to save time", "Raise prices without changing the plan"],
      "Combining orders on fixed days raises truck fill and cuts cost per kg."),
    Q("h", "Under Incoterms 2020, the seller sells on DAP (Delivered at Place) terms. What does the seller usually NOT pay?",
      "Import duties and taxes at the destination",
      ["Main freight to the named place", "Loading at the seller's site", "Export clearance formalities in the seller's country"],
      "Under DAP the buyer clears imports and pays duties; under DDP the seller would."),
])
QS["s2"] = ("lgmode", [
    Q("e", "FTL in road transport stands for...", "Full truck load", ["Fast transport lane", "Freight tax levy", "First trip load"],
      "One shipper's goods fill or book the whole truck."),
    Q("e", "Which mode is usually fastest for long distances but also the most costly per kg?", "Air", ["Coastal shipping", "Rail", "Road"],
      "Air is for urgent, high-value or light goods."),
    Q("e", "PTL (part truck load) is best when...", "Your load is too small to fill a truck on its own",
      ["You need a whole truck every day", "Goods must never be touched", "You are moving liquid in bulk"], "PTL shares space and cost with other shippers."),
    Q("e", "Vaccines and ice cream travel in...", "Reefer (refrigerated) vehicles", ["Open body trucks", "Tipper trucks", "Flatbed trailers"],
      "They need controlled temperatures all the way."),
    Q("m", "A 9-tonne truck carries 7.2 tonnes. What is its weight utilisation?", "80%", ["72%", "90%", "125%"],
      "7.2 / 9 = 80%.", chk="F(72, 90) * 100"),
    Q("m", "You ship foam pillows that weigh little but fill a truck quickly. Which limit hits first?", "Volume (space in the truck)",
      ["Weight (payload)", "Toll limit", "Driver hours"], "Light bulky goods 'cube out' before they 'weigh out'."),
    Q("m", "A steady 1,500 km lane carries the same heavy goods every week. Which mode is worth comparing with road?", "Rail freight",
      ["Air freight", "Bike courier", "Hand delivery"], "Rail is often cheaper for long, steady, heavy flows."),
    Q("m", "A truck averages 400 km a day. How many days for a 1,200 km trip?", "3 days", ["4 days", "2 days", "30 days"],
      "1,200 / 400 = 3.", chk="F(1200, 400)"),
    Q("h", "Glass bottles must go from Delhi to Guwahati in the monsoon. Which plan fits best?",
      "Closed container truck, good packing and transit insurance",
      ["Open truck with the cheapest rate and a tarpaulin if it rains", "Loose loading to save packing", "No insurance since roads are fine"],
      "Fragile goods in rain need cover, packing and insurance."),
    Q("h", "Which shipment needs special labels, trained handling and papers for dangerous goods?", "Drums of a flammable solvent",
      ["Cartons of notebooks", "Bales of cotton cloth", "Boxes of plastic toys"], "Flammable liquids are hazardous cargo."),
])
QS["s3"] = ("lgdoc", [
    Q("e", "Which document carries the vehicle number in the e-way bill?", "Part B", ["Part A", "The packing list", "The POD"],
      "Part A has invoice details; Part B has transport and vehicle details."),
    Q("e", "What is a POD?", "Proof of delivery signed or stamped by the receiver",
      ["Price of diesel on the trip day, used for the fuel surcharge", "Packing order for dispatch", "Payment on demand from the bank"], "It proves the goods reached the customer."),
    Q("e", "A lorry receipt (LR) is issued by...", "The transporter who accepts the goods", ["The customer who receives them", "The GST officer", "The bank"],
      "The LR or consignment note is the carrier's receipt."),
    Q("e", "Which number identifies the type of goods on a GST invoice?", "HSN code", ["IFSC code", "PIN code", "PAN"],
      "HSN classifies goods for GST."),
    Q("m", "Goods go from a seller in Telangana to a buyer in Karnataka. Which GST appears on the invoice?", "IGST",
      ["CGST plus SGST", "Only CGST", "No GST at all"], "Inter-state supply attracts IGST."),
    Q("m", "Goods move from Hyderabad to Warangal, both in Telangana, on a regular sale. Which taxes apply?", "CGST plus SGST",
      ["IGST only", "Customs duty", "Only SGST"], "Intra-state supply is split into central and state GST."),
    Q("m", "Branch stock transfer from Mumbai to the company's own depot in Pune, with no sale. Which document usually goes with the goods?",
      "Delivery challan, plus an e-way bill where needed", ["A tax invoice raised on the depot as if it were a customer", "A shipping bill", "A bill of entry"],
      "No sale means a challan; the e-way bill may still be required for the movement."),
    Q("m", "The invoice says 400 cartons and the LR says 380. What should you do before the truck leaves?",
      "Recount, find the gap and correct the papers or the load", ["Let it go and fix the difference later through a credit note", "Change the invoice to 380 without checking",
                                                                     "Tell the driver to explain at the gate"], "Mismatches cause short delivery claims and checks on the road."),
    Q("h", "The truck breaks down and the goods are moved to another vehicle. What must be updated?", "The vehicle number in Part B of the e-way bill",
      ["The HSN code on the invoice", "The buyer's GSTIN", "Nothing, since the goods and invoice are still the same"], "The e-way bill must show the vehicle actually carrying the goods."),
    Q("h", "A customer refuses part of a delivery because 20 cartons are damaged. What is the right POD practice?",
      "Note the damage and count on the POD, take photos and inform the transporter",
      ["Get a clean POD signed anyway and sort out the damage by phone later", "Take the cartons back with no note", "Ask the customer to sign later"], "A clean POD makes a damage claim very hard."),
])
QS["s4"] = ("lgfrt", [
    Q("e", "A 32 ft truck costs ₹48,000 for a trip carrying 15 tonnes. What is the freight per kg?", "₹3.20", ["₹32.00", "₹0.32", "₹4.80"],
      "48,000 / 15,000 kg = ₹3.20.", chk="F(48000, 15000)"),
    Q("e", "Chargeable weight for a parcel is...", "The higher of actual weight and volumetric weight",
      ["Always the actual weight on the scale at the pickup point", "The lower of actual and volumetric", "The average of both weights"], "Carriers charge for space as well as weight."),
    Q("e", "A carton is 50 x 40 x 30 cm and weighs 8 kg. With a volumetric divisor of 5,000, what is the chargeable weight?", "12 kg",
      ["8 kg", "10 kg", "60 kg"], "50 x 40 x 30 / 5,000 = 12 kg, higher than 8 kg.", chk="max(F(50 * 40 * 30, 5000), 8)"),
    Q("e", "Base freight is ₹20,000 and fuel surcharge is 12%. What is the total?", "₹22,400", ["₹20,120", "₹24,000", "₹22,000"],
      "20,000 x 1.12 = 22,400.", chk="20000 * F(112, 100)"),
    Q("m", "A trip of 900 km costs ₹36,000. What is the cost per km?", "₹40", ["₹25", "₹400", "₹4"], "36,000 / 900 = 40.", chk="F(36000, 900)"),
    Q("m", "An FTL truck costs ₹30,000. PTL costs ₹5 per kg. At what load are both the same?", "6,000 kg", ["5,000 kg", "1,500 kg", "60,000 kg"],
      "30,000 / 5 = 6,000 kg; above that FTL is cheaper.", chk="F(30000, 5)"),
    Q("m", "The truck waited 3 days at the customer. Free time is 1 day and detention is ₹2,000 per day. What is the detention charge?", "₹4,000",
      ["₹6,000", "₹2,000", "₹3,000"], "2 extra days x ₹2,000.", chk="(3 - 1) * 2000"),
    Q("m", "What is a freight audit?", "Checking freight bills against agreed rates, weights and PODs",
      ["Checking each truck's fitness and pollution papers at the gate", "Testing the driver's licence and papers", "Painting company logos on trucks"],
      "Audits catch wrong rates, double bills and unapproved charges."),
    Q("h", "Transporter A quotes ₹2.80 per kg with 92% on-time; B quotes ₹2.60 per kg with 70% on-time and many damages. What is the best view?",
      "A may cost less in total once delays, damage and lost sales are counted",
      ["B is always better because the rate per kg is lower and that is what we pay", "On-time and damage do not affect cost", "Split the load evenly without checking"],
      "Total cost includes failures, not just the rate."),
    Q("h", "Freight for a month is ₹6,30,000 for 2,10,000 kg. Next month diesel rises and the rate goes up 5%. What is the new cost per kg at the same volume?",
      "₹3.15", ["₹3.00", "₹3.50", "₹2.85"], "6,30,000 / 2,10,000 = ₹3.00; x 1.05 = ₹3.15.", chk="F(630000, 210000) * F(105, 100)"),
])
QS["s5"] = ("lgdsp", [
    Q("e", "A milk run is...", "One vehicle collecting or delivering at several stops on a fixed route",
      ["A truck that only carries dairy goods from a chilling centre", "A single trip between two points", "A vehicle with no fixed timing"], "It combines small loads on one route."),
    Q("e", "Which tool shows where a truck is right now?", "GPS tracking", ["A packing list", "A rate card", "A delivery challan"],
      "GPS devices or phone-based tracking report location."),
    Q("e", "When should a customer hear about a delay?", "As soon as you know it will be late",
      ["Only after they complain", "After delivery is done", "Never, to avoid trouble"], "Early notice lets them plan."),
    Q("e", "A TMS (transport management system) helps to...", "Plan loads, book carriers, track trips and check freight bills",
      ["Pay warehouse and driver salaries and bonuses on time", "Design the product packaging", "File income tax returns"], "TMS software runs day-to-day transport."),
    Q("m", "Many Indian cities limit when heavy trucks can enter. How should you plan?", "Check the no-entry hours and plan arrival or use smaller vehicles",
      ["Ignore them; drivers know the city and will find a way in", "Send all trucks at peak hours", "Change the delivery address"], "No-entry times change delivery windows."),
    Q("m", "Three orders of 2, 3 and 2.5 tonnes go to nearby towns. You have 9-tonne trucks. What is best?", "Combine them in one truck on a planned route",
      ["Send three separate 9-tonne trucks", "Wait a week for more orders", "Send each order by air"], "7.5 tonnes fits one truck; a route saves two trips."),
    Q("m", "A truck breaks down midway with urgent stock. What is the right first set of actions?",
      "Check driver safety, arrange repair or another truck, inform the customer",
      ["Wait for the driver to fix it and update the customer after delivery", "Cancel the order without telling anyone", "Book a new order from the plant"],
      "Safety first, then recovery, then communication."),
    Q("m", "You plan 20 deliveries for tomorrow. What should be confirmed by the evening before?",
      "Vehicles, drivers, loading slots and customer receiving times", ["Only the fuel price", "Only the driver's phone number", "Nothing until morning, since plans change overnight anyway"],
      "Late confirmations cause missed slots."),
    Q("h", "A truck carries 6 drops in a city. Two customers have only a 10 am to 12 noon receiving window. How should the route be built?",
      "Put the windowed customers first and fit the rest around them",
      ["Go in order of invoice number so the paperwork stays in sequence", "Visit the nearest stop last", "Ignore windows and follow the map"], "Hard time windows drive the sequence."),
    Q("h", "On-time delivery fell from 95% to 85% on one lane. Which data helps find the cause fastest?",
      "Trip-wise departure, transit and unloading times with delay reasons",
      ["The colour of the trucks used", "The number of staff in head office", "Last year's festival sales"], "Split the delay into stages to see where time is lost."),
])
QS["s6"] = ("lgwh", [
    Q("e", "GRN stands for...", "Goods receipt note", ["General road number", "Goods return notice", "Gross revenue number"],
      "It records what was received at the warehouse."),
    Q("e", "FEFO means...", "First expiry, first out", ["First entry, final out", "Fast exit for orders", "Freight equals freight out"],
      "Ship the batch that expires first."),
    Q("e", "A depot unloads inbound trucks and moves the goods straight onto outbound trucks the same day, without storing them. What is this called?", "Cross-docking",
      ["Putaway to reserve racks", "Wave picking", "Cycle counting by zone"], "It saves storage and handling time."),
    Q("e", "A cycle count is...", "Counting a small set of items regularly instead of all stock at once",
      ["Counting bicycles in stock", "Counting trucks at the gate", "A full count of every item done once a year with the warehouse shut"], "It keeps records accurate without stopping work."),
    Q("m", "Why should truck arrivals be scheduled with the warehouse?", "So the dock and staff are ready and trucks do not wait",
      ["So drivers can rest longer and the transporter can bill waiting time", "So invoices can be skipped", "So stock counts are avoided"], "Dock scheduling cuts detention and queues."),
    Q("m", "A pharma customer is 1,500 km away. Two batches are in stock: one expires in 2 months, one in 14 months. Which do you send?",
      "The 14-month batch, if the customer's shelf-life rule needs it", ["Always the 2-month batch, because FEFO has no exceptions", "Mix both at random", "Neither batch"],
      "FEFO has an exception: customers often require minimum remaining shelf life."),
    Q("m", "Goods are packed but not invoiced when the truck arrives. What happens?", "The truck waits; goods cannot leave without papers",
      ["The truck leaves and papers follow later", "The driver writes the invoice", "The e-way bill is made without an invoice"],
      "Papers must be ready before dispatch."),
    Q("m", "Why use pallets for full truck loads?", "Faster loading with forklifts and less handling damage",
      ["They make goods weigh less", "They remove the need for invoices", "They lower GST rates"], "Unitised loads are quicker and safer."),
    Q("h", "Damages are high on one route. Which change is most likely to help?", "Better packing and stacking rules, plus checking how the load is secured",
      ["Changing the invoice format", "Sending goods without cartons", "Adding more stops so the truck is fuller and loads move less"], "Most transit damage comes from packing and load securing."),
    Q("h", "A WMS shows 500 units in a location but the picker finds 470. What should happen?", "Hold the order line, recount and correct the record with a reason",
      ["Ship 500 on paper and 470 in the box", "Ignore it and ship the next order", "Delete the item from the system"],
      "Record accuracy protects deliveries and invoices."),
])
QS["s7"] = ("lgecom", [
    Q("e", "RTO in e-commerce means...", "Return to origin: the parcel goes back to the seller undelivered",
      ["Regional transport office that issues licences and permits", "Rate per tonne per kilometre", "Ready to order from the vendor"], "Failed deliveries come back as RTO."),
    Q("e", "An NDR (non-delivery report) is raised when...", "A delivery attempt fails, for example the customer is not available",
      ["A parcel is delivered on time", "A truck is fully loaded and sealed at the hub for the line haul", "An invoice is paid early"], "Acting on NDRs quickly saves RTOs."),
    Q("e", "With COD orders, the courier...", "Collects payment from the customer and sends it to the seller later",
      ["Pays the seller in full before pickup and recovers it from the buyer", "Never handles any money", "Decides the product price"], "COD remittance must be reconciled."),
    Q("e", "Before accepting an order, why check pincode serviceability?", "To confirm a courier can deliver to that address",
      ["To calculate the GST rate that applies to that delivery state", "To change the GST rate", "To choose the product colour"], "Unserviceable pincodes become failed orders."),
    Q("m", "Of 2,000 orders shipped, 120 came back as RTO. What is the RTO rate?", "6%", ["12%", "1.2%", "60%"],
      "120 / 2,000 = 6%.", chk="F(120, 2000) * 100"),
    Q("m", "A seller has a high RTO rate on COD orders. What is a sensible first step?", "Confirm COD orders by call or message before shipping",
      ["Stop all deliveries for a month", "Raise prices for every product", "Ship without any address check"], "Confirming intent cuts fake and impulse orders."),
    Q("m", "In a hub and spoke network, parcels...", "Move to a central hub, get sorted, then go out to local delivery points",
      ["Go straight from each seller to each buyer by the shortest road route", "Are never sorted at all", "Travel only by air"], "Hubs consolidate and sort volume."),
    Q("m", "COD collected last week was ₹4,80,000; the courier remitted ₹4,56,000. How much is pending?", "₹24,000", ["₹2,400", "₹36,000", "₹42,000"],
      "4,80,000 - 4,56,000 = 24,000.", chk="480000 - 456000"),
    Q("h", "Returned items arrive at the warehouse. What should happen before they go back to sellable stock?",
      "Check and grade them: resell, repack, repair or scrap", ["Put all of them back on the shelf", "Throw all of them away", "Send all back to the customer"],
      "Grading protects the next customer."),
    Q("h", "Courier A has 4% RTO in Hyderabad but 11% in rural Telangana; courier B has 7% in both. What is the smart choice?",
      "Use A for Hyderabad and B for rural pincodes, then review monthly", ["Use A everywhere since it is best in the city where most orders are", "Use B everywhere since it is steady",
                                                                          "Pick a courier by coin toss"], "Choose the partner per area on data."),
])
QS["s8"] = ("lgkpi", [
    Q("e", "On-time delivery (OTD) % is...", "Orders delivered on or before the promised date divided by all orders",
      ["Trucks that left the plant on time divided by trucks planned for the day", "Freight cost divided by sales value", "Orders returned divided by orders shipped"], "A key service KPI."),
    Q("e", "Which Excel tool quickly totals freight by transporter and month?", "Pivot table", ["Spell check", "Freeze panes", "Format painter"],
      "Pivots group and total in a few clicks."),
    Q("e", "Which Excel function brings a transporter's rate from a rate card sheet into your tracker?", "XLOOKUP", ["LEN", "TODAY", "ROUND"],
      "Lookups join two tables by a key."),
    Q("e", "In an ERP, which usually comes first in an outbound flow?", "Sales order", ["Delivery", "Invoice", "Proof of delivery"],
      "Order, then delivery and picking, then billing."),
    Q("m", "Of 500 deliveries, 470 were on time. What is OTD?", "94%", ["47%", "96%", "6%"], "470 / 500 = 94%.", chk="F(470, 500) * 100"),
    Q("m", "Out of 1,200 cartons shipped, 18 arrived damaged. What is the damage %?", "1.5%", ["18%", "0.15%", "15%"],
      "18 / 1,200 = 1.5%.", chk="F(18, 1200) * 100"),
    Q("m", "Monthly freight is ₹1.8 lakh on sales of ₹60 lakh. What is freight as % of sales?", "3%", ["30%", "0.3%", "33%"],
      "1.8 / 60 = 3%.", chk="F(18, 600) * 100"),
    Q("m", "Your manager wants a weekly transport report. What makes it most useful?", "A few KPIs with targets, trends and the top reasons for misses",
      ["Every raw trip record printed out so nothing is hidden from anyone", "Only the total freight cost", "Charts with no labels or targets"], "Focus, targets and causes drive action."),
    Q("h", "Freight cost per kg fell 8% but OTD fell from 96% to 88% and complaints rose. What should you report?",
      "Both changes, how they are linked, and a plan to restore service",
      ["Only the cost saving, since that was the target set for this year", "Only the OTD fall, without causes", "Nothing until next quarter"],
      "A KPI gain that hurts another KPI is not a clean win."),
    Q("h", "Two depots: Depot X ships 40,000 kg at ₹1,20,000; Depot Y ships 25,000 kg at ₹87,500. Which has the lower freight per kg?",
      "Depot X at ₹3.00 per kg", ["Depot Y at ₹2.80 per kg", "Depot X at ₹3.50 per kg", "Both at ₹3.25 per kg"],
      "X: 1,20,000 / 40,000 = ₹3.00; Y: 87,500 / 25,000 = ₹3.50.", chk="F(120000, 40000)"),
])
QS["s9"] = ("lgproj", [
    Q("e", "Which data should your logistics projects use?", "Made-up or public data, clearly labelled as such",
      ["An employer's real invoices and rates with the names blacked out", "Customer phone numbers and addresses", "A friend's company dispatch files"], "Never share confidential data."),
    Q("m", "Which line about a dispatch planning project is strongest?",
      "Planned 40 made-up orders into 9 trucks at 87% fill, cutting cost per kg by 14%",
      ["Did a dispatch planning project in Excel using many advanced formulas", "Know how to plan trucks and routes", "Interested in logistics and transport"],
      "It shows the method and a measured result."),
    Q("m", "In an interview you show your freight comparison. What should you explain first?", "The question, the data, how you compared, and the decision",
      ["The Excel colours you picked", "How long the file took to make", "The names of every formula used"], "Lead with the problem and the answer."),
    Q("e", "What makes a logistics KPI dashboard project convincing?", "Clear KPI definitions, targets and a short summary of what to fix",
      ["As many charts as possible on one page so every number is visible", "Bright colours and animations", "No labels, so it looks clean"], "Definitions and actions matter more than looks."),
    Q("h", "The interviewer asks why you picked transporter A when B was cheaper. What is the best answer?",
      "A had better on-time and damage records, so its total cost per good delivery was lower",
      ["A's sales person was more friendly and replied faster on calls", "I always pick the first quote", "B's trucks looked older in photos"], "Justify choices with data."),
])

TASKS = {
    "s1": ["Follow one product you buy (for example a soap or a phone charger) from factory to your home: list each hand-off, who is responsible and the documents used.",
           "Write a one-page note on how a festival peak (Diwali or Sankranti) changes logistics for an FMCG company and what the logistics team should plan."],
    "s2": ["Make a sheet of 6 common vehicle types (LCV to 32 ft) with payload and usable volume, then pick the right vehicle for 5 made-up loads.",
           "Compare road, rail and air for one made-up shipment of 10 tonnes from Delhi to Chennai on cost, time and risk, and recommend one."],
    "s3": ["Prepare a made-up tax invoice with GSTIN, HSN, place of supply and tax split for one intra-state and one inter-state sale.",
           "Write a pre-dispatch checklist that matches invoice, e-way bill, LR and the physical load, and test it on a made-up shipment with one mistake in it."],
    "s4": ["Build a freight calculator in Excel: rate per kg, volumetric weight, chargeable weight, fuel surcharge and total, for 10 made-up shipments.",
           "Compare FTL and PTL costs for 5 load sizes on one lane, chart them and find the break-even load."],
    "s5": ["Plan tomorrow's dispatch for 15 made-up orders in one city: group them into vehicles, set the drop order and note customer time windows.",
           "Write a short playbook for a truck breakdown: who to call, what to tell the customer, and how to record the delay."],
    "s6": ["Draw the flow of goods in a warehouse from truck arrival to dispatch, and mark where trucks usually wait and why.",
           "For 5 made-up batches with expiry dates and 3 customers with shelf-life rules, decide which batch goes to whom using FEFO."],
    "s7": ["From 200 made-up e-commerce orders, calculate RTO % by courier and by pincode type (metro, town, rural) and suggest 3 fixes.",
           "Make a weekly COD reconciliation sheet: collected, remitted, pending and age of pending amounts by courier."],
    "s8": ["Build a shipment tracker with pivot-based KPIs: OTD %, freight per kg, damage % and truck fill % by transporter and month.",
           "Write a one-page monthly transport MIS for a manager: 5 KPIs with targets, trend, top 3 reasons for misses and actions."],
}


# ---------------------------------------------------------------- build and check

def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k + SHIFT) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            got = F(eval(c, {"F": F, "max": max, "min": min}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                if wn is not None and abs(wn - got) <= tol:
                    ok = False
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {float(got)!r} want {x['correct']!r}")
    return bad


def longest_share():
    n = longest = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            n += 1
            if len(x["correct"]) > max(len(w) for w in x["wrong"]):
                longest += 1
    return longest, n


def self_check(quiz):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "₹…"})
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
    lg, n = longest_share()
    print(ROLE, "topics", TOPICS, f"correct-longest {lg}/{n}")
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
