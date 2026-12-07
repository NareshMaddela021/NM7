"""Time and work (including pipes and cisterns, and wages shared by work done): 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answer slots.
Q(tag, level, text, options, check, hints, solution, shortcut, distractors for options 1..3, ...).
The tag groups questions of the same kind so "similar" can point at them.
"""

from fractions import Fraction as F

QUESTIONS = []
_TAGS = []


def Q(tag, level, text, options, check, hints, solution, shortcut, wrong, seconds=None, mistake=1, time_unit=None):
    q = {
        "level": level,
        "text": text,
        "options": list(options),
        "answer": 0,
        "check": check,
        "hints": list(hints),
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrong[mistake - 1]},
        "distractors": {1: wrong[0], 2: wrong[1], 3: wrong[2]},
    }
    if seconds:
        q["seconds"] = seconds
    if time_unit:
        q["time_unit"] = time_unit
    QUESTIONS.append(q)
    _TAGS.append(tag)


# ------------------------------------------------------------------ easy

Q("together", "easy",
  "Ravi can whitewash a classroom in 12 days and Sunil can do it in 6 days. How many days will they take working together?",
  ["4 days", "9 days", "18 days", "6 days"],
  "1 / (F(1, 12) + F(1, 6))",
  ["Think of how much of the room each finishes in one day.", "Ravi does 1/12 a day, Sunil 1/6 a day.",
   "Together 1/12 + 1/6 = 3/12 = 1/4 of the room a day."],
  "One day's work together = 1/12 + 1/6 = 1/12 + 2/12 = 3/12 = 1/4.\nSo the whole room takes 4 days.",
  "Together time = (12 x 6) / (12 + 6) = 72 / 18 = 4 days.",
  ["Averaged the two times; working together is faster than either person alone.",
   "Added the days instead of adding the work done per day.",
   "Took Sunil's time alone, forgetting Ravi also helps."])

Q("fraction", "easy",
  "Meena can finish the embroidery on a saree in 10 days. What part of the work does she finish in 4 days?",
  ["2/5", "3/5", "1/10", "5/2"],
  "F(4, 10)",
  ["How much does she do in one day?", "One day = 1/10 of the work.", "Four days = 4 x 1/10."],
  "In one day Meena does 1/10 of the work.\nIn 4 days she does 4/10 = 2/5.",
  "Part done = days worked / days needed = 4/10 = 2/5.",
  ["This is the part still left, not the part done.",
   "Gave one day's work instead of four days' work.",
   "Divided 10 by 4 the wrong way round."])

Q("pipes", "easy",
  "Pipe A fills an overhead tank in 5 hours and pipe B fills it in 20 hours. If both are opened together on an empty tank, how long will it take to fill?",
  ["4 hours", "12.5 hours", "25 hours", "15 hours"],
  "1 / (F(1, 5) + F(1, 20))",
  ["Add what each pipe fills in one hour.", "A fills 1/5 and B fills 1/20 per hour.",
   "1/5 + 1/20 = 5/20 = 1/4 of the tank per hour."],
  "Per hour: 1/5 + 1/20 = 4/20 + 1/20 = 5/20 = 1/4 of the tank.\nTime = 4 hours.",
  "Product over sum: (5 x 20) / (5 + 20) = 100 / 25 = 4 hours.",
  ["Took the average of 5 and 20.",
   "Added the hours.",
   "Subtracted the hours, as if B were emptying."])

Q("mandays", "easy",
  "15 masons can build a compound wall in 12 days. How many days would 20 masons take for the same wall?",
  ["9 days", "16 days", "17 days", "7 days"],
  "F(15 * 12, 20)",
  ["The total work, in mason-days, stays the same.", "15 x 12 = 180 mason-days.", "Share 180 mason-days among 20 masons."],
  "Total work = 15 x 12 = 180 mason-days.\nWith 20 masons: 180 / 20 = 9 days.",
  "More masons, fewer days: 12 x 15/20 = 9.",
  ["Used direct proportion (12 x 20/15), as if more masons took longer.",
   "Added the 5 extra masons to the days.",
   "Took 5 days off for the 5 extra masons."])

Q("leak", "easy",
  "An inlet pipe fills a sump in 6 hours and an outlet pipe empties the full sump in 9 hours. If both are opened when the sump is empty, how long will it take to fill?",
  ["18 hours", "3.6 hours", "15 hours", "3 hours"],
  "1 / (F(1, 6) - F(1, 9))",
  ["The outlet works against the inlet.", "Net filling per hour = 1/6 - 1/9.", "1/6 - 1/9 = 3/18 - 2/18 = 1/18."],
  "Net part filled per hour = 1/6 - 1/9 = 1/18.\nSo the sump fills in 18 hours.",
  "Fill-and-empty time = (6 x 9) / (9 - 6) = 54 / 3 = 18 hours.",
  ["Added the two rates, as if both pipes were filling.",
   "Added the two times.",
   "Subtracted the two times."])

Q("eff", "easy",
  "Anil can repair a set of laptops in 20 days. Bhavna is twice as efficient as Anil. How many days will Bhavna alone take?",
  ["10 days", "40 days", "20 days", "5 days"],
  "F(20, 2)",
  ["Twice as efficient means twice the work each day.", "Double the work per day means half the time.", "Half of 20."],
  "Bhavna does twice as much per day, so she needs half the time: 20 / 2 = 10 days.",
  "Time is inversely proportional to efficiency: 20 / 2 = 10.",
  ["Doubled the time instead of halving it.",
   "Ignored the efficiency and kept Anil's time.",
   "Halved twice."])

Q("alone", "easy",
  "Kavya and Lalitha together can paint a gate in 8 days. Kavya alone can paint it in 12 days. How long would Lalitha alone take?",
  ["24 days", "4 days", "20 days", "4.8 days"],
  "1 / (F(1, 8) - F(1, 12))",
  ["Lalitha's one-day work = together - Kavya.", "1/8 - 1/12.", "1/8 - 1/12 = 3/24 - 2/24 = 1/24."],
  "Lalitha's one-day work = 1/8 - 1/12 = 1/24.\nSo she alone takes 24 days.",
  "(8 x 12) / (12 - 8) = 96 / 4 = 24 days.",
  ["Subtracted the days: 12 - 8.",
   "Added the days.",
   "Added the rates, which gives the time if both were helping each other again."])

Q("wages", "easy",
  "Arun can finish a job in 10 days and Bala in 15 days. They do it together and are paid ₹1,800 in all. What is Arun's share?",
  ["₹1,080", "₹720", "₹900", "₹1,200"],
  "1800 * F(3, 5)",
  ["Wages are shared in the ratio of work done.", "Per day Arun does 1/10, Bala 1/15: ratio 3 : 2.",
   "Arun gets 3/5 of ₹1,800."],
  "Work per day: Arun 1/10, Bala 1/15. Ratio = 3 : 2.\nArun's share = 3/5 x 1800 = ₹1,080.",
  "Share in the inverse ratio of days: 15 : 10 = 3 : 2.",
  ["Shared in the ratio of days 10 : 15, giving more to the slower worker.",
   "Split the money equally.",
   "Took two-thirds instead of three-fifths."])

Q("mandays", "easy",
  "8 workers can clear a field in 15 days. How many workers are needed to clear it in 10 days?",
  ["12", "13", "6", "10"],
  "F(8 * 15, 10)",
  ["Find the total work in worker-days.", "8 x 15 = 120 worker-days.", "120 worker-days in 10 days."],
  "Total = 8 x 15 = 120 worker-days.\nWorkers needed = 120 / 10 = 12.",
  "Fewer days need more workers: 8 x 15/10 = 12.",
  ["Added the 5 days saved to the 8 workers.",
   "Multiplied by 10/15 instead of 15/10.",
   "Kept the number of days as the number of workers."])

Q("fraction", "easy",
  "Pooja types one third of a project report in 5 days. At the same speed, how many days does she need for the whole report?",
  ["15 days", "8 days", "1 2/3 days", "10 days"],
  "5 * 3",
  ["One third takes 5 days.", "The whole is three thirds.", "3 x 5."],
  "1/3 of the report takes 5 days, so the full report takes 3 x 5 = 15 days.",
  "Whole time = part time / part = 5 / (1/3) = 15.",
  ["Added 5 and 3.",
   "Divided 5 by 3 instead of multiplying.",
   "Doubled the time, as if one third were one half."])

Q("together", "easy",
  "A xerox shop has two printers. The fast one prints a batch of question papers in 4 hours and the old one needs 12 hours for the same batch. If both print together, how long does the batch take?",
  ["3 hours", "8 hours", "16 hours", "6 hours"],
  "1 / (F(1, 4) + F(1, 12))",
  ["Add what each printer does in an hour.", "1/4 + 1/12.", "1/4 + 1/12 = 4/12 = 1/3."],
  "Per hour: 1/4 + 1/12 = 3/12 + 1/12 = 4/12 = 1/3 of the batch.\nTime = 3 hours.",
  "(4 x 12) / (4 + 12) = 48 / 16 = 3 hours.",
  ["Averaged the two times.",
   "Added the two times.",
   "Halved the slower printer's time."])

Q("fraction", "easy",
  "Ramesh can tile a kitchen floor in 12 days. After working for 3 days he stops. What part of the floor is still left?",
  ["3/4", "1/4", "1/3", "9/4"],
  "1 - F(3, 12)",
  ["How much is done in 3 days?", "3 days = 3/12 = 1/4 of the floor.", "Left = 1 - 1/4."],
  "Done in 3 days = 3/12 = 1/4.\nLeft = 1 - 1/4 = 3/4.",
  "Days left / total days = 9/12 = 3/4.",
  ["This is the part done, not the part left.",
   "Took 3 out of 9 days.",
   "Used 9 days over 4 by mistake."])

Q("leak", "easy",
  "A 600-litre cistern is filled by a pipe that brings 25 litres a minute, but a crack lets out 5 litres a minute. How many minutes does the cistern take to fill?",
  ["30 minutes", "24 minutes", "20 minutes", "25 minutes"],
  "F(600, 25 - 5)",
  ["Find the net litres added each minute.", "25 - 5 = 20 litres a minute.", "600 / 20."],
  "Net flow = 25 - 5 = 20 litres a minute.\nTime = 600 / 20 = 30 minutes.",
  "Divide capacity by net rate.",
  ["Ignored the crack: 600 / 25.",
   "Added the crack's flow: 600 / 30.",
   "Added 1 minute per litre lost."])

Q("eff", "easy",
  "Deepak is 50% more efficient than Esha. Esha takes 30 days to write the code for a small app. How many days will Deepak take?",
  ["20 days", "45 days", "15 days", "60 days"],
  "F(30, F(3, 2))",
  ["50% more efficient means 1.5 times the work each day.", "Efficiency ratio Deepak : Esha = 3 : 2.",
   "Time ratio is the inverse: 2 : 3."],
  "Efficiency ratio = 3 : 2, so time ratio = 2 : 3.\nDeepak's time = 30 x 2/3 = 20 days.",
  "Divide by 1.5: 30 / 1.5 = 20.",
  ["Multiplied by 1.5 instead of dividing.",
   "Treated 50% more efficient as double efficiency.",
   "Doubled the time."])

Q("hours", "easy",
  "Gopal finishes a carpentry order in 6 days working 8 hours a day. How many days will he take if he works 12 hours a day?",
  ["4 days", "9 days", "2 days", "10 days"],
  "F(6 * 8, 12)",
  ["Find the total hours of work.", "6 x 8 = 48 hours.", "48 hours at 12 hours a day."],
  "Total = 6 x 8 = 48 hours.\nAt 12 hours a day: 48 / 12 = 4 days.",
  "Days x hours stays fixed: 6 x 8 = d x 12, d = 4.",
  ["Multiplied by 12/8 instead of 8/12.",
   "Subtracted the 4 extra hours from 6 days.",
   "Added 4 to the days."])

Q("pipes", "easy",
  "Two taps fill a water drum in 10 minutes and 15 minutes. Both are opened for 3 minutes. What part of the drum is filled?",
  ["1/2", "1/5", "3/10", "1/6"],
  "3 * (F(1, 10) + F(1, 15))",
  ["First find what both fill in one minute.", "1/10 + 1/15 = 1/6 per minute.", "Three minutes = 3 x 1/6."],
  "Per minute: 1/10 + 1/15 = 3/30 + 2/30 = 1/6.\nIn 3 minutes: 3/6 = 1/2.",
  "Together they fill the drum in 6 minutes; 3 minutes is half of that.",
  ["Counted only the slower tap for 3 minutes.",
   "Counted only the faster tap for 3 minutes.",
   "Gave one minute's work instead of three."])

Q("together", "easy",
  "Three volunteers can clean a beach stretch alone in 10, 15 and 30 days. How long will all three take together?",
  ["5 days", "55 days", "6 days", "10 days"],
  "1 / (F(1, 10) + F(1, 15) + F(1, 30))",
  ["Add the three one-day rates.", "1/10 + 1/15 + 1/30.", "3/30 + 2/30 + 1/30 = 6/30 = 1/5."],
  "One day's work = 1/10 + 1/15 + 1/30 = 6/30 = 1/5.\nTogether they take 5 days.",
  "LCM 30 units of work: 3 + 2 + 1 = 6 units a day, 30 / 6 = 5 days.",
  ["Added the days.",
   "Used only the first two volunteers.",
   "Took the fastest volunteer's time."])

Q("wages", "easy",
  "A painter is paid ₹4,200 after completing 3/5 of a contract. At the same rate, what is the payment for the whole contract?",
  ["₹7,000", "₹2,520", "₹10,500", "₹8,400"],
  "4200 / F(3, 5)",
  ["₹4,200 pays for 3/5 of the work.", "1/5 of the work is worth ₹1,400.", "Whole = 5 x ₹1,400."],
  "3/5 of the work = ₹4,200, so 1/5 = ₹1,400.\nWhole = 5 x 1,400 = ₹7,000.",
  "Divide by the fraction: 4200 / (3/5) = 4200 x 5/3.",
  ["Multiplied by 3/5 instead of dividing.",
   "Multiplied by 5/2.",
   "Doubled ₹4,200, as if 3/5 were one half."])

Q("rates", "easy",
  "Kiran types 40 pages in 5 hours and Latha types 60 pages in 5 hours. Working together, how long will they take to type 200 pages?",
  ["10 hours", "25 hours", "5 hours", "20 hours"],
  "F(200, F(40, 5) + F(60, 5))",
  ["Find pages per hour for each.", "Kiran 8, Latha 12 pages an hour.", "Together 20 pages an hour."],
  "Kiran: 8 pages/hour. Latha: 12 pages/hour. Together: 20 pages/hour.\nTime = 200 / 20 = 10 hours.",
  "Together they type 100 pages in 5 hours, so 200 pages in 10 hours.",
  ["Used only Kiran's speed.",
   "Took the 5 hours from the question.",
   "Used 10 pages an hour, averaging the two speeds."])

Q("leak", "easy",
  "A full water tank in a hostel has an outlet that would empty it in 10 hours. At the same time an inlet that would fill it in 15 hours is left on. In how many hours will the full tank become empty?",
  ["30 hours", "6 hours", "25 hours", "5 hours"],
  "1 / (F(1, 10) - F(1, 15))",
  ["The outlet is faster, so the tank slowly empties.", "Net emptying per hour = 1/10 - 1/15.", "1/10 - 1/15 = 1/30."],
  "Net emptied per hour = 1/10 - 1/15 = 3/30 - 2/30 = 1/30.\nIt empties in 30 hours.",
  "(10 x 15) / (15 - 10) = 150 / 5 = 30.",
  ["Added the two rates.",
   "Added the hours.",
   "Subtracted the hours."])

Q("mandays", "easy",
  "A road crew of 24 people lays a stretch of road in 20 days. If 6 people leave before the work starts, how many days will the rest take?",
  ["26 2/3 days", "15 days", "26 days", "25 days"],
  "F(24 * 20, 18)",
  ["The total person-days stays the same.", "24 x 20 = 480 person-days.", "18 people share 480 person-days."],
  "Total = 24 x 20 = 480 person-days.\nWith 18 people: 480 / 18 = 26 2/3 days.",
  "20 x 24/18 = 20 x 4/3 = 26 2/3.",
  ["Multiplied by 18/24, as if fewer people were faster.",
   "Rounded 26 2/3 down to whole days.",
   "Added a quarter of the days because a quarter of the crew left (20 x 5/4)."])

Q("eff", "easy",
  "Firoz and Ganesh can finish a task in the ratio of times 3 : 5. If Ganesh takes 25 days, how many days does Firoz take?",
  ["15 days", "41 2/3 days", "20 days", "8 days"],
  "F(25 * 3, 5)",
  ["The times are in the ratio 3 : 5.", "5 parts = 25 days.", "One part = 5 days."],
  "Time ratio Firoz : Ganesh = 3 : 5.\n5 parts = 25 days, so 1 part = 5 days and Firoz takes 15 days.",
  "25 x 3/5 = 15.",
  ["Used 25 x 5/3, swapping the ratio.",
   "Took 5 days off instead of 2 parts.",
   "Added the ratio terms."])

Q("together", "easy",
  "Harish can assemble a bicycle in 3 hours and his apprentice in 6 hours. How long will they take together to assemble one bicycle?",
  ["2 hours", "4.5 hours", "9 hours", "1.5 hours"],
  "1 / (F(1, 3) + F(1, 6))",
  ["Add their hourly rates.", "1/3 + 1/6 = 1/2.", "Half a bicycle each hour."],
  "Per hour: 1/3 + 1/6 = 2/6 + 1/6 = 1/2 of a bicycle.\nOne bicycle takes 2 hours.",
  "(3 x 6) / (3 + 6) = 18 / 9 = 2.",
  ["Averaged the two times.",
   "Added the two times.",
   "Halved Harish's time."])

Q("fraction", "easy",
  "A pipe fills 1/8 of a tank every hour. The tank is already 3/8 full. How many more hours are needed to fill it?",
  ["5 hours", "3 hours", "8 hours", "11 hours"],
  "(1 - F(3, 8)) / F(1, 8)",
  ["How much of the tank is still empty?", "Empty part = 5/8.", "Each hour fills 1/8."],
  "Empty part = 1 - 3/8 = 5/8.\nAt 1/8 per hour: 5 hours.",
  "Count eighths: 8 - 3 = 5.",
  ["Used the 3/8 already full.",
   "Gave the time to fill the whole tank.",
   "Added 8 and 3."])

Q("alone", "easy",
  "Indu and Jaya together harvest a plot in 6 days. Jaya alone would take 10 days. How long would Indu alone take?",
  ["15 days", "4 days", "16 days", "8 days"],
  "1 / (F(1, 6) - F(1, 10))",
  ["Indu's day's work = together minus Jaya.", "1/6 - 1/10.", "5/30 - 3/30 = 2/30 = 1/15."],
  "Indu's one-day work = 1/6 - 1/10 = 1/15.\nIndu alone takes 15 days.",
  "(6 x 10) / (10 - 6) = 60 / 4 = 15.",
  ["Subtracted the days.",
   "Added the days.",
   "Averaged 6 and 10."])

Q("hours", "easy",
  "A call-centre team clears a backlog of complaints in 9 days working 6 hours a day. How many hours a day must it work to clear the same backlog in 6 days?",
  ["9 hours", "4 hours", "12 hours", "6 hours"],
  "F(9 * 6, 6)",
  ["Total hours of work stay the same.", "9 x 6 = 54 hours.", "54 hours over 6 days."],
  "Total = 9 x 6 = 54 hours.\nPer day for 6 days = 54 / 6 = 9 hours.",
  "Days and hours per day are inversely related: 6 x 9/6 = 9.",
  ["Multiplied 6 by 6/9 instead of 9/6.",
   "Doubled the hours.",
   "Kept the same hours a day, forgetting there are fewer days."])

Q("pipes", "easy",
  "Pipe P fills a tank in 12 minutes. Pipe Q fills it in 18 minutes. If both are opened, how long until the tank is full?",
  ["7.2 minutes", "15 minutes", "30 minutes", "6 minutes"],
  "1 / (F(1, 12) + F(1, 18))",
  ["Add the two rates.", "1/12 + 1/18 = 3/36 + 2/36.", "5/36 of the tank per minute."],
  "Per minute: 1/12 + 1/18 = 5/36.\nTime = 36/5 = 7.2 minutes.",
  "(12 x 18) / (12 + 18) = 216 / 30 = 7.2.",
  ["Averaged the two times.",
   "Added the two times.",
   "Halved the faster pipe's time."])

Q("wages", "easy",
  "Three helpers worked on a wedding decoration for 4, 5 and 6 days respectively at the same daily rate, earning ₹6,000 together. How much did the helper who worked 5 days get?",
  ["₹2,000", "₹1,500", "₹2,400", "₹1,200"],
  "6000 * F(5, 15)",
  ["Pay is in the ratio of days worked.", "Ratio 4 : 5 : 6, total 15 parts.", "5 parts of 15."],
  "Total parts = 4 + 5 + 6 = 15. One part = 6000 / 15 = ₹400.\nFive days = 5 x 400 = ₹2,000.",
  "₹6,000 for 15 days of work is ₹400 a day.",
  ["Gave the 4-day helper's share.",
   "Gave the 6-day helper's share.",
   "Divided 6000 by 5."])

Q("fraction", "easy",
  "Naveen can stitch a school uniform in 4 hours. How many uniforms can he stitch in 30 hours?",
  ["7 1/2", "120", "34", "26"],
  "F(30, 4)",
  ["Each uniform takes 4 hours.", "Divide the hours by 4.", "30 / 4."],
  "Uniforms = 30 / 4 = 7 1/2 (7 full uniforms and half of the eighth).",
  "Hours available / hours per uniform.",
  ["Multiplied instead of dividing.",
   "Added the numbers.",
   "Subtracted 4 from 30."])

Q("mandays", "easy",
  "10 cooks prepare a wedding lunch in 6 hours. How long would 15 cooks take, working at the same speed?",
  ["4 hours", "9 hours", "5 hours", "3 hours"],
  "F(10 * 6, 15)",
  ["Find total cook-hours.", "10 x 6 = 60 cook-hours.", "60 / 15."],
  "Total = 60 cook-hours. With 15 cooks: 60 / 15 = 4 hours.",
  "6 x 10/15 = 4.",
  ["Used direct proportion: 6 x 15/10.",
   "Took 1 hour off for 5 extra cooks.",
   "Halved the time."])

Q("pipes", "easy",
  "An empty tank has three inlet pipes that can fill it alone in 6, 9 and 18 hours. All three are opened together. How long does the tank take to fill?",
  ["3 hours", "11 hours", "33 hours", "3.6 hours"],
  "1 / (F(1, 6) + F(1, 9) + F(1, 18))",
  ["Add three rates.", "1/6 + 1/9 + 1/18 with LCM 18.", "3/18 + 2/18 + 1/18 = 6/18 = 1/3."],
  "Per hour: 3/18 + 2/18 + 1/18 = 6/18 = 1/3.\nTime = 3 hours.",
  "Take the tank as 18 units: rates 3 + 2 + 1 = 6 units/hour, 18 / 6 = 3.",
  ["Averaged the three times.",
   "Added the three times.",
   "Used only the first two pipes."])

Q("alone", "easy",
  "Om and Pranav together build a garden shed in 4 days. Om works twice as fast as Pranav. How many days would Pranav take alone?",
  ["12 days", "6 days", "8 days", "2 days"],
  "4 * 3",
  ["Om does 2 parts for every 1 part Pranav does.", "Together they do 3 parts a day.",
   "Pranav alone does 1 part a day, a third of the team's pace."],
  "If Pranav does x a day, Om does 2x. Together 3x = 1/4, so x = 1/12.\nPranav alone takes 12 days.",
  "Pranav is 1/3 of the team's speed, so 3 x 4 = 12 days.",
  ["Gave Om's time alone.",
   "Doubled the team time.",
   "Halved the team time."])

Q("eff", "easy",
  "One woman does as much work as two girls. A woman can sweep a temple courtyard in 8 hours. How long will one girl take?",
  ["16 hours", "4 hours", "10 hours", "24 hours"],
  "8 * 2",
  ["A girl does half a woman's work each hour.", "Half the rate means double the time.", "2 x 8."],
  "A girl's rate is half a woman's, so she takes 2 x 8 = 16 hours.",
  "Time scales inversely with rate.",
  ["Halved instead of doubled.",
   "Added 2 hours.",
   "Tripled the time."])

Q("hours", "easy",
  "Working 5 hours a day, a student finishes a jigsaw project in 12 days. If she works 4 hours a day instead, how many days will she need?",
  ["15 days", "9.6 days", "13 days", "11 days"],
  "F(12 * 5, 4)",
  ["Find the total hours.", "12 x 5 = 60 hours.", "60 / 4."],
  "Total = 60 hours. At 4 hours a day: 15 days.",
  "12 x 5/4 = 15.",
  ["Multiplied by 4/5.",
   "Added one day for the one hour lost.",
   "Took one day off."])

Q("together", "easy",
  "Two farmers can plough a field alone in 9 days and 18 days. In how many days can they plough it together?",
  ["6 days", "13.5 days", "27 days", "9 days"],
  "1 / (F(1, 9) + F(1, 18))",
  ["Add their daily rates.", "1/9 + 1/18 = 3/18.", "3/18 = 1/6."],
  "Daily work = 1/9 + 1/18 = 2/18 + 1/18 = 3/18 = 1/6.\nTogether: 6 days.",
  "(9 x 18) / 27 = 6.",
  ["Averaged the times.",
   "Added the times.",
   "Took the faster farmer's time."])

Q("fraction", "easy",
  "Rahul and Sameer together can varnish a door in 6 hours. They work together for 2 hours. What part of the job is left?",
  ["2/3", "1/3", "1/2", "1/6"],
  "1 - F(2, 6)",
  ["In one hour they do 1/6.", "In 2 hours they do 2/6 = 1/3.", "Left = 1 - 1/3."],
  "Two hours of joint work = 2/6 = 1/3. Left = 2/3.",
  "Hours left / total hours = 4/6 = 2/3.",
  ["This is the part done.",
   "Assumed half is done.",
   "Gave one hour's work."])

Q("wages", "easy",
  "Tarun and Usha painted a fence together; Tarun did 3/8 of the work and Usha the rest. They received ₹2,400. What is Usha's share?",
  ["₹1,500", "₹900", "₹1,200", "₹1,800"],
  "2400 * F(5, 8)",
  ["Usha did the rest of the work.", "Usha's part = 1 - 3/8 = 5/8.", "5/8 of ₹2,400."],
  "Usha's part = 5/8. Share = 5/8 x 2400 = ₹1,500.",
  "1/8 of ₹2,400 is ₹300; Usha gets 5 x 300.",
  ["Gave Tarun's share.",
   "Split equally.",
   "Took 3/4 of the money."])

Q("leak", "easy",
  "A pipe alone fills a tank in 4 hours. Because of a leak at the bottom, it takes 5 hours. How long will the leak take to empty the full tank?",
  ["20 hours", "1 hour", "9 hours", "4.5 hours"],
  "1 / (F(1, 4) - F(1, 5))",
  ["Leak rate = pipe rate - net rate.", "1/4 - 1/5.", "1/4 - 1/5 = 1/20."],
  "Leak empties 1/4 - 1/5 = 1/20 of the tank per hour.\nIt empties a full tank in 20 hours.",
  "(4 x 5) / (5 - 4) = 20.",
  ["Subtracted the hours.",
   "Added the hours.",
   "Averaged the hours."])

Q("mandays", "easy",
  "A hostel mess has enough rice for 50 students for 18 days. If 10 more students join, how many days will the rice last?",
  ["15 days", "21.6 days", "18 days", "8 days"],
  "F(50 * 18, 60)",
  ["Total rice = student-days.", "50 x 18 = 900 student-days.", "900 / 60."],
  "Rice for 900 student-days. With 60 students: 900 / 60 = 15 days.",
  "18 x 50/60 = 15.",
  ["Used 18 x 60/50.",
   "Ignored the new students and kept 18 days.",
   "Subtracted 10 from 18."])

Q("rates", "easy",
  "A water purifier at a school fills a 20-litre can in 8 minutes. At the same rate, how long will it take to fill a 35-litre drum?",
  ["14 minutes", "23 minutes", "4 4/7 minutes", "17.5 minutes"],
  "F(35 * 8, 20)",
  ["Find the litres filled per minute.", "20 / 8 = 2.5 litres a minute.", "35 / 2.5."],
  "Rate = 20 / 8 = 2.5 litres a minute.\nTime = 35 / 2.5 = 14 minutes.",
  "Minutes scale with litres: 8 x 35/20 = 14.",
  ["Added the extra 15 litres as 15 minutes.",
   "Multiplied by 20/35, the ratio turned upside down.",
   "Used 2 litres a minute instead of 2.5."])

# ------------------------------------------------------------------ medium

Q("leave", "medium",
  "Asha can finish a mural in 20 days and Bindu in 30 days. They start together, but Asha leaves after 6 days. How many more days does Bindu need to finish it?",
  ["15 days", "21 days", "9 days", "24 days"],
  "(1 - 6 * (F(1, 20) + F(1, 30))) / F(1, 30)",
  ["Find what both do in 6 days.", "6 x (1/20 + 1/30) = 6 x 1/12 = 1/2.", "Bindu finishes the other half at 1/30 a day."],
  "Together per day = 1/20 + 1/30 = 1/12. In 6 days: 6/12 = 1/2.\nLeft = 1/2. Bindu takes (1/2) / (1/30) = 15 days.",
  "Take 60 units: Asha 3, Bindu 2 a day. 6 days = 30 units. 30 units left at 2 a day = 15 days.",
  ["Added the first 6 days and gave the total time, not the extra days.",
   "Took 6 days off Bindu's 15.",
   "Took 6 days off Bindu's 30, as if she had worked alone from the start."], mistake=3)

Q("alternate", "medium",
  "Chetan can complete a project in 10 days and Divya in 15 days. They work on alternate days, Chetan starting. In how many days is the project complete?",
  ["12 days", "6 days", "12.5 days", "11 days"],
  "12",
  ["Take a pair of days as one cycle.", "One cycle = 1/10 + 1/15 = 1/6.", "Six cycles finish the work exactly."],
  "Two days (Chetan then Divya) = 1/10 + 1/15 = 1/6.\nSix such pairs = 1 whole job, so 12 days.",
  "Take 30 units: Chetan 3, Divya 2. A pair = 5 units; 30 / 5 = 6 pairs = 12 days.",
  ["Counted the pairs of days, not the days.",
   "Added half a day for a last turn that is not needed here.",
   "Assumed Chetan's extra day finishes the work early."])

Q("mwc", "medium",
  "2 men or 3 women can lay a tiled path in 12 days. How long will 4 men and 3 women take together?",
  ["4 days", "6 days", "3 days", "8 days"],
  "F(2 * 12, 4 + 2)",
  ["Convert the women into men.", "3 women = 2 men, so 4 men + 3 women = 6 men.", "2 men take 12 days; 6 men take a third of that."],
  "3 women equal 2 men, so the team = 4 + 2 = 6 men.\nTotal = 2 x 12 = 24 man-days; 24 / 6 = 4 days.",
  "The team is three times the 2-man team: 12 / 3 = 4.",
  ["Counted only the 4 men.",
   "Treated each woman as a full man (7 men) and rounded down.",
   "Took the team as double the base team instead of triple."])

Q("leak", "medium",
  "A pipe can fill a tank in 8 hours. Because of a leak it takes 2 hours longer. If the tank is full, how long will the leak alone take to empty it?",
  ["40 hours", "10 hours", "16 hours", "18 hours"],
  "1 / (F(1, 8) - F(1, 10))",
  ["With the leak the filling time is 10 hours.", "Leak rate = 1/8 - 1/10.", "1/8 - 1/10 = 1/40."],
  "With the leak: 10 hours. Leak per hour = 1/8 - 1/10 = 2/80 = 1/40.\nThe leak empties the tank in 40 hours.",
  "(8 x 10) / (10 - 8) = 40.",
  ["Gave the filling time with the leak.",
   "Doubled 8 hours.",
   "Added 8 and 10."])

Q("wages", "medium",
  "Ganga can do a job in 6 days and Hema in 8 days. With the help of Isha they finish it in 3 days and are paid ₹3,200. What is Isha's fair share?",
  ["₹400", "₹1,600", "₹1,200", "₹800"],
  "3200 * (1 - 3 * (F(1, 6) + F(1, 8)))",
  ["Find what Ganga and Hema did in 3 days.", "Ganga 3/6 = 1/2, Hema 3/8.", "Isha did 1 - 1/2 - 3/8 = 1/8."],
  "In 3 days Ganga did 1/2 and Hema 3/8, total 7/8.\nIsha did 1/8, so her share = 3200 / 8 = ₹400.",
  "Shares 1/2 : 3/8 : 1/8 = 4 : 3 : 1 of ₹3,200.",
  ["Gave Ganga's share.",
   "Gave Hema's share.",
   "Split the money in four equal parts."], mistake=3)

Q("mdh", "medium",
  "12 weavers working 8 hours a day weave 240 sarees in 10 days. How many sarees can 9 weavers weave in 16 days working 10 hours a day?",
  ["360", "300", "288", "480"],
  "F(240 * 9 * 16 * 10, 12 * 8 * 10)",
  ["Output is proportional to weavers x days x hours.", "Base: 12 x 10 x 8 = 960 weaver-hours for 240 sarees.",
   "New: 9 x 16 x 10 = 1440 weaver-hours."],
  "240 sarees take 960 weaver-hours, so 1 saree = 4 weaver-hours.\nNew effort = 1440 weaver-hours = 360 sarees.",
  "240 x (9/12) x (16/10) x (10/8) = 360.",
  ["Changed only the hours a day (240 x 10/8).",
   "Forgot the change in hours a day.",
   "Ignored the drop from 12 to 9 weavers."], mistake=2)

Q("pipes2", "medium",
  "Pipes A and B fill a tank in 12 and 15 hours, and pipe C empties it in 20 hours. All three are opened together on an empty tank. How long does it take to fill?",
  ["10 hours", "6 2/3 hours", "20 hours", "5 hours"],
  "1 / (F(1, 12) + F(1, 15) - F(1, 20))",
  ["C works against A and B.", "Net per hour = 1/12 + 1/15 - 1/20.", "With a 60-unit tank: 5 + 4 - 3 = 6 units an hour."],
  "Take the tank as 60 units. A = 5, B = 4, C = -3 units an hour.\nNet 6 units an hour, so 60 / 6 = 10 hours.",
  "60 / (5 + 4 - 3) = 10.",
  ["Ignored pipe C.",
   "Gave pipe C's emptying time.",
   "Took C as a filling pipe."])

Q("join", "medium",
  "Jayant starts a job that he alone could finish in 24 days. After 6 days Kiran joins him, and they finish the rest in 9 more days. How long would Kiran alone take for the whole job?",
  ["24 days", "36 days", "18 days", "12 days"],
  "1 / ((1 - F(15, 24)) / 9)",
  ["Jayant works all 15 days.", "Jayant's part = 15/24 = 5/8.", "Kiran did 3/8 in 9 days."],
  "Jayant works 6 + 9 = 15 days: 15/24 = 5/8 of the job.\nKiran did 3/8 in 9 days, so 1/8 in 3 days and the whole in 24 days.",
  "Kiran's 9 days covered 3/8: whole = 9 x 8/3 = 24.",
  ["Thought Kiran did only 1/4 of the job in his 9 days.",
   "Thought Kiran did half the job in his 9 days.",
   "Forgot that Jayant also worked the last 9 days, giving Kiran all of the remaining 3/4."], mistake=3)

Q("eff", "medium",
  "Leela is three times as fast as Manoj. Together they finish a report in 12 days. How long would Leela alone take?",
  ["16 days", "48 days", "36 days", "9 days"],
  "12 * F(4, 3)",
  ["Leela does 3 parts while Manoj does 1.", "Together 4 parts a day.", "Leela alone does 3 of those 4 parts each day."],
  "Leela : Manoj = 3 : 1. Together 4 units a day; whole work = 48 units.\nLeela alone: 48 / 3 = 16 days.",
  "Leela is 3/4 of the team's speed: 12 x 4/3 = 16.",
  ["Gave Manoj's time alone.",
   "Multiplied 12 by 3.",
   "Multiplied by 3/4 instead of 4/3."])

Q("pipes2", "medium",
  "Two pipes can fill a cistern in 20 and 30 minutes. Both are opened together, but the first is turned off after 5 minutes. How long in all does the cistern take to fill?",
  ["22.5 minutes", "17.5 minutes", "25 minutes", "12 minutes"],
  "5 + (1 - 5 * (F(1, 20) + F(1, 30))) / F(1, 30)",
  ["Find what both fill in 5 minutes.", "5 x (1/20 + 1/30) = 5/12.", "The second pipe fills the other 7/12 at 1/30 a minute."],
  "In 5 minutes: 5 x 1/12 = 5/12. Left = 7/12.\nSecond pipe: (7/12) x 30 = 17.5 minutes. Total = 5 + 17.5 = 22.5 minutes.",
  "60 units: rates 3 and 2. 5 minutes = 25 units; 35 units left at 2 = 17.5; total 22.5.",
  ["Gave only the time after the first pipe was closed.",
   "Took 30 - 5 = 25.",
   "Gave the time with both pipes open throughout."])

Q("mwc", "medium",
  "6 men and 8 boys can finish a job in 10 days, while 26 men and 48 boys can finish it in 2 days. How many days will 10 men and 30 boys take?",
  ["4 days", "5 days", "10 days", "2 days"],
  "4",
  ["Let a man do m and a boy b per day.", "10(6m + 8b) = 2(26m + 48b).", "60m + 80b = 52m + 96b, so 8m = 16b and m = 2b."],
  "10(6m + 8b) = 2(26m + 48b) gives 8m = 16b, so 1 man = 2 boys.\nWork = 10 x (12 + 8) = 200 boy-days.\n10 men + 30 boys = 20 + 30 = 50 boys, so 200 / 50 = 4 days.",
  "Once 1 man = 2 boys, count everyone in boys.",
  ["Found 1 man = 2 boys but counted the 10 men as 10 boys in the new team (200 / 40).",
   "Assumed the new team matches the first team.",
   "Gave the second team's time."])

Q("alternate", "medium",
  "Nisha can lay a carpet in 6 hours and Om in 10 hours. They work in alternate hours, Nisha starting. How long will the carpet take?",
  ["7 1/3 hours", "7 1/2 hours", "8 hours", "3 3/4 hours"],
  "7 + F(1, 3)",
  ["Take the carpet as 30 units: Nisha 5, Om 3 an hour.", "Each pair of hours = 8 units. Three pairs = 24 units in 6 hours.",
   "Hour 7 is Nisha's (5 units, 29 done). Om needs 1 unit at 3 an hour."],
  "Take 30 units: Nisha 5/hour, Om 3/hour.\nThree pairs (6 hours) = 24 units. Hour 7, Nisha: 29 units.\nOm finishes the last 1 unit in 1/3 hour. Total = 7 1/3 hours.",
  "Units by LCM, then count turns one by one at the end.",
  ["Assumed Om needs half an hour for the last unit.",
   "Rounded up to a full turn.",
   "Worked as if both worked together all the time."])

Q("eff", "medium",
  "Pavan takes 9 days more than Qadir to finish a job. Working together they finish it in 6 days. How many days does Qadir alone take?",
  ["9 days", "18 days", "12 days", "3 days"],
  "9",
  ["Let Qadir take q days and Pavan q + 9.", "1/q + 1/(q + 9) = 1/6.", "Try q = 9: 1/9 + 1/18 = 1/6."],
  "1/q + 1/(q + 9) = 1/6 gives q^2 - 3q - 54 = 0, so (q - 9)(q + 6) = 0 and q = 9 days.\nPavan takes 18 days.",
  "Test the options: 1/9 + 1/18 = 3/18 = 1/6.",
  ["Gave Pavan's time.",
   "Doubled the joint time.",
   "Subtracted 6 from 9."])

Q("pipes2", "medium",
  "A tank has an inlet that fills it in 3 hours. When an outlet at the bottom is also open, it takes 3.5 hours to fill. If the tank is full, how long will the outlet alone take to empty it?",
  ["21 hours", "0.5 hours", "6.5 hours", "10.5 hours"],
  "1 / (F(1, 3) - F(2, 7))",
  ["Outlet rate = inlet rate - net rate.", "1/3 - 1/3.5 = 1/3 - 2/7.", "7/21 - 6/21 = 1/21."],
  "Outlet empties 1/3 - 2/7 = 1/21 per hour, so 21 hours.",
  "(3 x 3.5) / (3.5 - 3) = 10.5 / 0.5 = 21.",
  ["Subtracted the times.",
   "Added the times.",
   "Multiplied the times but forgot to divide by their difference."], mistake=3)

Q("leave", "medium",
  "Ravi, Sita and Tanu can do a job in 10, 12 and 15 days. They start together, but Ravi leaves after 2 days and Sita leaves 3 days before the work ends. How long does the job take in all?",
  ["7 days", "5 1/3 days", "5 days", "4 days"],
  "7",
  ["Take 60 units: Ravi 6, Sita 5, Tanu 4 units a day.", "Ravi works 2 days, Sita (n - 3) days, Tanu n days.",
   "6 x 2 + 5(n - 3) + 4n = 60."],
  "60 units: Ravi 6, Sita 5, Tanu 4.\n12 + 5(n - 3) + 4n = 60, so 9n = 63 and n = 7 days.",
  "Units equation: 9n - 3 = 60, n = 7.",
  ["Forgot that Sita leaves 3 days early.",
   "Counted Ravi for all the days.",
   "Gave the time if all three worked throughout."])

Q("wages", "medium",
  "Usha and Varun take a job for ₹960. Usha alone would take 8 days and Varun 12 days. With a helper they finish it in 4 days. If the money is shared by work done, how much does the helper get?",
  ["₹160", "₹320", "₹480", "₹240"],
  "960 * (1 - 4 * (F(1, 8) + F(1, 12)))",
  ["In 4 days Usha does 4/8 and Varun 4/12.", "1/2 + 1/3 = 5/6.", "The helper did 1/6."],
  "Usha 1/2, Varun 1/3, total 5/6. Helper did 1/6, so ₹960 / 6 = ₹160.",
  "Shares 3 : 2 : 1 of ₹960.",
  ["Gave Varun's share.",
   "Gave Usha's share.",
   "Split the money in four equal parts."])

Q("mdh", "medium",
  "20 labourers can dig a 200 m long drain in 10 days. How many labourers are needed to dig a 300 m drain of the same width and depth in 6 days?",
  ["50", "18", "30", "33 1/3"],
  "F(20 * 10 * 300, 200 * 6)",
  ["Labourers x days is proportional to length.", "20 x 10 = 200 labourer-days for 200 m: 1 labourer-day a metre.",
   "300 m in 6 days."],
  "1 metre needs 1 labourer-day. 300 m = 300 labourer-days.\nIn 6 days: 300 / 6 = 50 labourers.",
  "20 x (300/200) x (10/6) = 50.",
  ["Turned the days ratio upside down (6/10).",
   "Scaled only for the longer drain.",
   "Scaled only for the shorter time."])

Q("pipes2", "medium",
  "An empty tank is filled by pipe X in 6 hours and pipe Y in 8 hours. X is opened first, and Y is opened 2 hours later. How long after X was opened is the tank full?",
  ["4 2/7 hours", "2 2/7 hours", "3 3/7 hours", "4 hours"],
  "2 + (1 - F(2, 6)) / (F(1, 6) + F(1, 8))",
  ["X alone fills 2/6 = 1/3 in the first 2 hours.", "2/3 is left for both: 1/6 + 1/8 = 7/24 per hour.",
   "(2/3) / (7/24) = 16/7 hours."],
  "First 2 hours: 1/3 filled. Left 2/3.\nBoth: 7/24 per hour, so (2/3) x (24/7) = 16/7 = 2 2/7 hours.\nTotal = 2 + 2 2/7 = 4 2/7 hours.",
  "24 units: X = 4, Y = 3. After 2 hours 8 units; 16 left at 7 an hour = 16/7; add 2.",
  ["Forgot to add the first 2 hours.",
   "Gave the joint time from an empty tank.",
   "Assumed the remaining 2/3 also takes 2 hours."])

Q("mandays", "medium",
  "30 workers were to finish a bridge railing in 40 days. After 10 days, 10 more workers joined. How many days did the whole job take?",
  ["32 1/2 days", "30 days", "22 1/2 days", "35 days"],
  "10 + F(30 * 30, 40)",
  ["Total = 30 x 40 = 1200 worker-days.", "The first 10 days used 300 worker-days.", "900 are left for 40 workers."],
  "Total = 1200 worker-days. First 10 days: 300. Left 900.\nWith 40 workers: 900 / 40 = 22 1/2 days. Total = 32 1/2 days.",
  "The 30 days of work left for 30 workers, now 40 workers: 30 x 30/40 = 22.5, plus 10.",
  ["Took 40 workers as if they had been there from the start (1200 / 40).",
   "Gave only the days after the new workers joined.",
   "Thought the extra workers save only 5 days."], mistake=2)

Q("eff", "medium",
  "Two typists A and B can type a manuscript together in 12 hours. A is 25% faster than B. How long would B alone take?",
  ["27 hours", "21.6 hours", "24 hours", "30 hours"],
  "12 * F(9, 4)",
  ["Speeds A : B = 5 : 4.", "Together 9 parts an hour.", "B alone does 4 of those 9 parts."],
  "A : B speeds = 5 : 4. Total work = 12 x 9 = 108 parts.\nB alone: 108 / 4 = 27 hours.",
  "B is 4/9 of the team: 12 x 9/4 = 27.",
  ["Gave A's time alone.",
   "Doubled the team time, as if they were equally fast.",
   "Added 25% to 24 hours."])

Q("pipes2", "medium",
  "A swimming pool can be filled by one pipe in 10 hours and emptied by a drain in 15 hours. The pool is half full when both are opened. How long until it is full?",
  ["15 hours", "30 hours", "6 hours", "7.5 hours"],
  "F(1, 2) / (F(1, 10) - F(1, 15))",
  ["Net filling = 1/10 - 1/15 per hour.", "That is 1/30 per hour.", "Only half the pool is left to fill."],
  "Net = 1/30 per hour. Half the pool: (1/2) x 30 = 15 hours.",
  "From empty it would take 30 hours; half full needs half that.",
  ["Gave the time from empty.",
   "Added the two rates.",
   "Halved the answer twice."])

Q("mwc", "medium",
  "3 men or 5 women can stitch a set of curtains in 15 days. How long will 2 men and 5 women take?",
  ["9 days", "7.5 days", "12 days", "15 days"],
  "F(3 * 15, 2 + 3)",
  ["5 women = 3 men.", "2 men + 5 women = 5 men.", "3 men take 15 days; 5 men?"],
  "5 women = 3 men, so the team = 2 + 3 = 5 men.\nWork = 3 x 15 = 45 man-days; 45 / 5 = 9 days.",
  "15 x 3/5 = 9.",
  ["Halved 15, as if the team were double the base team.",
   "Took 3 days off 15.",
   "Ignored the 2 men and gave the 5 women's time."])

Q("join", "medium",
  "Yamini can finish a sculpture in 15 days. She works alone for 5 days, then Zubin joins her and they finish the rest in 4 days. How long would Zubin take alone?",
  ["10 days", "12 days", "6 days", "20 days"],
  "1 / ((1 - F(9, 15)) / 4)",
  ["Yamini works 9 days in all.", "She does 9/15 = 3/5.", "Zubin did 2/5 in 4 days."],
  "Yamini: 9 days = 3/5. Zubin: 2/5 in 4 days, so the whole in 10 days.",
  "4 / (2/5) = 10.",
  ["Thought Zubin did only 1/3 in 4 days.",
   "Forgot Yamini also worked the last 4 days: 4 / (2/3) = 6.",
   "Thought Zubin did only 1/5 in 4 days."], mistake=2)

Q("hours", "medium",
  "A machine shop runs 3 lathes 8 hours a day and finishes an order in 10 days. If 4 lathes run 6 hours a day, how many days will the order take?",
  ["10 days", "13 1/3 days", "7 1/2 days", "12 days"],
  "F(3 * 8 * 10, 4 * 6)",
  ["Lathe-hours stay the same.", "3 x 8 x 10 = 240 lathe-hours.", "4 x 6 = 24 lathe-hours a day."],
  "240 lathe-hours / 24 per day = 10 days.",
  "3 x 8 = 4 x 6 = 24 lathe-hours a day both times, so the days do not change.",
  ["Changed only the hours a day.",
   "Changed only the number of lathes.",
   "Added 2 days for the 2 hours a day lost."])

Q("alternate", "medium",
  "Pipes A and B fill a tank in 4 hours and 6 hours. They are opened alternately for an hour each, A first. How long will the tank take to fill?",
  ["4 2/3 hours", "5 hours", "4 1/2 hours", "2 2/5 hours"],
  "4 + F(2, 3)",
  ["Take the tank as 12 units: A 3, B 2 an hour.", "Two hours fill 5 units; four hours fill 10 units.",
   "Hour 5 is A's: 2 units left at 3 an hour."],
  "12 units: A = 3, B = 2. After 4 hours: 10 units.\nA fills the last 2 units in 2/3 hour. Total = 4 2/3 hours.",
  "LCM units, then finish the last turn by fraction.",
  ["Rounded the last turn to a full hour.",
   "Took half an hour for the last turn.",
   "Kept both pipes open together."])

Q("mdh", "medium",
  "9 printers print 5,400 pages in 6 hours. How many printers are needed to print 9,000 pages in 5 hours?",
  ["18", "12 1/2", "15", "90"],
  "F(9 * 6 * 9000, 5400 * 5)",
  ["Find pages per printer per hour.", "5400 / (9 x 6) = 100 pages.", "9000 / (100 x 5)."],
  "One printer prints 100 pages an hour.\nNeeded: 9000 / (5 x 100) = 18 printers.",
  "9 x (9000/5400) x (6/5) = 18.",
  ["Turned the time ratio upside down (5/6).",
   "Did not adjust for the shorter time.",
   "Forgot to divide by the 5 hours (9000 / 100)."], mistake=2)

Q("pairs", "medium",
  "Arjun and Bhim can make a cupboard in 12 days, Bhim and Chandu in 15 days, and Chandu and Arjun in 20 days. How long would all three together take?",
  ["10 days", "15 2/3 days", "5 days", "47 days"],
  "1 / ((F(1, 12) + F(1, 15) + F(1, 20)) / 2)",
  ["Add the three pair rates.", "That counts each person twice.", "Halve the sum."],
  "Sum = 1/12 + 1/15 + 1/20 = 5/60 + 4/60 + 3/60 = 12/60 = 1/5 (each person counted twice).\nAll three = 1/10 per day: 10 days.",
  "60 units: pairs do 5, 4, 3; team = 12 / 2 = 6 units a day; 60 / 6 = 10.",
  ["Averaged the three times.",
   "Forgot to halve the sum of the pair rates.",
   "Added the times."], mistake=2)

Q("wages", "medium",
  "Divya and Esha are paid ₹5,000 for a catering job. Divya alone takes 6 days and Esha 4 days. Divya works the first 2 days alone and then Esha joins until it is done. What is Divya's fair share?",
  ["₹3,000", "₹2,000", "₹2,500", "₹1,666.67"],
  "5000 * F(2 + F(8, 5), 6)",
  ["Divya alone does 2/6 = 1/3 in 2 days.", "2/3 is left at 1/6 + 1/4 = 5/12 a day, taking 8/5 days.",
   "Divya worked 2 + 8/5 = 18/5 days in all."],
  "First 2 days Divya alone: 1/3. Together: (2/3) / (5/12) = 8/5 days.\nDivya worked 18/5 days, which is (18/5) / 6 = 3/5 of the work.\nShare = 3/5 x 5000 = ₹3,000.",
  "Pay follows work done; Divya's work = her days / 6 = 3/5.",
  ["Split in the ratio of speeds 2 : 3, ignoring Divya's days alone.",
   "Split the money equally.",
   "Paid Divya only for her 2 days alone (1/3 of the work)."])

Q("pipes2", "medium",
  "Three taps can fill a tank in 12, 15 and 20 minutes. The first two are opened together and, after 4 minutes, the third is also opened. How long in all does the tank take to fill?",
  ["6 minutes", "5 minutes", "6 2/3 minutes", "2 minutes"],
  "4 + (1 - 4 * (F(1, 12) + F(1, 15))) / (F(1, 12) + F(1, 15) + F(1, 20))",
  ["Take 60 units: rates 5, 4 and 3.", "First 4 minutes: 4 x 9 = 36 units.", "24 units left at 12 units a minute."],
  "60 units. First 4 minutes: 4 x (5 + 4) = 36 units.\nLeft 24 units at 5 + 4 + 3 = 12 a minute: 2 minutes.\nTotal = 4 + 2 = 6 minutes.",
  "(60 - 36) / 12 = 2, plus 4.",
  ["Gave the time with all three taps open from the start.",
   "Used only the first two taps throughout.",
   "Gave only the time after the third tap opened."])

Q("rates", "medium",
  "For a temple feast, Gita can make 60 rotis in 30 minutes and Hari takes 45 minutes for 60 rotis. They need 300 rotis. How long will they take together?",
  ["90 minutes", "150 minutes", "225 minutes", "187.5 minutes"],
  "F(300, F(60, 30) + F(60, 45))",
  ["Find rotis per minute for each.", "Gita 2, Hari 4/3 per minute.", "Together 10/3 per minute."],
  "Gita: 2 per minute. Hari: 60/45 = 4/3 per minute. Together 10/3.\n300 / (10/3) = 90 minutes.",
  "Together 60 rotis take (30 x 45)/75 = 18 minutes; 300 rotis = 5 x 18 = 90.",
  ["Used only Gita's speed.",
   "Used only Hari's speed.",
   "Averaged the two times to 37.5 minutes per 60 rotis and forgot that both work at once."], mistake=3)

Q("leave", "medium",
  "Ishaan can do a job in 18 days and Jatin in 27 days. They work together for some days, then Ishaan leaves and Jatin finishes the remaining work in 12 days. For how many days did they work together?",
  ["6 days", "10 days", "3.6 days", "9 days"],
  "(1 - F(12, 27)) / (F(1, 18) + F(1, 27))",
  ["Jatin's last 12 days did 12/27 = 4/9.", "So together they did 5/9.", "Together they do 1/18 + 1/27 = 5/54 a day."],
  "Jatin alone: 12/27 = 4/9. Joint part = 5/9.\nJoint rate = 5/54 per day, so (5/9) / (5/54) = 6 days.",
  "54 units: Ishaan 3, Jatin 2. Jatin alone did 24; 30 units at 5 a day = 6 days.",
  ["Used only Ishaan's rate for the joint part.",
   "Mixed up who stayed: used Ishaan's rate for the last 12 days.",
   "Subtracted the times: 27 - 18."])

Q("mandays", "medium",
  "A fort has food for 300 soldiers for 60 days. After 15 days, 75 soldiers leave. For how many more days will the food last?",
  ["60 days", "45 days", "80 days", "75 days"],
  "F(300 * 45, 225)",
  ["After 15 days, food is left for 300 soldiers for 45 days.", "300 x 45 = 13,500 soldier-days.", "Share among 225 soldiers."],
  "Left after 15 days: 300 x 45 = 13,500 soldier-days.\nFor 225 soldiers: 13,500 / 225 = 60 days.",
  "45 x 300/225 = 45 x 4/3 = 60.",
  ["Forgot that soldiers left and kept 45 days.",
   "Applied 4/3 to all 60 days instead of the 45 days left.",
   "Added the 15 days already gone to 60."], mistake=2)

Q("pipes2", "medium",
  "Two pipes fill a tank in 18 and 24 minutes. Both are opened together. After how many minutes should the first be closed so that the tank is full exactly 12 minutes from the start?",
  ["9 minutes", "6 minutes", "12 minutes", "3 minutes"],
  "(1 - F(12, 24)) / F(1, 18)",
  ["The second pipe runs all 12 minutes: 12/24 = 1/2.", "The first pipe must fill the other 1/2.", "At 1/18 a minute it needs 9 minutes."],
  "Second pipe runs 12 minutes: 1/2. First pipe fills 1/2 at 1/18 a minute: 9 minutes.\nClose the first pipe after 9 minutes.",
  "First pipe's share x 18 = minutes it runs.",
  ["Took half of 12.",
   "Kept both pipes open throughout.",
   "Gave 12 - 9, the time the first pipe is closed."])

Q("rates", "medium",
  "A machine makes 900 bottle caps an hour and an older machine makes 600 an hour. A third machine is added and all three together make 3,000 caps in 1 hour 15 minutes. How many caps an hour does the third machine make?",
  ["900", "1,500", "500", "600"],
  "F(3000, F(5, 4)) - 900 - 600",
  ["Caps per hour for all three = 3000 / 1.25.", "That is 2,400 an hour.", "Take off 900 and 600."],
  "All three: 3000 / 1.25 = 2,400 an hour.\nThird = 2400 - 900 - 600 = 900 an hour.",
  "Rate of all three minus the known rates.",
  ["Took 3000 - 900 - 600 without dividing by the time.",
   "Read 1 hour 15 minutes as 1.5 hours: 2000 - 1500.",
   "Assumed it matches the older machine."])

Q("mwc", "medium",
  "2 men and 3 women can finish a job in 10 days, while 3 men and 4 women finish it in 7 days. How many days will 1 woman alone take?",
  ["70 days", "35 days", "40 days", "50 days"],
  "70",
  ["10(2m + 3w) = 7(3m + 4w).", "20m + 30w = 21m + 28w, so m = 2w.", "Count everyone in women."],
  "10(2m + 3w) = 7(3m + 4w) gives m = 2w, so 1 man = 2 women.\nFirst team = 4 + 3 = 7 women for 10 days = 70 woman-days.\nOne woman takes 70 days.",
  "Turn men into women once m = 2w.",
  ["Gave one man's time.",
   "Turned the relation round (1 woman = 2 men).",
   "Counted a man as one woman: 5 x 10."])

Q("hours", "medium",
  "16 data-entry operators working 7 hours a day finish a census batch in 9 days. How many operators are needed to finish a batch twice as large in 12 days at 6 hours a day?",
  ["28", "32", "14", "24"],
  "F(16 * 7 * 9 * 2, 12 * 6)",
  ["Operator-hours for the first batch: 16 x 7 x 9.", "Twice the batch needs 2016 operator-hours.", "Divide by 12 x 6 = 72."],
  "First batch = 16 x 7 x 9 = 1008 operator-hours. Double = 2016.\nOperators = 2016 / (12 x 6) = 28.",
  "16 x 2 x (9/12) x (7/6) = 28.",
  ["Doubled the team and ignored the days and hours.",
   "Forgot that the batch is doubled: 1008 / 72.",
   "Ignored the change in hours a day: 16 x 2 x 9/12."], mistake=2)

Q("join", "medium",
  "Kunal can paint a hall in 25 days. After he has worked for 5 days, Lata joins him and the hall is finished in 10 more days. In how many days could Lata paint the whole hall alone?",
  ["25 days", "20 days", "50 days", "12.5 days"],
  "1 / ((1 - F(15, 25)) / 10)",
  ["Kunal works 15 days in all.", "Kunal did 15/25 = 3/5.", "Lata did 2/5 in 10 days."],
  "Kunal's 15 days = 3/5. Lata did 2/5 in 10 days, so the whole in 25 days.",
  "10 / (2/5) = 25.",
  ["Thought Lata did half the hall in 10 days.",
   "Thought Lata did only 1/5 in 10 days.",
   "Forgot Kunal also worked the 10 days: 10 / (4/5)."], mistake=3)

Q("leak", "medium",
  "A cistern has a leak which would empty it in 8 hours. A tap that lets in 6 litres a minute is turned on, and now the full cistern empties in 12 hours. How many litres does the cistern hold?",
  ["8,640 litres", "360 litres", "4,320 litres", "2,880 litres"],
  "6 * 60 / (F(1, 8) - F(1, 12))",
  ["The tap's filling rate = leak rate - net emptying rate.", "1/8 - 1/12 = 1/24 of the cistern an hour.",
   "The tap brings 360 litres an hour."],
  "Tap rate = 1/8 - 1/12 = 1/24 cistern per hour = 360 litres per hour.\nCapacity = 24 x 360 = 8,640 litres.",
  "The tap alone would fill it in 24 hours: 24 x 60 x 6.",
  ["Stopped at the tap's flow per hour.",
   "Used 12 hours: 12 x 360.",
   "Used 8 hours: 8 x 360."], mistake=2)

Q("fraction", "medium",
  "Mohan finishes 3/5 of a job in 12 days. He then calls Nalini, and together they finish the rest in 4 days. How long would Nalini take to do the whole job alone?",
  ["20 days", "10 days", "12 days", "16 days"],
  "1 / (F(2, 5) / 4 - F(3, 5) / 12)",
  ["Mohan's rate = (3/5) / 12 = 1/20 a day.", "Together they did 2/5 in 4 days: 1/10 a day.", "Nalini = 1/10 - 1/20."],
  "Mohan: 1/20 a day. Together: (2/5) / 4 = 1/10 a day.\nNalini = 1/10 - 1/20 = 1/20, so she takes 20 days.",
  "Mohan alone takes 20 days and the pair works at twice his speed, so Nalini matches him: 20 days.",
  ["Gave the pair's time for the whole job.",
   "Used the 12 days Mohan spent.",
   "Thought Nalini did 1/4 of the job in the 4 days."])

Q("eff", "medium",
  "Ajay can do a piece of work in 16 days. Ajay and Vijay together can do 5/8 of it in 6 days. How long would Vijay alone take?",
  ["24 days", "48 days", "32 days", "9.6 days"],
  "1 / (F(5, 8) / 6 - F(1, 16))",
  ["Together: (5/8) / 6 = 5/48 a day.", "Ajay alone: 1/16 = 3/48 a day.", "Vijay = 5/48 - 3/48."],
  "Together: 5/48 a day. Ajay: 3/48 a day.\nVijay = 2/48 = 1/24, so 24 days.",
  "48 units: pair 5 a day, Ajay 3, Vijay 2; 48 / 2 = 24.",
  ["Took the 48 units as Vijay's days, forgetting he does 2 units a day.",
   "Doubled Ajay's time.",
   "Gave the pair's time for the whole job."], mistake=3)

# ------------------------------------------------------------------ hard

Q("mwc", "hard",
  "12 men can finish a job in 16 days and 16 women can finish it in 24 days. 8 men work for 6 days, and then 8 men and 16 women together finish the rest. How many more days does it take?",
  ["9 days", "6 days", "12 days", "15 days"],
  "(1 - F(8 * 6, 12 * 16)) / (F(8, 12 * 16) + F(16, 16 * 24))",
  ["Work = 192 man-days = 384 woman-days, so 1 man = 2 women.", "8 men for 6 days = 48 man-days; 144 man-days are left.",
   "8 men + 16 women = 8 + 8 = 16 man-equivalents."],
  "Work = 12 x 16 = 192 man-days = 16 x 24 = 384 woman-days, so 1 man = 2 women.\nFirst 6 days: 8 x 6 = 48 man-days. Left: 144.\nTeam = 8 men + 16 women = 16 men. Days = 144 / 16 = 9.",
  "In man-days: (192 - 48) / (8 + 8) = 9.",
  ["Counted each woman as a full man: 144 / 24.",
   "Forgot the first 6 days: 192 / 16.",
   "Gave the total time, 6 + 9."])

Q("pipes3", "hard",
  "Pipes A, B and C can fill a tank in 4, 6 and 12 hours. A is opened at 6:00 am, B at 7:00 am and C at 8:00 am. At what time will the tank be full?",
  ["8:40 am", "8:00 am", "9:00 am", "8:30 am"],
  "8 + F(2, 3)",
  ["Take 12 units: A 3, B 2, C 1 an hour.", "6 to 7 am: 3 units. 7 to 8 am: 5 units. 8 units by 8 am.",
   "From 8 am, 4 units are left at 6 units an hour."],
  "12 units: A = 3, B = 2, C = 1 per hour.\n6-7 am: 3 units. 7-8 am: 3 + 2 = 5 units. Total 8; 4 left.\nAll three: 6 per hour, so 4/6 hour = 40 minutes. Full at 8:40 am.",
  "Track units hour by hour, then divide what is left by the full rate.",
  ["Took all three pipes as open from 6 am (12 / 6 = 2 hours).",
   "Rounded the last part up to a full hour.",
   "Took the last 4 units at 8 units an hour."])

Q("alternate", "hard",
  "Pipes A, B and C can fill a tank in 6, 8 and 12 hours. Starting with an empty tank, each is opened for one hour in turn, in the order A, B, C, A, B, C and so on. How long will the tank take to fill?",
  ["7 2/3 hours", "8 hours", "7 1/2 hours", "2 2/3 hours"],
  "7 + F(2, 3)",
  ["Take 24 units: A 4, B 3, C 2 an hour.", "One round of three hours = 9 units; two rounds = 18 units in 6 hours.",
   "Hour 7 (A) brings it to 22; B then needs 2 units at 3 an hour."],
  "24 units: A = 4, B = 3, C = 2.\nTwo rounds (6 hours) = 18 units. Hour 7, A: 22 units.\nB fills the last 2 units in 2/3 hour. Total = 7 2/3 hours.",
  "Rounds first, then count the last turns one by one.",
  ["Rounded the last turn to a full hour.",
   "Took half an hour for B's last turn.",
   "Kept all three pipes open together (24 / 9)."])

Q("pairs", "hard",
  "Anand and Bala can tar a lane in 12 days, and Bala and Chitra in 16 days. Anand works for 5 days, Bala for 7 days, and Chitra then finishes the job in 13 days. How long would Chitra alone take?",
  ["24 days", "16 days", "26 days", "12 days"],
  "1 / (F(11, 24) / 11)",
  ["Write 5a + 7b + 13c as 5(a + b) + 2(b + c) + 11c.", "5/12 + 2/16 = 13/24.", "11c = 1 - 13/24 = 11/24."],
  "5a + 7b + 13c = 1 can be written 5(a + b) + 2(b + c) + 11c = 1.\n5/12 + 2/16 + 11c = 1, so 11c = 11/24 and c = 1/24.\nChitra alone takes 24 days.",
  "Group the days into the known pairs; whatever is left belongs to Chitra.",
  ["Gave Bala and Chitra's joint time.",
   "Assumed Chitra did half the job in her 13 days.",
   "Gave Anand and Bala's joint time."])

Q("leak", "hard",
  "Two pipes can fill a tank in 14 hours and 16 hours. Both are opened, but a leak at the bottom means the tank takes 32 minutes longer to fill. If the tank is full, how long will the leak alone take to empty it?",
  ["112 hours", "8 hours", "56 hours", "7 7/15 hours"],
  "1 / (F(1, 14) + F(1, 16) - F(1, 8))",
  ["Without the leak: 1/14 + 1/16 = 15/112 per hour, about 7 hours 28 minutes.", "With the leak: 7 hours 28 minutes + 32 minutes = 8 hours.",
   "Leak = 15/112 - 1/8."],
  "Without the leak: (14 x 16) / 30 = 112/15 hours = 7 hours 28 minutes.\nWith the leak: 8 hours, so the net rate is 1/8.\nLeak = 15/112 - 14/112 = 1/112 per hour: 112 hours.",
  "Leak time = (T x T') / (T' - T) with T = 112/15 and T' = 8: (112/15 x 8) / (8/15) = 112.",
  ["Gave the filling time with the leak.",
   "Halved the right answer.",
   "Gave the filling time without the leak."])

Q("eff", "hard",
  "Shilpa is three times as efficient as Tara, and so she takes 60 days fewer to digitise a library's records. How long will they take working together?",
  ["22 1/2 days", "30 days", "45 days", "60 days"],
  "1 / (F(1, 30) + F(1, 90))",
  ["If Shilpa takes x days, Tara takes 3x days.", "3x - x = 60, so x = 30.", "Together: 1/30 + 1/90."],
  "Tara takes 3x and Shilpa x: 2x = 60, x = 30. Tara takes 90 days.\nTogether: 1/30 + 1/90 = 4/90, so 90/4 = 22 1/2 days.",
  "Efficiency 3 : 1, so 4 units a day; work = 90 units; 90 / 4 = 22.5.",
  ["Gave Shilpa's time alone.",
   "Took half of Tara's time.",
   "Took the average of 30 and 90."])

Q("alternate", "hard",
  "An inlet fills a tank in 3 hours and an outlet empties it in 4 hours. Starting with an empty tank, the inlet is open in the first hour, the outlet in the second, and so on in turns. After how many hours is the tank first full?",
  ["17 hours", "24 hours", "12 hours", "20 hours"],
  "17",
  ["Take 12 units: inlet +4, outlet -3 an hour.", "Each pair of hours adds 1 unit.",
   "Once 8 units are in, the next inlet hour adds 4 and fills it."],
  "12 units: +4 then -3, so +1 per two hours.\nAfter 16 hours: 8 units. Hour 17 (inlet): 8 + 4 = 12. Full after 17 hours.",
  "Stop counting pairs when one inlet hour can finish the job: (12 - 4) pairs = 16 hours, plus 1.",
  ["Counted 12 pairs at 1 unit each, forgetting the last inlet hour fills 4 units.",
   "Gave the tank size in units as hours.",
   "Counted 10 pairs as if the last pair also had to finish."])

Q("mandays", "hard",
  "A contractor hires 20 workers to build a boundary wall in 30 days. After 10 days, only 1/4 of the wall is done. How many more workers must he hire to finish on time?",
  ["10", "30", "20", "40"],
  "F(600, 20) - 20",
  ["20 workers x 10 days = 200 worker-days built 1/4.", "So the wall needs 800 worker-days; 600 are left.", "600 worker-days in 20 days."],
  "20 x 10 = 200 worker-days did 1/4, so the wall needs 800.\nLeft: 600 worker-days in 20 days = 30 workers. He has 20, so he hires 10 more.",
  "Three times the work left in twice the time: 20 x 3 / 2 = 30 needed, 10 extra.",
  ["Gave the total number of workers needed, not the extra.",
   "Spread the whole wall (800) over the 20 days left: 40, so 20 extra.",
   "Spread the whole wall over the 20 days left and gave 40 as the extra."])

Q("wages", "hard",
  "Three friends A, B and C repair a temple wall for ₹1,800, shared by work done. A and B together did 3/4 of the work, and B and C together did 5/8. What is B's share?",
  ["₹675", "₹1,125", "₹450", "₹600"],
  "1800 * (F(3, 4) + F(5, 8) - 1)",
  ["A did 1 - 5/8 (what B and C did not do).", "C did 1 - 3/4 = 1/4.", "B = 1 - 3/8 - 1/4."],
  "A = 1 - 5/8 = 3/8. C = 1 - 3/4 = 1/4. B = 1 - 3/8 - 1/4 = 3/8.\nB's share = 3/8 x 1800 = ₹675.",
  "B = (A + B) + (B + C) - (A + B + C) = 3/4 + 5/8 - 1 = 3/8.",
  ["Gave B and C's joint share.",
   "Gave C's share.",
   "Split the money equally."])

Q("mandays", "hard",
  "A job needs a fixed number of workers for a fixed number of days. With 10 more workers it would be done 10 days sooner; with 10 fewer workers it would take 20 days longer. How many workers were planned?",
  ["30", "40", "20", "60"],
  "30",
  ["Let N workers take D days, so N x D is the work.", "N x D = (N + 10)(D - 10) gives D = N + 10.",
   "N x D = (N - 10)(D + 20) gives 2N - D = 20."],
  "(N + 10)(D - 10) = ND gives D - N = 10.\n(N - 10)(D + 20) = ND gives 20N - 10D = 200, so 2N - D = 20.\nSubstituting D = N + 10: N = 30 (and D = 40).",
  "Check 30 workers, 40 days: 40 x 30 = 1200 = 30 x 40 = 20 x 60.",
  ["Gave the planned number of days.",
   "Gave the smaller team.",
   "Gave the longer time."])

Q("leak", "hard",
  "A tank has two inlets that fill it alone in 20 and 30 minutes, and an outlet that drains 3 litres a minute. With all three open, the empty tank fills in 15 minutes. What is the tank's capacity?",
  ["180 litres", "90 litres", "60 litres", "45 litres"],
  "3 / (F(1, 20) + F(1, 30) - F(1, 15))",
  ["Inlets together: 1/20 + 1/30 = 1/12 per minute.", "Net with the outlet: 1/15 per minute.",
   "The outlet's share = 1/12 - 1/15 = 1/60 of the tank = 3 litres."],
  "Inlets: 1/12 per minute. Net: 1/15. Outlet = 1/12 - 1/15 = 1/60 of the tank a minute.\n1/60 of the tank = 3 litres, so the tank holds 180 litres.",
  "Outlet empties it in 60 minutes at 3 litres a minute: 180 litres.",
  ["Took the outlet as 1/30 of the tank a minute.",
   "Took the outlet as 1/20 of the tank a minute.",
   "Gave the litres drained in the 15 minutes."])

Q("leave", "hard",
  "Prem and Quasim together can level a playground in 15 days. They work together for 6 days, then Prem leaves, and Quasim finishes the rest alone in 30 days. How long would Prem alone take?",
  ["21 3/7 days", "50 days", "30 days", "18 3/4 days"],
  "1 / (F(1, 15) - F(3, 5) / 30)",
  ["In 6 days together they do 6/15 = 2/5.", "Quasim does 3/5 in 30 days, so alone he needs 50 days.",
   "Prem = 1/15 - 1/50."],
  "Together 6 days: 2/5. Quasim: 3/5 in 30 days, so 50 days alone.\nPrem = 1/15 - 1/50 = 10/150 - 3/150 = 7/150, so 150/7 = 21 3/7 days.",
  "Prem's time = (15 x 50) / (50 - 15) = 750 / 35.",
  ["Gave Quasim's time alone.",
   "Took Quasim's 30 days as his time for the whole job.",
   "Thought Quasim did only 2/5 in his 30 days."])

Q("mdh", "hard",
  "8 men working 9 hours a day build 2/5 of a road in 10 days. How many more men, all working 6 hours a day, are needed to finish the rest in the next 12 days?",
  ["7", "15", "2", "10"],
  "F(F(8 * 9 * 10 * 3, 2), 6 * 12) - 8",
  ["8 x 9 x 10 = 720 man-hours did 2/5.", "The rest (3/5) needs 1080 man-hours.", "Each man gives 6 x 12 = 72 hours."],
  "720 man-hours did 2/5, so 3/5 needs 1080 man-hours.\nMen needed = 1080 / 72 = 15. There are 8, so 7 more.",
  "720 x (3/2) / (6 x 12) - 8 = 7.",
  ["Gave the total men needed, not the extra.",
   "Kept the 9-hour day: 1080 / 108 = 10, so 2 more.",
   "Kept the 9-hour day and gave the total of 10."])

Q("pipes2", "hard",
  "Pipe A fills a tank in 12 minutes and pipe B empties it in 8 minutes. The tank is two-thirds full when both are opened. After 6 minutes A is closed. How much longer does it take for the tank to become empty?",
  ["3 1/3 minutes", "10 minutes", "5 1/3 minutes", "4 minutes"],
  "(F(2, 3) - 6 * (F(1, 8) - F(1, 12))) / F(1, 8)",
  ["Net emptying with both open = 1/8 - 1/12 = 1/24 a minute.", "In 6 minutes: 6/24 = 1/4. Left: 2/3 - 1/4 = 5/12.",
   "B alone empties 5/12 at 1/8 a minute."],
  "Both open: net 1/24 a minute out. In 6 minutes: 1/4 out, so 2/3 - 1/4 = 5/12 remains.\nB alone: (5/12) x 8 = 10/3 = 3 1/3 minutes.",
  "24 units: tank holds 16, net -1 a minute for 6 minutes leaves 10; B removes 3 a minute: 10/3.",
  ["Took 6 minutes off the 16 minutes both pipes would need.",
   "Ignored the first 6 minutes: (2/3) x 8.",
   "Took 5/12 as 1/2: (1/2) x 8."])

Q("wages", "hard",
  "Rohit can do a job in 20 days and Sohan in 30 days. They start together, but Rohit leaves 5 days before the job is done. They are paid ₹6,000, shared by work done. What is Rohit's share?",
  ["₹3,000", "₹3,600", "₹2,400", "₹2,000"],
  "6000 * F(10, 20)",
  ["Let the job take n days: Sohan works n, Rohit n - 5.", "n/30 + (n - 5)/20 = 1 gives n = 15.", "Rohit worked 10 days: 10/20 of the job."],
  "n/30 + (n - 5)/20 = 1, so 2n + 3n - 15 = 60 and n = 15.\nRohit worked 10 days = 10/20 = 1/2 of the job: ₹3,000.",
  "Rohit's share = his days / his time x total = 10/20 x 6000.",
  ["Split in the ratio of speeds 3 : 2, ignoring that Rohit left early.",
   "Split by days worked, 10 : 15.",
   "Divided Rohit's 10 days by Sohan's 30."])

Q("fraction", "hard",
  "Uma can sort half a heap of letters in 10 hours, Vinod can sort two-thirds of it in 20 hours, and Wasim can sort three-quarters of it in 9 hours. How long will all three take to sort the whole heap together?",
  ["6 hours", "13 hours", "39 hours", "12 hours"],
  "1 / (F(1, 20) + F(1, 30) + F(1, 12))",
  ["Find each full time first.", "Uma 20, Vinod 30, Wasim 12 hours.", "1/20 + 1/30 + 1/12 = 3/60 + 2/60 + 5/60."],
  "Full times: Uma 10 x 2 = 20, Vinod 20 x 3/2 = 30, Wasim 9 x 4/3 = 12 hours.\nTogether: 10/60 = 1/6 per hour, so 6 hours.",
  "60 units: rates 3 + 2 + 5 = 10 units an hour; 60 / 10 = 6.",
  ["Averaged the given hours.",
   "Added the given hours.",
   "Gave Wasim's full time alone."])

Q("pipes3", "hard",
  "Two taps fill a bath in 12 and 15 minutes, and a waste pipe empties it in 20 minutes. All three are opened on an empty bath, and after 5 minutes the waste pipe is closed. How long in all does the bath take to fill?",
  ["8 1/3 minutes", "10 minutes", "6 2/3 minutes", "3 1/3 minutes"],
  "5 + (1 - 5 * (F(1, 12) + F(1, 15) - F(1, 20))) / (F(1, 12) + F(1, 15))",
  ["60 units: taps +5 and +4, waste -3 a minute.", "First 5 minutes: 6 a minute, 30 units.", "Then 30 units at 9 a minute."],
  "60 units. First 5 minutes: 5 x (5 + 4 - 3) = 30 units.\nThen 30 units at 9 a minute = 3 1/3 minutes. Total = 8 1/3 minutes.",
  "(60 - 30) / 9 + 5.",
  ["Kept the waste pipe open throughout.",
   "Never opened the waste pipe at all.",
   "Gave only the time after the waste pipe was closed."])

Q("pairs", "hard",
  "Ankit and Bhuvan can finish a job in 18 days, Bhuvan and Charu in 24 days, and Ankit and Charu in 36 days. How long would Ankit alone take?",
  ["48 days", "16 days", "144 days", "24 days"],
  "1 / ((F(1, 18) + F(1, 24) + F(1, 36)) / 2 - F(1, 24))",
  ["Add the pair rates and halve to get all three.", "(1/18 + 1/24 + 1/36) / 2 = 1/16.", "Ankit = 1/16 - (Bhuvan + Charu)."],
  "Sum = 4/72 + 3/72 + 2/72 = 9/72 = 1/8; all three = 1/16.\nAnkit = 1/16 - 1/24 = 3/48 - 2/48 = 1/48: 48 days.",
  "Take away the pair without Ankit from the full team.",
  ["Gave the time for all three together.",
   "Took away the wrong pair (1/16 - 1/18 = 1/144).",
   "Gave Bhuvan and Charu's joint time."])

Q("mwc", "hard",
  "In a mango orchard, 1 man does as much work as 2 women or 3 children. A team of 2 men, 4 women and 6 children picks the whole orchard in 4 days. How long would 3 men alone take?",
  ["8 days", "16 days", "4 days", "24 days"],
  "F(4 * (2 * 6 + 4 * 3 + 6 * 2), 3 * 6)",
  ["Count everyone in children: 1 man = 3, 1 woman = 1.5.", "Team = 6 + 6 + 6 = 18 children.",
   "Work = 18 x 4 = 72 child-days; 3 men = 9 children."],
  "In children: 2 men = 6, 4 women = 6, 6 children = 6, total 18.\nWork = 18 x 4 = 72 child-days. 3 men = 9 children, so 72 / 9 = 8 days.",
  "Convert to one unit, then divide.",
  ["Counted every person as equal: 12 people x 4 = 48, shared by 3.",
   "Gave the team's time.",
   "Forgot to turn the 3 men into 9 children: 72 / 3."])

Q("rates", "hard",
  "Two pumps can drain a flooded underpass in 6 hours and 9 hours. The first burns 4 litres of diesel an hour and the second 3 litres an hour. If both run together until it is drained, how much diesel is used?",
  ["25.2 litres", "24 litres", "27 litres", "52.5 litres"],
  "F(18, 5) * 7",
  ["Find the time with both pumps.", "(6 x 9) / 15 = 3.6 hours.", "Both burn 7 litres an hour together."],
  "Together: 1/6 + 1/9 = 5/18, so 18/5 = 3.6 hours.\nDiesel = 3.6 x (4 + 3) = 25.2 litres.",
  "Time together x combined burn rate.",
  ["Ran only the first pump (6 x 4).",
   "Ran only the second pump (9 x 3).",
   "Used the average time 7.5 hours with both pumps' burn."])

# ------------------------------------------------------------------ similar: same kind of question, nearest first


def _ids():
    count = {"easy": 0, "medium": 0, "hard": 0}
    out = []
    for q in QUESTIONS:
        count[q["level"]] += 1
        out.append(q["level"][0] + str(count[q["level"]]))
    return out


def _link():
    ids = _ids()
    order = {"easy": 0, "medium": 1, "hard": 2}
    for i, q in enumerate(QUESTIONS):
        same = [j for j in range(len(QUESTIONS)) if j != i and _TAGS[j] == _TAGS[i]]
        same.sort(key=lambda j: (abs(order[QUESTIONS[j]["level"]] - order[q["level"]]), abs(j - i)))
        pick = same[:3]
        k = 1
        while len(pick) < 2:
            for j in (i + k, i - k):
                if 0 <= j < len(QUESTIONS) and j != i and j not in pick and len(pick) < 2:
                    pick.append(j)
            k += 1
        q["similar"] = [ids[j] for j in pick]


_link()
