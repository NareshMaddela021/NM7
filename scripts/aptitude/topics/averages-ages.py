"""Averages and ages: 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answers.
"""

from fractions import Fraction as F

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

Q(E, "Find the average of 12, 15, 18, 21 and 24.",
  ["18", "90", "22.5", "15"], F(12 + 15 + 18 + 21 + 24, 5),
  ["Add the numbers.", "The sum is 90.", "Divide by how many numbers there are."],
  "Sum = 90, count = 5.\nAverage = 90 / 5 = 18.",
  "The numbers go up evenly, so the average is the middle one: 18.",
  ["Stopped at the sum.", "Divided the sum by 4 instead of 5.", "Took the second number as the middle."])

Q(E, "Pooja's average mark in 5 subjects of her board exam is 72. What is her total mark?",
  ["360", "77", "14.4", "67"], 72 * 5,
  ["Average = total / number of subjects.", "So total = average x number.", "72 x 5."],
  "Total = 72 x 5 = 360.",
  "70 x 5 = 350, plus 2 x 5 = 10: 360.",
  ["Added 5 to the average.", "Divided the average by 5.", "Took 5 away from the average."])

Q(E, "What is the average of the first 10 natural numbers?",
  ["5.5", "5", "55", "6"], F(55, 10),
  ["The numbers are 1 to 10.", "Their sum is 55.", "Divide by 10."],
  "1 + 2 + ... + 10 = 55.\nAverage = 55 / 10 = 5.5.",
  "Average of an evenly spaced list = (first + last) / 2 = (1 + 10) / 2 = 5.5.",
  ["Took the middle of 0 to 10.", "Stopped at the sum.", "Took the middle as 6."])

Q(E, "In five T20 matches, a batter scored 45, 60, 30, 85 and 50. What is her batting average for these matches?",
  ["54", "270", "67.5", "50"], F(45 + 60 + 30 + 85 + 50, 5),
  ["Add all five scores.", "Total = 270.", "Divide by 5."],
  "Total = 270.\nAverage = 270 / 5 = 54.",
  "Take 50 as a base: the gaps -5, +10, -20, +35, 0 add to 20; 50 + 20/5 = 54.",
  ["Stopped at the total.", "Divided by 4 instead of 5.", "Took the middle score after sorting (the median)."])

Q(E, "Four friends have an average weight of 55 kg. A fifth friend weighing 65 kg joins them. What is the new average weight?",
  ["57 kg", "60 kg", "57.5 kg", "55 kg"], F(4 * 55 + 65, 5),
  ["Total weight of the four = 4 x 55.", "Add the new friend's 65 kg.", "Divide by 5 people."],
  "Total = 220 + 65 = 285 kg.\nNew average = 285 / 5 = 57 kg.",
  "The newcomer is 10 kg above the average; shared among 5 people that adds 2 kg.",
  ["Averaged 55 and 65 as if there were only two people.", "Shared the extra 10 kg among 4 people instead of 5.", "Thought one person cannot change the average."])

Q(E, "The average of six numbers is 20. When one number is removed, the average of the other five is 18. What number was removed?",
  ["30", "2", "19", "38"], 6 * 20 - 5 * 18,
  ["Total of six = 120.", "Total of five = 90.", "The difference is the removed number."],
  "Removed number = 120 - 90 = 30.",
  "The five lost 2 each from 20, which is 10; the removed one was 20 + 10 = 30.",
  ["Took the change in the average as the number.", "Averaged 20 and 18.", "Added the two averages."])

Q(E, "What is the average of the first five even numbers?",
  ["6", "5", "30", "7"], F(2 + 4 + 6 + 8 + 10, 5),
  ["The first five even numbers are 2, 4, 6, 8, 10.", "Their sum is 30.", "Divide by 5."],
  "Sum = 30, average = 30 / 5 = 6.",
  "Evenly spaced, so the middle number 6 is the average.",
  ["Took the average of 0, 2, 4, 6, 8, or of 1 to 9.", "Stopped at the sum.", "Started the list from 4."])

Q(E, "The average of seven consecutive whole numbers is 33. What is the largest of them?",
  ["36", "39", "33", "40"], 33 + 3,
  ["For consecutive numbers, the average is the middle number.", "The middle (4th) number is 33.", "The largest is 3 more."],
  "Numbers: 30, 31, 32, 33, 34, 35, 36.\nLargest = 36.",
  "Middle + (7 - 1)/2 = 33 + 3 = 36.",
  ["Added 6, as if 33 were the smallest.", "Gave the middle number.", "Added 7 to the average."])

Q(E, "A kirana shop's average daily sales over one full week were ₹4,500. What were its total sales for the week?",
  ["₹31,500", "₹27,000", "₹643", "₹36,000"], 4500 * 7,
  ["A week has 7 days.", "Total = average x 7.", "4,500 x 7."],
  "Total = 4,500 x 7 = ₹31,500.",
  "4,500 x 7 = 31,500.",
  ["Counted only 6 working days.", "Divided by 7 instead of multiplying.", "Multiplied by 8."])

Q(E, "The average age of 30 students in a class is 14 years. When the teacher's age is included, the average becomes 15 years. How old is the teacher?",
  ["45 years", "29 years", "44 years", "15 years"], 31 * 15 - 30 * 14,
  ["Total age of students = 30 x 14 = 420.", "Total with the teacher = 31 x 15 = 465.", "Teacher = 465 - 420."],
  "Teacher = 31 x 15 - 30 x 14 = 465 - 420 = 45 years.",
  "The teacher is the new average plus 1 year for each of 30 students: 15 + 30 = 45.",
  ["Added the two averages.", "Added 30 to the old average instead of the new one.", "Gave the new average."])

Q(E, "Ravi is 6 years older than his sister Sita. The sum of their ages is 40. How old is Ravi?",
  ["23 years", "17 years", "20 years", "26 years"], F(40 + 6, 2),
  ["Let Sita be x; Ravi is x + 6.", "2x + 6 = 40.", "x = 17."],
  "2x + 6 = 40, so x = 17.\nRavi = 17 + 6 = 23 years.",
  "Ravi = (sum + difference) / 2 = (40 + 6) / 2 = 23.",
  ["Gave Sita's age.", "Split the sum equally.", "Added 6 to half the sum."])

Q(E, "A father is 3 times as old as his son, and their ages add up to 48. How old is the father?",
  ["36 years", "12 years", "16 years", "32 years"], F(48 * 3, 4),
  ["Son x, father 3x.", "4x = 48.", "x = 12."],
  "4x = 48, x = 12.\nFather = 36 years.",
  "Father's share = 48 x 3/4 = 36.",
  ["Gave the son's age.", "Divided 48 by 3.", "Doubled 16."])

Q(E, "Five years ago, Meera was 20 years old. How old will she be 7 years from now?",
  ["32 years", "22 years", "27 years", "25 years"], 20 + 5 + 7,
  ["First find her present age.", "Present age = 20 + 5 = 25.", "Add 7 more."],
  "Now: 25. After 7 years: 32.",
  "20 + 5 + 7 = 32: count all the years from then to the future date.",
  ["Took away 5 instead of adding it.", "Added only the 7 years.", "Gave her present age."])

Q(E, "The ages of two cousins, Akash and Bhavna, are in the ratio 3:5 and add up to 64 years. How old is Bhavna?",
  ["40 years", "24 years", "32 years", "38 years"], F(64 * 5, 8),
  ["Total parts = 8.", "One part = 8 years.", "Bhavna has 5 parts."],
  "One part = 64 / 8 = 8.\nBhavna = 5 x 8 = 40 years.",
  "64 x 5/8 = 40.",
  ["Gave Akash's age.", "Split the total equally.", "Took 8 x 5 minus 2."])

Q(E, "A mother is twice as old as her daughter, who is 14. How old will the mother be in 6 years?",
  ["34 years", "28 years", "40 years", "20 years"], 2 * 14 + 6,
  ["Mother's present age = 2 x 14.", "She is 28 now.", "Add 6 years."],
  "Mother = 28 now, 34 in 6 years.",
  "28 + 6 = 34.",
  ["Gave her present age.", "Doubled the daughter's age in 6 years (2 x 20).", "Gave the daughter's age in 6 years."])

Q(E, "Ten years from now, Kiran will be twice as old as he was ten years ago. How old is he now?",
  ["30 years", "20 years", "10 years", "40 years"], 30,
  ["Let his age be x.", "x + 10 = 2(x - 10).", "x + 10 = 2x - 20."],
  "x + 10 = 2x - 20, so x = 30.\nCheck: 40 = 2 x 20.",
  "Try the options: 30 + 10 = 40 and 30 - 10 = 20.",
  ["Gave his age ten years ago.", "Took the 10 years in the question as his age.", "Gave his age ten years from now."])

Q(E, "Three sisters have an average age of 15. The eldest is 21 and the youngest is 9. How old is the middle sister?",
  ["15 years", "30 years", "12 years", "18 years"], 3 * 15 - 21 - 9,
  ["Total age = 3 x 15 = 45.", "Eldest and youngest together = 30.", "Middle = 45 - 30."],
  "Middle = 45 - 21 - 9 = 15 years.",
  "21 and 9 average to 15 already, so the third must also be 15.",
  ["Gave the eldest and youngest together.", "Took the gap between eldest and youngest.", "Took the middle of 15 and 21."])

Q(E, "Arun is 4 years younger than Bala, and Bala is 3 years older than Chirag. Chirag is 20. How old is Arun?",
  ["19 years", "27 years", "21 years", "17 years"], 20 + 3 - 4,
  ["First find Bala's age.", "Bala = 20 + 3 = 23.", "Arun = 23 - 4."],
  "Bala = 23, Arun = 19 years.",
  "20 + 3 - 4 = 19.",
  ["Added both gaps.", "Added 4 and took away 3.", "Took away both gaps."])

Q(E, "The present ages of Raj and Tina are in the ratio 4:3. After 6 years the ratio will be 5:4. What is Raj's present age?",
  ["24 years", "18 years", "30 years", "6 years"], 24,
  ["Let the ages be 4x and 3x.", "(4x + 6) / (3x + 6) = 5/4.", "16x + 24 = 15x + 30."],
  "4(4x + 6) = 5(3x + 6) gives x = 6.\nRaj = 4 x 6 = 24 years.",
  "Check: 24 and 18 become 30 and 24, which is 5:4.",
  ["Gave Tina's age.", "Gave Raj's age after 6 years.", "Stopped at x."])

Q(E, "The average of four numbers is 25. Three of them are 20, 28 and 32. What is the fourth?",
  ["20", "26.67", "25", "80"], 4 * 25 - 20 - 28 - 32,
  ["Total of four = 100.", "Three known add to 80.", "Fourth = 100 - 80."],
  "Fourth = 100 - 80 = 20.",
  "Gaps from 25: -5, +3, +7 add to +5, so the fourth must be 5 below 25.",
  ["Averaged the three known numbers.", "Assumed it equals the average.", "Gave the total of the three known numbers."])

Q(E, "A cricketer averages 40 runs over 10 innings. In his 11th innings he scores 62. What is his new average?",
  ["42", "51", "41", "42.2"], F(10 * 40 + 62, 11),
  ["Runs in 10 innings = 400.", "Add 62: 462.", "Divide by 11."],
  "New average = 462 / 11 = 42.",
  "He scored 22 above his average; shared over 11 innings that is +2.",
  ["Averaged 40 and 62.", "Shared the extra 22 runs over 22 innings instead of 11.", "Shared the extra 22 runs over 10 innings instead of 11."])

Q(E, "In a small factory, 20 workers earn an average of ₹15,000 a month. The manager earns ₹36,000. What is the average monthly pay of all 21 people?",
  ["₹16,000", "₹25,500", "₹15,000", "₹16,800"], F(20 * 15000 + 36000, 21),
  ["Workers' total = 20 x 15,000 = 3,00,000.", "Add the manager: 3,36,000.", "Divide by 21."],
  "Total = 3,36,000.\nAverage = 3,36,000 / 21 = ₹16,000.",
  "The manager is ₹21,000 above the average; shared among 21 that adds ₹1,000.",
  ["Averaged ₹15,000 and ₹36,000.", "Thought one person does not change the average.", "Added ₹36,000 / 20 to the old average, as if the whole pay were extra and there were still 20 people."])

Q(E, "The average of five consecutive odd numbers is 27. What is the smallest of them?",
  ["23", "25", "19", "21"], 27 - 4,
  ["The middle number is the average, 27.", "Odd numbers go up by 2.", "The smallest is two steps below the middle."],
  "Numbers: 23, 25, 27, 29, 31.\nSmallest = 23.",
  "27 - 2 x 2 = 23.",
  ["Went only one step down.", "Went four steps down.", "Went three steps down."])

Q(E, "The average of three numbers is 40. The second is twice the first and the third is three times the first. What is the largest number?",
  ["60", "20", "40", "120"], 3 * F(120, 6),
  ["The numbers are x, 2x and 3x.", "6x = 3 x 40 = 120.", "x = 20."],
  "x + 2x + 3x = 120, x = 20.\nLargest = 3 x 20 = 60.",
  "Share 120 in 1:2:3; the largest gets half: 60.",
  ["Gave the smallest number.", "Gave the average (also the middle number).", "Gave the total."])

Q(E, "Section A has 30 students with an average of 60 marks; section B has 20 students with an average of 70. What is the average of all 50 students?",
  ["64", "65", "66", "62"], F(30 * 60 + 20 * 70, 50),
  ["Total marks of A = 1,800.", "Total marks of B = 1,400.", "Average = 3,200 / 50."],
  "Average = (1,800 + 1,400) / 50 = 64.",
  "The combined average leans to the bigger section: 60 + 10 x 20/50 = 64.",
  ["Averaged 60 and 70 without weighting.", "Leaned toward section B's average instead of A's.", "Leaned too far toward section A."])

Q(E, "The average of 8 numbers is 15. If 4 is added to every number, what is the new average?",
  ["19", "15", "47", "32"], 19,
  ["Every number goes up by the same amount.", "So the average goes up by that amount.", "15 + 4."],
  "New average = 15 + 4 = 19.",
  "Adding a constant to each item adds it to the average.",
  ["Thought the average stays the same.", "Added 4 x 8 = 32 to the average.", "Gave the total that was added."])

Q(E, "The average of a set of numbers is 15. If every number is multiplied by 3, what is the new average?",
  ["45", "18", "15", "5"], 45,
  ["Each number is tripled.", "So the total is tripled.", "So the average is tripled."],
  "New average = 15 x 3 = 45.",
  "Multiplying every item multiplies the average by the same number.",
  ["Added 3 instead of multiplying.", "Thought the average does not change.", "Divided by 3."])

Q(E, "The sum of the present ages of Mr Kumar and his son is 60. Six years ago, Mr Kumar was five times as old as his son. How old is the son now?",
  ["14 years", "46 years", "8 years", "10 years"], 14,
  ["Son s, father 60 - s.", "60 - s - 6 = 5(s - 6).", "54 - s = 5s - 30."],
  "54 - s = 5s - 30, so 6s = 84 and s = 14.\nCheck: six years ago 40 and 8; 40 = 5 x 8.",
  "Six years ago the ages added to 48 and were in the ratio 5:1, so the son was 8; now 14.",
  ["Gave the father's age.", "Gave the son's age six years ago.", "Split 60 in the ratio 5:1."])

Q(E, "Two brothers' ages are in the ratio 3:2 and differ by 12 years. How old is the elder brother?",
  ["36 years", "24 years", "12 years", "60 years"], 3 * 12,
  ["Ages 3x and 2x.", "The difference is x = 12.", "Elder = 3x."],
  "x = 12, elder = 36 years.",
  "The difference is one part, 12; the elder has 3 parts.",
  ["Gave the younger brother.", "Gave one part only.", "Gave the sum of their ages."])

Q(E, "A grandfather is 8 times as old as his grandson, and together they are 81 years old. How old is the grandson?",
  ["9 years", "72 years", "18 years", "8 years"], F(81, 9),
  ["Grandson x, grandfather 8x.", "9x = 81.", "x = 9."],
  "9x = 81, so x = 9 years.",
  "81 / (8 + 1) = 9.",
  ["Gave the grandfather's age.", "Doubled the right answer.", "Gave the multiplier 8."])

Q(E, "Find the average of all odd numbers from 9 to 31.",
  ["20", "40", "19", "21"], F(9 + 31, 2),
  ["The numbers are evenly spaced.", "The average is (first + last) / 2.", "(9 + 31) / 2."],
  "Average = (9 + 31) / 2 = 20.",
  "Evenly spaced list: average of the ends.",
  ["Added the ends but did not halve.", "Took the average one step too low.", "Took the average one step too high."])

Q(E, "Ajay's age is 3/5 of his father's age. His father is 45. How old will Ajay be in 5 years?",
  ["32 years", "27 years", "30 years", "50 years"], 45 * F(3, 5) + 5,
  ["Ajay now = 3/5 of 45.", "That is 27.", "Add 5."],
  "Ajay = 27 now, 32 in 5 years.",
  "45 / 5 = 9, x 3 = 27, + 5 = 32.",
  ["Gave his present age.", "Took 3/5 of the father's age in 5 years (3/5 of 50).", "Gave the father's age in 5 years."])

Q(E, "Neha turned 16 in 2020. In which year will she turn 25?",
  ["2029", "2030", "2025", "2041"], 2029,
  ["She needs 25 - 16 more years.", "That is 9 years.", "2020 + 9."],
  "25 - 16 = 9, so 2020 + 9 = 2029.",
  "Add the age gap to the year.",
  ["Counted one year too many.", "Thought the year matches the age.", "Added 21, taking 2020 as the year she was 4."])

Q(E, "The average age of Anu, Bina and Chitra is 30. The average age of Anu and Bina is 28. How old is Chitra?",
  ["34 years", "30 years", "32 years", "58 years"], 3 * 30 - 2 * 28,
  ["Total of three = 90.", "Total of Anu and Bina = 56.", "Chitra = 90 - 56."],
  "Chitra = 90 - 56 = 34 years.",
  "Anu and Bina are 2 below 30 each, so Chitra is 4 above: 34.",
  ["Took Chitra's age as the average.", "Thought she makes up only the 2-year gap.", "Added the two averages."])

Q(E, "Mohan's age is 8 more than twice Sohan's. Sohan is 12. How old will Mohan be in 3 years?",
  ["35 years", "32 years", "38 years", "23 years"], 2 * 12 + 8 + 3,
  ["Mohan now = 2 x 12 + 8.", "That is 32.", "Add 3."],
  "Mohan = 32 now, 35 in 3 years.",
  "2 x 12 + 8 + 3 = 35.",
  ["Gave his present age.", "Used Sohan's age in 3 years: 2 x 15 + 8.", "Took 8 more than Sohan in 3 years."])

Q(E, "A tea stall sold 120, 150, 90 and 140 cups on four days. How many cups must it sell on the fifth day to average 130 cups a day?",
  ["150", "125", "130", "650"], 5 * 130 - (120 + 150 + 90 + 140),
  ["Total needed for 5 days = 650.", "Four days total 500.", "Fifth day = 650 - 500."],
  "Fifth day = 650 - 500 = 150 cups.",
  "Gaps from 130: -10, +20, -40, +10 add to -20; the fifth day must make up 20: 150.",
  ["Gave the average of the first four days.", "Thought selling the average amount is enough.", "Gave the total for 5 days."])

Q(E, "The average height of 5 basketball players is 172 cm. One player of height 160 cm leaves the team. What is the average height of the remaining 4?",
  ["175 cm", "178 cm", "172 cm", "169 cm"], F(5 * 172 - 160, 4),
  ["Total height = 5 x 172 = 860 cm.", "Remove 160: 700 cm.", "Divide by 4."],
  "700 / 4 = 175 cm.",
  "He was 12 cm below average; removing him adds 12/4 = 3 cm.",
  ["Shared the 12 cm gap as 6 each.", "Thought the average stays the same.", "Took the 3 cm away instead of adding it."])

Q(E, "A family's average electricity bill was ₹1,200 a month from January to April and ₹1,800 a month in May and June. What was the average monthly bill for the six months?",
  ["₹1,400", "₹1,500", "₹1,600", "₹1,300"], F(4 * 1200 + 2 * 1800, 6),
  ["Jan to Apr total = 4 x 1,200 = 4,800.", "May and June = 2 x 1,800 = 3,600.", "Average = 8,400 / 6."],
  "Average = 8,400 / 6 = ₹1,400.",
  "Four months at ₹1,200 and two at ₹1,800: 1,200 + 600 x 2/6 = ₹1,400.",
  ["Averaged ₹1,200 and ₹1,800 without weighting.", "Weighted the wrong way, toward May and June.", "Counted five months at ₹1,200 and only one at ₹1,800."])

Q(E, "Lata's grandmother is 72, and Lata's age is 1/4 of hers. How old will Lata be in 8 years?",
  ["26 years", "18 years", "20 years", "80 years"], F(72, 4) + 8,
  ["Lata now = 72 / 4.", "That is 18.", "Add 8."],
  "Lata = 18 now, 26 in 8 years.",
  "72 / 4 + 8 = 26.",
  ["Gave her present age.", "Took 1/4 of the grandmother's age in 8 years.", "Gave the grandmother's age in 8 years."])

Q(E, "Twelve years ago, Arun's age was 2/3 of what it is now. How old is Arun now?",
  ["36 years", "24 years", "18 years", "48 years"], 36,
  ["Let his age be x.", "x - 12 = 2x/3.", "x/3 = 12."],
  "x - 12 = 2x/3 gives x/3 = 12, so x = 36.",
  "The 12 years are the missing 1/3 of his age, so his age is 36.",
  ["Gave his age twelve years ago.", "Took the 12 years as 2/3 of his age.", "Took the 12 years as 1/4 of his age."])

# ---------------------------------------------------------------------------------------------------------- medium

Q(M, "A batter scores 87 in her 17th innings, and this raises her average by 3 runs. What is her average after the 17th innings?",
  ["39", "36", "42", "3"], 39,
  ["Let the old average be a. Then 16a + 87 = 17(a + 3).", "16a + 87 = 17a + 51.", "a = 36; add 3."],
  "16a + 87 = 17(a + 3) gives a = 36.\nNew average = 39.",
  "The 87 lifted all 17 innings by 3, which used 51 runs; so the old average was 87 - 51 = 36, the new 39.",
  ["Gave the average before the 17th innings.", "Added the rise of 3 a second time.", "Gave only the rise."])

Q(M, "The average of 11 test results is 50. The average of the first six is 49 and of the last six is 52. What is the sixth result?",
  ["56", "50.5", "50", "3"], 6 * 49 + 6 * 52 - 11 * 50,
  ["The sixth result is counted in both groups of six.", "First six = 294, last six = 312.", "Sixth = 294 + 312 - 550."],
  "Sixth = 294 + 312 - 550 = 56.",
  "Both sixes together are 606, all eleven are 550; the extra 56 is the shared sixth.",
  ["Averaged 49 and 52.", "Gave the overall average.", "Took the gap between 49 and 52."])

Q(M, "A teacher finds the average mark of 40 students to be 65. Later she notices that one student's 83 was entered as 38. What is the correct average?",
  ["66.125", "63.875", "110", "67.25"], 65 + F(83 - 38, 40),
  ["The total was short by 83 - 38 = 45.", "Spread 45 over 40 students.", "65 + 45/40."],
  "Correct average = 65 + 45/40 = 65 + 1.125 = 66.125.",
  "Change in average = change in total / count.",
  ["Took the 45 away instead of adding it.", "Added the whole 45 to the average.", "Divided the 45 by 20 instead of 40."])

Q(M, "A boat crew of 8 rowers has a certain average weight. One rower weighing 65 kg is replaced by a new one, and the average rises by 2.5 kg. What does the new rower weigh?",
  ["85 kg", "67.5 kg", "45 kg", "75 kg"], 65 + 8 * F(25, 10),
  ["The total weight rises by 8 x 2.5 = 20 kg.", "The new rower brings those 20 kg extra.", "65 + 20."],
  "Rise in total = 8 x 2.5 = 20 kg.\nNew rower = 65 + 20 = 85 kg.",
  "Replaced member = old member + count x change in average.",
  ["Added only the 2.5 kg rise.", "Took the 20 kg away.", "Multiplied 2.5 by 4 instead of 8."])

Q(M, "A hostel mess has 30 boarders with an average age of 15 years. When the warden's age is included, the average goes up by 1 year. How old is the warden?",
  ["46 years", "16 years", "45 years", "31 years"], 31 * 16 - 30 * 15,
  ["Boarders' total = 450.", "With the warden: 31 x 16 = 496.", "Warden = 496 - 450."],
  "Warden = 496 - 450 = 46 years.",
  "The warden covers the new average 16 plus 1 year for each of the 30 boarders: 46.",
  ["Gave the new average.", "Added 30 to the old average instead of the new one.", "Counted the 31 people as his age."])

Q(M, "The average of a and b is 40, of b and c is 43, and of c and a is 45. What is the average of a, b and c?",
  ["42 2/3", "128", "85 1/3", "64"], F(80 + 86 + 90, 2) / 3,
  ["a + b = 80, b + c = 86, c + a = 90.", "Adding gives 2(a + b + c) = 256.", "a + b + c = 128."],
  "2(a + b + c) = 80 + 86 + 90 = 256, so a + b + c = 128.\nAverage = 128 / 3 = 42 2/3.",
  "Here each number is in exactly two pairs, so the answer is simply the average of 40, 43 and 45.",
  ["Gave the total a + b + c.", "Forgot to halve 256 before dividing by 3.", "Halved the total 128 instead of dividing by 3."])

Q(M, "The average of 50 numbers is 38. If two of them, 45 and 55, are dropped, what is the average of the rest?",
  ["37.5", "38", "36", "36.5"], F(50 * 38 - 45 - 55, 48),
  ["Total = 50 x 38 = 1,900.", "Drop 100: 1,800 left.", "Divide by 48."],
  "Average = 1,800 / 48 = 37.5.",
  "The two are 24 above 38 together; removing them takes 24/48 = 0.5 off.",
  ["Thought dropping two numbers leaves the average alone.", "Divided by 50 after dropping two numbers.", "Took 1.5 off, sharing the 24 among 16."])

Q(M, "A, B, C, D and E are five consecutive even numbers, in that order, with an average of 52. What is B x E?",
  ["2800", "2808", "2700", "2688"], 50 * 56,
  ["The middle one, C, is 52.", "So A..E are 48, 50, 52, 54, 56.", "B = 50, E = 56."],
  "Numbers: 48, 50, 52, 54, 56.\nB x E = 50 x 56 = 2,800.",
  "C is the average; B = C - 2 and E = C + 4.",
  ["Multiplied C and D.", "Multiplied B and D.", "Multiplied A and E."])

Q(M, "What is the average of the squares of the first ten natural numbers?",
  ["38.5", "30.25", "385", "36"], F(sum(k * k for k in range(1, 11)), 10),
  ["Sum of squares 1 to n = n(n + 1)(2n + 1)/6.", "For n = 10: 10 x 11 x 21 / 6 = 385.", "Divide by 10."],
  "1 + 4 + 9 + ... + 100 = 385.\nAverage = 38.5.",
  "Average = (n + 1)(2n + 1)/6 = 11 x 21 / 6 = 38.5.",
  ["Squared the average 5.5 instead of averaging the squares.", "Stopped at the sum.", "Squared the middle number 6."])

Q(M, "A family spends ₹8,000 a month for the first 3 months of a year, ₹9,500 a month for the next 4 months and ₹10,200 a month for the last 5 months. It saves ₹7,000 over the year. What is its average monthly income?",
  ["₹10,000", "₹9,416.67", "₹9,233.33", "₹9,816.67"], F(3 * 8000 + 4 * 9500 + 5 * 10200 + 7000, 12),
  ["Year's spending = 24,000 + 38,000 + 51,000.", "Income = spending + saving = 1,20,000.", "Divide by 12."],
  "Spending = 1,13,000; income = 1,20,000.\nAverage monthly income = ₹10,000.",
  "Total income for the year, then divide by 12.",
  ["Left out the savings: that is the average spending.", "Averaged the three monthly rates without weighting and left out the savings.", "Averaged the three rates without weighting, then added the savings."])

Q(M, "In a class of 40, the average mark is 72. The top 10 students average 90. What is the average of the other 30?",
  ["66", "54", "67.5", "49.5"], F(40 * 72 - 10 * 90, 30),
  ["Class total = 2,880.", "Top 10 total = 900.", "Others = 1,980 over 30 students."],
  "Others' average = (2,880 - 900) / 30 = 1,980 / 30 = 66.",
  "The top 10 are 18 above each: 180 extra, taken from 30 students is 6 each: 72 - 6 = 66.",
  ["Took the whole 18-mark gap off the average.", "Spread the 180 over all 40 students.", "Divided the 1,980 by 40 instead of 30."])

Q(M, "After 11 innings a batter averages 46. What must he score in the 12th innings to finish with an average of 50?",
  ["94", "54", "50", "98"], 12 * 50 - 11 * 46,
  ["Runs needed in 12 innings = 600.", "Runs so far = 506.", "12th innings = 600 - 506."],
  "Needed = 12 x 50 - 11 x 46 = 600 - 506 = 94.",
  "He needs the target 50 plus 4 for each earlier innings: 50 + 44 = 94.",
  ["Added only one 4 to the target.", "Thought scoring the target average is enough.", "Added 4 for all 12 innings."])

Q(M, "The average of three numbers is 77. The first is twice the second, and the second is twice the third. What is the third number?",
  ["33", "66", "132", "77"], F(3 * 77, 7),
  ["Let the third be x; then the second is 2x and the first 4x.", "7x = 231.", "x = 33."],
  "x + 2x + 4x = 231, so x = 33.",
  "Share 231 in 4:2:1; the third gets 1/7.",
  ["Gave the second number.", "Gave the first number.", "Gave the average."])

Q(M, "In a workshop, the average pay is ₹8,000. The 7 technicians average ₹12,000 and the rest average ₹6,000. How many workers are there in all?",
  ["21", "14", "7", "42"], 21,
  ["Let there be n workers.", "7 x 12,000 + (n - 7) x 6,000 = 8,000n.", "84,000 + 6,000n - 42,000 = 8,000n."],
  "42,000 = 2,000n, so n = 21.",
  "Technicians are ₹4,000 above the average (₹28,000 in all); others are ₹2,000 below, so 14 of them balance it: 21 in all.",
  ["Gave only the non-technicians.", "Gave only the technicians.", "Divided 42,000 by 1,000."])

Q(M, "In a class, 36 boys average 72 marks and the girls average 84. The class average is 75. How many girls are there?",
  ["12", "108", "36", "9"], F(36 * (75 - 72), 84 - 75),
  ["Boys are 3 below 75; girls are 9 above.", "36 x 3 = 108 marks below must be balanced.", "108 / 9 girls."],
  "Boys short by 36 x 3 = 108.\nEach girl is 9 above, so girls = 108 / 9 = 12.",
  "Alligation: boys : girls = 9 : 3 = 3 : 1, so 36 boys go with 12 girls.",
  ["Stopped at the 108 marks to balance.", "Took the same number as boys.", "Gave the 9-mark gap."])

Q(M, "The average of seven numbers is 24. The average of the first four is 22 and of the last four is 27. What is the fourth number?",
  ["28", "24.5", "24", "5"], 4 * 22 + 4 * 27 - 7 * 24,
  ["The fourth number is in both groups.", "First four = 88, last four = 108.", "Fourth = 88 + 108 - 168."],
  "Fourth = 196 - 168 = 28.",
  "The overlap is (sum of the two groups) - (sum of all).",
  ["Averaged 22 and 27.", "Gave the overall average.", "Gave the gap 27 - 22."])

Q(M, "The present ages of Prakash and Qasim are in the ratio 6:5 and add up to 44 years. What will the ratio of their ages be in 8 years?",
  ["8:7", "6:5", "14:13", "7:8"], (24 + 8, 20 + 8),
  ["Ages now: 24 and 20.", "In 8 years: 32 and 28.", "Simplify 32 : 28."],
  "Present ages 24 and 20; in 8 years 32 and 28, ratio 8 : 7.",
  "Find the actual ages first; ratios of ages change with time.",
  ["Assumed the ratio never changes.", "Added 8 to the ratio terms.", "Wrote Qasim's age first."])

Q(M, "Four years ago, the ages of Asha and Bindu were in the ratio 3:4. Four years from now they will be in the ratio 5:6. How old is Bindu now?",
  ["20 years", "16 years", "24 years", "12 years"], 20,
  ["Ages four years ago: 3x and 4x.", "In 8 more years: (3x + 8) : (4x + 8) = 5 : 6.", "18x + 48 = 20x + 40."],
  "6(3x + 8) = 5(4x + 8) gives x = 4.\nBindu now = 4x + 4 = 20 years.",
  "Check: Asha 16 and Bindu 20; four years ago 12 : 16 = 3 : 4, in four years 20 : 24 = 5 : 6.",
  ["Gave Asha's age.", "Gave Bindu's age four years from now.", "Gave Asha's age four years ago."])

Q(M, "A father is 4 times as old as his son. In 5 years he will be 3 times as old. How old is the son now?",
  ["10 years", "40 years", "15 years", "5 years"], 10,
  ["Son s, father 4s.", "4s + 5 = 3(s + 5).", "4s + 5 = 3s + 15."],
  "s = 10.\nCheck: 40 and 10 now; 45 and 15 in five years.",
  "The age gap 3s stays; in 5 years it is twice the son's age, so 3s = 2(s + 5) and s = 10.",
  ["Gave the father's age.", "Gave the son's age in 5 years.", "Gave the 5 years."])

Q(M, "A man is 24 years older than his daughter. In two years he will be twice her age. How old is the daughter now?",
  ["22 years", "46 years", "24 years", "12 years"], 22,
  ["Daughter d, father d + 24.", "d + 26 = 2(d + 2).", "d + 26 = 2d + 4."],
  "d = 22. Check: in two years, 48 and 24.",
  "When he is twice her age, she is as old as the gap: 24, two years from now. So she is 22.",
  ["Gave the father's age.", "Gave her age in two years.", "Halved the age gap."])

Q(M, "When Rohan was born, his father was 32. Rohan's sister is 4 years younger than him, and their mother was 26 when the sister was born. How much older is the father than the mother?",
  ["10 years", "6 years", "2 years", "14 years"], 32 - (26 - 4),
  ["At Rohan's birth, the mother was 26 - 4 = 22.", "The father was 32 then.", "Difference = 32 - 22."],
  "Mother at Rohan's birth = 22; father = 32.\nDifference = 10 years.",
  "Bring both parents to the same moment, Rohan's birth.",
  ["Took 32 - 26 without lining up the times.", "Took away the 4 years instead of adding them.", "Added the 4 years twice."])

Q(M, "Two people's ages differ by 16 years. Six years ago, the elder was three times as old as the younger. How old is the elder now?",
  ["30 years", "14 years", "24 years", "8 years"], 30,
  ["Six years ago: younger y, elder 3y; the gap 2y = 16.", "y = 8.", "Elder now = 24 + 6."],
  "Six years ago: younger 8, elder 24.\nNow: 14 and 30.",
  "The gap of 16 was 2 parts then, so one part was 8.",
  ["Gave the younger person's age.", "Gave the elder's age six years ago.", "Gave the younger person's age six years ago."])

Q(M, "A mother's age is 7/2 of her son's. Four years from now, she will be 3 times as old as him. How old is the son now?",
  ["16 years", "56 years", "20 years", "8 years"], 16,
  ["Mother 7x, son 2x.", "7x + 4 = 3(2x + 4).", "7x + 4 = 6x + 12."],
  "x = 8. Son = 16, mother = 56.\nIn four years: 60 = 3 x 20.",
  "Try the options: a 16-year-old makes the mother 56, and 60 = 3 x 20.",
  ["Gave the mother's age.", "Gave the son's age in four years.", "Stopped at x."])

Q(M, "A grandfather is twice as old as his son, who is twice as old as his own son. Their three ages add up to 140. How old is the youngest?",
  ["20 years", "80 years", "40 years", "46 2/3 years"], F(140, 7),
  ["Youngest x, father 2x, grandfather 4x.", "7x = 140.", "x = 20."],
  "x + 2x + 4x = 140, so x = 20.",
  "140 / (1 + 2 + 4) = 20.",
  ["Gave the grandfather's age.", "Gave the father's age.", "Split 140 into three equal ages."])

Q(M, "The average age of a family of five is 24 years. The youngest member is 8. What was the average age of the family when the youngest was born?",
  ["20 years", "16 years", "28 years", "24 years"], F(5 * 24 - 5 * 8, 4),
  ["Total age now = 120.", "8 years ago each of the five was 8 years younger: 120 - 40 = 80.", "But the youngest was 0 then, so there were only 4 members: 80 / 4."],
  "8 years ago the total was 120 - 5 x 8 = 80, shared by 4 people.\nAverage = 20 years.",
  "Remove 8 years from each of the 5 (that includes the youngest's 8), then divide by 4.",
  ["Took 8 years off the average and kept 5 members.", "Took only the youngest's 8 years off the total.", "Thought the average never changes."])

Q(M, "Three years ago, the average age of a husband, wife and their child was 27. Five years ago, the average age of the wife and child was 20. How old is the husband now?",
  ["40 years", "37 years", "41 years", "50 years"], (3 * 27 + 9) - (2 * 20 + 10),
  ["Total of three now = 81 + 9 = 90.", "Wife and child now = 40 + 10 = 50.", "Husband = 90 - 50."],
  "Three now: 3 x 27 + 3 x 3 = 90.\nWife and child now: 2 x 20 + 2 x 5 = 50.\nHusband = 40 years.",
  "Bring both totals to today before subtracting.",
  ["Gave the husband's age three years ago.", "Took 81 - 40, mixing totals from different years.", "Gave the wife's and child's total today."])

Q(M, "The average age of 10 club members falls by 3 years when a member aged 42 is replaced by a new one. How old is the new member?",
  ["12 years", "39 years", "72 years", "45 years"], 42 - 10 * 3,
  ["The total falls by 10 x 3 = 30 years.", "The new member is 30 years younger than the one who left.", "42 - 30."],
  "Fall in total = 30, so the new member = 42 - 30 = 12 years.",
  "New = old - count x fall in average.",
  ["Took off only 3 years.", "Added the 30 instead of taking it away.", "Added 3 instead of taking off 30."])

Q(M, "Ten years ago, Anil was half as old as Babu. Their present ages are in the ratio 3:4. What is the total of their present ages?",
  ["35 years", "15 years", "20 years", "55 years"], 35,
  ["Present ages 3x and 4x.", "3x - 10 = (4x - 10)/2.", "6x - 20 = 4x - 10."],
  "x = 5. Ages 15 and 20; total 35.\nCheck: ten years ago, 5 and 10.",
  "Try totals in 3:4: 15 and 20 work.",
  ["Gave Anil's age only.", "Gave Babu's age only.", "Gave the total ten years from now."])

Q(M, "Five children were born 3 years apart, one after another. Their ages now add up to 50. How old is the youngest?",
  ["4 years", "10 years", "16 years", "7 years"], F(50 - (3 + 6 + 9 + 12), 5),
  ["Ages: x, x + 3, x + 6, x + 9, x + 12.", "5x + 30 = 50.", "x = 4."],
  "5x + 30 = 50, x = 4.",
  "The middle child is the average, 10; the youngest is two gaps below: 4.",
  ["Gave the middle child's age.", "Gave the eldest's age.", "Took the gaps as adding to 15."])

Q(M, "Fifteen years from now, Kavya's age will be 5 times what it was 5 years ago. How old is she now?",
  ["10 years", "5 years", "25 years", "15 years"], 10,
  ["Let her age be x.", "x + 15 = 5(x - 5).", "4x = 40."],
  "x + 15 = 5x - 25, so x = 10.\nCheck: 25 = 5 x 5.",
  "The 20 years between the two dates are 4 times her age five years ago, so she was 5 then.",
  ["Gave her age five years ago.", "Gave her age fifteen years from now.", "Took the 15 years as her age."])

Q(M, "At their wedding, the average age of a husband and wife was 25. Four years later, with a 2-year-old child, what is the family's average age?",
  ["20 years", "25 years", "29 years", "19 1/3 years"], F(50 + 8 + 2, 3),
  ["At the wedding, total = 50.", "Four years later, the couple total 58.", "Add the child: 60 for 3 people."],
  "Total = 50 + 8 + 2 = 60.\nAverage = 60 / 3 = 20 years.",
  "Each parent gains 4 years; the child adds 2 years and one more head.",
  ["Thought the average stays 25.", "Gave the couple's average without the child.", "Added only 4 years to the couple's total."])

Q(M, "What is the average of the first 20 multiples of 3?",
  ["31.5", "30", "63", "33"], F(3 * 21, 2),
  ["The multiples are 3, 6, ..., 60.", "They are evenly spaced.", "Average = (3 + 60) / 2."],
  "Average = (3 + 60) / 2 = 31.5.",
  "3 x (average of 1 to 20) = 3 x 10.5.",
  ["Took 3 x 10, the 10th multiple.", "Added the ends but did not halve.", "Took the 11th multiple."])

Q(M, "Of six numbers, the average is 30. The average of the first four is 25 and of the last three is 35. What is the fourth number?",
  ["25", "30", "35", "5"], 4 * 25 + 3 * 35 - 6 * 30,
  ["The fourth number is in both groups.", "First four = 100, last three = 105.", "Fourth = 205 - 180."],
  "Fourth = 100 + 105 - 180 = 25.",
  "Overlap = sum of the groups - sum of all.",
  ["Gave the overall average.", "Gave the last three's average.", "Took the 5-mark gap."])

Q(M, "When one of ten oarsmen, weighing 53 kg, is replaced by a new oarsman, the crew's average weight rises by 1.8 kg. What does the new oarsman weigh?",
  ["71 kg", "54.8 kg", "35 kg", "72.8 kg"], 53 + 10 * F(18, 10),
  ["Total rise = 10 x 1.8 = 18 kg.", "The new oarsman is 18 kg heavier.", "53 + 18."],
  "New oarsman = 53 + 18 = 71 kg.",
  "Old weight + count x rise in average.",
  ["Added only 1.8 kg.", "Took 18 kg away.", "Added 1.8 kg on top of the 18 kg."])

Q(M, "Three sections of a class have 30, 40 and 50 students with average marks 60, 55 and 70. What is the average of the whole class?",
  ["62.5", "61.67", "60.83", "7500"], F(30 * 60 + 40 * 55 + 50 * 70, 120),
  ["Totals: 1,800, 2,200 and 3,500.", "Sum = 7,500 for 120 students.", "Divide."],
  "Average = 7,500 / 120 = 62.5.",
  "A weighted average: total marks / total students.",
  ["Averaged 60, 55 and 70 without weighting.", "Matched the averages to the wrong sections (30 with 70, 50 with 60).", "Stopped at the total marks."])

Q(M, "In Chennai one week, the average maximum temperature for Monday, Tuesday and Wednesday was 37°C, and for Tuesday, Wednesday and Thursday it was 34°C. Thursday's temperature was 4/5 of Monday's. What was Thursday's temperature?",
  ["36°C", "45°C", "34°C", "9°C"], F(4, 5) * F(3 * 37 - 3 * 34, 1 - F(4, 5)),
  ["Monday - Thursday = 111 - 102 = 9.", "Thursday = 0.8 x Monday, so 0.2 x Monday = 9.", "Monday = 45."],
  "Mon + Tue + Wed = 111; Tue + Wed + Thu = 102.\nMon - Thu = 9 and Thu = 0.8 Mon, so 0.2 Mon = 9, Mon = 45.\nThursday = 36°C.",
  "The 9-degree gap is 1/5 of Monday.",
  ["Gave Monday's temperature.", "Took the second average as Thursday's temperature.", "Gave the gap between Monday and Thursday."])

Q(M, "A man's age is 125% of what it was 10 years ago, and 5/6 of what it will be 10 years from now. How old is he?",
  ["50 years", "40 years", "60 years", "45 years"], 50,
  ["Let his age be x: x = 1.25(x - 10).", "x = 1.25x - 12.5.", "0.25x = 12.5."],
  "x = 50.\nCheck: 50 = 1.25 x 40 and 50 = 5/6 x 60.",
  "The 10 years are a quarter of his age then, so he was 40 and is 50.",
  ["Gave his age ten years ago.", "Gave his age ten years from now.", "Averaged his ages ten years ago and now (40 and 50)."])

Q(M, "The ages of Anita and her mother are in the ratio 2:7, and the mother is 30 years older. How old will Anita be in 4 years?",
  ["16 years", "12 years", "46 years", "6 years"], 2 * F(30, 5) + 4,
  ["The gap is 7 - 2 = 5 parts = 30 years.", "One part = 6 years.", "Anita now = 12."],
  "One part = 6, Anita = 12 now, 16 in four years.",
  "30 / 5 x 2 + 4 = 16.",
  ["Gave her present age.", "Gave her mother's age in four years.", "Gave one part only."])

Q(M, "The average of 20 numbers is 0. At most how many of them can be greater than 0?",
  ["19", "10", "0", "20"], 19,
  ["The 20 numbers add up to 0.", "One negative number can balance all the positive ones.", "So all but one can be positive."],
  "If 19 numbers are 1 each and one is -19, the sum is 0.\nAll 20 cannot be positive, so the most is 19.",
  "Any positive total can be cancelled by a single large negative number.",
  ["Thought positives and negatives must be equal in number.", "Thought an average of 0 means every number is 0.", "Forgot that at least one must be negative or zero."])

Q(M, "The present ages of three friends are in the ratio 4:7:9. Eight years ago, their ages added up to 56. How old is the eldest now?",
  ["36 years", "25.2 years", "28 years", "44 years"], 9 * F(56 + 24, 20),
  ["Eight years ago each was 8 younger: total now = 56 + 24 = 80.", "20 parts = 80, one part = 4.", "Eldest = 9 parts."],
  "Total now = 80. One part = 4.\nEldest = 36 years.",
  "Add 8 years for each of the three before sharing in 4:7:9.",
  ["Shared the old total 56 in the present ratio.", "Gave the middle friend's age.", "Added 8 to the right answer."])

# ---------------------------------------------------------------------------------------------------------- hard

Q(H, "The average weight of A, B and C is 84 kg. When D joins, the average becomes 80 kg. E, who is 3 kg heavier than D, then replaces A, and the average of B, C, D and E is 79 kg. What does A weigh?",
  ["75 kg", "68 kg", "71 kg", "84 kg"], 75,
  ["A + B + C = 252, and with D the total is 320, so D = 68.", "E = 71.", "B + C + D + E = 316."],
  "D = 320 - 252 = 68, E = 71.\nB + C = 316 - 68 - 71 = 177.\nA = 252 - 177 = 75 kg.",
  "Replacing A by E lowered the four-person total by 4 x 1 = 4 kg, so A = E + 4 = 75.",
  ["Gave D's weight.", "Gave E's weight.", "Took A to be the first average."])

Q(H, "The average of 13 results is 60. The first seven average 57 and the last seven average 64. What is the seventh result?",
  ["67", "60.5", "60", "7"], 7 * 57 + 7 * 64 - 13 * 60,
  ["The seventh result is in both groups.", "First seven = 399, last seven = 448.", "Seventh = 847 - 780."],
  "Seventh = 399 + 448 - 780 = 67.",
  "Both sevens counted the middle result twice; the surplus over the full total is that result.",
  ["Averaged 57 and 64.", "Gave the overall average.", "Gave the gap between the two averages."])

Q(H, "A batter averages 32 runs over 21 innings. How many runs must he score in the next innings to raise his average by 4?",
  ["120", "36", "116", "128"], 22 * 36 - 21 * 32,
  ["New average 36 over 22 innings.", "Runs needed in all = 792.", "Runs so far = 672."],
  "Needed = 22 x 36 - 21 x 32 = 792 - 672 = 120.",
  "New average + 4 x old innings = 36 + 84 = 120.",
  ["Thought scoring the new average is enough.", "Added 84 to the old average, not the new one.", "Multiplied the old average by 4."])

Q(H, "A spinner's bowling average is 12.4 runs per wicket. In his next match he takes 5 wickets for 26 runs, and his average falls by 0.4. How many wickets had he taken before this match?",
  ["85", "90", "34", "65"], 85,
  ["Let him have w wickets before: runs = 12.4w.", "12.4w + 26 = 12(w + 5).", "0.4w = 34."],
  "12.4w + 26 = 12w + 60, so 0.4w = 34 and w = 85.",
  "At the new average, 5 wickets 'cost' 60 runs; he gave 34 fewer, which lowered the average by 0.4 per old wicket: 34 / 0.4 = 85.",
  ["Gave the wickets after the match.", "Stopped at 0.4w = 34.", "Divided the 26 runs by 0.4."])

Q(H, "At their wedding, the average age of a couple was 23. Five years later, the average age of the couple and their one child is 20. How old is the child?",
  ["4 years", "14 years", "20 years", "10 years"], 3 * 20 - (46 + 10),
  ["The couple totalled 46 at the wedding.", "Five years later they total 56.", "Family total = 3 x 20 = 60."],
  "Child = 60 - 56 = 4 years.",
  "Both parents age 5 years each; the family total is 60.",
  ["Forgot that the parents also aged.", "Took the child as the family average.", "Added the 5 years once instead of for each parent."])

Q(H, "The present ages of Ram, Shyam and Tara add up to 90. Six years ago their ages were in the ratio 1:2:3. How old is Tara now?",
  ["42 years", "45 years", "36 years", "48 years"], 3 * F(90 - 18, 6) + 6,
  ["Six years ago the total was 90 - 18 = 72.", "Share 72 in 1:2:3: 12, 24, 36.", "Add 6 to Tara's."],
  "Total six years ago = 72; ages then 12, 24, 36.\nTara now = 42.",
  "Remove 6 years from each before using the old ratio.",
  ["Shared today's total in the old ratio.", "Gave Tara's age six years ago.", "Added 6 twice."])

Q(H, "Ramesh's father is 32 years older than Ramesh's younger brother. Ramesh is 6 years older than that brother, and their mother is 3 years younger than their father. How old was the mother when Ramesh was born?",
  ["23 years", "29 years", "26 years", "35 years"], 32 - 6 - 3,
  ["The father is 32 - 6 = 26 years older than Ramesh.", "So the father was 26 when Ramesh was born.", "The mother is 3 years younger."],
  "Father - Ramesh = 32 - 6 = 26.\nMother - Ramesh = 26 - 3 = 23.",
  "32 - 6 - 3 = 23.",
  ["Left out the 6 years between the brothers.", "Gave the father's age at Ramesh's birth.", "Added the 3 years instead of taking them away."])

Q(H, "A startup has 24 employees with an average monthly pay of ₹18,000. One employee earning ₹48,000 leaves, and two new employees join at ₹18,000 each. What is the new average pay?",
  ["₹16,800", "₹18,000", "₹16,000", "₹17,500"], F(24 * 18000 - 48000 + 2 * 18000, 25),
  ["Old total = 4,32,000.", "New total = 4,32,000 - 48,000 + 36,000 = 4,20,000.", "Now there are 25 people."],
  "New total = 4,20,000 over 25 people.\nAverage = ₹16,800.",
  "Track the total and the head count separately.",
  ["Thought new joiners at the old average keep it unchanged, ignoring the high earner who left.", "Removed the leaver and divided by 24, forgetting the joiners.", "Divided the new total by 24 instead of 25."])

Q(H, "The average age of an 8-member housing society committee is the same today as it was 4 years ago, because an old member was replaced by a younger one. How much younger is the new member than the one replaced?",
  ["32 years", "4 years", "8 years", "28 years"], 8 * 4,
  ["In 4 years, the committee's total age would rise by 8 x 4.", "The replacement cancelled that rise.", "So the new member is 32 years younger."],
  "Rise without replacement = 8 x 4 = 32 years.\nThe new member is 32 years younger.",
  "Count x years passed.",
  ["Took only the 4 years.", "Took only the number of members.", "Took 4 x 7, leaving out the replaced member's own seat."])

Q(H, "The present ages of Pallavi and Qadir are in the ratio 5:7. Eight years from now the ratio will be 7:9. How old is Qadir now?",
  ["28 years", "20 years", "36 years", "4 years"], 28,
  ["Ages 5x and 7x.", "(5x + 8) / (7x + 8) = 7/9.", "45x + 72 = 49x + 56."],
  "4x = 16, x = 4.\nQadir = 28 years.",
  "Check: 20 and 28 become 28 and 36, which is 7:9.",
  ["Gave Pallavi's age.", "Gave Qadir's age in eight years.", "Stopped at x."])

Q(H, "The average age of A and B is 30, of B and C is 35, and of A and C is 25. How old is B?",
  ["40 years", "30 years", "20 years", "90 years"], 40,
  ["A + B = 60, B + C = 70, A + C = 50.", "Adding: 2(A + B + C) = 180, so A + B + C = 90.", "B = 90 - (A + C)."],
  "A + B + C = 90.\nB = 90 - 50 = 40 years.",
  "B = (A + B) + (B + C) - (A + B + C) = 60 + 70 - 90 = 40.",
  ["Averaged the three averages.", "Gave A's age.", "Gave the total of all three."])

Q(H, "A cricket team of 11 has a captain aged 26 and a wicket-keeper 3 years older. Leaving out these two, the average age of the other nine is one year less than the team's average. What is the team's average age?",
  ["23 years", "22 years", "27.5 years", "24 years"], 23,
  ["Let the team average be A: total 11A.", "11A - 26 - 29 = 9(A - 1).", "2A = 46."],
  "11A - 55 = 9A - 9, so A = 23.",
  "The nine are each 1 below A (9 years short); the two must be 9 above together: 55 = 2A + 9, A = 23.",
  ["Gave the other nine's average.", "Averaged the captain's and keeper's ages.", "Took the wicket-keeper as 3 years younger."])

Q(H, "Aditi averages 68 in her first 5 unit tests. What must she average in the next 2 tests to bring her overall average for all 7 to 72?",
  ["82", "76", "164", "80"], F(7 * 72 - 5 * 68, 2),
  ["Needed for 7 tests = 504.", "First 5 = 340.", "Next 2 must make 164."],
  "Next two total = 504 - 340 = 164.\nAverage needed = 82.",
  "She is 4 short in each of 5 tests (20 in all); the two tests must cover 72 + 20/2 = 82.",
  ["Added only the 4-mark gap to 72.", "Gave the total of the two tests, not their average.", "Added 8 to 72 without working it out."])

Q(H, "A father is 3 times as old as his son. In 15 years, he will be twice as old as his son. How old was the father when the son was born?",
  ["30 years", "45 years", "15 years", "60 years"], 30,
  ["Son s, father 3s.", "3s + 15 = 2(s + 15).", "s = 15."],
  "s = 15, father 45.\nAt the son's birth the father was 45 - 15 = 30.",
  "The age gap is 2s and also s + 15, so s = 15 and the gap is 30.",
  ["Gave the father's present age.", "Gave the son's present age.", "Gave the father's age in 15 years."])

Q(H, "Three children average 12 years. With their parents, the family of five averages 22 years. The father is 4 years older than the mother. How old is the mother?",
  ["35 years", "39 years", "37 years", "25 years"], F(5 * 22 - 3 * 12 - 4, 2),
  ["Family total = 110; children total = 36.", "Parents total = 74.", "Mother = (74 - 4) / 2."],
  "Parents = 110 - 36 = 74.\nMother = (74 - 4) / 2 = 35 years.",
  "Smaller of two numbers = (sum - difference) / 2.",
  ["Gave the father's age.", "Split the parents' 74 equally.", "Used 5 x 12 for the children's total."])

Q(H, "Six years from now, a mother will be twice as old as her daughter. Six years ago, she was four times as old. How old is the mother now?",
  ["30 years", "12 years", "36 years", "24 years"], 30,
  ["Mother m, daughter d: m + 6 = 2(d + 6), m - 6 = 4(d - 6).", "From the first, m = 2d + 6.", "2d + 6 - 6 = 4d - 24."],
  "2d = 4d - 24, so d = 12 and m = 30.\nCheck: in six years 36 and 18; six years ago 24 and 6.",
  "The gap m - d is the same then and now: d + 6 = 3(d - 6) gives d = 12.",
  ["Gave the daughter's age.", "Gave the mother's age six years from now.", "Gave the mother's age six years ago."])

Q(H, "A batter averages 50 over 40 innings. Her highest score is 172 more than her lowest. Leaving out those two innings, her average is 48. What is her highest score?",
  ["174", "172", "176", "2"], F(40 * 50 - 38 * 48 + 172, 2),
  ["Total = 2,000; other 38 innings = 1,824.", "Highest + lowest = 176.", "Highest - lowest = 172."],
  "H + L = 176, H - L = 172.\nH = 174, L = 2.",
  "Larger = (sum + difference) / 2.",
  ["Took the difference as the highest score.", "Gave the sum of the two scores.", "Gave the lowest score."])

Q(H, "Aman is twice as old as Bela was when Aman was as old as Bela is now. Aman is 40. How old is Bela?",
  ["30 years", "20 years", "35 years", "25 years"], 30,
  ["Let Bela be b; the age gap is 40 - b.", "When Aman was b, Bela was b - (40 - b) = 2b - 40.", "40 = 2(2b - 40)."],
  "40 = 4b - 80, so b = 30.\nCheck: gap 10; when Aman was 30, Bela was 20, and 40 = 2 x 20.",
  "Try the options with the gap: Bela 30 means a gap of 10.",
  ["Took Bela as half of Aman's present age.", "Took the gap as 5 years.", "Took the gap as 15 years."])

Q(H, "The average of a group of numbers is 40. When 5 numbers averaging 52 are added, the average becomes 43. How many numbers were in the group at first?",
  ["15", "20", "9", "5"], 15,
  ["Let there be n numbers: 40n + 260 = 43(n + 5).", "40n + 260 = 43n + 215.", "3n = 45."],
  "n = 15.",
  "The new 5 are 9 above the new average (45 extra); the old n are 3 below it, so 3n = 45.",
  ["Gave the count after adding the 5 numbers.", "Divided the 45 by 5 instead of by 3.", "Gave the number of numbers added."])

Q(H, "The average of 15 consecutive integers is 37. What is the average of the first five of them?",
  ["32", "37", "30", "34"], F(30 + 31 + 32 + 33 + 34, 5),
  ["The middle (8th) number is 37.", "The numbers run from 30 to 44.", "The first five are 30 to 34."],
  "Numbers 30..44. First five: 30, 31, 32, 33, 34; average 32.",
  "The 3rd number is the average of the first five: 37 - 5 = 32.",
  ["Gave the average of all fifteen.", "Gave the smallest number.", "Gave the fifth number."])
