# ruff: noqa: E501  (one problem's texts per line, easier to read and translate)
"""Code playground STEP C: practice problems with visible samples and HIDDEN tests (and the daily challenges, which
pick from these by role: challenges.py).

The hidden tests never leave the server: the public views send the statement, the starter code and the visible
samples, plus only the NUMBER of hidden tests. Checking runs on the T14 sandbox (checks.py), never in the browser.

`roles` are role slugs from the role registry (app/hire/vetting/roles.py, the 50 skill-check roles); "any" fits every
role. `ref` is a reference solution in Python: tests/test_playground_learn.py runs it against every sample and hidden
test, so a wrong expected output can't ship.

Texts: en, te, hi (te / hi are AI drafts that need native review, like the rest of the playground).
"""

from typing import Any

LEVELS = ("easy", "medium")


def _p(pid: str, level: str, roles: tuple[str, ...], title: dict[str, str], text: dict[str, str],
       samples: list[tuple[str, str]], hidden: list[tuple[str, str]], ref: str) -> dict[str, Any]:  # fmt: skip
    return {
        "id": pid,
        "level": level,
        "roles": roles,
        "title": title,
        "text": text,
        "samples": [{"name": f"Sample {i + 1}", "stdin": a, "expected": b} for i, (a, b) in enumerate(samples)],
        "hidden": [{"stdin": a, "expected": b} for a, b in hidden],
        "ref": ref,
    }


PROBLEMS: list[dict[str, Any]] = [
    _p(
        "sum-two",
        "easy",
        ("any",),
        {"en": "Add two numbers", "te": "రెండు సంఖ్యలను కలపండి", "hi": "दो संख्याएँ जोड़ें"},
        {
            "en": "The input has two whole numbers on one line, with a space between them. Print their sum.",
            "te": "ఇన్‌పుట్‌లో ఒకే లైన్‌లో ఖాళీతో వేరు చేసిన రెండు పూర్ణ సంఖ్యలు ఉంటాయి. వాటి మొత్తాన్ని ప్రింట్ చేయండి.",
            "hi": "इनपुट में एक ही लाइन पर स्पेस से अलग दो पूर्ण संख्याएँ हैं। उनका जोड़ प्रिंट करें।",
        },
        [("2 3", "5"), ("10 -4", "6")],
        [("0 0", "0"), ("-7 -8", "-15"), ("1000000 2000000", "3000000"), ("99 1", "100")],
        "a, b = map(int, input().split())\nprint(a + b)",
    ),
    _p(
        "reverse-words",
        "easy",
        ("any", "web-basics", "fullstack-mern", "mobile-dev"),
        {"en": "Reverse the words", "te": "పదాల క్రమం తిప్పండి", "hi": "शब्दों का क्रम उलटें"},
        {
            "en": "The input is one line of words separated by spaces. Print the words in reverse order, with one space between them.",
            "te": "ఇన్‌పుట్ ఖాళీలతో వేరు చేసిన పదాల ఒక లైన్. పదాలను తిరగబడిన క్రమంలో, మధ్యలో ఒక ఖాళీతో ప్రింట్ చేయండి.",
            "hi": "इनपुट स्पेस से अलग शब्दों की एक लाइन है। शब्दों को उल्टे क्रम में, बीच में एक स्पेस के साथ प्रिंट करें।",
        },
        [("hello world", "world hello"), ("I love Hyderabad", "Hyderabad love I")],
        [
            ("one", "one"),
            ("a b c d e", "e d c b a"),
            ("  spaced   out  words ", "words out spaced"),
            ("Nm7 helps students get jobs", "jobs get students helps Nm7"),
        ],
        "print(' '.join(input().split()[::-1]))",
    ),
    _p(
        "count-vowels",
        "easy",
        ("any", "python", "web-basics"),
        {"en": "Count the vowels", "te": "అచ్చులను లెక్కించండి", "hi": "स्वर गिनें"},
        {
            "en": "The input is one line of text. Print how many vowels (a, e, i, o, u, small or capital) it has.",
            "te": "ఇన్‌పుట్ ఒక లైన్ టెక్స్ట్. అందులో ఎన్ని అచ్చులు (a, e, i, o, u, చిన్న లేదా పెద్ద అక్షరాలు) ఉన్నాయో ప్రింట్ చేయండి.",
            "hi": "इनपुट टेक्स्ट की एक लाइन है। इसमें कितने स्वर (a, e, i, o, u, छोटे या बड़े) हैं, प्रिंट करें।",
        },
        [("Hello World", "3"), ("sky", "0")],
        [("AEIOU aeiou", "10"), ("Programming in Python", "5"), ("", "0"), ("Bengaluru", "4")],
        "import sys\ns = sys.stdin.read()\nprint(sum(1 for c in s.lower() if c in 'aeiou'))",
    ),
    _p(
        "fizzbuzz",
        "easy",
        ("any", "java", "software-testing", "python"),
        {"en": "FizzBuzz", "te": "ఫిజ్‌బజ్", "hi": "फ़िज़बज़"},
        {
            "en": "The input is a number n. Print the numbers from 1 to n, one per line, but print Fizz for multiples of 3, Buzz for multiples of 5 and FizzBuzz for multiples of both.",
            "te": "ఇన్‌పుట్ ఒక సంఖ్య n. 1 నుండి n వరకు సంఖ్యలను ఒక్కో లైన్‌లో ప్రింట్ చేయండి, కానీ 3 గుణిజాలకు Fizz, 5 గుణిజాలకు Buzz, రెండింటి గుణిజాలకు FizzBuzz ప్రింట్ చేయండి.",
            "hi": "इनपुट एक संख्या n है। 1 से n तक की संख्याएँ हर लाइन में एक प्रिंट करें, पर 3 के गुणज के लिए Fizz, 5 के गुणज के लिए Buzz और दोनों के गुणज के लिए FizzBuzz प्रिंट करें।",
        },
        [("5", "1\n2\nFizz\n4\nBuzz"), ("1", "1")],
        [
            ("15", "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz"),
            ("3", "1\n2\nFizz"),
            ("0", ""),
            ("10", "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz"),
        ],
        "n = int(input())\nfor i in range(1, n + 1):\n    print('FizzBuzz' if i % 15 == 0 else 'Fizz' if i % 3 == 0 else 'Buzz' if i % 5 == 0 else i)",
    ),
    _p(
        "second-largest",
        "medium",
        ("python", "java", "data-science", "cloud-db"),
        {"en": "Second largest number", "te": "రెండవ అతిపెద్ద సంఖ్య", "hi": "दूसरी सबसे बड़ी संख्या"},
        {
            "en": "The input is one line of whole numbers separated by spaces. Print the second largest DIFFERENT number. If there is none, print -1.",
            "te": "ఇన్‌పుట్ ఖాళీలతో వేరు చేసిన పూర్ణ సంఖ్యల ఒక లైన్. రెండవ అతిపెద్ద వేరే సంఖ్యను ప్రింట్ చేయండి. అలాంటిది లేకపోతే -1 ప్రింట్ చేయండి.",
            "hi": "इनपुट स्पेस से अलग पूर्ण संख्याओं की एक लाइन है। दूसरी सबसे बड़ी अलग संख्या प्रिंट करें। अगर ऐसी कोई नहीं है, तो -1 प्रिंट करें।",
        },
        [("4 9 2 9 7", "7"), ("5 5 5", "-1")],
        [("1 2", "1"), ("10", "-1"), ("-3 -1 -2", "-2"), ("8 8 3 3 1", "3"), ("100 99 100 98", "99")],
        "xs = sorted(set(map(int, input().split())), reverse=True)\nprint(xs[1] if len(xs) > 1 else -1)",
    ),
    _p(
        "palindrome",
        "easy",
        ("software-testing", "cybersecurity", "any"),
        {"en": "Palindrome check", "te": "పాలిండ్రోమ్ తనిఖీ", "hi": "पैलिंड्रोम जाँच"},
        {
            "en": "The input is one line. Ignoring spaces, punctuation and small / capital letters, does it read the same backwards? Print YES or NO.",
            "te": "ఇన్‌పుట్ ఒక లైన్. ఖాళీలు, విరామ చిహ్నాలు, చిన్న / పెద్ద అక్షరాలను పట్టించుకోకుండా, అది వెనుక నుండి కూడా అలాగే చదువుతుందా? YES లేదా NO ప్రింట్ చేయండి.",
            "hi": "इनपुट एक लाइन है। स्पेस, विराम चिह्न और छोटे / बड़े अक्षरों को छोड़कर, क्या यह उल्टा पढ़ने पर भी वैसा ही है? YES या NO प्रिंट करें।",
        },
        [("Madam", "YES"), ("Nm7 rocks", "NO")],
        [
            ("A man, a plan, a canal: Panama", "YES"),
            ("racecar", "YES"),
            ("ab", "NO"),
            ("Was it a car or a cat I saw?", "YES"),
            ("12321", "YES"),
        ],
        "s = [c for c in input().lower() if c.isalnum()]\nprint('YES' if s == s[::-1] else 'NO')",
    ),
    _p(
        "word-frequency",
        "medium",
        ("data-science", "sql", "cloud-db", "business-analyst"),
        {"en": "Most common word", "te": "ఎక్కువగా వచ్చే పదం", "hi": "सबसे ज़्यादा आने वाला शब्द"},
        {
            "en": "The input is one line of small-letter words separated by spaces. Print the word that comes most often and how many times, like: word 3. If two words tie, print the one that comes first in alphabetical order.",
            "te": "ఇన్‌పుట్ ఖాళీలతో వేరు చేసిన చిన్న అక్షరాల పదాల ఒక లైన్. ఎక్కువసార్లు వచ్చే పదాన్ని, ఎన్నిసార్లో ఇలా ప్రింట్ చేయండి: word 3. రెండు పదాలు సమానంగా ఉంటే, అక్షర క్రమంలో ముందు వచ్చేదాన్ని ప్రింట్ చేయండి.",
            "hi": "इनपुट स्पेस से अलग छोटे अक्षरों वाले शब्दों की एक लाइन है। सबसे ज़्यादा आने वाला शब्द और कितनी बार, ऐसे प्रिंट करें: word 3. अगर दो शब्द बराबर हों, तो वर्णक्रम में पहले आने वाला प्रिंट करें।",
        },
        [("the cat and the hat", "the 2"), ("b a b a c", "a 2")],
        [
            ("one", "one 1"),
            ("x y z", "x 1"),
            ("job job offer job offer", "job 3"),
            ("data sql data sql python", "data 2"),
        ],
        "from collections import Counter\nc = Counter(input().split())\nw = min(c, key=lambda k: (-c[k], k))\nprint(w, c[w])",
    ),
    _p(
        "balanced-brackets",
        "medium",
        ("fullstack-mern", "web-basics", "mobile-dev", "devops-aws", "java"),
        {"en": "Balanced brackets", "te": "సమతుల్య బ్రాకెట్లు", "hi": "संतुलित ब्रैकेट"},
        {
            "en": "The input is one line made of the brackets ( ) [ ] { }. Print YES if every bracket is closed in the right order, else NO.",
            "te": "ఇన్‌పుట్ ( ) [ ] { } బ్రాకెట్లతో చేసిన ఒక లైన్. ప్రతి బ్రాకెట్ సరైన క్రమంలో మూసివేయబడితే YES, లేకపోతే NO ప్రింట్ చేయండి.",
            "hi": "इनपुट ( ) [ ] { } ब्रैकेट से बनी एक लाइन है। अगर हर ब्रैकेट सही क्रम में बंद है तो YES, नहीं तो NO प्रिंट करें।",
        },
        [("([]{})", "YES"), ("(]", "NO")],
        [("", "YES"), ("((()))", "YES"), ("({[)]}", "NO"), ("(((", "NO"), ("{[()()]}[]", "YES")],
        "import sys\ns = sys.stdin.read().strip()\npairs = {')': '(', ']': '[', '}': '{'}\nst = []\nok = True\nfor c in s:\n    if c in '([{':\n        st.append(c)\n    elif c in pairs:\n        if not st or st.pop() != pairs[c]:\n            ok = False\n            break\nprint('YES' if ok and not st else 'NO')",
    ),
    _p(
        "average-marks",
        "easy",
        ("data-science", "sql", "cloud-db", "python", "business-analyst"),
        {"en": "Average marks", "te": "సగటు మార్కులు", "hi": "औसत अंक"},
        {
            "en": "The first line is a number n, the second line has n marks separated by spaces. Print their average with exactly 2 digits after the point.",
            "te": "మొదటి లైన్ ఒక సంఖ్య n, రెండవ లైన్‌లో ఖాళీలతో వేరు చేసిన n మార్కులు ఉంటాయి. వాటి సగటును పాయింట్ తర్వాత సరిగ్గా 2 అంకెలతో ప్రింట్ చేయండి.",
            "hi": "पहली लाइन एक संख्या n है, दूसरी लाइन में स्पेस से अलग n अंक हैं। उनका औसत दशमलव के बाद ठीक 2 अंकों के साथ प्रिंट करें।",
        },
        [("3\n80 90 70", "80.00"), ("2\n75 80", "77.50")],
        [("1\n100", "100.00"), ("4\n35 40 45 50", "42.50"), ("3\n1 2 2", "1.67"), ("5\n0 0 0 0 1", "0.20")],
        "n = int(input())\nxs = list(map(int, input().split()))[:n]\nprint(f'{sum(xs) / n:.2f}')",
    ),
    _p(
        "valid-ipv4",
        "medium",
        ("devops-aws", "cybersecurity", "it-support"),
        {"en": "Valid IPv4 address", "te": "సరైన IPv4 చిరునామా", "hi": "सही IPv4 पता"},
        {
            "en": "The input is one line. Print YES if it is a valid IPv4 address (four numbers 0 to 255 separated by dots, no leading zeros like 01), else NO.",
            "te": "ఇన్‌పుట్ ఒక లైన్. అది సరైన IPv4 చిరునామా అయితే (చుక్కలతో వేరు చేసిన 0 నుండి 255 వరకు నాలుగు సంఖ్యలు, 01 లాంటి ముందు సున్నాలు లేకుండా) YES, లేకపోతే NO ప్రింట్ చేయండి.",
            "hi": "इनपुट एक लाइन है। अगर यह सही IPv4 पता है (डॉट से अलग 0 से 255 तक की चार संख्याएँ, 01 जैसे आगे के शून्य के बिना) तो YES, नहीं तो NO प्रिंट करें।",
        },
        [("192.168.1.1", "YES"), ("256.1.1.1", "NO")],
        [("0.0.0.0", "YES"), ("10.0.0", "NO"), ("01.2.3.4", "NO"), ("255.255.255.255", "YES"), ("1.2.3.a", "NO")],
        "p = input().strip().split('.')\nok = len(p) == 4 and all(x.isdigit() and str(int(x)) == x and int(x) <= 255 for x in p)\nprint('YES' if ok else 'NO')",
    ),
]
BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in PROBLEMS}

STARTERS = {
    "python": "# Read the input with input(), print the answer.\n# TODO: write your solution\nline = input()\nprint(line)\n",
    "javascript": "// Read the input with readLine() (one line each time), print with console.log().\n// TODO: write your solution\nconst line = readLine();\nconsole.log(line);\n",
}
LANGS = tuple(STARTERS)  # what the hidden checks run (T14 sandbox languages)


def text(p: dict[str, Any], field: str, lang: str) -> str:
    return p[field].get(lang) or p[field]["en"]


def public(p: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    """What the browser gets: no hidden test, only how many there are."""
    return {
        "id": p["id"],
        "level": p["level"],
        "roles": list(p["roles"]),
        "title": text(p, "title", lang),
        "text": text(p, "text", lang),
        "samples": p["samples"],
        "hiddenCount": len(p["hidden"]),
        "starters": STARTERS,
    }


def for_role(slug: str | None) -> list[dict[str, Any]]:
    """The problems that fit a role (its own first, then the ones for any role)."""
    own = [p for p in PROBLEMS if slug and slug in p["roles"]]
    rest = [p for p in PROBLEMS if "any" in p["roles"] and p not in own]
    return own + rest
