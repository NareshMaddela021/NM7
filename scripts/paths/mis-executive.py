#!/usr/bin/env python3
"""MIS Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/mis-executive.py            write both files
python3 scripts/paths/mis-executive.py --verify   also check every formula, SQL and number question by running it
                                                  (Excel formulas through LibreOffice headless, SQL through sqlite3)
"""

import csv
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROLE = "mis-executive"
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


# ---------------------------------------------------------------- roadmap

XL_HELP = web("Excel help and learning (Microsoft, free)", "https://support.microsoft.com/en-us/excel")
XL_FUNCS = web("Excel functions by category (Microsoft)", "https://support.microsoft.com/en-us/office/excel-functions-by-category-5f91f4e9-7b42-46d2-9bd1-63f26a86c0eb")

S = []
S.append(step(1, "Computer and Excel basics", "1-2 weeks",
    [("Core", ["Typing speed and accuracy", "Files, folders and shortcuts", "Excel layout: rows, columns and cells", "Data types: numbers, text and dates",
               "Cell references (relative, absolute, mixed)", "Basic formulas (SUM, AVERAGE, MIN, MAX, COUNT)", "Formatting and number formats"]),
     ("Advanced", ["Freeze panes and split view", "Sorting and filtering", "Find and replace", "Keyboard shortcuts for speed", "Printing and page setup"])],
    dict(pro=["Use Excel on a laptop every day; a phone app is not enough for MIS work.", "Learn one new shortcut a day and stop reaching for the mouse."],
         avoid=["Typing totals by hand instead of using formulas.", "Merging cells in data tables; it breaks sorting and filters."],
         edge=["Navigating 50,000 rows with only the keyboard", "Setting up a sheet that prints neatly on one page"]),
    [XL_HELP, web("Typing.com (free typing lessons)", "https://www.typing.com/"), yt("Kevin Stratvert", "KevinStratvert"), yt("ExcelIsFun", "excelisfun"),
     yt("Deepak EduWorld", "DeepakEduWorld", "Hindi")],
    note="Most MIS job tests start with Excel. Learn it on a real laptop and practise with real-looking data."))
S.append(step(2, "Excel formulas and functions", "3 weeks",
    [("Core", ["IF, AND and OR", "SUMIFS, COUNTIFS and AVERAGEIFS", "VLOOKUP and HLOOKUP", "INDEX and MATCH", "XLOOKUP",
               "Text functions (LEFT, RIGHT, MID, TRIM, CONCAT)", "Date functions (TODAY, EOMONTH, NETWORKDAYS)"]),
     ("Advanced", ["IFERROR and IFNA", "Nested formulas", "Dynamic arrays (FILTER, UNIQUE, SORT)", "Named ranges", "SUMPRODUCT"])],
    dict(pro=["Build each formula on a small sample first and check the answer by hand.", "Use exact match (FALSE or 0) in lookups unless you really want a range match."],
         avoid=["Hard-coding numbers like 0.18 inside formulas; keep rates in one cell.", "Hiding every error with IFERROR before you know why it happens."],
         edge=["Two-way lookups with INDEX and two MATCHes", "One FILTER formula that replaces a manual copy-paste"]),
    [XL_FUNCS, yt("Leila Gharani", "LeilaGharani"), yt("MyOnlineTrainingHub", "MyOnlineTrainingHub"), yt("Chandoo", "chandoo_"), yt("Deepak EduWorld", "DeepakEduWorld", "Hindi")],
    milestone="Junior MIS Executive, Data Entry and Reporting Executive"))
S.append(step(3, "Data cleaning and validation", "1-2 weeks",
    [("Core", ["Removing duplicates", "Text to Columns and Flash Fill", "Fixing numbers stored as text", "Cleaning extra spaces and case",
               "Data validation and drop-down lists", "Conditional formatting", "Handling blanks and errors"]),
     ("Advanced", ["Checking totals against the source", "Standard formats for dates and codes", "Lookups to find missing records", "Protecting sheets and cells",
                   "Naming and versioning report files"])],
    dict(pro=["Keep the raw data sheet untouched and clean a copy.", "Write down every cleaning step so you can repeat it next month."],
         avoid=["Sending a report before you match its total with the source system.", "Deleting rows you don't understand."],
         edge=["Spotting a wrong date format before it shifts sales into another month", "An input sheet that rejects wrong entries as people type"]),
    [web("Apply data validation to cells (Microsoft)", "https://support.microsoft.com/en-us/office/apply-data-validation-to-cells-29fecbcc-d1b9-42c1-9d76-eff3ce5f7249"),
     XL_HELP, yt("Chandoo", "chandoo_"), yt("Leila Gharani", "LeilaGharani")]))
S.append(step(4, "Pivot tables, charts and dashboards", "2-3 weeks",
    [("Core", ["Pivot table basics", "Grouping by date, month and quarter", "Calculated fields", "Slicers and timelines", "Choosing the right chart",
               "Column, line, pie and combo charts", "One-page dashboard layout"]),
     ("Advanced", ["Pivot charts", "GETPIVOTDATA", "Sparklines", "KPI cards with target and variance", "Excel Tables (Ctrl+T) as the data source"])],
    dict(pro=["Start every dashboard from the 3-5 numbers the manager checks first.", "Turn data into an Excel Table so pivots grow with new rows."],
         avoid=["3D charts and too many colours.", "Pie charts with more than 5 slices."],
         edge=["A dashboard that answers 'are we on target?' in 5 seconds", "Slicers that filter several pivots at once"]),
    [web("Create a PivotTable (Microsoft)", "https://support.microsoft.com/en-us/office/create-a-pivottable-to-analyze-worksheet-data-a9a84538-bfe9-40a9-a8e9-f99134456576"),
     yt("MyOnlineTrainingHub", "MyOnlineTrainingHub"), yt("ExcelIsFun", "excelisfun"), yt("Leila Gharani", "LeilaGharani")],
    milestone="MIS Executive"))
S.append(step(5, "Google Sheets and sharing reports", "1 week",
    [("Core", ["Google Sheets basics", "Sharing and permissions", "QUERY function", "IMPORTRANGE", "Google Forms for data collection", "Comments and version history"]),
     ("Advanced", ["Protected ranges", "Apps Script basics", "Scheduled report emails", "Looker Studio basics", "OneDrive and SharePoint sharing"])],
    dict(pro=["Share with named people and the least access they need.", "Use one master Sheet fed by Forms instead of many copies on email."],
         avoid=["'Anyone with the link' on sheets with customer or salary data.", "Emailing a new file version every hour."],
         edge=["A live sheet that branches fill in and managers just open", "An Apps Script that mails the summary every morning"]),
    [web("Google Sheets help", "https://support.google.com/docs/"), web("Google Apps Script", "https://developers.google.com/apps-script"),
     web("Looker Studio help", "https://support.google.com/looker-studio"), yt("Google Workspace", "googleworkspace")]))
S.append(step(6, "Automation: Power Query and macros", "2-3 weeks",
    [("Core", ["Recording a macro", "VBA editor and modules", "Variables, loops and IF in VBA", "Power Query: import and clean", "Merging and appending queries",
               "Refreshing a report in one click"]),
     ("Advanced", ["Combining many files from a folder", "Unpivoting data", "Error handling in VBA", "Office Scripts basics", "Macro security and .xlsm files"])],
    dict(pro=["Automate the report you make most often first.", "Start with Power Query for cleaning; use VBA for what Power Query can't do."],
         avoid=["Enabling macros in files from unknown senders.", "Macros that depend on a fixed sheet name or row count."],
         edge=["Turning a 2-hour daily report into a 10-minute refresh", "One query that combines a whole folder of branch files"]),
    [web("Power Query documentation (Microsoft)", "https://learn.microsoft.com/en-us/power-query/"),
     web("Excel VBA reference (Microsoft)", "https://learn.microsoft.com/en-us/office/vba/api/overview/excel"),
     web("Office Scripts in Excel (Microsoft)", "https://learn.microsoft.com/en-us/office/dev/scripts/"), yt("Leila Gharani", "LeilaGharani"), yt("ExcelIsFun", "excelisfun")],
    note="Automation turns a 3-hour daily report into a 10-minute one. Start with Power Query; learn VBA when you need it."))
S.append(step(7, "SQL and Power BI basics", "3 weeks",
    [("Core", ["Databases and tables", "SELECT, WHERE and ORDER BY", "GROUP BY and aggregate functions", "JOINs", "Exporting query results to Excel",
               "Power BI Desktop basics", "Loading and shaping data in Power BI"]),
     ("Advanced", ["HAVING and CASE WHEN", "Simple DAX measures (SUM, CALCULATE)", "Relationships and star schema basics", "Publishing and sharing a Power BI report",
                   "Scheduled refresh"])],
    dict(pro=["Practise SQL on a free local database with your own sales data.", "Build the same report in Excel and Power BI once to see the difference."],
         avoid=["Running UPDATE or DELETE on a company database without permission.", "Building Power BI visuals before checking the data model."],
         edge=["Pulling a daily extract with one saved query instead of asking IT", "A Power BI report that refreshes on its own every morning"]),
    [web("Power BI training (Microsoft Learn, free)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi"),
     web("Intro to SQL (Khan Academy, free)", "https://www.khanacademy.org/computing/computer-programming/sql"), yt("Alex The Analyst", "AlexTheAnalyst"),
     yt("Guy in a Cube", "GuyinaCube"), yt("freeCodeCamp", "freecodecamp")],
    milestone="MIS Analyst, Reporting Analyst"))
S.append(step(8, "Business reports and domain MIS", "1-2 weeks",
    [("Core", ["Daily, weekly and monthly reports", "Sales MIS", "Inventory and stock reports", "Attendance and HR MIS", "Collections and ageing reports",
               "Targets vs actuals and KPIs", "Writing a short summary email"]),
     ("Advanced", ["GST sales data from Tally or ERP exports", "Month-on-month and year-on-year growth", "Report checklists and accuracy checks",
                   "Handling deadlines and many managers", "ERP basics (Tally, SAP, Zoho)"])],
    dict(pro=["Send reports at the same time in the same layout, every time.", "Put a 3-line summary on top: what changed, why, and what needs action."],
         avoid=["Sending numbers without checking them against the source.", "Changing a report layout without telling the people who use it."],
         edge=["Spotting a problem in the numbers before the manager does", "A monthly MIS pack that needs only a refresh"]),
    [web("TallyHelp (Tally Solutions)", "https://help.tallysolutions.com/"), web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), XL_HELP,
     yt("Chandoo", "chandoo_")],
    milestone="MIS Executive, Senior MIS Executive"))

PROJECTS = [
    {"id": "s9-sales-mis-dashboard", "title": "Sales MIS dashboard",
     "brief": "An Excel dashboard for a made-up FMCG distributor: daily sales by region, salesperson and product, targets vs actuals, with slicers and KPI cards."},
    {"id": "s9-automated-daily-report", "title": "Automated daily report",
     "brief": "Use Power Query (or a macro) to combine 30 daily CSV files and refresh a summary report in one click; show the time before and after."},
    {"id": "s9-collections-ageing-report", "title": "Collections ageing report",
     "brief": "A customer outstanding report with 0-30, 31-60, 61-90 and 90+ day buckets, totals by branch and a short summary email."},
    {"id": "s9-attendance-mis-in-google-sheets", "title": "Attendance MIS in Google Sheets",
     "brief": "A Google Form for daily attendance feeding a Sheet with a monthly summary, leave balance and a protected view for managers."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "MIS Executive (fresher), Reporting Executive",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": dict(pro=["Use made-up but realistic Indian business data: rupees, GST, cities, branches.", "Record a 2-minute video that shows the report refreshing with new data."],
                       avoid=["Real company or customer data in shared files.", "Dashboards with no clear business question."],
                       edge=["Showing time saved by your automation", "A summary email written for a busy manager"]),
          "resources": [XL_HELP, web("Power Query documentation (Microsoft)", "https://learn.microsoft.com/en-us/power-query/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Requirement -> Data source -> Clean -> Calculate -> Present -> Check",
          "groups": groups(10, [("Rounds", ["Excel practical test", "Formulas and lookups questions", "Pivot table and dashboard task",
                                            "Data accuracy scenarios", "SQL or Power BI basics", "Explaining your own reports"])]),
          "tips": dict(pro=["Practise a timed Excel test: lookups, SUMIFS, a pivot and a chart in 30 minutes.", "Explain each report with the framework, in 2 minutes."],
                       avoid=["Saying you know advanced Excel when you have only used SUM.", "Rushing a practical test without checking totals."],
                       edge=["Explaining how you caught a wrong number before sending", "Showing an automation that saved hours every week"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "MIS Executive",
    "line": f"Keep managers informed with accurate daily, weekly and monthly reports: advanced Excel, data cleaning, pivot tables and dashboards, Google Sheets, Power Query and macros, SQL and Power BI basics. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right numbers, on time, every time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (B.Com, BBA, B.Sc, BCA) or student", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already does data entry or basic Excel at work", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already makes MIS reports in Excel", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Data Entry Operator, Back Office Executive, Reporting Executive and Excel Executive roles. A strong Excel test score often matters more than your degree.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Use advanced Excel formulas and lookups with confidence", "Clean messy data and check every total", "Build pivot dashboards managers read in a minute",
               "Share and protect reports in Google Sheets", "Automate repeat reports with Power Query and macros", "Pull data with SQL and build a basic Power BI report"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", chk=None)
# chk: ("excel", {cell: value}, formula) | ("sql", setup_sql, query) | ("calc", python_expression) -> must give `correct`.

SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, code="", chk=None):
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, chk=chk)


MIX = {"A1": 1200, "A2": 800, "A4": "NA"}
REG = {"A2": "North", "A3": "South", "A4": "North", "A5": "East", "A6": "North", "B2": 100, "B3": 200, "B4": 300, "B5": 400, "B6": 500}
SALES_SQL = ("CREATE TABLE sales(id INTEGER, region TEXT, rep TEXT, amount INTEGER);"
             "INSERT INTO sales VALUES (1,'North','Asha',500),(2,'South','Ravi',300),(3,'North','Vikram',200),(4,'East','Asha',400),(5,'South','Meena',700);")
SALES_TXT = "Table sales (region, rep, amount): North Asha 500, South Ravi 300, North Vikram 200, East Asha 400, South Meena 700."

QS = {}
QS["s1"] = ("xlbase", [
    Q("easy", "C1 has =A1*B1. You copy C1 down to C2. What formula is in C2?", "=A2*B2", ["=A1*B1", "=A1*B2", "=B2*C2"],
      "Relative references move with the formula, one row down."),
    Q("medium", "The GST rate is in F1. Which formula in C2 keeps F1 fixed when you copy it down the column?", "=B2*$F$1", ["=B2*F1", "=$B$2*F1", "=B$2*F1"],
      "$F$1 is an absolute reference; B2 still moves row by row."),
    Q("easy", "A1 has 1200, A2 has 800, A3 is blank and A4 has the text NA. What does =COUNT(A1:A4) return?", "2", ["3", "4", "2000"],
      "COUNT counts only numbers. COUNTA would count 3 non-empty cells.", chk=("excel", MIX, "=COUNT(A1:A4)")),
    Q("medium", "Same cells: 1200, 800, blank and NA. What does =AVERAGE(A1:A4) return?", "1000", ["500", "666.67", "#VALUE!"],
      "AVERAGE skips blanks and text: (1200 + 800) / 2.", chk=("excel", MIX, "=AVERAGE(A1:A4)")),
    Q("easy", "You want the header row to stay visible while you scroll through 5,000 rows. Which feature?", "Freeze panes", ["Wrap text", "Merge cells", "Hide rows"],
      "View > Freeze Panes > Freeze Top Row keeps headers on screen."),
    Q("medium", "A date column shows numbers like 46118. What is the quickest fix?", "Change the number format to a date format",
      ["Retype every date", "Delete the column", "Find and replace 46 with nothing"], "Excel stores dates as serial numbers; the format decides how they look."),
    Q("easy", "Which shortcut jumps to the last filled cell at the bottom of a column of data?", "Ctrl + Down arrow key", ["Ctrl + C", "Alt + F4", "Shift + Tab"],
      "Ctrl with an arrow key jumps to the edge of the data block."),
    Q("medium", "What does =MAX(B2:B10)-MIN(B2:B10) give for a sales column?", "The range: highest sale minus lowest sale",
      ["The average sale", "The total sales", "The number of sales"], "MAX minus MIN is the spread of the values."),
    Q("hard", "A1 has 0.1, A2 has 0.2 and A3 has =A1+A2 formatted with 0 decimals, so it shows 0. What does =A3*10 show in General format?", "3",
      ["0", "2", "#VALUE!"], "Formatting changes only how a value looks; the full value 0.3 is still used.",
      chk=("excel", {"A1": 0.1, "A2": 0.2, "A3": "=A1+A2"}, "=A3*10")),
    Q("hard", "A filter shows 120 of 500 rows. Which formula totals only the visible rows of C2:C501?", "=SUBTOTAL(109,C2:C501)",
      ["=SUM(C2:C501)", "=COUNT(C2:C501)", "=SUMIF(C2:C501,\"visible\")"], "SUBTOTAL (and AGGREGATE) skip filtered-out rows; SUM adds all 500."),
])
QS["s2"] = ("formula", [
    Q("easy", "B2 has 72. What does =IF(B2>=40,\"Pass\",\"Fail\") return?", "Pass", ["Fail", "TRUE", "72"], "72 is 40 or more, so IF returns the first result.",
      chk=("excel", {"B2": 72}, "=IF(B2>=40,\"Pass\",\"Fail\")")),
    Q("medium", "A2:A6 has North, South, North, East, North and B2:B6 has 100, 200, 300, 400, 500. What does =SUMIF(A2:A6,\"North\",B2:B6) return?", "900",
      ["1500", "300", "3"], "It adds B where A is North: 100 + 300 + 500.", chk=("excel", REG, "=SUMIF(A2:A6,\"North\",B2:B6)")),
    Q("medium", "Same data. What does =COUNTIFS(A2:A6,\"North\",B2:B6,\">150\") return?", "2", ["3", "1", "800"],
      "North rows are 100, 300 and 500; two of them are above 150.", chk=("excel", REG, "=COUNTIFS(A2:A6,\"North\",B2:B6,\">150\")")),
    Q("easy", "VLOOKUP returns #N/A for an employee code you can clearly see in the master list. What is the most common cause?",
      "Extra spaces, or the code stored as text in one list and as a number in the other", ["The file is too big", "VLOOKUP cannot read numbers", "The sheet is protected"],
      "Clean with TRIM and make both columns the same type."),
    Q("easy", "A2 has MH12AB1234. What does =LEFT(A2,4) return?", "MH12", ["MH", "1234", "MH12AB"], "LEFT takes characters from the start.",
      chk=("excel", {"A2": "MH12AB1234"}, "=LEFT(A2,4)")),
    Q("easy", "You need a value from a column to the LEFT of the lookup column. Which option works without moving columns?", "INDEX with MATCH",
      ["VLOOKUP on its own", "SUMIF", "COUNTA"], "VLOOKUP only looks to the right; INDEX-MATCH (or XLOOKUP) can look either way."),
    Q("medium", "A2 has the text '  Ravi  Kumar ' with extra spaces. What does =TRIM(A2) return?", "Ravi Kumar", ["RaviKumar", "ravi kumar", "Ravi  Kumar"],
      "TRIM removes spaces at both ends and leaves single spaces between words.", chk=("excel", {"A2": "  Ravi  Kumar "}, "=TRIM(A2)")),
    Q("medium", "What date does =EOMONTH(DATE(2026,2,10),0) return?", "28-Feb-2026", ["10-Feb-2026", "01-Mar-2026", "31-Jan-2026"],
      "EOMONTH with 0 gives the last day of the same month; 2026 is not a leap year.", chk=("excel", {}, "=TEXT(EOMONTH(DATE(2026,2,10),0),\"dd-mmm-yyyy\")")),
    Q("hard", "A report uses =IFERROR(VLOOKUP(E2,A:B,2,FALSE),\"Not found\") everywhere. What is the risk?",
      "It also hides real mistakes, like a wrong range or column number, behind 'Not found'",
      ["It makes the lookup approximate", "It works only in Google Sheets", "It turns numbers into text"],
      "IFERROR catches every error. Use IFNA when only missing codes should show 'Not found'."),
    Q("hard", "A2:A4 has 2, 3, 4 and B2:B4 has 10, 20, 30. What does =SUMPRODUCT(A2:A4,B2:B4) return?", "200", ["60", "90", "9"],
      "It multiplies pairs and adds them: 20 + 60 + 120.", chk=("excel", {"A2": 2, "A3": 3, "A4": 4, "B2": 10, "B3": 20, "B4": 30}, "=SUMPRODUCT(A2:A4,B2:B4)")),
])
QS["s3"] = ("clean", [
    Q("easy", "A customer list has the same mobile number on 3 rows. Which built-in feature removes the repeats?", "Data > Remove Duplicates",
      ["Freeze panes", "Sort A to Z", "Wrap text"], "Choose the columns that define a duplicate before you remove."),
    Q("easy", "You want a column to accept only Yes or No. Which feature?", "Data validation with a drop-down list",
      ["Conditional formatting", "Merge and Centre", "Text to Columns"], "Validation stops wrong entries as people type."),
    Q("medium", "Names like 'Sharma, Priya' must go into two columns. Which tool is quickest?", "Text to Columns with comma as the delimiter",
      ["Remove Duplicates", "Pivot table", "Goal Seek"], "Then TRIM the second column to remove the leading space."),
    Q("medium", "A2 has pune. What does =PROPER(A2) return?", "Pune", ["PUNE", "pune", "P"], "PROPER capitalises the first letter of each word.",
      chk=("excel", {"A2": "pune"}, "=PROPER(A2)")),
    Q("easy", "Amounts from a bank statement show a small green triangle and SUM ignores them. What is wrong?", "They are stored as text",
      ["The numbers are negative", "The column is hidden", "Excel needs a restart"], "Convert them with VALUE, Text to Columns or Paste Special multiply by 1."),
    Q("medium", "A2 holds the text 1,250. What does =VALUE(SUBSTITUTE(A2,\",\",\"\"))+50 return?", "1300", ["1,25050", "#VALUE!", "50"],
      "SUBSTITUTE removes the comma, VALUE makes it the number 1250, then 50 is added.", chk=("excel", {"A2": "'1,250"}, "=VALUE(SUBSTITUTE(A2,\",\",\"\"))+50")),
    Q("easy", "Your manager wants overdue invoices to turn red automatically. Which feature?", "Conditional formatting with a rule on the due date",
      ["Data validation", "Protect sheet", "Flash Fill"], "A rule like =C2<TODAY() colours the row when the date passes."),
    Q("medium", "Your region totals add up to ₹48.2 lakh but the ERP shows ₹49.0 lakh. What do you do first?",
      "Find the gap: check for missing rows, active filters or duplicates before sending", ["Send it; the gap is small", "Type the ERP total over yours",
                                                                                            "Leave out the ERP figure from the email"],
      "A report that doesn't match the source loses trust fast."),
    Q("hard", "A user typed 05/03/2026 meaning 3 May (US style), but your Excel uses Indian dd/mm dates. What is the real risk?",
      "It is read as 5 March, putting the sale in the wrong month with no error shown", ["Excel shows an error and stops", "The cell turns red", "The date becomes the text May"],
      "Use one clear format such as dd-mmm-yyyy and validate date entry."),
    Q("hard", "Column A has 500 employee codes. Which formula in B2, copied down, flags every code that appears more than once?",
      "=IF(COUNTIF($A$2:$A$501,A2)>1,\"Duplicate\",\"\")", ["=IF(A2=A3,\"Duplicate\",\"\")", "=COUNT(A2)>1", "=IF(ISBLANK(A2),\"Duplicate\",\"\")"],
      "COUNTIF over the fixed full range counts each code; A2=A3 only catches neighbours in a sorted list."),
])
QS["s4"] = ("pivot", [
    Q("easy", "Your manager wants branch-wise totals from a 20,000-row invoice file in 10 minutes, with no formulas to maintain. What do you build?", "A pivot table",
      ["A macro written from scratch", "A chart only", "A new sheet per branch typed by hand"], "Pivots group and total big data in a few clicks."),
    Q("easy", "Which pivot feature gives managers a button to show only one region?", "Slicer", ["Sparkline", "Freeze panes", "Named range"],
      "Slicers are clickable filters; timelines do the same for dates."),
    Q("medium", "Invoice dates in a pivot show every day separately. How do you get monthly totals?", "Group the date field by months and years",
      ["Retype the dates as month names", "Sort the dates", "Add a slicer"], "Right-click a date > Group; include years so months don't mix across years."),
    Q("medium", "You add new rows below your data, but the pivot total doesn't change after Refresh. What is the likely cause?",
      "The pivot source is a fixed range that doesn't include the new rows", ["Pivot tables can't be refreshed", "The file must be a CSV", "Slicers block new data"],
      "Use an Excel Table (Ctrl+T) as the source so it grows with the data."),
    Q("easy", "Which chart best shows the sales trend over 12 months?", "Line chart", ["Pie chart", "Doughnut chart", "Radar chart"],
      "Lines show change over time clearly."),
    Q("medium", "Which chart is a poor choice for comparing sales of 15 products?", "Pie chart", ["Bar chart sorted high to low", "Column chart", "Table with data bars"],
      "15 thin slices are hard to compare; a sorted bar chart is easy."),
    Q("easy", "What belongs at the top of a one-page MIS dashboard?", "The key numbers (KPIs) managers check first",
      ["Raw data tables", "Long notes on method", "Your contact details"], "Lead with what the reader decides on; details go lower."),
    Q("medium", "The target is ₹50 lakh and the actual is ₹42 lakh. What is the achievement percentage?", "84%", ["16%", "119%", "8%"],
      "Achievement = actual / target = 42 / 50.", chk=("calc", "f'{42/50:.0%}'")),
    Q("hard", "A pivot's Grand Total for 'Average of Discount %' shows 12%, but total discount is ₹1.5 lakh on ₹15 lakh sales. Why the difference?",
      "Averaging row percentages ignores row size; the true overall discount is 10%", ["The pivot is not refreshed", "A slicer is switched on",
                                                                                         "Discounts include GST"],
      "Work out ratios from totals (1.5 / 15), or use a calculated field, not an average of percentages."),
    Q("hard", "Which function pulls the North total from a pivot table and keeps working when the pivot layout changes?", "GETPIVOTDATA",
      ["VLOOKUP on the pivot cells", "INDIRECT", "OFFSET"], "GETPIVOTDATA asks for a field and item, not a cell position."),
])
QS["s5"] = ("sheets", [
    Q("easy", "Your manager should be able to see but not change a Google Sheet. Which access do you give?", "Viewer", ["Editor", "Owner", "Anyone with the link can edit"],
      "Give the least access needed; Commenter if they need to leave notes."),
    Q("medium", "Which Google Sheets function pulls data from a different spreadsheet file?", "IMPORTRANGE", ["VLOOKUP", "ARRAYFORMULA", "SPLIT"],
      "IMPORTRANGE takes the file URL and a range."),
    Q("medium", "What does =QUERY(A1:D100,\"select B, sum(D) group by B\",1) do?", "Totals column D for each value in column B",
      ["Sorts column B", "Removes duplicates in column B", "Counts the rows in column D"], "QUERY uses a SQL-like language inside Sheets."),
    Q("easy", "Someone deleted rows in a shared Sheet yesterday. How do you get them back?", "File > Version history, then restore an earlier version",
      ["Ctrl+Z on your laptop today", "Email Google support", "They can't be recovered"], "Version history keeps earlier versions of the file."),
    Q("easy", "Field staff in 5 cities must send daily visit data to one Sheet. What is the simplest way?", "A Google Form linked to the Sheet",
      ["Each person emails a photo", "Copying WhatsApp messages by hand", "A separate file per person per day"], "Forms keep every entry in one clean table."),
    Q("medium", "How do you stop team members editing formula columns while they can still type in the input columns?",
      "Protect the formula ranges so only you can edit them", ["Hide the sheet", "Make everyone a Viewer", "Delete the formulas after use"],
      "Data > Protect sheets and ranges."),
    Q("easy", "Which free Google tool turns Sheets data into a shareable dashboard with charts and filters?", "Looker Studio", ["Google Keep", "Google Slides", "Gmail"],
      "Looker Studio connects to Sheets and refreshes with the data."),
    Q("medium", "A sales summary must be emailed from a Sheet every morning at 9, automatically. What can do it?", "Google Apps Script with a time-driven trigger",
      ["Conditional formatting", "IMPORTRANGE", "Data validation"], "Apps Script can build and send the email on a schedule."),
    Q("hard", "A Sheet shared as 'Anyone with the link' holds customer mobile numbers. What is the right action?",
      "Restrict it to named people and remove data that isn't needed", ["Keep it; the link is hard to guess", "Change the font colour to white", "Rename the file"],
      "Links get forwarded. Personal data needs restricted access."),
    Q("hard", "IMPORTRANGE shows #REF! the first time you use it with a new source file. What fixes it?", "Click Allow access to connect the two files",
      ["Retype the formula in capitals", "Change the file's locale", "Use VLOOKUP instead"], "The first link between two files needs permission once."),
])
QS["s6"] = ("auto", [
    Q("easy", "You repeat the same 15 formatting steps on a report every morning. What is the quickest first automation?", "Record a macro",
      ["Hire a developer", "Use a pivot table", "Print and retype"], "The macro recorder writes the VBA for you; then tidy it."),
    Q("easy", "A workbook with VBA macros must be saved as...", ".xlsm", [".xlsx", ".csv", ".pdf"], ".xlsx files can't keep macros."),
    Q("medium", "A new CSV arrives in a folder every day. Which Excel tool combines all the files and refreshes in one click?", "Power Query (Get Data > From Folder)",
      ["Conditional formatting", "Freeze panes", "Goal Seek"], "Power Query repeats the same steps on every new file."),
    Q("medium", "In Power Query, month columns Apr, May, Jun and so on must become rows with Month and Value columns. Which step?", "Unpivot columns",
      ["Merge queries", "Transpose the sheet by hand", "Remove duplicates"], "Unpivot turns wide tables into long ones that pivots love."),
    Q("medium", "What is the difference between Merge and Append in Power Query?", "Merge joins tables side by side on a key; Append stacks them one below another",
      ["They are the same", "Append joins on a key; Merge stacks rows", "Merge deletes the second table"], "Merge works like a lookup; Append like copy-paste below."),
    Q("medium", "What does this VBA loop do?", "Fills C2:C11 with column A times column B", ["Fills row 3 with totals", "Deletes columns A and B", "Runs only once"],
      "Cells(row, column): it loops rows 2 to 11 and writes A*B into column 3 (C).", code="For i = 2 To 11\n    Cells(i, 3).Value = Cells(i, 1).Value * Cells(i, 2).Value\nNext i"),
    Q("easy", "A file from an unknown sender asks you to click Enable Content for macros. What do you do?", "Don't enable it; macros can carry malware",
      ["Enable it to see the file", "Forward it to the whole team", "Save it as .xlsm first"], "Only enable macros from trusted sources."),
    Q("easy", "Why use Power Query instead of copy-paste for a monthly report?", "The cleaning steps are saved and repeat on new data with Refresh",
      ["It makes the file look nicer", "It removes the need for data", "It works only on a Mac"], "Saved steps mean fewer manual mistakes."),
    Q("hard", "What does the message box show?", "20", ["8", "10", "16"], "It adds 2, 4, 6 and 8.",
      code="Dim total As Long\nDim i As Long\nFor i = 1 To 4\n    total = total + i * 2\nNext i\nMsgBox total", chk=("calc", "str(sum(i * 2 for i in range(1, 5)))")),
    Q("hard", "Your macro fails on some days because the sheet name changes from Sales_01 to Sales_02. What is the best fix?",
      "Find the sheet by position or a name pattern instead of a fixed name, and add error handling", ["Run the macro twice", "Delete the sheet each day", "Turn off macros"],
      "Code that depends on fixed names breaks when the input changes."),
])
QS["s7"] = ("sqlbi", [
    Q("easy", "Which SQL clause filters rows before they are grouped?", "WHERE", ["HAVING", "ORDER BY", "LIMIT"], "HAVING filters groups after GROUP BY."),
    Q("medium", SALES_TXT + " What does this query return?", "3", ["2", "4", "5"], "500, 400 and 700 are above 300; 300 itself is not.",
      code="SELECT COUNT(*) FROM sales WHERE amount > 300;", chk=("sql", SALES_SQL, "SELECT COUNT(*) FROM sales WHERE amount > 300;")),
    Q("medium", SALES_TXT + " What does this query return?", "South, 1000", ["North, 700", "South, 700", "East, 400"],
      "South = 300 + 700 = 1000, the largest region total.", code="SELECT region, SUM(amount) FROM sales\nGROUP BY region\nORDER BY SUM(amount) DESC\nLIMIT 1;",
      chk=("sql", SALES_SQL, "SELECT region, SUM(amount) FROM sales GROUP BY region ORDER BY SUM(amount) DESC LIMIT 1;")),
    Q("easy", "Why do you JOIN an orders table with a customers table?", "To bring customer details next to each order using a common key",
      ["To delete duplicate orders", "To sort orders by date", "To rename columns"], "JOIN matches rows on a key such as customer_id."),
    Q("medium", "With orders LEFT JOIN customers, what happens to an order whose customer_id is missing from customers?",
      "The order still appears, with empty (NULL) customer columns", ["The order is dropped", "The query fails", "A customer is created automatically"],
      "LEFT JOIN keeps every row from the left table. An INNER JOIN would drop it."),
    Q("easy", "In Power BI, what is a measure?", "A calculation such as Total Sales = SUM(Sales[Amount]) that recalculates for each filter",
      ["A column typed by hand", "A chart type", "A data source file"], "Measures respond to slicers and visuals."),
    Q("medium", "Which Power BI view do you use to connect the Sales table to the Product table?", "Model view", ["Report view", "Data view", "Format pane"],
      "Model view shows tables and the relationships between them."),
    Q("easy", "Power BI Desktop is free. What does a company usually need to share reports with colleagues in the Power BI service?",
      "Pro (or Premium Per User) licences, or a capacity the company pays for", ["Nothing; anyone can see everything", "An Excel licence only", "A Google account"],
      "Sharing in the service is licensed; building in Desktop is free."),
    Q("hard", SALES_TXT + " What does this query return?", "Meena 700; Asha 900", ["Asha 900; Meena 700", "Asha 900", "Asha 500; Meena 700"],
      "Asha totals 900 and Meena 700; both pass HAVING and are sorted from low to high.",
      code="SELECT rep, SUM(amount) AS total FROM sales\nGROUP BY rep\nHAVING SUM(amount) > 450\nORDER BY total;",
      chk=("sql", SALES_SQL, "SELECT rep, SUM(amount) AS total FROM sales GROUP BY rep HAVING SUM(amount) > 450 ORDER BY total;")),
    Q("hard", SALES_TXT + " What does this query return?", "3", ["1600", "2", "5"], "CASE gives 1 for 500, 400 and 700, so the sum is 3.",
      code="SELECT SUM(CASE WHEN amount >= 400 THEN 1 ELSE 0 END) FROM sales;",
      chk=("sql", SALES_SQL, "SELECT SUM(CASE WHEN amount >= 400 THEN 1 ELSE 0 END) FROM sales;")),
])
QS["s8"] = ("report", [
    Q("easy", "When should a daily sales MIS reach the manager?", "At the same agreed time every day, in the same layout",
      ["Whenever other work is done", "Only when sales are good", "Once a month"], "Reliable timing is part of a good report."),
    Q("medium", "Sales were ₹40 lakh last month and ₹46 lakh this month. What is the month-on-month growth?", "15%", ["6%", "13%", "87%"],
      "Growth = (46 - 40) / 40.", chk=("calc", "f'{(46-40)/40:.0%}'")),
    Q("medium", "An invoice dated 10 January 2026 is unpaid on 31 March 2026. Which ageing bucket does it go in?", "61-90 days", ["31-60 days", "90+ days", "0-30 days"],
      "10 Jan to 31 Mar 2026 is 80 days.", chk=("calc", "(lambda d: '61-90 days' if 61 <= d <= 90 else str(d))((__import__('datetime').date(2026,3,31) - __import__('datetime').date(2026,1,10)).days)")),
    Q("easy", "You find a mistake in a report after sending it. What do you do?", "Tell the manager quickly, send a corrected version and say what changed",
      ["Stay quiet and fix it next month", "Ask IT to delete the email", "Blame the data team"], "Owning mistakes early keeps trust."),
    Q("easy", "What does a stock (inventory) MIS mainly help a manager decide?", "What to reorder and which stock is moving slowly",
      ["Employee salaries", "Office rent", "Website design"], "Stock reports show levels, ageing and reorder needs."),
    Q("medium", "There were 26 working days. An employee was present 22 days and took 2 paid leaves. What is attendance if paid leave counts as present?", "92.3%",
      ["84.6%", "100%", "7.7%"], "(22 + 2) / 26 = 92.3%.", chk=("calc", "f'{24/26:.1%}'")),
    Q("medium", "An invoice total is ₹11,800 including 18% GST. Finance wants the taxable value. What is it?", "₹10,000", ["₹9,676", "₹11,800", "₹1,800"],
      "Taxable value = 11,800 / 1.18. Taking 18% off the total (₹9,676) is a common mistake.", chk=("calc", "'₹' + format(round(11800/1.18), ',')")),
    Q("easy", "Two managers ask for different urgent reports at 5 PM. What is the best step?", "Tell both, agree the priority (with your reporting manager if needed) and share timelines",
      ["Do the easier one and ignore the other", "Send both half done", "Log off and do them tomorrow"], "Clear communication beats silent delay."),
    Q("hard", "This April's sales were ₹55 lakh, last April's ₹50 lakh, and this March's ₹60 lakh. Which statement is right?",
      "Year-on-year growth is 10%, but sales fell about 8.3% from March", ["Sales grew 10% from March", "Year-on-year growth is 5%", "Both growth figures are positive"],
      "YoY = (55 - 50) / 50 = 10%; MoM = (55 - 60) / 60 = -8.3%.", chk=("calc", "f'Year-on-year growth is {(55-50)/50:.0%}, but sales fell about {abs((55-60)/60):.1%} from March'")),
    Q("hard", "A KPI shows 'Orders up 20%' but revenue is flat. What should your summary email do?",
      "Point out the gap and check average order value or discounts before calling it good news", ["Report only the 20% because it looks good", "Remove the revenue number",
                                                                                                     "Change the period until both go up"],
      "More orders with flat revenue means smaller orders or bigger discounts."),
])
QS["s9"] = ("misproj", [
    Q("easy", "What makes an MIS project convincing in an interview?", "A real business question, clean data, a working file and a short video of it refreshing",
      ["Lots of colours and no question", "Screenshots of formulas only", "A long list of Excel functions"], "Show the problem, the report and the result."),
    Q("medium", "What data should you use in project files you share?", "Made-up or public data with no real customer names or numbers",
      ["Your employer's real customer list", "Friends' bank statements", "Any data forwarded in a WhatsApp group"], "Never share real company or personal data."),
    Q("medium", "The interviewer asks how much time your automated report saves. What is a strong answer?",
      "It cut a 2-hour daily task to 10 minutes using Power Query, tested on 30 days of files", ["It is very fast", "I'm not sure", "It uses many formulas"],
      "Numbers and a method make the claim believable."),
    Q("easy", "What should a short project video show?", "The problem, the steps, the final report and one refresh with new data",
      ["Only a title slide", "Your desktop wallpaper", "Music with no explanation"], "Two minutes is enough if every second shows the work."),
    Q("hard", "During a demo, your dashboard total doesn't match the raw data total. What do you say?",
      "Explain how you'd check it (filters, duplicates, refresh), find the cause and fix it", ["Say the raw data is wrong without checking", "Hide the total", "End the demo"],
      "Calm, step-by-step checking is exactly what MIS work needs."),
])

TASKS = {
    "s1": ["Do a 10-minute typing test every day for a week and log your words per minute and accuracy; aim for 30+ words per minute at 95%+ accuracy.",
           "Build a monthly household expense sheet in rupees with SUM, AVERAGE and MAX, an absolute GST cell, frozen headers and a one-page print setup."],
    "s2": ["Make a 50-row employee sheet and fetch department and salary from a master list with VLOOKUP, then INDEX-MATCH, both wrapped in IFNA.",
           "Build a sales summary with SUMIFS and COUNTIFS by region and month, plus an IF column that flags rows below target."],
    "s3": ["Take a messy 300-row customer file (mixed case, extra spaces, duplicates, text numbers, mixed dates), clean it and keep a log of every fix.",
           "Build an order entry sheet with drop-downs for product and city, date validation for this financial year and locked formula cells."],
    "s4": ["Build a pivot dashboard from 5,000 sales rows: monthly trend line, top 10 products bar, a region slicer and KPI cards for sales, orders and average order value.",
           "Show your dashboard to a friend, note what confused them in the first 30 seconds, and fix it."],
    "s5": ["Build a Google Form for daily sales from 3 branches, link it to a Sheet, and make a summary tab with QUERY and a chart.",
           "Share the summary as Viewer, protect the formula columns, and restore an older version from Version history to see how it works."],
    "s6": ["Record a macro that formats a raw daily report (fonts, widths, number formats, totals row), then add a comment to each VBA line saying what it does.",
           "Put 12 monthly CSV files in a folder and use Power Query to combine, clean and load them into one pivot report that updates with Refresh."],
    "s7": ["Load a sales CSV into SQLite (with DB Browser) or MySQL, write 10 queries for daily MIS questions and paste the results into Excel.",
           "Build a one-page Power BI report from the same data with 3 measures, a slicer and a relationship to a product table, and export it to PDF."],
    "s8": ["Create a monthly MIS pack for a made-up distributor: sales vs target, top customers, collections ageing and stock below reorder level, with a 5-line summary email.",
           "Write a report checklist (source date, row count, totals match, filters off, no broken formulas) and use it on three of your own reports."],
}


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


def fmt(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def verify():
    bad = 0
    excel = []
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            qid = f"{key}-{i + 1}"
            if not x["chk"]:
                continue
            kind = x["chk"][0]
            if kind == "excel":
                excel.append((qid, x))
                continue
            if kind == "sql":
                db = sqlite3.connect(":memory:")
                db.executescript(x["chk"][1])
                rows = db.execute(x["chk"][2]).fetchall()
                got = "; ".join(" ".join(fmt(c) for c in r) for r in rows) if len(rows) > 1 else ", ".join(fmt(c) for c in rows[0])
            else:
                got = eval(x["chk"][1])  # noqa: S307 - our own constant expressions
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {got!r} want {x['correct']!r}")
    if excel:
        import openpyxl
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for qid, x in excel:
                wb = openpyxl.Workbook()
                ws = wb.active
                for cell, val in x["chk"][1].items():
                    if isinstance(val, str) and val.startswith("'"):
                        ws[cell] = val[1:]
                        ws[cell].data_type = "s"
                    else:
                        ws[cell] = val
                ws["H1"] = x["chk"][2]
                p = Path(tmp) / f"{qid}.xlsx"
                wb.save(p)
                files.append(str(p))
            subprocess.run(["soffice", "--headless", "--convert-to", "csv", "--outdir", tmp, *files], capture_output=True, timeout=300)
            for qid, x in excel:
                row = next(csv.reader(open(Path(tmp) / f"{qid}.csv")))
                got = row[7]
                ok = got == x["correct"]
                bad += not ok
                print(f"{'OK ' if ok else 'BAD'} {qid} (excel): got {got!r} want {x['correct']!r}")
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
