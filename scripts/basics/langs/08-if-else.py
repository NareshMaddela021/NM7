from kit import LANGS, P4, bug, ex4, predict

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}  # body line 1 is this many lines down in each language


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


LEARN = {
    "c": [
        "if (condition) { ... } runs the block in braces only when the condition is true (not 0). The condition always goes in round brackets.",
        "else { ... } runs when the condition is false. else if (other) { ... } checks another condition when the ones above were false.",
        "C checks if, then each else if in order, and runs only the first block whose condition is true.",
        "The braces decide what belongs to the if, not the spaces. Without braces only the next statement belongs to it, so always write them.",
        "No semicolon after if (...): if (x > 5); { ... } ends the if at the semicolon and always runs the block.",
    ],
    "cpp": [
        "if (condition) { ... } runs the block in braces only when the condition is true. The condition always goes in round brackets.",
        "else { ... } runs when the condition is false. else if (other) { ... } checks another condition when the ones above were false.",
        "C++ checks if, then each else if in order, and runs only the first block whose condition is true.",
        "The braces decide what belongs to the if, not the spaces. Without braces only the next statement belongs to it, so always write them.",
        "No semicolon after if (...): if (x > 5); { ... } ends the if at the semicolon and always runs the block.",
    ],
    "java": [
        "if (condition) { ... } runs the block in braces only when the condition is true. The condition must be a boolean, in round brackets.",
        "else { ... } runs when the condition is false. else if (other) { ... } checks another condition when the ones above were false.",
        "Java checks if, then each else if in order, and runs only the first block whose condition is true.",
        "The braces decide what belongs to the if, not the spaces. Without braces only the next statement belongs to it, so always write them.",
        "Compare Strings with .equals(\"yes\"), never with ==.",
    ],
    "javascript": [
        "if (condition) { ... } runs the block in braces only when the condition is true. The condition always goes in round brackets.",
        "else { ... } runs when the condition is false. else if (other) { ... } checks another condition when the ones above were false.",
        "JavaScript checks if, then each else if in order, and runs only the first block whose condition is true.",
        "The braces decide what belongs to the if, not the spaces. Without braces only the next statement belongs to it, so always write them.",
        "Compare with === (and !==), which also checks that the types are the same.",
    ],
}

EXAMPLE = ex4(r'''int marks = 72;
if (marks >= 90) {
    say("Grade A");
} else if (marks >= 60) {
    say("Grade B");
} else {
    say("Keep trying");
}
say("Done");''')

_E = ex4(r'''int x = 7;
if (x > 5) {
    say("big");
} else {
    say("small");
}''')
_A = ex4(r'''int x = 15;
if (x > 10) {
    say("A");
} else if (x > 5) {
    say("B");
}''')
_Y = ex4(r'''int x = 3;
if (x > 5) {
    say("yes");
}
say("end");''')
_B = ex4(r'''int age = 20;
if age >= 18 {
    say("adult");
}''')
_N = ex4(r'''int n = 4;
if (n % 2 == 0) {
    say("even");
}
if (n % 2 == 1) {
    say("odd");
} else {
    say("zero?");
}''')

CHECKPOINT = {
    lang: [
        predict("What does this print?", _E[lang], ["big", "small", "big\nsmall", "Nothing"], 0, "7 > 5 is true, so only the if block runs."),
        predict("What does this print?", _A[lang], ["A", "B", "A\nB", "Nothing"], 0, "15 > 10 is true; once one block runs, the else if is skipped."),
        predict("What does this print?", _Y[lang], ["yes\nend", "end", "yes", "Nothing"], 1, "3 > 5 is false, so the block is skipped; the last line is outside the braces and always runs."),
        bug("Why does this not compile?", _B[lang], ["The condition must be in round brackets", "The braces are not needed", "18 must be in quotes", "age must be a double"], 0,
            "if always takes its condition in round brackets: if (age >= 18)."),
        bug("This should print only \"even\" for 4. Which line has the bug?", _N[lang], lines(lang, 2, 5, 7) + ["No bug"], 1,
            "The second if starts a new check, so its else runs for 4 too. Make it else if."),
    ]
    for lang in LANGS
}

STR = {"c": "Compare text with strcmp(pw, \"nm7\") == 0.", "cpp": "Two strings compare with ==.", "java": "Compare Strings with pw.equals(\"nm7\").",
       "javascript": "Compare with ===."}

PROBLEMS = [
    P4("i:temp", r'''if (temp > 35) {
    say("It is hot");
}
say("Have a nice day");''',
       hints=["The line inside the braces runs only when the condition is true.", "The last line is after the closing brace, so it always runs."],
       mistake="Putting the last line inside the braces. Then it only runs when it is hot."),
    P4("i:n", r'''if (n % 2 == 0) {
    say("Even");
} else {
    say("Odd");
}''', hints=["else has no condition.", "else comes right after the closing brace of the if."], mistake="Writing else (n % 2 == 1). else takes no condition."),
    P4("i:n", r'''if (n > 0) {
    say("Positive");
} else if (n < 0) {
    say("Negative");
} else {
    say("Zero");
}''', hints=["else if checks a new condition only when the one above was false.", "Only one of the three lines is printed."],
       mistake="Writing elseif as one word. It is two words: else if.", title="Three ways with else if"),
    P4("w:pw", r'''if (STREQ(pw, "nm7")) {
    say("Welcome");
} else {
    say("Wrong");
}''', start=r'''if STREQ(pw, "nm7") {
    say("Welcome");
} else {
    say("Wrong");
}''', title="Fix the brackets",
       text="This program should print `Welcome` when the password is `nm7`, otherwise `Wrong`. It does not compile or run. Fix it.",
       hints={lang: ["Look at the if line.", "The whole condition of an if goes in round brackets. " + STR[lang]] for lang in LANGS},
       mistake="Putting brackets around only part of the condition."),
    P4("i:n", r'''if (n > 100) {
    say("Big number");
}
say("Checked");''', start=r'''if (n > 100)
    say("Checked");
    say("Big number");''', title="Fix the braces",
       text="This program should print `Big number` only for numbers over 100, and always print `Checked` at the end. The spaces look right but the program is wrong. Fix it.",
       hints=["Without braces only the next line belongs to the if; the spaces do not matter.", "Put Big number inside braces after the if, and Checked after the closing brace."],
       mistake="Only moving the lines around without braces, which still leaves just one line under the if."),
    P4("i:m", r'''if (m >= 90) {
    say("A");
} else if (m >= 75) {
    say("B");
} else {
    say("C");
}''', start=r'''if (m >= 75) {
    say("B");
} else if (m >= 90) {
    say("A");
} else {
    say("C");
}''', hints=["Only the first block whose condition is true runs.", "95 >= 75 is true, so A is never reached. Check the bigger mark first."]),
    P4("i:age", r'''if (age < 13) {
    say("Child");
} else if (age <= 19) {
    say("Teen");
} else {
    say("Adult");
}''', start=r'''if (age < 13) {
    say("Child");
}
if (age <= 19) {
    say("Teen");
} else {
    say("Adult");
}''', hints=["Try age 8: both ifs are true.", "Make the second if an else if."],
       mistake="Adding another condition instead of using else if, which makes the code longer and easy to break."),
    P4("i:m", r'''if (m >= 75) {
    say("Distinction");
} else if (m >= 40) {
    say("Pass");
} else {
    say("Fail");
}''', start=r'''if (m >= 40) {
    say("Pass");
} else {
    say("Fail");
}''', hints=["Add a check for 75 or more first.", "Then use else if for 40 or more."]),
    P4("i:amount", r'''if (amount >= 300) {
    sayn(0);
} else if (amount >= 100) {
    sayn(20);
} else {
    sayn(40);
}''', start=r'''if (amount >= 500) {
    sayn(0);
} else {
    sayn(40);
}'''),
    P4("i:a i:b", r'''if (a >= b) {
    sayn(a);
} else {
    sayn(b);
}'''),
    P4("i:n", r'''if (n < 0) {
    n = -n;
}
sayn(n);''', mut=("n",), text="Read a whole number and print its absolute value (the number without a minus sign) using if, not a ready-made function."),
    P4("i:m", r'''if (m >= 35) {
    say("Pass");
} else {
    say("Fail");
}'''),
    P4("i:n", r'''if (n % 15 == 0) {
    say("FizzBuzz");
} else if (n % 3 == 0) {
    say("Fizz");
} else if (n % 5 == 0) {
    say("Buzz");
} else {
    sayn(n);
}''', hints={"*": ["Check 'both 3 and 5' first.", "A number divides by both when n % 15 == 0."], "javascript": ["Check 'both 3 and 5' first.", "A number divides by both when n % 15 === 0."]}),
    P4("i:age", r'''if (age < 5) {
    sayn(0);
} else if (age < 18) {
    sayn(50);
} else if (age < 60) {
    sayn(100);
} else {
    sayn(60);
}''', hints=["Check the ages in order from the youngest.", "Each else if only runs when the checks above were false."]),
    P4("i:a i:b i:c", r'''int small = a;
if (b < small) {
    small = b;
}
if (c < small) {
    small = c;
}
sayn(small);''', text="Read three whole numbers and print the smallest, using if (not a ready-made min function)."),
    P4("c:ch", r'''if (ch == 'a' || ch == 'e' || ch == 'i' || ch == 'o' || ch == 'u') {
    say("Vowel");
} else {
    say("Consonant");
}''', hints={"*": ["A single letter is a char, written in single quotes: 'a'.", "Compare ch with each vowel and join the checks with ||."],
             "javascript": ["The letter is the first char of the line.", "Compare ch with each vowel and join the checks with ||."]},
       mistake={"*": "Writing ch == 'a' || 'e', which is always true because 'e' on its own counts as true.",
                "javascript": "Writing ch === 'a' || 'e', which is always true because 'e' on its own counts as true."}),
    P4("i:u", r'''if (u <= 100) {
    sayn(u * 5);
} else {
    sayn(100 * 5 + (u - 100) * 8);
}'''),
    P4("i:x i:y", r'''if (x > 0 && y > 0) {
    sayn(1);
} else if (x < 0 && y > 0) {
    sayn(2);
} else if (x < 0 && y < 0) {
    sayn(3);
} else {
    sayn(4);
}''', hints=["Each quadrant is a pair of signs.", "Use && to check x and y together."]),
    P4("i:d", r'''if (d == 6 || d == 7) {
    say("Weekend");
} else if (d >= 1 && d <= 5) {
    say("Weekday");
} else {
    say("Invalid");
}''', notes="1 <= d <= 5 is not a range check here; write d >= 1 && d <= 5."),
    P4("i:age w:hasId", r'''if (age >= 18) {
    if (STREQ(hasId, "yes")) {
        say("Enter");
    } else {
        say("Show ID");
    }
} else {
    say("Too young");
}''', hints=["The outer if checks the age.", "Inside its braces, a second if checks the ID."],
       mistake="Leaving out the braces of the outer if, so its else belongs to the inner if instead."),
    P4("i:cost i:sell", r'''if (sell > cost) {
    sayf("Profit %d", sell - cost);
} else if (sell < cost) {
    sayf("Loss %d", cost - sell);
} else {
    say("No profit no loss");
}'''),
    P4("c:ch", r'''if (ch >= '0' && ch <= '9') {
    say("Digit");
} else if (ch >= 'A' && ch <= 'Z') {
    say("Upper");
} else if (ch >= 'a' && ch <= 'z') {
    say("Lower");
} else {
    say("Other");
}''', text="Read one character. Print `Digit` if it is 0 to 9, `Upper` for a capital letter, `Lower` for a small letter, and `Other` for anything else. Compare it with '0' and '9', 'A' and 'Z', and 'a' and 'z'.",
       hints=["Characters compare in order: '0' to '9', 'A' to 'Z' and 'a' to 'z' each come one after another.", "Check them one after another with else if."],
       mistake="Writing '0' <= ch <= '9', which is not a range check; join two comparisons with &&."),
    P4("i:inc", r'''int tax;
if (inc <= 300000) {
    tax = 0;
} else if (inc <= 700000) {
    tax = (inc - 300000) * 5 / 100;
} else {
    tax = 400000 * 5 / 100 + (inc - 700000) * 10 / 100;
}
sayn(tax);''', text="Read a yearly income in rupees. Tax is 0 up to 300000, 5% of the part from 300001 to 700000, and 10% of the part above 700000 (plus the 5% part). Print the tax as a whole number (drop any part after the point).",
       hints=["Only the part above each limit is taxed at that rate.", "For more than 700000: 5% of 400000 plus 10% of the rest."],
       notes={"*": "With whole numbers, / already drops the part after the point, so the tax stays a whole number.",
              "javascript": "/ gives a decimal number here, so Math.trunc drops the part after the point."}),
    P4("i:a i:b i:c", r'''int t;
if (a > b) {
    t = a; a = b; b = t;
}
if (b > c) {
    t = b; b = c; c = t;
}
if (a > b) {
    t = a; a = b; b = t;
}
sayf("%d %d %d", a, b, c);''', mut=("a", "b", "c"),
       text="Read three whole numbers and print them from smallest to largest on one line, separated by spaces, using if (not a ready-made sort).",
       hints=["Swap two numbers with a spare variable when they are in the wrong order: t = a; a = b; b = t;", "Three compare-and-swap steps (a,b), (b,c), (a,b) sort three numbers."],
       mistake="Writing a = b; b = a; without a spare variable, which makes both numbers the same."),
    P4("i:d i:m", r'''if (m < 1 || m > 12 || d < 1) {
    say("Invalid");
} else {
    int last;
    if (m == 2) {
        last = 28;
    } else if (m == 4 || m == 6 || m == 9 || m == 11) {
        last = 30;
    } else {
        last = 31;
    }
    if (d <= last) {
        say("Valid");
    } else {
        say("Invalid");
    }
}'''),
]

# JavaScript has no whole-number division: the income tax drops the part after the point with Math.trunc.
_tax = PROBLEMS[22]["code"]
_tax["javascript"] = _tax["javascript"].replace("console.log(tax);", "console.log(Math.trunc(tax));")
assert "Math.trunc" in _tax["javascript"]
