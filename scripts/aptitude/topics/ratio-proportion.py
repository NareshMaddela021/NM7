"""Ratio and proportion: 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answers.
"""

from fractions import Fraction as F
from math import isqrt

QUESTIONS = []
_count = {"easy": 0, "medium": 0, "hard": 0}
_plan = {"easy": 40, "medium": 40, "hard": 20}


def Q(level, text, options, check, hints, solution, shortcut, wrong, sim=None, seconds=None, mistake=1):
    """options[0] is right; wrong = [why option 1, why option 2, why option 3]."""
    _count[level] += 1
    n = _count[level]
    p = level[0]
    if sim is None:
        last = _plan[level]
        sim = [f"{p}{n - 1 if n > 1 else n + 2}", f"{p}{n + 1 if n < last else n - 2}"]
    q = {
        "level": level,
        "text": text,
        "options": options,
        "answer": 0,
        "check": check,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrong[mistake - 1]},
        "distractors": {1: wrong[0], 2: wrong[1], 3: wrong[2]},
        "similar": sim,
    }
    if seconds:
        q["seconds"] = seconds
    QUESTIONS.append(q)


E, M, H = "easy", "medium", "hard"

# ---------------------------------------------------------------------------------------------------------- easy

Q(E, "Anil and Bina share ₹720 in the ratio 5:3. How much does Anil get?",
  ["₹450", "₹270", "₹240", "₹144"], F(720 * 5, 8),
  ["Add the ratio terms to find the number of parts.", "5 + 3 = 8 parts, so one part is ₹720 / 8.", "Anil takes 5 parts of ₹90."],
  "Total parts = 5 + 3 = 8.\nOne part = 720 / 8 = ₹90.\nAnil = 5 x 90 = ₹450.",
  "Anil's share = 720 x 5/8 = ₹450.",
  ["This is Bina's share (3 parts), not Anil's.", "Divided ₹720 by 3 instead of by the total 8 parts.", "Divided ₹720 by 5 instead of taking 5 parts out of 8."])

Q(E, "In a coaching class of 36 students, the ratio of boys to girls is 4:5. How many girls are there?",
  ["20", "16", "45", "9"], F(36 * 5, 9),
  ["How many parts make up the whole class?", "4 + 5 = 9 parts, so one part is 4 students.", "Girls are 5 parts."],
  "Parts = 4 + 5 = 9.\nOne part = 36 / 9 = 4 students.\nGirls = 5 x 4 = 20.",
  "Girls = 36 x 5/9 = 20.",
  ["This is the number of boys.", "Treated 36 as the boys and scaled up by 5/4.", "Stopped at the number of parts, 9."])

Q(E, "Find the fourth proportional to 4, 9 and 12.",
  ["27", "17", "5 1/3", "108"], F(9 * 12, 4),
  ["Write 4 : 9 = 12 : x.", "Product of the means equals product of the extremes: 4x = 9 x 12.", "x = 108 / 4."],
  "4 : 9 = 12 : x, so 4x = 9 x 12 = 108 and x = 27.",
  "x = (second x third) / first = 9 x 12 / 4 = 27.",
  ["Added the gap 9 - 4 = 5 to 12, as if the terms were in a sequence.", "Paired the terms wrongly: 4 x 12 / 9.", "Forgot to divide 9 x 12 by 4."])

Q(E, "What is the third proportional to 8 and 12?",
  ["18", "16", "96", "10"], F(12 * 12, 8),
  ["The third proportional x satisfies 8 : 12 = 12 : x.", "So 8x = 12 x 12.", "x = 144 / 8."],
  "8 : 12 = 12 : x gives 8x = 144, so x = 18.",
  "Third proportional of a and b = b squared / a = 144 / 8 = 18.",
  ["Added the gap 4 again: 12 + 4.", "Multiplied 8 and 12 and stopped.", "Took the average of 8 and 12."])

Q(E, "What is the mean proportional between 4 and 25?",
  ["10", "14.5", "100", "21"], F(isqrt(4 * 25)),
  ["The mean proportional x satisfies 4 : x = x : 25.", "So x squared = 4 x 25.", "Take the square root of 100."],
  "4 : x = x : 25 gives x squared = 100, so x = 10.",
  "Mean proportional = square root of (a x b) = square root of 100 = 10.",
  ["Took the ordinary average (4 + 25) / 2.", "Stopped at the product 4 x 25 without the square root.", "Took the difference 25 - 4."])

Q(E, "A dhaba makes khichdi with rice and dal in the ratio 3:1 by weight. For a big order it uses 2 kg of dal. "
  "How much rice does it need?",
  ["6 kg", "2/3 kg", "8 kg", "5 kg"], 6,
  ["Dal is 1 part.", "So 1 part is 2 kg.", "Rice is 3 parts."],
  "Dal = 1 part = 2 kg.\nRice = 3 parts = 3 x 2 = 6 kg.",
  "Rice is 3 times the dal: 3 x 2 = 6 kg.",
  ["Divided 2 by 3 instead of multiplying.", "Gave the total weight of rice and dal together.", "Added 3 to 2 instead of multiplying."])

Q(E, "If a:b = 2:3 and b:c = 4:5, what is a:c?",
  ["8:15", "2:5", "5:6", "4:5"], (8, 15),
  ["Make the b terms the same in both ratios.", "Write a:b = 8:12 and b:c = 12:15.", "Now read off a and c."],
  "a:b = 2:3 = 8:12 and b:c = 4:5 = 12:15.\nSo a:b:c = 8:12:15 and a:c = 8:15.",
  "a/c = (a/b) x (b/c) = 2/3 x 4/5 = 8/15.",
  ["Joined the first and last terms 2 and 5 directly.", "Multiplied crosswise: 2 x 5 against 3 x 4.", "Gave b:c instead of a:c."])

Q(E, "On a state road map, 1 cm stands for 5 km. Two towns are 7.5 cm apart on the map. How far apart are they?",
  ["37.5 km", "1.5 km", "12.5 km", "375 km"], F(75, 10) * 5,
  ["Each centimetre is 5 km.", "Multiply the map distance by 5.", "7.5 x 5 = ?"],
  "Distance = 7.5 x 5 = 37.5 km.",
  "7 cm is 35 km and half a cm is 2.5 km: 37.5 km.",
  ["Divided by 5 instead of multiplying.", "Added 5 to 7.5.", "Slipped the decimal point."])

Q(E, "The monthly salaries of Ravi and Sunil are in the ratio 7:9. Sunil earns ₹6,000 more than Ravi. "
  "What is Ravi's salary?",
  ["₹21,000", "₹27,000", "₹42,000", "₹3,000"], F(6000, 2) * 7,
  ["The difference of the ratio terms is 9 - 7 = 2 parts.", "2 parts = ₹6,000, so 1 part = ₹3,000.", "Ravi has 7 parts."],
  "Difference = 2 parts = ₹6,000, so 1 part = ₹3,000.\nRavi = 7 x 3,000 = ₹21,000.",
  "Ravi = 6000 x 7 / (9 - 7) = ₹21,000.",
  ["This is Sunil's salary (9 parts).", "Multiplied ₹6,000 by 7, taking ₹6,000 as one part.", "Stopped at the value of one part."])

Q(E, "Express 0.75 : 1.25 in its simplest form.",
  ["3:5", "5:3", "3:8", "5:8"], (3, 5),
  ["Remove the decimals first.", "Multiply both terms by 100: 75 : 125.", "Divide both by 25."],
  "0.75 : 1.25 = 75 : 125 = 3 : 5 (dividing by 25).",
  "0.75 = 3/4 and 1.25 = 5/4, so the ratio is 3:5.",
  ["Wrote the terms in the reverse order.", "Compared the first term with the total 0.75 + 1.25 = 2.", "Compared the second term with the total."])

Q(E, "Which is larger, the ratio 3:5 or the ratio 5:8? Pick the larger ratio (or say they are equal).",
  ["5:8", "3:5", "Both are equal", "They cannot be compared"], (5, 8),
  ["Turn each ratio into a fraction.", "Compare 3/5 and 5/8 by cross-multiplying.", "3 x 8 = 24 and 5 x 5 = 25."],
  "3/5 = 0.6 and 5/8 = 0.625.\nSo 5:8 is the larger ratio.",
  "Cross-multiply: 3 x 8 = 24 is less than 5 x 5 = 25, so 5/8 is larger.",
  ["Thought the ratio with the smaller numbers is larger.", "Saw both have a gap of 2 or 3 and assumed they match.", "Thought ratios with different terms can't be compared."])

Q(E, "84 laddoos are shared among three children in the ratio 2:3:7. How many does the child with the largest share get?",
  ["49", "14", "21", "7"], F(84 * 7, 12),
  ["Total parts = 2 + 3 + 7.", "12 parts make 84, so one part is 7 laddoos.", "The largest share is 7 parts."],
  "Parts = 12. One part = 84 / 12 = 7.\nLargest share = 7 x 7 = 49.",
  "84 x 7/12 = 49.",
  ["This is the smallest share.", "This is the middle share.", "Stopped at the value of one part."])

Q(E, "What number must be added to both 5 and 9 so that the results are in the ratio 2:3?",
  ["3", "4", "1", "6"], 3,
  ["Let the number be x: (5 + x) : (9 + x) = 2 : 3.", "Cross-multiply: 3(5 + x) = 2(9 + x).", "15 + 3x = 18 + 2x."],
  "3(5 + x) = 2(9 + x)\n15 + 3x = 18 + 2x\nx = 3. Check: 8 : 12 = 2 : 3.",
  "Try the options: 5 + 3 = 8 and 9 + 3 = 12, and 8:12 = 2:3.",
  ["Took the gap between 9 and 5.", "Made only the first number fit: 5 + 1 = 6 is a multiple of 2.", "Added 6 to make 11:15 and didn't check it."])

Q(E, "What is the duplicate ratio of 3:4?",
  ["9:16", "6:8", "27:64", "16:9"], (9, 16),
  ["The duplicate ratio squares each term.", "3 squared is 9.", "4 squared is 16."],
  "Duplicate ratio of a:b is a squared : b squared = 9 : 16.",
  "Square both terms: 9:16.",
  ["Doubled the terms, which leaves the ratio unchanged.", "Cubed the terms (that is the triplicate ratio).", "Squared correctly but wrote the order backwards."])

Q(E, "A 21-litre can of milk is mixed with water so that milk and water are in the ratio 5:2. How much of the 21 litres is water?",
  ["6 litres", "15 litres", "10.5 litres", "4.2 litres"], 6,
  ["The can holds 5 + 2 = 7 parts.", "One part is 21 / 7 = 3 litres.", "Water is 2 parts."],
  "Parts = 7, one part = 3 litres.\nWater = 2 x 3 = 6 litres.",
  "Water = 21 x 2/7 = 6 litres.",
  ["This is the milk, not the water.", "Split the can in half.", "Divided 21 by 5 instead of by 7 parts."])

Q(E, "At ₹30 a notebook, Priya can buy 20 notebooks with her money. If the price rises to ₹40, how many can she buy with the same money?",
  ["15", "26 2/3", "30", "10"], F(30 * 20, 40),
  ["Her money stays the same.", "She has 30 x 20 = ₹600.", "Divide ₹600 by the new price."],
  "Money = 30 x 20 = ₹600.\nAt ₹40 each: 600 / 40 = 15 notebooks.",
  "Number varies inversely as price: 20 x 30/40 = 15.",
  ["Treated it as direct proportion: 20 x 40/30.", "Added the ₹10 rise to the count.", "Took away 10 from the count."])

Q(E, "5 kg of onions cost ₹175 at the mandi. At the same rate, what do 8 kg cost?",
  ["₹280", "₹178", "₹35", "₹245"], F(175, 5) * 8,
  ["Find the price of 1 kg first.", "175 / 5 = ₹35 a kg.", "Multiply by 8."],
  "1 kg costs 175 / 5 = ₹35.\n8 kg cost 8 x 35 = ₹280.",
  "175 x 8/5 = ₹280.",
  ["Added 3 to ₹175 for the 3 extra kilograms.", "Gave the price of 1 kg.", "Worked out 7 kg instead of 8."])

Q(E, "In a college, the ratio of science students to commerce students is 7:4. There are 210 science students. How many commerce students are there?",
  ["120", "330", "367.5", "30"], F(210 * 4, 7),
  ["Science is 7 parts.", "7 parts = 210, so one part = 30.", "Commerce is 4 parts."],
  "One part = 210 / 7 = 30.\nCommerce = 4 x 30 = 120.",
  "210 x 4/7 = 120.",
  ["Gave the total of both streams.", "Multiplied 210 by 7/4 instead of 4/7.", "Stopped at one part."])

Q(E, "Two numbers are in the ratio 3:8 and add up to 132. What is the smaller number?",
  ["36", "96", "44", "16.5"], F(132 * 3, 11),
  ["The sum is 3 + 8 = 11 parts.", "One part = 132 / 11 = 12.", "The smaller number is 3 parts."],
  "One part = 132 / 11 = 12.\nSmaller = 3 x 12 = 36.",
  "132 x 3/11 = 36.",
  ["This is the larger number.", "Divided 132 by 3.", "Divided 132 by 8."])

Q(E, "Find the compound ratio of 2:3, 4:5 and 5:8.",
  ["1:3", "11:16", "3:1", "5:8"], (2 * 4 * 5, 3 * 5 * 8),
  ["Multiply all the first terms together and all the second terms together.", "First terms: 2 x 4 x 5 = 40.", "Second terms: 3 x 5 x 8 = 120."],
  "Compound ratio = (2 x 4 x 5) : (3 x 5 x 8) = 40 : 120 = 1 : 3.",
  "Cancel the 5s first: (2 x 4) : (3 x 8) = 8 : 24 = 1 : 3.",
  ["Added the terms instead of multiplying them.", "Multiplied correctly but turned the answer upside down.", "Gave only the last ratio."])

Q(E, "Out of ₹1,500 of Diwali gift money, Meena keeps 2/5 and gives the rest to her sister Tara. What is the ratio of Meena's amount to Tara's?",
  ["2:3", "2:5", "3:2", "3:5"], (2, 3),
  ["Tara gets 1 - 2/5 of the money.", "Tara gets 3/5.", "Compare 2/5 with 3/5."],
  "Meena = 2/5 of ₹1,500 = ₹600, Tara = ₹900.\n600 : 900 = 2 : 3.",
  "2/5 against 3/5 is simply 2:3; the ₹1,500 is not needed.",
  ["Compared Meena's share with the whole amount.", "Wrote Tara's share first.", "Compared Tara's share with the whole amount."])

Q(E, "The angles of a triangle are in the ratio 2:3:4. What is the largest angle?",
  ["80°", "20°", "60°", "40°"], 80,
  ["The angles of a triangle add up to 180°.", "2 + 3 + 4 = 9 parts, so one part is 20°.", "The largest angle is 4 parts."],
  "One part = 180 / 9 = 20°.\nLargest angle = 4 x 20 = 80°.",
  "180 x 4/9 = 80°.",
  ["Stopped at one part.", "Gave the middle angle (3 parts).", "Gave the smallest angle (2 parts)."])

Q(E, "If 4 : x = 10 : 25, find x.",
  ["10", "1.6", "19", "62.5"], F(4 * 25, 10),
  ["Cross-multiply.", "10x = 4 x 25.", "x = 100 / 10."],
  "4 x 25 = 10 x x, so x = 100 / 10 = 10.",
  "10:25 = 2:5, and 4 is 2 x 2, so x = 5 x 2 = 10.",
  ["Divided 4 x 10 by 25, pairing the terms wrongly.", "Added the gap 25 - 10 = 15 to 4.", "Multiplied 25 by 10/4."])

Q(E, "In a one-day match, Rohit and Virat scored runs in the ratio 4:3. Virat scored 54. How many did Rohit score?",
  ["72", "40.5", "126", "18"], F(54 * 4, 3),
  ["Virat's runs are 3 parts.", "One part = 54 / 3 = 18 runs.", "Rohit has 4 parts."],
  "One part = 18 runs.\nRohit = 4 x 18 = 72.",
  "54 x 4/3 = 72.",
  ["Multiplied 54 by 3/4 instead of 4/3.", "Gave the runs the two scored together.", "Stopped at one part."])

Q(E, "The length and breadth of a rectangular plot are in the ratio 5:3 and its perimeter is 64 m. What is its length?",
  ["20 m", "40 m", "12 m", "8 m"], F(64, 2) * F(5, 8),
  ["Length + breadth is half the perimeter.", "Length + breadth = 32 m = 8 parts.", "One part = 4 m; length is 5 parts."],
  "Length + breadth = 64 / 2 = 32 m.\n8 parts = 32, one part = 4 m.\nLength = 5 x 4 = 20 m.",
  "Length = (64/2) x 5/8 = 20 m.",
  ["Shared the whole perimeter 64 m in 5:3 without halving it.", "Gave the breadth.", "Divided the whole perimeter 64 by the 8 parts and stopped."])

Q(E, "₹440 is to be divided between Kavya and Neel in the inverse ratio of 4:7. How much does Kavya (the first) get?",
  ["₹280", "₹160", "₹220", "₹40"], F(440 * 7, 11),
  ["The inverse ratio of 4:7 is 7:4.", "Total parts = 11, one part = ₹40.", "Kavya gets 7 parts."],
  "Inverse ratio = 1/4 : 1/7 = 7 : 4.\nOne part = 440 / 11 = ₹40.\nKavya = 7 x 40 = ₹280.",
  "Kavya = 440 x 7/11 = ₹280.",
  ["Used 4:7 directly instead of its inverse.", "Split the money equally.", "Stopped at one part."])

Q(E, "What is the ratio of ₹2.50 to 75 paise?",
  ["10:3", "1:30", "3:10", "1:3"], (250, 75),
  ["Bring both amounts to the same unit.", "₹2.50 = 250 paise.", "Simplify 250 : 75."],
  "₹2.50 = 250 paise.\n250 : 75 = 10 : 3 (dividing by 25).",
  "Both in paise: 250 : 75 = 10 : 3.",
  ["Compared 2.5 rupees with 75 paise without changing units.", "Reversed the order.", "Read ₹2.50 as 25 paise."])

Q(E, "A triangular park has sides in the ratio 3:4:5. The perimeter is 96 cm. How long is the shortest side?",
  ["24 cm", "32 cm", "40 cm", "8 cm"], F(96 * 3, 12),
  ["Total parts = 3 + 4 + 5 = 12.", "One part = 96 / 12 = 8 cm.", "The shortest side is 3 parts."],
  "One part = 8 cm.\nShortest side = 3 x 8 = 24 cm.",
  "96 x 3/12 = 96 / 4 = 24 cm.",
  ["Gave the middle side.", "Gave the longest side.", "Stopped at one part."])

Q(E, "If 3A = 5B, what is A:B?",
  ["5:3", "3:5", "15:1", "1:15"], (5, 3),
  ["Divide both sides by 3B.", "A/B = 5/3.", "Read the ratio from the fraction."],
  "3A = 5B gives A/B = 5/3, so A:B = 5:3.",
  "The coefficient of B goes with A: A:B = 5:3.",
  ["Matched each letter with its own number.", "Multiplied the numbers.", "Multiplied and inverted."])

Q(E, "A bike gives 18 km per litre of petrol. How many litres does it need for a 288 km trip from Pune to Kolhapur?",
  ["16", "270", "306", "18"], F(288, 18),
  ["Distance is proportional to petrol used.", "Each litre covers 18 km.", "Divide 288 by 18."],
  "Litres = 288 / 18 = 16.",
  "18 x 16 = 288, so 16 litres.",
  ["Subtracted 18 from 288.", "Added 18 to 288.", "Gave the mileage instead of the petrol needed."])

Q(E, "In a local train compartment, men and women are in the ratio 7:5, and there are 14 more men than women. How many passengers are there in all?",
  ["84", "49", "35", "98"], 12 * F(14, 2),
  ["The gap 7 - 5 = 2 parts is 14 people.", "One part = 7 people.", "The total is 12 parts."],
  "2 parts = 14, so 1 part = 7.\nTotal = 12 x 7 = 84.",
  "Total = 14 x (7 + 5)/(7 - 5) = 84.",
  ["Gave the number of men.", "Gave the number of women.", "Multiplied 14 by 7, taking 14 as one part."])

Q(E, "Two numbers are in the ratio 5:7 and their product is 2240. What is the larger number?",
  ["56", "40", "64", "320"], 7 * isqrt(2240 // 35),
  ["Let them be 5x and 7x.", "35 x squared = 2240, so x squared = 64.", "x = 8; the larger is 7x."],
  "5x x 7x = 35x squared = 2240, so x squared = 64 and x = 8.\nLarger = 7 x 8 = 56.",
  "2240 / 35 = 64 = 8 squared, so the numbers are 40 and 56.",
  ["Gave the smaller number.", "Stopped at x squared.", "Divided 2240 by 7 instead of solving for x."])

Q(E, "In a hostel, 40% of the students are boys and the rest are girls. What is the ratio of boys to girls?",
  ["2:3", "2:5", "3:2", "3:5"], (40, 60),
  ["Girls are 100% - 40%.", "Girls are 60%.", "Simplify 40 : 60."],
  "Boys 40%, girls 60%.\n40 : 60 = 2 : 3.",
  "40:60 cancels to 2:3.",
  ["Compared boys with all students (40 : 100).", "Put girls first.", "Compared girls with all students."])

Q(E, "A sum is shared between Asha and Yusuf in the ratio 4:9. Yusuf gets ₹350 more than Asha. What is the total sum?",
  ["₹910", "₹630", "₹280", "₹4,550"], F(350, 5) * 13,
  ["The gap 9 - 4 = 5 parts is ₹350.", "One part = ₹70.", "The total is 13 parts."],
  "5 parts = ₹350, so 1 part = ₹70.\nTotal = 13 x 70 = ₹910.",
  "350 x 13/5 = ₹910.",
  ["Gave Yusuf's share only.", "Gave Asha's share only.", "Took ₹350 as one part."])

Q(E, "Two cyclists ride the same 30 km route at speeds in the ratio 3:4. What is the ratio of the times they take?",
  ["4:3", "3:4", "9:16", "1:1"], (4, 3),
  ["For a fixed distance, time = distance / speed.", "Time is inversely proportional to speed.", "Invert 3:4."],
  "Time = 30 / speed, so times are 1/3 : 1/4 = 4 : 3.",
  "Same distance: times are the speed ratio turned around, 4:3.",
  ["Kept the speed ratio as the time ratio.", "Squared the speed ratio.", "Thought the same distance means the same time."])

Q(E, "A lab bottle holds 40 litres of an acid solution with acid and water in the ratio 3:5. How many litres of acid does it hold?",
  ["15", "25", "24", "8"], F(40 * 3, 8),
  ["The solution has 3 + 5 = 8 parts.", "One part = 5 litres.", "Acid is 3 parts."],
  "One part = 40 / 8 = 5 litres.\nAcid = 3 x 5 = 15 litres.",
  "40 x 3/8 = 15 litres.",
  ["Gave the water instead of the acid.", "Took 3/5 of 40, dividing by the water term.", "Divided 40 by 5 and stopped."])

Q(E, "A movie runs for 1 hour 15 minutes and the ad break before it for 45 minutes. What is the ratio of the movie's length to the ad break?",
  ["5:3", "1:3", "3:5", "23:9"], (75, 45),
  ["Turn both into minutes.", "1 hour 15 minutes = 75 minutes.", "Simplify 75 : 45."],
  "75 : 45 = 5 : 3 (dividing by 15).",
  "In quarter-hours: 5 quarters against 3 quarters.",
  ["Dropped the hour and compared 15 with 45.", "Reversed the order.", "Read 1 hour 15 minutes as 115 minutes."])

Q(E, "Which ratio is equal to 6:15?",
  ["10:25", "8:18", "12:25", "4:12"], (2, 5),
  ["Simplify 6:15 first.", "6:15 = 2:5.", "Find the option that also simplifies to 2:5."],
  "6:15 = 2:5, and 10:25 = 2:5 too.",
  "Cross-multiply: 6 x 25 = 150 = 15 x 10.",
  ["Added 2 and 3 to the terms; adding does not keep a ratio.", "Doubled only the first term.", "Subtracted 2 and 3 from the terms."])

Q(E, "Rice for a canteen costs ₹48 for 1.2 kg at a ration shop. How much rice can be bought for ₹200 at the same rate?",
  ["5 kg", "4 kg", "6 kg", "240 kg"], F(200) / (F(48) / F(12, 10)),
  ["Find the price of 1 kg.", "48 / 1.2 = ₹40 a kg.", "Divide ₹200 by ₹40."],
  "Price per kg = 48 / 1.2 = ₹40.\nRice for ₹200 = 200 / 40 = 5 kg.",
  "₹48 buys 1.2 kg, so ₹200 buys 1.2 x 200/48 = 5 kg.",
  ["Divided ₹200 by ₹48 (the price of 1.2 kg, not 1 kg) and rounded down.", "Found 5 kg and then multiplied by 1.2 once more.", "Multiplied ₹200 by 1.2 without using the price at all."])

Q(E, "A father divides 54 acres of land between his son and daughter so that the daughter gets 1/2 of what the son gets. How many acres does the daughter get?",
  ["18", "27", "36", "9"], F(54, 3),
  ["Son : daughter = 2 : 1.", "Total parts = 3.", "The daughter gets 1 part."],
  "Son : daughter = 2 : 1, total 3 parts.\nDaughter = 54 / 3 = 18 acres.",
  "Daughter = 54 x 1/3 = 18 acres.",
  ["Gave her half of the whole land.", "Gave the son's share.", "Took half of 18 once more."])

# ---------------------------------------------------------------------------------------------------------- medium

Q(M, "A cash box has only ₹10 and ₹20 notes, in the ratio 3:2 by number. The total value is ₹1,050. How many ₹20 notes are there?",
  ["30", "45", "21", "42"], 2 * F(1050, 3 * 10 + 2 * 20),
  ["Let there be 3x notes of ₹10 and 2x notes of ₹20.", "Value = 30x + 40x = 70x.", "70x = 1050."],
  "Value = 10(3x) + 20(2x) = 70x = 1050, so x = 15.\n₹20 notes = 2 x 15 = 30.",
  "One set of 3 tens and 2 twenties is worth ₹70; 1050 / 70 = 15 sets, each with 2 twenties.",
  ["Gave the number of ₹10 notes.", "Split the ₹1,050 in 3:2 and divided ₹420 by 20, treating the ratio as a value ratio.", "Divided 1050 by 25, the average note value."])

Q(M, "A temple's donation box holds ₹1, ₹2 and ₹5 coins in the ratio 5:3:2 by number, worth ₹84 in all. How many ₹5 coins are there?",
  ["8", "20", "12", "40"], 2 * F(84, 5 + 6 + 10),
  ["One set has 5 one-rupee, 3 two-rupee and 2 five-rupee coins.", "One set is worth 5 + 6 + 10 = ₹21.", "₹84 is 4 sets."],
  "Value of one set = 5(1) + 3(2) + 2(5) = ₹21.\nSets = 84 / 21 = 4.\n₹5 coins = 2 x 4 = 8.",
  "84 / 21 = 4 sets, so 8 five-rupee coins.",
  ["Gave the number of ₹1 coins.", "Gave the number of ₹2 coins.", "Gave the value of the ₹5 coins, ₹40, not their number."])

Q(M, "Two numbers are in the ratio 3:5. When 10 is added to each, the ratio becomes 5:7. What is the smaller number?",
  ["15", "25", "5", "10"], 15,
  ["Let the numbers be 3x and 5x.", "(3x + 10) / (5x + 10) = 5/7.", "21x + 70 = 25x + 50."],
  "7(3x + 10) = 5(5x + 10)\n21x + 70 = 25x + 50, so 4x = 20 and x = 5.\nSmaller = 3 x 5 = 15.",
  "Check: 15 and 25 become 25 and 35, which is 5:7.",
  ["Gave the larger number.", "Stopped at x.", "Thought the answer was the number added."])

Q(M, "The incomes of Arvind and Bharat are in the ratio 5:4 and their spending in the ratio 3:2. Each saves ₹1,600 a month. What is Arvind's income?",
  ["₹4,000", "₹3,200", "₹2,400", "₹1,600"], 4000,
  ["Incomes 5x and 4x, spending 3y and 2y.", "5x - 3y = 1600 and 4x - 2y = 1600.", "From the second, y = 2x - 800; put it in the first."],
  "5x - 3y = 1600 and 4x - 2y = 1600.\nFrom the second, y = 2x - 800.\n5x - 6x + 2400 = 1600, so x = 800.\nArvind = 5 x 800 = ₹4,000.",
  "Test ₹4,000: Bharat earns ₹3,200; spending ₹2,400 and ₹1,600 is 3:2 and both save ₹1,600.",
  ["Gave Bharat's income.", "Gave Arvind's spending.", "Gave the savings."])

Q(M, "Anu invests ₹40,000 in a tiffin business for 12 months. Bilal invests ₹60,000 but only for the last 6 months. The year's profit is ₹21,000. What is Bilal's share?",
  ["₹9,000", "₹12,600", "₹12,000", "₹10,500"], F(21000 * 60000 * 6, 40000 * 12 + 60000 * 6),
  ["Profit is shared in the ratio of capital x time.", "Anu: 40,000 x 12; Bilal: 60,000 x 6.", "4,80,000 : 3,60,000 = 4 : 3."],
  "Anu : Bilal = 4,80,000 : 3,60,000 = 4 : 3.\nBilal = 21,000 x 3/7 = ₹9,000.",
  "Monthly units: 40 x 12 = 480, 60 x 6 = 360; 4:3, Bilal gets 3/7.",
  ["Ignored the time and shared 2:3 by capital.", "Gave Anu's share.", "Split the profit equally."])

Q(M, "Padma starts a shop with ₹30,000. Four months later Qadir joins with ₹45,000. At the end of the year the profit is ₹33,000. What is Qadir's share?",
  ["₹16,500", "₹19,800", "₹13,200", "₹11,000"], F(33000 * 45000 * 8, 30000 * 12 + 45000 * 8),
  ["Qadir's money works for 12 - 4 = 8 months.", "Padma: 30,000 x 12; Qadir: 45,000 x 8.", "Both are 3,60,000."],
  "Padma = 30,000 x 12 = 3,60,000.\nQadir = 45,000 x 8 = 3,60,000.\nRatio 1 : 1, so Qadir gets ₹16,500.",
  "Equal capital-months, so the profit is split in half.",
  ["Ignored the time and shared 2:3 by capital.", "Gave him 2 parts out of 5, mixing up who gets the larger share.", "Counted Qadir's money for only 4 months."])

Q(M, "A dairy has 60 litres of milk and water in the ratio 7:3. How much water must be added to make the ratio 3:2?",
  ["10 litres", "28 litres", "6 litres", "14 litres"], 10,
  ["Milk = 42 litres and water = 18 litres now.", "Milk stays 42 litres.", "Milk : water = 3 : 2 needs 28 litres of water."],
  "Milk = 60 x 7/10 = 42, water = 18.\nFor 3:2, water = 42 x 2/3 = 28.\nAdd 28 - 18 = 10 litres.",
  "42 litres of milk is 3 parts of 14, so water must be 28; add 10.",
  ["Gave the water needed in the end, not the water to add.", "Kept the total at 60 litres (36 milk, 24 water), as if water could replace milk.", "Added one part of 14 litres (42 / 3) instead of raising water to two parts."])

Q(M, "A 50-litre drum holds a sanitiser mix of alcohol and water in the ratio 3:2. 10 litres of the mix are drawn off and replaced with water. What is the new ratio of alcohol to water?",
  ["12:13", "3:2", "2:3", "1:1"], (24, 26),
  ["The 10 litres drawn off are in the same ratio 3:2.", "They hold 6 litres of alcohol and 4 of water.", "Alcohol = 30 - 6, water = 20 - 4 + 10."],
  "At first: alcohol 30, water 20.\nDrawn off: 6 alcohol, 4 water.\nAfter adding water: alcohol 24, water 26.\nRatio 24 : 26 = 12 : 13.",
  "Alcohol falls by a fifth to 24; the rest of the 50 litres, 26, is water.",
  ["Forgot that water was added back; the ratio of what is left is still 3:2.", "Took all 10 litres out of the alcohol and then added 10 of water.", "Took all 10 litres out of the alcohol and did not add water."])

Q(M, "A grocer mixes rice costing ₹40 a kg with rice costing ₹55 a kg so that the mix is worth ₹45 a kg. In what ratio must he mix the cheaper and dearer rice?",
  ["2:1", "1:2", "8:11", "9:11"], (55 - 45, 45 - 40),
  ["Use alligation: the gaps from the mean price.", "Cheaper: 55 - 45 = 10. Dearer: 45 - 40 = 5.", "10 : 5."],
  "Cheaper : dearer = (55 - 45) : (45 - 40) = 10 : 5 = 2 : 1.",
  "The mean ₹45 is closer to ₹40, so more of the cheaper rice: 2:1.",
  ["Put the gaps the wrong way round.", "Took the ratio of the two prices.", "Took the ratio of the mean price to the dearer price."])

Q(M, "Alloy A has gold and copper in the ratio 2:3; alloy B has them in the ratio 3:7. A jeweller melts equal weights of A and B together. What is the ratio of gold to copper in the new alloy?",
  ["7:13", "1:2", "13:7", "3:7"], (F(2, 5) + F(3, 10), F(3, 5) + F(7, 10)),
  ["Take 1 kg of each alloy.", "Gold: 2/5 kg from A and 3/10 kg from B.", "Copper: 3/5 + 7/10."],
  "Gold = 2/5 + 3/10 = 7/10 kg.\nCopper = 3/5 + 7/10 = 13/10 kg.\nRatio 7 : 13.",
  "Take 10 kg of each: gold 4 + 3 = 7, copper 6 + 7 = 13.",
  ["Added the ratio terms 2 + 3 and 3 + 7 directly, ignoring that the parts differ in size.", "Wrote copper first.", "Gave the ratio of alloy B only."])

Q(M, "₹3,400 is shared among Amit, Babu and Chetan so that Amit gets 2/3 of what Babu gets and Babu gets 1/4 of what Chetan gets. What is Chetan's share?",
  ["₹2,400", "₹600", "₹400", "₹2,720"], F(3400 * 12, 2 + 3 + 12),
  ["Write A:B = 2:3 and B:C = 1:4.", "Make B the same: B:C = 3:12.", "A:B:C = 2:3:12."],
  "A:B = 2:3, B:C = 1:4 = 3:12.\nA:B:C = 2:3:12, total 17 parts of ₹200.\nChetan = 12 x 200 = ₹2,400.",
  "Chetan's share = 3400 x 12/17 = ₹2,400.",
  ["Gave Babu's share.", "Gave Amit's share.", "Used only B:C = 1:4 and gave Chetan 4/5 of all the money."])

Q(M, "If (a + b) : (a - b) = 7 : 3, what is a : b?",
  ["5:2", "7:3", "2:5", "4:3"], (5, 2),
  ["Let a + b = 7k and a - b = 3k.", "Add them: 2a = 10k.", "Subtract: 2b = 4k."],
  "a + b = 7k, a - b = 3k.\na = 5k, b = 2k, so a : b = 5 : 2.",
  "Componendo-dividendo: a/b = (7 + 3)/(7 - 3) = 10/4 = 5/2.",
  ["Took the given ratio as a : b.", "Inverted the answer.", "Took (7 - 3) : 3."])

Q(M, "Seats in a college for Maths, Physics and Biology are in the ratio 5:7:8. The college increases them by 40%, 50% and 75% respectively. What is the new ratio?",
  ["2:3:4", "5:7:8", "45:57:83", "4:3:2"], (5 * F(14, 10), 7 * F(15, 10), 8 * F(175, 100)),
  ["Multiply each term by its growth factor.", "5 x 1.4, 7 x 1.5, 8 x 1.75.", "7 : 10.5 : 14."],
  "New seats: 5 x 1.4 = 7, 7 x 1.5 = 10.5, 8 x 1.75 = 14.\n7 : 10.5 : 14 = 14 : 21 : 28 = 2 : 3 : 4.",
  "Times 2: 14 : 21 : 28, then divide by 7.",
  ["Assumed the ratio does not change.", "Added the percentages to the ratio terms.", "Wrote the answer in reverse."])

Q(M, "In a school, boys and girls are in the ratio 3:2. 20% of the boys and 25% of the girls hold scholarships. What percentage of the students do not hold a scholarship?",
  ["78%", "22%", "77.5%", "55%"], 100 - (F(3, 5) * 20 + F(2, 5) * 25),
  ["Take 100 students: 60 boys and 40 girls.", "Holders: 12 boys and 10 girls.", "Non-holders = 100 - 22."],
  "Of 100 students, 60 boys and 40 girls.\nScholarships: 12 + 10 = 22.\nWithout: 78%.",
  "Weighted share: 0.6 x 20 + 0.4 x 25 = 22%; the rest is 78%.",
  ["Gave the share that does hold scholarships.", "Averaged 20% and 25% without weighting by numbers.", "Added 20% and 25% and took the total from 100%."])

Q(M, "Three cousins share ₹1,110 so that 4 times Ira's share = 5 times Jai's share = 6 times Kiran's share. What is Ira's share?",
  ["₹450", "₹300", "₹360", "₹296"], F(1110 * 15, 37),
  ["If 4I = 5J = 6K = k, then I = k/4, J = k/5, K = k/6.", "I : J : K = 1/4 : 1/5 : 1/6.", "Multiply by 60: 15 : 12 : 10."],
  "I : J : K = 1/4 : 1/5 : 1/6 = 15 : 12 : 10, total 37 parts.\nOne part = 1110 / 37 = ₹30.\nIra = 15 x 30 = ₹450.",
  "Shares go inversely as the multipliers: 15:12:10.",
  ["Gave Kiran's share.", "Gave Jai's share.", "Shared in the ratio 4:5:6 instead of its inverse."])

Q(M, "x varies inversely as y. When x = 12, y = 15. What is x when y = 20?",
  ["9", "16", "7", "25"], F(12 * 15, 20),
  ["Inverse variation: x times y stays fixed.", "x y = 12 x 15 = 180.", "x = 180 / 20."],
  "x y = 180, so x = 180 / 20 = 9.",
  "y goes up by 4/3, so x goes down by 3/4: 12 x 3/4 = 9.",
  ["Treated it as direct variation.", "Took the change in y (5) away from x.", "Added the change in y (5) to the new y instead of working out x."])

Q(M, "If A : B = 3 : 4, what is (5A + 2B) : (3A + B)?",
  ["23:13", "13:23", "5:3", "2:1"], (5 * 3 + 2 * 4, 3 * 3 + 4),
  ["Put A = 3 and B = 4.", "5A + 2B = 15 + 8.", "3A + B = 9 + 4."],
  "With A = 3, B = 4: (15 + 8) : (9 + 4) = 23 : 13.",
  "Any multiple works; A = 3, B = 4 is quickest.",
  ["Inverted the answer.", "Compared only the A parts, 5A : 3A.", "Compared only the B parts, 2B : B."])

Q(M, "On an express train, first-class and second-class fares are in the ratio 3:1, and the numbers of first-class and second-class passengers are in the ratio 1:50. The train collects ₹1,325 in all. How much comes from first class?",
  ["₹75", "₹1,250", "₹25", "₹993.75"], F(1325 * 3, 53),
  ["Money = fare x passengers.", "First class: 3 x 1 = 3; second class: 1 x 50 = 50.", "Share ₹1,325 in 3 : 50."],
  "Collection ratio = (3 x 1) : (1 x 50) = 3 : 50.\nFirst class = 1325 x 3/53 = ₹75.",
  "53 parts of ₹25; first class has 3 parts.",
  ["Gave the second-class collection.", "Stopped at one part.", "Shared the money by the fares alone (3:1), ignoring how many travel in each class."])

Q(M, "Arjun's and Kiran's salaries are in the ratio 4:5. Arjun gets a 25% raise and Kiran a 20% raise. What is the new ratio of their salaries?",
  ["5:6", "4:5", "29:25", "6:5"], (4 * F(125, 100), 5 * F(120, 100)),
  ["Raise each term by its own percentage.", "4 x 1.25 = 5.", "5 x 1.2 = 6."],
  "New salaries: 4 x 1.25 = 5 and 5 x 1.2 = 6.\nRatio 5 : 6.",
  "Take salaries ₹400 and ₹500: they become ₹500 and ₹600.",
  ["Assumed raises leave the ratio as it was.", "Added the percentages to the terms: 4 + 25 and 5 + 20.", "Wrote Kiran's salary first."])

Q(M, "If a/3 = b/4 = c/7, what is (a + b + c) / c?",
  ["2", "1/2", "1", "14/3"], 2,
  ["Let each fraction equal k.", "a = 3k, b = 4k, c = 7k.", "a + b + c = 14k."],
  "a + b + c = 14k and c = 7k, so the value is 2.",
  "3 + 4 + 7 = 14, and 14 / 7 = 2.",
  ["Turned the fraction upside down.", "Worked out (a + b) / c.", "Divided by a instead of c."])

Q(M, "What number must be subtracted from each of 15, 28, 20 and 38 so that the four results are in proportion?",
  ["2", "3", "1", "4"], 2,
  ["(15 - x) : (28 - x) = (20 - x) : (38 - x).", "Extremes product = means product.", "(15 - x)(38 - x) = (28 - x)(20 - x)."],
  "570 - 53x + x squared = 560 - 48x + x squared\n10 = 5x, so x = 2.\nCheck: 13 : 26 = 18 : 36 = 1 : 2.",
  "Try the options: subtracting 2 gives 13, 26, 18, 36, and 13:26 = 18:36.",
  ["Gave 3; 12 : 25 and 17 : 35 are not equal.", "Gave 1; 14 : 27 and 19 : 37 are not equal.", "Gave 4; 11 : 24 and 16 : 34 are not equal."])

Q(M, "Find the third proportional to 0.36 and 0.48.",
  ["0.64", "0.27", "0.60", "0.1728"], F(48, 100) ** 2 / F(36, 100),
  ["0.36 : 0.48 = 0.48 : x.", "x = 0.48 squared / 0.36.", "0.2304 / 0.36."],
  "x = 0.48 x 0.48 / 0.36 = 0.2304 / 0.36 = 0.64.",
  "0.36 : 0.48 = 3 : 4, so x = 0.48 x 4/3 = 0.64.",
  ["Squared the first term and divided by the second.", "Added the gap 0.12 again.", "Multiplied the two numbers."])

Q(M, "Two numbers are in the ratio 4:5. If 5 is taken from each, the ratio becomes 3:4. What is the sum of the original numbers?",
  ["45", "35", "9", "20"], 45,
  ["Let the numbers be 4x and 5x.", "(4x - 5) / (5x - 5) = 3/4.", "16x - 20 = 15x - 15."],
  "4(4x - 5) = 3(5x - 5) gives x = 5.\nNumbers 20 and 25, sum 45.",
  "Check: 20 - 5 = 15 and 25 - 5 = 20; 15:20 = 3:4.",
  ["Gave the sum after taking 5 from each.", "Added the ratio terms.", "Gave the smaller number only."])

Q(M, "A jug holds milk and water in the ratio 4:1. What fraction of the mix must be poured out and replaced with water so that milk and water become equal?",
  ["3/8", "1/2", "3/5", "1/4"], F(3, 8),
  ["Milk is 4/5 of the jug now.", "After replacing a fraction f, milk is (1 - f) x 4/5.", "Set (1 - f) x 4/5 = 1/2."],
  "(1 - f) x 4/5 = 1/2\n1 - f = 5/8, so f = 3/8.",
  "Milk must fall from 4/5 to 1/2, by a factor of 5/8, so 3/8 must go.",
  ["Thought half must go to make it half milk.", "Took the gap 4/5 - 1/5 as the part to pour out.", "Poured out 1/4, thinking a quarter of the milk must go."])

Q(M, "The perimeters of two square rangolis are in the ratio 3:5. What is the ratio of their areas?",
  ["9:25", "3:5", "25:9", "27:125"], (9, 25),
  ["Perimeter is 4 times the side, so sides are 3:5 too.", "Area is side squared.", "Square both terms."],
  "Sides are 3 : 5, areas are 9 : 25.",
  "Areas go as the square of any length: 3 squared : 5 squared.",
  ["Kept the perimeter ratio.", "Inverted the squares.", "Cubed instead of squared."])

Q(M, "Rekha starts a business with ₹50,000. After 6 months she takes out ₹20,000. Salim invests ₹40,000 for the whole year. Out of a year's profit of ₹16,800, what is Rekha's share?",
  ["₹8,400", "₹9,333.33", "₹7,200", "₹6,461.54"], F(16800 * (50000 * 6 + 30000 * 6), 50000 * 6 + 30000 * 6 + 40000 * 12),
  ["Rekha: ₹50,000 for 6 months, then ₹30,000 for 6 months.", "Rekha = 3,00,000 + 1,80,000 = 4,80,000.", "Salim = 40,000 x 12 = 4,80,000."],
  "Rekha = 50,000 x 6 + 30,000 x 6 = 4,80,000.\nSalim = 40,000 x 12 = 4,80,000.\nRatio 1:1, Rekha gets ₹8,400.",
  "Rekha's average capital is ₹40,000, the same as Salim's.",
  ["Ignored the withdrawal and shared 5:4.", "Took Rekha's capital as ₹30,000 for the whole year.", "Counted only Rekha's first 6 months."])

Q(M, "Two numbers are in the ratio 2:3. If 9 is added to each, they become 3:4. Find the larger number.",
  ["27", "18", "36", "9"], 27,
  ["Let them be 2x and 3x.", "(2x + 9) / (3x + 9) = 3/4.", "8x + 36 = 9x + 27."],
  "4(2x + 9) = 3(3x + 9) gives x = 9.\nNumbers 18 and 27; the larger is 27.",
  "Check: 27 and 36 are in the ratio 3:4.",
  ["Gave the smaller number.", "Gave the larger number after adding 9.", "Stopped at x."])

Q(M, "A shopkeeper's fruit stall has apples, bananas and oranges in the ratio 3:7:5. There are 24 more bananas than oranges. How many fruits are there?",
  ["180", "84", "60", "120"], F(24, 2) * 15,
  ["Bananas minus oranges = 7 - 5 = 2 parts.", "2 parts = 24, so one part is 12.", "Total parts = 15."],
  "One part = 12.\nTotal = 15 x 12 = 180.",
  "24 x 15 / 2 = 180.",
  ["Gave the number of bananas.", "Gave the number of oranges.", "Divided 24 by 3 (the apple term) to get one part."])

Q(M, "The ratio of the present prices of a 1 kg pack of dal and a 1 kg pack of sugar is 5:2. Dal costs ₹90 more than sugar. If both prices rise by ₹10, what is the new ratio?",
  ["16:7", "5:2", "15:12", "7:16"], (150 + 10, 60 + 10),
  ["3 parts = ₹90, so one part = ₹30.", "Dal ₹150, sugar ₹60.", "Add ₹10 to each."],
  "Dal = 5 x 30 = ₹150, sugar = ₹60.\nNew prices ₹160 and ₹70: 16 : 7.",
  "Find the prices, then add; adding the same amount changes the ratio.",
  ["Assumed adding the same amount to both keeps the ratio.", "Added 10 to the ratio terms 5 and 2 instead of to the prices.", "Wrote sugar first."])

Q(M, "In a bag of mixed sweets, the ratio of kaju katli to barfi is 5:4. After 15 kaju katlis are eaten, the ratio becomes 1:2. How many barfis are there?",
  ["20", "25", "10", "15"], 20,
  ["Let there be 5x kaju katlis and 4x barfis.", "(5x - 15) / 4x = 1/2.", "10x - 30 = 4x."],
  "2(5x - 15) = 4x gives 6x = 30, so x = 5.\nBarfis = 4 x 5 = 20. (Kaju 25; 25 - 15 = 10 and 10 : 20 = 1 : 2.)",
  "Barfis do not change, so try x = 5: 25 - 15 = 10 is half of 20.",
  ["Gave the kaju katlis at the start.", "Gave the kaju katlis left after eating.", "Gave the number eaten."])

Q(M, "A runner's stride and a walker's stride are in the ratio 5:3, and in the time the runner takes 4 strides the walker takes 5. What is the ratio of their speeds?",
  ["4:3", "5:3", "20:3", "3:4"], (5 * 4, 3 * 5),
  ["Speed = stride length x strides per unit time.", "Runner: 5 x 4. Walker: 3 x 5.", "20 : 15."],
  "Runner: 5 x 4 = 20 units; walker: 3 x 5 = 15 units in the same time.\nSpeeds 20 : 15 = 4 : 3.",
  "(5/3) x (4/5) = 4/3.",
  ["Used only the stride lengths.", "Multiplied 5 by 4 and forgot the walker's 5 strides.", "Inverted the answer."])

Q(M, "The ratio of the number of boys to girls in a school is 7:5. If 40 more girls join, the ratio becomes 7:6. How many boys are there?",
  ["280", "200", "240", "320"], 280,
  ["Boys 7x, girls 5x.", "7x : (5x + 40) = 7 : 6.", "42x = 35x + 280."],
  "6 x 7x = 7(5x + 40)\n42x = 35x + 280, so x = 40.\nBoys = 7 x 40 = 280.",
  "Boys stay 7 parts, so girls go from 5 to 6 of the same parts: 1 part = 40, boys = 280.",
  ["Gave the original number of girls.", "Gave the girls after 40 joined.", "Took one part as 40 but multiplied by 8 instead of 7."])

Q(M, "₹5,200 is divided among three workers in the ratio 1/2 : 1/3 : 1/4. What does the second worker get?",
  ["₹1,600", "₹1,733.33", "₹2,400", "₹1,200"], F(5200 * 4, 13),
  ["Clear fractions: multiply by 12.", "1/2 : 1/3 : 1/4 = 6 : 4 : 3.", "Second share = 4 parts out of 13."],
  "Ratio = 6 : 4 : 3, total 13 parts of ₹400.\nSecond = 4 x 400 = ₹1,600.",
  "Multiply by the LCM 12 to get whole numbers.",
  ["Shared in 2:3:4, the denominators, instead of 6:4:3.", "Gave the first worker's share.", "Gave the third worker's share."])

Q(M, "A 30-litre mixture has spirit and water in the ratio 7:3. How much spirit must be added to make the ratio 9:1?",
  ["60 litres", "81 litres", "6 litres", "63 litres"], 60,
  ["Spirit 21 litres, water 9 litres now.", "Water stays 9 litres.", "For 9:1, spirit must be 81 litres."],
  "Water = 9 litres stays fixed.\nSpirit needed = 9 x 9 = 81 litres.\nAdd 81 - 21 = 60 litres.",
  "Water is 9 litres = 1 part, so spirit must be 81; 81 - 21 = 60.",
  ["Gave the spirit needed in the end, not the spirit to add.", "Kept the total at 30 litres (27 spirit), as if spirit could replace water.", "Multiplied the spirit term 7 by 9 instead of using the water."])

Q(M, "The cost of a two-wheeler and a laptop are in the ratio 9:4. The two-wheeler costs ₹45,000 more than the laptop. What is the cost of the laptop?",
  ["₹36,000", "₹81,000", "₹9,000", "₹20,000"], F(45000, 5) * 4,
  ["The gap is 9 - 4 = 5 parts.", "One part = ₹9,000.", "The laptop is 4 parts."],
  "5 parts = ₹45,000, one part = ₹9,000.\nLaptop = 4 x 9,000 = ₹36,000.",
  "45,000 x 4/5 = ₹36,000.",
  ["Gave the two-wheeler's cost.", "Stopped at one part.", "Took the ₹45,000 gap as 9 parts and multiplied by 4/9."])

Q(M, "Three friends rent a shared cab: Lata rides 12 km, Manoj 18 km and Nisha 30 km, all from the same start. They agree to split the ₹600 fare in the ratio of distance ridden. How much does Manoj pay?",
  ["₹180", "₹200", "₹120", "₹300"], F(600 * 18, 60),
  ["Distances 12 : 18 : 30 = 2 : 3 : 5.", "Total parts = 10, one part = ₹60.", "Manoj has 3 parts."],
  "12 : 18 : 30 = 2 : 3 : 5.\nManoj = 600 x 3/10 = ₹180.",
  "₹600 over 60 km is ₹10 a km; Manoj rode 18 km.",
  ["Split the fare equally.", "Gave Lata's share.", "Gave Nisha's share."])

Q(M, "The ratio of A to B is 2:5 and of B to C is 3:4. If C is 40, what is A?",
  ["12", "16", "30", "20"], F(40 * 3, 4) * F(2, 5),
  ["Find B from B : C = 3 : 4.", "B = 40 x 3/4 = 30.", "A = 30 x 2/5."],
  "B = 30, A = 30 x 2/5 = 12.",
  "A : C = (2 x 3) : (5 x 4) = 6 : 20, so A = 40 x 6/20 = 12.",
  ["Took A : C as 2 : 5 straight away.", "Gave B.", "Took A : C as 2 : 4."])

Q(M, "A cricket academy has batters, bowlers and all-rounders in the ratio 6:5:3. Two more all-rounders join, and now the all-rounders are two-thirds as many as the bowlers. How many batters are there?",
  ["36", "30", "18", "20"], 36,
  ["Batters 6x, bowlers 5x, all-rounders 3x.", "3x + 2 = (2/3) x 5x.", "9x + 6 = 10x."],
  "3x + 2 = 10x/3 gives 9x + 6 = 10x, so x = 6.\nBatters = 6 x 6 = 36. (Check: bowlers 30, all-rounders 18 + 2 = 20 = 2/3 of 30.)",
  "Try the options: 36 batters means x = 6, bowlers 30, all-rounders 20 after joining.",
  ["Gave the number of bowlers.", "Gave the number of all-rounders before the two joined.", "Gave the number of all-rounders after the two joined."])

Q(M, "The weight of 1 litre of ghee is 0.9 kg and of 1 litre of oil is 0.8 kg. A cook mixes them in the ratio 3:2 by volume to make 4 litres. What does the mix weigh?",
  ["3.44 kg", "3.4 kg", "3.6 kg", "3.2 kg"], F(4) * (F(3, 5) * F(9, 10) + F(2, 5) * F(8, 10)),
  ["Ghee is 3/5 of 4 litres = 2.4 litres.", "Oil = 1.6 litres.", "Weight = 2.4 x 0.9 + 1.6 x 0.8."],
  "Ghee 2.4 litres weighs 2.16 kg; oil 1.6 litres weighs 1.28 kg.\nTotal = 3.44 kg.",
  "Average weight per litre = 0.6 x 0.9 + 0.4 x 0.8 = 0.86 kg; times 4 = 3.44 kg.",
  ["Averaged 0.9 and 0.8 without weighting: 0.85 x 4.", "Took it all as ghee.", "Took it all as oil."])

Q(M, "Sneha's monthly pocket money is to Ritu's as 5:7. Sneha saves 1/5 of hers and Ritu saves 2/7 of hers, and together they save ₹300. What is Ritu's pocket money?",
  ["₹700", "₹500", "₹200", "₹1,200"], 7 * F(300, 1 + 2),
  ["Sneha 5x, Ritu 7x.", "Savings: x + 2x = 3x.", "3x = 300."],
  "Sneha saves 5x/5 = x, Ritu saves 2x.\n3x = 300, x = 100.\nRitu = 7 x 100 = ₹700.",
  "Savings come to 1 part + 2 parts = ₹300; Ritu has 7 parts.",
  ["Gave Sneha's pocket money.", "Gave Ritu's savings.", "Gave their total pocket money."])

# ---------------------------------------------------------------------------------------------------------- hard

Q(H, "The price of a diamond varies as the square of its weight. A diamond worth ₹16,000 drops and breaks into two pieces whose weights are in the ratio 3:7. What is the loss in value?",
  ["₹6,720", "₹4,800", "₹9,280", "₹0"], 16000 - 16000 * F(9 + 49, 100),
  ["Take the weight as 10 units: worth 100 value units, ₹160 each.", "Pieces of 3 and 7 units are worth 9 and 49 value units.", "Loss = 100 - 58 = 42 value units."],
  "Value is proportional to weight squared.\nWhole: 10 squared = 100 units = ₹16,000, so 1 unit = ₹160.\nPieces: 9 + 49 = 58 units = ₹9,280.\nLoss = 16,000 - 9,280 = ₹6,720.",
  "Loss fraction = 1 - (0.09 + 0.49) = 0.42; 0.42 x 16,000 = ₹6,720.",
  ["Took the loss as the smaller piece's share of the price, 3/10 of ₹16,000.", "Gave the value of the pieces, not the loss.", "Treated value as proportional to weight, so no loss."])

Q(H, "Asha, Bhanu and Charu start a print shop with ₹30,000, ₹40,000 and ₹50,000. After 4 months Asha doubles her money in the business, and after 8 months Bhanu takes out half of his. The year's profit is ₹24,000. What is Bhanu's share?",
  ["₹6,000", "₹8,000", "₹9,000", "₹4,800"], F(24000 * (40 * 8 + 20 * 4), (30 * 4 + 60 * 8) + (40 * 8 + 20 * 4) + 50 * 12),
  ["Work out capital x months for each, in thousands.", "Asha: 30 x 4 + 60 x 8 = 600. Bhanu: 40 x 8 + 20 x 4 = 400.", "Charu: 50 x 12 = 600. Share in 600 : 400 : 600."],
  "Asha = 30 x 4 + 60 x 8 = 600.\nBhanu = 40 x 8 + 20 x 4 = 400.\nCharu = 50 x 12 = 600.\nRatio 3 : 2 : 3, so Bhanu = 24,000 x 2/8 = ₹6,000.",
  "Units of ₹1,000-months: 600, 400, 600; Bhanu has a quarter of 1600.",
  ["Ignored the changes and shared 3:4:5.", "Gave Asha's (or Charu's) share.", "Took Bhanu's capital as ₹20,000 for the whole year."])

Q(H, "Vessel P holds milk and water in the ratio 5:1 and vessel Q in the ratio 7:2. In what ratio must the contents of P and Q be mixed to get milk and water in the ratio 4:1?",
  ["2:3", "3:2", "5:7", "1:1"], (F(4, 5) - F(7, 9), F(5, 6) - F(4, 5)),
  ["Milk fractions: P = 5/6, Q = 7/9, target = 4/5.", "Alligation: P : Q = (4/5 - 7/9) : (5/6 - 4/5).", "That is 1/45 : 1/30."],
  "Milk in P = 5/6, in Q = 7/9, wanted 4/5.\nP : Q = (4/5 - 7/9) : (5/6 - 4/5) = 1/45 : 1/30 = 30 : 45 = 2 : 3.",
  "Use milk fractions, never the raw ratio terms, in alligation.",
  ["Put the alligation gaps the wrong way round.", "Took the ratio of the milk terms 5 and 7.", "Assumed equal amounts give the target."])

Q(H, "A dairy tank holds 80 litres of pure milk. A worker draws out 8 litres and replaces it with water. He does this three times in all. How much milk is left?",
  ["58.32 litres", "56 litres", "64.8 litres", "21.68 litres"], 80 * F(9, 10) ** 3,
  ["Each time, a tenth of the liquid is removed.", "Milk is multiplied by 9/10 each round.", "80 x (9/10) cubed."],
  "After each draw, milk becomes 9/10 of what it was.\n80 x 0.9 x 0.9 x 0.9 = 58.32 litres.",
  "Milk left = initial x (1 - drawn/total) to the power of rounds = 80 x 0.729.",
  ["Took 8 litres of milk out each time, as if no water had been added.", "Stopped after two rounds.", "Gave the water in the tank, not the milk."])

Q(H, "A sum of money is shared among Dev, Esha and Farhan. If ₹5, ₹10 and ₹15 are taken from their shares respectively, the amounts left are in the ratio 3:4:5. Farhan's share is ₹60 more than Dev's. What is the total sum?",
  ["₹330", "₹300", "₹270", "₹360"], 12 * 25 + 30,
  ["Shares: 3k + 5, 4k + 10, 5k + 15.", "Farhan - Dev = 2k + 10 = 60.", "k = 25."],
  "Farhan - Dev = (5k + 15) - (3k + 5) = 2k + 10 = 60, so k = 25.\nTotal = 12k + 30 = 300 + 30 = ₹330.",
  "Shares are ₹80, ₹110 and ₹140.",
  ["Forgot to add back the ₹30 taken away.", "Subtracted the ₹30 instead of adding it.", "Took 2k = 60, ignoring the ₹10 gap from the amounts taken."])

Q(H, "If a:b = c:d = e:f = 3:5, what is (2a + 3c + 4e) : (2b + 3d + 4f)?",
  ["3:5", "9:25", "5:3", "1:1"], (3, 5),
  ["Write a = (3/5) b, c = (3/5) d and e = (3/5) f.", "The top is (3/5) x (2b + 3d + 4f).", "So the ratio is 3/5."],
  "a = 3b/5, c = 3d/5, e = 3f/5.\n2a + 3c + 4e = (3/5)(2b + 3d + 4f).\nRatio = 3 : 5.",
  "When equal ratios are combined with the same weights, the ratio stays the same.",
  ["Squared the ratio.", "Inverted the ratio.", "Thought the weights 2, 3, 4 cancel the ratio entirely."])

Q(H, "A piggy bank holds 50-paise, ₹1 and ₹2 coins whose total values are in the ratio 3:5:8. The coins are worth ₹160 in all. How many ₹2 coins are there?",
  ["40", "80", "60", "50"], F(160 * 8, 16) / 2,
  ["Share ₹160 in the value ratio 3:5:8.", "₹2 coins are worth 160 x 8/16 = ₹80.", "Divide the value by 2."],
  "Values: 50-paise ₹30, ₹1 ₹50, ₹2 ₹80.\nNumber of ₹2 coins = 80 / 2 = 40.",
  "The ₹2 coins make half the value, ₹80, which is 40 coins.",
  ["Gave the value of the ₹2 coins, not their number.", "Gave the number of 50-paise coins.", "Gave the number of ₹1 coins."])

Q(H, "Three numbers are in the ratio 2:3:5 and the sum of their squares is 608. What is the largest number?",
  ["20", "16", "80", "12"], 5 * isqrt(608 // 38),
  ["Let them be 2x, 3x, 5x.", "4x squared + 9x squared + 25x squared = 38x squared = 608.", "x squared = 16."],
  "38x squared = 608, so x squared = 16 and x = 4.\nLargest = 5 x 4 = 20.",
  "608 / 38 = 16 = 4 squared; the numbers are 8, 12 and 20.",
  ["Stopped at x squared.", "Used 5 x 16, forgetting the square root.", "Gave the middle number."])

Q(H, "In a joint venture, Gopal puts in 1/4 of the capital for 15 months, Hari puts in 1/5 of it for 8 months, and Imran puts in the rest for 10 months. The profit is ₹21,700. What is Imran's share?",
  ["₹11,000", "₹11,935", "₹7,500", "₹3,200"], F(21700) * (F(11, 20) * 10) / (F(1, 4) * 15 + F(1, 5) * 8 + F(11, 20) * 10),
  ["Imran's part of the capital is 1 - 1/4 - 1/5 = 11/20.", "Capital x time: 15/4, 8/5, 11/2.", "Times 20: 75 : 32 : 110."],
  "Imran's capital = 11/20.\nGopal : Hari : Imran = (1/4)(15) : (1/5)(8) : (11/20)(10) = 75 : 32 : 110, total 217.\nImran = 21,700 x 110/217 = ₹11,000.",
  "21,700 / 217 = 100 per part; Imran has 110 parts.",
  ["Shared by capital only, ignoring time.", "Gave Gopal's share.", "Gave Hari's share."])

Q(H, "A milkman buys milk at ₹60 a litre. In what ratio must he mix water with the milk so that selling the mixture at ₹60 a litre gives him a 20% profit?",
  ["1:5", "1:4", "5:1", "1:6"], (F(60) - 50, 50),
  ["For a 20% profit, the mix must cost him 60 / 1.2 = ₹50 a litre.", "Water costs nothing; milk costs ₹60.", "Alligation: water : milk = (60 - 50) : (50 - 0)."],
  "Cost of the mix = 60 / 1.2 = ₹50 a litre.\nWater : milk = (60 - 50) : (50 - 0) = 10 : 50 = 1 : 5.",
  "Profit = water added; 20% of the milk = 1/5 of it.",
  ["Took 20% of the selling price as profit, so a cost of ₹48 and a ratio of 1:4.", "Wrote milk first.", "Read 'water is 1 part in 6 of the mixture' as 1:6."])

Q(H, "In a village, men and women are in the ratio 9:7. After 120 men move to the city for work and 80 women come in through marriage, the ratio becomes 3:4. What was the village's population at first?",
  ["768", "728", "432", "968"], 16 * 48,
  ["Men 9x, women 7x.", "(9x - 120) / (7x + 80) = 3/4.", "36x - 480 = 21x + 240."],
  "4(9x - 120) = 3(7x + 80)\n36x - 480 = 21x + 240, so 15x = 720 and x = 48.\nPopulation = 16 x 48 = 768.",
  "Check: 432 - 120 = 312 and 336 + 80 = 416; 312 : 416 = 3 : 4.",
  ["Gave the population after the moves.", "Gave the number of men at first.", "Added the 120 and 80 to the right answer."])

Q(H, "If A:B = 1/2 : 1/3 and B:C = 1/5 : 1/3, what is A:B:C?",
  ["9:6:10", "3:2:5", "15:10:6", "6:9:10"], (9, 6, 10),
  ["A:B = 3:2 and B:C = 3:5.", "Make B equal: A:B = 9:6, B:C = 6:10.", "Join them."],
  "A:B = 1/2 : 1/3 = 3 : 2.\nB:C = 1/5 : 1/3 = 3 : 5.\nWith B = 6: A:B:C = 9 : 6 : 10.",
  "A/B = 3/2, C/B = 5/3; take B = 6.",
  ["Joined 3:2 and 3:5 without making B the same.", "Turned B:C upside down to 5:3.", "Swapped the first two terms."])

Q(H, "An auto fare is a fixed charge plus an amount proportional to distance. A 10 km ride costs ₹170 and a 16 km ride costs ₹254. What does a 25 km ride cost?",
  ["₹380", "₹425", "₹350", "₹396.88"], 30 + 14 * 25,
  ["The extra 6 km cost ₹84.", "So the rate is ₹14 a km and the fixed part is 170 - 140 = ₹30.", "Fare = 30 + 14 x 25."],
  "Rate = (254 - 170) / 6 = ₹14 a km.\nFixed = 170 - 140 = ₹30.\n25 km: 30 + 350 = ₹380.",
  "From 16 km to 25 km is 9 km more: 254 + 9 x 14 = ₹380.",
  ["Treated the fare as fully proportional to the 10 km fare.", "Left out the fixed charge.", "Treated the fare as fully proportional to the 16 km fare."])

Q(H, "Pure gold is 24 carat, so 22-carat jewellery is 22 parts gold in 24. A goldsmith melts 20 g of 22-carat gold with 10 g of 18-carat gold. What is the carat value of the result?",
  ["20 2/3", "20", "21", "19 1/3"], F(20 * 22 + 10 * 18, 30),
  ["Gold content is proportional to weight x carat.", "20 x 22 + 10 x 18 = 620.", "Divide by the 30 g total."],
  "Weighted carat = (20 x 22 + 10 x 18) / 30 = 620 / 30 = 20 2/3.",
  "It sits two-thirds of the way from 18 to 22, nearer the larger weight: 18 + 8/3.",
  ["Took the plain average of 22 and 18.", "Rounded 20 2/3 up to a whole carat.", "Swapped the weights."])

Q(H, "Three jars of the same size are full of milk and water in the ratios 2:1, 3:1 and 5:3. They are emptied into one big vessel. What is the ratio of milk to water in it?",
  ["49:23", "2:1", "23:49", "49:17"], (F(2, 3) + F(3, 4) + F(5, 8), F(1, 3) + F(1, 4) + F(3, 8)),
  ["Equal jars, so add the milk fractions: 2/3 + 3/4 + 5/8.", "Milk = 49/24 jars.", "Water = 1/3 + 1/4 + 3/8 = 23/24 jars."],
  "Milk = 2/3 + 3/4 + 5/8 = 49/24.\nWater = 1/3 + 1/4 + 3/8 = 23/24.\nRatio 49 : 23.",
  "Take each jar as 24 litres: milk 16 + 18 + 15 = 49, water 8 + 6 + 9 = 23.",
  ["Added the ratio terms 2 + 3 + 5 and 1 + 1 + 3, which treats the jars as unequal.", "Wrote water first.", "Took the third jar's water as 1/8 instead of 3/8."])

Q(H, "Two numbers are in the ratio 4:7 and their LCM is 336. What is their sum?",
  ["132", "84", "48", "11"], 11 * F(336, 28),
  ["Let them be 4x and 7x; 4 and 7 share no factor.", "LCM = 28x = 336, so x = 12.", "Sum = 11x."],
  "LCM of 4x and 7x is 28x = 336, so x = 12.\nNumbers 48 and 84, sum 132.",
  "336 / 28 = 12, and 11 x 12 = 132.",
  ["Gave the larger number.", "Gave the smaller number.", "Added the ratio terms only."])

Q(H, "A gaushala has fodder to feed 40 cows for 30 days. After 6 days, 8 more cows arrive. For how many more days will the fodder last?",
  ["20 days", "24 days", "25 days", "18 days"], F(40 * 24, 48),
  ["After 6 days, there is fodder for 40 cows for 24 days.", "That is 960 cow-days.", "Share it among 48 cows."],
  "Left: 40 x 24 = 960 cow-days.\nWith 48 cows: 960 / 48 = 20 days.",
  "Days go inversely as cows: 24 x 40/48 = 20.",
  ["Forgot the new cows.", "Used all 30 days: 30 x 40/48.", "Took away the 6 days twice: 24 - 6."])

Q(H, "The length of a rectangular hall increases in the ratio 4:5 and its breadth decreases in the ratio 3:2. What is the ratio of the new area to the old area?",
  ["5:6", "6:5", "15:8", "1:1"], (5 * 2, 4 * 3),
  ["Length becomes 5/4 of itself.", "Breadth becomes 2/3 of itself.", "Area becomes 5/4 x 2/3."],
  "New area / old area = (5/4) x (2/3) = 10/12 = 5/6.\nRatio 5 : 6.",
  "Multiply new terms (5 x 2) over old terms (4 x 3).",
  ["Gave old to new instead of new to old.", "Read the breadth ratio the wrong way round: 5/4 x 3/2.", "Thought an increase and a decrease cancel."])

Q(H, "Kunal and Lalit run a café. Kunal manages it and takes 10% of the profit as salary; the rest is shared in the ratio of their capitals, 3:2. Kunal gets ₹5,600 more than Lalit in all. What is the total profit?",
  ["₹20,000", "₹28,000", "₹18,000", "₹56,000"], F(5600) / (F(1, 10) + F(9, 10) * F(3, 5) - F(9, 10) * F(2, 5)),
  ["Let the profit be P. Kunal = 0.1P + 0.9P x 3/5.", "Lalit = 0.9P x 2/5.", "Kunal - Lalit = 0.1P + 0.18P = 0.28P."],
  "Kunal = 0.1P + 0.54P = 0.64P.\nLalit = 0.36P.\nGap = 0.28P = 5,600, so P = ₹20,000.",
  "The gap is the salary (10%) plus one-fifth of the remaining 90%: 28% of P.",
  ["Forgot the salary: the gap 1/5 of P = ₹5,600.", "Gave the part shared by capital, 90% of the profit.", "Took the gap as only the 10% salary."])

Q(H, "A box has red, blue and green beads. Red to blue is 2:3 and blue to green is 4:5. There are 21 more green beads than red ones. How many beads are there in all?",
  ["105", "35", "70", "36"], 3 * 35,
  ["Make blue the same: red:blue = 8:12, blue:green = 12:15.", "R:B:G = 8:12:15; green - red = 7 parts.", "7 parts = 21, so one part = 3."],
  "R:B:G = 8:12:15.\nGreen - red = 7 parts = 21, so 1 part = 3.\nTotal = 35 x 3 = 105.",
  "Total = 21 x 35/7 = 105.",
  ["Gave the number of parts, not beads.", "Joined the ratios as 2:3:5 without matching blue.", "Gave the number of blue beads."])
