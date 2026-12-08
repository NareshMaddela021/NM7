from kit import CPP, JAVA, JS, LANGS, P4, C, X, bug, ex4, predict, reads

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def R(lang, spec):
    return reads(lang, spec) + "\n"


LEARN = {
    lang: [
        "break; leaves the loop at once. continue; skips the rest of this turn and goes on with the next one.",
        "Common patterns: count things, add things up, find the biggest, search for the first match, and build a new text.",
        "A flag is a true/false variable that remembers something during the loop, like found = false before the loop.",
        "There is no else on a loop: to know whether the loop ended with a break, set a flag just before the break and check it after the loop.",
        "Keep the work you do after the loop (like printing the answer) outside the loop's braces.",
    ]
    for lang in LANGS
}

EXAMPLE = ex4(r'''for (int n = 1; n < 10; n++) {
    if (n % 2 == 0) {
        continue;
    }
    if (n > 7) {
        break;
    }
    sayn(n);
}''')

_P1 = ex4(r'''for (int i = 1; i < 6; i++) {
    if (i == 3) {
        break;
    }
    sayn(i);
}''')
_P2 = ex4(r'''for (int i = 1; i < 6; i++) {
    if (i == 3) {
        continue;
    }
    sayn(i);
}''')
_P3 = ex4(r'''bool allEven = true;
for (int x = 2; x <= 6; x += 2) {
    if (x % 2 == 1) {
        allEven = false;
        break;
    }
}
if (allEven) {
    say("all even");
}''')
_B1 = ex4(r'''ARR a = {4, 12, 30};
for (int i = 0; i < 3; i++) {
    if (a[i] > 10) {
        sayn(a[i]);
    }
}''')
_B2 = ex4(r'''int total = 0;
ARR a = {3, -1, 4};
for (int i = 0; i < 3; i++) {
    if (a[i] < 0) {
        break;
    }
    total += a[i];
}
sayn(total);''')

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["1\n2", "1\n2\n3", "1\n2\n4\n5", "3"], 0, "At 3 the loop stops at once, before printing."),
        predict("What does this print?", _P2[lang], ["1\n2", "1\n2\n4\n5", "3", "1\n2\n3\n4\n5"], 1, "continue skips only the turn for 3."),
        predict("What does this print?", _P3[lang], ["all even", "Nothing", "2", "An error"], 0, "No x is odd, so the flag stays true and the message is printed."),
        bug("This should print the first number above 10 in the list. What is wrong?", _B1[lang],
            ["It needs break; after the print, or it prints 30 too", "The list is too short", "The print must be outside the if", "Nothing is wrong"], 0,
            "Without break the loop goes on and prints every number above 10."),
        bug("This should skip negative numbers when adding. Which line has the bug?", _B2[lang], lines(lang, 3, 5, 7) + ["No bug"], 1,
            "break stops the whole loop at -1, so 4 is never added. Use continue."),
    ]
    for lang in LANGS
}

WORDS = {
    "c": 'const char *words[] = {"dog", "cat", "cow"};\nfor (int i = 0; i < 3; i++) {\n    const char *w = words[i];\n',
    "cpp": 'vector<string> words = {"dog", "cat", "cow"};\nfor (string w : words) {\n',
    "java": 'String[] words = {"dog", "cat", "cow"};\nfor (String w : words) {\n',
    "javascript": 'const words = ["dog", "cat", "cow"];\nfor (const w of words) {\n',
}
EQCAT = {"c": 'strcmp(w, "cat") == 0', "cpp": 'w == "cat"', "java": 'w.equals("cat")', "javascript": 'w === "cat"'}


def search(lang, fixed):
    from kit import tpl

    body = WORDS[lang]
    if fixed:
        body = "bool found = false;\n" + body + f"    if ({EQCAT[lang]}) {{\n        found = true;\n    }}\n}}\n" + tpl('if (found) {\n    say("Found");\n} else {\n    say("Not found");\n}', lang)
    else:
        body += f"    if ({EQCAT[lang]}) {{\n" + tpl('        say("Found");\n    } else {\n        say("Not found");\n    }\n}', lang)
    body = body.replace("bool found", "boolean found") if lang == "java" else body.replace("bool found", "let found") if lang == "javascript" else body
    return {"c": C, "cpp": CPP, "java": JAVA, "javascript": JS}[lang](body)


UPPER = {
    "c": r'''for (int i = 0; i < 5; i++) {
    char line[200] = "";
    fgets(line, sizeof line, stdin);
    line[strcspn(line, "\n")] = '\0';
    if (line[0] == '\0') {
        continue;
    }
    for (int j = 0; line[j] != '\0'; j++) {
        line[j] = toupper(line[j]);
    }
    printf("%s\n", line);
}''',
    "cpp": r'''for (int i = 0; i < 5; i++) {
    string line;
    getline(cin, line);
    if (line == "") {
        continue;
    }
    for (char &ch : line) {
        ch = toupper(ch);
    }
    cout << line << endl;
}''',
    "java": r'''Scanner sc = new Scanner(System.in);
for (int i = 0; i < 5; i++) {
    String line = sc.nextLine();
    if (line.equals("")) {
        continue;
    }
    System.out.println(line.toUpperCase());
}''',
    "javascript": r'''const lines = require("fs").readFileSync(0, "utf8").split("\n");
for (let i = 0; i < 5; i++) {
    const line = lines[i];
    if (line === "") {
        continue;
    }
    console.log(line.toUpperCase());
}''',
}

PROBLEMS = [
    P4("", r'''while (true) {
    int n = READ();
    if (n < 0) {
        break;
    }
    sayn(n);
}''', hints=["while (true) loops until break.", "The if comes before the print, so the negative number is not printed."],
       mistake="Putting the print before the if, which also prints the negative number."),
    P4("", r'''for (int i = 1; i <= 10; i++) {
    if (i % 3 == 0) {
        continue;
    }
    sayn(i);
}'''),
    X(*[search(lang, True) for lang in LANGS], start={lang: search(lang, False) for lang in LANGS},
      hints=["Deciding inside the loop prints something for every word.", "Remember the result in a flag and print once after the loop."],
      mistake="Setting found back to false in an else, which forgets an earlier match.",
      notes={"c": "A list of texts in C is an array of const char *; the loop goes over it by position.",
             "cpp": "vector<string> holds a list of strings (lists come later)."}),
    P4("", r'''int total = 0;
READNUMS(n) {
    if (n < 0) {
        continue;
    }
    total += n;
}
sayn(total);''', start=r'''int total = 0;
READNUMS(n) {
    if (n < 0) {
        break;
    }
    total += n;
}
sayn(total);''', notes={"c": "while (scanf(\"%d\", &n) == 1) reads the numbers of the line one at a time until there are no more.",
                        "cpp": "while (cin >> n) reads the numbers of the line one at a time until there are no more.",
                        "java": "sc.nextLine().trim().split(\" \") cuts the line into pieces, and Integer.parseInt turns each into a number.",
                        "javascript": "trim().split(\" \") cuts the line into pieces, and Number turns each into a number."}),
    P4("", r'''READNUMS(n) {
    if (n % 2 == 0) {
        sayn(n);
        break;
    }
}''', start=r'''READNUMS(n) {
    if (n % 2 == 0) {
        sayn(n);
    }
}''', mistake="Putting break outside the if, which stops after the first number whatever it is."),
    P4("", r'''int count = 0;
READNUMS(n) {
    if (n > 0) {
        count++;
    }
}
sayn(count);''', hints=["Go through the numbers of the line one at a time.", "Count only the numbers above 0."]),
    P4("w:word c:letter", r'''int pos = -1;
for (int i = 0; i < LEN(word); i++) {
    if (AT(word, i) == letter) {
        pos = i;
        break;
    }
}
sayn(pos);''', hints={"c": ["Loop over positions i from 0 while i < strlen(word).", "Remember the first i where word[i] == letter, then break."],
                       "cpp": ["Loop over positions i from 0 while i < word.size().", "Remember the first i where word[i] == letter, then break."],
                       "java": ["Loop over positions i from 0 while i < word.length().", "Remember the first i where word.charAt(i) == letter, then break."],
                       "javascript": ["Loop over positions i from 0 while i < word.length.", "Remember the first i where word[i] === letter, then break."]}),
    P4("i:n", r'''bool prime = true;
for (int d = 2; d < n; d++) {
    if (n % d == 0) {
        prime = false;
        break;
    }
}
if (prime) {
    say("Prime");
} else {
    say("Not prime");
}''', title="Prime with break", text="Read a whole number n (2 or more). Print `Prime` or `Not prime`, using a for loop that stops with break at the first divisor and a flag.",
       hints=["Break as soon as you find a divisor, after setting the flag.", "After the loop the flag tells whether a divisor was found."],
       mistake="Printing Prime inside the loop as soon as one d does not divide n.",
       notes="There is no else on a loop here (the first course uses one); a flag set before the break does the same job."),
    P4("", r'''int k = 0;
int big = 0;
int small = 0;
READNUMS(n) {
    if (k == 0 || n > big) {
        big = n;
    }
    if (k == 0 || n < small) {
        small = n;
    }
    k++;
}
sayf("Max %d Min %d", big, small);''', text="Read a line of whole numbers and print the largest and the smallest, as `Max <a> Min <b>`, using one loop (no ready-made max or min).",
       hints=["The first number is both the biggest and the smallest so far; a counter k tells when it is the first.", "Update each one inside the same loop."],
       mistake="Using else if for the second check, which can miss the smallest when the first number is the biggest."),
    X(*[{"c": C, "cpp": CPP, "java": JAVA, "javascript": JS}[lang](UPPER[lang]) for lang in LANGS],
      text="Read 5 lines. Print each non-empty line in capitals, skipping empty lines with continue.",
      hints={"c": ["fgets reads a whole line, even an empty one; strcspn finds the new line at its end to cut it off.", "If the line is empty, continue; else make each char upper case with toupper."],
             "cpp": ["getline(cin, line) reads a whole line, even an empty one.", "If the line is empty, continue; else make each char upper case with toupper."],
             "java": ["sc.nextLine() reads a whole line, even an empty one.", "If the line is empty, continue; else print line.toUpperCase()."],
             "javascript": ["lines[i] is line i, even an empty one.", "If the line is empty, continue; else print line.toUpperCase()."]},
      notes={"c": "scanf skips empty lines, so this reads each line with fgets.", "cpp": "cin >> skips empty lines, so this reads each line with getline."}),
    P4("", r'''int total = 0;
READNUMS(n) {
    if (total + n > 100) {
        break;
    }
    total += n;
}
sayn(total);'''),
    P4("", r'''STR best = "";
READWORDS(w) {
    if (LEN(w) > LEN(best)) {
        SET(best, w);
    }
}
sayf("%s", best);''', hints={"c": ["Keep the longest word so far in best; strcpy(best, w) copies a word into it.", "Replace it only when strlen(w) is strictly bigger."],
                             "*": ["Keep the longest word so far.", "Replace it only when a word is strictly longer."]}),
    X(C(r'''char seen[100][100];
int count = 0;
char w[100];
while (1) {
    scanf("%99s", w);
    int found = 0;
    for (int i = 0; i < count; i++) {
        if (strcmp(seen[i], w) == 0) {
            found = 1;
        }
    }
    if (found) {
        break;
    }
    strcpy(seen[count], w);
    count++;
}
printf("%s %d\n", w, count);'''), CPP(r'''vector<string> seen;
string w;
while (true) {
    cin >> w;
    if (find(seen.begin(), seen.end(), w) != seen.end()) {
        break;
    }
    seen.push_back(w);
}
cout << w << " " << seen.size() << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
ArrayList<String> seen = new ArrayList<>();
String w;
while (true) {
    w = sc.next();
    if (seen.contains(w)) {
        break;
    }
    seen.add(w);
}
System.out.println(w + " " + seen.size());'''), JS(r'''const lines = require("fs").readFileSync(0, "utf8").split("\n");
const seen = [];
let w;
let pos = 0;
while (true) {
    w = lines[pos++];
    if (seen.includes(w)) {
        break;
    }
    seen.push(w);
}
console.log(w + " " + seen.length);'''),
      hints={"c": ["Keep the words seen so far in an array of texts, with a count.", "Look through it with strcmp; break when the new word is already there."],
             "cpp": ["Keep the words seen so far in a vector<string>.", "find(seen.begin(), seen.end(), w) != seen.end() means w is already in it."],
             "java": ["Keep the words seen so far in an ArrayList<String>.", "seen.contains(w) tells whether w is already in it."],
             "javascript": ["Keep the words seen so far in an array.", "seen.includes(w) tells whether w is already in it."]},
      notes={"c": "C has no growing list, so the words go into a fixed array of 100 texts with a count."}),
    X(C(R("c", "l:s") + r'''char out[200];
int k = 0;
for (int i = 0; s[i] != '\0'; i++) {
    if (!isdigit(s[i])) {
        continue;
    }
    out[k] = s[i];
    k++;
}
out[k] = '\0';
if (k == 0) {
    printf("none\n");
} else {
    printf("%s\n", out);
}'''), CPP(R("cpp", "l:s") + r'''string out = "";
for (char ch : s) {
    if (!isdigit(ch)) {
        continue;
    }
    out += ch;
}
if (out == "") {
    cout << "none" << endl;
} else {
    cout << out << endl;
}'''), JAVA(R("java", "l:s") + r'''String out = "";
for (char ch : s.toCharArray()) {
    if (!Character.isDigit(ch)) {
        continue;
    }
    out += ch;
}
if (out.equals("")) {
    System.out.println("none");
} else {
    System.out.println(out);
}'''), JS(R("javascript", "l:s") + r'''let out = "";
for (const ch of s) {
    if (!(ch >= "0" && ch <= "9")) {
        continue;
    }
    out += ch;
}
if (out === "") {
    console.log("none");
} else {
    console.log(out);
}'''),
      hints={"c": ["isdigit(ch) is true for 0 to 9; skip other characters with continue.", "Copy each digit into out[k], and end out with '\\0'."],
             "cpp": ["isdigit(ch) is true for 0 to 9; skip other characters with continue.", "out += ch adds a char to the end of a string."],
             "java": ["Character.isDigit(ch) is true for 0 to 9; skip other characters with continue.", "out += ch adds a char to the end of a String."],
             "javascript": ["ch >= \"0\" && ch <= \"9\" is true for the digits; skip other characters with continue.", "out += ch adds a char to the end of the text."]}),
    P4("", r'''int k = 0;
int first = 0;
int second = 0;
READNUMS(n) {
    if (k == 0) {
        first = n;
    } else if (k == 1) {
        if (n > first) {
            second = first;
            first = n;
        } else {
            second = n;
        }
    } else if (n > first) {
        second = first;
        first = n;
    } else if (n > second) {
        second = n;
    }
    k++;
}
sayn(second);''', hints=["Keep the largest and the second largest so far; the first two numbers set them up.", "A new largest pushes the old largest down to second."],
       mistake="Forgetting the else if for second, so a number between first and second is ignored."),
]
