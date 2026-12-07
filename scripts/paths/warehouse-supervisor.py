#!/usr/bin/env python3
"""Warehouse Supervisor: writes the roadmap and quiz JSON.

python3 scripts/paths/warehouse-supervisor.py            write both files
python3 scripts/paths/warehouse-supervisor.py --verify   also check every number question by computing it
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


ROLE = "warehouse-supervisor"
TITLE = "Warehouse Supervisor"
SHIFT = 3

# ---------------------------------------------------------------- roadmap

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
RUTGERS = web("Supply Chain Management Specialization (Rutgers, Coursera, free to audit)", "https://www.coursera.org/specializations/supply-chain-management")
LSC = web("Logistics Sector Skill Council (LSC)", "https://lsc-india.com/")
NPTEL = web("NPTEL: free courses from IITs (search warehousing and inventory)", "https://nptel.ac.in/")
WDRA = web("Warehousing Development and Regulatory Authority (WDRA)", "https://wdra.gov.in/")
SAPL = web("SAP Learning: free courses including SAP EWM and inventory", "https://learning.sap.com/")
EWB = web("E-way bill system (GST)", "https://ewaybillgst.gov.in/")
GS1 = web("GS1 India: barcodes and product codes", "https://www.gs1india.org/")
PBI = web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")
DGFASLI = web("DGFASLI: occupational safety and health (Ministry of Labour)", "https://dgfasli.gov.in/")
ASCM = web("ASCM (APICS): supply chain standards and certifications", "https://www.ascm.org/")

S = []
S.append(step(1, "Warehouse basics and layout", "2 weeks",
    [("Core", ["What a warehouse does", "Types: plant store, distribution centre, fulfilment centre, cold store", "Warehouse flow: receive, store, pick, pack, ship",
               "Layout: docks, staging, storage and packing zones", "Warehouse roles and shifts", "SKU, batch and lot", "Units of measure: piece, case, pallet"]),
     ("Advanced", ["U-flow vs I-flow layouts", "Bonded and public warehouses (awareness)", "3PL warehouses and client SLAs", "Space planning basics",
                   "Warehousing in e-commerce, FMCG and pharma"])],
    tips(["Walk the whole flow once a day; problems show up as queues and clutter.", "Learn every SKU's unit of measure: a case of 24 is not 1 piece."],
         ["Treating the warehouse as just a store room.", "Mixing receiving and dispatch in the same area."],
         ["Redrawing a layout to cut walking distance", "Explaining the warehouse flow to a new joiner in 5 minutes"]),
    [RUTGERS, LSC, WDRA, NPTEL, yt("NPTEL", "nptelhrd")],
    note="Warehouse Supervisors run the people, space and systems that receive, store, pick and ship goods accurately, safely and on time."))
S.append(step(2, "Receiving, GRN and putaway", "2 weeks",
    [("Core", ["Advance shipping notice (ASN) and appointments", "Unloading and checking against the PO", "Quantity and quality checks", "GRN in the system",
               "Short, excess and damaged receipts", "Putaway rules", "Labelling incoming stock"]),
     ("Advanced", ["Dock-to-stock time", "Quarantine and QC hold areas", "Directed putaway in a WMS", "Receiving returns", "Supplier receiving scorecards"])],
    tips(["Never sign the transporter's copy as 'received in good condition' before checking.", "Put stock away the same shift; staging areas hide stock."],
         ["Making a GRN for what the invoice says instead of what was counted.", "Letting unchecked stock mix with good stock."],
         ["Cutting dock-to-stock time to under 4 hours", "Catching a short supply before it reaches accounts"]),
    [SAPL, LSC, EWB, NPTEL]))
S.append(step(3, "Storage, racking and handling equipment", "2 weeks",
    [("Core", ["Bin, shelf and pallet racking", "Selective, drive-in and mezzanine storage", "Pallet sizes and pallet positions", "Location codes",
               "Forklifts, reach trucks and pallet jacks", "Load limits and stacking heights", "Storage for food, chemicals and pharma"]),
     ("Advanced", ["Slotting fast movers near dispatch", "Cold rooms and temperature logs", "Hazardous goods segregation", "Space utilisation", "Automation: conveyors and sorters (awareness)"])],
    tips(["Put fast movers at waist height near the pick face.", "Paint and label rack load limits on every beam."],
         ["Overloading racks because 'it held last time'.", "Storing chemicals next to food items."],
         ["Freeing 15% space by re-slotting", "A clean, readable location code system"]),
    [GS1, DGFASLI, LSC, NPTEL]))
S.append(step(4, "Inventory control: FIFO, FEFO and cycle counts", "3 weeks",
    [("Core", ["FIFO, FEFO and LIFO", "Batch and expiry tracking", "Cycle counting", "ABC-based counting frequency", "Inventory record accuracy", "Stock adjustments and approvals",
               "Shrinkage and damage"]),
     ("Advanced", ["Root cause of stock variances", "Annual physical stock take", "Near-expiry and slow-moving stock reports", "Reorder levels and min-max", "Stock audits by finance and clients"])],
    tips(["Count A items often and fix the cause of every big variance.", "Run a near-expiry report every week."],
         ["Adjusting stock in the system without a recount and approval.", "Counting while picking is going on in the same location."],
         ["Holding inventory accuracy above 99%", "Clearing near-expiry stock before it becomes a loss"]),
    [ASCM, RUTGERS, XL, yt("Leila Gharani", "LeilaGharani")],
    milestone="Inventory Controller, Store Keeper"))
S.append(step(5, "Picking, packing and dispatch", "2 weeks",
    [("Core", ["Pick lists and pick waves", "Piece, case and pallet picking", "Order, batch and zone picking", "Packing and labelling", "Order accuracy checks",
               "Loading and dispatch staging", "Dispatch papers: invoice, e-way bill, packing list"]),
     ("Advanced", ["Pick path planning", "Pick-to-light and voice picking (awareness)", "Cut-off times and same-day dispatch", "Packaging material control", "Load planning and truck sealing"])],
    tips(["Scan every pick; do not trust memory.", "Stage orders by truck and route before the truck arrives."],
         ["Picking from the nearest batch instead of the system batch.", "Loading without matching cartons to the dispatch list."],
         ["Meeting a daily cut-off with zero misses", "Halving pick errors with a simple check step"]),
    [EWB, LSC, SAPL, NPTEL]))
S.append(step(6, "WMS, barcodes and ERP", "3 weeks",
    [("Core", ["What a WMS does", "Barcodes and QR codes", "Handheld RF scanners", "Location and pallet labels", "ERP stock vs WMS stock", "Inventory reports",
               "Excel: SUMIFS, XLOOKUP and pivots"]),
     ("Advanced", ["SAP MM and EWM basics (awareness)", "RFID (awareness)", "System go-live and user training", "Reconciling WMS and ERP", "Power BI for warehouse KPIs"])],
    tips(["Make every movement a scan: if it is not scanned, it did not happen.", "Reconcile WMS and ERP stock daily for top items."],
         ["Moving stock and 'updating the system later'.", "Sharing scanner logins between staff."],
         ["Leading a team through a WMS go-live", "A daily stock report built from WMS exports"]),
    [SAPL, GS1, XL, PBI, yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")]))
S.append(step(7, "Safety, 5S and housekeeping", "2 weeks",
    [("Core", ["PPE: shoes, vests, helmets, gloves", "Forklift and MHE safety", "Fire safety and extinguisher types", "Clear aisles and marked walkways", "5S",
               "Manual lifting safety", "Near-miss and incident reporting"]),
     ("Advanced", ["Safety audits and checklists", "Emergency evacuation drills", "Pest control and food-grade storage", "Security: seals, CCTV and gate passes",
                   "Insurance and loss reporting basics"])],
    tips(["Start every shift with a 5-minute safety talk.", "Treat every near-miss as a free lesson."],
         ["Letting untrained staff drive forklifts 'just once'.", "Blocking fire exits with stock during peak season."],
         ["A warehouse with zero lost-time injuries for a year", "Passing a client safety audit on the first go"]),
    [DGFASLI, LSC, NPTEL, web("FSSAI: food safety (storage and hygiene)", "https://www.fssai.gov.in/")]))
S.append(step(8, "Team leadership, KPIs and cost", "3 weeks",
    [("Core", ["Shift planning and rosters", "Manpower planning from volume", "Productivity: lines or units per hour", "Warehouse KPIs: accuracy, dock-to-stock, order accuracy",
               "Daily huddles and handovers", "Training new staff", "Handling contract labour"]),
     ("Advanced", ["Cost per order and per pallet", "Peak season planning", "Client SLA reviews", "Continuous improvement (kaizen)", "Certifications: LSC warehouse courses and ASCM"])],
    tips(["Plan staff from forecast volume and measured productivity, not habit.", "Show the team their KPIs daily on a board."],
         ["Pushing speed so hard that accuracy falls.", "Blaming people before checking the process."],
         ["Handling a 2x festival peak without overtime chaos", "Cutting cost per order while accuracy rises"]),
    [ASCM, LSC, XL, PBI, yt("Leila Gharani", "LeilaGharani")],
    milestone="Warehouse Supervisor, Shift In-charge"))

PROJECTS = [
    project("Warehouse layout and slotting plan",
            "Draw a layout for a made-up 20,000 sq ft distribution centre with docks, staging, racks and packing, and slot 50 SKUs by ABC so fast movers are closest to dispatch."),
    project("Cycle count programme",
            "For 500 made-up SKUs, set ABC count frequencies, build a daily count schedule, record sample variances and calculate inventory accuracy with reasons for gaps."),
    project("Manpower and shift plan for a festival peak",
            "From made-up daily order volumes for October and November and measured pick rates, work out pickers and packers per shift and the overtime or temporary staff needed."),
    project("Warehouse KPI board",
            "Build an Excel or Power BI board with inventory accuracy, dock-to-stock time, order accuracy, picks per hour and safety incidents, with targets and a weekly summary."),
]
S.append(projects_step(PROJECTS, "3-4 weeks", "Warehouse Supervisor (entry level)",
    tips(["Use made-up but realistic data: SKUs, batches, expiry dates, rupee values.", "Show how each plan changes accuracy, cost or speed."],
         ["Photos or data from a real client's warehouse without permission.", "Plans with no numbers behind them."],
         ["A short video walking through your layout", "A what-if: volume doubles for 3 weeks"]),
    [XL, PBI]))
S.append(interview_step("Situation -> Check facts -> Act safely -> Fix the cause -> Measure -> Prevent repeat",
    ["Warehouse operations round", "Inventory and cycle count questions", "Safety scenarios", "People and shift scenarios", "Excel and WMS test",
     "Explaining your own projects"],
    tips(["Practise accuracy %, pick rate and manpower maths until it is quick.", "Answer people scenarios with fairness, facts and follow-up."],
         ["Saying you would skip safety rules to meet a deadline.", "Vague answers like 'I will manage it'."],
         ["Describing how you would cut pick errors with numbers", "Explaining a stock variance investigation step by step"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run a warehouse team: receiving and GRN, storage and racking, FIFO and FEFO, cycle counts, picking and dispatch, WMS and barcodes, safety and 5S, shift planning and KPIs. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right item, right place, counted and safe.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate or diploma holder (mechanical, B.Com, logistics)", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a store keeper, picker lead or inventory clerk", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs a shift or a store at work", "time": "1-2 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: start as Warehouse Executive, Inventory Associate, Store Keeper or Shift Trainee at an e-commerce fulfilment centre, 3PL, FMCG depot or plant store; supervisors are usually promoted from people who know the floor and the system well.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Receive goods against POs and post accurate GRNs", "Store stock safely with clear locations and the right racking",
               "Run FIFO, FEFO and cycle counts to keep accuracy high", "Plan picking, packing and dispatch to meet cut-offs",
               "Use a WMS, barcodes and Excel reports every day", "Lead a shift with safety, 5S and clear KPIs"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("whbase", [
    Q("e", "What is the usual order of work in a warehouse?", "Receive, store, pick, pack, ship",
      ["Pick, receive, ship, store, pack", "Ship, pack, store, pick, receive", "Store, ship, receive, pack, pick"], "Goods flow in, are stored, then go out."),
    Q("e", "A SKU is...", "One distinct stocked item, such as a 500 ml bottle of one brand",
      ["A shipping container size code used in sea freight bookings and bills", "A shift roster for the warehouse team", "A type of forklift used for high racks"], "Each size or variant is its own SKU."),
    Q("e", "A fulfilment centre mainly...", "Picks and packs single customer orders, often for online sales",
      ["Stores raw material only for a single plant", "Makes the goods that are later sold online through the big marketplaces", "Keeps goods under customs control until duty is paid"],
      "E-commerce sellers use fulfilment centres."),
    Q("e", "A case holds 24 pieces. An order is for 5 cases. How many pieces is that?", "120", ["29", "24", "100"],
      "5 x 24 = 120.", chk="5 * 24"),
    Q("m", "Why keep receiving and dispatch areas apart?", "So incoming and outgoing goods do not get mixed up",
      ["So trucks can park anywhere they like", "So staff get more steps of exercise", "So the GST rate stays the same"], "Mixed areas cause wrong shipments and lost stock."),
    Q("m", "In a U-flow warehouse...", "Receiving and dispatch docks are on the same side of the building",
      ["Goods enter at one end of the building and leave from the far end", "There are no docks, only a front door", "Every SKU is stored on the ground floor"],
      "U-flow shares docks and yard; I-flow has them on opposite ends."),
    Q("m", "Why does each batch or lot number matter?", "It lets you trace who got stock from a batch if quality fails",
      ["It decides the selling price of the product in each state and channel", "It tells the driver which route to take", "It replaces the need for an invoice"],
      "Traceability is key for recalls."),
    Q("m", "A 3PL warehouse has an SLA with its client saying 99.5% order accuracy. What is an SLA?",
      "An agreed service level the warehouse must meet", ["A type of storage rack", "A tax paid on stored goods", "A forklift licence"],
      "Service level agreements set measurable targets."),
    Q("h", "A new supervisor sees long walks from racks to packing. What is the best first study?",
      "Map where the fastest-moving SKUs are stored compared with the packing area",
      ["Buy faster trolleys for all pickers right away and compare speeds next month", "Ask pickers to walk faster on every shift", "Move the packing tables outside the building"],
      "Slotting fast movers near packing cuts walking most."),
    Q("h", "A warehouse is 20,000 sq ft and racks use 9,000 sq ft of floor. What share of the floor do racks use?", "45%",
      ["55%", "22%", "90%"], "9,000 / 20,000 = 45%.", chk="F(9000, 20000) * 100"),
])
QS["s2"] = ("whrcv", [
    Q("e", "When goods arrive, they should first be checked against...", "The purchase order and the supplier's invoice",
      ["The last month's sales report for that item and region", "The driver's licence and RC", "The warehouse rent agreement"], "Receipts must match what was ordered."),
    Q("e", "What does putaway mean?", "Moving received goods from the dock to their storage location",
      ["Loading goods onto a truck for dispatch to the customer's site", "Throwing away damaged goods", "Removing goods from the system"], "Putaway follows receiving."),
    Q("e", "An ASN (advance shipping notice) tells the warehouse...", "What is coming, how much, and when, before the truck arrives",
      ["The salary of each worker this month", "Which goods were sold yesterday", "The price list of the supplier"], "ASNs help plan docks and labour."),
    Q("e", "Where should goods that failed quality checks be kept?", "In a marked quarantine or QC hold area",
      ["Mixed with good stock to save space", "In the dispatch area for return", "Outside the warehouse in the yard"], "Separate them so nobody picks them."),
    Q("m", "The invoice says 1,000 units but you counted 960. What should the GRN show?", "960, with the 40 short recorded and reported",
      ["1,000, since the invoice says so", "980, splitting the difference", "0, until the supplier calls"], "GRN must reflect what was actually received."),
    Q("m", "Trucks arrive at 10:00 and stock is put away by 16:30. What is the dock-to-stock time?", "6.5 hours",
      ["5.5 hours", "7 hours", "6.3 hours"], "16:30 - 10:00 = 6 h 30 min = 6.5 hours.", chk="F(16 * 60 + 30 - 10 * 60, 60)"),
    Q("m", "A carton arrives wet and torn. What should you do?", "Note it on the delivery papers, photograph it and check the contents",
      ["Accept it quietly and sort it out with the supplier by phone next week", "Throw it away before anyone sees", "Sign 'received in good condition'"],
      "Evidence at the dock supports a claim."),
    Q("m", "Of 50 supplier deliveries last month, 46 matched the PO exactly. What is the receiving accuracy?", "92%",
      ["96%", "46%", "8%"], "46 / 50 = 92%.", chk="F(46, 50) * 100"),
    Q("h", "Received stock sits in the staging area overnight before putaway. What is the main risk?",
      "It is in the system but cannot be found or picked, and may get mixed up",
      ["The stock becomes cheaper to insure overnight, so finance loses its claim", "The GST on it changes the next morning", "The supplier can take it back without asking"],
      "Staging hides stock and blocks docks."),
    Q("h", "In a WMS, directed putaway means...", "The system suggests the location using rules like size, speed and space",
      ["Workers pick any empty spot they like and write the location on the carton", "The supervisor writes locations on paper", "Goods are kept on the dock until sold"],
      "System-directed locations keep records accurate."),
])
QS["s3"] = ("whstor", [
    Q("e", "Which equipment moves a pallet short distances on the floor without lifting it high?", "Hand pallet truck",
      ["Reach truck", "Overhead crane", "Conveyor sorter"], "Pallet jacks lift just enough to move."),
    Q("e", "Selective pallet racking gives...", "Direct access to every pallet position",
      ["Access only to the front pallet", "No access without a crane", "Storage for liquids only"], "Every pallet can be reached without moving others."),
    Q("e", "A location code like A-03-02-B usually shows...", "Aisle, bay, level and position",
      ["Supplier, price, tax and date", "Driver, truck, route and time", "Batch, expiry, colour and size"], "Clear codes make stock easy to find."),
    Q("e", "Where should fast-moving SKUs be stored?", "Close to the dispatch area at easy picking height",
      ["At the top level of the far racks", "Outside the warehouse in the yard", "Mixed randomly across all racks"], "This cuts walking and lifting."),
    Q("m", "A rack has 10 bays, 5 levels and 2 pallets per level in each bay. How many pallet positions is that?", "100",
      ["200", "50", "25"], "10 x 5 x 2 = 100.", chk="10 * 5 * 2"),
    Q("m", "A rack beam is rated for 1,000 kg. Two pallets of 600 kg each need storing. What do you do?", "Store them on different beams, within the limit",
      ["Put both on the beam since it is close", "Add a third pallet to balance it", "Remove the load label from the beam"],
      "2 x 600 = 1,200 kg is over the 1,000 kg limit."),
    Q("m", "Why must chemicals and food items be stored apart?", "To avoid contamination and follow safety and food rules",
      ["Because they have different HSN codes", "Because chemicals are more costly", "Because food sells faster than chemicals"], "Segregation prevents harm."),
    Q("m", "Drive-in racking is best for...", "Many pallets of the same SKU where FIFO is less critical",
      ["Thousands of small SKUs picked by piece for online orders", "Goods that need strict FIFO by batch", "Hanging garments on rails"], "Drive-in stores deep lanes of one SKU."),
    Q("h", "A warehouse has 1,200 pallet positions and 1,020 are full. What is the space utilisation?", "85%", ["15%", "102%", "88%"],
      "1,020 / 1,200 = 85%.", chk="F(1020, 1200) * 100"),
    Q("h", "A cold room for vaccines shows a temperature log gap of 6 hours last night. What is the right action?",
      "Hold the stock, check the data logger and alarms, and report to QA before release",
      ["Assume it was fine, since the cold room door stayed shut, and ship as planned", "Delete the gap from the log sheet", "Move stock to normal racks to be safe"], "Unknown temperature means the stock must be assessed."),
])
QS["s4"] = ("whinv", [
    Q("e", "FIFO means...", "First in, first out", ["Final item, final order", "Fast in, fast out", "First invoice, first order"],
      "Older stock leaves first."),
    Q("e", "Inventory record accuracy compares...", "System stock with the physical count in each location",
      ["Sales this month with last month", "Prices with the supplier's quote", "Trucks booked with trucks arrived"], "It shows how far records can be trusted."),
    Q("e", "In ABC-based cycle counting, which items are counted most often?", "A items: high value or fast moving",
      ["C items: low value and slow moving", "All items are counted equally", "Only damaged items"], "Focus effort where errors cost most."),
    Q("e", "Shrinkage in a warehouse is...", "Stock lost through theft, damage or errors",
      ["Stock that grows over time", "A new packing method", "A discount from the supplier"], "It is the gap between books and actual stock."),
    Q("m", "2,000 locations were counted and 1,940 matched the system. What is location accuracy?", "97%", ["94%", "3%", "99.4%"],
      "1,940 / 2,000 = 97%.", chk="F(1940, 2000) * 100"),
    Q("m", "120 A items are counted monthly, 300 B items quarterly, 600 C items once a year. How many counts is that per year?", "3,240",
      ["1,020", "2,040", "4,800"], "120 x 12 + 300 x 4 + 600 x 1 = 3,240.", chk="120 * 12 + 300 * 4 + 600"),
    Q("m", "Shrinkage was ₹36,000 on average stock of ₹24 lakh. What is shrinkage as % of stock?", "1.5%", ["15%", "0.15%", "3.6%"],
      "36,000 / 24,00,000 = 1.5%.", chk="F(36000, 2400000) * 100"),
    Q("m", "A count shows 50 units fewer than the system. What should happen before adjusting the stock?",
      "Recount, check recent movements and get approval for the adjustment", ["Adjust it at once to match the count so that the books are right by today", "Hide it until the year-end audit",
                                                                              "Add 50 units from another SKU"], "Adjustments need a cause and approval."),
    Q("h", "Variances keep showing between two look-alike SKUs (1 kg and 2 kg packs). What is the likely cause and fix?",
      "Pickers confuse the two; separate their locations and enforce barcode scanning",
      ["Supplier fraud; stop buying from them at once and raise a debit note for the gap", "Rain damage; move them to a cold room", "Tax errors; change their HSN codes"],
      "Look-alike items stored together cause swap errors."),
    Q("h", "Stock bought at ₹50 (100 units) and later at ₹60 (100 units). 150 units are issued under FIFO. What is the value of the remaining stock?",
      "₹3,000", ["₹2,500", "₹5,500", "₹9,000"], "FIFO issues all 100 at ₹50 and 50 at ₹60; 50 at ₹60 remain = ₹3,000.", chk="(200 - 150) * 60"),
])
QS["s5"] = ("whpick", [
    Q("e", "Batch picking means...", "Picking items for several orders in one trip, then sorting them",
      ["Picking only one order per trip so that items from orders never get mixed up", "Picking items by expiry batch only", "Picking without any list"], "It cuts walking for small orders."),
    Q("e", "In zone picking...", "Each picker covers one area and orders pass from zone to zone",
      ["One picker walks the whole warehouse for each order from start to end", "Orders are picked by customers", "Only pallets are picked"], "Pickers learn their zone well."),
    Q("e", "Why scan each item at packing?", "To confirm the right item and quantity before it ships",
      ["To make the parcel heavier", "To change the product price", "To skip the invoice step"], "Scanning catches pick errors."),
    Q("e", "A dispatch cut-off time is...", "The latest time an order can be released and still ship the same day",
      ["The time after which no heavy truck may enter the city for any deliveries", "The time trucks are washed", "The time the rack is repaired"], "Orders after cut-off ship the next day."),
    Q("m", "8 pickers pick 1,200 lines in an 8-hour shift. What is the pick rate per picker per hour?", "18.75 lines",
      ["15.75 lines", "25 lines", "12.5 lines"], "1,200 / (8 x 8) = 18.75.", chk="F(1200, 8 * 8)"),
    Q("m", "Of 2,000 orders shipped, 14 had errors. What is the order accuracy?", "99.3%", ["98.6%", "99.86%", "0.7%"],
      "(2,000 - 14) / 2,000 = 99.3%.", chk="F(2000 - 14, 2000) * 100"),
    Q("m", "The WMS tells a picker to take batch B21 but batch B25 is nearer. What should the picker do?", "Pick B21 as directed, unless a supervisor changes it",
      ["Pick B25 because it saves walking and the item is exactly the same", "Pick half from each batch", "Skip the line and move on"], "The system follows FIFO or FEFO rules."),
    Q("m", "Why stage packed orders by route before the truck arrives?", "So loading is fast and in the right drop order",
      ["So the cartons can dry overnight", "So the driver can choose any order of drops that he likes on the day", "So GST is lower on staged goods"], "Last drop loads first."),
    Q("h", "Pick errors doubled after a festival hiring of temporary staff. What is the best response?",
      "Give short training, pair new staff with experienced pickers and add scan checks",
      ["Replace all the temporary staff with a new agency before the next peak week starts", "Stop checking orders to save time", "Ask customers to report errors later"], "Fix the process and skills, not just people."),
    Q("h", "A truck must be loaded with 4 drops: Pune, Satara, Kolhapur, Belgaum, delivered in that order. Which loads first, deepest in the truck?",
      "Belgaum", ["Pune", "Satara", "Kolhapur"], "Last drop goes in first so the first drop is at the door."),
])
QS["s6"] = ("whwms", [
    Q("e", "What does a WMS mainly do?", "Tracks stock by location and directs receiving, putaway, picking and dispatch",
      ["Pays staff salaries every month and tracks attendance, leave and overtime hours", "Designs product labels for marketing", "Books flights for managers"], "WMS runs warehouse tasks."),
    Q("e", "A handheld RF scanner is used to...", "Scan barcodes and update the WMS as work happens",
      ["Measure room temperature", "Weigh trucks at the gate", "Print GST returns"], "Real-time scanning keeps records live."),
    Q("e", "Which is a common 13-digit retail product barcode standard?", "EAN-13", ["IFSC", "PAN", "UPI ID"],
      "GS1 issues EAN-13 codes in India."),
    Q("e", "Why label each location with a barcode?", "So pickers scan to confirm they are at the right place",
      ["So the rack looks nicer", "So rent is lower", "So trucks find the dock"], "Location scans stop wrong-bin picks."),
    Q("m", "ERP shows 500 units of an item; WMS shows 480. What should you do?", "Find which transactions differ and correct the record that is wrong",
      ["Trust whichever number is higher so that no customer order is ever refused", "Delete the item and create it again", "Ignore it until the year end"], "Daily reconciliation catches gaps early."),
    Q("m", "A worker moves 20 cartons to another rack and plans to update the WMS tomorrow. What is the problem?",
      "Until then the system points pickers to the wrong place", ["None; a day's delay is normal", "Cartons get heavier overnight", "The GST invoice becomes invalid"],
      "Every move must be scanned at the time."),
    Q("m", "Which Excel tool quickly shows stock value by category and warehouse?", "Pivot table", ["Text to columns", "Spell check", "Freeze panes"],
      "Pivots group and total large exports."),
    Q("m", "In SAP, which transaction is commonly used to post a goods movement such as a goods receipt?", "MIGO", ["ME21N", "VA01", "FB60"],
      "MIGO posts goods movements; ME21N creates POs; VA01 sales orders."),
    Q("h", "Staff share one scanner login to save time. What is the main risk?", "Nobody can tell who made a wrong move, so errors cannot be traced",
      ["The scanner battery drains faster because it stays logged in all day", "The WMS runs faster than usual", "Barcodes become harder to print"], "Personal logins give an audit trail."),
    Q("h", "Before a WMS go-live, what matters most?", "Clean master data, trained users and a tested cut-over stock count",
      ["New paint and fresh location labels on every rack, beam and dock door", "A launch party for staff", "Removing all barcodes"], "Bad master data breaks a new system on day one."),
])
QS["s7"] = ("whsafe", [
    Q("e", "Who should drive a forklift?", "Only trained and authorised operators",
      ["Anyone who has seen it driven", "The fastest picker on the shift", "Visitors who ask nicely"], "Forklift accidents are serious."),
    Q("e", "The 5S steps are...", "Sort, set in order, shine, standardise, sustain",
      ["Sell, save, ship, store, scan", "Start, stop, sort, ship, sign", "Safety, speed, stock, staff, sales"], "5S keeps workplaces organised."),
    Q("e", "Which extinguisher is suited to an electrical panel fire?", "CO2 extinguisher", ["Water bucket", "Wet sand on the panel", "Foam on live wires"],
      "Water and foam conduct electricity; CO2 does not."),
    Q("e", "A near-miss is...", "An event that could have hurt someone but did not",
      ["A missed truck slot", "A late payment", "A short delivery"], "Reporting near-misses prevents real accidents."),
    Q("m", "During a peak, stock is stacked in front of a fire exit. What do you do?", "Clear it at once; exits must never be blocked",
      ["Leave it until the peak is over", "Put a sign saying 'exit behind'", "Lock the exit for safety"], "Blocked exits can cost lives."),
    Q("m", "What is the safe way to lift a heavy carton by hand?", "Bend the knees, keep the back straight and the load close",
      ["Bend the back and lift fast", "Twist while lifting", "Lift above the head at once"], "Good posture prevents back injuries."),
    Q("m", "Why use seals and gate passes for outgoing trucks?", "To make sure only approved goods leave and are not tampered with",
      ["To make trucks go faster", "To avoid making invoices", "To reduce the driver's pay"], "They are basic security controls."),
    Q("m", "A safety audit found 12 issues; 9 are closed. What share is still open?", "25%", ["75%", "33%", "3%"],
      "3 / 12 = 25%.", chk="F(12 - 9, 12) * 100"),
    Q("h", "A forklift nearly hits a picker in a blind corner. What is the best fix?",
      "Report it, add mirrors and walkways, and set corner speed and horn rules",
      ["Warn the picker in writing to be more careful when walking near that corner", "Ignore it since nobody was hurt", "Ban pickers from that aisle forever"], "Fix the cause, not just the person."),
    Q("h", "A food-grade warehouse finds signs of rats near packed goods. What should happen first?",
      "Isolate and inspect affected stock, call pest control and record it for QA",
      ["Ship the stock quickly before more damage happens to the cartons on the racks", "Spray chemicals directly on the food cartons", "Wait for the next monthly pest visit"],
      "Contamination risk must be contained and documented."),
])
QS["s8"] = ("whlead", [
    Q("e", "Productivity in picking is often measured as...", "Lines or units picked per person per hour",
      ["Salary per person per month", "Trucks per day per city", "Racks per square foot"], "It compares effort with output."),
    Q("e", "A shift handover should include...", "Open orders, pending issues, safety notes and stock problems",
      ["Only the time of handover", "Only the next shift's names", "Nothing; the system has it"], "Clear handovers stop dropped tasks."),
    Q("e", "A daily huddle is...", "A short team meeting on targets, safety and issues for the day",
      ["A full-day training class", "A monthly party", "A meeting with suppliers"], "5-10 minutes is enough."),
    Q("e", "Packers suggest moving the tape dispensers closer, saving a few seconds per order, and the team keeps making such small fixes every week. This approach is called...", "Kaizen",
      ["Cross-docking", "Wave planning", "Slotting"], "Kaizen is continuous small improvement by the people doing the work."),
    Q("m", "The warehouse must pick 6,000 lines a day. A picker does 75 lines an hour in an 8-hour shift. How many pickers are needed?", "10",
      ["8", "80", "12"], "6,000 / (75 x 8) = 10.", chk="F(6000, 75 * 8)"),
    Q("m", "Monthly warehouse cost is ₹9,00,000 and 30,000 orders were shipped. What is the cost per order?", "₹30", ["₹300", "₹3", "₹33"],
      "9,00,000 / 30,000 = 30.", chk="F(900000, 30000)"),
    Q("m", "Volume will double for 3 weeks before Diwali. What should you plan first?", "Extra staff and shifts from the forecast, plus training before the peak",
      ["Ask the current staff to work double shifts for all 3 weeks of the festival peak", "Stop taking orders during the peak", "Cancel all weekly offs without notice"], "Plan labour from forecast and productivity."),
    Q("m", "One picker is far below target for a week. What should a supervisor do first?", "Talk privately to find the cause, then coach or fix the issue",
      ["Put their name on the board as lowest performer in the daily huddle", "Remove them from the shift at once", "Ignore it until month end"], "Find the cause before acting."),
    Q("h", "Picks per hour rose 20% but order accuracy fell from 99.6% to 98.5%. What should you do?",
      "Find where errors come from and add checks, even if speed drops a little",
      ["Celebrate the speed gain and accept a few more errors as the price of growth", "Stop measuring accuracy", "Cut the number of pickers at once"], "Errors cost more than the speed gain."),
    Q("h", "Contract labour is 60% of the team and turnover is high. Which step helps most over time?",
      "Training, fair treatment, clear targets and a path to permanent roles",
      ["Hire new people every week and let them learn on the job without training", "Pay late to keep them longer", "Give the hardest tasks only to new joiners"],
      "Stable, trained teams make fewer errors."),
])
QS["s9"] = ("whproj", [
    Q("e", "Which data should your warehouse projects use?", "Made-up data, or public data, marked clearly",
      ["A client's real stock file from work", "Photos of a client warehouse taken without permission", "Customer names and addresses from an order list"],
      "Never share confidential data."),
    Q("m", "Which line about a cycle count project is strongest?", "Set ABC count frequencies for 500 SKUs and raised modelled accuracy from 95% to 99%",
      ["Did a detailed project about cycle counting using Excel, pivots and lookups", "Know how to count stock in a warehouse", "Interested in warehouse operations"], "It shows method and a measured result."),
    Q("m", "In an interview you show your layout plan. What should you explain first?", "The problem, the data you used, the change and its effect on walking or space",
      ["The drawing software you used", "How many colours are in the plan", "How long it took to draw"], "Lead with the problem and result."),
    Q("e", "What makes a manpower plan project convincing?", "Volumes, pick rates and the maths behind the number of staff",
      ["A long list of job titles", "Photos of staff at work", "A guess based on last year"], "Show the calculation."),
    Q("h", "The interviewer asks why you count A items monthly but C items yearly. What is the best answer?",
      "A items carry most value and risk, so frequent counts protect accuracy",
      ["Because C items never have errors, so counting them is a waste of time", "Because a friend suggested it", "Because counting A items is easier"], "Explain the reason with value and risk."),
])

TASKS = {
    "s1": ["Draw the flow and layout of a warehouse you know or a made-up one: docks, staging, storage, packing and dispatch, and mark where goods might wait.",
           "For 10 made-up SKUs, write the SKU code, unit of measure (piece, case, pallet) and how many pieces are in a case and a pallet."],
    "s2": ["Write a receiving checklist from truck arrival to GRN, including what to do for short, excess and damaged goods.",
           "Make a GRN register in Excel for 20 made-up deliveries: PO quantity, invoice quantity, received quantity, variance and reason."],
    "s3": ["Design a location code system for a made-up warehouse with 6 aisles, 10 bays and 5 levels, and label 20 SKUs into it with fast movers near dispatch.",
           "List storage rules for 5 product types (food, chemicals, pharma, electronics, heavy machinery parts): where, how high, what must be kept apart."],
    "s4": ["Make a cycle count plan for 300 made-up SKUs: ABC class, count frequency, counts per day and an accuracy calculation from sample results.",
           "From a made-up stock list with batches and expiry dates, write a near-expiry report and a FEFO pick order for 5 customer orders."],
    "s5": ["Compare order, batch and zone picking for a made-up warehouse with 300 small orders a day, and pick the method with reasons.",
           "Write a pick-pack-dispatch checklist that includes scanning, packing, labels, invoice, e-way bill and loading order."],
    "s6": ["Take a made-up WMS export and ERP stock list for 30 items, reconcile them in Excel and list the differences with likely causes.",
           "Write a one-page plan to train 10 staff on handheld scanners before a WMS go-live."],
    "s7": ["Do a 5S and safety walk of any space you can access (a store, a room, a workshop) and list 10 findings with fixes.",
           "Write a one-page safety talk for the start of a shift on forklift and pedestrian safety."],
    "s8": ["Build a manpower plan in Excel: daily lines forecast, pick rate, shift hours and pickers needed, for a normal week and a festival week.",
           "Design a daily KPI board for a shift: 5 KPIs with targets, and write how you would run a 10-minute huddle with it."],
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
