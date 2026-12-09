from kit import CPP, JAVA, JS, JS_LINES, LANGS, C, X, bug, predict

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}
WRAP = {"c": C, "cpp": CPP, "java": JAVA, "javascript": JS}
SC = "Scanner sc = new Scanner(System.in);\n"


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def Q(c, cpp, java, js, **kw):
    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: WRAP[lang](b.strip("\n")) for lang, b in zip(LANGS, st)}
    return X(*[WRAP[lang](b.strip("\n")) for lang, b in zip(LANGS, (c, cpp, java, js))], **kw)


# reading a line of whole numbers (the only input) into nums
NUMS = {
    "c": 'int nums[100];\nint n = 0;\nwhile (scanf("%d", &nums[n]) == 1) {\n    n++;\n}\n',
    "cpp": "vector<int> nums;\nint x;\nwhile (cin >> x) {\n    nums.push_back(x);\n}\n",
    "java": SC + 'ArrayList<Integer> nums = new ArrayList<>();\nfor (String p : sc.nextLine().trim().split(" ")) {\n    nums.add(Integer.parseInt(p));\n}\n',
    "javascript": JS_LINES + '\nconst nums = lines[0].trim().split(" ").map(Number);\n',
}
# reading a line of words (the only input) into words
WORDS = {
    "c": 'char *words[100];\nchar store[100][100];\nint n = 0;\nwhile (scanf("%99s", store[n]) == 1) {\n    words[n] = store[n];\n    n++;\n}\n',
    "cpp": "vector<string> words;\nstring w;\nwhile (cin >> w) {\n    words.push_back(w);\n}\n",
    "java": SC + 'String[] words = sc.nextLine().trim().split(" ");\n',
    "javascript": JS_LINES + '\nconst words = lines[0].trim().split(" ");\n',
}
# a line of words, then one word t
WORDS_T = {
    "c": 'char line[1000];\nscanf(" %999[^\\n]", line);\nchar t[100];\nscanf("%99s", t);\nchar *words[100];\nint n = 0;\nfor (char *p = strtok(line, " "); p != NULL; p = strtok(NULL, " ")) {\n    words[n] = p;\n    n++;\n}\n',
    "cpp": 'string line, t;\ngetline(cin, line);\ncin >> t;\nvector<string> words;\nistringstream in(line);\nstring w;\nwhile (in >> w) {\n    words.push_back(w);\n}\n',
    "java": SC + 'ArrayList<String> words = new ArrayList<>(Arrays.asList(sc.nextLine().trim().split(" ")));\nString t = sc.next();\n',
    "javascript": JS_LINES + '\nconst words = lines[0].trim().split(" ");\nconst t = lines[1];\n',
}


def plist(lang, a="nums", n="n", get=None):
    """Prints a list of numbers as [1, 2, 3]."""
    if lang == "c":
        return f'printf("[");\nfor (int i = 0; i < {n}; i++) {{\n    if (i > 0) {{\n        printf(", ");\n    }}\n    printf("%d", {a}[i]);\n}}\nprintf("]\\n");'
    if lang == "cpp":
        return f'cout << "[";\nfor (int i = 0; i < (int) {a}.size(); i++) {{\n    if (i > 0) {{\n        cout << ", ";\n    }}\n    cout << {a}[i];\n}}\ncout << "]" << endl;'
    if lang == "java":
        return f"System.out.println({a});"
    return f'console.log("[" + {a}.join(", ") + "]");'


PRINTS = {
    "c": "C cannot print a whole array, so a loop prints it in the same [1, 2, 3] form.",
    "cpp": "cout cannot print a whole vector, so a loop prints it in the same [1, 2, 3] form.",
    "java": "Printing an ArrayList shows it as [1, 2, 3].",
    "javascript": "console.log of an array shows it with extra spaces, so the program joins it into the same [1, 2, 3] form.",
}
C_LIST = "C has no list that grows: the numbers go into an array of 100 with a count n of how many are used."


def notes(**extra):
    out = {"c": C_LIST + " " + PRINTS["c"], "cpp": PRINTS["cpp"], "java": PRINTS["java"], "javascript": PRINTS["javascript"]}
    for k, v in extra.items():
        out[k] = (out[k] + " " + v).strip()
    return out


LEARN = {
    "c": [
        "An array holds many values of one type in order: int nums[5] = {4, 8, 15};. Its size is fixed when it is made.",
        "Positions start at 0: nums[0] is 4. C does not stop you at the end, so keep a count n of how many items are used.",
        "To add an item, put it at position n and add 1 to n: nums[n] = 16; n++;.",
        "Loop over an array with for (int i = 0; i < n; i++) and use nums[i]. There is no ready-made sum or max: a loop does it.",
        "A list of words is an array of texts: char *words[100] holds one pointer to each word.",
    ],
    "cpp": [
        "A vector holds many values in order and can grow: vector<int> nums = {4, 8, 15};. It is C++'s list.",
        "Positions start at 0: nums[0] is 4 and nums.back() is the last item. nums.size() is how many items there are.",
        "nums.push_back(16) adds at the end, nums[1] = 9 replaces an item, nums.erase(nums.begin() + i) removes position i.",
        "Loop with for (int x : nums). sort(nums.begin(), nums.end()) sorts it; accumulate and max_element add up and find the biggest.",
        "Read a line of numbers with while (cin >> x) nums.push_back(x);.",
    ],
    "java": [
        "An array has a fixed size: int[] nums = {4, 8, 15};. An ArrayList can grow: ArrayList<Integer> list = new ArrayList<>();.",
        "Positions start at 0: nums[0] or list.get(0). nums.length or list.size() is how many items there are.",
        "list.add(16) adds at the end, list.set(1, 9) replaces an item, list.remove(Integer.valueOf(4)) removes a value.",
        "Loop with for (int x : nums). Arrays.sort(nums) and Collections.sort(list) sort; printing a list shows [4, 8, 15].",
        "Two array variables can point to the same array: int[] b = a; then changing b[0] also changes a[0].",
    ],
    "javascript": [
        "An array holds many values in order and can grow: const nums = [4, 8, 15];.",
        "Positions start at 0: nums[0] is 4 and nums[nums.length - 1] is the last item. nums.length is how many items there are.",
        "nums.push(16) adds at the end, nums[1] = 9 replaces an item, nums.splice(i, 1) removes position i.",
        "Loop with for (const x of nums). nums.sort((a, b) => a - b) sorts numbers (sort() on its own sorts them as text).",
        "Turn a line of numbers into an array with line.split(\" \").map(Number). Two variables can point to the same array.",
    ],
}

EXAMPLE = {
    "c": C(r'''int nums[10] = {4, 8, 15};
int n = 3;
nums[n] = 16;
n++;
nums[0] = 3;
int total = 0;
for (int i = 0; i < n; i++) {
    total += nums[i];
    printf("%d\n", nums[i] * 2);
}
printf("%d %d\n", n, total);'''),
    "cpp": CPP(r'''vector<int> nums = {4, 8, 15};
nums.push_back(16);
nums[0] = 3;
int total = 0;
for (int x : nums) {
    total += x;
    cout << x * 2 << endl;
}
cout << nums.size() << " " << total << endl;'''),
    "java": JAVA(r'''ArrayList<Integer> nums = new ArrayList<>(Arrays.asList(4, 8, 15));
nums.add(16);
nums.set(0, 3);
System.out.println(nums);
int total = 0;
for (int x : nums) {
    total += x;
}
System.out.println(nums.size() + " " + total);'''),
    "javascript": JS(r'''const nums = [4, 8, 15];
nums.push(16);
nums[0] = 3;
console.log("[" + nums.join(", ") + "]");
let total = 0;
for (const x of nums) {
    total += x;
}
console.log(nums.length + " " + total);'''),
}

_P1 = {"c": C('int a[] = {10, 20, 30};\nprintf("%d\\n", a[1]);'), "cpp": CPP("vector<int> a = {10, 20, 30};\ncout << a[1] << endl;"),
       "java": JAVA("int[] a = {10, 20, 30};\nSystem.out.println(a[1]);"), "javascript": JS("const a = [10, 20, 30];\nconsole.log(a[1]);")}
_P2 = {"c": C('int a[10] = {1, 2};\nint n = 2;\na[n] = 3;\nn++;\nprintf("%d\\n", n);'), "cpp": CPP("vector<int> a = {1, 2};\na.push_back(3);\ncout << a.size() << endl;"),
       "java": JAVA("ArrayList<Integer> a = new ArrayList<>(Arrays.asList(1, 2));\na.add(3);\nSystem.out.println(a.size());"),
       "javascript": JS("const a = [1, 2];\na.push(3);\nconsole.log(a.length);")}
_P3 = {"c": C('int a[] = {5, 3, 8};\nint b[3];\nfor (int i = 0; i < 3; i++) {\n    b[i] = a[i];\n}\nb[0] = 9;\nprintf("%d %d\\n", a[0], b[0]);'),
       "cpp": CPP('vector<int> a = {5, 3, 8};\nvector<int> b = a;\nb[0] = 9;\ncout << a[0] << " " << b[0] << endl;'),
       "java": JAVA('int[] a = {5, 3, 8};\nint[] b = a;\nb[0] = 9;\nSystem.out.println(a[0] + " " + b[0]);'),
       "javascript": JS('const a = [5, 3, 8];\nconst b = a;\nb[0] = 9;\nconsole.log(a[0] + " " + b[0]);')}
P3 = {"c": (0, "b is a separate array; the loop copied the numbers, so changing b leaves a alone."),
      "cpp": (0, "vector<int> b = a; makes a full copy, so changing b leaves a alone."),
      "java": (1, "int[] b = a; does not copy: a and b are two names for the same array."),
      "javascript": (1, "const b = a; does not copy: a and b are two names for the same array.")}
_B1 = {"c": C('int a[] = {4, 5, 6};\nfor (int i = 1; i < 3; i++) {\n    printf("%d\\n", a[i]);\n}'), "cpp": CPP("vector<int> a = {4, 5, 6};\nfor (int i = 1; i < (int) a.size(); i++) {\n    cout << a[i] << endl;\n}"),
       "java": JAVA("int[] a = {4, 5, 6};\nfor (int i = 1; i < a.length; i++) {\n    System.out.println(a[i]);\n}"), "javascript": JS("const a = [4, 5, 6];\nfor (let i = 1; i < a.length; i++) {\n    console.log(a[i]);\n}")}
_B2 = {"c": C('int a[3] = {1, 2, 3};\na[3] = 4;\nprintf("%d\\n", a[3]);'), "cpp": CPP("vector<int> a = {1, 2, 3};\na = a.push_back(4);\ncout << a.size() << endl;"),
       "java": JAVA("ArrayList<Integer> a = new ArrayList<>(Arrays.asList(1, 2, 3));\na = a.add(4);\nSystem.out.println(a);"),
       "javascript": JS("let a = [1, 2, 3];\na = a.push(4);\nconsole.log(a);")}
B2 = {"c": "a has room for only 3 numbers, at positions 0 to 2; a[3] is outside it. Make the array bigger and keep a count.",
      "cpp": "push_back changes the vector itself and gives nothing back, so there is nothing to store in a.",
      "java": "add changes the list itself and gives back true, which cannot be stored in a.",
      "javascript": "push changes the array itself and gives back the new length, so a becomes the number 4."}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["10", "20", "30", "An error"], 1, "Positions start at 0, so position 1 is the second item."),
        predict("What does this print?", _P2[lang], ["2", "3", "4", "[1, 2, 3]"], 1, "One item was added to the two, so there are 3."),
        predict("What does this print?", _P3[lang], ["5 9", "9 9", "5 5", "9 5"], P3[lang][0], P3[lang][1]),
        bug("This should print every item. What is wrong?", _B1[lang], ["It skips the first item; start i at 0", "The loop goes past the end", "a[i] should be a(i)", "Nothing is wrong"], 0,
            "Position 0 holds the first item."),
        bug("This should add 4 to the end. Which line has the bug?", _B2[lang], lines(lang, 1, 2, 3) + ["No bug"], 1, B2[lang]),
    ]
    for lang in LANGS
}

SORT_C = "for (int i = 0; i < n; i++) {\n    for (int j = 0; j < n - 1 - i; j++) {\n        if (nums[j] > nums[j + 1]) {\n            int t = nums[j];\n            nums[j] = nums[j + 1];\n            nums[j + 1] = t;\n        }\n    }\n}\n"
SORT_NOTE_C = "C has no simple sort for beginners, so the two loops swap neighbours that are in the wrong order until the array is sorted."

PROBLEMS = [
    Q(r'''const char *fruits[] = {"mango", "apple", "guava"};
int n = 3;
printf("[");
for (int i = 0; i < n; i++) {
    if (i > 0) {
        printf(", ");
    }
    printf("%s", fruits[i]);
}
printf("]\n");
printf("%d\n", n);
printf("%s\n", fruits[0]);''', r'''vector<string> fruits = {"mango", "apple", "guava"};
cout << "[";
for (int i = 0; i < (int) fruits.size(); i++) {
    if (i > 0) {
        cout << ", ";
    }
    cout << fruits[i];
}
cout << "]" << endl;
cout << fruits.size() << endl;
cout << fruits[0] << endl;''', r'''ArrayList<String> fruits = new ArrayList<>(Arrays.asList("mango", "apple", "guava"));
System.out.println(fruits);
System.out.println(fruits.size());
System.out.println(fruits.get(0));''', r'''const fruits = ["mango", "apple", "guava"];
console.log("[" + fruits.join(", ") + "]");
console.log(fruits.length);
console.log(fruits[0]);''', own=True,
      text="Type this program. It makes a list of fruits and prints it as `[mango, apple, guava]`, then its length and its first item.",
      hints={"c": ["An array of texts is written const char *fruits[] = {...};.", "A loop prints the items with \", \" between them."], "cpp": ["vector<string> holds a list of strings.", "A loop prints the items with \", \" between them."],
             "java": ["Arrays.asList(...) gives the starting items of the ArrayList.", "Printing the list shows it in square brackets."], "javascript": ["Arrays use square brackets.", "join(\", \") puts a comma and a space between the items."]},
      mistake={"*": "Writing the items without quotes, which looks for variables called mango and so on.", "javascript": "Printing the array as it is, which adds quotes and spaces."},
      notes=notes()),
    Q(r'''int nums[10] = {3, 6, 9};
int n = 3;
nums[n] = 12;
n++;
nums[0] = 1;
''' + plist("c"), "vector<int> nums = {3, 6, 9};\nnums.push_back(12);\nnums[0] = 1;\n" + plist("cpp"),
      "ArrayList<Integer> nums = new ArrayList<>(Arrays.asList(3, 6, 9));\nnums.add(12);\nnums.set(0, 1);\n" + plist("java"),
      "const nums = [3, 6, 9];\nnums.push(12);\nnums[0] = 1;\n" + plist("javascript"),
      hints={"c": ["The array has room for 10 numbers; n says how many are used.", "nums[n] = 12; n++; adds 12 at the end."], "cpp": ["push_back adds to the end.", "nums[0] = 1 replaces the first item."],
             "java": ["add puts a new item at the end.", "set(0, 1) replaces the first item."], "javascript": ["push adds to the end.", "nums[0] = 1 replaces the first item."]},
      mistake={"c": "Forgetting n++, so the new number is not counted.", "*": "Writing nums[3] = 12 instead of adding it, which is past the end."}, notes=notes()),
    Q(NUMS["c"] + 'int total = 0;\nint big = nums[0];\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n    if (nums[i] > big) {\n        big = nums[i];\n    }\n}\nprintf("%d\\n%d\\n", total, big);',
      NUMS["cpp"] + "cout << accumulate(nums.begin(), nums.end(), 0) << endl;\ncout << *max_element(nums.begin(), nums.end()) << endl;",
      NUMS["java"] + "int total = 0;\nfor (int x : nums) {\n    total += x;\n}\nSystem.out.println(total);\nSystem.out.println(Collections.max(nums));",
      NUMS["javascript"] + "let total = 0;\nfor (const x of nums) {\n    total += x;\n}\nconsole.log(total);\nconsole.log(Math.max(...nums));",
      hints={"c": ["The while loop reads numbers into nums until there are no more; n counts them.", "One loop adds them up and keeps the biggest."],
             "cpp": ["while (cin >> x) reads every number of the line.", "accumulate adds them up and *max_element gives the biggest."],
             "java": ["split(\" \") cuts the line into pieces and Integer.parseInt turns each into a number.", "Collections.max gives the biggest item of a list."],
             "javascript": ["split(\" \") cuts the line into pieces and map(Number) turns each into a number.", "Math.max(...nums) gives the biggest; ... passes the items one by one."]},
      mistake={"*": "Starting the biggest at 0, which is wrong when all the numbers are negative.", "javascript": "Leaving out map(Number), so + joins the pieces as text."},
      notes=notes(cpp="accumulate is from <numeric> and max_element from <algorithm>.")),
    Q('const char *colours[] = {"red", "green", "blue"};\nprintf("%s\\n", colours[2]);', 'vector<string> colours = {"red", "green", "blue"};\ncout << colours[colours.size() - 1] << endl;',
      'String[] colours = {"red", "green", "blue"};\nSystem.out.println(colours[colours.length - 1]);', 'const colours = ["red", "green", "blue"];\nconsole.log(colours[colours.length - 1]);',
      start=('const char *colours[] = {"red", "green", "blue"};\nprintf("%s\\n", colours[3]);', 'vector<string> colours = {"red", "green", "blue"};\ncout << colours.at(3) << endl;',
             'String[] colours = {"red", "green", "blue"};\nSystem.out.println(colours[3]);', 'const colours = ["red", "green", "blue"];\nconsole.log(colours[3]);'),
      text={"*": "This program should print the last item of the list. It crashes. Fix it.", "javascript": "This program should print the last item of the list. It prints undefined. Fix it."},
      hints={"*": ["There are 3 items at positions 0, 1 and 2.", "The last position is the length minus 1."]}, mistake="Thinking the last position equals the length.",
      notes={"c": "Reading past the end of a C array is not checked; here it crashes, but it may also just print rubbish.", "cpp": "at(3) checks the position and stops the program when it is outside the vector; [3] would not check.",
             "javascript": "A position past the end gives undefined instead of an error."}),
    Q('int a[10] = {10, 20, 30};\nint n = 3;\na[n] = 40;\nn++;\n' + plist("c", "a"), "vector<int> a = {10, 20, 30};\na.push_back(40);\n" + plist("cpp", "a"),
      "ArrayList<Integer> a = new ArrayList<>(Arrays.asList(10, 20, 30));\na.add(40);\n" + plist("java", "a"), "let a = [10, 20, 30];\na.push(40);\n" + plist("javascript", "a"),
      start=('int a[10] = {10, 20, 30};\nint n = 3;\na[n] = 40;\n' + plist("c", "a"), "vector<int> a = {10, 20, 30};\na.insert(a.begin(), 40);\n" + plist("cpp", "a"),
             "ArrayList<Integer> a = new ArrayList<>(Arrays.asList(10, 20, 30));\na.add(0, 40);\n" + plist("java", "a"), "let a = [10, 20, 30];\na = a.push(40);\nconsole.log(a);"),
      text={"c": "This program should add 40 to the list and print the list. 40 is not printed. Fix it.", "cpp": "This program should add 40 to the end of the list and print the list. 40 ends up at the front. Fix it.",
            "java": "This program should add 40 to the end of the list and print the list. 40 ends up at the front. Fix it.", "javascript": "This program should add 40 to the list and print the list. It prints 4. Fix it."},
      title="Fix the adding",
      hints={"c": ["The count n says how many items are used.", "After putting 40 at position n, add 1 to n."], "cpp": ["insert at a.begin() puts the item at the front.", "push_back adds at the end."],
             "java": ["add(0, x) puts x at position 0.", "add(x) on its own adds at the end."], "javascript": ["push changes the array and gives back its new length.", "Do not store what push gives back; just call it."]},
      mistake={"c": "Adding 1 to n before putting 40 in, which leaves a gap.", "cpp": "Writing a[3] = 40, which is past the end of the vector.", "java": "Writing set(3, 40), which is past the end of the list.",
               "javascript": "Writing a + 40, which turns the array into text."},
      notes=notes()),
    Q('int a[] = {2, 4, 6, 8};\nfor (int i = 0; i < 4; i++) {\n    printf("%d\\n", a[i] * 2);\n}', "vector<int> a = {2, 4, 6, 8};\nfor (int i = 0; i < (int) a.size(); i++) {\n    cout << a[i] * 2 << endl;\n}",
      "int[] a = {2, 4, 6, 8};\nfor (int i = 0; i < a.length; i++) {\n    System.out.println(a[i] * 2);\n}", "const a = [2, 4, 6, 8];\nfor (let i = 0; i < a.length; i++) {\n    console.log(a[i] * 2);\n}",
      start=('int a[] = {2, 4, 6, 8};\nfor (int i = 1; i < 4; i++) {\n    printf("%d\\n", a[i] * 2);\n}', "vector<int> a = {2, 4, 6, 8};\nfor (int i = 1; i < (int) a.size(); i++) {\n    cout << a[i] * 2 << endl;\n}",
             "int[] a = {2, 4, 6, 8};\nfor (int i = 1; i < a.length; i++) {\n    System.out.println(a[i] * 2);\n}", "const a = [2, 4, 6, 8};\n".replace("};", "];") + "for (let i = 1; i < a.length; i++) {\n    console.log(a[i] * 2);\n}"),
      hints=["The loop starts at position 1.", "Positions start at 0."], mistake="Writing i <= the length, which goes one past the end."),
    Q(NUMS["c"] + 'int total = 0;\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n}\nprintf("%.2f\\n", (double) total / n);',
      NUMS["cpp"] + "int total = 0;\nfor (int v : nums) {\n    total += v;\n}\ncout << fixed << setprecision(2) << (double) total / nums.size() << endl;",
      NUMS["java"] + 'int total = 0;\nfor (int v : nums) {\n    total += v;\n}\nSystem.out.println(String.format("%.2f", (double) total / nums.size()));',
      NUMS["javascript"] + "let total = 0;\nfor (const v of nums) {\n    total += v;\n}\nconsole.log((total / nums.length).toFixed(2));",
      start=(NUMS["c"] + 'int total = 0;\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n}\nprintf("%.2f\\n", (double) total / 2);',
             NUMS["cpp"] + "int total = 0;\nfor (int v : nums) {\n    total += v;\n}\ncout << fixed << setprecision(2) << (double) total / 2 << endl;",
             NUMS["java"] + 'int total = 0;\nfor (int v : nums) {\n    total += v;\n}\nSystem.out.println(String.format("%.2f", (double) total / 2));',
             NUMS["javascript"] + "let total = 0;\nfor (const v of nums) {\n    total += v;\n}\nconsole.log((total / 2).toFixed(2));"),
      own=True, text="This program should print the average of the numbers read, with 2 decimal places. It prints the wrong value. Fix it.",
      hints={"c": ["The average divides by how many numbers there are.", "n is that count."], "cpp": ["The average divides by how many numbers there are.", "nums.size() is that count."],
             "java": ["The average divides by how many numbers there are.", "nums.size() is that count."], "javascript": ["The average divides by how many numbers there are.", "nums.length is that count."]},
      mistake={"*": "Dividing two whole numbers, which cuts off the decimal part.", "javascript": "Dividing by the length minus 1."}, notes=notes()),
    Q(NUMS["c"] + SORT_C + plist("c"), NUMS["cpp"] + "sort(nums.begin(), nums.end());\n" + plist("cpp"), NUMS["java"] + "Collections.sort(nums);\n" + plist("java"),
      NUMS["javascript"] + "nums.sort((a, b) => a - b);\n" + plist("javascript"),
      start=(NUMS["c"] + plist("c"), NUMS["cpp"] + plist("cpp"), NUMS["java"] + plist("java"), NUMS["javascript"] + plist("javascript")),
      hints={"c": ["Swap two neighbours when the left one is bigger.", "Going over the array n times sorts it."], "cpp": ["sort(nums.begin(), nums.end()) sorts the vector.", "Sort before printing."],
             "java": ["Collections.sort(nums) sorts the list.", "Sort before printing."], "javascript": ["nums.sort((a, b) => a - b) sorts numbers from small to big.", "Sort before printing."]},
      mistake={"c": "Letting j go up to n - 1, so nums[j + 1] is past the end.", "cpp": "Sorting a copy and printing the original.", "java": "Sorting a copy and printing the original.",
               "javascript": "Writing sort() on its own, which sorts numbers as text: 10 comes before 9."},
      notes=notes(c=SORT_NOTE_C)),
    Q(NUMS["c"] + "int evens[100];\nint k = 0;\nfor (int i = 0; i < n; i++) {\n    if (nums[i] % 2 == 0) {\n        evens[k] = nums[i];\n        k++;\n    }\n}\n" + plist("c", "evens", "k"),
      NUMS["cpp"] + "vector<int> evens;\nfor (int v : nums) {\n    if (v % 2 == 0) {\n        evens.push_back(v);\n    }\n}\n" + plist("cpp", "evens"),
      NUMS["java"] + "ArrayList<Integer> evens = new ArrayList<>();\nfor (int v : nums) {\n    if (v % 2 == 0) {\n        evens.add(v);\n    }\n}\n" + plist("java", "evens"),
      NUMS["javascript"] + "const evens = [];\nfor (const v of nums) {\n    if (v % 2 === 0) {\n        evens.push(v);\n    }\n}\n" + plist("javascript", "evens"),
      start=(NUMS["c"] + "int evens[100];\nint k = 0;\nfor (int i = 0; i < n; i++) {\n    evens[k] = nums[i];\n    k++;\n}\n" + plist("c", "evens", "k"),
             NUMS["cpp"] + "vector<int> evens;\nfor (int v : nums) {\n    evens.push_back(v);\n}\n" + plist("cpp", "evens"),
             NUMS["java"] + "ArrayList<Integer> evens = new ArrayList<>();\nfor (int v : nums) {\n    evens.add(v);\n}\n" + plist("java", "evens"),
             NUMS["javascript"] + "const evens = [];\nfor (const v of nums) {\n    evens.push(v);\n}\n" + plist("javascript", "evens")),
      hints={"*": ["Add an if before adding the number to the new list.", "Even means x % 2 == 0."], "javascript": ["Add an if before push.", "Even means x % 2 === 0."]},
      mistake="Writing x / 2 == 0, which is only true for 0.", notes=notes()),
    Q(WORDS["c"] + 'for (int i = n - 1; i >= 0; i--) {\n    printf("%s\\n", words[i]);\n}', WORDS["cpp"] + "for (int i = (int) words.size() - 1; i >= 0; i--) {\n    cout << words[i] << endl;\n}",
      WORDS["java"] + "for (int i = words.length - 1; i >= 0; i--) {\n    System.out.println(words[i]);\n}", WORDS["javascript"] + "for (let i = words.length - 1; i >= 0; i--) {\n    console.log(words[i]);\n}",
      start=(WORDS["c"] + 'for (int i = 0; i < n; i++) {\n    printf("%s\\n", words[i]);\n}', WORDS["cpp"] + "for (int i = 0; i < (int) words.size(); i++) {\n    cout << words[i] << endl;\n}",
             WORDS["java"] + "for (int i = 0; i < words.length; i++) {\n    System.out.println(words[i]);\n}", WORDS["javascript"] + "for (let i = 0; i < words.length; i++) {\n    console.log(words[i]);\n}"),
      hints=["Start the loop at the last position and count down.", "The last position is the length minus 1; keep going while i >= 0."], mistake="Starting at the length itself, which is one past the end."),
    Q('int total = 0;\nint x;\nwhile (scanf("%d", &x) == 1) {\n    total += x;\n}\nprintf("%d\\n", total);', "int total = 0;\nint x;\nwhile (cin >> x) {\n    total += x;\n}\ncout << total << endl;",
      NUMS["java"] + "int total = 0;\nfor (int v : nums) {\n    total += v;\n}\nSystem.out.println(total);", NUMS["javascript"] + "let total = 0;\nfor (const v of nums) {\n    total += v;\n}\nconsole.log(total);",
      text="Read a line of whole numbers and print their total, adding them with a loop (no ready-made sum).",
      hints=["Start total at 0.", "Add each number in a loop."], mistake={"*": "Starting total at the first number and then adding it again.", "javascript": "Adding the text pieces without Number, which joins them."}),
    Q(WORDS_T["c"] + 'int count = 0;\nfor (int i = 0; i < n; i++) {\n    if (strcmp(words[i], t) == 0) {\n        count++;\n    }\n}\nprintf("%d\\n", count);',
      WORDS_T["cpp"] + "cout << count(words.begin(), words.end(), t) << endl;", WORDS_T["java"] + "System.out.println(Collections.frequency(words, t));",
      WORDS_T["javascript"] + "let count = 0;\nfor (const w of words) {\n    if (w === t) {\n        count++;\n    }\n}\nconsole.log(count);",
      hints={"c": ["strtok cuts the line into words.", "Count the words for which strcmp gives 0."], "cpp": ["count(begin, end, value) counts how often value appears.", "count(words.begin(), words.end(), t)"],
             "java": ["Collections.frequency(list, value) counts how often value appears.", "Collections.frequency(words, t)"], "javascript": ["Loop over the words.", "Add 1 when a word === t."]},
      mistake="Searching the whole line as text, which also counts parts of longer words.",
      notes={"c": "strtok(line, \" \") gives the first word; strtok(NULL, \" \") gives each next one, until NULL."}),
    Q(NUMS["c"] + 'int total = 0;\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n}\ndouble avg = (double) total / n;\nint first = 1;\nfor (int i = 0; i < n; i++) {\n    if (nums[i] > avg) {\n        if (!first) {\n            printf(" ");\n        }\n        printf("%d", nums[i]);\n        first = 0;\n    }\n}\nprintf("\\n");',
      NUMS["cpp"] + 'double avg = (double) accumulate(nums.begin(), nums.end(), 0) / nums.size();\nstring out = "";\nfor (int v : nums) {\n    if (v > avg) {\n        if (out != "") {\n            out += " ";\n        }\n        out += to_string(v);\n    }\n}\ncout << out << endl;',
      NUMS["java"] + 'int total = 0;\nfor (int v : nums) {\n    total += v;\n}\ndouble avg = (double) total / nums.size();\nArrayList<String> above = new ArrayList<>();\nfor (int v : nums) {\n    if (v > avg) {\n        above.add(String.valueOf(v));\n    }\n}\nSystem.out.println(String.join(" ", above));',
      NUMS["javascript"] + 'let total = 0;\nfor (const v of nums) {\n    total += v;\n}\nconst avg = total / nums.length;\nconst above = [];\nfor (const v of nums) {\n    if (v > avg) {\n        above.push(v);\n    }\n}\nconsole.log(above.join(" "));',
      hints={"*": ["Work out the average first, as a decimal.", "Then go over the numbers again and print those above it, with spaces between."],
             "java": ["Work out the average first, as a decimal.", "Collect the numbers above it as text, then String.join(\" \", above)."],
             "javascript": ["Work out the average first.", "Collect the numbers above it, then join(\" \")."]},
      mistake="Dividing two whole numbers for the average, which drops the decimal part.", notes={"c": C_LIST}),
    Q(WORDS_T["c"] + 'int at = -1;\nfor (int i = 0; i < n; i++) {\n    if (strcmp(words[i], t) == 0) {\n        at = i;\n        break;\n    }\n}\nif (at == -1) {\n    printf("not found\\n");\n} else {\n    int first = 1;\n    for (int i = 0; i < n; i++) {\n        if (i == at) {\n            continue;\n        }\n        if (!first) {\n            printf(" ");\n        }\n        printf("%s", words[i]);\n        first = 0;\n    }\n    printf("\\n");\n}',
      WORDS_T["cpp"] + 'auto at = find(words.begin(), words.end(), t);\nif (at == words.end()) {\n    cout << "not found" << endl;\n} else {\n    words.erase(at);\n    for (int i = 0; i < (int) words.size(); i++) {\n        if (i > 0) {\n            cout << " ";\n        }\n        cout << words[i];\n    }\n    cout << endl;\n}',
      WORDS_T["java"] + 'if (words.contains(t)) {\n    words.remove(t);\n    System.out.println(String.join(" ", words));\n} else {\n    System.out.println("not found");\n}',
      WORDS_T["javascript"] + 'const at = words.indexOf(t);\nif (at === -1) {\n    console.log("not found");\n} else {\n    words.splice(at, 1);\n    console.log(words.join(" "));\n}',
      hints={"c": ["Find the position of the first match with a loop and break.", "Print every word but that one."], "cpp": ["find gives the place of the first match, or words.end().", "words.erase(at) removes it."],
             "java": ["words.contains(t) checks first.", "words.remove(t) removes the first match."], "javascript": ["indexOf gives the first position, or -1.", "splice(at, 1) removes one item at that position."]},
      mistake={"*": "Removing every match instead of only the first.", "java": "Removing without checking, then printing the list even when nothing was removed."},
      notes={"c": "C cannot remove from an array easily, so this prints every word but the one at that position.", "cpp": "auto lets C++ work out the type of at for you."}),
    Q(NUMS["c"] + 'int at = 0;\nfor (int i = 1; i < n; i++) {\n    if (nums[i] > nums[at]) {\n        at = i;\n    }\n}\nprintf("%d\\n", at);',
      NUMS["cpp"] + "cout << max_element(nums.begin(), nums.end()) - nums.begin() << endl;", NUMS["java"] + "System.out.println(nums.indexOf(Collections.max(nums)));",
      NUMS["javascript"] + "console.log(nums.indexOf(Math.max(...nums)));",
      hints={"c": ["Keep the position of the biggest so far, starting at 0.", "Use > so a tie keeps the first position."], "cpp": ["max_element gives the place of the first biggest item.", "Taking away nums.begin() turns it into a position."],
             "java": ["Collections.max finds the biggest value.", "indexOf finds its first position."], "javascript": ["Math.max(...nums) finds the biggest value.", "indexOf finds its first position."]},
      mistake="Printing the biggest value instead of its position."),
    Q('int n;\nscanf("%d", &n);\nint sq[100];\nfor (int i = 1; i <= n; i++) {\n    sq[i - 1] = i * i;\n}\n' + plist("c", "sq"), "int n;\ncin >> n;\nvector<int> sq;\nfor (int i = 1; i <= n; i++) {\n    sq.push_back(i * i);\n}\n" + plist("cpp", "sq"),
      SC + "int n = sc.nextInt();\nArrayList<Integer> sq = new ArrayList<>();\nfor (int i = 1; i <= n; i++) {\n    sq.add(i * i);\n}\n" + plist("java", "sq"),
      JS_LINES + "\nconst n = Number(lines[0]);\nconst sq = [];\nfor (let i = 1; i <= n; i++) {\n    sq.push(i * i);\n}\n" + plist("javascript", "sq"),
      text={"c": "Read n and print a list of the squares of 1 to n, put into an array with a loop.", "*": "Read n and print a list of the squares of 1 to n, built by adding one at a time."},
      hints={"c": ["The square of i goes at position i - 1.", "The list has n items."], "cpp": ["Start with an empty vector.", "push_back i * i for each i."], "java": ["Start with an empty ArrayList.", "add i * i for each i."],
             "javascript": ["Start with an empty array [].", "push i * i for each i."]},
      mistake="Starting i at 0, which puts a 0 first.", notes=notes()),
    Q(WORDS["c"] + "int len[100];\nfor (int i = 0; i < n; i++) {\n    len[i] = strlen(words[i]);\n}\n" + plist("c", "len"), WORDS["cpp"] + "vector<int> len;\nfor (string x : words) {\n    len.push_back(x.size());\n}\n" + plist("cpp", "len"),
      WORDS["java"] + "ArrayList<Integer> len = new ArrayList<>();\nfor (String x : words) {\n    len.add(x.length());\n}\n" + plist("java", "len"), WORDS["javascript"] + "const len = words.map(x => x.length);\n" + plist("javascript", "len"),
      title="List of lengths", text={"*": "Read a line of words and print a list of their lengths.", "javascript": "Read a line of words and print a list of their lengths, using map."},
      hints={"*": ["Go over the words and keep each length in a new list.", "Print the new list in square brackets."], "javascript": ["words.map(x => x.length) gives a new array with each length.", "Print it in square brackets."]},
      mistake="Printing the number of words instead of the length of each.", notes=notes(javascript="map makes a new array by running the small function x => x.length on each item.")),
    Q('char line[1000];\nint all[200];\nint n = 0;\nfor (int k = 0; k < 2; k++) {\n    fgets(line, sizeof line, stdin);\n    for (char *p = strtok(line, " \\n"); p != NULL; p = strtok(NULL, " \\n")) {\n        all[n] = atoi(p);\n        n++;\n    }\n}\n' + SORT_C.replace("nums", "all") + plist("c", "all"),
      'vector<int> all;\nstring line;\nfor (int k = 0; k < 2; k++) {\n    getline(cin, line);\n    istringstream in(line);\n    int x;\n    while (in >> x) {\n        all.push_back(x);\n    }\n}\nsort(all.begin(), all.end());\n' + plist("cpp", "all"),
      SC + 'ArrayList<Integer> all = new ArrayList<>();\nfor (int k = 0; k < 2; k++) {\n    for (String p : sc.nextLine().trim().split(" ")) {\n        all.add(Integer.parseInt(p));\n    }\n}\nCollections.sort(all);\n' + plist("java", "all"),
      JS_LINES + '\nconst a = lines[0].trim().split(" ").map(Number);\nconst b = lines[1].trim().split(" ").map(Number);\nconst all = a.concat(b);\nall.sort((x, y) => x - y);\n' + plist("javascript", "all"),
      hints={"*": ["Put the numbers of both lines into one list.", "Then sort it."], "javascript": ["a.concat(b) joins two arrays.", "Then sort with (x, y) => x - y."]},
      mistake={"*": "Sorting each line on its own, which does not mix them.", "javascript": "Writing a + b, which joins the two arrays as text."},
      notes=notes(c="fgets reads each line and strtok cuts it into numbers; atoi turns a piece into a number. " + SORT_NOTE_C, cpp="getline reads each line and an istringstream reads the numbers out of it.")),
    Q(WORDS["c"] + 'char *out[100];\nint k = 0;\nfor (int i = 0; i < n; i++) {\n    int seen = 0;\n    for (int j = 0; j < k; j++) {\n        if (strcmp(out[j], words[i]) == 0) {\n            seen = 1;\n        }\n    }\n    if (!seen) {\n        out[k] = words[i];\n        k++;\n    }\n}\nfor (int i = 0; i < k; i++) {\n    printf(i > 0 ? " %s" : "%s", out[i]);\n}\nprintf("\\n");',
      WORDS["cpp"] + 'vector<string> out;\nfor (string x : words) {\n    if (find(out.begin(), out.end(), x) == out.end()) {\n        out.push_back(x);\n    }\n}\nfor (int i = 0; i < (int) out.size(); i++) {\n    if (i > 0) {\n        cout << " ";\n    }\n    cout << out[i];\n}\ncout << endl;',
      WORDS["java"] + 'ArrayList<String> out = new ArrayList<>();\nfor (String x : words) {\n    if (!out.contains(x)) {\n        out.add(x);\n    }\n}\nSystem.out.println(String.join(" ", out));',
      WORDS["javascript"] + 'const out = [];\nfor (const x of words) {\n    if (!out.includes(x)) {\n        out.push(x);\n    }\n}\nconsole.log(out.join(" "));',
      hints=["Build a new list.", "Add a word only if it is not in the new list yet."], mistake="Comparing each word only with the one before it, which misses repeats further apart.",
      notes={"c": "printf(i > 0 ? \" %s\" : \"%s\", ...) puts a space before every word but the first."}),
    Q(NUMS["c"] + "int out[100];\nint total = 0;\nfor (int i = 0; i < n; i++) {\n    total += nums[i];\n    out[i] = total;\n}\n" + plist("c", "out"),
      NUMS["cpp"] + "vector<int> out;\nint total = 0;\nfor (int v : nums) {\n    total += v;\n    out.push_back(total);\n}\n" + plist("cpp", "out"),
      NUMS["java"] + "ArrayList<Integer> out = new ArrayList<>();\nint total = 0;\nfor (int v : nums) {\n    total += v;\n    out.add(total);\n}\n" + plist("java", "out"),
      NUMS["javascript"] + "const out = [];\nlet total = 0;\nfor (const v of nums) {\n    total += v;\n    out.push(total);\n}\n" + plist("javascript", "out"),
      hints=["Keep a running total.", "Add the total to the new list after adding each number."], mistake="Adding the number to the new list instead of the total.", notes=notes()),
    Q('char line[1000];\nscanf(" %999[^\\n]", line);\nint k;\nscanf("%d", &k);\nchar *words[100];\nint n = 0;\nfor (char *p = strtok(line, " "); p != NULL; p = strtok(NULL, " ")) {\n    words[n] = p;\n    n++;\n}\nk = k % n;\nfor (int i = 0; i < n; i++) {\n    printf(i > 0 ? " %s" : "%s", words[(i + k) % n]);\n}\nprintf("\\n");',
      'string line;\ngetline(cin, line);\nint k;\ncin >> k;\nvector<string> words;\nistringstream in(line);\nstring w;\nwhile (in >> w) {\n    words.push_back(w);\n}\nint n = words.size();\nk = k % n;\nfor (int i = 0; i < n; i++) {\n    if (i > 0) {\n        cout << " ";\n    }\n    cout << words[(i + k) % n];\n}\ncout << endl;',
      SC + 'String[] words = sc.nextLine().trim().split(" ");\nint n = words.length;\nint k = sc.nextInt() % n;\nString[] out = new String[n];\nfor (int i = 0; i < n; i++) {\n    out[i] = words[(i + k) % n];\n}\nSystem.out.println(String.join(" ", out));',
      JS_LINES + '\nconst words = lines[0].trim().split(" ");\nconst k = Number(lines[1]) % words.length;\nconst out = words.slice(k).concat(words.slice(0, k));\nconsole.log(out.join(" "));',
      hints={"*": ["After rotating, position i holds the word that was at (i + k) % n.", "Use k % n when k is large."], "javascript": ["The new list is the part after k followed by the part before k: slice and concat.", "Use % words.length when k is large."]},
      mistake="Forgetting % n, which gives the wrong answer when k is larger than the list."),
    Q(NUMS["c"] + "int out[100];\nfor (int i = 0; i < n - 1; i++) {\n    out[i] = nums[i] + nums[i + 1];\n}\n" + plist("c", "out", "n - 1"),
      NUMS["cpp"] + "vector<int> out;\nfor (int i = 0; i < (int) nums.size() - 1; i++) {\n    out.push_back(nums[i] + nums[i + 1]);\n}\n" + plist("cpp", "out"),
      NUMS["java"] + "ArrayList<Integer> out = new ArrayList<>();\nfor (int i = 0; i < nums.size() - 1; i++) {\n    out.add(nums.get(i) + nums.get(i + 1));\n}\n" + plist("java", "out"),
      NUMS["javascript"] + "const out = [];\nfor (let i = 0; i < nums.length - 1; i++) {\n    out.push(nums[i] + nums[i + 1]);\n}\n" + plist("javascript", "out"),
      hints=["Stop one before the end so position i + 1 exists.", "The loop goes while i < the length - 1."], mistake="Letting i reach the last position, which goes past the end with i + 1.", notes=notes()),
    Q(NUMS["c"] + SORT_C + 'for (int i = 1; i < n; i++) {\n    if (nums[i] != nums[0]) {\n        printf("%d\\n", nums[i]);\n        break;\n    }\n}',
      NUMS["cpp"] + "set<int> s(nums.begin(), nums.end());\ncout << *next(s.begin()) << endl;", NUMS["java"] + "TreeSet<Integer> s = new TreeSet<>(nums);\ns.pollFirst();\nSystem.out.println(s.first());",
      NUMS["javascript"] + "const s = [...new Set(nums)].sort((a, b) => a - b);\nconsole.log(s[1]);",
      hints={"c": ["Sort the numbers first.", "The answer is the first number that is not the same as the smallest."], "cpp": ["A set keeps each value once, in order.", "next(s.begin()) is the second value."],
             "java": ["A TreeSet keeps each value once, in order.", "Take the first one away with pollFirst(); the new first is the answer."],
             "javascript": ["new Set(nums) keeps each value once; [...] turns it back into an array.", "Sort it and take position 1."]},
      mistake="Sorting without skipping repeats, which can give the smallest again.", notes={"c": SORT_NOTE_C}),
    Q('char line[1000];\nscanf(" %999[^\\n]", line);\nchar evens[1000] = "";\nchar odds[1000] = "";\nfor (char *p = strtok(line, " "); p != NULL; p = strtok(NULL, " ")) {\n    char *to = atoi(p) % 2 == 0 ? evens : odds;\n    if (to[0] != \'\\0\') {\n        strcat(to, " ");\n    }\n    strcat(to, p);\n}\nprintf("%s\\n%s\\n", evens, odds);',
      'vector<string> evens, odds;\nstring w;\nwhile (cin >> w) {\n    if (stoi(w) % 2 == 0) {\n        evens.push_back(w);\n    } else {\n        odds.push_back(w);\n    }\n}\nfor (int i = 0; i < (int) evens.size(); i++) {\n    cout << (i > 0 ? " " : "") << evens[i];\n}\ncout << endl;\nfor (int i = 0; i < (int) odds.size(); i++) {\n    cout << (i > 0 ? " " : "") << odds[i];\n}\ncout << endl;',
      WORDS["java"] + 'ArrayList<String> evens = new ArrayList<>();\nArrayList<String> odds = new ArrayList<>();\nfor (String x : words) {\n    if (Integer.parseInt(x) % 2 == 0) {\n        evens.add(x);\n    } else {\n        odds.add(x);\n    }\n}\nSystem.out.println(String.join(" ", evens));\nSystem.out.println(String.join(" ", odds));',
      WORDS["javascript"] + 'const evens = [];\nconst odds = [];\nfor (const x of words) {\n    if (Number(x) % 2 === 0) {\n        evens.push(x);\n    } else {\n        odds.push(x);\n    }\n}\nconsole.log(evens.join(" "));\nconsole.log(odds.join(" "));',
      hints={"c": ["Keep two texts and add each number to one of them with strcat.", "Put a space before a number when the text is not empty."], "*": ["Make two lists.", "Keep the pieces as text so you can join them with spaces."]},
      mistake="Printing the lists themselves, which shows brackets.", notes={"c": "strcat(to, p) adds the text p to the end of to; to points at evens or at odds.", "cpp": "stoi turns text into a whole number."}),
    Q(NUMS["c"] + "int best = 1;\nint run = 1;\nfor (int i = 1; i < n; i++) {\n    if (nums[i] > nums[i - 1]) {\n        run++;\n    } else {\n        run = 1;\n    }\n    if (run > best) {\n        best = run;\n    }\n}\nprintf(\"%d\\n\", best);",
      NUMS["cpp"] + "int best = 1;\nint run = 1;\nfor (int i = 1; i < (int) nums.size(); i++) {\n    if (nums[i] > nums[i - 1]) {\n        run++;\n    } else {\n        run = 1;\n    }\n    if (run > best) {\n        best = run;\n    }\n}\ncout << best << endl;",
      NUMS["java"] + "int best = 1;\nint run = 1;\nfor (int i = 1; i < nums.size(); i++) {\n    if (nums.get(i) > nums.get(i - 1)) {\n        run++;\n    } else {\n        run = 1;\n    }\n    if (run > best) {\n        best = run;\n    }\n}\nSystem.out.println(best);",
      NUMS["javascript"] + "let best = 1;\nlet run = 1;\nfor (let i = 1; i < nums.length; i++) {\n    if (nums[i] > nums[i - 1]) {\n        run++;\n    } else {\n        run = 1;\n    }\n    if (run > best) {\n        best = run;\n    }\n}\nconsole.log(best);"),
]
