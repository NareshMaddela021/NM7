from kit import CPP, JAVA, JS, LANGS, P4L, C, X, bug, ex4, predict, reads, sw

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}
def R(lang, spec):
    return reads(lang, spec) + "\n"


TEXT_SW = {"c": "C has no switch on text (switch works only on whole numbers and chars), so this uses if / else if with strcmp.",
           "cpp": "C++ has no switch on strings (switch works only on whole numbers and chars), so this uses if / else if."}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def sw_learn(lang):
    last = {
        "c": "switch works only on whole numbers and chars ('a'). For text, use if / else if with strcmp.",
        "cpp": "switch works only on whole numbers and chars ('a'). For strings, use if / else if.",
        "java": "switch also works on Strings: case \"tea\": compares the text like equals.",
        "javascript": "switch also works on text and compares with ===: case \"tea\":.",
    }[lang]
    return [
        "switch (value) { ... } picks one place to start from many, by the value of a variable. One switch can replace a long chain of else if.",
        "Each case 1: (or case 'a':) starts the code for that value. End each case with break; or it runs on into the next case (fall-through).",
        "default: runs when no case matched, like else.",
        "Several values can share one block: write the case labels one under another, case 6: case 7:, with no code between them.",
        last,
    ]


LEARN = {lang: sw_learn(lang) for lang in LANGS}
EXAMPLE = ex4("int day = 3;\n" + sw("c", "day", [(["1"], 'say("Monday");'), (["2"], 'say("Tuesday");'), (["3"], 'say("Wednesday");')], 'say("Another day");'))

_TWO = ex4('int x = 2;\n' + sw("c", "x", [(["1"], 'say("one");'), (["2"], 'say("two");')], 'say("other");'))
_NINE = ex4('int x = 9;\n' + sw("c", "x", [(["1"], 'say("one");')], 'say("other");'))
_FALL = ex4(r'''int x = 1;
switch (x) {
    case 1:
        say("one");
    case 2:
        say("two");
        break;
    default:
        say("other");
}''')
_BRK = ex4(r'''int x = 1;
switch (x) {
    case 1:
        say("one");
    default:
        say("other");
}''')
_ELSE = ex4(r'''int x = 5;
switch (x) {
    case 1:
        say("one");
        break;
    else:
        say("other");
}''')

CHECKPOINT = {
    lang: [
        predict("What does this print?", _TWO[lang], ["one", "two", "other", "two\nother"], 1, "x is 2, so the code starts at case 2 and break stops it there."),
        predict("What does this print?", _NINE[lang], ["one", "other", "9", "Nothing"], 1, "No case is 9, so default runs."),
        predict("What does this print?", _FALL[lang], ["one", "one\ntwo", "one\ntwo\nother", "two"], 1,
                "case 1 has no break, so it runs on into case 2, whose break stops it."),
        bug("This should print only \"one\" when x is 1. It prints \"one\" and \"other\". Why?", _BRK[lang],
            ["case 1 needs a break; at its end", "default must come first", "1 must be in quotes", "switch needs an else"], 0,
            "Without break the code runs on into the next case, here default."),
        bug("This should print \"other\" for any value but 1. Which line has the bug?", _ELSE[lang], lines(lang, 2, 3, 6) + ["No bug"], 2,
            "A switch has no else; the catch-all is default:."),
    ]
    for lang in LANGS
}

LOWER = {
    "c": "for (int i = 0; colour[i]; i++) colour[i] = tolower(colour[i]);\n",
    "cpp": "for (char &ch : colour) ch = tolower(ch);\n",
    "java": "", "javascript": "",
}  # fmt: skip
LOW_VAR = {"c": "colour", "cpp": "colour", "java": "colour.toLowerCase()", "javascript": "colour.toLowerCase()"}

PROBLEMS = [
    P4L("i:n", lambda lang: sw(lang, "n", [(["1"], 'say("Monday");'), (["2"], 'say("Tuesday");'), (["3"], 'say("Wednesday");')], 'say("Later in the week");'),
        hints=["Each case ends with break; so the next case does not run too.", "default catches every other number."],
        mistake="Leaving out a break, so Monday is followed by Tuesday."),
    P4L("c:c", lambda lang: sw(lang, "c", [(["'t'"], 'say("Tea");'), (["'c'"], 'say("Coffee");')], 'say("Water");'),
        hints={"*": ["The input is one char, so each case is a char in single quotes: case 't':.", "End each case with break;."],
               "javascript": ["The letter is the first char of the line, and each case is text in quotes: case 't':.", "End each case with break;."]},
        mistake={"*": "Writing case t: without quotes, which looks for a variable called t.", "javascript": "Writing case t: without quotes, which looks for a variable called t."},
        notes={"c": "switch works on a char, so the menu letter is read with scanf(\" %c\").", "cpp": "switch works on a char, so the menu letter is read into a char."}),
    P4L("w:c", lambda lang: sw(lang, "c", [(['"red"'], 'say("Stop");'), (['"green"'], 'say("Go");')], 'say("Unknown");', text=True),
        start=lambda lang: (sw(lang, "c", [(['"red"'], 'say("Stop");'), (['"green"'], 'say("Go");')], 'say("Unknown");', text=True)
                            .replace("        break;\n    default:", "    default:") if lang in ("java", "javascript")
                            else sw(lang, "c", [(['"red"'], 'say("Stop");')], None, text=True) + "\n" + sw(lang, "c", [(['"green"'], 'say("Go");')], 'say("Unknown");', text=True)),
        text={"*": "This program should print `Stop` for `red`, `Go` for `green` and `Unknown` for any other colour. For red it prints two lines. Fix it.",
              "java": "This program should print `Stop` for `red`, `Go` for `green` and `Unknown` for any other colour. For green it prints two lines. Fix it.",
              "javascript": "This program should print `Stop` for `red`, `Go` for `green` and `Unknown` for any other colour. For green it prints two lines. Fix it."},
        hints={"*": ["Two separate ifs are two separate checks; the else belongs only to the second one.", "Make the second if an else if."],
               "java": ["Each case must end with break;.", "Look at the end of the green case."], "javascript": ["Each case must end with break;.", "Look at the end of the green case."]},
        mistake={"*": "Adding a check for red to the else, which works but hides the real problem.", "java": "Moving default to the top, which does not stop the fall-through.",
                 "javascript": "Moving default to the top, which does not stop the fall-through."},
        notes={"c": TEXT_SW["c"], "cpp": TEXT_SW["cpp"]}, title="Fix the default"),
    P4L("w:s", lambda lang: sw(lang, "s", [(['"summer"'], 'say("Hot");'), (['"winter"'], 'say("Cold");')], 'say("Mild");', text=True),
        start=lambda lang: sw(lang, "s", [(['"summer"'], 'say("Hot");'), (['"Winter"'], 'say("Cold");')], 'say("Mild");', text=True),
        hints=["Comparing text is case-sensitive.", "Look at the capital letter in one of the values."], notes={"c": TEXT_SW["c"], "cpp": TEXT_SW["cpp"]}),
    P4L("w:d", lambda lang: sw(lang, "d", [(['"sat"', '"sun"'], 'say("Weekend");')], 'say("Weekday");', text=True),
        start=lambda lang: sw(lang, "d", [(['"sat"'], 'say("Weekend");')], 'say("Weekday");', text=True),
        text={"*": "This program prints `Weekend` only for `sat`. Change it so both `sat` and `sun` print `Weekend`, using || in the one if.",
              "java": "This program prints `Weekend` only for `sat`. Change it so both `sat` and `sun` print `Weekend`, by giving the one block two case labels.",
              "javascript": "This program prints `Weekend` only for `sat`. Change it so both `sat` and `sun` print `Weekend`, by giving the one block two case labels."},
        title="Two values, one block",
        hints={"*": ["One if can check two values joined with ||.", "Compare d with \"sun\" the same way as with \"sat\"."],
               "java": ["Write case \"sun\": right under case \"sat\":.", "With no code between them, both labels start the same block."],
               "javascript": ["Write case \"sun\": right under case \"sat\":.", "With no code between them, both labels start the same block."]},
        mistake={"*": "Writing the second value without a full comparison, which is always true.", "java": "Adding a second case with its own copy of the code and forgetting its break.",
                 "javascript": "Adding a second case with its own copy of the code and forgetting its break."},
        notes={"c": TEXT_SW["c"], "cpp": TEXT_SW["cpp"]}),
    P4L("c:g", lambda lang: sw(lang, "g", [(["'A'"], 'say("Excellent");'), (["'B'"], 'say("Good");'), (["'C'"], 'say("Fair");')], 'say("Invalid");'),
        text="Read a grade letter (`A`, `B`, `C` or anything else) and print `Excellent`, `Good`, `Fair`, or `Invalid` using switch.",
        hints=["One case per letter, each with its break.", "Finish with default: for anything else."], mistake="Leaving out default, so nothing is printed for other letters."),
    P4L("i:a c:op i:b", lambda lang: sw(lang, "op", [(["'+'"], "sayn(a + b);"), (["'-'"], "sayn(a - b);"), (["'*'"], "sayn(a * b);"), (["'/'"], 'sayf("%.1f", (double) a / b);' if lang != "javascript" else 'sayf("%.1f", a / b);')], 'say("Unknown operator");'),
        text="Read a whole number, an operator (`+`, `-`, `*` or `/`) and another whole number, each on its own line. Print the result using switch on the operator; the result of / is shown with one decimal place. For any other operator print `Unknown operator`.",
        hints=["switch (op) with one case for each operator.", "Each case prints a different calculation and ends with break."], mistake="Switching on a or b instead of the operator.",
        notes={"*": "(double) a / b divides as decimals; a / b on two ints would drop the part after the point.", "javascript": "toFixed(1) shows the result of / with one decimal place, as in 2.0."}),
    P4L("i:m", lambda lang: sw(lang, "m", [(["2"], "sayn(28);"), (["4", "6", "9", "11"], "sayn(30);")], "sayn(31);"),
        text="Read a month number (1 to 12, not a leap year) and print how many days it has. Use switch and put the case labels of months with the same length together: 2 has 28; 4, 6, 9, 11 have 30; the others have 31.",
        hints=["Write case 4: case 6: case 9: case 11: one under another, then the code.", "default gives 31 for the rest."],
        mistake="Writing case 4, 6, 9, 11:, which does not compile; each value needs its own case label."),
    P4L("w:colour", lambda lang: LOWER[lang] + sw(lang, LOW_VAR[lang], [(['"red"'], 'say("Stop");'), (['"yellow"', '"amber"'], 'say("Wait");'), (['"green"'], 'say("Go");')], 'say("Broken light");', text=True),
        text={"*": "Read a colour and print what to do: `red` gives `Stop`, `yellow` or `amber` gives `Wait`, `green` gives `Go`. Ignore capital letters by turning the colour into small letters first. Anything else gives `Broken light`.",
              "java": "Read a colour and print what to do: `red` gives `Stop`, `yellow` or `amber` gives `Wait`, `green` gives `Go`. Ignore capital letters by switching on `colour.toLowerCase()`. Anything else gives `Broken light`.",
              "javascript": "Read a colour and print what to do: `red` gives `Stop`, `yellow` or `amber` gives `Wait`, `green` gives `Go`. Ignore capital letters by switching on `colour.toLowerCase()`. Anything else gives `Broken light`."},
        hints={"c": ["tolower changes one char; a loop changes the whole word.", "Then compare with strcmp, joining yellow and amber with ||."],
               "cpp": ["for (char &ch : colour) ch = tolower(ch); lowers the whole word.", "Then compare with ==, joining yellow and amber with ||."],
               "java": ["switch (colour.toLowerCase()) turns the text to small letters first.", "Give yellow and amber two case labels on one block."],
               "javascript": ["switch (colour.toLowerCase()) turns the text to small letters first.", "Give yellow and amber two case labels on one block."]},
        mistake="Writing capital letters in the cases while comparing the lowered text.", notes={"c": TEXT_SW["c"], "cpp": TEXT_SW["cpp"]}),
    X(C(R("c", "l:line") + r'''char a[100], b[100], c[100];
int n = sscanf(line, "%99s %99s %99s", a, b, c);
if (n == 2 && strcmp(a, "go") == 0) {
    printf("Going %s\n", b);
} else if (n == 1 && strcmp(a, "look") == 0) {
    printf("You see a room\n");
} else if (n == 1 && strcmp(a, "quit") == 0) {
    printf("Bye\n");
} else {
    printf("I do not understand\n");
}'''), CPP(R("cpp", "l:line") + r'''vector<string> words;
istringstream in(line);
string w;
while (in >> w) {
    words.push_back(w);
}
if (words.size() == 2 && words[0] == "go") {
    cout << "Going " << words[1] << endl;
} else if (words.size() == 1 && words[0] == "look") {
    cout << "You see a room" << endl;
} else if (words.size() == 1 && words[0] == "quit") {
    cout << "Bye" << endl;
} else {
    cout << "I do not understand" << endl;
}'''), JAVA(R("java", "l:line") + r'''String[] words = line.trim().split("\\s+");
String answer = "I do not understand";
if (words.length == 2 && words[0].equals("go")) {
    answer = "Going " + words[1];
} else if (words.length == 1) {
    switch (words[0]) {
        case "look":
            answer = "You see a room";
            break;
        case "quit":
            answer = "Bye";
            break;
    }
}
System.out.println(answer);'''), JS(R("javascript", "l:line") + r'''const words = line.trim().split(/\s+/);
let answer = "I do not understand";
if (words.length === 2 && words[0] === "go") {
    answer = "Going " + words[1];
} else if (words.length === 1) {
    switch (words[0]) {
        case "look":
            answer = "You see a room";
            break;
        case "quit":
            answer = "Bye";
            break;
    }
}
console.log(answer);'''),
      text="Read a command line such as `go north`, `look` or `quit`. Split it into words: two words starting with `go` print `Going <direction>`, the single word `look` prints `You see a room`, `quit` prints `Bye`, and anything else prints `I do not understand`.",
      hints={"c": ["sscanf(line, \"%99s %99s %99s\", a, b, c) gives how many words it found.", "Check that count and the first word together."],
             "cpp": ["Reading words out of an istringstream with >> splits the line on spaces.", "Check the number of words and the first word together."],
             "java": ["line.trim().split(\"\\\\s+\") gives an array of words.", "Check words.length, then switch on the first word."],
             "javascript": ["line.trim().split(/\\s+/) gives an array of words.", "Check words.length, then switch on the first word."]},
      mistake="Comparing the whole line with \"go\", so go north never matches.",
      notes={"c": "C cannot switch on a list of words, so this counts the words with sscanf and checks them with if / else if.",
             "cpp": "C++ cannot switch on a list of words, so this splits the line into a vector and checks it with if / else if.",
             "java": "Java cannot switch on a whole array, so this checks the number of words first and then switches on the first word.",
             "javascript": "JavaScript cannot switch on a whole array, so this checks the number of words first and then switches on the first word."}),
]
