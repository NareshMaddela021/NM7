from kit import CPP, JAVA, JS, LANGS, P4, C, X, bug, ex4, predict, prog, reads

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def R(lang, spec):
    return reads(lang, spec) + "\n"


EACH = {
    "c": "To go through the letters of a text s: for (int i = 0; s[i] != '\\0'; i++) uses s[i]; every C text ends with the char '\\0'.",
    "cpp": "for (char ch : s) { ... } goes through the letters of a string s, one char at a time.",
    "java": "for (char ch : s.toCharArray()) { ... } goes through the letters of a String s, one char at a time.",
    "javascript": "for (const ch of s) { ... } goes through the letters of a text s, one at a time.",
}
LOOPVAR = {"c": "int i = 0", "cpp": "int i = 0", "java": "int i = 0", "javascript": "let i = 0"}
LEARN = {
    lang: [
        f"for ({LOOPVAR[lang]}; i < 5; i++) {{ ... }} repeats the block 5 times with i = 0, 1, 2, 3, 4. The three parts are: start, keep going while, step.",
        "i++ adds 1 to i. To count down, start high and use i--; to jump, use i += 2.",
        "i <= 10 includes 10; i < 10 stops at 9. Most counting mistakes are in this condition.",
        EACH[lang],
        "To add things up, set a total to 0 before the loop and add to it inside the braces. Lines after the closing brace run once, after the loop.",
    ]
    for lang in LANGS
}

EXAMPLE = ex4(r'''for (int i = 1; i < 4; i++) {
    sayf("Round %d", i);
}
int total = 0;
for (int n = 5; n <= 15; n += 5) {
    total += n;
}
sayf("Total: %d", total);''')

_P1 = ex4(r'''for (int i = 0; i < 3; i++) {
    sayn(i);
}''')
_P2 = ex4(r'''int s = 0;
for (int i = 1; i < 5; i++) {
    s += i;
}
sayn(s);''')
_P3 = ex4(r'''STR s = "abc";
FOREACH(ch, s) {
    sawf("%c", ch);
}''')
_B1 = ex4(r'''int total = 0;
for (int n = 1; n < 4; n++) {
    total += n;
    sayn(total);
}''')
_B2 = ex4(r'''for (int i = 10; i < 0; i--) {
    sayn(i);
}''')

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["1\n2\n3", "0\n1\n2", "0\n1\n2\n3", "3"], 1, "i starts at 0 and the loop stops when i < 3 is false, so 3 is never printed."),
        predict("What does this print?", _P2[lang], ["10", "15", "4", "1234"], 0, "i takes 1, 2, 3, 4 (not 5), and 1 + 2 + 3 + 4 = 10."),
        predict("What does this print?", _P3[lang], ["abc", "a\nb\nc", "a b c", "cba"], 0, "Each letter is printed with no new line after it."),
        bug("This should print the total once, after the loop. Which line has the bug?", _B1[lang], lines(lang, 1, 3, 4) + ["No bug"], 2,
            "The print is inside the braces, so it runs every time. Move it after the closing brace."),
        bug("This should print 10, 9, ..., 1. What is wrong?", _B2[lang],
            ["The condition must be i > 0; i < 0 is false from the start", "i cannot start at 10", "i-- must be i++", "Nothing is wrong"], 0,
            "The loop runs while the condition is true, and 10 < 0 is false at once, so nothing is printed."),
    ]
    for lang in LANGS
}

TOTAL0 = "Set total to 0 before the loop and add to it inside."

PROBLEMS = [
    P4("", r'''for (int i = 1; i <= 5; i++) {
    sayn(i);
}''', hints=["i <= 5 includes 5.", "The line inside the braces runs once for each i."], mistake="Writing i < 5, which stops at 4."),
    P4("", r'''for (int i = 0; i < 3; i++) {
    say("Practice makes progress");
}''', hints=["i < 3 with i starting at 0 runs the block 3 times.", "The loop variable i is not used here, and that is fine."],
       mistake="Putting a semicolon right after the for (...), which gives the loop an empty body."),
    X(C(r'''char word[] = "Nm7";
for (int i = 0; word[i] != '\0'; i++) {
    printf("%c\n", word[i]);
}'''), CPP(r'''string word = "Nm7";
for (char ch : word) {
    cout << ch << endl;
}'''), JAVA(r'''String word = "Nm7";
for (char ch : word.toCharArray()) {
    System.out.println(ch);
}'''), JS(r'''const word = "Nm7";
for (const ch of word) {
    console.log(ch);
}'''), hints={"c": ["word[i] is the letter at position i, starting at 0.", "Every C text ends with '\\0', so the loop stops there."],
              "*": ["A for loop can go through the letters of text.", "Each turn ch holds one letter."]},
      mistake={"c": "Printing word[i] with %s, which wants a whole text, not one char. Use %c.", "*": "Leaving out the quotes around Nm7, which looks for a variable named Nm7."}),
    P4("", r'''int total = 0;
for (int i = 1; i <= 10; i++) {
    total += i;
}
sayn(total);''', hints=["total starts at 0 before the loop.", "The last line is after the closing brace, so it runs once at the end."],
       mistake="Setting total = 0 inside the loop, which resets it every time."),
    P4("", r'''for (int i = 1; i <= 10; i++) {
    sayn(i);
}''', start=r'''for (int i = 1; i < 10; i++) {
    sayn(i);
}''', title="Fix the loop end", hints=["i < 10 stops before 10.", "Use <= to include 10."], mistake="Changing the start to 0, which prints 0 to 9 instead."),
    P4("", r'''int total = 0;
for (int i = 1; i <= 5; i++) {
    total += i;
}
sayn(total);''', start=r'''int total = 0;
for (int i = 1; i <= 5; i++) {
    total = 0;
    total += i;
}
sayn(total);''', hints=["Where is total set to 0?", "Set it once, before the loop starts."], mistake="Removing the line that sets total to 0 before the loop, so total has no starting value."),
    P4("", r'''for (int i = 1; i <= 3; i++) {
    sayn(i);
}
say("Done");''', start=r'''for (int i = 1; i <= 3; i++) {
    sayn(i);
    say("Done");
}''', title="Fix the braces", hints=["Lines inside the braces are inside the loop.", "Move the last line after the closing brace."],
       mistake="Removing the braces, which leaves only the first line in the loop by luck, not by design."),
    P4("", r'''for (int i = 5; i >= 1; i--) {
    sayn(i);
}''', start=r'''for (int i = 5; i <= 1; i--) {
    sayn(i);
}''', hints=["The loop runs while the condition is true. Is 5 <= 1 true?", "Counting down, keep going while i >= 1."],
       mistake="Writing i > 1, which stops at 2."),
    P4("", r'''for (int i = 2; i <= 10; i += 2) {
    sayn(i);
}''', start=r'''for (int i = 1; i <= 10; i++) {
    sayn(i);
}''', text="This program prints 1 to 10. Change it to print only the even numbers 2, 4, ..., 10 by changing the start and the step of the loop (not with an if).",
       hints=["i += 2 jumps by 2.", "Start at 2 and jump by 2."]),
    P4("i:n", r'''for (int i = 1; i <= 10; i++) {
    sayf("%d x %d = %d", n, i, n * i);
}''', hints=["Read n before the loop.", "Replace each 2 inside the loop with n."]),
    P4("i:n", r'''int total = 0;
for (int i = 1; i <= n; i++) {
    total += i;
}
sayn(total);''', hints=["Loop with i from 1 while i <= n.", TOTAL0], mistake="Writing i < n, which leaves out n itself."),
    P4("i:n", r'''int f = 1;
for (int i = 1; i <= n; i++) {
    f *= i;
}
sayn(f);''', hints=["Start with f = 1, not 0.", "Multiply f by each number from 1 to n."]),
    P4("w:word", r'''int count = 0;
FOREACH(ch, word) {
    if (INSTR("aeiou", ch)) {
        count++;
    }
}
sayn(count);''', hints={"c": ["Go through the word letter by letter.", "strchr(\"aeiou\", ch) != NULL is true when ch is a vowel."],
                        "cpp": ["Go through the word letter by letter.", "string(\"aeiou\").find(ch) != string::npos is true when ch is a vowel."],
                        "java": ["Go through the word letter by letter.", "\"aeiou\".indexOf(ch) >= 0 is true when ch is a vowel."],
                        "javascript": ["Go through the word letter by letter.", "\"aeiou\".includes(ch) is true when ch is a vowel."]}),
    P4("i:n", r'''for (int i = 3; i <= n; i += 3) {
    sayn(i);
}''', hints=["The loop can start at 3 and jump by 3.", "Keep going while i <= n to include n."], mistake="Writing i < n, which leaves out n when n itself is a multiple of 3."),
    X(C(R("c", "w:word") + r'''int n = strlen(word);
char rev[100];
for (int i = 0; i < n; i++) {
    rev[i] = word[n - 1 - i];
}
rev[n] = '\0';
printf("%s\n", rev);'''), CPP(R("cpp", "w:word") + r'''string rev = "";
for (char ch : word) {
    rev = ch + rev;
}
cout << rev << endl;'''), JAVA(R("java", "w:word") + r'''String rev = "";
for (char ch : word.toCharArray()) {
    rev = ch + rev;
}
System.out.println(rev);'''), JS(R("javascript", "w:word") + r'''let rev = "";
for (const ch of word) {
    rev = ch + rev;
}
console.log(rev);'''),
      hints={"c": ["The last letter is word[n - 1], where n = strlen(word).", "Copy word[n - 1 - i] into rev[i], and end rev with '\\0'."],
             "*": ["Start with an empty text \"\".", "Put each letter in front: rev = ch + rev."]},
      mistake={"c": "Forgetting rev[n] = '\\0', so printf runs on past the end of the word.", "*": "Writing rev = rev + ch, which builds the same word, not the reverse."},
      notes={"c": "A C text cannot grow by adding to its front, so the letters are copied into a new array from the back."}),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    sayf("%d %d", i, i * i);
}''', hints=["Loop from 1 to n.", "Print i, a space and i * i."]),
    P4("i:n", r'''int total = 0;
for (int i = 0; i < n; i++) {
    int x = READ();
    total += x;
}
sayf("%.2f", (double) total / n);''', own=True,
       text="Read n, then n whole numbers, one per line. Print their average with exactly 2 decimal places.",
       hints=["Read each number inside the loop.", "Divide the total by n after the loop, as decimals."],
       mistake="Dividing two whole numbers, which drops the part after the point: 4 / 3 gives 1.",
       notes={"*": "(double) total / n divides as decimals; total / n on two ints would drop the part after the point.",
              "javascript": "toFixed(2) always shows 2 decimal places, as in 20.00."}),
    P4("i:n", r'''int big = READ();
for (int i = 0; i < n - 1; i++) {
    int x = READ();
    if (x > big) {
        big = x;
    }
}
sayn(big);''', mut=(), text="Read n, then n whole numbers. Print the largest one, using a loop (not a ready-made max function)."),
    P4("l:s", r'''int count = 0;
FOREACH(ch, s) {
    if (ch >= '0' && ch <= '9') {
        count++;
    }
}
sayn(count);''', text="Read a line of text (it may be long) and print how many of its characters are digits, using a loop and comparing each character with '0' and '9'.",
       hints=["Loop over each character.", "ch >= '0' && ch <= '9' is true for the digits."], mistake="Counting the length of the text, which counts every character, not just digits."),
    P4("i:n", r'''int a = 0;
int b = 1;
for (int i = 0; i < n; i++) {
    sawf("%d ", a);
    int t = a + b;
    a = b;
    b = t;
}
say("");''', hints=["Keep the last two numbers in a and b.", "Each turn print a, then move on with a spare variable: t = a + b; a = b; b = t;"],
       mistake="Setting a = b before working out a + b, which loses the old a."),
    P4("i:base i:exp", r'''int result = 1;
for (int i = 0; i < exp; i++) {
    result *= base;
}
sayn(result);''', text="Read a base and an exponent (exponent 0 or more) and print base to that power using a loop that multiplies (not a ready-made power function)."),
    P4("i:n", r'''int even = 0;
int odd = 0;
for (int i = 0; i < n; i++) {
    int x = READ();
    if (x % 2 == 0) {
        even++;
    } else {
        odd++;
    }
}
sayf("Even: %d Odd: %d", even, odd);''', mistake="Counting the input n itself as one of the numbers."),
    P4("i:n", r'''bool prime = true;
for (int d = 2; d < n; d++) {
    if (n % d == 0) {
        prime = false;
    }
}
if (prime) {
    say("Prime");
} else {
    say("Not prime");
}''', hints={"*": ["Try every divisor d from 2 to n - 1.", "If any d divides n (n % d == 0), it is not prime."], "javascript": ["Try every divisor d from 2 to n - 1.", "If any d divides n (n % d === 0), it is not prime."]}),
    P4("i:n", r'''int total = 0;
for (int i = 0; i < n; i++) {
    int x = READ();
    total += x;
    sayn(total);
}'''),
    X(C(r'''int x;
while (scanf("%d", &x) == 1) {
    for (int i = 0; i < x; i++) {
        printf("*");
    }
    printf("\n");
}'''), CPP(r'''int x;
while (cin >> x) {
    cout << string(x, '*') << endl;
}'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String[] nums = sc.nextLine().trim().split(" ");
for (String x : nums) {
    System.out.println("*".repeat(Integer.parseInt(x)));
}'''), JS(r'''const lines = require("fs").readFileSync(0, "utf8").split("\n");
const nums = lines[0].trim().split(" ");
for (const x of nums) {
    console.log("*".repeat(Number(x)));
}'''),
      hints={"c": ["scanf gives 1 each time it reads a number, so the outer loop goes through all of them.", "An inner for loop prints x stars, then a new line."],
             "cpp": ["while (cin >> x) reads numbers until there are no more.", "string(x, '*') is x stars."],
             "java": ["sc.nextLine().trim().split(\" \") gives the numbers as text pieces.", "\"*\".repeat(n) repeats the star; Integer.parseInt turns the text into a number."],
             "javascript": ["lines[0].trim().split(\" \") gives the numbers as text pieces.", "\"*\".repeat(n) repeats the star; Number turns the text into a number."]},
      mistake={"c": "Forgetting the new line after each row, so all the stars end up on one line.", "cpp": "Forgetting the new line after each row, so all the stars end up on one line.",
               "java": "Repeating by the text piece instead of the number, which does not compile.", "javascript": "Leaving out the trim, so an extra space at the end gives an empty row."},
      notes={"c": "C cannot split a line into a list here, so scanf reads the numbers one at a time until there are no more.",
             "cpp": "cin >> x reads one number at a time, so there is no need to split the line."}),
]

# the times-table starter: the 2 table, reading nothing
_t = PROBLEMS[9]
_t["start"] = {lang: code for lang, code in zip(LANGS, prog("", r'''for (int i = 1; i <= 10; i++) {
    sayf("%d x %d = %d", 2, i, 2 * i);
}'''))}
