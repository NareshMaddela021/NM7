"""Percentages: 40 easy, 40 medium, 20 hard.

Each question is written with the right answer first; build with --balance to spread the answer slots.
"""

from fractions import Fraction as F

QUESTIONS = []
_TAGS = []


def Q(level, tag, text, options, check, hints, solution, shortcut, distractors, m=None, s=None, values=None):
    q = {
        "level": {"e": "easy", "m": "medium", "h": "hard"}[level],
        "text": text,
        "options": options,
        "answer": 0,
        "check": check,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": m or 1, "text": distractors[m or 1]},
        "distractors": distractors,
    }
    if s:
        q["seconds"] = s
    if values:
        q["values"] = values
    QUESTIONS.append(q)
    _TAGS.append(tag)


# ---------------------------------------------------------------- easy

Q("e", "basic",
  "Riya scored 42 marks out of 60 in a maths class test. What percentage of the marks did she score?",
  ["70%", "30%", "42%", "84%"], "F(42, 60) * 100",
  ["Percentage = marks scored / total marks x 100.", "Work out 42 / 60 first.", "42 / 60 = 0.7."],
  "Percentage = 42 / 60 x 100 = 0.7 x 100 = 70%.",
  "42 / 60 = 7 / 10, and 7 / 10 is 70%.",
  {1: "This is the share of marks she lost (18 out of 60), not the share she scored.",
   2: "Took the marks themselves as the percentage, ignoring that the test is out of 60.",
   3: "Divided by 50 instead of 60."})

Q("e", "basic",
  "At a cricket stadium in Chennai, 360 tickets were booked online for a match. 15% of the bookings were cancelled. How many tickets were cancelled?",
  ["54", "306", "36", "45"], "F(360 * 15, 100)",
  ["Find 15% of 360.", "10% of 360 is 36; 5% is half of that.", "36 + 18."],
  "15% of 360 = 360 x 15 / 100 = 54 tickets.",
  "10% = 36, 5% = 18, so 15% = 54.",
  {1: "This is the number of tickets that stayed booked (360 - 54).",
   2: "Took only 10% of 360.",
   3: "Treated 15% as 1/8 of 360."})

Q("e", "fraction",
  "In a class, 3/8 of the students come to school by bus. What percentage of the class comes by bus?",
  ["37.5%", "38%", "62.5%", "33.33%"], "F(3, 8) * 100",
  ["Multiply the fraction by 100.", "1/8 is 12.5%.", "3 x 12.5%."],
  "3/8 x 100 = 300 / 8 = 37.5%.",
  "Remember 1/8 = 12.5%, so 3/8 = 37.5%.",
  {1: "Rounded 37.5 up to a whole number; the exact value is 37.5%.",
   2: "This is the share that does not come by bus (5/8).",
   3: "Took 3/8 as roughly 1/3."})

Q("e", "fraction",
  "A vegetable seller says 12.5% of her tomatoes got squashed on the way to the market. What fraction of the tomatoes got squashed?",
  ["1/8", "1/12", "1/4", "8/100"], "F(1, 8)",
  ["Write 12.5% as 12.5 / 100.", "Multiply top and bottom by 2: 25 / 200.", "25 / 200 simplifies to 1 / 8."],
  "12.5% = 12.5 / 100 = 125 / 1000 = 1 / 8.",
  "12.5% is half of 25%, and 25% is 1/4, so 12.5% is 1/8.",
  {1: "Read 12.5 as if it were 12 and wrote 1/12.",
   2: "Mixed it up with 25%.",
   3: "Swapped the digits and wrote 8 out of 100."})

Q("e", "change",
  "The price of petrol in a city went up from ₹96 to ₹102 per litre. By what percentage did the price rise?",
  ["6.25%", "6%", "5.88%", "106.25%"], "F(102 - 96, 96) * 100",
  ["The rise is ₹6.", "Percent change is always on the old price.", "6 / 96 x 100."],
  "Rise = 102 - 96 = ₹6.\nPercent rise = 6 / 96 x 100 = 6.25%.",
  "6 / 96 = 1 / 16, and 1/16 = 6.25%.",
  {1: "Took the ₹6 rise itself as the percentage.",
   2: "Divided the rise by the new price (6 / 102) instead of the old price.",
   3: "Gave the new price as a percentage of the old one instead of the rise."})

Q("e", "change",
  "A laptop that cost ₹50,000 last year now costs ₹42,000. What is the percentage decrease in its price?",
  ["16%", "8%", "19.05%", "84%"], "F(50000 - 42000, 50000) * 100",
  ["The fall in price is ₹8,000.", "Compare the fall with the original price.", "8,000 / 50,000 x 100."],
  "Decrease = 50,000 - 42,000 = ₹8,000.\nPercent decrease = 8,000 / 50,000 x 100 = 16%.",
  "8 / 50 = 16 / 100 = 16%.",
  {1: "Wrote the drop in thousands (8) as the percentage.",
   2: "Divided the fall by the new price (8,000 / 42,000).",
   3: "Gave the new price as a percentage of the old one."})

Q("e", "basic",
  "What is 25% of 25% of 640?",
  ["40", "160", "320", "10"], "640 * F(1, 4) * F(1, 4)",
  ["25% is one quarter.", "Take a quarter of 640 first.", "A quarter of 160."],
  "25% of 640 = 160.\n25% of 160 = 40.",
  "25% of 25% is 1/4 x 1/4 = 1/16; 640 / 16 = 40.",
  {1: "Stopped after taking 25% only once.",
   2: "Added the percentages to 50% and took half of 640.",
   3: "Took 25% three times."})

Q("e", "population",
  "A village near Nashik has 12,000 people. Its population grows by 5% in a year. What will the population be after one year?",
  ["12,600", "12,005", "600", "12,500"], "12000 * F(105, 100)",
  ["Find 5% of 12,000.", "5% of 12,000 is 600.", "Add the increase to 12,000."],
  "Increase = 5% of 12,000 = 600.\nNew population = 12,000 + 600 = 12,600.",
  "Multiply by 1.05: 12,000 x 1.05 = 12,600.",
  {1: "Added 5 people instead of 5 percent.",
   2: "Gave only the increase, not the new population.",
   3: "Took 5% of 10,000 instead of 12,000."})

Q("e", "income",
  "Sneha earns ₹28,000 a month and pays 35% of it as rent. How much money does she have left after paying rent?",
  ["₹18,200", "₹9,800", "₹27,965", "₹19,600"], "28000 * F(65, 100)",
  ["Rent is 35% of 28,000.", "35% of 28,000 = ₹9,800.", "Subtract the rent from her salary."],
  "Rent = 35% of 28,000 = ₹9,800.\nLeft = 28,000 - 9,800 = ₹18,200.",
  "She keeps 65%: 0.65 x 28,000 = ₹18,200.",
  {1: "This is the rent, not what is left.",
   2: "Took off ₹35 instead of 35 percent.",
   3: "Took off 30% instead of 35%."})

Q("e", "whole",
  "18% of a number is 54. What is the number?",
  ["300", "9.72", "72", "324"], "F(54 * 100, 18)",
  ["If 18% is 54, find 1% first.", "1% is 54 / 18 = 3.", "100% is 100 x 3."],
  "1% = 54 / 18 = 3.\nThe number = 3 x 100 = 300.",
  "Number = 54 x 100 / 18 = 300.",
  {1: "Found 18% of 54 instead of the number whose 18% is 54.",
   2: "Added 18 to 54 instead of scaling up to 100%.",
   3: "Treated 18% as about 1/6 and multiplied 54 by 6."})

Q("e", "basic",
  "A dairy in Anand had 40 litres of milk in a can. 2.5 litres spilled while loading. What percentage of the milk spilled?",
  ["6.25%", "2.5%", "16%", "93.75%"], "F(5, 2) / 40 * 100",
  ["Compare the spilled milk with the full can.", "2.5 / 40 = ?", "2.5 / 40 = 1 / 16."],
  "Spilled = 2.5 / 40 x 100 = 6.25%.",
  "2.5 / 40 = 1 / 16 = 6.25%.",
  {1: "Took the litres spilled as the percentage.",
   2: "Divided 40 by 2.5 instead of 2.5 by 40.",
   3: "This is the share of milk that did not spill."})

Q("e", "votes",
  "In a college election with two candidates, the winner got 55% of the 8,400 valid votes. How many votes did the other candidate get?",
  ["3,780", "4,620", "840", "3,360"], "8400 * F(45, 100)",
  ["The loser got the rest of the votes.", "100% - 55% = 45%.", "45% of 8,400."],
  "Loser's share = 100% - 55% = 45%.\n45% of 8,400 = 3,780.",
  "10% of 8,400 is 840; 45% is 4.5 x 840 = 3,780.",
  {1: "These are the winner's votes, not the loser's.",
   2: "This is the winning margin (10% of the votes).",
   3: "Took 40% instead of 45%."})

Q("e", "exam",
  "A university exam is out of 600 marks and a student needs 35% to pass. How many marks does a student need to pass?",
  ["210", "235", "180", "390"], "600 * F(35, 100)",
  ["Find 35% of 600.", "1% of 600 is 6.", "35 x 6."],
  "Pass marks = 35% of 600 = 35 x 6 = 210.",
  "1% of 600 = 6, so 35% = 210.",
  {1: "Added 35 marks to 200 instead of working out 35%.",
   2: "Took 30% of 600.",
   3: "This is 65% of 600, the marks a student can lose and still pass."})

Q("e", "change",
  "A halwai's recipe uses 250 g of sugar. For a festival order he wants to make 40% more of the sweet. How much sugar will he need?",
  ["350 g", "290 g", "100 g", "400 g"], "250 * F(140, 100)",
  ["40% more means the old amount plus 40% of it.", "40% of 250 g is 100 g.", "250 + 100."],
  "Extra = 40% of 250 = 100 g.\nTotal = 250 + 100 = 350 g.",
  "Multiply by 1.4: 250 x 1.4 = 350 g.",
  {1: "Added 40 g instead of 40 percent.",
   2: "Gave only the extra sugar.",
   3: "Took 60% more instead of 40% more."})

Q("e", "fraction",
  "Write 0.045 as a percentage.",
  ["4.5%", "0.45%", "45%", "0.045%"], "F(45, 1000) * 100",
  ["To turn a decimal into a percentage, multiply by 100.", "Moving the point two places right.", "0.045 x 100."],
  "0.045 x 100 = 4.5%.",
  "Shift the decimal point two places to the right.",
  {1: "Moved the decimal point only one place.",
   2: "Moved the decimal point three places.",
   3: "Just added a percent sign without multiplying by 100."})

Q("e", "units",
  "What percentage of 2 hours is 18 minutes?",
  ["15%", "9%", "30%", "18%"], "F(18, 120) * 100",
  ["Put both in the same unit first.", "2 hours = 120 minutes.", "18 / 120 x 100."],
  "2 hours = 120 minutes.\n18 / 120 x 100 = 15%.",
  "18 / 120 = 3 / 20 = 15%.",
  {1: "Took 18 out of 200 by treating 2 hours as 200 minutes.",
   2: "Compared 18 minutes with 1 hour only (60 minutes).",
   3: "Took the 18 minutes as the percentage."})

Q("e", "units",
  "A toffee costs 35 paise. What percentage of ₹5 is its price?",
  ["7%", "35%", "0.7%", "70%"], "F(35, 500) * 100",
  ["₹1 = 100 paise.", "₹5 = 500 paise.", "35 / 500 x 100."],
  "₹5 = 500 paise.\n35 / 500 x 100 = 7%.",
  "35 / 5 = 7, and that is already the percentage of 500.",
  {1: "Compared 35 paise with ₹1 (100 paise) instead of ₹5.",
   2: "Treated ₹5 as 5,000 paise.",
   3: "Treated ₹5 as 50 paise."})

Q("e", "basic",
  "A school had 50 working days in a term. Arun was present on 45 of them. On what percentage of the days was he absent?",
  ["10%", "5%", "90%", "11.11%"], "F(50 - 45, 50) * 100",
  ["He was absent on 5 days.", "Compare 5 with the 50 working days.", "5 / 50 x 100."],
  "Days absent = 50 - 45 = 5.\nPercentage absent = 5 / 50 x 100 = 10%.",
  "5 out of 50 is the same as 10 out of 100.",
  {1: "Took the 5 days as the percentage.",
   2: "This is his attendance, not his absence.",
   3: "Divided the 5 absent days by the 45 present days."})

Q("e", "basic",
  "During a Diwali sale, a saree marked at ₹1,200 is offered at 30% off. How much does a buyer pay?",
  ["₹840", "₹360", "₹1,170", "₹900"], "1200 * F(70, 100)",
  ["Find the amount taken off first.", "30% of 1,200 = ₹360.", "Subtract it from 1,200."],
  "Discount = 30% of 1,200 = ₹360.\nPrice paid = 1,200 - 360 = ₹840.",
  "Pay 70%: 0.7 x 1,200 = ₹840.",
  {1: "Gave the discount instead of the price paid.",
   2: "Took off ₹30 instead of 30 percent.",
   3: "Took 25% off instead of 30%."})

Q("e", "basic",
  "A restaurant bill comes to ₹2,400 before tax. GST of 18% is added. What is the total bill?",
  ["₹2,832", "₹2,418", "₹432", "₹2,640"], "2400 * F(118, 100)",
  ["Find 18% of 2,400.", "18% of 2,400 = ₹432.", "Add it to 2,400."],
  "GST = 18% of 2,400 = ₹432.\nTotal = 2,400 + 432 = ₹2,832.",
  "Multiply by 1.18: 2,400 x 1.18 = ₹2,832.",
  {1: "Added ₹18 instead of 18 percent.",
   2: "Gave only the tax.",
   3: "Added 10% instead of 18%."})

Q("e", "basic",
  "A watermelon weighing 5 kg is 92% water. What is the weight of the part that is not water?",
  ["400 g", "4.6 kg", "920 g", "800 g"], "F(400)",
  ["The non-water part is 100% - 92% = 8%.", "Find 8% of 5 kg.", "8% of 5,000 g."],
  "Non-water part = 8% of 5 kg = 0.08 x 5,000 g = 400 g.",
  "8% of 5 = 0.4 kg = 400 g.",
  {1: "This is the weight of the water, not the rest.",
   2: "Took 92% of 1 kg.",
   3: "Took 8% of 10 kg."},
  values=[F(400), F(4600), F(920), F(800)])

Q("e", "basic",
  "A batsman scored 144 runs, including 12 fours and 4 sixes. What percentage of his runs came from boundaries?",
  ["50%", "33.33%", "16.67%", "11.11%"], "F(12 * 4 + 4 * 6, 144) * 100",
  ["Runs from fours = 12 x 4; from sixes = 4 x 6.", "Boundary runs = 48 + 24 = 72.", "72 / 144 x 100."],
  "Boundary runs = 12 x 4 + 4 x 6 = 48 + 24 = 72.\n72 / 144 x 100 = 50%.",
  "72 is exactly half of 144.",
  {1: "Counted only the runs from fours (48).",
   2: "Counted only the runs from sixes (24).",
   3: "Counted the 16 boundary shots as 16 runs."})

Q("e", "compare",
  "Meena earns 25% more than Sunil. By what percentage is Sunil's income less than Meena's?",
  ["20%", "25%", "75%", "12.5%"], "F(25, 125) * 100",
  ["Take Sunil's income as 100.", "Then Meena earns 125.", "The gap of 25 is compared with Meena's 125."],
  "Let Sunil earn 100. Meena earns 125.\nSunil is 25 less than 125, so 25 / 125 x 100 = 20% less.",
  "If A is r% more than B, B is r / (100 + r) x 100 less: 25 / 125 = 20%.",
  {1: "Assumed the percentage is the same both ways.",
   2: "Gave 100% - 25%.",
   3: "Halved 25%."})

Q("e", "consumption",
  "The price of rice goes up by 10%. By what percentage must a family cut the amount of rice it buys so that it spends the same money as before?",
  ["9 1/11%", "10%", "11 1/9%", "90 10/11%"], "F(10, 110) * 100",
  ["Take the old price as 100 and the new price as 110.", "The family can now buy 100 / 110 of the old amount.", "The cut is 10 / 110 of the old amount."],
  "Old price 100, new price 110. Same money buys 100 / 110 of the old amount.\nCut = 10 / 110 x 100 = 9 1/11%.",
  "Cut = r / (100 + r) x 100 = 10 / 110 x 100 = 9 1/11%.",
  {1: "Assumed the cut equals the price rise.",
   2: "Divided 10 by 90 instead of 110.",
   3: "Gave the amount still bought, not the cut."})

Q("e", "points",
  "A bank raised its interest rate on savings from 8% to 10% a year. By what percentage did the rate itself increase?",
  ["25%", "2%", "20%", "80%"], "F(10 - 8, 8) * 100",
  ["The rate went up by 2 percentage points.", "Compare those 2 points with the old rate of 8.", "2 / 8 x 100."],
  "Rise = 10 - 8 = 2 points.\nPercent increase = 2 / 8 x 100 = 25%.",
  "2 out of 8 is 1/4, which is 25%.",
  {1: "Gave the rise in percentage points, not the percentage increase.",
   2: "Divided the rise by the new rate (2 / 10).",
   3: "Gave the old rate as a percentage of the new one."})

Q("e", "votes",
  "A town in Kerala has 25,000 registered voters, and 72% of them voted. How many voters did not vote?",
  ["7,000", "18,000", "2,800", "7,500"], "25000 * F(28, 100)",
  ["Those who did not vote are 100% - 72%.", "That is 28%.", "28% of 25,000."],
  "Did not vote = 28% of 25,000 = 7,000.",
  "1% of 25,000 is 250; 28 x 250 = 7,000.",
  {1: "This is the number who voted.",
   2: "Took 28% of 10,000 instead of 25,000.",
   3: "Rounded 28% up to 30%."})

Q("e", "whole",
  "In a school, 40% of the students are girls. There are 270 boys. How many students are there in all?",
  ["450", "675", "378", "540"], "F(270 * 100, 60)",
  ["Boys are 100% - 40% = 60% of the school.", "So 60% = 270.", "1% = 4.5."],
  "Boys = 60% of the total = 270.\nTotal = 270 x 100 / 60 = 450.",
  "60% is 3/5, so total = 270 x 5 / 3 = 450.",
  {1: "Treated the 270 boys as 40% of the school.",
   2: "Added 40% of 270 to 270.",
   3: "Doubled 270, assuming boys are half the school."})

Q("e", "income",
  "Ravi had ₹5,000. He spent 60% of it on college fees and then 25% of what was left on books. How much money does he have now?",
  ["₹1,500", "₹750", "₹1,250", "₹2,000"], "5000 * F(40, 100) * F(75, 100)",
  ["After fees he has 40% of 5,000.", "That is ₹2,000.", "He spends 25% of 2,000 = ₹500 on books."],
  "After fees: 40% of 5,000 = ₹2,000.\nBooks: 25% of 2,000 = ₹500.\nLeft: 2,000 - 500 = ₹1,500.",
  "5,000 x 0.4 x 0.75 = ₹1,500.",
  {1: "Took 25% of the whole ₹5,000 for books: 2,000 - 1,250 = ₹750.",
   2: "Gave 25% of ₹5,000 (the wrong book money) instead of what is left.",
   3: "Stopped after paying fees and forgot the books."})

Q("e", "basic",
  "Kiran's mobile plan gives 1.5 GB of data a day. Yesterday she used 1.2 GB. What percentage of the day's data was left unused?",
  ["20%", "30%", "80%", "25%"], "F(3, 10) / F(3, 2) * 100",
  ["Unused data = 1.5 - 1.2 = 0.3 GB.", "Compare 0.3 with the full 1.5 GB.", "0.3 / 1.5 x 100."],
  "Unused = 0.3 GB.\n0.3 / 1.5 x 100 = 20%.",
  "0.3 is one fifth of 1.5, which is 20%.",
  {1: "Wrote 0.3 GB as 30%.",
   2: "This is the share she used.",
   3: "Divided 0.3 by 1.2 (the data used) instead of 1.5."})

Q("e", "successive",
  "A shop raised the price of a pressure cooker by 10%, and a month later raised the new price by 10% again. What is the total percentage increase?",
  ["21%", "20%", "11%", "1%"], "(F(11, 10) * F(11, 10) - 1) * 100",
  ["The second 10% is on the already raised price.", "Take the price as 100: after one rise, 110.", "10% of 110 is 11, so the price becomes 121."],
  "Start at 100. After the first rise: 110. After the second: 110 + 11 = 121.\nTotal increase = 21%.",
  "a + b + ab/100 = 10 + 10 + 1 = 21%.",
  {1: "Added the two rises as if both were on the original price.",
   2: "Counted only the second rise of 11 rupees per 100.",
   3: "Kept only the extra 1% that comes from the rise on a rise."})

Q("e", "whole",
  "After a 20% cut, the price of a school bag is ₹360. What was the price before the cut?",
  ["₹450", "₹432", "₹380", "₹300"], "F(360 * 100, 80)",
  ["After the cut the bag costs 80% of the old price.", "So 80% of the old price = 360.", "Old price = 360 / 0.8."],
  "80% of the old price = 360.\nOld price = 360 x 100 / 80 = ₹450.",
  "Divide by 0.8: 360 / 0.8 = 450.",
  {1: "Added 20% of ₹360 to ₹360, but the 20% was taken from the old price.",
   2: "Added ₹20 instead of finding the old price.",
   3: "Took 20% off ₹360 again."})

Q("e", "exam",
  "In an online quiz of 80 questions, Divya attempted all of them and got 48 right. What percentage did she get wrong?",
  ["40%", "60%", "32%", "66.67%"], "F(80 - 48, 80) * 100",
  ["She got 80 - 48 = 32 wrong.", "Compare 32 with 80.", "32 / 80 x 100."],
  "Wrong answers = 32.\n32 / 80 x 100 = 40%.",
  "32 / 80 = 4 / 10 = 40%.",
  {1: "This is the percentage she got right.",
   2: "Took the 32 wrong answers as the percentage.",
   3: "Divided 32 wrong by 48 right."})

Q("e", "basic",
  "What is 2.5% of ₹4,800?",
  ["₹120", "₹1,200", "₹12", "₹192"], "4800 * F(5, 2) / 100",
  ["1% of 4,800 is 48.", "2.5% is 2.5 times that.", "2.5 x 48."],
  "1% of 4,800 = 48.\n2.5% = 2.5 x 48 = ₹120.",
  "2.5% is 1/40; 4,800 / 40 = 120.",
  {1: "Took 25% instead of 2.5%.",
   2: "Took 0.25% instead of 2.5%.",
   3: "Took 4% of 4,800."})

Q("e", "basic",
  "A sleeper coach on a train has 72 berths. On a weekday, 54 berths were booked. What percentage of the coach was booked?",
  ["75%", "54%", "25%", "133.33%"], "F(54, 72) * 100",
  ["Compare 54 with 72.", "54 / 72 simplifies.", "54 / 72 = 3 / 4."],
  "54 / 72 x 100 = 75%.",
  "Both are multiples of 18: 54 / 72 = 3 / 4 = 75%.",
  {1: "Took the number of booked berths as the percentage.",
   2: "This is the share left empty.",
   3: "Divided 72 by 54."})

Q("e", "income",
  "A potter made 250 diyas for Diwali. He sold 30% of them in the morning and 40% of the remaining diyas in the evening. How many diyas were left unsold?",
  ["105", "75", "70", "145"], "250 * F(70, 100) * F(60, 100)",
  ["After the morning, 70% of 250 = 175 are left.", "In the evening he sells 40% of 175.", "175 - 70."],
  "Morning: sold 75, left 175.\nEvening: sold 40% of 175 = 70, left 105.",
  "250 x 0.7 x 0.6 = 105.",
  {1: "Took both percentages of 250 and left 30% of 250.",
   2: "Gave the number sold in the evening.",
   3: "This is the total number sold, not the number left."})

Q("e", "change",
  "Ramesh's weight dropped from 80 kg to 68 kg after a fitness plan. What percentage of his weight did he lose?",
  ["15%", "12%", "17.65%", "85%"], "F(12, 80) * 100",
  ["He lost 12 kg.", "Compare the loss with his old weight.", "12 / 80 x 100."],
  "Loss = 80 - 68 = 12 kg.\n12 / 80 x 100 = 15%.",
  "12 / 80 = 3 / 20 = 15%.",
  {1: "Took the kilograms lost as the percentage.",
   2: "Divided by his new weight of 68 kg.",
   3: "Gave his new weight as a percentage of the old."})

Q("e", "compare",
  "x% of 200 is equal to 30% of 500. What is x?",
  ["75", "150", "60", "12"], "F(30 * 500, 200)",
  ["Work out 30% of 500 first.", "30% of 500 = 150.", "150 is what percent of 200?"],
  "30% of 500 = 150.\nx% of 200 = 150, so x = 150 / 200 x 100 = 75.",
  "x = 30 x 500 / 200 = 75.",
  {1: "Stopped at 30% of 500 and did not turn it into a percent of 200.",
   2: "Took 30% of 200.",
   3: "Divided 30 x 200 by 500, putting the numbers in the wrong places."})

Q("e", "change",
  "Sanjay's bike gave 40 km per litre. After a service it gives 46 km per litre. By what percentage did the mileage improve?",
  ["15%", "6%", "13.04%", "115%"], "F(6, 40) * 100",
  ["The mileage rose by 6 km per litre.", "Compare the rise with the old mileage.", "6 / 40 x 100."],
  "Rise = 46 - 40 = 6.\n6 / 40 x 100 = 15%.",
  "6 / 40 = 3 / 20 = 15%.",
  {1: "Took the rise of 6 km as the percentage.",
   2: "Divided the rise by the new mileage, 46.",
   3: "Gave the new mileage as a percentage of the old."})

Q("e", "whole",
  "When 10% of a number is added to 20, the result is 35. What is the number?",
  ["150", "15", "550", "350"], "F(35 - 20, 1) * 10",
  ["10% of the number = 35 - 20.", "10% of the number is 15.", "The whole number is 10 times 15."],
  "10% of the number = 35 - 20 = 15.\nNumber = 15 x 10 = 150.",
  "10% is one tenth, so multiply 15 by 10.",
  {1: "Stopped at 10% of the number.",
   2: "Added 35 + 20 and took that as 10%.",
   3: "Took 35 as 10% of the number."})

Q("e", "basic",
  "Pooja got a Diwali bonus of ₹6,000 and gave 12.5% of it to her younger sister. How much did her sister get?",
  ["₹750", "₹480", "₹600", "₹5,250"], "6000 * F(1, 8)",
  ["12.5% is 1/8.", "One eighth of 6,000.", "6,000 / 8."],
  "12.5% of 6,000 = 6,000 / 8 = ₹750.",
  "12.5% = 1/8, so divide by 8.",
  {1: "Divided 6,000 by 12.5 instead of taking 12.5% of it.",
   2: "Took only 10%.",
   3: "This is what Pooja kept."})

# ---------------------------------------------------------------- medium

Q("m", "successive",
  "A shoe shop gives a discount of 20% and then a further 10% on the reduced price at the counter. What single discount is the same as these two?",
  ["28%", "30%", "2%", "72%"], "(1 - F(8, 10) * F(9, 10)) * 100",
  ["The second discount is on the already reduced price.", "Take the price as 100. After 20% off it is 80.", "10% off 80 leaves 72."],
  "Price 100. After 20% off: 80. After 10% off: 72.\nTotal discount = 28%.",
  "a + b - ab/100 = 20 + 10 - 2 = 28%.",
  {1: "Added the two discounts as if both were on the marked price.",
   2: "Kept only the 2% overlap between the two discounts.",
   3: "Gave the price paid (72%) instead of the discount."})

Q("m", "consumption",
  "The price of onions rose by 60%. A family cut down on onions so that its spending on them rose by only 20%. By what percentage did the family cut the quantity it buys?",
  ["25%", "40%", "33.33%", "20%"], "(1 - F(120, 160)) * 100",
  ["Spending = price x quantity.", "New spending 120 = new price 160 x new quantity.", "New quantity = 120 / 160 of the old."],
  "Take old price, quantity and spending as 100, 1, 100.\nNew price 160, new spending 120, so quantity = 120 / 160 = 0.75.\nCut = 25%.",
  "Quantity factor = 1.2 / 1.6 = 3/4, a 25% cut.",
  {1: "Subtracted the percentages: 60 - 20 = 40.",
   2: "Divided the 40 point gap by 120 instead of 160.",
   3: "Took the spending rise as the cut."})

Q("m", "population",
  "The population of a town was 50,000. It rose by 10% in the first year and fell by 10% in the second year. What was the population at the end of the second year?",
  ["49,500", "50,000", "45,000", "55,000"], "50000 * F(11, 10) * F(9, 10)",
  ["The 10% fall is on the higher population.", "After year one: 55,000.", "10% of 55,000 is 5,500."],
  "Year 1: 50,000 x 1.1 = 55,000.\nYear 2: 55,000 x 0.9 = 49,500.",
  "A rise and an equal fall of r% always give a net fall of r^2/100% = 1%: 50,000 x 0.99.",
  {1: "Assumed a 10% rise and a 10% fall cancel out.",
   2: "Took the 10% fall from 50,000 twice.",
   3: "Stopped after the first year."})

Q("m", "compare",
  "Neha's salary is 20% less than Arjun's. By what percentage is Arjun's salary more than Neha's?",
  ["25%", "20%", "16.67%", "80%"], "F(20, 80) * 100",
  ["Take Arjun's salary as 100.", "Neha earns 80.", "Arjun's extra 20 is compared with Neha's 80."],
  "Arjun 100, Neha 80.\nArjun earns 20 more than 80: 20 / 80 x 100 = 25% more.",
  "r / (100 - r) x 100 = 20 / 80 = 25%.",
  {1: "Assumed the percentage is the same both ways.",
   2: "Divided 20 by 120 instead of by 80.",
   3: "Gave Neha's salary as a percentage of Arjun's."})

Q("m", "exam",
  "In a test, a student who scores 30% fails by 24 marks, while another who scores 42% gets 12 marks more than the pass mark. What are the pass marks?",
  ["114", "300", "90", "126"], "F(3, 10) * 300 + 24",
  ["The two scores differ by 42% - 30% = 12% of the total.", "In marks, they differ by 24 + 12 = 36.", "So 12% of the total is 36."],
  "12% of the total = 24 + 12 = 36, so the total = 300.\nPass marks = 30% of 300 + 24 = 90 + 24 = 114.",
  "Total = (24 + 12) / 0.12 = 300; pass = 90 + 24.",
  {1: "Gave the maximum marks, not the pass marks.",
   2: "Gave 30% of the total and forgot to add the 24 marks.",
   3: "Took 42% of 300 without taking away the 12 extra marks."})

Q("m", "votes",
  "In a municipal election between two candidates, the winner got 58% of the valid votes and won by 1,120 votes. How many valid votes were cast?",
  ["7,000", "1,931", "6,720", "8,000"], "F(1120, 1) / F(16, 100)",
  ["The loser got 42%.", "The winning margin is 58% - 42% = 16%.", "16% of the votes = 1,120."],
  "Margin = 58% - 42% = 16% of valid votes.\n16% = 1,120, so total = 1,120 / 0.16 = 7,000.",
  "Total = margin / (2 x winner% - 100%) = 1,120 / 0.16.",
  {1: "Treated 1,120 as 58% of the votes.",
   2: "Treated 16% as one sixth and multiplied 1,120 by 6.",
   3: "Took the margin as 14% of the total."})

Q("m", "votes",
  "In a panchayat election, 15,000 votes were cast and 20% of them were invalid. The winner got 65% of the valid votes. How many votes did the loser get, if there were only two candidates?",
  ["4,200", "5,250", "7,800", "3,000"], "15000 * F(80, 100) * F(35, 100)",
  ["First find the valid votes.", "Valid votes = 80% of 15,000 = 12,000.", "The loser got 35% of 12,000."],
  "Valid votes = 12,000.\nLoser = 35% of 12,000 = 4,200.",
  "15,000 x 0.8 x 0.35 = 4,200.",
  {1: "Took 35% of all 15,000 votes, including the invalid ones.",
   2: "These are the winner's votes.",
   3: "Gave the number of invalid votes."})

Q("m", "area",
  "The length of a rectangular plot is increased by 20% and its breadth is decreased by 20%. What happens to its area?",
  ["It decreases by 4%", "It stays the same", "It increases by 4%", "It decreases by 20%"], "-4",
  ["New area = 1.2 x 0.8 of the old area.", "1.2 x 0.8 = 0.96.", "0.96 is 4% less than 1."],
  "New area = 1.2L x 0.8B = 0.96 LB.\nThe area falls by 4%.",
  "a + b + ab/100 = 20 - 20 - 4 = -4%.",
  {1: "Assumed a 20% rise and a 20% fall cancel.",
   2: "Got the size of the change right but the direction wrong.",
   3: "Took only the breadth's change."},
  values=[F(-4), F(0), F(4), F(-20)])

Q("m", "area",
  "Each side of a square garden is increased by 30%. By what percentage does its area increase?",
  ["69%", "60%", "30%", "90%"], "(F(13, 10) ** 2 - 1) * 100",
  ["Area depends on side x side.", "New area = 1.3 x 1.3 = 1.69 of the old.", "1.69 means a 69% increase."],
  "New area = (1.3s)^2 = 1.69 s^2.\nIncrease = 69%.",
  "2a + a^2/100 = 60 + 9 = 69%.",
  {1: "Doubled 30% and forgot the 9% from the rise on a rise.",
   2: "Assumed the area grows by the same percent as the side.",
   3: "Multiplied 30 by 3."})

Q("m", "mixture",
  "A 40-litre salt solution is 15% salt. 10 litres of water evaporate from it. What is the percentage of salt now?",
  ["20%", "15%", "25%", "11.25%"], "F(6, 30) * 100",
  ["Salt does not evaporate.", "Salt = 15% of 40 = 6 litres.", "Now there are 30 litres in all."],
  "Salt = 6 litres. New volume = 30 litres.\nSalt % = 6 / 30 x 100 = 20%.",
  "Salt stays fixed: 15 x 40 / 30 = 20%.",
  {1: "Thought the salt percentage stays the same.",
   2: "Added 10 to the 15% as if the evaporated litres were percentage points.",
   3: "Took 15% of the remaining 30 litres as the salt and compared it with 40."})

Q("m", "mixture",
  "Fresh grapes are 90% water and raisins are 20% water. How many kilograms of raisins can be made from 50 kg of fresh grapes?",
  ["6.25 kg", "5 kg", "40 kg", "10 kg"], "F(5, 1) / F(8, 10)",
  ["Only the water dries out; the pulp stays.", "Pulp in grapes = 10% of 50 = 5 kg.", "In raisins the pulp is 80% of the weight."],
  "Pulp = 5 kg. In raisins, 80% of the weight is pulp.\nRaisins = 5 / 0.8 = 6.25 kg.",
  "50 x 10 / 80 = 6.25 kg.",
  {1: "Forgot that raisins still have 20% water.",
   2: "Took 80% of 50 kg.",
   3: "Took 20% of 50 kg."})

Q("m", "income",
  "Vikram saves 25% of his income. His income goes up by 20% and his spending goes up by 10%. By what percentage do his savings increase?",
  ["50%", "10%", "30%", "37.5%"], "(F(120 - F(165, 2), 25) - 1) * 100",
  ["Take income 100, spending 75, savings 25.", "New income 120, new spending 82.5.", "New savings = 37.5."],
  "Income 100, spending 75, savings 25.\nNew income 120, new spending 82.5, new savings 37.5.\nIncrease = 12.5 / 25 x 100 = 50%.",
  "Use income 100 and work in rupees; savings go from 25 to 37.5.",
  {1: "Subtracted 10% from 20%.",
   2: "Added 20% and 10%.",
   3: "Gave the new savings amount (37.5) as the percentage."})

Q("m", "compare",
  "15% of A is equal to 20% of B. What is A : B?",
  ["4:3", "3:4", "1:1", "5:4"], "(4, 3)",
  ["Write 0.15A = 0.2B.", "A / B = 0.2 / 0.15.", "0.2 / 0.15 = 4 / 3."],
  "0.15A = 0.20B, so A / B = 20 / 15 = 4 / 3.\nA : B = 4 : 3.",
  "The ratio is the percentages swapped: 20 : 15 = 4 : 3.",
  {1: "Kept the percentages in order instead of swapping them.",
   2: "Thought equal parts of A and B mean A and B are equal.",
   3: "Took 20 - 15 = 5 and paired it with 4."})

Q("m", "consumption",
  "After a 20% fall in the price of sugar, Lakshmi can buy 4 kg more sugar for ₹800. What was the price per kg before the fall?",
  ["₹50 per kg", "₹40 per kg", "₹200 per kg", "₹48 per kg"], "F(800 * 20, 100) / 4 / F(8, 10)",
  ["A 20% fall saves 20% of ₹800 = ₹160.", "That ₹160 buys the extra 4 kg at the new price.", "New price = ₹40; it is 80% of the old price."],
  "Saving = 20% of 800 = ₹160, which buys 4 kg, so the new price is ₹40 per kg.\nOld price = 40 / 0.8 = ₹50 per kg.",
  "New price = 0.2 x 800 / 4 = 40; old = 40 / 0.8 = 50.",
  {1: "Gave the reduced price, not the original.",
   2: "Divided 800 by 4 without using the 20%.",
   3: "Added 20% of 40 to 40, but the fall was 20% of the old price."})

Q("m", "successive",
  "A TV costs ₹15,000. Its price is raised by 30% and later cut by 20%. What is the final price?",
  ["₹15,600", "₹16,500", "₹15,000", "₹14,400"], "15000 * F(13, 10) * F(8, 10)",
  ["After the rise: 15,000 x 1.3.", "That is ₹19,500.", "Cut 20%: 19,500 x 0.8."],
  "After the rise: ₹19,500.\nAfter the cut: 19,500 x 0.8 = ₹15,600.",
  "Net change = 30 - 20 - 6 = +4%, so 15,000 x 1.04 = 15,600.",
  {1: "Added 30% - 20% = 10% to ₹15,000.",
   2: "Assumed the rise and cut cancel out.",
   3: "Took the net change as a 4% fall instead of a 4% rise."})

Q("m", "exam",
  "To pass, Manoj needs 40% marks overall in three papers of 100 marks each. He got 35 in the first and 42 in the second. What is the least he must score in the third paper?",
  ["43", "40", "45", "77"], "120 - 35 - 42",
  ["Total needed = 40% of 300.", "That is 120 marks.", "Take away what he already has."],
  "Needed = 40% of 300 = 120.\nThird paper = 120 - 35 - 42 = 43.",
  "120 - 77 = 43.",
  {1: "Thought he needs 40 in each paper.",
   2: "Made up only the 5 marks short in the first paper, forgetting the 2 extra in the second.",
   3: "Gave the marks he already has."})

Q("m", "population",
  "A car bought for ₹6,00,000 loses 15% of its value every year. What is its value after 2 years?",
  ["₹4,33,500", "₹4,20,000", "₹5,10,000", "₹4,50,000"], "600000 * F(85, 100) ** 2",
  ["Each year the value is 85% of the year before.", "After year 1: ₹5,10,000.", "After year 2: 5,10,000 x 0.85."],
  "Year 1: 6,00,000 x 0.85 = 5,10,000.\nYear 2: 5,10,000 x 0.85 = 4,33,500.",
  "6,00,000 x 0.85^2 = 6,00,000 x 0.7225.",
  {1: "Took 30% off the original value in one step.",
   2: "Stopped after one year.",
   3: "Took 25% off by mistake."})

Q("m", "population",
  "A city's population grows by 4% every year. It is 1,35,200 now. What was it two years ago?",
  ["1,25,000", "1,24,384", "1,24,800", "1,30,000"], "F(135200, 1) / F(104, 100) ** 2",
  ["Two years ago x 1.04 x 1.04 = 1,35,200.", "1.04 x 1.04 = 1.0816.", "Divide 1,35,200 by 1.0816."],
  "Population two years ago = 1,35,200 / 1.0816 = 1,25,000.",
  "1,35,200 / 1.04 = 1,30,000; / 1.04 = 1,25,000.",
  {1: "Took 8% off the present population (135,200 x 0.92).",
   2: "Took 4% off twice from the present figure instead of dividing.",
   3: "Went back only one year."})

Q("m", "overlap",
  "In a class test, 30% of the students failed in Maths, 25% failed in English and 10% failed in both. What percentage passed in both subjects?",
  ["55%", "45%", "35%", "65%"], "100 - (30 + 25 - 10)",
  ["Find the students who failed in at least one subject.", "Failed at least one = 30 + 25 - 10.", "That is 45%."],
  "Failed at least one = 30 + 25 - 10 = 45%.\nPassed both = 100 - 45 = 55%.",
  "100 - 30 - 25 + 10 = 55.",
  {1: "Gave the share that failed at least one subject.",
   2: "Subtracted the 10% twice instead of adding it back.",
   3: "Ignored the students who failed both."})

Q("m", "overlap",
  "In a survey of 800 people in Pune, 45% like tea, 60% like coffee and 15% like neither. How many people like both?",
  ["160", "120", "480", "40"], "800 * F(45 + 60 - 85, 100)",
  ["People who like at least one = 100% - 15% = 85%.", "Both = 45% + 60% - 85%.", "Both = 20% of 800."],
  "At least one = 85%.\nBoth = 45 + 60 - 85 = 20%.\n20% of 800 = 160.",
  "Overlap = sum of the parts - the union.",
  {1: "Used 15% as the share liking both.",
   2: "Gave the number who like coffee, not both.",
   3: "Took 45 + 60 - 100 = 5%, forgetting to take out the 15% who like neither first."})

Q("m", "successive",
  "Anita's salary was cut by 20% during a slowdown and then raised by 20% the next year. By what percentage is her salary now lower than before the cut?",
  ["4%", "0%", "20%", "2%"], "100 - 100 * F(8, 10) * F(12, 10)",
  ["Take her salary as 100.", "After the cut: 80.", "20% of 80 is 16, so she now gets 96."],
  "100 to 80 after the cut, then 80 x 1.2 = 96.\nShe is 4% below the start.",
  "A fall and a rise of r% give a net fall of r^2/100 = 4%.",
  {1: "Assumed the cut and the raise cancel.",
   2: "Counted only the cut.",
   3: "Halved the right answer."})

Q("m", "successive",
  "Gold was ₹60,000 for 10 g. Over three years its price rose by 10%, then rose by 20%, then fell by 25%. What is the price now?",
  ["₹59,400", "₹63,000", "₹60,000", "₹66,000"], "60000 * F(11, 10) * F(12, 10) * F(3, 4)",
  ["Each change is on the price at that time.", "1.1 x 1.2 x 0.75.", "That is 0.99."],
  "60,000 x 1.1 x 1.2 x 0.75 = 60,000 x 0.99 = ₹59,400.",
  "Multiply the factors first: 1.1 x 1.2 = 1.32; 1.32 x 0.75 = 0.99.",
  {1: "Added the changes: 10 + 20 - 25 = 5%.",
   2: "Assumed the rises and fall cancel.",
   3: "Stopped after the first year's rise."})

Q("m", "whole",
  "A water tank is 35% full. After 42 litres are poured in, it is 56% full. What is the capacity of the tank?",
  ["200 litres", "120 litres", "75 litres", "210 litres"], "F(42 * 100, 21)",
  ["The 42 litres filled 56% - 35% of the tank.", "That is 21% of the tank.", "21% = 42 litres."],
  "42 litres = 21% of capacity.\nCapacity = 42 x 100 / 21 = 200 litres.",
  "1% = 2 litres, so 100% = 200 litres.",
  {1: "Treated 42 litres as 35% of the tank.",
   2: "Treated 42 litres as 56% of the tank.",
   3: "Took the 42 litres as 20% of the tank, rounding 21% down."})

Q("m", "compare",
  "Tina scored 50 in a test. Sameer scored 10% less than Tina, and Ravi scored 20% more than Sameer. What did Ravi score?",
  ["54", "55", "60", "48"], "50 * F(9, 10) * F(12, 10)",
  ["First find Sameer's score.", "Sameer = 90% of 50 = 45.", "Ravi = 120% of 45."],
  "Sameer = 45.\nRavi = 45 x 1.2 = 54.",
  "50 x 0.9 x 1.2 = 54.",
  {1: "Added 20% - 10% = 10% to Tina's score.",
   2: "Took 20% more than Tina instead of than Sameer.",
   3: "Took Sameer as 20% less than Tina (40) and then added 20%."})

Q("m", "whole",
  "A number is increased by 10% and the result is increased by 20%. The final value is 1,980. What was the number?",
  ["1,500", "1,584", "1,386", "1,650"], "F(1980, 1) / (F(11, 10) * F(12, 10))",
  ["The number is multiplied by 1.1 and then by 1.2.", "That is 1.32 in all.", "Divide 1,980 by 1.32."],
  "Number x 1.32 = 1,980.\nNumber = 1,980 / 1.32 = 1,500.",
  "1,980 / 1.2 = 1,650; 1,650 / 1.1 = 1,500.",
  {1: "Took 20% off 1,980.",
   2: "Took 30% off 1,980.",
   3: "Undid only the 20% rise."})

Q("m", "mixture",
  "A 60-litre mixture of milk and water has 20% water. How much water must be added so that water makes up 40% of the mixture?",
  ["20 litres", "12 litres", "24 litres", "30 litres"], "F(48 * 100, 60) - 60",
  ["The milk stays the same: 80% of 60 = 48 litres.", "In the new mixture, milk is 60%.", "60% of the new total = 48."],
  "Milk = 48 litres, which must be 60% of the new total.\nNew total = 48 / 0.6 = 80 litres.\nWater to add = 80 - 60 = 20 litres.",
  "Keep milk fixed: 48 / 0.6 - 60 = 20.",
  {1: "Added 20% of 60 litres, as if a 20-point rise in water needs 20% of the mixture.",
   2: "Took 40% of 60 as the water to add.",
   3: "Added half the mixture."})

Q("m", "time",
  "A train usually takes 5 hours for a trip. If its speed is increased by 25%, how many minutes does it save?",
  ["60 minutes", "75 minutes", "45 minutes", "48 minutes"], "(5 - F(5, 1) / F(5, 4)) * 60",
  ["Time and speed are inversely related.", "New time = 5 / 1.25 hours.", "That is 4 hours."],
  "New time = 5 / 1.25 = 4 hours.\nTime saved = 1 hour = 60 minutes.",
  "Speed up by 1/4 means time falls by 1/5: one fifth of 5 hours = 1 hour.",
  {1: "Cut the time by 25% (75 minutes), but time falls by 20%.",
   2: "Took 15% of 5 hours.",
   3: "Took 16% of 5 hours."})

Q("m", "overlap",
  "In a company, 60% of the employees are men. 25% of the men and 40% of the women are graduates. What percentage of all employees are graduates?",
  ["31%", "32.5%", "65%", "29%"], "F(60 * 25 + 40 * 40, 100)",
  ["Take 100 employees: 60 men, 40 women.", "Graduate men = 15, graduate women = 16.", "15 + 16 out of 100."],
  "Of 100 employees: 60 men, 15 graduates; 40 women, 16 graduates.\nTotal graduates = 31%.",
  "Weighted average: 0.6 x 25 + 0.4 x 40 = 31.",
  {1: "Averaged 25% and 40% without weighting.",
   2: "Added 25% and 40%.",
   3: "Swapped the shares of men and women."})

Q("m", "income",
  "A worker's pay per hour is raised by 20%, but his working hours are cut by 10%. By what percentage does his daily pay change?",
  ["It rises by 8%", "It rises by 10%", "It rises by 2%", "It falls by 8%"], "8",
  ["Daily pay = pay per hour x hours.", "New daily pay = 1.2 x 0.9 of the old.", "1.2 x 0.9 = 1.08."],
  "New daily pay = 1.2 x 0.9 = 1.08 of the old.\nIt rises by 8%.",
  "20 - 10 - (20 x 10)/100 = 8%.",
  {1: "Subtracted 10 from 20.",
   2: "Took only the extra product term.",
   3: "Got the size right but the direction wrong."},
  values=[F(8), F(10), F(2), F(-8)])

Q("m", "exam",
  "A school cricket team won 60% of its first 40 matches. How many of the next 20 matches must it win to finish with a 70% win record?",
  ["18", "14", "12", "20"], "F(70, 100) * 60 - F(60, 100) * 40",
  ["Wins so far = 60% of 40 = 24.", "For 70% of 60 matches it needs 42 wins.", "42 - 24."],
  "Wins so far = 24. Needed out of 60 = 42.\nMore wins needed = 18.",
  "0.7 x 60 - 0.6 x 40 = 42 - 24 = 18.",
  {1: "Took 70% of the next 20 matches only.",
   2: "Took 60% of the next 20 matches.",
   3: "Thought it must win all the remaining matches."})

Q("m", "income",
  "An auto-rickshaw union raised the fare on a route from ₹40 to ₹50. The number of passengers fell by 15%. By what percentage did the total fare collected change?",
  ["It rose by 6.25%", "It rose by 10%", "It fell by 15%", "It rose by 25%"], "F(25, 4)",
  ["Fare factor = 50 / 40 = 1.25.", "Passenger factor = 0.85.", "Collection factor = 1.25 x 0.85."],
  "Collection factor = 1.25 x 0.85 = 1.0625.\nCollection rose by 6.25%.",
  "25 - 15 - (25 x 15)/100 = 6.25%.",
  {1: "Subtracted 15 from 25.",
   2: "Took only the drop in passengers.",
   3: "Took only the rise in fare."},
  values=[F(25, 4), F(10), F(-15), F(25)])

Q("m", "compare",
  "A factory exported 30% of what it produced. Next year production rose by 20% but the quantity exported stayed the same. What percentage of production is exported now?",
  ["25%", "10%", "36%", "24%"], "F(30, 120) * 100",
  ["Take production as 100: exports 30.", "New production = 120.", "Exports are still 30."],
  "Exports 30 out of new production 120.\n30 / 120 x 100 = 25%.",
  "30 / 1.2 = 25.",
  {1: "Subtracted 20 from 30.",
   2: "Raised exports by 20% too.",
   3: "Took 20% off 30."})

Q("m", "basic",
  "What percentage of the whole numbers from 1 to 50 are divisible by 3 or by 5?",
  ["46%", "52%", "26%", "40%"], "F(len([n for n in range(1, 51) if n % 3 == 0 or n % 5 == 0]), 50) * 100",
  ["Multiples of 3 up to 50: 16.", "Multiples of 5 up to 50: 10.", "Multiples of 15 are counted twice: 3 of them."],
  "16 + 10 - 3 = 23 numbers.\n23 / 50 x 100 = 46%.",
  "Count with the overlap taken out once, then double (out of 50).",
  {1: "Added 16 and 10 without removing the multiples of 15.",
   2: "Gave the count of 26 numbers (overlap not removed) as the percentage.",
   3: "Removed the multiples of 15 twice."})

Q("m", "successive",
  "The price of a novel is cut by 25% and later raised by 25%. It cost ₹480 at first. What does it cost now?",
  ["₹450", "₹480", "₹360", "₹600"], "480 * F(3, 4) * F(5, 4)",
  ["After the cut: 75% of 480 = 360.", "Raise 360 by 25%.", "25% of 360 = 90."],
  "After the cut: ₹360.\nAfter the raise: 360 + 90 = ₹450.",
  "Net fall = 25^2/100 = 6.25%: 480 x 0.9375 = 450.",
  {1: "Assumed the cut and raise cancel.",
   2: "Stopped after the cut.",
   3: "Applied only the 25% raise to ₹480."})

Q("m", "basic",
  "A student was asked to multiply a number by 5/3 but multiplied it by 3/5 instead. What is the percentage error in his answer?",
  ["64%", "36%", "40%", "60%"], "(F(5, 3) - F(3, 5)) / F(5, 3) * 100",
  ["Take the number as 15.", "Right answer 25, his answer 9.", "Error 16 out of 25."],
  "With 15: right = 25, wrong = 9.\nError = 16 / 25 x 100 = 64%.",
  "1 - (3/5)/(5/3) = 1 - 9/25 = 16/25.",
  {1: "Gave his answer as a percentage of the right one.",
   2: "Took 1 - 3/5.",
   3: "Took 3/5 as the error."})

Q("m", "population",
  "The population of a growing town is 50,000 and it increases by 8% each year. What will it be after 2 years?",
  ["58,320", "58,000", "54,000", "8,320"], "50000 * F(108, 100) ** 2",
  ["Each year's growth is on the previous year's population.", "After 1 year: 54,000.", "After 2 years: 54,000 x 1.08."],
  "Year 1: 54,000. Year 2: 54,000 x 1.08 = 58,320.",
  "1.08^2 = 1.1664; 50,000 x 1.1664 = 58,320.",
  {1: "Added 16% in one step.",
   2: "Stopped after one year.",
   3: "Gave only the increase over two years, not the new population."})

Q("m", "successive",
  "Sanjay's electricity bill rose from ₹1,250 to ₹1,450, and the next month it fell by 10%. Compared with ₹1,250, what is the overall percentage change?",
  ["4.4% rise", "6% rise", "16% rise", "10% fall"], "(F(1450 * 9, 10) - 1250) / 1250 * 100",
  ["After the fall the bill is 90% of 1,450.", "That is ₹1,305.", "Compare 1,305 with 1,250."],
  "Third bill = 1,450 x 0.9 = ₹1,305.\nChange = 55 / 1,250 x 100 = 4.4% rise.",
  "1.16 x 0.9 = 1.044.",
  {1: "Took 16% rise minus 10% fall.",
   2: "Took only the first rise.",
   3: "Took only the last month's fall."},
  values=[F(22, 5), F(6), F(16), F(-10)])

Q("m", "overlap",
  "In a class of 50, 40% are girls. 90% of the girls and 80% of the boys passed an exam. What percentage of the class passed?",
  ["84%", "85%", "86%", "80%"], "F(40 * 90 + 60 * 80, 100)",
  ["There are 20 girls and 30 boys.", "Girls passed: 18. Boys passed: 24.", "42 out of 50."],
  "20 girls, 18 passed; 30 boys, 24 passed.\n42 / 50 x 100 = 84%.",
  "0.4 x 90 + 0.6 x 80 = 84.",
  {1: "Averaged 90 and 80 without weighting.",
   2: "Swapped the shares of girls and boys.",
   3: "Took only the boys' pass rate."})

Q("m", "compare",
  "The sum of two numbers is 2,490. 6.5% of one number equals 8.5% of the other. What is the larger number?",
  ["1,411", "1,079", "1,245", "1,660"], "F(2490 * 17, 30)",
  ["0.065a = 0.085b gives a : b = 85 : 65.", "85 : 65 = 17 : 13.", "Larger = 17/30 of 2,490."],
  "a : b = 8.5 : 6.5 = 17 : 13.\nLarger = 2,490 x 17 / 30 = 1,411.",
  "Swap the percentages to get the ratio, then share the sum.",
  {1: "This is the smaller number.",
   2: "Split the sum equally.",
   3: "Split the sum in the ratio 2 : 1."})

Q("m", "whole",
  "In a college hostel, 35% of the residents are from Telangana and 25% of the remaining residents are from Karnataka. The other 390 residents come from other states. How many residents are there?",
  ["800", "975", "650", "1,000"], "F(390, 1) / (F(65, 100) * F(75, 100))",
  ["After Telangana, 65% of the residents are left.", "Karnataka takes 25% of that 65%, leaving 75% of 65%.", "0.65 x 0.75 = 0.4875 of all residents = 390."],
  "Others = 0.65 x 0.75 = 48.75% of the residents = 390.\nTotal = 390 / 0.4875 = 800.",
  "Work backwards: 390 is 75% of 520, and 520 is 65% of 800.",
  {1: "Treated 25% as a share of all residents, so others = 40% and total = 975.",
   2: "Treated 390 as 60% of the residents.",
   3: "Took 390 as 39% of the residents."})

# ---------------------------------------------------------------- hard

Q("h", "successive",
  "A furniture shop offers three successive discounts of 10%, 20% and 25% during a clearance sale. What single discount is equal to these three?",
  ["46%", "55%", "54%", "47.5%"], "(1 - F(9, 10) * F(8, 10) * F(3, 4)) * 100",
  ["Each discount is on the price left after the one before.", "The buyer pays 0.9 x 0.8 x 0.75 of the price.", "0.9 x 0.8 = 0.72; 0.72 x 0.75 = 0.54."],
  "Paid = 0.9 x 0.8 x 0.75 = 0.54 of the marked price.\nSingle discount = 46%.",
  "Combine two at a time: 10 and 20 give 28; 28 and 25 give 28 + 25 - 7 = 46.",
  {1: "Added the three discounts.",
   2: "Gave the share paid (54%) instead of the discount.",
   3: "Added the first two discounts to 30%, then combined 30% and 25%."})

Q("h", "consumption",
  "The price of petrol rises by 20% and then again by 10%. By what percentage must a taxi driver reduce his petrol use so that his spending on petrol does not change?",
  ["24 8/33%", "30%", "32%", "28%"], "(1 - 1 / (F(12, 10) * F(11, 10))) * 100",
  ["Overall price factor = 1.2 x 1.1 = 1.32.", "Use must fall to 1 / 1.32 of the old amount.", "Cut = 1 - 1/1.32 = 0.32 / 1.32."],
  "Price factor = 1.32.\nCut = 0.32 / 1.32 = 8 / 33 = 24 8/33%.",
  "Cut = r / (100 + r) with r = 32: 32 / 132 x 100.",
  {1: "Added the two rises and took that as the cut.",
   2: "Took the combined rise (32%) as the cut.",
   3: "Combined the rises as 20 + 10 - 2, as if they were discounts."})

Q("h", "votes",
  "In a city election, 25% of voters did not vote and 4% of the votes cast were invalid. The winner got 55% of the valid votes and won by 1,296 votes over the only other candidate. How many voters were on the list?",
  ["18,000", "12,960", "17,280", "13,500"], "F(1296, 1) / (F(75, 100) * F(96, 100) * F(10, 100))",
  ["Valid votes = 75% x 96% of the list = 72% of the list.", "The margin is 55% - 45% = 10% of valid votes.", "So 7.2% of the list = 1,296."],
  "Valid votes = 0.75 x 0.96 = 0.72 of the list.\nMargin = 0.10 x 0.72 = 0.072 of the list = 1,296.\nList = 1,296 / 0.072 = 18,000.",
  "1,296 / 0.072 = 18,000.",
  {1: "Gave the number of valid votes.",
   2: "Ignored the invalid votes.",
   3: "Ignored the voters who did not vote."})

Q("h", "overlap",
  "In a state exam, 65% of the candidates passed English, 70% passed Maths, and 20% failed in both. If 1,650 candidates passed in both subjects, how many candidates took the exam?",
  ["3,000", "2,357", "4,125", "1,650"], "F(1650 * 100, 55)",
  ["Failed English = 35%, failed Maths = 30%.", "Failed at least one = 35 + 30 - 20 = 45%.", "Passed both = 55%."],
  "Failed at least one = 35 + 30 - 20 = 45%, so passed both = 55%.\nTotal = 1,650 / 0.55 = 3,000.",
  "Passed both = 65 + 70 - (100 - 20) = 55%.",
  {1: "Took 70% as the share passing both.",
   2: "Took 40% as passing both (ignoring the 20% who failed both).",
   3: "Gave the number who passed both."})

Q("h", "mixture",
  "Fresh dates are 68% water by weight and dried dates are 20% water. How many kilograms of fresh dates are needed to get 30 kg of dried dates?",
  ["75 kg", "37.5 kg", "12 kg", "93.75 kg"], "F(30 * 80, 32)",
  ["The dry matter stays the same.", "30 kg dried dates have 80% dry matter = 24 kg.", "Fresh dates are 32% dry matter."],
  "Dry matter = 80% of 30 = 24 kg.\nFresh dates = 24 / 0.32 = 75 kg.",
  "30 x 80 / 32 = 75.",
  {1: "Divided 30 by 0.8, ignoring the water in fresh dates.",
   2: "Used the two dry-matter shares the wrong way round (30 x 0.32 / 0.8).",
   3: "Divided 30 kg by 0.32 without first taking the 80% dry matter of the dried dates."})

Q("h", "population",
  "A town's population rose by 10% in the first year, fell by 10% in the second and rose by 20% in the third. It is now 59,400. What was it at the start?",
  ["50,000", "49,500", "45,000", "54,000"], "F(59400, 1) / (F(11, 10) * F(9, 10) * F(12, 10))",
  ["Overall factor = 1.1 x 0.9 x 1.2.", "That is 1.188.", "Start = 59,400 / 1.188."],
  "Factor = 1.1 x 0.9 x 1.2 = 1.188.\nStart = 59,400 / 1.188 = 50,000.",
  "Undo each step: 59,400 / 1.2 = 49,500; / 0.9 = 55,000; / 1.1 = 50,000.",
  {1: "Undid only the last year's rise.",
   2: "Used only the two rises (1.1 x 1.2 = 1.32) and ignored the fall.",
   3: "Undid only a 10% rise."})

Q("h", "income",
  "Ankit spends 30% of his salary on rent, 20% of the rest on food and 25% of what is then left on travel. He saves the remaining ₹12,600. What is his salary?",
  ["₹30,000", "₹50,400", "₹25,200", "₹42,000"], "F(12600, 1) / (F(7, 10) * F(8, 10) * F(3, 4))",
  ["After rent, 70% is left.", "After food, 80% of that is left; after travel, 75% of that.", "Saving = 0.7 x 0.8 x 0.75 of salary = 0.42."],
  "Saving = 0.7 x 0.8 x 0.75 = 0.42 of salary.\nSalary = 12,600 / 0.42 = ₹30,000.",
  "12,600 / 0.42 = 30,000.",
  {1: "Treated all spending as parts of the full salary (30 + 20 + 25 = 75%), so saving = 25%.",
   2: "Treated saving as 50% of the salary.",
   3: "Treated saving as 30% of the salary."})

Q("h", "area",
  "The radius of a cylindrical water drum is increased by 20% and its height is cut by 25%. By what percentage does its volume change?",
  ["It rises by 8%", "It falls by 5%", "It falls by 10%", "It rises by 44%"], "8",
  ["Volume depends on radius x radius x height.", "Factor = 1.2 x 1.2 x 0.75.", "1.44 x 0.75 = 1.08."],
  "New volume = 1.44 x 0.75 = 1.08 of the old.\nIt rises by 8%.",
  "Radius twice (20 and 20 give 44), then with -25: 44 - 25 - 11 = 8.",
  {1: "Used the radius change only once: 20 - 25.",
   2: "Used the radius change once and multiplied: 1.2 x 0.75.",
   3: "Ignored the height change."},
  values=[F(8), F(-5), F(-10), F(44)])

Q("h", "mixture",
  "A milkman has 80 litres of milk that is 10% water. How much pure milk must he add so that water is only 4% of the mixture?",
  ["120 litres", "4.8 litres", "200 litres", "72 litres"], "F(8 * 100, 4) - 80",
  ["The water stays at 10% of 80 = 8 litres.", "8 litres must be 4% of the new total.", "New total = 200 litres."],
  "Water = 8 litres = 4% of the new total, so the new total = 200 litres.\nPure milk to add = 200 - 80 = 120 litres.",
  "8 / 0.04 - 80 = 120.",
  {1: "Found how much water to remove (8 - 3.2 litres) instead of how much milk to add.",
   2: "Gave the new total, not the milk added.",
   3: "Gave the pure milk already in the can (90% of 80)."})

Q("h", "compare",
  "Two numbers are 20% and 50% more than a third number. What percentage of the second number is the first number?",
  ["80%", "70%", "125%", "40%"], "F(120, 150) * 100",
  ["Take the third number as 100.", "First = 120, second = 150.", "120 / 150 x 100."],
  "First = 120, second = 150.\n120 / 150 x 100 = 80%.",
  "1.2 / 1.5 = 0.8.",
  {1: "Subtracted 50 - 20 from 100.",
   2: "Gave the second as a percentage of the first.",
   3: "Compared the 20 and the 50 instead of 120 and 150."})

Q("h", "consumption",
  "After a 12.5% fall in the price of rice, a hostel mess can buy 2 kg more rice for ₹1,400. What was the original price per kg?",
  ["₹100 per kg", "₹87.50 per kg", "₹700 per kg", "₹112.50 per kg"], "F(1400, 8) / 2 / F(7, 8)",
  ["The fall saves 12.5% of ₹1,400 = ₹175.", "₹175 buys 2 kg at the new price.", "New price = ₹87.50; it is 87.5% of the old price."],
  "Saving = 1,400 / 8 = ₹175, so the new price = 175 / 2 = ₹87.50.\nOld price = 87.50 / 0.875 = ₹100 per kg.",
  "Old price = saving / (extra kg x (1 - fall)) = 175 / (2 x 0.875).",
  {1: "Gave the new price, not the old one.",
   2: "Divided 1,400 by 2 without using the percentage.",
   3: "Raised the new price by 12.5% of itself; the fall was 12.5% of the old price."})

Q("h", "area",
  "While measuring a rectangular hall, the length was taken 5% too long and the breadth 4% too short. What is the percentage error in the area worked out?",
  ["0.8% too large", "1% too large", "9% too large", "0.2% too small"], "F(4, 5)",
  ["Area factor = 1.05 x 0.96.", "1.05 x 0.96 = 1.008.", "1.008 means 0.8% too large."],
  "Area factor = 1.05 x 0.96 = 1.008.\nThe area is 0.8% too large.",
  "5 - 4 - (5 x 4)/100 = 0.8.",
  {1: "Subtracted 4 from 5 and forgot the product term.",
   2: "Added the two errors.",
   3: "Subtracted the product term the wrong way."},
  values=[F(4, 5), F(1), F(9), F(-1, 5)])

Q("h", "exam",
  "Priya needs an aggregate of 60% over six papers of 100 marks each. In the first four papers she averaged 55%. What average must she score in the last two papers?",
  ["70%", "65%", "60%", "62.5%"], "F(360 - 220, 2)",
  ["She needs 60% of 600 = 360 marks.", "She has 4 x 55 = 220.", "The last two must bring 140."],
  "Needed = 360. So far = 220. Remaining = 140 over 2 papers.\nAverage = 70%.",
  "She is 5 below 60 in four papers (20 marks), so she must be 10 above in each of the last two.",
  {1: "Added 5 points to 60 for the gap without spreading it over two papers.",
   2: "Assumed 60% in the last two is enough.",
   3: "Spread the 20 missing marks over 8 instead of 2."})

Q("h", "votes",
  "In a society election between two candidates, the winner got 60% of the 25,000 votes. If 20% of the winner's voters had voted for the other candidate instead, by how many votes would the other candidate have won?",
  ["1,000", "5,000", "3,000", "2,000"], "25000 * (F(40, 100) + F(12, 100)) - 25000 * F(48, 100)",
  ["20% of the winner's voters = 20% of 60% = 12% of all votes.", "Winner would have 48%, the other 52%.", "The margin is 4% of 25,000."],
  "Switchers = 12% of the votes.\nWinner 48%, other 52%; margin = 4% of 25,000 = 1,000.",
  "The margin flips from +20% to -(20 - 2 x 12)% = -4%.",
  {1: "Took 20% of the votes as switching instead of 20% of the winner's votes.",
   2: "Took 12% of the votes as the margin.",
   3: "Took the switchers away from the winner but did not add them to the other side, so the winner still leads by 2,000."})

Q("h", "successive",
  "A shop's sales grew by 20% in 2023 and then fell in 2024, ending 8% above the 2022 level. By what percentage did sales fall in 2024?",
  ["10%", "12%", "8%", "11.11%"], "(1 - F(108, 120)) * 100",
  ["Take 2022 sales as 100; 2023 sales = 120.", "2024 sales = 108.", "The fall is 12 out of 120."],
  "2023: 120. 2024: 108.\nFall = 12 / 120 x 100 = 10%.",
  "1.08 / 1.2 = 0.9.",
  {1: "Subtracted 8 from 20.",
   2: "Took the 8% as the fall.",
   3: "Divided the fall of 12 by 108 instead of 120."})

Q("h", "whole",
  "In a school, 55% of the students are boys. When 40 more girls join, the girls make up exactly half. How many students were there before the new girls joined?",
  ["400", "800", "440", "360"], "F(20, 1) / F(5, 100)",
  ["Boys stay the same: 0.55T.", "After: 0.55T = half of (T + 40).", "0.05T = 20."],
  "0.55T = 0.5(T + 40), so 0.05T = 20 and T = 400.",
  "The 40 girls close a gap of 10% of T (55 - 45), so T = 400.",
  {1: "Took the 40 girls as 5% of the school.",
   2: "Gave the number of students after the new girls joined.",
   3: "Took the 40 girls as 10% of the new total, so T + 40 = 400."})

Q("h", "overlap",
  "In an IT office of 1,200 employees, 62% speak Hindi, 48% speak English and 18% speak neither. How many speak both Hindi and English?",
  ["336", "216", "120", "480"], "1200 * F(62 + 48 - 82, 100)",
  ["Employees who speak at least one = 82%.", "Both = 62% + 48% - 82%.", "That is 28%."],
  "At least one = 82%.\nBoth = 62 + 48 - 82 = 28% of 1,200 = 336.",
  "Overlap = sum of the parts - the union.",
  {1: "Used the 18% who speak neither as those who speak both.",
   2: "Took 62 + 48 - 100 = 10%.",
   3: "Took the 40% who speak only English."})

Q("h", "population",
  "A leaky overhead tank loses 10% of the water it holds at the start of each day. After 3 days it holds 7,290 litres. How much did it hold at first?",
  ["10,000 litres", "9,477 litres", "8,100 litres", "9,000 litres"], "F(7290, 1) / F(9, 10) ** 3",
  ["Each day it keeps 90% of the water.", "After 3 days: 0.9^3 = 0.729 of the start.", "Start = 7,290 / 0.729."],
  "Start x 0.729 = 7,290, so start = 10,000 litres.",
  "7,290 / 0.729 = 10,000.",
  {1: "Added 30% to 7,290.",
   2: "Undid only one day.",
   3: "Undid only two days."})

Q("h", "area",
  "x is increased by 25% and y is decreased by 20%. By what percentage does x^2 y change?",
  ["It rises by 25%", "It rises by 5%", "It stays the same", "It rises by 30%"], "25",
  ["x^2 changes by the factor 1.25^2.", "1.25^2 = 1.5625.", "Multiply by 0.8 for y."],
  "Factor = 1.5625 x 0.8 = 1.25.\nx^2 y rises by 25%.",
  "Use fractions: (5/4)^2 x 4/5 = 5/4.",
  {1: "Used x only once: 25 - 20.",
   2: "Took 1.25 x 0.8 = 1.",
   3: "Added 2 x 25 and subtracted 20."},
  values=[F(25), F(5), F(0), F(30)])

Q("h", "successive",
  "Kavya and Rohan both earned ₹40,000 a month. Kavya's salary was raised by 20% and later cut by 20%. Rohan's was cut by 20% and later raised by 25%. What is the difference between their salaries now?",
  ["₹1,600", "₹0", "₹2,000", "₹400"], "40000 - 40000 * F(12, 10) * F(8, 10)",
  ["Kavya: 40,000 x 1.2 x 0.8.", "Rohan: 40,000 x 0.8 x 1.25.", "Kavya ends at 38,400; Rohan at 40,000."],
  "Kavya = 40,000 x 0.96 = ₹38,400.\nRohan = 40,000 x 1 = ₹40,000.\nDifference = ₹1,600.",
  "0.8 x 1.25 = 1 exactly, so Rohan is back where he started.",
  {1: "Assumed both end at ₹40,000.",
   2: "Took a 5% gap from the 25% and 20% raises.",
   3: "Took 1% of 40,000."})


# ---------------------------------------------------------------- similar ids

def _ids():
    out, n = [], {"easy": 0, "medium": 0, "hard": 0}
    for q in QUESTIONS:
        n[q["level"]] += 1
        out.append(f"{q['level'][0]}{n[q['level']]}")
    return out


def _similar():
    ids = _ids()
    for k, q in enumerate(QUESTIONS):
        same = [j for j in range(len(QUESTIONS)) if j != k and _TAGS[j] == _TAGS[k]]
        same.sort(key=lambda j: (QUESTIONS[j]["level"] != q["level"], abs(j - k)))
        pick = same[:3]
        j = 1
        while len(pick) < 2:
            for c in (k - j, k + j):
                if 0 <= c < len(QUESTIONS) and c != k and c not in pick and len(pick) < 2:
                    pick.append(c)
            j += 1
        q["similar"] = [ids[j] for j in pick]


_similar()
