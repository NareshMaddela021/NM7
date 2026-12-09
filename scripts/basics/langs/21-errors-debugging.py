from kit import JS_LINES, LANGS, X, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"


def W(c, cpp, java, js, **kw):
    """X() where each language is a main body or (top, body); start the same shape."""
    def mk(lang, v):
        return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)

    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


# turning text into a whole number, refusing text like "abc", "2x" or "1.5"
TO_INT_C = r'''int toInt(const char *text, int *out) {
    char *end;
    long n = strtol(text, &end, 10);
    if (end == text || *end != '\0') {
        return 0;
    }
    *out = (int) n;
    return 1;
}'''
TO_INT_CPP = r'''int toInt(string text) {
    size_t used = 0;
    int n = stoi(text, &used);
    if (used != text.size()) {
        throw invalid_argument("not a whole number");
    }
    return n;
}'''
TO_INT_JS = r'''function toInt(text) {
    if (!/^-?\d+$/.test(text.trim())) {
        throw new Error("not a whole number");
    }
    return Number(text);
}'''
LINE_C = 'char line[100];\nfgets(line, 100, stdin);\nline[strcspn(line, "\\n")] = \'\\0\';\n'

N_C = "C has no exceptions: a function tells about a problem through its return value, and the caller checks it with if."
N_CPP = "stoi accepts \"2x\" as 2, so toInt also checks that every character was used, and throws invalid_argument if not."
N_JAVA = "Integer.parseInt throws NumberFormatException for text that is not a whole number."
N_JS = "Number(\"abc\") gives NaN instead of an error, so toInt checks the text with a pattern and throws an Error itself."
N_ALL = {"c": N_C, "cpp": N_CPP, "java": N_JAVA, "javascript": N_JS}

LEARN = {
    "c": [
        "There are three kinds of mistakes: syntax errors (the compiler cannot read the code), runtime errors (it goes wrong while running), and logic errors (it runs but gives the wrong answer).",
        "Read compiler messages from the top: the first error names the file, the line number, and what is wrong. Later errors are often caused by the first one.",
        "C has no exceptions. Functions report a problem through their return value: scanf returns how many values it read, strtol shows where it stopped.",
        "Check before doing something risky: test b != 0 before dividing, and i < n before reading a[i]. C does not stop you at the end of an array.",
        "To find a logic error, print the values of variables at each step and compare them with what you expect.",
    ],
    "cpp": [
        "There are three kinds of mistakes: syntax errors (the compiler cannot read the code), runtime errors (it crashes while running), and logic errors (it runs but gives the wrong answer).",
        "Read compiler messages from the top: the first error names the line and what is wrong. Later errors are often caused by the first one.",
        "try { ... } runs code that might fail, and catch (invalid_argument& e) { ... } handles that error instead of crashing.",
        "throw invalid_argument(\"message\"); stops with your own error. stoi throws invalid_argument for text like \"abc\"; v.at(i) throws out_of_range.",
        "Dividing whole numbers by 0 is not an exception in C++: it crashes the program. Check b != 0 first. To find a logic error, print the values at each step.",
    ],
    "java": [
        "There are three kinds of mistakes: syntax errors (the compiler cannot read the code), runtime errors (an exception while running), and logic errors (it runs but gives the wrong answer).",
        "Read an exception from the top: the first line names it, like NumberFormatException, and the lines under it show where it happened.",
        "try { ... } runs code that might fail, and catch (NumberFormatException e) { ... } handles that error instead of crashing.",
        "throw new IllegalArgumentException(\"message\"); stops with your own error. finally { ... } runs whether there was an error or not.",
        "To find a logic error, print the values of variables at each step and compare them with what you expect.",
    ],
    "javascript": [
        "There are three kinds of mistakes: syntax errors (JavaScript cannot read the code), runtime errors (it crashes while running), and logic errors (it runs but gives the wrong answer).",
        "Read the error from the top: the first line names it, like ReferenceError or TypeError, and the lines under it show where.",
        "try { ... } runs code that might fail, and catch (e) { ... } handles the error instead of crashing. e.message is its message.",
        "throw new Error(\"message\"); stops with your own error. Many mistakes are not errors at all: Number(\"abc\") is NaN and a[99] is undefined.",
        "finally { ... } runs whether there was an error or not. To find a logic error, print the values at each step.",
    ],
}

EXAMPLE = {
    "c": whole("c", TO_INT_C, r'''const char *text = "12a";
int n;
if (toInt(text, &n)) {
    printf("%d\n", n * 2);
} else {
    printf("Not a number: %s\n", text);
}
printf("Still running\n");'''),
    "cpp": whole("cpp", TO_INT_CPP, r'''string text = "12a";
try {
    int n = toInt(text);
    cout << n * 2 << endl;
} catch (invalid_argument& e) {
    cout << "Not a number: " << text << endl;
}
cout << "Still running" << endl;'''),
    "java": whole("java", "", r'''String text = "12a";
try {
    int n = Integer.parseInt(text);
    System.out.println(n * 2);
} catch (NumberFormatException e) {
    System.out.println("Not a number: " + text);
}
System.out.println("Still running");'''),
    "javascript": whole("javascript", TO_INT_JS, r'''const text = "12a";
try {
    const n = toInt(text);
    console.log(n * 2);
} catch (e) {
    console.log("Not a number: " + text);
}
console.log("Still running");'''),
}

_P1 = {"c": whole("c", "", 'int b = 0;\nif (b == 0) {\n    printf("B\\n");\n} else {\n    printf("A\\n");\n}\nprintf("C\\n");'),
       "cpp": whole("cpp", "", 'try {\n    throw runtime_error("stop");\n    cout << "A" << endl;\n} catch (runtime_error& e) {\n    cout << "B" << endl;\n}\ncout << "C" << endl;'),
       "java": whole("java", "", 'try {\n    int x = 10 / 0;\n    System.out.println("A");\n} catch (ArithmeticException e) {\n    System.out.println("B");\n}\nSystem.out.println("C");'),
       "javascript": whole("javascript", "", 'try {\n    JSON.parse("{");\n    console.log("A");\n} catch (e) {\n    console.log("B");\n}\nconsole.log("C");')}
_P1_WHY = {"c": "b is 0, so the if prints B, and C is printed after the if.", "cpp": "The throw jumps straight to catch, so A is skipped; C is printed after.",
           "java": "10 / 0 throws, so A is skipped; the catch prints B and the program goes on to C.", "javascript": "\"{\" is not valid JSON, so A is skipped; the catch prints B and the program goes on to C."}
_P2 = {"c": whole("c", "", 'int n = (int) strtol("7", NULL, 10);\nprintf("%d\\n", n + 1);'), "cpp": whole("cpp", "", 'int n = stoi("7");\ncout << n + 1 << endl;'),
       "java": whole("java", "", 'int n;\ntry {\n    n = Integer.parseInt("7");\n} catch (NumberFormatException e) {\n    n = 0;\n}\nSystem.out.println(n + 1);'),
       "javascript": whole("javascript", "", 'const n = Number("7");\nconsole.log(n + 1);')}
_P3 = {"c": whole("c", "int check(int age) {\n    if (age < 0) {\n        return -1;\n    }\n    return age;\n}", 'if (check(-1) == -1) {\n    printf("caught\\n");\n} else {\n    printf("ok\\n");\n}'),
       "cpp": whole("cpp", "int check(int age) {\n    if (age < 0) {\n        throw invalid_argument(\"bad age\");\n    }\n    return age;\n}", 'try {\n    check(-1);\n    cout << "ok" << endl;\n} catch (invalid_argument& e) {\n    cout << "caught" << endl;\n}'),
       "java": whole("java", "static int check(int age) {\n    if (age < 0) {\n        throw new IllegalArgumentException(\"bad age\");\n    }\n    return age;\n}", 'try {\n    check(-1);\n    System.out.println("ok");\n} catch (IllegalArgumentException e) {\n    System.out.println("caught");\n}'),
       "javascript": whole("javascript", "function check(age) {\n    if (age < 0) {\n        throw new Error(\"bad age\");\n    }\n    return age;\n}", 'try {\n    check(-1);\n    console.log("ok");\n} catch (e) {\n    console.log("caught");\n}')}
_P3_WHY = {"c": "check gives back -1 for a negative age, and the if catches that.", "*": "check throws for a negative age, so ok is skipped and the catch runs."}
_B1 = {"c": whole("c", "", 'int nums[] = {1, 2, 3};\nint total = 0;\nfor (int i = 0; i < 3; i++) {\n    total = nums[i];\n}\nprintf("%d\\n", total);'),
       "cpp": whole("cpp", "", "vector<int> nums = {1, 2, 3};\nint total = 0;\nfor (int x : nums) {\n    total = x;\n}\ncout << total << endl;"),
       "java": whole("java", "", "int[] nums = {1, 2, 3};\nint total = 0;\nfor (int x : nums) {\n    total = x;\n}\nSystem.out.println(total);"),
       "javascript": whole("javascript", "", "let total = 0;\nfor (const x of [1, 2, 3]) {\n    total = x;\n}\nconsole.log(total);")}
_SAY = {"c": 'printf("big\\n");', "cpp": 'cout << "big" << endl;', "java": 'System.out.println("big");', "javascript": 'console.log("big");'}
_B2 = {lang: whole(lang, "", ("let x = 5;" if lang == "javascript" else "int x = 5;") + "\nif x > 3 {\n    " + _SAY[lang] + "\n}") for lang in LANGS}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["A\nC", "B\nC", "A\nB\nC", "C"], 1, _P1_WHY[lang]),
        predict("What does this print?", _P2[lang], ["1", "8", "7", "An error"], 1, "The text \"7\" becomes the number 7, and 7 + 1 is 8."),
        predict("What does this print?", _P3[lang], ["ok", "caught", "ok\ncaught", "bad age"], 1, _P3_WHY.get(lang, _P3_WHY["*"])),
        bug("What kind of error is this?", _B1[lang], ["A logic error: it should be total += ...", "A syntax error", "A runtime error", "No error"], 0, "It runs, but it keeps only the last number instead of adding them."),
        bug("Which line causes a syntax error?", _B2[lang], [line_of(_B2[lang], "x = 5"), line_of(_B2[lang], "if x"), line_of(_B2[lang], "big"), "No line"], 1,
            "The condition of an if must be in round brackets: if (x > 3)."),
    ]
    for lang in LANGS
}

BAD = "Please type a whole number"

PROBLEMS = [
    # 1 catch a bad number
    W(r'''char text[100];
scanf("%99s", text);
char *end;
long n = strtol(text, &end, 10);
if (end != text && *end == '\0') {
    printf("%ld\n", n * 2);
} else {
    printf("Please type a whole number\n");
}''', (TO_INT_CPP, r'''string text;
cin >> text;
try {
    int n = toInt(text);
    cout << n * 2 << endl;
} catch (invalid_argument& e) {
    cout << "Please type a whole number" << endl;
}'''), SC + r'''String text = sc.next();
try {
    int n = Integer.parseInt(text);
    System.out.println(n * 2);
} catch (NumberFormatException e) {
    System.out.println("Please type a whole number");
}''', (TO_INT_JS, JS_LINES + r'''
try {
    const n = toInt(lines[0]);
    console.log(n * 2);
} catch (e) {
    console.log("Please type a whole number");
}'''),
      hints={"c": ["strtol sets end to the first character it could not use.", "The text is a whole number when something was read and end is at the end of the text."],
             "cpp": ["toInt throws invalid_argument for text that is not a whole number.", "The catch block runs only when that happens."],
             "java": ["Integer.parseInt throws NumberFormatException for text that is not a number.", "The catch block runs only when that happens."],
             "javascript": ["toInt throws for text that is not a whole number.", "The catch block runs only when that happens."]},
      mistake={"c": "Using atoi, which gives 0 for bad text, so you cannot tell it from a real 0.", "cpp": "Using stoi alone, which turns \"2x\" into 2 without an error.",
               "java": "Printing n * 2 after the try block, where n does not exist.", "javascript": "Using Number() alone, which gives NaN instead of an error."},
      notes=N_ALL),
    # 2 safe division
    W('int a, b;\nscanf("%d %d", &a, &b);\nif (b == 0) {\n    printf("Cannot divide by zero\\n");\n} else {\n    printf("%g\\n", (double) a / b);\n}',
      "int a, b;\ncin >> a >> b;\ntry {\n    if (b == 0) {\n        throw runtime_error(\"zero\");\n    }\n    cout << (double) a / b << endl;\n} catch (runtime_error& e) {\n    cout << \"Cannot divide by zero\" << endl;\n}",
      SC + "int a = sc.nextInt();\nint b = sc.nextInt();\ntry {\n    int check = a / b;\n    System.out.println((double) a / b);\n} catch (ArithmeticException e) {\n    System.out.println(\"Cannot divide by zero\");\n}",
      JS_LINES + '\nconst a = Number(lines[0]);\nconst b = Number(lines[1]);\nif (b === 0) {\n    console.log("Cannot divide by zero");\n} else {\n    console.log(a / b);\n}',
      text={"c": "Type this program. It divides two numbers and checks for dividing by zero first.", "cpp": "Type this program. It divides two numbers and handles dividing by zero.",
            "java": "Type this program. It divides two numbers and handles dividing by zero.", "javascript": "Type this program. It divides two numbers and checks for dividing by zero first."},
      hints={"c": ["Check b == 0 before dividing.", "(double) a / b keeps the decimals; %g prints 2.5 without extra zeros."],
             "cpp": ["Dividing by 0 does not throw by itself, so the program throws runtime_error.", "(double) a / b keeps the decimals."],
             "java": ["Whole-number division by 0 throws ArithmeticException.", "(double) a / b keeps the decimals."], "javascript": ["a / 0 gives Infinity, not an error.", "So check b === 0 first."]},
      mistake={"c": "Dividing first and checking after, when it is too late.", "cpp": "Leaving out the check, which crashes the program when b is 0.",
               "java": "Catching NumberFormatException, which is the wrong error for this.", "javascript": "Wrapping a / b in try, which never catches anything because it prints Infinity."},
      notes={"c": N_C + " Dividing a whole number by 0 crashes, so the program checks first.", "cpp": "Whole-number division by 0 crashes instead of throwing, so the program checks b and throws runtime_error itself.",
             "java": "Dividing doubles by 0 gives Infinity, so the whole-number division a / b is done first: it throws ArithmeticException when b is 0.",
             "javascript": "JavaScript gives Infinity when dividing by 0 instead of an error, so the program checks first."}),
    # 3 fix the syntax
    W('int n;\nscanf("%d", &n);\nif (n % 2 == 0) {\n    printf("Even\\n");\n} else {\n    printf("Odd\\n");\n}', 'int n;\ncin >> n;\nif (n % 2 == 0) {\n    cout << "Even" << endl;\n} else {\n    cout << "Odd" << endl;\n}',
      SC + 'int n = sc.nextInt();\nif (n % 2 == 0) {\n    System.out.println("Even");\n} else {\n    System.out.println("Odd");\n}', JS_LINES + '\nconst n = Number(lines[0]);\nif (n % 2 === 0) {\n    console.log("Even");\n} else {\n    console.log("Odd");\n}',
      start=('int n;\nscanf("%d", &n);\nif (n % 2 == 0) {\n    printf("Even\\n")\n} else {\n    printf("Odd\\n);\n}', 'int n;\ncin >> n;\nif (n % 2 == 0) {\n    cout << "Even" << endl\n} else {\n    cout << "Odd << endl;\n}',
             SC + 'int n = sc.nextInt();\nif (n % 2 == 0) {\n    System.out.println("Even")\n} else {\n    System.out.println("Odd);\n}', JS_LINES + '\nconst n = Number(lines[0]);\nif (n % 2 === 0 {\n    console.log("Even");\n} else {\n    console.log("Odd);\n}'),
      hints={"*": ["Look at the end of the first print line: every statement ends with a semicolon.", "Check that every quote is closed."], "javascript": ["Count the round brackets on the if line.", "Check that every quote is closed."]},
      mistake="Fixing only the first error and not running again to find the second."),
    # 4 fix the name error
    W('int total = 0;\nint x;\nwhile (scanf("%d", &x) == 1) {\n    total += x;\n}\nprintf("%d\\n", total);', "int total = 0;\nint x;\nwhile (cin >> x) {\n    total += x;\n}\ncout << total << endl;",
      SC + 'int total = 0;\nfor (String p : sc.nextLine().trim().split(" ")) {\n    total += Integer.parseInt(p);\n}\nSystem.out.println(total);',
      JS_LINES + '\nlet total = 0;\nfor (const p of lines[0].trim().split(" ")) {\n    total += Number(p);\n}\nconsole.log(total);',
      start=('int x;\nwhile (scanf("%d", &x) == 1) {\n    total += x;\n}\nprintf("%d\\n", Total);', "int x;\nwhile (cin >> x) {\n    total += x;\n}\ncout << Total << endl;",
             SC + 'for (String p : sc.nextLine().trim().split(" ")) {\n    total += Integer.parseInt(p);\n}\nSystem.out.println(Total);',
             JS_LINES + '\nfor (const p of lines[0].trim().split(" ")) {\n    total += Number(p);\n}\nconsole.log(Total);'),
      title={"*": "Fix the undeclared name", "javascript": "Fix the reference error"},
      text={"*": "This program does not compile: it uses names that were never declared. Fix it so it prints the total of the numbers read.",
            "javascript": "This program crashes with a ReferenceError. Fix it so it prints the total of the numbers read."},
      hints={"*": ["total is used before it is declared and given a value.", "Names are case-sensitive: Total is not total."]},
      mistake={"*": "Declaring total inside the loop, which starts it again at 0 each time.", "c": "Declaring total inside the loop, which makes a new total each time and leaves none for the last line."},
      notes={"c": "C, C++ and Java find an undeclared name when compiling, before the program runs.", "cpp": "C, C++ and Java find an undeclared name when compiling, before the program runs.",
             "java": "C, C++ and Java find an undeclared name when compiling, before the program runs.", "javascript": "JavaScript finds an undeclared name only when that line runs, and throws a ReferenceError."}),
    # 5 fix the logic error
    W('int nums[100];\nint n = 0;\nint total = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    total += nums[n];\n    n++;\n}\nprintf("%.2f\\n", (double) total / n);',
      "int total = 0, n = 0, x;\nwhile (cin >> x) {\n    total += x;\n    n++;\n}\ncout << fixed << setprecision(2) << (double) total / n << endl;",
      SC + 'String[] parts = sc.nextLine().trim().split(" ");\nint total = 0;\nfor (String p : parts) {\n    total += Integer.parseInt(p);\n}\nSystem.out.println(String.format("%.2f", (double) total / parts.length));',
      JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\nlet total = 0;\nfor (const x of nums) {\n    total += x;\n}\nconsole.log((total / nums.length).toFixed(2));',
      start=('int nums[100];\nint n = 0;\nint total = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    total += nums[n];\n    n++;\n}\nprintf("%.2f\\n", (double) total / n - 1);',
             "int total = 0, n = 0, x;\nwhile (cin >> x) {\n    total += x;\n    n++;\n}\ncout << fixed << setprecision(2) << (double) total / n - 1 << endl;",
             SC + 'String[] parts = sc.nextLine().trim().split(" ");\nint total = 0;\nfor (String p : parts) {\n    total += Integer.parseInt(p);\n}\nSystem.out.println(String.format("%.2f", (double) total / parts.length - 1));',
             JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\nlet total = 0;\nfor (const x of nums) {\n    total += x;\n}\nconsole.log((total / nums.length - 1).toFixed(2));'),
      own=True, text="This program should print the average of the numbers read, with 2 decimals. It runs but gives the wrong answer. Fix it.",
      hints=["Work out one example by hand and compare.", "The - 1 is not part of the average."], mistake="Adding brackets around n - 1, which is still wrong.",
      notes={"c": "(double) makes the division keep its decimals.", "cpp": "(double) makes the division keep its decimals.", "java": "(double) makes the division keep its decimals."}),
    # 6 fix the index error
    W('char words[100][50];\nint n = 0;\nwhile (scanf("%49s", words[n]) == 1) {\n    n++;\n}\nfor (int i = 0; i < n - 1; i++) {\n    printf("%s %s\\n", words[i], words[i + 1]);\n}',
      'vector<string> words;\nstring w;\nwhile (cin >> w) {\n    words.push_back(w);\n}\nfor (int i = 0; i < (int) words.size() - 1; i++) {\n    cout << words.at(i) << " " << words.at(i + 1) << endl;\n}',
      SC + 'String[] words = sc.nextLine().trim().split(" ");\nfor (int i = 0; i < words.length - 1; i++) {\n    System.out.println(words[i] + " " + words[i + 1]);\n}',
      JS_LINES + '\nconst words = lines[0].trim().split(" ");\nfor (let i = 0; i < words.length - 1; i++) {\n    console.log(words[i] + " " + words[i + 1]);\n}',
      start=('char words[100][50] = {""};\nint n = 0;\nwhile (scanf("%49s", words[n]) == 1) {\n    n++;\n}\nfor (int i = 0; i < n; i++) {\n    printf("%s %s\\n", words[i], words[i + 1]);\n}',
             'vector<string> words;\nstring w;\nwhile (cin >> w) {\n    words.push_back(w);\n}\nfor (int i = 0; i < (int) words.size(); i++) {\n    cout << words.at(i) << " " << words.at(i + 1) << endl;\n}',
             SC + 'String[] words = sc.nextLine().trim().split(" ");\nfor (int i = 0; i < words.length; i++) {\n    System.out.println(words[i] + " " + words[i + 1]);\n}',
             JS_LINES + '\nconst words = lines[0].trim().split(" ");\nfor (let i = 0; i < words.length; i++) {\n    console.log(words[i] + " " + words[i + 1]);\n}'),
      text={"c": "This program should print each word with the next one, like `1 2`, for every neighbouring pair. It prints an extra line at the end, reading past the last word. Fix it.",
            "cpp": "This program should print each word with the next one, like `1 2`, for every neighbouring pair. It crashes at the end with out_of_range. Fix it.",
            "java": "This program should print each word with the next one, like `1 2`, for every neighbouring pair. It crashes at the end. Fix it.",
            "javascript": "This program should print each word with the next one, like `1 2`, for every neighbouring pair. It prints an extra line ending in undefined. Fix it."},
      hints={"*": ["On the last turn, i + 1 is past the end.", "Stop the loop one turn earlier."]},
      mistake={"*": "Using try to hide the error instead of fixing the loop.", "c": "Making the array bigger, which does not stop the loop from going too far.",
               "javascript": "Skipping lines that contain undefined instead of fixing the loop."},
      notes={"c": "C does not check positions: reading past the last word gives whatever is there (here an empty text), or a crash.", "cpp": "words.at(i) checks the position and throws out_of_range; words[i] would not check.",
             "java": "Java checks every position and throws ArrayIndexOutOfBoundsException.", "javascript": "Reading past the end of an array gives undefined instead of an error."}),
    # 7 keep asking
    W((TO_INT_C, 'int n;\nchar line[100];\nwhile (1) {\n    fgets(line, 100, stdin);\n    line[strcspn(line, "\\n")] = \'\\0\';\n    if (toInt(line, &n)) {\n        break;\n    }\n    printf("Try again\\n");\n}\nprintf("%d\\n", n * n);'),
      (TO_INT_CPP, 'int n;\nstring line;\nwhile (true) {\n    getline(cin, line);\n    try {\n        n = toInt(line);\n        break;\n    } catch (invalid_argument& e) {\n        cout << "Try again" << endl;\n    }\n}\ncout << n * n << endl;'),
      SC + 'int n;\nwhile (true) {\n    try {\n        n = Integer.parseInt(sc.nextLine());\n        break;\n    } catch (NumberFormatException e) {\n        System.out.println("Try again");\n    }\n}\nSystem.out.println(n * n);',
      (TO_INT_JS, JS_LINES + '\nlet n;\nlet pos = 0;\nwhile (true) {\n    try {\n        n = toInt(lines[pos++]);\n        break;\n    } catch (e) {\n        console.log("Try again");\n    }\n}\nconsole.log(n * n);'),
      start=((TO_INT_C, LINE_C + 'int n = 0;\ntoInt(line, &n);\nprintf("%d\\n", n * n);'), (TO_INT_CPP, "string line;\ngetline(cin, line);\nint n = toInt(line);\ncout << n * n << endl;"),
             SC + "int n = Integer.parseInt(sc.nextLine());\nSystem.out.println(n * n);", (TO_INT_JS, JS_LINES + "\nconst n = toInt(lines[0]);\nconsole.log(n * n);")),
      text={"c": "This program prints 0 if the first line is not a number. Change it so it keeps reading lines until one is a whole number, printing `Try again` for each bad line, then prints the number squared.",
            "*": "This program crashes if the first line is not a number. Change it so it keeps reading lines until one is a whole number, printing `Try again` for each bad line, then prints the number squared."},
      hints={"c": ["Put the reading inside a while (1) loop.", "break when toInt gives 1."], "*": ["Put the try inside a while (true) loop.", "break when the number is read."]},
      mistake={"c": "Reading the first line before the loop and never again, which loops forever.", "*": "Putting the loop inside the try, so the first error ends everything."},
      notes=N_ALL),
    # 8 raise your own error
    W(("int root(double x, double *out) {\n    if (x < 0) {\n        return 0;\n    }\n    *out = sqrt(x);\n    return 1;\n}",
       'int x;\nscanf("%d", &x);\ndouble r;\nif (root(x, &r)) {\n    printf("%.4f\\n", r);\n} else {\n    printf("Negative not allowed\\n");\n}'),
      ("double root(double x) {\n    if (x < 0) {\n        throw invalid_argument(\"negative\");\n    }\n    return sqrt(x);\n}",
       'int x;\ncin >> x;\ntry {\n    cout << fixed << setprecision(4) << root(x) << endl;\n} catch (invalid_argument& e) {\n    cout << "Negative not allowed" << endl;\n}'),
      ("static double root(double x) {\n    if (x < 0) {\n        throw new IllegalArgumentException(\"negative\");\n    }\n    return Math.sqrt(x);\n}",
       SC + 'try {\n    System.out.println(root(sc.nextInt()));\n} catch (IllegalArgumentException e) {\n    System.out.println("Negative not allowed");\n}'),
      ("function root(x) {\n    if (x < 0) {\n        throw new RangeError(\"negative\");\n    }\n    return Math.sqrt(x);\n}",
       JS_LINES + '\ntry {\n    console.log(root(Number(lines[0])));\n} catch (e) {\n    console.log("Negative not allowed");\n}'),
      start=(("double root(double x) {\n    return sqrt(x);\n}", 'int x;\nscanf("%d", &x);\nprintf("%.4f\\n", root(x));'),
             ("double root(double x) {\n    return sqrt(x);\n}", "int x;\ncin >> x;\ncout << fixed << setprecision(4) << root(x) << endl;"),
             ("static double root(double x) {\n    return Math.sqrt(x);\n}", SC + "System.out.println(root(sc.nextInt()));"),
             ("function root(x) {\n    return Math.sqrt(x);\n}", JS_LINES + "\nconsole.log(root(Number(lines[0])));")),
      own={"c": True, "cpp": True, "javascript": True},
      title={"c": "Report your own error", "*": "Throw your own error"},
      text={"c": "This function returns the square root of any number (printed with 4 decimals). Change it to return 0 for a negative number and 1 when it worked, with the root given back through a pointer, and print `Negative not allowed` for a negative number.",
            "cpp": "This function returns the square root of any number (printed with 4 decimals). Change it to throw invalid_argument for a negative number, and print `Negative not allowed` when that happens.",
            "java": "This method returns the square root of any number. Change it to throw IllegalArgumentException for a negative number, and print `Negative not allowed` when that happens.",
            "javascript": "This function returns the square root of any number. Change it to throw a RangeError for a negative number, and print `Negative not allowed` when that happens."},
      hints={"c": ["The return value says if it worked; double *out carries the root back.", "The caller checks the return value with if."],
             "cpp": ["throw invalid_argument(\"negative\"); stops the function with an error.", "Wrap the call in try and catch (invalid_argument& e)."],
             "java": ["throw new IllegalArgumentException(\"negative\"); stops the method with an error.", "Wrap the call in try and catch (IllegalArgumentException e)."],
             "javascript": ["throw new RangeError(\"negative\"); stops the function with an error.", "Wrap the call in try and catch (e)."]},
      mistake={"c": "Printing the message inside root and still printing a root after it.", "cpp": "Printing the message inside root and returning 0, which then prints 0.0000 too.",
               "java": "Printing the message inside root and returning 0, which then prints 0.0 too.", "javascript": "Leaving it as it is: Math.sqrt(-4) gives NaN, not an error."},
      notes={"c": N_C + " The root comes back through a pointer.", "cpp": "invalid_argument is the usual C++ exception for a bad value.", "java": "IllegalArgumentException is the usual Java exception for a bad value.",
             "javascript": "Math.sqrt(-4) gives NaN instead of an error, so the function throws a RangeError itself."}),
    # 9 count bad lines
    W((TO_INT_C, 'int n;\nscanf("%d ", &n);\nint total = 0, bad = 0;\nfor (int i = 0; i < n; i++) {\n    char line[100];\n    fgets(line, 100, stdin);\n    line[strcspn(line, "\\n")] = \'\\0\';\n    int x;\n    if (toInt(line, &x)) {\n        total += x;\n    } else {\n        bad++;\n    }\n}\nprintf("%d\\n%d\\n", total, bad);'),
      (TO_INT_CPP, 'int n;\ncin >> n;\nstring line;\ngetline(cin, line);\nint total = 0, bad = 0;\nfor (int i = 0; i < n; i++) {\n    getline(cin, line);\n    try {\n        total += toInt(line);\n    } catch (invalid_argument& e) {\n        bad++;\n    }\n}\ncout << total << endl;\ncout << bad << endl;'),
      SC + 'int n = Integer.parseInt(sc.nextLine());\nint total = 0, bad = 0;\nfor (int i = 0; i < n; i++) {\n    try {\n        total += Integer.parseInt(sc.nextLine());\n    } catch (NumberFormatException e) {\n        bad++;\n    }\n}\nSystem.out.println(total);\nSystem.out.println(bad);',
      (TO_INT_JS, JS_LINES + '\nconst n = Number(lines[0]);\nlet total = 0;\nlet bad = 0;\nfor (let i = 1; i <= n; i++) {\n    try {\n        total += toInt(lines[i]);\n    } catch (e) {\n        bad++;\n    }\n}\nconsole.log(total);\nconsole.log(bad);'),
      hints={"c": ["Read each line whole with fgets.", "Count the lines toInt cannot turn into a number."], "*": ["Use try inside the loop.", "Count the lines that throw."]},
      mistake={"c": "Reading with scanf(\"%d\"), which gets stuck on the first bad line.", "*": "Putting the loop inside the try, which stops at the first bad line."},
      notes={"c": N_C + " The space in \"%d \" skips the end of the first line, so fgets reads the next one.", "cpp": N_CPP + " getline after cin >> n first reads the rest of that line.", "java": N_JAVA, "javascript": N_JS}),
    # 10 safe list access
    W('char words[100][50];\nint n = 0;\nchar line[1000];\nfgets(line, 1000, stdin);\nfor (char *p = strtok(line, " \\n"); p != NULL; p = strtok(NULL, " \\n")) {\n    strcpy(words[n++], p);\n}\nint pos;\nscanf("%d", &pos);\nif (pos >= 0 && pos < n) {\n    printf("%s\\n", words[pos]);\n} else {\n    printf("No such position\\n");\n}',
      'string line;\ngetline(cin, line);\nistringstream in(line);\nvector<string> words;\nstring w;\nwhile (in >> w) {\n    words.push_back(w);\n}\nint pos;\ncin >> pos;\ntry {\n    cout << words.at(pos) << endl;\n} catch (out_of_range& e) {\n    cout << "No such position" << endl;\n}',
      SC + 'String[] words = sc.nextLine().trim().split(" ");\nint pos = sc.nextInt();\ntry {\n    System.out.println(words[pos]);\n} catch (ArrayIndexOutOfBoundsException e) {\n    System.out.println("No such position");\n}',
      JS_LINES + '\nconst words = lines[0].trim().split(" ");\nconst pos = Number(lines[1]);\nif (pos >= 0 && pos < words.length) {\n    console.log(words[pos]);\n} else {\n    console.log("No such position");\n}',
      text={"c": "Read a line of words and then a position. Print the word at that position, or `No such position` if it is out of range. Check the position before reading the array.",
            "cpp": "Read a line of words and then a position. Print the word at that position, or `No such position` if it is out of range. Use at() and catch out_of_range.",
            "java": "Read a line of words and then a position. Print the word at that position, or `No such position` if it is out of range. Use try and catch ArrayIndexOutOfBoundsException.",
            "javascript": "Read a line of words and then a position. Print the word at that position, or `No such position` if it is out of range. Check the position first."},
      hints={"c": ["Positions go from 0 to n - 1.", "C does not check for you, so the if must."], "cpp": ["words.at(pos) throws out_of_range for a bad position.", "Catch it with catch (out_of_range& e)."],
             "java": ["A position past the end throws ArrayIndexOutOfBoundsException.", "Catch it and print the message."], "javascript": ["A position past the end gives undefined, not an error.", "Check 0 <= pos < words.length."]},
      mistake={"c": "Reading words[pos] without checking, which reads whatever is in memory there.", "cpp": "Using words[pos], which does not check and does not throw.",
               "java": "Catching NumberFormatException, which is a different error.", "javascript": "Wrapping words[pos] in try, which never catches anything."},
      notes={"c": "C does not check positions, so the program checks before reading.", "cpp": "at() checks the position and throws out_of_range; [] does not check.",
             "java": "Java checks every position and throws ArrayIndexOutOfBoundsException.", "javascript": "Reading past the end gives undefined, so the program checks the position instead of catching."}),
    # 11 printing steps
    W('int x;\nscanf("%d", &x);\nfor (int step = 1; step <= 5; step++) {\n    x = x * 2;\n    printf("step %d: %d\\n", step, x);\n}\nprintf("%d\\n", x);',
      'int x;\ncin >> x;\nfor (int step = 1; step <= 5; step++) {\n    x = x * 2;\n    cout << "step " << step << ": " << x << endl;\n}\ncout << x << endl;',
      SC + 'int x = sc.nextInt();\nfor (int step = 1; step <= 5; step++) {\n    x = x * 2;\n    System.out.println("step " + step + ": " + x);\n}\nSystem.out.println(x);',
      JS_LINES + '\nlet x = Number(lines[0]);\nfor (let step = 1; step <= 5; step++) {\n    x = x * 2;\n    console.log("step " + step + ": " + x);\n}\nconsole.log(x);',
      hints=["Print inside the loop to see each step.", "Steps go from 1 to 5."], mistake="Starting step at 0, which numbers the steps 0 to 4."),
    # 12 two kinds of error
    W((TO_INT_C, 'char s1[100], s2[100];\nfgets(s1, 100, stdin);\nfgets(s2, 100, stdin);\ns1[strcspn(s1, "\\n")] = \'\\0\';\ns2[strcspn(s2, "\\n")] = \'\\0\';\nint a, b;\nif (!toInt(s1, &a) || !toInt(s2, &b)) {\n    printf("Not a number\\n");\n} else if (b == 0) {\n    printf("Cannot divide by zero\\n");\n} else {\n    printf("%g\\n", (double) a / b);\n}'),
      (TO_INT_CPP, 'string s1, s2;\ngetline(cin, s1);\ngetline(cin, s2);\ntry {\n    int a = toInt(s1);\n    int b = toInt(s2);\n    if (b == 0) {\n        throw runtime_error("zero");\n    }\n    cout << (double) a / b << endl;\n} catch (invalid_argument& e) {\n    cout << "Not a number" << endl;\n} catch (runtime_error& e) {\n    cout << "Cannot divide by zero" << endl;\n}'),
      SC + 'try {\n    int a = Integer.parseInt(sc.nextLine());\n    int b = Integer.parseInt(sc.nextLine());\n    int check = a / b;\n    System.out.println((double) a / b);\n} catch (NumberFormatException e) {\n    System.out.println("Not a number");\n} catch (ArithmeticException e) {\n    System.out.println("Cannot divide by zero");\n}',
      (TO_INT_JS.replace('"not a whole number"', '"Not a number"'), JS_LINES + '\ntry {\n    const a = toInt(lines[0]);\n    const b = toInt(lines[1]);\n    if (b === 0) {\n        throw new Error("Cannot divide by zero");\n    }\n    console.log(a / b);\n} catch (e) {\n    console.log(e.message);\n}'),
      hints={"c": ["Check both lines with toInt first.", "Then check b == 0, then divide."], "cpp": ["A try can have more than one catch.", "Each catch handles one kind of error."],
             "java": ["A try can have more than one catch.", "Each catch handles one kind of error."], "javascript": ["One catch gets every error.", "Give each error its own message and print e.message."]},
      mistake={"c": "Checking b == 0 before checking that the lines are numbers.", "cpp": "Catching every error with catch (...), which hides other mistakes.",
               "java": "Catching Exception, which hides other mistakes.", "javascript": "Printing the same message for every error."},
      notes={"c": N_C, "cpp": N_CPP + " Dividing by 0 does not throw in C++, so the program throws runtime_error itself.", "java": N_JAVA + " The whole-number a / b throws ArithmeticException when b is 0.",
             "javascript": N_JS + " JavaScript has one catch per try, so each error carries its own message."}),
    # 13 validate an age
    W(("int readAge(const char *text) {\n    char *end;\n    long n = strtol(text, &end, 10);\n    if (end == text || *end != '\\0' || n < 0 || n > 120) {\n        return -1;\n    }\n    return (int) n;\n}",
       LINE_C + 'int age = readAge(line);\nif (age == -1) {\n    printf("Invalid age\\n");\n} else {\n    printf("Age %d\\n", age);\n}'),
      (TO_INT_CPP + "\n\nint readAge(string text) {\n    int n = toInt(text);\n    if (n < 0 || n > 120) {\n        throw invalid_argument(\"out of range\");\n    }\n    return n;\n}",
       'string line;\ngetline(cin, line);\ntry {\n    int age = readAge(line);\n    cout << "Age " << age << endl;\n} catch (invalid_argument& e) {\n    cout << "Invalid age" << endl;\n}'),
      ("static int readAge(String text) {\n    int n = Integer.parseInt(text);\n    if (n < 0 || n > 120) {\n        throw new IllegalArgumentException(\"out of range\");\n    }\n    return n;\n}",
       SC + 'try {\n    System.out.println("Age " + readAge(sc.nextLine()));\n} catch (IllegalArgumentException e) {\n    System.out.println("Invalid age");\n}'),
      (TO_INT_JS + "\n\nfunction readAge(text) {\n    const n = toInt(text);\n    if (n < 0 || n > 120) {\n        throw new Error(\"out of range\");\n    }\n    return n;\n}",
       JS_LINES + '\ntry {\n    console.log("Age " + readAge(lines[0]));\n} catch (e) {\n    console.log("Invalid age");\n}'),
      text={"c": "Write a function `readAge(text)` that returns the age as a whole number, or -1 if the text is not a number or the age is below 0 or above 120. Read a line and print `Age <n>` or `Invalid age`.",
            "cpp": "Write a function `readAge(text)` that returns the age as a whole number, throwing invalid_argument if the text is not a number or the age is below 0 or above 120. Read a line and print `Age <n>` or `Invalid age`.",
            "java": "Write a method `readAge(text)` that returns the age as a whole number, throwing IllegalArgumentException if the text is not a number or the age is below 0 or above 120. Read a line and print `Age <n>` or `Invalid age`.",
            "javascript": "Write a function `readAge(text)` that returns the age as a whole number, throwing an Error if the text is not a number or the age is below 0 or above 120. Read a line and print `Age <n>` or `Invalid age`."},
      hints={"c": ["strtol and end tell if the text is a number.", "-1 can never be a real age, so it can mean invalid."], "cpp": ["toInt already throws invalid_argument for bad text.", "Throw your own invalid_argument for a bad range."],
             "java": ["NumberFormatException is a kind of IllegalArgumentException, so one catch handles both.", "Throw your own for a bad range."], "javascript": ["toInt already throws for bad text.", "Throw your own Error for a bad range."]},
      mistake={"c": "Forgetting to check for -1, which prints Age -1.", "*": "Returning -1 for bad ages instead of throwing, which then prints Age -1."},
      notes={"c": N_C + " -1 is the sign for invalid here, because no real age is -1.", "cpp": N_CPP, "java": "NumberFormatException is a kind of IllegalArgumentException, so catching IllegalArgumentException catches both.", "javascript": N_JS}),
    # 14 finally runs
    W((TO_INT_C, LINE_C + 'int n;\nif (toInt(line, &n)) {\n    printf("%d\\n", n);\n} else {\n    printf("Bad input\\n");\n}\nprintf("Done\\n");'),
      (TO_INT_CPP, 'string line;\ngetline(cin, line);\ntry {\n    cout << toInt(line) << endl;\n} catch (invalid_argument& e) {\n    cout << "Bad input" << endl;\n}\ncout << "Done" << endl;'),
      SC + 'try {\n    System.out.println(Integer.parseInt(sc.nextLine()));\n} catch (NumberFormatException e) {\n    System.out.println("Bad input");\n} finally {\n    System.out.println("Done");\n}',
      (TO_INT_JS, JS_LINES + '\ntry {\n    console.log(toInt(lines[0]));\n} catch (e) {\n    console.log("Bad input");\n} finally {\n    console.log("Done");\n}'),
      title={"c": "Done at the end", "cpp": "Done at the end"},
      text={"c": "Read a line. Try to turn it into a whole number and print it. Print `Bad input` for text that is not a number. Whatever happens, print `Done` at the end.",
            "cpp": "Read a line. Try to turn it into a whole number and print it. Print `Bad input` for text that is not a number. Whatever happens, print `Done` at the end.",
            "java": "Read a line. Try to turn it into a whole number and print it. Whatever happens, print `Done` at the end using finally. Print `Bad input` for text that is not a number.",
            "javascript": "Read a line. Try to turn it into a whole number and print it. Whatever happens, print `Done` at the end using finally. Print `Bad input` for text that is not a number."},
      hints={"c": ["Check the line with toInt.", "Print Done after the if, so it always runs."], "cpp": ["Catch invalid_argument for bad text.", "Print Done after the try and catch, so it always runs."],
             "java": ["finally runs whether there was an error or not.", "It comes after the catch block."], "javascript": ["finally runs whether there was an error or not.", "It comes after the catch block."]},
      mistake="Putting Done in both branches, which is harder to keep right.",
      notes={"c": N_C + " There is no finally, so Done simply comes after the if.", "cpp": "C++ has no finally; code after the try and catch runs either way.", "java": N_JAVA, "javascript": N_JS}),
    # 15 debug the max
    W('int nums[100];\nint n = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    n++;\n}\nint best = nums[0];\nfor (int i = 0; i < n; i++) {\n    if (nums[i] > best) {\n        best = nums[i];\n    }\n}\nprintf("%d\\n", best);',
      "vector<int> nums;\nint x;\nwhile (cin >> x) {\n    nums.push_back(x);\n}\nint best = nums[0];\nfor (int v : nums) {\n    if (v > best) {\n        best = v;\n    }\n}\ncout << best << endl;",
      SC + 'String[] parts = sc.nextLine().trim().split(" ");\nint best = Integer.parseInt(parts[0]);\nfor (String p : parts) {\n    int v = Integer.parseInt(p);\n    if (v > best) {\n        best = v;\n    }\n}\nSystem.out.println(best);',
      JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\nlet best = nums[0];\nfor (const v of nums) {\n    if (v > best) {\n        best = v;\n    }\n}\nconsole.log(best);',
      text={"c": "This is a broken way to find the largest number: it starts best at 0. Write a correct version that reads a line of whole numbers (may all be negative) and prints the largest, with a loop.",
            "cpp": "This is a broken way to find the largest number: it starts best at 0. Write a correct version that reads a line of whole numbers (may all be negative) and prints the largest, without max_element.",
            "java": "This is a broken way to find the largest number: it starts best at 0. Write a correct version that reads a line of whole numbers (may all be negative) and prints the largest, without Math.max.",
            "javascript": "This is a broken way to find the largest number: it starts best at 0. Write a correct version that reads a line of whole numbers (may all be negative) and prints the largest, without Math.max."},
      hints=["Starting at 0 is wrong when all numbers are negative.", "Start best at the first number instead."], mistake="Starting best at 0, which prints 0 for -5 -2 -8."),
]
