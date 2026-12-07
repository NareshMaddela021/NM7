#!/usr/bin/env python3
"""Import-Export Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/import-export-executive.py            write both files
python3 scripts/paths/import-export-executive.py --verify   also check every number question by computing it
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


ROLE = "import-export-executive"
TITLE = "Import-Export Executive"
SHIFT = 8

# ---------------------------------------------------------------- roadmap

DGFT = web("DGFT: Foreign Trade Policy, IEC and schemes", "https://www.dgft.gov.in/")
ICEGATE = web("ICEGATE: Indian Customs electronic gateway", "https://www.icegate.gov.in/")
CBIC = web("CBIC: customs and GST information", "https://www.cbic.gov.in/")
ICC = web("ICC: Incoterms rules", "https://iccwbo.org/business-solutions/incoterms-rules/")
ITP = web("Indian Trade Portal (tariffs and market access)", "https://www.indiantradeportal.in/")
FIEO = web("FIEO: Federation of Indian Export Organisations", "https://www.fieo.org/")
WCO = web("WCO: Harmonized System (HS) nomenclature", "https://www.wcoomd.org/en/topics/nomenclature.aspx")
EIC = web("Export Inspection Council of India", "https://eicindia.gov.in/")
NPTEL = web("NPTEL: free courses from IITs (search international trade and logistics)", "https://nptel.ac.in/")
GSTT = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")
XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
RUTGERS = web("Supply Chain Management Specialization (Rutgers, Coursera, free to audit)", "https://www.coursera.org/specializations/supply-chain-management")

S = []
S.append(step(1, "EXIM basics: IEC, DGFT and the trade policy", "2 weeks",
    [("Core", ["What import-export teams do", "Exporter, importer, forwarder, customs broker, shipping line", "Importer-Exporter Code (IEC)", "DGFT and the Foreign Trade Policy",
               "CBIC and Indian Customs", "Free, restricted and prohibited items", "Export promotion councils"]),
     ("Advanced", ["Merchant vs manufacturer exporters", "SEZ and EOU units (awareness)", "Free trade agreements (awareness)", "Trade data and market research",
                   "Role of the Indian Trade Portal"])],
    tips(["Map who does what in one export shipment, from order to payment.", "Learn the core words: IEC, HS code, shipping bill, bill of entry, BL, LC, CHA, Incoterms."],
         ["Assuming any item can be exported or imported freely.", "Learning rules from forwards on WhatsApp instead of official sources."],
         ["Checking an item's import policy before quoting", "Explaining the roles of DGFT and Customs clearly"]),
    [DGFT, CBIC, FIEO, ITP, yt("NPTEL", "nptelhrd")],
    note="Import-Export Executives prepare trade documents, coordinate forwarders, customs brokers and banks, and make sure goods move across borders legally, on time and at the right cost."))
S.append(step(2, "Incoterms 2020 and trade contracts", "2 weeks",
    [("Core", ["What Incoterms do and do not cover", "EXW, FCA, FOB, CFR, CIF", "CPT, CIP, DAP, DPU, DDP", "Where cost and risk pass", "Sea-only vs any-mode terms",
               "Insurance under CIF and CIP", "Sales contract and proforma invoice"]),
     ("Advanced", ["Choosing terms for container cargo", "Incoterms and customs value", "Hidden costs under each term", "Disputes caused by wrong terms", "Contract clauses: payment, delivery, force majeure"])],
    tips(["Always write the Incoterm with a named place and the version, for example 'FOB Nhava Sheva Incoterms 2020'.", "Use FCA rather than FOB for containers handed over at an inland depot."],
         ["Thinking Incoterms decide when ownership or payment passes.", "Quoting CIF without knowing the freight and insurance cost."],
         ["Picking the term that fits your control of freight", "Explaining risk transfer with a diagram"]),
    [ICC, ITP, NPTEL, FIEO]))
S.append(step(3, "Export documentation", "3 weeks",
    [("Core", ["Commercial invoice and packing list", "Shipping bill on ICEGATE", "Let export order (LEO)", "Bill of lading and airway bill", "Certificate of origin",
               "Export under LUT or with IGST payment", "AD code registration at the port"]),
     ("Advanced", ["Preferential vs non-preferential origin", "Inspection and quality certificates", "Phytosanitary and other regulatory papers (awareness)", "Document sets for LC shipments",
                   "Export general manifest (EGM)"])],
    tips(["Make one master data sheet per shipment and fill every document from it.", "Check BL draft details against the LC or contract before approving."],
         ["Different weights or descriptions on invoice, packing list and BL.", "Approving a BL draft without reading the consignee and notify party."],
         ["A zero-discrepancy document set", "Getting origin certificates in time for FTA duty benefit"]),
    [ICEGATE, DGFT, CBIC, EIC, GSTT],
    milestone="EXIM Documentation Executive"))
S.append(step(4, "Import clearance, HS codes and customs duty", "3 weeks",
    [("Core", ["Bill of entry", "HS code classification", "Assessable value", "Basic customs duty, social welfare surcharge and IGST", "Customs broker (CHA) role",
               "Examination and out of charge", "Import general manifest (IGM)"]),
     ("Advanced", ["Home consumption vs warehousing bill of entry", "Advance filing of bill of entry", "FTA duty benefits with origin certificates", "Anti-dumping duty (awareness)",
                   "Import licensing and BIS or FSSAI checks (awareness)"])],
    tips(["Confirm the HS code and duty with your customs broker before the goods land.", "File documents early to avoid port storage and demurrage."],
         ["Guessing an HS code from a similar product.", "Undervaluing goods to save duty."],
         ["Clearing a shipment within 48 hours of arrival", "Calculating landed cost before the order is placed"]),
    [ICEGATE, CBIC, WCO, ITP]))
S.append(step(5, "Freight forwarding: sea and air", "2 weeks",
    [("Core", ["FCL and LCL", "Container types: 20 ft, 40 ft, high cube, reefer", "TEU", "CBM and freight tons", "Air freight and chargeable weight", "Freight forwarder's role",
               "Ports, ICDs and CFSs"]),
     ("Advanced", ["Ocean freight surcharges (BAF, THC)", "Demurrage and detention", "Transhipment and transit times", "Cargo tracking", "Dangerous goods by sea and air (awareness)"])],
    tips(["Get freight quotes on the same basis (port to port or door to door) before comparing.", "Track free days at the port and plan pickup before they end."],
         ["Booking LCL for a load that is cheaper as FCL.", "Ignoring local charges at both ends."],
         ["Saving freight by consolidating two LCL loads", "Avoiding demurrage with early documents"]),
    [ICEGATE, RUTGERS, NPTEL, XL]))
S.append(step(6, "Payments, banking and foreign exchange", "2 weeks",
    [("Core", ["Advance payment", "Letter of credit (LC)", "Documents against payment (DP) and acceptance (DA)", "Open account", "Bank realisation and eBRC",
               "Exchange rates and invoicing currency", "SWIFT and inward remittance basics"]),
     ("Advanced", ["UCP 600 and LC discrepancies", "Forward contracts for currency risk (awareness)", "Export credit insurance (ECGC awareness)", "Pre- and post-shipment finance (awareness)",
                   "FEMA compliance basics with the bank"])],
    tips(["Read every LC clause on day one and flag anything you cannot meet.", "Track each export invoice until the money is realised."],
         ["Shipping on open account to a new buyer with no checks.", "Presenting LC documents with spelling or date mismatches."],
         ["A clean LC presentation with no discrepancy", "Choosing payment terms by buyer risk"]),
    [DGFT, web("ECGC: export credit insurance", "https://www.ecgc.in/"), web("RBI: FEMA and foreign exchange FAQs", "https://www.rbi.org.in/"), FIEO]))
S.append(step(7, "Export incentives and duty schemes", "2 weeks",
    [("Core", ["Duty drawback", "RoDTEP", "Advance Authorisation", "EPCG", "IGST refund on exports", "LUT for exports without IGST", "Scheme claims and records"]),
     ("Advanced", ["Export obligation tracking", "SEZ and EOU benefits (awareness)", "Districts as export hubs (awareness)", "Status holder certificates", "Audit of scheme claims"])],
    tips(["Note which schemes apply to each shipment before it is filed; claims start in the shipping bill.", "Keep a register of export obligations and deadlines."],
         ["Missing a scheme declaration in the shipping bill.", "Losing track of export obligations under a licence."],
         ["Recovering every rupee of eligible benefit", "Explaining drawback vs RoDTEP in one line each"]),
    [DGFT, CBIC, ICEGATE, FIEO]))
S.append(step(8, "Costing, insurance, compliance and risk", "2 weeks",
    [("Core", ["Export price build-up: ex-works to CIF", "Import landed cost", "Marine cargo insurance", "Packing and marking for export", "Sanctions and restricted parties (awareness)",
               "Record keeping", "Excel trackers for shipments"]),
     ("Advanced", ["Authorised Economic Operator (AEO) awareness", "Claims for damage or loss", "Trade disputes and arbitration (awareness)", "Monthly EXIM MIS",
                   "Certifications: FIEO and promotion council courses"])],
    tips(["Build a costing sheet that turns any Incoterm into a price.", "Insure cargo on the right basis and value before it moves."],
         ["Quoting a CIF price from an old freight rate.", "Shipping to a party you have not screened."],
         ["A shipment tracker that shows every open document and payment", "A landed cost model leadership trusts"]),
    [ICC, CBIC, XL, FIEO, yt("Leila Gharani", "LeilaGharani"), yt("Excel Superstar", "ExcelSuperstar", "Hindi")],
    milestone="Import-Export Executive, EXIM Executive"))

PROJECTS = [
    project("Export document set for one shipment",
            "For a made-up export of 500 cartons of cotton towels from Tiruppur to Hamburg, prepare a commercial invoice, packing list, shipping bill data sheet and BL draft details that all match."),
    project("Import landed cost calculator",
            "Build an Excel sheet that takes FOB value, freight, insurance, exchange rate and assumed duty rates and gives the assessable value, duties and landed cost per unit."),
    project("Incoterms price quotation",
            "For one made-up product, build quotes on EXW, FOB, CIF and DAP terms with every cost listed, and write when you would offer each term."),
    project("Shipment and payment tracker",
            "Track 20 made-up export shipments from order to bank realisation: documents status, ETD and ETA, LC or payment terms, realisation and scheme claims, with flags for delays."),
]
S.append(projects_step(PROJECTS, "3-4 weeks", "EXIM Executive (entry level)",
    tips(["Use made-up but realistic data: Indian ports, HS-style codes, USD and rupee values.", "Mark assumed duty rates and exchange rates clearly as assumptions."],
         ["Real invoices, buyers or LC copies from an employer.", "Stating duty rates as facts without checking official sources."],
         ["A short video walking through your document set", "A what-if: the rupee moves 3%, what happens to margin?"]),
    [XL, ICEGATE]))
S.append(interview_step("Order -> Terms -> Documents -> Customs -> Freight -> Payment -> Claims",
    ["EXIM basics round", "Incoterms questions", "Documentation scenarios", "Customs value and duty maths", "Payment and LC scenarios", "Explaining your own projects"],
    tips(["Practise CIF, chargeable weight, CBM and duty build-up maths until it is quick.", "Say clearly where you would check a rule: DGFT, ICEGATE, CBIC or your customs broker."],
         ["Guessing current duty rates or scheme rates.", "Mixing up shipping bill and bill of entry."],
         ["Walking through a full export shipment step by step", "Explaining how you would fix an LC discrepancy"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Handle papers and shipping for goods coming in and going out of India: IEC and DGFT, Incoterms 2020, export and import documents, customs and HS codes, sea and air freight, LC and payments, export schemes and costing. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right papers, right terms, smooth borders.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA, MBA (international business) or any graduate with an EXIM course", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in a forwarder, customs broker, shipping line or EXIM support role", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles export or import shipments at work", "time": "1-2 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: start as EXIM Documentation Assistant, Shipping Executive Trainee or Operations Executive at a freight forwarder, customs broker, shipping line or an exporting manufacturer (textiles, engineering goods, pharma, spices); accuracy with documents gets you trusted with bigger shipments.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain IEC, DGFT, Customs and the parties in a shipment", "Choose and quote Incoterms 2020 correctly",
               "Prepare matching export documents and file through a customs broker", "Classify goods and build an import landed cost",
               "Book sea and air freight and avoid demurrage", "Handle LCs, payments, export schemes and shipment tracking"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("exbase", [
    Q("e", "Which code does a business generally need from DGFT before importing or exporting for business?", "Importer-Exporter Code (IEC)",
      ["Udyam registration number for MSMEs", "Legal Entity Identifier for banks", "Trade licence from the city council"], "IEC is issued by DGFT and is linked to PAN."),
    Q("e", "Who frames India's Foreign Trade Policy?", "DGFT under the Ministry of Commerce and Industry",
      ["The Reserve Bank of India's monetary policy committee", "State transport departments in each port state", "The GST Council at its quarterly meetings"],
      "DGFT administers the Foreign Trade Policy."),
    Q("e", "A customs broker (often called a CHA) mainly...", "Files customs documents and handles clearance for traders",
      ["Owns the ship and sets the ocean freight rates for each sailing", "Issues letters of credit for the buyer's bank", "Decides the import policy for each item"],
      "Licensed customs brokers act for traders with Customs."),
    Q("e", "Goods coming into India are cleared by...", "Indian Customs, under CBIC", ["DGFT's regional offices only", "The shipping line's agent", "The state GST department"],
      "Customs assesses duty and clears goods."),
    Q("m", "An item's import policy says 'Restricted'. What does that usually mean?", "It can be imported only with an authorisation or meeting stated conditions",
      ["It can never be imported into India under any condition", "It can be imported freely with no paperwork at all", "It can be imported only by government departments"],
      "Free, restricted and prohibited are different categories."),
    Q("m", "A merchant exporter is a business that...", "Buys goods from manufacturers and exports them without making them",
      ["Makes goods in its own factory and exports them under its own brand", "Only provides freight services to exporters", "Only imports goods for local trading"],
      "Merchant exporters trade; manufacturer exporters make."),
    Q("m", "Who usually moves the container on the sea leg and issues the bill of lading?", "The shipping line or its agent, often via a forwarder",
      ["The customs broker after examination and out of charge of the goods", "The importer's bank on receiving documents", "The DGFT office that issued the IEC"],
      "The carrier issues the BL; forwarders may issue house BLs."),
    Q("m", "An exporter wants to know import duties for its product in a target country. Which Indian government site can help?", "The Indian Trade Portal",
      ["The e-way bill portal for domestic movements", "The income tax e-filing portal", "The Udyam registration portal"], "It lists tariffs and market access data."),
    Q("h", "A new exporter gets an order for a chemical. What should be checked before accepting?",
      "Its export policy, any licences or hazardous goods rules, and buyer country requirements",
      ["Only the price, since rules can be sorted out after shipping", "Only whether the buyer pays in US dollars", "Only the colour of the drums used for packing"],
      "Policy and safety checks come before commitment."),
    Q("h", "Why do many exporters join an export promotion council?", "For membership certificates, market information and scheme help",
      ["To avoid filing shipping bills with Customs for small consignments", "To get a lower GST rate on local sales", "To skip the IEC for small exports"],
      "Councils support exporters; some benefits need an RCMC."),
])
QS["s2"] = ("exinco", [
    Q("e", "Incoterms 2020 mainly set out...", "Who arranges and pays for transport, and where risk passes",
      ["When ownership of the goods legally passes", "The price and payment due date for the goods", "Which court handles disputes between the parties"],
      "Incoterms do not cover ownership, price or payment."),
    Q("e", "Under EXW, who loads the goods at the seller's premises?", "The buyer, unless agreed otherwise",
      ["The seller, always, as part of the price", "The shipping line at the port of export", "Customs officers during examination"], "EXW puts almost all duties on the buyer."),
    Q("e", "How many Incoterms rules are in Incoterms 2020?", "11", ["13", "9", "15"], "Seven for any mode and four for sea and inland waterway."),
    Q("e", "Which Incoterm puts the most responsibility on the seller, including import duties?", "DDP", ["EXW", "FCA", "FOB"],
      "Delivered Duty Paid: the seller clears imports and pays duties."),
    Q("m", "Under FOB, risk passes from seller to buyer when...", "The goods are on board the vessel at the named port of shipment",
      ["The goods reach the buyer's warehouse after import", "The buyer's bank pays under the letter of credit", "The goods leave the seller's factory gate"],
      "FOB is a sea and inland waterway rule."),
    Q("m", "Which Incoterm replaced DAT in Incoterms 2020?", "DPU", ["DAP", "CPT", "DDU"], "DPU: Delivered at Place Unloaded."),
    Q("m", "A container is handed to the carrier at an ICD in Ludhiana for shipment from Mundra. Which term fits better than FOB?", "FCA Ludhiana ICD",
      ["FOB Ludhiana ICD", "EXW Mundra port", "CFR Ludhiana ICD"], "For containers handed over inland, FCA matches where risk really passes."),
    Q("m", "Under CIP in Incoterms 2020, the seller must buy insurance with...", "Wide cover, in line with Institute Cargo Clauses (A)",
      ["Minimum cover under Institute Cargo Clauses (C)", "No insurance at all, since the buyer insures", "Only fire cover while goods are in the port"],
      "CIF stays at minimum (C) cover; CIP moved to (A)."),
    Q("h", "An Indian seller ships on 'CFR Rotterdam' terms. Cargo is lost at sea after loading. Who bears the loss, and whose insurance should respond?",
      "The buyer bears it, and the buyer's own cargo insurance should respond",
      ["The seller, since the seller paid the sea freight all the way to Rotterdam", "The shipping line, in every case and without exception", "Indian Customs, since the goods had already left India"],
      "Under CFR the seller pays freight but risk passes on loading, and the seller does not have to insure."),
    Q("h", "A buyer asks for DDP terms into a country where you have no knowledge of import rules. What is the main risk?",
      "You must clear imports and pay duties there, which you may not manage", ["You lose control over the sea freight booking and the choice of shipping line",
                                                                                                   "You cannot get a bill of lading for the shipment", "You need no documents at all"],
      "DDP puts import clearance on the seller."),
])
QS["s3"] = ("exdoc", [
    Q("e", "Which document does an exporter (through a customs broker) file with Indian Customs for export clearance?", "Shipping bill",
      ["Bill of entry", "Import general manifest", "Delivery order"], "Bills of entry are for imports."),
    Q("e", "A packing list shows...", "How the goods are packed: cartons, contents, weights and sizes",
      ["The price of each item and the taxes charged", "The bank details for payment by the buyer", "The route the ship will take"], "Customs and the buyer use it to check cargo."),
    Q("e", "A certificate of origin proves...", "The country where the goods were made", ["The buyer's credit rating", "The ship's flag country", "The exporter's GST status"],
      "It can allow lower duty under trade agreements."),
    Q("e", "After Customs clears an export shipment, it gives a...", "Let export order (LEO)", ["Out of charge order for imports", "Delivery order from the line", "Release order from the bank"],
      "LEO allows the goods to be loaded."),
    Q("m", "Why is an original bill of lading important?", "It is a document of title: its rightful holder can claim the goods",
      ["It shows the GST paid on the export invoice and the refund due to the exporter", "It is the customs permission to export", "It replaces the commercial invoice"], "Sea waybills and airway bills are not documents of title."),
    Q("m", "An exporter ships without paying IGST, under an undertaking filed on the GST portal. What is this called?", "Export under LUT (letter of undertaking)",
      ["Export under bill of entry for warehousing", "Export under a delivery challan only", "Export under an advance ruling"], "Exports are zero-rated; LUT allows export without paying IGST."),
    Q("m", "The invoice says 1,200 kg net weight, the packing list says 1,250 kg. What should you do?", "Find the right figure and correct the documents before filing",
      ["File as is; Customs only reads the invoice", "Average the two figures to 1,225 kg", "Remove weight from both documents"], "All documents must agree."),
    Q("m", "Why must an exporter register its AD code at the port?", "So export proceeds can be linked to its bank for realisation records",
      ["So the shipping line can give a discount on freight", "So the GST rate becomes zero for local sales", "So Customs can skip examining the goods"],
      "The authorised dealer bank code links shipping bills with the bank."),
    Q("h", "A BL draft shows the consignee as 'To order' under an LC. What does this usually mean?", "Goods are released against a BL endorsed as the LC says, often to a bank",
      ["The goods can be collected by anyone at the port who shows a copy of the invoice", "The shipment has no buyer and must return", "The goods are free of duty at destination"],
      "Order BLs are negotiable, which protects the bank and seller."),
    Q("h", "A buyer in a country with an FTA with India wants preferential duty, but the certificate of origin arrives after the goods. What is the risk?",
      "The buyer may pay normal duty or face delays until valid proof is accepted",
      ["No risk; origin never affects import duty", "The exporter gets the duty back automatically through the drawback scheme", "The ship must return the goods to India"],
      "Preferential duty depends on valid origin proof."),
])
QS["s4"] = ("eximp", [
    Q("e", "Which document is filed for clearing imported goods?", "Bill of entry", ["Shipping bill", "Export general manifest", "Mate's receipt"],
      "The importer or broker files it on ICEGATE."),
    Q("e", "How many digits of the HS code are common internationally?", "6", ["4", "8", "10"],
      "India uses 8-digit codes built on the international 6 digits."),
    Q("e", "The value on which customs duty is calculated is called the...", "Assessable value", ["Book value", "Market value", "Face value"],
      "Usually based on the CIF value converted to rupees."),
    Q("e", "When Customs completes clearance of imported goods, it gives...", "Out of charge", ["Let export order", "Mate's receipt", "Sea waybill"],
      "Goods can then leave the port or CFS."),
    Q("m", "FOB value is USD 10,000, freight USD 800 and insurance USD 50. What is the CIF value?", "USD 10,850", ["USD 10,800", "USD 10,050", "USD 11,850"],
      "10,000 + 800 + 50.", chk="10000 + 800 + 50"),
    Q("m", "Assume assessable value ₹10,00,000, basic customs duty 10% and social welfare surcharge 10% of the basic duty. What is the surcharge?", "₹10,000",
      ["₹1,00,000", "₹1,000", "₹11,000"], "10% of BCD ₹1,00,000 = ₹10,000.", chk="1000000 * F(10, 100) * F(10, 100)"),
    Q("m", "Using the same example, IGST is assumed at 18% on (assessable value + BCD + surcharge). What is the IGST?", "₹1,99,800",
      ["₹1,80,000", "₹1,98,000", "₹2,17,800"], "18% of 11,10,000 = 1,99,800.", chk="F(18, 100) * (1000000 + 100000 + 10000)"),
    Q("m", "Why confirm the HS code with your customs broker before goods arrive?", "The code decides duty, rules and licences; a wrong one causes trouble",
      ["The code only matters for the packing list, not for duty", "Customs never checks HS codes on imports", "Any similar code is fine as long as duty is paid"],
      "Classification drives duty and compliance."),
    Q("h", "In the duty example above, what is the total duty (BCD + surcharge + IGST)?", "₹3,09,800", ["₹2,99,800", "₹2,80,000", "₹3,18,000"],
      "1,00,000 + 10,000 + 1,99,800 = 3,09,800.", chk="100000 + 10000 + F(18, 100) * (1000000 + 100000 + 10000)"),
    Q("h", "An importer wants to store goods in a customs bonded warehouse and pay duty later when goods are sold. Which filing fits?",
      "A warehousing bill of entry, followed by an ex-bond bill of entry on removal", ["A home consumption bill of entry paid in full at once",
                                                                                           "A shipping bill with drawback claimed", "No bill of entry until the goods are sold"],
      "Warehousing defers duty until removal for home use."),
])
QS["s5"] = ("exfrt", [
    Q("e", "FCL means...", "Full container load: one shipper uses the whole container", ["Free carrier load at the inland depot", "Freight cost letter from the line",
                                                                                         "First container loaded on the vessel"], "LCL shares a container."),
    Q("e", "One TEU is...", "One twenty-foot equivalent unit of container capacity", ["One tonne of cargo on a ship", "One truck of export goods", "One full 40 ft container"],
      "A 40 ft container counts as 2 TEU."),
    Q("e", "A CFS (container freight station) is where...", "LCL cargo is stuffed into or taken out of containers and cleared",
      ["Ships are built and repaired after voyages", "Exporters pay their GST returns each month", "Letters of credit are opened by banks"], "CFSs handle cargo near ports."),
    Q("e", "Demurrage is usually charged when...", "A container stays at the port or terminal beyond the free days",
      ["The ship arrives earlier than the planned date", "The exporter pays the freight in advance", "The goods are shipped under FCA terms"],
      "Detention is for keeping the carrier's container outside beyond free days."),
    Q("m", "A carton is 60 x 40 x 50 cm. What is its volume in CBM?", "0.12 CBM", ["1.2 CBM", "0.012 CBM", "12 CBM"],
      "0.6 x 0.4 x 0.5 = 0.12 m3.", chk="F(60, 100) * F(40, 100) * F(50, 100)"),
    Q("m", "200 such cartons of 0.12 CBM each are shipped. What is the total volume?", "24 CBM", ["2.4 CBM", "240 CBM", "20 CBM"],
      "200 x 0.12 = 24.", chk="200 * F(12, 100)"),
    Q("m", "An air shipment box is 100 x 80 x 60 cm and weighs 65 kg. With a 6,000 divisor, what is the chargeable weight?", "80 kg",
      ["65 kg", "48 kg", "72.5 kg"], "100 x 80 x 60 / 6,000 = 80 kg, higher than 65.", chk="max(F(100 * 80 * 60, 6000), 65)"),
    Q("m", "A vessel carries 10 containers of 40 ft and 6 of 20 ft for you this month. How many TEU is that?", "26 TEU", ["16 TEU", "20 TEU", "32 TEU"],
      "10 x 2 + 6 x 1 = 26.", chk="10 * 2 + 6"),
    Q("h", "An LCL quote is USD 45 per CBM and a 20 ft FCL is USD 1,000 all in. Above roughly what volume is FCL cheaper?", "About 22 CBM",
      ["About 12 CBM", "About 45 CBM", "About 33 CBM"], "1,000 / 45 = 22.2 CBM; local LCL charges can lower the break-even further.", chk="F(1000, 45)"),
    Q("h", "Free days at the port end tomorrow, but the bill of entry has a query. What is the best action?",
      "Answer the query fast with the broker and ask about extra free time",
      ["Leave it; demurrage is always waived later if you write a polite request to the line", "Abandon the cargo and order it again", "Tell the supplier to pay all port charges"],
      "Act fast to limit demurrage and detention."),
])
QS["s6"] = ("expay", [
    Q("e", "In a letter of credit, who gives the payment promise to the exporter?", "The buyer's bank (issuing bank), if documents comply",
      ["The shipping line that carries the goods", "The customs broker who clears the goods", "DGFT through the export promotion scheme"], "The LC is a bank undertaking."),
    Q("e", "Which payment term is safest for the exporter?", "Full advance payment before shipment",
      ["Open account with 90 days credit", "Documents against acceptance at 60 days", "Consignment sale paid after resale"], "The exporter gets paid before the goods leave."),
    Q("e", "Under documents against payment (DP), the buyer gets the shipping documents...", "Only after paying the bank",
      ["Before the goods are shipped", "After signing a 90-day bill", "Directly from the exporter"], "The bank releases documents against payment."),
    Q("e", "Which rules commonly govern documentary credits?", "UCP 600", ["Incoterms 2020", "GST Act", "HS nomenclature"], "ICC's Uniform Customs and Practice."),
    Q("m", "An invoice is USD 12,000 and the bank converts at ₹84 per USD after charges are ignored. What is the rupee value?", "₹10,08,000",
      ["₹1,00,800", "₹10,80,000", "₹9,84,000"], "12,000 x 84 = 10,08,000.", chk="12000 * 84"),
    Q("m", "The LC says 'latest shipment date 15 March', but the BL is dated 18 March. What is likely to happen?", "The bank may treat it as a discrepancy and refuse to pay under the LC",
      ["Nothing; dates do not matter under an LC", "The bank pays more for the late shipment", "Customs cancels the shipping bill"],
      "Banks pay on documents that comply with the LC."),
    Q("m", "What is an eBRC?", "An electronic bank realisation certificate showing export proceeds received",
      ["An electronic bill of entry for imports", "An e-way bill for road transport", "A customs broker's licence"], "It is used for scheme and compliance records."),
    Q("m", "The rupee was ₹83 per USD when you quoted USD 50,000 and is ₹82 when paid. How much less do you receive in rupees?", "₹50,000",
      ["₹5,000", "₹1,00,000", "₹41,00,000"], "50,000 x (83 - 82) = 50,000.", chk="50000 * (83 - 82)"),
    Q("h", "A new overseas buyer with no track record wants 120 days open account. What is a sensible response?",
      "Offer advance, LC or DP terms, or insure the credit risk first", ["Agree, since bigger buyers always pay",
                                                                                                          "Ship and send the original BL directly to the buyer to build trust quickly", "Refuse to talk to the buyer at all"],
      "Match payment terms to buyer risk."),
    Q("h", "Your LC documents show the beneficiary name as 'Sri Ganesh Exports' but the LC says 'Shree Ganesh Exports'. What should you do?",
      "Fix the documents to match the LC, or get an amendment, before presenting", ["Present them anyway; banks ignore small spelling differences in names",
                                                                                             "Change the LC yourself with a pen", "Ask the shipping line to accept it"],
      "Banks check documents strictly against LC terms."),
])
QS["s7"] = ("exsch", [
    Q("e", "Duty drawback gives exporters...", "A refund of customs duties paid on imported inputs used in exported goods",
      ["A loan from the bank against the export order value", "A lower freight rate from the shipping line", "A waiver of all GST on local sales"], "It refunds duty embedded in exports."),
    Q("e", "RoDTEP stands for...", "Remission of Duties and Taxes on Exported Products",
      ["Return of Deposits to Exporters and Producers", "Reduction of Delivery Time for Export Parcels", "Registration of Dealers for Trade and Export Policy"],
      "It refunds embedded taxes not refunded elsewhere."),
    Q("e", "An Advance Authorisation lets an exporter...", "Import inputs duty-free for making goods that will be exported",
      ["Export without any documents for a year", "Sell imported goods locally without duty", "Avoid getting an IEC from DGFT"], "Export obligation must be met."),
    Q("e", "EPCG relates to importing...", "Capital goods at concessional duty against an export obligation",
      ["Consumer goods for resale in shops", "Gold for jewellery shops in India", "Second-hand cars for personal use"], "Export Promotion Capital Goods."),
    Q("m", "Where does an exporter usually declare its intent to claim drawback or RoDTEP for a shipment?", "In the shipping bill filed for that shipment",
      ["In the monthly GST return only", "In the bill of entry for imports", "In an email to the shipping line"], "Claims start from shipping bill declarations."),
    Q("m", "Exports are zero-rated under GST. An exporter who paid IGST on exports can usually...", "Claim a refund of that IGST through the prescribed process",
      ["Never get the IGST back once paid", "Adjust it against income tax", "Charge it again to the foreign buyer"], "Two routes: LUT without tax, or pay and claim refund."),
    Q("m", "A company imported machines under EPCG. What must it track carefully?", "Its export obligation: value and time period, with supporting records",
      ["Only the colour and model of the machines", "Only the ocean freight rate paid", "Nothing; EPCG has no conditions"], "Missing obligations means paying duty with interest."),
    Q("m", "A shipment's FOB value is ₹20,00,000 and an assumed RoDTEP rate is 0.9% of FOB. What would the benefit be?", "₹18,000", ["₹1,800", "₹1,80,000", "₹9,000"],
      "0.9% x 20,00,000 = 18,000.", chk="F(9, 1000) * 2000000"),
    Q("h", "An exporter forgot to declare RoDTEP in a shipping bill. What is the lesson for the team?",
      "Check scheme declarations with the broker before every filing", ["Schemes are added later automatically by Customs once the goods have sailed",
                                                                                           "RoDTEP is claimed only through GST returns", "It does not matter, as benefits are tiny"],
      "Benefits depend on correct declarations at filing."),
    Q("h", "Which pair is matched correctly?", "Drawback refunds input customs duty; RoDTEP refunds other embedded taxes",
      ["Drawback refunds income tax on export profit; RoDTEP refunds GST paid on inputs", "Drawback is a bank loan; RoDTEP is freight aid", "Both only refund ocean freight costs"],
      "They cover different embedded costs."),
])
QS["s8"] = ("excost", [
    Q("e", "Marine cargo insurance under Institute Cargo Clauses (A) gives...", "The widest all-risks cover, subject to exclusions",
      ["Only fire cover while in the warehouse", "No cover once the goods are on the ship", "Only cover for theft at the port"], "ICC (C) is the narrowest."),
    Q("e", "Under Incoterms, the minimum insured amount is usually...", "110% of the contract value", ["100% of the contract value", "100% of the freight cost", "200% of the invoice"],
      "The extra 10% covers expected profit."),
    Q("e", "Why screen buyers and banks against sanctions lists?", "To avoid trading with restricted parties and breaking export control laws",
      ["To get a lower freight rate", "To speed up GST refunds", "To choose a container size"], "Restricted party checks protect the business."),
    Q("e", "Export cartons usually show shipping marks so that...", "Cargo can be identified and matched with documents at every point",
      ["Customs can skip reading the invoice", "The ship can sail faster", "The buyer pays less duty"], "Marks link boxes to papers."),
    Q("m", "Ex-works price ₹8,00,000, inland transport and port charges ₹40,000. What is the FOB price?", "₹8,40,000", ["₹8,04,000", "₹7,60,000", "₹8,80,000"],
      "8,00,000 + 40,000 = 8,40,000.", chk="800000 + 40000"),
    Q("m", "From that FOB, add sea freight ₹60,000 and insurance ₹5,000. What is the CIF price?", "₹9,05,000", ["₹9,00,000", "₹8,45,000", "₹9,50,000"],
      "8,40,000 + 60,000 + 5,000 = 9,05,000.", chk="840000 + 60000 + 5000"),
    Q("m", "Insurance is taken at 110% of a CIF value of ₹9,00,000. What is the sum insured?", "₹9,90,000", ["₹9,00,000", "₹9,09,000", "₹10,00,000"],
      "9,00,000 x 1.10 = 9,90,000.", chk="900000 * F(110, 100)"),
    Q("m", "An import's landed cost is ₹13,09,800 for 1,000 units. What is the landed cost per unit?", "₹1,309.80", ["₹130.98", "₹13,098", "₹1,000.00"],
      "13,09,800 / 1,000 = 1,309.80.", chk="F(1309800, 1000)"),
    Q("h", "Cargo arrives with 15 cartons crushed. What should the importer do first to protect an insurance claim?",
      "Note the damage on delivery papers, get a survey and notify insurer and carrier", ["Accept the cargo, sign a clean receipt and sort out the damage with the supplier later",
                                                                                                            "Throw away the crushed cartons at once", "Wait three months and then claim"],
      "Evidence and timely notice are key for claims."),
    Q("h", "Your CIF quote used last month's freight rate, which has since risen 25%. What should you do before confirming the order?",
      "Recheck freight and update the quote, or agree a freight clause", ["Confirm it and absorb any loss quietly to keep the new buyer happy this time",
                                                                                               "Change the Incoterm after the order without telling", "Ship by the cheapest route regardless of time"],
      "Quotes should have validity and current costs."),
])
QS["s9"] = ("exproj", [
    Q("e", "Which data should your EXIM projects use?", "Made-up data with assumed rates marked as assumptions",
      ["A real buyer's LC copy from your employer", "Real shipping bills from a friend's company", "A client's price list taken without permission"],
      "Never share confidential documents."),
    Q("m", "Which line about an export document project is strongest?",
      "Prepared matching invoice, packing list, shipping bill sheet and BL draft for a made-up export",
      ["Did an export documentation project with all the papers needed for any shipment by sea", "Know how to make export documents", "Interested in import and export work"],
      "It shows method and detail."),
    Q("m", "In an interview you show your landed cost calculator. What should you explain first?", "The inputs, the duty build-up order and the final cost per unit",
      ["The fonts and colours used in the sheet", "How many tabs the workbook has in it", "The name of each Excel shortcut you used"], "Show the logic, then the result."),
    Q("e", "What makes an Incoterms quotation project convincing?", "Each cost listed by term, with who pays and where risk passes",
      ["One price for all terms to keep it simple for the buyer to compare quickly", "No costs, only the names of the terms", "Prices copied from a random website"], "Show the build-up."),
    Q("h", "The interviewer asks why your landed cost uses an assumed duty rate. What is the best answer?",
      "Rates change and depend on the HS code, so they are inputs to confirm with the broker",
      ["Because duty rates never change in India, so one rate works for every product and year", "Because exact rates are secret and cannot be found", "Because duty does not affect landed cost"],
      "Be honest about assumptions and how to verify them."),
])

TASKS = {
    "s1": ["Draw the flow of one export shipment from order to payment and name every party: exporter, forwarder, customs broker, shipping line, banks and Customs.",
           "Look up one product on DGFT's import and export policy pages and write whether it is free, restricted or prohibited, with the condition if any."],
    "s2": ["Make a one-page table of all 11 Incoterms 2020 rules: mode, where risk passes, who pays main freight, who insures and who clears import.",
           "For one made-up order, write which Incoterm you would offer to a new buyer and an old buyer, with reasons."],
    "s3": ["Prepare a made-up commercial invoice and packing list for 300 cartons of spices from Kochi to Dubai that match on every figure.",
           "Write a 15-point checklist for approving a BL draft against the invoice, packing list and LC terms."],
    "s4": ["Take 5 everyday products and find their HS headings from official sources; note why classification matters for each.",
           "Build a duty calculator in Excel with assumed rates: CIF in USD, exchange rate, assessable value, BCD, surcharge, IGST and total duty."],
    "s5": ["For a made-up export of 180 cartons, calculate total CBM and weight and decide LCL or FCL with a freight comparison.",
           "Make a demurrage and detention tracker for 5 made-up import containers with free days, arrival dates and daily charges."],
    "s6": ["Read a sample LC (from a bank's training material or a made-up one) and list every document and date condition you must meet.",
           "Compare advance, LC, DP, DA and open account for 3 made-up buyers with different risk levels and pick terms for each."],
    "s7": ["Make a one-page summary of drawback, RoDTEP, Advance Authorisation, EPCG and LUT: what each gives, who uses it and what must be tracked.",
           "Build an export obligation tracker for a made-up EPCG licence with value, period, shipments done and balance."],
    "s8": ["Build an export price sheet that turns an ex-works price into FCA, FOB, CFR and CIF prices with every cost line.",
           "Make a shipment tracker for 15 made-up shipments with document status, ETD and ETA, payment status and insurance details."],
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
