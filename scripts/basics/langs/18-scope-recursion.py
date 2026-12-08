from kit import JS_LINES, LANGS, F, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"
ONE = {"c": 'int n;\nscanf("%d", &n);\n', "cpp": "int n;\ncin >> n;\n", "java": SC + "int n = sc.nextInt();\n", "javascript": JS_LINES + "\nconst n = Number(lines[0]);\n"}
TWO = {"c": 'int a, b;\nscanf("%d %d", &a, &b);\n', "cpp": "int a, b;\ncin >> a >> b;\n", "java": SC + "int a = sc.nextInt();\nint b = sc.nextInt();\n",
       "javascript": JS_LINES + '\nconst [a, b] = lines[0].split(" ").map(Number);\n'}
NUMS = {
    "c": 'int nums[100];\nint n = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    n++;\n}\n',
    "cpp": "vector<int> nums;\nint x;\nwhile (cin >> x) {\n    nums.push_back(x);\n}\n",
    "java": SC + 'String[] parts = sc.nextLine().trim().split(" ");\nint[] nums = new int[parts.length];\nfor (int i = 0; i < parts.length; i++) {\n    nums[i] = Integer.parseInt(parts[i]);\n}\n',
    "javascript": JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\n',
}
WORD = {"c": 'char s[200];\nscanf("%199s", s);\n', "cpp": "string s;\ncin >> s;\n", "java": SC + "String s = sc.next();\n", "javascript": JS_LINES + "\nconst s = lines[0];\n"}
P = {"c": 'printf("%d\\n", {});', "cpp": "cout << {} << endl;", "java": "System.out.println({});", "javascript": "console.log({});"}
ST = {"c": "", "cpp": "", "java": "static ", "javascript": ""}


def fn(lang, ret, sig, body):
    """A function: ret and sig use C types; JavaScript drops them and Java adds static (bool becomes boolean)."""
    if lang == "javascript":
        import re

        params = re.sub(r"\b(int|double|char|bool|long long|long|string|String|const char \*|char \*)\s*", "", sig)
        return f"function {params} {{\n{body}\n}}"
    if lang == "java":
        ret = {"bool": "boolean", "string": "String", "long long": "long"}.get(ret, ret)
        sig = sig.replace("string ", "String ")
    return f"{ST[lang]}{ret} {sig} {{\n{body}\n}}"


def ind(s, n=4):
    return "\n".join((" " * n + x) if x else x for x in s.split("\n"))


def same(ret, sig, body, main, ret_js=None):
    """{lang: (top, body)} where the function body and main are written once (C style: == becomes === in JavaScript)."""
    out = {}
    for lang in LANGS:
        b = body if lang != "javascript" else body.replace(" == ", " === ").replace(" != ", " !== ").replace("(n / 10)", "(Math.trunc(n / 10))")
        m = main[lang] if isinstance(main, dict) else main
        out[lang] = (fn(lang, ret, sig, ind(b)), m)
    return out


LEARN = {
    "c": [
        "Scope is where a name can be used. A variable made inside a function (or inside braces) is local: it does not exist outside.",
        "A variable written above all functions is global: every function can read and change it. A local variable with the same name hides it.",
        "Passing values in and returning results is cleaner than changing globals.",
        "Recursion is a function calling itself on a smaller problem. It needs a base case that stops without calling again.",
        "Example: factorial(n) is n * factorial(n - 1), and factorial(0) is 1. Without a base case the calls never stop and the program crashes.",
    ],
    "cpp": [
        "Scope is where a name can be used. A variable made inside a function (or inside braces) is local: it does not exist outside.",
        "A variable written above all functions is global: every function can read and change it. A local variable with the same name hides it.",
        "Passing values in and returning results is cleaner than changing globals.",
        "Recursion is a function calling itself on a smaller problem. It needs a base case that stops without calling again.",
        "Example: factorial(n) is n * factorial(n - 1), and factorial(0) is 1. Without a base case the calls never stop and the program crashes.",
    ],
    "java": [
        "Scope is where a name can be used. A variable made inside a method (or inside braces) is local: it does not exist outside.",
        "A static variable written in the class, outside the methods, can be read and changed by every static method. A local variable with the same name hides it.",
        "Passing values in and returning results is cleaner than changing shared variables.",
        "Recursion is a method calling itself on a smaller problem. It needs a base case that stops without calling again.",
        "Example: factorial(n) is n * factorial(n - 1), and factorial(0) is 1. Without a base case Java stops with a StackOverflowError.",
    ],
    "javascript": [
        "Scope is where a name can be used. A variable made with let or const inside a function (or inside braces) does not exist outside.",
        "A variable made at the top of the file can be read and changed by every function. A local variable with the same name hides it.",
        "Passing values in and returning results is cleaner than changing shared variables.",
        "Recursion is a function calling itself on a smaller problem. It needs a base case that stops without calling again.",
        "Example: factorial(n) is n * factorial(n - 1), and factorial(0) is 1. Without a base case JavaScript stops with a RangeError.",
    ],
}

SAY = {"c": 'printf("{}\\n");', "cpp": 'cout << "{}" << endl;', "java": 'System.out.println("{}");', "javascript": 'console.log("{}");'}
VOID = {"c": "void", "cpp": "void", "java": "void", "javascript": ""}

EXAMPLE = {lang: whole(lang, fn(lang, "void", "countdown(int n)", ind("if (n == 0) {\n    " + SAY[lang].format("Go!") + "\n    return;\n}\n" + P[lang].format("n") + "\ncountdown(n - 1);")), "countdown(3);") for lang in LANGS}

_P1 = {lang: whole(lang, {"c": "int x = 5;\n\n", "cpp": "int x = 5;\n\n", "java": "static int x = 5;\n\n", "javascript": "let x = 5;\n\n"}[lang]
                   + fn(lang, "void", "f()", ind({"javascript": "let x = 10;"}.get(lang, "int x = 10;"))), "f();\n" + P[lang].format("x")) for lang in LANGS}
_P2 = {lang: whole(lang, fn(lang, "int", "f(int n)", ind("if (n == 0) {\n    return 0;\n}\nreturn n + f(n - 1);".replace("==", "===" if lang == "javascript" else "=="))), P[lang].format("f(4)")) for lang in LANGS}
_P3 = {lang: whole(lang, {"c": "int clicks = 0;\n\n", "cpp": "int clicks = 0;\n\n", "java": "static int clicks = 0;\n\n", "javascript": "let clicks = 0;\n\n"}[lang] + fn(lang, "void", "add()", ind("clicks++;")),
                   "add();\nadd();\n" + P[lang].format("clicks")) for lang in LANGS}
_B1 = {lang: whole(lang, fn(lang, "void", "down(int n)", ind(P[lang].format("n") + "\ndown(n - 1);")), "down(3);") for lang in LANGS}
_B2 = {lang: whole(lang, fn(lang, "void", "make()", ind({"javascript": "const secret = 42;"}.get(lang, "int secret = 42;"))), "make();\n" + P[lang].format("secret")) for lang in LANGS}


def _b2_opts(lang):
    code = _B2[lang]
    return [line_of(code, "secret = 42"), line_of(code, "make();"), line_of(code, {"c": ", secret)", "cpp": "<< secret", "java": "(secret)", "javascript": "(secret)"}[lang]), "No line"]


CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["5", "10", "0", "An error"], 0, "The x inside f is a new local variable; the outside x stays 5."),
        predict("What does this print?", _P2[lang], ["4", "10", "0", "24"], 1, "f(4) is 4 + 3 + 2 + 1 + 0 = 10."),
        predict("What does this print?", _P3[lang], ["0", "1", "2", "An error"], 2, "clicks is shared, and each call adds 1 to it."),
        bug("This recursion never stops. What is missing?", _B1[lang], ["A base case that returns when n reaches 0", "A return value", "A global variable", "A loop"], 0,
            "Without a base case, down keeps calling itself until the program crashes."),
        bug("Which line causes an error?", _B2[lang], _b2_opts(lang), 2, "secret only exists inside make."),
    ]
    for lang in LANGS
}

POWER_MAIN = {"c": 'int b, e;\nscanf("%d %d", &b, &e);\nprintf("%d\\n", power(b, e));', "cpp": "int b, e;\ncin >> b >> e;\ncout << power(b, e) << endl;",
              "java": SC + "int b = sc.nextInt();\nint e = sc.nextInt();\nSystem.out.println(power(b, e));",
              "javascript": JS_LINES + '\nconst [b, e] = lines[0].split(" ").map(Number);\nconsole.log(power(b, e));'}
GLOBAL = {"c": "int {} = {};\n\n", "cpp": "int {} = {};\n\n", "java": "static int {} = {};\n\n", "javascript": "let {} = {};\n\n"}

PROBLEMS = [
    F({"c": ('const char *x = "outside";\n\nvoid show() {\n    const char *x = "inside";\n    printf("%s\\n", x);\n}', 'show();\nprintf("%s\\n", x);'),
       "cpp": ('string x = "outside";\n\nvoid show() {\n    string x = "inside";\n    cout << x << endl;\n}', "show();\ncout << x << endl;"),
       "java": ('static String x = "outside";\n\nstatic void show() {\n    String x = "inside";\n    System.out.println(x);\n}', "show();\nSystem.out.println(x);"),
       "javascript": ('let x = "outside";\n\nfunction show() {\n    let x = "inside";\n    console.log(x);\n}', "show();\nconsole.log(x);")},
      hints=["The x inside show is a new local variable, because it is declared there.", "After the call, the outside x is unchanged."]),
    F({lang: (GLOBAL[lang].format("ticks", 0) + fn(lang, "void", "tick()", "    ticks++;"), "tick();\ntick();\ntick();\n" + P[lang].format("ticks")) for lang in LANGS},
      title="Using a shared variable", text="Type this program. A variable made outside the functions can be changed from inside one.",
      hints={"*": ["ticks is made outside every function, so tick can change it.", "Each call adds 1."], "java": ["static int ticks lives in the class, so the static method tick can change it.", "Each call adds 1."]},
      mistake={"*": "Writing int ticks = 0; again inside tick, which makes a new local ticks and leaves the outside one at 0.",
               "javascript": "Writing let ticks = 0; again inside tick, which makes a new local ticks and leaves the outside one at 0."}),
    F({lang: (fn(lang, "void", "countdown(int n)", ind("if (n == 0) {\n    " + SAY[lang].format("Liftoff") + "\n    return;\n}\n" + P[lang].format("n") + "\ncountdown(n - 1);").replace(" == ", " === " if lang == "javascript" else " == ")),
              ONE[lang] + "countdown(n);") for lang in LANGS},
      hints=["The base case is n == 0.", "Each call handles one number and passes n - 1 on."]),
    F({lang: (GLOBAL[lang].format("score", 0) + fn(lang, "void", "addFive()", "    score += 5;"), "addFive();\naddFive();\n" + P[lang].format("score")) for lang in LANGS},
      start={lang: (GLOBAL[lang].format("score", 0) + fn(lang, "void", "addFive()", "    " + ("let" if lang == "javascript" else "int") + " score = 0;\n    score += 5;"), "addFive();\naddFive();\n" + P[lang].format("score")) for lang in LANGS},
      title="Fix the shared update", text="This program should add 5 to the score twice and print 10. It prints 0. Fix it.",
      hints=["The line that declares score inside addFive makes a new local score.", "Remove that line so the function changes the outside score."],
      mistake="Moving the declaration to the end of the function, which still makes a local score."),
    F(same("int", "total(int n)", "if (n == 0) {\n    return 0;\n}\nreturn n + total(n - 1);", {lang: ONE[lang] + P[lang].format("total(n)") for lang in LANGS}),
      start=same("int", "total(int n)", "return n + total(n - 1);", {lang: ONE[lang] + P[lang].format("total(n)") for lang in LANGS}),
      text="This function should return the sum 1 + 2 + ... + n. It never stops calling itself, and the program crashes. Fix it."),
    F({"c": ('void makeMessage(const char *name, char *out) {\n    strcpy(out, "Hi ");\n    strcat(out, name);\n}', 'char name[100];\nscanf("%99s", name);\nchar msg[120];\nmakeMessage(name, msg);\nprintf("%s\\n", msg);'),
       "cpp": ('string makeMessage(string name) {\n    return "Hi " + name;\n}', "string name;\ncin >> name;\nstring msg = makeMessage(name);\ncout << msg << endl;"),
       "java": ('static String makeMessage(String name) {\n    return "Hi " + name;\n}', SC + "String msg = makeMessage(sc.next());\nSystem.out.println(msg);"),
       "javascript": ('function makeMessage(name) {\n    return "Hi " + name;\n}', JS_LINES + "\nconst msg = makeMessage(lines[0]);\nconsole.log(msg);")},
      start={"c": ('void makeMessage(const char *name) {\n    char msg[120];\n    strcpy(msg, "Hi ");\n    strcat(msg, name);\n}', 'char name[100];\nscanf("%99s", name);\nmakeMessage(name);\nprintf("%s\\n", msg);'),
             "cpp": ('void makeMessage(string name) {\n    string msg = "Hi " + name;\n}', "string name;\ncin >> name;\nmakeMessage(name);\ncout << msg << endl;"),
             "java": ('static void makeMessage(String name) {\n    String msg = "Hi " + name;\n}', SC + "makeMessage(sc.next());\nSystem.out.println(msg);"),
             "javascript": ('function makeMessage(name) {\n    const msg = "Hi " + name;\n}', JS_LINES + "\nmakeMessage(lines[0]);\nconsole.log(msg);")},
      text={"c": "This program should print the message the function makes. It does not compile. Fix it by letting the function write the message into an array that main passes in.",
            "cpp": "This program should print the message the function makes. It does not compile. Fix it by returning the message.",
            "java": "This program should print the message the method makes. It does not compile. Fix it by returning the message.",
            "javascript": "This program should print the message the function makes. It crashes. Fix it by returning the message."},
      hints={"c": ["msg only exists inside the function.", "Make msg in main and pass it in as a second parameter, char *out; the function copies the text into it."],
             "*": ["msg only exists inside the function.", "Return it and save the result in main."]},
      mistake={"*": "Making msg global, which works but is harder to follow.", "c": "Returning the local array, which no longer exists once the function ends."},
      notes={"c": "C cannot return a new text safely, so main passes an array and the function fills it with strcpy and strcat."}),
    F(same("int", "power2(int n)", "if (n == 0) {\n    return 1;\n}\nreturn 2 * power2(n - 1);", {lang: ONE[lang] + P[lang].format("power2(n)") for lang in LANGS}),
      start=same("int", "power2(int n)", "if (n == 0) {\n    return 1;\n}\nreturn 2 * power2(n);", {lang: ONE[lang] + P[lang].format("power2(n)") for lang in LANGS}),
      text="This function should return 2 to the power n. It never stops calling itself, and the program crashes. Fix it."),
    F(same("void", "count(int n)", "if (n == 0) {\n    return;\n}\ncount(n - 1);\nPRINT", {lang: ONE[lang] + "count(n);" for lang in LANGS}),
      start=same("void", "count(int n)", "if (n == 0) {\n    return;\n}\nPRINT\ncount(n - 1);", {lang: ONE[lang] + "count(n);" for lang in LANGS})),
    F(same("int", "f(int n)", "if (n == 0) {\n    return 1;\n}\nreturn n * f(n - 1);", {lang: ONE[lang] + P[lang].format("f(n)") for lang in LANGS}),
      start=same("int", "f(int n)", "if (n == 0) {\n    return 0;\n}\nreturn n + f(n - 1);", {lang: ONE[lang] + P[lang].format("f(n)") for lang in LANGS})),
    F({lang: (fn(lang, "int", "add(int total, int amount)", "    return total + amount;"),
              {"c": 'int total = 0;\nint x;\nwhile (scanf("%d", &x) == 1) {\n    total = add(total, x);\n    printf("%d\\n", total);\n}',
               "cpp": "int total = 0;\nint x;\nwhile (cin >> x) {\n    total = add(total, x);\n    cout << total << endl;\n}",
               "java": SC + 'int total = 0;\nfor (String p : sc.nextLine().trim().split(" ")) {\n    total = add(total, Integer.parseInt(p));\n    System.out.println(total);\n}',
               "javascript": JS_LINES + '\nlet total = 0;\nfor (const p of lines[0].trim().split(" ")) {\n    total = add(total, Number(p));\n    console.log(total);\n}'}[lang]) for lang in LANGS},
      start={lang: (GLOBAL[lang].format("total", 0) + fn(lang, "void", "add(int amount)", "    total += amount;"),
                    {"c": 'int x;\nwhile (scanf("%d", &x) == 1) {\n    add(x);\n}\nprintf("%d\\n", total);', "cpp": "int x;\nwhile (cin >> x) {\n    add(x);\n}\ncout << total << endl;",
                     "java": SC + 'for (String p : sc.nextLine().trim().split(" ")) {\n    add(Integer.parseInt(p));\n}\nSystem.out.println(total);',
                     "javascript": JS_LINES + '\nfor (const p of lines[0].trim().split(" ")) {\n    add(Number(p));\n}\nconsole.log(total);'}[lang]) for lang in LANGS},
      text="This program uses a shared total and prints only the final total. Change add so it takes the total and an amount and returns the new total, with no shared variable, and print the total after each number.",
      title="Pass instead of sharing", hints=["Give add two parameters and make it return the sum.", "Save the returned value back into total in main."]),
    F(same("long long", "fact(int n)", "if (n == 0) {\n    return 1;\n}\nreturn n * fact(n - 1);", {lang: ONE[lang] + P[lang].format("fact(n)").replace("%d", "%lld") for lang in LANGS}),
      notes={"c": "long long holds the bigger results; it prints with %lld.", "cpp": "long long holds the bigger results.", "java": "long holds the bigger results."}),
    F(same("int", "power(int b, int e)", "if (e == 0) {\n    return 1;\n}\nreturn b * power(b, e - 1);", POWER_MAIN)),
    F(same("int", "fib(int n)", "if (n < 2) {\n    return n;\n}\nreturn fib(n - 1) + fib(n - 2);", {lang: ONE[lang] + P[lang].format("fib(n)") for lang in LANGS}),
      hints=["There are two base cases: 0 and 1.", "if (n < 2) return n; covers both."]),
    F(same("int", "digits(int n)", "if (n < 10) {\n    return n;\n}\nreturn n % 10 + digits(n / 10);", {lang: ONE[lang] + P[lang].format("digits(n)") for lang in LANGS}),
      hints={"*": ["A one-digit number is its own sum.", "Add the last digit, n % 10, to the sum of the rest, digits(n / 10)."], "javascript": ["A one-digit number is its own sum.", "Add the last digit, n % 10, to the sum of the rest, digits(Math.trunc(n / 10))."]},
      mistake={"*": "Making n a double, so n / 10 keeps a decimal part.", "javascript": "Writing digits(n / 10) without Math.trunc, which keeps a decimal part."}),
    F({"c": ("void rev(const char *s) {\n    if (s[0] == '\\0') {\n        return;\n    }\n    rev(s + 1);\n    printf(\"%c\", s[0]);\n}", 'char s[200];\nscanf(" %199[^\\n]", s);\nrev(s);\nprintf("\\n");'),
       "cpp": ('string rev(string s) {\n    if (s == "") {\n        return "";\n    }\n    return rev(s.substr(1)) + s[0];\n}', "string s;\ngetline(cin, s);\ncout << rev(s) << endl;"),
       "java": ('static String rev(String s) {\n    if (s.equals("")) {\n        return "";\n    }\n    return rev(s.substring(1)) + s.charAt(0);\n}', SC + "System.out.println(rev(sc.nextLine()));"),
       "javascript": ('function rev(s) {\n    if (s === "") {\n        return "";\n    }\n    return rev(s.slice(1)) + s[0];\n}', JS_LINES + "\nconsole.log(rev(lines[0]));")},
      text={"c": "Write a recursive function `rev(s)` that prints s backwards: for the empty text print nothing, otherwise print the reverse of the rest (s + 1) and then the first char. Read a line and call it.",
            "cpp": "Write a recursive function `rev(s)` that returns s backwards: the empty string reverses to itself, otherwise rev(s.substr(1)) + s[0]. Read a line and print the result.",
            "java": "Write a recursive method `rev(s)` that returns s backwards: the empty String reverses to itself, otherwise rev(s.substring(1)) + s.charAt(0). Read a line and print the result.",
            "javascript": "Write a recursive function `rev(s)` that returns s backwards: the empty text reverses to itself, otherwise rev(s.slice(1)) + s[0]. Read a line and print the result."},
      hints={"c": ["s + 1 is the text without its first char.", "Print the first char after the recursive call, so it comes out last."], "*": ["The base case is the empty text.", "Put the first letter at the end of the reversed rest."]},
      mistake={"c": "Printing the first char before the call, which prints the text unchanged.", "*": "Putting the first letter in front of the reversed rest, which gives the text unchanged."},
      notes={"c": "C cannot build new text easily, so the function prints the letters on the way back from the calls."}),
    F(same("void", "wave(int n)", "if (n == 0) {\n    return;\n}\nPRINT\nwave(n - 1);\nPRINT", {lang: ONE[lang] + "wave(n);" for lang in LANGS})),
    F({"c": ("int listSum(int nums[], int n) {\n    if (n == 0) {\n        return 0;\n    }\n    return nums[0] + listSum(nums + 1, n - 1);\n}", NUMS["c"] + 'printf("%d\\n", listSum(nums, n));'),
       "cpp": ("int listSum(vector<int> &nums, int i) {\n    if (i == (int) nums.size()) {\n        return 0;\n    }\n    return nums[i] + listSum(nums, i + 1);\n}", NUMS["cpp"] + "cout << listSum(nums, 0) << endl;"),
       "java": ("static int listSum(int[] nums, int i) {\n    if (i == nums.length) {\n        return 0;\n    }\n    return nums[i] + listSum(nums, i + 1);\n}", NUMS["java"] + "System.out.println(listSum(nums, 0));"),
       "javascript": ("function listSum(nums) {\n    if (nums.length === 0) {\n        return 0;\n    }\n    return nums[0] + listSum(nums.slice(1));\n}", NUMS["javascript"] + "console.log(listSum(nums));")},
      text={"c": "Write a recursive function `listSum(nums, n)` that returns the total of an array of n numbers: 0 when n is 0, else nums[0] + listSum(nums + 1, n - 1). Read a line of numbers and print the result.",
            "cpp": "Write a recursive function `listSum(nums, i)` that returns the total of the numbers from position i to the end: 0 when i is past the end, else nums[i] + listSum(nums, i + 1). Read a line of numbers and print listSum(nums, 0).",
            "java": "Write a recursive method `listSum(nums, i)` that returns the total of the numbers from position i to the end: 0 when i is past the end, else nums[i] + listSum(nums, i + 1). Read a line of numbers and print listSum(nums, 0).",
            "javascript": "Write a recursive function `listSum(nums)` that returns the total of an array: 0 for an empty array, else nums[0] + listSum(nums.slice(1)). Read a line of numbers and print the result."},
      hints={"c": ["An empty part (n == 0) has a total of 0.", "nums + 1 is the array without its first item."], "cpp": ["Past the end, the total is 0.", "Each call moves i one step on."], "java": ["Past the end, the total is 0.", "Each call moves i one step on."],
             "javascript": ["The empty array has a total of 0.", "nums.slice(1) is the array without the first item."]},
      mistake={"*": "Calling with the same position again, which never stops.", "javascript": "Passing nums[1] instead of nums.slice(1), which passes a number, not an array."},
      notes={"c": "nums + 1 points at the second item, so the call sees the rest of the array.", "cpp": "The position i moves on instead of making a smaller copy of the vector; & avoids copying it at all.",
             "java": "The position i moves on instead of making a smaller copy of the array."}),
    F({"c": ("int biggest(int nums[], int n) {\n    if (n == 1) {\n        return nums[0];\n    }\n    int rest = biggest(nums + 1, n - 1);\n    if (nums[0] > rest) {\n        return nums[0];\n    }\n    return rest;\n}", NUMS["c"] + 'printf("%d\\n", biggest(nums, n));'),
       "cpp": ("int biggest(vector<int> &nums, int i) {\n    if (i == (int) nums.size() - 1) {\n        return nums[i];\n    }\n    int rest = biggest(nums, i + 1);\n    if (nums[i] > rest) {\n        return nums[i];\n    }\n    return rest;\n}", NUMS["cpp"] + "cout << biggest(nums, 0) << endl;"),
       "java": ("static int biggest(int[] nums, int i) {\n    if (i == nums.length - 1) {\n        return nums[i];\n    }\n    int rest = biggest(nums, i + 1);\n    if (nums[i] > rest) {\n        return nums[i];\n    }\n    return rest;\n}", NUMS["java"] + "System.out.println(biggest(nums, 0));"),
       "javascript": ("function biggest(nums) {\n    if (nums.length === 1) {\n        return nums[0];\n    }\n    const rest = biggest(nums.slice(1));\n    if (nums[0] > rest) {\n        return nums[0];\n    }\n    return rest;\n}", NUMS["javascript"] + "console.log(biggest(nums));")},
      text={"*": "Write a recursive function `biggest` that returns the largest number without a ready-made max: the last item alone is the biggest of itself; otherwise compare the first item with the biggest of the rest. Read a line of numbers and print the result."},
      hints=["The base case is a part with one item.", "Find the biggest of the rest, then compare."], mistake="Using an empty part as the base case and returning 0, which is wrong when all the numbers are negative."),
    F({"c": ("bool pal(const char *s, int i, int j) {\n    if (i >= j) {\n        return true;\n    }\n    if (s[i] != s[j]) {\n        return false;\n    }\n    return pal(s, i + 1, j - 1);\n}", WORD["c"] + 'if (pal(s, 0, strlen(s) - 1)) {\n    printf("Yes\\n");\n} else {\n    printf("No\\n");\n}'),
       "cpp": ('bool pal(string s) {\n    if (s.size() <= 1) {\n        return true;\n    }\n    if (s[0] != s[s.size() - 1]) {\n        return false;\n    }\n    return pal(s.substr(1, s.size() - 2));\n}', WORD["cpp"] + 'if (pal(s)) {\n    cout << "Yes" << endl;\n} else {\n    cout << "No" << endl;\n}'),
       "java": ('static boolean pal(String s) {\n    if (s.length() <= 1) {\n        return true;\n    }\n    if (s.charAt(0) != s.charAt(s.length() - 1)) {\n        return false;\n    }\n    return pal(s.substring(1, s.length() - 1));\n}', WORD["java"] + 'if (pal(s)) {\n    System.out.println("Yes");\n} else {\n    System.out.println("No");\n}'),
       "javascript": ('function pal(s) {\n    if (s.length <= 1) {\n        return true;\n    }\n    if (s[0] !== s[s.length - 1]) {\n        return false;\n    }\n    return pal(s.slice(1, -1));\n}', WORD["javascript"] + 'if (pal(s)) {\n    console.log("Yes");\n} else {\n    console.log("No");\n}')},
      text={"c": "Write a recursive function `pal(s, i, j)` that returns true if the part of s from position i to j reads the same backwards: when i >= j it is; otherwise s[i] and s[j] must match and the part from i + 1 to j - 1 must be a palindrome. Read a word and print `Yes` or `No`.",
            "*": "Write a recursive function `pal(s)` that returns true if s reads the same backwards: texts of length 0 or 1 are palindromes; otherwise the first and last letters must match and the middle must be a palindrome. Read a word and print `Yes` or `No`."},
      hints={"c": ["Positions i and j move towards each other.", "Return false as soon as the two ends do not match."], "cpp": ["s.substr(1, s.size() - 2) is the word without its first and last letters.", "Return false as soon as the ends do not match."],
             "java": ["s.substring(1, s.length() - 1) is the word without its first and last letters.", "Return false as soon as the ends do not match."],
             "javascript": ["s.slice(1, -1) is the word without its first and last letters.", "Return false as soon as the ends do not match."]},
      mistake="Forgetting the length 0 case, which breaks for words with an even length.",
      notes={"c": "Instead of cutting the text, two positions mark the part still to check."}),
    F({"c": ("void binary(int n) {\n    if (n >= 2) {\n        binary(n / 2);\n    }\n    printf(\"%d\", n % 2);\n}", ONE["c"] + 'binary(n);\nprintf("\\n");'),
       "cpp": ("string binary(int n) {\n    if (n < 2) {\n        return to_string(n);\n    }\n    return binary(n / 2) + to_string(n % 2);\n}", ONE["cpp"] + "cout << binary(n) << endl;"),
       "java": ("static String binary(int n) {\n    if (n < 2) {\n        return String.valueOf(n);\n    }\n    return binary(n / 2) + (n % 2);\n}", ONE["java"] + "System.out.println(binary(n));"),
       "javascript": ("function binary(n) {\n    if (n < 2) {\n        return String(n);\n    }\n    return binary(Math.floor(n / 2)) + String(n % 2);\n}", ONE["javascript"] + "console.log(binary(n));")},
      text={"c": "Write a recursive function `binary(n)` that prints the binary digits of a whole number n (0 or more): first the binary digits of n / 2 (when n is 2 or more), then n % 2. Read n and call it.",
            "*": "Write a recursive function `binary(n)` that returns the binary digits of a whole number n (0 or more) as text: for n < 2 it is n itself, else binary(n / 2) followed by n % 2. Read n and print the result."},
      hints={"*": ["The last binary digit is n % 2.", "The rest are the binary digits of n / 2."], "javascript": ["The last binary digit is n % 2.", "The rest are the binary digits of Math.floor(n / 2)."]},
      mistake="Putting n % 2 first, which reverses the digits.", notes={"c": "C cannot build new text easily, so the function prints the digits; the call comes first, so they come out in the right order."}),
    F({"c": ("int count(const char *s, char ch) {\n    if (s[0] == '\\0') {\n        return 0;\n    }\n    if (s[0] == ch) {\n        return 1 + count(s + 1, ch);\n    }\n    return count(s + 1, ch);\n}", 'char s[200];\nchar ch;\nscanf("%199s %c", s, &ch);\nprintf("%d\\n", count(s, ch));'),
       "cpp": ('int count(string s, char ch) {\n    if (s == "") {\n        return 0;\n    }\n    if (s[0] == ch) {\n        return 1 + count(s.substr(1), ch);\n    }\n    return count(s.substr(1), ch);\n}', "string s;\nchar ch;\ncin >> s >> ch;\ncout << count(s, ch) << endl;"),
       "java": ('static int count(String s, char ch) {\n    if (s.equals("")) {\n        return 0;\n    }\n    if (s.charAt(0) == ch) {\n        return 1 + count(s.substring(1), ch);\n    }\n    return count(s.substring(1), ch);\n}', SC + "String s = sc.next();\nchar ch = sc.next().charAt(0);\nSystem.out.println(count(s, ch));"),
       "javascript": ('function count(s, ch) {\n    if (s === "") {\n        return 0;\n    }\n    if (s[0] === ch) {\n        return 1 + count(s.slice(1), ch);\n    }\n    return count(s.slice(1), ch);\n}', JS_LINES + "\nconsole.log(count(lines[0], lines[1][0]));")},
      hints=["The empty text has no letters.", "Check the first letter, then count in the rest."]),
    F(same("int", "gcd(int a, int b)", "if (b == 0) {\n    return a;\n}\nreturn gcd(b, a % b);", {lang: TWO[lang] + P[lang].format("gcd(a, b)") for lang in LANGS})),
    F(same("int", "ways(int n)", "if (n <= 1) {\n    return 1;\n}\nreturn ways(n - 1) + ways(n - 2);", {lang: ONE[lang] + P[lang].format("ways(n)") for lang in LANGS})),
    F({"c": ('int count = 0;\n\nint flat(const char *s, int i) {\n    i++;\n    while (s[i] != \']\') {\n        if (s[i] == \'[\') {\n            i = flat(s, i);\n        } else if (isdigit(s[i])) {\n            if (count > 0) {\n                printf(", ");\n            }\n            printf("%d", atoi(s + i));\n            count++;\n            while (isdigit(s[i])) {\n                i++;\n            }\n            continue;\n        }\n        i++;\n    }\n    return i;\n}',
             'printf("[");\nflat("[1, [2, 3], [4, [5, [6]]], 7]", 0);\nprintf("]\\n");'),
       "cpp": ('void flat(const string &s, int &i, vector<int> &out) {\n    i++;\n    while (s[i] != \']\') {\n        if (s[i] == \'[\') {\n            flat(s, i, out);\n            continue;\n        } else if (isdigit(s[i])) {\n            int x = 0;\n            while (isdigit(s[i])) {\n                x = x * 10 + (s[i] - \'0\');\n                i++;\n            }\n            out.push_back(x);\n            continue;\n        }\n        i++;\n    }\n    i++;\n}',
               'vector<int> out;\nint i = 0;\nflat("[1, [2, 3], [4, [5, [6]]], 7]", i, out);\ncout << "[";\nfor (int k = 0; k < (int) out.size(); k++) {\n    cout << (k > 0 ? ", " : "") << out[k];\n}\ncout << "]" << endl;'),
       "java": ("static List<Integer> flat(List<?> items) {\n    List<Integer> out = new ArrayList<>();\n    for (Object x : items) {\n        if (x instanceof List) {\n            out.addAll(flat((List<?>) x));\n        } else {\n            out.add((Integer) x);\n        }\n    }\n    return out;\n}",
                "List<Object> items = List.of(1, List.of(2, 3), List.of(4, List.of(5, List.of(6))), 7);\nSystem.out.println(flat(items));"),
       "javascript": ("function flat(items) {\n    let out = [];\n    for (const x of items) {\n        if (Array.isArray(x)) {\n            out = out.concat(flat(x));\n        } else {\n            out.push(x);\n        }\n    }\n    return out;\n}",
                      'console.log("[" + flat([1, [2, 3], [4, [5, [6]]], 7]).join(", ") + "]");')},
      start={"c": ("int count = 0;\n\nint flat(const char *s, int i) {\n    // s[i] is a '['; print the numbers up to the matching ']' and return its position\n    return i;\n}", 'printf("[");\nflat("[1, [2, 3], [4, [5, [6]]], 7]", 0);\nprintf("]\\n");'),
             "cpp": ("void flat(const string &s, int &i, vector<int> &out) {\n    // s[i] is a '['; add the numbers up to the matching ']' to out and move i past it\n}",
                     'vector<int> out;\nint i = 0;\nflat("[1, [2, 3], [4, [5, [6]]], 7]", i, out);\ncout << "[";\nfor (int k = 0; k < (int) out.size(); k++) {\n    cout << (k > 0 ? ", " : "") << out[k];\n}\ncout << "]" << endl;'),
             "java": ("static List<Integer> flat(List<?> items) {\n    // your code here\n    return new ArrayList<>();\n}", "List<Object> items = List.of(1, List.of(2, 3), List.of(4, List.of(5, List.of(6))), 7);\nSystem.out.println(flat(items));"),
             "javascript": ("function flat(items) {\n    // your code here\n    return [];\n}", 'console.log("[" + flat([1, [2, 3], [4, [5, [6]]], 7]).join(", ") + "]");')},
      title={"c": "Flatten a list written as text", "cpp": "Flatten a list written as text"},
      text={"c": "C has no list that holds both numbers and lists, so the nested list `[1, [2, 3], [4, [5, [6]]], 7]` is given as text. Write a recursive function `flat(s, i)` that starts at a `[`, prints every number up to its matching `]` (calling itself for each inner `[`), and returns the position of that `]`. Print `[1, 2, 3, 4, 5, 6, 7]`.",
            "cpp": "C++ has no list that holds both numbers and lists, so the nested list `[1, [2, 3], [4, [5, [6]]], 7]` is given as text. Write a recursive function `flat(s, i, out)` that starts at a `[`, adds every number up to its matching `]` to out (calling itself for each inner `[`) and moves i past it. Print the flat list.",
            "java": "Write a recursive method `flat(items)` that takes a List that may contain Lists (to any depth) and returns one flat List of all the numbers. Use `x instanceof List`. Print the result for the list shown.",
            "javascript": "Write a recursive function `flat(items)` that takes an array that may contain arrays (to any depth) and returns one flat array of all the numbers. Use `Array.isArray(x)`. Print the result for the array shown."},
      hints={"c": ["Inside the loop, a '[' means a list inside: call flat and carry on after its ']'.", "A digit starts a number: atoi(s + i) reads it; skip its digits and print it after \", \" when it is not the first."],
             "cpp": ["Inside the loop, a '[' means a list inside: call flat, which moves i past its ']'.", "A digit starts a number: build it digit by digit and push it to out."],
             "java": ["Loop over the items.", "If an item is a List, flatten it with a recursive call and addAll the result."],
             "javascript": ["Loop over the items.", "If an item is an array, flatten it with a recursive call and concat the result."]},
      mistake={"c": "Forgetting to move past the ']' of an inner list, which ends the outer list too early.", "cpp": "Forgetting to move past the ']' of an inner list, which ends the outer list too early.",
               "java": "Using add for the inner result, which puts a List inside the List again.", "javascript": "Using push for the inner result, which puts an array inside the array again."},
      notes={"c": "count, the number of numbers printed so far, is a global so every call can see it.", "java": "List<?> is a list of any kind of item; (Integer) x and (List<?>) x tell Java what an item is."}),
    F({"c": ('void hanoi(int n, char src, char via, char dst) {\n    if (n == 0) {\n        return;\n    }\n    hanoi(n - 1, src, dst, via);\n    printf("Move %c to %c\\n", src, dst);\n    hanoi(n - 1, via, src, dst);\n}', ONE["c"] + "hanoi(n, 'A', 'B', 'C');"),
       "cpp": ('void hanoi(int n, char src, char via, char dst) {\n    if (n == 0) {\n        return;\n    }\n    hanoi(n - 1, src, dst, via);\n    cout << "Move " << src << " to " << dst << endl;\n    hanoi(n - 1, via, src, dst);\n}', ONE["cpp"] + "hanoi(n, 'A', 'B', 'C');"),
       "java": ('static void hanoi(int n, char src, char via, char dst) {\n    if (n == 0) {\n        return;\n    }\n    hanoi(n - 1, src, dst, via);\n    System.out.println("Move " + src + " to " + dst);\n    hanoi(n - 1, via, src, dst);\n}', ONE["java"] + "hanoi(n, 'A', 'B', 'C');"),
       "javascript": ('function hanoi(n, src, via, dst) {\n    if (n === 0) {\n        return;\n    }\n    hanoi(n - 1, src, dst, via);\n    console.log("Move " + src + " to " + dst);\n    hanoi(n - 1, via, src, dst);\n}', ONE["javascript"] + 'hanoi(n, "A", "B", "C");')}),
]

# PRINT in the bodies written once: print n
for _x in PROBLEMS:
    for _lang in LANGS:
        _x["code"][_lang] = _x["code"][_lang].replace("PRINT", P[_lang].format("n"))
        if isinstance(_x.get("start"), dict) and isinstance(_x["start"].get(_lang), str):
            _x["start"][_lang] = _x["start"][_lang].replace("PRINT", P[_lang].format("n"))
