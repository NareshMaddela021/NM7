"""Reading comprehension: 40 easy, 40 medium, 20 hard.

Twenty original passages (150 to 300 words, Indian settings), five questions each: two easy (a stated detail, or a
word in context), two medium (a reason or a close inference), one hard (an inference, the writer's point, or which
statement the passage does not support). Every answer is stated in the passage or follows strictly from it; each
wrong option is contradicted by the passage or not in it at all. Verbal topics have no code check.

Each entry is written in the small block format below with the right option first; build with --balance to spread
the answers. "## <e|m|h> <passage id>" starts an entry; Q text, O options, H hints, S solution, K shortcut
(optional), D the mistake behind each wrong option in order, M which wrong option is the most common mistake
(default 1).
"""

import re

LEVELS = {"e": "easy", "m": "medium", "h": "hard"}
SECONDS = {"easy": 60, "medium": 90, "hard": 120}
SHORTCUT = {
    "easy": "Pick out the key words of the question, find them in the passage and read that one sentence.",
    "medium": "Find the sentence the question points to, then read the sentence before and after it for the reason.",
    "hard": "Test each option against the passage: drop any option the passage contradicts or never mentions.",
}

PASSAGES = {
    "rc-upi": {
        "title": "The Tea Stall That Went Cashless",
        "text": (
            "When Shankar opened his tea stall near the bus depot in Nashik in 2015, every sale was in coins and "
            "small notes. Making change was his biggest headache. On busy mornings he lost customers who did not want "
            "to wait while he hunted for a five-rupee coin, and at night he counted the day's takings twice because he "
            "often found the total short.\n\n"
            "The Unified Payments Interface, launched in 2016, changed his routine. Today a laminated QR code hangs "
            "from a nail beside his kettle. Customers scan it, type the amount and pay from their bank accounts in a "
            "few seconds. A small speaker announces each payment aloud, so Shankar does not have to check his phone "
            "while pouring tea.\n\n"
            "The change has not been entirely smooth. When the bank's server is slow, a payment can take a minute to "
            "show, and a few elderly customers still prefer cash. Shankar therefore keeps a small tin of coins. But he "
            "says the benefits are clear: his daily records are now kept automatically, and last year his bank used "
            "his payment history to approve a small loan for a second stove, something he had never managed when he "
            "dealt only in cash."
        ),
    },
    "rc-monsoon": {
        "title": "Waiting for the Rain",
        "text": (
            "In much of central India, the kharif season begins not on a fixed date but with the arrival of the "
            "south-west monsoon. Farmers growing soybean, cotton and pulses watch the sky closely in June, because "
            "sowing too early can be as harmful as sowing too late. If seeds go into dry soil after a single heavy "
            "shower and the rain then stops for two weeks, the young plants wither and the farmer must buy seed and "
            "sow again.\n\n"
            "For this reason, agricultural officers usually advise farmers to wait until about 75 to 100 millimetres "
            "of rain has fallen in total before sowing. By then the soil holds enough moisture for seeds to sprout and "
            "survive a short dry spell.\n\n"
            "Waiting has its own risk. A delayed start shortens the growing season, and crops sown late may face the "
            "end of the monsoon before they mature. Some farmers in Madhya Pradesh have responded by choosing "
            "short-duration varieties of soybean that are ready to harvest in about 90 days instead of 110. Others "
            "have dug farm ponds that collect run-off during heavy rain. The stored water lets them give the crop one "
            "or two protective irrigations if the monsoon pauses at a critical stage, such as flowering.\n\n"
            "Neither method removes the uncertainty of the monsoon, but together they give farmers more room to "
            "manage it."
        ),
    },
    "rc-metro": {
        "title": "The Last Mile",
        "text": (
            "When a new metro line opens in an Indian city, the first figures released are usually about speed: a "
            "journey that took seventy minutes by road now takes twenty-five. Yet many metro systems carry fewer "
            "passengers in their early years than their planners projected. Transport researchers point to a problem "
            "known as the last mile.\n\n"
            "A metro station is rarely at a commuter's front door or office gate. The trip from home to the station, "
            "and from the destination station to the workplace, may involve broken footpaths, unsafe road crossings, "
            "or an auto-rickshaw ride that costs more than the metro ticket itself. For a person who must make that "
            "effort twice a day, a direct bus or a two-wheeler can seem simpler, even if the journey is slower.\n\n"
            "Cities that have tackled this problem have seen ridership rise. Some have introduced feeder buses timed "
            "to meet trains; others have built covered walkways and safe pedestrian crossings around stations, or "
            "placed shared bicycles at exits. One metro in south India was planned together with its feeder services "
            "and walking routes from the start, rather than adding them as an afterthought.\n\n"
            "The lesson is that a metro line is not just a railway. It works as the backbone of a network, and its "
            "success depends as much on the short trips at either end as on the fast ride in the middle."
        ),
    },
    "rc-startup": {
        "title": "From Tutors to Tests",
        "text": (
            "In 2019 three engineering graduates in Bengaluru started an app that connected school students with home "
            "tutors. They spent most of their seed money on advertising and signed up nearly two thousand tutors in "
            "six months. Bookings, however, stayed low. Parents liked the idea but were uneasy about letting a "
            "stranger from an app into their homes, and many tutors used the platform only to find students whom they "
            "then taught privately, cutting the app out of the payment.\n\n"
            "The founders spent a month calling former users instead of building new features. One pattern stood out: "
            "students did not mainly want lessons; they wanted to know where they stood before the board exams. So the "
            "team stopped the tutor service and launched short weekly practice tests with a detailed report on weak "
            "chapters, sold for a small monthly fee.\n\n"
            "The change was painful. Two of the original five employees left, and the founders had to explain to "
            "investors why a year's work was being set aside. But within eighteen months the test service had more "
            "paying users than the tutor app had ever had, and because no outsider had to enter anyone's home, the "
            "trust problem disappeared.\n\n"
            "Investors often call such a change a pivot. The founders prefer a simpler description: they stopped "
            "building what they had imagined and started building what their users had told them they needed."
        ),
    },
    "rc-kabaddi": {
        "title": "A Village Game on Prime Time",
        "text": (
            "For decades kabaddi was seen as a village game, played on mud courts at fairs and school sports days. It "
            "needed no equipment, only a flat patch of ground and two teams of seven, and its rules were simple: a "
            "raider crosses into the opponents' half, tries to touch one or more defenders, and must return to his own "
            "half in a single breath, which he shows by chanting 'kabaddi' without stopping.\n\n"
            "The arrival of a professional league in 2014 changed how the sport looked and who watched it. Matches "
            "moved indoors to synthetic mats under bright lights, and each raid was limited to thirty seconds, which "
            "made the game faster. Television producers added slow-motion replays and on-screen statistics such as "
            "successful raids and tackles. City viewers who had never played kabaddi began to follow it, and players "
            "from small towns became familiar faces in advertisements.\n\n"
            "The changes were not universally welcomed. Some older players felt that the mat and the shot clock took "
            "away the earthy character of the game, and that the chant, once the heart of a raid, was now barely "
            "audible over loud music. Supporters of the league reply that without a modern format, kabaddi would have "
            "struggled to attract sponsors or young talent.\n\n"
            "What both sides agree on is that more children now try the game, and that the village courts where most "
            "professionals first learned to play remain its true training ground."
        ),
    },
    "rc-stepwells": {
        "title": "Steps Down to Water",
        "text": (
            "Long before piped water, people in the dry regions of Gujarat and Rajasthan built stepwells: deep wells "
            "reached by long flights of stone steps. During the monsoon the water rose almost to the top; in the dry "
            "months it sank, and people simply walked further down to reach it. Because the water lay many metres "
            "below the surface, shaded by stone walls, it stayed cool and lost little to evaporation.\n\n"
            "Stepwells were more than reservoirs. Travellers rested in their cool galleries, women met there while "
            "collecting water, and many wells were decorated with carvings of gods, dancers and animals. Some were "
            "built by queens and wealthy merchants as acts of charity, and an inscription often recorded the donor's "
            "name.\n\n"
            "In the nineteenth and twentieth centuries, many stepwells fell out of use. Hand pumps and taps made the "
            "long walk down unnecessary, and some wells were filled with rubbish or declared unsafe. At the same time, "
            "the groundwater that once fed them was pumped out faster through tube wells, and several stepwells dried "
            "up entirely.\n\n"
            "Recently, some towns have cleaned old stepwells and repaired their channels so that they again collect "
            "rainwater. Engineers point out that the original builders understood something modern cities are "
            "relearning: in a land of short, heavy rains and long dry seasons, the most valuable thing is a way to "
            "store water where it falls."
        ),
    },
    "rc-moon": {
        "title": "Landing on a Budget",
        "text": (
            "On 23 August 2023, India's Chandrayaan-3 lander touched down near the Moon's south polar region, making "
            "India the first country to land a spacecraft there. The achievement drew attention not only because of "
            "where the lander came down but also because of what the mission cost: its budget was smaller than that "
            "of several big-budget space films.\n\n"
            "Indian space engineers have long worked within tight budgets. Instead of building many expensive test "
            "models, they rely heavily on computer simulations and on reusing designs that have already flown. "
            "Chandrayaan-3 did not carry an orbiter of its own; the orbiter of its predecessor, Chandrayaan-2, was "
            "still circling the Moon and served as an extra communication link. The new mission carried only a "
            "propulsion module, a lander and a small rover. Its route was also chosen to save fuel: rather than flying "
            "straight to the Moon, the spacecraft circled Earth in ever-wider orbits, gaining speed each time, before "
            "slipping into lunar orbit. The journey took about forty days instead of a few.\n\n"
            "Thrift had its limits. Chandrayaan-2's lander had crashed in 2019, and engineers responded by "
            "strengthening Chandrayaan-3's legs, widening its landing zone and adding more sensors and fuel. They "
            "accepted a heavier lander in return for a better chance of success.\n\n"
            "The lesson many engineers draw is that frugal design is not the same as cutting corners. It means "
            "spending carefully on what matters most."
        ),
    },
    "rc-millets": {
        "title": "The Return of Millets",
        "text": (
            "Until the 1960s, millets such as jowar, bajra and ragi were everyday food for millions of Indian "
            "families, especially in dry regions. Over the following decades they slowly disappeared from many "
            "kitchens. The Green Revolution brought high-yielding varieties of rice and wheat, backed by irrigation, "
            "fertilisers and assured government purchase. Rice and wheat also became cheap through ration shops, and "
            "many families came to see millets as coarse food for the poor.\n\n"
            "Interest has returned for several reasons. Nutritionists point out that millets are rich in fibre and "
            "minerals; ragi, for instance, is a good source of calcium. Many millets release sugar into the blood more "
            "slowly than polished rice, which matters in a country where many people live with diabetes. Farmers and "
            "scientists value a different quality: most millets grow on poor soils with little water, which makes "
            "them useful as rainfall becomes less predictable.\n\n"
            "The United Nations declared 2023 the International Year of Millets after a proposal by India, and some "
            "state governments have added millets to school meals and ration shops.\n\n"
            "Obstacles remain. Millets take more effort to process than rice, few farmers have reliable buyers for "
            "them, and many city families do not know how to cook them. Supporters argue that unless these practical "
            "problems are solved, the revival may remain a trend in expensive health stores rather than a change on "
            "ordinary plates."
        ),
    },
    "rc-mangroves": {
        "title": "The Forest That Breathes with the Tide",
        "text": (
            "The Sundarbans, spread across the delta of the Ganga, Brahmaputra and Meghna rivers in India and "
            "Bangladesh, is the largest mangrove forest in the world. Twice a day the tide floods large parts of it "
            "with salty water and then withdraws, leaving mud flats criss-crossed by channels.\n\n"
            "Few trees can survive such conditions, but mangroves have adapted in remarkable ways. Some species send "
            "up pencil-like roots, called pneumatophores, that stick out of the mud and take in air, since the "
            "waterlogged soil itself holds very little oxygen. Others get rid of excess salt through their leaves.\n\n"
            "For the people of the delta, the forest is a natural sea wall. When a cyclone strikes, the dense tangle "
            "of roots and trunks slows the wind and breaks the force of the storm surge before it reaches villages "
            "further inland. Studies after major cyclones have found that villages behind wide belts of mangroves "
            "generally suffered less damage than those where the forest had been cleared for shrimp farms or rice "
            "fields.\n\n"
            "The forest also supports fishing, honey collection and the Royal Bengal tiger. Yet rising sea levels and "
            "the clearing of mangroves threaten it. Conservation groups now work with villagers to replant mangroves "
            "along embankments, arguing that protecting the forest costs less than rebuilding homes after every storm."
        ),
    },
    "rc-chess": {
        "title": "Sixty-Four Squares",
        "text": (
            "When Viswanathan Anand became India's first grandmaster in 1988, the country had almost no professional "
            "chess culture. Young players learned from books, travelled long distances for tournaments, and rarely "
            "played opponents stronger than themselves. Today India has more than eighty grandmasters, and teenagers "
            "from Chennai, Kolkata and smaller towns regularly beat world champions.\n\n"
            "Coaches give several reasons for this change. Anand's success showed a generation of parents that chess "
            "could be a career. Chess engines, computer programs far stronger than any human, allow a student in a "
            "small town to check every game for mistakes. Online platforms let players face strong opponents at any "
            "hour without the cost of travel. During the pandemic years, when schools closed, many children spent long "
            "hours on these platforms and improved quickly.\n\n"
            "Coaches also warn of a cost. Students who lean on engines may memorise long sequences of computer moves "
            "without understanding the plans behind them, and they can be lost once an opponent leaves familiar "
            "ground. Several leading trainers therefore insist that their students solve positions on a physical "
            "board without help, and explain their choices aloud, before checking with a computer.\n\n"
            "The strongest young players, they say, use the machine as a sparring partner, not as a substitute for "
            "thinking."
        ),
    },
    "rc-ikat": {
        "title": "The Loom and the Machine",
        "text": (
            "In the village of Pochampally in Telangana, weavers produce ikat saris, in which the threads are tied and "
            "dyed in patterns before they are woven, so that the design appears as the cloth takes shape on the loom. "
            "A single sari can take a weaver and an assistant more than a week. The skill is passed down in families, "
            "and the region's ikat has a Geographical Indication tag, which means that only cloth made there may "
            "legally use the name.\n\n"
            "Handloom weavers face strong competition from power looms, which can turn out cloth with printed "
            "imitations of ikat patterns in a fraction of the time. To a casual buyer, a printed sari can look much "
            "like a handwoven one, and it costs far less. The difference shows on close inspection: in true ikat the "
            "pattern is equally clear on both sides of the cloth, and its edges are slightly feathered, because the "
            "dyed threads never line up perfectly.\n\n"
            "Many young people in weaving families now prefer jobs in nearby towns, which pay regular wages. "
            "Cooperatives and designers have tried to reverse this by selling directly to city buyers online, cutting "
            "out middlemen so that more of the price reaches the weaver. Some weavers say their income has improved; "
            "others say orders are irregular.\n\n"
            "The future of the craft may depend on whether buyers are willing to pay for the time that cannot be seen "
            "in a photograph."
        ),
    },
    "rc-stubble": {
        "title": "Smoke After the Harvest",
        "text": (
            "Every year in October and November, air quality in Delhi and much of north India worsens sharply. One "
            "contributor is stubble burning in Punjab and Haryana, where farmers set fire to the straw left in their "
            "fields after the rice harvest.\n\n"
            "The practice is driven by time. Rice is harvested in October, and wheat must be sown by about "
            "mid-November for a good yield. Combine harvesters, which most farmers hire, cut the grain but leave tall "
            "stalks behind. Clearing them by hand or machine costs money and takes days; a match costs almost nothing "
            "and clears a field in hours.\n\n"
            "Burning does damage beyond the city air. It kills useful soil organisms and burns away organic matter "
            "that would otherwise enrich the field. Alternatives exist. Machines such as the Happy Seeder can sow "
            "wheat directly through the stubble, leaving the straw as a mulch that keeps the soil moist. Straw can "
            "also be collected and sold to power plants. Governments have offered subsidies for such machines, but "
            "many small farmers say they are still too expensive to buy or are not available for hire when needed.\n\n"
            "Experts note that stubble smoke is only one source of winter pollution. Vehicle exhaust, construction "
            "dust and industry also contribute, and cold, still winter air traps pollutants close to the ground. "
            "Solving the problem, they argue, will need action on every source rather than blame on any single one."
        ),
    },
    "rc-shg": {
        "title": "Small Loans, Shared Trust",
        "text": (
            "In many Indian villages, a woman who needs a few thousand rupees for seeds or a sewing machine has "
            "traditionally had two choices: borrow from a moneylender at very high interest, or do without. Banks "
            "rarely lent such small sums, because the paperwork cost more than the loan earned and the borrower "
            "usually had no property to offer as security.\n\n"
            "Self-help groups offered a third way. Ten to twenty women from the same neighbourhood meet every week or "
            "month, and each puts a small fixed amount into a common fund. The group lends from this fund to members "
            "who need money, and members repay with modest interest. After the group has saved and lent regularly for "
            "some months, a bank can lend it a larger amount, using the group's record in place of property. Because "
            "members know one another and their own savings are at stake, they press each other to repay, and "
            "repayment rates are often high.\n\n"
            "The benefits go beyond money. Members learn to keep accounts and speak at bank meetings, and some groups "
            "have taken up village issues such as drinking water or girls' schooling.\n\n"
            "Problems exist too. Some groups exist mainly on paper, formed to obtain a loan and then abandoned. Others "
            "take loans larger than their members' businesses can support. Trainers who work with such groups say the "
            "strongest are those that saved together for a long time before they borrowed."
        ),
    },
    "rc-nalanda": {
        "title": "The University of Nalanda",
        "text": (
            "Nalanda, in present-day Bihar, was one of the great centres of learning in the ancient world. From about "
            "the fifth century CE until the twelfth, it attracted students and teachers from across Asia. Its campus "
            "had lecture halls, temples and residential buildings for monks, and its library was said to fill several "
            "tall buildings.\n\n"
            "The Chinese scholar Xuanzang, who studied there in the seventh century, left one of the most detailed "
            "accounts. He wrote that entry was difficult: learned gatekeepers questioned applicants, and many were "
            "turned away. Those admitted studied Buddhist philosophy along with grammar, logic, medicine and other "
            "subjects, and debate was central to learning.\n\n"
            "Nalanda was supported by grants from kings, who gave it the revenue of surrounding villages for its "
            "upkeep. This meant that students did not pay for their food or lodging.\n\n"
            "The university declined in the twelfth century. It was attacked and burnt, and royal support for "
            "Buddhist institutions had already been shrinking. A popular story says the library burned for months, "
            "though historians treat such stories with caution.\n\n"
            "In 2014, a new Nalanda University began teaching near the old site, with support from several Asian "
            "countries. Its founders described it as a revival of the old ideal of a place where scholars from many "
            "lands learn together, rather than a recreation of the ancient institution."
        ),
    },
    "rc-elnino": {
        "title": "A Warm Sea Far Away",
        "text": (
            "The Indian monsoon is shaped by events thousands of kilometres away. One of the most important is El "
            "Nino, a periodic warming of the surface waters of the central and eastern Pacific Ocean. It occurs every "
            "two to seven years and usually lasts nine months to a year.\n\n"
            "When El Nino develops, the pattern of rising and sinking air over the tropics shifts. Air tends to rise "
            "over the warm Pacific waters and sink over the Indian region, which suppresses the formation of rain "
            "clouds. As a result, El Nino years are often years of weak monsoon rainfall in India. Several of the "
            "country's worst droughts, including those of 1987 and 2009, occurred during El Nino years.\n\n"
            "The link is strong but not certain. In 1997, during one of the strongest El Nino events of the century, "
            "India received normal rainfall. Scientists later pointed to a pattern in the Indian Ocean itself, called "
            "the Indian Ocean Dipole, in which the western part of the ocean becomes warmer than the eastern part. A "
            "positive dipole can bring extra rain to India and partly offset the effect of El Nino.\n\n"
            "For this reason, the India Meteorological Department does not forecast the monsoon from El Nino alone. "
            "Its forecasts combine conditions in both oceans with other factors, and it updates them as the season "
            "approaches. Farmers and planners are advised to treat an El Nino warning as a reason for preparation, "
            "not panic."
        ),
    },
    "rc-dabba": {
        "title": "Lunch on Time",
        "text": (
            "Every working day in Mumbai, about five thousand dabbawalas carry home-cooked lunches from kitchens to "
            "offices and bring the empty boxes back in the afternoon. The system has run for more than a century and "
            "handles roughly two lakh lunch boxes a day.\n\n"
            "A tiffin may pass through three or four hands before it reaches its owner. A dabbawala collects boxes "
            "from homes in one neighbourhood and takes them to the nearest railway station, where they are sorted by "
            "destination. They travel by suburban train in crates, are sorted again at the destination station, and "
            "are carried to offices on foot or by bicycle. The return journey reverses the chain.\n\n"
            "The boxes are not tracked by computer. Instead each carries a short code painted on its lid, using "
            "letters, numbers and colours, which shows the area of collection, the destination station, and the "
            "building and floor. Most dabbawalas have little formal schooling, but the code is simple enough to read "
            "at a glance.\n\n"
            "Observers usually credit the system's reliability to punctuality and teamwork. Trains wait for no one, "
            "so every link in the chain must be on time. The dabbawalas are organised as a trust in which members "
            "share earnings, and when one of them falls ill, others on the route cover his deliveries. Errors are "
            "said to be very rare, though exact figures are hard to verify."
        ),
    },
    "rc-ev": {
        "title": "Charging Ahead on Two Wheels",
        "text": (
            "Electric scooters have become a common sight in Indian cities over the past few years. For a delivery "
            "rider who covers a hundred kilometres a day, the appeal is mostly financial: electricity per kilometre "
            "costs a fraction of petrol, and an electric motor has far fewer moving parts to service.\n\n"
            "The main drawback is the battery. It is the most expensive part of the scooter, and its range falls with "
            "age, heavy loads and hot weather. Charging at home takes several hours, which is difficult for riders who "
            "live in rented rooms without a parking space or a safe power point.\n\n"
            "One solution being tried is battery swapping. Instead of waiting for a charge, a rider pulls into a "
            "swapping station, removes the empty battery and slots in a charged one in under two minutes, paying for "
            "the energy used. Since riders do not own the battery, the scooter itself costs less to buy. Swapping "
            "works well, however, only when many scooters use the same battery design and when stations are close "
            "together; companies that each use their own design have to build separate networks.\n\n"
            "Safety has also drawn attention after several scooters caught fire. Most such fires have been traced to "
            "faulty battery cells or poor heat management, and stricter testing standards have since been introduced. "
            "Buyers, experts say, should look at battery quality and after-sales service, not just at the purchase "
            "price."
        ),
    },
    "rc-dairy": {
        "title": "Milk in Many Hands",
        "text": (
            "Before the late 1940s, dairy farmers in the Kheda district of Gujarat sold their milk to private traders, "
            "who set the prices and often paid late. Since milk spoils within hours, a farmer with no way to keep it "
            "cool had to accept whatever price was offered.\n\n"
            "Farmers responded by forming a cooperative. Each village set up a society where members brought their "
            "milk twice a day. The milk was tested for fat content, and each farmer was paid according to the quantity "
            "and the fat content, usually within a few days. The societies sent the milk to a shared plant that "
            "chilled, processed and sold it, and the profits went back to the members.\n\n"
            "The model spread across Gujarat and, from 1970, across much of India under a national programme known as "
            "Operation Flood, which helped make India the largest milk producer in the world. Much of this milk comes "
            "from small farmers with only two or three animals.\n\n"
            "Supporters say the cooperative gave small producers bargaining power they could never have had alone. "
            "Critics point out that some cooperatives have become slow and political, with elections dominated by "
            "local leaders. Still, the basic idea of collecting from many small farmers and selling as one remains "
            "influential in other sectors, from vegetables to handicrafts."
        ),
    },
    "rc-sleep": {
        "title": "The Glow Before Bed",
        "text": (
            "Many college students in India now spend the last hour before sleep looking at a phone. Researchers who "
            "study sleep say this habit affects rest in two separate ways.\n\n"
            "The first is light. Phone and laptop screens give off a good deal of blue light, and the body treats "
            "bright light as a signal of daytime. Light in the evening delays the release of melatonin, a hormone that "
            "makes us feel sleepy, so people who use screens late tend to fall asleep later. Night modes that shift "
            "the screen to warmer colours reduce this effect somewhat but do not remove it.\n\n"
            "The second is content. A gripping video, a group chat or an online game keeps the mind alert, and the "
            "urge to see just one more post pushes bedtime later. Researchers note that even a dim screen can delay "
            "sleep if what is on it is exciting.\n\n"
            "Lost sleep adds up. A student who sleeps five hours a night during exam weeks may feel fine in the "
            "morning, yet tests show slower reaction times and weaker memory for what was studied the previous day.\n\n"
            "The advice from sleep researchers is simple, if not easy: stop using screens about an hour before bed, "
            "keep the phone out of arm's reach at night, and go to bed and wake up at about the same time each day, "
            "including weekends."
        ),
    },
    "rc-drs": {
        "title": "A Second Look",
        "text": (
            "For most of cricket's history, the on-field umpire's decision was final. A batter given out leg before "
            "wicket walked off even if television replays later showed that the ball would have missed the stumps. "
            "The Decision Review System, first tried in international cricket in 2008, changed that.\n\n"
            "Under the system, each team has a limited number of reviews per innings. A captain who believes a "
            "decision is wrong can ask for it to be checked by the third umpire, who uses replays, ball-tracking that "
            "predicts the ball's path, and sound or heat sensors that detect whether the ball touched the bat. If the "
            "review shows the decision was wrong, it is reversed and the team keeps its review; if the decision is "
            "clearly right, the team loses that review.\n\n"
            "For leg-before decisions, the system includes a rule called umpire's call. If ball-tracking shows the "
            "ball only just clipping the stumps, the original on-field decision stands. The rule recognises that "
            "ball-tracking is a prediction with a small margin of error, and it keeps the on-field umpire's judgement "
            "important.\n\n"
            "Critics argue that umpire's call confuses viewers, since the same delivery can be out or not out "
            "depending on the first decision. Supporters reply that the system was meant to remove clear mistakes, "
            "not to replace umpires, and that, judged by that aim, it has largely succeeded."
        ),
    },
}


def _blocks(src):
    out, cur, last = [], None, None
    for line in src.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            lv, passage = s[3:].split()
            cur = {"level": LEVELS[lv], "passage": passage}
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
    qs = []
    for k, r in enumerate(rows):
        opts, hints, dis = _parts(r["O"]), _parts(r["H"]), _parts(r["D"])
        if len(opts) != 4 or len(hints) != 3 or len(dis) != 3:
            raise ValueError(f"{short[k]}: needs 4 options, 3 hints, 3 distractors")
        if r["passage"] not in PASSAGES:
            raise ValueError(f"{short[k]}: no passage {r['passage']}")
        mates = [short[i] for i in range(len(rows)) if rows[i]["passage"] == r["passage"] and i != k]
        mis = int(r.get("M", 1))
        qs.append({
            "level": r["level"],
            "passage": r["passage"],
            "text": r["Q"].replace("\\n", "\n"),
            "options": opts,
            "answer": 0,
            "hints": hints,
            "solution": r["S"].replace("\\n", "\n"),
            "shortcut": r.get("K") or SHORTCUT[r["level"]],
            "mistake": {"option": mis, "text": dis[mis - 1]},
            "distractors": {j + 1: d for j, d in enumerate(dis)},
            "similar": mates[:3],
            "seconds": int(r.get("T", SECONDS[r["level"]])),
        })
    return qs


SOURCE = r"""
## e rc-upi
Q: According to the passage, what was Shankar's biggest problem before he started taking UPI payments?
O: Giving customers the right change | Finding enough customers | Paying the rent for his stall | Buying milk on credit
H: Look at the first paragraph. | One sentence names his "biggest headache". | It involved coins and small notes.
S: The passage says: "Making change was his biggest headache." Customers left while he looked for a five-rupee coin.
D: He did lose some customers, but only because making change took time; that was the effect, not the main problem. | Rent is never mentioned. | Buying milk on credit is never mentioned.

## e rc-upi
Q: How does Shankar know that a customer's payment has arrived while he is pouring tea?
O: A small speaker announces each payment aloud | He gets a call from the bank | The customer shows him the phone screen | He checks his phone after every sale
H: Look at the second paragraph. | He does not need to look at anything. | Something makes a sound.
S: The passage says a small speaker announces each payment aloud, so he does not have to check his phone.
D: No call from the bank is mentioned. | The passage does not mention customers showing their screens. | The passage says the speaker means he does not have to check his phone.

## m rc-upi
Q: Why does Shankar still keep a small tin of coins at his stall?
O: Some payments are slow to show and a few elderly customers prefer cash | His bank asks him to keep a cash balance | He uses the coins to buy supplies each morning | UPI does not work at night
H: Find the word "therefore" in the third paragraph. | Read the sentence just before it. | Two problems are given.
S: The third paragraph says a payment can take a minute to show when the server is slow, and a few elderly customers still prefer cash. "Shankar therefore keeps a small tin of coins."
D: The bank is mentioned only for the loan, not a cash balance. | Buying supplies with coins is not mentioned. | Nothing is said about UPI failing at night; only about slow servers.

## m rc-upi
Q: What helped Shankar obtain a loan for a second stove?
O: The record of his UPI payments | His savings in the coin tin | A government scheme for street vendors | A guarantee from a friend
H: Read the last sentence. | The bank looked at something. | Something that was kept automatically.
S: "His bank used his payment history to approve a small loan for a second stove."
D: The coin tin is for customers who pay in cash; it is not linked to the loan. | No government scheme is mentioned. | No friend or guarantee is mentioned.

## h rc-upi
Q: Which of the following can be inferred from the passage?
O: Keeping track of his daily earnings was harder for Shankar before he began taking UPI payments | Shankar no longer accepts any cash payments | All of Shankar's customers now pay by UPI | UPI payments at the stall never take more than a few seconds
H: Check each option against the passage. | Three options are contradicted by the third paragraph. | Look at what he did every night in the cash days.
S: In the cash days "he counted the day's takings twice because he often found the total short"; today "his daily records are now kept automatically". So keeping track was harder before UPI. The other three are contradicted: he still keeps coins, some elderly customers prefer cash, and a payment can take a minute when the server is slow.
D: He still keeps a tin of coins for cash customers. | A few elderly customers still prefer cash. | A payment can take a minute when the server is slow.

## e rc-monsoon
Q: According to the passage, what marks the start of the kharif season in central India?
O: The arrival of the south-west monsoon | A fixed date in June | The end of the rabi harvest | An announcement by agricultural officers
H: Read the first sentence. | It says "not on a fixed date but...". | It is a weather event.
S: "The kharif season begins not on a fixed date but with the arrival of the south-west monsoon."
D: The passage says it is not a fixed date, though farmers watch the sky in June. | The rabi harvest is not mentioned. | Officers give advice on when to sow, but they do not start the season.

## e rc-monsoon
Q: What happens, according to the passage, when seeds are sown after one heavy shower and the rain then stops for two weeks?
O: The young plants wither and the farmer must sow again | The seeds sprout faster than usual | The crop is ready in about 90 days | The field floods and the seeds rot
H: Look at the last sentence of the first paragraph. | Dry soil follows the shower. | The farmer has to buy seed again.
S: "The young plants wither and the farmer must buy seed and sow again."
D: Nothing says they sprout faster. | The 90-day figure is about short-duration varieties. | The problem described is dryness, not flooding.

## m rc-monsoon
Q: Why do agricultural officers advise farmers to wait for about 75 to 100 millimetres of rain before sowing?
O: By then the soil holds enough moisture for seeds to sprout and survive a short dry spell | So that farm ponds are full before sowing | So that seed prices fall | So that pests are washed away
H: Read the second paragraph. | The sentence starting "By then" gives the reason. | It is about the soil.
S: "By then the soil holds enough moisture for seeds to sprout and survive a short dry spell."
D: Farm ponds are a separate method mentioned later, not the reason for the advice. | Seed prices are not mentioned. | Pests are not mentioned.

## m rc-monsoon
Q: What problem are short-duration soybean varieties meant to solve?
O: A late start may leave too little time for the crop to mature before the monsoon ends | Soybean fetches a low price in the market | Long-duration varieties need fertiliser | Farm ponds dry up in summer
H: Read the third paragraph from "Waiting has its own risk". | What happens to crops sown late? | Shorter crops finish sooner.
S: A delayed start shortens the season, and late crops "may face the end of the monsoon before they mature". Varieties ready in 90 days instead of 110 respond to that risk.
D: Market prices are not mentioned. | Fertiliser is not mentioned. | The ponds are a different method and their drying is not mentioned.

## h rc-monsoon
Q: Which of these does the passage NOT mention as a way of managing the uncertain monsoon?
O: Buying crop insurance | Choosing short-duration varieties | Digging farm ponds | Waiting until enough rain has fallen before sowing
H: List the methods the passage gives. | There are three. | Which option is not among them?
S: The passage mentions waiting for 75 to 100 mm of rain, short-duration varieties and farm ponds. Crop insurance is never mentioned.
D: Short-duration varieties are mentioned in the third paragraph. | Farm ponds are mentioned in the third paragraph. | Waiting for enough rain is the officers' advice in the second paragraph.

## e rc-metro
Q: According to the passage, what is usually highlighted first when a new metro line opens?
O: How much the line cuts travel time | How much the line cost to build | How many jobs it created | How many passengers it carries
H: Read the first sentence. | "The first figures released are usually about..." | Seventy minutes becomes twenty-five.
S: "The first figures released are usually about speed: a journey that took seventy minutes by road now takes twenty-five."
D: Building cost is not mentioned. | Jobs are not mentioned. | Passenger numbers are discussed as a later problem, not the first figure released.

## e rc-metro
Q: What does "the last mile" refer to in the passage?
O: The trip between a commuter's home or workplace and the metro station | The final station on a metro line | The last train of the night | The final stage of building a metro line
H: Read the second paragraph. | A station is rarely at your front door. | The short trips at each end.
S: The second paragraph explains it: the trip from home to the station and from the station to the workplace.
D: Taking "last" to mean the end of the line. | Taking "last" to mean the last train. | Taking "last" to mean the end of construction.

## m rc-metro
Q: Why might a commuter choose a direct bus even though it is slower than the metro?
O: Getting to and from the metro station can take effort and may cost more than the ticket | Buses are always cheaper than the metro | The metro is unsafe to travel in | Metro trains run only at peak hours
H: Read the end of the second paragraph. | Think about the trip to the station. | Broken footpaths, unsafe crossings, costly auto rides.
S: The trip to and from the station may involve broken footpaths, unsafe crossings or an auto ride costing more than the ticket, so a direct bus "can seem simpler, even if the journey is slower".
D: The passage compares the auto fare with the metro ticket, not bus fares in general. | The road crossings near stations are unsafe, not the metro itself. | Train timings are not mentioned.

## m rc-metro
Q: Which of the following is NOT given in the passage as a way cities have made metro stations easier to reach?
O: Free metro tickets for regular commuters | Feeder buses timed to meet trains | Covered walkways and safe crossings | Shared bicycles at station exits
H: Read the third paragraph. | List what cities have done. | Which option is not on the list?
S: The third paragraph lists feeder buses, covered walkways, safe crossings and shared bicycles. Free tickets are not mentioned.
D: Feeder buses are mentioned. | Covered walkways and safe crossings are mentioned. | Shared bicycles are mentioned.

## h rc-metro
Q: What is the central argument of the passage?
O: A metro's success depends on how easily people can reach and leave its stations | Metro lines should be replaced by direct buses | Station access has little effect on how many people use a metro | Metro lines should be built only in small cities
H: Read the last paragraph. | "Its success depends as much on..." | The short trips at either end.
S: The passage ends: a metro's "success depends as much on the short trips at either end as on the fast ride in the middle". The whole passage builds to this.
D: The passage explains why some people choose buses but never argues that metros should be replaced. | The passage says the opposite: cities that improved access saw ridership rise. | Small cities are never discussed.

## e rc-startup
Q: What service did the app offer when it was first started?
O: It connected school students with home tutors | It sold weekly practice tests | It streamed recorded video lessons | It ran coaching centres for board exams
H: Read the first sentence. | Who did the app connect? | Students and tutors.
S: "Three engineering graduates ... started an app that connected school students with home tutors."
D: The practice tests came later, after the change. | Video lessons are not mentioned. | Coaching centres are not mentioned.

## e rc-startup
Q: What did the founders do for a month when bookings stayed low?
O: They called former users | They built new features | They raised more money from investors | They signed up more tutors
H: Look at the start of the second paragraph. | "Instead of building new features". | They talked to people.
S: "The founders spent a month calling former users instead of building new features."
D: The passage says they did this instead of building new features. | Investors come up later, when the change had to be explained. | Signing up tutors happened in the first six months.

## m rc-startup
Q: According to the passage, which two reasons kept bookings low on the tutor app?
O: Parents were uneasy about strangers in their homes, and tutors took students off the app | The app was too expensive, and tutors were not qualified | There was no advertising, and too few tutors signed up | Students did not have phones, and parents preferred coaching centres
H: Read the end of the first paragraph. | One reason is about parents, one about tutors. | Trust and payment.
S: Parents "were uneasy about letting a stranger from an app into their homes", and many tutors "taught privately, cutting the app out of the payment".
D: Price and tutor quality are not mentioned. | They spent most of their money on advertising and signed up nearly two thousand tutors. | Phones and coaching centres are not mentioned.

## m rc-startup
Q: How did the new practice-test service solve the trust problem?
O: No outsider had to enter anyone's home | Every tutor was checked by the police | Parents could watch every lesson online | Tests were taken only at school
H: Read the end of the third paragraph. | What was the trust problem about? | Strangers coming into homes.
S: "Because no outsider had to enter anyone's home, the trust problem disappeared."
D: Police checks are not mentioned. | Watching lessons online is not mentioned. | Where the tests were taken is not stated.

## h rc-startup
Q: The founders' "simpler description" of the pivot suggests that they see the change mainly as
O: building what users said they needed instead of what the founders had imagined | following the advice of their investors | copying a rival company's product | cutting costs by reducing staff
H: Read the last sentence. | Whose ideas did they stop following? | Whose needs did they start following?
S: They "stopped building what they had imagined and started building what their users had told them they needed".
D: The investors had to be persuaded; the change did not come from them. | No rival company is mentioned. | Two employees left, but the passage presents that as a painful result, not the aim.

## e rc-kabaddi
Q: How does a kabaddi raider show that he has not taken a breath during a raid?
O: By chanting "kabaddi" without stopping | By touching the centre line | By raising his hand | By returning within thirty seconds
H: Read the end of the first paragraph. | "Which he shows by..." | Something he says.
S: The raider "must return to his own half in a single breath, which he shows by chanting 'kabaddi' without stopping".
D: The centre line is not mentioned. | Raising a hand is not mentioned. | The thirty-second limit is a league rule about time, not proof of a single breath.

## e rc-kabaddi
Q: Which change to the game does the passage say the professional league made?
O: Each raid was limited to thirty seconds | Teams were enlarged to ten players | Matches were moved to mud courts | The chant was removed from the rules
H: Read the second paragraph. | One change is about time. | It made the game faster.
S: "Each raid was limited to thirty seconds, which made the game faster."
D: Team size changes are not mentioned. | The league moved matches indoors to mats, away from mud. | The chant is said to be hard to hear, not removed.

## m rc-kabaddi
Q: Why were some older players unhappy with the league's changes?
O: They felt the mat and the shot clock took away the game's earthy character | They were not paid to play in the league | They thought matches had become too slow | They found the new rules too complicated
H: Read the third paragraph. | "Some older players felt that..." | Earthy character.
S: "Some older players felt that the mat and the shot clock took away the earthy character of the game."
D: Pay is not mentioned. | The passage says the game became faster. | Complicated rules are not mentioned.

## m rc-kabaddi
Q: What argument do supporters of the league give in reply to its critics?
O: Without a modern format, kabaddi would have struggled to attract sponsors and young talent | The chant is still clearly heard in every match | Village courts are no longer needed | City viewers prefer mud courts
H: Read the last sentence of the third paragraph. | "Supporters of the league reply that..." | Sponsors and talent.
S: Supporters "reply that without a modern format, kabaddi would have struggled to attract sponsors or young talent".
D: The passage says the chant is barely audible now. | Both sides agree the village courts are still the true training ground. | Nothing says city viewers prefer mud courts.

## h rc-kabaddi
Q: Which statement would both the critics and the supporters of the league agree with, according to the passage?
O: Village courts are still where most professionals first learn the game | The shot clock has improved the game | The chant no longer matters in a raid | The league should go back to mud courts
H: Read the last paragraph. | "What both sides agree on is..." | Two points are given there.
S: Both sides agree that more children try the game and that "the village courts where most professionals first learned to play remain its true training ground".
D: Critics object to the shot clock. | Critics regret that the chant is now barely audible; they think it matters. | Supporters defend the modern format.

## e rc-stepwells
Q: Why did the water in a stepwell stay cool, according to the passage?
O: It lay deep below the surface, shaded by stone walls | Ice was carried down the steps | It came from mountain streams | It flowed in and out all the time
H: Read the last sentence of the first paragraph. | "Because the water lay..." | Depth and shade.
S: "Because the water lay many metres below the surface, shaded by stone walls, it stayed cool."
D: Ice is not mentioned. | Mountain streams are not mentioned. | The water rose and sank with the seasons; nothing says it flowed constantly.

## e rc-stepwells
Q: In the dry months, how did people reach the water in a stepwell?
O: They walked further down the steps | They waited for the monsoon | They fetched water from a nearby river | They used hand pumps
H: Read the second sentence. | The water level sank. | People went to meet it.
S: "In the dry months it sank, and people simply walked further down to reach it."
D: The passage says they reached it in the dry months, without waiting. | Rivers are not mentioned. | Hand pumps came much later and made the wells less used.

## m rc-stepwells
Q: Which detail in the passage shows that stepwells were more than places to store water?
O: Travellers rested in them and women met there while collecting water | They were filled with rubbish | They lost little water to evaporation | They were reached by long flights of stairs
H: Read the second paragraph. | It begins "Stepwells were more than reservoirs". | People used them for other things too.
S: "Travellers rested in their cool galleries, women met there while collecting water", which shows a social role beyond storage.
D: Being filled with rubbish is part of their later decline. | Low evaporation is about storing water. | The stairs are how water was reached.

## m rc-stepwells
Q: According to the passage, why did several stepwells dry up entirely?
O: The groundwater that fed them was pumped out faster through tube wells | Earthquakes cracked their walls | The monsoon stopped reaching the region | Their carvings were removed
H: Read the third paragraph. | Find the words "dried up". | Something happened to the water underground.
S: "The groundwater that once fed them was pumped out faster through tube wells, and several stepwells dried up entirely."
D: Earthquakes are not mentioned. | The monsoon is still described as bringing short, heavy rains. | Removal of carvings is not mentioned.

## h rc-stepwells
Q: What, according to the engineers, are modern cities relearning from the builders of stepwells?
O: The value of storing rainwater where it falls | The need to decorate public buildings | That tube wells are the best source of water | That piped water should be given up
H: Read the last sentence. | "Something modern cities are relearning". | It is about rain and dry seasons.
S: The engineers say that in a land of short heavy rains and long dry seasons, "the most valuable thing is a way to store water where it falls".
D: Carvings are mentioned earlier, but not as the lesson. | Tube wells are blamed for lowering groundwater. | The passage does not suggest giving up piped water.

## e rc-moon
Q: Why was India the first country to achieve something with Chandrayaan-3, according to the passage?
O: It was the first to land a spacecraft near the Moon's south polar region | It was the first to reach the Moon | It was the first to put a rover on Mars | It was the first to send an orbiter around the Moon
H: Read the first sentence. | "Making India the first country to..." | It is about where it landed.
S: The lander "touched down near the Moon's south polar region, making India the first country to land a spacecraft there".
D: The passage claims a first only for the south polar landing, not for reaching the Moon. | Mars is not mentioned. | The passage mentions Chandrayaan-2's orbiter but claims no first for it.

## e rc-moon
Q: How did Chandrayaan-3 travel from Earth to the Moon?
O: It circled Earth in ever-wider orbits before slipping into lunar orbit | It flew straight to the Moon in a few days | It was launched from Chandrayaan-2's orbiter | It travelled by way of Mars
H: Read the sentence about its route. | It did not fly straight. | It gained speed in each loop.
S: "Rather than flying straight to the Moon, the spacecraft circled Earth in ever-wider orbits, gaining speed each time, before slipping into lunar orbit."
D: The passage says the opposite: it did not fly straight, and took about forty days. | The orbiter served as a communication link only. | Mars is not mentioned.

## m rc-moon
Q: Why did Chandrayaan-3 not need an orbiter of its own?
O: Chandrayaan-2's orbiter was still circling the Moon and could serve as a communication link | Orbiters are not allowed near the south pole | The rover could send signals straight to Earth | An orbiter would have been too heavy to launch
H: Read the second paragraph. | What was already near the Moon? | An older mission's part.
S: "The orbiter of its predecessor, Chandrayaan-2, was still circling the Moon and served as an extra communication link."
D: No such rule is mentioned. | The rover's signals are not discussed. | Weight is mentioned only for the lander, not an orbiter.

## m rc-moon
Q: What did engineers change after Chandrayaan-2's lander crashed in 2019?
O: They strengthened the legs, widened the landing zone and added sensors and fuel | They made the lander lighter | They removed the rover | They chose a direct route to the Moon
H: Read the third paragraph. | Several changes are listed. | They accepted extra weight for safety.
S: Engineers responded "by strengthening Chandrayaan-3's legs, widening its landing zone and adding more sensors and fuel".
D: The passage says they accepted a heavier lander. | The mission carried a small rover. | It took the longer, fuel-saving route.

## h rc-moon
Q: According to the passage, what does "frugal design" mean to the engineers?
O: Spending carefully on what matters most | Spending as little as possible on every part | Avoiding all testing to save money | Copying the designs of other countries
H: Read the last paragraph. | It says what frugal design is not. | Then what it is.
S: "Frugal design is not the same as cutting corners. It means spending carefully on what matters most." The extra spending on the lander's safety shows this.
D: The passage says frugal design is not cutting corners, and they spent extra on the lander. | They rely on simulations, but nothing says they avoid all testing. | They reuse their own earlier designs, not other countries'.

## e rc-millets
Q: Which millet does the passage name as a good source of calcium?
O: Ragi | Jowar | Bajra | Polished rice
H: Look in the second paragraph. | "For instance". | Calcium.
S: "Ragi, for instance, is a good source of calcium."
D: Jowar is named only as an everyday millet. | Bajra is named only as an everyday millet. | Rice is not a millet, and it is compared unfavourably.

## e rc-millets
Q: In which year, according to the passage, was the International Year of Millets observed?
O: 2023 | 1966 | 2016 | 2020
H: Look in the third paragraph. | The United Nations declared it. | After a proposal by India.
S: "The United Nations declared 2023 the International Year of Millets after a proposal by India."
D: The 1960s are mentioned as the time millets were still everyday food, not this year. | No such year is in the passage. | No such year is in the passage.

## m rc-millets
Q: Which of the following is NOT given as a reason why millets disappeared from many kitchens?
O: New pests destroyed millet crops | High-yielding rice and wheat were backed by assured government purchase | Rice and wheat became cheap through ration shops | Many families saw millets as food for the poor
H: Read the first paragraph. | Three reasons are given there. | Which option is not one of them?
S: The first paragraph gives the Green Revolution's rice and wheat with assured purchase, cheap rice and wheat in ration shops, and the view that millets were "coarse food for the poor". Pests are never mentioned.
D: Assured purchase is mentioned as part of the Green Revolution. | Cheap rice and wheat in ration shops is mentioned. | The view of millets as food for the poor is mentioned.

## m rc-millets
Q: Why do farmers and scientists value millets, according to the passage?
O: Most millets grow on poor soils with little water | Millets sell at high prices | Millets need large amounts of fertiliser | Millets have assured government purchase
H: Read the end of the second paragraph. | "A different quality". | It is about soil and water.
S: "Most millets grow on poor soils with little water, which makes them useful as rainfall becomes less predictable."
D: High prices are not mentioned; health stores are mentioned only as a risk. | Fertiliser is linked to rice and wheat. | Assured purchase is linked to rice and wheat.

## h rc-millets
Q: What does the writer suggest about the future of the millet revival?
O: It depends on solving practical problems such as processing, buyers and cooking know-how | It is certain to succeed because of the United Nations' support | It has already failed in most states | It depends only on sales in health stores
H: Read the last paragraph. | "Unless these practical problems are solved". | The writer lists three problems.
S: The last paragraph lists the obstacles and says that unless they are solved, the revival may remain a trend in expensive health stores.
D: The UN year is mentioned, but the writer says obstacles remain. | Nothing says it has failed; some states have added millets to meals. | Health stores are the outcome the writer fears, not the path to success.

## e rc-mangroves
Q: What are pneumatophores, as described in the passage?
O: Roots that stick out of the mud and take in air | Leaves that get rid of salt | Channels cut through the mud flats | A kind of fish found in the delta
H: Read the second paragraph. | "Pencil-like roots, called...". | They breathe.
S: Some species "send up pencil-like roots, called pneumatophores, that stick out of the mud and take in air".
D: Salt is removed through leaves in other species; that is a different adaptation. | Channels are part of the mud flats, not roots. | Fish are mentioned only as a livelihood.

## e rc-mangroves
Q: How often does the tide flood large parts of the Sundarbans?
O: Twice a day | Once a month | Only during cyclones | Once a year
H: Read the first paragraph. | Tides are regular. | Look for a number of times.
S: "Twice a day the tide floods large parts of it with salty water and then withdraws."
D: Not in the passage. | Cyclones bring storm surges, which are different from the daily tide. | Not in the passage.

## m rc-mangroves
Q: Why do some mangrove species need pneumatophores?
O: The waterlogged soil holds very little oxygen | The soil is too salty for leaves to grow | The roots help the trees catch fish | The roots stop tigers from climbing
H: Read the sentence about pneumatophores again. | Find the word "since". | It is about air in the soil.
S: The roots take in air "since the waterlogged soil itself holds very little oxygen".
D: Salt is handled through leaves by other species; it is not the reason for these roots. | Fishing is a human activity in the passage. | Tigers are not linked to roots.

## m rc-mangroves
Q: What did studies after major cyclones find, according to the passage?
O: Villages behind wide belts of mangroves generally suffered less damage | Mangroves made storm damage worse | Villages near shrimp farms were the safest | All villages suffered the same damage
H: Read the end of the third paragraph. | Compare two kinds of villages. | Those with forest and those without.
S: Villages behind wide belts of mangroves "generally suffered less damage than those where the forest had been cleared".
D: The opposite of the finding. | Shrimp farms are where the forest had been cleared, and those villages suffered more. | The studies found a difference.

## h rc-mangroves
Q: The conservation groups' case for replanting mangroves rests mainly on which comparison?
O: The cost of protecting the forest against the cost of rebuilding homes after storms | The number of tigers against the number of fishermen | Honey collection against rice farming | The forest in India against the forest in Bangladesh
H: Read the last sentence. | "Arguing that..." | Two costs are compared.
S: They argue "that protecting the forest costs less than rebuilding homes after every storm".
D: Tigers and fishing are listed as things the forest supports, not compared. | Honey and rice are not compared. | The two countries are only mentioned as locations.

## e rc-chess
Q: In which year did India get its first grandmaster, according to the passage?
O: 1988 | 1978 | 1998 | 2008
H: Read the first sentence. | It names Viswanathan Anand. | The year is given there.
S: "When Viswanathan Anand became India's first grandmaster in 1988..."
D: Not in the passage. | Not in the passage. | Not in the passage.

## e rc-chess
Q: How does the passage describe a chess engine?
O: A computer program far stronger than any human | An online platform for tournaments | A coaching academy in Chennai | A clock used in timed games
H: Read the second paragraph. | "Chess engines, ..." | It is software.
S: "Chess engines, computer programs far stronger than any human, allow a student ... to check every game."
D: Online platforms are mentioned separately. | No academy is described. | Clocks are not mentioned.

## m rc-chess
Q: According to the passage, how have online platforms helped young Indian players?
O: They can play strong opponents at any hour without paying for travel | They receive free coaching from world champions | They no longer need to study on their own | They can enter tournaments without any rating
H: Read the second paragraph. | Find "Online platforms". | Strong opponents, any hour, travel.
S: "Online platforms let players face strong opponents at any hour without the cost of travel."
D: Free coaching from champions is not mentioned. | Coaches insist students still work on their own. | Ratings are not mentioned.

## m rc-chess
Q: What risk do coaches see in students leaning too much on chess engines?
O: They may memorise computer moves without understanding the plans behind them | Their eyesight may suffer from long screen time | They may lose interest in chess | They may be caught cheating in tournaments
H: Read the third paragraph. | "Coaches also warn of a cost." | Memory without understanding.
S: Students "may memorise long sequences of computer moves without understanding the plans behind them, and they can be lost once an opponent leaves familiar ground".
D: Eyesight is not mentioned. | Losing interest is not mentioned. | Cheating is not mentioned.

## h rc-chess
Q: When trainers say the strongest players use the engine "as a sparring partner, not as a substitute for thinking", they mean that players should
O: do their own thinking first and use the engine to practise and check | stop using engines altogether | let the engine choose their moves in tournaments | play only against human opponents
H: A sparring partner helps you practise. | Look at what trainers ask students to do before using a computer. | Think first, then check.
S: Trainers make students solve positions on a board and explain their choices "before checking with a computer". The engine helps practice; it does not replace the player's own thinking.
D: The trainers still let students check with a computer. | That would be using it as a substitute, the opposite. | The passage praises online play and engines when used well.

## e rc-ikat
Q: In ikat weaving, at what stage are the threads dyed?
O: Before they are woven | After the cloth is woven | While the sari is being washed | After the sari is sold
H: Read the first sentence. | "Tied and dyed in patterns before..." | Before weaving.
S: The threads "are tied and dyed in patterns before they are woven".
D: Printing patterns on finished cloth is what power looms imitate. | Washing is not mentioned. | Not in the passage.

## e rc-ikat
Q: According to the passage, how can a handwoven ikat sari be told apart from a printed imitation?
O: The pattern is equally clear on both sides and its edges are slightly feathered | It always has brighter colours | It is lighter in weight | It carries a printed label
H: Read the second paragraph. | "The difference shows on close inspection". | Look at both sides and the edges.
S: "In true ikat the pattern is equally clear on both sides of the cloth, and its edges are slightly feathered."
D: Colour is not mentioned. | Weight is not mentioned. | Labels are not mentioned.

## m rc-ikat
Q: What does the Geographical Indication tag mean for Pochampally ikat?
O: Only cloth made in that region may legally use the name | The government buys all the saris made there | The saris must be sold online | Power looms there get a subsidy
H: Read the end of the first paragraph. | "Which means that..." | It is about the name.
S: The tag "means that only cloth made there may legally use the name".
D: Government buying is not mentioned. | Online selling is something cooperatives try, not what the tag means. | Subsidies are not mentioned.

## m rc-ikat
Q: How have cooperatives and designers tried to keep young people in weaving?
O: By selling directly to city buyers online so that more money reaches the weaver | By paying regular monthly wages | By moving the looms into nearby towns | By switching to power looms
H: Read the third paragraph. | "Tried to reverse this by..." | Cutting out middlemen.
S: They sell "directly to city buyers online, cutting out middlemen so that more of the price reaches the weaver".
D: Regular wages are what town jobs offer, not cooperatives. | Moving looms is not mentioned. | Power looms are the competition.

## h rc-ikat
Q: What does the phrase "the time that cannot be seen in a photograph" refer to?
O: The days of skilled work that go into each handwoven sari | The time of day when the photo was taken | The delivery time for an online order | The age of the sari
H: Think about what a photo of a sari cannot show. | Printed and handwoven saris can look alike. | How long one takes to make.
S: A handwoven sari takes more than a week, but online a printed sari can look much the same. The phrase refers to that hidden labour, which buyers must be willing to pay for.
D: Reading "time" literally. | Delivery is not discussed. | The age of saris is not discussed.

## e rc-stubble
Q: According to the passage, why do farmers burn the stubble in their fields?
O: It clears the field quickly and cheaply before the wheat must be sown | It kills pests in the soil | The government pays them to do it | It makes the soil richer
H: Read the second paragraph. | "The practice is driven by time." | A match costs almost nothing.
S: Wheat must be sown by mid-November, and "a match costs almost nothing and clears a field in hours".
D: The passage says burning kills useful soil organisms; pests are not mentioned. | Governments offer subsidies for machines, not for burning. | Burning destroys organic matter that would enrich the soil.

## e rc-stubble
Q: What does the Happy Seeder do?
O: It sows wheat directly through the stubble | It burns stubble more cleanly | It harvests rice | It carries straw to power plants
H: Read the third paragraph. | "Can sow wheat directly..." | It leaves the straw as mulch.
S: "Machines such as the Happy Seeder can sow wheat directly through the stubble."
D: It is offered as an alternative to burning. | Harvesting is done by combine harvesters. | Selling straw to power plants is a separate option.

## m rc-stubble
Q: Which harm to the soil from burning does the passage mention?
O: It kills useful soil organisms and burns away organic matter | It makes the soil salty | It causes floods | It lowers the groundwater
H: Read the start of the third paragraph. | "Burning does damage beyond the city air." | Living things and organic matter.
S: Burning "kills useful soil organisms and burns away organic matter that would otherwise enrich the field".
D: Salt is not mentioned. | Floods are not mentioned. | Groundwater is not mentioned.

## m rc-stubble
Q: Why have many small farmers not switched to the alternative machines, according to the passage?
O: The machines are still too expensive or not available for hire when needed | They do not know such machines exist | The machines damage the wheat crop | The machines are banned in Punjab
H: Read the end of the third paragraph. | "Many small farmers say...". | Two problems.
S: Small farmers say the machines "are still too expensive to buy or are not available for hire when needed".
D: Not knowing about them is not mentioned. | The passage says the mulch keeps the soil moist, not that crops are harmed. | No ban is mentioned.

## h rc-stubble
Q: Which statement would the experts in the last paragraph agree with?
O: Ending stubble burning alone will not solve north India's winter pollution | Stubble burning is the only cause of winter pollution | Cold winter air clears pollutants away | Vehicles do not add to winter pollution
H: Read the last paragraph. | Several sources are listed. | "Action on every source".
S: The experts say stubble smoke "is only one source", list others, and say solving it needs "action on every source rather than blame on any single one".
D: They say it is only one source. | They say cold, still air traps pollutants. | Vehicle exhaust is one of the sources they list.

## e rc-shg
Q: How often do members of a self-help group meet, according to the passage?
O: Every week or every month | Every day | Once a year | Only when someone needs a loan
H: Read the second paragraph. | "Ten to twenty women ... meet..." | Two choices are given.
S: The women "meet every week or month".
D: Not in the passage. | Not in the passage. | They meet regularly, not only for loans.

## e rc-shg
Q: Why did banks rarely lend small sums to village women, according to the passage?
O: The paperwork cost more than the loan earned, and the women had no property to offer as security | Women were not allowed to open accounts | Interest rates were fixed by law | The women lived too far from any bank
H: Read the end of the first paragraph. | "Because...". | Two reasons are given.
S: Banks rarely lent "because the paperwork cost more than the loan earned and the borrower usually had no property to offer as security".
D: Not in the passage. | Not in the passage. | Distance is not mentioned.

## m rc-shg
Q: What does a bank use in place of property when it lends a larger amount to a self-help group?
O: The group's record of saving and lending | The members' gold jewellery | A guarantee from the village head | The members' land documents
H: Read the second paragraph. | "Using ... in place of property". | Something the group has built up over months.
S: A bank can lend "using the group's record in place of property", after the group has saved and lent regularly.
D: Jewellery is not mentioned. | The village head is not mentioned. | Land is property; the point is that the record replaces it.

## m rc-shg
Q: According to the passage, why are repayment rates in self-help groups often high?
O: Members know one another and their own savings are at stake, so they press each other to repay | Banks take members to court | The interest charged is zero | Members are paid to repay on time
H: Read the end of the second paragraph. | "Because members...". | Trust and their own money.
S: "Because members know one another and their own savings are at stake, they press each other to repay."
D: Courts are not mentioned. | Members repay "with modest interest", not zero. | Not in the passage.

## h rc-shg
Q: Based on what the trainers say, which group would they expect to be the strongest?
O: A group that saved together for two years before taking its first loan | A group formed last month to get a large loan | A group that took the largest possible loan at once | A group that exists mainly on paper
H: Read the last sentence. | "The strongest are those that..." | Saving before borrowing.
S: Trainers say the strongest groups "are those that saved together for a long time before they borrowed".
D: Groups formed only to get a loan are named as a problem. | Taking loans too large for members' businesses is named as a problem. | Paper groups are named as a problem.

## e rc-nalanda
Q: Who, according to the passage, left one of the most detailed accounts of Nalanda?
O: The Chinese scholar Xuanzang | A king who gave villages to Nalanda | One of Nalanda's gatekeepers | The founders of the new university
H: Read the second paragraph. | He studied there in the seventh century. | A visitor from China.
S: "The Chinese scholar Xuanzang, who studied there in the seventh century, left one of the most detailed accounts."
D: Kings gave grants; no king's account is mentioned. | Gatekeepers appear in Xuanzang's account, not as writers. | The new university began in 2014.

## e rc-nalanda
Q: How was Nalanda paid for, according to the passage?
O: Kings gave it the revenue of surrounding villages | Students paid fees for food and lodging | It earned money from trade | Foreign governments sent money
H: Read the third paragraph. | "Supported by grants from kings". | Villages.
S: "Nalanda was supported by grants from kings, who gave it the revenue of surrounding villages."
D: The passage says students did not pay for food or lodging. | Trade is not mentioned. | Foreign support is mentioned only for the new university.

## m rc-nalanda
Q: What can be inferred about admission to ancient Nalanda?
O: It was selective, and many applicants did not get in | Anyone who reached the gate was admitted | Only students from Bihar could join | Students were chosen by the kings
H: Read Xuanzang's account. | "Entry was difficult". | What happened to many applicants?
S: Gatekeepers questioned applicants "and many were turned away", so admission was selective.
D: The passage says many were turned away. | It attracted students from across Asia. | Kings funded it; gatekeepers questioned applicants.

## m rc-nalanda
Q: How do historians view the story that Nalanda's library burned for months?
O: They treat it with caution | They accept it as proven | They say Xuanzang invented it | They say it is recorded in the royal grants
H: Read the fourth paragraph. | "A popular story says...". | "Though historians...".
S: "A popular story says the library burned for months, though historians treat such stories with caution."
D: Caution is the opposite of accepting it as proven. | Xuanzang wrote in the seventh century, long before the fire. | The grants are about funding, not the fire.

## h rc-nalanda
Q: How does the passage describe the relationship between the new Nalanda University and the ancient one?
O: The new university revives the old ideal but does not try to recreate the ancient institution | The new university is an exact rebuilding of the old campus | The new university has no link with the old one | The new university is a museum of the old one
H: Read the last sentence. | "Rather than a recreation". | It revives an ideal.
S: Its founders described it "as a revival of the old ideal ... rather than a recreation of the ancient institution".
D: The passage says it is not a recreation. | It is built near the old site and revives its ideal. | It is a university that teaches, not a museum.

## e rc-elnino
Q: What is El Nino, as described in the passage?
O: A periodic warming of the surface waters of the central and eastern Pacific Ocean | A cyclone that forms in the Bay of Bengal | A cold wind from the Himalayas | A warm patch in the western Indian Ocean
H: Read the first paragraph. | "One of the most important is El Nino, a...". | It is in the Pacific.
S: El Nino is "a periodic warming of the surface waters of the central and eastern Pacific Ocean".
D: Not in the passage. | Not in the passage. | That describes part of the Indian Ocean Dipole, not El Nino.

## e rc-elnino
Q: How often does El Nino occur, according to the passage?
O: Every two to seven years | Every year | Once a century | Every nine months
H: Read the end of the first paragraph. | Two numbers are given for how often. | Another number is for how long it lasts.
S: "It occurs every two to seven years and usually lasts nine months to a year."
D: Not in the passage. | "Of the century" is used only for the strength of the 1997 event. | Nine months is how long it lasts, not how often it comes.

## m rc-elnino
Q: According to the passage, how does El Nino weaken the Indian monsoon?
O: Air sinks over the Indian region, which suppresses rain clouds | It blocks moisture from the Himalayas | It cools the Bay of Bengal | It moves the monsoon to the Pacific
H: Read the second paragraph. | Rising and sinking air. | Where does the air sink?
S: Air tends "to rise over the warm Pacific waters and sink over the Indian region, which suppresses the formation of rain clouds".
D: Not in the passage. | Not in the passage. | The passage says air rises over the Pacific; it does not say the monsoon moves there.

## m rc-elnino
Q: What explains India's normal rainfall in 1997 despite a strong El Nino, according to scientists in the passage?
O: A positive Indian Ocean Dipole partly offset El Nino's effect | El Nino ended early that year | The Meteorological Department changed its forecast | Cyclones brought extra rain
H: Read the third paragraph. | Scientists pointed to a pattern in the Indian Ocean. | It can bring extra rain to India.
S: Scientists "pointed to ... the Indian Ocean Dipole"; "a positive dipole can bring extra rain to India and partly offset the effect of El Nino".
D: Not in the passage. | A forecast cannot change the rainfall. | Cyclones are not mentioned.

## h rc-elnino
Q: A farmer hears an El Nino warning in April. Based on the passage, what would the writer advise?
O: Prepare for the chance of weak rain, without treating a drought as certain | Sell the farm before the monsoon fails | Ignore the warning, since El Nino has no link with rainfall | Assume a drought is certain and sow nothing
H: Read the last sentence. | "A reason for preparation, not panic". | The link is strong but not certain.
S: The writer says the link is "strong but not certain" and advises treating a warning "as a reason for preparation, not panic".
D: That is panic, which the writer advises against. | The passage says the link is strong. | That treats a likely outcome as certain, which 1997 shows it is not.

## e rc-dabba
Q: Roughly how many lunch boxes do Mumbai's dabbawalas handle each day?
O: About two lakh | About five thousand | About one crore | About two thousand
H: Read the first paragraph. | Two numbers are given. | One is people, one is boxes.
S: The system "handles roughly two lakh lunch boxes a day".
D: Five thousand is the number of dabbawalas, not boxes. | Not in the passage. | Not in the passage.

## e rc-dabba
Q: How is each lunch box identified, according to the passage?
O: By a short code of letters, numbers and colours painted on its lid | By a barcode scanned at each station | By the owner's name written on the side | By computer tracking
H: Read the third paragraph. | "The boxes are not tracked by computer." | Something on the lid.
S: "Each carries a short code painted on its lid, using letters, numbers and colours."
D: Barcodes are not mentioned. | Names are not mentioned. | The passage says the boxes are not tracked by computer.

## m rc-dabba
Q: Why must every link in the dabbawala chain be on time?
O: The boxes travel by suburban train, and trains wait for no one | Customers pay only for on-time delivery | Offices close at lunch time | Late dabbawalas lose their share of earnings
H: Read the last paragraph. | "Trains wait for no one". | The boxes go by train.
S: "Trains wait for no one, so every link in the chain must be on time." The boxes travel by suburban train between stations.
D: Payment terms are not mentioned. | Office hours are not mentioned. | Earnings are shared; no penalty is mentioned.

## m rc-dabba
Q: What happens when a dabbawala falls ill, according to the passage?
O: Others on his route cover his deliveries | The boxes on his route are not delivered that day | A computer reroutes his boxes | His customers collect their own lunches
H: Read the last paragraph. | The dabbawalas are organised as a trust. | Teamwork.
S: "When one of them falls ill, others on the route cover his deliveries."
D: The passage says others cover for him. | Computers are not used. | Not in the passage.

## h rc-dabba
Q: Which statement matches what the passage says about the dabbawalas' error rate?
O: Errors are said to be very rare, but exact figures are hard to confirm | Errors happen every day on most routes | The error rate has been measured exactly by computer | The passage gives no view on errors at all
H: Read the last sentence. | "Errors are said to be..." | "Though exact figures...".
S: "Errors are said to be very rare, though exact figures are hard to verify."
D: The passage says errors are very rare. | The boxes are not tracked by computer, and figures are hard to verify. | The last sentence does give a view.

## e rc-ev
Q: According to the passage, why do delivery riders find electric scooters appealing?
O: They cost much less to run and to service | They are faster than petrol scooters | They never need charging | They come with free batteries
H: Read the first paragraph. | "The appeal is mostly financial". | Electricity and fewer moving parts.
S: Electricity per kilometre costs a fraction of petrol, and the motor has far fewer moving parts to service.
D: Speed is not mentioned. | Charging takes several hours. | The battery is the most expensive part.

## e rc-ev
Q: How long does a battery swap take, according to the passage?
O: Under two minutes | Several hours | Half a day | About an hour
H: Read the third paragraph. | Swapping is faster than charging. | A very short time.
S: A rider "slots in a charged one in under two minutes".
D: Several hours is how long home charging takes. | Not in the passage. | Not in the passage; swapping is described as much quicker.

## m rc-ev
Q: Why does a scooter used with battery swapping cost less to buy?
O: The rider does not own the battery, its most expensive part | The government gives these scooters free | It has no motor | Its battery is cheaper than a phone battery
H: Read the third paragraph. | "Since riders do not own the battery". | Which part costs the most?
S: "Since riders do not own the battery, the scooter itself costs less to buy." The second paragraph says the battery is the most expensive part.
D: Free scooters are not mentioned. | Electric scooters have an electric motor. | Not in the passage.

## m rc-ev
Q: Which of these does the passage NOT name as a reason a battery's range falls?
O: Riding in heavy rain | The battery's age | Heavy loads | Hot weather
H: Read the second paragraph. | "Its range falls with...". | Three things are listed.
S: Range "falls with age, heavy loads and hot weather". Rain is not mentioned.
D: Age is named. | Heavy loads are named. | Hot weather is named.

## h rc-ev
Q: According to the passage, battery swapping works well only when
O: many scooters share one battery design and stations are close together | each company builds its own network | riders charge at home every night | scooters carry two batteries
H: Read the end of the third paragraph. | "Works well, however, only when...". | Two conditions.
S: "Swapping works well, however, only when many scooters use the same battery design and when stations are close together."
D: Separate networks for each company are presented as the problem. | Home charging is the slow method swapping replaces. | Not in the passage.

## e rc-dairy
Q: Before the cooperative was formed, who set the price of milk in Kheda?
O: Private traders | The farmers themselves | The government | The cooperative plant
H: Read the first sentence. | Farmers sold to someone. | They "set the prices".
S: Farmers "sold their milk to private traders, who set the prices and often paid late".
D: The farmers had to accept whatever was offered. | The government is not mentioned for that period. | The plant came after the cooperative was formed.

## e rc-dairy
Q: On what basis was each farmer paid by the village society?
O: The quantity of milk and its fat content | The number of animals he owned | The distance he walked to the society | His seniority in the society
H: Read the second paragraph. | The milk was tested. | Two measures.
S: "Each farmer was paid according to the quantity and the fat content."
D: Animal numbers are mentioned only to show farms were small. | Not in the passage. | Not in the passage.

## m rc-dairy
Q: Why did farmers have to accept whatever price the traders offered?
O: Milk spoils within hours, and they had no way to keep it cool | They owed money to the traders | It was against the law to sell elsewhere | The traders were their relatives
H: Read the second sentence. | "Since milk...". | What happens to milk quickly?
S: "Since milk spoils within hours, a farmer with no way to keep it cool had to accept whatever price was offered."
D: Debts are not mentioned. | Not in the passage. | Not in the passage.

## m rc-dairy
Q: What was Operation Flood, according to the passage?
O: A national programme from 1970 that spread the cooperative model across India | A scheme to stop floods in Kheda | A private company that bought milk | A plan to export milk
H: Read the third paragraph. | It began in 1970. | It spread the model.
S: "From 1970, across much of India under a national programme known as Operation Flood."
D: Taking "flood" literally. | It spread cooperatives, the alternative to private traders. | Exports are not mentioned.

## h rc-dairy
Q: Which of the following is a criticism of the cooperatives mentioned in the passage?
O: Some have become slow and political, with elections dominated by local leaders | They pay farmers too much for their milk | The model cannot work outside dairy | Small farmers produce too little milk to matter
H: Read the last paragraph. | "Critics point out that...". | Slow and political.
S: "Critics point out that some cooperatives have become slow and political, with elections dominated by local leaders."
D: Not in the passage. | The passage says the idea is influential in vegetables and handicrafts. | The passage says much of India's milk comes from small farmers.

## e rc-sleep
Q: What does melatonin do, according to the passage?
O: It makes us feel sleepy | It keeps the mind alert | It protects the eyes from blue light | It improves memory
H: Read the second paragraph. | "Melatonin, a hormone that...". | It helps sleep.
S: Melatonin is "a hormone that makes us feel sleepy".
D: Alertness comes from exciting content, not melatonin. | Not in the passage. | Memory is discussed with lost sleep, not melatonin.

## e rc-sleep
Q: Which of these is part of the sleep researchers' advice in the passage?
O: Keep the phone out of arm's reach at night | Turn on night mode and keep using the phone | Sleep late on weekends to catch up | Study until midnight before exams
H: Read the last paragraph. | Three pieces of advice are listed. | One is about where the phone is.
S: The advice: stop screens an hour before bed, "keep the phone out of arm's reach at night", and keep the same sleep times every day.
D: Night mode only reduces the effect somewhat. | They advise the same times every day, including weekends. | Not in the passage.

## m rc-sleep
Q: What does the passage say about night modes that shift screens to warmer colours?
O: They reduce the effect of screen light somewhat but do not remove it | They remove the effect completely | They make people more alert | They have no effect at all
H: Read the end of the second paragraph. | "Reduce this effect somewhat...". | "...but do not remove it."
S: Night modes "reduce this effect somewhat but do not remove it".
D: The passage says they do not remove it. | Not in the passage. | The passage says they reduce it somewhat.

## m rc-sleep
Q: What are the two separate ways, according to the passage, in which screen use before bed affects sleep?
O: The light the screen gives off and the exciting content on it | The noise and the heat of the phone | The cost of data and the time spent | Poor posture and eye strain
H: The passage says "two separate ways". | "The first is..." and "The second is...". | Light and content.
S: "The first is light ... The second is content."
D: Not in the passage. | Not in the passage. | Not in the passage.

## h rc-sleep
Q: What can be inferred about a student who sleeps five hours a night in exam week and feels fine each morning?
O: Feeling fine does not mean the student's memory and reactions are unaffected | The student is getting enough sleep | The student will remember more of what was studied | The student will fall asleep faster each night
H: Read the fourth paragraph. | "May feel fine..., yet tests show...". | Feeling and test results differ.
S: Such a student "may feel fine in the morning, yet tests show slower reaction times and weaker memory".
D: The tests show the opposite. | The passage says memory gets weaker. | Not in the passage.

## e rc-drs
Q: Before the review system, what happened when a replay showed that an umpire's decision was wrong?
O: The decision still stood | The decision was reversed | The ball was bowled again | The umpire was fined
H: Read the first paragraph. | "The on-field umpire's decision was final." | The batter still walked off.
S: The umpire's decision was final, and a batter walked off "even if television replays later showed that the ball would have missed the stumps".
D: Reversals came only with the review system. | Not in the passage. | Not in the passage.

## e rc-drs
Q: Who checks a decision when a captain asks for a review?
O: The third umpire | The other team's captain | The match referee | The on-field umpire
H: Read the second paragraph. | "Checked by the..." | Not the umpire on the field.
S: A captain "can ask for it to be checked by the third umpire".
D: Captains ask for reviews; they do not check them. | The match referee is not mentioned. | The on-field umpire made the decision being reviewed.

## m rc-drs
Q: Under the "umpire's call" rule, what happens when ball-tracking shows the ball only just clipping the stumps?
O: The original on-field decision stands | The batter is always given out | The batter is always given not out | The ball is bowled again
H: Read the third paragraph. | "If ball-tracking shows the ball only just clipping..." | The first decision.
S: "The original on-field decision stands."
D: It depends on the original decision, not always out. | It depends on the original decision, not always not out. | Not in the passage.

## m rc-drs
Q: Why does the "umpire's call" rule exist, according to the passage?
O: Ball-tracking is a prediction with a small margin of error | It saves time in the match | It punishes captains who review too often | Sound sensors often fail
H: Read the third paragraph. | "The rule recognises that...". | Ball-tracking predicts.
S: "The rule recognises that ball-tracking is a prediction with a small margin of error, and it keeps the on-field umpire's judgement important."
D: Not in the passage. | Losing a review is a separate rule. | Sensor failures are not mentioned.

## h rc-drs
Q: Why do supporters of the review system consider it a success despite the criticism?
O: Its aim was to remove clear mistakes, not to replace umpires, and it largely does that | It never gets a decision wrong | It has made on-field umpires unnecessary | Viewers find umpire's call easy to follow
H: Read the last sentence. | "Judged by that aim". | What was the aim?
S: Supporters say "the system was meant to remove clear mistakes, not to replace umpires, and that, judged by that aim, it has largely succeeded".
D: The passage says ball-tracking has a margin of error. | Supporters say it was not meant to replace umpires. | Critics say umpire's call confuses viewers.
"""

QUESTIONS = build(SOURCE)
