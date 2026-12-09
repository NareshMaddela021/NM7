from kit import CPP, JAVA, JS, C, X, bug, predict, reads


def tf(text):
    """The same task text in each language: {T} / {F} become 1 / 0 in C and true / false elsewhere."""
    out = {}
    for lang in ("c", "cpp", "java", "javascript"):
        t, f = ("1", "0") if lang == "c" else ("true", "false")
        out[lang] = text.replace("{T}", t).replace("{F}", f)
    return out


def R(lang, spec):
    return reads(lang, spec) + "\n"


def show(lang, expr):
    """Prints a condition: 1 / 0 in C, true / false elsewhere."""
    return {"c": f'printf("%d\\n", {expr});', "cpp": f"cout << boolalpha << ({expr}) << endl;",
            "java": f"System.out.println({expr});", "javascript": f"console.log({expr});"}[lang]  # fmt: skip


def same(spec, exprs, **kw):
    """A problem whose four programs only read numbers and print one condition (exprs: one per language or one for all)."""
    code = {}
    for lang in ("c", "cpp", "java", "javascript"):
        e = exprs.get(lang, exprs.get("*")) if isinstance(exprs, dict) else exprs
        code[lang] = (R(lang, spec) if spec else "") + show(lang, e)
    return X(C(code["c"]), CPP(code["cpp"]), JAVA(code["java"]), JS(code["javascript"]), own=True, **kw)


LEARN = {
    "c": [
        "A comparison gives 1 for true and 0 for false: == equal, != not equal, <, >, <=, >=.",
        "One = stores a value; two == compare. x == 5 asks 'is x 5?'.",
        "&& (and) is true only when both sides are true; || (or) when at least one is; ! (not) flips it.",
        "1 <= x <= 10 does not check a range in C. Write 1 <= x && x <= 10.",
        "Compare text with strcmp(a, b) == 0, not with ==. A single char compares with ==: c == 'y'.",
    ],
    "cpp": [
        "A comparison gives a bool: == equal, != not equal, <, >, <=, >=. cout prints it as 1 or 0, or true or false after boolalpha.",
        "One = stores a value; two == compare. x == 5 asks 'is x 5?'.",
        "&& (and) is true only when both sides are true; || (or) when at least one is; ! (not) flips it.",
        "1 <= x <= 10 does not check a range in C++. Write 1 <= x && x <= 10.",
        "Two strings compare with ==, letter by letter and case-sensitive: \"a\" == \"A\" is false.",
    ],
    "java": [
        "A comparison gives a boolean, true or false: == equal, != not equal, <, >, <=, >=.",
        "One = stores a value; two == compare. x == 5 asks 'is x 5?'.",
        "&& (and) is true only when both sides are true; || (or) when at least one is; ! (not) flips it.",
        "Write a range as 1 <= x && x <= 10 (1 <= x <= 10 does not compile).",
        "Compare Strings with a.equals(b) (or equalsIgnoreCase), not ==. A single char compares with ==.",
    ],
    "javascript": [
        "A comparison gives true or false: === equal, !== not equal, <, >, <=, >=.",
        "One = stores a value; === compares. (== also compares, but turns types into each other first: \"5\" == 5 is true. Use ===.)",
        "&& (and) is true only when both sides are true; || (or) when at least one is; ! (not) flips it.",
        "Write a range as 1 <= x && x <= 10.",
        "Text compares letter by letter and is case-sensitive: \"a\" === \"A\" is false.",
    ],
}
EXAMPLE = {
    "c": C(r'''
int age = 20;
printf("%d\n", age >= 18);
printf("%d\n", age == 21);
printf("%d\n", age > 10 && age < 30);
printf("%d\n", !(age > 18));
'''),
    "cpp": CPP(r'''
int age = 20;
cout << boolalpha;
cout << (age >= 18) << endl;
cout << (age == 21) << endl;
cout << (age > 10 && age < 30) << endl;
cout << !(age > 18) << endl;
'''),
    "java": JAVA(r'''
int age = 20;
System.out.println(age >= 18);
System.out.println(age == 21);
System.out.println(age > 10 && age < 30);
System.out.println(!(age > 18));
System.out.println("cat".equals("Cat"));
'''),
    "javascript": JS(r'''
const age = 20;
console.log(age >= 18);
console.log(age === 21);
console.log(age > 10 && age < 30);
console.log(!(age > 18));
console.log("cat" === "Cat");
'''),
}


def _cp(lang, a, o, s, sopts, st, eq, rng, rlines):
    T, F = ("1", "0") if lang == "c" else ("true", "false")
    return [
        predict("What does this print?", a, [T, F, "5", "An error"], 1, "Both sides must be true for and, and 2 > 4 is not."),
        predict("What does this print?", o, [T, F, "3", "An error"], 0, "For or, one true side is enough: 5 > 3 is true."),
        predict("What does this print?", s, sopts, 1, st),
        bug("x is 7. This should print whether x is 4. Why does it print 4?", eq, ["= stores 4 in x; to compare use ==" if lang != "javascript" else "= stores 4 in x; to compare use ===",
                                                                            "x must be text", "The brackets are wrong", "4 is too small"], 0, "One = stores a value; it does not compare."),
        bug("This should print " + T + " only when n is between 1 and 9. Which line has the bug?", rng, rlines, 1,
            "With or, every number passes one side. Use and (&&): n > 1 && n < 9."),
    ]


CHECKPOINT = {
    "c": _cp("c", C(r'''printf("%d\n", 5 > 3 && 2 > 4);'''), C(r'''printf("%d\n", 5 > 3 || 2 > 4);'''),
             C(r'''printf("%d\n", strcmp("cat", "Cat") == 0);'''), ["1", "0", "cat", "An error"], "strcmp gives 0 only when the texts are the same, and c is not C.",
             C(r'''int x = 7;
printf("%d\n", x = 4);'''), C(r'''int n = 5;
printf("%d\n", n > 1 || n < 9);'''), ["Line 4", "Line 5", "Both lines", "No bug"]),
    "cpp": _cp("cpp", CPP(r'''cout << boolalpha << (5 > 3 && 2 > 4) << endl;'''), CPP(r'''cout << boolalpha << (5 > 3 || 2 > 4) << endl;'''),
               CPP(r'''string a = "cat";
cout << boolalpha << (a == "Cat") << endl;'''), ["true", "false", "cat", "An error"], "== on strings is case-sensitive: c is not C.",
               CPP(r'''int x = 7;
cout << (x = 4) << endl;'''), CPP(r'''int n = 5;
cout << boolalpha << (n > 1 || n < 9) << endl;'''), ["Line 5", "Line 6", "Both lines", "No bug"]),
    "java": _cp("java", JAVA(r'''System.out.println(5 > 3 && 2 > 4);'''), JAVA(r'''System.out.println(5 > 3 || 2 > 4);'''),
                JAVA(r'''System.out.println("cat".equals("Cat"));'''), ["true", "false", "cat", "An error"], "equals is case-sensitive: c is not C.",
                JAVA(r'''int x = 7;
System.out.println(x = 4);'''), JAVA(r'''int n = 5;
System.out.println(n > 1 || n < 9);'''), ["Line 3", "Line 4", "Both lines", "No bug"]),
    "javascript": _cp("javascript", JS(r'''console.log(5 > 3 && 2 > 4);'''), JS(r'''console.log(5 > 3 || 2 > 4);'''),
                      JS(r'''console.log("cat" === "Cat");'''), ["true", "false", "cat", "An error"], "Text comparison is case-sensitive: c is not C.",
                      JS(r'''let x = 7;
console.log(x = 4);'''), JS(r'''const n = 5;
console.log(n > 1 || n < 9);'''), ["Line 1", "Line 2", "Both lines", "No bug"]),
}

EQ = {"*": "==", "javascript": "==="}

PROBLEMS = [
    X(C(r'''printf("%d\n", 7 > 3);
printf("%d\n", 7 == 3);
printf("%d\n", 7 != 3);'''), CPP(r'''cout << boolalpha;
cout << (7 > 3) << endl;
cout << (7 == 3) << endl;
cout << (7 != 3) << endl;'''), JAVA(r'''System.out.println(7 > 3);
System.out.println(7 == 3);
System.out.println(7 != 3);'''), JS(r'''console.log(7 > 3);
console.log(7 === 3);
console.log(7 !== 3);'''),
      text=tf("Type this program. Each line prints {T} (true) or {F} (false)."),
      hints={"*": ["== compares; != means not equal.", "The output is three lines."], "cpp": ["== compares; != means not equal.", "boolalpha makes cout print true and false instead of 1 and 0."],
             "javascript": ["=== compares; !== means not equal.", "The output is three lines of true or false."]},
      mistake="Writing 7 = 3, which is not a comparison and gives an error.", own=True),
    X(C(r'''printf("%d\n", true && false);
printf("%d\n", true || false);
printf("%d\n", !true);'''), CPP(r'''cout << boolalpha;
cout << (true && false) << endl;
cout << (true || false) << endl;
cout << !true << endl;'''), JAVA(r'''System.out.println(true && false);
System.out.println(true || false);
System.out.println(!true);'''), JS(r'''console.log(true && false);
console.log(true || false);
console.log(!true);'''),
      hints=["&& needs both to be true; || needs one.", "! flips the value."], mistake="Writing the two bool values with a capital letter. They are written in small letters.", own=True,
      text=tf("Type this program and look at each result: {T} means true and {F} means false.")),
    same("i:n", {"*": "n == 10", "javascript": "n === 10"},
         start={"*": [("n == 10", "n = 10")], "javascript": [("n === 10", "n = 10")]},
         text={**tf("This program should print whether the input number is 10 ({T} or {F}). It prints the wrong thing. Fix it."),
               "java": "This program should print whether the input number is 10 (true or false). It does not compile. Fix it."},
         hints={"*": ["One = stores a value.", "Two == compare."], "javascript": ["One = stores a value.", "=== compares."]},
         mistake={"*": "Writing === as in JavaScript. Here it is ==.", "javascript": "Writing == , which works here but also turns text into numbers. Use ===."}),
    same("i:n", "n >= 1 && n <= 100", start=[("&&", "||")],
         text=tf("This program should print {T} only when the input number is between 1 and 100 (both included). It prints {T} for everything. Fix it."),
         hints=["With or (||), any number is either at least 1 or at most 100.", "Both conditions must hold: use and (&&)."]),
    same("i:marks", "marks >= 35", start=[("35", "50")], text=tf("This program prints {T} when the marks are 50 or more. Change it so the pass mark is 35 or more.")),
    same("i:n", "n > 0", text=tf("Read a whole number and print {T} if it is greater than 0, else {F}."),
         hints=["A comparison already gives the answer.", "Print n > 0."]),
    X(C(R("c", "w:a w:b") + r'''for (int i = 0; a[i]; i++) a[i] = tolower(a[i]);
for (int i = 0; b[i]; i++) b[i] = tolower(b[i]);
printf("%d\n", strcmp(a, b) == 0);'''), CPP(R("cpp", "w:a w:b") + r'''for (char &ch : a) ch = tolower(ch);
for (char &ch : b) ch = tolower(ch);
cout << boolalpha << (a == b) << endl;'''), JAVA(R("java", "w:a w:b") + r'''System.out.println(a.equalsIgnoreCase(b));'''),
      JS(R("javascript", "w:a w:b") + r'''console.log(a.toLowerCase() === b.toLowerCase());'''),
      text={"c": "Read two words on two lines and print `1` if they are the same, ignoring capital letters, else `0`. Turn each word into small letters with tolower, one char at a time.",
            "cpp": "Read two words on two lines and print `true` if they are the same, ignoring capital letters, else `false`. Turn each word into small letters with tolower, one char at a time.",
            "java": "Read two words on two lines and print `true` if they are the same, ignoring capital letters, else `false`. Use `equalsIgnoreCase`.",
            "javascript": "Read two words on two lines and print `true` if they are the same, ignoring capital letters, else `false`. Use `.toLowerCase()`."},
      hints={"c": ["tolower('H') is 'h'; a loop changes every char of the word.", "strcmp(a, b) == 0 means the words are the same."],
             "cpp": ["for (char &ch : a) ch = tolower(ch); changes every char of a.", "Then compare the two strings with ==."],
             "java": ["a.equals(b) is case-sensitive; equalsIgnoreCase is not.", "Never compare two Strings with ==."],
             "javascript": ["a.toLowerCase() gives the word in small letters.", "Compare the two lowered words with ===."]},
      mistake={"c": "Comparing the words with ==, which compares where they are stored, not their letters.", "cpp": "Comparing a == b directly, which is false for Hello and hello.",
               "java": "Comparing with ==, which checks whether they are the same object, not the same letters.", "javascript": "Comparing a === b directly, which is false for Hello and hello."},
      notes={"c": "C has no lower-case function for a whole string, so the loops change one char at a time (loops come later).",
             "cpp": "for (char &ch : a) goes over each char of a; the & lets the loop change it.",
             "java": "== on Strings compares whether two variables point to the same object. equals compares the letters."},
      own=True),
    same("i:age", "age >= 18", text=tf("Read an age and print {T} if the person can vote (18 or older) and {F} otherwise."), hints=["18 itself can vote.", "Use >=."]),
    same("i:y", {"*": "(y % 4 == 0 && y % 100 != 0) || y % 400 == 0", "javascript": "(y % 4 === 0 && y % 100 !== 0) || y % 400 === 0"},
         text=tf("Read a year and print {T} if it is a leap year: divisible by 4 but not by 100, or divisible by 400. Otherwise print {F}."),
         hints={"*": ["Divisible by 4 means y % 4 == 0.", "Combine: (by 4 and not by 100) or by 400, with && and ||."], "javascript": ["Divisible by 4 means y % 4 === 0.", "Combine: (by 4 and not by 100) or by 400, with && and ||."]}),
    same("i:a i:b", {"*": "a % 2 == 0 && b % 2 == 0", "javascript": "a % 2 === 0 && b % 2 === 0"}, text=tf("Read two whole numbers and print {T} if both are even, else {F}."),
         hints={"*": ["A number is even when n % 2 == 0.", "Join the two checks with &&."], "javascript": ["A number is even when n % 2 === 0.", "Join the two checks with &&."]},
         mistake="Writing a && b % 2 == 0, which only checks b."),
    same("i:a i:b", "a > 100 || b > 100", text=tf("Read two whole numbers and print {T} if at least one of them is greater than 100, else {F}."),
         hints=["At least one: use ||.", "Each side needs its own comparison."], mistake="Writing a || b > 100, which is true whenever a is not 0."),
    same("i:a i:b i:c", "a < b + c && b < a + c && c < a + b", text=tf("Read three side lengths (whole numbers). Print {T} if they can make a triangle (each side is less than the sum of the other two), else {F}."),
         hints=["There are three checks, one for each side.", "All three must be true: join with &&."]),
    same("i:age", "!(13 <= age && age <= 19)", start=[("!(13 <= age && age <= 19)", "13 <= age && age <= 19")],
         text=tf("This program prints {T} when the age is a teenager (13 to 19). Change it to print {T} when the age is NOT a teenager, using ! (not)."),
         hints=["! flips true and false.", "Put ! in front of the whole check, in brackets: !(...)."], mistake="Writing !13 <= age, which flips only the 13.",
         notes={"*": "13 <= age <= 19 does not check a range here: it compares 13 <= age first (true or false) with 19. Write 13 <= age && age <= 19.",
                "java": "13 <= age <= 19 does not compile in Java. Write 13 <= age && age <= 19."}),
    X(C(R("c", "w:a w:b") + r'''printf("%d\n", a[strlen(a) - 1] == b[strlen(b) - 1]);'''), CPP(R("cpp", "w:a w:b") + r'''cout << boolalpha << (a.back() == b.back()) << endl;'''),
      JAVA(R("java", "w:a w:b") + r'''System.out.println(a.charAt(a.length() - 1) == b.charAt(b.length() - 1));'''), JS(R("javascript", "w:a w:b") + r'''console.log(a[a.length - 1] === b[b.length - 1]);'''),
      text=tf("Read two words and print {T} if they end with the same letter, else {F}."),
      hints={"c": ["The last char of a is a[strlen(a) - 1].", "Two chars compare with ==."], "cpp": ["a.back() is the last char of a.", "Two chars compare with ==."],
             "java": ["a.charAt(a.length() - 1) is the last char.", "A char compares with ==; it is not a String."], "javascript": ["a[a.length - 1] is the last letter.", "Compare the two last letters with ===."]},
      mistake="Comparing the first letters instead of the last ones.", own=True,
      notes={"java": "charAt gives a char, and chars compare with ==. Whole Strings need equals."}),
    X(C(R("c", "w:pw") + r'''int letters = 1;
for (int i = 0; pw[i]; i++) {
    if (!isalpha(pw[i])) letters = 0;
}
printf("%d\n", strlen(pw) >= 8 && !letters);'''), CPP(R("cpp", "w:pw") + r'''bool letters = true;
for (char ch : pw) {
    if (!isalpha(ch)) letters = false;
}
cout << boolalpha << (pw.length() >= 8 && !letters) << endl;'''), JAVA(R("java", "w:pw") + r'''boolean letters = true;
for (char ch : pw.toCharArray()) {
    if (!Character.isLetter(ch)) letters = false;
}
System.out.println(pw.length() >= 8 && !letters);'''), JS(R("javascript", "w:pw") + r'''const letters = /^[A-Za-z]+$/.test(pw);
console.log(pw.length >= 8 && !letters);'''),
      text=tf("Read a password and print {T} if it has at least 8 characters and is not all letters, else {F}."),
      hints={"c": ["strlen(pw) >= 8 checks the length.", "isalpha(ch) is true for a letter; check every char in a loop."], "cpp": ["pw.length() >= 8 checks the length.", "isalpha(ch) is true for a letter; check every char in a loop."],
             "java": ["pw.length() >= 8 checks the length.", "Character.isLetter(ch) is true for a letter; check every char in a loop."],
             "javascript": ["pw.length >= 8 checks the length.", "/^[A-Za-z]+$/.test(pw) is true when every character is a letter."]},
      mistake="Forgetting the not, which accepts passwords made only of letters.", own=True,
      notes={"javascript": "/^[A-Za-z]+$/ is a pattern (a regular expression): from start ^ to end $, one or more letters.",
             "c": "The loop (coming later) looks at each char until the '\\0' at the end."}),
]
