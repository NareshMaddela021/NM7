"""Sentence correction: 40 easy, 40 medium, 20 hard.

Four kinds of item, each resting on a grammar rule of standard (Indian / British) English that the solution names:
fill the blank, spot the part with the error, pick the one correct sentence, and replace the part in bold. Verbal
topics have no code check: every item is written so that exactly one option is defensible (in "spot the error",
the sentence has exactly one wrong part; in "pick the correct sentence", each of the other three has a clear error).

Each entry is written in the small block format below with the right option first; build with --balance to spread
the answers. "## <e|m|h> <kind>" starts an entry; Q text, O options, H hints, S solution, K shortcut (optional),
D the mistake behind each wrong option in order, M which wrong option is the most common mistake (default 1).
"""

import re

LEVELS = {"e": "easy", "m": "medium", "h": "hard"}
SECONDS = {"easy": 40, "medium": 60, "hard": 75}
SHORTCUT = {
    "fill": "Find the subject (or the time word) the blank depends on, then apply that one rule.",
    "spot": "Find the subject and its verb first; most errors are in agreement, tense or a fixed phrase.",
    "pick": "Check the four sentences at the same spot (the verb, the noun form, the linking word); three break a rule.",
    "improve": "Read the sentence with each option in place; trust the rule, not what sounds familiar.",
}


def _blocks(src):
    out, cur, last = [], None, None
    for line in src.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            lv, kind = s[3:].split()
            cur = {"level": LEVELS[lv], "kind": kind}
            out.append(cur)
            last = None
            continue
        m = re.match(r"([QOHSKDMT]): ?(.*)", s)
        if m:
            last = m.group(1)
            cur[last] = m.group(2)
        else:
            cur[last] += " " + s
    return out


def _parts(s):
    return [p.strip() for p in s.split(" | ")]


def build(src):
    rows = _blocks(src)
    count, short = {}, []
    for r in rows:
        p = r["level"][0]
        count[p] = count.get(p, 0) + 1
        short.append(f"{p}{count[p]}")
    groups = {}
    for k, r in enumerate(rows):
        groups.setdefault((r["level"], r["kind"]), []).append(k)
    qs = []
    for k, r in enumerate(rows):
        opts, hints, dis = _parts(r["O"]), _parts(r["H"]), _parts(r["D"])
        if len(opts) != 4 or len(hints) != 3 or len(dis) != 3:
            raise ValueError(f"{short[k]}: needs 4 options, 3 hints, 3 distractors")
        g = groups[(r["level"], r["kind"])]
        if len(g) < 3:
            g = [i for i in range(len(rows)) if rows[i]["level"] == r["level"]]
        i = g.index(k)
        sim = [short[g[(i - 1) % len(g)]], short[g[(i + 1) % len(g)]]]
        mis = int(r.get("M", 1))
        qs.append({
            "level": r["level"],
            "text": r["Q"].replace("\\n", "\n"),
            "options": opts,
            "answer": 0,
            "hints": hints,
            "solution": r["S"].replace("\\n", "\n"),
            "shortcut": r.get("K") or SHORTCUT[r["kind"]],
            "mistake": {"option": mis, "text": dis[mis - 1]},
            "distractors": {j + 1: d for j, d in enumerate(dis)},
            "similar": sim,
            "seconds": int(r.get("T", SECONDS[r["level"]])),
        })
    return qs


SOURCE = r"""
## e fill
Q: Fill in the blank: "Neither of the two answers ______ correct."
O: is | are | were | have
H: Look at the word "Neither". | "Neither of" means "not one of the two". | It takes a singular verb.
S: Rule: "neither of" + plural noun takes a singular verb, because it means "not either one". So: "Neither of the two answers is correct."
D: "Two answers" is plural, but the subject is "neither", which is singular. | Plural and in the past; the sentence is about now. | "Have correct" is not a complete verb phrase.

## e fill
Q: Fill in the blank: "Kavya has lived in Pune ______ 2018."
O: since | for | from | by
H: 2018 is a point in time, not a length of time. | The verb is present perfect ("has lived"). | Point in time + present perfect.
S: Rule: with the present perfect, use "since" for a point in time (since 2018, since Monday) and "for" for a period (for six years).
D: "For" goes with a period such as "six years", not a year number. | "From" needs "to" or "till" after it and is not used with the present perfect in this way. | "By 2018" means "no later than 2018", which does not fit "has lived".

## e fill
Q: Choose the word that fits: "The patients at the clinic have been waiting ______ two hours."
O: for | since | from | during
H: "Two hours" is a length of time. | The verb is "have been waiting". | A period of time.
S: Rule: "for" + a period of time (for two hours); "since" + a starting point (since 9 a.m.).
D: "Since" needs a point in time, such as "since noon". | "From" is not used with a bare period after the perfect tense. | "During" needs a named period such as "during the night", not a length.

## e fill
Q: Fill in the blank: "It took us ______ hour to reach the stadium through the traffic."
O: an | a | any | some
H: Say "hour" aloud. | The h is silent. | The word begins with a vowel sound.
S: Rule: use "an" before a vowel sound. "Hour" begins with the sound "ow" (silent h), so "an hour".
D: "A" is used before consonant sounds; the h in "hour" is not pronounced. | "Any hour" does not fit a statement about one journey. | "Some" is used with plural or uncountable nouns, not "hour" in this sense.

## e fill
Q: Fill in the blank: "Our guide in Jaipur was ______ European student on an exchange programme."
O: a | an | much | few
H: Say "European" aloud. | It begins with a "yoo" sound. | "Yoo" is a consonant sound.
S: Rule: the article depends on the first sound, not the letter. "European" begins with the consonant sound "y", so "a European".
D: Choosing "an" because the word begins with the letter E. | "Much" goes with uncountable nouns. | "Few" goes with plural nouns.

## e fill
Q: Fill in the blank: "Each of the players ______ given a new jersey before the final."
O: was | were | have been | are
H: Find the real subject. | "Each" is the subject, not "players". | "Each" is singular.
S: Rule: "each of" + plural noun takes a singular verb. "Each of the players was given a new jersey."
D: Agreeing with "players" instead of "each". | "Have been" is plural. | "Are" is plural and present.

## e fill
Q: Fill in the blank: "Mathematics ______ Neha's favourite subject."
O: is | are | were | have
H: It ends in s, but... | Think of physics and economics too. | Names of subjects take singular verbs.
S: Rule: subjects ending in -ics (mathematics, physics, economics) are singular when they name a subject of study.
D: Treating the final s as a plural. | Plural and past. | "Have" does not make sense before "her favourite subject".

## e fill
Q: Fill in the blank: "The police ______ arrested the man who stole the scooter."
O: have | has | is | was
H: "Police" looks singular. | It always means a group of officers. | It always takes a plural verb.
S: Rule: "police" is a plural noun and always takes a plural verb: "The police have arrested..."
D: Treating "police" as singular. | "Is arrested" would be passive and singular. | "Was arrested" would be passive and singular.

## e fill
Q: Fill in the blank: "My father, along with my uncles, ______ going to the temple this evening."
O: is | are | were | have
H: What is the main subject? | "Along with my uncles" is extra information. | "My father" is singular.
S: Rule: words joined by "along with", "as well as", "together with" do not change the number of the subject. The subject is "my father", so "is".
D: Agreeing with "uncles" instead of "father". | Plural and past. | "Have going" is not a verb form.

## e fill
Q: Fill in the blank: "I look forward to ______ you at the college fest."
O: meeting | meet | met | be meeting
H: "To" here is not part of an infinitive. | It is a preposition after "look forward". | A preposition is followed by the -ing form.
S: Rule: in "look forward to", "to" is a preposition, so it takes a gerund: "look forward to meeting".
D: Treating "to" as the start of an infinitive. | The past tense cannot follow "to". | "To be meeting" is not used after "look forward".

## e fill
Q: Fill in the blank: "Mr Iyer is senior ______ me by two years."
O: to | than | from | over
H: Some comparatives come from Latin. | Senior, junior, superior, inferior. | They take "to", not "than".
S: Rule: Latin comparatives such as senior, junior, superior, inferior and prior take "to", not "than".
D: Using "than" as with ordinary comparatives such as "older than". | "From" is not used with "senior". | "Over" is not the standard preposition after "senior".

## e fill
Q: Fill in the blank: "If I ______ a bird, I would fly over the Himalayas."
O: were | am | will be | had
H: The speaker is not a bird. | This is an imaginary condition. | It uses the past subjunctive.
S: Rule: an imaginary present condition uses "were" for all persons: "If I were a bird, I would..."
D: "Am" is used for real possibilities, not imaginary ones. | "Will" is not used in the if-clause. | "If I had a bird" changes the meaning and "had a bird" does not fit.

## e fill
Q: Fill in the blank: "The furniture in the new hostel room ______ made of teak."
O: is | are | were | have been
H: Can you count "furnitures"? | Furniture is uncountable. | Uncountable nouns take singular verbs.
S: Rule: "furniture" is an uncountable noun and takes a singular verb.
D: Treating furniture as plural. | Plural and past. | Plural; also the present tense fits a description.

## e fill
Q: Fill in the blank: "Deepa prefers tea ______ coffee."
O: to | than | from | against
H: "Prefer" has a fixed preposition. | Prefer A ... B. | The same word as in "senior ... me".
S: Rule: "prefer" takes "to" for the thing not chosen: "prefers tea to coffee".
D: Using "than" because prefer feels like a comparison. | "From" is not used with "prefer". | "Against" is not used with "prefer".

## e spot
Q: Which part of this sentence has an error?\n"One of my friends have won a scholarship this year."
O: have won | One of my friends | a scholarship | this year
H: Find the true subject. | It is "one", not "friends". | "One" needs a singular verb.
S: Rule: "one of" + plural noun takes a singular verb. Correct: "One of my friends has won a scholarship this year."
D: "One of my friends" is correct; the plural noun after "one of" is right. | "A scholarship" is correct. | "This year" fits the present perfect.

## e spot
Q: Which part of this sentence is incorrect?\n"He did not went to college yesterday."
O: went to | He did not | college | yesterday
H: Look at the verb after "did not". | "Did" already shows the past. | After "did", use the base form.
S: Rule: after the helping verb "do/does/did", use the base form of the verb. Correct: "He did not go to college yesterday."
D: "He did not" is correct; the error is the verb after it. | "College" is fine without an article here. | "Yesterday" fits the past tense.

## e spot
Q: Spot the part with the error:\n"The counsellor gave me many informations about the new course."
O: many informations | The counsellor gave | me | about the new course
H: Can you count "information"? | It has no plural form. | Uncountable nouns take "much" or "a lot of".
S: Rule: "information" is uncountable: no plural and not used with "many". Correct: "gave me a lot of information" or "much information".
D: "The counsellor gave" is correct. | "Me" is the correct object pronoun. | "About the new course" is correct.

## e spot
Q: Find the part of the sentence that contains an error:\n"Amma bought two dozens eggs from the market."
O: two dozens | Amma bought | eggs | from the market
H: Look at the number word. | After a number, "dozen" stays the same. | Two dozen, three hundred, five thousand.
S: Rule: "dozen", "hundred", "thousand" do not take -s after a number. Correct: "two dozen eggs".
D: "Amma bought" is correct. | "Eggs" is correctly plural. | "From the market" is correct.

## e spot
Q: Which part of this sentence is wrong?\n"Ravi is more taller than his elder brother."
O: more taller | Ravi is | than his | elder brother
H: Look at the comparative. | "Taller" already means "more tall". | Do not use two comparatives together.
S: Rule: do not use a double comparative. Correct: "Ravi is taller than his elder brother."
D: "Ravi is" is correct. | "Than his" correctly follows a comparative. | "Elder" is correct for family members.

## e spot
Q: Which part of this sentence has an error?\n"We discussed about the project for an hour."
O: about the | We discussed | project | for an hour
H: Look at the verb "discuss". | It takes a direct object. | No preposition after "discuss".
S: Rule: "discuss" is transitive and takes its object directly. Correct: "We discussed the project for an hour."
D: "We discussed" is correct. | "Project" is correct. | "For an hour" is correct.

## e spot
Q: Spot the error:\n"Each of the girls have submitted her assignment."
O: have submitted | Each of the | girls | her assignment
H: The subject is "each". | Notice "her" later in the sentence. | Singular subject, singular verb.
S: Rule: "each of" + plural noun takes a singular verb. Correct: "Each of the girls has submitted her assignment."
D: "Each of the" is correct. | "Girls" is correctly plural after "each of the". | "Her" correctly matches the singular "each".

## e spot
Q: Which part of the sentence contains an error?\n"This is the more beautiful temple I have ever seen."
O: the more | This is | beautiful temple | I have ever seen
H: "I have ever seen" compares it with all others. | More than two things are compared. | Use the superlative.
S: Rule: when comparing one thing with all others, use the superlative. Correct: "This is the most beautiful temple I have ever seen."
D: "This is" is correct. | "Beautiful temple" is correct. | "I have ever seen" is correct and calls for a superlative.

## e spot
Q: Spot the part with the mistake:\n"The news are very good today."
O: are | The news | very good | today
H: "News" ends in s. | But it is not plural. | It takes a singular verb.
S: Rule: "news" is uncountable and takes a singular verb. Correct: "The news is very good today."
D: "The news" is correct. | "Very good" is correct. | "Today" is correct.

## e spot
Q: Find the error:\n"Sonia returned back home after the exam."
O: returned back | Sonia | home | after the exam
H: What does "return" already mean? | "Return" means go or come back. | "Back" repeats the meaning.
S: Rule: avoid redundancy. "Return" already means "come back". Correct: "Sonia returned home after the exam."
D: "Sonia" is correct. | "Home" is correct without "to". | "After the exam" is correct.

## e spot
Q: Which part of this sentence has an error?\n"My brother is working in this company since 2020."
O: is working | My brother | in this company | since 2020
H: "Since 2020" shows an action that began in the past and continues. | The present continuous cannot show that. | Use the present perfect continuous.
S: Rule: an action that began in the past and is still going on, with "since", takes the present perfect (continuous). Correct: "My brother has been working in this company since 2020."
D: "My brother" is correct. | "In this company" is correct. | "Since 2020" is correct; it is the verb that must change to fit it.

## e spot
Q: Spot the error:\n"The boy who's bag was stolen went to the police."
O: who's | The boy | bag was stolen | went to the police
H: "Who's" is short for something. | Who's = who is. | You need the possessive.
S: Rule: "whose" is the possessive form; "who's" means "who is". Correct: "The boy whose bag was stolen went to the police."
D: "The boy" is correct. | "Bag was stolen" is correct. | "Went to the police" is correct.

## e spot
Q: Which part of this sentence is wrong?\n"Let him to go to the match."
O: to go | Let him | to the | match
H: Look at the verb after "let". | "Let", "make" and "help" are special. | "Let" is followed by the bare infinitive.
S: Rule: "let" takes an object and the bare infinitive (without "to"). Correct: "Let him go to the match."
D: "Let him" is correct. | "To the" is correct before "match". | "Match" is correct.

## e spot
Q: Spot the part with the error:\n"Neither Ravi nor his sisters was present at the wedding."
O: was present | Neither Ravi | nor his | sisters
H: With "neither ... nor", look at the nearer subject. | The nearer subject is "sisters". | "Sisters" is plural.
S: Rule (proximity): with "neither ... nor" and "either ... or", the verb agrees with the nearer subject. "Sisters" is plural, so "were present".
D: "Neither Ravi" is correct. | "Nor his" correctly pairs with "neither". | "Sisters" is correct; the verb must agree with it.

## e pick
Q: A traveller wrote four versions of one line about her bags at the airport. Which version is grammatically correct?
O: The luggage was checked at the airport. | The luggages were checked at the airport. | The luggage were checked at the airport. | The luggages was checked at the airport.
H: Can "luggage" be counted? | It has no plural. | It takes a singular verb.
S: Rule: "luggage" (like baggage, furniture, information) is uncountable: no -s, singular verb.
D: Adds a plural -s to an uncountable noun. | Uses a plural verb with an uncountable noun. | Adds -s to an uncountable noun, and the verb does not match it either.

## e pick
Q: Which of these sentences about meeting Kiran uses the right tense?
O: I saw Kiran yesterday. | I have seen Kiran yesterday. | I have saw Kiran yesterday. | I seen Kiran yesterday.
H: "Yesterday" names a finished time. | The present perfect does not go with a finished time. | Use the simple past.
S: Rule: the present perfect is not used with a definite past time (yesterday, last week). Use the simple past: "I saw Kiran yesterday."
D: Present perfect with "yesterday". | "Have" needs the past participle "seen", and the tense is wrong anyway. | "Seen" cannot be used without "have".

## e pick
Q: Four children described the cows in a field. Whose sentence is correct?
O: The cattle are grazing in the field. | The cattle is grazing in the field. | The cattles are grazing in the field. | The cattles is grazing in the field.
H: "Cattle" never takes -s. | It is always plural in meaning. | Plural verb.
S: Rule: "cattle" is a plural noun without a plural ending; it takes a plural verb.
D: Treats "cattle" as singular. | Adds -s to "cattle". | Adds -s and uses a singular verb.

## e pick
Q: Which sentence about the coach's punishment is grammatically correct?
O: The coach made us run five rounds. | The coach made us to run five rounds. | The coach made us running five rounds. | The coach made us ran five rounds.
H: Look at the verb after "made us". | "Make" works like "let". | Bare infinitive.
S: Rule: active "make" + object + bare infinitive (without "to"): "made us run".
D: Adds "to" after "make" in the active voice. | Uses the -ing form after "make". | Uses the past tense after "made us".

## e pick
Q: Pick the sentence that uses the article and the adjective correctly.
O: She is an honest woman. | She is a honest woman. | She is honest a woman. | She is a honestly woman.
H: The h in "honest" is silent. | Article before a vowel sound. | Also check the word order.
S: Rule: use "an" before a vowel sound; "honest" begins with the sound "o". Adjective comes before the noun: "an honest woman".
D: Uses "a" because of the letter h. | Wrong word order. | Uses an adverb to describe a noun.

## e pick
Q: Which line from a diary entry about a party is grammatically correct?
O: We enjoyed ourselves at the party. | We enjoyed at the party. | We enjoyed us at the party. | We enjoyed ourself at the party.
H: "Enjoy" needs an object. | When the object is the subject itself, use a reflexive pronoun. | We ... ourselves.
S: Rule: "enjoy" is transitive and needs an object; with no other object use the reflexive pronoun: "We enjoyed ourselves."
D: Leaves "enjoy" without an object. | Uses an object pronoun instead of a reflexive one. | "Ourself" is not the plural reflexive form.

## e pick
Q: Which sentence about the scissors on the table is correct?
O: A pair of scissors is on the table. | A pair of scissors are on the table. | A pair of scissor is on the table. | A pairs of scissors is on the table.
H: What is the subject: "pair" or "scissors"? | The subject is "a pair". | One pair, singular verb.
S: Rule: "a pair of" + plural noun takes a singular verb, because the subject is "pair". "Scissors" keeps its -s.
D: Agrees with "scissors" instead of "pair". | "Scissors" always has the -s. | "A" cannot go with the plural "pairs".

## e pick
Q: Which sentence about Asha and Meena's unfinished work is correct?
O: Neither Asha nor Meena has finished the work. | Neither Asha nor Meena have finished the work. | Neither Asha or Meena has finished the work. | Neither Asha nor Meena have finish the work.
H: Two singular subjects joined by "neither ... nor". | The verb agrees with the nearer one. | "Neither" pairs with "nor".
S: Rule: subjects joined by "neither ... nor" take the verb of the nearer subject; "Meena" is singular, so "has finished". "Neither" pairs with "nor", not "or".
D: Uses a plural verb as if the subjects were joined by "and". | "Neither" must pair with "nor". | Plural verb, and "have finish" is not a verb form.

## e pick
Q: Which sentence comparing two cities is grammatically correct?
O: Delhi is bigger than Jaipur. | Delhi is more bigger than Jaipur. | Delhi is biggest than Jaipur. | Delhi is big than Jaipur.
H: Two cities are compared. | Use the comparative form. | Only one comparative marker.
S: Rule: compare two things with the comparative ("bigger than"); do not add "more" to a word that already has -er.
D: Double comparative. | A superlative cannot be followed by "than". | "Than" needs a comparative form.

## e pick
Q: Which sentence about a teacher's years of service is correct?
O: She has been teaching here for ten years. | She is teaching here for ten years. | She has been teaching here since ten years. | She teaches here since ten years.
H: The action started in the past and continues. | "Ten years" is a period. | Perfect tense + "for".
S: Rule: use the present perfect (continuous) for an action continuing from the past, with "for" + a period of time.
D: The present continuous cannot show duration from the past. | "Since" needs a point in time, not a period. | Wrong tense and wrong preposition.

## e pick
Q: Which sentence about where the children are is grammatically correct?
O: The children have gone to school. | The children has gone to school. | The children have went to school. | The children has went to school.
H: "Children" is plural. | After "have", use the past participle. | Gone, not went.
S: Rule: a plural subject takes "have"; the perfect tense uses the past participle "gone".
D: Singular verb with a plural subject. | "Went" is the simple past, not the participle. | Both mistakes together.

## e pick
Q: Which of these requests for guidance is grammatically correct?
O: Could you give me some advice? | Could you give me an advice? | Could you give me some advices? | Could you give me few advices?
H: Can "advice" be counted? | It is uncountable. | No "an", no -s.
S: Rule: "advice" is uncountable: no plural, no "a/an". Use "some advice" or "a piece of advice".
D: Uses "an" with an uncountable noun. | Adds -s to an uncountable noun. | Adds -s, and "few" goes only with countable nouns.

## m spot
Q: Which part of this sentence has an error?\n"No sooner had the bell rung when the students rushed out."
O: when the students | No sooner had | the bell rung | rushed out
H: "No sooner" has a fixed partner word. | It is a comparative. | Comparatives take "than".
S: Rule: "no sooner ... than" is a fixed pair. Correct: "No sooner had the bell rung than the students rushed out."
D: "No sooner had" is correct (with inversion). | "The bell rung" is correct after "had". | "Rushed out" is correct.

## m spot
Q: Spot the error:\n"Unless you do not work hard, you will not pass."
O: Unless you do not | work hard, | you will not | pass
H: What does "unless" mean? | Unless = if not. | It already contains the "not".
S: Rule: "unless" means "if not", so it is not used with another "not". Correct: "Unless you work hard, you will not pass."
D: "Work hard" is correct. | "You will not" is correct in the main clause. | "Pass" is correct.

## m spot
Q: Which part of the sentence is wrong?\n"Many a student were absent on Monday."
O: were | Many a student | absent | on Monday
H: "Many a" is followed by a singular noun. | The verb follows the noun. | Singular verb.
S: Rule: "many a" + singular noun takes a singular verb. Correct: "Many a student was absent on Monday."
D: "Many a student" is correct; the noun must be singular. | "Absent" is correct. | "On Monday" is correct.

## m spot
Q: Spot the part with the error:\n"The number of students in the hostel have increased this year."
O: have increased | The number of | students in the hostel | this year
H: Is the subject "number" or "students"? | "The number of" is singular. | Compare with "a number of".
S: Rule: "the number of" + plural noun takes a singular verb (the subject is "number"); "a number of" takes a plural verb. Correct: "has increased".
D: "The number of" is correct. | "Students in the hostel" is correct. | "This year" is correct.

## m spot
Q: Which part of this sentence contains an error?\n"Grandfather is so weak that he cannot to walk."
O: to walk | Grandfather is | so weak that | he cannot
H: Look after "cannot". | Can, could, may, must are modal verbs. | Modals take the bare infinitive.
S: Rule: modal verbs (can, could, may, must, should) are followed by the base verb without "to". Correct: "he cannot walk".
D: "Grandfather is" is correct. | "So weak that" is correct. | "He cannot" is correct.

## m spot
Q: Find the error:\n"Between you and I, the plan will fail."
O: and I | Between you | the plan | will fail
H: "Between" is a preposition. | Prepositions take object pronouns. | Me, not I.
S: Rule: the object of a preposition takes the object case. Correct: "Between you and me".
D: "Between you" is correct. | "The plan" is correct. | "Will fail" is correct.

## m spot
Q: Which part of the sentence has an error?\n"Shreya is superior than her sister in music."
O: superior than | Shreya is | her sister | in music
H: "Superior" comes from Latin. | Senior, junior, superior, inferior. | They take "to".
S: Rule: "superior" takes "to", not "than". Correct: "Shreya is superior to her sister in music."
D: "Shreya is" is correct. | "Her sister" is correct. | "In music" is correct.

## m spot
Q: Spot the error:\n"The selection panel comprises of five members."
O: comprises of | The selection panel | five | members
H: "Comprise" means "consist of". | It already contains the "of". | No preposition after "comprise".
S: Rule: "comprise" takes a direct object; "consist" takes "of". Correct: "comprises five members" or "consists of five members".
D: "The selection panel" is correct. | "Five" is correct. | "Members" is correct.

## m spot
Q: Which part of this sentence is incorrect?\n"I am used to work late at night."
O: work | I am used to | late | at night
H: "Be used to" means "be accustomed to". | Here "to" is a preposition. | A preposition takes the -ing form.
S: Rule: in "be used to" (be accustomed to), "to" is a preposition and takes a gerund. Correct: "I am used to working late at night."
D: "I am used to" is correct; the verb after it must change. | "Late" is correct. | "At night" is correct.

## m spot
Q: Spot the part with the error:\n"Karan insisted to pay the bill himself."
O: to pay | Karan insisted | the bill | himself
H: "Insist" takes a fixed preposition. | Insist on. | A preposition takes the -ing form.
S: Rule: "insist" is followed by "on" + gerund. Correct: "Karan insisted on paying the bill himself."
D: "Karan insisted" is correct. | "The bill" is correct. | "Himself" correctly emphasises Karan.

## m spot
Q: Which part of this sentence has an error?\n"Lest he should not miss the bus, he left home early."
O: should not | Lest he | miss the bus, | he left home early
H: What does "lest" mean? | Lest = for fear that / so that ... not. | It already carries the negative.
S: Rule: "lest" already has a negative meaning and is followed by "should" + base verb, never "should not". Correct: "Lest he should miss the bus, he left home early."
D: "Lest he" is correct. | "Miss the bus" is correct. | "He left home early" is correct.

## m spot
Q: Spot the error:\n"The work was too hard that he gave up."
O: was too hard | The work | that he | gave up
H: Which word pairs with "that" to show a result? | "Too" means more than enough. | So ... that.
S: Rule: a result clause with "that" follows "so", not "too". Correct: "The work was so hard that he gave up."
D: "The work" is correct. | "That he" is correct after "so". | "Gave up" is correct.

## m improve
Q: Choose the correct replacement for the part in bold:\n"Farhan **has come** yesterday from Chennai."
O: came | had came | has came | No improvement needed
H: "Yesterday" is a finished time. | The present perfect does not fit. | Simple past.
S: Rule: the present perfect is not used with a definite past time. Correct: "Farhan came yesterday from Chennai."
D: "Had" needs the past participle "come", not "came". | "Has" needs the participle, and the tense is still wrong. | Keeping the present perfect with "yesterday".
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"If he **would have studied**, he would have passed."
O: had studied | studied | would study | No improvement needed
H: This is about the past, and it did not happen. | Third conditional. | If + past perfect, would have + participle.
S: Rule (third conditional): if + past perfect, would have + past participle. "If he had studied, he would have passed."
D: Simple past belongs to the second conditional (present imagined situations). | "Would" is not used in the if-clause. | "Would have" is not used in the if-clause.
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"It is high time we **start** saving water."
O: started | will start | are starting | No improvement needed
H: "It is high time" has a special rule. | It is followed by the past tense. | The past tense here means "now".
S: Rule: "It is (high) time" + subject + simple past, to say that something should already be happening: "It is high time we started saving water."
D: The future is not used after "it is time". | The present continuous is not used after "it is time". | The present tense is the common mistake after "it is time".
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"I wish I **had known** the answer yesterday."
O: No improvement needed | knew | have known | would know
H: The wish is about yesterday. | Wishes about the past use the past perfect. | Check whether the sentence already does that.
S: Rule: "wish" about the past takes the past perfect. "I wish I had known the answer yesterday" is already correct.
D: The simple past after "wish" is for the present, not "yesterday". | "Have known" is not used after "I wish". | "Would know" is not used for a past regret.

## m improve
Q: Choose the correct replacement for the part in bold:\n"The doctor advised him **to give up smoking**."
O: No improvement needed | giving up smoking | to giving up smoking | give up smoking
H: "Advise" + person + ... | It takes a to-infinitive after the object. | Check the sentence again.
S: Rule: "advise" + object + to-infinitive: "advised him to give up smoking". The sentence is correct.
D: "Advise" + object is not followed by a gerund. | "To" + -ing is not used after "advise". | "Advise" + object needs "to" before the verb.

## m improve
Q: Choose the correct replacement for the part in bold:\n"Pooja **avoided to meet** him at the party."
O: avoided meeting | avoided to meeting | avoid to meet | No improvement needed
H: Some verbs take only the -ing form. | Avoid, enjoy, finish, mind. | Avoid + gerund.
S: Rule: "avoid" is followed by a gerund, not an infinitive. "Pooja avoided meeting him at the party."
D: "To meeting" is not used after "avoid". | Wrong tense, and still an infinitive. | "Avoid" never takes a to-infinitive.
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"Suresh **is knowing** the answer to this question."
O: knows | is known | knowing | No improvement needed
H: "Know" describes a state, not an action. | State verbs do not take the continuous. | Simple present.
S: Rule: stative verbs (know, believe, understand, own) are not normally used in continuous tenses. "Suresh knows the answer."
D: "Is known" is passive and changes the meaning. | A sentence needs a finite verb. | Using a state verb in the continuous.
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"I **am living** in Hyderabad since 2015."
O: have been living | was living | lived | No improvement needed
H: The action began in 2015 and continues. | "Since" + point in time. | Present perfect continuous.
S: Rule: an action from a past point continuing now takes the present perfect (continuous) with "since". "I have been living in Hyderabad since 2015."
D: The past continuous suggests it has ended. | The simple past suggests it has ended. | The present continuous cannot go with "since".
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"**Being a rainy day**, the match was cancelled."
O: It being a rainy day | Been a rainy day | Having rainy day | No improvement needed
H: Who or what is "being a rainy day"? | The match is not a rainy day. | Give the phrase its own subject.
S: Rule: a participle phrase must refer to the subject of the main clause. Here it would mean "the match was a rainy day", so it needs its own subject: "It being a rainy day, the match was cancelled."
D: "Been" cannot stand alone without "has/have/had". | "Having rainy day" has no article and no sense. | The dangling participle is the common mistake.
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"My cousin **did not know to swim** until he was twelve."
O: did not know how to swim | did not knew to swim | does not knows to swim | No improvement needed
H: "Know" + infinitive needs a linking word. | Know how to. | Also keep the past tense.
S: Rule: to talk about a skill, "know" is followed by "how to" + verb. "My cousin did not know how to swim."
D: After "did not" the base form "know" is needed. | Wrong tense and "knows" after "does not". | "Know to swim" is a common Indian-English slip.
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"**Despite of** the rain, the match continued."
O: Despite | In spite | Despite for | No improvement needed
H: "Despite" and "in spite of" mean the same. | One takes "of", the other does not. | Despite + noun.
S: Rule: "despite" is used without "of"; "in spite" needs "of". "Despite the rain, the match continued."
D: "In spite" needs "of". | "Despite for" is not used. | Mixing "despite" with "in spite of".
M: 3

## m improve
Q: Choose the correct replacement for the part in bold:\n"Rekha **cannot help to laugh** at her brother's jokes."
O: cannot help laughing | cannot help laugh | cannot helps laughing | No improvement needed
H: "Cannot help" here means "cannot stop oneself". | It is followed by the -ing form. | Help + gerund.
S: Rule: "cannot help" (cannot avoid) is followed by a gerund. "Rekha cannot help laughing at her brother's jokes."
D: The bare verb does not follow "cannot help" in this sense. | "Cannot" is followed by the base form "help". | Using the to-infinitive.
M: 3

## m fill
Q: Fill in the blank: "The jury ______ divided in their opinions and argued among themselves for hours."
O: were | was | is | has
H: Look at "their opinions". | The members are acting separately. | A collective noun acting as individuals takes a plural verb.
S: Rule: a collective noun takes a plural verb when its members act as individuals; "their opinions" and "argued among themselves" show that, and "argued" fixes the past tense. "The jury were divided in their opinions and argued among themselves for hours."
D: Singular verb, which clashes with "their" and "themselves". | Singular and present; it clashes with "their" and with the past tense "argued". | "Has divided" changes the meaning and is singular.

## m fill
Q: Fill in the blank: "Hardly had we sat down ______ the lights went off."
O: when | than | then | that
H: "Hardly" has a fixed partner. | It is not a comparative. | Hardly ... when.
S: Rule: "hardly ... when" and "scarcely ... when" are fixed pairs ("no sooner" takes "than").
D: Mixing it up with "no sooner ... than". | "Then" is an adverb of time, not a linking word here. | "That" does not complete "hardly".

## m fill
Q: Fill in the blank: "Arun is the ______ of the two brothers."
O: taller | tallest | most tall | more tallest
H: How many brothers? | Two things: comparative. | "The" + comparative + "of the two".
S: Rule: when choosing between two, use the comparative: "the taller of the two".
D: The superlative is for three or more. | "Most tall" is a superlative form. | Double comparative and superlative.

## m fill
Q: Fill in the blank: "Either the manager or the clerks ______ responsible for the error."
O: are | is | was | has been
H: With "either ... or", look at the nearer subject. | The nearer subject is "clerks". | Plural.
S: Rule (proximity): with "either ... or", the verb agrees with the nearer subject; "clerks" is plural, so "are".
D: Agreeing with "manager", the farther subject. | Singular and past. | Singular.

## m fill
Q: Fill in the blank: "I would rather ______ at home tonight."
O: stay | to stay | staying | stayed
H: "Would rather" works like a modal. | It takes the base form. | No "to".
S: Rule: "would rather" + base verb when the subject is the same: "I would rather stay at home."
D: Adding "to" after "would rather". | The -ing form does not follow "would rather". | The past form is used only with a different subject ("I would rather you stayed").

## m fill
Q: Fill in the blank: "The Joshis have a ______ son."
O: five-year-old | five-years-old | five year's old | five-years old
H: The phrase comes before a noun. | A compound adjective does not take a plural. | Hyphens and singular "year".
S: Rule: a number + noun used as an adjective before a noun is hyphenated and singular: "a five-year-old son" (compare "a ten-rupee note").
D: Using the plural inside a compound adjective. | An apostrophe is wrong here. | Plural and missing a hyphen.

## m fill
Q: Fill in the blank: "Revise the chapter again lest you ______ forget it in the exam."
O: should | will | would | must
H: What verb follows "lest"? | Lest is followed by "should". | Lest ... should + base verb.
S: Rule: "lest" is followed by "should" + base verb (or the bare verb alone). "Lest you should forget it."
D: "Will" is not used after "lest". | "Would" is not used after "lest". | "Must" is not used after "lest".

## m fill
Q: Fill in the blank: "During floods, the poor ______ always suffered the most."
O: have | has | is | was
H: "The poor" means poor people. | "The" + adjective stands for a group. | Plural verb.
S: Rule: "the" + adjective (the poor, the rich, the old) means a class of people and takes a plural verb.
D: Treating "the poor" as one thing. | Singular, and "is always suffered" is not a correct verb form. | Singular, and "was suffered" is passive.

## m pick
Q: Which sentence about the boys' homework is grammatically correct?
O: Each of the boys has done his homework. | Each of the boys have done their homework. | Each of the boy has done his homework. | Each of the boys has did his homework.
H: "Each" is singular. | The noun after "each of the" is plural. | Has + past participle.
S: Rule: "each of" + plural noun takes a singular verb and singular pronoun; "has" takes the participle "done".
D: Plural verb with "each". | The noun after "each of the" must be plural. | "Has" needs "done", not "did".

## m pick
Q: Which sentence about the athlete's win is built correctly?
O: He not only won the race but also broke the record. | Not only he won the race but also broke the record. | He not only won the race but also breaks the record. | He won not only the race but also broke the record.
H: "Not only ... but also" should join matching parts. | Verb with verb, noun with noun. | Won ... broke.
S: Rule (parallelism): the parts after "not only" and "but also" must match. "Not only won ... but also broke" joins two verbs.
D: If "not only" starts the sentence, the verb must be inverted ("Not only did he win"). | The second verb slips into the present tense; the paired verbs must match ("won ... broke"). | "The race" (noun) is paired with "broke the record" (verb phrase).

## m pick
Q: A tourist in Munnar wrote four versions of a postcard line. Which one is correct?
O: The scenery here is beautiful. | The sceneries here are beautiful. | The scenery here are beautiful. | The sceneries here is beautiful.
H: Can "scenery" be counted? | It has no plural. | Singular verb.
S: Rule: "scenery" is uncountable: no -s and a singular verb.
D: Adds -s to an uncountable noun. | Plural verb with an uncountable noun. | Adds -s and uses a singular verb.

## m pick
Q: Which sentence about Nisha's relatives uses the correct plural?
O: Nisha has two brothers-in-law. | Nisha has two brother-in-laws. | Nisha has two brothers-in-laws. | Nisha has two brother-in-law's.
H: In a compound noun, which part is the main noun? | The main word is "brother". | Pluralise the main word.
S: Rule: hyphenated compound nouns form the plural on the main noun: brothers-in-law, passers-by, commanders-in-chief.
D: Adds -s at the end instead of to the main noun. | Adds -s twice. | An apostrophe does not make a plural.

## m pick
Q: Which sentence comparing Mohan with his classmates is logically and grammatically correct?
O: Mohan is cleverer than any other student in the class. | Mohan is cleverer than any student in the class. | Mohan is cleverest than any other student in the class. | Mohan is more cleverer than any other student in the class.
H: Mohan is himself a student in the class. | He cannot be cleverer than himself. | Add "other".
S: Rule: when comparing a member with the rest of its own group, use "any other": "cleverer than any other student".
D: Without "other", Mohan is compared with himself too. | A superlative cannot be followed by "than". | Double comparative.

## m pick
Q: Which sentence about an old friendship is grammatically correct?
O: I have known Farida for years. | I am knowing Farida since years. | I know Farida since years. | I have been knowing Farida for years.
H: "Know" is a state verb. | State verbs avoid the continuous. | Present perfect + "for".
S: Rule: "know" is stative, so use the present perfect (not continuous) with "for" + period: "I have known Farida for years."
D: Continuous form of a state verb, and "since" with a period. | Simple present with a duration, and "since" with a period. | Continuous form of a state verb.

## m pick
Q: A fruit seller's board can say one of four things. Which version is correct?
O: The quality of these mangoes is excellent. | The quality of these mangoes are excellent. | The quality of these mangoes have been excellent. | The quality of these mango is excellent.
H: What is the subject: "quality" or "mangoes"? | The subject is "quality". | Singular verb.
S: Rule: the verb agrees with the head noun ("quality"), not with the noun inside the "of" phrase.
D: Agrees with "mangoes". | Plural verb with a singular subject. | "These" needs the plural "mangoes".

## m pick
Q: Which sentence about her suggestion to take a taxi is correct?
O: She suggested that we take a taxi. | She suggested us to take a taxi. | She suggested to take us a taxi. | She suggested us taking a taxi.
H: "Suggest" does not take person + infinitive. | Use a that-clause. | Suggest that + subject + base verb.
S: Rule: "suggest" is followed by a that-clause ("that we take" or "that we should take") or by a gerund alone ("suggested taking"), not by an object + infinitive.
D: "Suggest" + object + to-infinitive. | Wrong pattern and changes the meaning. | "Suggest" + object + gerund.

## h spot
Q: Which part of this sentence has an error?\n"The reason he was late was because the bus broke down."
O: was because | The reason | he was late | the bus broke down
H: "The reason" already says "because". | Saying both repeats the idea. | The reason ... was that.
S: Rule: "the reason ... is/was" is followed by "that", not "because" (which repeats the idea). Correct: "The reason he was late was that the bus broke down."
D: "The reason" is correct. | "He was late" is correct. | "The bus broke down" is correct.

## h spot
Q: Spot the error:\n"Ten thousand rupees are a large sum for a student."
O: are | Ten thousand rupees | a large sum | for a student
H: Is this many rupees or one amount? | "A large sum" shows one amount. | A sum of money takes a singular verb.
S: Rule: a plural expression of money, time or distance treated as one amount takes a singular verb. Correct: "Ten thousand rupees is a large sum."
D: "Ten thousand rupees" is correct. | "A large sum" is correct and shows the singular meaning. | "For a student" is correct.

## h spot
Q: Which part of this sentence is incorrect?\n"Prakash is one of those men who always tries to help others."
O: who always tries | Prakash is | one of those men | to help others
H: What does "who" refer to: "one" or "men"? | It refers to "men". | The verb after "who" agrees with "men".
S: Rule: in "one of those + plural noun + who", the relative pronoun refers to the plural noun, so the verb is plural. Correct: "one of those men who always try to help others".
D: "Prakash is" is correct. | "One of those men" is correct. | "To help others" is correct.

## h spot
Q: Spot the part with the error:\n"She was so tired that she could hardly not walk."
O: not walk | She was | so tired that | she could hardly
H: "Hardly" is already negative. | Two negatives clash. | Drop the "not".
S: Rule: "hardly", "scarcely" and "barely" are negative in meaning and are not used with "not". Correct: "she could hardly walk".
D: "She was" is correct. | "So tired that" is correct. | "She could hardly" is correct.

## h spot
Q: Which part of this sentence has an error?\n"Each boy and each girl were given a gift."
O: were given | Each boy | and each girl | a gift
H: "Each" before both nouns. | Each ... and each ... is taken one at a time. | Singular verb.
S: Rule: when "each" or "every" comes before nouns joined by "and", the verb is singular. Correct: "Each boy and each girl was given a gift."
D: "Each boy" is correct. | "And each girl" is correct. | "A gift" is correct.

## h spot
Q: Find the error:\n"The manager told that he would come the next day."
O: The manager told | that he | would come | the next day
H: "Tell" needs a person after it. | Told me / told us. | Or use "said".
S: Rule: "tell" needs an indirect object (told me that...); "say" does not. Correct: "The manager said that he would come the next day."
D: "That he" is correct. | "Would come" is the correct reported form of "will come". | "The next day" is the correct reported form of "tomorrow".

## h spot
Q: Which part of this sentence contains an error?\n"No one except you and I knows the secret."
O: except you and I | No one | knows | the secret
H: "Except" is a preposition here. | Prepositions take the object case. | Me, not I.
S: Rule: "except" is a preposition, so the pronoun after it takes the object case. Correct: "No one except you and me knows the secret."
D: "No one" is correct. | "Knows" correctly agrees with "no one". | "The secret" is correct.

## h improve
Q: Choose the correct replacement for the part in bold:\n"Scarcely had he left the room **than the phone rang**."
O: when the phone rang | then the phone rang | that the phone rang | No improvement needed
H: "Scarcely" has a fixed partner. | Like "hardly". | Scarcely ... when.
S: Rule: "scarcely ... when" and "hardly ... when" are fixed pairs; "than" goes only with "no sooner". "Scarcely had he left the room when the phone rang."
D: "Then" is an adverb of time, not the linking word. | "That" does not complete "scarcely". | Mixing it up with "no sooner ... than".
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"She was **too pleased** when she met her old school friends at the reunion."
O: very pleased | too much pleased | too pleasing | No improvement needed
H: "Too" means more than is good. | Nothing here was excessive or caused a problem; she was simply happy. | Use an ordinary intensifier.
S: Rule: "too" means "more than is good or needed" ("too tired to walk", "too hot"). It is not a plain intensifier, so it cannot simply mean "very". For simple emphasis use "very": "She was very pleased when she met her old school friends at the reunion."
D: Still uses "too", and "much" adds an error. | Changes the meaning: "pleasing" describes the effect on others. | Using "too" as if it meant "very".
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"Two-thirds of the city **were** flooded after the cloudburst."
O: was | have been | are | No improvement needed
H: With fractions, look at the noun after "of". | "The city" is singular. | Singular verb.
S: Rule: with fractions and percentages, the verb agrees with the noun after "of": "two-thirds of the city was" but "two-thirds of the houses were".
D: Plural, and the present perfect does not fit "after the cloudburst". | Plural and present. | Agreeing with "two-thirds" instead of "the city".
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"Rahul has **less** friends in the new city than his brother."
O: fewer | lesser | little | No improvement needed
H: Can friends be counted? | Countable nouns take a different word. | Fewer for numbers, less for amounts.
S: Rule: use "fewer" with countable plural nouns (fewer friends) and "less" with uncountable nouns (less water).
D: "Lesser" means of lower importance, not a smaller number. | "Little" goes with uncountable nouns. | Using "less" with a countable noun.
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"I will call you as soon as I **will reach** Delhi."
O: reach | reached | would reach | No improvement needed
H: "As soon as" starts a time clause. | Time clauses about the future use the present tense. | No "will" in the time clause.
S: Rule: in time clauses (when, as soon as, before, after, until) about the future, use the simple present, not "will". "I will call you as soon as I reach Delhi."
D: The past tense does not fit a future plan. | "Would" is not used in this time clause. | Keeping "will" in a time clause.
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"The captain **as well as his teammates were** fined for the late arrival."
O: as well as his teammates was | as well as his teammates are | as well as his teammate were | No improvement needed
H: "As well as" adds extra information. | It does not make the subject plural. | The subject is "the captain".
S: Rule: nouns added with "as well as" do not change the number of the subject. "The captain as well as his teammates was fined."
D: Still plural, and the tense changes. | Still plural, though now with one teammate. | Treating "as well as" like "and".
M: 3

## h improve
Q: Choose the correct replacement for the part in bold:\n"Though Gopal worked hard, **but he failed** in the entrance test."
O: he failed | yet he failing | but he fails | No improvement needed
H: "Though" already links the two clauses. | "But" adds a second linking word. | One connector is enough.
S: Rule: "though/although" is not followed by "but" in the main clause; one contrast connector is enough. "Though Gopal worked hard, he failed in the entrance test."
D: "Failing" cannot be the main verb. | Still uses "but", and the tense changes. | Using both "though" and "but".
M: 3

## h pick
Q: Which sentence with a relative clause after "I" is grammatically correct?
O: I, who am your friend, will help you. | I, who is your friend, will help you. | I, who are your friend, will help you. | I, whom am your friend, will help you.
H: "Who" stands for "I". | The verb after "who" agrees with its antecedent. | I am.
S: Rule: the verb in a relative clause agrees with the antecedent of "who". The antecedent is "I", so "who am".
D: Uses the third-person verb. | Uses the verb for "you". | "Whom" is an object form; here "who" is the subject of "am".

## h pick
Q: Which version of this saying about practice is correct?
O: The more you practise, the better you become. | The more you practise, better you become. | More you practise, the better you become. | The more you practise, the best you become.
H: This is a "the ... the" comparison. | Both halves need "the". | Both halves need a comparative.
S: Rule: the double comparative pattern is "the + comparative ..., the + comparative ...": "The more you practise, the better you become."
D: Drops the second "the". | Drops the first "the". | Uses a superlative in a comparative pattern.

## h pick
Q: Which sentence about not going to the fair is correct?
O: Neither he nor I am going to the fair. | Neither he nor I is going to the fair. | Neither he nor I are going to the fair. | Neither he or I am going to the fair.
H: Proximity rule. | The nearer subject is "I". | I am.
S: Rule (proximity): with "neither ... nor", the verb agrees with the nearer subject. "I" takes "am".
D: Agrees with the farther subject "he". | Treats the subjects as joined by "and". | "Neither" pairs with "nor", not "or".

## h pick
Q: Which sentence beginning with "Seldom" is grammatically correct?
O: Seldom have I seen such a crowd at the stadium. | Seldom I have seen such a crowd at the stadium. | Seldom have I saw such a crowd at the stadium. | Seldom I had saw such a crowd at the stadium.
H: A negative adverb starts the sentence. | That causes inversion. | Helping verb before the subject.
S: Rule: when a negative or limiting adverb (seldom, never, rarely, hardly) begins a sentence, the helping verb comes before the subject: "Seldom have I seen".
D: No inversion after "seldom". | "Have" needs the participle "seen". | No inversion and the wrong verb form.

## h pick
Q: Which sentence about who attended the assembly is correct?
O: Not only the students but also the principal was present. | Not only the students but also the principal were present. | Not only the students but also the principal are present yesterday. | Not only the students but also was the principal present.
H: Proximity rule again. | The nearer subject is "the principal". | Singular.
S: Rule: with "not only ... but also", the verb agrees with the nearer subject: "the principal was present".
D: Agrees with "students", the farther subject. | Present tense with "yesterday", and plural. | Wrong word order.

## h pick
Q: Which sentence about the strike and leaving earlier is correct?
O: Had I known about the strike, I would have left earlier. | If I would have known about the strike, I would have left earlier. | Had I knew about the strike, I would have left earlier. | Had I known about the strike, I will have left earlier.
H: This is the third conditional with inversion. | Had + subject + past participle. | Would have + participle.
S: Rule: the third conditional may drop "if" and invert: "Had I known ..., I would have left earlier."
D: "Would" is not used in the if-clause. | "Had" needs the participle "known". | The main clause needs "would have", not "will have".
"""

QUESTIONS = build(SOURCE)
