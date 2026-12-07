#!/usr/bin/env python3
"""Supply Chain Analyst: writes the roadmap and quiz JSON.

python3 scripts/paths/supply-chain-analyst.py            write both files
python3 scripts/paths/supply-chain-analyst.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "supply-chain-analyst"
TITLE = "Supply Chain Analyst"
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
RUTGERS = web("Supply Chain Management Specialization (Rutgers, Coursera, free to audit)", "https://www.coursera.org/specializations/supply-chain-management")
MITX = web("MITx MicroMasters in Supply Chain Management (edX, free to audit)", "https://www.edx.org/masters/micromasters/mitx-supply-chain-management")
ASCM = web("ASCM (APICS): supply chain standards and certifications", "https://www.ascm.org/")

S = []
S.append(step(1, "Supply chain fundamentals", "2 weeks",
    [("Core", ["What a supply chain is", "Plan, source, make, deliver, return", "Supply chain roles and teams", "Push vs pull", "The bullwhip effect",
               "Lead time", "Key documents: PO, GRN, invoice, e-way bill"]),
     ("Advanced", ["SCOR model overview", "Supply chains in FMCG, pharma, e-commerce and auto", "Incoterms 2020 basics", "Make-to-stock vs make-to-order",
                   "Supply chain risk"])],
    tips(["Trace one product you buy from raw material to shelf.", "Learn the words planners use daily: lead time, MOQ, fill rate, days of cover."],
         ["Treating supply chain as only trucks and warehouses.", "Ignoring how sales promotions change demand."],
         ["Explaining the bullwhip effect with a real Indian example", "Knowing who carries risk under common Incoterms"]),
    [RUTGERS, MITX, ASCM, yt("Leila Gharani", "LeilaGharani")],
    note="Supply chain analysts turn sales, stock and supplier data into decisions on what to buy, make and move."))
S.append(step(2, "Excel and analytics for supply chain", "3 weeks",
    [("Core", ["SUMIFS, COUNTIFS and XLOOKUP", "Pivot tables", "Charts", "Cleaning ERP exports", "Percentages and growth", "What-if analysis and Goal Seek",
               "Solver basics"]),
     ("Advanced", ["Power Query", "Dynamic arrays", "Dashboards", "Scenario planning", "Model design with an assumptions sheet"])],
    tips(["Keep all assumptions (lead time, service level, costs) on one sheet.", "Check totals against the ERP export before any analysis."],
         ["Hard-coding lead times inside formulas.", "One giant sheet with raw data, maths and charts mixed up."],
         ["A Solver model that picks the cheapest shipping plan", "A scenario sheet leadership can play with"]),
    [XL, web("Power Query documentation (Microsoft)", "https://learn.microsoft.com/en-us/power-query/"), yt("Leila Gharani", "LeilaGharani"),
     yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")]))
S.append(step(3, "Demand forecasting and planning", "3 weeks",
    [("Core", ["Why forecasts matter", "Moving average", "Weighted moving average", "Exponential smoothing", "Seasonality and trend",
               "Forecast accuracy: MAPE and bias", "S&OP basics"]),
     ("Advanced", ["Forecasting promotions and festivals", "Forecasting by SKU, region and channel", "Linear regression basics", "Collaborative forecasting with sales",
                   "Forecasting with Python pandas"])],
    tips(["Always test a forecast on past months you hid from the model.", "Track bias, not just accuracy; always-high forecasts fill warehouses."],
         ["Copying last year's numbers without checking festival dates.", "Forecasting thousands of SKUs one by one by hand."],
         ["Planning a Diwali build-up from past patterns", "Explaining a forecast miss in one slide"]),
    [MITX, web("pandas documentation", "https://pandas.pydata.org/docs/"), web("Statistics and probability (Khan Academy)", "https://www.khanacademy.org/math/statistics-probability"),
     yt("StatQuest", "statquest"), yt("CampusX", "campusx-official", "Hindi")],
    milestone="Demand Planning Associate"))
S.append(step(4, "Inventory management", "3 weeks",
    [("Core", ["Inventory types: raw, WIP, finished", "Reorder point", "Safety stock", "EOQ (economic order quantity)", "ABC and XYZ analysis",
               "Inventory turnover and days of cover", "Stock-outs and fill rate"]),
     ("Advanced", ["Service level and the safety stock formula", "Slow-moving and obsolete stock", "Multi-location inventory", "Vendor-managed inventory",
                   "Inventory carrying cost"])],
    tips(["Set different policies for A, B and C items instead of one rule for all.", "Show stock in days of cover, not only units."],
         ["Raising safety stock everywhere after one stock-out.", "Ignoring dead stock because it is 'already paid for'."],
         ["Cutting stock while keeping fill rate", "Spotting obsolete stock before it expires"]),
    [RUTGERS, ASCM, XL, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(5, "Procurement and supplier management", "2 weeks",
    [("Core", ["Procure-to-pay process", "RFQs and quotation comparison", "Purchase orders", "Supplier selection criteria", "Total cost of ownership",
               "Supplier scorecards", "Contracts and rate agreements"]),
     ("Advanced", ["Spend analysis", "Negotiation basics", "Supplier risk and dual sourcing", "GeM portal for government buying", "GST input tax credit basics for buyers"])],
    tips(["Compare suppliers on landed cost, quality and lead time, not price alone.", "Review your top suppliers every quarter with data."],
         ["Depending on a single supplier for a critical part.", "Choosing the cheapest quote without checking rejections."],
         ["A spend analysis that finds savings in a week", "A second source ready before a crisis"]),
    [RUTGERS, web("GeM (Government e-Marketplace)", "https://gem.gov.in/"), web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"),
     web("SAP Learning (free courses)", "https://learning.sap.com/")]))
S.append(step(6, "Logistics, warehousing and transport", "2 weeks",
    [("Core", ["Warehouse flow: inbound, storage, picking, dispatch", "Transport modes: road, rail, sea, air", "FTL and PTL", "Freight cost per unit",
               "Distribution network basics", "3PL partners", "E-way bill basics"]),
     ("Advanced", ["Route planning", "Cross-docking", "Last-mile delivery", "Reverse logistics", "Container shipping basics (TEU)"])],
    tips(["Measure freight per unit or per kg, so different loads compare fairly.", "Visit a warehouse; watch how picking really happens."],
         ["Cutting freight cost in a way that adds days and stock-outs.", "Ignoring volumetric weight on light, bulky goods."],
         ["A network option that cuts both cost and delivery days", "Finding a cross-dock opportunity in flow data"]),
    [RUTGERS, web("E-way bill system (GST)", "https://ewaybillgst.gov.in/"),
     web("ICC: Incoterms rules", "https://iccwbo.org/business-solutions/incoterms-rules/"), MITX]))
S.append(step(7, "ERP, SQL and BI tools", "3 weeks",
    [("Core", ["ERP basics", "SAP MM overview: material master, PO, goods receipt", "SQL: SELECT, WHERE, GROUP BY", "SQL JOINs", "Power BI basics",
               "Supply chain dashboards", "Data quality checks"]),
     ("Advanced", ["SAP IBP awareness", "Window functions for running totals", "DAX basics", "pandas for supply chain data", "Automating weekly reports"])],
    tips(["Learn to pull your own data with SQL instead of waiting for IT.", "Build one dashboard with 5 KPIs before trying 20."],
         ["Trusting ERP data without checking duplicates and units.", "Dashboards with no targets or definitions."],
         ["A weekly report that refreshes itself", "Joining PO and receipt tables to find late suppliers"]),
    [web("SAP Learning (free courses)", "https://learning.sap.com/"), web("SQL Tutorial (Mode)", "https://mode.com/sql-tutorial/"),
     web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi"), yt("Guy in a Cube", "GuyInACube"),
     yt("Alex The Analyst", "AlexTheAnalyst")]))
S.append(step(8, "KPIs, optimisation and growth", "2 weeks",
    [("Core", ["OTIF", "Fill rate", "Forecast accuracy as a KPI", "Inventory days and turns", "Cash-to-cash cycle", "Cost to serve", "Perfect order rate"]),
     ("Advanced", ["Network optimisation with Solver", "Sustainability and carbon in logistics", "Control tower basics",
                   "Certifications: ASCM CPIM and CSCP", "Presenting analysis to leadership"])],
    tips(["Lead every analysis with the answer and its rupee impact.", "Check that a KPI gain in one place is not a loss elsewhere."],
         ["Reporting OTIF without saying how it is measured.", "Chasing low freight cost while stock-outs rise."],
         ["Linking stock decisions to cash for the CFO", "A 5-slide story that gets a decision"]),
    [ASCM, MITX, XL, yt("Leila Gharani", "LeilaGharani")],
    milestone="Supply Chain Analyst, Inventory Analyst"))

PROJECTS = [
    {"id": "s9-demand-forecast-for-an-fmcg-sku", "title": "Demand forecast for an FMCG SKU",
     "brief": "Use 24 months of made-up sales with a Diwali peak; compare moving average and exponential smoothing on held-out months by MAPE and recommend one."},
    {"id": "s9-inventory-policy-for-100-skus", "title": "Inventory policy for 100 SKUs",
     "brief": "Do ABC-XYZ analysis, then set safety stock, reorder points and EOQ, and list the SKUs with the highest stock-out risk."},
    {"id": "s9-supplier-scorecard-and-spend-analysis", "title": "Supplier scorecard and spend analysis",
     "brief": "From made-up PO data, show spend by category and supplier, build a weighted scorecard and suggest 3 savings ideas with rupee values."},
    {"id": "s9-supply-chain-kpi-dashboard", "title": "Supply chain KPI dashboard",
     "brief": "A Power BI dashboard with OTIF, fill rate, inventory days and freight cost per kg by region, with a one-page summary."},
]
S.append({"n": 9, "title": "Projects", "time": "4-5 weeks", "milestone": "Supply Chain Analyst (entry level)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up but realistic data: SKUs, rupees, Indian cities, festival peaks.", "End each project with a decision and its cost or service impact."],
                       ["Real company prices or supplier data in shared files.", "Charts with no recommendation."],
                       ["A short video explaining your method and result", "A sensitivity table: what if lead time doubles?"]),
          "resources": [XL, web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Question -> Data -> Method -> Numbers -> Insight -> Recommendation -> Risk",
          "groups": groups(10, [("Rounds", ["Excel test", "SQL and data round", "Forecasting and inventory case", "Procurement and logistics scenarios",
                                            "Guesstimate or case study", "Explaining your own projects"])]),
          "tips": tips(["Practise safety stock, EOQ and reorder point maths until it is quick.", "Explain each project with the framework in 3 minutes."],
                       ["Formulas you cannot explain in plain words.", "Recommending cost cuts without checking service levels."],
                       ["Linking an inventory decision to working capital", "Answering 'what would you check first?' with a clear order"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Use data to plan stock, buying and delivery: demand forecasting, inventory policy, procurement, logistics, SAP and SQL, Power BI and supply chain KPIs. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right stock, right place, right cost.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Engineering, B.Com, BBA or MBA (operations) graduate", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in purchase, stores, logistics or MIS", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already plans stock or buying at work", "time": "2-3 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: few companies hire Supply Chain Analysts straight from college. Start as Supply Chain Trainee, Inventory Analyst, Procurement Executive, Logistics Executive or Demand Planning Associate; FMCG, pharma, e-commerce and manufacturing companies hire for these.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Forecast demand and measure accuracy", "Set safety stock, reorder points and EOQ", "Compare suppliers on total cost and performance",
               "Plan freight and distribution with data", "Pull data with SQL and build Power BI dashboards", "Report OTIF, fill rate and inventory days to leadership"],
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



PO_SQL = ("CREATE TABLE po(id INTEGER, supplier TEXT, item TEXT, qty INTEGER, rate INTEGER, on_time INTEGER);"
          "INSERT INTO po VALUES (1,'Shree Packaging','Carton',1000,12,1),(2,'Apex Plastics','Bottle',5000,3,0),(3,'Shree Packaging','Label',8000,1,1),"
          "(4,'Apex Plastics','Cap',5000,1,1),(5,'Nova Chemicals','Resin',200,90,0),(6,'Shree Packaging','Carton',1500,12,0);")
PO = ("Table po (id, supplier, item, qty, rate, on_time where 1 = yes): (1, Shree Packaging, Carton, 1000, 12, 1), (2, Apex Plastics, Bottle, 5000, 3, 0), "
      "(3, Shree Packaging, Label, 8000, 1, 1), (4, Apex Plastics, Cap, 5000, 1, 1), (5, Nova Chemicals, Resin, 200, 90, 0), (6, Shree Packaging, Carton, 1500, 12, 0).")

QS = {}
QS["s1"] = ("scbase", [
    Q("e", "Which are the main stages of a supply chain?", "Plan, source, make, deliver and return",
      ["Hire, train, pay and retire", "Design, code, test and deploy", "Advertise, sell, bill and close"], "These are the SCOR model's core processes."),
    Q("e", "In supply chain terms, lead time is...", "The time between placing an order and receiving it",
      ["The time a leader works", "The time to make a sales call", "The age of the stock"], "Longer lead times need more stock to cover them."),
    Q("e", "What is the bullwhip effect?", "Small changes in customer demand turning into bigger swings in orders further up the chain",
      ["A sales technique", "A truck accident", "A warehouse safety rule"], "Each stage over-reacts to the one below it."),
    Q("e", "A make-to-order business...", "Starts making the product only after a customer order arrives",
      ["Makes everything in advance", "Never takes orders", "Only resells imported goods"], "Custom furniture is a common example."),
    Q("m", "Which is an example of a pull system?", "Production triggered by actual customer demand, like a cafe making coffee after an order",
      ["Making 6 months of stock from a forecast", "Sending the same stock to every store", "Producing as much as the plant can"], "Pull reacts to real demand."),
    Q("m", "Under Incoterms 2020, EXW (Ex Works) means...", "The buyer collects the goods at the seller's premises and takes on almost all costs and risks from there",
      ["The seller delivers to the buyer's door with duties paid", "The seller pays freight to the destination port", "The goods are free of tax"],
      "EXW puts the most responsibility on the buyer."),
    Q("m", "Which document must usually travel with goods moved by road in India when the consignment value is above the GST threshold?", "E-way bill",
      ["Payslip", "Air waybill", "Form 16"], "The e-way bill is generated on the GST e-way bill system."),
    Q("m", "Demand for sweets and gift packs rises sharply before Diwali. Which supply chain action fits?",
      "Build stock early from last year's pattern and confirm supplier and transport capacity",
      ["Wait for orders before buying anything", "Cut stock before Diwali", "Ignore past data"], "Seasonal peaks need early planning."),
    Q("h", "A distributor sees retailer orders swing 40% while consumer sales vary only 5%. What is the best fix?",
      "Share real sell-out data along the chain and plan from it, with smaller and more frequent orders",
      ["Order more every time to be safe", "Stop talking to retailers", "Change prices at random"], "Shared demand data reduces the bullwhip effect."),
    Q("h", "Under Incoterms 2020 CIF (Cost, Insurance and Freight), when does risk pass from seller to buyer?",
      "When the goods are loaded on board the ship at the port of shipment",
      ["When the goods reach the buyer's warehouse", "When the buyer pays", "When the goods clear customs at destination"],
      "The seller pays freight and insurance to the destination port, but risk passes at loading."),
])
QS["s2"] = ("scxl", [
    Q("e", "Which Excel tool finds the values that minimise total cost under constraints?", "Solver", ["Spell check", "Freeze panes", "Format painter"],
      "Solver is a free Excel add-in for optimisation."),
    Q("e", "Which function returns the supplier name for an item code from a master sheet?", "XLOOKUP", ["SUM", "LEN", "NOW"], "Lookups join data from two tables."),
    Q("e", "In a pivot of shipments, Region in Rows and Freight in Values shows...", "Total freight by region",
      ["A list of trucks", "Freight per day only", "Nothing until you write a macro"], "Pivots group and total in a few clicks."),
    Q("e", "Why keep assumptions such as lead time and service level on one sheet?", "You change them in one place and the whole model updates",
      ["It makes the file bigger", "Excel requires it", "It hides the numbers"], "It makes models easy to check and change."),
    Q("m", "Freight was ₹2,40,000 for 60,000 kg. What is the freight cost per kg?", "₹4", ["₹40", "₹0.25", "₹2.40"], "2,40,000 / 60,000 = ₹4.",
      chk="F(240000, 60000)"),
    Q("m", "A2:A6 has Mumbai, Delhi, Mumbai, Pune, Mumbai and B2:B6 has 50, 80, 30, 20, 40. What does =AVERAGEIF(A2:A6,\"Mumbai\",B2:B6) return?", "40",
      ["120", "44", "50"], "(50 + 30 + 40) / 3 = 40.", chk="F(50 + 30 + 40, 3)"),
    Q("m", "Units sold fell from 2,000 to 1,600. What is the change?", "-20% (a 20% fall)", ["-25% (a 25% fall)", "20% rise", "-400%"],
      "(1,600 - 2,000) / 2,000 = -20%.", chk="F(1600 - 2000, 2000) * 100"),
    Q("m", "You want to see profit for 5 different freight rates at once. Which tool fits?", "A data table (What-If Analysis)", ["Goal Seek", "Freeze panes", "Sort"],
      "Data tables show many inputs side by side; Goal Seek finds one input."),
    Q("h", "B2:B4 has units 100, 200, 50 and C2:C4 has unit costs 10, 5, 20. What does =SUMPRODUCT(B2:B4,C2:C4) return?", "3000",
      ["385", "350", "35"], "100 x 10 + 200 x 5 + 50 x 20 = 3,000.", chk="100 * 10 + 200 * 5 + 50 * 20"),
    Q("h", "Profit = units x (₹50 - ₹30) - ₹40,000 fixed cost. What number of units makes profit zero (the Goal Seek answer)?", "2,000",
      ["800", "1,333", "4,000"], "40,000 / 20 = 2,000 units.", chk="F(40000, 50 - 30)"),
])
QS["s3"] = ("scfcst", [
    Q("e", "A 3-month moving average forecast uses...", "The average of the last 3 months' actual demand",
      ["Only last month's demand", "The highest of the 3 months", "Next year's budget"], "It smooths out noise."),
    Q("e", "Seasonality means...", "A pattern that repeats at the same time each year, like umbrellas in the monsoon",
      ["A one-time spike", "Random noise", "A permanent rise"], "Seasonal items need season-aware forecasts."),
    Q("e", "S&OP stands for...", "Sales and operations planning", ["Stock and order processing", "Supply and output pricing", "Store and outlet planning"],
      "A monthly process to align demand and supply plans."),
    Q("e", "Forecast bias means...", "Forecasts are consistently too high or too low",
      ["Forecasts are always perfect", "The forecaster dislikes a product", "The data has no errors"], "Bias is a pattern, not random error."),
    Q("m", "Demand for the last 3 months was 120, 150 and 180. What is the 3-month moving average forecast for next month?", "150",
      ["180", "165", "450"], "(120 + 150 + 180) / 3 = 150.", chk="F(120 + 150 + 180, 3)"),
    Q("m", "Weights are 0.5 for the latest month, 0.3 for the one before and 0.2 for the oldest. Demand was 180 (latest), 150 and 120. What is the weighted moving average forecast?",
      "159", ["150", "165", "180"], "0.5 x 180 + 0.3 x 150 + 0.2 x 120 = 90 + 45 + 24 = 159.", chk="F(5, 10) * 180 + F(3, 10) * 150 + F(2, 10) * 120"),
    Q("m", "Exponential smoothing: last forecast 200, actual 240, alpha 0.3. What is the new forecast?", "212", ["228", "240", "220"],
      "200 + 0.3 x (240 - 200) = 212.", chk="200 + F(3, 10) * (240 - 200)"),
    Q("m", "What is the best way to forecast a festival promotion?", "Add an uplift to the baseline forecast using past promotions, and agree it with sales",
      ["Ignore the promotion", "Double every SKU's forecast", "Use only last week's sales"], "Baseline plus uplift, checked with sales."),
    Q("h", "Actual demand was 100 and 200; the forecasts were 90 and 250. What is the MAPE?", "17.5%", ["20%", "15%", "35%"],
      "Errors are 10% and 25%; their average is 17.5%.", chk="(F(10, 100) + F(50, 200)) / 2 * 100"),
    Q("h", "An SKU's forecast was above actual in 10 of the last 12 months. What does this suggest, and what is the risk?",
      "Positive bias (over-forecasting), leading to excess stock and blocked cash",
      ["No bias; it is random", "Under-forecasting, causing stock-outs", "Perfect accuracy"], "Consistent over-forecasting builds stock."),
])
QS["s4"] = ("scinv", [
    Q("e", "WIP inventory is...", "Partly finished goods still in production", ["Finished goods in the store", "Raw material at the supplier", "Damaged goods"],
      "Work in progress sits between raw material and finished goods."),
    Q("e", "A stock-out happens when...", "An item is not available to meet demand",
      ["Too much stock is stored", "Stock is moved to a new warehouse", "Stock is audited"], "Stock-outs lose sales and trust."),
    Q("e", "XYZ analysis groups items by...", "How steady or variable their demand is", ["Their price", "Their supplier's name", "Their colour"],
      "X is steady, Z is erratic."),
    Q("e", "Inventory carrying cost includes...", "Storage, insurance, money tied up, damage and obsolescence",
      ["Only the purchase price", "Sales commission", "Advertising"], "Holding stock is never free."),
    Q("m", "EOQ = square root of (2DS / H). Annual demand D is 12,000 units, order cost S is ₹500 and holding cost H is ₹30 per unit per year. What is the EOQ?",
      "About 632 units", ["About 400 units", "About 20,000 units", "About 1,265 units"], "2 x 12,000 x 500 / 30 = 4,00,000; its square root is about 632.",
      chk="(2 * 12000 * 500 / 30) ** 0.5"),
    Q("m", "Stock is 9,000 units and average daily sales are 300 units. How many days of cover is that?", "30 days", ["3 days", "270 days", "33 days"],
      "9,000 / 300 = 30.", chk="F(9000, 300)"),
    Q("m", "Customers ordered 2,000 units and you supplied 1,850 from stock. What is the fill rate?", "92.5%", ["7.5%", "95%", "108.1%"],
      "1,850 / 2,000 = 92.5%.", chk="F(1850, 2000) * 100"),
    Q("m", "Which items deserve the tightest control and most frequent review?", "A items (high value)", ["C items", "Items with the longest names", "Only new items"],
      "A few A items hold most of the value."),
    Q("h", "Safety stock = z x standard deviation of daily demand x square root of lead time. z = 1.65, standard deviation = 40 units a day, lead time = 9 days. What is the safety stock?",
      "198 units", ["594 units", "66 units", "360 units"], "1.65 x 40 x 3 = 198.", chk="F(165, 100) * 40 * 3"),
    Q("h", "Raising the service level from 95% to 99% usually...", "Needs a lot more safety stock, because each extra point costs more than the last",
      ["Needs less stock", "Has no effect on stock", "Halves the carrying cost"], "The z value rises steeply near 100%."),
])
QS["s5"] = ("scproc", [
    Q("e", "What is an RFQ?", "A request for quotation sent to suppliers to get prices and terms", ["A receipt for goods", "A refund form", "A rating of employees"],
      "RFQs let you compare suppliers fairly."),
    Q("e", "Total cost of ownership includes...", "Price plus freight, quality losses, maintenance and other costs over the life of the purchase",
      ["Only the invoice price", "Only GST", "Only the salesperson's commission"], "The cheapest price is not always the lowest cost."),
    Q("e", "Dual sourcing means...", "Buying an item from two suppliers to reduce risk", ["Paying twice", "Buying from your own company", "Ordering twice the quantity"],
      "A second source protects supply."),
    Q("e", "GeM (Government e-Marketplace) is used for...", "Government buying of goods and services online", ["Private social media ads", "Filing income tax", "Booking trains"],
      "Suppliers to government departments register on GeM."),
    Q("m", "Supplier A quotes ₹100 a unit plus ₹8 freight a unit. Supplier B quotes ₹105 a unit with freight included. Which has the lower landed cost and by how much?",
      "Supplier B, by ₹3", ["Supplier A, by ₹5", "Supplier A, by ₹3", "They cost the same"], "A = ₹108; B = ₹105.", chk="(100 + 8) - 105"),
    Q("m", "Spend analysis shows 80% of spend goes to 15% of suppliers. What should procurement do first?",
      "Focus negotiations and performance reviews on those key suppliers", ["Treat all suppliers the same", "Drop the top suppliers", "Ignore the analysis"],
      "Effort goes where the money is."),
    Q("m", "Scorecard weights: on-time 40%, quality 40%, price 20%. Supplier X scores 90, 80 and 70. What is the weighted score?", "82",
      ["80", "240", "78"], "0.4 x 90 + 0.4 x 80 + 0.2 x 70 = 36 + 32 + 14 = 82.", chk="F(40 * 90 + 40 * 80 + 20 * 70, 100)"),
    Q("m", "A rate contract is...", "An agreement that fixes prices for a period, with orders placed as needed",
      ["A one-time cash purchase", "An employment contract", "A bank loan"], "It saves negotiating every order."),
    Q("h", "Your only supplier of a key component is in a flood-hit area. What is the best response?",
      "Check their stock and recovery date, raise safety stock where possible and start qualifying a second supplier",
      ["Wait for the flood to end", "Cancel all customer orders", "Change the product design overnight"], "Act on supply risk early."),
    Q("h", "Why does a GST-registered buyer prefer suppliers who file their GST returns correctly and on time?",
      "The buyer's input tax credit depends on the supplier's invoices being reported correctly",
      ["Late filing makes goods cheaper", "It has no effect on the buyer", "It matters only for exporters"], "Supplier compliance affects the buyer's tax credit."),
])
QS["s6"] = ("sclog", [
    Q("e", "Cross-docking means...", "Moving goods from inbound to outbound trucks with little or no storage",
      ["Storing goods for years", "Docking ships at two ports", "Checking documents twice"], "It cuts storage time and cost."),
    Q("e", "A 3PL is...", "A third-party logistics company that handles storage or transport for you", ["A type of truck", "A tax form", "A warehouse robot"],
      "Many brands outsource warehousing to 3PLs."),
    Q("e", "PTL means...", "Part truck load: your goods share a truck with others", ["Paid toll load", "Premium transport line", "Public train lane"],
      "PTL suits loads too small to fill a truck."),
    Q("e", "TEU is a unit of...", "Container capacity: one twenty-foot equivalent unit", ["Truck engine power", "Tax per unit", "Total employees used"],
      "A 40-foot container is 2 TEU."),
    Q("m", "A truck costs ₹36,000 per trip and carries 1,200 cartons. What is the freight cost per carton?", "₹30", ["₹3", "₹300", "₹33"],
      "36,000 / 1,200 = ₹30.", chk="F(36000, 1200)"),
    Q("m", "For heavy goods over long distances within India, which mode is usually cheapest per tonne?", "Rail", ["Air", "Courier", "Two-wheeler delivery"],
      "Rail moves bulk cargo cheaply over long distances."),
    Q("m", "Opening a regional warehouse closer to customers usually...", "Cuts delivery time and outbound freight but adds warehouse and inventory cost",
      ["Reduces every cost", "Has no trade-off", "Only increases delivery time"], "Network design is about trade-offs."),
    Q("m", "Pickers walk 12 km a shift. Which change usually helps most?", "Slot fast-moving items near dispatch and batch-pick orders",
      ["Hire more pickers only", "Store items by supplier name", "Make aisles longer"], "Travel time is most of picking time."),
    Q("h", "A truck holds 20 pallets. Weekly demand for Hyderabad is 130 pallets. What is the least number of truck trips needed each week?", "7",
      ["6", "6.5", "8"], "130 / 20 = 6.5, so 7 trips.", chk="-(-130 // 20)"),
    Q("h", "A parcel weighs 50 kg and is 0.5 cubic metres. The carrier's volumetric weight is cubic metres x 250 kg, and it bills the higher of the two. What is the chargeable weight?",
      "125 kg", ["50 kg", "175 kg", "250 kg"], "0.5 x 250 = 125 kg, which is more than 50 kg.", chk="F(1, 2) * 250"),
])
QS["s7"] = ("scerp", [
    Q("e", "In SAP MM, the material master stores...", "Basic data for each material, such as description, unit, plant and purchasing details",
      ["Employee salaries", "Customer complaints", "Bank statements"], "Every PO and goods movement uses it."),
    Q("e", "ERP stands for...", "Enterprise resource planning", ["Electronic retail pricing", "Export rules and procedures", "Easy report printing"],
      "ERPs like SAP, Oracle and Tally connect business data."),
    Q("e", PO + " What does this query return?", "3", ["2", "6", "1"], "Shree Packaging has POs 1, 3 and 6.",
      chk=("sql", PO_SQL, "SELECT COUNT(*) FROM po WHERE supplier = 'Shree Packaging';"), code="SELECT COUNT(*) FROM po WHERE supplier = 'Shree Packaging';"),
    Q("e", "Which SQL clause lets you total spend for each supplier?", "GROUP BY supplier", ["ORDER BY supplier", "WHERE supplier", "LIMIT supplier"],
      "GROUP BY makes one row per supplier for SUM or COUNT."),
    Q("m", "In SAP, which movement type is used for a goods receipt against a purchase order?", "101", ["201", "261", "601"],
      "101 is goods receipt for a PO; 201, 261 and 601 are goods issues."),
    Q("m", PO + " What does this query return?", "Shree Packaging 38000", ["Apex Plastics 20000", "Nova Chemicals 18000", "Shree Packaging 30000"],
      "Shree: 12,000 + 8,000 + 18,000 = 38,000.",
      chk=("sql", PO_SQL, "SELECT supplier, SUM(qty * rate) FROM po GROUP BY supplier ORDER BY 2 DESC LIMIT 1;"),
      code="SELECT supplier, SUM(qty * rate) FROM po GROUP BY supplier ORDER BY 2 DESC LIMIT 1;"),
    Q("m", PO + " What does this query return?", "50", ["3", "66.7", "6"], "3 of 6 POs were on time.",
      chk=("sql", PO_SQL, "SELECT ROUND(100.0 * SUM(on_time) / COUNT(*), 1) FROM po;"), code="SELECT ROUND(100.0 * SUM(on_time) / COUNT(*), 1) FROM po;"),
    Q("m", "In Power BI you need on-time % by supplier that changes with slicers. What do you create?", "A DAX measure, such as DIVIDE(SUM(po[on_time]), COUNTROWS(po))",
      ["A number typed into a text box", "A separate Excel file per supplier", "A calculated column holding the overall %"], "Measures recalculate for each filter."),
    Q("h", PO + " What does this query return?", "Nova Chemicals", ["Apex Plastics", "Apex Plastics, Nova Chemicals", "Shree Packaging"],
      "Apex has one on-time PO; Nova has none.",
      chk=("sql", PO_SQL, "SELECT supplier FROM po GROUP BY supplier HAVING SUM(on_time) = 0;"),
      code="SELECT supplier FROM po GROUP BY supplier HAVING SUM(on_time) = 0;"),
    Q("h", PO + " What does this query return?", "1 1000, 6 2500", ["1 1000, 6 1500", "6 2500", "1 2500, 6 2500"],
      "A running total of carton quantity: 1,000, then 1,000 + 1,500.",
      chk=("sql", PO_SQL, "SELECT id, SUM(qty) OVER (ORDER BY id) FROM po WHERE item = 'Carton';"),
      code="SELECT id, SUM(qty) OVER (ORDER BY id) FROM po WHERE item = 'Carton';"),
])
QS["s8"] = ("sckpi", [
    Q("e", "The perfect order rate counts orders that are...", "On time, complete, undamaged and with correct documents", ["Only on time", "Only paid", "Only large"],
      "Every part must be right."),
    Q("e", "The cash-to-cash cycle measures...", "Days from paying suppliers to collecting cash from customers",
      ["Time to count cash in a till", "Bank opening hours", "Days to process salaries"], "Shorter cycles free up cash."),
    Q("e", "A supply chain control tower is...", "A central view of orders, stock and shipments to spot problems early",
      ["An airport tower", "A tall warehouse rack", "A security cabin"], "It gives one place to see and act."),
    Q("e", "Which body offers the CPIM and CSCP certifications?", "ASCM (formerly APICS)", ["ICAI", "NASSCOM", "SEBI"],
      "ASCM runs global supply chain certifications."),
    Q("m", "Cash-to-cash = inventory days + receivable days - payable days. With 45, 30 and 40 days, what is it?", "35 days", ["115 days", "55 days", "25 days"],
      "45 + 30 - 40 = 35.", chk="45 + 30 - 40"),
    Q("m", "Of 1,000 orders, 940 were on time, and 900 of those were complete, undamaged and correctly invoiced. What is the perfect order rate?", "90%",
      ["94%", "96%", "84.6%"], "900 / 1,000 = 90%.", chk="F(900, 1000) * 100"),
    Q("m", "Cost-to-serve analysis often shows...", "Some customers or channels cost so much to serve that they lose money",
      ["Every customer is equally profitable", "Freight never matters", "Only price matters"], "Serving costs differ widely."),
    Q("m", "Leadership asks, 'Why is OTIF down 6 points?' How should you present it?",
      "Lead with the answer: the top 2 or 3 causes and their share, then actions, owners and dates",
      ["Show 20 charts first", "Say the data is not available", "Blame the warehouse without data"], "Answer first, then evidence."),
    Q("h", "Inventory is ₹12 crore and annual cost of goods sold is ₹73 crore. How many days of inventory is that, using 365 days?", "60 days",
      ["6 days", "73 days", "30 days"], "12 / 73 x 365 = 60.", chk="F(12, 73) * 365"),
    Q("h", "Switching to sea freight cuts transport cost by 30% but adds 12 days of transit. What must you also check?",
      "The extra pipeline and safety stock (and cash) needed, and the risk of stock-outs",
      ["Nothing; cheaper is always better", "Only the colour of the containers", "Only the ship's name"], "Longer lead time means more stock."),
])
QS["s9"] = ("scproj", [
    Q("e", "What makes a supply chain project convincing?", "Clear data, a method you can explain, and a recommendation with its cost or service impact",
      ["A long list of software", "Only a cover page", "Charts copied from the internet"], "Decisions with numbers stand out."),
    Q("m", "Which line about a supply chain project is strongest?",
      "Built ABC-XYZ classes and reorder points for 100 made-up SKUs; the policy cut modelled stock by 18% at a 97% fill rate",
      ["Did inventory analysis", "Know Excel", "Interested in supply chain"], "It shows method and measured result."),
    Q("e", "What data should your supply chain projects use?", "Made-up or public data, clearly labelled",
      ["Your employer's real supplier prices", "Data shared by a friend at work", "Customer phone numbers"], "Never share confidential data."),
    Q("m", "How should you present your forecasting project?", "Question -> data -> method -> accuracy -> recommendation -> risks",
      ["Show formulas only", "Talk only about Excel shortcuts", "Skip the accuracy part"], "Accuracy on held-out data is the proof."),
    Q("h", "The interviewer asks why you chose exponential smoothing over a moving average. What is the best answer?",
      "It reacted faster to the recent trend and gave a lower MAPE on the test months", ["It sounds advanced", "A friend said so", "I did not compare them"],
      "Justify choices with tested results."),
])

TASKS = {
    "s1": ["Map the supply chain of one product you buy (a biscuit packet or a phone charger) from raw material to your home: stages, companies, documents and lead times.",
           "Write a one-page note on how Diwali or the monsoon changes the supply chain of a product of your choice and what a planner should do."],
    "s2": ["Build a 12-month sales and freight sheet for 20 SKUs in 4 regions; use pivots for sales by region and freight per kg, and chart the top 5 SKUs.",
           "Make an assumptions sheet (lead time, service level, holding cost %) and link a small reorder model to it; change one assumption and note the effect."],
    "s3": ["Make 24 months of made-up sales for an FMCG SKU with a Diwali peak, forecast the next 6 months with a 3-month moving average and exponential smoothing, and compare MAPE.",
           "Write a one-page S&OP-style note: the forecast, what sales expect, supply limits, the gap and your proposal."],
    "s4": ["For 100 made-up SKUs, do an ABC (by value) and XYZ (by demand variability) analysis and set a review policy for each of the 9 groups.",
           "Calculate safety stock, reorder point and EOQ for 10 SKUs in Excel, and list the 5 SKUs with the highest stock-out risk."],
    "s5": ["Compare quotes for one item from 3 made-up suppliers (price, freight, payment terms, lead time, quality) and pick one on total cost.",
           "Build a scorecard for 8 made-up suppliers with weighted on-time, quality and price scores, and draft a review email to the weakest one."],
    "s6": ["Design a simple distribution plan for a made-up FMCG brand selling in 6 South Indian cities: which city gets a warehouse, the routes and estimated freight.",
           "Compare FTL and PTL costs for 3 shipment sizes on one route in a sheet and find the break-even load."],
    "s7": ["Load made-up purchase order and stock data into SQLite and write 12 queries: spend by supplier, on-time % by supplier, items below reorder level, top 10 items by value.",
           "Build a Power BI page with OTIF, spend by supplier and inventory days, with slicers for region and month."],
    "s8": ["Build a KPI sheet for a made-up company with OTIF, fill rate, forecast accuracy, inventory days and cash-to-cash, each with a target and a red, amber or green flag.",
           "Prepare 5 slides for leadership explaining a made-up 6-point fall in OTIF: causes with numbers, actions, owners and expected recovery."],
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
