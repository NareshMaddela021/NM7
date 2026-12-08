from kit import CPP, JAVA, JS, LANGS, P4, C, X, bug, ex4, predict, reads

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def R(lang, spec):
    return reads(lang, spec) + "\n"


DIV = {
    "c": "With two ints, n / 10 drops the part after the point, so 1234 / 10 is 123: a handy way to remove the last digit (n % 10 is that digit).",
    "cpp": "With two ints, n / 10 drops the part after the point, so 1234 / 10 is 123: a handy way to remove the last digit (n % 10 is that digit).",
    "java": "With two ints, n / 10 drops the part after the point, so 1234 / 10 is 123: a handy way to remove the last digit (n % 10 is that digit).",
    "javascript": "n / 10 gives a decimal number in JavaScript; Math.trunc(n / 10) drops the part after the point, so 1234 becomes 123 (n % 10 is the last digit).",
}
LEARN = {
    lang: [
        "while (condition) { ... } repeats the block as long as the condition is true.",
        "Something inside the loop must change the condition, or the loop never ends.",
        "Use while when you do not know in advance how many times to repeat: until the user types 0, until a number becomes 1. while (true) with break; stops from inside.",
        DIV[lang],
        "If the program seems stuck, the condition probably never becomes false. The page stops it after 10 seconds.",
    ]
    for lang in LANGS
}

EXAMPLE = ex4(r'''int n = 5;
while (n > 0) {
    sayn(n);
    n--;
}
say("Go!");''')

_P1 = ex4(r'''int i = 1;
while (i < 4) {
    sayn(i);
    i++;
}''')
_P2 = ex4(r'''int n = 10;
while (n > 3) {
    n -= 4;
}
sayn(n);''')
_P3 = ex4(r'''int count = 0;
int n = 100;
while (n > 1) {
    n = IDIV(n, 10);
    count++;
}
sayn(count);''')
_B1 = ex4(r'''int i = 0;
while (i < 5) {
    sayn(i);
}''')
_B2 = ex4(r'''int i = 1;
while (i <= 5) {
    i++;
    sayn(i);
}''')

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["1\n2\n3", "1\n2\n3\n4", "0\n1\n2\n3", "4"], 0, "When i becomes 4, i < 4 is false and the loop stops before printing it."),
        predict("What does this print?", _P2[lang], ["2", "6", "-2", "3"], 0, "10 becomes 6, then 2; 2 > 3 is false, so the loop stops."),
        predict("What does this print?", _P3[lang], ["1", "2", "3", "100"], 1, "100 becomes 10, then 1; that is two turns."),
        bug("Why does this loop never end?", _B1[lang], ["i never changes inside the loop", "5 is too big", "Printing stops loops", "while needs a step"], 0,
            "Nothing in the block changes i, so i < 5 stays true forever."),
        bug("This should print 1 to 5. Which line has the bug?", _B2[lang], lines(lang, 1, 3) + [f"Lines {3 + OFF[lang]} and {4 + OFF[lang]} are in the wrong order", "No bug"], 2,
            "It adds 1 before printing, so it prints 2 to 6. Print first, then add."),
    ]
    for lang in LANGS
}

PROBLEMS = [
    P4("", r'''int i = 1;
while (i <= 5) {
    sayn(i);
    i++;
}''', hints=["i starts at 1 before the loop.", "i++ makes the loop move on."], mistake="Forgetting i++, so the loop never ends."),
    P4("", r'''double x = 100;
int steps = 0;
while (x >= 1) {
    x = x / 2;
    steps++;
}
sayn(steps);''', mistake="Making x an int; that also works here but drops the halves. Type it as shown."),
    P4("", r'''int total = 0;
int n = READ();
while (n != 0) {
    total += n;
    READI(n);
}
sayn(total);'''),
    P4("", r'''int n = 10;
while (n <= 50) {
    sayn(n);
    n += 10;
}''', start=r'''int n = 10;
while (n <= 50) {
    sayn(n);
}''', hints=["What changes n inside the loop?", "Add n += 10 inside the braces."], mistake="Putting n += 10 after the closing brace. It must be inside."),
    P4("", r'''int i = 1;
while (i <= 5) {
    sayn(i);
    i++;
}''', start=r'''int i = 1;
while (i < 5) {
    sayn(i);
    i++;
}''', hints=["When i is 5, is 5 < 5 true?", "Use <= to include 5."]),
    P4("", r'''int n = 5;
while (n > 0) {
    sayn(n);
    n--;
}''', start=r'''int n = 5;
while (n > 0) {
    n--;
    sayn(n);
}'''),
    P4("", r'''int i = 1;
while (i <= 10) {
    sayn(i);
    i += 3;
}''', start=r'''int i = 1;
while (i <= 10) {
    sayn(i);
    i++;
}''', hints=["Only the step changes.", "i += 3."]),
    P4("", r'''int count = 0;
word w = READ();
while (!(STREQ(w, "stop"))) {
    count++;
    READW(w);
}
sayn(count);''', start=r'''int count = 0;
int n = READ();
while (n != 0) {
    count++;
    READI(n);
}
sayn(count);''', hints=["Read words instead of numbers, both before the loop and inside it.", "Compare with \"stop\" instead of 0."],
       mistake="Still reading numbers, which fails on words."),
    P4("i:n", r'''int count = 0;
while (n > 0) {
    n = IDIV(n, 10);
    count++;
}
sayn(count);''', mut=("n",), hints={"*": ["With ints, n / 10 removes the last digit.", "Count how many times until n becomes 0."],
                                    "javascript": ["Math.trunc(n / 10) removes the last digit.", "Count how many times until n becomes 0."]},
       mistake={"*": "Making n a double, so n / 10 never reaches exactly 0.", "javascript": "Writing n = n / 10 without Math.trunc, which never reaches exactly 0."}),
    P4("i:n", r'''int s = 0;
while (n > 0) {
    s += n % 10;
    n = IDIV(n, 10);
}
sayn(s);''', mut=("n",), text="Read a whole number (0 or more) and print the sum of its digits using a while loop with % and division by 10.",
       hints={"*": ["n % 10 is the last digit.", "Add it, then drop it with n = n / 10."], "javascript": ["n % 10 is the last digit.", "Add it, then drop it with n = Math.trunc(n / 10)."]}),
    P4("i:n", r'''int rev = 0;
while (n > 0) {
    rev = rev * 10 + n % 10;
    n = IDIV(n, 10);
}
sayn(rev);''', mut=("n",)),
    P4("", r'''int secret = 7;
int tries = 0;
while (true) {
    int g = READ();
    tries++;
    if (g < secret) {
        say("Too low");
    } else if (g > secret) {
        say("Too high");
    } else {
        sayf("Correct in %d tries", tries);
        break;
    }
}''', hints=["while (true) repeats until break.", "Count every guess, including the right one."]),
    P4("i:n", r'''int steps = 0;
while (n != 1) {
    if (n % 2 == 0) {
        n = IDIV(n, 2);
    } else {
        n = 3 * n + 1;
    }
    steps++;
}
sayn(steps);''', mut=("n",), hints={"*": ["Loop while n != 1.", "With ints, n / 2 halves and stays a whole number."], "javascript": ["Loop while n !== 1.", "n is even here, so n / 2 is a whole number."]},
       mistake="Writing the odd step as 3 * (n + 1), which is a different number."),
    P4("i:amount i:target", r'''int years = 0;
while (amount < target) {
    amount *= 2;
    years++;
}
sayn(years);''', mut=("amount",)),
    P4("", r'''int tries = 0;
bool ok = false;
while (tries < 3) {
    word pw = READ();
    if (STREQ(pw, "open123")) {
        ok = true;
        break;
    }
    tries++;
}
if (ok) {
    say("Welcome");
} else {
    say("Locked");
}'''),
    P4("i:a i:b", r'''while (b != 0) {
    int t = a % b;
    a = b;
    b = t;
}
sayn(a);''', mut=("a", "b"), text="Read two whole numbers (1 or more) and print their greatest common divisor using Euclid's method: while b is not 0, the new a is b and the new b is a % b.",
       hints=["The loop ends when b becomes 0.", "Keep a % b in a spare variable before changing a: t = a % b; a = b; b = t;"],
       mistake="Writing a = b; and then b = a % b;, which uses the new a by mistake."),
    P4("", r'''int balance = 0;
while (true) {
    word c = READ();
    if (STREQ(c, "q")) {
        break;
    }
    if (STREQ(c, "a")) {
        balance += 10;
    } else if (STREQ(c, "s")) {
        balance -= 5;
    }
}
sayn(balance);''', hints=["Loop forever with while (true) and stop on q with break.", "Change the balance by the choice."]),
    P4("i:n", r'''int p = 1;
while (p < n) {
    p *= 2;
}
sayn(p);'''),
    P4("i:n", r'''while (n > 0) {
    sayn(n);
    n = IDIV(n, 2);
}''', mut=("n",), text="Read a whole number n and print n, then keep printing half of it (dropping any half) until it becomes 0 (do not print the 0).",
       hints={"*": ["Print first, then halve with n = n / 2.", "Stop when n is 0."], "javascript": ["Print first, then halve with n = Math.trunc(n / 2).", "Stop when n is 0."]}),
    P4("", r'''int total = 0;
int count = 0;
int n = READ();
while (n != -1) {
    total += n;
    count++;
    READI(n);
}
if (count == 0) {
    say("No numbers");
} else {
    sayf("%.2f", (double) total / count);
}''', own=True, text="Read whole numbers until `-1` (not counted). Print their average with exactly 2 decimal places, or `No numbers` if -1 came first.",
       mistake={"*": "Dividing when count is 0, which divides by zero.", "javascript": "Dividing when count is 0, which gives NaN."},
       notes={"*": "(double) total / count divides as decimals; with two ints the part after the point would be lost."}),
    P4("d:amount i:rate", r'''double goal = amount * 2;
int years = 0;
while (amount < goal) {
    amount += amount * rate / 100;
    years++;
}
sayn(years);''', mut=("amount",)),
    X(C(R("c", "i:n") + r'''char bits[40];
int k = 0;
while (n > 0) {
    bits[k] = '0' + n % 2;
    k++;
    n /= 2;
}
for (int i = k - 1; i >= 0; i--) {
    printf("%c", bits[i]);
}
printf("\n");'''), CPP(R("cpp", "i:n") + r'''string bits = "";
while (n > 0) {
    bits = to_string(n % 2) + bits;
    n /= 2;
}
cout << bits << endl;'''), JAVA(R("java", "i:n") + r'''String bits = "";
while (n > 0) {
    bits = (n % 2) + bits;
    n /= 2;
}
System.out.println(bits);'''), JS(R("javascript", "i:n").replace("const n", "let n") + r'''let bits = "";
while (n > 0) {
    bits = String(n % 2) + bits;
    n = Math.trunc(n / 2);
}
console.log(bits);'''),
      text="Read a whole number (1 or more) and print it in binary, using a while loop that takes remainders by 2 (not a ready-made function).",
      hints={"c": ["'0' + n % 2 is the char '0' or '1'.", "The remainders come out last digit first, so print the array backwards."],
             "*": ["n % 2 gives the last binary digit.", "Put each new digit in front of the text."]},
      mistake={"c": "Printing the bits in the order they were found, which gives the binary number backwards.", "*": "Adding the digits at the end, which gives the binary number backwards."},
      notes={"c": "A C text cannot grow at the front, so the bits are kept in an array and printed from the back."}),
    P4("i:n", r'''int original = n;
int rev = 0;
while (n > 0) {
    rev = rev * 10 + n % 10;
    n = IDIV(n, 10);
}
if (rev == original) {
    say("Yes");
} else {
    say("No");
}''', mut=("n",)),
    P4("i:secs", r'''while (secs > 0) {
    sayf("%d seconds left", secs);
    secs--;
}
say("Time up");''', mut=("secs",)),
    P4("i:n", r'''int k = 0;
int m = n;
while (m > 0) {
    k++;
    m = IDIV(m, 10);
}
int total = 0;
m = n;
while (m > 0) {
    int d = m % 10;
    int p = 1;
    for (int i = 0; i < k; i++) {
        p *= d;
    }
    total += p;
    m = IDIV(m, 10);
}
if (total == n) {
    say("Yes");
} else {
    say("No");
}''', hints=["Count the digits first with a loop that divides by 10.", "Work on a copy m so you can compare with n at the end; raise each digit to the power with a small loop."]),
]
