from kit import CPP, JAVA, JS, C, X, bug, predict, reads

LEARN = {
    "c": [
        "Maths operators: + add, - subtract, * multiply, / divide, % remainder. There is no power operator: pow(2, 5) from <math.h> gives a double.",
        "/ between two ints is whole division: 17 / 5 is 3. If one side is a double (17 / 5.0) the answer keeps its decimals.",
        "17 % 5 is 2, what is left over. With a negative number the remainder is negative too: -3 % 2 is -1.",
        "C follows the usual order: * / % before + -. Brackets go first of all.",
        "Short forms change a variable in place: x += 3 is x = x + 3 (also -=, *=, /=, %=), and x++ adds 1.",
    ],
    "cpp": [
        "Maths operators: + add, - subtract, * multiply, / divide, % remainder. There is no power operator: pow(2, 5) from <cmath> gives a double.",
        "/ between two ints is whole division: 17 / 5 is 3. If one side is a double (17 / 5.0) the answer keeps its decimals.",
        "17 % 5 is 2, what is left over. With a negative number the remainder is negative too: -3 % 2 is -1.",
        "C++ follows the usual order: * / % before + -. Brackets go first of all.",
        "Short forms change a variable in place: x += 3 is x = x + 3 (also -=, *=, /=, %=), and x++ adds 1.",
    ],
    "java": [
        "Maths operators: + add, - subtract, * multiply, / divide, % remainder. Powers use Math.pow(2, 5), which gives a double.",
        "/ between two ints is whole division: 17 / 5 is 3. If one side is a double (17 / 5.0) the answer keeps its decimals.",
        "17 % 5 is 2, what is left over. With a negative number the remainder is negative too: -3 % 2 is -1.",
        "Java follows the usual order: * / % before + -. Brackets go first of all.",
        "Short forms change a variable in place: x += 3 is x = x + 3 (also -=, *=, /=, %=), and x++ adds 1.",
    ],
    "javascript": [
        "Maths operators: + add, - subtract, * multiply, / divide, % remainder, ** power.",
        "/ always gives the exact answer: 17 / 5 is 3.4. Math.floor(17 / 5) gives the whole part, 3.",
        "17 % 5 is 2, what is left over. With a negative number the remainder is negative too: -3 % 2 is -1.",
        "JavaScript follows the usual order: ** first, then * / %, then + -. Brackets go first of all.",
        "Short forms change a variable in place: x += 3 is x = x + 3 (also -=, *=, /=), and x++ adds 1.",
    ],
}
EXAMPLE = {
    "c": C(r'''
printf("%d %d %d\n", 7 + 2, 7 - 2, 7 * 2);
printf("%d %d %.1f\n", 7 / 2, 7 % 2, 7 / 2.0);
printf("%.0f\n", pow(2, 5));
int x = 10;
x += 5;
printf("%d\n", x);
'''),
    "cpp": CPP(r'''
cout << 7 + 2 << " " << 7 - 2 << " " << 7 * 2 << endl;
cout << 7 / 2 << " " << 7 % 2 << " " << 7 / 2.0 << endl;
cout << pow(2, 5) << endl;
int x = 10;
x += 5;
cout << x << endl;
'''),
    "java": JAVA(r'''
System.out.println((7 + 2) + " " + (7 - 2) + " " + (7 * 2));
System.out.println(7 / 2 + " " + 7 % 2 + " " + 7 / 2.0);
System.out.println((int) Math.pow(2, 5));
int x = 10;
x += 5;
System.out.println(x);
'''),
    "javascript": JS(r'''
console.log(7 + 2, 7 - 2, 7 * 2);
console.log(7 / 2, Math.floor(7 / 2), 7 % 2);
console.log(2 ** 5);
let x = 10;
x += 5;
console.log(x);
'''),
}


def _cp(code5, code17, codex, avg, avg_line, pw, pw_opt, pw_why):
    return [
        predict("What does this print?", code5, ["20", "14", "24", "9"], 1, "* comes before +: 3 * 4 = 12, then 2 + 12 = 14."),
        predict("What does this print?", code17, ["3", "2", "3.4", "12"], 1, "17 = 3 x 5 + 2, so the remainder is 2."),
        predict("What does this print?", codex, ["10", "12", "14", "2"], 0, "4 * 3 = 12, then 12 - 2 = 10."),
        bug("This should print the average of 6 and 8, which is 7. Which line has the bug?", avg, avg_line, 2,
            "/ runs before +, so it works out 6 + 4 = 10. Write (a + b) / 2."),
        bug("This should print 8 (2 to the power 3). What is wrong?", pw, [pw_opt, "It needs brackets", "3 must come first", "Nothing is wrong"], 0, pw_why),
    ]


CHECKPOINT = {
    "c": _cp(C(r'''printf("%d\n", 2 + 3 * 4);'''), C(r'''printf("%d\n", 17 % 5);'''), C(r'''int x = 4;
x *= 3;
x -= 2;
printf("%d\n", x);'''), C(r'''int a = 6;
int b = 8;
printf("%d\n", a + b / 2);'''), ["Line 4", "Line 5", "Line 6", "No bug"], C(r'''printf("%d\n", 2 ^ 3);'''),
        "^ is not power in C; use pow(2, 3)", "In C, ^ is a different operator (it gives 1 here). pow from <math.h> raises to a power."),
    "cpp": _cp(CPP(r'''cout << 2 + 3 * 4 << endl;'''), CPP(r'''cout << 17 % 5 << endl;'''), CPP(r'''int x = 4;
x *= 3;
x -= 2;
cout << x << endl;'''), CPP(r'''int a = 6;
int b = 8;
cout << a + b / 2 << endl;'''), ["Line 5", "Line 6", "Line 7", "No bug"], CPP(r'''cout << (2 ^ 3) << endl;'''),
        "^ is not power in C++; use pow(2, 3)", "In C++, ^ is a different operator (it gives 1 here). pow from <cmath> raises to a power."),
    "java": _cp(JAVA(r'''System.out.println(2 + 3 * 4);'''), JAVA(r'''System.out.println(17 % 5);'''), JAVA(r'''int x = 4;
x *= 3;
x -= 2;
System.out.println(x);'''), JAVA(r'''int a = 6;
int b = 8;
System.out.println(a + b / 2);'''), ["Line 3", "Line 4", "Line 5", "No bug"], JAVA(r'''System.out.println(2 ^ 3);'''),
        "^ is not power in Java; use Math.pow(2, 3)", "In Java, ^ is a different operator (it gives 1 here). Math.pow raises to a power."),
    "javascript": _cp(JS(r'''console.log(2 + 3 * 4);'''), JS(r'''console.log(17 % 5);'''), JS(r'''let x = 4;
x *= 3;
x -= 2;
console.log(x);'''), JS(r'''const a = 6;
const b = 8;
console.log(a + b / 2);'''), ["Line 1", "Line 2", "Line 3", "No bug"], JS(r'''console.log(2 ^ 3);'''),
        "^ is not power in JavaScript; use **", "In JavaScript ** is power. ^ is a different operator and gives 1 here."),
}


def R(lang, spec):
    return reads(lang, spec) + "\n"


FLOOR = {"*": "/ between two ints is whole division: it drops what is left over.", "javascript": "Math.floor(a / b) gives the whole part of a division."}

PROBLEMS = [
    X(C(r'''printf("%d\n", 12 + 4);
printf("%d\n", 12 - 4);
printf("%d\n", 12 * 4);
printf("%d\n", 12 / 4);'''), CPP(r'''cout << 12 + 4 << endl;
cout << 12 - 4 << endl;
cout << 12 * 4 << endl;
cout << 12 / 4 << endl;'''), JAVA(r'''System.out.println(12 + 4);
System.out.println(12 - 4);
System.out.println(12 * 4);
System.out.println(12 / 4);'''), JS(r'''console.log(12 + 4);
console.log(12 - 4);
console.log(12 * 4);
console.log(12 / 4);'''),
      text="Type this program. It prints the results of four basic operations.",
      hints=["* is multiply and / is divide.", "12 / 4 is 3."], mistake="Using x for multiply. The multiply sign is *.", own=True),
    X(C(r'''printf("%d\n", 30 / 7);
printf("%d\n", 30 % 7);'''), CPP(r'''cout << 30 / 7 << endl;
cout << 30 % 7 << endl;'''), JAVA(r'''System.out.println(30 / 7);
System.out.println(30 % 7);'''), JS(r'''console.log(Math.floor(30 / 7));
console.log(30 % 7);'''),
      hints={"*": ["/ between two ints gives the whole part.", "% gives the remainder."], "javascript": ["Math.floor(30 / 7) gives the whole part.", "% gives the remainder."]},
      mistake={"*": "Mixing up / and %. / is how many fit; % is what is left.", "javascript": "Leaving out Math.floor: 30 / 7 is 4.285714285714286."}),
    X(C(r'''printf("%d\n", (int) pow(3, 2));
printf("%d\n", (int) pow(2, 10));
printf("%d\n", (int) pow(10, 0));'''), CPP(r'''cout << pow(3, 2) << endl;
cout << pow(2, 10) << endl;
cout << pow(10, 0) << endl;'''), JAVA(r'''System.out.println((int) Math.pow(3, 2));
System.out.println((int) Math.pow(2, 10));
System.out.println((int) Math.pow(10, 0));'''), JS(r'''console.log(3 ** 2);
console.log(2 ** 10);
console.log(10 ** 0);'''),
      text={"c": "Type this program. pow(a, b) from <math.h> raises a to the power b; it gives a double, so (int) turns it into a whole number for %d.",
            "cpp": "Type this program. pow(a, b) from <cmath> raises a to the power b.",
            "java": "Type this program. Math.pow(a, b) raises a to the power b; it gives a double, so (int) turns it into a whole number.",
            "javascript": "Type this program. ** raises a number to a power."},
      hints={"*": ["pow(3, 2) means 3 times 3.", "Any number to the power 0 is 1."], "javascript": ["3 ** 2 means 3 times 3.", "Any number to the power 0 is 1."]},
      mistake={"*": "Writing 3 ^ 2. ^ is not the power operator; it gives a different answer.", "javascript": "Writing 3 ^ 2. In JavaScript the power operator is **."}),
    X(C(r'''int x = 10;
x += 5;
x -= 3;
x *= 2;
printf("%d\n", x);'''), CPP(r'''int x = 10;
x += 5;
x -= 3;
x *= 2;
cout << x << endl;'''), JAVA(r'''int x = 10;
x += 5;
x -= 3;
x *= 2;
System.out.println(x);'''), JS(r'''let x = 10;
x += 5;
x -= 3;
x *= 2;
console.log(x);'''),
      mistake="Writing x =+ 5. That sets x to +5 instead of adding 5."),
    X(C(r'''int a = 10;
int b = 20;
printf("%.1f\n", (a + b) / 2.0);'''), CPP(r'''int a = 10;
int b = 20;
cout << (a + b) / 2.0 << endl;'''), JAVA(r'''int a = 10;
int b = 20;
System.out.println((a + b) / 2.0);'''), JS(r'''const a = 10;
const b = 20;
console.log((a + b) / 2);'''),
      start=[("(a + b) / 2", "a + b / 2")],
      text={"c": "This program should print the average of 10 and 20, which is `15.0`. It prints `20.0`. Fix it.",
            "java": "This program should print the average of 10 and 20, which is `15.0`. It prints `20.0`. Fix it.",
            "cpp": "This program should print the average of 10 and 20, which is `15`. It prints `20`. Fix it.",
            "javascript": "This program should print the average of 10 and 20, which is `15`. It prints `20`. Fix it."},
      own={"cpp": True, "javascript": True}),
    X(C(r'''printf("%d\n", (int) pow(10, 3));'''), CPP(r'''cout << pow(10, 3) << endl;'''), JAVA(r'''System.out.println((int) Math.pow(10, 3));'''), JS(r'''console.log(10 ** 3);'''),
      start={"c": C(r'''printf("%d\n", 10 ^ 3);'''), "cpp": CPP(r'''cout << (10 ^ 3) << endl;'''), "java": JAVA(r'''System.out.println(10 ^ 3);'''), "javascript": JS(r'''console.log(10 ^ 3);''')},
      hints={"c": ["^ is not the power operator in C (it prints 9 here).", "Use pow(10, 3) and turn it into an int for %d."],
             "cpp": ["^ is not the power operator in C++ (it prints 9 here).", "Use pow(10, 3) from <cmath>."],
             "java": ["^ is not the power operator in Java (it prints 9 here).", "Use Math.pow(10, 3) and turn it into an int."],
             "javascript": ["^ is not the power operator in JavaScript (it prints 9 here).", "Use two stars: **."]},
      mistake="Writing 10 * 3, which multiplies and gives 30."),
    X(C(r'''printf("%d\n", 25 % 2);'''), CPP(r'''cout << 25 % 2 << endl;'''), JAVA(r'''System.out.println(25 % 2);'''), JS(r'''console.log(25 % 2);'''),
      start=[("25 % 2", "25 / 2")],
      mistake="Writing 25 - 2, which takes away instead of giving what is left over."),
    X(C(R("c", "i:n") + r'''printf("%d\n", n * 3);'''), CPP(R("cpp", "i:n") + r'''cout << n * 3 << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println(n * 3);'''), JS(R("javascript", "i:n") + r'''console.log(n * 3);'''),
      start=[("n * 3", "n * 2")]),
    X(C(R("c", "i:n") + r'''printf("%d\n", n % 10);'''), CPP(R("cpp", "i:n") + r'''cout << n % 10 << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println(n % 10);'''), JS(R("javascript", "i:n") + r'''console.log(n % 10);'''),
      mistake={"*": "Using n / 10, which removes the last digit instead of giving it.", "javascript": "Using Math.floor(n / 10), which removes the last digit instead of giving it."}),
    X(C(R("c", "i:n") + r'''printf("%d\n", n / 10);'''), CPP(R("cpp", "i:n") + r'''cout << n / 10 << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println(n / 10);'''), JS(R("javascript", "i:n") + r'''console.log(Math.floor(n / 10));'''),
      hints={"*": ["Whole division by 10 drops the last digit.", "n / 10 with an int n is whole division."], "javascript": ["Dividing by 10 and dropping the decimals removes the last digit.", "Use Math.floor(n / 10)."]},
      mistake={"*": "Making n a double, so n / 10 gives 35.7 instead of 35.", "javascript": "Using n / 10 alone, which gives 35.7 instead of 35."}),
    X(C(R("c", "w:word i:times") + r'''for (int i = 0; i < times; i++) {
    printf("%s", word);
}
printf("\n");'''), CPP(R("cpp", "w:word i:times") + r'''string out = "";
for (int i = 0; i < times; i++) {
    out += word;
}
cout << out << endl;'''), JAVA(R("java", "w:word i:times") + r'''System.out.println(word.repeat(times));'''), JS(R("javascript", "w:word i:times") + r'''console.log(word.repeat(times));'''),
      hints={"c": ["C has no operator that repeats text. A for loop can print the word again and again.", "Print a new line once, after the loop."],
             "cpp": ["C++ has no operator that repeats a string. Add the word to a result in a for loop.", "out += word adds the word to the end of out."],
             "java": ["Strings have a repeat method: \"ha\".repeat(3) is \"hahaha\".", "Read the word, then the number with nextInt()."],
             "javascript": ["Strings have a repeat method: \"ha\".repeat(3) is \"hahaha\".", "Convert the second line with Number()."]},
      mistake={"*": "Printing a space or a new line after each word. The words must touch.", "javascript": "Forgetting Number() on the count: repeat needs a number."},
      notes={"c": "C cannot repeat text with an operator, so this uses a for loop (loops come later in the course).",
             "cpp": "C++ cannot repeat a string with *, so this uses a for loop and +=. string(3, 'a') repeats a single char only."}),
    X(C(R("c", "i:r") + r'''printf("%.2f\n", 3.14159 * r * r);'''), CPP(R("cpp", "i:r") + r'''cout << fixed << setprecision(2) << 3.14159 * r * r << endl;'''),
      JAVA(R("java", "i:r") + r'''System.out.printf("%.2f%n", 3.14159 * r * r);'''), JS(R("javascript", "i:r") + r'''console.log((3.14159 * r * r).toFixed(2));'''),
      text="Read the radius of a circle (a whole number) and print its area with 2 digits after the point, using 3.14159 for pi.",
      hints={"c": ["Area is pi times r squared: 3.14159 * r * r.", "%.2f prints 2 digits after the point."],
             "cpp": ["Area is pi times r squared: 3.14159 * r * r.", "fixed << setprecision(2) prints 2 digits after the point."],
             "java": ["Area is pi times r squared: 3.14159 * r * r.", "System.out.printf(\"%.2f%n\", area) prints 2 digits after the point."],
             "javascript": ["Area is pi times r squared: 3.14159 * r * r (or r ** 2).", "toFixed(2) gives 2 digits after the point."]},
      mistake="Squaring pi as well: (3.14159 * r) * (3.14159 * r)."),
    X(C(R("c", "i:total i:friends") + r'''printf("Each: %d Left: %d\n", total / friends, total % friends);'''),
      CPP(R("cpp", "i:total i:friends") + r'''cout << "Each: " << total / friends << " Left: " << total % friends << endl;'''),
      JAVA(R("java", "i:total i:friends") + r'''System.out.println("Each: " + total / friends + " Left: " + total % friends);'''),
      JS(R("javascript", "i:total i:friends") + r'''console.log("Each:", Math.floor(total / friends), "Left:", total % friends);'''),
      hints={"*": ["total / friends gives each share (whole division); % gives what is left.", "100 / 3 is 33 and 100 % 3 is 1."],
             "javascript": ["Math.floor(total / friends) gives each share; % gives what is left.", "Math.floor(100 / 3) is 33 and 100 % 3 is 1."]},
      mistake={"*": "Using doubles, which gives 33.333... instead of a whole number of rupees.", "javascript": "Leaving out Math.floor, which gives 33.333... instead of a whole number of rupees."}),
    X(C(R("c", "i:c") + r'''printf("%.1f\n", c * 9 / 5.0 + 32);'''), CPP(R("cpp", "i:c") + r'''cout << c * 9 / 5.0 + 32 << endl;'''),
      JAVA(R("java", "i:c") + r'''System.out.println(c * 9 / 5.0 + 32);'''), JS(R("javascript", "i:c") + r'''console.log(c * 9 / 5 + 32);'''),
      text={"c": "Read a temperature in Celsius (a whole number) and print it in Fahrenheit with one digit after the point, using F = C * 9 / 5 + 32. Divide by 5.0 so the decimals are kept.",
            "java": "Read a temperature in Celsius (a whole number) and print it in Fahrenheit, using F = C * 9 / 5 + 32. Divide by 5.0 so the decimals are kept.",
            "cpp": "Read a temperature in Celsius (a whole number) and print it in Fahrenheit, using F = C * 9 / 5 + 32. Divide by 5.0 so the decimals are kept.",
            "javascript": "Read a temperature in Celsius (a whole number) and print it in Fahrenheit, using F = C * 9 / 5 + 32."},
      hints={"*": ["c * 9 / 5 with ints drops the decimals: 37 * 9 / 5 is 66, not 66.6.", "Multiply and divide happen before adding 32."], "javascript": ["Follow the formula exactly.", "Multiply and divide happen before adding 32."]},
      own={"cpp": True, "javascript": True}),
    X(C(r'''int n = 10;
n -= 2;
n -= 2;
n -= 2;
printf("%d\n", n);'''), CPP(r'''int n = 10;
n -= 2;
n -= 2;
n -= 2;
cout << n << endl;'''), JAVA(r'''int n = 10;
n -= 2;
n -= 2;
n -= 2;
System.out.println(n);'''), JS(r'''let n = 10;
n -= 2;
n -= 2;
n -= 2;
console.log(n);'''),
      start=[("n -= 2;", "n -= 1;"), ("n -= 2;", "n -= 1;"), ("n -= 2;", "n -= 1;")],
      text="This program starts with `n = 10`, takes away 1 three times with `n -= 1` and prints `7`. Change only the three update lines so the program takes away 2 each time and prints `4`."),
    X(C(R("c", "i:n") + r'''int a = n / 100;
int b = n / 10 % 10;
int c = n % 10;
printf("%d\n", a + b + c);'''), CPP(R("cpp", "i:n") + r'''int a = n / 100;
int b = n / 10 % 10;
int c = n % 10;
cout << a + b + c << endl;'''), JAVA(R("java", "i:n") + r'''int a = n / 100;
int b = n / 10 % 10;
int c = n % 10;
System.out.println(a + b + c);'''), JS(R("javascript", "i:n") + r'''const a = Math.floor(n / 100);
const b = Math.floor(n / 10) % 10;
const c = n % 10;
console.log(a + b + c);'''),
      text={"*": "Read a 3-digit whole number like `482` and print the sum of its digits (`4 + 8 + 2 = 14`). Use whole division `/` and `%`.",
            "javascript": "Read a 3-digit whole number like `482` and print the sum of its digits (`4 + 8 + 2 = 14`). Use `Math.floor` and `%`."},
      hints={"*": ["n / 100 is the first digit and n % 10 is the last.", "The middle digit is n / 10 % 10."],
             "javascript": ["Math.floor(n / 100) is the first digit and n % 10 is the last.", "The middle digit is Math.floor(n / 10) % 10."]}),
    X(C(R("c", "i:total") + r'''int h = total / 3600;
int m = total % 3600 / 60;
int s = total % 60;
printf("%d:%d:%d\n", h, m, s);'''), CPP(R("cpp", "i:total") + r'''int h = total / 3600;
int m = total % 3600 / 60;
int s = total % 60;
cout << h << ":" << m << ":" << s << endl;'''), JAVA(R("java", "i:total") + r'''int h = total / 3600;
int m = total % 3600 / 60;
int s = total % 60;
System.out.println(h + ":" + m + ":" + s);'''), JS(R("javascript", "i:total") + r'''const h = Math.floor(total / 3600);
const m = Math.floor(total % 3600 / 60);
const s = total % 60;
console.log(h + ":" + m + ":" + s);'''),
      mistake={"*": "Using total / 60 for the minutes, which counts the minutes in the hours as well.", "javascript": "Using Math.floor(total / 60) for the minutes, which counts the minutes in the hours as well."}),
    X(C(R("c", "i:p i:r i:t") + r'''printf("%.1f\n", p * r * t / 100.0);'''), CPP(R("cpp", "i:p i:r i:t") + r'''cout << p * r * t / 100.0 << endl;'''),
      JAVA(R("java", "i:p i:r i:t") + r'''System.out.println(p * r * t / 100.0);'''), JS(R("javascript", "i:p i:r i:t") + r'''console.log(p * r * t / 100);'''),
      text={"c": "Read the principal, rate (percent per year) and years, all whole numbers on separate lines. Print the simple interest, P * R * T / 100, with one digit after the point.",
            "*": "Read the principal, rate (percent per year) and years, all whole numbers on separate lines. Print the simple interest, P * R * T / 100."},
      mistake={"*": "Dividing by 100 with whole division, which can lose the decimal part. Divide by 100.0.", "javascript": "Dividing by 100 before multiplying is fine here, but forgetting one of the three numbers is not."},
      own={"cpp": True, "javascript": True}),
    X(C(R("c", "i:n") + r'''printf("%d\n", (n % 2 + 2) % 2);'''), CPP(R("cpp", "i:n") + r'''cout << (n % 2 + 2) % 2 << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println((n % 2 + 2) % 2);'''), JS(R("javascript", "i:n") + r'''console.log((n % 2 + 2) % 2);'''),
      text="Read a whole number and print `0` if it is even or `1` if it is odd, using only `%` (no if). Careful: the number can be negative, and -3 % 2 is -1 here, so make the answer 0 or 1 anyway.",
      hints=["Even numbers leave no remainder when divided by 2.", "(n % 2 + 2) % 2 turns -1 into 1 and leaves 0 and 1 as they are."],
      mistake="Printing n % 2 alone. For -3 it prints -1, not 1.",
      notes="Unlike some languages, the remainder here has the sign of the left number: -3 % 2 is -1. Adding 2 and taking % 2 again fixes that."),
    X(C(R("c", "i:price i:d") + r'''printf("%.1f\n", price - price * d / 100.0);'''), CPP(R("cpp", "i:price i:d") + r'''cout << price - price * d / 100.0 << endl;'''),
      JAVA(R("java", "i:price i:d") + r'''System.out.println(price - price * d / 100.0);'''), JS(R("javascript", "i:price i:d") + r'''console.log(price - price * d / 100);'''),
      text={"c": "Read a price and a discount percent (whole numbers). Print the price after the discount with one digit after the point, using price - price * discount / 100.0.",
            "java": "Read a price and a discount percent (whole numbers). Print the price after the discount as a double, using price - price * discount / 100.0.",
            "*": "Read a price and a discount percent (whole numbers). Print the price after the discount, using price - price * discount / 100."},
      own={"cpp": True, "javascript": True}),
    X(C(R("c", "i:n") + r'''printf("%.0f\n", pow(2, n));'''), CPP(R("cpp", "i:n") + r'''cout << fixed << setprecision(0) << pow(2, n) << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println(BigInteger.TWO.pow(n));'''), JS(R("javascript", "i:n") + r'''console.log(String(2n ** BigInt(n)));'''),
      text={"c": "Read a whole number n (up to 100) and print 2 to the power n, with every digit. An int cannot hold 2 to the power 100, but pow gives a double, and a power of 2 is stored exactly in a double: print it with %.0f.",
            "cpp": "Read a whole number n (up to 100) and print 2 to the power n, with every digit. An int cannot hold 2 to the power 100, but pow gives a double, and a power of 2 is stored exactly in a double: print it with fixed and setprecision(0).",
            "java": "Read a whole number n (up to 100) and print 2 to the power n, with every digit. A long cannot hold 2 to the power 100: use BigInteger, which holds whole numbers of any size.",
            "javascript": "Read a whole number n (up to 100) and print 2 to the power n, with every digit. Normal numbers lose digits past 2 to the power 53: use BigInt (2n ** BigInt(n))."},
      hints={"c": ["pow(2, n) gives 2 to the power n as a double.", "%.0f prints a double with no digits after the point."],
             "cpp": ["pow(2, n) gives 2 to the power n as a double.", "fixed << setprecision(0) prints it with no digits after the point."],
             "java": ["BigInteger.TWO is 2 as a BigInteger.", "BigInteger.TWO.pow(n) raises it to the power n."],
             "javascript": ["2n is 2 as a BigInt, and BigInt(n) turns n into one.", "String(...) prints it without the n at the end."]},
      mistake={"*": "Using an int or a long, which overflows past 2 to the power 63 and prints a wrong number.", "javascript": "Using 2 ** n with normal numbers: 2 ** 100 prints as 1.2676506002282294e+30."},
      notes={"java": "BigInteger (java.math) holds whole numbers of any size. Its methods replace the operators: pow, add, multiply.",
             "javascript": "A BigInt is written with n at the end: 2n. console.log would print 1024n, so String() leaves the n out.",
             "c": "Only powers of 2 (and other small whole numbers) are exact in a double; most big numbers lose digits."}),
    X(C(R("c", "d:d d:t") + r'''printf("%.1f\n", d / t);'''), CPP(R("cpp", "d:d d:t") + r'''cout << fixed << setprecision(1) << d / t << endl;'''),
      JAVA(R("java", "d:d d:t") + r'''System.out.printf("%.1f%n", d / t);'''), JS(R("javascript", "d:d d:t") + r'''console.log((d / t).toFixed(1));'''),
      text="Read a distance in km and a time in hours (both may have a point, like `150.5`). Print the speed in km per hour with 1 digit after the point.",
      hints={"c": ["Speed is distance divided by time.", "Read doubles with %lf and print with %.1f."], "cpp": ["Speed is distance divided by time.", "Use doubles, and fixed << setprecision(1) to print."],
             "java": ["Speed is distance divided by time.", "Read with sc.nextDouble() and print with printf(\"%.1f%n\", ...)."], "javascript": ["Speed is distance divided by time.", "toFixed(1) shows 1 digit after the point."]},
      mistake="Reading the numbers as ints, which fails or loses the part after the point.",
      notes={"java": "Java's printf rounds a value exactly halfway up (50.25 shows 50.3).", "javascript": "toFixed rounds a value exactly halfway up (50.25 shows 50.3)."},
      own={"java": True, "javascript": True}),
    X(C(R("c", "i:n") + r'''printf("%d %d %d %d\n", n / 1000, n / 100 % 10, n / 10 % 10, n % 10);'''),
      CPP(R("cpp", "i:n") + r'''cout << n / 1000 << " " << n / 100 % 10 << " " << n / 10 % 10 << " " << n % 10 << endl;'''),
      JAVA(R("java", "i:n") + r'''System.out.println(n / 1000 + " " + n / 100 % 10 + " " + n / 10 % 10 + " " + n % 10);'''),
      JS(R("javascript", "i:n") + r'''console.log(Math.floor(n / 1000), Math.floor(n / 100) % 10, Math.floor(n / 10) % 10, n % 10);'''),
      hints={"*": ["n / 1000 gives the thousands.", "For the others, divide and then take % 10."], "javascript": ["Math.floor(n / 1000) gives the thousands.", "For the others, divide, drop the decimals, then take % 10."]},
      mistake="Forgetting % 10 for the hundreds, so 4072 / 100 gives 40 instead of 0."),
    X(C(R("c", "i:a i:b") + r'''a = a + b;
b = a - b;
a = a - b;
printf("%d %d\n", a, b);'''), CPP(R("cpp", "i:a i:b") + r'''a = a + b;
b = a - b;
a = a - b;
cout << a << " " << b << endl;'''), JAVA(R("java", "i:a i:b") + r'''a = a + b;
b = a - b;
a = a - b;
System.out.println(a + " " + b);'''), JS(reads("javascript", "i:a i:b").replace("const", "let") + "\n" + r'''a = a + b;
b = a - b;
a = a - b;
console.log(a, b);'''),
      text="Read two whole numbers on two lines into `a` and `b`. Swap them using only + and - (no third variable). Print `a` then `b` on one line."),
    X(C(R("c", "i:h i:m i:add") + r'''int total = h * 60 + m + add;
printf("%d %d\n", total / 60 % 24, total % 60);'''), CPP(R("cpp", "i:h i:m i:add") + r'''int total = h * 60 + m + add;
cout << total / 60 % 24 << " " << total % 60 << endl;'''), JAVA(R("java", "i:h i:m i:add") + r'''int total = h * 60 + m + add;
System.out.println(total / 60 % 24 + " " + total % 60);'''), JS(R("javascript", "i:h i:m i:add") + r'''const total = h * 60 + m + add;
console.log(Math.floor(total / 60) % 24, total % 60);'''),
      hints={"*": ["Turn everything into minutes since midnight first.", "Hours are total / 60 % 24 and minutes are total % 60."],
             "javascript": ["Turn everything into minutes since midnight first.", "Hours are Math.floor(total / 60) % 24 and minutes are total % 60."]}),
]
