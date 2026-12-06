"""Simple and compound interest: 40 easy, 40 medium, 20 hard.

Every question is written with the right option first; the builder's --balance spreads the answers.
Q() fills the common keys; "similar" links each question to its neighbours in the same level.
"""

from fractions import Fraction as F

QUESTIONS = []


def Q(level, text, options, check, hints, solution, shortcut, wrongs, seconds=None, mistake=1, **extra):
    q = {
        "level": level,
        "text": text,
        "options": options,
        "answer": 0,
        "check": check,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrongs[mistake - 1]},
        "distractors": {1: wrongs[0], 2: wrongs[1], 3: wrongs[2]},
    }
    if seconds:
        q["seconds"] = seconds
    q.update(extra)
    QUESTIONS.append(q)


# ---------------------------------------------------------------------------------------------------------------- easy

Q("easy",
  "Meena deposits ₹5,000 in a post office scheme that pays **8%** simple interest per year. How much interest does "
  "she earn in 3 years?",
  ["₹1,200", "₹400", "₹6,200", "₹1,298.56"],
  "F(5000 * 8 * 3, 100)",
  ["Simple interest = Principal x Rate x Time / 100.", "One year's interest is 8% of ₹5,000 = ₹400.",
   "Three years of ₹400 each."],
  "SI = 5000 x 8 x 3 / 100 = ₹1,200.",
  "8% for 3 years is 24% in all; 24% of ₹5,000 = ₹1,200.",
  ["Stopped after one year's interest (₹400).",
   "Gave the amount (principal + interest), not the interest.",
   "Used compound interest instead of simple interest."])

Q("easy",
  "Ravi borrows ₹12,000 from a cooperative bank at **6%** per annum simple interest. What total amount must he repay "
  "after 4 years?",
  ["₹14,880", "₹2,880", "₹12,720", "₹15,149.72"],
  "12000 + F(12000 * 6 * 4, 100)",
  ["First find the interest, then add the loan.", "Interest = 12000 x 6 x 4 / 100.",
   "Interest is ₹2,880; add it to ₹12,000."],
  "SI = 12000 x 6 x 4 / 100 = ₹2,880.\nAmount = 12000 + 2880 = ₹14,880.",
  "Amount = P(1 + RT/100) = 12000 x 1.24 = ₹14,880.",
  ["Gave only the interest, forgetting to add the loan amount.",
   "Added only one year's interest (₹720).",
   "Compounded the interest every year instead of simple interest."])

Q("easy",
  "A sum of ₹8,000 earns ₹1,920 as simple interest in 4 years. What is the rate of interest per annum?",
  ["6%", "24%", "96%", "0.06%"],
  "F(1920 * 100, 8000 * 4)",
  ["Rate = SI x 100 / (Principal x Time).", "Interest per year = 1920 / 4 = ₹480.", "₹480 out of ₹8,000 is what percent?"],
  "R = 1920 x 100 / (8000 x 4) = 192000 / 32000 = 6%.",
  "Yearly interest ₹480; 480/8000 = 0.06 = 6%.",
  ["Did not divide by the 4 years: 1920/8000 = 24% is the total over 4 years.",
   "Multiplied by the time instead of dividing by it.",
   "Got 0.06 and wrote it as a percent without multiplying by 100."])

Q("easy",
  "In how many years will ₹4,500 earn ₹1,350 as simple interest at **7.5%** per annum?",
  ["4 years", "3 years", "30 years", "25 years"],
  "F(1350 * 100) / (4500 * F(15, 2))",
  ["Time = SI x 100 / (Principal x Rate).", "One year's interest is 7.5% of ₹4,500 = ₹337.50.",
   "How many ₹337.50s make ₹1,350?"],
  "T = 1350 x 100 / (4500 x 7.5) = 135000 / 33750 = 4 years.",
  "Yearly interest ₹337.50; 1350 / 337.50 = 4.",
  ["Read 1350/4500 = 0.3 as 3 years.",
   "Forgot to divide by the rate: 1350 x 100 / 4500 = 30.",
   "Turned the formula upside down: 4500 x 7.5 / 1350 = 25."])

Q("easy",
  "Kiran paid ₹2,160 as simple interest on a two-wheeler loan taken for 3 years at **9%** per annum. How much did he "
  "borrow?",
  ["₹8,000", "₹24,000", "₹72,000", "₹10,160"],
  "F(2160 * 100, 9 * 3)",
  ["Principal = SI x 100 / (Rate x Time).", "Rate x Time = 9 x 3 = 27.", "2160 x 100 / 27."],
  "P = 2160 x 100 / (9 x 3) = 216000 / 27 = ₹8,000.",
  "27% of the loan is ₹2,160, so 1% is ₹80 and the loan is ₹8,000.",
  ["Forgot the 3 years: 2160 x 100 / 9.",
   "Forgot the rate: 2160 x 100 / 3.",
   "Added the interest to the loan, giving the total repaid."])

Q("easy",
  "A shopkeeper takes a loan of ₹15,000 at **10%** per annum simple interest for 9 months. Find the interest.",
  ["₹1,125", "₹13,500", "₹1,500", "₹16,125"],
  "15000 * F(10, 100) * F(9, 12)",
  ["Time must be in years.", "9 months = 9/12 = 3/4 year.", "A full year gives ₹1,500; take 3/4 of it."],
  "T = 9/12 year.\nSI = 15000 x 10 x (3/4) / 100 = ₹1,125.",
  "One year = ₹1,500, so 9 months = 1500 x 3/4 = ₹1,125.",
  ["Used 9 years instead of 9 months.",
   "Took a full year's interest.",
   "Gave the amount repaid, not the interest."])

Q("easy",
  "₹7,300 is lent at **10%** per annum simple interest for 73 days. Taking a year as 365 days, find the interest.",
  ["₹146", "₹730", "₹53,290", "₹14,600"],
  "7300 * F(10, 100) * F(73, 365)",
  ["Write 73 days as a fraction of a year.", "73/365 = 1/5 of a year.", "A full year gives ₹730; take one fifth."],
  "T = 73/365 = 1/5 year.\nSI = 7300 x 10 x (1/5) / 100 = ₹146.",
  "73 days is exactly 1/5 of a year: 730 / 5 = ₹146.",
  ["Took a whole year's interest.",
   "Used 73 years instead of 73 days.",
   "Forgot to divide by 100 for the percent."])

Q("easy",
  "A sum of money doubles itself in 8 years at simple interest. What is the rate of interest per annum?",
  ["12.5%", "25%", "6.25%", "9.05%"],
  "F(100, 8)",
  ["Doubling means the interest equals the principal.", "So the total interest is 100% of the sum in 8 years.",
   "100% / 8 years."],
  "Interest = P in 8 years, so 8R = 100 and R = 12.5%.",
  "Rate for doubling at SI = 100 / years = 100/8 = 12.5%.",
  ["Took doubling to mean interest of 2 times the sum (200% / 8).",
   "Took the interest as half the sum (50% / 8).",
   "Worked it out as compound interest instead of simple interest."])

Q("easy",
  "At simple interest, a fixed deposit grows to **three times** its value in 10 years. What is the annual rate?",
  ["20%", "30%", "10%", "11.6%"],
  "F(200, 10)",
  ["Three times the sum means the interest is twice the sum.", "So the interest is 200% of the sum.",
   "Spread 200% over 10 years."],
  "Amount = 3P, so SI = 2P.\n10R = 200, so R = 20%.",
  "(n - 1) x 100 / T = 2 x 100 / 10 = 20%.",
  ["Took the interest as 3 times the sum instead of 2 times.",
   "Took the interest as equal to the sum (that is doubling, not tripling).",
   "Used compound growth instead of simple interest."])

Q("easy",
  "Find the compound interest on ₹10,000 for 2 years at **10%** per annum, compounded annually.",
  ["₹2,100", "₹2,000", "₹12,100", "₹1,000"],
  "10000 * (F(11, 10) ** 2 - 1)",
  ["In the second year, interest is also earned on the first year's interest.", "After year 1 the amount is ₹11,000.",
   "Year 2 interest is 10% of ₹11,000 = ₹1,100."],
  "Year 1: ₹1,000 interest, amount ₹11,000.\nYear 2: ₹1,100 interest, amount ₹12,100.\nCI = 12100 - 10000 = ₹2,100.",
  "At 10% for 2 years, CI = 21% of the sum: 2100.",
  ["Worked out simple interest (₹1,000 each year).",
   "Gave the amount, not the interest.",
   "Gave only one year's interest."])

Q("easy",
  "Sunita invests ₹5,000 at **20%** per annum compound interest, compounded annually. What will her investment be "
  "worth after 2 years?",
  ["₹7,200", "₹7,000", "₹2,200", "₹6,000"],
  "5000 * F(6, 5) ** 2",
  ["Amount = P(1 + R/100)^n.", "1.2 x 1.2 = 1.44.", "5000 x 1.44."],
  "Amount = 5000 x 1.2 x 1.2 = 5000 x 1.44 = ₹7,200.",
  "20% then 20% again is a 44% rise: 5000 + 2200 = ₹7,200.",
  ["Used simple interest: 5000 + 2 x 1000.",
   "Gave only the interest earned.",
   "Stopped after one year."])

Q("easy",
  "What is the difference between compound interest and simple interest on ₹20,000 for 2 years at **5%** per annum?",
  ["₹50", "₹100", "₹2,050", "₹25"],
  "20000 * F(5, 100) ** 2",
  ["For 2 years the difference is only the interest earned on the first year's interest.",
   "First year's interest = ₹1,000.", "5% of ₹1,000."],
  "SI = 2000.\nCI = 20000 x (1.05^2 - 1) = 2050.\nDifference = ₹50.",
  "Difference for 2 years = P(R/100)^2 = 20000 x 0.0025 = ₹50.",
  ["Doubled the correct formula P(R/100)^2.",
   "Gave the compound interest itself, not the difference.",
   "Halved the formula P(R/100)^2."])

Q("easy",
  "₹8,000 is invested for 1 year at **10%** per annum, compounded half-yearly. Find the compound interest.",
  ["₹820", "₹800", "₹1,680", "₹8,820"],
  "8000 * (F(21, 20) ** 2 - 1)",
  ["Half-yearly: halve the rate and double the number of periods.", "5% for 2 half-years.",
   "8000 x 1.05 x 1.05 - 8000."],
  "Rate per half-year = 5%, periods = 2.\nAmount = 8000 x 1.05^2 = 8820.\nCI = ₹820.",
  "10% compounded half-yearly is 10.25% a year: 10.25% of 8000 = ₹820.",
  ["Compounded annually, ignoring the half-yearly part.",
   "Used 10% per half-year instead of 5%.",
   "Gave the amount, not the interest."])

Q("easy",
  "A moneylender in a village charges ₹1.50 per ₹100 per month as simple interest. What is the interest on "
  "₹20,000 for 6 months?",
  ["₹1,800", "₹300", "₹180", "₹3,600"],
  "20000 * F(3, 200) * 6",
  ["₹1.50 per ₹100 per month is 1.5% a month.", "One month's interest on ₹20,000 is ₹300.", "Six months of ₹300."],
  "Monthly interest = 1.5% of 20000 = ₹300.\nFor 6 months = ₹1,800.",
  "1.5% x 6 = 9% of ₹20,000 = ₹1,800.",
  ["Gave one month's interest only.",
   "Put the decimal point in the wrong place.",
   "Counted 12 months instead of 6."])

Q("easy",
  "Asha puts ₹6,000 at **7%** simple interest and Bala puts ₹7,000 at **6%** simple interest, both for 3 years. "
  "How much more interest does Bala earn than Asha?",
  ["₹0", "₹390", "₹1,260", "₹130"],
  "F(7000 * 6 * 3, 100) - F(6000 * 7 * 3, 100)",
  ["Work out each person's interest separately.", "Asha: 6000 x 7% = ₹420 a year. Bala: 7000 x 6% = ₹420 a year.",
   "Compare the two totals."],
  "Asha: 6000 x 7 x 3 / 100 = ₹1,260.\nBala: 7000 x 6 x 3 / 100 = ₹1,260.\nThe difference is ₹0.",
  "6000 x 7 and 7000 x 6 are both 42,000, so the interests are equal.",
  ["Paired the amounts with the wrong rates (7000 at 7% and 6000 at 6%).",
   "Gave each person's interest, not the difference.",
   "Paired the wrong rates and took only one year."])

Q("easy",
  "A bank pays ₹450 as one year's simple interest on a deposit at **9%** per annum. How much is the deposit?",
  ["₹5,000", "₹4,050", "₹40.50", "₹50,000"],
  "F(450 * 100, 9)",
  ["9% of the deposit is ₹450.", "So 1% of the deposit is 450 / 9.", "1% is ₹50; the whole is 100 times that."],
  "P = 450 x 100 / (9 x 1) = ₹5,000.",
  "450 / 9 = 50 per 1%, so 100% = ₹5,000.",
  ["Multiplied 450 by 9 instead of dividing.",
   "Took 9% of ₹450 instead of working backwards.",
   "Slipped a zero: wrote 4,50,000 / 9."])

Q("easy",
  "A sum amounts to ₹6,500 in 3 years at simple interest, and the interest earned is ₹1,500. What is the rate per "
  "annum?",
  ["10%", "7.69%", "30%", "43.33%"],
  "F(1500 * 100, 5000 * 3)",
  ["First find the principal: amount minus interest.", "Principal = ₹5,000.", "R = 1500 x 100 / (5000 x 3)."],
  "P = 6500 - 1500 = 5000.\nR = 1500 x 100 / (5000 x 3) = 10%.",
  "₹500 a year on ₹5,000 is 10%.",
  ["Used the amount ₹6,500 as the principal.",
   "Forgot to divide by the 3 years.",
   "Used the amount ₹6,500 in place of the interest."])

Q("easy",
  "What is the compound interest on ₹15,000 for **1 year** at **7%** per annum, compounded annually?",
  ["₹1,050", "₹1,068.38", "₹2,173.50", "₹16,050"],
  "15000 * F(7, 100)",
  ["Over one year with yearly compounding, there is only one round of interest.",
   "So CI for 1 year equals SI for 1 year.", "7% of ₹15,000."],
  "With annual compounding, one year has one interest round: 15000 x 7/100 = ₹1,050.",
  "CI = SI for the first year when compounding is yearly.",
  ["Compounded half-yearly though the question says annually.",
   "Worked out 2 years of compound interest.",
   "Gave the amount, not the interest."])

Q("easy",
  "Gopal leaves ₹1,000 in a savings bond for 3 years. The bond adds **10%** interest at the end of each year, and the interest stays in. How much interest has he earned in all?",
  ["₹331", "₹300", "₹1,331", "₹310"],
  "1000 * (F(11, 10) ** 3 - 1)",
  ["Amount = 1000 x 1.1 x 1.1 x 1.1.", "1.1^3 = 1.331.", "Take away the principal."],
  "Year 1: 1100. Year 2: 1210. Year 3: 1331.\nCI = 1331 - 1000 = ₹331.",
  "Interest each year: 100, 110, 121; total ₹331.",
  ["Used simple interest for 3 years.",
   "Gave the amount, not the interest.",
   "Added interest on interest only once (₹300 + ₹10)."])

Q("easy",
  "A fixed deposit of ₹30,000 pays out ₹2,400 interest at the end of every year (the interest is not added to the "
  "deposit). What is the annual rate?",
  ["8%", "12.5%", "80%", "7.41%"],
  "F(2400 * 100, 30000)",
  ["Interest paid out each year is simple interest.", "Rate = yearly interest / deposit x 100.", "2400 / 30000."],
  "R = 2400 x 100 / 30000 = 8%.",
  "₹30,000 has 300 hundreds; ₹2,400 / 300 = ₹8 per ₹100, which is 8%.",
  ["Divided the deposit by the interest (30000/2400).",
   "Put the decimal in the wrong place.",
   "Divided by deposit plus interest (₹32,400)."])

Q("easy",
  "In how many months will ₹6,000 earn ₹540 at **12%** per annum simple interest?",
  ["9 months", "0.75 months", "7.5 months", "18 months"],
  "F(540 * 100, 6000 * 12) * 12",
  ["First find the time in years.", "T = 540 x 100 / (6000 x 12) = 0.75 year.", "Change 0.75 year into months."],
  "T = 540 x 100 / (6000 x 12) = 0.75 year = 0.75 x 12 = 9 months.",
  "Monthly interest = 1% of 6000 = ₹60; 540 / 60 = 9 months.",
  ["Stopped at 0.75 (years) and wrote it as months.",
   "Read 0.75 year as 7.5 months.",
   "Used half the rate, as if 12% were for 2 years."])

Q("easy",
  "A credit society charges interest at **1 paisa per rupee per month** (simple interest). What is this rate per "
  "annum?",
  ["12%", "1%", "100%", "1.2%"],
  "F(1, 100) * 12 * 100",
  ["1 paisa per rupee is 1 rupee per 100 rupees.", "That is 1% per month.", "Twelve months in a year."],
  "1 paisa per ₹1 = 1% per month.\nPer annum = 1% x 12 = 12%.",
  "Paise per rupee per month x 12 gives the yearly percent.",
  ["Gave the monthly rate, not the yearly rate.",
   "Confused 1 paisa per rupee with 1 rupee per rupee.",
   "Multiplied 0.1 by 12 after a decimal slip."])

Q("easy",
  "Lakshmi takes a gold loan of ₹45,000 at **11%** per annum simple interest for 2 years. How much interest does she "
  "pay?",
  ["₹9,900", "₹4,950", "₹54,900", "₹10,444.50"],
  "F(45000 * 11 * 2, 100)",
  ["SI = P x R x T / 100.", "One year's interest is 11% of ₹45,000 = ₹4,950.", "Double it."],
  "SI = 45000 x 11 x 2 / 100 = ₹9,900.",
  "22% of 45,000 = 9,900.",
  ["Took one year's interest only.",
   "Gave the total repaid, not the interest.",
   "Compounded yearly instead of simple interest."])

Q("easy",
  "A bank offers **10%** per annum compounded half-yearly. What is the effective annual rate of interest?",
  ["10.25%", "10%", "20%", "10.5%"],
  "(F(21, 20) ** 2 - 1) * 100",
  ["Take ₹100 for one year.", "5% per half-year for 2 half-years.", "100 x 1.05 x 1.05 = 110.25."],
  "₹100 grows to 100 x 1.05^2 = 110.25 in a year, so the effective rate is 10.25%.",
  "Effective rate = 5 + 5 + (5 x 5)/100 = 10.25%.",
  ["Ignored the half-yearly compounding.",
   "Doubled the rate because there are two periods.",
   "Took the interest on interest as 0.5 instead of 0.25."])

Q("easy",
  "The same sum is lent for 2 years at **6%** and for 3 years at **5%**, both at simple interest. What is the ratio "
  "of the two interests?",
  ["4:5", "6:5", "2:3", "5:4"],
  "(6 * 2, 5 * 3)",
  ["With the same principal, interest is in the ratio of Rate x Time.", "First: 6 x 2 = 12. Second: 5 x 3 = 15.",
   "Simplify 12:15."],
  "Interest ratio = (6 x 2):(5 x 3) = 12:15 = 4:5.",
  "Same principal, so compare R x T only.",
  ["Compared only the rates.",
   "Compared only the times.",
   "Wrote the ratio the wrong way round."])

Q("easy",
  "At what rate of simple interest does a sum become **1.5 times** itself in 5 years?",
  ["10%", "30%", "50%", "8.45%"],
  "F(50, 5)",
  ["1.5 times means the interest is half the sum.", "Interest = 50% of the sum.", "Spread 50% over 5 years."],
  "SI = 0.5P in 5 years, so 5R = 50 and R = 10%.",
  "Growth of 50% over 5 years at SI is 10% a year.",
  ["Took the interest as 1.5 times the sum (150% / 5).",
   "Stopped at the total 50% instead of the yearly rate.",
   "Used compound growth instead of simple interest."])

Q("easy",
  "A scooter bought for ₹80,000 loses **10%** of its value every year, each time on its value at the start of that "
  "year. What is it worth after 2 years?",
  ["₹64,800", "₹64,000", "₹15,200", "₹72,000"],
  "80000 * F(9, 10) ** 2",
  ["Depreciation works like compound interest, but downwards.", "Value = 80000 x 0.9 x 0.9.", "0.81 x 80000."],
  "After 1 year: 72,000. After 2 years: 72,000 x 0.9 = ₹64,800.",
  "Two 10% falls leave 81%: 0.81 x 80000 = ₹64,800.",
  ["Took 10% of ₹80,000 off twice (a flat ₹8,000 a year).",
   "Gave the total fall in value, not the value.",
   "Stopped after one year."])

Q("easy",
  "₹10,000 is invested at **4%** for the first year and **5%** for the second year, compounded annually. Find the "
  "total compound interest.",
  ["₹920", "₹900", "₹10,920", "₹920.25"],
  "10000 * F(104, 100) * F(105, 100) - 10000",
  ["Apply each year's rate on the amount at the start of that year.", "After year 1: ₹10,400.",
   "Year 2 interest: 5% of ₹10,400 = ₹520."],
  "Year 1: 400, amount 10,400.\nYear 2: 520, amount 10,920.\nCI = ₹920.",
  "Amount = 10000 x 1.04 x 1.05 = 10,920.",
  ["Added simple interest of 4% and 5%.",
   "Gave the amount, not the interest.",
   "Averaged the rates to 4.5% and compounded that."])

Q("easy",
  "A sum amounts to ₹12,100 in 2 years at **10%** per annum compound interest. What was the sum?",
  ["₹10,000", "₹10,083.33", "₹9,680", "₹2,100"],
  "F(12100) / F(11, 10) ** 2",
  ["Amount = P x 1.1 x 1.1.", "1.1 x 1.1 = 1.21.", "12100 / 1.21."],
  "P = 12100 / 1.21 = ₹10,000.",
  "121 is 1.21 x 100, so P = 10,000.",
  ["Divided by 1.2 as if it were simple interest.",
   "Took 20% off the amount.",
   "Gave the interest, not the sum."])

Q("easy",
  "On ₹10,000 at **10%** compound interest (compounded annually), what is the interest for the **second year** alone?",
  ["₹1,100", "₹1,000", "₹2,100", "₹1,210"],
  "10000 * F(11, 10) * F(1, 10)",
  ["The second year's interest is on the amount after year 1.", "After year 1 the amount is ₹11,000.",
   "10% of ₹11,000."],
  "After year 1: 11,000. Interest in year 2 = 10% of 11,000 = ₹1,100.",
  "Each year's interest is 1.1 times the year before: 1000 x 1.1.",
  ["Gave the first year's interest.",
   "Gave the total for both years.",
   "Gave the third year's interest."])

Q("easy",
  "After how many years will the simple interest on a sum be **two-fifths** of the sum, at **8%** per annum?",
  ["5 years", "3.2 years", "20 years", "12.5 years"],
  "F(40, 8)",
  ["Two-fifths is 40% of the sum.", "Each year adds 8%.", "40 / 8."],
  "SI = 40% of P. 8T = 40, so T = 5 years.",
  "Percent needed / yearly percent = 40/8 = 5.",
  ["Multiplied 2/5 by 8.",
   "Divided 8 by 2/5.",
   "Worked as if the interest had to equal the whole sum (100/8)."])

Q("easy",
  "Prakash invests ₹6,000 at **5%** and ₹4,000 at **8%**, both at simple interest. What is his total interest in one "
  "year?",
  ["₹620", "₹650", "₹1,300", "₹680"],
  "F(6000 * 5 + 4000 * 8, 100)",
  ["Work out each part separately.", "5% of 6000 = 300.", "8% of 4000 = 320."],
  "300 + 320 = ₹620.",
  "Total interest = sum of P x R / 100 for each part.",
  ["Averaged the rates to 6.5% on ₹10,000.",
   "Added the rates and applied 13% to ₹10,000.",
   "Swapped the rates between the two parts."])

Q("easy",
  "₹6,250 grows to ₹7,290 in 2 years at compound interest, compounded annually. What is the rate?",
  ["8%", "8.32%", "16.64%", "7.13%"],
  "8",
  ["7290 / 6250 = (1 + R/100)^2.", "7290 / 6250 = 1.1664.", "Which number squared is 1.1664?"],
  "(1 + R/100)^2 = 7290/6250 = 1.1664 = 1.08^2, so R = 8%.",
  "6250 x 1.08 = 6750, 6750 x 1.08 = 7290.",
  ["Treated it as simple interest: 1040 / (6250 x 2).",
   "Did not split the growth over the 2 years.",
   "Divided the interest by the final amount instead of the sum."],
  values=[8, F(832, 100), F(1664, 100), F(713, 100)])

Q("easy",
  "Vikram has an education loan of ₹2,40,000 at **9%** per annum simple interest. How much interest builds up each "
  "month?",
  ["₹1,800", "₹21,600", "₹180", "₹7,200"],
  "F(240000 * 9, 100 * 12)",
  ["First find a year's interest.", "9% of ₹2,40,000 = ₹21,600 a year.", "Share it over 12 months."],
  "Yearly SI = 21,600. Monthly = 21600 / 12 = ₹1,800.",
  "9% a year is 0.75% a month: 0.75% of 2,40,000 = ₹1,800.",
  ["Gave the yearly interest.",
   "Put the decimal point in the wrong place.",
   "Divided the year into quarters instead of months."])

Q("easy",
  "At simple interest, the interest on a sum for 3 years is ₹480. What will the interest be for 5 years at the same "
  "rate?",
  ["₹800", "₹640", "₹960", "₹1,600"],
  "F(480, 3) * 5",
  ["Simple interest is the same every year.", "One year's interest = 480 / 3 = ₹160.", "Five years of ₹160."],
  "Yearly SI = 160. For 5 years = ₹800.",
  "Interest is proportional to time: 480 x 5/3 = 800.",
  ["Added only one more year's interest.",
   "Doubled the 3-year interest.",
   "Multiplied 480 by 5 and divided by 1.5 by mistake."])

Q("easy",
  "For Diwali shopping, Fatima puts ₹3,600 in a scheme for 10 months at **10%** per annum simple interest. What does "
  "she get back at the end?",
  ["₹3,900", "₹300", "₹7,200", "₹3,960"],
  "3600 + 3600 * F(10, 100) * F(10, 12)",
  ["Write 10 months as 10/12 year.", "Interest = 3600 x 10/100 x 10/12.", "Interest is ₹300; add it to the deposit."],
  "SI = 3600 x 0.1 x 10/12 = ₹300.\nAmount = 3600 + 300 = ₹3,900.",
  "A full year gives ₹360; 10 months gives 360 x 10/12 = 300.",
  ["Gave only the interest.",
   "Took 10 years instead of 10 months.",
   "Took a full year's interest."])

Q("easy",
  "₹20,000 is deposited at **8%** per annum compounded **quarterly**. What is the amount after 6 months?",
  ["₹20,808", "₹20,800", "₹23,328", "₹21,648.64"],
  "20000 * F(102, 100) ** 2",
  ["Quarterly: the rate per quarter is 8/4 = 2%.", "6 months = 2 quarters.", "20000 x 1.02 x 1.02."],
  "Amount = 20000 x 1.02^2 = 20000 x 1.0404 = ₹20,808.",
  "2% then 2% again is 4.04%: 20000 + 808.",
  ["Used simple interest for 6 months.",
   "Used 8% for each quarter instead of 2%.",
   "Compounded for 4 quarters (a whole year) instead of 2."])

Q("easy",
  "A sum lent at simple interest becomes ₹1,120 in 2 years and ₹1,180 in 3 years. What is the sum?",
  ["₹1,000", "₹1,060", "₹940", "₹60"],
  "1120 - 2 * (1180 - 1120)",
  ["The extra ₹60 in the third year is one year's interest.", "Two years' interest = ₹120.", "Take it away from ₹1,120."],
  "Yearly SI = 1180 - 1120 = 60.\nSum = 1120 - 2 x 60 = ₹1,000.",
  "Go back 2 years of ₹60 from ₹1,120.",
  ["Took away only one year's interest.",
   "Took away 3 years' interest from the 2-year amount.",
   "Gave the yearly interest, not the sum."])

Q("easy",
  "Priya earns some interest on a sum at **6%** simple interest for 6 years. At what rate would the same sum earn the "
  "same interest in 4 years?",
  ["9%", "4%", "24%", "36%"],
  "F(6 * 6, 4)",
  ["Same sum and same interest, so Rate x Time stays the same.", "6 x 6 = 36.", "36 / 4."],
  "R1 x T1 = R2 x T2: 6 x 6 = R x 4, so R = 9%.",
  "Shorter time needs a higher rate in the same ratio: 6 x 6/4.",
  ["Scaled the rate down instead of up (6 x 4/6).",
   "Multiplied the rate by 4.",
   "Stopped at the total 36%."])

Q("easy",
  "Mohan lends ₹16,000 to a friend at **12.5%** per annum compound interest (compounded annually). How much more than "
  "₹16,000 does he get back after 2 years?",
  ["₹4,250", "₹4,000", "₹20,250", "₹2,000"],
  "16000 * (F(9, 8) ** 2 - 1)",
  ["12.5% = 1/8.", "After year 1: 16000 + 2000 = 18,000.", "Year 2 interest: 1/8 of 18,000 = 2,250."],
  "Year 1: 2,000. Year 2: 2,250. Total CI = ₹4,250.",
  "Amount = 16000 x (9/8)^2 = 20,250; extra = 4,250.",
  ["Used simple interest.",
   "Gave the whole amount returned.",
   "Gave only one year's interest."])

# -------------------------------------------------------------------------------------------------------------- medium

Q("medium",
  "A sum lent at simple interest amounts to ₹7,800 in 2 years and to ₹9,600 in 5 years. What is the sum?",
  ["₹6,600", "₹7,200", "₹6,000", "₹1,800"],
  "7800 - 2 * F(9600 - 7800, 3)",
  ["The difference covers 3 years of interest.", "Yearly interest = 1800 / 3 = ₹600.", "Go back 2 years from ₹7,800."],
  "3 years' SI = 9600 - 7800 = 1800, so 1 year = 600.\nSum = 7800 - 2 x 600 = ₹6,600.",
  "P = (5 x 7800 - 2 x 9600) / (5 - 2) = (39000 - 19200)/3 = 6,600.",
  ["Took away only one year's interest.",
   "Took away the 3-year difference from ₹7,800.",
   "Gave the 3-year interest, not the sum."])

Q("medium",
  "On the same sum and at the same rate, the interest for 2 years is ₹800 at simple interest and ₹840 at compound "
  "interest. Find the rate.",
  ["10%", "5%", "4.76%", "40%"],
  "F(840 - 800, 400) * 100",
  ["SI for 1 year is ₹400.", "The extra ₹40 is interest on the first year's ₹400.", "₹40 on ₹400 is what percent?"],
  "SI per year = 400. CI - SI = 40 = interest on 400 for 1 year.\nR = 40 x 100 / 400 = 10%.",
  "Rate = 2 x (CI - SI) / SI x 100 = 2 x 40/800 x 100 = 10%.",
  ["Divided ₹40 by the 2-year SI ₹800 instead of one year's ₹400.",
   "Divided ₹40 by the compound interest ₹840.",
   "Stopped at the ₹40 difference."])

Q("medium",
  "Over **3 years** at **5%** a year, by how much does compound interest (added yearly) on ₹8,000 beat simple interest on the same money?",
  ["₹61", "₹20", "₹1,261", "₹60"],
  "8000 * F(105, 100) ** 3 - 8000 - F(8000 * 5 * 3, 100)",
  ["SI = 8000 x 5 x 3 / 100.", "CI = 8000 x 1.05^3 - 8000.", "1.05^3 = 1.157625."],
  "SI = 1,200.\nCI = 8000 x 1.157625 - 8000 = 1,261.\nDifference = ₹61.",
  "For 3 years, CI - SI = P(R/100)^2 x (3 + R/100) = 8000 x 0.0025 x 3.05 = 61.",
  ["Used the 2-year formula P(R/100)^2.",
   "Gave the compound interest, not the difference.",
   "Took 3 times the 2-year difference, missing interest on interest on interest."])

Q("medium",
  "Neha splits ₹25,000 between two schemes paying **6%** and **8%** simple interest. Her total interest for one year "
  "is ₹1,800. How much did she put in the 8% scheme?",
  ["₹15,000", "₹10,000", "₹12,500", "₹22,500"],
  "F(1800 - 1500) / F(2, 100)",
  ["If all ₹25,000 earned 6%, the interest would be ₹1,500.", "The extra ₹300 comes from the 2% extra on the 8% part.",
   "₹300 is 2% of what?"],
  "Let x be at 8%: 0.08x + 0.06(25000 - x) = 1800.\n0.02x = 300, so x = ₹15,000.",
  "Alligation: overall rate 7.2%; parts are (7.2 - 6):(8 - 7.2) = 1.2:0.8 = 3:2, so 8% part = 15,000.",
  ["Gave the amount in the 6% scheme.",
   "Split the money equally.",
   "Assumed all the interest came from the 8% scheme."])

Q("medium",
  "A deposit at compound interest doubles in 3 years. In how many years will it become **16 times** itself?",
  ["12 years", "48 years", "45 years", "9 years"],
  "12",
  ["Doubling every 3 years: 2, 4, 8, 16.", "16 = 2^4.", "Four doublings of 3 years each."],
  "16 = 2^4, so 4 doubling periods of 3 years = 12 years.",
  "Count the doublings, then multiply by the doubling time.",
  ["Multiplied 16 by 3, as if growth were in a straight line.",
   "Used simple interest: 15 times the sum as interest at 1 sum per 3 years.",
   "Stopped at 8 times."],
  values=[12, 48, 45, 9])

Q("medium",
  "₹16,000 is invested for 1.5 years at **10%** per annum, compounded half-yearly. Find the compound interest.",
  ["₹2,522", "₹2,400", "₹2,480", "₹18,522"],
  "16000 * (F(21, 20) ** 3 - 1)",
  ["Half-yearly: 5% per period.", "1.5 years = 3 half-years.", "16000 x 1.05^3 - 16000."],
  "Amount = 16000 x 1.157625 = 18,522.\nCI = ₹2,522.",
  "Interest each half-year: 800, 840, 882; total 2,522.",
  ["Used simple interest.",
   "Compounded yearly for 1 year and added half a year's simple interest.",
   "Gave the amount, not the interest."])

Q("medium",
  "Sanjay invests ₹40,000 at **12%** per annum compounded **quarterly**. What compound interest does he earn in "
  "6 months?",
  ["₹2,436", "₹2,400", "₹10,176", "₹5,020.35"],
  "40000 * (F(103, 100) ** 2 - 1)",
  ["Quarterly rate = 12 / 4 = 3%.", "6 months = 2 quarters.", "40000 x 1.03^2 - 40000."],
  "Amount = 40000 x 1.0609 = 42,436.\nCI = ₹2,436.",
  "3% then 3% is 6.09%: 6.09% of 40,000.",
  ["Used simple interest for 6 months.",
   "Used 12% per quarter instead of 3%.",
   "Compounded for 4 quarters instead of 2."])

Q("medium",
  "A finance company charges simple interest at **3%** a year for the first 2 years, **5%** a year for the next 3 "
  "years and **8%** a year after that. What is the interest on ₹5,000 for 7 years?",
  ["₹1,850", "₹1,866.67", "₹2,800", "₹1,050"],
  "F(5000 * (3 * 2 + 5 * 3 + 8 * 2), 100)",
  ["Split the 7 years: 2 years, 3 years, 2 years.", "Total percent = 3x2 + 5x3 + 8x2.", "6 + 15 + 16 = 37%."],
  "Total rate = 6% + 15% + 16% = 37%.\nSI = 37% of 5000 = ₹1,850.",
  "Add up rate x years for each slab, then take that percent of the sum.",
  ["Averaged the three rates and used that for all 7 years.",
   "Used 8% for all 7 years.",
   "Stopped after the first 5 years."])

Q("medium",
  "A sum at compound interest amounts to ₹8,820 in 2 years and ₹9,261 in 3 years. What is the sum?",
  ["₹8,000", "₹7,938", "₹8,379", "₹8,400"],
  "F(8820) / F(105, 100) ** 2",
  ["The third year's interest is 9261 - 8820 = ₹441.", "₹441 on ₹8,820 gives the rate: 5%.", "8820 / 1.05^2."],
  "Rate = 441/8820 = 5%.\nSum = 8820 / 1.1025 = ₹8,000.",
  "9261 = 21^3 and 8820 = 20 x 21^2, so the sum is 20^3 = 8,000.",
  ["Took away ₹441 twice, as if the yearly interest never changed.",
   "Took away ₹441 once.",
   "Divided by 1.05 only once."])

Q("medium",
  "A loan of ₹2,100 is repaid in 2 equal yearly instalments, with **10%** compound interest. What is each instalment?",
  ["₹1,210", "₹1,050", "₹1,155", "₹1,270.50"],
  "F(2100) / (F(10, 11) + F(100, 121))",
  ["Each instalment's present value adds up to the loan.", "x/1.1 + x/1.21 = 2100.",
   "Multiply through by 1.21: 1.1x + x = 2541."],
  "x/1.1 + x/1.21 = 2100.\n2.1x / 1.21 = 2100, so x = 1.21 x 1000 = ₹1,210.",
  "For 2 instalments at 10%: x = P x 1.21 / 2.1.",
  ["Split the loan in half and ignored interest.",
   "Added simple interest for one year and split it.",
   "Grew the whole loan for 2 years and split it in half."])

Q("medium",
  "Imran borrows ₹25,000 at **8%** simple interest and lends the same money at **8%** compound interest (compounded "
  "annually). What does he gain in 2 years?",
  ["₹160", "₹0", "₹4,160", "₹320"],
  "25000 * (F(108, 100) ** 2 - 1) - F(25000 * 8 * 2, 100)",
  ["His gain is CI minus SI.", "For 2 years, CI - SI = P(R/100)^2.", "25000 x 0.08 x 0.08."],
  "CI = 25000 x (1.1664 - 1) = 4,160. SI = 4,000. Gain = ₹160.",
  "P(R/100)^2 = 25000 x 0.0064 = 160.",
  ["Thought the same rate means no gain.",
   "Gave the compound interest he earns, not the gain.",
   "Doubled the 2-year difference."])

Q("medium",
  "Bank A pays **10%** a year compounded annually. Bank B pays **9.8%** a year compounded half-yearly. On ₹1,00,000 "
  "for one year, how much more interest does Bank B pay?",
  ["₹40.10", "₹0", "₹240.10", "₹10,040.10"],
  "100000 * F(1049, 1000) ** 2 - 100000 * F(11, 10)",
  ["Bank B: 4.9% per half-year, for 2 half-years.", "1.049^2 = 1.100401.", "Compare with Bank A's 1.10."],
  "Bank A: 10,000.\nBank B: 100000 x (1.100401 - 1) = 10,040.10.\nB pays ₹40.10 more.",
  "B's effective rate = 9.8 + 4.9^2/100 = 10.0401%.",
  ["Assumed the two offers are the same.",
   "Counted only B's interest on interest, forgetting B's rate is lower.",
   "Gave Bank B's whole interest."])

Q("medium",
  "The simple interest on a sum is **9/25** of the sum, and the number of years equals the rate percent. What is the "
  "rate?",
  ["6%", "36%", "18%", "0.6%"],
  "6",
  ["SI/P = R x T / 100, and T = R.", "R^2 / 100 = 9/25.", "R^2 = 36."],
  "R x R / 100 = 9/25, so R^2 = 36 and R = 6%.",
  "9/25 = 36%, and 36 = 6 x 6.",
  ["Forgot the square root.",
   "Halved 36 instead of taking the square root.",
   "Took the square root of 0.36 and kept it as a decimal."],
  values=[6, 36, 18, F(6, 10)])

Q("medium",
  "₹1,301 is divided between Arun and Varun so that Arun's share after 7 years equals Varun's share after 9 years, at "
  "**4%** compound interest per year. What is Arun's share?",
  ["₹676", "₹625", "₹650.50", "₹670.21"],
  "F(1301) * F(676, 1301)",
  ["Arun x 1.04^7 = Varun x 1.04^9.", "So Arun = Varun x 1.04^2 = Varun x 1.0816.", "Arun:Varun = 676:625."],
  "Arun/Varun = 1.04^2 = 676/625.\nArun = 1301 x 676/1301 = ₹676.",
  "The share that grows for fewer years is bigger by (1 + R/100)^(difference in years).",
  ["Gave Varun's share.",
   "Split the money equally.",
   "Used simple interest (1.28 and 1.36) instead of compound."])

Q("medium",
  "Deepak borrows ₹20,000 at **10%** per annum simple interest. After 2 years he pays back ₹14,000. The rest, "
  "including interest due, becomes a new loan at the same rate. What must he pay at the end of the third year to "
  "clear it?",
  ["₹11,000", "₹10,000", "₹12,000", "₹6,000"],
  "(20000 + F(20000 * 10 * 2, 100) - 14000) * F(11, 10)",
  ["Amount due after 2 years = 20000 + 4000.", "After paying ₹14,000, ₹10,000 is left.",
   "One more year's interest on ₹10,000."],
  "Due after 2 years: 24,000. Left: 10,000.\nThird year: 10,000 + 1,000 = ₹11,000.",
  "Settle the account at the payment date, then restart on the balance.",
  ["Forgot the third year's interest.",
   "Kept charging interest on the full ₹20,000 for 3 years.",
   "Ignored the interest altogether."])

Q("medium",
  "A printing machine bought for ₹1,25,000 loses **20%** of its value each year (on its value at the start of the "
  "year). What is it worth after 3 years?",
  ["₹64,000", "₹50,000", "₹80,000", "₹1,00,000"],
  "125000 * F(4, 5) ** 3",
  ["Each year the value is multiplied by 0.8.", "0.8^3 = 0.512.", "125000 x 0.512."],
  "1,25,000 to 1,00,000 to 80,000 to ₹64,000.",
  "4/5 three times: 125000 x 64/125 = 64,000.",
  ["Took off 20% of the price each year (a flat 60%).",
   "Stopped after 2 years.",
   "Stopped after 1 year."])

Q("medium",
  "A start-up investment of ₹40,000 grows **10%** in the first year, **20%** in the second and **25%** in the third, "
  "each on the value at the start of that year. What is it worth after 3 years?",
  ["₹66,000", "₹62,000", "₹26,000", "₹55,000"],
  "40000 * F(11, 10) * F(6, 5) * F(5, 4)",
  ["Multiply by each year's growth factor.", "1.1 x 1.2 x 1.25.", "That product is 1.65."],
  "40000 x 1.1 = 44,000; x 1.2 = 52,800; x 1.25 = ₹66,000.",
  "1.1 x 1.2 x 1.25 = 1.65, so 65% growth in all.",
  ["Added the rates (55%) instead of compounding.",
   "Gave the gain, not the value.",
   "Skipped the second year's growth."])

Q("medium",
  "The difference between compound interest and simple interest on a sum for 2 years at **12%** per annum is ₹72. "
  "Find the sum.",
  ["₹5,000", "₹600", "₹2,500", "₹50,000"],
  "F(72) / F(12, 100) ** 2",
  ["For 2 years, CI - SI = P(R/100)^2.", "(12/100)^2 = 0.0144.", "72 / 0.0144."],
  "P x 0.0144 = 72, so P = ₹5,000.",
  "₹72 is 1.44% of the sum; 1% is ₹50.",
  ["Divided by 0.12 instead of 0.12 squared.",
   "Used 2P(R/100)^2 for the difference.",
   "Slipped a decimal place in 0.0144."])

Q("medium",
  "Had a sum been lent at a rate **2%** higher, it would have earned ₹360 more simple interest in 3 years. Find the "
  "sum.",
  ["₹6,000", "₹18,000", "₹3,000", "₹2,000"],
  "F(360 * 100, 2 * 3)",
  ["The extra ₹360 comes from 2% extra for 3 years.", "That is 6% of the sum.", "₹360 is 6% of what?"],
  "P x 2 x 3 / 100 = 360, so P = 360 x 100 / 6 = ₹6,000.",
  "Extra interest / (extra rate x years) x 100.",
  ["Forgot the 3 years.",
   "Counted the extra rate as 4%.",
   "Multiplied by 3 twice (used 18% instead of 6%)."])

Q("medium",
  "At compound interest, the interest for the second year on a sum is ₹1,320 and for the third year is ₹1,452. Find "
  "the sum.",
  ["₹12,000", "₹13,200", "₹10,909.09", "₹14,520"],
  "F(1320) / (F(11, 10) * F(1, 10))",
  ["Rate = (1452 - 1320) / 1320 = 10%.", "The second year's interest is 10% of the amount after year 1.",
   "Amount after year 1 = 13,200; the sum is 13,200 / 1.1."],
  "Rate = 132/1320 = 10%.\nAfter year 1 the amount is 1320 / 0.1 = 13,200.\nSum = 13200 / 1.1 = ₹12,000.",
  "First-year interest = 1320 / 1.1 = 1200, which is 10% of 12,000.",
  ["Treated ₹1,320 as the first year's interest.",
   "Divided by 0.121 as if ₹1,320 were the third year's interest.",
   "Used the third year's interest as if it were the first year's."])

Q("medium",
  "What equal yearly payment will clear a debt of ₹6,450 due in 4 years, at **5%** simple interest?",
  ["₹1,500", "₹1,612.50", "₹1,433.33", "₹1,290"],
  "F(6450) / (4 + F(5, 100) * (3 + 2 + 1))",
  ["Payments made earlier earn interest until the due date.", "They earn for 3, 2, 1 and 0 years.",
   "4x + x x 5% x 6 = 6450."],
  "4x + x x 0.05 x (3 + 2 + 1) = 4.3x = 6450, so x = ₹1,500.",
  "Instalment = Debt / (n + R x n(n - 1)/200) = 6450 / 4.3.",
  ["Split the debt into 4 parts and ignored interest.",
   "Counted interest for 4, 3, 2, 1 years (10 years in all).",
   "Divided by 5, counting the years 0 to 4."])

Q("medium",
  "In how many years will ₹10,000 become ₹13,310 at **10%** per annum, compounded annually?",
  ["3 years", "3.31 years", "33.1 years", "4 years"],
  "3",
  ["13310 / 10000 = 1.331.", "1.1^2 = 1.21, 1.1^3 = 1.331.", "Count the powers."],
  "1.1^n = 1.331 = 1.1^3, so n = 3 years.",
  "Recognise 1331 = 11^3.",
  ["Used simple interest: 3310 / 1000.",
   "Divided the interest by 100 only.",
   "Counted one extra year."],
  values=[3, F(331, 100), F(331, 10), 4])

Q("medium",
  "₹15,625 becomes ₹19,683 in 3 years at compound interest, compounded annually. What is the rate?",
  ["8%", "8.66%", "25.97%", "12.24%"],
  "8",
  ["19683 / 15625 = (1 + R/100)^3.", "15625 = 25^3 and 19683 = 27^3.", "27/25 = 1.08."],
  "(1 + R/100)^3 = 19683/15625 = (27/25)^3, so 1 + R/100 = 1.08 and R = 8%.",
  "Spot the cubes: 25^3 and 27^3.",
  ["Treated it as simple interest over 3 years.",
   "Did not split the growth over 3 years.",
   "Took the time as 2 years and took a square root."],
  values=[8, F(866, 100), F(2597, 100), F(1224, 100)])

Q("medium",
  "₹6,400 invested at **20%** per annum compounded half-yearly becomes ₹8,518.40. For how long was it invested?",
  ["1.5 years", "3 years", "1.66 years", "0.75 years"],
  "F(3, 2)",
  ["Half-yearly rate = 10%.", "8518.40 / 6400 = 1.331 = 1.1^3.", "3 half-years."],
  "1.1^n = 1.331, so n = 3 half-years = 1.5 years.",
  "Find the number of periods first, then turn half-years into years.",
  ["Gave the number of half-years, not years.",
   "Used simple interest at 20%.",
   "Halved the time twice."])

Q("medium",
  "The simple interest on a sum A for 3 years at **8%** equals the simple interest on a sum B for 4 years at **9%**. "
  "If A + B = ₹15,000, find B.",
  ["₹6,000", "₹9,000", "₹7,500", "₹7,058.82"],
  "F(15000 * 2, 5)",
  ["A x 8 x 3 = B x 9 x 4.", "24A = 36B, so A:B = 3:2.", "Split ₹15,000 in 3:2."],
  "24A = 36B gives A:B = 3:2.\nB = 15000 x 2/5 = ₹6,000.",
  "Shares are in the inverse ratio of R x T: 1/24 : 1/36 = 3:2.",
  ["Gave A's share.",
   "Split equally.",
   "Compared only the rates 8:9."])

Q("medium",
  "The principal and the amount after one year at simple interest are in the ratio **25:28**. What is the rate?",
  ["12%", "3%", "10.71%", "28%"],
  "F(28 - 25, 25) * 100",
  ["Interest = 28 - 25 = 3 parts.", "Principal = 25 parts.", "3/25 as a percent."],
  "Interest = 3 parts on 25 parts = 3/25 = 12%.",
  "Rate = (A - P)/P x 100.",
  ["Took the 3 parts as 3% directly.",
   "Divided by the amount (28) instead of the principal.",
   "Took 28 as the rate."])

Q("medium",
  "A sum earns ₹2,520 as compound interest in 2 years at **10%** per annum, compounded annually. What simple interest "
  "would it earn in the same time at the same rate?",
  ["₹2,400", "₹2,520", "₹2,290.91", "₹1,200"],
  "F(2520, F(21, 100)) * F(20, 100)",
  ["CI for 2 years at 10% is 21% of the sum.", "Sum = 2520 / 0.21 = 12,000.", "SI = 20% of 12,000."],
  "P = 2520 / 0.21 = 12,000.\nSI = 12000 x 10 x 2 / 100 = ₹2,400.",
  "SI : CI for 2 years at 10% = 20 : 21, so SI = 2520 x 20/21.",
  ["Assumed SI and CI are equal.",
   "Divided the CI by 1.1.",
   "Gave one year's simple interest."])

Q("medium",
  "A moneylender lends ₹100 at **12%** simple interest for one year but takes the year's interest at the start, so the "
  "borrower receives only ₹88. What rate is the borrower really paying?",
  ["13 7/11%", "12%", "10 5/7%", "24%"],
  "F(12, 88) * 100",
  ["The borrower actually gets ₹88.", "He pays ₹12 for using ₹88 for a year.", "12/88 as a percent."],
  "Real rate = 12 / 88 x 100 = 150/11 = 13 7/11%.",
  "Rate on money actually received = interest / (100 - interest).",
  ["Took the stated rate, ignoring that interest was taken in advance.",
   "Divided by 112 instead of 88.",
   "Counted the ₹12 twice."])

Q("medium",
  "A credit card charges **3% per month** simple interest on unpaid dues. Rohit leaves ₹12,000 unpaid for 45 days. "
  "Taking a month as 30 days, what interest is charged?",
  ["₹540", "₹16,200", "₹360", "₹44.38"],
  "12000 * F(3, 100) * F(45, 30)",
  ["45 days = 1.5 months.", "One month's interest = 3% of 12,000 = ₹360.", "1.5 months of ₹360."],
  "SI = 12000 x 3/100 x 1.5 = ₹540.",
  "4.5% of 12,000 = 540.",
  ["Took 45 months instead of 45 days.",
   "Charged for one month only.",
   "Read the rate as 3% a year."])

Q("medium",
  "When the interest rate on a deposit falls from **6%** to **5.25%**, the yearly simple interest falls by ₹90. What "
  "is the deposit?",
  ["₹12,000", "₹1,500", "₹1,200", "₹1,714.29"],
  "F(90 * 100, F(3, 4))",
  ["The fall in rate is 0.75%.", "0.75% of the deposit is ₹90.", "90 / 0.0075."],
  "P x 0.75/100 = 90, so P = 9000 / 0.75 = ₹12,000.",
  "1% would be 90 / 0.75 = ₹120, so the deposit is ₹12,000.",
  ["Divided ₹90 by the old rate.",
   "Treated the 0.75% fall as 7.5%.",
   "Divided ₹90 by the new rate."])

Q("medium",
  "A sum becomes **3 times** itself in 8 years at simple interest. In how many years will it become **5 times** itself?",
  ["16 years", "13.33 years", "40 years", "12 years"],
  "16",
  ["3 times means interest of 2P in 8 years.", "So P of interest takes 4 years.", "5 times needs 4P of interest."],
  "2P in 8 years, so 1P every 4 years.\n5 times needs 4P: 4 x 4 = 16 years.",
  "Count the interest, not the total: (5 - 1)/(3 - 1) x 8 = 16.",
  ["Scaled 8 years by 5/3, using the totals instead of the interest.",
   "Multiplied 5 by 8.",
   "Added 4 years for the extra growth."],
  values=[16, F(1333, 100), 40, 12])

Q("medium",
  "On ₹10,000 at **20%** per annum for 2 years, how much more is the compound interest when compounded half-yearly "
  "than when compounded annually?",
  ["₹241", "₹100", "₹4,641", "₹4,400"],
  "10000 * F(11, 10) ** 4 - 10000 * F(6, 5) ** 2",
  ["Annually: 10000 x 1.2^2.", "Half-yearly: 10% for 4 periods, 10000 x 1.1^4.", "1.44 against 1.4641."],
  "Annually: 14,400. Half-yearly: 14,641.\nDifference = ₹241.",
  "1.1^4 - 1.2^2 = 1.4641 - 1.44 = 0.0241.",
  ["Worked out the difference for 1 year only.",
   "Gave the half-yearly compound interest.",
   "Gave the annual compound interest."])

Q("medium",
  "The compound interest on a sum for 2 years at **4%** per annum, compounded annually, is ₹816. Find the sum.",
  ["₹10,000", "₹10,200", "₹20,400", "₹9,184"],
  "F(816) / (F(104, 100) ** 2 - 1)",
  ["CI for 2 years at 4% is 8.16% of the sum.", "1.04^2 - 1 = 0.0816.", "816 / 0.0816."],
  "P x 0.0816 = 816, so P = ₹10,000.",
  "Each 1% of the sum is 816 / 8.16 = ₹100.",
  ["Treated it as simple interest (8%).",
   "Used only one year's rate (4%).",
   "Took the interest away from a guessed ₹10,000."])

Q("medium",
  "Kavya puts ₹1,000 into a recurring deposit at the start of every month for 12 months. The scheme pays **6%** per "
  "annum simple interest on each deposit until the end of the year. What total interest does she get?",
  ["₹390", "₹720", "₹330", "₹360"],
  "1000 * F(6, 100 * 12) * (12 * 13 // 2)",
  ["The first deposit earns for 12 months, the last for 1 month.", "Total months = 12 + 11 + ... + 1 = 78.",
   "Interest per ₹1,000 per month = ₹5."],
  "Monthly interest on ₹1,000 at 6% = ₹5.\nMonths = 78.\nInterest = 78 x 5 = ₹390.",
  "Interest = P x n(n + 1)/2 x R/1200.",
  ["Assumed all ₹12,000 was in for the full year.",
   "Counted months 11 down to 0 (66 months).",
   "Assumed the money was in for 6 months on average."])

Q("medium",
  "₹30,000 is lent in three parts: one-third at **6%**, one-half at **9%** and the rest at **12%**, all simple "
  "interest. What is the total interest for one year?",
  ["₹2,550", "₹2,700", "₹2,400", "₹1,950"],
  "F(10000 * 6 + 15000 * 9 + 5000 * 12, 100)",
  ["Parts: ₹10,000, ₹15,000 and ₹5,000.", "Interests: 600, 1,350, 600.", "Add them."],
  "1/3 = 10,000 at 6% = 600.\n1/2 = 15,000 at 9% = 1,350.\nRest = 5,000 at 12% = 600.\nTotal = ₹2,550.",
  "Weighted rate = 6/3 + 9/2 + 12/6 = 8.5%; 8.5% of 30,000.",
  ["Took the simple average of the rates (9%).",
   "Swapped the rates on the first two parts.",
   "Forgot the last part at 12%."])

Q("medium",
  "The difference between compound and simple interest on ₹15,000 for 2 years is ₹150. Find the rate per annum.",
  ["10%", "1%", "100%", "3.16%"],
  "10",
  ["For 2 years, CI - SI = P(R/100)^2.", "(R/100)^2 = 150/15000 = 1/100.", "R/100 = 1/10."],
  "15000 x (R/100)^2 = 150, so (R/100)^2 = 0.01 and R = 10%.",
  "R = 100 x square root of (difference / P).",
  ["Did not take the square root.",
   "Took R^2 = 10000 x 150/15000 = 100 and stopped there.",
   "Took the square root of 10 instead of 100."],
  values=[10, 1, 100, F(316, 100)])

Q("medium",
  "Find the compound interest on ₹10,000 for **2.5 years** at **10%** per annum, compounded annually (simple interest "
  "for the part year).",
  ["₹2,705", "₹2,500", "₹3,310", "₹2,100"],
  "10000 * F(11, 10) ** 2 * F(21, 20) - 10000",
  ["Compound for 2 full years.", "Then add simple interest for half a year on that amount.", "12100 x 1.05."],
  "After 2 years: 12,100.\nHalf year at 5%: 12,100 x 1.05 = 12,705.\nCI = ₹2,705.",
  "Amount = P(1.1)^2 x (1 + 10/200).",
  ["Used simple interest for 2.5 years.",
   "Compounded for 3 full years.",
   "Left out the half year."])

Q("medium",
  "Find the simple interest on ₹24,000 at **9%** per annum for 1 year 4 months.",
  ["₹2,880", "₹3,024", "₹2,160", "₹26,880"],
  "24000 * F(9, 100) * F(16, 12)",
  ["1 year 4 months = 16 months.", "16/12 = 4/3 year.", "24000 x 9/100 x 4/3."],
  "T = 4/3 year.\nSI = 24000 x 0.09 x 4/3 = ₹2,880.",
  "One year = 2,160; 4 months = 720; total 2,880.",
  ["Read 1 year 4 months as 1.4 years.",
   "Took only 1 year.",
   "Gave the amount, not the interest."])

Q("medium",
  "On ₹50,000 for 3 years, how much more does a plan paying **12%** simple interest give than a plan paying **10%** "
  "compound interest (compounded annually)?",
  ["₹1,450", "₹3,000", "₹3,696.40", "₹16,550"],
  "F(50000 * 12 * 3, 100) - 50000 * (F(11, 10) ** 3 - 1)",
  ["Simple plan: 36% of 50,000.", "Compound plan: 50000 x (1.331 - 1).", "18,000 against 16,550."],
  "SI = 18,000. CI = 16,550. Difference = ₹1,450.",
  "36% against 33.1%: 2.9% of 50,000 = 1,450.",
  ["Treated the 10% plan as simple interest too.",
   "Treated the 12% plan as compound interest too.",
   "Gave the compound plan's interest."])

Q("medium",
  "A sum lent at **12.5%** simple interest gives ₹1,000 more after 4 years than after 2 years. Find the sum.",
  ["₹4,000", "₹2,000", "₹8,000", "₹1,000"],
  "F(1000 * 100, F(25, 2) * 2)",
  ["The extra ₹1,000 is 2 years of interest.", "2 years at 12.5% = 25% of the sum.", "₹1,000 is 25% of what?"],
  "P x 12.5 x 2 / 100 = 1000, so P = ₹4,000.",
  "25% of the sum = 1000, so the sum = 4 x 1000.",
  ["Took the ₹1,000 as 4 years of interest.",
   "Took the ₹1,000 as one year of interest.",
   "Gave the interest difference itself."])

# ---------------------------------------------------------------------------------------------------------------- hard

Q("hard",
  "Ramesh divides ₹2,300 between his daughters, aged 14 and 16, so that each gets the same amount on turning 18. The "
  "money earns **5%** simple interest a year. How much does the younger daughter get now?",
  ["₹1,100", "₹1,200", "₹1,150", "₹1,093.94"],
  "F(2300 * 11, 23)",
  ["The younger one's money grows for 4 years, the elder's for 2.", "x x 1.20 = y x 1.10.", "x:y = 1.10:1.20 = 11:12."],
  "Younger: x(1 + 0.20). Elder: y(1 + 0.10).\n1.2x = 1.1y, so x:y = 11:12.\nx = 2300 x 11/23 = ₹1,100.",
  "Shares are in the inverse ratio of the growth factors (100 + RT).",
  ["Gave the elder daughter's share.",
   "Split equally.",
   "Used compound interest instead of simple interest."],
  seconds=150)

Q("hard",
  "The difference between compound interest and simple interest on a sum for 3 years at **10%** per annum is ₹93. "
  "What is the simple interest on the sum for those 3 years?",
  ["₹900", "₹3,000", "₹2,790", "₹993"],
  "F(93, F(31, 1000)) * F(3, 10)",
  ["For 3 years at 10%, CI = 33.1% of P and SI = 30% of P.", "Difference = 3.1% of P.", "Find P, then 30% of it."],
  "0.031P = 93, so P = 3,000.\nSI = 30% of 3,000 = ₹900.",
  "SI : difference = 30 : 3.1, so SI = 93 x 30/3.1.",
  ["Stopped at the sum instead of the interest.",
   "Used the 2-year formula P(R/100)^2 to find the sum.",
   "Gave the compound interest."])

Q("hard",
  "A sum at compound interest becomes ₹2,420 in 2 years and ₹2,928.20 in 4 years. What is the sum?",
  ["₹2,000", "₹1,911.80", "₹2,200", "₹1,936"],
  "F(2420) / (F(292820, 100) / 2420)",
  ["Over the 2 years from year 2 to year 4 the money grows by 2928.20/2420.", "That factor is 1.21 = (1.1)^2.",
   "The same 1.21 applies over the first 2 years."],
  "2928.20/2420 = 1.21 = 1.1^2, so R = 10%.\nSum = 2420 / 1.21 = ₹2,000.",
  "Equal time gaps give equal growth factors: P = 2420^2 / 2928.20.",
  ["Took the growth as a straight line (the same rupees each 2 years).",
   "Divided by 1.1 only once.",
   "Took 20% off the 2-year amount."])

Q("hard",
  "A loan of ₹6,620 is to be repaid in **3 equal yearly instalments** at **10%** compound interest. What is each "
  "instalment?",
  ["₹2,662", "₹2,206.67", "₹2,868.67", "₹2,937.07"],
  "F(6620) / (F(10, 11) + F(100, 121) + F(1000, 1331))",
  ["The present values of the instalments add up to the loan.", "x/1.1 + x/1.21 + x/1.331 = 6620.",
   "Multiply through by 1.331: x(1.21 + 1.1 + 1) = 6620 x 1.331."],
  "3.31x = 6620 x 1.331 = 8811.22, so x = ₹2,662.",
  "x = P x 1.331 / 3.31; 6620 / 3.31 = 2000 and 2000 x 1.331 = 2662.",
  ["Divided the loan by 3 and ignored interest.",
   "Added 3 years of simple interest and split it in 3.",
   "Grew the loan for 3 years and split it in 3, ignoring that early payments reduce the debt."],
  seconds=150)

Q("hard",
  "At **8%** per annum, the compound interest for 1 year compounded half-yearly is ₹40 more than when compounded "
  "annually. Find the sum.",
  ["₹25,000", "₹2,500", "₹6,250", "₹10,000"],
  "F(40) / (F(104, 100) ** 2 - F(108, 100))",
  ["Half-yearly: 4% twice, factor 1.0816.", "Annually: factor 1.08.", "The difference is 0.0016 of the sum."],
  "P x (1.0816 - 1.08) = 40, so P = 40 / 0.0016 = ₹25,000.",
  "The extra is interest on the first half-year's interest: P x 0.04 x 0.04.",
  ["Slipped a decimal: divided by 0.016.",
   "Used the 2-year formula with 8%: P x 0.08^2.",
   "Took the extra as 0.4% of the sum."])

Q("hard",
  "A sum doubles in 10 years at simple interest. At the same rate, what is the compound interest on ₹5,000 for 2 "
  "years, compounded annually?",
  ["₹1,050", "₹1,000", "₹6,050", "₹2,200"],
  "5000 * (F(11, 10) ** 2 - 1)",
  ["Doubling in 10 years at SI means 10% a year.", "CI for 2 years at 10% = 21%.", "21% of ₹5,000."],
  "R = 100/10 = 10%.\nCI = 5000 x (1.21 - 1) = ₹1,050.",
  "Doubling at SI: R = 100/T. Then CI for 2 years = 2R + R^2/100 percent.",
  ["Used simple interest for the 2 years.",
   "Gave the amount, not the interest.",
   "Took the rate as 20%."])

Q("hard",
  "The simple interest on a sum for 2 years is ₹960 and the compound interest for the same time and rate is ₹1,008. "
  "Find the sum.",
  ["₹4,800", "₹9,600", "₹19,200", "₹480"],
  "F(480, F(48, 480))",
  ["Yearly SI = 960 / 2 = ₹480.", "The extra ₹48 is interest on ₹480, so R = 10%.", "₹480 is 10% of the sum."],
  "Yearly SI = 480. CI - SI = 48 = 480 x R/100, so R = 10%.\nSum = 480 / 0.10 = ₹4,800.",
  "P = SI(1 yr)^2 / (CI - SI) = 480^2 / 48 = 4800.",
  ["Took ₹960 as one year's interest with a 10% rate.",
   "Took ₹960 as one year's interest when working out the rate too.",
   "Gave the yearly interest."])

Q("hard",
  "Anil borrows ₹50,000 at **10%** compound interest (compounded annually). He repays ₹20,000 at the end of the first "
  "year. How much must he pay at the end of the second year to clear the loan?",
  ["₹38,500", "₹40,500", "₹33,000", "₹35,000"],
  "(50000 * F(11, 10) - 20000) * F(11, 10)",
  ["Amount after year 1 = 55,000.", "After repaying ₹20,000, ₹35,000 is left.", "Add a year's interest on ₹35,000."],
  "55,000 - 20,000 = 35,000.\n35,000 x 1.1 = ₹38,500.",
  "Grow, subtract, grow again.",
  ["Grew the full loan for 2 years and only then took off ₹20,000.",
   "Took off the ₹20,000 before adding the first year's interest.",
   "Forgot the second year's interest."])

Q("hard",
  "₹5,000 becomes ₹6,050 in 2 years at compound interest. How much will ₹8,000 become in 3 years at the same rate?",
  ["₹10,648", "₹10,400", "₹9,680", "₹2,648"],
  "8000 * F(11, 10) ** 3",
  ["6050 / 5000 = 1.21 = 1.1^2.", "So the rate is 10%.", "8000 x 1.1^3."],
  "Rate = 10%.\n8000 x 1.331 = ₹10,648.",
  "1.331 x 8000: 8000 + 2648.",
  ["Used simple interest at 10% for 3 years.",
   "Grew it for 2 years instead of 3.",
   "Gave only the interest."])

Q("hard",
  "A fixed deposit of ₹1,00,000 earns **8%** in year 1, **9%** in year 2 and **10%** in year 3, each year on the "
  "amount at the start of that year. What is the maturity value?",
  ["₹1,29,492", "₹1,27,000", "₹1,29,502.90", "₹29,492"],
  "100000 * F(108, 100) * F(109, 100) * F(110, 100)",
  ["Multiply by 1.08, then 1.09, then 1.10.", "After year 1: 1,08,000. After year 2: 1,17,720.",
   "Add 10% to 1,17,720."],
  "1,00,000 x 1.08 = 1,08,000; x 1.09 = 1,17,720; x 1.10 = ₹1,29,492.",
  "The order of the rates does not matter; only the product 1.08 x 1.09 x 1.10.",
  ["Added the rates as simple interest (27%).",
   "Used the average 9% for all three years.",
   "Gave the interest, not the maturity value."])

Q("hard",
  "The simple interest on sum A for 3 years at **10%** equals the compound interest on sum B for 2 years at **10%** "
  "(compounded annually). What is A:B?",
  ["7:10", "10:7", "2:3", "1:1"],
  "(7, 10)",
  ["SI on A = 0.30A.", "CI on B = 0.21B.", "0.30A = 0.21B."],
  "0.3A = 0.21B, so A/B = 0.21/0.30 = 7/10.",
  "Ratio of sums is the inverse of the ratio of their interest factors: 21:30.",
  ["Wrote the ratio upside down.",
   "Treated B's interest as simple interest too.",
   "Assumed equal interest needs equal sums."])

Q("hard",
  "Pooja deposits ₹500 at the start of every month for 2 years in a recurring deposit. Each deposit earns simple "
  "interest until the end, and she gets ₹12,750 at maturity. What is the rate of interest?",
  ["6%", "3.125%", "6.25%", "6.52%"],
  "F(750 * 1200, 500 * (24 * 25 // 2))",
  ["Total deposited = 24 x 500 = 12,000, so interest = 750.", "Month-units = 24 + 23 + ... + 1 = 300.",
   "750 = 500 x 300 x R / 1200."],
  "Interest = 750.\n500 x 300 x R/1200 = 750, so 125R = 750 and R = 6%.",
  "RD interest = P x n(n + 1)/2 x R/1200.",
  ["Treated all ₹12,000 as deposited for the full 2 years.",
   "Took 750/12000 as the yearly rate.",
   "Counted months 23 down to 0 (276 month-units)."],
  seconds=150)

Q("hard",
  "A machine bought for ₹2,50,000 loses **20%** of its value in the first year and **10%** in each later year (always "
  "on the value at the start of the year). What is the total fall in value after 3 years?",
  ["₹88,000", "₹1,00,000", "₹1,62,000", "₹1,22,000"],
  "250000 - 250000 * F(8, 10) * F(9, 10) * F(9, 10)",
  ["Value after 3 years = 250000 x 0.8 x 0.9 x 0.9.", "That is 1,62,000.", "Fall = cost - value."],
  "Value = 2,50,000 x 0.648 = 1,62,000.\nFall = ₹88,000.",
  "0.8 x 0.81 = 0.648, so 35.2% is lost.",
  ["Added the rates (40%) as a flat fall.",
   "Gave the value left, not the fall.",
   "Used 20% for all three years."])

Q("hard",
  "The compound interest on a sum for 3 years at **20%** per annum (compounded annually) is ₹1,792 more than the "
  "simple interest. Find the sum.",
  ["₹14,000", "₹44,800", "₹14,933.33", "₹8,960"],
  "F(1792) / (F(6, 5) ** 3 - 1 - F(60, 100))",
  ["CI for 3 years at 20% = 72.8% of P.", "SI = 60% of P.", "The difference is 12.8% of P."],
  "1.728 - 1 - 0.6 = 0.128.\nP = 1792 / 0.128 = ₹14,000.",
  "3-year difference = P(R/100)^2 (3 + R/100) = P x 0.04 x 3.2.",
  ["Used the 2-year formula P(R/100)^2.",
   "Took the 3-year difference as 3 x P(R/100)^2.",
   "Divided by the rate only."])

Q("hard",
  "Half of a sum is invested at **10%** simple interest and the other half at **10%** compound interest (compounded "
  "annually), both for 2 years. The total interest is ₹4,100. Find the sum.",
  ["₹20,000", "₹10,000", "₹19,523.81", "₹20,500"],
  "F(4100, F(1, 2) * F(20, 100) + F(1, 2) * F(21, 100))",
  ["Half earns 20% (SI) and half earns 21% (CI).", "Overall that is 20.5% of the sum.", "4100 / 0.205."],
  "0.5P x 0.20 + 0.5P x 0.21 = 0.205P = 4100.\nP = ₹20,000.",
  "Average of 20% and 21% is 20.5%.",
  ["Gave one half, not the whole sum.",
   "Treated all of it as compound interest.",
   "Treated all of it as simple interest."])

Q("hard",
  "A sum is lent at simple interest at R% for the first 3 years and at (R + 2)% for the next 5 years. After 8 years "
  "the total interest equals the sum. Find R.",
  ["11.25%", "12.5%", "11.75%", "13.25%"],
  "F(90, 8)",
  ["Total percent = 3R + 5(R + 2).", "This must be 100.", "8R + 10 = 100."],
  "3R + 5R + 10 = 100, so 8R = 90 and R = 11.25%.",
  "Take away the extra 2% x 5 years first: (100 - 10) / 8.",
  ["Ignored the extra 2% (100 / 8).",
   "Put the +2% on the first 3 years instead of the next 5.",
   "Gave the later rate R + 2."])

Q("hard",
  "A bank pays **8%** per annum compounded **quarterly**. What is the amount on ₹62,500 after 9 months?",
  ["₹66,325.50", "₹66,250", "₹78,732", "₹67,600"],
  "62500 * F(102, 100) ** 3",
  ["Quarterly rate = 2%.", "9 months = 3 quarters.", "1.02^3 = 1.061208."],
  "62,500 x 1.061208 = ₹66,325.50.",
  "Interest each quarter: 1,250, 1,275, 1,300.50.",
  ["Used simple interest for 9 months.",
   "Used 8% per quarter.",
   "Treated 9 months as 2 half-years at 4%."])

Q("hard",
  "What sum, invested now at **10%** compound interest (compounded annually), will grow to ₹1,33,100 in 3 years?",
  ["₹1,00,000", "₹1,02,384.62", "₹93,170", "₹1,10,000"],
  "F(133100) / F(11, 10) ** 3",
  ["Present worth = amount / (1.1)^3.", "1.1^3 = 1.331.", "133100 / 1.331."],
  "P = 1,33,100 / 1.331 = ₹1,00,000.",
  "1331 = 11^3, so the sum is 1,00,000.",
  ["Divided by 1.3 as if simple interest.",
   "Took 30% off the amount.",
   "Discounted for 2 years only."])

Q("hard",
  "A sum at compound interest amounts to ₹4,840 in 2 years and ₹5,324 in 3 years. What is the simple interest on the "
  "same sum at the same rate for 4 years?",
  ["₹1,600", "₹1,936", "₹1,856.40", "₹4,000"],
  "F(4840) / F(121, 100) * F(10, 100) * 4",
  ["Third-year interest = 5324 - 4840 = 484, so R = 10%.", "Sum = 4840 / 1.21 = 4,000.", "SI for 4 years at 10%."],
  "R = 484/4840 = 10%.\nP = 4,000.\nSI = 4000 x 10 x 4 / 100 = ₹1,600.",
  "Once P and R are known, SI is just 40% of P.",
  ["Took ₹484 as the yearly simple interest.",
   "Worked out compound interest for 4 years.",
   "Gave the sum, not the interest."])

Q("hard",
  "On ₹10,000 for 1 year at **12%** per annum, what is the difference between compound interest compounded "
  "half-yearly and simple interest?",
  ["₹36", "₹0", "₹1,236", "₹144"],
  "10000 * (F(106, 100) ** 2 - 1) - 1200",
  ["Half-yearly: 6% twice, factor 1.1236.", "SI for 1 year = ₹1,200.", "CI = 1,236."],
  "CI = 10000 x 0.1236 = 1,236. SI = 1,200. Difference = ₹36.",
  "Interest on the first half-year's ₹600 at 6% = ₹36.",
  ["Thought CI and SI are equal for one year, missing the half-yearly compounding.",
   "Gave the compound interest.",
   "Used the 2-year annual formula with 12%."])


# --------------------------------------------------------------------------------------------------- similar question links

def _link():
    by_level = {}
    for q in QUESTIONS:
        by_level.setdefault(q["level"], []).append(q)
    prefix = {"easy": "e", "medium": "m", "hard": "h"}
    for lv, qs in by_level.items():
        n = len(qs)
        for i, q in enumerate(qs):
            others = [j for j in (i - 1, i + 1, i + 2) if 0 <= j < n][:2]
            if len(others) < 2:
                others = [j for j in (i - 2, i - 1) if 0 <= j < n]
            q.setdefault("similar", [f"{prefix[lv]}{j + 1}" for j in others])


_link()
