"""Data interpretation, charts: 40 easy, 40 medium, 20 hard.

Twenty charts (bar, line and pie), five questions on each (two easy, two medium, one hard). Every question repeats
its chart in "data", and every check reads the numbers from that chart with series() / labels, so the answer is
worked out from the data itself. Each question is written with the right answer first; build with --balance.
"""

from fractions import Fraction as F

QUESTIONS = []
_GROUP = []
_SECONDS = {"easy": 60, "medium": 90, "hard": 150}


def C(kind, title, labels, series, x=None, y=None, unit=None):
    chart = {"type": kind, "title": title}
    if x:
        chart["xLabel"] = x
    if y:
        chart["yLabel"] = y
    if unit:
        chart["unit"] = unit
    chart["labels"] = labels
    chart["series"] = [{"name": n, "values": v} for n, v in series]
    return {"chart": chart}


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


# ---------------------------------------------------------------- 1. UPI in a city (bar)

D = C("bar", "UPI transactions in Indore, January to June", ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
      [("Transactions", [40, 45, 50, 48, 60, 72])], x="Month", y="Transactions (crore)", unit="crore")

Q("e", D, "In which month did the number of UPI transactions fall compared with the month before?",
  ["Apr", "Feb", "May", "Jun"], "next(labels[i] for i in range(1, 6) if series()[i] < series()[i-1])",
  ["Compare each bar with the one before it.", "Look for a bar shorter than its left neighbour.", "Mar is 50, Apr is 48."],
  "Bars: 40, 45, 50, 48, 60, 72. Only April (48) is lower than the month before (50).",
  "Spot the one dip in an otherwise rising chart.",
  {1: "February rose from 40 to 45.",
   2: "May rose sharply from 48 to 60.",
   3: "June is the tallest bar, a rise."})

Q("e", D, "How many crore UPI transactions took place in January, February and March together?",
  ["135", "143", "45", "315"], "sum(series()[:3])",
  ["Read the first three bars.", "40, 45 and 50.", "Add them."],
  "40 + 45 + 50 = 135 crore.",
  "Three bars in steps of 5 around 45: 3 x 45 = 135.",
  {1: "Added February, March and April instead.",
   2: "Gave the middle bar (the average of the three), not the total.",
   3: "Added all six months."})

Q("m", D, "By what percent did transactions rise from May to June?",
  ["20%", "16.67%", "12%", "50%"], "(series()[5] - series()[4]) / series()[4] * 100",
  ["May is the base.", "The rise is 72 - 60 = 12.", "12 / 60."],
  "Rise = 72 - 60 = 12 crore.\nPercent rise = 12 / 60 x 100 = 20%.",
  "12 is one fifth of 60.",
  {1: "Divided the rise by June's figure (12 / 72).",
   2: "Wrote the rise of 12 crore as 12%.",
   3: "Measured from April (48) to June instead of May to June."})

Q("m", D, "What was the average number of UPI transactions per month over the six months (crore)?",
  ["52.5", "63", "56", "50"], "sum(series()) / 6",
  ["Add all six bars.", "Total = 315.", "315 / 6."],
  "Total = 40 + 45 + 50 + 48 + 60 + 72 = 315.\nAverage = 315 / 6 = 52.5 crore.",
  "Take 50 as a base: the extras are -10, -5, 0, -2, 10, 22, adding to 15; 50 + 15/6 = 52.5.",
  {1: "Divided by 5 instead of 6 months.",
   2: "Took the middle of the first and last bars, (40 + 72) / 2.",
   3: "Picked March's bar as the middle value."})

Q("h", D, "Suppose July grows over June by the same percent as June grew over May, and August grows over July by "
  "that percent again. How many crore transactions would there be in August?",
  ["103.68", "96", "100.8", "86.4"], "series()[5] * (series()[5] / series()[4]) ** 2",
  ["The growth from May to June is 20%.", "Apply 20% twice: 72 x 1.2 x 1.2.", "72 x 1.44."],
  "Growth May to June = 12 / 60 = 20%.\nJuly = 72 x 1.2 = 86.4.\nAugust = 86.4 x 1.2 = 103.68 crore.",
  "Two rises of 20% make 1.44 times: 72 x 1.44 = 103.68.",
  {1: "Added the same 12 crore each month instead of the same percent.",
   2: "Added 40% in one step instead of 20% on top of 20%.",
   3: "Stopped at July."})

# ---------------------------------------------------------------- 2. rice and wheat (bar, two series)

D = C("bar", "Rice and wheat output of a state", ["2020", "2021", "2022", "2023", "2024"],
      [("Rice", [100, 110, 105, 120, 130]), ("Wheat", [90, 95, 100, 96, 110])], x="Year", y="Output (lakh tonnes)",
      unit="lakh tonnes")

Q("e", D, "What was the state's total wheat output from 2020 to 2024 (lakh tonnes)?",
  ["491", "565", "1,056", "381"], "sum(series('Wheat'))",
  ["Use the wheat bars only.", "90 + 95 + 100 + 96 + 110.", "It comes to 491."],
  "Wheat: 90 + 95 + 100 + 96 + 110 = 491 lakh tonnes.",
  "Around 100 each: 500 minus (10 + 5 + 0 + 4) plus 10 = 491.",
  {1: "Added the rice bars instead.",
   2: "Added rice and wheat together.",
   3: "Left out 2024's wheat (110)."})

Q("e", D, "In which year was the gap between rice and wheat output the smallest?",
  ["2022", "2020", "2023", "2024"], "min(labels, key=lambda y: series('Rice')[labels.index(y)] - series('Wheat')[labels.index(y)])",
  ["Subtract wheat from rice each year.", "Gaps: 10, 15, 5, 24, 20.", "The smallest is 5."],
  "Gaps: 2020: 10, 2021: 15, 2022: 5, 2023: 24, 2024: 20. The smallest is in 2022.",
  "Find the pair of bars closest in height: 105 and 100.",
  {1: "2020's gap (10) is the second smallest.",
   2: "2023 has the largest gap (24).",
   3: "2024's gap is 20."})

Q("m", D, "What is the ratio of rice output to wheat output in 2023?",
  ["5:4", "4:5", "10:9", "6:5"], "(series('Rice')[3], series('Wheat')[3])",
  ["2023: rice 120, wheat 96.", "120 : 96.", "Divide both by 24."],
  "120 : 96 = 5 : 4.",
  "Both are multiples of 24: 5 x 24 and 4 x 24.",
  {1: "Wrote wheat to rice.",
   2: "Read the 2020 bars (100 : 90).",
   3: "Rounded wheat up to 100."})

Q("m", D, "By what percent did rice output grow from 2020 to 2024?",
  ["30%", "23.08%", "22.22%", "130%"], "(series('Rice')[4] - series('Rice')[0]) / series('Rice')[0] * 100",
  ["2020 rice is 100.", "2024 rice is 130.", "Rise of 30 on 100."],
  "Rise = 130 - 100 = 30.\nPercent = 30 / 100 x 100 = 30%.",
  "On a base of 100, the rise is the percent.",
  {1: "Divided the rise by 2024's figure (30 / 130).",
   2: "Worked out wheat's growth (20 / 90) instead of rice.",
   3: "Gave 2024 as a percent of 2020."})

Q("h", D, "In how many years from 2021 to 2024 did wheat output grow by a larger percent than rice output, each "
  "compared with the year before?",
  ["2", "1", "3", "0"],
  "sum(1 for i in range(1, 5) if series('Wheat')[i] / series('Wheat')[i-1] > series('Rice')[i] / series('Rice')[i-1])",
  ["For each year, compare this year / last year for both crops.", "2022: rice fell, wheat rose.",
   "2024: wheat 110/96 against rice 130/120."],
  "Year-on-year growth (rice, wheat):\n2021: 10%, 5.3%\n2022: -4.5%, 5.3%\n2023: 14.3%, -4%\n2024: 8.3%, 14.6%\n"
  "Wheat grew faster in 2022 and 2024: 2 years.",
  "When one crop falls and the other rises the answer is clear at once; only 2021 and 2024 need working.",
  {1: "Spotted 2022, where rice fell, but missed 2024, where wheat's 14 on 96 beats rice's 10 on 120.",
   2: "Also counted 2021, where rice grew 10% and wheat only about 5%.",
   3: "Thought rice, the bigger crop, always grows faster."})

# ---------------------------------------------------------------- 3. suburban line (line)

D = C("line", "Average daily passengers on a Mumbai suburban line", ["2018", "2019", "2020", "2021", "2022", "2023", "2024"],
      [("Passengers", [200, 220, 110, 160, 210, 240, 246])], x="Year", y="Passengers per day (thousand)", unit="thousand")

Q("e", D, "By how many thousand did daily passengers fall from 2019 to 2020?",
  ["110", "90", "50", "330"], "series()[1] - series()[2]",
  ["Read the 2019 and 2020 points.", "220 and 110.", "220 - 110."],
  "Fall = 220 - 110 = 110 thousand.",
  "The line halves: 220 to 110.",
  {1: "Measured from 2018 (200 - 110).",
   2: "Read the rise from 2020 to 2021 (160 - 110).",
   3: "Added the two points."})

Q("e", D, "After 2020, in which year did daily passengers first go above the 2019 level?",
  ["2023", "2022", "2021", "2024"], "next(labels[i] for i in range(3, 7) if series()[i] > series()[1])",
  ["The 2019 level is 220.", "2021 is 160 and 2022 is 210.", "2023 is 240."],
  "2019 level = 220. After 2020: 160, 210, 240. The first year above 220 is 2023.",
  "Draw a level line at 220 and see where the curve first crosses it.",
  {1: "2022 (210) beat the 2018 level, not the 2019 level.",
   2: "2021 is still far below at 160.",
   3: "2024 is above 220, but 2023 got there first."})

Q("m", D, "By what percent did daily passengers fall from 2019 to 2020?",
  ["50%", "100%", "55%", "110%"], "(series()[1] - series()[2]) / series()[1] * 100",
  ["2019 is the base.", "Fall = 110.", "110 / 220."],
  "Fall = 220 - 110 = 110.\nPercent fall = 110 / 220 x 100 = 50%.",
  "The number halved, so it fell by 50%.",
  {1: "Divided the fall by the 2020 figure (110 / 110).",
   2: "Used 2018 as the base (110 / 200).",
   3: "Wrote the fall of 110 thousand as a percentage."})

Q("m", D, "By what percent did daily passengers rise from 2023 to 2024?",
  ["2.5%", "6%", "2.44%", "14.29%"], "(series()[6] - series()[5]) / series()[5] * 100",
  ["2023 is the base.", "Rise = 246 - 240 = 6.", "6 / 240."],
  "Rise = 6 thousand.\nPercent = 6 / 240 x 100 = 2.5%.",
  "6 / 240 = 1 / 40 = 2.5%.",
  {1: "Wrote the rise of 6 thousand as 6%.",
   2: "Divided the rise by the 2024 figure (6 / 246).",
   3: "Read the 2022 to 2023 rise (30 / 210)."})

Q("h", D, "In how many of the seven years was the daily passenger count above the seven-year average?",
  ["5", "4", "3", "6"], "sum(1 for v in series() if v > sum(series()) / 7)",
  ["Find the seven-year average first.", "Total = 1,386; average = 198.", "Count the points above 198."],
  "Total = 200 + 220 + 110 + 160 + 210 + 240 + 246 = 1,386.\nAverage = 1,386 / 7 = 198.\n"
  "Above 198: 2018 (200), 2019, 2022, 2023, 2024: 5 years.",
  "Two low years (110 and 160) drag the average below 200, so even 2018 counts.",
  {1: "Missed 2018, which at 200 is just above the average of 198.",
   2: "Counted only the years after 2020 that are above average.",
   3: "Counted 2021 too, which is below the average."})

# ---------------------------------------------------------------- 4. family budget (pie, percent)

D = C("pie", "How the Iyer family spends its monthly income of ₹60,000",
      ["Food", "Rent", "Transport", "Education", "Savings", "Others"],
      [("Share of income", [30, 25, 10, 15, 12, 8])], unit="%")

Q("e", D, "How much does the family pay as rent each month?",
  ["₹15,000", "₹18,000", "₹25,000", "₹1,500"], "60000 * series()[1] / 100",
  ["Rent is 25% of the income.", "25% is a quarter.", "60,000 / 4."],
  "Rent = 25% of 60,000 = ₹15,000.",
  "A quarter of 60,000 is 15,000.",
  {1: "Read the food slice (30%).",
   2: "Took 25% as ₹25,000.",
   3: "Slipped a zero."})

Q("e", D, "What is the central angle of the Education slice?",
  ["54°", "15°", "60°", "36°"], "360 * series()[3] / 100",
  ["The whole pie is 360°.", "Education is 15%.", "15% of 360."],
  "Angle = 15 / 100 x 360 = 54°.",
  "Each 1% is 3.6°: 15 x 3.6 = 54.",
  {1: "Took the percent as the angle.",
   2: "Took each 1% as 4°.",
   3: "Used the transport share (10%)."})

Q("m", D, "What is the ratio of the family's spending on food to its education and savings put together?",
  ["10:9", "9:10", "6:5", "2:1"], "(series()[0], series()[3] + series()[4])",
  ["Food is 30%.", "Education + savings = 15 + 12 = 27%.", "30 : 27."],
  "Food : (education + savings) = 30 : 27 = 10 : 9.",
  "The income cancels; work with the percentages.",
  {1: "Wrote the ratio the wrong way round.",
   2: "Compared food with rent (30 : 25).",
   3: "Compared food with education alone (30 : 15)."})

Q("m", D, "By how many rupees does the family's monthly saving exceed its transport spending?",
  ["₹1,200", "₹7,200", "₹6,000", "₹2,000"], "60000 * (series()[4] - series()[2]) / 100",
  ["The gap is 12% - 10% = 2%.", "2% of 60,000.", "1% of 60,000 is 600."],
  "Saving = ₹7,200; transport = ₹6,000.\nGap = ₹1,200.",
  "2% of 60,000 = 1,200.",
  {1: "Gave the saving itself.",
   2: "Gave the transport spending.",
   3: "Took 2% as ₹2,000."})

Q("h", D, "Next year the family's food bill rises by 20% and its transport bill by 50%, in rupees. Income and the "
  "other items stay the same, and the savings absorb the rise. How much will the family save each month?",
  ["₹600", "₹6,600", "₹3,600", "₹4,200"],
  "60000 * series()[4] / 100 - F(20, 100) * 60000 * series()[0] / 100 - F(50, 100) * 60000 * series()[2] / 100",
  ["Food now ₹18,000; transport now ₹6,000; savings ₹7,200.", "Food rises by ₹3,600; transport by ₹3,000.",
   "7,200 - 6,600."],
  "Food = 30% of 60,000 = 18,000; 20% more = +3,600.\nTransport = 6,000; 50% more = +3,000.\n"
  "Savings = 7,200 - 3,600 - 3,000 = ₹600.",
  "The rises are 20% of 30% = 6% and 50% of 10% = 5% of income; savings drop from 12% to 1% = ₹600.",
  {1: "Gave the total rise in spending, not what is left as savings.",
   2: "Took only the food rise into account.",
   3: "Took only the transport rise into account."})

# ---------------------------------------------------------------- 5. college branches (pie, degrees)

D = C("pie", "Students of a Coimbatore engineering college by branch (3,600 students)",
      ["CSE", "ECE", "Mechanical", "Civil", "EEE", "IT"], [("Central angle", [108, 72, 54, 36, 45, 45])], unit="°")

Q("e", D, "How many students study CSE?",
  ["1,080", "108", "300", "720"], "3600 * series()[0] / 360",
  ["Students = angle / 360 x 3,600.", "Each degree is 10 students.", "108 x 10."],
  "CSE = 108 / 360 x 3,600 = 1,080 students.",
  "3,600 / 360 = 10 students per degree.",
  {1: "Took the angle as the number of students.",
   2: "Took the angle out of 360 as a share of 1,000.",
   3: "Read the ECE slice."})

Q("e", D, "Which branch has the fewest students?",
  ["Civil", "Mechanical", "EEE", "IT"], "labels[series().index(min(series()))]",
  ["The smallest slice has the fewest students.", "Angles: 108, 72, 54, 36, 45, 45.", "36° is smallest."],
  "The smallest angle is Civil's 36°, so Civil has the fewest students (360).",
  "Smallest angle, smallest branch.",
  {1: "Mechanical (54°) is bigger than Civil.",
   2: "EEE (45°) is bigger than Civil.",
   3: "IT (45°) is bigger than Civil."})

Q("m", D, "What percent of the college's students are in Mechanical?",
  ["15%", "54%", "12.5%", "20%"], "series()[2] / 360 * 100",
  ["Percent = angle / 360 x 100.", "54 / 360.", "54 / 360 = 0.15."],
  "54 / 360 x 100 = 15%.",
  "Every 3.6° is 1%: 54 / 3.6 = 15.",
  {1: "Took the angle as a percent.",
   2: "Used the EEE or IT angle (45°).",
   3: "Used the ECE angle (72°)."})

Q("m", D, "How many more students are there in ECE than in Civil?",
  ["360", "36", "720", "180"], "3600 * (series()[1] - series()[3]) / 360",
  ["ECE 72°, Civil 36°.", "The gap is 36°.", "36 x 10 students."],
  "Gap = 72 - 36 = 36°.\n36° = 36 x 10 = 360 students.",
  "Each degree is 10 students.",
  {1: "Gave the gap in degrees, not students.",
   2: "Gave all the ECE students.",
   3: "Took each degree as 5 students."})

Q("h", D, "Next year CSE admits 400 more students and the other branches stay the same. What will CSE's central "
  "angle be?",
  ["133.2°", "148°", "108°", "36°"], "(3600 * series()[0] / 360 + 400) / (3600 + 400) * 360",
  ["CSE becomes 1,080 + 400 = 1,480.", "The college becomes 4,000.", "1,480 / 4,000 x 360."],
  "CSE = 1,080 + 400 = 1,480; total = 4,000.\nAngle = 1,480 / 4,000 x 360 = 133.2°.",
  "1,480 / 4,000 = 0.37, and 0.37 x 360 = 133.2.",
  {1: "Kept the total at 3,600 when adding the 400 students.",
   2: "Thought the angle stays the same.",
   3: "Gave the angle of the 400 new students only."})

# ---------------------------------------------------------------- 6. two batters (bar, two series)

D = C("bar", "Runs scored by two openers in six league matches", ["M1", "M2", "M3", "M4", "M5", "M6"],
      [("Ishaan", [45, 12, 78, 33, 90, 30]), ("Manav", [30, 55, 39, 60, 28, 76])], x="Match", y="Runs")

Q("e", D, "In how many matches did Manav score more runs than Ishaan?",
  ["3", "2", "4", "6"], "sum(1 for a, b in zip(series('Ishaan'), series('Manav')) if b > a)",
  ["Compare the two bars in each match.", "M2: 55 against 12.", "Manav is ahead in M2, M4 and M6."],
  "Manav ahead: M2 (55 > 12), M4 (60 > 33), M6 (76 > 30). That is 3 matches.",
  "Count the matches where the second bar is taller.",
  {1: "Missed one of the three matches.",
   2: "Counted a match where Ishaan was ahead.",
   3: "Counted every match."})

Q("e", D, "What is the difference between Ishaan's highest and lowest scores?",
  ["78", "48", "90", "102"], "max(series('Ishaan')) - min(series('Ishaan'))",
  ["Highest 90, lowest 12.", "Subtract.", "90 - 12."],
  "Ishaan's highest is 90 (M5) and lowest 12 (M2). Difference = 78.",
  "Tallest bar minus shortest bar.",
  {1: "Worked out Manav's range (76 - 28).",
   2: "Gave only the highest score.",
   3: "Added the highest and lowest."})

Q("m", D, "What is Ishaan's average score over the six matches?",
  ["48", "57.6", "39", "51"], "sum(series('Ishaan')) / 6",
  ["Add his six scores.", "Total = 288.", "288 / 6."],
  "Total = 45 + 12 + 78 + 33 + 90 + 30 = 288.\nAverage = 288 / 6 = 48.",
  "288 / 6 = 48.",
  {1: "Divided by 5 instead of 6.",
   2: "Gave the median (middle value), not the average.",
   3: "Averaged only the highest and lowest scores."})

Q("m", D, "In which match did the two openers score the most runs together?",
  ["M5", "M3", "M6", "M4"], "labels[max(range(6), key=lambda i: series('Ishaan')[i] + series('Manav')[i])]",
  ["Add both bars in each match.", "M3: 78 + 39; M5: 90 + 28.", "117 against 118."],
  "Totals: M1 75, M2 67, M3 117, M4 93, M5 118, M6 106. The highest is M5.",
  "Only M3 and M5 come near 120; add them carefully.",
  {1: "M3 totals 117, one run short of M5.",
   2: "M6 totals 106.",
   3: "M4 totals 93."})

Q("h", D, "What were the two openers' combined runs in the matches where Ishaan scored more than 40?",
  ["310", "213", "97", "266"], "sum(a + b for a, b in zip(series('Ishaan'), series('Manav')) if a > 40)",
  ["Ishaan passed 40 in M1, M3 and M5.", "Add both openers' runs in those three matches.", "75 + 117 + 118."],
  "Ishaan above 40: M1 (45), M3 (78), M5 (90).\nCombined: M1 75, M3 117, M5 118; total = 310.",
  "Pick the matches first, then add both bars in each.",
  {1: "Added only Ishaan's runs in those matches.",
   2: "Added only Manav's runs in those matches.",
   3: "Used the matches where Manav scored more than 40."})

# ---------------------------------------------------------------- 7. revenue and expenses (line, two series)

D = C("line", "Revenue and expenses of a Kochi spice exporter", ["2019", "2020", "2021", "2022", "2023", "2024"],
      [("Revenue", [200, 240, 260, 300, 350, 420]), ("Expenses", [180, 210, 220, 250, 280, 330])], x="Year",
      y="₹ crore", unit="₹ crore")

Q("e", D, "What was the exporter's profit in 2022 (₹ crore), taking profit as revenue minus expenses?",
  ["50", "300", "550", "40"], "series('Revenue')[3] - series('Expenses')[3]",
  ["Read both lines at 2022.", "Revenue 300, expenses 250.", "300 - 250."],
  "Profit 2022 = 300 - 250 = ₹50 crore.",
  "The gap between the two lines at 2022.",
  {1: "Gave revenue, not profit.",
   2: "Added the two lines.",
   3: "Read the 2021 gap."})

Q("e", D, "By how much did revenue rise from 2023 to 2024 (₹ crore)?",
  ["70", "50", "20", "90"], "series('Revenue')[5] - series('Revenue')[4]",
  ["Read the revenue line.", "350 to 420.", "420 - 350."],
  "Rise = 420 - 350 = ₹70 crore.",
  "One subtraction on one line.",
  {1: "Read the expenses line (280 to 330).",
   2: "Gave the rise in profit (70 to 90).",
   3: "Gave the 2024 profit."})

Q("m", D, "What was the profit as a percent of revenue in 2023?",
  ["20%", "25%", "80%", "16.67%"], "(series('Revenue')[4] - series('Expenses')[4]) / series('Revenue')[4] * 100",
  ["Profit 2023 = 350 - 280.", "Profit = 70.", "70 / 350."],
  "Profit = 70.\n70 / 350 x 100 = 20%.",
  "70 is one fifth of 350.",
  {1: "Divided profit by expenses (70 / 280).",
   2: "Gave expenses as a percent of revenue.",
   3: "Read 2022 (50 / 300)."})

Q("m", D, "By what percent did expenses grow from 2019 to 2024?",
  ["83 1/3%", "110%", "45.45%", "150%"], "(series('Expenses')[5] - series('Expenses')[0]) / series('Expenses')[0] * 100",
  ["2019 expenses 180; 2024 expenses 330.", "Rise = 150.", "150 / 180."],
  "Rise = 330 - 180 = 150.\nPercent = 150 / 180 x 100 = 83 1/3%.",
  "150 / 180 = 5 / 6 = 83 1/3%.",
  {1: "Worked out revenue growth (200 to 420).",
   2: "Divided the rise by the 2024 figure.",
   3: "Wrote the ₹150 crore rise as a percentage."})

Q("h", D, "In which year did profit grow by the highest percent over the year before?",
  ["2020", "2023", "2024", "2021"],
  "labels[max(range(1, 6), key=lambda i: (series('Revenue')[i] - series('Expenses')[i]) / (series('Revenue')[i-1] - series('Expenses')[i-1]))]",
  ["Profits: 20, 30, 40, 50, 70, 90.", "Growth: 30/20, 40/30, 50/40, 70/50, 90/70.", "30/20 = 1.5 is the largest ratio."],
  "Profits 2019 to 2024: 20, 30, 40, 50, 70, 90.\nGrowth: 2020: 50%, 2021: 33.3%, 2022: 25%, 2023: 40%, 2024: 28.6%.\n"
  "The highest is 2020.",
  "A rise of 10 on a base of 20 is bigger in percent than a rise of 20 on 50 or 70.",
  {1: "2023 had the largest jump in crore (20, along with 2024), not the largest percent.",
   2: "2024 has the highest profit and a ₹20 crore rise, but only 28.6% growth.",
   3: "2021 grew by 33.3%, less than 2020's 50%."})

# ---------------------------------------------------------------- 8. fertiliser sales (bar)

D = C("bar", "Fertiliser sales of a cooperative federation by state", ["Punjab", "Haryana", "Uttar Pradesh",
      "Madhya Pradesh", "Bihar", "Rajasthan"], [("Sales", [45, 35, 75, 50, 20, 25])], x="State",
      y="Sales (thousand tonnes)", unit="thousand tonnes")

Q("e", D, "How much more fertiliser did the federation sell in Uttar Pradesh than in Bihar (thousand tonnes)?",
  ["55", "95", "40", "30"], "series()[2] - series()[4]",
  ["Uttar Pradesh 75, Bihar 20.", "Subtract.", "75 - 20."],
  "75 - 20 = 55 thousand tonnes.",
  "Tallest bar minus shortest bar here.",
  {1: "Added the two bars.",
   2: "Compared Uttar Pradesh with Haryana (75 - 35).",
   3: "Compared Uttar Pradesh with Punjab (75 - 45)."})

Q("e", D, "In how many states did sales exceed 40 thousand tonnes?",
  ["3", "2", "4", "1"], "sum(1 for v in series() if v > 40)",
  ["Draw a line at 40.", "Punjab 45, Uttar Pradesh 75, Madhya Pradesh 50.", "Three bars cross it."],
  "Above 40: Punjab (45), Uttar Pradesh (75), Madhya Pradesh (50). That is 3 states.",
  "Count the bars that rise above the 40 mark.",
  {1: "Missed Punjab, which at 45 is only a little above 40.",
   2: "Also counted Haryana (35).",
   3: "Counted only the tallest bar."})

Q("m", D, "What share of the federation's total sales came from Uttar Pradesh?",
  ["30%", "42.86%", "16.67%", "25%"], "series()[2] / sum(series()) * 100",
  ["Find the total first.", "Total = 250.", "75 / 250."],
  "Total = 45 + 35 + 75 + 50 + 20 + 25 = 250.\nShare = 75 / 250 x 100 = 30%.",
  "Out of 250, multiply by 0.4: 75 x 0.4 = 30.",
  {1: "Compared Uttar Pradesh with the other states only (75 / 175).",
   2: "Assumed six states share equally.",
   3: "Divided by 300 instead of the true total."})

Q("m", D, "What is the ratio of Punjab and Haryana's combined sales to Madhya Pradesh and Rajasthan's combined sales?",
  ["16:15", "15:16", "9:10", "8:5"], "(series()[0] + series()[1], series()[3] + series()[5])",
  ["Punjab + Haryana = 80.", "Madhya Pradesh + Rajasthan = 75.", "80 : 75."],
  "80 : 75 = 16 : 15.",
  "Divide both by 5.",
  {1: "Wrote it the wrong way round.",
   2: "Compared Punjab with Madhya Pradesh alone (45 : 50).",
   3: "Left Rajasthan out (80 : 50)."})

Q("h", D, "Next year sales rise by 20% in every state except Uttar Pradesh, where they fall by 20%. What will the "
  "federation's total sales be (thousand tonnes)?",
  ["270", "250", "300", "230"], "F(6, 5) * (sum(series()) - series()[2]) + F(4, 5) * series()[2]",
  ["The other five states total 175.", "175 x 1.2 = 210.", "Uttar Pradesh: 75 x 0.8 = 60."],
  "Other states = 250 - 75 = 175; up 20% = 210.\nUttar Pradesh = 75 x 0.8 = 60.\nNew total = 270.",
  "Change = +20% of 175 - 20% of 75 = 35 - 15 = +20.",
  {1: "Thought +20% and -20% cancel; they apply to different amounts.",
   2: "Raised every state by 20%.",
   3: "Swapped them: cut the others by 20% and raised Uttar Pradesh."})

# ---------------------------------------------------------------- 9. regional sales (pie, percent)

D = C("pie", "Sales of a packaged-foods company by region (total ₹800 crore)", ["North", "South", "East", "West"],
      [("Share of sales", [32, 23, 20, 25])], unit="%")

Q("e", D, "What were the company's sales in the South region (₹ crore)?",
  ["184", "23", "256", "200"], "800 * series()[1] / 100",
  ["South is 23%.", "23% of 800.", "8 x 23."],
  "South = 23% of 800 = ₹184 crore.",
  "1% of 800 is 8; 23 x 8 = 184.",
  {1: "Gave the percent, not the rupees.",
   2: "Read the North slice.",
   3: "Read the West slice."})

Q("e", D, "What is the central angle of the East slice?",
  ["72°", "20°", "90°", "80°"], "360 * series()[2] / 100",
  ["East is 20%.", "20% of 360°.", "A fifth of 360."],
  "Angle = 20% of 360° = 72°.",
  "One fifth of the circle is 72°.",
  {1: "Took the percent as the angle.",
   2: "Took the West slice (25%).",
   3: "Took each 1% as 4°."})

Q("m", D, "How much more did the company sell in the North than in the East (₹ crore)?",
  ["96", "12", "160", "256"], "800 * (series()[0] - series()[2]) / 100",
  ["The gap is 32% - 20% = 12%.", "12% of 800.", "8 x 12."],
  "Gap = 12% of 800 = ₹96 crore.",
  "1% = 8 crore, so 12% = 96.",
  {1: "Gave the gap in percent, not rupees.",
   2: "Gave the East region's sales.",
   3: "Gave the North region's sales."})

Q("m", D, "Next year West sales double while the other regions stay the same. What will be West's share of the "
  "new total?",
  ["40%", "50%", "25%", "33.33%"], "2 * 800 * series()[3] / 100 / (800 + 800 * series()[3] / 100) * 100",
  ["West now = ₹200 crore.", "Doubled: 400; total becomes 1,000.", "400 / 1,000."],
  "West = 25% of 800 = 200; doubled = 400.\nNew total = 800 + 200 = 1,000.\nShare = 400 / 1,000 x 100 = 40%.",
  "The total grows only by West's old 200.",
  {1: "Doubled the share (25% to 50%) without letting the total grow.",
   2: "Thought the share stays the same.",
   3: "Divided 400 by 1,200, adding 400 to the total instead of 200."})

Q("h", D, "The company's profit margin is 10% in the North, 12% in the South, 8% in the East and 15% in the West. "
  "What is its total profit (₹ crore)?",
  ["90.48", "90", "30", "11.31"], "sum(800 * s / 100 * mg / 100 for s, mg in zip(series(), [10, 12, 8, 15]))",
  ["Find each region's sales first.", "North 256, South 184, East 160, West 200.", "25.6 + 22.08 + 12.8 + 30."],
  "Sales: North 256, South 184, East 160, West 200.\nProfit: 25.6 + 22.08 + 12.8 + 30 = ₹90.48 crore.",
  "Weighted margin = (32 x 10 + 23 x 12 + 20 x 8 + 25 x 15) / 100 = 11.31%; 11.31% of 800 = 90.48.",
  {1: "Used the simple average margin (11.25%) on the whole ₹800 crore; regions differ in size.",
   2: "Gave only the West region's profit.",
   3: "Stopped at the weighted margin in percent (11.31%) instead of applying it to ₹800 crore."})

# ---------------------------------------------------------------- 10. onion prices (line)

D = C("line", "Onion price at a Delhi wholesale mandi over eight weeks", ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"],
      [("Price", [30, 32, 40, 55, 60, 48, 36, 30])], x="Week", y="₹ per kg", unit="₹ per kg")

Q("e", D, "By how much did the onion price rise from week 3 to week 4 (₹ per kg)?",
  ["15", "23", "5", "95"], "series()[3] - series()[2]",
  ["Week 3 is 40, week 4 is 55.", "Subtract.", "55 - 40."],
  "55 - 40 = ₹15 per kg.",
  "One step on the line.",
  {1: "Measured from week 2 (32) to week 4.",
   2: "Read the next step, week 4 to week 5.",
   3: "Added the two prices."})

Q("e", D, "In how many weeks was the onion price above ₹40 per kg?",
  ["3", "4", "2", "5"], "sum(1 for v in series() if v > 40)",
  ["Draw a line at ₹40.", "Week 3 is exactly 40, not above.", "Weeks 4, 5 and 6."],
  "Above ₹40: week 4 (55), week 5 (60), week 6 (48). That is 3 weeks.",
  "'Above' leaves out a point sitting exactly on 40.",
  {1: "Counted week 3, which is exactly ₹40, not above.",
   2: "Missed week 6 (48).",
   3: "Counted weeks at ₹36 and ₹40 too."})

Q("m", D, "By what percent did the price rise from week 1 to its peak?",
  ["100%", "50%", "200%", "30%"], "(max(series()) - series()[0]) / series()[0] * 100",
  ["The peak is ₹60, in week 5.", "Week 1 is ₹30.", "Rise of 30 on 30."],
  "Rise = 60 - 30 = 30.\nPercent = 30 / 30 x 100 = 100%.",
  "The price doubled, which is a 100% rise.",
  {1: "Divided the rise by the peak price.",
   2: "Gave the peak as a percent of week 1, not the rise.",
   3: "Wrote the ₹30 rise as 30%."})

Q("m", D, "What was the average onion price over the eight weeks (₹ per kg)?",
  ["41.375", "45", "47.29", "40"], "sum(series()) / 8",
  ["Add all eight prices.", "Total = 331.", "331 / 8."],
  "Total = 30 + 32 + 40 + 55 + 60 + 48 + 36 + 30 = 331.\nAverage = 331 / 8 = ₹41.375.",
  "Take 40 as a base: the extras add to 11; 40 + 11/8 = 41.375.",
  {1: "Averaged only the lowest and highest prices.",
   2: "Divided by 7 instead of 8.",
   3: "Took week 3's price as a typical middle value."})

Q("h", D, "A Karol Bagh hotel buys 50 kg of onions every week at the mandi price. How much more did it spend in weeks "
  "4 to 6 than in weeks 1 to 3?",
  ["₹3,050", "₹8,150", "₹5,100", "₹1,500"], "50 * (sum(series()[3:6]) - sum(series()[0:3]))",
  ["Weeks 4 to 6: 55 + 60 + 48.", "Weeks 1 to 3: 30 + 32 + 40.", "163 - 102 = 61 rupees a kg; times 50."],
  "Weeks 4 to 6: 163 per kg of weekly purchase; weeks 1 to 3: 102.\nDifference = 61 x 50 = ₹3,050.",
  "Subtract the price sums first, then multiply by 50 once.",
  {1: "Gave the spend in weeks 4 to 6, not the difference.",
   2: "Gave the spend in weeks 1 to 3.",
   3: "Compared only week 5 with week 1 ((60 - 30) x 50)."})

# ---------------------------------------------------------------- 11. class 10 passes (bar, two series)

D = C("bar", "Students who passed Class 10 at a Jaipur school", ["2020", "2021", "2022", "2023", "2024"],
      [("Boys", [120, 130, 125, 140, 150]), ("Girls", [100, 125, 135, 150, 160])], x="Year", y="Students passed")

Q("e", D, "How many students in all passed Class 10 in 2022?",
  ["260", "255", "135", "290"], "series('Boys')[2] + series('Girls')[2]",
  ["Add both bars for 2022.", "Boys 125, girls 135.", "125 + 135."],
  "2022: 125 + 135 = 260 students.",
  "Two bars, one sum.",
  {1: "Read 2021 (130 + 125).",
   2: "Gave only the girls.",
   3: "Read 2023 (140 + 150)."})

Q("e", D, "In which year did the number of girls who passed first exceed the number of boys?",
  ["2022", "2023", "2021", "2024"], "next(labels[i] for i in range(5) if series('Girls')[i] > series('Boys')[i])",
  ["Compare the bars year by year.", "2021: girls 125, boys 130.", "2022: girls 135, boys 125."],
  "2020: 100 < 120; 2021: 125 < 130; 2022: 135 > 125. Girls first lead in 2022.",
  "Find the first year the girls' bar is the taller one.",
  {1: "Girls lead in 2023 too, but 2022 came first.",
   2: "In 2021 girls (125) were still behind boys (130).",
   3: "Girls lead in 2024, but not for the first time."})

Q("m", D, "By what percent did the number of girls who passed grow from 2020 to 2024?",
  ["60%", "37.5%", "25%", "160%"], "(series('Girls')[4] - series('Girls')[0]) / series('Girls')[0] * 100",
  ["2020 girls: 100.", "2024 girls: 160.", "Rise of 60 on 100."],
  "Rise = 160 - 100 = 60.\nPercent = 60 / 100 x 100 = 60%.",
  "On a base of 100, the rise is the percent.",
  {1: "Divided the rise by 2024's figure (60 / 160).",
   2: "Worked out the boys' growth (30 / 120).",
   3: "Gave 2024 as a percent of 2020."})

Q("m", D, "On average, how many boys passed each year over the five years?",
  ["133", "134", "130", "166.25"], "sum(series('Boys')) / 5",
  ["Add the boys' bars.", "120 + 130 + 125 + 140 + 150 = 665.", "665 / 5."],
  "Boys total = 665.\nAverage = 665 / 5 = 133.",
  "Take 130 as a base: -10, 0, -5, +10, +20 add to 15; 130 + 3 = 133.",
  {1: "Averaged the girls' bars instead.",
   2: "Took the middle value after sorting (the median).",
   3: "Divided by 4 instead of 5."})

Q("h", D, "Counting each year from 2021 to 2024 against the year before, in how many years did the girls' pass "
  "count grow by a bigger percentage than the boys'?",
  ["2", "3", "4", "1"],
  "sum(1 for i in range(1, 5) if series('Girls')[i] / series('Girls')[i-1] > series('Boys')[i] / series('Boys')[i-1])",
  ["Work out the yearly growth for both.", "2023: girls 150/135, boys 140/125.", "2024: girls 160/150, boys 150/140."],
  "Yearly growth (girls, boys):\n2021: 25%, 8.3%\n2022: 8%, -3.8%\n2023: 11.1%, 12%\n2024: 6.7%, 7.1%\n"
  "Girls grew faster in 2021 and 2022: 2 years.",
  "In 2023 and 2024 both rose by 15 and 10, but the girls started from a bigger base, so their percent is smaller.",
  {1: "Compared the rises in number (15 each in 2023, 10 each in 2024) and counted a tie as a win.",
   2: "Assumed girls grew faster every year because their bars overtook the boys'.",
   3: "Counted only 2021."})

# ---------------------------------------------------------------- 12. notebook costs (pie, degrees)

D = C("pie", "Cost break-up of a batch of school notebooks (total cost ₹3,60,000)",
      ["Paper", "Printing", "Binding", "Labour", "Transport", "Others"], [("Central angle", [126, 72, 54, 45, 36, 27])],
      unit="°")

Q("e", D, "How much did the paper for the batch cost?",
  ["₹1,26,000", "₹126", "₹72,000", "₹35,000"], "360000 * series()[0] / 360",
  ["Cost = angle / 360 x 3,60,000.", "Each degree is ₹1,000.", "126 x 1,000."],
  "Paper = 126 / 360 x 3,60,000 = ₹1,26,000.",
  "3,60,000 / 360 = ₹1,000 per degree.",
  {1: "Took the angle as rupees.",
   2: "Read the printing slice.",
   3: "Worked out the share (35%) and wrote it as ₹35,000."})

Q("e", D, "What percent of the batch's cost went on printing?",
  ["20%", "72%", "25%", "15%"], "series()[1] / 360 * 100",
  ["Percent = angle / 360 x 100.", "72 / 360.", "One fifth."],
  "72 / 360 x 100 = 20%.",
  "72° is a fifth of the circle.",
  {1: "Took the angle as a percent.",
   2: "Divided 72 by 288 instead of 360.",
   3: "Read the binding slice (54°)."})

Q("m", D, "By how many rupees did the binding cost exceed the transport cost?",
  ["₹18,000", "₹18", "₹54,000", "₹36,000"], "360000 * (series()[2] - series()[4]) / 360",
  ["Binding 54°, transport 36°.", "Gap = 18°.", "18 x ₹1,000."],
  "Gap = 54 - 36 = 18°.\n18 x 1,000 = ₹18,000.",
  "Each degree is ₹1,000.",
  {1: "Gave the gap in degrees as rupees.",
   2: "Gave the binding cost.",
   3: "Gave the transport cost."})

Q("m", D, "What is the ratio of the labour cost to the paper cost?",
  ["5:14", "14:5", "5:8", "3:4"], "(series()[3], series()[0])",
  ["Labour 45°, paper 126°.", "45 : 126.", "Divide both by 9."],
  "45 : 126 = 5 : 14.",
  "The angles are in the same ratio as the costs; divide by 9.",
  {1: "Wrote paper to labour.",
   2: "Compared labour with printing (45 : 72).",
   3: "Compared binding with printing (54 : 72)."})

Q("h", D, "If the cost of paper rises by 20% and every other cost stays the same, by what percent does the total "
  "cost of the batch rise?",
  ["7%", "20%", "3.33%", "25.2%"], "F(20, 100) * series()[0] / 360 * 100",
  ["Paper is 126 / 360 = 35% of the cost.", "A 20% rise on 35% of the cost.", "0.2 x 35%."],
  "Paper = 35% of the total.\nRise = 20% of 35% = 7% of the total.",
  "Only the paper part grows: 0.2 x 0.35 = 0.07.",
  {1: "Applied 20% to the whole cost, not just paper.",
   2: "Spread the 20% evenly over six items (20 / 6).",
   3: "Worked out 20% of 126 (25.2) and wrote it as a percent."})

# ---------------------------------------------------------------- 13. mall footfall (bar)

D = C("bar", "Footfall at a Lucknow shopping mall, July to December", ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      [("Visitors", [80, 75, 90, 150, 120, 110])], x="Month", y="Visitors (thousand)", unit="thousand")

Q("e", D, "By how many thousand did October's footfall beat September's?",
  ["60", "240", "70", "30"], "series()[3] - series()[2]",
  ["October 150, September 90.", "Subtract.", "150 - 90."],
  "150 - 90 = 60 thousand.",
  "One subtraction.",
  {1: "Added the two months.",
   2: "Compared October with July (150 - 80).",
   3: "Compared October with November (150 - 120)."})

Q("e", D, "How many visitors (thousand) came to the mall from July to December?",
  ["625", "545", "475", "104.17"], "sum(series())",
  ["Add all six bars.", "80 + 75 + 90 + 150 + 120 + 110.", "245 + 380."],
  "80 + 75 + 90 + 150 + 120 + 110 = 625 thousand.",
  "First half 245, second half 380; together 625.",
  {1: "Left out July.",
   2: "Left out October.",
   3: "Gave the monthly average, not the total."})

Q("m", D, "October's footfall was what percent of the six-month total?",
  ["24%", "31.58%", "16.67%", "150%"], "series()[3] / sum(series()) * 100",
  ["The six-month total is 625.", "150 / 625.", "0.24."],
  "150 / 625 x 100 = 24%.",
  "Out of 625, multiply by 4 and divide by 25: 150 x 4 / 25 = 24.",
  {1: "Compared October with the other five months (150 / 475).",
   2: "Assumed each month is an equal sixth.",
   3: "Wrote October's 150 thousand as a percentage."})

Q("m", D, "By what percent did footfall drop from October to November?",
  ["20%", "25%", "30%", "80%"], "(series()[3] - series()[4]) / series()[3] * 100",
  ["October is the base.", "Drop = 30.", "30 / 150."],
  "Drop = 150 - 120 = 30.\nPercent = 30 / 150 x 100 = 20%.",
  "30 is a fifth of 150.",
  {1: "Divided the drop by November's figure (30 / 120).",
   2: "Wrote the drop of 30 thousand as 30%.",
   3: "Gave November as a percent of October."})

Q("h", D, "Each visitor spends ₹900 on average in October and ₹600 in the other months. What is the mall's total "
  "visitor spending from July to December?",
  ["₹42 crore", "₹37.5 crore", "₹56.25 crore", "₹13.5 crore"],
  "1000 * (900 * series()[3] + 600 * (sum(series()) - series()[3]))",
  ["October: 1,50,000 visitors x ₹900.", "Other months: 4,75,000 visitors x ₹600.", "13.5 crore + 28.5 crore."],
  "October = 1,50,000 x 900 = ₹13.5 crore.\nOther months = 4,75,000 x 600 = ₹28.5 crore.\nTotal = ₹42 crore.",
  "Everyone at ₹600 gives 37.5 crore; October's visitors add ₹300 each: 1,50,000 x 300 = 4.5 crore more.",
  {1: "Charged every visitor ₹600, forgetting October's higher spend.",
   2: "Charged every visitor ₹900.",
   3: "Counted October only."})

# ---------------------------------------------------------------- 14. electric scooters (line)

D = C("line", "New electric two-wheelers registered in Pune", ["2019", "2020", "2021", "2022", "2023", "2024"],
      [("Registrations", [5, 8, 12, 20, 32, 48])], x="Year", y="Registrations (hundreds)", unit="hundred")

Q("e", D, "How many more electric two-wheelers were registered in 2024 than in 2023?",
  ["1,600", "16", "1,200", "8,000"], "(series()[5] - series()[4]) * 100",
  ["The chart is in hundreds.", "48 - 32 = 16 hundred.", "16 x 100."],
  "2024: 4,800; 2023: 3,200.\nDifference = 1,600.",
  "Subtract on the chart, then multiply by 100.",
  {1: "Forgot that the chart is in hundreds.",
   2: "Read the 2022 to 2023 rise (12 hundred).",
   3: "Added 32 and 48 hundred."})

Q("e", D, "In which year did registrations first cross 1,000?",
  ["2021", "2022", "2020", "2023"], "next(labels[i] for i in range(6) if series()[i] * 100 > 1000)",
  ["1,000 is 10 hundred.", "2020 is 8 hundred; 2021 is 12 hundred.", "The first point above 10."],
  "1,000 = 10 hundred. 2020: 800; 2021: 1,200. The first year above 1,000 is 2021.",
  "Look for the first point above 10 on the hundreds scale.",
  {1: "Read the scale as thousands and looked for the first point above 20.",
   2: "2020 is 800, still below 1,000.",
   3: "2023 is far above; 2021 crossed first."})

Q("m", D, "By what percent did registrations grow from 2023 to 2024?",
  ["50%", "33.33%", "16%", "60%"], "(series()[5] - series()[4]) / series()[4] * 100",
  ["2023 is the base: 32.", "Rise = 16.", "16 / 32."],
  "Rise = 48 - 32 = 16 hundred.\nPercent = 16 / 32 x 100 = 50%.",
  "16 is half of 32.",
  {1: "Divided the rise by 2024's figure (16 / 48).",
   2: "Wrote the 16 hundred rise as 16%.",
   3: "Read the 2022 to 2023 growth (12 / 20)."})

Q("m", D, "How many electric two-wheelers were registered in all from 2019 to 2024?",
  ["12,500", "125", "7,700", "4,800"], "sum(series()) * 100",
  ["Add the six points.", "5 + 8 + 12 + 20 + 32 + 48 = 125 hundred.", "Multiply by 100."],
  "Total = 125 hundred = 12,500.",
  "Add first, convert once at the end.",
  {1: "Forgot the chart is in hundreds.",
   2: "Left out 2024.",
   3: "Gave only 2024."})

Q("h", D, "In which year was the percentage growth in registrations over the year before the highest?",
  ["2022", "2024", "2020", "2023"], "labels[max(range(1, 6), key=lambda i: series()[i] / series()[i-1])]",
  ["Work out this year / last year each year.", "8/5, 12/8, 20/12, 32/20, 48/32.", "20/12 = 1.67 is the largest."],
  "Growth: 2020: 60%, 2021: 50%, 2022: 66.7%, 2023: 60%, 2024: 50%.\nThe highest is 2022.",
  "Compare the ratios, not the gaps: 20/12 beats 8/5 and 32/20 (both 1.6).",
  {1: "2024 has the biggest rise in number (16 hundred), but only 50% growth.",
   2: "2020's growth is 60%, a little below 2022's 66.7%.",
   3: "2023's growth is also 60%."})

# ---------------------------------------------------------------- 15. car production (bar, three series)

D = C("bar", "Cars made at a Chennai plant, by type", ["Q1", "Q2", "Q3", "Q4"],
      [("Hatchback", [40, 45, 50, 55]), ("Sedan", [30, 35, 32, 38]), ("SUV", [20, 25, 28, 32])], x="Quarter",
      y="Cars (thousand)", unit="thousand")

Q("e", D, "How many cars (thousand) did the plant make in Q2?",
  ["105", "110", "90", "80"], "series('Hatchback')[1] + series('Sedan')[1] + series('SUV')[1]",
  ["Add the three Q2 bars.", "45 + 35 + 25.", "105."],
  "Q2 = 45 + 35 + 25 = 105 thousand.",
  "Three bars, one quarter.",
  {1: "Added the Q3 bars.",
   2: "Added the Q1 bars.",
   3: "Left out the SUVs."})

Q("e", D, "Which type of car saw its production fall from one quarter to the next?",
  ["Sedan", "SUV", "Hatchback", "None of them"],
  "next(n for n in ['Hatchback', 'Sedan', 'SUV'] if any(b < a for a, b in zip(series(n), series(n)[1:])))",
  ["Follow each colour across the quarters.", "Sedan: 30, 35, 32, 38.", "35 to 32 is a fall."],
  "Sedan fell from 35 in Q2 to 32 in Q3. Hatchbacks and SUVs rose every quarter.",
  "Look for the one bar that is shorter than the same colour before it.",
  {1: "SUV production rose every quarter.",
   2: "Hatchback production rose every quarter.",
   3: "Missed the sedan dip in Q3."})

Q("m", D, "What share of the plant's Q4 production were hatchbacks?",
  ["44%", "55%", "33.33%", "25.6%"], "series('Hatchback')[3] / (series('Hatchback')[3] + series('Sedan')[3] + series('SUV')[3]) * 100",
  ["Q4 total = 55 + 38 + 32.", "Total = 125.", "55 / 125."],
  "Q4 total = 125 thousand.\nHatchback share = 55 / 125 x 100 = 44%.",
  "55 / 125 = 0.44.",
  {1: "Took 55 thousand as 55%.",
   2: "Assumed the three types share equally.",
   3: "Worked out the SUV share (32 / 125)."})

Q("m", D, "What was the average quarterly production of SUVs (thousand)?",
  ["26.25", "35", "26.5", "105"], "sum(series('SUV')) / 4",
  ["Add the four SUV bars.", "20 + 25 + 28 + 32 = 105.", "105 / 4."],
  "SUV total = 105.\nAverage = 105 / 4 = 26.25 thousand.",
  "105 / 4 = 26.25.",
  {1: "Divided by 3 (the number of car types) instead of 4 quarters.",
   2: "Averaged only the two middle quarters.",
   3: "Gave the yearly total."})

Q("h", D, "A hatchback sells for ₹6 lakh, a sedan for ₹9 lakh and an SUV for ₹14 lakh. Which type earned the plant "
  "the most money over the year?",
  ["SUV", "Hatchback", "Sedan", "Hatchback and sedan earned the same"],
  "max(['Hatchback', 'Sedan', 'SUV'], key=lambda n: sum(series(n)) * {'Hatchback': 6, 'Sedan': 9, 'SUV': 14}[n])",
  ["Yearly units: hatchback 190, sedan 135, SUV 105 (thousand).", "Value = units x price.", "190 x 6, 135 x 9, 105 x 14."],
  "Yearly units (thousand): hatchback 190, sedan 135, SUV 105.\nValue (thousand x ₹ lakh): hatchback 1,140, sedan 1,215, SUV 1,470.\n"
  "SUVs earned the most.",
  "Fewer units can still win when the price is much higher: 105 x 14 beats 135 x 9.",
  {1: "Hatchbacks sold the most units, but at the lowest price.",
   2: "Sedans come second, 1,215 against the SUVs' 1,470.",
   3: "Hatchbacks (1,140) and sedans (1,215) are not equal."})

# ---------------------------------------------------------------- 16. a student's day (pie, hours)

D = C("pie", "How Sneha, a second-year student in Nagpur, spends a weekday (24 hours)",
      ["Sleep", "College", "Self-study", "Travel", "Leisure", "Others"], [("Hours", [8, 7, 3, 2, 2.5, 1.5])],
      unit="hours")

Q("e", D, "What is the central angle of the Sleep slice?",
  ["120°", "96°", "8°", "105°"], "series()[0] / 24 * 360",
  ["The whole day is 360°.", "Each hour is 15°.", "8 x 15."],
  "Angle = 8 / 24 x 360 = 120°.",
  "360 / 24 = 15° per hour.",
  {1: "Took 12° per hour instead of 15°.",
   2: "Took the hours as degrees.",
   3: "Read the College slice (7 hours)."})

Q("e", D, "What percent of the day does Sneha spend sleeping and at college together?",
  ["62.5%", "15%", "60%", "50%"], "(series()[0] + series()[1]) / 24 * 100",
  ["Sleep + college = 15 hours.", "15 out of 24.", "15 / 24 = 0.625."],
  "15 / 24 x 100 = 62.5%.",
  "15/24 = 5/8 = 62.5%.",
  {1: "Wrote 15 hours as 15%.",
   2: "Divided by 25 instead of 24.",
   3: "Thought the two big slices make half the pie."})

Q("m", D, "What is the ratio of Sneha's self-study time to her leisure time?",
  ["6:5", "5:6", "3:2", "7:3"], "(series()[2], series()[4])",
  ["Self-study 3 hours, leisure 2.5 hours.", "3 : 2.5.", "Double both."],
  "3 : 2.5 = 6 : 5.",
  "Double to clear the half: 6 : 5.",
  {1: "Wrote leisure to self-study.",
   2: "Read leisure as 2 hours.",
   3: "Compared college with self-study (7 : 3)."})

Q("m", D, "On this pattern, how many hours does Sneha spend travelling over 30 weekdays?",
  ["60", "75", "48", "90"], "30 * series()[3]",
  ["Travel is 2 hours a day.", "Over 30 days.", "2 x 30."],
  "2 hours x 30 = 60 hours.",
  "One slice times 30.",
  {1: "Used the leisure slice (2.5 hours).",
   2: "Multiplied by 24 instead of 30.",
   3: "Used the self-study slice (3 hours)."})

Q("h", D, "Sneha cuts her sleep to 7 hours and her leisure to 2 hours, and adds the time saved to self-study. What "
  "will the central angle of the Self-study slice be?",
  ["67.5°", "45°", "60°", "52.5°"], "(series()[2] + (series()[0] - 7) + (series()[4] - 2)) / 24 * 360",
  ["She saves 1 hour of sleep and half an hour of leisure.", "Self-study becomes 4.5 hours.", "4.5 x 15°."],
  "Saved = 1 + 0.5 = 1.5 hours.\nSelf-study = 3 + 1.5 = 4.5 hours.\nAngle = 4.5 x 15 = 67.5°.",
  "Each hour is 15°: the slice grows by 1.5 x 15 = 22.5° from 45°.",
  {1: "Gave the old angle.",
   2: "Moved only the hour of sleep.",
   3: "Moved only the half hour of leisure."})

# ---------------------------------------------------------------- 17. town population (line)

D = C("line", "Population of a town in Karnataka at each census", ["1971", "1981", "1991", "2001", "2011", "2021"],
      [("Population", [50, 60, 75, 90, 117, 140.4])], x="Census year", y="Population (thousand)", unit="thousand")

Q("e", D, "By how many thousand did the population grow from 1981 to 1991?",
  ["15", "10", "25", "27"], "series()[2] - series()[1]",
  ["1981: 60; 1991: 75.", "Subtract.", "75 - 60."],
  "75 - 60 = 15 thousand.",
  "One step on the line.",
  {1: "Read the 1971 to 1981 step.",
   2: "Measured from 1971 to 1991.",
   3: "Read the 2001 to 2011 step."})

Q("e", D, "In which census year did the population first pass one lakh?",
  ["2011", "2001", "2021", "1991"], "next(labels[i] for i in range(6) if series()[i] * 1000 > 100000)",
  ["One lakh is 100 thousand.", "2001: 90 thousand.", "2011: 117 thousand."],
  "One lakh = 100 thousand. 2001 was 90; 2011 was 117. The first census above one lakh is 2011.",
  "Look for the first point above 100 on the scale.",
  {1: "2001 is 90 thousand, still below one lakh.",
   2: "2021 is above one lakh, but 2011 got there first.",
   3: "1991 is only 75 thousand."})

Q("m", D, "By what percent did the population grow from 2001 to 2011?",
  ["30%", "27%", "23.08%", "20%"], "(series()[4] - series()[3]) / series()[3] * 100",
  ["2001 is the base: 90.", "Rise = 27.", "27 / 90."],
  "Rise = 117 - 90 = 27.\nPercent = 27 / 90 x 100 = 30%.",
  "27 / 90 = 3 / 10.",
  {1: "Wrote the rise of 27 thousand as 27%.",
   2: "Divided the rise by 2011's figure (27 / 117).",
   3: "Read the 2011 to 2021 growth."})

Q("m", D, "By what percent did the town's population grow from 1971 to 2011?",
  ["134%", "234%", "67%", "57.26%"], "(series()[4] - series()[0]) / series()[0] * 100",
  ["1971: 50; 2011: 117.", "Rise = 67.", "67 / 50."],
  "Rise = 117 - 50 = 67.\nPercent = 67 / 50 x 100 = 134%.",
  "On a base of 50, double the rise: 67 x 2 = 134.",
  {1: "Gave 2011 as a percent of 1971, not the growth.",
   2: "Wrote the rise of 67 thousand as 67%.",
   3: "Divided the rise by 2011's figure (67 / 117)."})

Q("h", D, "If the town grows from 2021 to 2031 at the average of its last two decadal growth rates, what will its "
  "population be in 2031 (thousand)?",
  ["175.5", "168.48", "182.52", "163.8"],
  "series()[5] * (1 + ((series()[4] / series()[3] - 1) + (series()[5] / series()[4] - 1)) / 2)",
  ["Growth 2001 to 2011 = 30%.", "Growth 2011 to 2021 = 23.4 / 117 = 20%.", "Average 25%: 140.4 x 1.25."],
  "2001 to 2011: 27 / 90 = 30%.\n2011 to 2021: 23.4 / 117 = 20%.\nAverage = 25%.\n2031 = 140.4 x 1.25 = 175.5 thousand.",
  "A quarter of 140.4 is 35.1; add it on.",
  {1: "Used only the last decade's 20%.",
   2: "Used only the 30% of 2001 to 2011.",
   3: "Added the last decade's rise in number (23.4) again."})

# ---------------------------------------------------------------- 18. monsoon rainfall (bar, two series)

D = C("bar", "Monsoon rainfall in Wayanad district, actual against normal", ["June", "July", "August", "September"],
      [("Actual", [660, 735, 340, 270]), ("Normal", [600, 700, 400, 300])], x="Month", y="Rainfall (mm)", unit="mm")

Q("e", D, "In which months was the rainfall below normal?",
  ["August and September", "June and July", "Only September", "Only August"],
  "' and '.join(labels[i] for i in range(4) if series('Actual')[i] < series('Normal')[i])",
  ["Compare the two bars in each month.", "August: 340 against 400.", "September: 270 against 300."],
  "June and July were above normal. August (340 < 400) and September (270 < 300) were below.",
  "Look for the months where the actual bar is the shorter one.",
  {1: "Picked the months that were above normal.",
   2: "Missed August.",
   3: "Missed September."})

Q("e", D, "By how many mm did June's rainfall exceed the normal?",
  ["60", "35", "1,260", "40"], "series('Actual')[0] - series('Normal')[0]",
  ["June actual 660, normal 600.", "Subtract.", "660 - 600."],
  "660 - 600 = 60 mm above normal.",
  "One month, two bars.",
  {1: "Read July's excess (735 - 700).",
   2: "Added the two bars.",
   3: "Read a month that was below normal."})

Q("m", D, "By what percent was August's rainfall below normal?",
  ["15%", "17.65%", "60%", "85%"], "(series('Normal')[2] - series('Actual')[2]) / series('Normal')[2] * 100",
  ["The normal (400) is the base.", "Shortfall = 60 mm.", "60 / 400."],
  "Shortfall = 400 - 340 = 60 mm.\nPercent = 60 / 400 x 100 = 15%.",
  "60 / 400 = 15 / 100.",
  {1: "Divided the shortfall by the actual rainfall (60 / 340).",
   2: "Wrote the 60 mm shortfall as 60%.",
   3: "Gave the actual as a percent of normal."})

Q("m", D, "How did the season's total rainfall compare with the season's normal total?",
  ["0.25% above normal", "0.25% below normal", "5% above normal", "2.5% above normal"],
  "(sum(series('Actual')) - sum(series('Normal'))) / sum(series('Normal')) * 100",
  ["Add each series.", "Actual 2,005 mm; normal 2,000 mm.", "5 / 2,000."],
  "Actual = 660 + 735 + 340 + 270 = 2,005 mm.\nNormal = 600 + 700 + 400 + 300 = 2,000 mm.\n"
  "Difference = +5 mm = 5 / 2,000 x 100 = 0.25% above normal.",
  "The two wet months and two dry months nearly cancel: +60 +35 -60 -30 = +5.",
  {1: "Got the size right but the direction wrong; actual is above the normal.",
   2: "Wrote the 5 mm surplus as 5%.",
   3: "Slipped a decimal place."},
  values=[F(1, 4), F(-1, 4), 5, F(5, 2)])

Q("h", D, "If September had received exactly its normal rainfall, by what percent would the season's total have been "
  "above the normal total?",
  ["1.75%", "1.5%", "0.25%", "1.72%"],
  "(sum(series('Actual')) - series('Actual')[3] + series('Normal')[3] - sum(series('Normal'))) / sum(series('Normal')) * 100",
  ["September would gain 30 mm.", "Actual total becomes 2,035.", "35 / 2,000."],
  "New actual total = 2,005 - 270 + 300 = 2,035 mm.\nAbove normal by 35 mm = 35 / 2,000 x 100 = 1.75%.",
  "Surplus goes from +5 to +35 mm on 2,000.",
  {1: "Counted only the 30 mm added to September and forgot the existing 5 mm surplus.",
   2: "Gave the actual surplus, without the change to September.",
   3: "Divided 35 by the new actual total (2,035) instead of the normal."})

# ---------------------------------------------------------------- 19. municipal election (pie, percent)

D = C("pie", "Vote share in a municipal ward election (2,50,000 votes cast)",
      ["Party A", "Party B", "Party C", "Independents", "NOTA"], [("Vote share", [38, 32, 18, 8, 4])], unit="%")

Q("e", D, "How many votes did Party B get?",
  ["80,000", "32,000", "95,000", "8,000"], "250000 * series()[1] / 100",
  ["Party B has 32%.", "32% of 2,50,000.", "1% is 2,500."],
  "32% of 2,50,000 = 80,000 votes.",
  "1% = 2,500 votes; 32 x 2,500 = 80,000.",
  {1: "Took 32% of 1,00,000 instead of 2,50,000.",
   2: "Read Party A's slice.",
   3: "Slipped a zero."})

Q("e", D, "By how many votes did Party A beat Party B?",
  ["15,000", "6,000", "1,75,000", "45,000"], "250000 * (series()[0] - series()[1]) / 100",
  ["The gap is 38% - 32% = 6%.", "6% of 2,50,000.", "6 x 2,500."],
  "Gap = 6% of 2,50,000 = 15,000 votes.",
  "1% = 2,500, so 6% = 15,000.",
  {1: "Took 6% of 1,00,000.",
   2: "Added the two parties' votes.",
   3: "Gave Party C's votes."})

Q("m", D, "What is the central angle of Party C's slice?",
  ["64.8°", "18°", "72°", "6.48°"], "360 * series()[2] / 100",
  ["Party C has 18%.", "18% of 360°.", "18 x 3.6."],
  "Angle = 18 x 3.6 = 64.8°.",
  "Each 1% is 3.6°.",
  {1: "Took the percent as the angle.",
   2: "Took each 1% as 4°.",
   3: "Slipped a decimal place."})

Q("m", D, "If three quarters of the votes that went to Independents had gone to Party B instead, how many votes "
  "would Party B have had?",
  ["95,000", "1,00,000", "85,000", "15,000"], "250000 * series()[1] / 100 + F(3, 4) * 250000 * series()[3] / 100",
  ["Independents got 8% = 20,000 votes.", "Three quarters of 20,000 = 15,000.", "80,000 + 15,000."],
  "Independents = 8% of 2,50,000 = 20,000.\nThree quarters = 15,000.\nParty B = 80,000 + 15,000 = 95,000.",
  "B would draw level with Party A at 95,000.",
  {1: "Moved all of the Independents' votes.",
   2: "Moved only one quarter.",
   3: "Gave only the votes moved."})

Q("h", D, "Turnout was 62.5% of the ward's registered voters. How many registered voters did not vote for Party A "
  "(including those who did not vote at all)?",
  ["3,05,000", "1,55,000", "1,50,000", "2,48,000"], "250000 / F(625, 1000) - 250000 * series()[0] / 100",
  ["Registered voters = 2,50,000 / 0.625.", "That is 4,00,000.", "Party A got 95,000."],
  "Registered = 2,50,000 / 0.625 = 4,00,000.\nParty A = 38% of 2,50,000 = 95,000.\nNot for A = 4,00,000 - 95,000 = 3,05,000.",
  "0.625 = 5/8, so registered = 2,50,000 x 8/5 = 4,00,000.",
  {1: "Counted only the votes cast for others and left out the non-voters.",
   2: "Counted only the non-voters.",
   3: "Took 62% of the 4,00,000 registered voters, mixing up the turnout figure with the answer."})

# ---------------------------------------------------------------- 20. runs per over (line, two series)

D = C("line", "Runs per over in the first ten overs of a league match", ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
      [("Kaveri XI", [6, 10, 8, 12, 7, 9, 11, 5, 14, 8]), ("Godavari XI", [9, 4, 12, 6, 10, 15, 3, 8, 9, 11])],
      x="Over", y="Runs in the over")

Q("e", D, "In which over did Godavari XI score the most runs?",
  ["Over 6", "Over 9", "Over 3", "Over 10"], "'Over ' + labels[series('Godavari XI').index(max(series('Godavari XI')))]",
  ["Follow the Godavari XI line.", "Its highest point is 15.", "That is over 6."],
  "Godavari XI's best over was the 6th, with 15 runs.",
  "Find the highest point on that team's line.",
  {1: "Over 9 was Kaveri XI's best over, not Godavari XI's.",
   2: "Over 3 (12 runs) is Godavari XI's second best.",
   3: "Over 10 brought 11 runs."})

Q("e", D, "What was Kaveri XI's score after five overs?",
  ["43", "41", "36", "90"], "sum(series('Kaveri XI')[:5])",
  ["Add the first five overs.", "6 + 10 + 8 + 12 + 7.", "43."],
  "6 + 10 + 8 + 12 + 7 = 43.",
  "Add as you go: 6, 16, 24, 36, 43.",
  {1: "Added Godavari XI's first five overs.",
   2: "Stopped after four overs.",
   3: "Added all ten overs."})

Q("m", D, "In how many of the ten overs did Kaveri XI score more runs than Godavari XI?",
  ["4", "6", "5", "3"], "sum(1 for a, b in zip(series('Kaveri XI'), series('Godavari XI')) if a > b)",
  ["Compare the two lines over by over.", "Kaveri XI is ahead in overs 2, 4, 7 and 9.", "Count them."],
  "Kaveri XI ahead: over 2 (10 v 4), 4 (12 v 6), 7 (11 v 3), 9 (14 v 9). That is 4 overs.",
  "Count the overs where the Kaveri point is above the Godavari point.",
  {1: "Counted the overs where Godavari XI was ahead.",
   2: "Counted a close over, such as over 8 (5 against 8), as a Kaveri XI win.",
   3: "Missed one of the four."})

Q("m", D, "What was Godavari XI's run rate (runs per over) in overs 6 to 10?",
  ["9.2", "8.7", "9.4", "7.67"], "sum(series('Godavari XI')[5:10]) / 5",
  ["Overs 6 to 10: 15, 3, 8, 9, 11.", "Total = 46.", "46 / 5."],
  "15 + 3 + 8 + 9 + 11 = 46 runs in 5 overs.\nRun rate = 46 / 5 = 9.2.",
  "46 / 5 = 9.2.",
  {1: "Worked out the run rate for all ten overs (87 / 10).",
   2: "Worked out Kaveri XI's rate for overs 6 to 10 (47 / 5).",
   3: "Divided by 6 overs instead of 5."})

Q("h", D, "At the end of how many of the ten overs was Godavari XI ahead of Kaveri XI on total runs so far?",
  ["3", "6", "2", "4"],
  "sum(1 for k in range(1, 11) if sum(series('Godavari XI')[:k]) > sum(series('Kaveri XI')[:k]))",
  ["Keep running totals for both teams.", "Kaveri: 6, 16, 24, 36, 43, 52, ...; Godavari: 9, 13, 25, 31, 41, 56, ...",
   "Godavari leads after overs 1, 3 and 6."],
  "Running totals (Kaveri, Godavari):\n1: 6, 9\n2: 16, 13\n3: 24, 25\n4: 36, 31\n5: 43, 41\n6: 52, 56\n7: 63, 59\n8: 68, 67\n"
  "9: 82, 76\n10: 90, 87\nGodavari XI was ahead after overs 1, 3 and 6: 3 times.",
  "The question is about totals so far, not runs in each over; a big over can swing the lead.",
  {1: "Counted the overs where Godavari XI scored more in that over, not on total.",
   2: "Missed the narrow one-run lead after over 3.",
   3: "Counted over 8, where Godavari XI was one run behind."})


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
