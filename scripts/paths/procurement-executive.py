#!/usr/bin/env python3
"""Procurement / Purchase Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/procurement-executive.py            write both files
python3 scripts/paths/procurement-executive.py --verify   also check every number question by computing it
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


ROLE = "procurement-executive"
TITLE = "Procurement / Purchase Executive"
SHIFT = 5

# ---------------------------------------------------------------- roadmap

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
RUTGERS = web("Supply Chain Management Specialization (Rutgers, Coursera, free to audit)", "https://www.coursera.org/specializations/supply-chain-management")
CIPS = web("CIPS: procurement and supply knowledge and certifications", "https://www.cips.org/")
ASCM = web("ASCM (APICS): supply chain standards and certifications", "https://www.ascm.org/")
GEM = web("GeM (Government e-Marketplace)", "https://gem.gov.in/")
CPPP = web("Central Public Procurement Portal", "https://eprocure.gov.in/")
GSTT = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")
SAPL = web("SAP Learning: free courses including SAP MM and sourcing", "https://learning.sap.com/")
UDYAM = web("Udyam registration (MSME)", "https://udyamregistration.gov.in/")
NPTEL = web("NPTEL: free courses from IITs (search purchasing and supply chain)", "https://nptel.ac.in/")
ICC = web("ICC: Incoterms rules", "https://iccwbo.org/business-solutions/incoterms-rules/")
PBI = web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")

S = []
S.append(step(1, "Procurement basics and procure-to-pay", "2 weeks",
    [("Core", ["What procurement does", "Direct vs indirect buying", "Procure-to-pay: PR, PO, GRN, invoice, payment", "Purchase requisition and approvals",
               "Goods vs services buying", "Who procurement works with", "Ethics and conflicts of interest"]),
     ("Advanced", ["Centralised vs decentralised buying", "Category management basics", "Kraljic matrix", "Procurement policy and delegation of authority",
                   "Public procurement basics (GFR awareness)"])],
    tips(["Draw your company's P2P flow and name the owner of each step.", "Learn the buyer's words: PR, PO, RFQ, L1, MOQ, lead time, GRN, 3-way match."],
         ["Placing orders before a PR is approved.", "Accepting gifts from suppliers you are evaluating."],
         ["Explaining P2P end to end with one example", "Placing items on the Kraljic matrix with reasons"]),
    [CIPS, RUTGERS, NPTEL, yt("NPTEL", "nptelhrd")],
    note="Procurement Executives buy the goods and services a company needs at the right price, quality and time, from reliable suppliers, with clean paperwork."))
S.append(step(2, "Sourcing, RFQs and quotation comparison", "2 weeks",
    [("Core", ["Finding suppliers", "RFI, RFQ and RFP", "Writing a clear specification", "Comparative statement of quotes", "L1 and techno-commercial evaluation",
               "Landed cost per unit", "Samples and trial orders"]),
     ("Advanced", ["E-auctions and reverse auctions", "Single, sole and dual sourcing", "Supplier visits and audits", "Make or buy decisions", "Local vs import sourcing"])],
    tips(["Send every supplier the same specification and terms so quotes compare fairly.", "Compare landed cost, not quoted price."],
         ["Picking L1 without checking the specification matches.", "Sharing one supplier's price with another."],
         ["A comparative statement that a manager approves in one read", "Adding a second source before a shortage"]),
    [CIPS, GEM, CPPP, XL]))
S.append(step(3, "Purchase orders, contracts and terms", "2 weeks",
    [("Core", ["Parts of a purchase order", "Delivery terms and schedules", "Payment terms", "Price basis: ex-works, delivered, Incoterms", "Rate contracts and blanket POs",
               "PO amendments and cancellations", "Warranty and penalty clauses"]),
     ("Advanced", ["Service orders and SLAs", "Annual maintenance contracts", "Price escalation clauses", "Contract renewals and expiry tracking", "Working with legal on contracts"])],
    tips(["Put every agreed term in the PO; verbal promises do not survive disputes.", "Track contract expiry dates 60 days ahead."],
         ["Raising a PO after the goods have already arrived.", "Leaving delivery dates and payment terms blank."],
         ["A blanket PO that cuts paperwork for repeat items", "A clean amendment trail for every price change"]),
    [CIPS, ICC, SAPL, NPTEL]))
S.append(step(4, "Supplier management and MSME vendors", "2 weeks",
    [("Core", ["Vendor onboarding: PAN, GSTIN, bank details", "Vendor master data", "Supplier scorecards", "On-time and quality ratings", "Supplier meetings and reviews",
               "MSME suppliers and Udyam registration", "Handling rejections and complaints"]),
     ("Advanced", ["Supplier development", "Supplier risk and financial health", "Approved vendor lists", "Supplier code of conduct", "Blacklisting and exit"])],
    tips(["Review top suppliers every quarter with on-time, quality and price data.", "Check GSTIN status before onboarding a vendor."],
         ["Creating duplicate vendor codes for the same supplier.", "Ignoring an MSME supplier's payment due dates."],
         ["Turning a weak supplier into a reliable one", "A scorecard suppliers accept as fair"]),
    [UDYAM, GSTT, CIPS, RUTGERS]))
S.append(step(5, "Negotiation and cost analysis", "3 weeks",
    [("Core", ["Preparing for a negotiation", "BATNA and walk-away price", "Price vs total cost of ownership", "Cost breakdown and should-cost", "Volume discounts",
               "Payment terms as a lever", "Savings calculation"]),
     ("Advanced", ["Raw material price indices", "Negotiating long-term contracts", "Win-win vs hard bargaining", "Handling price increase requests", "Documenting negotiation outcomes"])],
    tips(["Know your walk-away price and your alternative before you start.", "Trade terms: give on what costs you little, ask for what matters."],
         ["Negotiating only on price and ignoring quality and delivery.", "Claiming savings that never show in the books."],
         ["Getting a price freeze for a year in a rising market", "Saving money through better payment terms"]),
    [CIPS, RUTGERS, XL, yt("Leila Gharani", "LeilaGharani")],
    milestone="Purchase Executive (junior)"))
S.append(step(6, "GST invoices and the 3-way match", "2 weeks",
    [("Core", ["What a valid GST tax invoice shows", "CGST, SGST and IGST on purchases", "Input tax credit basics for buyers", "3-way match: PO, GRN, invoice",
               "Price and quantity variances", "Debit and credit notes", "Supplier invoice queries"]),
     ("Advanced", ["GSTR-2B and supplier filing (awareness)", "Reverse charge (awareness)", "E-invoices and IRN (awareness)", "TDS on purchases (awareness, check with finance)",
                   "Working with accounts payable"])],
    tips(["Never approve an invoice that does not match the PO and GRN without a documented reason.", "Ask finance about tax treatment; do not guess."],
         ["Paying the full invoice when only part was received.", "Ignoring a supplier's wrong GSTIN on the invoice."],
         ["Clearing invoice blocks within a week", "Spotting a price variance before payment"]),
    [GSTT, web("CBIC: GST information", "https://www.cbic.gov.in/"), SAPL, NPTEL]))
S.append(step(7, "ERP and e-procurement: SAP MM, GeM and portals", "3 weeks",
    [("Core", ["ERP basics for buyers", "SAP MM: material master and vendor master", "SAP: PR (ME51N), PO (ME21N), GR (MIGO), invoice (MIRO)", "Purchase info records",
               "Open PO and pending GRN reports", "Excel: SUMIFS, XLOOKUP and pivots", "E-procurement portals"]),
     ("Advanced", ["GeM for government buyers and sellers", "Central Public Procurement Portal and e-tenders", "Release strategy and approvals in SAP", "SAP Ariba (awareness)",
                   "Power BI for spend dashboards"])],
    tips(["Learn to run open PO and pending GRN reports every morning.", "Keep material and vendor master data clean; bad masters cause bad orders."],
         ["Creating new material codes for items that already exist.", "Changing a released PO without the approval trail."],
         ["A weekly open-PO follow-up that cuts late deliveries", "A spend dashboard built from ERP exports"]),
    [SAPL, GEM, CPPP, XL, PBI, yt("ExcelIsFun", "excelisfun"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")]))
S.append(step(8, "Inventory, planning and procurement KPIs", "2 weeks",
    [("Core", ["Reorder point and safety stock", "EOQ and MOQ", "Lead time follow-up", "Spend analysis", "Savings and cost avoidance", "PO cycle time",
               "Supplier on-time delivery"]),
     ("Advanced", ["Pareto (80/20) of spend", "Maverick spend", "Monthly procurement MIS", "Sustainable and local sourcing", "Certifications: CIPS and ASCM"])],
    tips(["Report savings that finance agrees with, using a clear baseline.", "Use spend analysis to choose where to negotiate first."],
         ["Ordering large lots for a discount and filling the store with slow stock.", "Reporting savings without a baseline price."],
         ["Cutting maverick spend with a simple catalogue", "A one-page MIS leadership reads every month"]),
    [ASCM, CIPS, XL, PBI, yt("Leila Gharani", "LeilaGharani")],
    milestone="Procurement Executive, Purchase Executive"))

PROJECTS = [
    project("Quotation comparison and supplier choice",
            "For one made-up item, collect 4 made-up quotes with price, freight, GST, payment terms, lead time and quality history, build a comparative statement on landed cost and recommend a supplier."),
    project("Supplier scorecard for 10 vendors",
            "From made-up PO and GRN data, score 10 suppliers on on-time delivery, quality rejections and price, with weights, and write review notes for the weakest two."),
    project("Spend analysis and savings plan",
            "From 12 months of made-up PO data, show spend by category and supplier, find the top 20% of suppliers by spend, and propose 3 savings ideas with rupee values."),
    project("P2P flow and 3-way match checker",
            "Map the procure-to-pay flow for a made-up company and build an Excel sheet that matches PO, GRN and invoice lines and flags price and quantity variances."),
]
S.append(projects_step(PROJECTS, "3-4 weeks", "Procurement Executive (entry level)",
    tips(["Use made-up but realistic data: Indian suppliers' kinds of items, rupee prices, GST.", "End each project with a decision and its rupee effect."],
         ["Real supplier prices or contracts from an employer.", "Comparisons with no recommendation."],
         ["A short video walking through your comparative statement", "A what-if: steel prices rise 8%, what changes?"]),
    [XL, PBI]))
S.append(interview_step("Need -> Market -> Options -> Total cost -> Negotiate -> Contract -> Review",
    ["Procurement basics round", "Quotation comparison and cost maths", "Negotiation role play", "Supplier and delivery scenarios", "ERP and Excel test",
     "Explaining your own projects"],
    tips(["Practise landed cost, savings and EOQ maths until it is quick.", "In negotiation role plays, state your target, walk-away and trade-offs."],
         ["Promising savings you cannot prove with numbers.", "Answering tax questions with guesses; say you would check with finance."],
         ["Explaining why you did not pick L1 once, with data", "Showing a scorecard or comparative statement you built"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Buy the right goods and services at the right price: procure-to-pay, RFQs and quote comparison, POs and contracts, supplier management, negotiation, GST invoices and 3-way match, SAP MM and GeM, and procurement KPIs. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right quality, right price, right supplier, on time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA, engineering or MBA (operations or supply chain) graduate", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in stores, purchase support, accounts payable or sales coordination", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already raises POs or handles suppliers at work", "time": "1-2 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: start as Purchase Assistant, Procurement Trainee, Buyer Trainee or Purchase Coordinator in a manufacturing, construction, pharma, retail or hospital company; learn ERP, quote comparison and supplier follow-up well and you grow into a buyer.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run procure-to-pay from requisition to payment", "Send RFQs and compare quotes on landed cost",
               "Raise clear POs and track contracts and terms", "Onboard, rate and review suppliers including MSMEs",
               "Negotiate on total cost and report real savings", "Use SAP MM, GeM and Excel for buying and spend reports"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("prbase", [
    Q("e", "Which is the usual order in procure-to-pay?", "Requisition, purchase order, goods receipt, invoice, payment",
      ["Invoice, payment, requisition, purchase order, goods receipt", "Purchase order, payment, invoice, requisition, goods receipt",
       "Goods receipt, requisition, payment, invoice, purchase order"], "Need first, then order, receipt, bill and payment."),
    Q("e", "Buying steel for products a factory makes is...", "Direct procurement",
      ["Indirect procurement of office supplies", "Services procurement for facility work", "Capital procurement of buildings only"], "Direct items go into the product."),
    Q("e", "A purchase requisition (PR) is...", "An internal request asking procurement to buy something",
      ["A supplier's bill sent after delivery of goods", "A legal contract signed with a supplier for a year", "A delivery note sent with the truck by the supplier with the goods"],
      "The PR comes before the PO."),
    Q("e", "A supplier offers you an expensive phone during a tender you are evaluating. What should you do?", "Decline it and report it as per company policy",
      ["Accept it, since gifts are part of business", "Accept it but give the supplier no extra marks", "Ask for a cheaper gift so it looks less bad"],
      "Gifts during evaluation create a conflict of interest."),
    Q("m", "In the Kraljic matrix, a low-value item with very few suppliers and high supply risk is...", "A bottleneck item",
      ["A leverage item", "A strategic item", "A non-critical item"], "Low profit impact, high supply risk = bottleneck."),
    Q("m", "Office stationery and housekeeping services are examples of...", "Indirect procurement",
      ["Direct procurement of production inputs", "Import procurement under customs bond", "Raw material procurement for the plant"], "They support the business but do not go into products."),
    Q("m", "A manager can approve POs up to ₹5 lakh. A PO for ₹7.2 lakh is ready. What should happen?", "Send it to the next approver as per the delegation of authority",
      ["Split it into two POs below ₹5 lakh each so the manager can sign both", "Let the manager approve it this one time", "Release it now and get approval later"],
      "Splitting to avoid approval limits breaks policy."),
    Q("m", "Which team does procurement work with to agree what exactly should be bought?", "The user department that raised the need",
      ["Only the supplier's sales team", "Only the security team at the gate", "Only the marketing team"], "Users define the requirement; procurement buys it."),
    Q("h", "A plant buys the same bearing at different prices from 5 locations. What is a sensible first step?",
      "Combine the demand and agree one rate contract for all locations",
      ["Let each location keep buying on its own since they know local suppliers", "Stop buying bearings for a quarter", "Ask each plant to find a new supplier"],
      "Pooling volume improves price and control."),
    Q("h", "In the Kraljic matrix, high-spend items with many capable suppliers are leverage items. What strategy fits them?",
      "Use competition, tenders and volume to get the best terms", ["Sign a long single-source partnership at any price to secure supply",
                                                                      "Hold large buffer stock because supply is risky", "Spend little effort since they barely matter"],
      "Many suppliers + high spend = use buying power."),
])
QS["s2"] = ("prsrc", [
    Q("e", "An RFQ (request for quotation) asks suppliers to...", "Quote a price and terms for a clearly defined item or service",
      ["Send their company history, client list and factory photos only", "Deliver goods before any price is agreed", "Pay a fee to be considered for business"], "RFQs are for defined needs."),
    Q("e", "L1 in a quotation comparison means...", "The lowest-priced bidder that meets the requirement",
      ["The first supplier to reply to the RFQ", "The largest supplier by annual turnover", "The supplier with the longest relationship"], "L1, L2, L3 rank by price."),
    Q("e", "A comparative statement is...", "A table comparing quotes side by side on price, terms and other factors",
      ["A supplier's bank statement for credit checks", "A letter from one supplier comparing itself with its competitors", "A statement of goods sent back to the vendor"],
      "It supports the buying decision."),
    Q("e", "Why send the same specification to every supplier?", "So that all quotes are for the same thing and can be compared fairly",
      ["So suppliers can copy each other's prices", "So that the specification can be skipped later when the PO is raised", "So the cheapest one can change the spec freely"],
      "Different specs make price comparison meaningless."),
    Q("m", "Supplier A quotes ₹100 per unit plus ₹5 freight. Supplier B quotes ₹98 plus ₹9 freight. Which landed cost is lower?", "A at ₹105 per unit",
      ["B at ₹98 per unit", "B at ₹107 per unit", "A at ₹100 per unit"], "A: 100 + 5 = 105; B: 98 + 9 = 107.", chk="100 + 5"),
    Q("m", "An RFP is usually used when...", "The need is complex and suppliers must propose their solution and approach",
      ["The item is a simple catalogue part with a fixed spec", "You only want a quick price for a known item", "You already have a fixed price contract"],
      "RFP = request for proposal."),
    Q("m", "The L1 supplier's sample failed your quality test. What do you do?", "Reject the offer as technically unfit and move to the next qualified bidder",
      ["Order from L1 anyway because the price is lowest and samples often vary", "Ask L1 to just change the test report", "Cancel the whole RFQ and stop buying"],
      "Price is compared only among bids that meet the spec."),
    Q("m", "Only one supplier in India makes a patented part. This is called...", "Sole sourcing",
      ["Dual sourcing", "Multiple sourcing", "Reverse auction"], "Sole = only one exists; single = you chose one of many."),
    Q("h", "A reverse auction is used for a standard packaging item with 8 qualified suppliers. What is the main benefit?",
      "Live competition between qualified suppliers drives the price down openly",
      ["It removes the need to check any quality", "Suppliers bid upward like a normal auction, and the highest bid wins the order", "It guarantees delivery on time by law"],
      "Bids go down; quality must still be pre-qualified."),
    Q("h", "Importing a part costs ₹180 against ₹200 locally, but adds 45 days lead time and currency risk. What should you also count?",
      "Extra inventory, duty, freight, clearing cost and exchange-rate risk", ["Nothing else; ₹20 cheaper per part is always the better deal for the plant", "Only the colour of the packaging",
                                                                             "Only the supplier's office address"], "Compare total landed and risk cost."),
])
QS["s3"] = ("prpo", [
    Q("e", "Which is NOT normally part of a purchase order?", "The buyer's personal salary details",
      ["Item description, quantity and price", "Delivery date and delivery address", "Payment terms and tax details"], "POs hold commercial terms, not HR data."),
    Q("e", "'Net 30' payment terms mean...", "Payment is due 30 days after the invoice date or agreed trigger",
      ["A 30% discount for paying at once", "Payment 30 days before the goods are sent from the supplier's factory", "Only 30 units may be ordered in a month"], "Terms set the due date."),
    Q("e", "A rate contract or blanket PO is useful for...", "Items bought often, at agreed rates, with releases as needed",
      ["One-time purchase of a single machine", "Buying something you will never need again, such as a one-off project item", "Paying salaries to contract staff"], "It saves repeated negotiation."),
    Q("e", "Why put agreed delivery dates in the PO?", "So late deliveries can be tracked and handled under the agreed terms",
      ["So the supplier can choose any date they like within the financial year", "So the PO looks longer and more formal", "So the GST rate becomes lower"], "Written terms can be enforced."),
    Q("m", "A PO is for 200 units at ₹450 with a 10% discount. What is the PO value before GST?", "₹81,000", ["₹90,000", "₹89,550", "₹72,000"],
      "200 x 450 = 90,000; less 10% = 81,000.", chk="200 * 450 * F(90, 100)"),
    Q("m", "The supplier agrees to a new price after a PO was released. What is the right way to change it?", "Raise a PO amendment with approval and a reason",
      ["Change the price on the invoice only", "Tell the supplier verbally and leave the PO", "Cancel the GRN and make a new one"], "Amendments keep an audit trail."),
    Q("m", "A penalty (liquidated damages) clause in a PO usually covers...", "A deduction if the supplier delivers late beyond the agreed date",
      ["A bonus paid when the buyer pays late", "A fine paid by the buyer for early delivery", "The supplier's tax payment to the government for the order value"], "It sets a known cost for delay."),
    Q("m", "Goods were received last week and the user now asks you to 'make a PO'. What is this called and why is it a problem?",
      "An after-the-fact PO; it bypasses approvals and price checks", ["A blanket PO; it is the normal practice for urgent items in most plants", "A rate contract; it saves money",
                                                                     "A service order; nothing is wrong"], "POs should come before commitment."),
    Q("h", "A steel contract has a price escalation clause linked to an index. The index rose 6% and steel is 50% of the item cost. Roughly how much should the price rise?",
      "3%", ["6%", "12%", "50%"], "50% x 6% = 3% of the item price.", chk="F(50, 100) * 6"),
    Q("h", "An annual maintenance contract for 40 AC units expires in 3 weeks and nobody has started renewal. What is the lesson?",
      "Track contract expiry dates and start renewals 60 to 90 days ahead", ["Contracts renew themselves on the same terms without any paperwork",
                                                                              "Wait until the units break down first", "Ask the supplier to remind you next time"],
      "Late renewals mean weak negotiation and service gaps."),
])
QS["s4"] = ("prven", [
    Q("e", "Which documents are usually collected when onboarding an Indian vendor?", "PAN, GSTIN, bank details and a cancelled cheque",
      ["Only a visiting card and phone number", "Their customer list and price list for others", "Personal photos of the owner's family"], "These support tax and payment."),
    Q("e", "Udyam registration shows that a supplier is...", "A registered micro, small or medium enterprise (MSME)",
      ["A company listed on the stock exchange", "A foreign supplier with a registered branch office in India", "A government department selling goods"], "Udyam is the MSME registration."),
    Q("e", "A supplier scorecard rates suppliers on...", "Measurable factors such as on-time delivery, quality and price",
      ["How friendly and quick their sales person is on calls and visits", "The size and look of their office building", "How many gifts they send at Diwali"], "Use data, not feelings."),
    Q("e", "Why avoid two vendor codes for the same supplier?", "It causes duplicate payments, split spend data and control gaps",
      ["It makes the supplier's GST rate lower on every second invoice", "It lets the supplier deliver faster", "It is required by the GST law"], "Clean vendor master data matters."),
    Q("m", "Weights: price 40%, quality 35%, delivery 25%. A supplier scores 80, 90 and 70. What is the weighted score?", "81",
      ["80", "78", "84"], "0.4 x 80 + 0.35 x 90 + 0.25 x 70 = 32 + 31.5 + 17.5 = 81.", chk="F(40, 100) * 80 + F(35, 100) * 90 + F(25, 100) * 70"),
    Q("m", "Of 110 POs to a supplier last quarter, 88 were delivered on time. What is the on-time rate?", "80%", ["88%", "78%", "22%"],
      "88 / 110 = 80%.", chk="F(88, 110) * 100"),
    Q("m", "An MSME supplier's invoices are often paid late because of internal delays. Why should this be fixed quickly?",
      "MSMEs have legal protection on payment delays, and delays strain them",
      ["MSME suppliers can never ask for payment at all", "Late payment to MSMEs earns the buyer an automatic discount under the rules", "MSME rules apply only to government buyers"],
      "Check the law and terms with finance; pay on time."),
    Q("m", "A supplier's rejection rate jumped from 1% to 6%. What is the best first step?", "Share the data, find the root cause together and agree a corrective plan",
      ["Blacklist them at once and move all orders to the next cheapest supplier", "Ignore it, since rejects are normal", "Ask stores to accept the rejects quietly"], "Fix the cause before switching."),
    Q("h", "Your only supplier for a critical casting is in financial trouble. What should you do?", "Start qualifying a second source while supporting the current one",
      ["Wait and hope the supplier recovers, since changing castings takes time", "Pay a year in advance to help them", "Stop production until they recover"], "Reduce single-source risk early."),
    Q("h", "Before adding a new vendor, the GSTIN shows 'cancelled' on the GST portal. What is the right action?",
      "Do not onboard until the vendor gives a valid active GSTIN or a valid reason", ["Onboard them now and check again next year",
                                                                                         "Use another supplier's GSTIN on the invoices", "Pay them in cash to avoid GST issues"],
      "Invoices from a cancelled GSTIN create input tax credit problems."),
])
QS["s5"] = ("prneg", [
    Q("e", "BATNA in negotiation means...", "Your best alternative if this deal does not happen",
      ["The highest price the supplier can quote", "A bank account used for advance payments", "A tax form signed at the end of a deal"], "A strong BATNA gives you power."),
    Q("e", "Total cost of ownership (TCO) includes...", "Price plus running, upkeep and disposal costs over its life",
      ["Only the purchase price shown on the quote", "Only the GST paid on the purchase invoice", "Only the freight paid to bring it to site"], "Cheap to buy can be costly to own."),
    Q("e", "Before a negotiation, what should you set?", "Your target price, walk-away price and what you can trade",
      ["Only the date and time of the meeting", "A plan to accept whatever is offered first to keep the relationship warm", "Which supplier staff you like the most"], "Preparation drives results."),
    Q("e", "A volume discount means...", "A lower unit price for buying larger quantities",
      ["A higher price for buying larger quantities", "A discount for buying smaller quantities", "A fine for late payment of invoices"], "Check you can use the extra stock."),
    Q("m", "Old price ₹250, new negotiated price ₹235, annual volume 4,000 units. What is the annual saving?", "₹60,000", ["₹15,000", "₹6,000", "₹9,40,000"],
      "(250 - 235) x 4,000 = 60,000.", chk="(250 - 235) * 4000"),
    Q("m", "Machine A costs ₹5 lakh with ₹50,000 a year running cost; B costs ₹4 lakh with ₹90,000 a year. Over 5 years, which is cheaper and by how much?",
      "A, by ₹1 lakh", ["B, by ₹90,000", "A, by ₹40,000", "B, by ₹2 lakh"], "A: 5 + 2.5 = 7.5 lakh; B: 4 + 4.5 = 8.5 lakh.",
      chk="F((400000 + 5 * 90000) - (500000 + 5 * 50000), 100000)"),
    Q("m", "A supplier offers 2% off for payment in 10 days instead of 30. On a ₹1,00,000 invoice, what is the saving?", "₹2,000", ["₹200", "₹20,000", "₹3,000"],
      "2% of 1,00,000 = 2,000.", chk="F(2, 100) * 100000"),
    Q("m", "A supplier asks for a 12% price rise citing raw material costs. What should you ask for first?",
      "A cost breakdown: the raw material share and how much it moved", ["Nothing; accept it to keep them happy, since a supplier change is risky",
                                                                                              "Their personal income details", "A gift to balance the increase"],
      "Only the raw material share should move with its index."),
    Q("h", "Raw material is 40% of a part priced at ₹500. The material index fell 10%. What price reduction is fair to ask for?", "₹20 per part",
      ["₹50 per part", "₹40 per part", "₹10 per part"], "40% x 500 = 200; 10% of 200 = 20.", chk="F(40, 100) * 500 * F(10, 100)"),
    Q("h", "Finance says your claimed savings of ₹12 lakh do not show in the accounts. What is the most likely issue?",
      "Savings were measured against quotes, not the last price paid", ["Finance does not count savings that come from negotiation, only from volume",
                                                                                              "Savings never show in any accounts", "The GST rate changed during the year"],
      "Use an agreed baseline such as last price paid."),
])
QS["s6"] = ("prinv", [
    Q("e", "A 3-way match compares...", "The purchase order, the goods receipt and the supplier invoice",
      ["The quote, the sample and the brochure", "The PR, the budget and the salary sheet", "The invoice, the e-way bill and the LR only"], "All three must agree before payment."),
    Q("e", "Taxable value is ₹50,000 and GST is 18%. What is the invoice total?", "₹59,000", ["₹50,900", "₹68,000", "₹41,000"],
      "50,000 x 1.18 = 59,000.", chk="50000 * F(118, 100)"),
    Q("e", "A supplier in Gujarat bills a buyer in Maharashtra. Which tax should the invoice show?", "IGST",
      ["CGST and SGST of Gujarat", "CGST and SGST of Maharashtra", "No GST, since it is a business sale"], "Inter-state supply attracts IGST."),
    Q("e", "Which detail must be correct on a supplier's GST invoice for the buyer?", "The buyer's GSTIN and name",
      ["The buyer's personal mobile number only", "The supplier's favourite colour", "The truck driver's home address"], "A wrong GSTIN affects input tax credit."),
    Q("m", "PO: 500 units at ₹40. GRN: 480 units. Invoice: 500 units at ₹40. What amount (before tax) should be approved?", "₹19,200",
      ["₹20,000", "₹800", "₹19,600"], "Pay for what was received: 480 x 40.", chk="480 * 40"),
    Q("m", "The PO price is ₹120 but the invoice says ₹126. What is the price variance?", "5.0%", ["6.0%", "4.76%", "12.6%"],
      "(126 - 120) / 120 = 5%.", chk="F(126 - 120, 120) * 100"),
    Q("m", "A buyer returns 20 rejected units to the supplier. Under GST, which document does the supplier usually issue to reduce the invoice?", "A credit note",
      ["A fresh purchase order", "A delivery challan", "A goods receipt note"], "The supplier's credit note reduces the tax and value."),
    Q("m", "Input tax credit for the buyer depends partly on the supplier...", "Reporting the invoice in their GST filings",
      ["Sending the goods by the cheapest truck", "Having an office in the same city", "Giving a discount on the invoice"], "GSTR-2B reflects suppliers' filings."),
    Q("h", "An invoice is blocked in the ERP for a quantity mismatch, and the supplier calls daily. What should you do?",
      "Check the GRN with stores, then either fix the receipt or get a corrected invoice", ["Unblock it and pay in full to stop the calls",
                                                                                            "Tell the supplier it is an accounts issue only and stop taking the calls", "Delete the invoice from the ERP"],
      "Resolve the root mismatch."),
    Q("h", "A tax question comes up on reverse charge for a service you bought. What is the right approach for a procurement executive?",
      "Flag it to finance or the tax team and follow their guidance", ["Decide the tax treatment yourself to save time",
                                                                      "Ask the supplier to pick whatever rate they like", "Skip tax on that PO altogether"],
      "Tax decisions belong with finance."),
])
QS["s7"] = ("prerp", [
    Q("e", "In SAP, which transaction is commonly used to create a purchase order?", "ME21N", ["MIRO", "VA01", "FB60"],
      "ME21N creates POs; MIRO posts supplier invoices."),
    Q("e", "In SAP, MIRO is used for...", "Logistics invoice verification of supplier invoices",
      ["Creating a sales order for a customer from a quotation", "Creating a new purchase requisition", "Printing employee pay slips"], "MIRO checks invoices against PO and GR."),
    Q("e", "A small furniture maker in Hyderabad wants to sell office desks to central government offices online. Where should it register as a seller?", "GeM (Government e-Marketplace)",
      ["The e-way bill portal", "ICEGATE, the customs portal", "The income tax e-filing portal"], "Government buyers purchase common items from sellers registered on GeM."),
    Q("e", "A purchasing info record in SAP stores...", "The price and terms for a material from a specific vendor",
      ["The employee's leave balance", "The plant's electricity bill", "The customer's delivery address and the route used for dispatch"], "It defaults prices into POs."),
    Q("m", "Which report helps you chase suppliers every morning?", "Open POs with due and overdue delivery dates",
      ["Last year's closed sales orders", "The staff birthday list", "Completed and paid invoices"], "Follow up on what is still pending."),
    Q("m", "A user asks for a new material code for 'Bolt M10 x 50'. An identical item already exists. What should you do?",
      "Use the existing code to avoid duplicate masters", ["Create a new code since the user asked", "Create two codes to be safe",
                                                                                                   "Buy without any code at all"], "Duplicate materials split stock and spend."),
    Q("m", "Which Excel function totals spend for one supplier from a PO export?", "SUMIFS", ["CONCAT", "TRIM", "NOW"],
      "SUMIFS adds values that meet conditions."),
    Q("m", "Release strategy in SAP purchasing is used to...", "Route POs or PRs for approval by value or other rules",
      ["Release imported goods from a customs bonded warehouse", "Release salaries to staff", "Release trucks from the gate"], "Approvals are built into the system."),
    Q("h", "Your spend data shows 'Tata Steel', 'TATA STEEL LTD' and 'Tata Steel Limited' as three suppliers. What should you do before analysis?",
      "Clean and group them as one supplier in the data and fix the vendor master", ["Report them as three separate suppliers, as the ERP shows them, to stay accurate",
                                                                                      "Delete two of them from the report", "Ignore spend from all three"],
      "Dirty names hide true spend per supplier."),
    Q("h", "A government department wants to buy standard laptops. Where would it usually look first?", "GeM, where such common items are listed",
      ["A private social media group", "Only a single known dealer by phone", "An overseas website with no tender"],
      "GeM is the usual route for common-use items in public buying."),
])
QS["s8"] = ("prkpi", [
    Q("e", "MOQ stands for...", "Minimum order quantity", ["Maximum order quality", "Monthly order queue", "Material on quotation"],
      "The smallest quantity a supplier will sell."),
    Q("e", "Maverick spend is...", "Buying outside agreed contracts, suppliers or processes",
      ["Spend approved by the board for capital projects", "Spend on rate contracts", "Spend planned in the budget"], "It loses negotiated prices and control."),
    Q("e", "PO cycle time measures...", "The time from an approved requisition to a released PO",
      ["The time a truck takes to unload", "The time to pay staff", "The life of a machine"], "Shorter cycle time means faster buying."),
    Q("e", "Spend analysis helps procurement to...", "See where money goes and decide where to negotiate first",
      ["Decide staff salaries", "Design products", "Plan festival holidays and staff leave for the buying team"], "Focus effort on big spend areas."),
    Q("m", "Daily usage is 40 units, lead time is 7 days and safety stock is 100. What is the reorder point?", "380 units",
      ["280 units", "140 units", "740 units"], "40 x 7 + 100 = 380.", chk="40 * 7 + 100"),
    Q("m", "Annual demand 9,000 units, ordering cost ₹400 per order, holding cost ₹20 per unit per year. What is the EOQ?", "600 units",
      ["180 units", "360 units", "900 units"], "Square root of (2 x 9,000 x 400 / 20) = square root of 3,60,000 = 600.", chk="600 if F(2 * 9000 * 400, 20) == 600 ** 2 else 0"),
    Q("m", "The top 20 suppliers account for ₹8 crore of ₹10 crore spend. What share is that?", "80%", ["20%", "8%", "125%"],
      "8 / 10 = 80%.", chk="F(8, 10) * 100"),
    Q("m", "A supplier gives a 5% discount if you buy 6 months of stock at once. What should you check first?",
      "Holding cost, storage space, shelf life and cash tied up, against the saving", ["Nothing else; any discount over 3% is worth taking for regular items",
                                                                                         "Only the supplier's logo", "Only the truck colour"],
      "Big lots can cost more than they save."),
    Q("h", "Average PO cycle time is 9 days. Most delay is waiting for approvals of small POs. What is the best fix?",
      "Raise approval limits or use catalogues for low-value, repeat items", ["Add another level of approval for every PO",
                                                                               "Stop raising POs for small items and pay cash", "Ask users to raise PRs less often"],
      "Match control effort to risk and value."),
    Q("h", "A buyer's savings report says ₹30 lakh, but 18 lakh came from buying less volume. How should savings be reported?",
      "Separate price savings from volume reduction and use an agreed baseline", ["Report all ₹30 lakh as price savings",
                                                                                  "Report nothing at all", "Report the full ₹30 lakh as savings, since total spend really did fall by that much"],
      "Clear definitions make savings credible."),
])
QS["s9"] = ("prproj", [
    Q("e", "Which data should your procurement projects use?", "Made-up or public data, labelled clearly",
      ["Your employer's real supplier contracts", "A friend's company price list", "Suppliers' bank details from work"], "Never share confidential data."),
    Q("m", "Which line about a quotation comparison project is strongest?",
      "Compared 4 made-up quotes on landed cost; L2 beat L1 by ₹38 per unit",
      ["Did a quotation comparison in Excel with many formulas and colourful charts", "Know how to compare quotations", "Interested in procurement work"],
      "It shows method and a measured result."),
    Q("m", "In an interview you present your spend analysis. What should come first?", "The question, the main finding and its rupee value",
      ["The Excel shortcuts you used in the analysis", "A list of every chart you could make", "How long you spent on formatting"], "Answer first, then evidence."),
    Q("e", "What makes a supplier scorecard project convincing?", "Clear weights, measured data and actions for weak suppliers",
      ["As many colours and charts as possible on one page", "Scores based on gut feeling", "Only the supplier names"], "Data and actions matter."),
    Q("h", "The interviewer asks why your 3-way match sheet flags a 2% price variance. What is a good answer?",
      "It flags invoice prices above the PO for checking, at a tolerance agreed with finance",
      ["Because 2% sounded like a good number and most other templates use it too", "Because suppliers always overcharge", "Because the ERP cannot do it"], "Explain the control and its basis."),
])

TASKS = {
    "s1": ["Draw the procure-to-pay flow for a made-up manufacturing company, naming who owns each step and which document is created.",
           "Place 12 items a hospital buys (from syringes to an MRI service contract) on the Kraljic matrix and write a one-line strategy for each."],
    "s2": ["Write an RFQ for 1,000 corrugated boxes with a clear specification, delivery terms and evaluation criteria.",
           "Build a comparative statement in Excel for 4 made-up quotes with price, freight, GST, payment terms and lead time, and recommend a supplier."],
    "s3": ["Draft a sample purchase order with all key fields: items, quantity, price, taxes, delivery date, payment terms, warranty and penalty clause.",
           "Make a contract tracker for 10 made-up contracts with expiry dates and a column that flags renewals due in the next 90 days."],
    "s4": ["Write a vendor onboarding checklist for an Indian supplier, including GSTIN and Udyam checks and bank detail verification.",
           "Build a weighted scorecard for 8 made-up suppliers and draft a polite review email to the weakest one with data and asks."],
    "s5": ["Prepare a one-page negotiation plan for a supplier asking for a 10% price rise: target, walk-away, BATNA, cost breakdown questions and trade-offs.",
           "Compare two machines on 5-year total cost of ownership in Excel and recommend one."],
    "s6": ["Build a 3-way match sheet in Excel for 20 made-up PO, GRN and invoice lines that flags price and quantity variances.",
           "Write a short guide for users on what a valid supplier GST invoice must show, and which questions to send to finance."],
    "s7": ["Write the SAP MM steps (with transaction codes) from PR to invoice for one made-up item, with screenshots from a free SAP learning demo if available.",
           "From a made-up PO export of 300 lines, build a pivot of spend by supplier and category and list the open POs that are overdue."],
    "s8": ["Calculate reorder point, safety stock and EOQ for 10 made-up items and flag which need a new order this week.",
           "Write a one-page monthly procurement MIS: spend, savings against baseline, PO cycle time, supplier on-time % and maverick spend, with actions."],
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
