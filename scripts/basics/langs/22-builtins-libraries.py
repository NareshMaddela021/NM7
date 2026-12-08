from kit import JS_LINES, LANGS, X, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"


def W(c, cpp, java, js, **kw):
    """X() where each language is a main body, (top, body) or a whole program text starting with #include; start the same."""
    def mk(lang, v):
        if isinstance(v, str) and v.startswith("#include"):
            return v
        return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)

    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


C_WORDS = 'char words[100][50];\nint n = 0;\nwhile (scanf("%49s", words[n]) == 1) {\n    n++;\n}\n'
C_NUMS = 'int nums[100];\nint n = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    n++;\n}\n'
J_WORDS = SC + 'String[] words = sc.nextLine().trim().split(" ");\n'
JS_WORDS = JS_LINES + '\nconst words = lines[0].trim().split(" ");\n'

LEARN = {
    "c": [
        "C's standard library is a set of headers. #include <math.h> gives sqrt, pow, floor, ceil and fabs; <stdlib.h> gives abs, rand and qsort; <string.h> works on text.",
        "Include a header at the top of the file, before the code that uses it. A function from a header you did not include is not known.",
        "C has no sum, max, sort or zip ready for beginners: a short loop does each of them.",
        "<time.h> handles dates: fill a struct tm with a year, month and day, and mktime works out the weekday and the seconds since 1970.",
        "rand() % 6 + 1 gives a dice roll from 1 to 6; srand(time(NULL)) makes the rolls differ from run to run.",
    ],
    "cpp": [
        "C++'s standard library comes in headers: <cmath> gives sqrt, floor and ceil; <algorithm> gives sort, max_element, all_of and any_of; <numeric> gives accumulate.",
        "#include each header you use at the top. setprecision needs <iomanip>; a name from a header you did not include is not known.",
        "sort(v.begin(), v.end()) sorts a vector; accumulate(v.begin(), v.end(), 0) adds it up; *max_element(v.begin(), v.end()) is the biggest item.",
        "all_of(v.begin(), v.end(), test) is true when every item passes; any_of when at least one does.",
        "<random> gives random numbers: mt19937 is a generator, and uniform_int_distribution<int> dice(1, 6) turns it into dice rolls.",
    ],
    "java": [
        "Some classes are always ready: Math (Math.sqrt, Math.floor, Math.ceil, Math.abs, Math.max), String and Integer.",
        "Others are loaded with import at the top: import java.util.Arrays; or import java.time.LocalDate;.",
        "Arrays.sort(a) sorts an array; Collections.max(list) finds the biggest item; IntStream.rangeClosed(1, n).sum() adds 1 to n.",
        "Streams test every item: Arrays.stream(a).allMatch(x -> x >= 40) or anyMatch(...). java.time.LocalDate works with dates.",
        "new Random().nextInt(6) + 1 gives a dice roll from 1 to 6.",
    ],
    "javascript": [
        "Some objects are always ready: Math (Math.sqrt, Math.floor, Math.ceil, Math.max), Number, String, Array, Date and JSON.",
        "Node.js adds modules loaded with require, like require(\"fs\") for files. There is no import step for Math.",
        "Arrays come with tools: sort, map, filter, reduce, every and some. forEach((item, i) => ...) gives each item with its position.",
        "new Date(\"2026-12-08\") reads a date; getUTCDay() gives its weekday (0 is Sunday), and subtracting two dates gives milliseconds.",
        "Math.floor(Math.random() * 6) + 1 gives a dice roll from 1 to 6.",
    ],
}

EXAMPLE = {
    "c": whole("c", "", 'printf("%.1f\\n", sqrt(49));\nprintf("%.0f %.0f\\n", ceil(4.2), floor(4.8));\nconst char *names[] = {"Asha", "Ravi"};\nfor (int i = 0; i < 2; i++) {\n    printf("%d %s\\n", i + 1, names[i]);\n}\nprintf("%d\\n", abs(-7));'),
    "cpp": whole("cpp", "", 'cout << sqrt(49) << endl;\ncout << ceil(4.2) << " " << floor(4.8) << endl;\nvector<int> v = {3, 9, 4};\ncout << *max_element(v.begin(), v.end()) << endl;\nsort(v.begin(), v.end());\ncout << v[0] << " " << accumulate(v.begin(), v.end(), 0) << endl;'),
    "java": whole("java", "", 'System.out.println(Math.sqrt(49));\nSystem.out.println(Math.ceil(4.2) + " " + Math.floor(4.8));\nint[] a = {3, 9, 4};\nArrays.sort(a);\nSystem.out.println(Arrays.toString(a));\nSystem.out.println(Math.max(a[0], a[2]));'),
    "javascript": whole("javascript", "", 'console.log(Math.sqrt(49));\nconsole.log(Math.ceil(4.2) + " " + Math.floor(4.8));\n["Asha", "Ravi"].forEach((name, i) => {\n    console.log(i + 1 + " " + name);\n});\nconsole.log(Math.max(3, 9, 4));'),
}

_P1 = {"c": whole("c", "", 'printf("%.0f %.0f\\n", floor(7.9), ceil(7.1));'), "cpp": whole("cpp", "", 'cout << floor(7.9) << " " << ceil(7.1) << endl;'),
       "java": whole("java", "", 'System.out.println((int) Math.floor(7.9) + " " + (int) Math.ceil(7.1));'), "javascript": whole("javascript", "", 'console.log(Math.floor(7.9) + " " + Math.ceil(7.1));')}
_P2 = {"c": whole("c", "", 'char s[] = "ab";\nfor (int i = 0; s[i] != \'\\0\'; i++) {\n    printf("%d %c\\n", i, s[i]);\n}'),
       "cpp": whole("cpp", "", 'string s = "ab";\nfor (int i = 0; i < (int) s.size(); i++) {\n    cout << i << " " << s[i] << endl;\n}'),
       "java": whole("java", "", 'String s = "ab";\nfor (int i = 0; i < s.length(); i++) {\n    System.out.println(i + " " + s.charAt(i));\n}'),
       "javascript": whole("javascript", "", '[..."ab"].forEach((c, i) => {\n    console.log(i + " " + c);\n});')}
_P3 = {"c": whole("c", "", 'printf("%d\\n", abs(-3) * 2);'), "cpp": whole("cpp", "", "cout << abs(-3) * 2 << endl;"),
       "java": whole("java", "", "System.out.println(Math.abs(-3) * 2);"), "javascript": whole("javascript", "", "console.log(Math.abs(-3) * 2);")}
_B1 = {"c": '#include <stdio.h>\n\nint main(void) {\n    printf("%d\\n", INT_MAX);\n    return 0;\n}',
       "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << setprecision(3) << 3.14159 << endl;\n    return 0;\n}",
       "java": "public class Main {\n    public static void main(String[] args) {\n        System.out.println(sqrt(25));\n    }\n}",
       "javascript": "const x = 25;\nconst root = sqrt(x);\nconsole.log(root);"}
_B1_MARK = {"c": ("#include", "INT_MAX", "return 0"), "cpp": ("#include", "setprecision", "return 0"), "java": ("public class", "sqrt", "}"), "javascript": ("const x", "sqrt", "console.log")}
_B1_WHY = {"c": "INT_MAX comes from <limits.h>, which is not included.", "cpp": "setprecision comes from <iomanip>, which is not included.",
           "java": "sqrt belongs to the Math class: write Math.sqrt.", "javascript": "sqrt belongs to Math: write Math.sqrt."}
_B2 = {"c": whole("c", "", 'int nums[] = {3, -1, 4};\nint found = 1;\nfor (int i = 0; i < 3; i++) {\n    if (!(nums[i] < 0)) {\n        found = 0;\n    }\n}\nprintf("%d\\n", found);'),
       "cpp": whole("cpp", "", "vector<int> nums = {3, -1, 4};\ncout << all_of(nums.begin(), nums.end(), [](int x) { return x < 0; }) << endl;"),
       "java": whole("java", "", "int[] nums = {3, -1, 4};\nSystem.out.println(Arrays.stream(nums).allMatch(x -> x < 0));"),
       "javascript": whole("javascript", "", "const nums = [3, -1, 4];\nconsole.log(nums.every((x) => x < 0));")}
_B2_Q = {"c": "This should print 1 if any number is negative. What is wrong?", "cpp": "This should print 1 if any number is negative. What is wrong?",
         "java": "This should print true if any number is negative. What is wrong?", "javascript": "This should print true if any number is negative. What is wrong?"}
_B2_OPTS = {"c": ["It checks that every number is negative; start found at 0 and set it to 1 when a number is negative", "x < 0 should be x > 0", "The loop should start at 1", "Nothing is wrong"],
            "cpp": ["It should use any_of, not all_of", "x < 0 should be x > 0", "nums must be a set", "Nothing is wrong"],
            "java": ["It should use anyMatch, not allMatch", "x < 0 should be x > 0", "nums must be a list", "Nothing is wrong"],
            "javascript": ["It should use some, not every", "x < 0 should be x > 0", "nums must be a Set", "Nothing is wrong"]}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["7 8", "8 7", "7 7", "8 8"], 0, "floor rounds down and ceil rounds up."),
        predict("What does this print?", _P2[lang], ["0 a\n1 b", "1 a\n2 b", "a 0\nb 1", "0\n1"], 0, "Positions start at 0, and each line shows the position, then the letter."),
        predict("What does this print?", _P3[lang], ["6", "-6", "3", "An error"], 0, "abs(-3) is 3, and 3 * 2 is 6."),
        bug("Which line causes an error?", _B1[lang], [line_of(_B1[lang], m) for m in _B1_MARK[lang]] + ["No line"], 1, _B1_WHY[lang]),
        bug(_B2_Q[lang], _B2[lang], _B2_OPTS[lang], 0, "Only one number is negative, so every number being negative is false."),
    ]
    for lang in LANGS
}

COMBO_TOP = {
    "c": "char letters[26][10];\nint n, k;\nchar pick[27];\n\nvoid choose(int start, int used) {\n    if (used == k) {\n        pick[used] = '\\0';\n        printf(\"%s\\n\", pick);\n        return;\n    }\n    for (int i = start; i < n; i++) {\n        pick[used] = letters[i][0];\n        choose(i + 1, used + 1);\n    }\n}",
    "cpp": "vector<string> letters;\nint k;\n\nvoid choose(int start, string pick) {\n    if ((int) pick.size() == k) {\n        cout << pick << endl;\n        return;\n    }\n    for (int i = start; i < (int) letters.size(); i++) {\n        choose(i + 1, pick + letters[i]);\n    }\n}",
    "java": "static String[] letters;\nstatic int k;\n\nstatic void choose(int start, String pick) {\n    if (pick.length() == k) {\n        System.out.println(pick);\n        return;\n    }\n    for (int i = start; i < letters.length; i++) {\n        choose(i + 1, pick + letters[i]);\n    }\n}",
    "javascript": "function choose(letters, k, start, pick) {\n    if (pick.length === k) {\n        console.log(pick);\n        return;\n    }\n    for (let i = start; i < letters.length; i++) {\n        choose(letters, k, i + 1, pick + letters[i]);\n    }\n}",
}

PROBLEMS = [
    # 1 use math
    W('double x;\nscanf("%lf", &x);\nprintf("%.4f\\n", sqrt(x));\nprintf("%.0f %.0f\\n", floor(x), ceil(x));\nprintf("%.2f\\n", acos(-1) * x * x);',
      'double x;\ncin >> x;\ncout << fixed << setprecision(4) << sqrt(x) << endl;\ncout << setprecision(0) << floor(x) << " " << ceil(x) << endl;\ncout << setprecision(2) << M_PI * x * x << endl;',
      SC + 'double x = sc.nextDouble();\nSystem.out.println(String.format("%.4f", Math.sqrt(x)));\nSystem.out.println((int) Math.floor(x) + " " + (int) Math.ceil(x));\nSystem.out.println(String.format("%.2f", Math.PI * x * x));',
      JS_LINES + '\nconst x = Number(lines[0]);\nconsole.log(Math.sqrt(x).toFixed(4));\nconsole.log(Math.floor(x) + " " + Math.ceil(x));\nconsole.log((Math.PI * x * x).toFixed(2));',
      own=True, title={"c": "Use math.h", "cpp": "Use cmath", "java": "Use Math", "javascript": "Use Math"},
      text={"c": "Type this program. It reads a number and uses the math library: the square root (4 decimals), floor and ceil, and the area of a circle with that radius (2 decimals).",
            "cpp": "Type this program. It reads a number and uses the cmath library: the square root (4 decimals), floor and ceil, and the area of a circle with that radius (2 decimals).",
            "java": "Type this program. It reads a number and uses the Math class: the square root (4 decimals), floor and ceil, and the area of a circle with that radius (2 decimals).",
            "javascript": "Type this program. It reads a number and uses Math: the square root (4 decimals), floor and ceil, and the area of a circle with that radius (2 decimals)."},
      hints={"c": ["sqrt, floor, ceil and acos come from math.h.", "acos(-1) is pi; standard C has no ready name for it."], "cpp": ["sqrt, floor and ceil come from cmath; M_PI is pi.", "setprecision changes how many decimals are printed."],
             "java": ["Math is always ready, no import needed.", "Math.PI is pi."], "javascript": ["Math is always ready.", "toFixed sets the number of decimals."]},
      mistake={"c": "Reading a double with %d, which needs %lf.", "cpp": "Forgetting fixed, so setprecision counts all digits, not decimals.",
               "java": "Writing sqrt(x) without Math. in front.", "javascript": "Writing sqrt(x) without Math. in front."},
      notes={"c": "C11 has no name for pi, so acos(-1) works it out.", "cpp": "M_PI comes with cmath on this compiler (it is not in every one).", "java": "The Math class is in java.lang, so it needs no import.",
             "javascript": "Math is built into JavaScript, so it needs no import."}),
    # 2 numbered list
    W(C_WORDS + 'for (int i = 0; i < n; i++) {\n    printf("%d. %s\\n", i + 1, words[i]);\n}', 'string w;\nint i = 1;\nwhile (cin >> w) {\n    cout << i << ". " << w << endl;\n    i++;\n}',
      J_WORDS + 'for (int i = 0; i < words.length; i++) {\n    System.out.println((i + 1) + ". " + words[i]);\n}', JS_WORDS + 'words.forEach((w, i) => {\n    console.log(i + 1 + ". " + w);\n});',
      text="Type this program. It numbers the words in a line starting from 1.",
      hints={"*": ["The position starts at 0, so print i + 1.", "Print the dot and a space after the number."], "javascript": ["forEach gives each item and its position.", "The position starts at 0, so print i + 1."],
             "cpp": ["A counter i starts at 1.", "Add 1 to it after each word."]},
      mistake={"*": "Printing i instead of i + 1, which numbers from 0.", "cpp": "Starting the counter at 0."},
      notes={"c": "C has nothing like enumerate: the loop's own i is the position.", "cpp": "C++ has nothing like enumerate: a counter keeps the position.", "java": "Java has nothing like enumerate: the loop's own i is the position.",
             "javascript": "forEach gives the position as its second value."}),
    # 3 fix the include / name
    W('int n;\nscanf("%d", &n);\nprintf("%.4f\\n", sqrt(n));', "#include <iostream>\n#include <cmath>\n#include <iomanip>\nusing namespace std;\n\nint main() {\n    int n;\n    cin >> n;\n    cout << fixed << setprecision(4) << sqrt(n) << endl;\n    return 0;\n}\n",
      SC + "System.out.println(Math.sqrt(sc.nextInt()));", JS_LINES + "\nconsole.log(Math.sqrt(Number(lines[0])));",
      start=('int n;\nscanf("%d", &n);\nprintf("%.4f\\n", isqrt(n));', "#include <iostream>\n#include <cmath>\nusing namespace std;\n\nint main() {\n    int n;\n    cin >> n;\n    cout << fixed << setprecision(4) << sqrt(n) << endl;\n    return 0;\n}\n",
             SC + "System.out.println(sqrt(sc.nextInt()));", JS_LINES + "\nconsole.log(sqrt(Number(lines[0])));"),
      own={"c": True, "cpp": True, "javascript": True},
      title={"c": "Fix the library call", "cpp": "Fix the include", "java": "Fix the library call", "javascript": "Fix the library call"},
      text={"c": "This program should print the square root of the number read, with 4 decimals. It does not build: there is no isqrt in C's math library. Fix it.",
            "cpp": "This program should print the square root of the number read, with 4 decimals. It does not compile. Fix it.",
            "java": "This program should print the square root of the number read. It does not compile. Fix it.",
            "javascript": "This program should print the square root of the number read. It crashes with a ReferenceError. Fix it."},
      hints={"c": ["The square root function in math.h is sqrt.", "It takes and gives a double, which %.4f prints."], "cpp": ["setprecision lives in the iomanip header.", "Add #include <iomanip> at the top."],
             "java": ["sqrt belongs to the Math class.", "Write Math.sqrt."], "javascript": ["sqrt belongs to Math.", "Write Math.sqrt."]},
      mistake={"c": "Printing the result with %d, which is for whole numbers.", "cpp": "Adding the include below main, where it comes too late.",
               "java": "Adding import java.lang.Math; and still calling sqrt alone.", "javascript": "Trying to require a math module; Math is already there."},
      notes={"c": "math.h has sqrt for doubles; a function the library does not have cannot be linked.", "cpp": "Each tool comes from one header: setprecision from <iomanip>, sqrt from <cmath>.",
             "java": "Methods of a class are called with the class name in front: Math.sqrt.", "javascript": "Math's tools are used with Math. in front."}),
    # 4 fix any and all
    W(C_NUMS + 'int ok = 1;\nfor (int i = 0; i < n; i++) {\n    if (nums[i] < 40) {\n        ok = 0;\n    }\n}\nif (ok) {\n    printf("Yes\\n");\n} else {\n    printf("No\\n");\n}',
      'vector<int> marks;\nint x;\nwhile (cin >> x) {\n    marks.push_back(x);\n}\nif (all_of(marks.begin(), marks.end(), [](int m) { return m >= 40; })) {\n    cout << "Yes" << endl;\n} else {\n    cout << "No" << endl;\n}',
      SC + 'int[] marks = Arrays.stream(sc.nextLine().trim().split(" ")).mapToInt(Integer::parseInt).toArray();\nif (Arrays.stream(marks).allMatch(m -> m >= 40)) {\n    System.out.println("Yes");\n} else {\n    System.out.println("No");\n}',
      JS_LINES + '\nconst marks = lines[0].trim().split(" ").map(Number);\nif (marks.every((m) => m >= 40)) {\n    console.log("Yes");\n} else {\n    console.log("No");\n}',
      start=(C_NUMS + 'int ok = 0;\nfor (int i = 0; i < n; i++) {\n    if (nums[i] >= 40) {\n        ok = 1;\n    }\n}\nif (ok) {\n    printf("Yes\\n");\n} else {\n    printf("No\\n");\n}',
             'vector<int> marks;\nint x;\nwhile (cin >> x) {\n    marks.push_back(x);\n}\nif (any_of(marks.begin(), marks.end(), [](int m) { return m >= 40; })) {\n    cout << "Yes" << endl;\n} else {\n    cout << "No" << endl;\n}',
             SC + 'int[] marks = Arrays.stream(sc.nextLine().trim().split(" ")).mapToInt(Integer::parseInt).toArray();\nif (Arrays.stream(marks).anyMatch(m -> m >= 40)) {\n    System.out.println("Yes");\n} else {\n    System.out.println("No");\n}',
             JS_LINES + '\nconst marks = lines[0].trim().split(" ").map(Number);\nif (marks.some((m) => m >= 40)) {\n    console.log("Yes");\n} else {\n    console.log("No");\n}'),
      title={"c": "Fix the every check", "cpp": "Fix any_of and all_of", "java": "Fix anyMatch and allMatch", "javascript": "Fix some and every"},
      hints={"c": ["The loop sets ok when at least one mark passes.", "Start ok at 1 and set it to 0 when a mark is below 40."], "cpp": ["any_of is true if at least one passes.", "all_of is true only if every one passes."],
             "java": ["anyMatch is true if at least one passes.", "allMatch is true only if every one passes."], "javascript": ["some is true if at least one passes.", "every is true only if every one passes."]},
      mistake="Changing >= to <, which flips the meaning.",
      notes={"c": "C has no all or any, so a loop with a flag does it.", "cpp": "all_of and any_of come from <algorithm>; the [](int m) { ... } part is a small function written in place.",
             "java": "Arrays.stream turns the array into a stream, which has allMatch and anyMatch.", "javascript": "every and some are array methods."}),
    # 5 fix the zip
    W('char names[100][50];\nint marks[100];\nint n = 0;\nchar line[1000];\nfgets(line, 1000, stdin);\nfor (char *p = strtok(line, " \\n"); p != NULL; p = strtok(NULL, " \\n")) {\n    strcpy(names[n++], p);\n}\nfor (int i = 0; i < n; i++) {\n    scanf("%d", &marks[i]);\n}\nfor (int i = 0; i < n; i++) {\n    printf("%s: %d\\n", names[i], marks[i]);\n}',
      'string line1, line2, w;\ngetline(cin, line1);\ngetline(cin, line2);\nvector<string> names, marks;\nistringstream a(line1), b(line2);\nwhile (a >> w) {\n    names.push_back(w);\n}\nwhile (b >> w) {\n    marks.push_back(w);\n}\nfor (int i = 0; i < (int) names.size(); i++) {\n    cout << names[i] << ": " << marks[i] << endl;\n}',
      SC + 'String[] names = sc.nextLine().trim().split(" ");\nString[] marks = sc.nextLine().trim().split(" ");\nfor (int i = 0; i < names.length; i++) {\n    System.out.println(names[i] + ": " + marks[i]);\n}',
      JS_LINES + '\nconst names = lines[0].trim().split(" ");\nconst marks = lines[1].trim().split(" ");\nnames.forEach((n, i) => {\n    console.log(n + ": " + marks[i]);\n});',
      start=('char names[100][50];\nint marks[100];\nint n = 0;\nchar line[1000];\nfgets(line, 1000, stdin);\nfor (char *p = strtok(line, " \\n"); p != NULL; p = strtok(NULL, " \\n")) {\n    strcpy(names[n++], p);\n}\nfor (int i = 0; i < n; i++) {\n    scanf("%d", &marks[i]);\n}\nfor (int i = 0; i < n; i++) {\n    for (int j = 0; j < n; j++) {\n        printf("%s: %d\\n", names[i], marks[j]);\n    }\n}',
             'string line1, line2, w;\ngetline(cin, line1);\ngetline(cin, line2);\nvector<string> names, marks;\nistringstream a(line1), b(line2);\nwhile (a >> w) {\n    names.push_back(w);\n}\nwhile (b >> w) {\n    marks.push_back(w);\n}\nfor (string n : names) {\n    for (string m : marks) {\n        cout << n << ": " << m << endl;\n    }\n}',
             SC + 'String[] names = sc.nextLine().trim().split(" ");\nString[] marks = sc.nextLine().trim().split(" ");\nfor (String n : names) {\n    for (String m : marks) {\n        System.out.println(n + ": " + m);\n    }\n}',
             JS_LINES + '\nconst names = lines[0].trim().split(" ");\nconst marks = lines[1].trim().split(" ");\nfor (const n of names) {\n    for (const m of marks) {\n        console.log(n + ": " + m);\n    }\n}'),
      title="Fix the pairing",
      hints={"*": ["Two nested loops pair every name with every mark.", "One loop over the positions pairs names[i] with marks[i]."], "javascript": ["Two nested loops pair every name with every mark.", "forEach gives the position i, so use marks[i]."]},
      mistake="Looping up to the number of marks without checking the two lines are the same length.",
      notes={"c": "C has no zip: one loop over the positions walks both arrays side by side.", "cpp": "C++17 has no zip: one loop over the positions walks both vectors side by side.",
             "java": "Java has no zip: one loop over the positions walks both arrays side by side.", "javascript": "JavaScript has no zip: forEach gives the position, which picks the matching mark."}),
    # 6 round up pages
    W('int n;\nscanf("%d", &n);\nprintf("%d\\n", (int) ceil(n / 30.0));', "int n;\ncin >> n;\ncout << (int) ceil(n / 30.0) << endl;",
      SC + "int n = sc.nextInt();\nSystem.out.println((int) Math.ceil(n / 30.0));", JS_LINES + "\nconst n = Number(lines[0]);\nconsole.log(Math.ceil(n / 30));",
      start=('int n;\nscanf("%d", &n);\nprintf("%d\\n", n / 30);', "int n;\ncin >> n;\ncout << n / 30 << endl;", SC + "int n = sc.nextInt();\nSystem.out.println(n / 30);",
             JS_LINES + "\nconst n = Number(lines[0]);\nconsole.log(Math.floor(n / 30));"),
      text={"c": "This program prints how many full pages are needed for n lines at 30 lines per page, rounding down. Change it to round up with ceil from math.h.",
            "cpp": "This program prints how many full pages are needed for n lines at 30 lines per page, rounding down. Change it to round up with ceil from cmath.",
            "java": "This program prints how many full pages are needed for n lines at 30 lines per page, rounding down. Change it to round up with Math.ceil.",
            "javascript": "This program prints how many full pages are needed for n lines at 30 lines per page, rounding down. Change it to round up with Math.ceil."},
      hints={"*": ["Whole-number division rounds down.", "Divide by 30.0 so the decimals stay, then round up with ceil."], "javascript": ["Math.floor rounds down.", "Math.ceil(n / 30) rounds up."]},
      mistake={"*": "Writing ceil(n / 30), where the whole-number division has already thrown the decimals away.", "javascript": "Adding 1 to the result always, which is wrong when n is a multiple of 30."},
      notes={"c": "n / 30 with two whole numbers drops the decimals, so n / 30.0 keeps them for ceil.", "cpp": "n / 30 with two whole numbers drops the decimals, so n / 30.0 keeps them for ceil.",
             "java": "n / 30 with two ints drops the decimals, so n / 30.0 keeps them for Math.ceil.", "javascript": "Division in JavaScript keeps the decimals, so Math.ceil can round up."}),
    # 7 counter
    W('char s[200];\nscanf("%199s", s);\nint counts[256] = {0};\nfor (int i = 0; s[i] != \'\\0\'; i++) {\n    counts[(unsigned char) s[i]]++;\n}\nchar best = s[0];\nfor (int i = 0; s[i] != \'\\0\'; i++) {\n    if (counts[(unsigned char) s[i]] > counts[(unsigned char) best]) {\n        best = s[i];\n    }\n}\nprintf("%c %d\\n", best, counts[(unsigned char) best]);',
      'string s;\ncin >> s;\nmap<char, int> counts;\nfor (char ch : s) {\n    counts[ch]++;\n}\nauto best = max_element(counts.begin(), counts.end(), [](auto a, auto b) { return a.second < b.second; });\ncout << best->first << " " << best->second << endl;',
      SC + 'String s = sc.next();\nTreeMap<Character, Integer> counts = new TreeMap<>();\nfor (char ch : s.toCharArray()) {\n    counts.put(ch, counts.getOrDefault(ch, 0) + 1);\n}\nMap.Entry<Character, Integer> best = Collections.max(counts.entrySet(), Map.Entry.comparingByValue());\nSystem.out.println(best.getKey() + " " + best.getValue());',
      JS_LINES + '\nconst counts = new Map();\nfor (const ch of lines[0]) {\n    counts.set(ch, (counts.get(ch) || 0) + 1);\n}\nconst best = [...counts].reduce((a, b) => (b[1] > a[1] ? b : a));\nconsole.log(best[0] + " " + best[1]);',
      start=('char s[200];\nscanf("%199s", s);\nint counts[256] = {0};\nfor (int i = 0; s[i] != \'\\0\'; i++) {\n    counts[(unsigned char) s[i]]++;\n}\nchar best = s[0];\nfor (int i = 0; s[i] != \'\\0\'; i++) {\n    if (counts[(unsigned char) s[i]] > counts[(unsigned char) best]) {\n        best = s[i];\n    }\n}\nprintf("%c\\n", best);',
             'string s;\ncin >> s;\nmap<char, int> counts;\nfor (char ch : s) {\n    counts[ch]++;\n}\nchar best = s[0];\nfor (auto p : counts) {\n    if (p.second > counts[best]) {\n        best = p.first;\n    }\n}\ncout << best << endl;',
             SC + 'String s = sc.next();\nTreeMap<Character, Integer> counts = new TreeMap<>();\nfor (char ch : s.toCharArray()) {\n    counts.put(ch, counts.getOrDefault(ch, 0) + 1);\n}\nchar best = s.charAt(0);\nfor (char ch : counts.keySet()) {\n    if (counts.get(ch) > counts.get(best)) {\n        best = ch;\n    }\n}\nSystem.out.println(best);',
             JS_LINES + '\nconst counts = new Map();\nfor (const ch of lines[0]) {\n    counts.set(ch, (counts.get(ch) || 0) + 1);\n}\nlet best = lines[0][0];\nfor (const [ch, c] of counts) {\n    if (c > counts.get(best)) {\n        best = ch;\n    }\n}\nconsole.log(best);'),
      title={"c": "Print the count too", "cpp": "max_element instead of a loop", "java": "Collections.max instead of a loop", "javascript": "reduce instead of a loop"},
      text={"c": "This program counts letters in an array of counts and prints the most common letter. Change it to print the letter and its count, like `a 3`.",
            "cpp": "This program counts letters and finds the most common one with a loop. Change it to find it with max_element from <algorithm>, and print the letter and its count, like `a 3`.",
            "java": "This program counts letters and finds the most common one with a loop. Change it to find it with Collections.max, and print the letter and its count, like `a 3`.",
            "javascript": "This program counts letters and finds the most common one with a loop. Change it to find it with reduce, and print the letter and its count, like `a 3`."},
      hints={"c": ["counts[best] is the count of the best letter.", "Print it after the letter."], "cpp": ["max_element takes a compare function: compare the second values.", "It gives an iterator: best->first and best->second."],
             "java": ["Collections.max(counts.entrySet(), Map.Entry.comparingByValue()) gives the entry with the biggest count.", "getKey() and getValue() read it."],
             "javascript": ["[...counts] turns the Map into [letter, count] pairs.", "reduce keeps the pair with the bigger count."]},
      mistake={"c": "Printing counts[0], which is the count of a character that is not in the word.", "cpp": "Calling max_element with no compare function, which picks the biggest letter, not the biggest count.",
               "java": "Using Collections.max(counts.keySet()), which picks the biggest letter, not the biggest count.", "javascript": "Using Math.max on the Map, which gives NaN."},
      notes={"c": "C has nothing like a Counter: an array with one count per character does the job.", "cpp": "max_element comes from <algorithm>; on a map it gives an iterator to the best pair.",
             "java": "Map.Entry.comparingByValue() compares entries by their values.", "javascript": "reduce goes through the array keeping one result, here the best pair so far."}),
    # 8 dates apart
    W(("long dayNumber(const char *text) {\n    struct tm t = {0};\n    sscanf(text, \"%d-%d-%d\", &t.tm_year, &t.tm_mon, &t.tm_mday);\n    t.tm_year -= 1900;\n    t.tm_mon -= 1;\n    t.tm_hour = 12;\n    t.tm_isdst = -1;\n    return (long) (mktime(&t) / 86400);\n}",
       'char a[20], b[20];\nscanf("%19s %19s", a, b);\nlong d = dayNumber(b) - dayNumber(a);\nif (d < 0) {\n    d = -d;\n}\nprintf("%ld\\n", d);'),
      ("long dayNumber(string text) {\n    tm t = {};\n    sscanf(text.c_str(), \"%d-%d-%d\", &t.tm_year, &t.tm_mon, &t.tm_mday);\n    t.tm_year -= 1900;\n    t.tm_mon -= 1;\n    t.tm_hour = 12;\n    t.tm_isdst = -1;\n    return (long) (mktime(&t) / 86400);\n}",
       "string a, b;\ncin >> a >> b;\nlong d = dayNumber(b) - dayNumber(a);\nif (d < 0) {\n    d = -d;\n}\ncout << d << endl;"),
      SC + "LocalDate a = LocalDate.parse(sc.next());\nLocalDate b = LocalDate.parse(sc.next());\nSystem.out.println(Math.abs(ChronoUnit.DAYS.between(a, b)));",
      JS_LINES + "\nconst a = new Date(lines[0]);\nconst b = new Date(lines[1]);\nconsole.log(Math.round(Math.abs(b - a) / 86400000));",
      text={"c": "Read two dates as `YYYY-MM-DD` on two lines. Print how many days apart they are (always positive), using mktime from time.h.",
            "cpp": "Read two dates as `YYYY-MM-DD` on two lines. Print how many days apart they are (always positive), using mktime from ctime.",
            "java": "Read two dates as `YYYY-MM-DD` on two lines. Print how many days apart they are (always positive), using java.time.",
            "javascript": "Read two dates as `YYYY-MM-DD` on two lines. Print how many days apart they are (always positive), using Date."},
      hints={"c": ["Fill a struct tm: years count from 1900 and months from 0.", "mktime gives seconds; a day is 86400 seconds."], "cpp": ["Fill a tm: years count from 1900 and months from 0.", "mktime gives seconds; a day is 86400 seconds."],
             "java": ["LocalDate.parse reads a YYYY-MM-DD date.", "ChronoUnit.DAYS.between(a, b) counts the days."], "javascript": ["new Date(text) reads a YYYY-MM-DD date.", "Subtracting dates gives milliseconds; a day is 86400000 of them."]},
      mistake={"c": "Forgetting that tm_mon counts from 0, which shifts every date by a month.", "cpp": "Forgetting that tm_mon counts from 0, which shifts every date by a month.",
               "java": "Subtracting the texts, which does not work.", "javascript": "Forgetting to divide by the milliseconds in a day."},
      notes={"c": "C's time.h works in seconds: mktime turns a date into seconds, and noon (tm_hour = 12) keeps a summer-time hour from changing the day.",
             "cpp": "C++17 has no calendar dates in chrono, so this uses mktime from <ctime>; noon (tm_hour = 12) keeps a summer-time hour from changing the day.",
             "java": "java.time.LocalDate is a date without a time, so there is nothing to round.", "javascript": "A YYYY-MM-DD date is read as midnight UTC, so the gap is a whole number of days."}),
    # 9 day of the week
    W('const char *names[] = {"Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"};\nstruct tm t = {0};\nscanf("%d-%d-%d", &t.tm_year, &t.tm_mon, &t.tm_mday);\nt.tm_year -= 1900;\nt.tm_mon -= 1;\nt.tm_hour = 12;\nt.tm_isdst = -1;\nmktime(&t);\nprintf("%s\\n", names[t.tm_wday]);',
      'string names[] = {"Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"};\ntm t = {};\nchar dash;\ncin >> t.tm_year >> dash >> t.tm_mon >> dash >> t.tm_mday;\nt.tm_year -= 1900;\nt.tm_mon -= 1;\nt.tm_hour = 12;\nt.tm_isdst = -1;\nmktime(&t);\ncout << names[t.tm_wday] << endl;',
      SC + 'String[] names = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"};\nLocalDate d = LocalDate.parse(sc.next());\nSystem.out.println(names[d.getDayOfWeek().getValue() - 1]);',
      JS_LINES + '\nconst names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];\nconsole.log(names[new Date(lines[0]).getUTCDay()]);',
      text={"c": "Read a date as `YYYY-MM-DD` and print the name of its weekday, like `Tuesday`. Use a list of day names and the tm_wday that mktime fills in (0 is Sunday).",
            "cpp": "Read a date as `YYYY-MM-DD` and print the name of its weekday, like `Tuesday`. Use a list of day names and the tm_wday that mktime fills in (0 is Sunday).",
            "java": "Read a date as `YYYY-MM-DD` and print the name of its weekday, like `Tuesday`. Use a list of day names and getDayOfWeek().getValue() (1 is Monday).",
            "javascript": "Read a date as `YYYY-MM-DD` and print the name of its weekday, like `Tuesday`. Use a list of day names and getUTCDay() (0 is Sunday)."},
      hints={"c": ["mktime fills in tm_wday, from 0 for Sunday to 6 for Saturday.", "Use it as a position in the list of names."], "cpp": ["mktime fills in tm_wday, from 0 for Sunday to 6 for Saturday.", "Use it as a position in the list of names."],
             "java": ["getValue() gives 1 for Monday up to 7 for Sunday.", "Subtract 1 to use it as a position."], "javascript": ["getUTCDay() gives 0 for Sunday up to 6 for Saturday.", "Use it as a position in the list of names."]},
      mistake={"*": "Starting the list with Monday, which is one day off.", "java": "Forgetting the - 1, which is one day off and crashes on Sundays."},
      notes={"c": "mktime also works out the weekday and stores it in tm_wday.", "cpp": "mktime also works out the weekday and stores it in tm_wday; the char dash reads past each -.",
             "java": "getDayOfWeek() gives a DayOfWeek; getValue() is its number from 1 to 7.", "javascript": "getUTCDay() matches the way the date was read (as UTC); getDay() could be a day off in some time zones."}),
    # 10 statistics
    W(C_NUMS + 'for (int i = 0; i < n; i++) {\n    for (int j = 0; j < n - 1 - i; j++) {\n        if (nums[j] > nums[j + 1]) {\n            int t = nums[j];\n            nums[j] = nums[j + 1];\n            nums[j + 1] = t;\n        }\n    }\n}\nint total = 0;\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n}\ndouble median = n % 2 == 1 ? nums[n / 2] : (nums[n / 2 - 1] + nums[n / 2]) / 2.0;\nprintf("%.2f\\n%.2f\\n%d\\n", (double) total / n, median, nums[n - 1] - nums[0]);',
      'vector<int> v;\nint x;\nwhile (cin >> x) {\n    v.push_back(x);\n}\nsort(v.begin(), v.end());\nint n = v.size();\ndouble mean = (double) accumulate(v.begin(), v.end(), 0) / n;\ndouble median = n % 2 == 1 ? v[n / 2] : (v[n / 2 - 1] + v[n / 2]) / 2.0;\ncout << fixed << setprecision(2) << mean << endl << median << endl;\ncout << v.back() - v.front() << endl;',
      SC + 'int[] v = Arrays.stream(sc.nextLine().trim().split(" ")).mapToInt(Integer::parseInt).toArray();\nArrays.sort(v);\nint n = v.length;\ndouble mean = Arrays.stream(v).average().getAsDouble();\ndouble median = n % 2 == 1 ? v[n / 2] : (v[n / 2 - 1] + v[n / 2]) / 2.0;\nSystem.out.println(String.format("%.2f", mean));\nSystem.out.println(String.format("%.2f", median));\nSystem.out.println(v[n - 1] - v[0]);',
      JS_LINES + '\nconst v = lines[0].trim().split(" ").map(Number).sort((a, b) => a - b);\nconst n = v.length;\nconst mean = v.reduce((a, b) => a + b, 0) / n;\nconst median = n % 2 === 1 ? v[(n - 1) / 2] : (v[n / 2 - 1] + v[n / 2]) / 2;\nconsole.log(mean.toFixed(2));\nconsole.log(median.toFixed(2));\nconsole.log(v[n - 1] - v[0]);',
      own=True, title={"*": "Mean, median and range"},
      text="Read a line of whole numbers. Print the mean and the median with 2 decimals, and then the largest minus the smallest, each on its own line.",
      hints={"*": ["Sort the numbers first: the median is the middle one, or the average of the two middle ones.", "After sorting, the range is the last minus the first."]},
      mistake="Taking the middle of the unsorted list as the median.",
      notes={"c": "C has no statistics library, so a sort and a loop do the work.", "cpp": "There is no statistics library: sort and accumulate do most of the work.",
             "java": "There is no statistics library: Arrays.sort and a stream's average do most of the work.", "javascript": "There is no statistics library: sort and reduce do most of the work."}),
    # 11 dice check
    W('srand(time(NULL));\nint ok = 1;\nint count = 0;\nfor (int i = 0; i < 1000; i++) {\n    int r = rand() % 6 + 1;\n    if (r < 1 || r > 6) {\n        ok = 0;\n    }\n    count++;\n}\nif (ok) {\n    printf("ok\\n");\n}\nprintf("%d\\n", count);',
      'mt19937 gen(random_device{}());\nuniform_int_distribution<int> dice(1, 6);\nvector<int> rolls;\nfor (int i = 0; i < 1000; i++) {\n    rolls.push_back(dice(gen));\n}\nif (all_of(rolls.begin(), rolls.end(), [](int r) { return r >= 1 && r <= 6; })) {\n    cout << "ok" << endl;\n}\ncout << rolls.size() << endl;',
      'Random random = new Random();\nint[] rolls = new int[1000];\nfor (int i = 0; i < rolls.length; i++) {\n    rolls[i] = random.nextInt(6) + 1;\n}\nif (Arrays.stream(rolls).allMatch(r -> r >= 1 && r <= 6)) {\n    System.out.println("ok");\n}\nSystem.out.println(rolls.length);',
      'const rolls = [];\nfor (let i = 0; i < 1000; i++) {\n    rolls.push(Math.floor(Math.random() * 6) + 1);\n}\nif (rolls.every((r) => r >= 1 && r <= 6)) {\n    console.log("ok");\n}\nconsole.log(rolls.length);',
      text={"c": "Simulate rolling a dice 1000 times with rand() % 6 + 1. Print `ok` if every roll was between 1 and 6, and print how many rolls there were.",
            "cpp": "Simulate rolling a dice 1000 times with mt19937 and uniform_int_distribution. Print `ok` if every roll was between 1 and 6, and print how many rolls there were.",
            "java": "Simulate rolling a dice 1000 times with Random's nextInt(6) + 1. Print `ok` if every roll was between 1 and 6, and print how many rolls there were.",
            "javascript": "Simulate rolling a dice 1000 times with Math.floor(Math.random() * 6) + 1. Print `ok` if every roll was between 1 and 6, and print how many rolls there were."},
      hints={"c": ["rand() % 6 is 0 to 5, so add 1.", "The output must not depend on the random values."], "cpp": ["uniform_int_distribution<int> dice(1, 6) includes both 1 and 6.", "The output must not depend on the random values."],
             "java": ["nextInt(6) is 0 to 5, so add 1.", "The output must not depend on the random values."], "javascript": ["Math.random() * 6 is from 0 up to (not including) 6.", "The output must not depend on the random values."]},
      mistake="Printing the rolls themselves; they change every run, so they cannot be checked.",
      notes={"c": "srand(time(NULL)) seeds rand with the time, so each run rolls differently.", "cpp": "random_device seeds the generator, so each run rolls differently.", "java": "Random is in java.util.", "javascript": "Math.random() gives a number from 0 up to (not including) 1."}),
    # 12 sums
    W('int n;\nscanf("%d", &n);\nint all = 0, even = 0, squares = 0;\nfor (int i = 1; i <= n; i++) {\n    all += i;\n    if (i % 2 == 0) {\n        even += i;\n    }\n    squares += i * i;\n}\nprintf("%d\\n%d\\n%d\\n", all, even, squares);',
      'int n;\ncin >> n;\nvector<int> v(n);\niota(v.begin(), v.end(), 1);\nint even = 0, squares = 0;\nfor (int x : v) {\n    if (x % 2 == 0) {\n        even += x;\n    }\n    squares += x * x;\n}\ncout << accumulate(v.begin(), v.end(), 0) << endl;\ncout << even << endl;\ncout << squares << endl;',
      SC + 'int n = sc.nextInt();\nSystem.out.println(IntStream.rangeClosed(1, n).sum());\nSystem.out.println(IntStream.rangeClosed(1, n).filter(i -> i % 2 == 0).sum());\nSystem.out.println(IntStream.rangeClosed(1, n).map(i -> i * i).sum());',
      JS_LINES + '\nconst n = Number(lines[0]);\nconst v = Array.from({ length: n }, (_, i) => i + 1);\nconsole.log(v.reduce((a, b) => a + b, 0));\nconsole.log(v.filter((x) => x % 2 === 0).reduce((a, b) => a + b, 0));\nconsole.log(v.reduce((a, b) => a + b * b, 0));',
      title={"c": "Three sums in one loop", "cpp": "Sum with iota and accumulate", "java": "Sum with IntStream", "javascript": "Sum with reduce"},
      text={"c": "Read n. Print the sum of 1 to n, the sum of the even numbers up to n, and the sum of squares up to n, each on its own line, using one loop.",
            "cpp": "Read n. Print the sum of 1 to n, the sum of the even numbers up to n, and the sum of squares up to n, each on its own line. Fill a vector with 1 to n using iota and add it up with accumulate.",
            "java": "Read n. Print the sum of 1 to n, the sum of the even numbers up to n, and the sum of squares up to n, each on its own line, using IntStream.rangeClosed.",
            "javascript": "Read n. Print the sum of 1 to n, the sum of the even numbers up to n, and the sum of squares up to n, each on its own line, using an array of 1 to n and reduce."},
      hints={"c": ["One loop from 1 to n can add to three totals.", "i % 2 == 0 picks the even numbers."], "cpp": ["iota fills the vector with 1, 2, 3, ...", "accumulate adds up the vector."],
             "java": ["IntStream.rangeClosed(1, n) includes n.", "filter keeps the even numbers; map squares them."], "javascript": ["Array.from({ length: n }, (_, i) => i + 1) makes 1 to n.", "reduce adds up; filter keeps the even ones."]},
      mistake={"c": "Looping i < n, which leaves out n.", "cpp": "Filling from 0, which leaves out n.", "java": "Using IntStream.range instead of rangeClosed, which leaves out n.", "javascript": "Making the array with i instead of i + 1, which leaves out n."},
      notes={"c": "C has no sum or range, so one loop adds up all three.", "cpp": "iota and accumulate come from <numeric>.", "java": "IntStream comes from java.util.stream.", "javascript": "Array.from builds an array from a length and a function."}),
    # 13 sort by length
    W(C_WORDS + 'for (int i = 0; i < n; i++) {\n    for (int j = 0; j < n - 1 - i; j++) {\n        if (strlen(words[j]) > strlen(words[j + 1])) {\n            char t[50];\n            strcpy(t, words[j]);\n            strcpy(words[j], words[j + 1]);\n            strcpy(words[j + 1], t);\n        }\n    }\n}\nfor (int i = 0; i < n; i++) {\n    printf(i > 0 ? " %s" : "%s", words[i]);\n}\nprintf("\\n");',
      'vector<string> words;\nstring w;\nwhile (cin >> w) {\n    words.push_back(w);\n}\nstable_sort(words.begin(), words.end(), [](string a, string b) { return a.size() < b.size(); });\nfor (int i = 0; i < (int) words.size(); i++) {\n    cout << (i > 0 ? " " : "") << words[i];\n}\ncout << endl;',
      J_WORDS + 'Arrays.sort(words, Comparator.comparingInt(String::length));\nSystem.out.println(String.join(" ", words));',
      JS_WORDS + 'words.sort((a, b) => a.length - b.length);\nconsole.log(words.join(" "));',
      text={"c": "Read a line of words. Print them sorted by length (shortest first); words of the same length keep their original order.",
            "cpp": "Read a line of words. Print them sorted by length (shortest first) using stable_sort; words of the same length keep their original order.",
            "java": "Read a line of words. Print them sorted by length (shortest first) using Arrays.sort with Comparator.comparingInt; words of the same length keep their original order.",
            "javascript": "Read a line of words. Print them sorted by length (shortest first) using sort; words of the same length keep their original order."},
      hints={"c": ["Swap two neighbours only when the first is longer.", "Never swapping equal lengths keeps their order."], "cpp": ["stable_sort keeps equal items in their order; sort may not.", "Compare a.size() < b.size()."],
             "java": ["Comparator.comparingInt(String::length) compares by length.", "Sorting objects in Java keeps equal items in their order."], "javascript": ["sort with (a, b) => a.length - b.length compares lengths.", "sort keeps equal items in their order."]},
      mistake={"c": "Swapping when the lengths are equal too, which mixes up the ties.", "cpp": "Using sort, which does not promise to keep the ties in order.", "java": "Sorting with no comparator, which sorts alphabetically.",
               "javascript": "Calling sort() with no compare function, which sorts alphabetically."},
      notes={"c": "Swapping neighbours only when the first is strictly longer keeps ties in order (a stable sort).", "cpp": "stable_sort keeps equal items in their original order.",
             "java": "Arrays.sort on objects is stable: equal items keep their order.", "javascript": "Array sort is stable: equal items keep their order."}),
    # 14 combinations
    W((COMBO_TOP["c"], 'char line[1000];\nfgets(line, 1000, stdin);\nn = 0;\nfor (char *p = strtok(line, " \\n"); p != NULL; p = strtok(NULL, " \\n")) {\n    strcpy(letters[n++], p);\n}\nscanf("%d", &k);\nchoose(0, 0);'),
      (COMBO_TOP["cpp"], 'string line, w;\ngetline(cin, line);\nistringstream in(line);\nwhile (in >> w) {\n    letters.push_back(w);\n}\ncin >> k;\nchoose(0, "");'),
      (COMBO_TOP["java"], SC + 'letters = sc.nextLine().trim().split(" ");\nk = sc.nextInt();\nchoose(0, "");'),
      (COMBO_TOP["javascript"], JS_LINES + '\nconst letters = lines[0].trim().split(" ");\nchoose(letters, Number(lines[1]), 0, "");'),
      text="Read a line of different letters and a number k. Print every way to choose k of them (in the given order) as joined text, one per line.",
      hints=["A recursive function picks one letter, then chooses the rest from the letters after it.", "When k letters are picked, print them."],
      mistake="Starting the next choice at 0 instead of after the letter just picked, which repeats letters and orders.",
      notes={"c": "C has no combinations function, so a recursive function builds them.", "cpp": "C++ has no combinations function, so a recursive function builds them.",
             "java": "Java has no combinations method, so a recursive method builds them.", "javascript": "JavaScript has no combinations function, so a recursive function builds them."}),
    # 15 prime factors
    W('int n;\nscanf("%d", &n);\nint first = 1;\nfor (int d = 2; d * d <= n; d++) {\n    while (n % d == 0) {\n        printf(first ? "%d" : " %d", d);\n        first = 0;\n        n /= d;\n    }\n}\nif (n > 1) {\n    printf(first ? "%d" : " %d", n);\n}\nprintf("\\n");',
      'int n;\ncin >> n;\nvector<int> factors;\nfor (int d = 2; d * d <= n; d++) {\n    while (n % d == 0) {\n        factors.push_back(d);\n        n /= d;\n    }\n}\nif (n > 1) {\n    factors.push_back(n);\n}\nfor (int i = 0; i < (int) factors.size(); i++) {\n    cout << (i > 0 ? " " : "") << factors[i];\n}\ncout << endl;',
      SC + 'int n = sc.nextInt();\nArrayList<String> factors = new ArrayList<>();\nfor (int d = 2; d <= (int) Math.sqrt(n); d++) {\n    while (n % d == 0) {\n        factors.add(String.valueOf(d));\n        n /= d;\n    }\n}\nif (n > 1) {\n    factors.add(String.valueOf(n));\n}\nSystem.out.println(String.join(" ", factors));',
      JS_LINES + '\nlet n = Number(lines[0]);\nconst factors = [];\nfor (let d = 2; d <= Math.floor(Math.sqrt(n)); d++) {\n    while (n % d === 0) {\n        factors.push(d);\n        n /= d;\n    }\n}\nif (n > 1) {\n    factors.push(n);\n}\nconsole.log(factors.join(" "));',
      title={"c": "Prime factors", "cpp": "Prime factors", "java": "Prime factors with Math", "javascript": "Prime factors with Math"},
      text={"c": "Read a whole number n (2 or more) and print its prime factors in increasing order, separated by spaces. Only test divisors d while d * d <= n.",
            "cpp": "Read a whole number n (2 or more) and print its prime factors in increasing order, separated by spaces. Only test divisors d while d * d <= n.",
            "java": "Read a whole number n (2 or more) and print its prime factors in increasing order, separated by spaces. Only test divisors up to (int) Math.sqrt(n).",
            "javascript": "Read a whole number n (2 or more) and print its prime factors in increasing order, separated by spaces. Only test divisors up to Math.floor(Math.sqrt(n))."},
      hints=["Divide out each factor as many times as it goes.", "Whatever is left above 1 at the end is also a prime factor."], mistake="Forgetting the last factor left in n after the loop.",
      notes={"c": "d * d <= n is the same test as d <= the square root of n, with no decimals.", "cpp": "d * d <= n is the same test as d <= the square root of n, with no decimals.",
             "java": "The limit is worked out again each turn, because n gets smaller.", "javascript": "The limit is worked out again each turn, because n gets smaller."}),
]
