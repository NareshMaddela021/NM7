"""Vocabulary: 40 easy, 40 medium, 20 hard.

Synonyms and antonyms in a context sentence, one-word substitutes, idioms and phrases, and fill-in-the-blank items
where only one word fits the meaning (confusable words, spellings). Verbal topics have no code check: every item is
written so that exactly one option is defensible (the other three are a clear opposite, a look-alike word, or a word
from a different field).

Each entry is written in the small block format below with the right option first; build with --balance to spread
the answers. "## <e|m|h> <kind>" starts an entry; Q text, O options, H hints, S solution, K shortcut (optional),
D the mistake behind each wrong option in order, M which wrong option is the most common mistake (default 1).
"""

import re

LEVELS = {"e": "easy", "m": "medium", "h": "hard"}
SECONDS = {"easy": 30, "medium": 45, "hard": 60}
SHORTCUT = {
    "syn": "Put each option in place of the word in the sentence; only the synonym keeps the meaning.",
    "ant": "First say what the word means in the sentence, then look for the word that says the reverse.",
    "ows": "Break the long word into its parts (roots, prefixes) and match them to the description.",
    "idiom": "An idiom never means what its words say literally; drop the literal options first.",
    "fill": "Read the whole sentence; the clue for the blank is usually in the other half of it.",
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
## e syn
Q: After two good monsoons, the mango harvest in the village was **abundant**.\nWhich word is closest in meaning to **abundant**?
O: Plentiful | Scarce | Expensive | Delayed
H: Good rains usually mean a big crop. | The word describes the size of the harvest. | It means "more than enough".
S: Abundant means present in large quantities. A big harvest after good rains is a plentiful harvest.
D: Scarce is the opposite: too little. | The price of the mangoes is not described. | Nothing in the sentence is about timing.

## e syn
Q: The principal told each speaker to keep the welcome address **brief**, as the chief guest had only ten minutes.\nChoose the word nearest in meaning to **brief**.
O: Short | Loud | Formal | Detailed
H: Think about the ten-minute limit. | The word is about length. | It is the opposite of long.
S: Brief means short in length or time. A ten-minute limit asks for short speeches.
D: Loudness has nothing to do with the time limit. | A formal speech can still be long. | Detailed is closer to the opposite.

## e syn
Q: The security guard showed great **courage** when he chased the chain-snatchers down the busy road.\nPick the synonym of **courage**.
O: Bravery | Fear | Luck | Speed
H: Chasing thieves needs a certain quality. | It is a quality of the heart, not the legs. | Think of a soldier's main virtue.
S: Courage means the ability to face danger without giving in to fear, that is, bravery.
D: Fear is the opposite of courage. | Luck is chance, not a quality he showed. | Speed may help in a chase but is not what courage means.

## e syn
Q: When we reached the auditorium an hour early, every seat in the hall was still **vacant**.\nWhich word means the same as **vacant**?
O: Empty | Full | Broken | Reserved
H: They came an hour before the show. | No one had arrived yet. | Nobody was sitting there.
S: Vacant means not occupied. An hour early, the seats were empty.
D: Full is the opposite. | Nothing suggests the seats were damaged. | A reserved seat is booked, which is a different idea.

## e syn
Q: Wrap the glass bangles in newspaper before you put them in the bag; they are very **fragile**.\nThe word closest in meaning to **fragile** is
O: Easily broken | Very strong | Highly costly | Brightly coloured
H: Why would you wrap glass bangles? | Glass can crack. | The word describes how delicate something is.
S: Fragile means easily broken or damaged, which is why the bangles must be wrapped.
D: Strong is the opposite of fragile. | Cost is not the reason for wrapping glass. | Colour has nothing to do with being wrapped.

## e syn
Q: Pune has seen **rapid** growth in the number of flyovers over the last ten years.\nChoose the word with the same meaning as **rapid**.
O: Quick | Slow | Steady | Planned
H: The word describes the pace of growth. | Think of the river word "rapids". | It means fast.
S: Rapid means happening at great speed, so quick growth.
D: Slow is the opposite. | Steady means even and regular, not fast. | Planned describes how, not how fast.

## e syn
Q: Though he knew the answer, Ravi was **reluctant** to speak in front of the whole class.\nWhich word is a synonym of **reluctant**?
O: Unwilling | Eager | Proud | Unable
H: He knew the answer but did not want to speak. | The word is about his wish, not his ability. | It means "not wanting to".
S: Reluctant means unwilling or hesitant. Ravi could answer but did not want to.
D: Eager is the opposite. | Pride is not suggested by the sentence. | He was able (he knew the answer); he was just not willing.

## e syn
Q: At the railway station, volunteers in yellow jackets **assist** elderly passengers with their luggage.\nPick the word closest in meaning to **assist**.
O: Help | Delay | Question | Count
H: What do volunteers do with luggage? | They make the task easier. | Think of an "assistant".
S: Assist means help. The volunteers help elderly passengers.
D: Delaying passengers is the opposite of the volunteers' job. | They are not questioning anyone. | Counting luggage is not assisting.

## e syn
Q: An **enormous** banyan tree stands in the centre of the village, its roots covering half the square.\nThe word **enormous** means
O: Huge | Tiny | Old | Green
H: Its roots cover half the square. | The word is about size. | Very, very big.
S: Enormous means extremely large, that is, huge.
D: Tiny is the opposite. | Old describes age, not size. | Green describes colour, not size.

## e syn
Q: The little boy tried to **conceal** the broken cup behind the curtain before his mother came in.\nWhich word means the same as **conceal**?
O: Hide | Show | Repair | Throw
H: He did not want his mother to see it. | Behind the curtain is a hiding place. | Keep out of sight.
S: Conceal means hide or keep out of sight. He hid the cup behind the curtain.
D: Show is the opposite. | He did not mend the cup. | He kept the cup, he did not throw it.

## e ant
Q: The sweet-shop owner was **generous** with free laddoos during Diwali.\nWhich word is opposite in meaning to **generous**?
O: Stingy | Kind | Wealthy | Humble
H: Generous people give freely. | Look for someone who hates to give. | Unwilling to spend or share.
S: Generous means ready to give freely. The opposite is stingy: unwilling to give or spend.
D: Kind is close to generous, not opposite. | Wealth is about having money, not about giving it. | Humble is the opposite of proud, not of generous.

## e ant
Q: The company plans to **expand** its Hyderabad office by adding two floors.\nChoose the antonym of **expand**.
O: Contract | Extend | Grow | Explain
H: Adding floors makes the office bigger. | Find the word for becoming smaller. | Metals expand in heat and do the opposite in cold.
S: Expand means become larger. The opposite is contract: become smaller.
D: Extend means much the same as expand. | Grow is also a synonym. | Explain only looks a little like expand.

## e ant
Q: The **ancient** temple at Hampi draws visitors from all over the world.\nWhich word is the opposite of **ancient**?
O: Modern | Old | Historic | Rare
H: Ancient means very old. | Find a word for something of the present time. | Think of new buildings and gadgets.
S: Ancient means belonging to the very distant past; the opposite is modern.
D: Old is a synonym. | Historic is close in meaning to ancient. | Rare means uncommon, which is unrelated.

## e ant
Q: The Kabaddi team celebrated its **victory** in the state final with a procession.\nPick the word opposite in meaning to **victory**.
O: Defeat | Success | Battle | Prize
H: Victory means winning. | Find the word for losing. | It is what the other team suffered.
S: Victory means winning a contest; the opposite is defeat.
D: Success is close to victory. | A battle is the contest itself, not its result. | A prize comes with victory; it is not its opposite.

## e ant
Q: The construction company has put up a **permanent** shed near the site.\nChoose the antonym of **permanent**.
O: Temporary | Lasting | Fixed | Important
H: Permanent means meant to last for ever. | Look for "for a short time only". | Think of a temporary job.
S: Permanent means lasting for a long or unlimited time; the opposite is temporary.
D: Lasting is a synonym. | Fixed is close to permanent. | Importance is unrelated to how long something lasts.

## e ant
Q: The college was happy to **accept** her application for the scholarship.\nWhich word is the opposite of **accept**?
O: Reject | Receive | Admit | Expect
H: To accept is to say yes to something offered. | Find the word for saying no. | Unsuccessful applications are...
S: Accept means agree to take; the opposite is reject: refuse to take.
D: Receive is close to accept. | Admit (let in) is close to accept. | Expect only sounds a little like accept.

## e ant
Q: Even after winning the national award, the old potter stayed **humble**.\nPick the antonym of **humble**.
O: Arrogant | Modest | Poor | Quiet
H: Humble people do not boast. | Find a word for someone who thinks too highly of himself. | Proud in a bad way.
S: Humble means not proud, modest. The opposite is arrogant: having too high an opinion of oneself.
D: Modest is a synonym. | Humble here describes attitude, not money. | Quiet describes how much a person talks.

## e ant
Q: The shop sells **artificial** flowers that look real from a distance.\nWhich word is opposite in meaning to **artificial**?
O: Natural | False | Man-made | Plastic
H: Artificial flowers are made in a factory. | Find the word for what grows on its own. | Real flowers from a garden are...
S: Artificial means made by people, not occurring in nature. The opposite is natural.
D: False is close to artificial. | Man-made is a synonym. | Plastic is what artificial flowers are often made of.

## e ant
Q: The new metro line is expected to **increase** the number of shops near each station.\nChoose the antonym of **increase**.
O: Decrease | Rise | Double | Change
H: Increase means go up. | Look for "go down". | Think of prices falling.
S: Increase means become greater; the opposite is decrease.
D: Rise is a synonym. | Double is a kind of increase. | Change is general and not the opposite.

## e ant
Q: The court found the young driver **innocent** of the charges against him.\nWhich word is the opposite of **innocent**?
O: Guilty | Simple | Young | Honest
H: This is about a court case. | What would the court say if he had done it? | The word on the other side of "not guilty".
S: Innocent (in law) means not guilty of a crime; the opposite is guilty.
D: Simple is another sense of innocent, not its opposite. | Age is not the point of the sentence. | Honest is close to innocent, not opposite.

## e ows
Q: Choose the one word for **a person who cannot read or write**.
O: Illiterate | Ignorant | Innocent | Illegible
H: The word starts with "il-", meaning "not". | It comes from "literate". | Literacy is the ability to read and write.
S: Literate means able to read and write; illiterate means unable to.
D: Ignorant means lacking knowledge in general, not specifically unable to read. | Innocent means free of guilt. | Illegible describes handwriting that cannot be read, not a person.

## e ows
Q: What is the one word for **a place where books are kept for people to read or borrow**?
O: Library | Bookstall | Printing press | Stationery shop
H: You can borrow, not just buy. | Your college has one. | Its keeper is a librarian.
S: A library keeps books for people to read there or borrow.
D: A bookstall sells books; you cannot borrow them. | A printing press makes books. | A stationery shop sells pens and notebooks.

## e ows
Q: One word for **a doctor who treats children** is
O: Paediatrician | Dermatologist | Cardiologist | Orthopaedist
H: The root "paed-" means child. | Think of a children's hospital. | Paed + iatric (healing).
S: A paediatrician is a doctor who specialises in children's health.
D: A dermatologist treats skin. | A cardiologist treats the heart. | An orthopaedist treats bones and joints.

## e ows
Q: Which word means **the story of a person's life written by that person**?
O: Autobiography | Biography | Diary | Novel
H: "Auto" means self. | Someone writing about his own life. | Bio means life; graphy means writing.
S: An autobiography is a life story written by the person himself or herself.
D: A biography is written by someone else. | A diary is a daily record, not a life story. | A novel is fiction.

## e ows
Q: The one word for **animals that eat only plants** is
O: Herbivores | Carnivores | Omnivores | Predators
H: Think of cows and deer. | Herbs are plants. | Herb + vore (eater).
S: Herbivores eat only plants. Carnivores eat meat, omnivores eat both.
D: Carnivores eat meat. | Omnivores eat both plants and meat. | Predators hunt other animals.

## e ows
Q: Choose the one word for **a person who always expects things to turn out well**.
O: Optimist | Pessimist | Realist | Atheist
H: Hopeful about the future. | The glass is half full for this person. | It comes from the Latin for "best".
S: An optimist expects good outcomes.
D: A pessimist expects the worst. | A realist sees things as they are, neither hopeful nor gloomy. | An atheist does not believe in God.

## e ows
Q: Give the one word for **an extreme fear of heights**.
O: Acrophobia | Claustrophobia | Hydrophobia | Agoraphobia
H: Phobia means fear. | "Acro-" means top or high (as in acrobat). | Fear of high places.
S: Acrophobia is the fear of heights.
D: Claustrophobia is the fear of closed spaces. | Hydrophobia is the fear of water. | Agoraphobia is the fear of open or crowded places.

## e ows
Q: The one word for **a period of ten years** is
O: Decade | Century | Millennium | Fortnight
H: "Deca-" means ten. | Think of a decagon. | Ten years.
S: A decade is ten years.
D: A century is a hundred years. | A millennium is a thousand years. | A fortnight is two weeks.

## e idiom
Q: For Priya, who had practised every day, the final dance round was **a piece of cake**.\nWhat does the idiom mean?
O: Something very easy | A sweet reward | A small share | A celebration
H: She had practised every day. | It is not about food. | Easy to do.
S: "A piece of cake" means something very easy to do.
D: Taking the words literally (cake as a treat). | Taking "piece" literally as a portion. | Cakes go with parties, but the idiom is about ease.

## e idiom
Q: At the start of the workshop, the trainer told a funny story to **break the ice**.\nWhat does **break the ice** mean?
O: Start a conversation and make people feel relaxed | End a friendship | Cause trouble in a group | Reveal a secret
H: It happened at the start of a workshop. | Strangers often feel stiff at first. | The story helped people loosen up.
S: "Break the ice" means do something to remove the stiffness when people first meet.
D: Reading "break" as ending something. | Reading "break" as damage. | Mixing it up with "spill the beans".

## e idiom
Q: My cousin from Canada visits us **once in a blue moon**.\nThe phrase means
O: Very rarely | Every month | Only at night | Suddenly
H: A blue moon is an unusual event. | How often does something unusual happen? | Hardly ever.
S: "Once in a blue moon" means very rarely.
D: Taking "moon" as a month. | Taking "moon" as night-time. | Rare is not the same as sudden.

## e idiom
Q: With the semester exams a week away, Arjun decided to **hit the books**.\nWhat does **hit the books** mean?
O: Study hard | Throw books away | Criticise writers | Buy new books
H: Exams are a week away. | Nobody actually hits anything. | Get down to serious study.
S: "Hit the books" means start studying seriously.
D: Taking "hit" literally. | Taking "hit" as attack in words. | Books are involved, but buying them is not the meaning.

## e idiom
Q: Meena skipped practice because she was feeling **under the weather**.\nThe idiom means
O: Slightly unwell | Caught in the rain | Working outdoors | Very angry
H: She missed practice. | It is about health. | A little sick.
S: "Under the weather" means slightly ill.
D: Taking "weather" literally as rain. | Taking "under the weather" as outdoors. | Mood words like anger are not part of this idiom.

## e idiom
Q: The new phone looked lovely, but it **cost an arm and a leg**.\nWhat does the idiom mean?
O: It was very expensive | It caused an injury | It needed hard work | It was a bargain
H: The sentence has a "but". | It is about price. | Far too costly.
S: "Cost an arm and a leg" means cost a great deal of money.
D: Taking the body parts literally. | Effort is not the idea; money is. | A bargain is the opposite.

## e fill
Q: The old bridge over the river was closed because it was no longer ______ for heavy trucks.
O: safe | sane | save | same
H: The bridge was closed. | It could not carry heavy trucks without risk. | Free from danger.
S: "No longer safe for heavy trucks" fits. Safe means free from danger.
D: Sane describes a sound mind, not a bridge. | Save is a verb and does not fit after "was". | Same makes no sense here.

## e fill
Q: After his check-up, the doctor told Mr Rao to ______ from sugar for a month.
O: abstain | absent | obtain | retain
H: The word goes with "from". | He must not eat sugar. | Hold back from something by choice.
S: Abstain from means hold oneself back from something, here not eat sugar.
D: Absent is an adjective (or "absent oneself from" a place), not used for food. | Obtain means get, the opposite of the advice. | Retain means keep, which does not fit "from sugar".

## e fill
Q: Our college team was ______ after losing the inter-college final by a single run.
O: disappointed | delighted | dedicated | decorated
H: They lost by one run. | How would you feel? | Sad that hopes were not met.
S: After losing so narrowly, the team was disappointed.
D: Delighted is the opposite feeling. | Dedicated describes commitment, not a feeling after losing. | Decorated means given medals or decorated with things.

## e fill
Q: The farmer could not sell his tomatoes at a profit because the price had ______ sharply.
O: fallen | felled | failed | filled
H: He could not make a profit. | Prices go up or down. | Gone down.
S: Prices "fall"; the past participle is fallen. "The price had fallen sharply."
D: Felled means cut down (a tree). | Failed does not describe a price going down. | Filled makes no sense with price.

## e fill
Q: Raju has never been late for a single class this year; he is very ______.
O: punctual | lazy | careless | casual
H: He is never late. | The word is about time. | Always on time.
S: Punctual means arriving on time.
D: Lazy contradicts his record. | Careless contradicts his record. | Casual suggests not caring, the opposite.

## e fill
Q: The museum in Hyderabad displays ______ coins from the Mughal period that few people have seen.
O: rare | rear | rarely | rather
H: Few people have seen them. | You need an adjective before "coins". | Not common.
S: Rare (adjective) means not common; "rare coins" fits.
D: Rear means back part, a different word. | Rarely is an adverb and cannot describe "coins". | Rather is an adverb and makes no sense here.

## m syn
Q: The professor's explanation was so **lucid** that even first-year students followed it easily.\nWhich word is closest in meaning to **lucid**?
O: Clear | Lengthy | Boring | Emotional
H: Even first-years followed it. | The word describes how easy it is to understand. | Easy to see through, like clean water.
S: Lucid means clearly expressed and easy to understand.
D: A lengthy talk is not necessarily easy to follow. | Boring contradicts "followed it easily". | Emotion is not about clarity.

## m syn
Q: Anita is a **meticulous** event planner; she checks every seat label and microphone herself.\nPick the synonym of **meticulous**.
O: Careful about every detail | Careless | Quick | Ambitious
H: She checks every label herself. | The word is about attention to detail. | Painstaking.
S: Meticulous means showing great attention to detail.
D: Careless is the opposite. | Speed is not suggested. | Ambition is a different quality.

## m syn
Q: When asked why the project was late, the manager gave a **candid** reply and admitted his own mistakes.\nThe word **candid** means
O: Frank | Polite | Evasive | Brief
H: He admitted his own mistakes. | He did not hide anything. | Open and honest.
S: Candid means truthful and straightforward, frank.
D: A polite reply need not be honest. | Evasive is the opposite: avoiding the truth. | Length is not the point.

## m syn
Q: Lakshmi is a **diligent** student who revises her notes every evening without fail.\nChoose the word nearest in meaning to **diligent**.
O: Hard-working | Intelligent | Obedient | Lazy
H: She revises every evening. | The word is about effort. | Steady and careful work.
S: Diligent means showing steady, careful effort, hard-working.
D: Intelligence is about ability, not effort. | Obedient means following orders. | Lazy is the opposite.

## m syn
Q: The bank replaced its **obsolete** software, which could no longer handle UPI payments.\nWhich word means the same as **obsolete**?
O: Outdated | Expensive | Popular | Faulty
H: It could no longer handle new payments. | It belongs to an older time. | No longer in use.
S: Obsolete means no longer used because something newer has replaced it, that is, outdated.
D: Cost is not mentioned. | Popular is the opposite idea. | Faulty means broken; obsolete software may work but be out of date.

## m syn
Q: The notice was so **ambiguous** that half the students came at 9 a.m. and the rest at 9 p.m.\nPick the word closest in meaning to **ambiguous**.
O: Unclear | Wrong | Strict | Simple
H: Students read it in two ways. | "Ambi-" means both. | Open to more than one meaning.
S: Ambiguous means having more than one possible meaning, so unclear.
D: A wrong notice would mislead everyone the same way, not half and half. | Strictness is not suggested. | Simple is the opposite.

## m syn
Q: The **frugal** family saved enough from small monthly savings to buy a tractor.\nWhich word is a synonym of **frugal**?
O: Thrifty | Poor | Greedy | Wasteful
H: They saved from small amounts. | Careful with money. | Not spending more than needed.
S: Frugal means economical, careful with money, thrifty.
D: Frugal is about habit, not about how much money one has. | Greedy means wanting too much. | Wasteful is the opposite.

## m syn
Q: Planting trees along the riverbank can **mitigate** the damage caused by floods.\nThe word **mitigate** means
O: Lessen | Worsen | Predict | Study
H: Trees along the bank help. | They make the damage smaller. | Reduce the severity.
S: Mitigate means make less severe.
D: Worsen is the opposite. | Trees cannot predict floods. | Study is not what trees do.

## m syn
Q: The **tenacious** opener batted for six hours to save the Test match.\nChoose the word nearest in meaning to **tenacious**.
O: Determined | Aggressive | Careless | Talented
H: Six hours of batting to save a match. | He refused to give up. | Holding on firmly.
S: Tenacious means holding firmly, persistent and determined.
D: Aggression is about attacking, not holding on. | Careless contradicts six hours of batting. | Talent is about skill, not persistence.

## m ant
Q: Many villages in Rajasthan face a **scarcity** of drinking water every summer.\nWhich word is opposite in meaning to **scarcity**?
O: Abundance | Shortage | Purity | Demand
H: Scarcity means too little. | Find the word for plenty. | More than enough.
S: Scarcity means a shortage; the opposite is abundance.
D: Shortage is a synonym. | Purity is about quality, not quantity. | Demand is how much people want, not how much there is.

## m ant
Q: The new office has **transparent** glass walls so that everyone can see the meeting rooms.\nPick the antonym of **transparent**.
O: Opaque | Clear | Thin | Shiny
H: Transparent glass lets you see through. | Find the word for "cannot see through". | A brick wall is this.
S: Transparent means allowing light through so you can see through it; the opposite is opaque.
D: Clear is a synonym. | Thickness is not the opposite of transparency. | Shine is about reflecting light.

## m ant
Q: Despite the rain delay, the coach remained **optimistic** about winning the match.\nChoose the word opposite in meaning to **optimistic**.
O: Pessimistic | Hopeful | Realistic | Cheerful
H: Optimistic means hopeful. | Find the gloomy word. | Expecting the worst.
S: Optimistic means hopeful about the future; the opposite is pessimistic.
D: Hopeful is a synonym. | Realistic is a middle position, not the opposite. | Cheerful is close to optimistic.

## m ant
Q: Attending the Sunday cleanliness drive is **voluntary** for all hostel residents.\nWhich word is the antonym of **voluntary**?
O: Compulsory | Optional | Free | Willing
H: Voluntary means by choice. | Find the word for "must do". | Required by a rule.
S: Voluntary means done by choice; the opposite is compulsory.
D: Optional is a synonym. | Free is close to voluntary. | Willing describes the person, and is close in meaning.

## m ant
Q: Power cuts are **frequent** in the town during the summer months.\nPick the word opposite in meaning to **frequent**.
O: Rare | Regular | Common | Quick
H: Frequent means happening often. | Find "hardly ever". | Not often.
S: Frequent means occurring often; the opposite is rare.
D: Regular is close to frequent. | Common is a synonym. | Quick describes speed, not how often.

## m ant
Q: The **benevolent** landlord let the flood-hit families stay rent-free for three months.\nChoose the antonym of **benevolent**.
O: Malevolent | Kind | Rich | Lenient
H: "Bene-" means good. | Find the word with "male-" (bad). | Wishing harm to others.
S: Benevolent means kind and wishing good to others; the opposite is malevolent: wishing harm.
D: Kind is a synonym. | Wealth is not the opposite of kindness. | Lenient is close to benevolent.

## m ant
Q: The engineers rejected the cement because its quality was **inferior** to the sample.\nWhich word is opposite in meaning to **inferior**?
O: Superior | Lower | Worse | Ordinary
H: Inferior means lower in quality. | Its pair also takes "to". | Better in quality.
S: Inferior means lower in quality or rank; the opposite is superior.
D: Lower is a synonym. | Worse is a synonym. | Ordinary is in between, not the opposite.

## m ant
Q: The trekkers began to **ascend** the hill at dawn to reach the fort by noon.\nPick the antonym of **ascend**.
O: Descend | Climb | Rise | Escape
H: Ascend means go up. | Find "go down". | Same root, different prefix.
S: Ascend means go up; descend means go down.
D: Climb is a synonym. | Rise is a synonym. | Escape is unrelated to direction.

## m ant
Q: Only **affluent** families in the town could afford private tutors for every subject.\nChoose the word opposite in meaning to **affluent**.
O: Impoverished | Wealthy | Influential | Fluent
H: Affluent families can afford tutors. | It is about money. | Very poor.
S: Affluent means wealthy; the opposite is impoverished, very poor.
D: Wealthy is a synonym. | Influence is about power, and close to wealth. | Fluent only sounds like affluent.

## m ows
Q: The one word for **a speech made without any preparation** is
O: Extempore | Prologue | Monologue | Epilogue
H: Think of the speaking round where you get the topic on the spot. | It comes from Latin "out of the moment". | Unprepared speech.
S: Extempore means spoken without preparation.
D: A prologue is an introduction to a play or book. | A monologue is a long speech by one person, often prepared. | An epilogue is a closing section.

## m ows
Q: Which word describes **a person who can speak many languages**?
O: Polyglot | Bilingual | Philatelist | Polymath
H: "Poly-" means many. | "Glot" comes from the Greek for tongue. | Many tongues.
S: A polyglot knows and can use many languages.
D: Bilingual means speaking two languages only. | A philatelist collects stamps. | A polymath knows many subjects, not specifically languages.

## m ows
Q: Choose the one word for **handwriting that cannot be read**.
O: Illegible | Illiterate | Ineligible | Invisible
H: It describes writing, not a person. | "Legible" means readable. | Not readable.
S: Illegible means not clear enough to be read.
D: Illiterate describes a person who cannot read. | Ineligible means not qualified. | Invisible means cannot be seen at all.

## m ows
Q: The one word for **a person who collects postage stamps** is
O: Philatelist | Numismatist | Archivist | Cartographer
H: A stamp hobby. | The word starts with "phil-" (love). | Not coins, but stamps.
S: A philatelist collects and studies stamps.
D: A numismatist collects coins. | An archivist keeps records and documents. | A cartographer makes maps.

## m ows
Q: Which word means **the killing of a king**?
O: Regicide | Homicide | Genocide | Patricide
H: "-cide" means killing. | "Regal" and "regime" share the first part. | Rex means king.
S: Regicide is the killing of a king.
D: Homicide is killing a person in general. | Genocide is killing a whole people. | Patricide is killing one's father.

## m ows
Q: Give the one word for **a system of government in which the people elect their rulers**.
O: Democracy | Monarchy | Autocracy | Bureaucracy
H: India is one. | "Demos" means people. | Rule by the people.
S: Democracy is government by the people, through elected representatives.
D: Monarchy is rule by a king or queen. | Autocracy is rule by one person with total power. | Bureaucracy is administration by officials.

## m ows
Q: The one word for **something that cannot be avoided** is
O: Inevitable | Invincible | Infallible | Indelible
H: All four start with "in-". | Which one is about avoiding? | Certain to happen.
S: Inevitable means certain to happen, unavoidable.
D: Invincible means cannot be defeated. | Infallible means never wrong. | Indelible means cannot be erased, like the ink on a voter's finger.

## m ows
Q: Choose the one word for **a person who spends money wastefully**.
O: Spendthrift | Miser | Philanthropist | Debtor
H: Wasteful with money. | The word contains "spend". | The opposite of a miser.
S: A spendthrift spends money carelessly and wastefully.
D: A miser hoards money, the opposite. | A philanthropist gives to good causes. | A debtor owes money, which is not the same as spending it wastefully.

## m idiom
Q: With the project due on Monday, the whole team had to **burn the midnight oil** all weekend.\nWhat does the idiom mean?
O: Work late into the night | Waste money | Cause a fire | Quarrel at night
H: A deadline is coming. | Old lamps burned oil. | Stay up working.
S: "Burn the midnight oil" means work or study late into the night.
D: Taking "burn" as wasting resources. | Taking it literally. | Midnight is the only link to a night quarrel.

## m idiom
Q: Everyone was planning a surprise party until Rohan **let the cat out of the bag**.\nWhat does the idiom mean?
O: Revealed a secret | Released a pet | Created confusion | Escaped punishment
H: It was a surprise party. | What would spoil a surprise? | He told what was meant to be hidden.
S: "Let the cat out of the bag" means reveal a secret by mistake.
D: Taking it literally. | Confusion may follow, but the idiom means revealing. | Unrelated to punishment.

## m idiom
Q: Stop **beating around the bush** and tell me whether you passed the exam.\nThe idiom means
O: Avoiding the main point | Searching carefully | Working in the garden | Defeating someone easily
H: The speaker wants a direct answer. | The other person keeps talking around it. | Not coming to the point.
S: "Beat around the bush" means avoid talking about the main subject directly.
D: Reading it as a careful search. | Taking "bush" literally. | Reading "beat" as defeat.

## m idiom
Q: Missing the bus turned out to be **a blessing in disguise**, because Asha met her future employer at the stop.\nWhat does the idiom mean?
O: A misfortune that turns out to be good | A hidden enemy | A fake gift | A religious ceremony
H: Missing the bus seemed bad at first. | Something good came of it. | Bad on the surface, good underneath.
S: "A blessing in disguise" is something that seems bad but later proves good.
D: Disguise suggests hiding, but the idiom is about luck, not enemies. | Reading "disguise" as fake. | Reading "blessing" literally.

## m idiom
Q: The officials **turned a deaf ear** to the villagers' complaints about the broken road.\nWhat does the phrase mean?
O: Deliberately ignored | Became hard of hearing | Listened carefully | Spoke loudly
H: The road stayed broken. | They heard but did nothing. | Refused to pay attention.
S: "Turn a deaf ear" means deliberately ignore a request or complaint.
D: Taking "deaf" literally. | The opposite meaning. | Unrelated to speaking.

## m idiom
Q: His rude reply only **added fuel to the fire**, and the argument grew louder.\nWhat does the idiom mean?
O: Made a bad situation worse | Cooked something quickly | Calmed a quarrel | Wasted resources
H: The argument grew louder. | Fuel makes a fire bigger. | Made things worse.
S: "Add fuel to the fire" means make an angry situation worse.
D: Taking it literally as cooking. | The opposite meaning. | Reading fuel as a resource being wasted.

## m idiom
Q: Vikram was **in hot water** after he missed the client meeting without telling his manager.\nThe phrase means
O: In trouble | Taking a bath | Feeling feverish | Very popular
H: He missed a meeting without telling anyone. | His manager was not pleased. | In a difficult situation.
S: "In hot water" means in trouble.
D: Taking it literally. | Linking "hot" with fever. | The opposite of how he would be seen.

## m fill
Q: The new attendance rule will ______ all students who joined the college after June.
O: affect | effect | infect | defect
H: You need a verb meaning "have an influence on". | The noun form is the other word. | Rule changes influence people.
S: Affect is the verb meaning influence. Effect is usually a noun (the result). The rule will affect students.
D: Effect is usually a noun; as a verb it means "bring about", which does not fit. | Infect is about disease. | Defect means a fault or to desert.

## m fill
Q: Meera refused the bribe because honesty is a matter of ______ for her.
O: principle | principal | prince | principality
H: Honesty is a moral rule. | One spelling means a rule, the other means the head of a school. | A belief that guides behaviour.
S: Principle means a basic moral rule. Principal is the head of a school or a main sum of money.
D: Principal sounds the same but means the head of an institution or main amount. | Prince makes no sense. | A principality is a state ruled by a prince.

## m fill
Q: Please keep the receipt as ______ of payment in case the shop asks for it.
O: proof | prove | proved | approve
H: You need a noun after "as". | The receipt shows you paid. | Evidence.
S: Proof (noun) means evidence. Prove is the verb.
D: Prove is a verb and cannot follow "as" here. | Proved is the past tense of the verb. | Approve means agree to.

## m fill
Q: The final between Chennai and Mumbai was ______ because of the heavy rain.
O: called off | called on | called in | called for
H: The rain stopped the match. | It did not happen. | Cancelled.
S: "Call off" means cancel. The match was cancelled because of rain.
D: Call on means visit. | Call in means ask someone to come and help. | Call for means demand or require.

## m fill
Q: All students must ______ the library rules; anyone breaking them will be fined.
O: comply with | complain of | compile | complete
H: Breaking the rules brings a fine. | The word means obey. | Act according to.
S: Comply with means obey or follow.
D: Complain of means express dissatisfaction about. | Compile means collect into a list. | Complete means finish.

## m fill
Q: The thief was caught and ______ to two years in jail by the court.
O: sentenced | sensed | censored | sent
H: A court gave the punishment. | The word takes "to" + a jail term. | The judge passes a...
S: "Sentenced to two years" means given that punishment by the court.
D: Sensed means felt or noticed. | Censored means cut parts of a film or book. | "Sent to two years" is not correct English.

## m fill
Q: From the hostel window we could see that the ______ of the mountain was covered in snow.
O: peak | peek | pique | pick
H: You need the top of the mountain. | Three of these sound the same. | The highest point.
S: Peak means the top of a mountain.
D: Peek means a quick look. | Pique means a feeling of irritation. | Pick means choose or a tool.

## h syn
Q: The singer's **ephemeral** popularity faded within a year of her first hit.\nWhich word is closest in meaning to **ephemeral**?
O: Short-lived | Widespread | Eternal | Undeserved
H: It faded within a year. | The word is about duration. | Lasting a very short time.
S: Ephemeral means lasting a very short time.
D: Widespread describes reach, not duration. | Eternal is the opposite. | The sentence says nothing about whether it was deserved.

## h syn
Q: The village elders gave the young couple **sagacious** advice about managing their savings.\nPick the synonym of **sagacious**.
O: Wise | Sarcastic | Lengthy | Foolish
H: Advice from elders. | Think of a "sage". | Having good judgement.
S: Sagacious means having keen judgement, wise.
D: Sarcastic only looks similar. | Length of advice is not the meaning. | Foolish is the opposite.

## h syn
Q: The CCTV footage **vindicated** the bus conductor, who had been accused of taking the money.\nThe word **vindicated** means
O: Cleared of blame | Punished | Took revenge on | Accused
H: He had been accused. | The footage helped him. | Proved him right.
S: Vindicate means clear someone of blame or suspicion.
D: Punishment is the opposite of what the footage did. | Confusing it with "vindictive" (seeking revenge). | He had already been accused; the footage cleared him.

## h syn
Q: Sunil is so **gregarious** that he knows almost everyone in the hostel by name.\nChoose the word nearest in meaning to **gregarious**.
O: Sociable | Greedy | Gloomy | Grumpy
H: He knows everyone by name. | He likes company. | Fond of being with others.
S: Gregarious means fond of company, sociable.
D: Greedy only shares the first letters. | Gloomy is unrelated to mixing with people. | Grumpy describes bad temper.

## h ant
Q: The committee sent back the 90-page **verbose** report and asked for a two-page summary.\nWhich word is opposite in meaning to **verbose**?
O: Concise | Wordy | Vague | Accurate
H: They wanted two pages instead of 90. | Verbose means using too many words. | Brief and to the point.
S: Verbose means using more words than needed; the opposite is concise.
D: Wordy is a synonym. | Vague is about clarity, not length. | Accuracy is about correctness.

## h ant
Q: The **parsimonious** trader refused to spend even ten rupees on a new lock for his shop.\nPick the antonym of **parsimonious**.
O: Lavish | Stingy | Cautious | Partial
H: He would not spend ten rupees. | Parsimonious means extremely unwilling to spend. | Spending freely and generously.
S: Parsimonious means very unwilling to spend money; the opposite is lavish.
D: Stingy is a synonym. | Cautious is close to parsimonious, not opposite. | Partial is unrelated.

## h ant
Q: The heat made the players **lethargic** in the second half of the match.\nChoose the word opposite in meaning to **lethargic**.
O: Energetic | Sluggish | Logical | Lazy
H: The heat drained them. | Lethargic means without energy. | Full of energy.
S: Lethargic means sluggish and lacking energy; the opposite is energetic.
D: Sluggish is a synonym. | Logical only sounds a little similar. | Lazy is close in meaning, not opposite.

## h ant
Q: The **obstinate** contractor refused every request to change the building plan.\nWhich word is the antonym of **obstinate**?
O: Yielding | Stubborn | Obscure | Ambitious
H: He refused every request. | Obstinate means refusing to change one's mind. | Ready to give way.
S: Obstinate means stubborn; the opposite is yielding: ready to give way.
D: Stubborn is a synonym. | Obscure only looks similar. | Ambition is unrelated.

## h ows
Q: One word for **a medicine taken to counteract a poison** is
O: Antidote | Anecdote | Antibiotic | Antiseptic
H: It works against poison. | "Anti-" means against; "dote" means something given. | Given after a snake bite.
S: An antidote is a medicine that works against a particular poison.
D: An anecdote is a short story. | An antibiotic fights bacterial infection. | An antiseptic stops germs on the skin or wounds.

## h ows
Q: The word "malayalam" reads the same from left to right and from right to left. Such a word is called
O: A palindrome | An anagram | An acronym | A homonym
H: Read it backwards. | "Palin" means again. | Same backward as forward.
S: A palindrome reads the same in both directions, like "malayalam" or "madam".
D: An anagram is a rearrangement of letters into a new word. | An acronym is made from first letters, like UPI. | A homonym sounds or is spelt like another word but has a different meaning.

## h ows
Q: Choose the one word for **a person who believes that nothing can be known about whether God exists**.
O: Agnostic | Atheist | Theist | Heretic
H: Not believing, not denying. | "Gnosis" means knowledge; "a-" means without. | Without knowledge on the question.
S: An agnostic holds that the existence of God cannot be known.
D: An atheist believes God does not exist. | A theist believes God exists. | A heretic holds views against an accepted religious teaching.

## h ows
Q: The one word for **a remedy for all diseases or problems** is
O: Panacea | Placebo | Paradox | Pandemic
H: "Pan-" means all. | A cure for everything. | Often used in "there is no ... for unemployment".
S: A panacea is a supposed cure for all ills.
D: A placebo is a dummy pill with no medicine. | A paradox is a statement that seems to contradict itself. | A pandemic is a disease that spreads across the world.

## h idiom
Q: Take the rumour about free laptops for all students **with a pinch of salt**.\nWhat does the idiom mean?
O: Do not believe it completely | Add something to make it better | Accept it with thanks | Take only a small part of it
H: It is a rumour. | Be a little doubtful. | Do not take it as fully true.
S: "Take with a pinch of salt" means regard something as not completely true.
D: Taking "salt" as seasoning to improve. | The opposite attitude. | Taking "pinch" as a small share.

## h idiom
Q: The huge new stadium, used only twice a year, has become **a white elephant** for the city.\nWhat does the idiom mean?
O: A costly possession that is of little use | A rare and lucky sign | A respected elder | A huge mistake that is quickly fixed
H: Used only twice a year. | It costs a lot to keep. | Expensive but not useful.
S: "A white elephant" is something costly to maintain that gives little benefit.
D: Reading it as a rare animal, hence lucky. | Reading the elephant as a symbol of wisdom. | It is a lasting burden, not a quickly fixed mistake.

## h idiom
Q: After failing to raise money for two years, the founders finally **threw in the towel** and shut the startup.\nThe idiom means
O: Gave up | Cleaned up | Started a fight | Celebrated
H: They shut the startup. | It comes from boxing. | Admitted defeat.
S: "Throw in the towel" means admit defeat and give up.
D: Taking "towel" literally. | It comes from boxing, but means stopping a fight, not starting one. | The opposite mood.

## h idiom
Q: The batter scores freely against fast bowling, but left-arm spin is his **Achilles' heel**.\nWhat does **Achilles' heel** mean?
O: A weak point | A strong defence | A sports injury | A famous warrior
H: He scores freely except against one kind of bowling. | Achilles was strong everywhere except one spot. | A weakness.
S: An Achilles' heel is a weak point in someone who is otherwise strong.
D: The opposite meaning. | Taking "heel" literally. | Achilles was a warrior, but the idiom means his weakness.

## h fill
Q: The committee's decision was ______ : not one member voted against it.
O: unanimous | anonymous | unilateral | ambiguous
H: Not one member voted against. | All of one mind. | Everyone agreed.
S: Unanimous means agreed by everyone.
D: Anonymous means without a name given. | Unilateral means decided by one side alone, not by all. | Ambiguous means unclear.

## h fill
Q: Both sides trusted the arbitrator because she was ______ : she stood to gain nothing from either verdict.
O: disinterested | uninterested | interesting | interested
H: Both sides trusted her. | She had nothing to gain. | Impartial.
S: Disinterested means impartial, having no personal stake. Uninterested means bored or not caring, which would not explain the trust.
D: Uninterested means not caring, which is a different idea from having no stake. | Interesting describes something that holds attention. | Interested would mean she did have a stake, the opposite.

## h fill
Q: Which of these words is spelt correctly?
O: accommodation | accomodation | acommodation | accommadation
H: Count the c's and the m's. | Both letters are doubled. | Double c, double m, then -odation.
S: The correct spelling is accommodation: double c and double m.
D: Missing the second m. | Missing the second c. | The vowel after "mm" is o, not a.

## h fill
Q: Find the correctly spelt word for "a period of a thousand years".
O: millennium | millenium | milennium | millennuim
H: Two l's and two n's. | It ends in -ium. | mill + enn + ium.
S: The correct spelling is millennium: double l, double n, ending -ium.
D: Missing the second n. | Missing the second l. | The last letters are swapped: it ends -ium.
"""

QUESTIONS = build(SOURCE)
