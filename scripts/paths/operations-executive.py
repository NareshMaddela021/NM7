#!/usr/bin/env python3
"""Operations Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/operations-executive.py            write both files
python3 scripts/paths/operations-executive.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "operations-executive"
TITLE = "Operations Executive"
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
SHEETS = web("Google Sheets help", "https://support.google.com/docs/")
ASQ = web("ASQ quality resources (lean, PDCA, root cause)", "https://asq.org/quality-resources")

S = []
S.append(step(1, "Business and operations basics", "1-2 weeks",
    [("Core", ["What an operations executive does", "How orders, stock and money flow", "Departments and hand-offs", "SOPs (standard operating procedures)",
               "Business email and phone etiquette", "Daily, weekly and monthly reports", "Business documents: PO, invoice, delivery challan"]),
     ("Advanced", ["Types of operations: back office, warehouse, service, e-commerce", "KPIs and SLAs", "Shift handover", "Attendance and shift rosters",
                   "Working with vendors"])],
    tips(["Learn the full journey of one order, from customer to cash, in your company or a company you know.", "Write down every step you do twice; that is your first SOP."],
         ["Keeping work in your head instead of a tracker.", "Promising timelines before checking with the team that does the work."],
         ["A handover note so clear the next shift needs no phone call", "Spotting a delay before the customer complains"]),
    [XL, web("Wharton: Introduction to Operations Management (Coursera, free to audit)", "https://www.coursera.org/learn/wharton-operations"),
     yt("Kevin Stratvert", "KevinStratvert"), yt("Deepak EduWorld", "DeepakEduWorld", "Hindi")],
    note="Operations jobs reward people who are organised, follow up without being asked and keep numbers right."))
S.append(step(2, "Excel and Google Sheets for operations", "2-3 weeks",
    [("Core", ["Accurate data entry", "SUMIFS and COUNTIFS", "VLOOKUP and XLOOKUP", "Pivot tables", "Conditional formatting", "Data validation and drop-downs",
               "Sharing and permissions in Google Sheets"]),
     ("Advanced", ["Daily MIS report", "Date and time calculations for TAT", "Charts for reports", "Power Query basics", "Google Forms for data collection"])],
    tips(["Use drop-downs for statuses so nobody types 'Dlivered'.", "Keep one master tracker; never email five versions of it."],
         ["Merged cells in data tables.", "Sharing sheets with customer data as 'anyone with the link'."],
         ["A tracker that turns overdue orders red on its own", "A daily report that needs only a refresh"]),
    [XL, SHEETS, yt("Leila Gharani", "LeilaGharani"), yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")],
    milestone="Operations Trainee, Back Office Executive"))
S.append(step(3, "Order and process management", "2 weeks",
    [("Core", ["Order-to-cash process", "Procure-to-pay process", "Purchase orders and GRN", "Invoices and credit notes", "Returns and refunds",
               "Turnaround time (TAT)", "Process checklists"]),
     ("Advanced", ["Process mapping", "Exception handling", "Escalation matrix", "ERP basics: Tally, SAP, Zoho", "Audit trails"])],
    tips(["Match PO, GRN and invoice before any supplier payment.", "Log every exception with a reason code so patterns show up."],
         ["Paying an invoice that does not match what was received.", "Fixing the same exception by hand every day without telling anyone."],
         ["Cutting order TAT by removing one hand-off", "An escalation matrix everyone actually follows"]),
    [web("TallyHelp (Tally Solutions)", "https://help.tallysolutions.com/"), web("Zoho Inventory help", "https://www.zoho.com/inventory/help/"),
     web("SAP Learning (free courses)", "https://learning.sap.com/"), yt("Tally Education", "TallySolutions")]))
S.append(step(4, "Inventory and warehouse basics", "2 weeks",
    [("Core", ["Stock in and stock out", "Stock register and cycle counts", "FIFO and FEFO", "Reorder level and safety stock", "Inventory turnover",
               "Warehouse layout and bin locations", "Dispatch and e-way bill basics"]),
     ("Advanced", ["ABC analysis", "Dead and slow-moving stock", "Shrinkage and stock reconciliation", "Barcodes and scanners", "Warehouse KPIs: fill rate and accuracy"])],
    tips(["Count a few items every day instead of everything once a year.", "Keep fast-moving items closest to packing."],
         ["Changing system stock to match a count without finding the reason.", "Mixing expired and fresh stock on one shelf."],
         ["A reorder alert that prevents a stock-out", "Finding the cause of a stock difference in an hour"]),
    [web("E-way bill system (GST)", "https://ewaybillgst.gov.in/"), web("Zoho Inventory help", "https://www.zoho.com/inventory/help/"), XL,
     yt("MyOnlineTrainingHub", "MyOnlineTrainingHub")]))
S.append(step(5, "Logistics and vendor coordination", "2 weeks",
    [("Core", ["Courier and transport partners", "Freight basics: FTL and PTL", "Tracking shipments", "Delivery TAT and SLAs", "Vendor onboarding",
               "Vendor follow-ups and payments", "Last-mile delivery"]),
     ("Advanced", ["Freight cost comparison", "Reverse logistics", "Vendor scorecards", "Negotiation basics", "Documents: LR, POD and invoices"])],
    tips(["Keep a vendor contact sheet with a backup person for each vendor.", "Compare couriers on total cost and on-time %, not rate alone."],
         ["Depending on a single courier for every route.", "Following up only after the customer complains."],
         ["Moving volume to a better courier with data", "A vendor scorecard that improves on-time delivery"]),
    [web("E-way bill system (GST)", "https://ewaybillgst.gov.in/"), web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), XL,
     yt("Leila Gharani", "LeilaGharani")],
    milestone="Operations Executive, Logistics Coordinator"))
S.append(step(6, "Quality and process improvement", "2 weeks",
    [("Core", ["5S", "PDCA", "Root cause analysis: 5 Whys", "Fishbone diagram", "Pareto analysis", "Error-proofing (poka-yoke)", "Kaizen"]),
     ("Advanced", ["Lean wastes (TIMWOOD)", "Six Sigma basics: DMAIC", "ISO 9001 awareness", "Measuring defect and error rates", "Standard work and SOP updates"])],
    tips(["Measure before and after every change, even with a simple tally.", "Ask the people doing the work what slows them down."],
         ["Blaming a person when the process allows the mistake.", "Fixing a problem once without updating the SOP."],
         ["A Pareto chart that shows where to focus", "A poka-yoke that stops a repeat error"]),
    [ASQ, web("ISO 9001 quality management (ISO)", "https://www.iso.org/iso-9001-quality-management.html"), yt("Gemba Academy", "GembaAcademy"),
     yt("Simplilearn", "SimplilearnOfficial")]))
S.append(step(7, "People, shifts and communication", "1-2 weeks",
    [("Core", ["Shift rosters", "Attendance and productivity tracking", "Briefing a team", "Handling escalations", "Writing clear updates",
               "Working with sales, finance and HR", "Time management"]),
     ("Advanced", ["Handling conflict", "Training new staff", "Safety at work", "Customer complaint handling", "Leading a small team"])],
    tips(["Start every shift with a 5-minute briefing: targets, priorities, issues.", "Put bad news in writing early, with a plan."],
         ["Skipping safety steps to meet a deadline.", "Arguing with a customer instead of solving the problem."],
         ["A roster that handles a peak day without chaos", "Turning an angry escalation into a thank-you mail"]),
    [web("Microsoft Office training (free)", "https://support.microsoft.com/en-us/training"), yt("CallCentreHelper", "CallCentreHelper"),
     yt("Ankur Warikoo", "warikoo", "Hindi")]))
S.append(step(8, "Operations metrics and reporting", "1-2 weeks",
    [("Core", ["OTIF (on time, in full)", "Order fill rate", "Productivity per person", "Cost per order", "Error and return rates", "Daily operations dashboard",
               "Root-cause notes in reports"]),
     ("Advanced", ["Capacity planning", "Forecast vs actual", "Budget vs actual costs", "Weekly business review", "Improvement tracker"])],
    tips(["Put three lines on top of every report: what changed, why, what next.", "Report the same KPIs the same way every week."],
         ["Sending numbers you have not checked against the source.", "Dashboards with 20 numbers and no targets."],
         ["A weekly review that leads to one clear action", "Planning staff for a sale day from capacity numbers"]),
    [web("Looker Studio help", "https://support.google.com/looker-studio"), XL, yt("Chandoo", "chandoo_"), yt("MyOnlineTrainingHub", "MyOnlineTrainingHub")],
    milestone="Operations Executive, Senior Operations Executive"))

PROJECTS = [
    {"id": "s9-daily-operations-mis-dashboard", "title": "Daily operations MIS dashboard",
     "brief": "An Excel or Google Sheets dashboard for a made-up e-commerce warehouse: orders, dispatch TAT, OTIF, returns and cost per order, with a 3-line summary."},
    {"id": "s9-sop-for-order-to-delivery", "title": "SOP for order to delivery",
     "brief": "Write an SOP, checklist and escalation matrix for a made-up D2C brand, from order received to delivery and returns."},
    {"id": "s9-inventory-control-sheet", "title": "Inventory control sheet",
     "brief": "A stock register for 50 SKUs with reorder alerts, ABC analysis and a cycle count reconciliation that explains every difference."},
    {"id": "s9-process-improvement-case", "title": "Process improvement case",
     "brief": "Pick a real delay (a canteen queue or college fee counter), measure it, find the root cause, try a fix and show before and after numbers."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Operations Executive (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up but realistic data: rupees, PIN codes, courier names, GST invoices.", "Show numbers before and after your change."],
                       ["Real company or customer data in shared files.", "Templates copied without changes."],
                       ["A 2-minute video of your dashboard updating", "A photo log of a 5S or queue fix"]),
          "resources": [XL, ASQ], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Situation -> Data -> Root cause -> Action -> Result -> Follow-up",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Excel practical test", "Process and situation questions", "Inventory and logistics basics",
                                            "Problem-solving case", "Explaining your own projects"])]),
          "tips": tips(["Prepare 3 stories of handling a problem with the framework.", "Practise a 20-minute Excel test: COUNTIFS, XLOOKUP, a pivot and a chart."],
                       ["Saying 'I am good at multitasking' with no example.", "Guessing numbers in a case without showing how."],
                       ["Explaining how you would handle a peak sale day", "Showing a tracker you built and use"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Keep daily work, orders and teams running smoothly: SOPs, Excel trackers, order and inventory processes, logistics and vendors, quality improvement, shifts and operations reports. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right work, right time, every time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, B.Com, BA, B.Sc) or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in back office, sales support or customer service", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs daily operations or a small team", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Back Office Executive, Operations Trainee, Warehouse Executive, Order Processing Executive and MIS roles. E-commerce, logistics and quick-commerce companies hire operations freshers in many cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Write and follow SOPs and handover notes", "Track orders and TAT in Excel and Google Sheets", "Run order, purchase and return processes",
               "Control stock with reorder levels and cycle counts", "Coordinate couriers and vendors with data", "Report OTIF, fill rate and cost per order"],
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
QS["s1"] = ("opbasic", [
    Q("e", "What does an operations executive mainly do?", "Keeps daily work such as orders, stock, vendors and reports running on time and correctly",
      ["Designs the company logo", "Files the company's income tax return alone", "Writes app code"], "Operations is about smooth, correct daily work."),
    Q("e", "What is an SOP?", "A written, step-by-step way to do a task the same correct way every time", ["A sales offer", "A software bug", "A salary slip"],
      "SOPs keep work consistent even when people change."),
    Q("e", "In purchasing, what does a purchase order (PO) do?", "It is the document a buyer sends a supplier to order goods at agreed prices",
      ["A bill sent to a customer", "A bank statement", "An employee ID card"], "The PO is the buyer's formal order."),
    Q("e", "An SLA (service level agreement) states...", "The service level promised, such as 'deliver within 48 hours'",
      ["The office address", "The CEO's targets", "The tax rate"], "SLAs set what 'on time' means."),
    Q("m", "When is a delivery challan used?", "When goods move without a sale invoice, for example stock sent to a branch or for job work",
      ["When paying salaries", "When filing an income tax return", "When booking a train ticket"], "It records goods moving without a sale."),
    Q("m", "Your shift ends with 40 orders pending. What should a good handover note include?", "Pending order IDs, status, reason, next action and owner",
      ["'Some orders pending'", "Nothing; the next shift will figure it out", "Only your working hours"], "The next shift should act without calling you."),
    Q("m", "Which is a useful KPI for an order processing team?", "Percentage of orders processed within 24 hours",
      ["Number of chairs in the office", "Colour of the uniform", "Number of emails received"], "A KPI measures the result that matters."),
    Q("m", "A vendor's delivery is late and a customer order depends on it. What should you do first?",
      "Call the vendor for a firm time, inform the affected team or customer, and look for a backup source",
      ["Wait quietly", "Cancel the customer order immediately", "Complain on social media"], "Get facts, warn early, and keep a plan B."),
    Q("h", "An order arrived at 10:30 AM Monday and was dispatched at 2:30 PM Tuesday. The warehouse runs 24 hours. What is the TAT in hours?", "28 hours",
      ["4 hours", "24 hours", "32 hours"], "24 hours to 10:30 AM Tuesday plus 4 more hours = 28.", chk="24 + 4"),
    Q("h", "Two managers give you urgent tasks with the same deadline. What is the best move?", "Tell both about the clash, share your plan and ask them to agree the priority",
      ["Do the easier one and stay quiet", "Do neither", "Ask a friend to do one secretly"], "Make the conflict visible early."),
])
QS["s2"] = ("opxl", [
    Q("e", "Which function counts how many orders have the status 'Pending'?", "COUNTIF", ["SUM", "TODAY", "LEN"], "COUNTIF counts cells that meet a condition."),
    Q("e", "Data validation in Excel helps you...", "Restrict entries, for example with a drop-down list of order statuses", ["Print faster", "Change the font", "Send emails"],
      "It stops typing mistakes at the source."),
    Q("e", "What can conditional formatting do in an order tracker?", "Highlight rows automatically, for example orders older than 2 days in red",
      ["Delete rows", "Encrypt the file", "Add a password"], "It makes problems visible at a glance."),
    Q("e", "In Google Sheets, a manager with 'Viewer' access can...", "See the sheet but not edit it", ["Edit every cell", "Delete the file", "Change the owner"],
      "Give the least access people need."),
    Q("m", "A1 has the order time 09:00 and B1 has the dispatch time 15:30 on the same day. What does =(B1-A1)*24 return?", "6.5",
      ["6.3", "630", "0.27"], "Excel stores time as a fraction of a day; x 24 gives hours: 6 hours 30 minutes = 6.5.", chk="F(15 * 60 + 30 - 9 * 60, 60)"),
    Q("m", "C2:C7 has Done, Pending, Done, Done, Pending, Cancelled. What does =COUNTIF(C2:C7,\"Done\") return?", "3", ["2", "6", "1"],
      "Three cells say Done.", chk="['Done', 'Pending', 'Done', 'Done', 'Pending', 'Cancelled'].count('Done')"),
    Q("m", "You need each order's courier name from a separate courier sheet, matched by order ID. Which function fits?", "XLOOKUP (or VLOOKUP)",
      ["SUMIF", "CONCAT", "ROUND"], "Lookups fetch matching values from another table."),
    Q("m", "1,150 of 1,250 orders were dispatched on time. What is the on-time percentage?", "92%", ["8%", "90%", "115%"],
      "1,150 / 1,250 = 92%.", chk="F(1150, 1250) * 100"),
    Q("h", "A2 has the order date 03-Mar-2026, a Tuesday. =WORKDAY(A2,3) skips Saturdays and Sundays. What date does it return?", "06-Mar-2026 (Friday)",
      ["09-Mar-2026 (Monday)", "05-Mar-2026 (Thursday)", "07-Mar-2026 (Saturday)"], "Three working days after Tuesday: Wednesday, Thursday, Friday.",
      chk="workday(date(2026, 3, 3), 3).day"),
    Q("h", "Daily orders arrive in 5 separate branch spreadsheets. Which Google Sheets function pulls a range from another spreadsheet into your summary?", "IMPORTRANGE",
      ["VLOOKUP alone", "TODAY", "PROPER"], "IMPORTRANGE links data across spreadsheets after you allow access."),
])
QS["s3"] = ("opproc", [
    Q("e", "What does order-to-cash cover?", "Taking a customer order through delivery, invoicing and collecting payment",
      ["Hiring to retiring", "Buying office chairs", "Building the website"], "It is the full journey from order to money in the bank."),
    Q("e", "A GRN (goods receipt note) records...", "Goods received from a supplier, with quantity and condition",
      ["Salaries paid", "Goods sold to customers", "Taxes filed"], "The GRN proves what actually arrived."),
    Q("e", "When is a credit note issued to a customer?", "When goods are returned or the customer was overcharged, reducing what they owe",
      ["When a new employee joins", "When stock is counted", "When a vendor is onboarded"], "It reduces the amount on an earlier invoice."),
    Q("e", "An escalation matrix shows...", "Who to contact at each level, and when, if an issue is not solved",
      ["Salary levels", "The office lift buttons", "Product prices"], "It stops issues from getting stuck."),
    Q("m", "Before paying a supplier, a three-way match compares...", "The purchase order, the goods receipt and the supplier invoice",
      ["Invoice, bank statement and salary slip", "PO, sales order and payslip", "Quotation, brochure and visiting card"], "Pay only for what was ordered and received."),
    Q("m", "A supplier invoice shows 120 units but the GRN shows 100 received. What should you do?",
      "Hold payment for the difference and raise it with the supplier and the purchase team",
      ["Pay for 120", "Pay for 110 as a compromise", "Ignore it and file the invoice"], "Never pay for goods not received."),
    Q("m", "Which of these is an exception in order processing?", "An order with a PIN code the courier cannot serve",
      ["A normal order delivered on time", "A paid invoice", "A filled timesheet"], "Exceptions need special handling and a reason code."),
    Q("m", "Why keep an audit trail in an ERP such as Tally or SAP?", "To see who changed what and when, which helps catch errors and fraud",
      ["To make the system slower", "To hide changes", "To print more paper"], "Audit trails make records trustworthy."),
    Q("h", "Which procure-to-pay sequence is right?", "Requisition -> PO -> GRN -> invoice check -> payment",
      ["Payment -> PO -> GRN -> invoice", "PO -> payment -> requisition -> GRN", "Invoice -> payment -> requisition -> PO"], "Need, order, receive, check, then pay."),
    Q("h", "Returns for one product rose from 4% to 9% in a month. What is the best first step?",
      "Read the return reasons and split them by size, batch, seller and courier to find the pattern",
      ["Stop selling all products", "Blame the courier", "Hide the return option"], "Find where the rise comes from before acting."),
])
QS["s4"] = ("opinv", [
    Q("e", "FIFO in stock means...", "First in, first out: the oldest stock is used or sold first", ["Fast items first out", "Final invoice, first order", "First item free"],
      "FIFO keeps stock from ageing on the shelf."),
    Q("e", "FEFO is used mostly for...", "Items with expiry dates, such as medicines and food: first expiry, first out", ["Furniture", "Steel rods", "Software licences"],
      "Whatever expires first goes out first."),
    Q("e", "What is a cycle count?", "Counting a small part of the stock regularly instead of all of it at once", ["Counting bicycles", "An annual party", "Counting cash only"],
      "Regular small counts catch errors early."),
    Q("e", "Safety stock is...", "Extra stock kept to cover demand spikes or late supplies", ["Stock kept in a safe", "Damaged stock", "Stock sold at a discount"],
      "It is a buffer against uncertainty."),
    Q("m", "Daily use is 40 units, supplier lead time is 5 days and safety stock is 60 units. What is the reorder level?", "260 units",
      ["200 units", "300 units", "100 units"], "Reorder level = daily use x lead time + safety stock = 200 + 60.", chk="40 * 5 + 60"),
    Q("m", "ABC analysis classifies items by...", "Their share of annual consumption value: A items are few but high value",
      ["Alphabetical order", "Colour", "Supplier name"], "Control A items most tightly."),
    Q("m", "Cost of goods sold for the year is ₹60 lakh and average inventory is ₹10 lakh. What is the inventory turnover?", "6 times",
      ["0.17 times", "10 times", "50 times"], "Turnover = COGS / average inventory = 60 / 10.", chk="F(60, 10)"),
    Q("m", "The system shows 500 units but the physical count finds 480. What should you do?",
      "Recount, check pending entries and movements, then record the difference with an approved reason",
      ["Write 500 on the count sheet", "Ignore the 20 units", "Buy 20 units quietly"], "Find the reason before adjusting stock."),
    Q("h", "Inventory turnover is 6 times a year. About how many days of stock does that mean, using 365 days?", "About 61 days",
      ["About 6 days", "About 30 days", "About 100 days"], "365 / 6 = 60.8 days.", chk="F(365, 6)"),
    Q("h", "In an e-commerce warehouse, many orders are packed late because pickers walk far for fast-moving items. What is the best layout fix?",
      "Keep fast-moving items near packing and dispatch", ["Store items alphabetically", "Put fast movers on top shelves at the back", "Mix all items randomly"],
      "Less walking means faster picking."),
])
QS["s5"] = ("oplog", [
    Q("e", "FTL in transport means...", "Full truck load: one shipment fills the truck", ["Fast transport line", "Free truck loading", "Final tax ledger"],
      "FTL is usually cheaper per kg for big loads."),
    Q("e", "POD stands for...", "Proof of delivery", ["Point of dispatch", "Price of delivery", "Purchase order document"], "The POD shows the customer received the goods."),
    Q("e", "What is reverse logistics?", "Moving goods back from customers, such as returns and replacements",
      ["Driving trucks backwards", "Shipping only to villages", "Importing goods"], "Returns need their own process and costs."),
    Q("e", "Last-mile delivery means...", "The final leg from a local hub to the customer's door", ["The last truck of the day", "Delivery over one mile only", "Shipping overseas"],
      "The last mile is often the costliest part."),
    Q("m", "Courier A charges ₹45 per kg. Courier B charges ₹40 per kg plus ₹50 per shipment. For a 12 kg shipment, which is cheaper and by how much?",
      "Courier B, by ₹10", ["Courier A, by ₹10", "Courier B, by ₹60", "They cost the same"], "A = ₹540; B = ₹480 + ₹50 = ₹530.", chk="45 * 12 - (40 * 12 + 50)"),
    Q("m", "A vendor scorecard usually tracks...", "On-time delivery, quality rejections, price and responsiveness",
      ["The vendor's office colour", "Their social media likes", "The owner's age"], "Score vendors on what affects your work."),
    Q("m", "Who issues an LR (lorry receipt)?", "The transporter, as a receipt for goods taken for transport",
      ["The customer's bank", "The GST officer", "The HR team"], "The LR is the transporter's acknowledgement."),
    Q("m", "A courier misses the promised date for 15% of orders this week. What should you do?",
      "Share the data with the courier, ask for a fix plan, and shift some volume to a backup partner if it continues",
      ["Do nothing", "Cancel all future orders without notice", "Tell customers it is their fault"], "Use data to push for improvement."),
    Q("h", "A truck carries 9 tonnes. You must ship 40 tonnes. What is the least number of trucks needed?", "5", ["4", "4.4", "6"],
      "40 / 9 = 4.4, and you cannot send part of a truck, so 5.", chk="-(-40 // 9)"),
    Q("h", "1,800 of 2,000 shipments arrived on time, but 50 of those on-time shipments were incomplete. What is OTIF?", "87.5%", ["90%", "92.5%", "97.2%"],
      "On time and in full = 1,800 - 50 = 1,750; 1,750 / 2,000 = 87.5%.", chk="F(1750, 2000) * 100"),
])
QS["s6"] = ("opqual", [
    Q("e", "The 5S method stands for...", "Sort, Set in order, Shine, Standardise, Sustain",
      ["Sell, Save, Ship, Store, Smile", "Speed, Safety, Service, Sales, Stock", "Start, Stop, Search, Send, Sign"], "5S keeps workplaces organised."),
    Q("e", "PDCA stands for...", "Plan, Do, Check, Act", ["Price, Demand, Cost, Audit", "Process, Data, Control, Action", "Plan, Deliver, Close, Archive"],
      "A simple loop for testing improvements."),
    Q("e", "Kaizen means...", "Small, continuous improvements by everyone", ["A big one-time change", "A Japanese tax", "A type of software"],
      "Many small changes add up."),
    Q("e", "What is poka-yoke?", "A simple design that prevents mistakes, such as a plug that fits only one way",
      ["A quality award", "A sales target", "A tool to count cash"], "Make the mistake impossible, not just forbidden."),
    Q("m", "A Pareto (80/20) analysis of complaints helps you...", "Find the few causes that create most of the problems",
      ["Treat all causes equally", "Count employees", "Plan holidays"], "Fix the biggest causes first."),
    Q("m", "Which is an example of the lean waste 'waiting'?", "Packed orders sit for 3 hours waiting for courier pickup",
      ["Training new staff", "Doing a safety check", "Serving a customer"], "Idle time adds no value."),
    Q("m", "Wrong items were sent in 30 of 1,500 orders. What is the error rate?", "2%", ["0.2%", "5%", "20%"], "30 / 1,500 = 2%.", chk="F(30, 1500) * 100"),
    Q("m", "In Six Sigma, DMAIC stands for...", "Define, Measure, Analyse, Improve, Control",
      ["Design, Make, Assemble, Inspect, Check", "Decide, Manage, Act, Inform, Close", "Data, Model, Audit, Invest, Collect"], "A structured improvement method."),
    Q("h", "Complaints this month: late delivery 120, damaged item 50, wrong item 20, rude staff 10. What share comes from the top cause?", "60%",
      ["50%", "40%", "80%"], "120 / 200 = 60%.", chk="F(120, 120 + 50 + 20 + 10) * 100"),
    Q("h", "After fixing a packing error, how do you make sure it stays fixed?", "Update the SOP, train the team, and keep tracking the error rate for some weeks",
      ["Fix it once and move on", "Punish the person who made it", "Stop measuring to avoid bad news"], "Control is the last step of any fix."),
])
QS["s7"] = ("oppeople", [
    Q("e", "A shift roster shows...", "Who works which shift on which day", ["The company's sales targets", "Product prices", "Courier rates"],
      "Rosters balance work and weekly offs."),
    Q("e", "What makes a good start-of-shift briefing?", "Short: today's targets, priorities, issues and safety reminders",
      ["A one-hour lecture", "Reading emails aloud", "Skipping it on busy days"], "Five focused minutes align the team."),
    Q("e", "When a customer complaint reaches you, what is the first step?", "Listen fully, acknowledge the problem and confirm the facts",
      ["Argue", "Transfer the call right away", "Promise anything to end the call"], "People calm down when they feel heard."),
    Q("e", "What makes an update email clear?", "A subject with the point, a short summary on top, then details and next steps",
      ["One long paragraph", "No subject", "Only attachments with no text"], "Busy readers read the top lines."),
    Q("m", "A packer packs 18 orders an hour. You need 1,080 orders packed in an 8-hour shift. How many packers do you need?", "8",
      ["7", "60", "10"], "1,080 / (18 x 8) = 7.5, so you need 8 people.", chk="-(-1080 // (18 * 8))"),
    Q("m", "Two team members argue on the floor about who should handle returns. What should you do?",
      "Calm things down, hear both privately, decide based on the roster and SOP, and follow up",
      ["Ignore it", "Take a side in public", "Report both to HR without talking to them"], "Settle it fairly and clearly."),
    Q("m", "A new joiner keeps making scanning errors. What is the best approach?",
      "Re-train on the SOP, pair them with a senior for a few days and track their error rate",
      ["Shout at them", "Remove them from the team at once", "Hide the errors in reports"], "Most new-joiner errors are training gaps."),
    Q("m", "12 of 60 staff are absent on a peak sale day. What should you do first?",
      "Re-plan work: move people to the most critical tasks, call standby staff and warn your manager of the risk",
      ["Do nothing", "Cancel all orders", "Wait and see"], "Protect the most important work first."),
    Q("h", "Team A packed 2,400 orders with 10 people in 8 hours. Team B packed 1,620 orders with 6 people in 8 hours. Which team is more productive per person-hour?",
      "Team B (33.75 vs 30 orders per person-hour)", ["Team A (30 vs 27)", "They are equal", "Team A (240 vs 270)"],
      "A = 2,400 / 80 = 30; B = 1,620 / 48 = 33.75.", chk="F(1620, 6 * 8)"),
    Q("h", "A senior colleague asks you to skip a safety step to meet a dispatch deadline. What should you do?",
      "Refuse politely, explain the risk and escalate to your manager to find another way",
      ["Skip it quietly", "Skip it just this once", "Ask a junior to do it instead"], "Safety comes before deadlines."),
])
QS["s8"] = ("opkpi", [
    Q("e", "OTIF stands for...", "On time, in full", ["Order taken, invoice filed", "Only transport in focus", "Online tracking, instant feedback"],
      "An order counts only if it is both on time and complete."),
    Q("e", "Order fill rate means...", "The share of ordered quantity you could supply from stock", ["How full the truck is", "Water filled in tanks", "The fuel bill"],
      "Low fill rate means lost or delayed sales."),
    Q("e", "A weekly business review mainly covers...", "Key metrics against targets, problems, causes and actions",
      ["Birthday plans", "Only good news", "The lunch menu"], "It turns numbers into actions."),
    Q("e", "Budget vs actual helps you...", "See where spending is above or below plan and why", ["Set salaries", "Write SOPs", "Track couriers"],
      "Variances point to problems early."),
    Q("m", "Monthly operations cost is ₹4,50,000 for 15,000 orders. What is the cost per order?", "₹30", ["₹3", "₹300", "₹33"],
      "4,50,000 / 15,000 = ₹30.", chk="F(450000, 15000)"),
    Q("m", "Customers ordered 5,000 units and you shipped 4,600. What is the fill rate?", "92%", ["8%", "96%", "108.7%"],
      "4,600 / 5,000 = 92%.", chk="F(4600, 5000) * 100"),
    Q("m", "A dashboard shows dispatch TAT went from 20 to 30 hours. What should the summary say?",
      "TAT rose 50%, the main cause found, and the action with an owner and date", ["TAT went up", "Everything is fine", "Only the chart, no words"],
      "State the change, the cause and the action."),
    Q("m", "A warehouse has 6 packing stations, each packing 25 orders an hour, for a 10-hour day. What is the maximum orders a day?", "1,500",
      ["150", "250", "600"], "6 x 25 x 10 = 1,500.", chk="6 * 25 * 10"),
    Q("h", "The forecast for the week was 10,000 orders and the actual was 11,500. What is the forecast error as a percentage of actual, rounded?", "13%",
      ["15%", "87%", "11.5%"], "1,500 / 11,500 = 13.04%.", chk="F(1500, 11500) * 100"),
    Q("h", "Operations costs are 12% over budget this month. What is the best first analysis?",
      "Split the cost by category and compare with volume; check whether more orders explain it before cutting",
      ["Cut staff at once", "Ignore it", "Ask finance to change the budget"], "Higher volume can justify higher cost."),
])
QS["s9"] = ("opproj", [
    Q("e", "What makes an operations project convincing?", "A real process, clear before and after numbers, and the steps you took",
      ["A long theory essay", "Only photos of a warehouse", "An SOP copied from the internet"], "Show the change you made and its effect."),
    Q("m", "Which line about an operations project is strongest?", "Cut a college fee counter queue from 25 to 10 minutes with tokens and a UPI QR code; measured over 2 weeks",
      ["Did a process improvement project", "Know lean", "Interested in operations"], "Specific numbers make it believable."),
    Q("e", "What data should your dashboard project use?", "Made-up but realistic data, with a note on how it was made",
      ["A company's real customer list", "Data copied from a friend's employer", "No data at all"], "Never share real customer data."),
    Q("m", "How should you explain your SOP project in an interview?", "Situation -> data -> root cause -> action -> result -> follow-up",
      ["Read the SOP aloud", "Show only the cover page", "Talk only about Excel"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your inventory sheet would work with 10,000 SKUs. What is the best answer?",
      "Explain what changes: an ERP or database, barcode scans, ABC-based counts and automatic alerts",
      ["It would work the same with no changes", "Say you never thought about it", "Say large companies do not need trackers"], "Show you know how scale changes the tools."),
])

TASKS = {
    "s1": ["Write an SOP with 10 steps and a checklist for processing a return in a made-up online clothing store.",
           "Make a shift handover template in Google Sheets with pending items, reasons, owners and next actions, and fill it with 10 sample rows."],
    "s2": ["Build an order tracker in Excel with 200 sample rows: drop-down statuses, TAT in hours, red highlight for orders older than 48 hours and a COUNTIFS summary by status.",
           "Make a Google Form for daily dispatch entries from 3 warehouses, link it to a Sheet and build a pivot summary by warehouse and day."],
    "s3": ["Draw the order-to-cash process of a made-up D2C brand with each team's steps and the documents used (order, invoice, e-way bill, POD).",
           "Create a three-way match sheet for 20 sample purchases and flag every mismatch between PO, GRN and invoice."],
    "s4": ["Make a stock register for 50 SKUs with opening stock, receipts, issues and closing stock, plus a reorder alert column.",
           "Do an ABC analysis of the same 50 SKUs by annual value and write how often you would count A, B and C items."],
    "s5": ["Compare 3 courier or transport options for a made-up 50 kg shipment from Jaipur to Bengaluru: rate, extra charges, delivery days and your pick.",
           "Build a vendor scorecard for 5 made-up suppliers with on-time %, rejection % and a total score, and write a short note to the weakest one."],
    "s6": ["Do a 5S of your desk or a shared shelf at home or college; take before and after photos and write the standard you set.",
           "Take a small recurring problem (a late college bus, a long canteen queue), collect a week of data, and make a Pareto chart, a 5 Whys and a PDCA plan."],
    "s7": ["Build a weekly shift roster in Google Sheets for 12 staff across 2 shifts with weekly offs, and add a productivity sheet (orders per person-hour).",
           "Role-play 3 escalations with a friend (late delivery, wrong item, rude delivery agent), write what you said and what you would improve."],
    "s8": ["Build a one-page daily operations dashboard in Excel or Looker Studio: orders, OTIF, fill rate, TAT, returns and cost per order with targets.",
           "Write a weekly business review note from your dashboard: 3 numbers that moved, why, and the actions with owners."],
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
                got = F(eval(c, {"F": F, "date": date, "workday": workday}))  # noqa: S307 - our own constant expressions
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
