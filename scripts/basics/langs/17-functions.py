from kit import CPP, JAVA, JS, JS_LINES, LANGS, C, X, bug, predict

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}
SC = "Scanner sc = new Scanner(System.in);\n"


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def prog(lang, top, body):
    top, body = top.strip("\n"), body.strip("\n")
    if lang == "c":
        return C(body, top=top)
    if lang == "cpp":
        return CPP(body, top=top)
    if lang == "java":
        return JAVA(body, top=top)
    return JS(top + "\n\n" + body if top else body)


def F(code, start=None, **kw):
    """code: {lang: (functions, main body)}; start: the same, for the starter."""
    if start is not None:
        kw["start"] = {lang: prog(lang, *start[lang]) for lang in LANGS}
    return X(*[prog(lang, *code[lang]) for lang in LANGS], **kw)


NUMS = {
    "c": 'int nums[100];\nint n = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    n++;\n}\n',
    "cpp": "vector<int> nums;\nint x;\nwhile (cin >> x) {\n    nums.push_back(x);\n}\n",
    "java": SC + 'String[] parts = sc.nextLine().trim().split(" ");\nint[] nums = new int[parts.length];\nfor (int i = 0; i < parts.length; i++) {\n    nums[i] = Integer.parseInt(parts[i]);\n}\n',
    "javascript": JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\n',
}
ONE_INT = {"c": "int n;\nscanf(\"%d\", &n);\n", "cpp": "int n;\ncin >> n;\n", "java": SC + "int n = sc.nextInt();\n", "javascript": JS_LINES + "\nconst n = Number(lines[0]);\n"}

LEARN = {
    "c": [
        "A function is a named block of code you can run many times: int square(int x) { return x * x; }. Write it above main.",
        "The first word is the type of the value it gives back; void means it gives nothing back. Each parameter has a type too.",
        "Call it by name with values in brackets: square(4). return sends a value back and ends the function at once.",
        "C has no default values and no way to return two values; a function can fill in variables through pointers instead (int *low).",
        "A function must be known before the line that calls it: write it above, or put its first line with a semicolon at the top.",
    ],
    "cpp": [
        "A function is a named block of code you can run many times: int square(int x) { return x * x; }. Write it above main.",
        "The first word is the type of the value it gives back; void means it gives nothing back. Each parameter has a type too.",
        "Call it by name with values in brackets: square(4). return sends a value back and ends the function at once.",
        "Parameters can have default values: int power(int x, int n = 2). Then power(3) uses n = 2.",
        "A function must be known before the line that calls it. To change a variable of the caller, use a reference: void f(int &x).",
    ],
    "java": [
        "A method is a named block of code you can run many times: static int square(int x) { return x * x; }. It goes inside the class, next to main.",
        "The first type is what it gives back; void means it gives nothing back. static lets main call it without making an object.",
        "Call it by name with values in brackets: square(4). return sends a value back and ends the method at once.",
        "Java has no default values: write a second method with the same name and fewer parameters (overloading).",
        "Methods can be written in any order in the class. A method that promises a value must return one on every path.",
    ],
    "javascript": [
        "A function is a named block of code you can run many times: function square(x) { return x * x; }.",
        "Parameters have no types. A function with no return gives back undefined.",
        "Call it by name with values in brackets: square(4). return sends a value back and ends the function at once.",
        "Parameters can have default values: function power(x, n = 2). A missing value without a default is undefined.",
        "To return two values, return an array: return [low, high]; and unpack it with const [a, b] = f();.",
    ],
}

EXAMPLE = {
    "c": prog("c", "int area(int width, int height) {\n    return width * height;\n}", 'printf("%d\\n", area(3, 4));\nint big = area(10, 2) + 1;\nprintf("%d\\n", big);'),
    "cpp": prog("cpp", "int area(int width, int height) {\n    return width * height;\n}", "cout << area(3, 4) << endl;\nint big = area(10, 2) + 1;\ncout << big << endl;"),
    "java": prog("java", "static int area(int width, int height) {\n    return width * height;\n}", "System.out.println(area(3, 4));\nint big = area(10, 2) + 1;\nSystem.out.println(big);"),
    "javascript": prog("javascript", "function area(width, height) {\n    return width * height;\n}", "console.log(area(3, 4));\nconst big = area(10, 2) + 1;\nconsole.log(big);"),
}

_P1 = {"c": prog("c", "int twice(int x) {\n    return x * 2;\n}", 'printf("%d\\n", twice(4) + 1);'), "cpp": prog("cpp", "int twice(int x) {\n    return x * 2;\n}", "cout << twice(4) + 1 << endl;"),
       "java": prog("java", "static int twice(int x) {\n    return x * 2;\n}", "System.out.println(twice(4) + 1);"), "javascript": prog("javascript", "function twice(x) {\n    return x * 2;\n}", "console.log(twice(4) + 1);")}
_P2 = {"c": prog("c", "int f(int x) {\n    if (x > 5) {\n        return 1;\n    }\n    return 2;\n}", 'printf("%d %d\\n", f(9), f(3));'),
       "cpp": prog("cpp", "int f(int x) {\n    if (x > 5) {\n        return 1;\n    }\n    return 2;\n}", 'cout << f(9) << " " << f(3) << endl;'),
       "java": prog("java", "static int f(int x) {\n    if (x > 5) {\n        return 1;\n    }\n    return 2;\n}", 'System.out.println(f(9) + " " + f(3));'),
       "javascript": prog("javascript", "function f(x) {\n    if (x > 5) {\n        return 1;\n    }\n    return 2;\n}", 'console.log(f(9) + " " + f(3));')}
_P3 = {"c": prog("c", "void change(int x) {\n    x = 10;\n}", 'int a = 5;\nchange(a);\nprintf("%d\\n", a);'), "cpp": prog("cpp", "void change(int x) {\n    x = 10;\n}", "int a = 5;\nchange(a);\ncout << a << endl;"),
       "java": prog("java", "static void change(int x) {\n    x = 10;\n}", "int a = 5;\nchange(a);\nSystem.out.println(a);"), "javascript": prog("javascript", "function change(x) {\n    x = 10;\n}", "let a = 5;\nchange(a);\nconsole.log(a);")}
_B1 = {"c": prog("c", "int add(int a, int b) {\n    int total = a + b;\n}", 'printf("%d\\n", add(3, 4));'), "cpp": prog("cpp", "int add(int a, int b) {\n    int total = a + b;\n}", "cout << add(3, 4) << endl;"),
       "java": prog("java", "static int add(int a, int b) {\n    int total = a + b;\n}", "System.out.println(add(3, 4));"), "javascript": prog("javascript", "function add(a, b) {\n    const total = a + b;\n}", "console.log(add(3, 4));")}
B1 = {"c": "Without a return, the value the call gives back is rubbish.", "cpp": "Without a return, the value the call gives back is rubbish.", "java": "Java refuses to compile it: the method promises an int but never returns one.",
      "javascript": "Without a return, the call gives back undefined."}
_B2 = {"c": '#include <stdio.h>\n\nint main(void) {\n    printf("%d\\n", square(3));\n    return 0;\n}\n\nint square(int x) {\n    return x * x;\n}',
       "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << square(3) << endl;\n    return 0;\n}\n\nint square(int x) {\n    return x * x;\n}",
       "java": prog("java", "int square(int x) {\n    return x * x;\n}", "System.out.println(square(3));"),
       "javascript": prog("javascript", "", "console.log(square(3));\n\nconst square = function (x) {\n    return x * x;\n};")}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["8", "9", "10", "An error"], 1, "twice(4) gives back 8, and 8 + 1 is 9."),
        predict("What does this print?", _P2[lang], ["1 2", "1 1", "2 2", "2 1"], 0, "return ends the function at once: f(9) gives 1 and never reaches return 2."),
        predict("What does this print?", _P3[lang], ["5", "10", "15", "An error"], 0, "The function gets a copy of the number; changing x does not change a."),
        bug("This should print 7. What is wrong?", _B1[lang], ["The function has no return", "a and b must be in quotes", "add is a reserved word", "Nothing is wrong"], 0, B1[lang]),
        bug("Why does this not work?", _B2[lang],
            {"c": ["square is used before it is written", "square needs a return type", "3 must be 3.0", "Nothing is wrong"],
             "cpp": ["square is used before it is written", "square needs a return type", "3 must be 3.0", "Nothing is wrong"],
             "java": ["square is not static, so main cannot call it", "square is used before it is written", "3 must be 3.0", "Nothing is wrong"],
             "javascript": ["square is used before the line that creates it", "square needs a return type", "3 must be 3.0", "Nothing is wrong"]}[lang], 0,
            {"c": "Write the function above main, or put int square(int x); at the top.", "cpp": "Write the function above main, or put int square(int x); at the top.",
             "java": "main is static, so it can only call static methods directly. Write static int square.",
             "javascript": "A function stored in a const exists only from that line on. (A function written as function square(x) { ... } could be called earlier.)"}[lang]),
    ]
    for lang in LANGS
}

HELLO = {"c": ('void greet(const char *name) {\n    printf("Hello, %s!\\n", name);\n}', 'greet("Asha");\ngreet("Ravi");'),
         "cpp": ('void greet(string name) {\n    cout << "Hello, " << name << "!" << endl;\n}', 'greet("Asha");\ngreet("Ravi");'),
         "java": ('static void greet(String name) {\n    System.out.println("Hello, " + name + "!");\n}', 'greet("Asha");\ngreet("Ravi");'),
         "javascript": ('function greet(name) {\n    console.log("Hello, " + name + "!");\n}', 'greet("Asha");\ngreet("Ravi");')}
TEXT_RET = {"c": "C cannot easily build new text and give it back, so this function prints it instead.", "cpp": "", "java": "", "javascript": ""}

PROBLEMS = [
    F(HELLO, hints={"c": ["void means the function gives nothing back; const char *name is a text parameter.", "Call it with a name in brackets."],
                    "cpp": ["void means the function gives nothing back; string name is the parameter.", "Call it with a name in brackets."],
                    "java": ["static void greet(String name) goes inside the class, next to main.", "Call it with a name in brackets."],
                    "javascript": ["function greet(name) defines it; the body is in braces.", "Call it with a name in brackets."]},
      mistake={"*": "Writing the function inside main. It goes above main.", "java": "Writing the method inside main. It goes next to main, inside the class.",
               "javascript": "Leaving out the brackets in the call, which does not run the function."}),
    F({"c": ("int square(int x) {\n    return x * x;\n}", ONE_INT["c"] + 'printf("%d\\n", square(n));\nprintf("%d\\n", square(n) + square(2));'),
       "cpp": ("int square(int x) {\n    return x * x;\n}", ONE_INT["cpp"] + "cout << square(n) << endl;\ncout << square(n) + square(2) << endl;"),
       "java": ("static int square(int x) {\n    return x * x;\n}", ONE_INT["java"] + "System.out.println(square(n));\nSystem.out.println(square(n) + square(2));"),
       "javascript": ("function square(x) {\n    return x * x;\n}", ONE_INT["javascript"] + "console.log(square(n));\nconsole.log(square(n) + square(2));")},
      mistake={"*": "Printing inside the function and making it void, so square(n) + square(2) does not compile.", "javascript": "Printing inside the function instead of returning, so square(n) + square(2) gives NaN."}),
    F({"c": ('void repeat(const char *word, int times) {\n    for (int i = 0; i < times; i++) {\n        printf("%s", word);\n    }\n    printf("\\n");\n}\n\nvoid repeatTwice(const char *word) {\n    repeat(word, 2);\n}',
             'repeatTwice("ha");\nrepeat("ho", 3);'),
       "cpp": ('string repeat(string word, int times = 2) {\n    string out = "";\n    for (int i = 0; i < times; i++) {\n        out += word;\n    }\n    return out;\n}', 'cout << repeat("ha") << endl;\ncout << repeat("ho", 3) << endl;'),
       "java": ('static String repeat(String word, int times) {\n    return word.repeat(times);\n}\n\nstatic String repeat(String word) {\n    return repeat(word, 2);\n}', 'System.out.println(repeat("ha"));\nSystem.out.println(repeat("ho", 3));'),
       "javascript": ('function repeat(word, times = 2) {\n    return word.repeat(times);\n}', 'console.log(repeat("ha"));\nconsole.log(repeat("ho", 3));')},
      title={"c": "A second function for the usual case", "java": "Overloading for a default"},
      text={"c": "Type this program. C has no default values, so a second function, repeatTwice, calls repeat with 2.",
            "java": "Type this program. Java has no default values, so a second method repeat with one parameter calls the first one with 2."},
      hints={"c": ["repeatTwice(word) just calls repeat(word, 2).", "repeat prints the word times times, then a new line."], "cpp": ["int times = 2 is used when no second value is given.", "The loop adds word to out times times."],
             "java": ["Two methods may share a name if their parameters differ.", "word.repeat(times) repeats the text."], "javascript": ["times = 2 is used when no second value is given.", "word.repeat(times) repeats the text."]},
      mistake={"c": "Calling repeat(\"ha\") with one value, which does not compile in C.", "cpp": "Putting the default on the first parameter; defaults must come last.",
               "java": "Writing int times = 2 in the parameters, which Java does not allow.", "javascript": "Putting the default on the first parameter; defaults should come last."},
      notes={"c": TEXT_RET["c"]}),
    F({"c": ("int bigger(int a, int b) {\n    if (a > b) {\n        return a;\n    }\n    return b;\n}", 'int x, y;\nscanf("%d %d", &x, &y);\nprintf("%d\\n", bigger(x, y));'),
       "cpp": ("int bigger(int a, int b) {\n    if (a > b) {\n        return a;\n    }\n    return b;\n}", "int x, y;\ncin >> x >> y;\ncout << bigger(x, y) << endl;"),
       "java": ("static int bigger(int a, int b) {\n    if (a > b) {\n        return a;\n    }\n    return b;\n}", SC + "int x = sc.nextInt();\nint y = sc.nextInt();\nSystem.out.println(bigger(x, y));"),
       "javascript": ("function bigger(a, b) {\n    if (a > b) {\n        return a;\n    }\n    return b;\n}", JS_LINES + "\nconst x = Number(lines[0]);\nconst y = Number(lines[1]);\nconsole.log(bigger(x, y));")},
      start={"c": ("void bigger(int a, int b) {\n    int big;\n    if (a > b) {\n        big = a;\n    } else {\n        big = b;\n    }\n}", 'int x, y;\nscanf("%d %d", &x, &y);\nprintf("%d\\n", bigger(x, y));'),
             "cpp": ("void bigger(int a, int b) {\n    int big;\n    if (a > b) {\n        big = a;\n    } else {\n        big = b;\n    }\n}", "int x, y;\ncin >> x >> y;\ncout << bigger(x, y) << endl;"),
             "java": ("static int bigger(int a, int b) {\n    int big;\n    if (a > b) {\n        big = a;\n    } else {\n        big = b;\n    }\n}", SC + "int x = sc.nextInt();\nint y = sc.nextInt();\nSystem.out.println(bigger(x, y));"),
             "javascript": ("function bigger(a, b) {\n    let big;\n    if (a > b) {\n        big = a;\n    } else {\n        big = b;\n    }\n}", JS_LINES + "\nconst x = Number(lines[0]);\nconst y = Number(lines[1]);\nconsole.log(bigger(x, y));")},
      text={"*": "This program should print the larger of two numbers using the function. It does not compile. Fix it.", "javascript": "This program should print the larger of two numbers using the function. It prints undefined. Fix it."},
      hints={"c": ["A void function gives nothing back, so there is nothing to print.", "Make it int bigger and return big at the end."], "cpp": ["A void function gives nothing back, so there is nothing to print.", "Make it int bigger and return big at the end."],
             "java": ["The method promises an int but never returns one.", "Add return big; at the end."], "javascript": ["The function works out big but never gives it back.", "Add return big; at the end."]},
      mistake={"*": "Printing big inside the function, which still gives nothing back to the caller.", "javascript": "Printing big inside the function, which prints it but still returns undefined, so undefined is printed too."}),
    F({"c": ("long cube(long x) {\n    return x * x * x;\n}", 'printf("%ld\\n", cube(3));'), "cpp": ("int cube(int x) {\n    return x * x * x;\n}", "cout << cube(3) << endl;"),
       "java": ("static int cube(int x) {\n    return x * x * x;\n}", "System.out.println(cube(3));"),
       "javascript": ("const cube = function (x) {\n    return x * x * x;\n};", "console.log(cube(3));")},
      start={"c": ("", 'printf("%ld\\n", cube(3));'), "cpp": ("", "cout << cube(3) << endl;"),
             "java": ("int cube(int x) {\n    return x * x * x;\n}", "System.out.println(cube(3));"), "javascript": ("", "console.log(cube(3));\n\nconst cube = function (x) {\n    return x * x * x;\n};")},
      title={"java": "Fix the static"},
      text={"c": "This program should print the cube of 3. It does not compile because the function is used before it is written. Fix it.",
            "cpp": "This program should print the cube of 3. It does not compile because the function is used before it is written. Fix it.",
            "java": "This program should print the cube of 3. It does not compile: main cannot call cube. Fix it.",
            "javascript": "This program should print the cube of 3. It crashes because the function is used before the line that creates it. Fix it."},
      hints={"c": ["C reads the file from top to bottom.", "Move the function above main."], "cpp": ["C++ reads the file from top to bottom.", "Move the function above main."],
             "java": ["main is static, so it can only call static methods directly.", "Add static before int cube."], "javascript": ["A function kept in a const exists only after that line runs.", "Move the const cube lines above the call."]},
      mistake={"*": "Renaming the function, which does not fix the order.", "java": "Making main not static, which stops the program from starting."},
      notes={"java": "In Java the order of methods does not matter, but static does."}),
    F({"c": ("int area(int width, int height) {\n    return width * height;\n}", 'printf("%d\\n", area(3, 5));'), "cpp": ("int area(int width, int height) {\n    return width * height;\n}", "cout << area(3, 5) << endl;"),
       "java": ("static int area(int width, int height) {\n    return width * height;\n}", "System.out.println(area(3, 5));"),
       "javascript": ("function area(width, height) {\n    return width * height;\n}", "console.log(area(3, 5));")},
      start={"c": ("int area(int width, int height) {\n    return width * height;\n}", 'printf("%d\\n", area(3));'), "cpp": ("int area(int width, int height) {\n    return width * height;\n}", "cout << area(3) << endl;"),
             "java": ("static int area(int width, int height) {\n    return width * height;\n}", "System.out.println(area(3));"),
             "javascript": ("function area(width, height) {\n    return width * height;\n}", "console.log(area(3));")},
      text={"*": "This program should print the area of a 3 by 5 rectangle. It does not compile. Fix the call.", "javascript": "This program should print the area of a 3 by 5 rectangle. It prints NaN. Fix the call."},
      hints=["The function needs two values.", "Pass both the width and the height."], mistake={"*": "Giving height a default of 0, which makes the area 0.", "c": "Changing the function to take one value, which loses the height.",
                                                                                              "java": "Changing the method to take one value, which loses the height."},
      notes={"javascript": "A missing value is undefined, and 3 * undefined is NaN (not a number)."}),
    F({"c": ("int total(int nums[], int n) {\n    int t = 0;\n    for (int i = 0; i < n; i++) {\n        t += nums[i];\n    }\n    return t;\n}", NUMS["c"] + 'printf("%d\\n", total(nums, n));'),
       "cpp": ("int total(vector<int> nums) {\n    int t = 0;\n    for (int x : nums) {\n        t += x;\n    }\n    return t;\n}", NUMS["cpp"] + "cout << total(nums) << endl;"),
       "java": ("static int total(int[] nums) {\n    int t = 0;\n    for (int x : nums) {\n        t += x;\n    }\n    return t;\n}", NUMS["java"] + "System.out.println(total(nums));"),
       "javascript": ("function total(nums) {\n    let t = 0;\n    for (const x of nums) {\n        t += x;\n    }\n    return t;\n}", NUMS["javascript"] + "console.log(total(nums));")},
      start={"c": ("int total(int nums[], int n) {\n    int t = 0;\n    for (int i = 0; i < n; i++) {\n        t += nums[i];\n        return t;\n    }\n    return t;\n}", NUMS["c"] + 'printf("%d\\n", total(nums, n));'),
             "cpp": ("int total(vector<int> nums) {\n    int t = 0;\n    for (int x : nums) {\n        t += x;\n        return t;\n    }\n    return t;\n}", NUMS["cpp"] + "cout << total(nums) << endl;"),
             "java": ("static int total(int[] nums) {\n    int t = 0;\n    for (int x : nums) {\n        t += x;\n        return t;\n    }\n    return t;\n}", NUMS["java"] + "System.out.println(total(nums));"),
             "javascript": ("function total(nums) {\n    let t = 0;\n    for (const x of nums) {\n        t += x;\n        return t;\n    }\n}", NUMS["javascript"] + "console.log(total(nums));")},
      hints=["return ends the function at once.", "Move the return out of the loop."], notes={"c": "An array is passed together with its count n, since C does not know how long it is."}),
    F({"c": ('void greet(const char *name, const char *greeting) {\n    printf("%s, %s!\\n", greeting, name);\n}', 'greet("Asha", "Namaste");\ngreet("Ravi", "Hi");'),
       "cpp": ('void greet(string name, string greeting) {\n    cout << greeting << ", " << name << "!" << endl;\n}', 'greet("Asha", "Namaste");\ngreet("Ravi", "Hi");'),
       "java": ('static void greet(String name, String greeting) {\n    System.out.println(greeting + ", " + name + "!");\n}', 'greet("Asha", "Namaste");\ngreet("Ravi", "Hi");'),
       "javascript": ('function greet(name, greeting) {\n    console.log(greeting + ", " + name + "!");\n}', 'greet("Asha", "Namaste");\ngreet("Ravi", "Hi");')},
      start={lang: (HELLO[lang][0], 'greet("Asha", "Namaste");\ngreet("Ravi", "Hi");') for lang in LANGS},
      hints={"*": ["Add a second parameter, the greeting, after name.", "Use it in place of \"Hello\"."]}),
    F({"c": ("int triple(int x) {\n    return x * 3;\n}", 'printf("%d\\n", triple(2) + triple(5));'), "cpp": ("int triple(int x) {\n    return x * 3;\n}", "cout << triple(2) + triple(5) << endl;"),
       "java": ("static int triple(int x) {\n    return x * 3;\n}", "System.out.println(triple(2) + triple(5));"),
       "javascript": ("function triple(x) {\n    return x * 3;\n}", "console.log(triple(2) + triple(5));")},
      start={"c": ('void triple(int x) {\n    printf("%d\\n", x * 3);\n}', 'printf("%d\\n", triple(2) + triple(5));'), "cpp": ("void triple(int x) {\n    cout << x * 3 << endl;\n}", "cout << triple(2) + triple(5) << endl;"),
             "java": ("static void triple(int x) {\n    System.out.println(x * 3);\n}", "System.out.println(triple(2) + triple(5));"),
             "javascript": ("function triple(x) {\n    console.log(x * 3);\n}", "console.log(triple(2) + triple(5));")},
      hints={"*": ["A void function gives nothing back, so the two calls cannot be added.", "Make it return x * 3 (and give it the return type int)."],
             "javascript": ["The function gives back undefined, and undefined + undefined is NaN.", "Replace the print with return x * 3."]},
      mistake="Keeping the print as well as the return, which prints extra lines."),
    F({"c": ('void greet(const char *name, const char *greeting) {\n    printf("%s, %s\\n", greeting, name);\n}\n\nvoid greetHello(const char *name) {\n    greet(name, "Hello");\n}', 'greetHello("Asha");\ngreet("Ravi", "Hi");'),
       "cpp": ('string greet(string name, string greeting = "Hello") {\n    return greeting + ", " + name;\n}', 'cout << greet("Asha") << endl;\ncout << greet("Ravi", "Hi") << endl;'),
       "java": ('static String greet(String name, String greeting) {\n    return greeting + ", " + name;\n}\n\nstatic String greet(String name) {\n    return greet(name, "Hello");\n}',
                'System.out.println(greet("Asha"));\nSystem.out.println(greet("Ravi", "Hi"));'),
       "javascript": ('function greet(name, greeting = "Hello") {\n    return greeting + ", " + name;\n}', 'console.log(greet("Asha"));\nconsole.log(greet("Ravi", "Hi"));')},
      start={"c": ('void greet(const char *name, const char *greeting) {\n    printf("%s, %s\\n", greeting, name);\n}', 'greetHello("Asha");\ngreet("Ravi", "Hi");'),
             "cpp": ('string greet(string name, string greeting) {\n    return greeting + ", " + name;\n}', 'cout << greet("Asha") << endl;\ncout << greet("Ravi", "Hi") << endl;'),
             "java": ('static String greet(String name, String greeting) {\n    return greeting + ", " + name;\n}', 'System.out.println(greet("Asha"));\nSystem.out.println(greet("Ravi", "Hi"));'),
             "javascript": ('function greet(name, greeting) {\n    return greeting + ", " + name;\n}', 'console.log(greet("Asha"));\nconsole.log(greet("Ravi", "Hi"));')},
      title={"c": "A function for the usual greeting", "java": "Overloading for a default"},
      text={"c": "This function needs two values. C has no default values: add a function greetHello(name) that calls greet with \"Hello\", so the program works as written.",
            "java": "This method needs two values. Java has no default values: add a second method greet(name) that calls the first with \"Hello\", so the program works as written.",
            "cpp": "This function needs two values. Change it so the greeting defaults to `Hello` when only a name is given.",
            "javascript": "This function needs two values. Change it so the greeting defaults to `Hello` when only a name is given (now it prints undefined)."},
      hints={"c": ["greetHello has one parameter, the name.", "Its body is one line: greet(name, \"Hello\");"], "cpp": ["Give the parameter a value in the first line of the function.", "string greeting = \"Hello\""],
             "java": ["Two methods may share a name if their parameters differ.", "The new one is static String greet(String name) and returns greet(name, \"Hello\")."],
             "javascript": ["Give the parameter a value in the first line of the function.", "greeting = \"Hello\""]},
      mistake={"*": "Putting the default on name instead of greeting.", "c": "Changing the first call to pass \"Hello\" yourself instead of adding the function.",
               "java": "Writing String greeting = \"Hello\" in the parameters, which Java does not allow."},
      notes={"c": TEXT_RET["c"]}),
    F({"c": ("bool isEven(int n) {\n    return n % 2 == 0;\n}", ONE_INT["c"] + 'printf("%d\\n", isEven(n));'), "cpp": ("bool isEven(int n) {\n    return n % 2 == 0;\n}", ONE_INT["cpp"] + "cout << boolalpha << isEven(n) << endl;"),
       "java": ("static boolean isEven(int n) {\n    return n % 2 == 0;\n}", ONE_INT["java"] + "System.out.println(isEven(n));"),
       "javascript": ("function isEven(n) {\n    return n % 2 === 0;\n}", ONE_INT["javascript"] + "console.log(isEven(n));")}, own=True,
      text={"c": "Write a function `isEven(n)` that returns true if n is even, else false (type bool). Read a number and print the result of calling it with %d, which shows `1` or `0`.",
            "cpp": "Write a function `isEven(n)` that returns true if n is even, else false (type bool). Read a number and print the result with boolalpha, which shows `true` or `false`.",
            "java": "Write a method `isEven(n)` that returns true if n is even, else false (type boolean). Read a number and print the result of calling it.",
            "javascript": "Write a function `isEven(n)` that returns true if n is even, else false. Read a number and print the result of calling it."},
      hints={"*": ["A comparison is already true or false.", "return n % 2 == 0;"], "javascript": ["A comparison is already true or false.", "return n % 2 === 0;"]},
      mistake="Returning the text \"true\" instead of the value true."),
    F({"c": ("int absolute(int x) {\n    if (x < 0) {\n        return -x;\n    }\n    return x;\n}", ONE_INT["c"] + 'printf("%d\\n", absolute(n));'),
       "cpp": ("int absolute(int x) {\n    if (x < 0) {\n        return -x;\n    }\n    return x;\n}", ONE_INT["cpp"] + "cout << absolute(n) << endl;"),
       "java": ("static int absolute(int x) {\n    if (x < 0) {\n        return -x;\n    }\n    return x;\n}", ONE_INT["java"] + "System.out.println(absolute(n));"),
       "javascript": ("function absolute(x) {\n    if (x < 0) {\n        return -x;\n    }\n    return x;\n}", ONE_INT["javascript"] + "console.log(absolute(n));")},
      text="Write a function `absolute(x)` that returns x without its minus sign, without a ready-made function. Read a number and print the result."),
    F({"c": ("char grade(int marks) {\n    if (marks >= 80) {\n        return 'A';\n    }\n    if (marks >= 60) {\n        return 'B';\n    }\n    if (marks >= 40) {\n        return 'C';\n    }\n    return 'F';\n}", ONE_INT["c"] + 'printf("%c\\n", grade(n));'),
       "cpp": ("char grade(int marks) {\n    if (marks >= 80) {\n        return 'A';\n    }\n    if (marks >= 60) {\n        return 'B';\n    }\n    if (marks >= 40) {\n        return 'C';\n    }\n    return 'F';\n}", ONE_INT["cpp"] + "cout << grade(n) << endl;"),
       "java": ("static char grade(int marks) {\n    if (marks >= 80) {\n        return 'A';\n    }\n    if (marks >= 60) {\n        return 'B';\n    }\n    if (marks >= 40) {\n        return 'C';\n    }\n    return 'F';\n}", ONE_INT["java"] + "System.out.println(grade(n));"),
       "javascript": ('function grade(marks) {\n    if (marks >= 80) {\n        return "A";\n    }\n    if (marks >= 60) {\n        return "B";\n    }\n    if (marks >= 40) {\n        return "C";\n    }\n    return "F";\n}', ONE_INT["javascript"] + "console.log(grade(n));")},
      notes={"c": "The grade is a single char, so the function returns char.", "cpp": "The grade is a single char, so the function returns char.", "java": "The grade is a single char, so the method returns char."}),
    F({"c": ("int vowels(const char *s) {\n    int count = 0;\n    for (int i = 0; s[i] != '\\0'; i++) {\n        if (strchr(\"aeiou\", tolower(s[i])) != NULL) {\n            count++;\n        }\n    }\n    return count;\n}", 'char line[200];\nscanf(" %199[^\\n]", line);\nprintf("%d\\n", vowels(line));'),
       "cpp": ('int vowels(string s) {\n    int count = 0;\n    for (char ch : s) {\n        if (string("aeiou").find(tolower(ch)) != string::npos) {\n            count++;\n        }\n    }\n    return count;\n}', "string line;\ngetline(cin, line);\ncout << vowels(line) << endl;"),
       "java": ('static int vowels(String s) {\n    int count = 0;\n    for (char ch : s.toLowerCase().toCharArray()) {\n        if ("aeiou".indexOf(ch) >= 0) {\n            count++;\n        }\n    }\n    return count;\n}', SC + "System.out.println(vowels(sc.nextLine()));"),
       "javascript": ('function vowels(s) {\n    let count = 0;\n    for (const ch of s.toLowerCase()) {\n        if ("aeiou".includes(ch)) {\n            count++;\n        }\n    }\n    return count;\n}', JS_LINES + "\nconsole.log(vowels(lines[0]));")},
      hints=["Loop over the characters, lowering each one.", "Return the count after the loop."]),
    F({"c": ("int max3(int a, int b, int c) {\n    int big = a;\n    if (b > big) {\n        big = b;\n    }\n    if (c > big) {\n        big = c;\n    }\n    return big;\n}", 'int a, b, c;\nscanf("%d %d %d", &a, &b, &c);\nprintf("%d\\n", max3(a, b, c));'),
       "cpp": ("int max3(int a, int b, int c) {\n    int big = a;\n    if (b > big) {\n        big = b;\n    }\n    if (c > big) {\n        big = c;\n    }\n    return big;\n}", "int a, b, c;\ncin >> a >> b >> c;\ncout << max3(a, b, c) << endl;"),
       "java": ("static int max3(int a, int b, int c) {\n    int big = a;\n    if (b > big) {\n        big = b;\n    }\n    if (c > big) {\n        big = c;\n    }\n    return big;\n}", SC + "int a = sc.nextInt();\nint b = sc.nextInt();\nint c = sc.nextInt();\nSystem.out.println(max3(a, b, c));"),
       "javascript": ("function max3(a, b, c) {\n    let big = a;\n    if (b > big) {\n        big = b;\n    }\n    if (c > big) {\n        big = c;\n    }\n    return big;\n}", JS_LINES + '\nconst [a, b, c] = lines[0].split(" ").map(Number);\nconsole.log(max3(a, b, c));')},
      text="Write a function `max3(a, b, c)` that returns the largest of three numbers without a ready-made max. Read three numbers on one line and print the result.",
      notes={"javascript": "const [a, b, c] = ... takes the three numbers of the array into three names."}),
    F({"c": ("long long factorial(int n) {\n    long long result = 1;\n    for (int i = 2; i <= n; i++) {\n        result *= i;\n    }\n    return result;\n}", ONE_INT["c"] + 'printf("%lld\\n", factorial(n));'),
       "cpp": ("long long factorial(int n) {\n    long long result = 1;\n    for (int i = 2; i <= n; i++) {\n        result *= i;\n    }\n    return result;\n}", ONE_INT["cpp"] + "cout << factorial(n) << endl;"),
       "java": ("static long factorial(int n) {\n    long result = 1;\n    for (int i = 2; i <= n; i++) {\n        result *= i;\n    }\n    return result;\n}", ONE_INT["java"] + "System.out.println(factorial(n));"),
       "javascript": ("function factorial(n) {\n    let result = 1;\n    for (let i = 2; i <= n; i++) {\n        result *= i;\n    }\n    return result;\n}", ONE_INT["javascript"] + "console.log(factorial(n));")},
      hints=["Start the result at 1.", "Multiply by each number from 2 to n."],
      notes={"c": "long long holds much bigger whole numbers than int; it prints with %lld.", "cpp": "long long holds much bigger whole numbers than int.", "java": "long holds much bigger whole numbers than int."}),
    F({"c": ("double toF(int c) {\n    return c * 9 / 5.0 + 32;\n}", ONE_INT["c"] + 'for (int c = 0; c <= n; c += 10) {\n    printf("%d %.1f\\n", c, toF(c));\n}'),
       "cpp": ("double toF(int c) {\n    return c * 9 / 5.0 + 32;\n}", ONE_INT["cpp"] + 'for (int c = 0; c <= n; c += 10) {\n    cout << c << " " << fixed << setprecision(1) << toF(c) << endl;\n}'),
       "java": ("static double toF(int c) {\n    return c * 9 / 5.0 + 32;\n}", ONE_INT["java"] + 'for (int c = 0; c <= n; c += 10) {\n    System.out.println(c + " " + toF(c));\n}'),
       "javascript": ("function toF(c) {\n    return c * 9 / 5 + 32;\n}", ONE_INT["javascript"] + 'for (let c = 0; c <= n; c += 10) {\n    console.log(c + " " + toF(c).toFixed(1));\n}')},
      text={"*": "Write a function `toF(c)` that returns c * 9 / 5 + 32 as a decimal. Read a whole number n and print the Fahrenheit value of 0, 10, ..., up to n (step 10) as `<c> <f>`, one per line, with one decimal place."},
      hints=["The loop goes from 0 to n in steps of 10.", "Call toF inside the loop."], mistake="Stopping the loop with c < n, which leaves out n when n is a multiple of 10.",
      notes={"*": "Dividing by 5.0 makes the answer a decimal; c * 9 / 5 with whole numbers would drop the part after the point.", "javascript": "toFixed(1) shows one decimal place, as in 32.0.",
             "java": "A double prints with one decimal place here, as in 32.0."}),
    F({"c": ("void minMax(int nums[], int n, int *low, int *high) {\n    *low = nums[0];\n    *high = nums[0];\n    for (int i = 1; i < n; i++) {\n        if (nums[i] < *low) {\n            *low = nums[i];\n        }\n        if (nums[i] > *high) {\n            *high = nums[i];\n        }\n    }\n}",
             NUMS["c"] + 'int low, high;\nminMax(nums, n, &low, &high);\nprintf("%d %d\\n", low, high);'),
       "cpp": ("pair<int, int> minMax(vector<int> nums) {\n    int low = nums[0];\n    int high = nums[0];\n    for (int x : nums) {\n        low = min(low, x);\n        high = max(high, x);\n    }\n    return {low, high};\n}",
               NUMS["cpp"] + 'auto [low, high] = minMax(nums);\ncout << low << " " << high << endl;'),
       "java": ("static int[] minMax(int[] nums) {\n    int low = nums[0];\n    int high = nums[0];\n    for (int x : nums) {\n        low = Math.min(low, x);\n        high = Math.max(high, x);\n    }\n    return new int[] {low, high};\n}",
                NUMS["java"] + 'int[] r = minMax(nums);\nSystem.out.println(r[0] + " " + r[1]);'),
       "javascript": ("function minMax(nums) {\n    return [Math.min(...nums), Math.max(...nums)];\n}", NUMS["javascript"] + 'const [low, high] = minMax(nums);\nconsole.log(low + " " + high);')},
      text={"c": "Write a function `minMax` that finds the smallest and largest of an array and gives both back through two pointers, `int *low` and `int *high`. Read a line of numbers, call it, and print them as `<min> <max>`.",
            "cpp": "Write a function `minMax(nums)` that returns the smallest and largest of a vector as a pair. Read a line of numbers, call it, and print them as `<min> <max>`.",
            "java": "Write a method `minMax(nums)` that returns the smallest and largest of an array as a new array of two numbers. Read a line of numbers, call it, and print them as `<min> <max>`.",
            "javascript": "Write a function `minMax(nums)` that returns the smallest and largest of an array as an array of two numbers. Read a line of numbers, call it, and print them as `<min> <max>`."},
      hints={"c": ["*low = x stores x in the caller's variable that low points to.", "Call it with &low and &high, the places of the two variables."], "cpp": ["return {low, high}; gives back a pair.", "auto [low, high] = minMax(nums); unpacks it."],
             "java": ["return new int[] {low, high}; gives back two numbers in one array.", "r[0] is the smallest and r[1] the largest."], "javascript": ["return [low, high]; gives back two values in one array.", "const [low, high] = minMax(nums); unpacks it."]},
      mistake={"*": "Writing two return lines; the second one never runs.", "c": "Writing low = x instead of *low = x, which changes only the pointer inside the function."},
      notes={"c": "C cannot return two values, so the function writes them into the caller's variables through pointers.", "cpp": "A pair holds two values, so the function can give both back at once.",
             "java": "Java cannot return two values, so the method returns a small array holding both.", "javascript": "JavaScript returns the two values in an array and unpacks them."}),
    F({"c": ("bool isPrime(int n) {\n    if (n < 2) {\n        return false;\n    }\n    for (int d = 2; d < n; d++) {\n        if (n % d == 0) {\n            return false;\n        }\n    }\n    return true;\n}", ONE_INT["c"] + 'if (isPrime(n)) {\n    printf("Prime\\n");\n} else {\n    printf("Not prime\\n");\n}'),
       "cpp": ("bool isPrime(int n) {\n    if (n < 2) {\n        return false;\n    }\n    for (int d = 2; d < n; d++) {\n        if (n % d == 0) {\n            return false;\n        }\n    }\n    return true;\n}", ONE_INT["cpp"] + 'if (isPrime(n)) {\n    cout << "Prime" << endl;\n} else {\n    cout << "Not prime" << endl;\n}'),
       "java": ("static boolean isPrime(int n) {\n    if (n < 2) {\n        return false;\n    }\n    for (int d = 2; d < n; d++) {\n        if (n % d == 0) {\n            return false;\n        }\n    }\n    return true;\n}", ONE_INT["java"] + 'if (isPrime(n)) {\n    System.out.println("Prime");\n} else {\n    System.out.println("Not prime");\n}'),
       "javascript": ("function isPrime(n) {\n    if (n < 2) {\n        return false;\n    }\n    for (let d = 2; d < n; d++) {\n        if (n % d === 0) {\n            return false;\n        }\n    }\n    return true;\n}", ONE_INT["javascript"] + 'if (isPrime(n)) {\n    console.log("Prime");\n} else {\n    console.log("Not prime");\n}')},
      text="Write a function `isPrime(n)` that returns true for prime numbers (2 or more with no divisor other than 1 and itself). Read n and print `Prime` or `Not prime`.",
      hints=["Return false as soon as a divisor is found.", "If the loop finishes, return true."], mistake="Returning true inside the loop after the first number that does not divide n."),
    F({"c": ("int countLonger(char *words[], int n, int k) {\n    int count = 0;\n    for (int i = 0; i < n; i++) {\n        if ((int) strlen(words[i]) > k) {\n            count++;\n        }\n    }\n    return count;\n}",
             'char line[1000];\nscanf(" %999[^\\n]", line);\nint k;\nscanf("%d", &k);\nchar *words[100];\nint n = 0;\nfor (char *p = strtok(line, " "); p != NULL; p = strtok(NULL, " ")) {\n    words[n] = p;\n    n++;\n}\nprintf("%d\\n", countLonger(words, n, k));'),
       "cpp": ("int countLonger(vector<string> words, int k) {\n    int count = 0;\n    for (string w : words) {\n        if ((int) w.size() > k) {\n            count++;\n        }\n    }\n    return count;\n}",
               'string line;\ngetline(cin, line);\nint k;\ncin >> k;\nvector<string> words;\nistringstream in(line);\nstring w;\nwhile (in >> w) {\n    words.push_back(w);\n}\ncout << countLonger(words, k) << endl;'),
       "java": ("static int countLonger(String[] words, int k) {\n    int count = 0;\n    for (String w : words) {\n        if (w.length() > k) {\n            count++;\n        }\n    }\n    return count;\n}",
                SC + 'String[] words = sc.nextLine().trim().split(" ");\nint k = sc.nextInt();\nSystem.out.println(countLonger(words, k));'),
       "javascript": ("function countLonger(words, k) {\n    let count = 0;\n    for (const w of words) {\n        if (w.length > k) {\n            count++;\n        }\n    }\n    return count;\n}",
                      JS_LINES + '\nconst words = lines[0].trim().split(" ");\nconst k = Number(lines[1]);\nconsole.log(countLonger(words, k));')},
      text="Write a function `countLonger(words, k)` that returns how many words have more than k letters. Read a line of words and a number k on two lines, then print the result.",
      hints=["Pass the list of words and the number.", "Count words whose length is greater than k."]),
    F({"c": ('void describe(const char *name, int age, const char *city) {\n    printf("%s, %d, from %s\\n", name, age, city);\n}', 'char name[100], city[100];\nint age;\nscanf("%99s %d %99s", name, &age, city);\ndescribe(name, age, city);'),
       "cpp": ('string describe(string name, int age, string city) {\n    return name + ", " + to_string(age) + ", from " + city;\n}', "string name, city;\nint age;\ncin >> name >> age >> city;\ncout << describe(name, age, city) << endl;"),
       "java": ('static String describe(String name, int age, String city) {\n    return name + ", " + age + ", from " + city;\n}', SC + "String name = sc.next();\nint age = sc.nextInt();\nString city = sc.next();\nSystem.out.println(describe(name, age, city));"),
       "javascript": ('function describe({ name, age, city }) {\n    return name + ", " + age + ", from " + city;\n}', JS_LINES + "\nconst name = lines[0];\nconst age = Number(lines[1]);\nconst city = lines[2];\nconsole.log(describe({ city: city, name: name, age: age }));")},
      title={"c": "Arguments in order", "cpp": "Arguments in order", "java": "Arguments in order", "javascript": "Named arguments with an object"},
      text={"c": "Write a function `describe(name, age, city)` that prints `<name>, <age>, from <city>`. Read three lines (name, age, city) and call it with the values in the order of its parameters.",
            "cpp": "Write a function `describe(name, age, city)` that returns `<name>, <age>, from <city>`. Read three lines (name, age, city) and call it with the values in the order of its parameters, then print the result.",
            "java": "Write a method `describe(name, age, city)` that returns `<name>, <age>, from <city>`. Read three lines (name, age, city) and call it with the values in the order of its parameters, then print the result.",
            "javascript": "Write a function `describe({ name, age, city })` that takes one object and returns `<name>, <age>, from <city>`. Read three lines (name, age, city) and call it with an object written in the order city, name, age, then print the result."},
      hints={"*": ["The values must come in the same order as the parameters.", "describe(name, age, city)"], "javascript": ["{ name, age, city } in the parameters takes those three fields out of the object.", "In an object the order of the fields does not matter."]},
      mistake={"*": "Passing the values in another order, which mixes them up or does not compile.", "javascript": "Passing three separate values, which the function does not expect."},
      notes={"c": "C has no keyword arguments: values always go in the order of the parameters. " + TEXT_RET["c"], "cpp": "C++ has no keyword arguments: values always go in the order of the parameters.",
             "java": "Java has no keyword arguments: values always go in the order of the parameters.", "javascript": "JavaScript has no keyword arguments; passing one object with named fields does the same job."}),
    F({"c": ("int square(int x) {\n    return x * x;\n}\n\nint sumOfSquares(int nums[], int n) {\n    int total = 0;\n    for (int i = 0; i < n; i++) {\n        total += square(nums[i]);\n    }\n    return total;\n}", NUMS["c"] + 'printf("%d\\n", sumOfSquares(nums, n));'),
       "cpp": ("int square(int x) {\n    return x * x;\n}\n\nint sumOfSquares(vector<int> nums) {\n    int total = 0;\n    for (int x : nums) {\n        total += square(x);\n    }\n    return total;\n}", NUMS["cpp"] + "cout << sumOfSquares(nums) << endl;"),
       "java": ("static int square(int x) {\n    return x * x;\n}\n\nstatic int sumOfSquares(int[] nums) {\n    int total = 0;\n    for (int x : nums) {\n        total += square(x);\n    }\n    return total;\n}", NUMS["java"] + "System.out.println(sumOfSquares(nums));"),
       "javascript": ("function square(x) {\n    return x * x;\n}\n\nfunction sumOfSquares(nums) {\n    let total = 0;\n    for (const x of nums) {\n        total += square(x);\n    }\n    return total;\n}", NUMS["javascript"] + "console.log(sumOfSquares(nums));")},
      text="Write `square(x)` and `sumOfSquares(nums)` that uses square on every item and returns the total. Read a line of numbers and print the result.",
      mistake="Calling sumOfSquares inside square instead of the other way round."),
    F({"c": ("int digitSum(int n) {\n    int total = 0;\n    while (n > 0) {\n        total += n % 10;\n        n /= 10;\n    }\n    return total;\n}", ONE_INT["c"] + 'printf("%d\\n%d\\n", digitSum(n), digitSum(digitSum(n)));'),
       "cpp": ("int digitSum(int n) {\n    int total = 0;\n    while (n > 0) {\n        total += n % 10;\n        n /= 10;\n    }\n    return total;\n}", ONE_INT["cpp"] + "cout << digitSum(n) << endl;\ncout << digitSum(digitSum(n)) << endl;"),
       "java": ("static int digitSum(int n) {\n    int total = 0;\n    while (n > 0) {\n        total += n % 10;\n        n /= 10;\n    }\n    return total;\n}", ONE_INT["java"] + "System.out.println(digitSum(n));\nSystem.out.println(digitSum(digitSum(n)));"),
       "javascript": ("function digitSum(n) {\n    let total = 0;\n    while (n > 0) {\n        total += n % 10;\n        n = Math.trunc(n / 10);\n    }\n    return total;\n}", ONE_INT["javascript"] + "console.log(digitSum(n));\nconsole.log(digitSum(digitSum(n)));")},
      text="Write `digitSum(n)` that returns the sum of the digits of a non-negative whole number using % and division by 10. Read n and print digitSum(n) and digitSum(digitSum(n)) on two lines.",
      hints={"*": ["n % 10 is the last digit.", "n /= 10 removes the last digit (whole-number division)."], "javascript": ["n % 10 is the last digit.", "n = Math.trunc(n / 10) removes the last digit."]},
      mistake={"*": "Using a double for n, which never reaches 0 cleanly.", "javascript": "Writing n = n / 10 without Math.trunc, which never reaches 0 cleanly."}),
    F({"c": ("bool strong(const char *p) {\n    bool hasDigit = false;\n    bool hasUpper = false;\n    for (int i = 0; p[i] != '\\0'; i++) {\n        if (isdigit(p[i])) {\n            hasDigit = true;\n        }\n        if (isupper(p[i])) {\n            hasUpper = true;\n        }\n    }\n    return strlen(p) >= 8 && hasDigit && hasUpper;\n}",
             'char p[100];\nscanf("%99s", p);\nif (strong(p)) {\n    printf("Strong\\n");\n} else {\n    printf("Weak\\n");\n}'),
       "cpp": ("bool strong(string p) {\n    bool hasDigit = false;\n    bool hasUpper = false;\n    for (char ch : p) {\n        if (isdigit(ch)) {\n            hasDigit = true;\n        }\n        if (isupper(ch)) {\n            hasUpper = true;\n        }\n    }\n    return p.size() >= 8 && hasDigit && hasUpper;\n}",
               'string p;\ncin >> p;\nif (strong(p)) {\n    cout << "Strong" << endl;\n} else {\n    cout << "Weak" << endl;\n}'),
       "java": ("static boolean strong(String p) {\n    boolean hasDigit = false;\n    boolean hasUpper = false;\n    for (char ch : p.toCharArray()) {\n        if (Character.isDigit(ch)) {\n            hasDigit = true;\n        }\n        if (Character.isUpperCase(ch)) {\n            hasUpper = true;\n        }\n    }\n    return p.length() >= 8 && hasDigit && hasUpper;\n}",
                SC + 'if (strong(sc.next())) {\n    System.out.println("Strong");\n} else {\n    System.out.println("Weak");\n}'),
       "javascript": ('function strong(p) {\n    let hasDigit = false;\n    let hasUpper = false;\n    for (const ch of p) {\n        if (ch >= "0" && ch <= "9") {\n            hasDigit = true;\n        }\n        if (ch >= "A" && ch <= "Z") {\n            hasUpper = true;\n        }\n    }\n    return p.length >= 8 && hasDigit && hasUpper;\n}',
                      JS_LINES + '\nif (strong(lines[0])) {\n    console.log("Strong");\n} else {\n    console.log("Weak");\n}')},
      text="Write `strong(p)` that returns true if p has at least 8 characters, at least one digit and at least one capital letter. Read a password and print `Strong` or `Weak`.",
      hints=["Use two flags for digit and capital.", "Combine all three checks with &&."]),
    F({"c": ("int gcd(int a, int b) {\n    while (b != 0) {\n        int t = a % b;\n        a = b;\n        b = t;\n    }\n    return a;\n}", 'int a, b;\nscanf("%d %d", &a, &b);\nint g = gcd(a, b);\nprintf("%d\\n%d\\n", g, a * b / g);'),
       "cpp": ("int gcd(int a, int b) {\n    while (b != 0) {\n        int t = a % b;\n        a = b;\n        b = t;\n    }\n    return a;\n}", "int a, b;\ncin >> a >> b;\nint g = gcd(a, b);\ncout << g << endl;\ncout << a * b / g << endl;"),
       "java": ("static int gcd(int a, int b) {\n    while (b != 0) {\n        int t = a % b;\n        a = b;\n        b = t;\n    }\n    return a;\n}", SC + "int a = sc.nextInt();\nint b = sc.nextInt();\nint g = gcd(a, b);\nSystem.out.println(g);\nSystem.out.println(a * b / g);"),
       "javascript": ("function gcd(a, b) {\n    while (b !== 0) {\n        const t = a % b;\n        a = b;\n        b = t;\n    }\n    return a;\n}", JS_LINES + '\nconst [a, b] = lines[0].split(" ").map(Number);\nconst g = gcd(a, b);\nconsole.log(g);\nconsole.log(a * b / g);')},
      text="Write `gcd(a, b)` that returns the greatest common divisor using the rule: while b is not 0, the new a is b and the new b is a % b; then a is the answer. Read two numbers on one line and print the gcd and the lcm (a * b / gcd) on two lines.",
      hints=["Keep a % b in a spare variable t before changing a.", "The function gets copies of a and b, so the caller's a and b are unchanged for the lcm."],
      mistake="Changing a and b in main instead of in the function, so the lcm uses the wrong values.",
      notes="The function changes its own copies of a and b; the variables in the caller keep their values."),
]

# Fix the order: in C and C++ the function comes after main
PROBLEMS[4]["start"]["c"] = """#include <stdio.h>

int main(void) {
    printf("%ld\\n", cube(3));
    return 0;
}

long cube(long x) {
    return x * x * x;
}
"""
PROBLEMS[4]["start"]["cpp"] = """#include <iostream>
using namespace std;

int main() {
    cout << cube(3) << endl;
    return 0;
}

int cube(int x) {
    return x * x * x;
}
"""
