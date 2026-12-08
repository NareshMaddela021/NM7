# ruff: noqa: E501  (problem text and reference solutions)
"""The first Beginner Contest's 4 problems: new and original (not from the public Programming basics bank in
frontend/src/content/basics/, which tests/test_contest_beginner.py checks), kept on the server only and stored hidden
in contest_problems by beginner.ensure_seed. No API returns them before the contest starts (rules.problem_view).

Easy 2, Easy 2, Medium 3, Medium 3 points: lower than the Weekly Coding Contest (3, 4, 5, 7) and no Hard problem.
Every reference solution (Python, JavaScript, Java, C++) is run against every sample and hidden test by
tests/test_contest_beginner.py (the languages whose compiler is installed; Python always), and again by the sandbox
publish gate (sources validate) when an admin re-checks it.
"""

SEED = "beginner-1"  # marks the seeded contest, so it is made once

PROBLEMS = [
    {
        "title": "Late library book",
        "level": "easy",
        "points": 2,
        "statement": "The college library charges a late fee for a book returned after its due date: 2 rupees for each of the first 7 late days, and 5 rupees for each late day after that.\n\nRead how many days late the book is and print the fee.",
        "input_format": "One line with a whole number D, the days late (0 to 100).",
        "output_format": "One line: `Fee: ` and the fee in rupees.",
        "constraints": "0 <= D <= 100",
        "samples": [
            {"stdin": "3\n", "expected": "Fee: 6\n", "note": "3 days at 2 rupees."},
            {"stdin": "10\n", "expected": "Fee: 29\n", "note": "7 days at 2 rupees, then 3 days at 5 rupees: 14 + 15."},
        ],
        "hidden": [
            {"stdin": "0\n", "expected": "Fee: 0\n"},
            {"stdin": "7\n", "expected": "Fee: 14\n"},
            {"stdin": "8\n", "expected": "Fee: 19\n"},
            {"stdin": "1\n", "expected": "Fee: 2\n"},
            {"stdin": "100\n", "expected": "Fee: 479\n"},
        ],
        "reference": {
            "python": 'd = int(input())\nif d <= 7:\n    fee = d * 2\nelse:\n    fee = 7 * 2 + (d - 7) * 5\nprint("Fee:", fee)\n',
            "javascript": "const d = parseInt(require('fs').readFileSync(0, 'utf8').trim(), 10);\nconst fee = d <= 7 ? d * 2 : 14 + (d - 7) * 5;\nconsole.log('Fee: ' + fee);\n",
            "java": 'import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner in = new Scanner(System.in);\n        int d = in.nextInt();\n        int fee = d <= 7 ? d * 2 : 14 + (d - 7) * 5;\n        System.out.println("Fee: " + fee);\n    }\n}\n',
            "cpp": '#include <iostream>\nusing namespace std;\n\nint main() {\n    int d;\n    cin >> d;\n    int fee = d <= 7 ? d * 2 : 14 + (d - 7) * 5;\n    cout << "Fee: " << fee << endl;\n    return 0;\n}\n',
        },
        "explanation": "Split the days into two parts. Up to 7 days, the fee is days times 2. After that, the first 7 days always cost 14 and every extra day costs 5, so the fee is 14 + (D - 7) * 5. Check the edges: 7 days is 14 and 8 days is 19.",
        "mistake": "Charging 5 rupees for every day once the book is more than 7 days late, instead of only for the days after the 7th.",
    },
    {
        "title": "Cheer line",
        "level": "easy",
        "points": 2,
        "statement": "At the sports day, a team shouts its cheer word several times with a dash between each one.\n\nRead the word and the number of times. Print the cheer line, then on the next line print how many characters the cheer line has (dashes included).",
        "input_format": "Line 1: the word (letters only, 1 to 10 of them). Line 2: a whole number N (1 to 20).",
        "output_format": "Line 1: the word N times joined by `-`. Line 2: the length of line 1.",
        "constraints": "1 <= N <= 20",
        "samples": [
            {
                "stdin": "go\n3\n",
                "expected": "go-go-go\n8\n",
                "note": "3 words of 2 letters and 2 dashes: 8 characters.",
            },
        ],
        "hidden": [
            {"stdin": "Win\n1\n", "expected": "Win\n3\n"},
            {"stdin": "hey\n2\n", "expected": "hey-hey\n7\n"},
            {"stdin": "a\n5\n", "expected": "a-a-a-a-a\n9\n"},
            {"stdin": "Tigers\n4\n", "expected": "Tigers-Tigers-Tigers-Tigers\n27\n"},
            {"stdin": "ok\n20\n", "expected": "ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok-ok\n59\n"},
        ],
        "reference": {
            "python": 'word = input().strip()\nn = int(input())\nline = "-".join([word] * n)\nprint(line)\nprint(len(line))\n',
            "javascript": "const lines = require('fs').readFileSync(0, 'utf8').split('\\n');\nconst word = lines[0].trim();\nconst n = parseInt(lines[1], 10);\nconst line = Array(n).fill(word).join('-');\nconsole.log(line);\nconsole.log(line.length);\n",
            "java": "import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner in = new Scanner(System.in);\n        String word = in.next();\n        int n = in.nextInt();\n        StringBuilder line = new StringBuilder();\n        for (int i = 0; i < n; i++) {\n            if (i > 0) line.append('-');\n            line.append(word);\n        }\n        System.out.println(line);\n        System.out.println(line.length());\n    }\n}\n",
            "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n    string word;\n    int n;\n    cin >> word >> n;\n    string line;\n    for (int i = 0; i < n; i++) {\n        if (i > 0) line += '-';\n        line += word;\n    }\n    cout << line << endl;\n    cout << line.size() << endl;\n    return 0;\n}\n",
        },
        "explanation": "Put a dash only BETWEEN the words: N words have N - 1 dashes. Build the line (join, or a loop that adds a dash before every word except the first), print it, then print its length. With N = 1 there is no dash at all.",
        "mistake": "Adding a dash after every word, which leaves an extra dash at the end of the line.",
    },
    {
        "title": "One over",
        "level": "medium",
        "points": 3,
        "statement": "A bowler bowls one over of 6 balls. Each ball is written as the runs scored from it (0, 1, 2, 3, 4 or 6) or `W` for a wicket (no runs).\n\nPrint the total runs and the wickets. On a third line, print `Maiden over` when no runs were scored; otherwise print how many boundaries (4s and 6s) were hit.",
        "input_format": "One line with 6 values separated by spaces: each is 0, 1, 2, 3, 4, 6 or W.",
        "output_format": "Line 1: `Runs: ` and the total. Line 2: `Wickets: ` and the count. Line 3: `Maiden over`, or `Boundaries: ` and the count.",
        "constraints": "Exactly 6 values.",
        "samples": [
            {
                "stdin": "1 4 0 W 6 2\n",
                "expected": "Runs: 13\nWickets: 1\nBoundaries: 2\n",
                "note": "1 + 4 + 6 + 2 = 13; one W; a 4 and a 6.",
            },
            {
                "stdin": "0 0 W 0 0 0\n",
                "expected": "Runs: 0\nWickets: 1\nMaiden over\n",
                "note": "No runs at all: a maiden over.",
            },
        ],
        "hidden": [
            {"stdin": "0 0 0 0 0 0\n", "expected": "Runs: 0\nWickets: 0\nMaiden over\n"},
            {"stdin": "6 6 6 6 6 6\n", "expected": "Runs: 36\nWickets: 0\nBoundaries: 6\n"},
            {"stdin": "W W W W W W\n", "expected": "Runs: 0\nWickets: 6\nMaiden over\n"},
            {"stdin": "1 1 1 1 1 1\n", "expected": "Runs: 6\nWickets: 0\nBoundaries: 0\n"},
            {"stdin": "3 W 2 4 W 0\n", "expected": "Runs: 9\nWickets: 2\nBoundaries: 1\n"},
            {"stdin": "  2 0 0 0 0 0  \n", "expected": "Runs: 2\nWickets: 0\nBoundaries: 0\n"},
        ],
        "reference": {
            "python": 'balls = input().split()\nruns = 0\nwickets = 0\nboundaries = 0\nfor b in balls:\n    if b == "W":\n        wickets += 1\n    else:\n        r = int(b)\n        runs += r\n        if r == 4 or r == 6:\n            boundaries += 1\nprint("Runs:", runs)\nprint("Wickets:", wickets)\nif runs == 0:\n    print("Maiden over")\nelse:\n    print("Boundaries:", boundaries)\n',
            "javascript": "const balls = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/);\nlet runs = 0, wickets = 0, boundaries = 0;\nfor (const b of balls) {\n  if (b === 'W') { wickets++; continue; }\n  const r = parseInt(b, 10);\n  runs += r;\n  if (r === 4 || r === 6) boundaries++;\n}\nconsole.log('Runs: ' + runs);\nconsole.log('Wickets: ' + wickets);\nconsole.log(runs === 0 ? 'Maiden over' : 'Boundaries: ' + boundaries);\n",
            "java": 'import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner in = new Scanner(System.in);\n        int runs = 0, wickets = 0, boundaries = 0;\n        for (int i = 0; i < 6; i++) {\n            String b = in.next();\n            if (b.equals("W")) {\n                wickets++;\n            } else {\n                int r = Integer.parseInt(b);\n                runs += r;\n                if (r == 4 || r == 6) boundaries++;\n            }\n        }\n        System.out.println("Runs: " + runs);\n        System.out.println("Wickets: " + wickets);\n        System.out.println(runs == 0 ? "Maiden over" : "Boundaries: " + boundaries);\n    }\n}\n',
            "cpp": '#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n    int runs = 0, wickets = 0, boundaries = 0;\n    for (int i = 0; i < 6; i++) {\n        string b;\n        cin >> b;\n        if (b == "W") {\n            wickets++;\n        } else {\n            int r = stoi(b);\n            runs += r;\n            if (r == 4 || r == 6) boundaries++;\n        }\n    }\n    cout << "Runs: " << runs << endl;\n    cout << "Wickets: " << wickets << endl;\n    if (runs == 0) cout << "Maiden over" << endl;\n    else cout << "Boundaries: " << boundaries << endl;\n    return 0;\n}\n',
        },
        "explanation": "Read the 6 values as text, because W is not a number. For each one: a W adds a wicket; anything else is turned into a number and added to the runs, and a 4 or a 6 also adds a boundary. A maiden over depends only on runs, so an over with wickets but no runs is still a maiden.",
        "mistake": "Converting every value to a number first, which fails on W.",
    },
    {
        "title": "Step streak",
        "level": "medium",
        "points": 3,
        "statement": "Meena counts her steps every day. A good day is a day with at least 5000 steps.\n\nRead her step counts and print the longest run of good days in a row. If there is at least one good day, also print on a second line the day the longest run starts (days are numbered from 1; when two runs are equally long, the earlier one). If there is no good day, print `No good day` instead of both lines.",
        "input_format": "Line 1: a whole number N, the number of days (1 to 100). Line 2: N whole numbers, the steps on each day (0 to 50000).",
        "output_format": "Either two lines (`Longest: ` and the length, then `Starts on day ` and the day), or `No good day`.",
        "constraints": "1 <= N <= 100",
        "samples": [
            {
                "stdin": "7\n6000 7000 1200 5000 5500 9000 300\n",
                "expected": "Longest: 3\nStarts on day 4\n",
                "note": "Days 4, 5 and 6 are good days in a row (5000 counts).",
            },
            {"stdin": "3\n100 4999 20\n", "expected": "No good day\n", "note": "No day reaches 5000 steps."},
        ],
        "hidden": [
            {"stdin": "1\n5000\n", "expected": "Longest: 1\nStarts on day 1\n"},
            {"stdin": "6\n8000 8000 0 9000 9000 100\n", "expected": "Longest: 2\nStarts on day 1\n"},
            {"stdin": "5\n0 6000 6000 6000 6000\n", "expected": "Longest: 4\nStarts on day 2\n"},
            {"stdin": "4\n0 0 0 0\n", "expected": "No good day\n"},
            {"stdin": "8\n5000 1 5000 5000 1 5000 5000 5000\n", "expected": "Longest: 3\nStarts on day 6\n"},
            {"stdin": "5\n50000 49999 5001 5000 4999\n", "expected": "Longest: 4\nStarts on day 1\n"},
        ],
        "reference": {
            "python": 'n = int(input())\nsteps = [int(x) for x in input().split()]\nbest = 0\nbest_start = 0\nrun = 0\nfor i in range(n):\n    if steps[i] >= 5000:\n        run += 1\n        if run > best:\n            best = run\n            best_start = i - run + 2\n    else:\n        run = 0\nif best == 0:\n    print("No good day")\nelse:\n    print("Longest:", best)\n    print("Starts on day", best_start)\n',
            "javascript": "const nums = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\nconst n = nums[0];\nlet best = 0, bestStart = 0, run = 0;\nfor (let i = 0; i < n; i++) {\n  if (nums[i + 1] >= 5000) {\n    run++;\n    if (run > best) { best = run; bestStart = i - run + 2; }\n  } else {\n    run = 0;\n  }\n}\nif (best === 0) console.log('No good day');\nelse { console.log('Longest: ' + best); console.log('Starts on day ' + bestStart); }\n",
            "java": 'import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner in = new Scanner(System.in);\n        int n = in.nextInt();\n        int best = 0, bestStart = 0, run = 0;\n        for (int i = 0; i < n; i++) {\n            int s = in.nextInt();\n            if (s >= 5000) {\n                run++;\n                if (run > best) {\n                    best = run;\n                    bestStart = i - run + 2;\n                }\n            } else {\n                run = 0;\n            }\n        }\n        if (best == 0) {\n            System.out.println("No good day");\n        } else {\n            System.out.println("Longest: " + best);\n            System.out.println("Starts on day " + bestStart);\n        }\n    }\n}\n',
            "cpp": '#include <iostream>\nusing namespace std;\n\nint main() {\n    int n;\n    cin >> n;\n    int best = 0, bestStart = 0, run = 0;\n    for (int i = 0; i < n; i++) {\n        int s;\n        cin >> s;\n        if (s >= 5000) {\n            run++;\n            if (run > best) {\n                best = run;\n                bestStart = i - run + 2;\n            }\n        } else {\n            run = 0;\n        }\n    }\n    if (best == 0) {\n        cout << "No good day" << endl;\n    } else {\n        cout << "Longest: " << best << endl;\n        cout << "Starts on day " << bestStart << endl;\n    }\n    return 0;\n}\n',
        },
        "explanation": "Walk through the days once, keeping the length of the current run of good days: add 1 on a good day, go back to 0 on any other day. Whenever the current run becomes longer than the best so far (strictly longer, so the earlier run wins a tie), remember its length and its start day: today's day number (i + 1) minus the run length plus 1.",
        "mistake": "Using > 5000 instead of >= 5000, or updating the best run on equal length, which picks the later run.",
    },
]
