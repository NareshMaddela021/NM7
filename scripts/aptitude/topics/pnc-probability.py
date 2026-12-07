"""Permutations, combinations and probability: 40 easy, 40 medium, 20 hard.

Every question is written with the right option first; the builder's --balance spreads the answers.
Checks count by formula or, where it helps, by listing every case with itertools.
"""

from fractions import Fraction as F
from itertools import combinations, permutations, product
from math import comb, factorial, perm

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


def arrangements(word):
    return len(set(permutations(word)))


DICE2 = list(product(range(1, 7), repeat=2))
DICE3 = list(product(range(1, 7), repeat=3))
DECK = [(r, s) for r in range(1, 14) for s in "SHDC"]  # 1 = ace, 11-13 = face cards; S, C black; H, D red


def prob(cases, ok):
    cases = list(cases)
    return F(sum(1 for c in cases if ok(c)), len(cases))


# ---------------------------------------------------------------------------------------------------------------- easy

Q("easy",
  "In how many different ways can the letters of the word **DELHI** be arranged?",
  ["120", "24", "3125", "60"],
  lambda: arrangements("DELHI"),
  ["All five letters are different.", "The first place has 5 choices, the next 4, and so on.", "5 x 4 x 3 x 2 x 1."],
  "5 different letters: 5! = 120 arrangements.",
  "n different things in a row: n!.",
  ["Worked out 4! as if one letter were fixed.",
   "Allowed letters to repeat (5^5).",
   "Divided by 2 as if a letter were repeated."])

Q("easy",
  "Two class representatives (with the same role) are to be chosen from 10 students. In how many ways can this be "
  "done?",
  ["45", "90", "20", "100"],
  "comb(10, 2)",
  ["The two posts are the same, so order does not matter.", "This is a selection: 10C2.", "10 x 9 / 2."],
  "10C2 = 10 x 9 / 2 = 45.",
  "Same role means combination, not permutation.",
  ["Counted ordered pairs (10P2), though the roles are the same.",
   "Multiplied 10 by 2.",
   "Allowed the same student twice (10 x 10)."])

Q("easy",
  "A residents' welfare club of 8 members must choose a president and a secretary (different people). In how many "
  "ways can this be done?",
  ["56", "28", "64", "16"],
  "perm(8, 2)",
  ["The two posts are different, so order matters.", "President: 8 choices. Secretary: 7 choices.", "8 x 7."],
  "8P2 = 8 x 7 = 56.",
  "Different posts: multiply choices one post at a time.",
  ["Used a combination, ignoring that the posts differ.",
   "Let one person hold both posts (8 x 8).",
   "Multiplied 8 by 2."])

Q("easy",
  "A coin is tossed twice. What is the probability that both tosses show heads?",
  ["1/4", "1/2", "1/3", "3/4"],
  lambda: prob(product("HT", repeat=2), lambda c: c == ("H", "H")),
  ["List all outcomes: HH, HT, TH, TT.", "Only one of them is HH.", "1 out of 4."],
  "Outcomes: HH, HT, TH, TT. Favourable: HH. P = 1/4.",
  "Independent tosses: 1/2 x 1/2 = 1/4.",
  ["Gave the chance of heads on one toss.",
   "Counted HT and TH as one outcome, giving 3 outcomes.",
   "Found the chance of at least one head."])

Q("easy",
  "A fair die is rolled once. What is the probability of getting a number **greater than 4**?",
  ["1/3", "1/2", "2/3", "1/6"],
  lambda: prob(range(1, 7), lambda x: x > 4),
  ["Which faces are greater than 4?", "Only 5 and 6.", "2 out of 6."],
  "Favourable: 5, 6. P = 2/6 = 1/3.",
  "Count favourable faces over 6.",
  ["Included 4 (read 'greater than' as 'at least').",
   "Found the chance of 4 or less.",
   "Counted only the 6."])

Q("easy",
  "Two dice are rolled together. What is the probability that the total is **7**?",
  ["1/6", "1/12", "7/36", "1/11"],
  lambda: prob(DICE2, lambda d: sum(d) == 7),
  ["There are 36 outcomes.", "Pairs adding to 7: (1,6), (2,5), (3,4) and their reverses.", "6 out of 36."],
  "Favourable: (1,6),(6,1),(2,5),(5,2),(3,4),(4,3) = 6.\nP = 6/36 = 1/6.",
  "Total 7 is the most likely total: 6 ways out of 36.",
  ["Counted (1,6) and (6,1) as one outcome: 3/36.",
   "Took the total itself as the number of ways.",
   "Treated the 11 totals 2 to 12 as equally likely."])

Q("easy",
  "One card is drawn from a well-shuffled pack of 52 cards. What is the probability that it is a **king**?",
  ["1/13", "1/52", "4/13", "1/4"],
  lambda: prob(DECK, lambda c: c[0] == 13),
  ["How many kings are in a pack?", "4 kings, one of each suit.", "4 out of 52."],
  "P = 4/52 = 1/13.",
  "One rank out of 13 ranks.",
  ["Counted only one king.",
   "Divided 4 kings by 13 cards of a suit.",
   "Gave the chance of one particular suit."])

Q("easy",
  "One card is drawn from a pack of 52. What is the probability that it is a **red face card** (jack, queen or king)?",
  ["3/26", "3/13", "1/26", "6/13"],
  lambda: prob(DECK, lambda c: c[0] >= 11 and c[1] in "HD"),
  ["There are 12 face cards in all.", "Half of them are red.", "6 out of 52."],
  "Red face cards: J, Q, K of hearts and diamonds = 6.\nP = 6/52 = 3/26.",
  "3 face cards x 2 red suits = 6.",
  ["Counted all 12 face cards, red and black.",
   "Counted only the two red kings.",
   "Divided 6 by 13 instead of 52."])

Q("easy",
  "A jar has 5 mango toffees and 3 orange toffees. Without looking, Riya picks one. What is the probability that it "
  "is orange?",
  ["3/8", "3/5", "5/8", "1/2"],
  "F(3, 8)",
  ["Total toffees = 8.", "Orange toffees = 3.", "Favourable over total."],
  "P(orange) = 3/8.",
  "Count over the whole jar, not over the other flavour.",
  ["Divided orange by mango (3/5) instead of by the total.",
   "Gave the chance of mango.",
   "Treated the two flavours as equally likely."])

Q("easy",
  "A child has five letter tiles spelling **APPLE**. How many different five-letter strings can she lay out using all the tiles?",
  ["60", "120", "30", "24"],
  lambda: arrangements("APPLE"),
  ["There are 5 letters, but P comes twice.", "Start with 5! and remove the repeats.", "5! / 2!."],
  "5! / 2! = 120 / 2 = 60.",
  "Divide by the factorial of each repeated letter's count.",
  ["Ignored the repeated P.",
   "Divided by 4 instead of 2.",
   "Treated PP as a single letter (4!)."])

Q("easy",
  "At a farewell party, each of 12 friends shakes hands once with every other friend. How many handshakes take place?",
  ["66", "132", "144", "78"],
  "comb(12, 2)",
  ["A handshake needs 2 people, and order does not matter.", "12C2.", "12 x 11 / 2."],
  "12C2 = 66 handshakes.",
  "n people: n(n - 1)/2 handshakes.",
  ["Counted each handshake twice (12 x 11).",
   "Let each person shake hands with all 12, themselves included.",
   "Worked out 13C2 by counting 13 people."])

Q("easy",
  "How many diagonals does a hexagon (6 sides) have?",
  ["9", "15", "6", "18"],
  "comb(6, 2) - 6",
  ["Joining any 2 corners gives a side or a diagonal.", "6C2 = 15 lines in all.", "Remove the 6 sides."],
  "6C2 - 6 = 15 - 6 = 9.",
  "Diagonals = n(n - 3)/2 = 6 x 3/2 = 9.",
  ["Counted all lines, sides included.",
   "Gave the number of sides.",
   "Forgot to halve n(n - 3)."])

Q("easy",
  "How many 3-digit numbers can be formed from the digits 1, 2, 3, 4 and 5 if no digit is repeated?",
  ["60", "125", "10", "15"],
  "perm(5, 3)",
  ["Fill hundreds, tens and units in turn.", "5 choices, then 4, then 3.", "5 x 4 x 3."],
  "5 x 4 x 3 = 60.",
  "5P3 = 60.",
  ["Allowed repeated digits (5^3).",
   "Chose the digits without arranging them (5C3).",
   "Multiplied 5 by 3."])

Q("easy",
  "A suitcase lock has 3 rings, each with the digits 0 to 9. How many different codes are possible?",
  ["1000", "720", "30", "999"],
  "10 ** 3",
  ["Each ring can show any of 10 digits.", "Digits may repeat.", "10 x 10 x 10."],
  "10 x 10 x 10 = 1000 codes (000 to 999).",
  "Repetition allowed: 10^3.",
  ["Did not allow repeated digits.",
   "Multiplied 10 by 3.",
   "Left out 000 as a code."])

Q("easy",
  "Arjun has 4 shirts, 3 trousers and 2 pairs of shoes. How many different outfits (one of each) can he wear?",
  ["24", "9", "12", "48"],
  "4 * 3 * 2",
  ["Each choice is made independently.", "Multiply the choices.", "4 x 3 x 2."],
  "4 x 3 x 2 = 24 outfits.",
  "Fundamental counting principle: multiply.",
  ["Added the choices instead of multiplying.",
   "Left out the shoes.",
   "Counted each shoe of a pair separately."])

Q("easy",
  "There are 3 buses from Hyderabad to Vijayawada and 4 trains from Vijayawada to Chennai. In how many ways can a "
  "person travel from Hyderabad to Chennai through Vijayawada?",
  ["12", "7", "24", "81"],
  "3 * 4",
  ["The journey has two legs, one after the other.", "Any bus can be followed by any train.", "3 x 4."],
  "3 x 4 = 12 ways.",
  "'And then' means multiply.",
  ["Added the options (that is for 'either / or').",
   "Doubled the answer for a return trip that was not asked.",
   "Raised 3 to the power 4."])

Q("easy",
  "In how many ways can 5 people sit around a round dining table?",
  ["24", "120", "12", "60"],
  "factorial(4)",
  ["Around a table, rotating everyone gives the same seating.", "Fix one person and arrange the rest.", "4!."],
  "(5 - 1)! = 4! = 24.",
  "Circular arrangements of n: (n - 1)!.",
  ["Treated it as a straight row (5!).",
   "Also divided by 2, as for a necklace that can be flipped.",
   "Halved 5! for no reason."])

Q("easy",
  "A coin is tossed 3 times. What is the probability of getting **at least one head**?",
  ["7/8", "1/8", "3/8", "1/2"],
  lambda: prob(product("HT", repeat=3), lambda c: "H" in c),
  ["Easier: find the chance of no heads at all.", "No heads means TTT: 1/8.", "1 - 1/8."],
  "P(no head) = 1/8. P(at least one) = 1 - 1/8 = 7/8.",
  "'At least one' = 1 - P(none).",
  ["Gave the chance of no heads.",
   "Gave the chance of exactly one head.",
   "Used the chance of a head on one toss."])

Q("easy",
  "If nC2 = 28, what is n?",
  ["8", "7", "14", "56"],
  lambda: next(n for n in range(2, 100) if comb(n, 2) == 28),
  ["nC2 = n(n - 1)/2.", "n(n - 1) = 56.", "Which two consecutive numbers multiply to 56?"],
  "n(n - 1) = 56 = 8 x 7, so n = 8.",
  "Try n: 8C2 = 28.",
  ["Solved n(n + 1)/2 = 28 instead.",
   "Halved 28.",
   "Doubled 28 (that is n(n - 1), not n)."])

Q("easy",
  "A quiz team needs 2 boys and 1 girl. There are 6 boys and 4 girls to choose from. How many teams are possible?",
  ["60", "19", "120", "24"],
  "comb(6, 2) * comb(4, 1)",
  ["Choose the boys and the girl separately.", "Boys: 6C2 = 15. Girl: 4C1 = 4.", "Multiply."],
  "6C2 x 4C1 = 15 x 4 = 60.",
  "Separate groups: multiply the selections.",
  ["Added the two selections.",
   "Chose any 3 from all 10, ignoring the mix.",
   "Chose only 1 boy."])

Q("easy",
  "A committee of 3 is to be formed from 5 men and 4 women. In how many ways can it consist of **women only**?",
  ["4", "84", "10", "24"],
  "comb(4, 3)",
  ["Only the 4 women can be chosen.", "Choose 3 of 4.", "4C3."],
  "4C3 = 4.",
  "Leaving one woman out decides the committee: 4 ways.",
  ["Counted all committees from 9 people.",
   "Counted men-only committees.",
   "Arranged the women in order (4P3)."])

Q("easy",
  "In a game of Ludo, two dice are rolled. What is the probability that the total is **10**?",
  ["1/12", "1/18", "1/6", "5/18"],
  lambda: prob(DICE2, lambda d: sum(d) == 10),
  ["36 outcomes in all.", "Total 10: (4,6), (6,4), (5,5).", "3 out of 36."],
  "Favourable = 3. P = 3/36 = 1/12.",
  "(5,5) counts once; (4,6) and (6,4) count separately.",
  ["Counted (4,6) and (6,4) as one outcome.",
   "Counted totals of 10 or more.",
   "Took the total 10 as the number of ways."])

Q("easy",
  "A letter is picked at random from the seven letters of the word **KOLKATA**. What is the probability that it is a "
  "vowel?",
  ["3/7", "2/7", "4/7", "2/5"],
  "F(3, 7)",
  ["Write out the letters: K, O, L, K, A, T, A.", "Vowels: O, A, A.", "3 out of 7."],
  "Vowels O, A, A = 3 of 7 letters. P = 3/7.",
  "Count repeated letters each time they appear.",
  ["Counted the different vowels only (O and A).",
   "Gave the chance of a consonant.",
   "Used the 5 different letters instead of all 7."])

Q("easy",
  "The odds in favour of a team winning a match are **3:5**. What is the probability that it wins?",
  ["3/8", "3/5", "5/8", "1/4"],
  "F(3, 8)",
  ["Odds 3:5 means 3 favourable for every 5 unfavourable.", "Total = 3 + 5.", "3 out of 8."],
  "P(win) = 3 / (3 + 5) = 3/8.",
  "Odds a:b in favour gives a/(a + b).",
  ["Read the odds 3:5 straight as the fraction 3/5.",
   "Gave the chance of losing.",
   "Took the difference 5 - 3 = 2 as favourable out of 8."])

Q("easy",
  "The weather report says the chance of rain in Mumbai tomorrow is **0.35**. What is the chance that it does not "
  "rain?",
  ["0.65", "0.35", "0.5", "1.35"],
  "1 - F(35, 100)",
  ["Rain and no rain together have probability 1.", "1 - 0.35.", "0.65."],
  "P(no rain) = 1 - 0.35 = 0.65.",
  "Complement rule: P(not A) = 1 - P(A).",
  ["Repeated the chance of rain.",
   "Treated rain and no rain as equally likely.",
   "Added instead of subtracting (a probability cannot exceed 1)."])

Q("easy",
  "In a 100 m race with 10 runners, in how many ways can the gold, silver and bronze medals be given?",
  ["720", "120", "1000", "30"],
  "perm(10, 3)",
  ["The medals are different, so order matters.", "Gold: 10, silver: 9, bronze: 8.", "10 x 9 x 8."],
  "10P3 = 720.",
  "Ranked places: permutation.",
  ["Used a combination, ignoring that the medals differ.",
   "Let one runner win more than one medal.",
   "Multiplied 10 by 3."])

Q("easy",
  "How many straight lines can be drawn through 8 points, no three of which lie on a line?",
  ["28", "56", "8", "64"],
  "comb(8, 2)",
  ["Two points fix a line.", "Order of the two points does not matter.", "8C2."],
  "8C2 = 28.",
  "Lines from n points (no 3 in a line) = nC2.",
  ["Counted each line twice (8P2).",
   "Drew one line per point.",
   "Squared 8."])

Q("easy",
  "How many triangles can be formed by joining 7 points on a circle?",
  ["35", "210", "21", "343"],
  "comb(7, 3)",
  ["Three points make a triangle.", "No three points on a circle are in a line.", "7C3."],
  "7C3 = 35.",
  "Triangles = nC3.",
  ["Counted ordered triples (7P3).",
   "Counted pairs (7C2), which give lines.",
   "Cubed 7."])

Q("easy",
  "How many 4-letter codes can be made from the letters A, B, C, D, E and F if no letter is repeated?",
  ["360", "1296", "15", "24"],
  "perm(6, 4)",
  ["Fill 4 places in order.", "6, then 5, then 4, then 3 choices.", "6 x 5 x 4 x 3."],
  "6P4 = 360.",
  "Ordered, no repetition: nPr.",
  ["Allowed repeated letters (6^4).",
   "Chose the letters without arranging (6C4).",
   "Only arranged 4 letters (4!)."])

Q("easy",
  "A UPI PIN has 4 digits. If the first digit cannot be 0 and digits may repeat, how many PINs are possible?",
  ["9000", "10000", "4536", "5040"],
  "9 * 10 ** 3",
  ["The first digit has 9 choices (1 to 9).", "Each other digit has 10 choices.", "9 x 10 x 10 x 10."],
  "9 x 10^3 = 9,000.",
  "All 4-digit strings minus those starting with 0: 10,000 - 1,000.",
  ["Allowed 0 as the first digit.",
   "Did not allow repeated digits (9 x 9 x 8 x 7).",
   "Did not allow repeats and allowed a leading 0 (10P4)."])

Q("easy",
  "A card is drawn from a pack of 52. What is the probability that it is a **spade or an ace**?",
  ["4/13", "17/52", "1/52", "1/4"],
  lambda: prob(DECK, lambda c: c[1] == "S" or c[0] == 1),
  ["13 spades and 4 aces.", "The ace of spades is in both groups.", "13 + 4 - 1 = 16."],
  "P = (13 + 4 - 1)/52 = 16/52 = 4/13.",
  "P(A or B) = P(A) + P(B) - P(A and B).",
  ["Counted the ace of spades twice.",
   "Counted only the ace of spades.",
   "Counted only the spades."])

Q("easy",
  "A box of 20 bulbs has 4 defective ones. One bulb is picked at random. What is the probability that it works?",
  ["4/5", "1/5", "1/4", "1/2"],
  "F(16, 20)",
  ["Working bulbs = 20 - 4.", "16 working bulbs.", "16 out of 20."],
  "P(good) = 16/20 = 4/5.",
  "1 - P(defective) = 1 - 4/20.",
  ["Gave the chance of a defective bulb.",
   "Divided defective by good (4/16).",
   "Treated good and defective as equally likely."])

Q("easy",
  "In how many distinct orders can the seven letters of **CRICKET** be written on a scoreboard banner?",
  ["2520", "5040", "1260", "720"],
  lambda: arrangements("CRICKET"),
  ["7 letters, and C appears twice.", "7! / 2!.", "5040 / 2."],
  "7! / 2! = 2520.",
  "Divide by the factorial of each repeat count.",
  ["Ignored the repeated C.",
   "Divided by 4 instead of 2.",
   "Dropped one C and arranged 6 letters."])

Q("easy",
  "A number is picked at random from 1 to 20. What is the probability that it is a multiple of 3 or of 5?",
  ["9/20", "1/2", "3/10", "1/5"],
  lambda: prob(range(1, 21), lambda x: x % 3 == 0 or x % 5 == 0),
  ["Multiples of 3: 6 numbers. Multiples of 5: 4 numbers.", "15 is in both lists.", "6 + 4 - 1 = 9."],
  "Multiples of 3: 3, 6, 9, 12, 15, 18. Of 5: 5, 10, 15, 20.\nUnion = 9 numbers. P = 9/20.",
  "Add the two lists, then take away the overlap.",
  ["Counted 15 twice.",
   "Counted only multiples of 3.",
   "Counted only multiples of 5."])

Q("easy",
  "A pizza shop offers 5 different toppings. A customer may choose any number of toppings, including none. How many "
  "different pizzas are possible?",
  ["32", "31", "120", "25"],
  "2 ** 5",
  ["Each topping is either on or off.", "2 choices for each of 5 toppings.", "2^5."],
  "2^5 = 32 (including the plain pizza).",
  "Subsets of n things: 2^n.",
  ["Left out the pizza with no toppings.",
   "Arranged the toppings in order (5!).",
   "Squared 5."])

Q("easy",
  "Two coins are tossed together. What is the probability of getting **exactly one head**?",
  ["1/2", "1/3", "1/4", "3/4"],
  lambda: prob(product("HT", repeat=2), lambda c: c.count("H") == 1),
  ["Outcomes: HH, HT, TH, TT.", "Exactly one head: HT and TH.", "2 out of 4."],
  "P = 2/4 = 1/2.",
  "HT and TH are different outcomes.",
  ["Treated HT and TH as one outcome, giving 3 outcomes.",
   "Counted only HT.",
   "Found the chance of at least one head."])

Q("easy",
  "In how many ways can 3 boys and 2 girls stand in a row for a photo if the 2 girls must stand together?",
  ["48", "24", "120", "72"],
  "factorial(4) * 2",
  ["Tie the 2 girls together as one unit.", "Now arrange 4 units: 4!.", "The girls can swap within their unit."],
  "4! x 2! = 24 x 2 = 48.",
  "Glue the group, arrange the units, then arrange inside the group.",
  ["Forgot the two girls can swap places.",
   "Ignored the condition (5!).",
   "Counted the cases where the girls are apart."])

Q("easy",
  "A two-digit number is chosen at random. What is the probability that it is divisible by 10?",
  ["1/10", "1/9", "9/100", "9/89"],
  lambda: prob(range(10, 100), lambda x: x % 10 == 0),
  ["Two-digit numbers run from 10 to 99: 90 numbers.", "Multiples of 10 among them: 10, 20, ..., 90.",
   "9 out of 90."],
  "P = 9/90 = 1/10.",
  "Count both ends: 99 - 10 + 1 = 90.",
  ["Counted 100 as a two-digit multiple of 10.",
   "Used 100 numbers in all.",
   "Counted 99 - 10 = 89 numbers, missing one end."])

Q("easy",
  "In how many ways can 6 different sweets be given to 6 children, one sweet each?",
  ["720", "36", "46656", "21"],
  "factorial(6)",
  ["The first child has 6 choices, the next 5, and so on.", "No sweet is given twice.", "6!."],
  "6! = 720.",
  "Matching n things to n people one-to-one: n!.",
  ["Multiplied 6 by 6.",
   "Let a sweet go to more than one child (6^6).",
   "Added 6 + 5 + 4 + 3 + 2 + 1."])

Q("easy",
  "A card is drawn from a pack of 52. What is the probability that it is **not** a heart?",
  ["3/4", "1/4", "51/52", "12/13"],
  lambda: prob(DECK, lambda c: c[1] != "H"),
  ["13 cards are hearts.", "52 - 13 = 39 are not.", "39 out of 52."],
  "P = 39/52 = 3/4.",
  "1 - P(heart) = 1 - 1/4.",
  ["Gave the chance of a heart.",
   "Took away just one card.",
   "Treated one rank out of 13 as the heart."])

# -------------------------------------------------------------------------------------------------------------- medium

Q("medium",
  "What is the probability that a leap year, chosen at random, has **53 Sundays**?",
  ["2/7", "1/7", "53/366", "1/53"],
  "F(2, 7)",
  ["A leap year has 366 days = 52 weeks + 2 days.", "The 2 extra days are a pair of consecutive weekdays.",
   "In how many of the 7 possible pairs is there a Sunday?"],
  "Extra pairs: (Sun, Mon), (Mon, Tue), ..., (Sat, Sun). 2 of the 7 contain Sunday.\nP = 2/7.",
  "Leap year: 2 extra days, so 2/7. Ordinary year: 1 extra day, so 1/7.",
  ["Used an ordinary year's single extra day.",
   "Divided 53 by the number of days.",
   "Took 1 over the number of Sundays."],
  values=[F(2, 7), F(1, 7), F(53, 366), F(1, 53)])

Q("medium",
  "In how many ways can the letters of the word **LETTER** be arranged so that the two E's are together?",
  ["60", "120", "180", "240"],
  lambda: sum(1 for p in set(permutations("LETTER")) if "EE" in "".join(p)),
  ["Treat EE as one unit.", "Units: L, T, T, R, (EE) = 5 units with T twice.", "5! / 2!; the two E's are identical."],
  "5! / 2! = 60. Swapping the two E's gives nothing new.",
  "Glue the group, then divide for the repeated T.",
  ["Forgot to divide by 2! for the repeated T.",
   "Counted all arrangements of LETTER, ignoring the condition.",
   "Multiplied by 2 for swapping identical E's and ignored the repeated T."])

Q("medium",
  "A committee of 5 is to be chosen from 6 men and 4 women so that it has **at least 2 women**. In how many ways can "
  "this be done?",
  ["186", "246", "252", "336"],
  "comb(10, 5) - comb(6, 5) - comb(4, 1) * comb(6, 4)",
  ["Total committees: 10C5 = 252.", "Remove those with 0 women and with 1 woman.", "0 women: 6. 1 woman: 4 x 15 = 60."],
  "252 - 6 - 60 = 186.\n(Or 2W: 6 x 20 = 120, 3W: 4 x 15 = 60, 4W: 1 x 6 = 6; total 186.)",
  "Complement: total minus the cases with too few women.",
  ["Removed only the all-men committees.",
   "Ignored the condition.",
   "Picked 2 women first, then any 3 of the rest (counts some committees twice)."])

Q("medium",
  "Two dice are rolled. What is the probability that the **product** of the numbers is even?",
  ["3/4", "1/2", "1/4", "2/3"],
  lambda: prob(DICE2, lambda d: d[0] * d[1] % 2 == 0),
  ["A product is odd only when both numbers are odd.", "P(both odd) = 1/2 x 1/2 = 1/4.", "1 - 1/4."],
  "P(even product) = 1 - P(both odd) = 1 - 9/36 = 27/36 = 3/4.",
  "Even product = at least one even number.",
  ["Assumed half the products are even.",
   "Found the chance that both numbers are even.",
   "Treated odd-odd, odd-even and even-even as 3 equally likely cases (2 of 3 even), forgetting odd-even can happen two ways."])

Q("medium",
  "Two cards are drawn together from a pack of 52. What is the probability that both are kings?",
  ["1/221", "1/169", "1/26", "2/13"],
  "F(comb(4, 2), comb(52, 2))",
  ["Ways to pick 2 kings: 4C2 = 6.", "Ways to pick any 2 cards: 52C2 = 1326.", "6/1326."],
  "P = 4C2 / 52C2 = 6/1326 = 1/221.",
  "4/52 x 3/51 = 1/221.",
  ["Drew with replacement (1/13 x 1/13).",
   "Added the chances of a king on each draw (twice 4/52 over 2).",
   "Added 4/52 + 4/52."])

Q("medium",
  "A bag has 4 red, 5 green and 3 yellow balls. Two balls are drawn together. What is the probability that they are "
  "the same colour?",
  ["19/66", "1/3", "25/72", "19/132"],
  "F(comb(4, 2) + comb(5, 2) + comb(3, 2), comb(12, 2))",
  ["Total pairs: 12C2 = 66.", "Same-colour pairs: 4C2 + 5C2 + 3C2.", "6 + 10 + 3 = 19."],
  "P = 19/66.",
  "Add the same-colour pairs for each colour.",
  ["Assumed each of 3 colours is equally likely.",
   "Drew with replacement ((16 + 25 + 9)/144).",
   "Counted the pairs unordered but the total ordered."])

Q("medium",
  "Six friends sit around a round table. In how many ways can they sit if two of them, Ajay and Bina, must **not** sit "
  "next to each other?",
  ["72", "48", "120", "672"],
  "factorial(5) - 2 * factorial(4)",
  ["All circular seatings: 5! = 120.", "Seatings with Ajay and Bina together: treat them as one, 4! x 2 = 48.",
   "Take them away."],
  "120 - 48 = 72.",
  "Not together = total - together.",
  ["Gave the seatings where they are together.",
   "Gave all seatings, ignoring the condition.",
   "Used a straight row (6! = 720) for the total."])

Q("medium",
  "How many 3-digit numbers divisible by 5 can be formed from the digits 0, 1, 2, 3, 4, 5 if no digit is repeated?",
  ["36", "40", "20", "60"],
  lambda: sum(1 for p in permutations("012345", 3) if p[0] != "0" and p[2] in "05"),
  ["The number must end in 0 or 5.", "Ending in 0: 5 x 4 = 20.", "Ending in 5: the first digit cannot be 0 or 5: 4 x 4 = 16."],
  "Ends in 0: 20. Ends in 5: 16. Total = 36.",
  "Split by the last digit, because 0 also limits the first digit.",
  ["Allowed 0 as the first digit when the number ends in 5.",
   "Counted only the numbers ending in 0.",
   "Allowed digits to repeat."])

Q("medium",
  "A die is rolled twice. What is the probability of getting **at least one six**?",
  ["11/36", "1/3", "1/36", "25/36"],
  lambda: prob(DICE2, lambda d: 6 in d),
  ["Find the chance of no six first.", "No six: 5/6 x 5/6 = 25/36.", "1 - 25/36."],
  "P(at least one six) = 1 - 25/36 = 11/36.",
  "1 - P(none).",
  ["Added 1/6 + 1/6, counting (6, 6) twice.",
   "Found the chance of two sixes.",
   "Gave the chance of no six."])

Q("medium",
  "Kiran can solve a puzzle with probability 1/3 and Lata with probability 1/4, working independently. What is the "
  "probability that the puzzle gets solved?",
  ["1/2", "7/12", "1/12", "5/12"],
  "1 - F(2, 3) * F(3, 4)",
  ["The puzzle stays unsolved only if both fail.", "P(both fail) = 2/3 x 3/4 = 1/2.", "1 - 1/2."],
  "P(solved) = 1 - (2/3)(3/4) = 1 - 1/2 = 1/2.",
  "At least one succeeds = 1 - both fail.",
  ["Added the two chances, counting 'both solve' twice.",
   "Found the chance that both solve it.",
   "Found the chance that exactly one solves it."])

Q("medium",
  "In how many ways can 5 different prizes be given to 3 students, if a student may get any number of prizes?",
  ["243", "125", "60", "15"],
  "3 ** 5",
  ["Think prize by prize.", "Each prize can go to any of 3 students.", "3 x 3 x 3 x 3 x 3."],
  "3^5 = 243.",
  "Each of the 5 prizes picks a student: 3^5, not 5^3.",
  ["Raised the wrong number: 5^3.",
   "Gave at most one prize per student (5P3).",
   "Multiplied 5 by 3."])

Q("medium",
  "In how many arrangements of the letters of **INDIA** are the two I's **not** together?",
  ["36", "60", "24", "96"],
  lambda: sum(1 for p in set(permutations("INDIA")) if "II" not in "".join(p)),
  ["All arrangements: 5!/2! = 60.", "I's together: treat II as one unit, 4! = 24.", "Take them away."],
  "60 - 24 = 36.",
  "Not together = total - together.",
  ["Gave all arrangements.",
   "Gave the arrangements with the I's together.",
   "Forgot that the two I's are identical (120 - 24)."])

Q("medium",
  "A selector must pick 11 players from a squad of 15, and the captain must always be in the team. In how many ways "
  "can the team be picked?",
  ["1001", "1365", "364", "2002"],
  "comb(14, 10)",
  ["The captain's place is fixed.", "Choose the other 10 from the other 14.", "14C10 = 14C4."],
  "14C10 = 14C4 = 1001.",
  "Fix the must-have player, then choose from the rest.",
  ["Ignored the condition (15C11).",
   "Kept the captain out (14C11).",
   "Picked 9 more instead of 10 (14C9)."])

Q("medium",
  "A bag has 5 white and 3 black balls. Two balls are drawn one after the other without replacement. What is the "
  "probability that both are white?",
  ["5/14", "25/64", "5/8", "5/28"],
  "F(5, 8) * F(4, 7)",
  ["First draw white: 5/8.", "Then 4 white out of 7 left: 4/7.", "Multiply."],
  "P = 5/8 x 4/7 = 20/56 = 5/14.",
  "5C2 / 8C2 = 10/28.",
  ["Put the first ball back (5/8 x 5/8).",
   "Gave the chance for one draw only.",
   "Took ordered white pairs over unordered total pairs, halving wrongly."])

Q("medium",
  "A poster maker wants to rearrange the letters of **SUCCESS**. Counting only distinct-looking words, how many arrangements are there?",
  ["420", "5040", "840", "2520"],
  lambda: arrangements("SUCCESS"),
  ["7 letters: S three times, C twice.", "7! / (3! x 2!).", "5040 / 12."],
  "7! / (3! 2!) = 5040 / 12 = 420.",
  "Divide by the factorial of every repeat count.",
  ["Ignored all repeats.",
   "Divided only for the S's.",
   "Divided only for the C's."])

Q("medium",
  "Three volunteers are to be chosen from 8 students, but two of them, Ravi and Sita, refuse to work together. In how "
  "many ways can the volunteers be chosen?",
  ["50", "56", "20", "44"],
  "comb(8, 3) - comb(6, 1)",
  ["All selections: 8C3 = 56.", "Selections with both Ravi and Sita: the third from the other 6.", "56 - 6."],
  "56 - 6 = 50.",
  "Subtract the forbidden pairs together with each possible third person.",
  ["Ignored the condition.",
   "Left both Ravi and Sita out every time (6C3).",
   "Took away 12, counting each forbidden group twice."])

Q("medium",
  "A 3 by 3 grid of small squares is drawn (4 horizontal and 4 vertical lines). How many rectangles (squares included) "
  "are there in the grid?",
  ["36", "9", "14", "100"],
  "comb(4, 2) ** 2",
  ["A rectangle needs 2 horizontal and 2 vertical lines.", "4C2 ways for each.", "6 x 6."],
  "4C2 x 4C2 = 6 x 6 = 36.",
  "Rectangles in an m by n grid = (m+1)C2 x (n+1)C2.",
  ["Counted only the small squares.",
   "Counted only the squares (9 + 4 + 1).",
   "Used 5 lines each way."])

Q("medium",
  "Four coins are tossed together. What is the probability of getting **exactly two heads**?",
  ["3/8", "1/2", "1/4", "11/16"],
  lambda: prob(product("HT", repeat=4), lambda c: c.count("H") == 2),
  ["16 outcomes in all.", "Ways to choose which 2 coins show heads: 4C2 = 6.", "6 out of 16."],
  "P = 4C2 / 2^4 = 6/16 = 3/8.",
  "Exactly k heads in n tosses: nCk / 2^n.",
  ["Assumed half heads means probability 1/2.",
   "Counted only 4 arrangements of HHTT.",
   "Found the chance of at least two heads."])

Q("medium",
  "Two dice are rolled and at least one of them shows a 5. What is the probability that the total is 8?",
  ["2/11", "1/18", "1/6", "5/36"],
  lambda: F(sum(1 for d in DICE2 if 5 in d and sum(d) == 8), sum(1 for d in DICE2 if 5 in d)),
  ["Outcomes with at least one 5: 11 (not 12, since (5,5) is one outcome).", "Among them, total 8: (5,3) and (3,5).",
   "2 out of 11."],
  "Given set has 11 outcomes. Favourable: 2. P = 2/11.",
  "Conditional probability: shrink the sample space to the given outcomes.",
  ["Did not shrink the sample space (2/36).",
   "Counted (5,5) twice, giving 12 outcomes.",
   "Gave the chance of total 8 without the condition."])

Q("medium",
  "A card drawn from a pack of 52 is known to be red. What is the probability that it is a face card?",
  ["3/13", "3/26", "6/13", "1/13"],
  "F(6, 26)",
  ["Only the 26 red cards are possible now.", "Red face cards: 6.", "6 out of 26."],
  "P = 6/26 = 3/13.",
  "Given red, count within the red cards only.",
  ["Did not use the condition (6/52).",
   "Counted all 12 face cards over the 26 red cards.",
   "Counted only the red kings."])

Q("medium",
  "How many 4-digit numbers greater than 5000 can be formed from the digits 3, 5, 6, 7, 9 if no digit is repeated?",
  ["96", "120", "72", "500"],
  lambda: sum(1 for p in permutations("35679", 4) if int("".join(p)) > 5000),
  ["The first digit must be 5, 6, 7 or 9.", "4 choices, then 4, 3, 2 for the rest.", "4 x 4 x 3 x 2."],
  "4 x 4 x 3 x 2 = 96.",
  "Fix the restricted place first.",
  ["Counted all 4-digit numbers from the 5 digits.",
   "Left out 5 as a starting digit.",
   "Allowed digits to repeat."])

Q("medium",
  "In how many ways can 5 boys and 3 girls stand in a row so that **no two girls** are next to each other?",
  ["14400", "2400", "40320", "120"],
  "factorial(5) * perm(6, 3)",
  ["Line up the boys first: 5!.", "That leaves 6 gaps (including both ends).", "Place the 3 girls in 3 of the 6 gaps, in order."],
  "5! x 6P3 = 120 x 120 = 14,400.",
  "Gap method: arrange the others, then put the separated ones in the gaps.",
  ["Chose the gaps but did not arrange the girls in them (6C3).",
   "Ignored the condition (8!).",
   "Arranged only the girls in the gaps."])

Q("medium",
  "In how many ways can 7 different beads be strung into a necklace?",
  ["360", "720", "5040", "2520"],
  "factorial(6) // 2",
  ["Circular arrangement: (7 - 1)!.", "A necklace can be flipped over.", "Halve 6!."],
  "(7 - 1)! / 2 = 720 / 2 = 360.",
  "Necklace or garland of n different beads: (n - 1)!/2.",
  ["Forgot that a necklace can be flipped.",
   "Treated it as a straight row.",
   "Halved 7! instead of 6!."])

Q("medium",
  "How many arrangements of the letters of **DAUGHTER** begin with D and end with R?",
  ["720", "40320", "5040", "360"],
  "factorial(6)",
  ["D and R are fixed at the ends.", "The 6 letters in the middle are all different.", "6!."],
  "6! = 720.",
  "Fix the ends, arrange the middle.",
  ["Ignored the conditions (8!).",
   "Fixed only one end (7!).",
   "Halved 6! for no reason."])

Q("medium",
  "There are 10 points in a plane, and 4 of them lie on one straight line (no other three are in a line). How many "
  "triangles can be formed with these points as corners?",
  ["116", "120", "114", "20"],
  "comb(10, 3) - comb(4, 3)",
  ["Any 3 points make a triangle, unless they are in a line.", "All choices: 10C3 = 120.",
   "Remove the 4C3 choices from the line."],
  "120 - 4 = 116.",
  "Triangles = nC3 - (collinear)C3.",
  ["Ignored the collinear points.",
   "Took away 4C2 instead of 4C3.",
   "Used only the 6 points off the line."])

Q("medium",
  "What is the probability that two people chosen at random were born on **different days of the week**?",
  ["6/7", "1/7", "1/2", "48/49"],
  "F(6, 7)",
  ["The first person can be born on any day.", "The second must avoid that day.", "6 of 7 days."],
  "P = 7/7 x 6/7 = 6/7.",
  "1 - P(same day) = 1 - 1/7.",
  ["Gave the chance of the same day.",
   "Treated same and different as equally likely.",
   "Used 1 - (1/7)^2."])

Q("medium",
  "A card is drawn from a pack of 52. What is the probability that it is **red or a king**?",
  ["7/13", "15/26", "1/2", "1/26"],
  lambda: prob(DECK, lambda c: c[1] in "HD" or c[0] == 13),
  ["26 red cards and 4 kings.", "2 kings are red.", "26 + 4 - 2 = 28."],
  "P = 28/52 = 7/13.",
  "Add, then take away the overlap.",
  ["Counted the 2 red kings twice.",
   "Counted only the red cards.",
   "Counted only the red kings."])

Q("medium",
  "Three dice are rolled. What is the probability that all three show the same number?",
  ["1/36", "1/216", "1/6", "1/72"],
  lambda: prob(DICE3, lambda d: d[0] == d[1] == d[2]),
  ["216 outcomes in all.", "Same number: (1,1,1), ..., (6,6,6).", "6 out of 216."],
  "P = 6/216 = 1/36.",
  "The first die can be anything; the other two must match it: 1/6 x 1/6.",
  ["Counted only one triple, such as (6,6,6).",
   "Gave the chance that two dice match.",
   "Counted 3 triples instead of 6."])

Q("medium",
  "In how many ways can the letters of **ORANGE** be arranged so that the vowels are in the odd places (1st, 3rd, 5th)?",
  ["36", "720", "144", "18"],
  lambda: sum(1 for p in permutations("ORANGE") if all(p[i] in "OAE" for i in (0, 2, 4))),
  ["Vowels: O, A, E. Odd places: 3.", "Arrange vowels in odd places: 3!.", "Arrange consonants R, N, G in even places: 3!."],
  "3! x 3! = 36.",
  "Fill the restricted places, then the rest.",
  ["Ignored the condition.",
   "Kept the vowels together instead (4! x 3!).",
   "Forgot to arrange the consonants fully."])

Q("medium",
  "Two people are chosen at random from 4 men and 3 women. What is the probability that both are women?",
  ["1/7", "9/49", "3/7", "2/7"],
  "F(comb(3, 2), comb(7, 2))",
  ["Pairs in all: 7C2 = 21.", "Pairs of women: 3C2 = 3.", "3 out of 21."],
  "P = 3/21 = 1/7.",
  "3/7 x 2/6 = 1/7.",
  ["Chose with replacement (3/7 x 3/7).",
   "Gave the chance for one person only.",
   "Counted ordered pairs of women over unordered pairs."])

Q("medium",
  "A fruit basket has 3 identical apples and 4 identical bananas. In how many ways can you take **at least one** "
  "fruit?",
  ["19", "20", "12", "127"],
  "(3 + 1) * (4 + 1) - 1",
  ["You can take 0, 1, 2 or 3 apples: 4 ways.", "0 to 4 bananas: 5 ways.", "Multiply, then remove taking nothing."],
  "4 x 5 - 1 = 19.",
  "Identical items: (p + 1)(q + 1) - 1.",
  ["Forgot to remove the choice of taking nothing.",
   "Multiplied 3 by 4.",
   "Treated all 7 fruits as different (2^7 - 1)."])

Q("medium",
  "10 identical chocolates are shared among 3 children so that each child gets at least one. In how many ways can "
  "this be done?",
  ["36", "66", "120", "59049"],
  lambda: sum(1 for a in range(1, 11) for b in range(1, 11) if 10 - a - b >= 1),
  ["Give each child one chocolate first.", "Then share 7 chocolates freely: the stars and bars method.",
   "9C2."],
  "Positive solutions of a + b + c = 10: (10 - 1)C(3 - 1) = 9C2 = 36.",
  "n identical into r groups, each at least 1: (n - 1)C(r - 1).",
  ["Allowed a child to get none (12C2).",
   "Used 10C3.",
   "Treated the chocolates as different (3^10)."])

Q("medium",
  "The chance that a husband is selected for a job is 1/7 and that his wife is selected is 1/5, independently. What "
  "is the probability that **only one** of them is selected?",
  ["2/7", "12/35", "1/35", "24/35"],
  "F(1, 7) * F(4, 5) + F(6, 7) * F(1, 5)",
  ["Two cases: husband yes and wife no, or husband no and wife yes.", "1/7 x 4/5 = 4/35.", "6/7 x 1/5 = 6/35."],
  "4/35 + 6/35 = 10/35 = 2/7.",
  "Only one = P(A) + P(B) - 2P(A)P(B).",
  ["Added the two chances directly.",
   "Found the chance that both are selected.",
   "Found the chance that neither is selected."])

Q("medium",
  "A bag has 6 red balls and some blue balls. The chance of picking a red ball is 2/5. How many blue balls are there?",
  ["9", "15", "4", "6"],
  lambda: next(b for b in range(1, 100) if F(6, 6 + b) == F(2, 5)),
  ["6 / (6 + b) = 2/5.", "So 6 + b = 15.", "b = 15 - 6."],
  "6/(6 + b) = 2/5 gives 6 + b = 15, so b = 9.",
  "Red is 2 parts of 5; 2 parts = 6 balls, so 3 parts = 9 blue.",
  ["Gave the total number of balls.",
   "Took 2/3 of 6.",
   "Assumed equal numbers of each colour."])

Q("medium",
  "The odds **against** an event are **7:4**. What is the probability that the event happens?",
  ["4/11", "7/11", "4/7", "3/11"],
  "F(4, 11)",
  ["Odds against 7:4 means 7 unfavourable to 4 favourable.", "Total = 11.", "Favourable over total."],
  "P = 4/11.",
  "Odds against a:b gives b/(a + b).",
  ["Read odds against as odds in favour.",
   "Divided favourable by unfavourable.",
   "Took the difference 7 - 4 as favourable."])

Q("medium",
  "In how many ways can 4 married couples stand in a row if each couple stands together?",
  ["384", "24", "48", "40320"],
  "factorial(4) * 2 ** 4",
  ["Treat each couple as one unit: 4! ways.", "Each couple can stand in 2 orders.", "4! x 2^4."],
  "24 x 16 = 384.",
  "Units arranged, then each unit's inside order.",
  ["Forgot the order within each couple.",
   "Multiplied by 2 only once instead of once per couple.",
   "Ignored the condition (8!)."])

Q("medium",
  "How many even 3-digit numbers can be formed from the digits 1 to 6 if no digit is repeated?",
  ["60", "120", "108", "40"],
  lambda: sum(1 for p in permutations("123456", 3) if int(p[2]) % 2 == 0),
  ["The last digit must be 2, 4 or 6.", "3 choices for the last place.", "Then 5 and 4 choices for the others."],
  "3 x 5 x 4 = 60.",
  "Fill the units place first.",
  ["Counted all 3-digit numbers (6P3).",
   "Allowed digits to repeat.",
   "Used only 2 even digits."])

Q("medium",
  "In an exam, a student must answer 7 of 10 questions, choosing **at least 3** from the first 5. In how many ways can "
  "she choose?",
  ["110", "120", "100", "50"],
  lambda: sum(1 for c in combinations(range(10), 7) if sum(1 for x in c if x < 5) >= 3),
  ["Cases: 3 + 4, 4 + 3, 5 + 2 from the two halves.", "5C3 x 5C4 = 50, 5C4 x 5C3 = 50.", "5C5 x 5C2 = 10."],
  "50 + 50 + 10 = 110.",
  "Choosing 7 of 10 always takes at least 2 from each half, so only the case 2 + 5 must be removed: 120 - 10.",
  ["Ignored the condition.",
   "Forgot the case 5 + 2.",
   "Counted only one case."])

Q("medium",
  "A number is chosen at random from 1 to 50. What is the probability that it is a perfect square or a perfect cube?",
  ["9/50", "1/5", "7/50", "4/25"],
  lambda: prob(range(1, 51), lambda x: round(x ** 0.5) ** 2 == x or round(x ** (1 / 3)) ** 3 == x),
  ["Squares up to 50: 1, 4, 9, 16, 25, 36, 49.", "Cubes up to 50: 1, 8, 27.", "1 is in both lists."],
  "7 + 3 - 1 = 9. P = 9/50.",
  "Inclusion and exclusion: remove the overlap once.",
  ["Counted 1 twice.",
   "Counted only the squares.",
   "Counted squares up to 36 only, missing 49."])

Q("medium",
  "Two cards are drawn one after the other **with replacement** from a pack of 52. What is the probability that both "
  "are aces?",
  ["1/169", "1/221", "2/13", "1/26"],
  "F(1, 13) ** 2",
  ["With replacement, each draw is from a full pack.", "Each draw: 4/52 = 1/13.", "Multiply."],
  "P = 1/13 x 1/13 = 1/169.",
  "Independent draws: multiply.",
  ["Worked it out without replacement.",
   "Added the two chances.",
   "Halved one draw's chance."])

# ---------------------------------------------------------------------------------------------------------------- hard

Q("hard",
  "Count the distinct words (meaningful or not) obtained by rearranging all eleven letters of **MISSISSIPPI**.",
  ["34650", "39916800", "69300", "1663200"],
  lambda: factorial(11) // (factorial(4) * factorial(4) * factorial(2)),
  ["11 letters: M once, I four times, S four times, P twice.", "11! / (4! 4! 2!).", "39916800 / 1152."],
  "11! / (4! x 4! x 2!) = 34,650.",
  "Divide by the factorial of every repeat count.",
  ["Ignored all repeats.",
   "Forgot the repeated P.",
   "Divided only for one group of four."])

Q("hard",
  "All arrangements of the letters of **MOTHER** are listed in dictionary order. What is the position (rank) of the "
  "word MOTHER?",
  ["309", "308", "241", "363"],
  lambda: sorted("".join(p) for p in permutations("MOTHER")).index("MOTHER") + 1,
  ["In alphabetical order the letters are E, H, M, O, R, T.", "Words starting with E or H come first: 2 x 5! = 240.",
   "Then fix M and count words starting ME, MH, then MOE, MOH, MOR, and so on."],
  "E or H first: 240. MO with E or H next: 2 x 4! = 48.\nMOT with E, H or R next: 3 x 3! = 18. MOTH with E next: 2.\n"
  "Then MOTHER itself: 240 + 48 + 18 + 2 + 1 = 309.",
  "Rank = 1 + sum of (letters smaller and still unused) x (factorial of places left).",
  ["Forgot to add 1 for the word itself.",
   "Stopped after the first letter.",
   "Used 4! instead of 3! at the third letter."],
  seconds=180)

Q("hard",
  "A team of 5 is to be chosen from 6 men and 5 women with **at least 2 men and at least 2 women**. In how many ways "
  "can it be chosen?",
  ["350", "462", "200", "150"],
  lambda: sum(1 for c in combinations(range(11), 5) if 2 <= sum(1 for x in c if x < 6) <= 3),
  ["Possible splits: 2 men + 3 women, or 3 men + 2 women.", "6C2 x 5C3 = 15 x 10 = 150.", "6C3 x 5C2 = 20 x 10 = 200."],
  "150 + 200 = 350.",
  "List the allowed splits and add.",
  ["Ignored the condition (11C5).",
   "Counted only 3 men + 2 women.",
   "Counted only 2 men + 3 women."])

Q("hard",
  "Three dice are rolled. What is the probability that the total is **10**?",
  ["1/8", "1/16", "1/36", "1/6"],
  lambda: prob(DICE3, lambda d: sum(d) == 10),
  ["216 outcomes.", "Sets adding to 10: {1,3,6}, {1,4,5}, {2,3,5} (6 orders each), {2,2,6}, {2,4,4}, {3,3,4} (3 orders each).",
   "3 x 6 + 3 x 3 = 27."],
  "27/216 = 1/8.",
  "Count ordered outcomes: all different gives 6 orders, one pair gives 3.",
  ["Treated the totals 3 to 18 as equally likely.",
   "Counted each set of numbers once, ignoring order.",
   "Gave every set 6 orders, even those with a repeated number."],
  seconds=150)

Q("hard",
  "Bag I has 3 red and 2 black balls; Bag II has 2 red and 4 black balls. A bag is picked at random and a ball drawn "
  "from it is red. What is the probability that it came from Bag I?",
  ["9/14", "3/10", "3/5", "7/15"],
  "(F(1, 2) * F(3, 5)) / (F(1, 2) * F(3, 5) + F(1, 2) * F(2, 6))",
  ["P(red from I) = 1/2 x 3/5 = 3/10.", "P(red from II) = 1/2 x 1/3 = 1/6.", "Bag I's share of all the red chance."],
  "P(I | red) = (3/10) / (3/10 + 1/6) = (9/30) / (14/30) = 9/14.",
  "Bayes: compare 3/5 against 1/3, i.e. 9 : 5.",
  ["Gave P(Bag I and red) without dividing by P(red).",
   "Gave P(red | Bag I) instead of P(Bag I | red).",
   "Gave the total chance of red."],
  seconds=150)

Q("hard",
  "Four letters are put at random into four addressed envelopes, one in each. What is the probability that **no** "
  "letter goes into its correct envelope?",
  ["3/8", "1/24", "1/4", "5/8"],
  lambda: prob(permutations(range(4)), lambda p: all(p[i] != i for i in range(4))),
  ["Count the arrangements where every letter is wrong (derangements).", "D(4) = 9.", "9 out of 4! = 24."],
  "Derangements of 4 = 4!(1 - 1 + 1/2 - 1/6 + 1/24) = 9.\nP = 9/24 = 3/8.",
  "D(n) is about n!/e; D(4) = 9.",
  ["Gave the chance of one particular arrangement.",
   "Counted only 6 derangements.",
   "Found the chance that at least one letter is right."],
  seconds=150)

Q("hard",
  "Amit and Bhavna take turns rolling a die, Amit first. Whoever rolls a 6 first wins. What is the probability that "
  "Amit wins?",
  ["6/11", "1/2", "1/6", "5/11"],
  "F(1, 6) / (1 - F(5, 6) ** 2)",
  ["Amit wins on his 1st, 2nd, 3rd ... turn.", "Each round where both miss has chance 25/36.",
   "1/6 + (25/36)(1/6) + (25/36)^2(1/6) + ..."],
  "P = (1/6) / (1 - 25/36) = (1/6) x (36/11) = 6/11.",
  "First player's chance = p / (1 - q^2) = 1/(1 + q) = 6/11.",
  ["Assumed both have the same chance.",
   "Counted only Amit's first throw.",
   "Gave Bhavna's chance."],
  seconds=150)

Q("hard",
  "In how many ways can 12 students be split into 3 study groups of 4 each, if the groups are not named?",
  ["5775", "34650", "495", "17325"],
  "factorial(12) // (factorial(4) ** 3 * factorial(3))",
  ["If the groups were named: 12C4 x 8C4 x 4C4.", "That is 495 x 70 x 1 = 34,650.", "Unnamed groups: divide by 3!."],
  "34650 / 6 = 5,775.",
  "Equal unnamed groups: n! / ((size!)^k x k!).",
  ["Treated the groups as named.",
   "Chose only the first group.",
   "Divided by 2 instead of 3!."],
  seconds=150)

Q("hard",
  "In how many ways can 8 identical balls be put into 3 different boxes, if a box may stay empty?",
  ["45", "21", "6561", "120"],
  lambda: sum(1 for a in range(9) for b in range(9 - a)),
  ["Stars and bars: 8 balls, 2 dividers.", "Arrange 10 symbols with 2 dividers.", "10C2."],
  "(8 + 3 - 1)C(3 - 1) = 10C2 = 45.",
  "n identical into r boxes, empty allowed: (n + r - 1)C(r - 1).",
  ["Did not allow empty boxes (7C2).",
   "Treated the balls as different (3^8).",
   "Used 10C3."])

Q("hard",
  "Neha walks on a city grid from corner P to corner Q, which is 4 blocks east and 3 blocks north, always moving east "
  "or north. How many shortest routes pass through the tea stall 2 blocks east and 1 block north of P?",
  ["18", "35", "9", "12"],
  "comb(3, 1) * comb(4, 2)",
  ["Split the walk at the tea stall.", "P to stall: 2 east, 1 north: 3C1 = 3 routes.",
   "Stall to Q: 2 east, 2 north: 4C2 = 6 routes."],
  "3 x 6 = 18.",
  "Routes through a point = routes to it x routes from it.",
  ["Counted all shortest routes (7C3).",
   "Added the two parts instead of multiplying.",
   "Counted only 4 routes from the stall to Q."],
  seconds=150)

Q("hard",
  "A coin is tossed 5 times. What is the probability of getting **at least 2 heads**?",
  ["13/16", "5/16", "31/32", "27/32"],
  lambda: prob(product("HT", repeat=5), lambda c: c.count("H") >= 2),
  ["Use the complement: 0 or 1 head.", "0 heads: 1 way. 1 head: 5 ways.", "1 - 6/32."],
  "P = 1 - (1 + 5)/32 = 26/32 = 13/16.",
  "At least k = 1 - P(fewer than k).",
  ["Found exactly 2 heads.",
   "Removed only the no-head case.",
   "Removed only the one-head case."],
  seconds=150)

Q("hard",
  "In how many ways can 5 men and 5 women sit around a round table so that men and women sit alternately?",
  ["2880", "14400", "362880", "576"],
  "factorial(4) * factorial(5)",
  ["Seat the men first around the table: 4!.", "That fixes 5 gaps between the men.", "Arrange the women in the gaps: 5!."],
  "4! x 5! = 24 x 120 = 2,880.",
  "Circle for the first group, then a straight arrangement for the second.",
  ["Treated the table as a row for the men too (5! x 5!).",
   "Ignored the condition (9!).",
   "Used circular arrangements for both groups (4! x 4!)."],
  seconds=150)

Q("hard",
  "Using four of the digits 1, 2, 3, 4 and 5, each at most once, how many 4-digit multiples of 4 can be made?",
  ["24", "30", "48", "120"],
  lambda: sum(1 for p in permutations("12345", 4) if int("".join(p)) % 4 == 0),
  ["A number is divisible by 4 if its last two digits are.", "Possible endings: 12, 24, 32, 52.",
   "For each ending, fill the first two places from the 3 digits left."],
  "4 endings x (3 x 2) = 24.",
  "Test the last two digits only.",
  ["Counted 44 as an ending, though digits cannot repeat.",
   "Counted every even ending instead of multiples of 4.",
   "Counted all 4-digit numbers."],
  seconds=150)

Q("hard",
  "A 4-digit ATM PIN is set at random, digits 0 to 9, repeats allowed. What is the probability that all four digits "
  "are different?",
  ["63/125", "567/1250", "9/10", "21/1000"],
  "F(perm(10, 4), 10 ** 4)",
  ["All PINs: 10^4.", "All different: 10 x 9 x 8 x 7 = 5040.", "5040 / 10000."],
  "P = 5040/10000 = 63/125.",
  "1 x 9/10 x 8/10 x 7/10.",
  ["Did not allow 0 as the first digit.",
   "Checked only the first two digits.",
   "Chose the digits without arranging them (10C4)."],
  seconds=120)

Q("hard",
  "In how many ways can 3 different numbers be chosen from 1 to 20 so that their sum is even?",
  ["570", "120", "450", "1140"],
  lambda: sum(1 for c in combinations(range(1, 21), 3) if sum(c) % 2 == 0),
  ["10 odd and 10 even numbers.", "Even sum: all three even, or two odd and one even.", "10C3 + 10C2 x 10."],
  "120 + 45 x 10 = 570.",
  "Even sums: EEE or OOE.",
  ["Counted only all-even choices.",
   "Counted only two odd and one even.",
   "Counted all choices (20C3)."],
  seconds=150)

Q("hard",
  "The letters of the word **EQUATION** are arranged at random. What is the probability that all the vowels come "
  "together?",
  ["1/14", "1/1680", "1/336", "5/8"],
  "F(factorial(4) * factorial(5), factorial(8))",
  ["Vowels E, U, A, I, O (5); consonants Q, T, N (3).", "Glue the vowels: 4 units, 4! ways; vowels inside: 5!.",
   "Divide by all 8! arrangements."],
  "4! x 5! / 8! = 2880/40320 = 1/14.",
  "Glue, arrange units, arrange inside, divide by the total.",
  ["Forgot to arrange the vowels inside their block.",
   "Forgot to arrange the 4 units.",
   "Gave the share of letters that are vowels."],
  seconds=150)

Q("hard",
  "Two dice are rolled again and again. What is the probability that a total of 9 appears before a total of 7?",
  ["2/5", "1/9", "2/3", "3/5"],
  "F(4, 36) / (F(4, 36) + F(6, 36))",
  ["Only rolls of 9 or 7 decide the game.", "P(9) = 4/36, P(7) = 6/36.", "Compare 4 against 6."],
  "P = 4 / (4 + 6) = 2/5.",
  "Race between two events: P(A) / (P(A) + P(B)).",
  ["Gave the chance of 9 on one roll.",
   "Divided 4 by 6 instead of by 4 + 6.",
   "Gave the chance that 7 comes first."],
  seconds=150)

Q("hard",
  "Two cards are drawn together from a pack of 52. What is the probability that one is a heart and the other a spade?",
  ["13/102", "1/16", "1/8", "13/204"],
  "F(13 * 13, comb(52, 2))",
  ["Ways to pick one heart and one spade: 13 x 13.", "All pairs: 52C2 = 1326.", "169 / 1326."],
  "P = 169/1326 = 13/102.",
  "Either order: 2 x 13/52 x 13/51.",
  ["Drew with replacement and took only one order.",
   "Drew with replacement.",
   "Took only heart-first-then-spade."],
  seconds=150)

Q("hard",
  "From 5 married couples, 4 people are to be chosen so that **no couple** is included. In how many ways can this be "
  "done?",
  ["80", "210", "5", "130"],
  lambda: sum(1 for c in combinations(range(10), 4) if len({x // 2 for x in c}) == 4),
  ["Choose 4 of the 5 couples to take one person from.", "5C4 = 5.", "From each chosen couple pick husband or wife: 2^4."],
  "5C4 x 2^4 = 5 x 16 = 80.",
  "Pick the couples, then one partner from each.",
  ["Ignored the condition (10C4).",
   "Forgot to choose husband or wife in each couple.",
   "Counted the choices that include at least one couple."],
  seconds=150)

Q("hard",
  "How many 6-digit numbers can be made using only the digits 1, 2 and 3, if each of the three digits must appear at "
  "least once?",
  ["540", "729", "537", "726"],
  lambda: sum(1 for p in product("123", repeat=6) if set(p) == set("123")),
  ["All 6-digit strings from 1, 2, 3: 3^6 = 729.", "Remove those missing a digit: 3 x 2^6.",
   "But those using a single digit were removed twice; add them back."],
  "729 - 3 x 64 + 3 = 540.",
  "Inclusion and exclusion: 3^6 - 3C1 x 2^6 + 3C2 x 1^6.",
  ["Did not remove anything.",
   "Forgot to add back the 3 single-digit numbers.",
   "Removed only the 3 numbers that use one digit."],
  seconds=180)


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
