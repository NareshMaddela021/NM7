from kit import JAVA, JS_LINES, LANGS, X, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"


def mk(lang, v):
    """A main body, (top, body), or for Java (top, body, after) with other classes after Main."""
    if isinstance(v, tuple) and len(v) == 3:
        return JAVA(v[1].strip("\n"), top=v[0].strip("\n"), after=v[2])
    return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)


def W(c, cpp, java, js, **kw):
    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


POINT_C = "struct Point {\n    int x;\n    int y;\n};"
POINT_J = "class Point {\n    final int x;\n    final int y;\n\n    Point(int x, int y) {\n        this.x = x;\n        this.y = y;\n    }\n}\n"
STUDENT_C = "struct Student {\n    char name[50];\n    int marks;\n};"
STUDENT_J = "class Student {\n    final String name;\n    final int marks;\n\n    Student(String name, int marks) {\n        this.name = name;\n        this.marks = marks;\n    }\n}\n"

N = {
    "c": "C has no way to group values like this except a struct: a small type with named fields, such as p.x and p.y.",
    "cpp": "C++ groups two values in a pair (p.first, p.second); tie(x, y) = p unpacks one into two variables.",
    "java": "Java has no tuples; this uses a small class whose fields are final, so they cannot change after it is made.",
    "javascript": "JavaScript has no tuples; a short array like [3, 4] does the job, and const [x, y] = point unpacks it.",
}

LEARN = {
    "c": [
        "C has no built-in way to keep a few values together except a struct: struct Point { int x; int y; }; describes one.",
        "Make one with struct Point p = {3, 4}; and read its fields with p.x and p.y.",
        "Structs are good for fixed groups such as a point, a date, or a name and marks pair.",
        "An array of structs is a simple table: struct Student s[2] = {{\"Asha\", 90}, {\"Ravi\", 75}};.",
        "To swap two values, use a third variable: t = a; a = b; b = t;. A const struct cannot be changed after it is made.",
    ],
    "cpp": [
        "A pair keeps two values together: pair<int, int> point = {3, 4};. Read them with point.first and point.second.",
        "tie(x, y) = point; puts the two values into x and y at once, and swap(a, b) swaps two variables.",
        "Pairs are good for fixed groups such as a point, or a name and marks.",
        "A vector of pairs is a simple table: vector<pair<string, int>> students = {{\"Asha\", 90}, {\"Ravi\", 75}};.",
        "Sort it by one field with sort(v.begin(), v.end(), [](auto a, auto b) { return a.second < b.second; });.",
    ],
    "java": [
        "Java has no built-in type for a small fixed group of values. A small class with final fields groups a few values that never change: class Point { final int x; final int y; ... }.",
        "Make one with new Point(3, 4) and read its fields with p.x and p.y. A final field cannot be given a new value.",
        "Small classes like this are good for fixed groups such as a point, a date, or a name and marks pair.",
        "A list of them is a simple table: ArrayList<Student> students = new ArrayList<>();.",
        "Sort it by one field with students.sort((a, b) -> a.marks - b.marks);.",
    ],
    "javascript": [
        "JavaScript has no built-in type for a small fixed group of values. A short array keeps a few values together: const point = [3, 4];. Read them with point[0].",
        "Destructuring puts the items into names at once: const [x, y] = point;. [a, b] = [b, a] swaps two variables.",
        "Short arrays are good for fixed groups such as a point, a date, or a name and marks pair.",
        "An array of them is a simple table: const students = [[\"Asha\", 90], [\"Ravi\", 75]];.",
        "Sort it by one field with students.sort((a, b) => a[1] - b[1]);.",
    ],
}

EXAMPLE = {
    "c": whole("c", POINT_C + "\n\n" + STUDENT_C, r'''struct Point p = {3, 4};
printf("%d\n", p.x + p.y);
struct Student students[2] = {{"Asha", 90}, {"Ravi", 75}};
for (int i = 0; i < 2; i++) {
    printf("%s %d\n", students[i].name, students[i].marks);
}'''),
    "cpp": whole("cpp", "", r'''pair<int, int> point = {3, 4};
int x, y;
tie(x, y) = point;
cout << x + y << endl;
vector<pair<string, int>> students = {{"Asha", 90}, {"Ravi", 75}};
for (auto s : students) {
    cout << s.first << " " << s.second << endl;
}'''),
    "java": JAVA(r'''Point p = new Point(3, 4);
System.out.println(p.x + p.y);''', after=POINT_J),
    "javascript": whole("javascript", "", r'''const point = [3, 4];
const [x, y] = point;
console.log(x + y);
const students = [["Asha", 90], ["Ravi", 75]];
for (const [name, marks] of students) {
    console.log(name + " " + marks);
}'''),
}

_P1 = {"c": whole("c", "struct Trio {\n    int a;\n    int b;\n    int c;\n};", 'struct Trio t = {5, 6, 7};\nprintf("%d\\n", t.b);'),
       "cpp": whole("cpp", "", "pair<int, int> t = {5, 6};\ncout << t.second << endl;"),
       "java": JAVA("Point t = new Point(5, 6);\nSystem.out.println(t.y);", after=POINT_J),
       "javascript": whole("javascript", "", "const t = [5, 6, 7];\nconsole.log(t[1]);")}
_P1_OPTS = {"c": ["5", "6", "7", "An error"], "cpp": ["5", "6", "7", "An error"], "java": ["5", "6", "7", "An error"], "javascript": ["5", "6", "7", "An error"]}
_P2 = {"c": whole("c", "", 'int a = 1, b = 2;\nint t = a;\na = b;\nb = t;\nprintf("%d %d\\n", a, b);'),
       "cpp": whole("cpp", "", 'int a = 1, b = 2;\nswap(a, b);\ncout << a << " " << b << endl;'),
       "java": whole("java", "", 'int a = 1, b = 2;\nint t = a;\na = b;\nb = t;\nSystem.out.println(a + " " + b);'),
       "javascript": whole("javascript", "", 'let a = 1, b = 2;\n[a, b] = [b, a];\nconsole.log(a + " " + b);')}
_P3 = {"c": whole("c", "struct Pair {\n    char name;\n    int n;\n};", "struct Pair p[2] = {{'x', 3}, {'y', 1}};\nint best = 0;\nfor (int i = 1; i < 2; i++) {\n    if (p[i].n < p[best].n) {\n        best = i;\n    }\n}\nprintf(\"%c\\n\", p[best].name);"),
       "cpp": whole("cpp", "", 'vector<pair<string, int>> v = {{"x", 3}, {"y", 1}};\nsort(v.begin(), v.end(), [](auto a, auto b) { return a.second < b.second; });\ncout << v[0].first << endl;'),
       "java": JAVA('ArrayList<Student> v = new ArrayList<>();\nv.add(new Student("x", 3));\nv.add(new Student("y", 1));\nv.sort((a, b) -> a.marks - b.marks);\nSystem.out.println(v.get(0).name);', after=STUDENT_J),
       "javascript": whole("javascript", "", 'const v = [["x", 3], ["y", 1]];\nv.sort((a, b) => a[1] - b[1]);\nconsole.log(v[0][0]);')}
_B1 = {"c": whole("c", POINT_C, 'const struct Point p = {1, 2};\np.x = 9;\nprintf("%d\\n", p.x);'),
       "cpp": whole("cpp", "", 'const pair<int, int> p = {1, 2};\np.first = 9;\ncout << p.first << endl;'),
       "java": JAVA("Point p = new Point(1, 2);\np.x = 9;\nSystem.out.println(p.x);", after=POINT_J),
       "javascript": whole("javascript", "", 'const p = [1, 2];\np = [9, 2];\nconsole.log(p[0]);')}
_B1_BAD = {"c": "p.x = 9", "cpp": "p.first = 9", "java": "p.x = 9", "javascript": "p = [9, 2]"}
_B1_WHY = {"c": "p is const, so its fields cannot be changed.", "cpp": "p is const, so its values cannot be changed.",
           "java": "x is a final field, so it cannot be given a new value.", "javascript": "p is const, so it cannot point to a new array."}
_B2 = {"c": whole("c", "", 'int x, y;\nscanf("%d %d", &x, &y);\nprintf("%d\\n", x + y);'),
       "cpp": whole("cpp", "", "int x, y;\ncin >> x >> y;\ncout << x + y << endl;"),
       "java": whole("java", "", SC + "int x = sc.nextInt();\nint y = sc.nextInt();\nSystem.out.println(x + y);"),
       "javascript": whole("javascript", "", 'const point = [3, 4, 5];\nconst [x, y] = point;\nconsole.log(x + y);')}
_B2_Q = {"c": "The input is 3 4 5 and this should add all three. What is wrong?", "cpp": "The input is 3 4 5 and this should add all three. What is wrong?",
         "java": "The input is 3 4 5 and this should add all three. What is wrong?", "javascript": "This should add all three values. What is wrong?"}
_B2_OPTS = {lang: ["There are 3 values but only 2 are read", "The values cannot be added", "x and y need brackets", "Nothing is wrong"] for lang in LANGS}
_B2_OPTS["javascript"] = ["There are 3 values but only 2 names, so the 5 is left out", "Arrays cannot be destructured", "point needs round brackets", "Nothing is wrong"]

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], _P1_OPTS[lang], 1, "The second value is 6."),
        predict("What does this print?", _P2[lang], ["1 2", "2 1", "2 2", "1 1"], 1, "The two values were swapped."),
        predict("What does this print?", _P3[lang], ["x", "y", "1", "3"], 1, "y has the smaller number, 1, so it comes first."),
        bug("Which line causes an error?", _B1[lang], [line_of(_B1[lang], {"c": "struct Point p", "cpp": "pair<int, int> p", "java": "new Point(1, 2)", "javascript": "const p"}[lang]),
                                                       line_of(_B1[lang], _B1_BAD[lang]), "The last line", "No line"], 1, _B1_WHY[lang]),
        bug(_B2_Q[lang], _B2[lang], _B2_OPTS[lang], 0, "Each value needs its own variable; the third one is never used."),
    ]
    for lang in LANGS
}

READ_STUDENTS = {
    "c": 'int n;\nscanf("%d", &n);\nstruct Student s[100];\nfor (int i = 0; i < n; i++) {\n    scanf("%49s %d", s[i].name, &s[i].marks);\n}\n',
    "cpp": "int n;\ncin >> n;\nvector<pair<string, int>> s;\nfor (int i = 0; i < n; i++) {\n    string name;\n    int m;\n    cin >> name >> m;\n    s.push_back({name, m});\n}\n",
    "java": SC + "int n = sc.nextInt();\nArrayList<Student> s = new ArrayList<>();\nfor (int i = 0; i < n; i++) {\n    String name = sc.next();\n    s.add(new Student(name, sc.nextInt()));\n}\n",
    "javascript": JS_LINES + '\nconst n = Number(lines[0]);\nconst s = [];\nfor (let i = 1; i <= n; i++) {\n    const [name, m] = lines[i].split(" ");\n    s.push([name, Number(m)]);\n}\n',
}
PRINT_STUDENTS = {
    "c": 'for (int i = 0; i < n; i++) {\n    printf("%s %d\\n", s[i].name, s[i].marks);\n}',
    "cpp": 'for (auto p : s) {\n    cout << p.first << " " << p.second << endl;\n}',
    "java": 'for (Student p : s) {\n    System.out.println(p.name + " " + p.marks);\n}',
    "javascript": 'for (const [name, m] of s) {\n    console.log(name + " " + m);\n}',
}
SORT_C = "void sortStudents(struct Student s[], int n) {\n    for (int i = 0; i < n; i++) {\n        for (int j = 0; j < n - 1 - i; j++) {\n            if (before(s[j + 1], s[j])) {\n                struct Student t = s[j];\n                s[j] = s[j + 1];\n                s[j + 1] = t;\n            }\n        }\n    }\n}"
SORT_NOTE_C = " Two loops swap neighbours that are in the wrong order (a whole struct can be copied with =)."


def students(lang, sort_c=None, sort_cpp=None, sort_java=None, sort_js=None):
    if lang == "c":
        top = STUDENT_C + ("\n\n" + sort_c + "\n\n" + SORT_C if sort_c else "")
        return (top, READ_STUDENTS["c"] + ("sortStudents(s, n);\n" if sort_c else "") + PRINT_STUDENTS["c"])
    if lang == "cpp":
        return ("", READ_STUDENTS["cpp"] + (sort_cpp + "\n" if sort_cpp else "") + PRINT_STUDENTS["cpp"])
    if lang == "java":
        return ("", READ_STUDENTS["java"] + (sort_java + "\n" if sort_java else "") + PRINT_STUDENTS["java"], STUDENT_J)
    return READ_STUDENTS["javascript"] + (sort_js + "\n" if sort_js else "") + PRINT_STUDENTS["javascript"]


BY_MARKS = dict(sort_c="int before(struct Student a, struct Student b) {\n    return a.marks > b.marks;\n}",
                sort_cpp="stable_sort(s.begin(), s.end(), [](auto a, auto b) { return a.second > b.second; });",
                sort_java="s.sort((a, b) -> b.marks - a.marks);", sort_js="s.sort((a, b) => b[1] - a[1]);")
BY_TWO = dict(sort_c="int before(struct Student a, struct Student b) {\n    if (a.marks != b.marks) {\n        return a.marks > b.marks;\n    }\n    return strcmp(a.name, b.name) < 0;\n}",
              sort_cpp="sort(s.begin(), s.end(), [](auto a, auto b) {\n    if (a.second != b.second) {\n        return a.second > b.second;\n    }\n    return a.first < b.first;\n});",
              sort_java="s.sort((a, b) -> a.marks != b.marks ? b.marks - a.marks : a.name.compareTo(b.name));",
              sort_js="s.sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));")

PT_TEXT = {"c": "Type this program. It stores a point in a struct and reads its fields.", "cpp": "Type this program. It stores a point in a pair and unpacks it.",
           "java": "Type this program. It stores a point in a small class and reads its fields.", "javascript": "Type this program. It stores a point in a short array and unpacks it."}

PROBLEMS = [
    # 1 a point
    W((POINT_C, r'''struct Point point = {3, 4};
int x = point.x;
int y = point.y;
printf("(%d, %d)\n", point.x, point.y);
printf("%d %d\n", x, y);
printf("%.1f\n", sqrt(x * x + y * y));'''), r'''pair<int, int> point = {3, 4};
int x, y;
tie(x, y) = point;
cout << "(" << point.first << ", " << point.second << ")" << endl;
cout << x << " " << y << endl;
cout << fixed << setprecision(1) << sqrt(x * x + y * y) << endl;''', ("", r'''Point point = new Point(3, 4);
int x = point.x;
int y = point.y;
System.out.println("(" + point.x + ", " + point.y + ")");
System.out.println(x + " " + y);
System.out.println(Math.sqrt(x * x + y * y));''', POINT_J), r'''const point = [3, 4];
const [x, y] = point;
console.log("(" + point[0] + ", " + point[1] + ")");
console.log(x + " " + y);
console.log(Math.sqrt(x * x + y * y).toFixed(1));''', text=PT_TEXT,
      hints={"c": ["struct Point describes the two fields; struct Point point = {3, 4}; makes one.", "%.1f prints the distance with one decimal."], "cpp": ["A pair holds two values: first and second.", "tie(x, y) = point puts 3 in x and 4 in y."],
             "java": ["new Point(3, 4) makes the point; point.x reads a field.", "Math.sqrt of a whole number gives a double like 5.0."], "javascript": ["const [x, y] = point puts 3 in x and 4 in y.", "toFixed(1) prints 5 as 5.0."]},
      mistake={"c": "Forgetting the semicolon after the closing brace of the struct.", "cpp": "Writing point[0]; a pair uses first and second.",
               "java": "Writing point.x = 5 later; the fields are final.", "javascript": "Writing const x, y = point, which does not unpack."},
      notes=N),
    # 2 swap values
    W(r'''char a[100], b[100], t[100];
scanf("%99s %99s", a, b);
strcpy(t, a);
strcpy(a, b);
strcpy(b, t);
printf("%s %s\n", a, b);''', r'''string a, b;
cin >> a >> b;
swap(a, b);
cout << a << " " << b << endl;''', SC + r'''String a = sc.next();
String b = sc.next();
String t = a;
a = b;
b = t;
System.out.println(a + " " + b);''', JS_LINES + r'''
let a = lines[0];
let b = lines[1];
[a, b] = [b, a];
console.log(a + " " + b);''',
      text={"c": "Type this program. It reads two words and swaps them using a third variable.", "cpp": "Type this program. It reads two words and swaps them with swap.",
            "java": "Type this program. It reads two words and swaps them using a third variable.", "javascript": "Type this program. It reads two words and swaps them by destructuring."},
      hints={"c": ["t keeps a copy of a before a is replaced.", "Texts are copied with strcpy."], "cpp": ["swap(a, b) exchanges the two values.", "Print them after the swap."],
             "java": ["t keeps a before a is replaced.", "Then b gets the old a from t."], "javascript": ["The right side [b, a] is made first.", "Then its items go into a and b."]},
      mistake={"*": "Writing a = b then b = a, which loses the first value.", "javascript": "Declaring a and b with const, which cannot be swapped."},
      notes={"c": "C has no unpacking, so a third variable holds one value during the swap.", "cpp": "swap exchanges two variables.", "java": "Java has no unpacking, so a third variable holds one value during the swap.",
             "javascript": "[a, b] = [b, a] makes a short array and unpacks it, which swaps the two."}),
    # 3 fix the change
    W(("struct Date {\n    int day;\n    int month;\n    int year;\n};", r'''const struct Date date = {8, 12, 2026};
const struct Date newDate = {date.day, date.month, 2027};
printf("(%d, %d, %d)\n", newDate.day, newDate.month, newDate.year);'''), r'''const tuple<int, int, int> date = make_tuple(8, 12, 2026);
const tuple<int, int, int> newDate = make_tuple(get<0>(date), get<1>(date), 2027);
cout << "(" << get<0>(newDate) << ", " << get<1>(newDate) << ", " << get<2>(newDate) << ")" << endl;''',
      ("", r'''Date date = new Date(8, 12, 2026);
Date newDate = new Date(date.day, date.month, 2027);
System.out.println("(" + newDate.day + ", " + newDate.month + ", " + newDate.year + ")");''', "class Date {\n    final int day;\n    final int month;\n    final int year;\n\n    Date(int day, int month, int year) {\n        this.day = day;\n        this.month = month;\n        this.year = year;\n    }\n}\n"),
      r'''const date = Object.freeze([8, 12, 2026]);
const newDate = Object.freeze([date[0], date[1], 2027]);
console.log("(" + newDate.join(", ") + ")");''',
      start=(("struct Date {\n    int day;\n    int month;\n    int year;\n};", r'''const struct Date date = {8, 12, 2026};
date.year = 2027;
printf("(%d, %d, %d)\n", date.day, date.month, date.year);'''), r'''const tuple<int, int, int> date = make_tuple(8, 12, 2026);
get<2>(date) = 2027;
cout << "(" << get<0>(date) << ", " << get<1>(date) << ", " << get<2>(date) << ")" << endl;''',
             ("", r'''Date date = new Date(8, 12, 2026);
date.year = 2027;
System.out.println("(" + date.day + ", " + date.month + ", " + date.year + ")");''', "class Date {\n    final int day;\n    final int month;\n    final int year;\n\n    Date(int day, int month, int year) {\n        this.day = day;\n        this.month = month;\n        this.year = year;\n    }\n}\n"),
             r'''const date = Object.freeze([8, 12, 2026]);
date[2] = 2027;
console.log("(" + date.join(", ") + ")");'''),
      text={"c": "This program should replace the year in the date with 2027 and print the new date. The date is const, so it does not compile. Fix it by making a new date.",
            "cpp": "This program should replace the year in the date with 2027 and print the new date. The date is const, so it does not compile. Fix it by making a new date.",
            "java": "This program should replace the year in the date with 2027 and print the new date. The year is final, so it does not compile. Fix it by making a new Date.",
            "javascript": "This program should replace the year in the date with 2027 and print the new date. The array is frozen, so the change is ignored. Fix it by making a new array."},
      hints={"c": ["A const struct cannot be changed.", "Make a new struct from the old day and month and the new year."], "cpp": ["A const value cannot be changed.", "Make a new one with make_tuple from get<0>(date), get<1>(date) and the new year."],
             "java": ["A final field cannot be given a new value.", "Make a new Date from the old day and month and the new year."], "javascript": ["Object.freeze stops the array from changing.", "Make a new frozen array from the old parts."]},
      mistake={"*": "Removing const so the old value can change, which skips the point of the exercise.", "java": "Removing final so the field can change, which skips the point of the exercise.",
               "javascript": "Removing Object.freeze so the array can change, which skips the point of the exercise."},
      notes={"c": "A const struct is the C way to keep a group of values from changing.", "cpp": "C++ has std::tuple for a group of values of any size; get<2>(date) reads the third one, and const stops it from changing.",
             "java": "Java has no tuples; a class with final fields keeps the date from changing.", "javascript": "JavaScript has no tuples; Object.freeze makes an array that cannot change."}),
    # 4 fix the unpacking
    W('int a, b, c;\nscanf("%d %d %d", &a, &b, &c);\nprintf("%d\\n", a + b + c);', "int a, b, c;\ncin >> a >> b >> c;\ncout << a + b + c << endl;",
      SC + "int a = sc.nextInt();\nint b = sc.nextInt();\nint c = sc.nextInt();\nSystem.out.println(a + b + c);",
      JS_LINES + '\nconst [a, b, c] = lines[0].split(" ").map(Number);\nconsole.log(a + b + c);',
      start=('int a, b;\nscanf("%d %d", &a, &b);\nprintf("%d\\n", a + b);', "int a, b;\ncin >> a >> b;\ncout << a + b << endl;",
             SC + "int a = sc.nextInt();\nint b = sc.nextInt();\nSystem.out.println(a + b);", JS_LINES + '\nconst [a, b] = lines[0].split(" ").map(Number);\nconsole.log(a + b);'),
      text="This program should read three numbers on one line and print their total. It adds only the first two. Fix it.",
      hints={"*": ["The line has three values.", "Read a third one into its own variable."], "javascript": ["The line has three values.", "Destructure into three names."]},
      mistake={"*": "Adding the third number twice instead of reading it.", "javascript": "Thinking JavaScript complains about the extra value; it just leaves it out."},
      notes={"javascript": "Destructuring with too few names quietly drops the extra values."}),
    # 5 fix the one-item list
    W('int t[] = {5};\nprintf("%d\\n", (int) (sizeof(t) / sizeof(t[0])));', "vector<int> t = {5};\ncout << t.size() << endl;",
      "ArrayList<Integer> t = new ArrayList<>();\nt.add(5);\nSystem.out.println(t.size());", "const t = [5];\nconsole.log(t.length);",
      start=('int t[5];\nprintf("%d\\n", (int) (sizeof(t) / sizeof(t[0])));', "vector<int> t(5);\ncout << t.size() << endl;",
             "ArrayList<Integer> t = new ArrayList<>(5);\nSystem.out.println(t.size());", "const t = new Array(5);\nconsole.log(t.length);"),
      title="Fix the one-item list",
      text={"c": "This program should make an array with one item, 5, and print how many items it has (1). It prints 5. Fix it.",
            "cpp": "This program should make a vector with one item, 5, and print how many items it has (1). It prints 5. Fix it.",
            "java": "This program should make a list with one item, 5, and print how many items it has (1). It prints 0. Fix it.",
            "javascript": "This program should make an array with one item, 5, and print how many items it has (1). It prints 5. Fix it."},
      hints={"c": ["int t[5] makes room for five numbers.", "int t[] = {5}; makes an array holding just 5."], "cpp": ["vector<int> t(5) makes five zeros.", "vector<int> t = {5}; holds just the number 5."],
             "java": ["new ArrayList<>(5) only reserves room; the list is still empty.", "Add the 5 with t.add(5)."], "javascript": ["new Array(5) makes an empty array of length 5.", "[5] is an array holding just 5."]},
      mistake={"c": "Writing int t = 5, which is a number, not an array.", "cpp": "Writing vector<int> t(1), which holds one 0, not 5.",
               "java": "Writing new ArrayList<>(1), which is still empty.", "javascript": "Writing new Array(1), which has length 1 but no 5 in it."},
      notes={"c": "C has no tuples; the nearest one-item group is an array of one.", "cpp": "A number in round brackets after vector<int> is a size; in braces it is an item.",
             "java": "Java has no tuples; this uses a list. A number given to new ArrayList<>() is the room it starts with, not an item.",
             "javascript": "JavaScript has no tuples; this uses an array. new Array(5) with one number makes that many empty places."}),
    # 6 sort by marks
    W(*[students(lang, **BY_MARKS) for lang in LANGS], start=tuple(students(lang) for lang in LANGS),
      text={"c": "This program reads students into an array of structs and prints them in the order they were read. Change it to print them from the highest marks to the lowest.",
            "cpp": "This program reads students into a vector of pairs and prints them in the order they were read. Change it to print them from the highest marks to the lowest.",
            "java": "This program reads students into a list of Student objects and prints them in the order they were read. Change it to print them from the highest marks to the lowest.",
            "javascript": "This program reads students into an array of [name, marks] pairs and prints them in the order they were read. Change it to print them from the highest marks to the lowest."},
      hints={"c": ["Write a function before(a, b) that says if a should come first.", "Two loops swap neighbours in the wrong order."], "cpp": ["sort can take a function that compares two pairs.", "Compare the second values with > for highest first."],
             "java": ["s.sort takes a compare function.", "b.marks - a.marks puts the highest first."], "javascript": ["sort takes a compare function.", "b[1] - a[1] puts the highest first."]},
      mistake={"c": "Comparing the names instead of the marks.", "cpp": "Sorting with no compare function, which sorts by name.",
               "java": "Writing a.marks - b.marks, which puts the lowest first.", "javascript": "Calling sort() with no compare function, which sorts the pairs as text."},
      notes={"c": "C has no tuples; each student is a struct." + SORT_NOTE_C, "cpp": "Each student is a pair of name and marks; stable_sort keeps equal marks in the order they were read.",
             "java": N["java"], "javascript": N["javascript"]}),
    # 7 return two values
    W(("struct Result {\n    int q;\n    int r;\n};\n\nstruct Result divide(int a, int b) {\n    struct Result res = {a / b, a % b};\n    return res;\n}",
       'int a, b;\nscanf("%d %d", &a, &b);\nstruct Result res = divide(a, b);\nprintf("q=%d r=%d\\n", res.q, res.r);'),
      ("pair<int, int> divide(int a, int b) {\n    return {a / b, a % b};\n}", 'int a, b;\ncin >> a >> b;\nint q, r;\ntie(q, r) = divide(a, b);\ncout << "q=" << q << " r=" << r << endl;'),
      ("static int[] divide(int a, int b) {\n    return new int[] {a / b, a % b};\n}", SC + 'int[] res = divide(sc.nextInt(), sc.nextInt());\nSystem.out.println("q=" + res[0] + " r=" + res[1]);'),
      ("function divide(a, b) {\n    return [Math.trunc(a / b), a % b];\n}", JS_LINES + '\nconst [q, r] = divide(Number(lines[0]), Number(lines[1]));\nconsole.log("q=" + q + " r=" + r);'),
      start=(("void divide(int a, int b) {\n    printf(\"%d %d\\n\", a / b, a % b);\n}", 'int a, b;\nscanf("%d %d", &a, &b);\ndivide(a, b);'),
             ("void divide(int a, int b) {\n    cout << a / b << \" \" << a % b << endl;\n}", "int a, b;\ncin >> a >> b;\ndivide(a, b);"),
             ("static void divide(int a, int b) {\n    System.out.println(a / b + \" \" + a % b);\n}", SC + "divide(sc.nextInt(), sc.nextInt());"),
             ("function divide(a, b) {\n    console.log(Math.trunc(a / b) + \" \" + a % b);\n}", JS_LINES + "\ndivide(Number(lines[0]), Number(lines[1]));")),
      title={"c": "Return a struct", "cpp": "Return a pair", "java": "Return two values", "javascript": "Return two values"},
      text={"c": "This function prints the quotient and remainder. Change it to return them in a struct, then print them as `q=<q> r=<r>`.",
            "cpp": "This function prints the quotient and remainder. Change it to return them as a pair, then unpack and print them as `q=<q> r=<r>`.",
            "java": "This method prints the quotient and remainder. Change it to return them in an int array, then print them as `q=<q> r=<r>`.",
            "javascript": "This function prints the quotient and remainder. Change it to return them in an array, then unpack and print them as `q=<q> r=<r>`."},
      hints={"c": ["struct Result has the fields q and r.", "The caller reads res.q and res.r."], "cpp": ["return {a / b, a % b}; returns a pair.", "tie(q, r) = divide(a, b) unpacks it."],
             "java": ["return new int[] {a / b, a % b};", "res[0] is the quotient and res[1] the remainder."], "javascript": ["return [q, r] gives back both.", "const [q, r] = divide(...) unpacks them."]},
      mistake={"*": "Keeping the print inside the function, which prints the old line too.", "javascript": "Using a / b, which gives a decimal; Math.trunc keeps the whole part."},
      notes={"c": "C has no tuples; a function can return a struct that holds both values.", "cpp": "A pair returns two values at once.",
             "java": "Java has no tuples; an int array of two returns both values (a small class would work too).", "javascript": "JavaScript has no tuples; an array of two returns both values."}),
    # 8 distance between points
    W((POINT_C, 'struct Point p, q;\nscanf("%d %d", &p.x, &p.y);\nscanf("%d %d", &q.x, &q.y);\ndouble d = sqrt((p.x - q.x) * (p.x - q.x) + (p.y - q.y) * (p.y - q.y));\nprintf("%.2f\\n", d);'),
      'pair<int, int> p, q;\ncin >> p.first >> p.second >> q.first >> q.second;\ndouble d = sqrt(pow(p.first - q.first, 2) + pow(p.second - q.second, 2));\ncout << fixed << setprecision(2) << d << endl;',
      ("", SC + 'Point p = new Point(sc.nextInt(), sc.nextInt());\nPoint q = new Point(sc.nextInt(), sc.nextInt());\ndouble d = Math.sqrt(Math.pow(p.x - q.x, 2) + Math.pow(p.y - q.y, 2));\nSystem.out.println(String.format("%.2f", d));', POINT_J),
      JS_LINES + '\nconst p = lines[0].split(" ").map(Number);\nconst q = lines[1].split(" ").map(Number);\nconst d = Math.sqrt((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2);\nconsole.log(d.toFixed(2));',
      own=True, text={"c": "Read two points, each as `x y` on its own line. Store each in a struct and print the distance between them with 2 decimals.",
                      "cpp": "Read two points, each as `x y` on its own line. Store each in a pair and print the distance between them with 2 decimals.",
                      "java": "Read two points, each as `x y` on its own line. Store each in a Point and print the distance between them with 2 decimals.",
                      "javascript": "Read two points, each as `x y` on its own line. Store each in an array and print the distance between them with 2 decimals."},
      hints={"*": ["The distance is the square root of dx * dx + dy * dy.", "Print with 2 decimals."]},
      mistake={"*": "Forgetting the brackets around each difference before squaring.", "c": "Squaring with ^, which in C is not a power."},
      notes={"c": N["c"], "cpp": N["cpp"], "java": N["java"] + " The Point class is the one from the start of this topic.", "javascript": N["javascript"]}),
    # 9 oldest person
    W((STUDENT_C, 'int n;\nscanf("%d", &n);\nstruct Student people[100];\nfor (int i = 0; i < n; i++) {\n    scanf("%49s %d", people[i].name, &people[i].marks);\n}\nint best = 0;\nfor (int i = 1; i < n; i++) {\n    if (people[i].marks > people[best].marks) {\n        best = i;\n    }\n}\nprintf("%s\\n", people[best].name);'),
      'int n;\ncin >> n;\nvector<pair<string, int>> people;\nfor (int i = 0; i < n; i++) {\n    string name;\n    int age;\n    cin >> name >> age;\n    people.push_back({name, age});\n}\npair<string, int> best = people[0];\nfor (auto p : people) {\n    if (p.second > best.second) {\n        best = p;\n    }\n}\ncout << best.first << endl;',
      ("", SC + 'int n = sc.nextInt();\nArrayList<Student> people = new ArrayList<>();\nfor (int i = 0; i < n; i++) {\n    String name = sc.next();\n    people.add(new Student(name, sc.nextInt()));\n}\nStudent best = people.get(0);\nfor (Student p : people) {\n    if (p.marks > best.marks) {\n        best = p;\n    }\n}\nSystem.out.println(best.name);', STUDENT_J),
      JS_LINES + '\nconst n = Number(lines[0]);\nconst people = [];\nfor (let i = 1; i <= n; i++) {\n    const [name, age] = lines[i].split(" ");\n    people.push([name, Number(age)]);\n}\nlet best = people[0];\nfor (const p of people) {\n    if (p[1] > best[1]) {\n        best = p;\n    }\n}\nconsole.log(best[0]);',
      text={"c": "Read n, then n lines of `<name> <age>`. Store them in an array of structs and print the name of the oldest person (the first one if there is a tie).",
            "cpp": "Read n, then n lines of `<name> <age>`. Store them in a vector of pairs and print the name of the oldest person (the first one if there is a tie).",
            "java": "Read n, then n lines of `<name> <age>`. Store them in a list of small objects and print the name of the oldest person (the first one if there is a tie).",
            "javascript": "Read n, then n lines of `<name> <age>`. Store them in an array of [name, age] pairs and print the name of the oldest person (the first one if there is a tie)."},
      hints={"*": ["Keep the best person so far.", "Compare the ages, and use > so the first one wins a tie."]},
      mistake={"*": "Comparing the names, not the ages.", "cpp": "Comparing whole pairs with >, which compares the names first."},
      notes={"c": N["c"] + " The struct's number field is called marks here, and it holds the age.", "cpp": N["cpp"], "java": N["java"] + " The class's number field is called marks here, and it holds the age.",
             "javascript": N["javascript"]}),
    # 10 count pairs
    W('char w[100];\nwhile (scanf("%99s", w) == 1) {\n    printf("(%s, %d)\\n", w, (int) strlen(w));\n}',
      'string w;\nwhile (cin >> w) {\n    pair<string, int> p = {w, (int) w.size()};\n    cout << "(" << p.first << ", " << p.second << ")" << endl;\n}',
      SC + 'for (String w : sc.nextLine().trim().split(" ")) {\n    System.out.println("(" + w + ", " + w.length() + ")");\n}',
      JS_LINES + '\nconst pairs = lines[0].trim().split(" ").map((w) => [w, w.length]);\nfor (const [w, n] of pairs) {\n    console.log("(" + w + ", " + n + ")");\n}',
      own=True, text="Read a line of words. For each word make a pair of the word and its length, and print each pair on its own line as `(hi, 2)`.",
      hints={"c": ["Read the words one at a time.", "strlen gives the length."], "cpp": ["pair<string, int> holds the word and its length.", "Print the round brackets and the comma yourself."],
             "java": ["Split the line into words.", "length() gives the length."], "javascript": ["map turns each word into [w, w.length].", "Print the round brackets and the comma yourself."]},
      mistake="Leaving out the space after the comma.", notes={"c": "C has no tuples, so each pair is printed straight away.", "cpp": N["cpp"], "java": "Java has no tuples, so each pair is printed straight away.", "javascript": N["javascript"]}),
    # 11 sort by two keys
    W(*[students(lang, **BY_TWO) for lang in LANGS],
      hints={"c": ["before(a, b) is true when a has more marks, or the same marks and a name earlier in the alphabet.", "strcmp(a.name, b.name) < 0 means a comes first."],
             "cpp": ["The compare function looks at the marks first.", "Only when the marks are equal does it compare the names."],
             "java": ["Compare the marks first, high to low.", "When they are equal, compareTo orders the names."], "javascript": ["b[1] - a[1] sorts high to low; it is 0 when equal.", "|| then compares the names."]},
      mistake="Sorting by marks only, which leaves equal marks in the order they were read.",
      notes={"c": "C has no tuples; each student is a struct." + SORT_NOTE_C, "cpp": "Each student is a pair of name and marks.", "java": N["java"], "javascript": N["javascript"]}),
    # 12 closest point
    W((POINT_C, 'int n;\nscanf("%d", &n);\nstruct Point best;\nfor (int i = 0; i < n; i++) {\n    struct Point p;\n    scanf("%d %d", &p.x, &p.y);\n    if (i == 0 || p.x * p.x + p.y * p.y < best.x * best.x + best.y * best.y) {\n        best = p;\n    }\n}\nprintf("(%d, %d)\\n", best.x, best.y);'),
      'int n;\ncin >> n;\npair<int, int> best;\nfor (int i = 0; i < n; i++) {\n    pair<int, int> p;\n    cin >> p.first >> p.second;\n    if (i == 0 || p.first * p.first + p.second * p.second < best.first * best.first + best.second * best.second) {\n        best = p;\n    }\n}\ncout << "(" << best.first << ", " << best.second << ")" << endl;',
      ("", SC + 'int n = sc.nextInt();\nPoint best = null;\nfor (int i = 0; i < n; i++) {\n    Point p = new Point(sc.nextInt(), sc.nextInt());\n    if (best == null || p.x * p.x + p.y * p.y < best.x * best.x + best.y * best.y) {\n        best = p;\n    }\n}\nSystem.out.println("(" + best.x + ", " + best.y + ")");', POINT_J),
      JS_LINES + '\nconst n = Number(lines[0]);\nlet best = null;\nfor (let i = 1; i <= n; i++) {\n    const p = lines[i].split(" ").map(Number);\n    if (best === null || p[0] ** 2 + p[1] ** 2 < best[0] ** 2 + best[1] ** 2) {\n        best = p;\n    }\n}\nconsole.log("(" + best[0] + ", " + best[1] + ")");',
      text="Read n, then n points as `x y`. Print the point closest to (0, 0) as `(x, y)`. If two are equally close, print the first.",
      hints={"*": ["Compare squared distances; no square root needed.", "Use < so the first point wins ties."]},
      mistake="Comparing x + y, which is not the distance.", notes=N),
]
