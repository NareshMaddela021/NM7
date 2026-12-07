#!/usr/bin/env python3
"""Retail Store Manager: writes the roadmap and quiz JSON.

python3 scripts/paths/retail-store-manager.py            write both files
python3 scripts/paths/retail-store-manager.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "retail-store-manager"
TITLE = "Retail Store Manager"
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
RAI = web("Retailers Association of India", "https://www.rai.net.in/")
RASCI = web("RASCI: Retailers Association's Skill Council of India", "https://www.rasci.in/")
GST = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")
CONSUMER = web("Department of Consumer Affairs (consumer rights, legal metrology)", "https://consumeraffairs.nic.in/")
NCH = web("National Consumer Helpline", "https://consumerhelpline.gov.in/")
ZOHO = web("Zoho Inventory help", "https://www.zoho.com/inventory/help/")

S = []
S.append(step(1, "Retail basics and how a store runs", "1-2 weeks",
    [("Core", ["What a store manager does", "Retail formats: kirana, supermarket, department store, specialty, franchise", "Store team roles and reporting",
               "Store opening and closing routine", "Store SOPs", "Daily sales target and achievement", "Customer journey inside a store"]),
     ("Advanced", ["Omnichannel retail: online orders, store pickup, quick commerce", "Organised vs unorganised retail in India", "Franchise vs company-owned stores",
                   "Head office, area manager and store: who decides what", "Store audits"])],
    tips(["Spend a day watching a busy store: note where customers stop, ask and leave.", "Learn the store's top 20 products and their prices by heart."],
         ["Staying behind the cash counter while the floor needs you.", "Running the store from memory instead of SOPs and checklists."],
         ["Opening on time with every shelf full on a festival morning", "Knowing why yesterday's sales fell before the area manager asks"]),
    [RAI, RASCI, web("SWAYAM free courses (search: retail management)", "https://swayam.gov.in/"), yt("Think School", "ThinkSchool", "Hindi"), yt("Kevin Stratvert", "KevinStratvert")],
    note="Most store managers start as sales associates, cashiers or department managers. Freshers often join as management trainees or assistant store managers."))
S.append(step(2, "POS, billing and cash control", "2 weeks",
    [("Core", ["How a POS system works", "Barcodes, SKUs and price look-up", "Billing, discounts and coupons", "Payments: cash, card, UPI, wallets", "Returns, exchanges and credit notes",
               "Cash float and end-of-day closing", "Reading the GST invoice"]),
     ("Advanced", ["Voids and overrides: who may approve", "Card and UPI settlement reports", "E-invoice and GSTIN basics for B2B bills", "Cash deposit and petty cash", "Billing queue management"])],
    tips(["Tally the cash, card and UPI totals with the POS report every night.", "Allow voids and big discounts only with a manager PIN."],
         ["Sharing one cashier login across the shift.", "Keeping large cash in the drawer instead of dropping it in the safe."],
         ["A cash difference found and explained the same night", "Halving the billing queue on a sale day with an extra counter plan"]),
    [GST, web("NPCI: UPI", "https://www.npci.org.in/"), XL, yt("Tally Education", "TallySolutions"), yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")],
    milestone="Retail Trainee, Cashier, Sales Associate"))
S.append(step(3, "Inventory and stock control", "2 weeks",
    [("Core", ["Receiving stock and the GRN", "Stock in the back room and on the floor", "FIFO and FEFO", "Cycle counts and stock audits", "Reorder level and stock-outs",
               "Damaged, expired and returnable stock", "Inter-store transfers"]),
     ("Advanced", ["Shrinkage and its causes", "Stock turn and days of stock", "Dead and slow-moving stock", "Auto-replenishment from the system", "Vendor and DC (distribution centre) coordination"])],
    tips(["Count fast movers every week and high-value items more often.", "Check the delivery against the invoice before you sign anything."],
         ["Adjusting system stock to match the count without finding the reason.", "Putting new stock in front of older stock on the shelf."],
         ["A shelf that never runs out of the top 50 items", "Cutting shrinkage with a simple daily check"]),
    [ZOHO, XL, yt("MyOnlineTrainingHub", "MyOnlineTrainingHub"), yt("Leila Gharani", "LeilaGharani")]))
S.append(step(4, "Visual merchandising and category basics", "2 weeks",
    [("Core", ["Store layout and customer flow", "Planograms and shelf placement", "Eye level is buy level", "Window and entrance displays", "Price tags and shelf labels",
               "Promotions and offer displays", "MRP and price labelling basics"]),
     ("Advanced", ["Category and assortment basics", "Festival and seasonal planning", "Cross-merchandising", "Lighting, music and store atmosphere", "Checking planogram compliance with photos"])],
    tips(["Walk the store as a customer every morning and fix the first thing that annoys you.", "Put high-margin and impulse items where customers already stop."],
         ["Cluttered entrances that slow customers down.", "Offer signs that stay up after the offer ends."],
         ["A Diwali display that lifts sales of a slow category", "A planogram reset done overnight without lost sales"]),
    [CONSUMER, RAI, yt("Think School", "ThinkSchool", "Hindi"), yt("HubSpot", "HubSpot")]))
S.append(step(5, "Selling and customer service", "2 weeks",
    [("Core", ["Greeting and approaching customers", "Asking questions to find needs", "Product knowledge", "Upselling and cross-selling", "Handling objections",
               "Handling complaints and returns", "Loyalty programmes and customer data"]),
     ("Advanced", ["Footfall, conversion and basket size", "Clienteling for repeat customers", "Consumer rights basics", "Handling online reviews of the store",
                   "Coaching staff on the floor"])],
    tips(["Greet every customer within 30 seconds, even when busy.", "Teach staff to suggest one add-on that truly fits, not a random one."],
         ["Arguing with a customer about the return policy at the counter.", "Collecting phone numbers without telling customers how they will be used."],
         ["Lifting conversion by changing how staff approach customers", "A complaint that ends with a loyal customer"]),
    [NCH, CONSUMER, yt("CustomerServiceTraining", "CustomerServiceTraining"), yt("Grant Cardone", "GrantCardone")],
    milestone="Department Manager, Assistant Store Manager"))
S.append(step(6, "Leading the store team", "2 weeks",
    [("Core", ["Shift rosters and weekly offs", "Daily huddle and targets", "Training new staff", "Incentives and recognition", "Attendance and leave", "Handling conflict in the team",
               "Delegating tasks"]),
     ("Advanced", ["Hiring store staff", "Performance reviews", "Reducing staff attrition", "Labour law awareness for store teams", "Building a successor"])],
    tips(["Start each shift with a 5-minute huddle: target, focus product, one learning.", "Praise in public, correct in private."],
         ["Rostering the strongest sellers off on peak days.", "Promising incentives that head office has not approved."],
         ["A roster that covers a weekend sale without overtime", "A trained new joiner selling well in two weeks"]),
    [yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi"), yt("AIHR", "AIHR"), SHEETS, web("Ministry of Labour and Employment", "https://labour.gov.in/")]))
S.append(step(7, "Store numbers, Excel and the store P&L", "2 weeks",
    [("Core", ["Sales per square foot", "Average transaction value (ATV)", "Units per transaction (UPT)", "Conversion rate", "Gross margin and markup", "Like-for-like sales growth",
               "Daily sales report in Excel"]),
     ("Advanced", ["Sell-through rate", "Shrinkage percentage", "Store P&L: rent, salaries, power", "Budget vs actual", "Weekly review with the area manager"])],
    tips(["Track footfall, conversion and ATV daily; sales is just their product.", "Compare this week with the same week last year, not only last week."],
         ["Mixing up markup and margin when pricing.", "Reporting sales without the reason it moved."],
         ["Finding that low conversion, not footfall, caused a sales drop", "A one-page store dashboard the area manager trusts"]),
    [XL, SHEETS, yt("Leila Gharani", "LeilaGharani"), yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")]))
S.append(step(8, "Loss prevention, safety and compliance", "1-2 weeks",
    [("Core", ["Shoplifting and how to prevent it", "CCTV, tags and gates", "Cash and refund fraud checks", "Fire safety and evacuation", "Store licences and display boards",
               "Food safety basics for food and grocery stores", "Incident reports"]),
     ("Advanced", ["Internal theft and controls", "Key and safe control", "Customer data privacy", "Legal metrology basics: weights, measures, labels", "Preparing for audits"])],
    tips(["Keep high-value items near staff or in locked displays.", "Do surprise cash and refund checks every week."],
         ["Accusing a customer of theft without following the company process.", "Blocking a fire exit with stock, even for a day."],
         ["Cutting shrinkage after finding a refund fraud pattern", "A clean audit with every licence and register in place"]),
    [CONSUMER, web("FSSAI (food safety)", "https://www.fssai.gov.in/"), web("National Disaster Management Authority", "https://ndma.gov.in/"), yt("CustomerServiceTraining", "CustomerServiceTraining")],
    milestone="Store Manager"))

PROJECTS = [
    {"id": "s9-store-daily-sales-dashboard", "title": "Store daily sales dashboard",
     "brief": "An Excel or Google Sheets dashboard for a made-up apparel store: footfall, conversion, ATV, UPT, sales vs target and a 3-line summary."},
    {"id": "s9-store-opening-and-closing-sops", "title": "Store opening and closing SOPs",
     "brief": "Write opening, closing, cash-closing and returns SOPs with checklists for a made-up grocery store in Hyderabad."},
    {"id": "s9-stock-and-shrinkage-sheet", "title": "Stock and shrinkage sheet",
     "brief": "A stock register for 60 SKUs with GRN, sales, closing stock, a cycle count and a shrinkage analysis that explains each difference."},
    {"id": "s9-festival-sale-plan", "title": "Festival sale plan",
     "brief": "Plan a Diwali sale for a made-up electronics store: offers, display plan, staff roster, stock plan, targets and how you will measure results."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Assistant Store Manager (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up but realistic data: rupees, SKUs, footfall and festival seasons.", "Show the numbers and the action you would take."],
                       ["Real customer or company data in shared files.", "Plans with no targets or way to measure them."],
                       ["A 2-minute video of your dashboard and what it tells you", "Photos of a shelf you rearranged with before and after notes"]),
          "resources": [XL, SHEETS], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Situation -> Numbers -> Cause -> Action -> Result -> Follow-up",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Store walk and observation task", "Sales and service role-play", "Store numbers and Excel questions",
                                            "Situation questions: staff, stock and theft", "Explaining your own projects"])]),
          "tips": tips(["Visit one of the company's stores before the interview and note 3 things you would improve.", "Know how to calculate conversion, ATV and UPT without a calculator."],
                       ["Saying 'I am good with people' with no example.", "Criticising the company's store harshly in the interview."],
                       ["Explaining how you would plan a festival weekend", "Showing a dashboard you built and what you learnt from it"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run a shop well: POS and cash, stock control, visual merchandising, selling and service, leading the team, store numbers and loss prevention. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Full shelves, happy customers, numbers that add up.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, B.Com, BA, BHM) or student", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a sales associate, cashier or team leader in a store", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs a department or is an assistant store manager", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: start as Retail Management Trainee, Assistant Store Manager, Department Manager or Sales Associate. Apparel, grocery, electronics, pharmacy and quick-commerce chains hire freshers in many cities and promote fast.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Open, run and close a store with SOPs", "Control cash, POS billing and returns", "Keep stock accurate and shelves full",
               "Set up displays that sell", "Lead and roster a store team", "Track conversion, ATV, margin and shrinkage"],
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
QS["s1"] = ("rsmbasic", [
    Q("e", "What is a store manager mainly responsible for?", "Sales, staff, stock, cash and the customer experience in the store",
      ["Designing the products that the store sells in all its branches", "Only operating the main cash counter during the busy evening rush hours", "Writing the company's national advertising campaigns"],
      "The store manager runs the whole store as a small business."),
    Q("e", "Which is a franchise store?", "A store run by an outside owner under a brand's name and rules",
      ["Any store that sells only imported foreign brands at premium prices", "A store that opens only during the festival season", "A store owned by the government"],
      "The franchisee owns and runs it; the brand sets the standards."),
    Q("e", "What should happen first in a store opening routine?", "Safety and security checks, then lights, systems and floor readiness",
      ["Start billing the customers waiting outside right away, before any checks", "Change all the price tags in the store", "Hold the monthly performance reviews"],
      "Open safely, then get the floor and systems ready."),
    Q("e", "Why does a store use SOPs?", "So every task is done the same correct way whoever is on shift",
      ["So staff never have to think for themselves when customers ask questions", "So head office can skip store visits completely", "So the store can avoid paying taxes"],
      "SOPs keep standards steady when people change."),
    Q("m", "The daily target is ₹1,20,000 and the store sold ₹1,02,000. What is the achievement?", "85%",
      ["15%", "88%", "118%"], "1,02,000 / 1,20,000 = 85%.", chk="F(102000, 120000) * 100"),
    Q("m", "A customer orders online and picks up from your store. What kind of retail is this?", "Omnichannel",
      ["Wholesale", "Direct selling", "Franchising"], "Omnichannel joins online and store channels."),
    Q("m", "An area manager visits and finds empty shelves of a top item while the back room has stock. What does this show?",
      "A replenishment gap: stock is not moving from the back room to the shelf in time",
      ["Customers no longer want that item, so it should be removed from the range", "The supplier sent too little stock", "The price of the item is too low"], "Stock in the back room does not sell."),
    Q("m", "Which task should a store manager do daily rather than monthly?", "Walk the floor, check targets and fix gaps in stock and service",
      ["Renegotiate the store's rent and lease terms with the landlord each day", "Plan next year's store layout from scratch", "Hire a full new team of staff"],
      "Daily floor walks catch problems while they are small."),
    Q("h", "Yesterday sales fell 20% though footfall was normal. What should you check first?",
      "Conversion and basket size: stock-outs, staff gaps or billing delays",
      ["Whether the weather report was wrong", "The store's annual rent agreement and whether the landlord raised the rent", "Last year's festival sales in a different city"],
      "If footfall is fine, the drop is inside the store."),
    Q("h", "A store did ₹36 lakh in March and ₹40.5 lakh in April. What is the month-on-month growth?", "12.5%",
      ["4.5%", "11.1%", "15%"], "(40.5 - 36) / 36 = 12.5%.", chk="F(405 - 360, 360) * 100"),
])
QS["s2"] = ("rsmpos", [
    Q("e", "What does a POS system do in a store?", "Bills customers, takes payments and records each sale and stock movement",
      ["Tracks staff attendance, leave and overtime, and nothing else in the store", "Designs the window displays each season", "Runs the store's social media pages"],
      "Every sale goes through the point of sale."),
    Q("e", "What is a SKU?", "A code for one specific product variant, such as size or colour",
      ["A type of customer loyalty card that gives points on every purchase made", "A shift timing for cashiers", "The store's tax registration number"], "Stock keeping units let you track each variant."),
    Q("e", "A customer returns a shirt and wants store credit instead of cash. What does the store issue?", "A credit note",
      ["A delivery challan", "A purchase order", "A goods receipt note"], "A credit note can be used for a later purchase."),
    Q("e", "Who should approve a bill void after payment?", "A manager or supervisor, using their own PIN",
      ["The cashier alone, without telling anyone", "The customer, by signing the bill", "Any staff member who is free"], "Voids are a common fraud route, so they need approval."),
    Q("m", "Opening float ₹3,000. Cash sales ₹42,500 and cash refunds ₹1,800. How much cash should the drawer have at close?", "₹43,700",
      ["₹45,500", "₹47,300", "₹40,700"], "3,000 + 42,500 - 1,800 = 43,700.", chk="3000 + 42500 - 1800"),
    Q("m", "A ₹2,000 item has 25% off, and the customer has a ₹200 coupon applied after the discount. What does the customer pay before any other charge?", "₹1,300",
      ["₹1,350", "₹1,500", "₹1,250"], "2,000 x 75% = 1,500; 1,500 - 200 = 1,300.", chk="2000 * F(75, 100) - 200"),
    Q("m", "The POS shows UPI sales of ₹28,000 but the UPI settlement report shows ₹27,500. What should you do?",
      "Match each transaction to find the ₹500 gap, such as a failed payment billed as paid",
      ["Add ₹500 from petty cash so the day closes on time, and note it in the register", "Ignore it because the gap is small", "Ask the cashier to pay the ₹500"], "Find the cause before you close the day."),
    Q("m", "A business customer asks for a GST bill in the company's name. What do you need?", "The company's GSTIN, name and address on the invoice",
      ["Only the person's mobile number", "The company's PAN card photo and bank statement", "The person's Aadhaar card"], "B2B invoices carry the buyer's GSTIN."),
    Q("h", "A bill of ₹5,900 includes GST at 18% (rate as printed on the bill). What is the taxable value?", "₹5,000",
      ["₹4,838", "₹5,882", "₹4,900"], "5,900 / 1.18 = 5,000.", chk="F(5900) / F(118, 100)"),
    Q("h", "Refunds at one counter are 4 times the store average this month. What is the best first step?",
      "Review that counter's refund bills, approvals and CCTV for a pattern",
      ["Close that counter for good and move the cashier to another store without telling them why", "Stop all refunds in the store", "Warn every cashier in a meeting"], "Investigate quietly with data first."),
])
QS["s3"] = ("rsmstock", [
    Q("e", "What is a GRN in a store?", "A record of stock received from a supplier or warehouse",
      ["A record of goods sold to customers during the day, by bill number", "A note about staff leave", "A receipt for rent paid"], "The GRN proves what arrived."),
    Q("e", "In a grocery store, why do staff use FEFO when filling shelves?", "Items that expire first should be sold first",
      ["Fresh stock should always go in front", "The cheapest items should be sold first", "The heaviest items should go on top"], "First expiry, first out reduces waste."),
    Q("e", "What is shrinkage?", "Stock lost to theft, damage or errors, so the books show more than the shelf",
      ["A planned price cut on old season stock to clear it faster before the new season", "Clothes that shrink after washing and are returned by unhappy customers", "Stock moved to another store with records"], "Shrinkage is unexplained stock loss."),
    Q("e", "What is a stock-out?", "A product is not available on the shelf when a customer wants it",
      ["Taking stock out of the back room to build a new display at the entrance", "Moving stock to the back room", "Selling all stock at a discount"], "Stock-outs mean lost sales."),
    Q("m", "A store sells 30 units a day. The DC takes 4 days to deliver and safety stock is 40 units. What is the reorder level?", "160 units",
      ["120 units", "70 units", "200 units"], "30 x 4 + 40 = 160.", chk="30 * 4 + 40"),
    Q("m", "A delivery invoice says 48 cartons but you count 45. What should you do before signing?",
      "Note the 3-carton shortage on the delivery note and inform the supplier",
      ["Sign for 48 to avoid delaying the driver, and sort out the difference with the supplier later", "Refuse the whole delivery", "Count again tomorrow"], "Record shortages at receipt."),
    Q("m", "Why are high-value items like phones counted more often than low-value items?", "A small error or theft costs much more money",
      ["They sell less, so counting is easier", "Low-value items never go missing", "Head office forbids counting low-value items"], "Count where the money is."),
    Q("m", "A product has not sold for 120 days. What is the best action?", "Mark it slow-moving and plan a markdown, transfer or return to vendor",
      ["Keep it on the best shelf at eye level so that more customers notice it and buy it", "Order more to show it better", "Hide it in the back room"], "Free up shelf space and cash."),
    Q("h", "System stock of an item was 200. 150 were sold, 20 were moved to another store with records, and a count finds 24. How many units are unexplained?", "6",
      ["30", "4", "26"], "Expected 200 - 150 - 20 = 30; 30 - 24 = 6.", chk="200 - 150 - 20 - 24"),
    Q("h", "Annual cost of goods sold is ₹2.4 crore and average stock at cost is ₹40 lakh. What is the stock turn?", "6 times a year",
      ["0.6 times a year", "60 times a year", "16 times a year"], "2,40,00,000 / 40,00,000 = 6.", chk="F(24000000, 4000000)"),
])
QS["s4"] = ("rsmvm", [
    Q("e", "What is a planogram?", "A diagram showing where each product goes on a shelf",
      ["A store's yearly sales plan showing the target for each month and department", "A floor cleaning schedule", "A staff training calendar"], "Planograms keep shelves consistent across stores."),
    Q("e", "What does 'eye level is buy level' mean?", "Products at eye level sell the most, so key items go there",
      ["Customers mostly buy items kept above their heads, so key items go on top shelves", "Store lights should be at eye level", "Staff should look customers in the eye"], "Prime shelf space drives sales."),
    Q("e", "Why do stores keep the entrance clear and inviting?", "A cluttered entrance slows people and puts them off coming in",
      ["To save on the electricity bill", "So that security guards have enough room to stand and check every bag there", "Because tax rules require it"], "The first few steps set the mood."),
    Q("e", "Can a packaged product be sold above its printed MRP?", "No; MRP is the maximum retail price, including taxes",
      ["Yes, if the store has high rent", "Yes, during festivals only", "Yes, if the GST rate has gone up since the product was packed and labelled"], "Selling above MRP is not allowed."),
    Q("m", "Which is a good example of cross-merchandising?", "Placing chips and soft drinks next to each other",
      ["Putting all items in alphabetical order", "Keeping every brand on a separate floor", "Placing mops next to baby food"], "Related items together raise basket size."),
    Q("m", "An offer ended on Sunday but the sign is still up on Tuesday. What is the risk?",
      "Customers expect the offer price, leading to disputes and possible complaints",
      ["No real risk, because customers rarely read signs and the POS shows the right price", "Sales will double automatically", "The tax rate on the item changes"], "Out-of-date signs mislead customers."),
    Q("m", "Where should impulse items like chocolates usually go?", "Near the billing counter where people wait",
      ["In the back room only", "On the highest shelf in a corner", "Inside the staff room"], "Waiting customers add small items."),
    Q("m", "How can you check planogram compliance across 20 shelves quickly?", "Compare shelf photos with the planogram and list the gaps",
      ["Ask a few regular customers whether the shelves look fine to them", "Count all stock in the store", "Wait for the yearly audit"], "Photos make gaps easy to spot."),
    Q("h", "A display moved a slow item to the entrance. Weekly sales went from 40 to 70 units. What is the percentage increase?", "75%",
      ["30%", "57%", "43%"], "(70 - 40) / 40 = 75%.", chk="F(70 - 40, 40) * 100"),
    Q("h", "A 1.2 m shelf section brings in ₹18,000 a week. A new layout gives it ₹21,600. What was the sales gain per metre of shelf per week?", "₹3,000",
      ["₹3,600", "₹1,800", "₹4,320"], "Gain 3,600 / 1.2 m = 3,000 per metre.", chk="F(21600 - 18000) / F(12, 10)"),
])
QS["s5"] = ("rsmsell", [
    Q("e", "What is cross-selling?", "Suggesting a related item, such as socks with shoes",
      ["Selling to customers who come from another city or state", "Selling an item at cost price", "Arguing with a customer over price"], "Cross-sells add related value."),
    Q("e", "A customer walks in looking lost. What should a sales associate do?", "Greet them and ask an open question about what they need",
      ["Wait for them to come to the counter and ask for help when ready", "Follow them closely without speaking", "Tell them about every offer at once"], "A warm, open question starts the sale."),
    Q("e", "What is conversion rate in a store?", "The share of visitors who make a purchase",
      ["The share of staff who meet targets", "The share of staff members who convert their training into sales targets met", "The share of items that are returned"], "Conversion = bills / footfall."),
    Q("e", "Why do stores run loyalty programmes?", "To bring customers back and learn what they buy",
      ["To avoid giving any discounts to regular walk-in customers", "To reduce the number of staff", "To stop customers buying online"], "Repeat customers are cheaper to keep than new ones to win."),
    Q("m", "500 people visited and 120 bills were made. What is the conversion rate?", "24%",
      ["12%", "41.7%", "26%"], "120 / 500 = 24%.", chk="F(120, 500) * 100"),
    Q("m", "Sales were ₹2,16,000 from 180 bills. What is the average transaction value (ATV)?", "₹1,200",
      ["₹1,080", "₹1,800", "₹2,160"], "2,16,000 / 180 = 1,200.", chk="F(216000, 180)"),
    Q("m", "A customer wants to return a product without the bill, and the policy needs a bill. What should you do?",
      "Explain the policy calmly, check if the bill can be found by phone number in the POS, and escalate if needed",
      ["Refuse loudly in front of others", "Give a full refund at once to avoid any trouble or a scene at the counter, whatever the policy says", "Tell them to complain to the brand"], "Be calm, look for a way, and follow policy."),
    Q("m", "A customer says 'This is too expensive.' What is a good response?", "Ask what they will use it for and show the value or a lower-priced option",
      ["Tell them firmly that this is the best price and that it cannot be changed for anyone", "Give the biggest discount at once", "Walk away to serve someone else"], "Find the need, then show value."),
    Q("h", "Footfall 800, conversion 20% and ATV ₹1,500. What are the day's sales?", "₹2,40,000",
      ["₹1,20,000", "₹3,00,000", "₹1,60,000"], "800 x 20% = 160 bills; 160 x 1,500 = 2,40,000.", chk="800 * F(20, 100) * 1500"),
    Q("h", "With the same footfall of 800 and ATV of ₹1,500, conversion rises from 20% to 25%. How much do daily sales rise?", "₹60,000",
      ["₹30,000", "₹75,000", "₹40,000"], "40 more bills x 1,500 = 60,000.", chk="800 * F(5, 100) * 1500"),
])
QS["s6"] = ("rsmteam", [
    Q("e", "What is a daily huddle?", "A short team meeting before the shift on targets, focus and issues",
      ["A monthly party for staff", "A long daily training class where staff read the SOP manual aloud together", "An annual appraisal meeting"], "Five minutes to align the team."),
    Q("e", "When should you correct a staff member's mistake?", "Privately and soon, with a clear example and what to do next",
      ["In front of customers so others learn", "Never, because correcting staff only lowers morale and keeps the team unhappy", "Only during the yearly review"], "Correct in private, praise in public."),
    Q("e", "What is a shift roster?", "A plan of who works which shift on which day",
      ["A list of products on offer", "A record of cash sales", "A guide to the store layout"], "Rosters match staff to footfall."),
    Q("e", "A new joiner starts tomorrow. What helps them most in week one?", "A buddy, a short training plan and clear daily tasks",
      ["Putting them alone on the busiest counter", "Giving them the full SOP manual to read alone", "Letting them watch for a month"], "Structure and support speed up learning."),
    Q("m", "Footfall peaks on Saturday and Sunday evenings. How should you roster?", "Put most staff, including the best sellers, on weekend evenings and give offs on quieter weekdays",
      ["Keep the same number of staff every hour of the week so that the roster is simple to manage", "Keep the same staff count every hour", "Roster only new joiners on weekends"], "Match staff to footfall."),
    Q("m", "Two staff argue on the floor about who handles a customer. What should you do?",
      "Separate them calmly, serve the customer, then hear both privately and set a clear rule",
      ["Take the side of the senior staff member right away in front of customers, to end it quickly", "Ignore it", "Report both to HR at once without talking"], "Customer first, then settle it fairly."),
    Q("m", "A strong salesperson is missing targets for 3 weeks. What is the best first step?", "Talk privately to understand why and agree a plan",
      ["Issue a written warning letter at once so that it is on record", "Cut their incentive without telling them", "Move them to the stock room"], "Find the cause before acting."),
    Q("m", "Each associate can handle 25 customers an hour. Peak footfall is 150 customers an hour. How many associates do you need on the floor at peak?", "6",
      ["5", "7", "4"], "150 / 25 = 6.", chk="F(150, 25)"),
    Q("h", "Store staff attrition: 9 of an average 30 staff left in a year. What is the yearly attrition rate?", "30%",
      ["9%", "33%", "21%"], "9 / 30 = 30%.", chk="F(9, 30) * 100"),
    Q("h", "Incentive: 1% of personal sales above ₹3,00,000 a month. An associate sold ₹4,20,000. What incentive do they earn?", "₹1,200",
      ["₹4,200", "₹3,000", "₹1,000"], "(4,20,000 - 3,00,000) x 1% = 1,200.", chk="(420000 - 300000) * F(1, 100)"),
])
QS["s7"] = ("rsmnum", [
    Q("e", "What is UPT?", "Units per transaction: average items in each bill",
      ["Units per target: the items each associate must sell to hit the day target", "Upsell per time: add-ons per hour", "Unit price total: sum of all prices"], "UPT = units sold / bills."),
    Q("e", "What does like-for-like sales growth compare?", "Sales of the same stores over the same period, leaving out new stores",
      ["Sales of the company's best store compared with its worst store in the same city", "Sales of two different brands", "Online sales vs store sales"], "It shows real growth, not growth from new stores."),
    Q("e", "Which cost is usually the biggest fixed cost for a mall store?", "Rent",
      ["Shopping bags", "Printer paper", "Staff tea"], "Rent and salaries dominate store costs."),
    Q("e", "What does sell-through measure?", "The share of stock received that has been sold",
      ["How fast customers walk through the store", "The number of bills per hour", "The share of staff who sell well"], "Sell-through shows how well a product is selling."),
    Q("m", "An item costs ₹600 and sells for ₹800. What is the gross margin on the selling price?", "25%",
      ["33.3%", "20%", "75%"], "(800 - 600) / 800 = 25%.", chk="F(200, 800) * 100"),
    Q("m", "Using the same item (cost ₹600, price ₹800), what is the markup on cost?", "33.3%",
      ["25%", "20%", "133.3%"], "(800 - 600) / 600 = 33.3%.", chk="F(200, 600) * 100"),
    Q("m", "A 2,400 sq ft store sells ₹36 lakh in a month. What are sales per sq ft for the month?", "₹1,500",
      ["₹150", "₹15,000", "₹667"], "36,00,000 / 2,400 = 1,500.", chk="F(3600000, 2400)"),
    Q("m", "300 units of a kurta style were received and 210 sold. What is the sell-through?", "70%",
      ["30%", "42.9%", "90%"], "210 / 300 = 70%.", chk="F(210, 300) * 100"),
    Q("h", "Book stock at retail ₹50 lakh, physical stock ₹48.8 lakh, and sales in the period ₹60 lakh. Shrinkage as a % of sales is…", "2%",
      ["2.4%", "1.2%", "2.5%"], "(50 - 48.8) / 60 = 1.2 / 60 = 2%.", chk="F(500 - 488, 600) * 100"),
    Q("h", "Monthly sales ₹30 lakh at 40% gross margin. Rent ₹4 lakh, salaries ₹3.5 lakh, power and other costs ₹1.5 lakh. What is the store's operating profit?", "₹3 lakh",
      ["₹12 lakh", "₹9 lakh", "₹21 lakh"], "Gross profit 12 lakh - costs 9 lakh = 3 lakh.", chk="30 * F(40, 100) - (4 + F(35, 10) + F(15, 10))"),
])
QS["s8"] = ("rsmsafe", [
    Q("e", "Where should high-value items like phones or perfumes be kept?", "In locked displays or near staff, with tags",
      ["Near the exit for easy access", "In the darkest corner of the store", "Loose in a basket at the entrance"], "Visibility and locks deter theft."),
    Q("e", "What is the first rule about fire exits in a store?", "Keep them clear and unlocked during working hours",
      ["Lock them during working hours so that shoplifters cannot leave through them", "Lock them to stop theft", "Cover the signs to improve the look"], "Blocked exits cost lives."),
    Q("e", "What should an incident report include?", "What happened, when, where, who was involved and what was done",
      ["Only the name of the person to blame and the amount they must pay back", "Only the cost of the loss", "Your opinion of the customer"], "Facts help follow-up and insurance."),
    Q("e", "In a store selling loose food items, which body's licence or registration is needed for food safety?", "FSSAI",
      ["SEBI", "IRDAI", "TRAI"], "FSSAI handles food safety licences and registration."),
    Q("m", "A security tag alarm beeps as a customer leaves. What should staff do?", "Politely ask to check the bag for a tag left on by mistake, following the store's process",
      ["Lock the doors at once and call the police before speaking to the customer at all", "Lock the doors and call the police at once", "Ignore it because alarms are often false"], "Stay polite; many alarms are staff errors."),
    Q("m", "Which control best reduces refund fraud by staff?", "Manager approval and a daily check of refund bills against returned stock",
      ["Allowing any staff to process refunds to save customers' time, with a monthly check", "Doing refunds only in cash", "Not recording refund reasons"], "Two-person checks stop most fraud."),
    Q("m", "A customer asks to see the store's CCTV footage of other shoppers. What should you do?",
      "Decline, explain footage is shared only with authorities through proper process",
      ["Show them the footage on the store's screen if they give a good reason for asking", "Copy it to their phone", "Post it on the store's page"], "Protect other customers' privacy."),
    Q("m", "Loose dal is sold by weight. What does the store need to make sure of?", "The weighing scale is accurate, verified and stamped as required",
      ["The scale always shows at least 10% extra weight so that the store never loses money", "Prices are written only in English", "Customers weigh items themselves at home"], "Legal metrology requires accurate, verified scales."),
    Q("h", "A store's shrinkage was ₹1.8 lakh on sales of ₹90 lakh last quarter and ₹1.2 lakh on sales of ₹80 lakh this quarter. By how many percentage points did the shrinkage rate fall?", "0.5 percentage points",
      ["0.6 percentage points", "1 percentage point", "0.25 percentage points"], "2% to 1.5% = 0.5 points.", chk="(F(18, 900) - F(12, 800)) * 100"),
    Q("h", "Night closing: you find the safe open and ₹15,000 missing. What should you do first?",
      "Secure the area, inform your manager and security, and preserve CCTV and records before questioning anyone",
      ["Question the last cashier on duty at once and ask them to repay the amount", "Make up the amount from the next day's sales quietly so that the books still tally", "Wait a few days to see if it returns"], "Protect evidence and follow the process."),
])
QS["s9"] = ("rsmproj", [
    Q("e", "What makes a store dashboard project convincing?", "Clear KPIs, targets and a short note on what to do next",
      ["Many colourful charts with no targets", "Real customer phone numbers from a store", "A copy of another dashboard with new colours"], "Show insight, not just charts."),
    Q("m", "Which line about your festival sale plan is strongest?", "Planned a Diwali sale for a made-up store: ₹45 lakh target, roster, stock plan and daily tracker",
      ["Made a detailed festival sale plan for a retail store in my final year of college", "Know about festivals and retail in India", "Interested in retail management roles"], "Specific details make it believable."),
    Q("e", "What data should your stock sheet use?", "Made-up but realistic SKUs and counts, with a note saying so",
      ["Real stock data from a store where a friend works, with the store name removed", "Copied data from an online marketplace", "No data, just the template"], "Never share real company data."),
    Q("m", "How should you explain your shrinkage analysis in an interview?", "Situation -> numbers -> cause -> action -> result -> follow-up",
      ["Read out every row of the sheet so the interviewer sees all the work you did", "Only show the final total", "Talk only about the Excel formulas"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your single-store dashboard would work for 50 stores. What is the best answer?",
      "Same KPIs fed from the POS automatically, compared by store and region with exceptions flagged",
      ["Make 50 copies of the same sheet and ask each store manager to fill theirs in by hand daily", "Say big chains do not need dashboards", "Say it would work the same with no changes"], "Show you know how tools scale."),
])

TASKS = {
    "s1": ["Visit a supermarket or apparel store for an hour and map the customer journey: where people stop, ask, wait and leave; write 5 improvements.",
           "Write an opening and closing checklist with timings for a made-up store in your city."],
    "s2": ["Make a cash-closing sheet in Excel with float, cash, card and UPI sales, refunds, voids and a difference column, and test it with sample numbers.",
           "Write a short returns and exchange SOP with who approves what, and a script for explaining it to customers."],
    "s3": ["Build a stock register for 40 SKUs with opening stock, GRN, sales, transfers, closing stock and reorder alerts.",
           "Do a mock cycle count of 20 items at home or in a shop you know and write how you would explain each difference."],
    "s4": ["Draw a simple planogram for one shelf of a grocery or apparel store and explain each placement choice.",
           "Photograph (where allowed) or sketch 3 store displays and write what works and what you would change."],
    "s5": ["Role-play 3 customer situations with a friend (price objection, return without bill, angry customer) and note what you would improve.",
           "Make a small sheet with a week of made-up footfall, bills and sales; calculate conversion, ATV and UPT each day."],
    "s6": ["Build a weekly roster for 14 staff across 2 shifts with weekly offs, more staff at peak times and no one working more than the set hours.",
           "Write a 2-week training plan for a new sales associate with daily goals and a buddy."],
    "s7": ["Build a one-page store dashboard in Excel or Google Sheets: sales vs target, footfall, conversion, ATV, UPT, margin and shrinkage.",
           "Make a simple monthly store P&L with sales, gross margin, rent, salaries and other costs, and write 3 ways to improve profit."],
    "s8": ["Walk a store and list 10 loss prevention and safety checks (exits, CCTV, tags, cash, licences) with a pass or fail for each.",
           "Write an incident report for a made-up case of a tag alarm at the exit, following a polite and fair process."],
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
