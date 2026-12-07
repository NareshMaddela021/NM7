#!/usr/bin/env python3
"""Payroll Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/payroll-executive.py            write both files
python3 scripts/paths/payroll-executive.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "payroll-executive"
TITLE = "Payroll Executive"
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

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
XLF = web("Excel functions by category (Microsoft)", "https://support.microsoft.com/en-us/office/excel-functions-by-category-5f91f4e9-7b42-46d2-9bd1-63f26a86c0eb")
EPFO = web("EPFO (Employees' Provident Fund Organisation)", "https://www.epfindia.gov.in/")
ESIC = web("ESIC (Employees' State Insurance Corporation)", "https://www.esic.gov.in/")
ITD = web("Income Tax Department e-filing portal", "https://www.incometax.gov.in/iec/foportal/")
TRACES = web("TRACES (TDS reconciliation portal)", "https://www.tdscpc.gov.in/")
LABOUR = web("Ministry of Labour and Employment", "https://labour.gov.in/")
ZP = web("Zoho Payroll help (India)", "https://www.zoho.com/in/payroll/help/")
TALLY = web("TallyHelp (Tally Solutions)", "https://help.tallysolutions.com/")
LLA = yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi")
CARR = yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")

S = []
S.append(step(1, "Payroll basics", "1-2 weeks",
    [("Core", ["What a payroll executive does", "The payroll cycle: inputs, process, pay, report", "Salary components", "CTC, gross pay and net pay",
               "Payroll calendar and cut-off dates", "Confidentiality of salary data", "Payroll inputs: joiners, exits and changes"]),
     ("Advanced", ["Fixed and variable pay", "In-house versus outsourced payroll", "Maker-checker controls", "Payroll policy", "Month-end deadlines"])],
    tips(["Make a payroll calendar with every cut-off and due date for the year and share it with HR and finance.",
          "Treat every salary figure as confidential; send files only with passwords and only to people who need them."],
         ["Processing a salary change that has no written approval.", "Keeping the only copy of the payroll sheet on your own laptop."],
         ["A payroll run with zero corrections after payday", "A one-page payslip guide that answers most employee questions"]),
    [ZP, XL, CARR, LLA],
    note="Payroll jobs reward people who are accurate, careful with deadlines and calm with numbers and employee questions."))
S.append(step(2, "Excel for payroll", "2 weeks",
    [("Core", ["Salary sheet layout", "SUMIFS and COUNTIFS", "XLOOKUP and VLOOKUP", "ROUND, ROUNDUP and MROUND", "IF and nested IF", "Pivot tables",
               "Data validation"]),
     ("Advanced", ["Month-on-month variance report", "Protecting sheets and files", "Reconciling two sheets", "Power Query basics", "Date functions for paid days"])],
    tips(["Keep inputs, calculations and outputs on separate sheets.", "Compare this month's net pay with last month's for every employee before you finalise."],
         ["Typing numbers over formulas to 'fix' a total.", "Merged cells and blank rows inside data tables."],
         ["A variance report that explains every change above ₹500", "A salary sheet that recalculates when attendance is pasted in"]),
    [XL, XLF, yt("Leila Gharani", "LeilaGharani"), yt("ExcelIsFun", "excelisfun"), yt("Chandoo", "chandoo_")],
    milestone="Payroll Trainee, HR Operations Executive"))
S.append(step(3, "Attendance, leave and salary calculation", "2 weeks",
    [("Core", ["Attendance inputs", "Paid days and loss of pay (LOP)", "Pro-rata salary for joiners and leavers", "Overtime calculation", "Arrears",
               "Leave encashment", "Shift and other allowances"]),
     ("Advanced", ["Salary on calendar days versus fixed days", "Increment arrears", "Weekly offs and holidays in pay", "Incentives and variable pay",
                   "Salary hold and release"])],
    tips(["Write down the paid-days rule your company uses (calendar days, 30 or 26) and apply it the same way every month.",
          "Lock attendance on the cut-off date and record any late change as next month's arrears."],
         ["Mixing paid-days rules for different employees without a policy.", "Paying overtime without approved timesheets."],
         ["An arrears sheet that shows month by month what was due and paid", "Explaining a pro-rata salary clearly to a new joiner"]),
    [ZP, XL, LLA]))
S.append(step(4, "Provident Fund (EPF)", "2 weeks",
    [("Core", ["EPF and EPS basics", "UAN and KYC", "Employee and employer shares", "PF wages", "ECR (electronic challan cum return)", "Monthly due date",
               "Member passbook"]),
     ("Advanced", ["Voluntary PF", "Transfer and withdrawal claims", "EDLI insurance", "Wage ceiling and higher wages", "Inspection readiness"])],
    tips(["Reconcile PF deducted in payroll with the ECR before you pay the challan.", "Check new joiners' UAN and KYC in the first week."],
         ["Paying PF after the due date; interest and damages follow.", "Telling employees withdrawal rules from memory; point them to EPFO's official pages."],
         ["A PF reconciliation that matches payroll to the rupee", "Solving a UAN mismatch before it blocks a transfer"]),
    [EPFO, LLA, CARR]))
S.append(step(5, "ESI, professional tax and other statutory dues", "2 weeks",
    [("Core", ["ESI coverage and wage limit", "ESI contributions", "ESI contribution periods", "Professional tax by state", "Labour Welfare Fund",
               "Statutory due date calendar", "Challans and payment proofs"]),
     ("Advanced", ["Gratuity calculation", "Statutory bonus basics", "Minimum wages", "The labour codes and payroll (awareness)", "Statutory registers"])],
    tips(["Keep a state-wise table of professional tax and Labour Welfare Fund rules for every office you pay.",
          "Save every challan and payment proof in a monthly folder."],
         ["Assuming one state's professional tax rule applies everywhere.", "Missing an employee's move into or out of ESI coverage."],
         ["A compliance calendar no due date ever slips past", "A gratuity calculator that HR trusts"]),
    [ESIC, LABOUR, LLA, CARR],
    milestone="Payroll Executive, Payroll and Compliance Executive"))
S.append(step(6, "Income tax and TDS on salary", "2-3 weeks",
    [("Core", ["Taxable salary and exemptions", "Old and new tax regimes", "Employee tax declarations", "Investment proofs", "Monthly TDS calculation",
               "PAN, TAN and TRACES", "Quarterly TDS returns"]),
     ("Advanced", ["HRA exemption basics", "Perquisites basics", "Previous employer income for joiners", "TDS certificates for employees",
                   "Tax law updates (Income-tax Act, 2025)"])],
    tips(["Spread the year's tax evenly over the remaining months and recheck it whenever salary or declarations change.",
          "Collect investment proofs early; January rush means errors."],
         ["Giving employees tax advice; explain how payroll calculates TDS and point them to official sources.", "Ignoring a new joiner's income from the previous employer."],
         ["A TDS projection sheet employees can understand", "Quarterly returns filed with no PAN errors"]),
    [ITD, TRACES, CARR, web("Income Tax Department (official site)", "https://incometaxindia.gov.in/")]))
S.append(step(7, "Payroll processing, accounting and reconciliation", "2 weeks",
    [("Core", ["Payroll run checklist", "Bank salary upload file", "Payroll journal entry", "Salary payable and statutory liabilities", "Payroll reconciliation",
               "Payslip distribution", "Full and final settlement"]),
     ("Advanced", ["Payroll audit", "Salary advances and loans", "Reimbursements and claims", "Gross-to-net reconciliation", "Fixing payroll errors"])],
    tips(["Tie the total of the bank file to the net pay in the salary register before you release it.", "Follow a written checklist for every payroll run."],
         ["Releasing the bank file without a second person checking it.", "Fixing an error silently instead of recording an adjustment."],
         ["A gross-to-net reconciliation that finance signs without questions", "Full and final settlements closed within the policy timeline"]),
    [TALLY, ZP, XL, CARR]))
S.append(step(8, "Payroll software, reports and employee queries", "1-2 weeks",
    [("Core", ["Payroll software: greytHR, Keka, Zoho Payroll, Tally", "Salary register", "Statutory reports", "Payroll MIS for management",
               "Handling employee salary queries", "Data security", "Payroll SOP"]),
     ("Advanced", ["Department-wise cost reports", "Headcount and cost variance", "Payroll automation", "Working with outsourced payroll vendors", "Year-end activities"])],
    tips(["Answer salary queries with the payslip in front of you and the calculation written out.", "Keep an SOP so payroll can run even when you are on leave."],
         ["Discussing one employee's salary with another.", "Sharing salary files over personal email or chat apps."],
         ["A monthly payroll MIS that explains cost changes in three lines", "Query turnaround within 48 hours"]),
    [ZP, TALLY, web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("MyOnlineTrainingHub", "MyOnlineTrainingHub")],
    milestone="Payroll Executive, Senior Payroll Executive"))

PROJECTS = [
    proj("Salary sheet for 25 employees",
         "An Excel salary sheet for a made-up Chennai company: attendance, paid days, earnings, PF, ESI, professional tax and TDS (with the rates you assumed listed), net pay and a bank upload file."),
    proj("Statutory compliance calendar and challan tracker",
         "A 12-month calendar of PF, ESI, professional tax, TDS and return due dates, with a tracker that shows paid, pending and proof links."),
    proj("Full and final settlement calculator",
         "A sheet that works out pending salary, leave encashment, gratuity (when eligible), recoveries and net payable for a leaving employee, with a printable statement."),
    proj("Payroll MIS and variance report",
         "Compare two months of made-up payroll for 100 employees: headcount, gross, deductions and net by department, with every change above ₹1,000 explained."),
]
S.append(projects_step("2-3 weeks", "Payroll Executive (fresher)", PROJECTS,
    tips(["Use made-up but realistic data and state every rate and rule you assumed on a cover sheet.", "Show a check total that proves your sheet balances."],
         ["Real salary data in shared files.", "Hard-coded numbers where formulas belong."],
         ["A 2-minute video showing the sheet recalculate when attendance changes", "A reviewer's comments from a working payroll person, fixed"]),
    [XL, EPFO]))
S.append(interview_step("1 week", "Inputs -> Rule -> Calculation -> Check -> Result",
    ["HR and self-introduction", "Excel practical test", "Salary calculation questions", "PF, ESI and professional tax questions", "TDS on salary questions",
     "Explaining your own projects"],
    tips(["Practise working out net pay from CTC on paper and in Excel in under 10 minutes.", "Explain each calculation with the framework, out loud."],
         ["Quoting rates you are not sure of; say how you would confirm them.", "Saying 'the software does it' without knowing how."],
         ["Walking through a full and final settlement end to end", "Showing a variance report you built"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run monthly salaries right and on time: salary structures, Excel, attendance and pay calculation, PF, ESI and professional tax, TDS on salary, payroll accounting and reports. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right pay, right person, right day.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (B.Com, BBA, BA) or MBA HR or finance student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in HR operations, accounts or payroll support", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs payroll for a team or company", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Payroll Trainee, HR Operations Executive, Compliance Executive and Accounts Executive roles. Payroll outsourcing firms, staffing companies and HR software companies hire freshers in many cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Build and check a monthly salary sheet", "Calculate paid days, LOP, arrears and overtime", "Handle PF, ESI and professional tax every month",
               "Work out monthly TDS on salary", "Reconcile payroll with the bank file and books", "Answer salary queries and report payroll costs"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("paybasic", [
    Q("e", "Which is the main job of a payroll executive?", "Paying employees correctly and on time, with deductions",
      ["Hiring new employees and running their interviews", "Selling the company's products to new customers", "Fixing the office network and laptops"],
      "Payroll turns inputs into correct pay and deductions."),
    Q("e", "Net pay is...", "Gross pay minus deductions",
      ["Gross pay plus the employer's PF and gratuity share", "The yearly CTC divided by twelve", "Basic pay only"],
      "Net pay is what reaches the bank account."),
    Q("e", "A payroll cut-off date is...", "The last date for inputs to count in this month's pay",
      ["The date on which salaries reach employees' banks", "The day the company closes its yearly accounts", "The day employees resign"],
      "Late inputs go to the next cycle."),
    Q("e", "Maker-checker in payroll means...", "One person prepares, another checks before release",
      ["The same person prepares, approves and releases pay", "The software makes all checks so no person needs to", "Managers check only their own salary"],
      "Two sets of eyes catch errors and fraud."),
    Q("m", "Monthly CTC is ₹60,000. Employer PF is ₹1,800 and the monthly share of other employer costs is ₹1,200. What is the monthly gross?", "₹57,000",
      ["₹63,000", "₹58,200", "₹56,000"], "Gross = CTC - employer costs = 60,000 - 1,800 - 1,200.", chk="60000 - 1800 - 1200"),
    Q("m", "A manager emails you to raise an employee's salary from this month. What do you need first?", "The approval the salary policy requires",
      ["Nothing; a manager's email is always enough", "The employee's own written request for the raise", "A call from the employee's friend"],
      "Salary changes need the approval the policy names, on record."),
    Q("m", "Which is a variable pay component?", "A quarterly performance incentive",
      ["Basic pay fixed in the appointment letter", "House rent allowance paid every month", "Employer PF share on basic pay"],
      "Variable pay changes with performance or results."),
    Q("m", "Why do many companies outsource payroll?", "To use a specialist provider's systems and compliance know-how",
      ["Because Indian law bans companies from running their own payroll", "To avoid paying PF and ESI", "To hide salaries from auditors"],
      "Outsourcing is a choice, not a legal rule."),
    Q("h", "An employee's monthly gross is ₹45,000 and total deductions are ₹5,850. What share of gross are deductions?", "13%",
      ["11.5%", "15%", "87%"], "5,850 / 45,000 = 13%.", chk="F(5850, 45000) * 100"),
    Q("h", "HR sends three joiner forms two days after the cut-off. What is the best action?", "Follow the policy: pay them next cycle as arrears, or run an approved off-cycle payment",
      ["Re-run the entire payroll for everyone without telling finance", "Refuse to pay the joiners for that month", "Add rough amounts to other people's salaries"],
      "Late inputs are handled by policy, on record."),
])
QS["s2"] = ("payxl", [
    Q("e", "Which function adds net pay only for the 'Sales' department?", "SUMIF or SUMIFS", ["COUNTA", "CONCAT", "TODAY"], "SUMIFS adds values that meet conditions."),
    Q("e", "To fetch each employee's bank account from a master sheet by employee ID, use...", "XLOOKUP or VLOOKUP", ["SUM", "AVERAGE", "LEN"],
      "Lookups match a key and return a value."),
    Q("e", "Why add data validation to a 'department' column?", "To allow only listed departments and stop typos",
      ["To make the sheet open faster on old computers", "To hide the column from the auditors", "To add a password"],
      "Validation keeps data clean."),
    Q("e", "In a payroll file, a pivot table helps you...", "Summarise salary totals by department or location",
      ["Write formulas for every single cell by hand", "Send salaries to the bank", "Change cell colours"],
      "Pivots group and total data quickly."),
    Q("m", "Basic is ₹21,345. What does =ROUND(21345*12%,0) return?", "2561", ["2562", "2580", "2560"], "21,345 x 0.12 = 2,561.4, rounded to 2,561.",
      chk="round(F(21345) * F(12, 100))"),
    Q("m", "What does =ROUNDUP(1234.2,0) return?", "1235", ["1234", "1234.2", "1230"], "ROUNDUP always rounds away from zero.", chk="1235"),
    Q("m", "What does =MROUND(1237,10) return?", "1240", ["1230", "1237", "1200"], "MROUND rounds to the nearest multiple of 10.", chk="1240"),
    Q("m", "=IF(B2>21000,0,B2*0.75%) where B2 is 25,000. What does it return?", "0", ["187.5", "157.5", "25000"],
      "B2 is above 21,000, so the IF returns 0.", chk="0 if 25000 > 21000 else 25000 * F(75, 10000)"),
    Q("h", "Last month's net pay total was ₹48,20,000 and this month's is ₹49,64,600. What is the percentage change?", "3.0%",
      ["1.44%", "2.9%", "30%"], "1,44,600 / 48,20,000 = 3%.", chk="F(4964600 - 4820000, 4820000) * 100"),
    Q("h", "You reconcile the payroll sheet (250 employees) with the bank file (249 rows). What is the best first check?",
      "Match employee IDs between the two to find the missing row", ["Add a dummy row to the bank file", "Delete one employee from payroll", "Send both files to the bank"],
      "Find the exact difference before changing anything."),
])
QS["s3"] = ("paycalc", [
    Q("e", "LOP in payroll stands for...", "Loss of pay", ["Leave on priority", "List of payments", "Limit of PF"], "LOP is unpaid absence that reduces pay."),
    Q("e", "Arrears are...", "Amounts due for an earlier period, paid later",
      ["Advance salary paid before the month starts", "Deductions for late coming each month", "Taxes paid in advance"],
      "Arrears catch up on past amounts."),
    Q("e", "Pro-rata salary means...", "Pay in proportion to the days worked",
      ["Full monthly pay regardless of days worked", "Pay only for weekends and holidays", "Half pay for every month"],
      "Joiners and leavers get paid for their days."),
    Q("e", "Leave encashment is...", "Payment for unused leave, as the policy allows",
      ["A fine for taking too much leave", "A loan given against future leave", "A bonus for joining early"],
      "Some leave types can be paid out."),
    Q("m", "Monthly gross is ₹31,000 in a 31-day month, paid on calendar days. The employee has 2 days LOP. What is the pay?", "₹29,000",
      ["₹28,933", "₹29,500", "₹30,000"], "31,000 / 31 x 29 = ₹29,000.", chk="F(31000, 31) * 29"),
    Q("m", "A person joins on 21 June with a ₹45,000 monthly gross, paid on calendar days. What is June's pay?", "₹15,000",
      ["₹13,500", "₹16,500", "₹21,000"], "June has 30 days; 21 to 30 June is 10 days; 45,000 x 10 / 30.", chk="F(45000, 30) * 10"),
    Q("m", "Overtime is paid at twice the hourly rate. The hourly rate is ₹150. What is the pay for 6 overtime hours?", "₹1,800",
      ["₹900", "₹1,200", "₹2,700"], "150 x 2 x 6 = ₹1,800.", chk="150 * 2 * 6"),
    Q("m", "An increment of ₹3,000 a month is approved in July, effective from 1 April. July pay includes arrears for...", "April, May and June: ₹9,000",
      ["April only: ₹3,000", "April to July: ₹12,000", "No arrears are due: ₹0"], "Three past months x ₹3,000.", chk="3000 * 3"),
    Q("h", "Basic pay is ₹26,000. Encashment of 12 days of earned leave at basic / 26 per day comes to...", "₹12,000",
      ["₹10,400", "₹13,000", "₹26,000"], "26,000 / 26 x 12 = ₹12,000.", chk="F(26000, 26) * 12"),
    Q("h", "A company uses a fixed 30-day month. Gross ₹36,000, 3 days LOP in February (28 days). What is the pay?", "₹32,400",
      ["₹32,143", "₹33,000", "₹36,000"], "36,000 / 30 x 27 = ₹32,400 under the 30-day rule.", chk="F(36000, 30) * 27"),
])
QS["s4"] = ("paypf", [
    Q("e", "UAN stands for...", "Universal Account Number", ["Unique Aadhaar Number", "Unified Allowance Note", "Union Account Name"],
      "One UAN follows the member across jobs."),
    Q("e", "What is the ECR in EPF compliance?", "The monthly electronic challan cum return of PF contributions",
      ["An employee's yearly tax certificate from the employer", "A bank statement", "An exit form"],
      "The ECR lists each member's contribution."),
    Q("e", "EPS in EPF stands for...", "Employees' Pension Scheme", ["Employer's Payroll System", "Extra Pay Scheme", "Employee Promotion Score"],
      "Part of the employer's share goes to the pension scheme."),
    Q("e", "Where can a member see their PF contributions?", "In the EPFO member passbook", ["On their payslip only", "On the GST portal", "In the bank's ATM receipt"],
      "The passbook shows deposits month by month."),
    Q("m", "PF wages are ₹15,000 and the employee rate is 12%. What is the employee PF?", "₹1,800", ["₹1,250", "₹550", "₹1,500"],
      "15,000 x 12% = ₹1,800.", chk="15000 * F(12, 100)"),
    Q("m", "On PF wages of ₹15,000, the employer's 12% is split 8.33% to EPS and the rest to EPF. What goes to EPS (rounded)?", "₹1,250",
      ["₹1,800", "₹550", "₹1,200"], "15,000 x 8.33% = 1,249.5, rounded to ₹1,250.", chk="round(15000 * F('8.33') / 100)"),
    Q("m", "Following the question above, what goes to the employer's EPF part?", "₹550", ["₹1,250", "₹1,800", "₹450"],
      "1,800 - 1,250 = ₹550.", chk="1800 - 1250"),
    Q("m", "A new joiner says they already have a UAN from a past job. What should you do?", "Link the existing UAN instead of creating a new one",
      ["Create a fresh UAN to keep records clean", "Skip PF for this employee", "Ask them to withdraw old PF first"],
      "One member, one UAN."),
    Q("h", "Which is the usual due date for depositing monthly PF contributions?", "15th of the following month",
      ["Last day of the same month", "7th of the following month", "30th of the following month"], "PF for a month is due by the 15th of the next month."),
    Q("h", "Payroll shows total employee PF of ₹3,62,400 but the ECR shows ₹3,60,600. What should you do?", "Find the employee-level difference and correct it before paying",
      ["Pay the ECR amount and ignore the gap", "Pay the payroll amount and ignore the ECR", "Split the difference across all employees"],
      "Reconcile by member before the challan."),
])
QS["s5"] = ("payesi", [
    Q("e", "Which body runs the Employees' State Insurance scheme?", "ESIC", ["EPFO", "IRDAI", "NABARD"], "ESIC administers ESI."),
    Q("e", "Professional tax rules are set by...", "Each state government", ["The Income Tax Department", "The GST Council", "EPFO"],
      "Rules and slabs differ by state."),
    Q("e", "What is a statutory compliance calendar?", "A list of every legal payment and return with its due date",
      ["A calendar of company holidays and festival events", "A sales target chart", "An interview schedule"],
      "It keeps due dates from slipping."),
    Q("e", "Why keep challans and payment proofs?", "To prove payment during audits and inspections",
      ["Because employees need them every month to get paid", "To get a discount on the next challan", "To share with competitors"],
      "Proof of payment is needed in audits."),
    Q("m", "Gross wages are ₹20,000. With employee ESI at 0.75% and employer ESI at 3.25%, what is the total ESI?", "₹800",
      ["₹650", "₹150", "₹1,000"], "20,000 x 4% = ₹800.", chk="20000 * (F('0.75') + F('3.25')) / 100"),
    Q("m", "Last-drawn basic plus DA is ₹39,000 and service is 8 completed years. Using 15/26 x salary x years, what is gratuity?", "₹1,80,000",
      ["₹3,12,000", "₹1,56,000", "₹2,40,000"], "15 / 26 x 39,000 x 8 = ₹1,80,000.", chk="F(15, 26) * 39000 * 8"),
    Q("m", "An employee works in Bengaluru and another in Delhi. What should you check for professional tax?", "Each state's own rules; some states do not levy it",
      ["Apply the Bengaluru slab to both, since the company is registered in Karnataka", "Deduct the same amount everywhere", "Skip it for both employees"],
      "Professional tax depends on the state."),
    Q("m", "What is the constitutional upper limit on professional tax per person per year?", "₹2,500", ["₹1,200", "₹5,000", "₹10,000"],
      "Article 276 caps it at ₹2,500 a year."),
    Q("h", "An employee's wages rise above the ESI wage limit in the middle of a contribution period. What usually happens?",
      "Contributions continue until that contribution period ends",
      ["ESI stops from the same day and the last month's contribution is refunded", "ESI is refunded for the year", "The employer pays both shares"],
      "Coverage continues to the end of the contribution period."),
    Q("h", "Statutory bonus at 8.33% on an eligible wage of ₹7,000 a month for 12 months comes to...", "₹6,997",
      ["₹7,000", "₹8,400", "₹5,830"], "7,000 x 12 x 8.33% = ₹6,997.20.", chk="7000 * 12 * F('8.33') / 100"),
])
QS["s6"] = ("paytds", [
    Q("e", "TDS on salary is deducted by...", "The employer, from the salary it pays",
      ["The employee's bank when salary is credited", "The GST officer", "The PF office"], "Employers deduct and deposit TDS."),
    Q("e", "TAN is needed by...", "Anyone who deducts tax at source, such as an employer",
      ["Every salaried employee, before the first salary can be credited", "Only exporters", "Only banks"], "TAN identifies the deductor."),
    Q("e", "Why do employees submit tax declarations at the start of the year?", "So payroll can estimate their tax and TDS",
      ["So that the employer can file their personal income tax return", "To get a salary hike", "To join PF"],
      "Declarations drive the TDS projection."),
    Q("e", "What is TRACES used for?", "TDS statements, certificates and default details",
      ["Booking railway tickets for company trips", "PF claims", "GST invoices"], "TRACES is the TDS reconciliation system."),
    Q("m", "Projected annual tax is ₹96,000. Nothing was deducted in April to June. How much TDS per month for the remaining 9 months?", "₹10,667",
      ["₹8,000", "₹12,000", "₹9,600"], "96,000 / 9 = ₹10,666.67, about ₹10,667.", chk="F(96000, 9)"),
    Q("m", "An employee changes declared investments in October. What should payroll do?", "Recalculate projected tax and spread the balance over the remaining months",
      ["Ignore it until March, then deduct all the extra tax from the last salary", "Refund all TDS deducted so far", "Stop TDS for the rest of the year"],
      "TDS is updated when inputs change."),
    Q("m", "A joiner in September had salary from a previous employer. Why ask for those details?", "So the year's total income and tax are computed correctly",
      ["To check their old employer's profit and loss", "To decide their notice period", "To check whether the old employer paid them more than you are offering"],
      "Ignoring past income can under-deduct tax."),
    Q("m", "Annual tax is ₹54,000 and ₹27,000 is deducted by September. What is the TDS per month for October to March?", "₹4,500",
      ["₹9,000", "₹4,000", "₹5,400"], "27,000 left / 6 = ₹4,500.", chk="F(54000 - 27000, 6)"),
    Q("h", "An employee asks which tax regime is better for them. What should a payroll executive do?",
      "Show both calculations from their data and let them choose",
      ["Pick the regime with the lower tax for them and lock it without asking", "Tell them the new regime is always better", "Refuse to discuss tax at all"],
      "Explain the numbers; the choice is the employee's."),
    Q("h", "Proofs show ₹1,20,000 of the ₹1,50,000 investments declared. What happens to TDS?", "Tax is recalculated on the lower deduction, so TDS rises",
      ["TDS stays the same as declared", "TDS falls because proofs were filed", "The employee pays a penalty to the employer for the shortfall"],
      "Only proved deductions are allowed."),
])
QS["s7"] = ("payacct", [
    Q("e", "A bank salary upload file contains...", "Each employee's account, IFSC and net pay",
      ["The whole salary register with gross, deductions and CTC", "Employee home addresses", "Leave balances"],
      "The bank needs only what it pays."),
    Q("e", "Salary payable in the books is...", "Salary earned by employees but not yet paid",
      ["Salary paid in advance before the month starts", "Total yearly CTC", "Money employees owe the company"],
      "It is a liability until paid."),
    Q("e", "Which is a statutory liability from payroll?", "PF deducted but not yet deposited",
      ["Office rent due to the landlord", "Sales commission to an outside agent", "A customer advance"],
      "Deductions belong to the government funds until paid."),
    Q("e", "What is gross-to-net reconciliation?", "Showing how total gross becomes total net, deduction by deduction",
      ["Comparing net pay with the company's annual sales", "Matching CTC to market data", "Checking leave balances"],
      "It proves every deduction is accounted for."),
    Q("m", "Gross salary is ₹10,00,000, employee PF ₹72,000, TDS ₹55,000, professional tax ₹4,000. What is net payable?", "₹8,69,000",
      ["₹8,73,000", "₹9,28,000", "₹8,45,000"], "10,00,000 - 72,000 - 55,000 - 4,000.", chk="1000000 - 72000 - 55000 - 4000"),
    Q("m", "When payroll is booked, the salary expense is debited. Which is credited?", "Salary payable and the statutory liability accounts",
      ["The sales account and other income", "Cash in hand, since salary is paid out of the petty cash box", "Share capital"], "Expense up; liabilities up until paid."),
    Q("m", "The bank file total is ₹1,500 more than net pay in the register. What should you do?", "Hold the file and find the row causing the difference",
      ["Release it, since ₹1,500 is too small to delay salaries for everyone", "Cut ₹1,500 from a random person", "Change the register to match"],
      "Never release an unreconciled file."),
    Q("m", "An employee took a ₹30,000 salary advance, to be recovered in 6 equal instalments. What is the monthly recovery?", "₹5,000",
      ["₹6,000", "₹3,000", "₹4,500"], "30,000 / 6 = ₹5,000.", chk="F(30000, 6)"),
    Q("h", "A leaver's F&F: pending salary ₹18,000, leave encashment ₹9,500, notice shortfall recovery ₹12,000, laptop damage ₹2,500. What is net payable?", "₹13,000",
      ["₹42,000", "₹15,500", "₹25,500"], "18,000 + 9,500 - 12,000 - 2,500 = ₹13,000.", chk="18000 + 9500 - 12000 - 2500"),
    Q("h", "After payday you find one employee was overpaid ₹4,000. What is the best fix?", "Inform them, agree the recovery in writing and record the adjustment",
      ["Recover it next month without telling them", "Ask the employee's manager to pay it back from the team budget", "Ask their manager to pay it"],
      "Be transparent and keep a record."),
])
QS["s8"] = ("payrep", [
    Q("e", "A salary register lists...", "Every employee's earnings, deductions and net pay for the month",
      ["Only the bank account numbers", "Only joiners and leavers of the month, with their joining dates", "Interview results"], "It is the master record of a payroll run."),
    Q("e", "Why keep a payroll SOP?", "So anyone trained can run payroll the same way",
      ["So the auditors can skip their checks every year", "To make payroll slower", "To replace the software"],
      "SOPs keep work consistent."),
    Q("e", "Which is a payroll software used in India?", "greytHR", ["Photoshop", "AutoCAD", "Figma"], "greytHR, Keka and Zoho Payroll are common."),
    Q("e", "How should salary files be shared?", "Password-protected, only with approved people",
      ["On a team chat group that the whole office can read", "As a printout on the notice board", "From personal email"],
      "Salary data is sensitive."),
    Q("m", "An employee says their PF looks wrong this month. What is the best first step?", "Check their payslip, PF wages and any change this month, then explain",
      ["Tell them the payroll software is never wrong and close the query politely", "Ask them to call EPFO", "Refund the PF from petty cash"],
      "Investigate with data before answering."),
    Q("m", "Payroll cost rose from ₹62 lakh to ₹65.1 lakh. What is the percentage rise?", "5.0%", ["3.1%", "4.8%", "6.0%"],
      "3.1 / 62 = 5%.", chk="F(651 - 620, 620) * 100"),
    Q("m", "What belongs in a payroll MIS for management?", "Headcount, gross cost and main changes by department",
      ["Every employee's bank account number", "Each person's PAN and Aadhaar", "Personal medical details"],
      "MIS shows totals and trends, not personal data."),
    Q("m", "Engineering has 40 people with ₹32 lakh gross; support has 60 with ₹27 lakh. What is support's average gross per person?", "₹45,000",
      ["₹80,000", "₹59,000", "₹67,500"], "27,00,000 / 60 = ₹45,000.", chk="F(2700000, 60)"),
    Q("h", "Which year-end payroll task is usually done for employees?", "Issuing annual TDS certificates and checking proofs",
      ["Renewing the office rent agreement and other yearly vendor contracts", "Filing the GST annual return", "Running campus interviews"],
      "Year-end closes tax for the year."),
    Q("h", "Headcount went from 200 to 210 (+5%) but gross rose 9%. What is the best next analysis?", "Split the rise into new joiners, increments and one-time payments",
      ["Report that the 9% is an error", "Cut variable pay for everyone at once to bring the rise back to 5%", "Assume the bank made a mistake"],
      "Explain the drivers of the change."),
])
QS["s9"] = ("payproj", [
    Q("e", "What makes a payroll project convincing in an interview?", "Correct formulas, stated rules and a check total",
      ["Many colours, logos and charts on every sheet you made", "Only the final net pay", "A template copied as is"],
      "Show that your sheet is accurate and checkable."),
    Q("m", "Which line about your salary sheet project is strongest?", "Built a 25-employee salary sheet; net pay ties to the bank file",
      ["Made a salary sheet in Excel for my college project last year", "Know payroll well", "Good with numbers"],
      "Specific, checkable claims are believable."),
    Q("e", "What data should your payroll projects use?", "Made-up but realistic data, clearly marked",
      ["Real salaries of a relative's company employees", "Salary data from social media", "Your friends' payslips"],
      "Never share real salary data."),
    Q("m", "How should you present the rates you used (PF, ESI, professional tax)?", "On a cover sheet, with the source you checked",
      ["Hidden inside formulas so nobody can see or change them", "Not at all", "Only in your head"],
      "Assumptions must be visible and checkable."),
    Q("h", "The interviewer asks how your sheet handles a mid-month joiner. What is the best answer?", "Show the paid-days rule and the pro-rata formula",
      ["Say you pay a full month to keep it simple", "Say joiners are paid next year", "Say the bank calculates it"],
      "Explain the rule and the calculation."),
])

TASKS = {
    "s1": ["Draw the monthly payroll cycle for a 100-person company with each input, owner and cut-off date.",
           "Break a ₹6,00,000 CTC into basic, HRA, allowances and employer costs, and show monthly gross and net pay with the rates you assumed."],
    "s2": ["Build a salary sheet for 20 employees with lookups from a master sheet, SUMIFS by department and a pivot summary.",
           "Make a month-on-month variance report that flags every employee whose net pay changed by more than ₹500."],
    "s3": ["Calculate pay for 10 made-up cases: joiners, leavers, LOP, overtime and arrears, under both calendar-day and 30-day rules.",
           "Write a one-page paid-days policy with examples an employee can follow."],
    "s4": ["Make a PF calculation sheet for 20 employees with employee share, EPS, EPF and a reconciliation to a made-up ECR total.",
           "Write a step-by-step guide for a new joiner to activate their UAN and check their passbook, using EPFO's official pages."],
    "s5": ["Build a statutory compliance calendar for a company with offices in two states, covering PF, ESI, professional tax and TDS.",
           "Make a gratuity calculator for 10 made-up employees and mark who is eligible under the service rule you state."],
    "s6": ["Make a TDS projection sheet for 5 employees under both regimes, using the current year's slabs from the official site, and the monthly TDS.",
           "Write an email to employees asking for investment proofs, with the deadline and a checklist."],
    "s7": ["Write a payroll run checklist from inputs to payslips, with a maker and checker column.",
           "Prepare a full and final settlement statement for a made-up leaver with every addition and recovery."],
    "s8": ["Build a one-page payroll MIS: headcount, gross, deductions and net by department for two months, with changes explained.",
           "Write replies to 5 common salary queries (PF, TDS, LOP, arrears, reimbursements) in clear, polite language."],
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
