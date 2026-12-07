"""Data interpretation, tables: 40 easy, 40 medium, 20 hard.

Twenty tables, five questions on each (two easy, two medium, one hard). Every question repeats its table in
"data", and every check reads the numbers from that table with col() / row() / labels, so the answer is worked
out from the data itself. Each question is written with the right answer first; build with --balance.
"""

from fractions import Fraction as F

QUESTIONS = []
_GROUP = []
_SECONDS = {"easy": 60, "medium": 90, "hard": 150}


def T(caption, columns, rows):
    return {"table": {"caption": caption, "columns": columns, "rows": rows}}


def Q(level, data, text, options, check, hints, solution, shortcut, distractors, m=1, s=None, values=None):
    lv = {"e": "easy", "m": "medium", "h": "hard"}[level]
    q = {
        "level": lv,
        "data": data,
        "text": text,
        "options": options,
        "answer": 0,
        "check": check,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": m, "text": distractors[m]},
        "distractors": distractors,
        "seconds": s or _SECONDS[lv],
    }
    if values:
        q["values"] = values
    QUESTIONS.append(q)
    _GROUP.append(id(data))


# ---------------------------------------------------------------- 1. two-wheeler sales

D = T("Two-wheeler sales of a dealer network (thousand units)",
      ["State", "2022", "2023", "2024"],
      [["Maharashtra", 240, 270, 300],
       ["Tamil Nadu", 200, 230, 250],
       ["Karnataka", 160, 180, 216],
       ["Gujarat", 120, 150, 168],
       ["Uttar Pradesh", 280, 300, 330]])

Q("e", D, "How many two-wheelers (in thousand units) did the network sell in Karnataka over the three years put together?",
  ["556", "438", "396", "648"], "sum(row('Karnataka'))",
  ["Use only the Karnataka row.", "Add 160, 180 and 216.", "160 + 180 = 340; add 216."],
  "Karnataka: 160 + 180 + 216 = 556 thousand units.",
  "Add the round parts first: 160 + 180 + 200 = 540, then the extra 16 gives 556.",
  {1: "Added the Gujarat row (120 + 150 + 168) instead of Karnataka.",
   2: "Added only 2023 and 2024 and left out 2022.",
   3: "Multiplied the 2024 figure by 3 as if every year matched 2024."})

Q("e", D, "What were the combined sales of all five states in 2024 (thousand units)?",
  ["1,264", "1,130", "934", "1,000"], "sum(col('2024'))",
  ["Use the 2024 column only.", "300 + 250 + 216 + 168 + 330.", "300 + 250 + 330 = 880; 216 + 168 = 384."],
  "2024 total = 300 + 250 + 216 + 168 + 330 = 1,264 thousand units.",
  "Pair the easy ones: 300 + 330 + 250 = 880, and 216 + 168 = 384; 880 + 384 = 1,264.",
  {1: "This is the 2023 total, read from the wrong column.",
   2: "Left Uttar Pradesh (330) out of the sum.",
   3: "This is the 2022 total, read from the wrong column."})

Q("m", D, "By what percent did the five states' total sales rise from 2022 to 2023?",
  ["13%", "11.5%", "130%", "26.4%"], "(sum(col('2023')) - sum(col('2022'))) / sum(col('2022')) * 100",
  ["Find the two column totals first.", "2022 total = 1,000 and 2023 total = 1,130.", "The rise is 130 on a base of 1,000."],
  "2022 total = 240 + 200 + 160 + 120 + 280 = 1,000.\n2023 total = 270 + 230 + 180 + 150 + 300 = 1,130.\n"
  "Rise = 130, so percent rise = 130 / 1,000 x 100 = 13%.",
  "Add the five rises instead (30 + 30 + 20 + 30 + 20 = 130) and compare with 1,000.",
  {1: "Divided the rise by the 2023 total (130 / 1,130) instead of the 2022 total.",
   2: "Wrote the rise of 130 thousand as a percentage without dividing by the base.",
   3: "Compared 2024 with 2022 instead of 2023 with 2022."})

Q("m", D, "Gujarat's 2024 sales are what percent of Maharashtra's 2024 sales?",
  ["56%", "44%", "178.6%", "50%"], "row('Gujarat')[2] / row('Maharashtra')[2] * 100",
  ["Gujarat is the part, Maharashtra the base.", "168 / 300.", "168 / 300 = 0.56."],
  "Gujarat 2024 = 168, Maharashtra 2024 = 300.\n168 / 300 x 100 = 56%.",
  "Out of 300, each 3 units is 1%: 168 / 3 = 56%.",
  {1: "Found how much less Gujarat sold (132 / 300) instead of Gujarat's share.",
   2: "Turned the ratio upside down (300 / 168).",
   3: "Used the 2022 figures (120 / 240) instead of 2024."})

Q("h", D, "Which state had the highest percentage growth in sales from 2022 to 2024?",
  ["Gujarat", "Maharashtra", "Karnataka", "Uttar Pradesh"],
  "max(labels, key=lambda s: row(s)[2] / row(s)[0])",
  ["Growth % = (2024 - 2022) / 2022 x 100 for each state.", "Compare 2024 / 2022 for each state.",
   "Gujarat: 168 / 120 = 1.4; Karnataka: 216 / 160 = 1.35."],
  "Growth from 2022 to 2024:\nMaharashtra 60 / 240 = 25%\nTamil Nadu 50 / 200 = 25%\nKarnataka 56 / 160 = 35%\n"
  "Gujarat 48 / 120 = 40%\nUttar Pradesh 50 / 280 = 17.9%\nGujarat grew the fastest.",
  "A small base grows fast: Gujarat added 48 on 120, which is 2/5, more than any other state's share.",
  {1: "Maharashtra had the largest rise in units (60), not the largest rise in percent.",
   2: "Karnataka had the largest rise from 2023 to 2024 only; over 2022 to 2024 Gujarat is ahead.",
   3: "Uttar Pradesh has the highest sales, which is not the same as the fastest growth."})

# ---------------------------------------------------------------- 2. UPI transactions

D = T("UPI transactions handled by a bank's app (lakh), January to June",
      ["Month", "Person to person", "Person to merchant"],
      [["Jan", 120, 80], ["Feb", 125, 95], ["Mar", 140, 100], ["Apr", 150, 120], ["May", 160, 140], ["Jun", 175, 150]])

Q("e", D, "How many person-to-merchant payments (lakh) went through the app from January to June?",
  ["685", "870", "1,555", "535"], "sum(col('Person to merchant'))",
  ["Use the person-to-merchant column.", "80 + 95 + 100 + 120 + 140 + 150.", "80 + 95 + 100 = 275 and 120 + 140 + 150 = 410."],
  "80 + 95 + 100 + 120 + 140 + 150 = 685 lakh.",
  "Split into halves: 275 for January to March and 410 for April to June; together 685.",
  {1: "Added the person-to-person column instead.",
   2: "Added both columns together.",
   3: "Stopped at May and left out June's 150."})

Q("e", D, "In which month was the gap between person-to-person and person-to-merchant payments the smallest?",
  ["May", "Jun", "Feb", "Apr"],
  "min(labels, key=lambda mo: row(mo)[0] - row(mo)[1])",
  ["Subtract the two columns for each month.", "The gaps are 40, 30, 40, 30, 20 and 25.", "The smallest gap is 20."],
  "Gaps: Jan 40, Feb 30, Mar 40, Apr 30, May 20, Jun 25.\nThe smallest gap is in May.",
  "Look for the month where the two numbers are closest: 160 and 140 differ by only 20.",
  {1: "June has the second-smallest gap (25), not the smallest.",
   2: "Stopped at the first small gap (30 in February) without checking the later months.",
   3: "April's gap is 30, larger than May's 20."})

Q("m", D, "By what percent did the app's total UPI transactions grow from January to June?",
  ["62.5%", "38.46%", "125%", "87.5%"],
  "(sum(row('Jun')) - sum(row('Jan'))) / sum(row('Jan')) * 100",
  ["Add both columns for January and for June.", "January total 200, June total 325.", "Rise of 125 on a base of 200."],
  "January total = 120 + 80 = 200.\nJune total = 175 + 150 = 325.\nGrowth = 125 / 200 x 100 = 62.5%.",
  "125 / 200 = 5 / 8 = 62.5%.",
  {1: "Divided the rise by June's total (125 / 325) instead of January's.",
   2: "Wrote the rise of 125 lakh as if it were a percentage.",
   3: "Worked out the growth of person-to-merchant payments alone (80 to 150)."})

Q("m", D, "What was the average number of person-to-person payments per month (lakh) over the six months?",
  ["145", "174", "147.5", "150"], "sum(col('Person to person')) / 6",
  ["Add the six person-to-person figures.", "The total is 870.", "Divide 870 by 6."],
  "Total = 120 + 125 + 140 + 150 + 160 + 175 = 870.\nAverage = 870 / 6 = 145 lakh.",
  "Take 150 as a guess: the differences are -30, -25, -10, 0, +10, +25, which add to -30; 150 - 30 / 6 = 145.",
  {1: "Divided the total by 5 instead of 6 months.",
   2: "Took the middle of the first and last months, (120 + 175) / 2, which is not the average of all six.",
   3: "Picked April's value as if it were the middle month."})

Q("h", D, "In how many months (February to June) did person-to-merchant payments grow by a higher percentage over the "
  "previous month than person-to-person payments did?",
  ["3", "2", "4", "5"],
  "sum(1 for i in range(1, 6) if col('Person to merchant')[i] / col('Person to merchant')[i-1] > "
  "col('Person to person')[i] / col('Person to person')[i-1])",
  ["For each month, compare this month / last month for both columns.", "Feb: 95/80 against 125/120.",
   "Merchant growth wins in Feb (18.75% vs 4.2%), Apr (20% vs 7.1%) and May (16.7% vs 6.7%)."],
  "Growth over the previous month (person to person, person to merchant):\nFeb 4.2%, 18.75%\nMar 12%, 5.3%\n"
  "Apr 7.1%, 20%\nMay 6.7%, 16.7%\nJun 9.4%, 7.1%\nMerchant payments grew faster in Feb, Apr and May: 3 months.",
  "Compare ratios, not differences: 95/80 beats 125/120 at a glance, and so do 120/100 and 140/120.",
  {1: "Compared the rise in lakh instead of the percentage rise, which changes the result in some months.",
   2: "Counted March or June too; in those months person-to-person payments grew faster.",
   3: "Assumed the smaller column always grows faster in percent."})

# ---------------------------------------------------------------- 3. exam results

D = T("Final-year results of an engineering college",
      ["Branch", "Appeared", "Passed", "Distinction"],
      [["CSE", 240, 216, 60], ["ECE", 200, 170, 40], ["Mechanical", 160, 120, 24], ["Civil", 120, 96, 18], ["EEE", 80, 64, 20]])

Q("e", D, "What is the pass percentage of the ECE branch?",
  ["85%", "15%", "20%", "23.53%"], "row('ECE')[1] / row('ECE')[0] * 100",
  ["Pass % = passed / appeared x 100.", "ECE: 170 passed out of 200.", "170 / 200 = 0.85."],
  "ECE pass % = 170 / 200 x 100 = 85%.",
  "Out of 200, halve the number: 170 / 2 = 85%.",
  {1: "This is the share of ECE students who failed (30 out of 200).",
   2: "Worked out distinctions out of those who appeared (40 / 200).",
   3: "Worked out distinctions out of those who passed (40 / 170)."})

Q("e", D, "How many Mechanical students failed?",
  ["40", "120", "96", "24"], "row('Mechanical')[0] - row('Mechanical')[1]",
  ["Failed = appeared - passed.", "Mechanical: 160 appeared, 120 passed.", "160 - 120."],
  "Failed = 160 - 120 = 40.",
  "Appeared minus passed, nothing more.",
  {1: "Gave the number who passed.",
   2: "Took passed minus distinction (120 - 24), the students who passed without distinction.",
   3: "Gave the number of distinctions."})

Q("m", D, "What is the overall pass percentage of the college across all five branches?",
  ["83.25%", "82%", "16.75%", "85%"], "sum(col('Passed')) / sum(col('Appeared')) * 100",
  ["Add all who passed and all who appeared.", "Passed total 666, appeared total 800.", "666 / 800 x 100."],
  "Appeared = 240 + 200 + 160 + 120 + 80 = 800.\nPassed = 216 + 170 + 120 + 96 + 64 = 666.\n"
  "Overall pass % = 666 / 800 x 100 = 83.25%.",
  "666 / 8 = 83.25.",
  {1: "Averaged the five branch pass percentages (90, 85, 75, 80, 80); branches of different sizes cannot be averaged like that.",
   2: "This is the overall fail percentage.",
   3: "Took ECE's pass percentage, the middle branch, as the overall figure."})

Q("m", D, "In which branch is the share of distinction holders among the students who passed the highest?",
  ["EEE", "CSE", "ECE", "Civil"], "max(labels, key=lambda b: row(b)[2] / row(b)[1])",
  ["Work out distinction / passed for each branch.", "CSE 60/216, EEE 20/64.", "EEE: 31.25%; CSE: about 27.8%."],
  "Distinction / passed:\nCSE 60 / 216 = 27.8%\nECE 40 / 170 = 23.5%\nMechanical 24 / 120 = 20%\n"
  "Civil 18 / 96 = 18.75%\nEEE 20 / 64 = 31.25%\nEEE is highest.",
  "Compare with a quarter: only CSE and EEE are above it, and 20/64 is clearly above 60/216.",
  {1: "CSE has the most distinction holders in number, and ties with EEE out of those who appeared, but not out of those who passed.",
   2: "ECE is second in number of distinctions; its share of passers is lower.",
   3: "Civil's share (18 of 96) is the lowest but one, not the highest."})

Q("h", D, "The college wants an overall pass percentage of 85% next year with the same 800 students appearing. "
  "How many more students must pass than this year?",
  ["14", "24", "680", "120"], "F(85, 100) * sum(col('Appeared')) - sum(col('Passed'))",
  ["Find how many passed this year in all.", "85% of 800 = 680.", "Compare 680 with this year's 666."],
  "This year passed = 666 out of 800.\nTarget = 85% of 800 = 680.\nExtra passes needed = 680 - 666 = 14.",
  "Each 1% of 800 is 8 students: 85% - 83.25% = 1.75%, and 1.75 x 8 = 14.",
  {1: "Used the simple average of the branch pass rates (82%), so needed 3% more of 800.",
   2: "Gave the target number of passes, not the extra number needed.",
   3: "Gave the number allowed to fail (15% of 800)."})

# ---------------------------------------------------------------- 4. crop output

D = T("Crop output of five states (lakh tonnes)",
      ["State", "Rice", "Wheat", "Pulses"],
      [["Punjab", 120, 180, 5], ["Uttar Pradesh", 150, 300, 25], ["West Bengal", 160, 30, 10],
       ["Madhya Pradesh", 40, 210, 50], ["Bihar", 70, 60, 10]])

Q("e", D, "How much wheat did Madhya Pradesh and Bihar produce together (lakh tonnes)?",
  ["270", "110", "300", "60"], "row('Madhya Pradesh')[1] + row('Bihar')[1]",
  ["Read the wheat column only.", "Madhya Pradesh 210, Bihar 60.", "210 + 60."],
  "Wheat: Madhya Pradesh 210 + Bihar 60 = 270 lakh tonnes.",
  "Two cells, one sum.",
  {1: "Added their rice figures (40 + 70) instead of wheat.",
   2: "Gave Madhya Pradesh's total output of all three crops.",
   3: "Added their pulses (50 + 10)."})

Q("e", D, "For which state is the wheat output exactly double its rice output?",
  ["Uttar Pradesh", "Madhya Pradesh", "Punjab", "Bihar"],
  "next(s for s in labels if row(s)[1] == 2 * row(s)[0])",
  ["Compare the wheat and rice figures in each row.", "Is wheat = 2 x rice anywhere?", "Look at 150 and 300."],
  "Uttar Pradesh: rice 150, wheat 300 = 2 x 150.\nPunjab 180 vs 120 is 1.5 times; Madhya Pradesh 210 vs 40 is over 5 times; Bihar grows less wheat than rice.",
  "Double 150 is 300: only one row has that pattern.",
  {1: "Madhya Pradesh grows far more than double: 210 is over five times 40.",
   2: "Punjab's wheat is only 1.5 times its rice.",
   3: "Bihar's wheat (60) is less than its rice (70)."})

Q("m", D, "What percent of the five states' pulses output comes from Uttar Pradesh and Bihar together?",
  ["35%", "25%", "65%", "17.5%"], "(row('Uttar Pradesh')[2] + row('Bihar')[2]) / sum(col('Pulses')) * 100",
  ["Find the total pulses first.", "Total pulses = 5 + 25 + 10 + 50 + 10 = 100.", "Uttar Pradesh + Bihar = 35."],
  "Total pulses = 100 lakh tonnes.\nUttar Pradesh + Bihar = 25 + 10 = 35.\nShare = 35 / 100 x 100 = 35%.",
  "The total is exactly 100, so the figures are already percentages.",
  {1: "Took Uttar Pradesh alone and forgot Bihar.",
   2: "Gave the share of the other three states.",
   3: "Averaged the two shares (25% and 10%) instead of adding them."})

Q("m", D, "Punjab's wheat output is what percent less than Uttar Pradesh's wheat output?",
  ["40%", "60%", "66.67%", "120%"], "(row('Uttar Pradesh')[1] - row('Punjab')[1]) / row('Uttar Pradesh')[1] * 100",
  ["'Less than Uttar Pradesh' means Uttar Pradesh is the base.", "The gap is 300 - 180 = 120.", "120 / 300."],
  "Gap = 300 - 180 = 120.\nPercent less = 120 / 300 x 100 = 40%.",
  "180 is 3/5 of 300, so it is 2/5 = 40% less.",
  {1: "Gave Punjab's wheat as a percent of Uttar Pradesh's (180 / 300), not how much less.",
   2: "Divided the gap by Punjab's figure (120 / 180), which tells how much more Uttar Pradesh grows.",
   3: "Wrote the gap of 120 lakh tonnes as a percentage."})

Q("h", D, "Other states staying the same, how much must Bihar's wheat output rise (lakh tonnes) for Bihar to produce "
  "25% of the five states' wheat?",
  ["180", "135", "195", "240"],
  "(lambda others: F(1, 3) * others - row('Bihar')[1])(sum(col('Wheat')) - row('Bihar')[1])",
  ["When Bihar's wheat grows, the total grows too.", "Other four states make 720. If Bihar makes x, x = 25% of (720 + x).",
   "So x = 720 / 3 = 240."],
  "Wheat of the other four states = 180 + 300 + 30 + 210 = 720.\nIf Bihar makes x: x = 0.25 (720 + x), so 0.75x = 180 and x = 240.\n"
  "Rise needed = 240 - 60 = 180 lakh tonnes.",
  "If Bihar is 1/4 of the total, it is 1/3 of the rest: 720 / 3 = 240, so add 180.",
  {1: "Took 25% of today's total (780), giving 195, and subtracted 60, forgetting the total grows with Bihar.",
   2: "Took 25% of today's total (195) as the rise.",
   3: "Gave Bihar's new output (240), not the rise needed."})

# ---------------------------------------------------------------- 5. railway passengers

D = T("Passengers handled per day at five major stations (thousand)",
      ["Station", "Weekday", "Weekend day"],
      [["Howrah", 400, 340], ["Chennai Central", 320, 280], ["Mumbai CSMT", 600, 420], ["New Delhi", 450, 400],
       ["Secunderabad", 230, 185]])

Q("e", D, "How many more passengers (thousand) pass through Mumbai CSMT on a weekday than on a weekend day?",
  ["180", "1,020", "60", "50"], "row('Mumbai CSMT')[0] - row('Mumbai CSMT')[1]",
  ["Use the Mumbai CSMT row.", "Weekday 600, weekend day 420.", "600 - 420."],
  "600 - 420 = 180 thousand more on a weekday.",
  "One subtraction in one row.",
  {1: "Added the two figures instead of subtracting.",
   2: "Read Howrah's row (400 - 340).",
   3: "Read New Delhi's row (450 - 400)."})

Q("e", D, "Which station has the smallest fall in passengers (in thousand) from a weekday to a weekend day?",
  ["Chennai Central", "New Delhi", "Secunderabad", "Howrah"],
  "min(labels, key=lambda s: row(s)[0] - row(s)[1])",
  ["Subtract weekend from weekday for each station.", "Falls: 60, 40, 180, 50, 45.", "The smallest is 40."],
  "Falls: Howrah 60, Chennai Central 40, Mumbai CSMT 180, New Delhi 50, Secunderabad 45.\nChennai Central has the smallest fall.",
  "Scan for the closest pair of numbers: 320 and 280.",
  {1: "New Delhi has the smallest fall in percent (about 11%), but the question asks for the fall in number.",
   2: "Secunderabad has the fewest passengers, but its fall (45) is bigger than Chennai Central's (40).",
   3: "Howrah's fall is 60, larger than three others."})

Q("m", D, "By what percent does the total passenger count of the five stations fall from a weekday to a weekend day?",
  ["18.75%", "23.08%", "81.25%", "17.64%"], "(sum(col('Weekday')) - sum(col('Weekend day'))) / sum(col('Weekday')) * 100",
  ["Add each column.", "Weekday total 2,000; weekend total 1,625.", "Fall of 375 on 2,000."],
  "Weekday total = 400 + 320 + 600 + 450 + 230 = 2,000.\nWeekend total = 340 + 280 + 420 + 400 + 185 = 1,625.\n"
  "Fall = 375, so 375 / 2,000 x 100 = 18.75%.",
  "Out of 2,000, divide the fall by 20: 375 / 20 = 18.75.",
  {1: "Divided the fall by the weekend total (375 / 1,625).",
   2: "Gave the weekend total as a percent of the weekday total, not the fall.",
   3: "Averaged the five stations' percentage falls, ignoring that the stations differ in size."})

Q("m", D, "Mumbai CSMT's weekday passengers make up what percent of the five stations' weekday total?",
  ["30%", "25.85%", "42.86%", "20%"], "row('Mumbai CSMT')[0] / sum(col('Weekday')) * 100",
  ["Find the weekday total.", "It is 2,000.", "600 / 2,000."],
  "Weekday total = 2,000.\nMumbai CSMT share = 600 / 2,000 x 100 = 30%.",
  "600 out of 2,000 is 6 out of 20, which is 30%.",
  {1: "Used the weekend figures (420 / 1,625).",
   2: "Compared Mumbai CSMT with the other four stations (600 / 1,400) instead of the total.",
   3: "Assumed each of five stations has an equal fifth."})

Q("h", D, "In a week of five weekdays and two weekend days, what percent of Mumbai CSMT's weekly passengers travel on "
  "the weekend days?",
  ["21.875%", "41.18%", "28.57%", "14%"],
  "2 * row('Mumbai CSMT')[1] / (5 * row('Mumbai CSMT')[0] + 2 * row('Mumbai CSMT')[1]) * 100",
  ["Weekly weekday passengers = 5 x 600.", "Weekly weekend passengers = 2 x 420.", "840 out of 3,000 + 840 = 3,840."],
  "Weekdays: 5 x 600 = 3,000 thousand.\nWeekend: 2 x 420 = 840 thousand.\nWeek total = 3,840.\n"
  "Weekend share = 840 / 3,840 x 100 = 21.875%.",
  "840 / 3,840 = 7 / 32 = 21.875%.",
  {1: "Compared one weekend day with one weekday (420 / 1,020) without counting the days in a week.",
   2: "Took 2 days out of 7 as the share, ignoring that weekend days are quieter.",
   3: "Divided weekend passengers by weekday passengers only (840 / 3,000)."})

# ---------------------------------------------------------------- 6. IPL batting

D = T("Batting in a T20 league season",
      ["Batter", "Innings", "Not outs", "Runs", "Balls faced"],
      [["Arjun", 14, 2, 480, 320], ["Kabir", 13, 3, 410, 328], ["Rohan", 12, 0, 360, 250], ["Vikram", 12, 1, 330, 275],
       ["Sameer", 10, 2, 250, 200]])

Q("e", D, "What is Kabir's strike rate (runs per 100 balls faced)?",
  ["125", "80", "41", "31.54"], "row('Kabir')[2] / row('Kabir')[3] * 100",
  ["Strike rate = runs / balls x 100.", "Kabir: 410 runs off 328 balls.", "410 / 328 = 1.25."],
  "Strike rate = 410 / 328 x 100 = 125.",
  "328 x 1.25 = 410, so the strike rate is 125.",
  {1: "Divided balls by runs (328 / 410), the wrong way round.",
   2: "Gave his batting average (410 / 10 dismissals), not the strike rate.",
   3: "Divided runs by innings (410 / 13)."})

Q("e", D, "How many runs did the five batters score altogether?",
  ["1,830", "1,373", "1,580", "366"], "sum(col('Runs'))",
  ["Add the Runs column.", "480 + 410 + 360 + 330 + 250.", "480 + 410 = 890; 360 + 330 + 250 = 940."],
  "480 + 410 + 360 + 330 + 250 = 1,830 runs.",
  "890 + 940 = 1,830.",
  {1: "Added the Balls faced column.",
   2: "Left Sameer's 250 out.",
   3: "Gave the average per batter (1,830 / 5)."})

Q("m", D, "What is Sameer's batting average (runs per dismissal)?",
  ["31.25", "25", "125", "20.83"], "row('Sameer')[2] / (row('Sameer')[0] - row('Sameer')[1])",
  ["Dismissals = innings - not outs.", "Sameer: 10 - 2 = 8 dismissals.", "250 / 8."],
  "Dismissals = 10 - 2 = 8.\nAverage = 250 / 8 = 31.25.",
  "Not outs do not count as dismissals: divide by 8, not 10.",
  {1: "Divided by all 10 innings, counting not-out innings as dismissals.",
   2: "Gave his strike rate (250 / 200 x 100).",
   3: "Added the not outs to the innings (12) instead of subtracting them."})

Q("m", D, "Which batter has the highest batting average (runs per dismissal)?",
  ["Kabir", "Arjun", "Sameer", "Rohan"], "max(labels, key=lambda b: row(b)[2] / (row(b)[0] - row(b)[1]))",
  ["Dismissals = innings - not outs for each batter.", "Arjun 480 / 12, Kabir 410 / 10.", "Kabir 41 against Arjun 40."],
  "Averages: Arjun 480 / 12 = 40, Kabir 410 / 10 = 41, Rohan 360 / 12 = 30, Vikram 330 / 11 = 30, Sameer 250 / 8 = 31.25.\nKabir is highest.",
  "Only Arjun and Kabir come near 40; 410 / 10 beats 480 / 12.",
  {1: "Divided by innings and ignored not outs (Arjun 34.3 vs Kabir 31.5), or picked the top run scorer.",
   2: "Sameer has two not outs too, but his average is only 31.25.",
   3: "Rohan was never not out, which keeps his average down at 30."})

Q("h", D, "Rohan wants his batting average to be 33 after his next innings, in which he will be dismissed. "
  "How many runs must he score in that innings?",
  ["69", "36", "429", "33"], "33 * (row('Rohan')[0] - row('Rohan')[1] + 1) - row('Rohan')[2]",
  ["After the next innings he will have 13 dismissals.", "He needs 33 x 13 runs in all.", "33 x 13 = 429; he has 360."],
  "Dismissals now = 12 - 0 = 12, runs = 360 (average 30).\nAfter one more dismissal: 13 dismissals, so he needs 33 x 13 = 429 runs.\n"
  "Runs needed = 429 - 360 = 69.",
  "He needs 33 for the new innings plus 3 extra for each of the 12 old ones: 33 + 36 = 69.",
  {1: "Counted only the extra 3 runs for each old dismissal and forgot the new innings itself.",
   2: "Gave the total runs needed, not the runs in the next innings.",
   3: "Thought scoring the target average once is enough."})

# ---------------------------------------------------------------- 7. company revenue

D = T("Revenue and expenses of a Pune software firm (₹ crore)",
      ["Year", "Revenue", "Expenses"],
      [["2020", 400, 340], ["2021", 450, 378], ["2022", 520, 430], ["2023", 600, 480], ["2024", 640, 520]])

Q("e", D, "What was the firm's profit (revenue minus expenses) in 2022, in ₹ crore?",
  ["90", "950", "60", "520"], "row('2022')[0] - row('2022')[1]",
  ["Profit = revenue - expenses.", "2022: 520 and 430.", "520 - 430."],
  "Profit in 2022 = 520 - 430 = ₹90 crore.",
  "One subtraction in the 2022 row.",
  {1: "Added revenue and expenses.",
   2: "Read the 2020 row (400 - 340).",
   3: "Gave the revenue, not the profit."})

Q("e", D, "In which year did revenue rise by the largest amount over the year before?",
  ["2023", "2024", "2022", "2021"],
  "max(labels[1:], key=lambda y: row(y)[0] - row(str(int(y) - 1))[0])",
  ["Subtract each year's revenue from the next.", "Rises: 50, 70, 80, 40.", "The largest rise is 80."],
  "Rises in revenue: 2021: 50, 2022: 70, 2023: 80, 2024: 40.\nThe largest rise came in 2023.",
  "Look at the jumps, not the levels: 520 to 600 is the biggest step.",
  {1: "2024 has the highest revenue, but its rise (40) is the smallest.",
   2: "2022 has the largest rise in percent (about 15.6%), not in crore.",
   3: "2021's rise is only 50."})

Q("m", D, "What was the firm's profit margin (profit as a percent of revenue) in 2023?",
  ["20%", "25%", "80%", "16%"], "(row('2023')[0] - row('2023')[1]) / row('2023')[0] * 100",
  ["Profit in 2023 = 600 - 480.", "Profit = 120.", "120 / 600."],
  "Profit = 600 - 480 = 120.\nMargin = 120 / 600 x 100 = 20%.",
  "Expenses are 480/600 = 80% of revenue, so the margin is 20%.",
  {1: "Divided profit by expenses (120 / 480).",
   2: "Gave expenses as a percent of revenue.",
   3: "Read the 2021 margin (72 / 450)."})

Q("m", D, "What was the firm's average yearly profit over the five years, in ₹ crore?",
  ["92.4", "115.5", "90", "120"], "sum(r - e for r, e in zip(col('Revenue'), col('Expenses'))) / 5",
  ["Find each year's profit first.", "Profits: 60, 72, 90, 120, 120.", "Total 462; divide by 5."],
  "Profits: 60, 72, 90, 120, 120.\nTotal = 462.\nAverage = 462 / 5 = 92.4 crore.",
  "Total revenue 2,610 minus total expenses 2,148 gives 462 at once.",
  {1: "Divided the total profit by 4 instead of 5 years.",
   2: "Took the middle year's profit (2022) as the average.",
   3: "Picked the profit that appears twice."})

Q("h", D, "In the year when profit grew fastest in percent terms, by what percent did it grow?",
  ["33 1/3%", "25%", "30%", "100%"],
  "max((col('Revenue')[i] - col('Expenses')[i]) / (col('Revenue')[i-1] - col('Expenses')[i-1]) for i in range(1, 5)) * 100 - 100",
  ["Profits: 60, 72, 90, 120, 120.", "Growth: 72/60, 90/72, 120/90, 120/120.", "120 / 90 = 4/3."],
  "Profits: 2020: 60, 2021: 72, 2022: 90, 2023: 120, 2024: 120.\nGrowth: 2021: 20%, 2022: 25%, 2023: 33 1/3%, 2024: 0%.\n"
  "The fastest growth is 33 1/3%, in 2023.",
  "The biggest jump in profit (30) comes on a base of 90: 30/90 = 1/3.",
  {1: "Took 2022's growth (18 on 72), which is smaller than 2023's.",
   2: "Wrote the rise of ₹30 crore as if it were 30%.",
   3: "Compared 2023 with 2020 (60 to 120) instead of with the year before."})

# ---------------------------------------------------------------- 8. phone shop

D = T("Phones sold by a Hyderabad mobile shop, by brand (units)",
      ["Brand", "Q1", "Q2", "Q3", "Q4"],
      [["Lumo", 400, 450, 500, 650], ["Zest", 350, 330, 380, 440], ["Orbit", 200, 250, 260, 290], ["Pixa", 100, 110, 140, 150]])

Q("e", D, "How many phones of all four brands did the shop sell in Q3?",
  ["1,280", "1,140", "1,530", "500"], "sum(col('Q3'))",
  ["Use the Q3 column.", "500 + 380 + 260 + 140.", "500 + 380 = 880; 260 + 140 = 400."],
  "Q3: 500 + 380 + 260 + 140 = 1,280 phones.",
  "880 + 400 = 1,280.",
  {1: "Added the Q2 column.",
   2: "Added the Q4 column.",
   3: "Gave only Lumo's Q3 sales."})

Q("e", D, "Which brand's sales fell from one quarter to the next at least once?",
  ["Zest", "Orbit", "Pixa", "Lumo"], "next(b for b in labels if any(x > y for x, y in zip(row(b), row(b)[1:])))",
  ["Read each row from left to right.", "Look for a number smaller than the one before it.", "350 then 330."],
  "Zest went from 350 in Q1 to 330 in Q2, a fall. Every other brand rose each quarter.",
  "Scan each row for a step down; only one row has one.",
  {1: "Orbit's Q3 rise was small (250 to 260), but it is still a rise.",
   2: "Pixa sold the fewest phones, but its sales rose every quarter.",
   3: "Lumo rose every quarter."})

Q("m", D, "What percent of the shop's yearly phone sales came from Orbit?",
  ["20%", "25%", "50%", "66.67%"], "sum(row('Orbit')) / sum(sum(row(b)) for b in labels) * 100",
  ["Find Orbit's yearly total and the shop's yearly total.", "Orbit: 1,000. Shop: 5,000.", "1,000 / 5,000."],
  "Orbit = 200 + 250 + 260 + 290 = 1,000.\nShop = 2,000 + 1,500 + 1,000 + 500 = 5,000.\nShare = 1,000 / 5,000 x 100 = 20%.",
  "Brand totals are 2,000 : 1,500 : 1,000 : 500, so Orbit is 2 parts out of 10.",
  {1: "Assumed four brands share equally.",
   2: "Compared Orbit with Lumo (1,000 / 2,000) instead of with the total.",
   3: "Compared Orbit with Zest (1,000 / 1,500)."})

Q("m", D, "By what percent did Lumo's sales grow from Q1 to Q4?",
  ["62.5%", "38.46%", "30%", "162.5%"], "(row('Lumo')[3] - row('Lumo')[0]) / row('Lumo')[0] * 100",
  ["Q1 is the base.", "Rise = 650 - 400 = 250.", "250 / 400."],
  "Rise = 650 - 400 = 250.\nGrowth = 250 / 400 x 100 = 62.5%.",
  "250 / 400 = 5 / 8 = 62.5%.",
  {1: "Divided the rise by Q4's figure (250 / 650).",
   2: "Worked out only the Q3 to Q4 growth (150 / 500).",
   3: "Gave Q4 as a percent of Q1, not the growth."})

Q("h", D, "In Q4 the shop earns ₹1,200 on each Lumo, ₹1,000 on each Zest, ₹1,500 on each Orbit and ₹2,000 on each "
  "Pixa phone. What is its total Q4 profit?",
  ["₹19,55,000", "₹21,80,250", "₹16,50,000", "₹20,25,000"],
  "sum(p * u for p, u in zip([1200, 1000, 1500, 2000], col('Q4')))",
  ["Multiply each brand's Q4 units by its profit per phone.", "Lumo 650 x 1,200; Zest 440 x 1,000.",
   "7,80,000 + 4,40,000 + 4,35,000 + 3,00,000."],
  "Lumo 650 x 1,200 = 7,80,000\nZest 440 x 1,000 = 4,40,000\nOrbit 290 x 1,500 = 4,35,000\nPixa 150 x 2,000 = 3,00,000\n"
  "Total = ₹19,55,000.",
  "Work in thousands: 780 + 440 + 435 + 300 = 1,955 thousand.",
  {1: "Used the average profit per phone (₹1,425) on all 1,530 phones; the brands sell in different numbers.",
   2: "Used the Q3 column instead of Q4.",
   3: "Swapped the Orbit and Pixa profit figures."})

# ---------------------------------------------------------------- 9. hospital OPD

D = T("Patients at a district hospital's outpatient department in one week",
      ["Department", "Men", "Women", "Children"],
      [["General Medicine", 320, 280, 100], ["Orthopaedics", 140, 120, 40], ["ENT", 120, 110, 70], ["Eye", 160, 180, 60],
       ["Dental", 130, 140, 30]])

Q("e", D, "How many children were seen at the outpatient department during the week?",
  ["300", "2,000", "270", "240"], "sum(col('Children'))",
  ["Add the Children column.", "100 + 40 + 70 + 60 + 30.", "It comes to 300."],
  "Children = 100 + 40 + 70 + 60 + 30 = 300.",
  "100 + 40 + 60 = 200, and 70 + 30 = 100.",
  {1: "Gave all the patients of the week.",
   2: "Left the Dental children (30) out.",
   3: "Left out the Eye department's 60 children."})

Q("e", D, "In how many departments did women patients outnumber men patients?",
  ["2", "1", "3", "0"], "sum(1 for d in labels if row(d)[1] > row(d)[0])",
  ["Compare Men and Women in each row.", "Eye: 180 women, 160 men.", "Dental: 140 women, 130 men."],
  "Women outnumber men in Eye (180 > 160) and Dental (140 > 130): 2 departments.",
  "Scan for rows where the middle number beats the first.",
  {1: "Spotted Eye but missed Dental.",
   2: "Also counted ENT, where men (120) outnumber women (110).",
   3: "Looked only at the totals, where men are ahead."})

Q("m", D, "What percent of all the week's patients went to General Medicine?",
  ["35%", "20%", "53.85%", "43.5%"], "sum(row('General Medicine')) / sum(sum(row(d)) for d in labels) * 100",
  ["Find the General Medicine total and the grand total.", "General Medicine = 700; grand total = 2,000.", "700 / 2,000."],
  "General Medicine = 320 + 280 + 100 = 700.\nGrand total = 700 + 300 + 300 + 400 + 300 = 2,000.\nShare = 700 / 2,000 x 100 = 35%.",
  "Out of 2,000, divide by 20: 700 / 20 = 35.",
  {1: "Assumed each of the five departments has an equal share.",
   2: "Compared General Medicine with the other departments (700 / 1,300) instead of the total.",
   3: "Gave men's share of all patients (870 / 2,000)."})

Q("m", D, "What is the ratio of men to women among the Orthopaedics and ENT patients taken together?",
  ["26:23", "23:26", "7:6", "12:11"], "(row('Orthopaedics')[0] + row('ENT')[0], row('Orthopaedics')[1] + row('ENT')[1])",
  ["Add men in both departments, then women.", "Men 140 + 120 = 260; women 120 + 110 = 230.", "260 : 230."],
  "Men = 140 + 120 = 260; women = 120 + 110 = 230.\nRatio = 260 : 230 = 26 : 23.",
  "Divide both by 10.",
  {1: "Wrote women to men instead of men to women.",
   2: "Used Orthopaedics alone (140 : 120).",
   3: "Used ENT alone (120 : 110)."})

Q("h", D, "Next week men patients rise by 10% in every department, women by 5%, and children stay the same. "
  "By what percent does the total number of patients rise?",
  ["6.425%", "7.5%", "15%", "4.35%"],
  "(F(10, 100) * sum(col('Men')) + F(5, 100) * sum(col('Women'))) / (sum(col('Men')) + sum(col('Women')) + sum(col('Children'))) * 100",
  ["Find the total men, women and children.", "Men 870, women 830, children 300, total 2,000.", "Extra = 87 + 41.5."],
  "Men = 870, women = 830, children = 300; total = 2,000.\nExtra men = 10% of 870 = 87; extra women = 5% of 830 = 41.5.\n"
  "Rise = 128.5 / 2,000 x 100 = 6.425%.",
  "Weight the rises: (870 x 10 + 830 x 5) / 2,000 = 12,850 / 2,000 = 6.425.",
  {1: "Averaged 10% and 5%, ignoring the group sizes and the children who do not rise.",
   2: "Added the two percentages.",
   3: "Counted only the extra men (87 / 2,000)."})

# ---------------------------------------------------------------- 10. district literacy

D = T("Population and literacy in five Maharashtra districts",
      ["District", "Population (lakh)", "Literacy rate (%)"],
      [["Pune", 90, 86], ["Nagpur", 45, 88], ["Nashik", 60, 80], ["Solapur", 40, 75], ["Kolhapur", 65, 84]])

Q("e", D, "How many literate people (lakh) live in Nashik?",
  ["48", "12", "80", "75"], "row('Nashik')[0] * row('Nashik')[1] / 100",
  ["Literate people = population x literacy rate.", "80% of 60 lakh.", "0.8 x 60."],
  "Literate people in Nashik = 80% of 60 lakh = 48 lakh.",
  "10% of 60 is 6, so 80% is 48.",
  {1: "Gave the number who cannot read and write (20% of 60).",
   2: "Read the literacy rate as if it were a number of people.",
   3: "Divided 60 by 0.8 instead of multiplying."})

Q("e", D, "How many people in Solapur cannot read and write (lakh)?",
  ["10", "30", "25", "40"], "row('Solapur')[0] * (100 - row('Solapur')[1]) / 100",
  ["The non-literate share is 100% - 75%.", "25% of 40 lakh.", "A quarter of 40."],
  "Non-literate share = 25%.\n25% of 40 lakh = 10 lakh.",
  "25% is a quarter: 40 / 4 = 10.",
  {1: "Gave the literate people (75% of 40).",
   2: "Took the 25% itself as the number of people.",
   3: "Gave the whole population."})

Q("m", D, "What is the combined literacy rate of the five districts?",
  ["83.2%", "82.6%", "16.8%", "86%"],
  "sum(p * r for p, r in zip(col('Population (lakh)'), col('Literacy rate (%)'))) / sum(col('Population (lakh)'))",
  ["Find the literate people in each district and add them.", "Literate total = 249.6 lakh; population = 300 lakh.", "249.6 / 300."],
  "Literate: Pune 77.4, Nagpur 39.6, Nashik 48, Solapur 30, Kolhapur 54.6; total 249.6 lakh.\nPopulation total = 300 lakh.\n"
  "Combined rate = 249.6 / 300 x 100 = 83.2%.",
  "It is a weighted average: bigger districts count more, so it is pulled toward Pune's 86%.",
  {1: "Took the simple average of the five rates; the districts have different populations.",
   2: "Gave the combined non-literate rate.",
   3: "Took Pune's rate because it is the largest district."})

Q("m", D, "Which district has the largest number of people who cannot read and write?",
  ["Pune", "Solapur", "Nashik", "Kolhapur"], "max(labels, key=lambda d: row(d)[0] * (100 - row(d)[1]))",
  ["Non-literate people = population x (100 - rate) / 100.", "Pune 90 x 14%, Nashik 60 x 20%.", "Pune 12.6, Nashik 12."],
  "Non-literate (lakh): Pune 12.6, Nagpur 5.4, Nashik 12, Solapur 10, Kolhapur 10.4.\nPune has the most.",
  "A big population with a high rate can still have the most non-literate people.",
  {1: "Solapur has the lowest literacy rate, but only 10 lakh non-literate people.",
   2: "Nashik is close (12 lakh), but Pune's 12.6 lakh is higher.",
   3: "Kolhapur has 10.4 lakh, fewer than Pune."})

Q("h", D, "With the same populations, how many more people (lakh) must become literate for the five districts' "
  "combined literacy rate to reach 85%?",
  ["5.4", "7.2", "1.8", "255"],
  "F(85, 100) * sum(col('Population (lakh)')) - sum(p * r for p, r in zip(col('Population (lakh)'), col('Literacy rate (%)'))) / 100",
  ["Find how many are literate now in all.", "Now: 249.6 lakh out of 300.", "85% of 300 = 255."],
  "Literate now = 249.6 lakh out of 300 lakh.\nTarget = 85% of 300 = 255 lakh.\nMore needed = 255 - 249.6 = 5.4 lakh.",
  "Rate must rise by 85 - 83.2 = 1.8 points, and 1.8% of 300 lakh = 5.4 lakh.",
  {1: "Used the simple average rate (82.6%), so took 2.4% of 300.",
   2: "Stopped at the gap in percentage points (1.8) and did not apply it to 300 lakh.",
   3: "Gave the target number of literate people, not the increase."})

# ---------------------------------------------------------------- 11. electricity slabs

D = T("Domestic electricity tariff of a state board (energy charge per month)",
      ["Units used in the month", "Rate (₹ per unit)"],
      [["First 100 units", 3], ["101 to 200 units", 4.5], ["201 to 300 units", 6], ["Above 300 units", 8]])


def _bill(units, rates):
    """Slab bill: each slab of 100 units at its own rate, the last slab open-ended."""
    total, left = 0, units
    for k, r in enumerate(rates):
        part = left if k == len(rates) - 1 else min(left, 100)
        total += part * r
        left -= part
    return total


Q("e", D, "What is the energy charge for a household that uses 80 units in a month?",
  ["₹240", "₹360", "₹640", "₹480"], "80 * col('Rate (₹ per unit)')[0]",
  ["80 units all fall in the first slab.", "The first slab rate is ₹3.", "80 x 3."],
  "All 80 units are within the first 100, so the charge = 80 x ₹3 = ₹240.",
  "Below 100 units only the first rate applies.",
  {1: "Used the second slab rate (₹4.5).",
   2: "Used the top slab rate (₹8).",
   3: "Used the third slab rate (₹6)."})

Q("e", D, "What is the energy charge for exactly 200 units?",
  ["₹750", "₹900", "₹600", "₹450"], "100 * col('Rate (₹ per unit)')[0] + 100 * col('Rate (₹ per unit)')[1]",
  ["The first 100 units are at ₹3.", "Units 101 to 200 are at ₹4.5.", "300 + 450."],
  "First 100 units: 100 x 3 = ₹300.\nNext 100 units: 100 x 4.5 = ₹450.\nTotal = ₹750.",
  "Each full slab of 100 costs 100 times its rate: 300 + 450.",
  {1: "Charged all 200 units at ₹4.5.",
   2: "Charged all 200 units at ₹3.",
   3: "Charged only the second slab and forgot the first 100 units."})

Q("m", D, "A family in Mysuru used 270 units last month. What is its energy charge?",
  ["₹1,170", "₹1,620", "₹1,215", "₹1,110"], lambda: _bill(270, [3, F(9, 2), 6, 8]),
  ["Split 270 into 100 + 100 + 70.", "300 + 450 + 70 x 6.", "70 x 6 = 420."],
  "First 100: ₹300. Next 100: ₹450. Last 70 units at ₹6: ₹420.\nTotal = 300 + 450 + 420 = ₹1,170.",
  "Remember 200 units cost ₹750; add 70 x 6 = 420.",
  {1: "Charged all 270 units at ₹6.",
   2: "Charged all 270 units at ₹4.5.",
   3: "Counted only 60 units in the third slab."})

Q("m", D, "Mohan's energy charge for a month was ₹930. How many units did he use?",
  ["230", "310", "240", "155"],
  "200 + (930 - 100 * col('Rate (₹ per unit)')[0] - 100 * col('Rate (₹ per unit)')[1]) / col('Rate (₹ per unit)')[2]",
  ["200 units cost ₹750.", "The rest, ₹180, is in the ₹6 slab.", "180 / 6 = 30 units."],
  "200 units cost 300 + 450 = ₹750.\nRemaining ₹930 - 750 = ₹180 at ₹6 per unit = 30 units.\nTotal = 230 units.",
  "Work back from the slab edges: 750 at 200 units, then every ₹6 adds a unit.",
  {1: "Divided ₹930 by the first rate (₹3) as if every unit cost the same.",
   2: "Charged the extra ₹180 at ₹4.5, the wrong slab.",
   3: "Divided ₹930 by ₹6."})

Q("h", D, "Two neighbours in a housing society used 150 units and 350 units. How much more is the second neighbour's "
  "energy charge than the first's?",
  ["₹1,225", "₹1,200", "₹1,600", "₹2,275"], lambda: _bill(350, [3, F(9, 2), 6, 8]) - _bill(150, [3, F(9, 2), 6, 8]),
  ["Work out each bill by slabs.", "150 units: 300 + 50 x 4.5.", "350 units: 300 + 450 + 600 + 50 x 8."],
  "150 units: 300 + 225 = ₹525.\n350 units: 300 + 450 + 600 + 400 = ₹1,750.\nDifference = 1,750 - 525 = ₹1,225.",
  "The extra 200 units are 50 at ₹4.5, 100 at ₹6 and 50 at ₹8: 225 + 600 + 400 = 1,225.",
  {1: "Charged the extra 200 units all at ₹6.",
   2: "Charged the extra 200 units all at ₹8.",
   3: "Added the two bills instead of finding the difference."})

# ---------------------------------------------------------------- 12. train timetable

D = T("Timetable of an express from Chennai to Bengaluru",
      ["Station", "Arrival", "Departure", "Distance from Chennai (km)"],
      [["Chennai Central", "-", "06:00", 0], ["Katpadi", "07:40", "07:45", 130], ["Jolarpettai", "08:50", "08:52", 214],
       ["Bangarapet", "10:10", "10:12", 290], ["KSR Bengaluru", "12:00", "-", 360]])


def _mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def _leg_speed(q, k):
    """Speed in km/h on the leg from station k to station k + 1, read from the table."""
    rows = q["data"]["table"]["rows"]
    dist = rows[k + 1][3] - rows[k][3]
    return F(dist * 60, _mins(rows[k + 1][1]) - _mins(rows[k][2]))


Q("e", D, "For how long does the express halt at Katpadi?",
  ["5 minutes", "2 minutes", "100 minutes", "45 minutes"],
  lambda q: _mins(q["data"]["table"]["rows"][1][2]) - _mins(q["data"]["table"]["rows"][1][1]),
  ["Halt = departure - arrival.", "It arrives at 07:40 and leaves at 07:45.", "07:45 - 07:40."],
  "Halt at Katpadi = 07:45 - 07:40 = 5 minutes.",
  "Same hour, so subtract the minutes.",
  {1: "Read the halt at Jolarpettai or Bangarapet.",
   2: "Gave the running time from Chennai to Katpadi.",
   3: "Read the minutes of the departure time as the halt."})

Q("e", D, "What is the distance between Jolarpettai and Bangarapet?",
  ["76 km", "290 km", "84 km", "504 km"], "col('Distance from Chennai (km)')[3] - col('Distance from Chennai (km)')[2]",
  ["Distances are counted from Chennai.", "Bangarapet 290, Jolarpettai 214.", "290 - 214."],
  "Distance = 290 - 214 = 76 km.",
  "Subtract the two distances from the start.",
  {1: "Gave Bangarapet's distance from Chennai.",
   2: "Found the Katpadi to Jolarpettai leg (214 - 130).",
   3: "Added the two distances."})

Q("m", D, "What is the average speed of the express between Chennai Central and Katpadi?",
  ["78 km/h", "92.86 km/h", "74.29 km/h", "130 km/h"], lambda q: _leg_speed(q, 0),
  ["Running time = 06:00 to 07:40.", "That is 100 minutes = 5/3 hours.", "130 / (5/3)."],
  "Time = 07:40 - 06:00 = 1 hour 40 minutes = 5/3 hours.\nSpeed = 130 / (5/3) = 78 km/h.",
  "130 km in 100 minutes is 1.3 km a minute, which is 78 km in 60 minutes.",
  {1: "Wrote 1 hour 40 minutes as 1.4 hours.",
   2: "Timed it to the departure from Katpadi (07:45), counting the halt.",
   3: "Took the time as one hour."})

Q("m", D, "What is the total halt time of the express at all the stations between Chennai Central and KSR Bengaluru?",
  ["9 minutes", "7 minutes", "5 minutes", "4 minutes"],
  lambda q: sum(_mins(r[2]) - _mins(r[1]) for r in q["data"]["table"]["rows"][1:-1]),
  ["Three stations lie in between.", "Halts: 5, 2 and 2 minutes.", "Add them."],
  "Katpadi 5 minutes, Jolarpettai 2 minutes, Bangarapet 2 minutes.\nTotal = 9 minutes.",
  "Departure minus arrival at each middle station, then add.",
  {1: "Left out one of the two-minute halts.",
   2: "Counted only the Katpadi halt.",
   3: "Left out the Katpadi halt."})

Q("h", D, "On which leg of the journey is the express fastest?",
  ["Chennai Central to Katpadi", "Katpadi to Jolarpettai", "Jolarpettai to Bangarapet", "Bangarapet to KSR Bengaluru"],
  lambda q: ["Chennai Central to Katpadi", "Katpadi to Jolarpettai", "Jolarpettai to Bangarapet",
             "Bangarapet to KSR Bengaluru"][max(range(4), key=lambda k: _leg_speed(q, k))],
  ["Each leg runs from a departure to the next arrival.", "Legs: 130 km in 100 min, 84 km in 65 min, 76 km in 78 min, 70 km in 108 min.",
   "Compare 130/100 with 84/65."],
  "Speeds:\nChennai to Katpadi: 130 km in 100 min = 78 km/h\nKatpadi to Jolarpettai: 84 km in 65 min = 77.5 km/h\n"
  "Jolarpettai to Bangarapet: 76 km in 78 min = 58.5 km/h\nBangarapet to Bengaluru: 70 km in 108 min = 38.9 km/h\n"
  "The first leg is (just) the fastest.",
  "Compare km per minute: 1.3 against 84/65 = 1.29; the first leg wins narrowly.",
  {1: "Close, but 84 km in 65 minutes is 77.5 km/h, a little below 78 km/h; perhaps the halt time was left out of the clock.",
   2: "76 km in 78 minutes is under 60 km/h; the leg only looks quick because it is short.",
   3: "This is the slowest leg: 70 km takes 1 hour 48 minutes."})

# ---------------------------------------------------------------- 13. fixed deposits

D = T("Fixed deposit rates (simple interest, % per year)",
      ["Bank", "1 year", "2 years", "3 years"],
      [["Kaveri Bank", 6.5, 7, 7.25], ["Ganga Bank", 6.8, 7.2, 7], ["Narmada Bank", 7, 7.1, 7.4], ["Malabar Bank", 6, 6.75, 7.5]])

Q("e", D, "Which bank pays the highest rate on a 2-year deposit?",
  ["Ganga Bank", "Narmada Bank", "Malabar Bank", "Kaveri Bank"], "max(labels, key=lambda b: row(b)[1])",
  ["Read the 2 years column.", "7, 7.2, 7.1, 6.75.", "7.2 is the highest."],
  "2-year rates: Kaveri 7, Ganga 7.2, Narmada 7.1, Malabar 6.75. Ganga Bank is highest.",
  "Look down one column only.",
  {1: "Narmada Bank is highest for 1 year, not 2 years.",
   2: "Malabar Bank is highest for 3 years, not 2 years.",
   3: "Kaveri Bank's 2-year rate is 7%, below Ganga's 7.2%."})

Q("e", D, "How much interest does ₹50,000 earn in one year in Narmada Bank's 1-year deposit?",
  ["₹3,500", "₹3,550", "₹53,500", "₹350"], "50000 * row('Narmada Bank')[0] / 100",
  ["Interest = principal x rate / 100.", "7% of ₹50,000.", "1% of 50,000 is 500."],
  "Interest = 50,000 x 7 / 100 = ₹3,500.",
  "1% = ₹500, so 7% = ₹3,500.",
  {1: "Used the 2-year rate (7.1%).",
   2: "Gave the amount at the end (principal + interest).",
   3: "Slipped a zero."})

Q("m", D, "What simple interest does ₹80,000 earn over 3 years in Malabar Bank's 3-year deposit?",
  ["₹18,000", "₹6,000", "₹98,000", "₹17,400"], "80000 * row('Malabar Bank')[2] * 3 / 100",
  ["Use the 3 years rate of Malabar Bank: 7.5%.", "One year's interest = 7.5% of 80,000 = 6,000.", "Three years: 3 x 6,000."],
  "Interest = 80,000 x 7.5 x 3 / 100 = ₹18,000.",
  "7.5% for 3 years is 22.5% in all: 22.5% of 80,000 = 18,000.",
  {1: "Worked out one year's interest only.",
   2: "Gave the maturity amount, not the interest.",
   3: "Used Kaveri Bank's 3-year rate (7.25%)."})

Q("m", D, "How much more interest does ₹1,00,000 earn over 2 years in Ganga Bank than in Malabar Bank (2-year deposits)?",
  ["₹900", "₹450", "₹800", "₹14,400"], "100000 * (row('Ganga Bank')[1] - row('Malabar Bank')[1]) * 2 / 100",
  ["Compare the 2-year rates: 7.2% and 6.75%.", "The gap is 0.45% a year.", "0.45% of 1,00,000 for 2 years."],
  "Rate gap = 7.2 - 6.75 = 0.45% a year.\nExtra interest = 1,00,000 x 0.45 x 2 / 100 = ₹900.",
  "0.45% of a lakh is ₹450 a year; double it.",
  {1: "Counted only one year.",
   2: "Compared the 1-year rates (6.8% and 6%) for one year.",
   3: "Gave Ganga Bank's whole interest, not the difference."})

Q("h", D, "Ravi puts ₹2,00,000 into two 3-year deposits, half in Kaveri Bank and half in Narmada Bank. What is his "
  "total interest after 3 years?",
  ["₹43,950", "₹14,650", "₹2,43,950", "₹44,400"],
  "100000 * row('Kaveri Bank')[2] * 3 / 100 + 100000 * row('Narmada Bank')[2] * 3 / 100",
  ["₹1,00,000 at 7.25% and ₹1,00,000 at 7.4%, each for 3 years.", "Kaveri: 7,250 a year; Narmada: 7,400 a year.",
   "(7,250 + 7,400) x 3."],
  "Kaveri: 1,00,000 x 7.25 x 3 / 100 = ₹21,750.\nNarmada: 1,00,000 x 7.4 x 3 / 100 = ₹22,200.\nTotal = ₹43,950.",
  "Equal halves earn the average rate, 7.325%, on the whole: 2,00,000 x 7.325% x 3 = 43,950.",
  {1: "Worked out one year's interest only.",
   2: "Gave the total amount at maturity, not the interest.",
   3: "Used Narmada's 7.4% on the whole ₹2,00,000."})

# ---------------------------------------------------------------- 14. student marks

D = T("Marks of five students in the pre-board exam (each subject out of 100)",
      ["Student", "Maths", "Physics", "Chemistry", "English", "Computer"],
      [["Ananya", 92, 85, 78, 88, 95], ["Bhavesh", 76, 70, 82, 90, 84], ["Charu", 88, 92, 90, 72, 80],
       ["Deepak", 65, 74, 70, 85, 76], ["Farhan", 80, 78, 85, 80, 90]])

Q("e", D, "What are Charu's total marks in the five subjects?",
  ["422", "438", "330", "84.4"], "sum(row('Charu'))",
  ["Add Charu's row.", "88 + 92 + 90 + 72 + 80.", "88 + 92 = 180; 90 + 72 + 80 = 242."],
  "Charu: 88 + 92 + 90 + 72 + 80 = 422.",
  "180 + 242 = 422.",
  {1: "Added Ananya's row.",
   2: "Left out Physics (92).",
   3: "Gave her average, not her total."})

Q("e", D, "Who scored the highest marks in Chemistry?",
  ["Charu", "Farhan", "Bhavesh", "Ananya"], "max(labels, key=lambda s: row(s)[2])",
  ["Read the Chemistry column.", "78, 82, 90, 70, 85.", "90 is the highest."],
  "Chemistry: Ananya 78, Bhavesh 82, Charu 90, Deepak 70, Farhan 85. Charu is highest.",
  "One column, pick the largest.",
  {1: "Farhan's 85 is second highest.",
   2: "Bhavesh scored 82.",
   3: "Ananya has the highest total, but only 78 in Chemistry."})

Q("m", D, "What is the class average in English for these five students?",
  ["83", "85", "80", "103.75"], "sum(col('English')) / 5",
  ["Add the English column.", "88 + 90 + 72 + 85 + 80 = 415.", "415 / 5."],
  "English total = 415.\nAverage = 415 / 5 = 83.",
  "Take 80 as a base: the extras are 8, 10, -8, 5, 0, adding to 15; 80 + 15/5 = 83.",
  {1: "Gave the middle mark (85) after sorting, which is the median, not the average.",
   2: "Took Farhan's English mark.",
   3: "Divided by 4 instead of 5."})

Q("m", D, "What percentage of the total marks did Deepak score?",
  ["74%", "37%", "92.5%", "85%"], "sum(row('Deepak')) / 500 * 100",
  ["Deepak's total out of 500.", "65 + 74 + 70 + 85 + 76 = 370.", "370 / 500."],
  "Deepak's total = 370 out of 500.\nPercentage = 370 / 500 x 100 = 74%.",
  "Out of 500, divide by 5: 370 / 5 = 74.",
  {1: "Took the maximum as 1,000.",
   2: "Took the maximum as 400.",
   3: "Gave his best subject mark."})

Q("h", D, "For a scholarship, Chemistry marks are counted three times and every other subject once. Who gets the "
  "highest scholarship score?",
  ["Charu", "Ananya", "Farhan", "Bhavesh"], "max(labels, key=lambda s: sum(row(s)) + 2 * row(s)[2])",
  ["Score = total + 2 x Chemistry.", "Ananya 438 + 156; Charu 422 + 180.", "Charu 602 against Ananya 594."],
  "Score = total + 2 x Chemistry:\nAnanya 438 + 156 = 594\nBhavesh 402 + 164 = 566\nCharu 422 + 180 = 602\n"
  "Deepak 370 + 140 = 510\nFarhan 413 + 170 = 583\nCharu is highest.",
  "Ananya leads Charu by 16 in total, but Charu gains 2 x 12 = 24 from Chemistry.",
  {1: "Ranked by the plain total and ignored the extra weight on Chemistry.",
   2: "Farhan's 583 is third.",
   3: "Bhavesh's 566 is well behind."})

# ---------------------------------------------------------------- 15. tourism

D = T("Tourists who visited five states in a year (thousand)",
      ["State", "Domestic", "Foreign"],
      [["Goa", 880, 120], ["Kerala", 1500, 90], ["Rajasthan", 1800, 150], ["Himachal Pradesh", 1200, 30],
       ["Uttarakhand", 1000, 20]])

Q("e", D, "How many tourists in all (thousand) visited Kerala?",
  ["1,590", "1,410", "1,500", "1,650"], "sum(row('Kerala'))",
  ["Add domestic and foreign.", "1,500 + 90.", "1,590."],
  "Kerala = 1,500 + 90 = 1,590 thousand.",
  "Domestic plus foreign.",
  {1: "Subtracted the foreign tourists instead of adding them.",
   2: "Gave domestic tourists only.",
   3: "Added Rajasthan's foreign tourists (150) to Kerala's domestic."})

Q("e", D, "Which state received the most foreign tourists?",
  ["Rajasthan", "Goa", "Kerala", "Himachal Pradesh"], "max(labels, key=lambda s: row(s)[1])",
  ["Read the Foreign column.", "120, 90, 150, 30, 20.", "150 is the highest."],
  "Foreign tourists: Goa 120, Kerala 90, Rajasthan 150, Himachal 30, Uttarakhand 20. Rajasthan is highest.",
  "One column, pick the largest.",
  {1: "Goa has the highest share of foreign tourists, but not the highest number.",
   2: "Kerala had 90 thousand.",
   3: "Himachal Pradesh had only 30 thousand."})

Q("m", D, "What percent of Goa's tourists were foreign?",
  ["12%", "13.64%", "88%", "29.27%"], "row('Goa')[1] / sum(row('Goa')) * 100",
  ["Goa's total = 880 + 120 = 1,000.", "Foreign = 120.", "120 / 1,000."],
  "Goa total = 1,000 thousand.\nForeign share = 120 / 1,000 x 100 = 12%.",
  "The total is 1,000, so 120 is 12%.",
  {1: "Divided foreign by domestic (120 / 880) instead of by the total.",
   2: "Gave the domestic share.",
   3: "Gave Goa's share of the five states' foreign tourists (120 / 410), not of Goa's own tourists."})

Q("m", D, "What is the ratio of domestic tourists in Rajasthan to domestic tourists in Himachal Pradesh?",
  ["3:2", "2:3", "5:1", "65:41"], "(row('Rajasthan')[0], row('Himachal Pradesh')[0])",
  ["Domestic only.", "1,800 : 1,200.", "Divide both by 600."],
  "1,800 : 1,200 = 3 : 2.",
  "Cancel the hundreds: 18 : 12 = 3 : 2.",
  {1: "Wrote it the wrong way round.",
   2: "Used the foreign column (150 : 30).",
   3: "Used total tourists (1,950 : 1,230)."})

Q("h", D, "Next year domestic tourists to each state rise by 10% and foreign tourists double. How many tourists "
  "(thousand) will the five states receive in all?",
  ["7,838", "7,469", "7,200", "13,580"], "F(11, 10) * sum(col('Domestic')) + 2 * sum(col('Foreign'))",
  ["Find the domestic and foreign totals.", "Domestic 6,380; foreign 410.", "1.1 x 6,380 + 2 x 410."],
  "Domestic total = 880 + 1,500 + 1,800 + 1,200 + 1,000 = 6,380; after a 10% rise, 1.1 x 6,380 = 7,018.\n"
  "Foreign total = 410, doubled = 820.\nNew total = 7,018 + 820 = 7,838 thousand.",
  "Old total 6,790 plus 10% of 6,380 (638) plus another 410: 6,790 + 638 + 410 = 7,838.",
  {1: "Raised both domestic and foreign by 10%.",
   2: "Doubled the foreign tourists but forgot to raise the domestic ones.",
   3: "Doubled everything."})

# ---------------------------------------------------------------- 16. grocery prices

D = T("A Lucknow family's monthly groceries",
      ["Item", "Price 2023 (₹ per kg)", "Price 2024 (₹ per kg)", "Quantity per month (kg)"],
      [["Rice", 50, 55, 20], ["Wheat flour", 40, 44, 15], ["Toor dal", 120, 150, 4], ["Sugar", 42, 43, 5],
       ["Groundnut oil", 160, 145, 6]])

Q("e", D, "By what percent did the price of toor dal rise from 2023 to 2024?",
  ["25%", "30%", "20%", "125%"], "(row('Toor dal')[1] - row('Toor dal')[0]) / row('Toor dal')[0] * 100",
  ["The rise is ₹30.", "Compare it with the 2023 price.", "30 / 120."],
  "Rise = 150 - 120 = ₹30.\nPercent rise = 30 / 120 x 100 = 25%.",
  "30 is a quarter of 120.",
  {1: "Wrote the ₹30 rise as 30%.",
   2: "Divided the rise by the 2024 price (30 / 150).",
   3: "Gave the 2024 price as a percent of the 2023 price."})

Q("e", D, "How much did the family spend on rice per month in 2024?",
  ["₹1,100", "₹1,000", "₹100", "₹1,050"], "row('Rice')[1] * row('Rice')[2]",
  ["Spend = price x quantity.", "2024 price ₹55, 20 kg.", "55 x 20."],
  "Rice in 2024 = ₹55 x 20 kg = ₹1,100.",
  "55 x 20 = 55 x 2 x 10 = 1,100.",
  {1: "Used the 2023 price.",
   2: "Gave only the extra spend over 2023.",
   3: "Used the average of the two prices."})

Q("m", D, "By what percent did the family's total monthly grocery bill rise from 2023 to 2024?",
  ["6%", "5.66%", "7.6%", "106%"],
  "(sum(b * c for b, c in zip(col('Price 2024 (₹ per kg)'), col('Quantity per month (kg)'))) - "
  "sum(a * c for a, c in zip(col('Price 2023 (₹ per kg)'), col('Quantity per month (kg)')))) / "
  "sum(a * c for a, c in zip(col('Price 2023 (₹ per kg)'), col('Quantity per month (kg)'))) * 100",
  ["Find each year's bill: price x quantity, then add.", "2023 bill = ₹3,250; 2024 bill = ₹3,445.", "195 / 3,250."],
  "2023: 1,000 + 600 + 480 + 210 + 960 = ₹3,250.\n2024: 1,100 + 660 + 600 + 215 + 870 = ₹3,445.\n"
  "Rise = 195, so 195 / 3,250 x 100 = 6%.",
  "Add the item changes: +100 +60 +120 +5 -90 = +195 on ₹3,250.",
  {1: "Divided the rise by the 2024 bill.",
   2: "Averaged the five price changes, ignoring how much of each item is bought.",
   3: "Gave the 2024 bill as a percent of the 2023 bill, not the rise."})

Q("m", D, "For which item did the family's monthly spend change by the largest amount (in rupees)?",
  ["Toor dal", "Rice", "Groundnut oil", "Sugar"], "max(labels, key=lambda i: abs((row(i)[1] - row(i)[0]) * row(i)[2]))",
  ["Change in spend = (new price - old price) x quantity.", "Rice +100, dal +120, oil -90.", "The largest size is 120."],
  "Change in monthly spend:\nRice 5 x 20 = +100\nWheat flour 4 x 15 = +60\nToor dal 30 x 4 = +120\nSugar 1 x 5 = +5\n"
  "Groundnut oil -15 x 6 = -90\nToor dal changed the most.",
  "Price change times quantity: a big price jump on a small quantity can beat a small jump on a big one.",
  {1: "Rice is bought in the largest quantity, but its spend rose by ₹100, less than dal's ₹120.",
   2: "Oil's spend fell by ₹90, a smaller change than ₹120.",
   3: "Sugar's spend barely moved (₹5)."})

Q("h", D, "In 2024 the family wants its monthly grocery bill back at the 2023 level by buying less toor dal only. "
  "How many kg of toor dal can it buy each month?",
  ["2.7 kg", "1.3 kg", "2.375 kg", "3.2 kg"],
  "row('Toor dal')[2] - (sum(b * c for b, c in zip(col('Price 2024 (₹ per kg)'), col('Quantity per month (kg)'))) - "
  "sum(a * c for a, c in zip(col('Price 2023 (₹ per kg)'), col('Quantity per month (kg)')))) / row('Toor dal')[1]",
  ["The 2024 bill is ₹195 above the 2023 bill.", "Cut ₹195 of dal at the 2024 price of ₹150.", "195 / 150 = 1.3 kg less."],
  "2023 bill = ₹3,250; 2024 bill = ₹3,445; gap = ₹195.\nDal to cut = 195 / 150 = 1.3 kg.\nDal bought = 4 - 1.3 = 2.7 kg.",
  "Gap / new dal price = kg to drop: 195 / 150 = 1.3.",
  {1: "Gave the kg cut, not the kg still bought.",
   2: "Divided the gap by the 2023 dal price (₹120).",
   3: "Kept only dal's own spend at the 2023 level (480 / 150) and ignored the other items' rises."})

# ---------------------------------------------------------------- 17. placements

D = T("Campus placements at an engineering college",
      ["Year", "Eligible students", "Students placed", "Average package (₹ lakh)"],
      [["2021", 400, 280, 4.5], ["2022", 450, 342, 5], ["2023", 500, 400, 5.4], ["2024", 480, 360, 6]])

Q("e", D, "What was the placement percentage in 2023?",
  ["80%", "20%", "83.33%", "125%"], "row('2023')[1] / row('2023')[0] * 100",
  ["Placed / eligible x 100.", "400 out of 500.", "400 / 500."],
  "Placement % = 400 / 500 x 100 = 80%.",
  "400 / 5 = 80.",
  {1: "Gave the share not placed.",
   2: "Divided by 2024's eligible students (480).",
   3: "Divided eligible by placed."})

Q("e", D, "How many eligible students were not placed in 2024?",
  ["120", "360", "100", "480"], "row('2024')[0] - row('2024')[1]",
  ["Not placed = eligible - placed.", "480 - 360.", "120."],
  "Not placed in 2024 = 480 - 360 = 120.",
  "One subtraction in the 2024 row.",
  {1: "Gave the number placed.",
   2: "Read the 2023 row (500 - 400).",
   3: "Gave the number eligible."})

Q("m", D, "What was the total of all packages offered to placed students in 2022 (₹ lakh), i.e. students placed "
  "times the average package?",
  ["1,710", "2,250", "1,260", "1,800"], "row('2022')[1] * row('2022')[2]",
  ["Multiply the students placed by the average package.", "342 x 5.", "1,710."],
  "Total = 342 x 5 = ₹1,710 lakh.",
  "342 x 5 = 3,420 / 2 = 1,710.",
  {1: "Multiplied eligible students (450) by the package.",
   2: "Used the 2021 row (280 x 4.5).",
   3: "Used 2024's placed students (360) with 2022's package."})

Q("m", D, "By what percent did the average package rise from 2021 to 2024?",
  ["33 1/3%", "25%", "1.5%", "133 1/3%"], "(row('2024')[2] - row('2021')[2]) / row('2021')[2] * 100",
  ["The rise is ₹1.5 lakh.", "Compare it with 2021's ₹4.5 lakh.", "1.5 / 4.5 = 1/3."],
  "Rise = 6 - 4.5 = ₹1.5 lakh.\nPercent rise = 1.5 / 4.5 x 100 = 33 1/3%.",
  "1.5 is one third of 4.5.",
  {1: "Divided the rise by the 2024 package (1.5 / 6).",
   2: "Wrote the ₹1.5 lakh rise as a percentage.",
   3: "Gave 2024 as a percent of 2021, not the rise."})

Q("h", D, "In 2025 the number of eligible students is 25% more than in 2024, and the placement rate equals 2023's. "
  "How many more students are placed in 2025 than in 2024?",
  ["120", "90", "480", "80"],
  "F(5, 4) * row('2024')[0] * row('2023')[1] / row('2023')[0] - row('2024')[1]",
  ["2025 eligible = 1.25 x 480 = 600.", "2023's rate = 80%.", "80% of 600 = 480; compare with 360."],
  "2025 eligible = 480 x 1.25 = 600.\nPlacement rate = 2023's 400 / 500 = 80%.\n2025 placed = 80% of 600 = 480.\n"
  "Increase = 480 - 360 = 120.",
  "Placed goes from 75% of 480 to 80% of 600: 360 to 480.",
  {1: "Raised the number placed by 25% and ignored the change in placement rate.",
   2: "Gave the number placed in 2025, not the increase.",
   3: "Compared 2025 with 2023 (480 - 400) instead of 2024."})

# ---------------------------------------------------------------- 18. milk cooperative

D = T("Milk collected each day by a cooperative near Anand",
      ["Village", "Members", "Litres per day", "Rate (₹ per litre)"],
      [["Karamsad", 120, 2400, 42], ["Bakrol", 80, 1800, 40], ["Vallabh Vidyanagar", 60, 1500, 44], ["Mogri", 100, 2000, 38],
       ["Jitodia", 40, 900, 45]])

Q("e", D, "How much does the cooperative pay Bakrol's farmers each day?",
  ["₹72,000", "₹75,600", "₹3,200", "₹7,200"], "row('Bakrol')[1] * row('Bakrol')[2]",
  ["Payment = litres x rate.", "1,800 litres at ₹40.", "1,800 x 40."],
  "Payment = 1,800 x 40 = ₹72,000.",
  "18 x 4 = 72, then add the three zeros.",
  {1: "Used Karamsad's rate (₹42).",
   2: "Multiplied members by the rate.",
   3: "Dropped a zero."})

Q("e", D, "How many litres does each member in Vallabh Vidyanagar supply per day on average?",
  ["25", "20", "0.04", "22.5"], "row('Vallabh Vidyanagar')[1] / row('Vallabh Vidyanagar')[0]",
  ["Litres / members.", "1,500 / 60.", "25."],
  "1,500 / 60 = 25 litres per member.",
  "150 / 6 = 25.",
  {1: "Read Karamsad's row (2,400 / 120).",
   2: "Divided members by litres.",
   3: "Read Bakrol's or Jitodia's row."})

Q("m", D, "On average, how many litres per day does each member of the cooperative (all five villages) supply?",
  ["21.5", "22", "1,720", "17.2"], "sum(col('Litres per day')) / sum(col('Members'))",
  ["Total litres / total members.", "Litres 8,600; members 400.", "8,600 / 400."],
  "Total litres = 2,400 + 1,800 + 1,500 + 2,000 + 900 = 8,600.\nTotal members = 400.\nAverage = 8,600 / 400 = 21.5.",
  "86 / 4 = 21.5.",
  {1: "Averaged the five villages' per-member figures (20, 22.5, 25, 20, 22.5); villages have different numbers of members.",
   2: "Gave the average litres per village.",
   3: "Divided by 500 instead of 400 members."})

Q("m", D, "Jitodia's daily milk collection is what percent of Mogri's?",
  ["45%", "55%", "222.22%", "40%"], "row('Jitodia')[1] / row('Mogri')[1] * 100",
  ["Mogri is the base.", "900 / 2,000.", "0.45."],
  "900 / 2,000 x 100 = 45%.",
  "Out of 2,000, halve and drop a zero: 900 / 20 = 45.",
  {1: "Found how much less Jitodia collects.",
   2: "Turned the ratio upside down.",
   3: "Compared members (40 / 100) instead of litres."})

Q("h", D, "The cooperative decides to raise every rate below ₹42 per litre up to ₹42. How much extra will it pay "
  "each day?",
  ["₹11,600", "₹7,600", "₹15,200", "₹8,000"], "sum(max(0, 42 - row(v)[2]) * row(v)[1] for v in labels)",
  ["Only Bakrol (₹40) and Mogri (₹38) are below ₹42.", "Bakrol gains ₹2 a litre; Mogri gains ₹4.", "1,800 x 2 + 2,000 x 4."],
  "Bakrol: (42 - 40) x 1,800 = ₹3,600.\nMogri: (42 - 38) x 2,000 = ₹8,000.\nExtra = ₹11,600.",
  "Two villages only; multiply each rise by that village's litres.",
  {1: "Added ₹2 a litre for both villages.",
   2: "Added ₹4 a litre for both villages.",
   3: "Counted only Mogri."})

# ---------------------------------------------------------------- 19. bus depots

D = T("City bus depots in Bengaluru: fleet and running",
      ["Depot", "Buses", "Km per bus per day", "Km per litre of diesel"],
      [["Majestic", 120, 250, 4], ["Shantinagar", 90, 240, 4], ["Yeshwanthpur", 80, 225, 5], ["Hebbal", 60, 200, 4],
       ["Kengeri", 50, 300, 5]])

Q("e", D, "How many km in all do Hebbal depot's buses run in a day?",
  ["12,000", "3,000", "15,000", "1,200"], "row('Hebbal')[0] * row('Hebbal')[1]",
  ["Buses x km per bus.", "60 x 200.", "12,000."],
  "60 x 200 = 12,000 km.",
  "6 x 2 = 12, then three zeros.",
  {1: "Gave the diesel used in litres, not km.",
   2: "Read Kengeri's row.",
   3: "Dropped a zero."})

Q("e", D, "How many litres of diesel do Majestic depot's buses use in a day?",
  ["7,500", "30,000", "1,20,000", "3,000"], "row('Majestic')[0] * row('Majestic')[1] / row('Majestic')[2]",
  ["Find the km first: 120 x 250.", "30,000 km at 4 km a litre.", "30,000 / 4."],
  "Km = 120 x 250 = 30,000.\nDiesel = 30,000 / 4 = 7,500 litres.",
  "Each bus uses 250 / 4 = 62.5 litres; 120 buses use 7,500.",
  {1: "Stopped at the km.",
   2: "Multiplied by the km per litre instead of dividing.",
   3: "Read Hebbal's or Kengeri's diesel figure."})

Q("m", D, "On average, how many km does a bus run per day across all five depots?",
  ["241.5", "243", "250", "225"], "sum(b * k for b, k in zip(col('Buses'), col('Km per bus per day'))) / sum(col('Buses'))",
  ["Total km / total buses.", "Total km = 96,600; buses = 400.", "96,600 / 400."],
  "Total km = 30,000 + 21,600 + 18,000 + 12,000 + 15,000 = 96,600.\nBuses = 400.\nAverage = 96,600 / 400 = 241.5 km.",
  "Weighted by fleet size: the big depots run near 250, the small ones vary.",
  {1: "Took the simple average of the five depot figures; depots have different numbers of buses.",
   2: "Took the biggest depot's figure.",
   3: "Took the middle figure in the column."})

Q("m", D, "Diesel costs ₹90 a litre. What is Shantinagar depot's daily diesel bill?",
  ["₹4,86,000", "₹19,44,000", "₹48,600", "₹3,24,000"], "row('Shantinagar')[0] * row('Shantinagar')[1] / row('Shantinagar')[2] * 90",
  ["Km = 90 x 240 = 21,600.", "Diesel = 21,600 / 4 = 5,400 litres.", "5,400 x 90."],
  "Km = 21,600; diesel = 5,400 litres.\nBill = 5,400 x 90 = ₹4,86,000.",
  "54 x 9 = 486, then add the zeros.",
  {1: "Multiplied the km, not the litres, by ₹90.",
   2: "Dropped a zero.",
   3: "Used Yeshwanthpur's diesel (3,600 litres)."})

Q("h", D, "Hebbal depot's buses are to be replaced by electric buses that run the same km at an energy cost of ₹10 "
  "per km. With diesel at ₹90 a litre, how much will the depot save each day?",
  ["₹1,50,000", "₹2,70,000", "₹1,20,000", "₹3,90,000"],
  "row('Hebbal')[0] * row('Hebbal')[1] / row('Hebbal')[2] * 90 - row('Hebbal')[0] * row('Hebbal')[1] * 10",
  ["Diesel now: 12,000 km / 4 = 3,000 litres.", "Diesel cost = 3,000 x 90 = 2,70,000.", "Electric cost = 12,000 x 10."],
  "Km = 60 x 200 = 12,000.\nDiesel cost = (12,000 / 4) x 90 = ₹2,70,000.\nElectric cost = 12,000 x 10 = ₹1,20,000.\n"
  "Saving = ₹1,50,000.",
  "Per km: diesel costs 90 / 4 = ₹22.5, electric ₹10; save ₹12.5 x 12,000 = 1,50,000.",
  {1: "Forgot the electric buses cost money to run.",
   2: "Gave the electric running cost, not the saving.",
   3: "Added the two costs."})

# ---------------------------------------------------------------- 20. GST collections

D = T("GST collected in a state (₹ hundred crore)",
      ["Month", "CGST", "SGST", "IGST"],
      [["April", 30, 40, 90], ["May", 28, 36, 76], ["June", 32, 40, 78], ["July", 30, 44, 76]])

Q("e", D, "What was the total GST collected in June (₹ hundred crore)?",
  ["150", "72", "160", "78"], "sum(row('June'))",
  ["Add the June row.", "32 + 40 + 78.", "150."],
  "June = 32 + 40 + 78 = 150.",
  "72 + 78 = 150.",
  {1: "Added only CGST and SGST.",
   2: "Read April's row.",
   3: "Gave IGST alone."})

Q("e", D, "How much more IGST than CGST was collected in July (₹ hundred crore)?",
  ["46", "44", "106", "60"], "row('July')[2] - row('July')[0]",
  ["Use the July row.", "IGST 76, CGST 30.", "76 - 30."],
  "76 - 30 = 46.",
  "One subtraction.",
  {1: "Gave SGST for July.",
   2: "Added IGST and CGST.",
   3: "Read April's gap (90 - 30)."})

Q("m", D, "What percent of the four months' total GST was CGST?",
  ["20%", "25%", "75%", "18.75%"], "sum(col('CGST')) / (sum(col('CGST')) + sum(col('SGST')) + sum(col('IGST'))) * 100",
  ["Add each column.", "CGST 120, SGST 160, IGST 320; total 600.", "120 / 600."],
  "CGST = 120, SGST = 160, IGST = 320; total = 600.\nCGST share = 120 / 600 x 100 = 20%.",
  "120 out of 600 is one fifth.",
  {1: "Assumed four months or parts share equally.",
   2: "Compared CGST with SGST (120 / 160).",
   3: "Worked out April only (30 / 160)."})

Q("m", D, "By what percent did the total GST collection fall from April to May?",
  ["12.5%", "14.29%", "20%", "87.5%"], "(sum(row('April')) - sum(row('May'))) / sum(row('April')) * 100",
  ["April total 160, May total 140.", "Fall of 20.", "20 / 160."],
  "April = 160, May = 140.\nFall = 20 / 160 x 100 = 12.5%.",
  "20 / 160 = 1/8 = 12.5%.",
  {1: "Divided the fall by May's total.",
   2: "Wrote the fall of 20 as a percentage.",
   3: "Gave May as a percent of April."})

Q("h", D, "From May to June, which tax grew fastest in percent terms, and what was its growth?",
  ["14 2/7%", "12.5%", "11 1/9%", "7 1/7%"],
  "max((sum(row('June')[k:k+1]) - sum(row('May')[k:k+1])) / sum(row('May')[k:k+1]) for k in range(3)) * 100",
  ["Work out June / May for CGST, SGST and IGST.", "CGST 32/28, SGST 40/36, IGST 78/76.", "CGST: 4/28 = 1/7."],
  "Growth from May to June:\nCGST 4 / 28 = 14 2/7%\nSGST 4 / 36 = 11 1/9%\nIGST 2 / 76 = about 2.6%\nCGST grew fastest, by 14 2/7%.",
  "CGST and SGST both rose by 4, so the smaller base (28) gives the bigger percent: 1/7.",
  {1: "Divided CGST's rise by June's figure (4 / 32).",
   2: "This is SGST's growth, the second fastest.",
   3: "Gave the growth of the total (140 to 150)."})


# ---------------------------------------------------------------- similar: other questions on the same data first


def _similar():
    count = {"easy": 0, "medium": 0, "hard": 0}
    ids = []
    for q in QUESTIONS:
        count[q["level"]] += 1
        ids.append(f"{q['level'][0]}{count[q['level']]}")
    n = len(QUESTIONS)
    for i, q in enumerate(QUESTIONS):
        sim = [ids[j] for j in range(n) if j != i and _GROUP[j] == _GROUP[i]]
        for j in (i + 1, i - 1, i + 2, i - 2):
            if 0 <= j < n and ids[j] not in sim:
                sim.append(ids[j])
        q["similar"] = sim[:3]


_similar()
