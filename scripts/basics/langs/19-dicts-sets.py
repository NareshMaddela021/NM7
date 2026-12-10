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


# C has no map: keys and values go in two arrays, and find() looks a key up
FIND = r'''int find(char keys[][50], int n, const char *key) {
    for (int i = 0; i < n; i++) {
        if (strcmp(keys[i], key) == 0) {
            return i;
        }
    }
    return -1;
}'''
C_WORDS = 'char words[100][50];\nint n = 0;\nwhile (scanf("%49s", words[n]) == 1) {\n    n++;\n}\n'
J_WORDS = SC + 'String[] words = sc.nextLine().trim().split(" ");\n'
JS_WORDS = JS_LINES + '\nconst words = lines[0].trim().split(" ");\n'

C_MAP = "C has no dictionary: the keys and the values go in two arrays at the same positions, and a loop finds a key."
C_SET = "C has no set: an array of counts (one per letter) or a loop over the values seen so far does the same job."
CPP_ORDER = "A C++ map keeps its keys sorted, not in the order they were added, so a vector remembers that order."
CPP_SORTED = "A C++ map keeps its keys sorted, so this prints them in alphabetical order."
J_ORDER = "A Java HashMap has no order; LinkedHashMap keeps the order the keys were added."
JS_MAP = "A JavaScript Map keeps the order the keys were added; get gives undefined for a missing key."

LEARN = {
    "c": [
        "C has no dictionary (a type that maps keys to values). The usual way is two arrays: names[i] goes with ages[i].",
        "To look up a key, loop over the keys and compare with strcmp; remember the position, or -1 if it is not there.",
        "To add a key, copy it into position n of the keys array, put its value at position n of the values array, and add 1 to n.",
        "For small keys like letters, one array of counts is enough: counts[ch - 'a'] is the count of the letter ch.",
        "C has no set either: check whether a value is already in the array before adding it, so every value appears once.",
    ],
    "cpp": [
        "A map maps keys to values: map<string, int> ages = {{\"Asha\", 20}, {\"Ravi\", 25}};.",
        "ages[\"Meera\"] = 22 adds or changes a key. Reading ages[key] for a missing key quietly adds it with 0; ages.at(key) throws instead.",
        "ages.count(key) is 1 if the key is there and 0 if not. A map keeps its keys sorted.",
        "Loop with for (auto p : ages) and use p.first (the key) and p.second (the value).",
        "A set<int> holds each value once, in sorted order: insert adds, count checks, erase removes, size counts.",
    ],
    "java": [
        "A HashMap maps keys to values: HashMap<String, Integer> ages = new HashMap<>(); then ages.put(\"Asha\", 20);.",
        "ages.get(key) gives the value, or null if the key is missing. ages.getOrDefault(key, 0) gives 0 instead.",
        "ages.containsKey(key) checks a key. A HashMap has no order; LinkedHashMap keeps the order of adding and TreeMap sorts the keys.",
        "Loop with for (String k : ages.keySet()) and use ages.get(k).",
        "A HashSet holds each value once: add, contains, remove, size. TreeSet keeps them sorted.",
    ],
    "javascript": [
        "A Map maps keys to values: const ages = new Map([[\"Asha\", 20], [\"Ravi\", 25]]);.",
        "ages.get(key) gives the value, or undefined if the key is missing. ages.set(\"Meera\", 22) adds or changes a key.",
        "ages.has(key) checks a key and ages.size counts them. A Map keeps the order the keys were added.",
        "Loop with for (const [name, age] of ages).",
        "A Set holds each value once: new Set([3, 1, 3]) has size 2. add, has and delete work like a Map's.",
    ],
}

EXAMPLE = {
    "c": whole("c", FIND, r'''char names[10][50] = {"Asha", "Ravi"};
int ages[10] = {20, 25};
int n = 2;
strcpy(names[n], "Meera");
ages[n] = 22;
n++;
printf("%d\n", ages[find(names, n, "Ravi")]);
printf("%d\n", find(names, n, "Kiran"));
for (int i = 0; i < n; i++) {
    printf("%s %d\n", names[i], ages[i]);
}'''),
    "cpp": whole("cpp", "", r'''map<string, int> ages = {{"Asha", 20}, {"Ravi", 25}};
ages["Meera"] = 22;
cout << ages["Ravi"] << endl;
cout << ages.count("Kiran") << endl;
for (auto p : ages) {
    cout << p.first << " " << p.second << endl;
}
set<int> s = {3, 1, 3, 2};
cout << s.size() << endl;'''),
    "java": whole("java", "", r'''LinkedHashMap<String, Integer> ages = new LinkedHashMap<>();
ages.put("Asha", 20);
ages.put("Ravi", 25);
ages.put("Meera", 22);
System.out.println(ages.get("Ravi"));
System.out.println(ages.getOrDefault("Kiran", 0));
for (String name : ages.keySet()) {
    System.out.println(name + " " + ages.get(name));
}
HashSet<Integer> s = new HashSet<>(Arrays.asList(3, 1, 3, 2));
System.out.println(s.size());'''),
    "javascript": whole("javascript", "", r'''const ages = new Map([["Asha", 20], ["Ravi", 25]]);
ages.set("Meera", 22);
console.log(ages.get("Ravi"));
console.log(ages.has("Kiran"));
for (const [name, age] of ages) {
    console.log(name + " " + age);
}
console.log(new Set([3, 1, 3, 2]).size);'''),
}

_P1 = {"c": whole("c", "", 'char keys[10][50] = {"a", "b"};\nint vals[10] = {1, 2};\nvals[0] = 5;\nprintf("%d\\n", vals[0] + vals[1]);'),
       "cpp": whole("cpp", "", 'map<string, int> d = {{"a", 1}, {"b", 2}};\nd["a"] = 5;\ncout << d["a"] + d["b"] << endl;'),
       "java": whole("java", "", 'HashMap<String, Integer> d = new HashMap<>();\nd.put("a", 1);\nd.put("b", 2);\nd.put("a", 5);\nSystem.out.println(d.get("a") + d.get("b"));'),
       "javascript": whole("javascript", "", 'const d = new Map([["a", 1], ["b", 2]]);\nd.set("a", 5);\nconsole.log(d.get("a") + d.get("b"));')}
_P2 = {"c": whole("c", "", 'int counts[26] = {0};\ncounts[\'b\' - \'a\']++;\nprintf("%d\\n", counts[\'y\' - \'a\']);'),
       "cpp": whole("cpp", "", 'map<string, int> d = {{"x", 1}};\ncout << d.count("y") << endl;'),
       "java": whole("java", "", 'HashMap<String, Integer> d = new HashMap<>();\nd.put("x", 1);\nSystem.out.println(d.getOrDefault("y", 0));'),
       "javascript": whole("javascript", "", 'const d = new Map([["x", 1]]);\nconsole.log(d.has("y") ? d.get("y") : 0);')}
_P3 = {"c": whole("c", "", 'int vals[] = {1, 2, 2, 3, 3, 3};\nint unique = 0;\nfor (int i = 0; i < 6; i++) {\n    if (i == 0 || vals[i] != vals[i - 1]) {\n        unique++;\n    }\n}\nprintf("%d\\n", unique);'),
       "cpp": whole("cpp", "", "set<int> s = {1, 2, 2, 3, 3, 3};\ncout << s.size() << endl;"),
       "java": whole("java", "", "HashSet<Integer> s = new HashSet<>(Arrays.asList(1, 2, 2, 3, 3, 3));\nSystem.out.println(s.size());"),
       "javascript": whole("javascript", "", "const s = new Set([1, 2, 2, 3, 3, 3]);\nconsole.log(s.size);")}
_B1 = {"c": whole("c", FIND, 'char keys[10][50] = {"a"};\nint vals[10] = {1};\nprintf("%d\\n", vals[find(keys, 1, "a")]);\nprintf("%d\\n", vals[find(keys, 1, "b")]);'),
       "cpp": whole("cpp", "", 'map<string, int> d = {{"a", 1}};\ncout << d.at("a") << endl;\ncout << d.at("b") << endl;'),
       "java": whole("java", "", 'HashMap<String, Integer> d = new HashMap<>();\nd.put("a", 1);\nint x = d.get("a");\nint y = d.get("b");\nSystem.out.println(x + y);'),
       "javascript": whole("javascript", "", 'const d = new Map([["a", 1]]);\nconsole.log(d.get("a").toFixed(1));\nconsole.log(d.get("b").toFixed(1));')}
B1_Q = {"c": "Which line reads outside the array?", "cpp": "Which line causes an error?", "java": "Which line causes an error?", "javascript": "Which line causes an error?"}
B1_MARK = {"c": '"a")]', "cpp": 'at("a")', "java": 'get("a")', "javascript": 'get("a")'}
B1_BAD = {"c": '"b")]', "cpp": 'at("b")', "java": 'get("b")', "javascript": 'get("b")'}
B1_WHY = {"c": "find gives -1 for the missing key \"b\", and vals[-1] is outside the array.",
          "cpp": "at throws out_of_range for the missing key \"b\".",
          "java": "get gives null for the missing key \"b\", and null cannot be stored in an int: a NullPointerException.",
          "javascript": "get gives undefined for the missing key \"b\", and undefined has no toFixed: a TypeError."}
_B2 = {"c": whole("c", "", 'int counts[26];\nchar word[] = "aba";\nfor (int i = 0; i < 3; i++) {\n    counts[word[i] - \'a\']++;\n}\nprintf("%d\\n", counts[0]);'),
       "cpp": whole("cpp", "", 'map<string, int> counts;\nvector<string> words = {"a", "b", "a"};\nfor (string w : words) {\n    counts.at(w) += 1;\n}\ncout << counts["a"] << endl;'),
       "java": whole("java", "", 'HashMap<String, Integer> counts = new HashMap<>();\nfor (String w : new String[] {"a", "b", "a"}) {\n    counts.put(w, counts.get(w) + 1);\n}\nSystem.out.println(counts);'),
       "javascript": whole("javascript", "", 'const counts = new Map();\nfor (const w of ["a", "b", "a"]) {\n    counts.set(w, counts.get(w) + 1);\n}\nconsole.log(counts);')}
B2_OPTS = {"c": ["counts is not set to 0 first; write int counts[26] = {0};", "word[i] - 'a' is not a number", "The loop should start at 1", "Nothing is wrong"],
           "cpp": ["at throws for a word that is not a key yet; counts[w] += 1 starts it at 0", "A map cannot hold numbers", "for cannot loop over a vector", "Nothing is wrong"],
           "java": ["get gives null for a new word; use counts.getOrDefault(w, 0) + 1", "A HashMap cannot hold numbers", "for cannot loop over an array", "Nothing is wrong"],
           "javascript": ["get gives undefined for a new word, and undefined + 1 is NaN; use (counts.get(w) || 0) + 1", "A Map cannot hold numbers", "for cannot loop over an array", "Nothing is wrong"]}
B2_WHY = {"c": "A local array is not set to 0 by itself, so the counts start from leftover values.", "cpp": "The first time a word appears it is not a key yet, and at throws.",
          "java": "The first time a word appears it is not a key yet.", "javascript": "The first time a word appears it is not a key yet."}
P3_WHY = {"c": "The values are sorted, so a value is new when it differs from the one before: 1, 2 and 3.", "cpp": "A set keeps each value once: 1, 2 and 3.",
          "java": "A set keeps each value once: 1, 2 and 3.", "javascript": "A set keeps each value once: 1, 2 and 3."}
P2_OPTS = {"c": ["0", "1", "26", "An error"], "cpp": ["0", "1", "y", "An error"], "java": ["0", "1", "null", "An error"], "javascript": ["0", "1", "undefined", "An error"]}
P2_WHY = {"c": "counts[] starts all at 0 and only b was counted, so y is 0.", "cpp": "count gives 0 when the key is missing.",
          "java": "getOrDefault gives the default 0 when the key is missing.", "javascript": "has is false, so the program prints 0."}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["3", "7", "6", "An error"], 1, "The value for a became 5, and 5 + 2 is 7."),
        predict("What does this print?", _P2[lang], P2_OPTS[lang], 0, P2_WHY[lang]),
        predict("What does this print?", _P3[lang], ["6", "3", "1", "An error"], 1, P3_WHY[lang]),
        bug(B1_Q[lang], _B1[lang], [line_of(_B1[lang], B1_MARK[lang]), line_of(_B1[lang], B1_BAD[lang]),
                                    line_of(_B1[lang], {"c": "int vals", "cpp": "map<", "java": "HashMap<", "javascript": "new Map"}[lang]), "No line"], 1, B1_WHY[lang]),
        bug("This should count each word (or letter). What is wrong?", _B2[lang], B2_OPTS[lang], 0, B2_WHY[lang]),
    ]
    for lang in LANGS
}

N_ALL = {"c": C_MAP, "cpp": "", "java": J_ORDER, "javascript": JS_MAP}

PROBLEMS = [
    # 1 phone book
    W(r'''char names[10][50] = {"Asha", "Ravi"};
char phones[10][50] = {"98765", "91234"};
int n = 2;
strcpy(names[n], "Meera");
strcpy(phones[n], "99887");
n++;
for (int i = 0; i < n; i++) {
    if (strcmp(names[i], "Ravi") == 0) {
        printf("%s\n", phones[i]);
    }
}
printf("%d\n", n);''', r'''map<string, string> phones = {{"Asha", "98765"}, {"Ravi", "91234"}};
phones["Meera"] = "99887";
cout << phones["Ravi"] << endl;
cout << phones.size() << endl;''', r'''HashMap<String, String> phones = new HashMap<>();
phones.put("Asha", "98765");
phones.put("Ravi", "91234");
phones.put("Meera", "99887");
System.out.println(phones.get("Ravi"));
System.out.println(phones.size());''', r'''const phones = new Map([["Asha", "98765"], ["Ravi", "91234"]]);
phones.set("Meera", "99887");
console.log(phones.get("Ravi"));
console.log(phones.size);''',
      hints={"c": ["names[i] goes with phones[i]: the same position links a name to its number.", "strcmp gives 0 when two texts are equal."],
             "cpp": ["A map is written with {key, value} pairs inside braces.", "phones[\"Meera\"] = ... adds a new key."],
             "java": ["put adds a key with its value.", "get reads the value of a key."],
             "javascript": ["new Map takes a list of [key, value] pairs.", "set adds a key; size counts the keys."]},
      mistake={"c": "Comparing texts with ==, which compares where they are stored, not the letters.", "cpp": "Writing the pairs without the inner braces.",
               "java": "Using add instead of put; a HashMap has put.", "javascript": "Reading phones[\"Ravi\"] instead of phones.get(\"Ravi\"), which gives undefined."},
      notes=N_ALL),
    # 2 loop over items
    W(r'''const char *items[] = {"tea", "coffee", "juice"};
int prices[] = {10, 15, 25};
for (int i = 0; i < 3; i++) {
    printf("%s %d\n", items[i], prices[i]);
}''', r'''map<string, int> prices = {{"tea", 10}, {"coffee", 15}, {"juice", 25}};
for (auto p : prices) {
    cout << p.first << " " << p.second << endl;
}''', r'''LinkedHashMap<String, Integer> prices = new LinkedHashMap<>();
prices.put("tea", 10);
prices.put("coffee", 15);
prices.put("juice", 25);
for (String item : prices.keySet()) {
    System.out.println(item + " " + prices.get(item));
}''', r'''const prices = new Map([["tea", 10], ["coffee", 15], ["juice", 25]]);
for (const [item, price] of prices) {
    console.log(item + " " + price);
}''', own={"cpp": True}, text={"cpp": "Type this program. It prints every key and value. A map keeps its keys in alphabetical order."},
      hints={"c": ["One loop goes over both arrays at the same position.", "%s prints the text, %d the number."], "cpp": ["p.first is the key and p.second the value.", "The keys come out sorted."],
             "java": ["keySet() gives the keys in the order they were added.", "get(item) gives the price."], "javascript": ["Looping over a Map gives [key, value] pairs.", "Unpack them into two names."]},
      mistake={"c": "Using two loops, one for items and one for prices, which prints them apart.", "cpp": "Writing p.key and p.value; the names are first and second.",
               "java": "Using HashMap, whose order is not the order of adding.", "javascript": "Looping with for ... in, which does not work on a Map."},
      notes={"c": C_MAP, "cpp": CPP_SORTED, "java": J_ORDER, "javascript": JS_MAP}),
    # 3 unique values
    W(C_WORDS + r'''int unique = 0;
for (int i = 0; i < n; i++) {
    int seen = 0;
    for (int j = 0; j < i; j++) {
        if (strcmp(words[j], words[i]) == 0) {
            seen = 1;
        }
    }
    if (!seen) {
        unique++;
    }
}
printf("%d\n", n);
printf("%d\n", unique);''', r'''set<string> unique;
int n = 0;
string w;
while (cin >> w) {
    n++;
    unique.insert(w);
}
cout << n << endl;
cout << unique.size() << endl;''', J_WORDS + r'''HashSet<String> unique = new HashSet<>(Arrays.asList(words));
System.out.println(words.length);
System.out.println(unique.size());''', JS_WORDS + r'''const unique = new Set(words);
console.log(words.length);
console.log(unique.size);''',
      hints={"c": ["A word is new if no earlier word is the same.", "Count only the new words."], "cpp": ["A set keeps each word once.", "insert adds a word; size counts the different ones."],
             "java": ["A HashSet made from the words drops repeats.", "size() gives how many are left."], "javascript": ["new Set(words) drops repeats.", "size gives how many are left."]},
      mistake={"c": "Checking all the other words, not just the earlier ones, which counts no repeated word at all.", "cpp": "Using a vector, which keeps the repeats.",
               "java": "Printing the set itself; its order can change.", "javascript": "Reading unique.length, which is undefined for a Set."},
      notes={"c": C_SET}),
    # 4 fix the missing key
    W(r'''const char *items[] = {"tea", "coffee"};
int prices[] = {10, 15};
char item[50];
scanf("%49s", item);
int price = 0;
for (int i = 0; i < 2; i++) {
    if (strcmp(items[i], item) == 0) {
        price = prices[i];
    }
}
printf("%d\n", price);''', r'''map<string, int> menu = {{"tea", 10}, {"coffee", 15}};
string item;
cin >> item;
if (menu.count(item)) {
    cout << menu.at(item) << endl;
} else {
    cout << 0 << endl;
}''', SC + r'''HashMap<String, Integer> menu = new HashMap<>();
menu.put("tea", 10);
menu.put("coffee", 15);
String item = sc.next();
int price = menu.getOrDefault(item, 0);
System.out.println(price);''', JS_LINES + r'''
const menu = new Map([["tea", 10], ["coffee", 15]]);
const item = lines[0];
console.log(menu.has(item) ? menu.get(item) : 0);''',
      start=(r'''const char *items[] = {"tea", "coffee"};
int prices[] = {10, 15};
char item[50];
scanf("%49s", item);
int price = -1;
for (int i = 0; i < 2; i++) {
    if (strcmp(items[i], item) == 0) {
        price = prices[i];
    }
}
printf("%d\n", price);''', r'''map<string, int> menu = {{"tea", 10}, {"coffee", 15}};
string item;
cin >> item;
cout << menu.at(item) << endl;''', SC + r'''HashMap<String, Integer> menu = new HashMap<>();
menu.put("tea", 10);
menu.put("coffee", 15);
String item = sc.next();
int price = menu.get(item);
System.out.println(price);''', JS_LINES + r'''
const menu = new Map([["tea", 10], ["coffee", 15]]);
const item = lines[0];
console.log(menu.get(item));'''),
      text={"c": "This program should print the price of the item read, or `0` if it is not on the menu. It prints -1 for unknown items. Fix it.",
            "javascript": "This program should print the price of the item read, or `0` if it is not on the menu. It prints undefined for unknown items. Fix it."},
      hints={"c": ["price keeps its first value when no item matches.", "Start price at 0."], "cpp": ["at throws out_of_range when the key is missing.", "Check with count first."],
             "java": ["get gives null for a missing key, and null cannot go into an int.", "Use getOrDefault(item, 0)."], "javascript": ["get gives undefined for a missing key.", "Check with has first."]},
      mistake={"c": "Printing inside the loop, which prints nothing for an unknown item.", "cpp": "Using menu[item], which works here but quietly adds the unknown item to the map.",
               "java": "Using get and printing it straight away, which prints null.", "javascript": "Writing menu.get(item) || 0 and thinking it fails; it works, but a price of 0 would also become 0."},
      notes=N_ALL),
    # 5 fix the counter
    W((FIND, C_WORDS.replace("words", "list") + r'''char keys[100][50];
int counts[100];
int k = 0;
for (int i = 0; i < n; i++) {
    int at = find(keys, k, list[i]);
    if (at == -1) {
        strcpy(keys[k], list[i]);
        counts[k] = 1;
        k++;
    } else {
        counts[at]++;
    }
}
for (int i = 0; i < k; i++) {
    printf("%s %d\n", keys[i], counts[i]);
}'''), r'''vector<string> order;
map<string, int> counts;
string w;
while (cin >> w) {
    if (counts.count(w) == 0) {
        order.push_back(w);
    }
    counts[w] += 1;
}
for (string x : order) {
    cout << x << " " << counts[x] << endl;
}''', J_WORDS + r'''LinkedHashMap<String, Integer> counts = new LinkedHashMap<>();
for (String w : words) {
    counts.put(w, counts.getOrDefault(w, 0) + 1);
}
for (String w : counts.keySet()) {
    System.out.println(w + " " + counts.get(w));
}''', JS_WORDS + r'''const counts = new Map();
for (const w of words) {
    counts.set(w, (counts.get(w) || 0) + 1);
}
for (const [w, c] of counts) {
    console.log(w + " " + c);
}''',
      start=((FIND, C_WORDS.replace("words", "list") + r'''char keys[100][50];
int counts[100];
int k = 0;
for (int i = 0; i < n; i++) {
    int at = find(keys, k, list[i]);
    if (at == -1) {
        strcpy(keys[k], list[i]);
        counts[k] = 0;
        k++;
    } else {
        counts[at]++;
    }
}
for (int i = 0; i < k; i++) {
    printf("%s %d\n", keys[i], counts[i]);
}'''), r'''vector<string> order;
map<string, int> counts;
string w;
while (cin >> w) {
    if (counts.count(w) == 0) {
        order.push_back(w);
    }
    counts.at(w) += 1;
}
for (string x : order) {
    cout << x << " " << counts[x] << endl;
}''', J_WORDS + r'''LinkedHashMap<String, Integer> counts = new LinkedHashMap<>();
for (String w : words) {
    counts.put(w, counts.get(w) + 1);
}
for (String w : counts.keySet()) {
    System.out.println(w + " " + counts.get(w));
}''', JS_WORDS + r'''const counts = new Map();
for (const w of words) {
    counts.set(w, counts.get(w) + 1);
}
for (const [w, c] of counts) {
    console.log(w + " " + c);
}'''),
      text={"c": "This program should count each word in the line and print the counts in the order the words first appear. Every count comes out one too small. Fix it.",
            "javascript": "This program should count each word in the line and print the counts in the order the words first appear. It prints NaN for every count. Fix it."},
      hints={"c": ["A new word has been seen once already.", "Start its count at 1."], "cpp": ["at throws for a word that is not a key yet.", "counts[w] += 1 starts a new word at 0 and adds 1."],
             "java": ["get gives null for a new word.", "counts.getOrDefault(w, 0) gives 0 for a new word."], "javascript": ["get gives undefined for a new word, and undefined + 1 is NaN.", "(counts.get(w) || 0) gives 0 for a new word."]},
      mistake={"c": "Adding 1 to every count when printing, which hides the bug instead of fixing it.", "cpp": "Removing the vector, which prints the words sorted, not in the order they appeared.",
               "java": "Putting 1 every time, which never counts past 1.", "javascript": "Setting the count to 1 every time, which never counts past 1."},
      notes={"c": C_MAP, "cpp": CPP_ORDER + " at throws for a missing key; [] adds it with 0.", "java": J_ORDER, "javascript": JS_MAP}),
    # 6 fix the key check
    W(r'''const char *names[] = {"Asha", "Ravi"};
char name[50];
scanf("%49s", name);
int found = 0;
for (int i = 0; i < 2; i++) {
    if (strcmp(names[i], name) == 0) {
        found = 1;
    }
}
if (found) {
    printf("Found\n");
} else {
    printf("Missing\n");
}''', r'''map<string, int> ages = {{"Asha", 20}, {"Ravi", 25}};
string name;
cin >> name;
if (ages.count(name)) {
    cout << "Found" << endl;
} else {
    cout << "Missing" << endl;
}''', SC + r'''HashMap<String, Integer> ages = new HashMap<>();
ages.put("Asha", 20);
ages.put("Ravi", 25);
String name = sc.next();
if (ages.containsKey(name)) {
    System.out.println("Found");
} else {
    System.out.println("Missing");
}''', JS_LINES + r'''
const ages = new Map([["Asha", 20], ["Ravi", 25]]);
const name = lines[0];
if (ages.has(name)) {
    console.log("Found");
} else {
    console.log("Missing");
}''',
      start=(r'''const char *names[] = {"Asha", "Ravi"};
char name[50];
scanf("%49s", name);
int found = 0;
for (int i = 0; i < 2; i++) {
    if (strcmp(names[i], name) == 0) {
        found = 1;
    } else {
        found = 0;
    }
}
if (found) {
    printf("Found\n");
} else {
    printf("Missing\n");
}''', r'''map<string, int> ages = {{"Asha", 20}, {"Ravi", 25}};
string name;
cin >> name;
bool found = false;
for (auto p : ages) {
    if (to_string(p.second) == name) {
        found = true;
    }
}
if (found) {
    cout << "Found" << endl;
} else {
    cout << "Missing" << endl;
}''', SC + r'''HashMap<String, Integer> ages = new HashMap<>();
ages.put("Asha", 20);
ages.put("Ravi", 25);
String name = sc.next();
if (ages.containsValue(name)) {
    System.out.println("Found");
} else {
    System.out.println("Missing");
}''', JS_LINES + r'''
const ages = new Map([["Asha", 20], ["Ravi", 25]]);
const name = lines[0];
if ([...ages.values()].includes(name)) {
    console.log("Found");
} else {
    console.log("Missing");
}'''),
      text={"c": "This program should print `Found` if the name is in the list. It only finds the last name. Fix it."},
      hints={"c": ["The else sets found back to 0 for every later name that does not match.", "Only ever set found to 1 inside the loop."],
             "cpp": ["The loop compares the name with the ages.", "count(name) checks the keys."],
             "java": ["containsValue checks the ages, not the names.", "containsKey checks the keys."], "javascript": ["values() holds the ages, not the names.", "has checks the keys."]},
      mistake={"c": "Breaking out of the loop at the first name, match or not.", "cpp": "Thinking a loop over a map visits the keys only; p.second is the value.",
               "java": "Thinking containsValue checks the keys.", "javascript": "Thinking values() holds the keys."},
      notes={"c": "C has no dictionary, so the names are an array and a loop checks each one.", "cpp": "count(key) is 1 when the key is in the map and 0 when it is not."}),
    # 7 fix the set print
    W(r'''char s[200];
scanf("%199s", s);
int seen[26] = {0};
for (int i = 0; s[i] != '\0'; i++) {
    seen[s[i] - 'a'] = 1;
}
for (int k = 0; k < 26; k++) {
    if (seen[k]) {
        printf("%c", 'a' + k);
    }
}
printf("\n");''', r'''string s;
cin >> s;
set<char> letters(s.begin(), s.end());
for (char ch : letters) {
    cout << ch;
}
cout << endl;''', SC + r'''String s = sc.next();
TreeSet<Character> letters = new TreeSet<>();
for (char ch : s.toCharArray()) {
    letters.add(ch);
}
StringBuilder out = new StringBuilder();
for (char ch : letters) {
    out.append(ch);
}
System.out.println(out);''', JS_LINES + r'''
const letters = [...new Set(lines[0])].sort();
console.log(letters.join(""));''',
      start=(r'''char s[200];
scanf("%199s", s);
int seen[26] = {0};
for (int i = 0; s[i] != '\0'; i++) {
    if (!seen[s[i] - 'a']) {
        printf("%c", s[i]);
    }
    seen[s[i] - 'a'] = 1;
}
printf("\n");''', r'''string s;
cin >> s;
unordered_set<char> letters(s.begin(), s.end());
for (char ch : letters) {
    cout << ch;
}
cout << endl;''', SC + r'''String s = sc.next();
LinkedHashSet<Character> letters = new LinkedHashSet<>();
for (char ch : s.toCharArray()) {
    letters.add(ch);
}
StringBuilder out = new StringBuilder();
for (char ch : letters) {
    out.append(ch);
}
System.out.println(out);''', JS_LINES + r'''
const letters = [...new Set(lines[0])];
console.log(letters.join(""));'''),
      text={"c": "This program should print the different letters of a small-letter word in alphabetical order, joined with no spaces. It prints them in the order they first appear. Fix it.",
            "cpp": "This program should print the different letters of a word in alphabetical order, joined with no spaces. An unordered_set has no fixed order. Fix it.",
            "java": "This program should print the different letters of a word in alphabetical order, joined with no spaces. It prints them in the order they first appear. Fix it.",
            "javascript": "This program should print the different letters of a word in alphabetical order, joined with no spaces. It prints them in the order they first appear. Fix it."},
      hints={"c": ["Mark every letter in seen first, then print.", "A second loop over k from 0 to 25 prints the letters in order."], "cpp": ["An unordered_set has no order.", "A set keeps its values sorted."],
             "java": ["A LinkedHashSet keeps the order of adding.", "A TreeSet keeps its values sorted."], "javascript": ["A Set keeps the order of adding.", "sort() puts the letters in order."]},
      mistake={"c": "Sorting the word itself, which keeps the repeated letters.", "cpp": "Thinking an unordered_set keeps the letters in the order they were added.",
               "java": "Using HashSet, whose order is not promised.", "javascript": "Calling sort() on the Set itself, which a Set does not have."},
      notes={"c": C_SET}),
    # 8 add a new key
    W((FIND, r'''char items[10][50] = {"pens", "books"};
int stock[10] = {10, 4};
int n = 2;
char item[50];
int count;
scanf("%49s %d", item, &count);
int at = find(items, n, item);
if (at == -1) {
    strcpy(items[n], item);
    stock[n] = count;
    n++;
} else {
    stock[at] = count;
}
for (int i = 0; i < n; i++) {
    printf("%s %d\n", items[i], stock[i]);
}'''), r'''map<string, int> stock = {{"pens", 10}, {"books", 4}};
string item;
int count;
cin >> item >> count;
stock[item] = count;
for (auto p : stock) {
    cout << p.first << " " << p.second << endl;
}''', SC + r'''LinkedHashMap<String, Integer> stock = new LinkedHashMap<>();
stock.put("pens", 10);
stock.put("books", 4);
String item = sc.next();
int count = sc.nextInt();
stock.put(item, count);
System.out.println(stock);''', JS_LINES + r'''
const stock = new Map([["pens", 10], ["books", 4]]);
const item = lines[0];
const count = Number(lines[1]);
stock.set(item, count);
for (const [k, v] of stock) {
    console.log(k + " " + v);
}''',
      start=((FIND, r'''char items[10][50] = {"pens", "books"};
int stock[10] = {10, 4};
int n = 2;
for (int i = 0; i < n; i++) {
    printf("%s %d\n", items[i], stock[i]);
}'''), r'''map<string, int> stock = {{"pens", 10}, {"books", 4}};
for (auto p : stock) {
    cout << p.first << " " << p.second << endl;
}''', SC + r'''LinkedHashMap<String, Integer> stock = new LinkedHashMap<>();
stock.put("pens", 10);
stock.put("books", 4);
System.out.println(stock);''', JS_LINES + r'''
const stock = new Map([["pens", 10], ["books", 4]]);
for (const [k, v] of stock) {
    console.log(k + " " + v);
}'''), own=True,
      text={"*": "This program prints the stock, one item per line. Change it to read an item and a number and add them (or replace the old number) before printing.",
            "java": "This program prints the stock map, like `{pens=10, books=4}`. Change it to read an item and a number and add them (or replace the old number) before printing."},
      hints={"c": ["find gives the item's position, or -1 if it is new.", "A new item goes at position n; an old one gets its number replaced."], "cpp": ["Read the two values first.", "stock[item] = count adds or replaces."],
             "java": ["Read the two values first.", "put adds or replaces."], "javascript": ["The number is on the second line.", "set adds or replaces."]},
      mistake={"c": "Always adding at position n, which lists an old item twice.", "cpp": "Using insert, which does not replace an old value.",
               "java": "Using add, which a map does not have.", "javascript": "Forgetting Number(), which stores the count as text."},
      notes={"c": C_MAP, "cpp": CPP_SORTED, "java": J_ORDER + " Printing a map shows it as {key=value, ...}.", "javascript": JS_MAP}),
    # 9 words in both
    W(("int has(char *list[], int n, const char *w) {\n    for (int i = 0; i < n; i++) {\n        if (strcmp(list[i], w) == 0) {\n            return 1;\n        }\n    }\n    return 0;\n}", r'''char line1[1000], line2[1000];
fgets(line1, 1000, stdin);
fgets(line2, 1000, stdin);
char *a[100], *b[100], *out[100];
int na = 0, nb = 0, k = 0;
for (char *p = strtok(line1, " \n"); p != NULL; p = strtok(NULL, " \n")) {
    a[na++] = p;
}
for (char *p = strtok(line2, " \n"); p != NULL; p = strtok(NULL, " \n")) {
    b[nb++] = p;
}
for (int i = 0; i < na; i++) {
    if (has(b, nb, a[i]) && !has(out, k, a[i])) {
        out[k++] = a[i];
    }
}
for (int i = 0; i < k; i++) {
    for (int j = 0; j < k - 1 - i; j++) {
        if (strcmp(out[j], out[j + 1]) > 0) {
            char *t = out[j];
            out[j] = out[j + 1];
            out[j + 1] = t;
        }
    }
}
for (int i = 0; i < k; i++) {
    printf(i > 0 ? " %s" : "%s", out[i]);
}
printf("\n");'''), r'''string line1, line2, w;
getline(cin, line1);
getline(cin, line2);
set<string> a, b;
istringstream in1(line1), in2(line2);
while (in1 >> w) {
    a.insert(w);
}
while (in2 >> w) {
    b.insert(w);
}
string out = "";
for (string x : a) {
    if (b.count(x) == 1) {
        out += (out == "" ? "" : " ") + x;
    }
}
cout << out << endl;''', SC + r'''TreeSet<String> a = new TreeSet<>(Arrays.asList(sc.nextLine().trim().split(" ")));
TreeSet<String> b = new TreeSet<>(Arrays.asList(sc.nextLine().trim().split(" ")));
a.retainAll(b);
System.out.println(String.join(" ", a));''', JS_LINES + r'''
const a = new Set(lines[0].trim().split(" "));
const b = new Set(lines[1].trim().split(" "));
console.log([...a].filter((w) => b.has(w)).sort().join(" "));''',
      notes={"c": "C has no set or sort for words: a loop checks the second line for each word, and two loops sort the result.",
                         "cpp": "A set keeps its words sorted, so the loop already goes in alphabetical order.", "java": "retainAll keeps the words that are also in b; removeAll drops them. A TreeSet stays sorted."},
      hints={"c": ["has(b, nb, w) tells if w is in the second line.", "Keep the words that are there, not the ones that are not."], "cpp": ["The program keeps the words with count 0.", "Keep those with count 1."],
             "java": ["removeAll gives the difference.", "retainAll keeps the words in both."], "javascript": ["The filter keeps the words b does not have.", "Keep those b has."]},
      mistake={"c": "Printing the words of both lines, which is the union.", "cpp": "Adding all of b, which gives the words in either line.",
               "java": "Using addAll, which gives the words in either line.", "javascript": "Dropping sort(), which leaves them in the order of the first line."}),
    # 10 value to key
    W(r'''const char *countries[] = {"India", "Japan", "France"};
const char *capitals[] = {"New Delhi", "Tokyo", "Paris"};
char city[100];
scanf(" %99[^\n]", city);
const char *answer = "unknown";
for (int i = 0; i < 3; i++) {
    if (strcmp(capitals[i], city) == 0) {
        answer = countries[i];
    }
}
printf("%s\n", answer);''', r'''map<string, string> capitals = {{"India", "New Delhi"}, {"Japan", "Tokyo"}, {"France", "Paris"}};
string city;
getline(cin, city);
string answer = "unknown";
for (auto p : capitals) {
    if (p.second == city) {
        answer = p.first;
    }
}
cout << answer << endl;''', SC + r'''HashMap<String, String> capitals = new HashMap<>();
capitals.put("India", "New Delhi");
capitals.put("Japan", "Tokyo");
capitals.put("France", "Paris");
String city = sc.nextLine();
String answer = "unknown";
for (String country : capitals.keySet()) {
    if (capitals.get(country).equals(city)) {
        answer = country;
    }
}
System.out.println(answer);''', JS_LINES + r'''
const capitals = new Map([["India", "New Delhi"], ["Japan", "Tokyo"], ["France", "Paris"]]);
const city = lines[0];
let answer = "unknown";
for (const [country, capital] of capitals) {
    if (capital === city) {
        answer = country;
    }
}
console.log(answer);''',
      start=(r'''const char *countries[] = {"India", "Japan", "France"};
const char *capitals[] = {"New Delhi", "Tokyo", "Paris"};
char country[100];
scanf(" %99[^\n]", country);
const char *answer = "unknown";
for (int i = 0; i < 3; i++) {
    if (strcmp(countries[i], country) == 0) {
        answer = capitals[i];
    }
}
printf("%s\n", answer);''', r'''map<string, string> capitals = {{"India", "New Delhi"}, {"Japan", "Tokyo"}, {"France", "Paris"}};
string country;
getline(cin, country);
if (capitals.count(country)) {
    cout << capitals[country] << endl;
} else {
    cout << "unknown" << endl;
}''', SC + r'''HashMap<String, String> capitals = new HashMap<>();
capitals.put("India", "New Delhi");
capitals.put("Japan", "Tokyo");
capitals.put("France", "Paris");
String country = sc.nextLine();
System.out.println(capitals.getOrDefault(country, "unknown"));''', JS_LINES + r'''
const capitals = new Map([["India", "New Delhi"], ["Japan", "Tokyo"], ["France", "Paris"]]);
const country = lines[0];
console.log(capitals.has(country) ? capitals.get(country) : "unknown");'''),
      hints={"c": ["The loop compares the countries now.", "Compare the capitals and print the country at the same position."],
             "*": ["You cannot look up a value directly.", "Loop over the keys and compare each capital with the city."]},
      mistake={"c": "Printing capitals[i] instead of countries[i].", "cpp": "Using capitals[city], which looks for a key and adds an empty one.",
               "java": "Using capitals.get(city), which looks for a key and gives null.", "javascript": "Using capitals.get(city), which looks for a key and gives undefined."},
      notes={"c": C_MAP, "java": "Text is compared with equals, not ==."}),
    # 11 letter counts
    W(r'''char s[200];
scanf("%199s", s);
int counts[26] = {0};
for (int i = 0; s[i] != '\0'; i++) {
    counts[s[i] - 'a']++;
}
for (int k = 0; k < 26; k++) {
    if (counts[k] > 0) {
        printf("%c %d\n", 'a' + k, counts[k]);
    }
}''', r'''string s;
cin >> s;
map<char, int> counts;
for (char ch : s) {
    counts[ch]++;
}
for (auto p : counts) {
    cout << p.first << " " << p.second << endl;
}''', SC + r'''String s = sc.next();
TreeMap<Character, Integer> counts = new TreeMap<>();
for (char ch : s.toCharArray()) {
    counts.put(ch, counts.getOrDefault(ch, 0) + 1);
}
for (char ch : counts.keySet()) {
    System.out.println(ch + " " + counts.get(ch));
}''', JS_LINES + r'''
const counts = new Map();
for (const ch of lines[0]) {
    counts.set(ch, (counts.get(ch) || 0) + 1);
}
for (const ch of [...counts.keys()].sort()) {
    console.log(ch + " " + counts.get(ch));
}''',
      hints={"c": ["int counts[26] = {0}; has one count per letter.", "counts[ch - 'a'] is the count for the letter ch."], "cpp": ["map<char, int> starts a new letter at 0.", "A map keeps its keys sorted."],
             "java": ["A TreeMap keeps its keys sorted.", "getOrDefault(ch, 0) + 1 counts a letter."], "javascript": ["Count with a Map.", "Sort the keys before printing."]},
      mistake={"c": "Forgetting = {0}, so the counts start from leftover values.", "cpp": "Using unordered_map, which has no order.",
               "java": "Using HashMap, whose order is not alphabetical.", "javascript": "Printing the Map directly, which shows Map(3) {...}."},
      notes={"c": C_SET, "cpp": CPP_SORTED, "java": "A TreeMap keeps its keys sorted.", "javascript": JS_MAP}),
    # 12 most common word
    W((FIND, C_WORDS.replace("words", "list") + r'''char keys[100][50];
int counts[100];
int k = 0;
for (int i = 0; i < n; i++) {
    int at = find(keys, k, list[i]);
    if (at == -1) {
        strcpy(keys[k], list[i]);
        counts[k] = 1;
        k++;
    } else {
        counts[at]++;
    }
}
int best = 0;
for (int i = 1; i < k; i++) {
    if (counts[i] > counts[best]) {
        best = i;
    }
}
printf("%s\n", keys[best]);'''), r'''vector<string> order;
map<string, int> counts;
string w;
while (cin >> w) {
    if (counts.count(w) == 0) {
        order.push_back(w);
    }
    counts[w]++;
}
string best = order[0];
for (string x : order) {
    if (counts[x] > counts[best]) {
        best = x;
    }
}
cout << best << endl;''', J_WORDS + r'''LinkedHashMap<String, Integer> counts = new LinkedHashMap<>();
for (String w : words) {
    counts.put(w, counts.getOrDefault(w, 0) + 1);
}
String best = words[0];
for (String w : counts.keySet()) {
    if (counts.get(w) > counts.get(best)) {
        best = w;
    }
}
System.out.println(best);''', JS_WORDS + r'''const counts = new Map();
for (const w of words) {
    counts.set(w, (counts.get(w) || 0) + 1);
}
let best = words[0];
for (const [w, c] of counts) {
    if (c > counts.get(best)) {
        best = w;
    }
}
console.log(best);''',
      hints={"*": ["Count first, then find the biggest count.", "Use > so earlier words win ties."]},
      mistake="Using >= which picks the later word in a tie.", notes={"c": C_MAP, "cpp": CPP_ORDER, "java": J_ORDER, "javascript": JS_MAP}),
    # 13 marks lookup
    W(r'''int n;
scanf("%d", &n);
char names[100][50];
int marks[100];
for (int i = 0; i < n; i++) {
    scanf("%49s %d", names[i], &marks[i]);
}
char q[50];
scanf("%49s", q);
int at = -1;
for (int i = 0; i < n; i++) {
    if (strcmp(names[i], q) == 0) {
        at = i;
    }
}
if (at != -1) {
    printf("%d\n", marks[at]);
} else {
    printf("not found\n");
}''', r'''int n;
cin >> n;
map<string, int> marks;
for (int i = 0; i < n; i++) {
    string name;
    int m;
    cin >> name >> m;
    marks[name] = m;
}
string q;
cin >> q;
if (marks.count(q)) {
    cout << marks[q] << endl;
} else {
    cout << "not found" << endl;
}''', SC + r'''int n = sc.nextInt();
HashMap<String, Integer> marks = new HashMap<>();
for (int i = 0; i < n; i++) {
    String name = sc.next();
    marks.put(name, sc.nextInt());
}
String q = sc.next();
if (marks.containsKey(q)) {
    System.out.println(marks.get(q));
} else {
    System.out.println("not found");
}''', JS_LINES + r'''
const n = Number(lines[0]);
const marks = new Map();
for (let i = 1; i <= n; i++) {
    const [name, m] = lines[i].split(" ");
    marks.set(name, Number(m));
}
const q = lines[n + 1];
if (marks.has(q)) {
    console.log(marks.get(q));
} else {
    console.log("not found");
}''',
      hints={"c": ["Read each name and mark into two arrays at the same position.", "Then loop to find the asked name."], "*": ["Read each name and mark.", "Store them in a map, then check the asked name."]},
      mistake={"c": "Comparing names with ==, which compares where they are stored.", "*": "Looking up the name before reading all the lines."}, notes={"c": C_MAP}),
    # 14 common letters
    W(r'''char s[200], t[200];
scanf("%199s %199s", s, t);
int inS[26] = {0}, inT[26] = {0};
for (int i = 0; s[i] != '\0'; i++) {
    inS[s[i] - 'a'] = 1;
}
for (int i = 0; t[i] != '\0'; i++) {
    inT[t[i] - 'a'] = 1;
}
int any = 0;
for (int k = 0; k < 26; k++) {
    if (inS[k] && inT[k]) {
        printf("%c", 'a' + k);
        any = 1;
    }
}
if (any) {
    printf("\n");
} else {
    printf("none\n");
}''', r'''string s, t;
cin >> s >> t;
set<char> a(s.begin(), s.end());
set<char> b(t.begin(), t.end());
string out = "";
for (char ch : a) {
    if (b.count(ch)) {
        out += ch;
    }
}
if (out != "") {
    cout << out << endl;
} else {
    cout << "none" << endl;
}''', SC + r'''String s = sc.next();
String t = sc.next();
TreeSet<Character> a = new TreeSet<>();
for (char ch : s.toCharArray()) {
    a.add(ch);
}
HashSet<Character> b = new HashSet<>();
for (char ch : t.toCharArray()) {
    b.add(ch);
}
a.retainAll(b);
StringBuilder out = new StringBuilder();
for (char ch : a) {
    out.append(ch);
}
if (out.length() > 0) {
    System.out.println(out);
} else {
    System.out.println("none");
}''', JS_LINES + r'''
const b = new Set(lines[1]);
const common = [...new Set(lines[0])].filter((ch) => b.has(ch)).sort();
if (common.length > 0) {
    console.log(common.join(""));
} else {
    console.log("none");
}''', text={"c": "Read two words in small letters. Print the letters that are in both, in alphabetical order, joined with no spaces. Print `none` if there are none."},
      hints={"c": ["Mark the letters of each word in its own array of 26.", "Print the letters marked in both."], "cpp": ["Make a set of letters from each word.", "Keep the letters of a that b has."],
             "java": ["Make a set of letters from each word.", "retainAll keeps the letters in both."], "javascript": ["Make a Set of letters from each word.", "filter keeps the letters both have."]},
      mistake="Comparing positions letter by letter instead of using sets.", notes={"c": C_SET}),
    # 15 all different
    W(r'''int nums[100];
int n = 0;
while (scanf("%d", &nums[n]) == 1) {
    n++;
}
int same = 0;
for (int i = 0; i < n; i++) {
    for (int j = i + 1; j < n; j++) {
        if (nums[i] == nums[j]) {
            same = 1;
        }
    }
}
if (same) {
    printf("No\n");
} else {
    printf("Yes\n");
}''', r'''set<int> seen;
int n = 0;
int x;
while (cin >> x) {
    n++;
    seen.insert(x);
}
if ((int) seen.size() == n) {
    cout << "Yes" << endl;
} else {
    cout << "No" << endl;
}''', J_WORDS.replace("words", "nums") + r'''HashSet<String> seen = new HashSet<>(Arrays.asList(nums));
if (seen.size() == nums.length) {
    System.out.println("Yes");
} else {
    System.out.println("No");
}''', JS_WORDS.replace("words", "nums").replace('split(" ")', 'split(" ").map(Number)') + r'''if (new Set(nums).size === nums.length) {
    console.log("Yes");
} else {
    console.log("No");
}''', hints={"c": ["Compare every pair of numbers.", "If any pair is equal, the answer is No."], "*": ["A set drops repeats.", "If the set is as big as the list, there were none."]},
      mistake="Sorting and checking only the first two numbers.", notes={"c": "C has no set, so two loops compare every pair of numbers."}),
    # 16 group by first letter
    W(C_WORDS + r'''for (char ch = 'a'; ch <= 'z'; ch++) {
    int any = 0;
    for (int i = 0; i < n; i++) {
        if (words[i][0] == ch) {
            if (!any) {
                printf("%c:", ch);
                any = 1;
            }
            printf(" %s", words[i]);
        }
    }
    if (any) {
        printf("\n");
    }
}''', r'''map<char, vector<string>> groups;
string w;
while (cin >> w) {
    groups[w[0]].push_back(w);
}
for (auto p : groups) {
    cout << p.first << ":";
    for (string x : p.second) {
        cout << " " << x;
    }
    cout << endl;
}''', J_WORDS + r'''TreeMap<Character, ArrayList<String>> groups = new TreeMap<>();
for (String w : words) {
    char first = w.charAt(0);
    if (!groups.containsKey(first)) {
        groups.put(first, new ArrayList<>());
    }
    groups.get(first).add(w);
}
for (char k : groups.keySet()) {
    System.out.println(k + ": " + String.join(" ", groups.get(k)));
}''', JS_WORDS + r'''const groups = new Map();
for (const w of words) {
    if (!groups.has(w[0])) {
        groups.set(w[0], []);
    }
    groups.get(w[0]).push(w);
}
for (const k of [...groups.keys()].sort()) {
    console.log(k + ": " + groups.get(k).join(" "));
}''', text={"c": "Read a line of words in small letters. Group them by their first letter and print each letter (in alphabetical order) followed by its words in their original order, like `a: apple ant`."},
      hints={"c": ["Loop over the letters a to z.", "For each letter, print the words that start with it."], "cpp": ["Each value is a vector of words.", "groups[w[0]] makes an empty vector the first time."],
             "java": ["Each value is an ArrayList of words.", "Make the list the first time a letter appears."], "javascript": ["Each value is an array of words.", "Make the array the first time a letter appears."]},
      mistake={"c": "Printing the letter for every word, not once per group.", "*": "Replacing the list each time instead of adding to it."},
      notes={"c": "C has no map of lists, so an outer loop goes over the letters a to z and an inner loop picks the words.", "cpp": CPP_SORTED, "java": "A TreeMap keeps its keys sorted.", "javascript": JS_MAP}),
    # 17 invert a dictionary
    W(r'''int n;
scanf("%d", &n);
char en[100][50], hi[100][50];
for (int i = 0; i < n; i++) {
    scanf("%49s %49s", en[i], hi[i]);
}
char q[50];
scanf("%49s", q);
const char *answer = "unknown";
for (int i = 0; i < n; i++) {
    if (strcmp(hi[i], q) == 0) {
        answer = en[i];
    }
}
printf("%s\n", answer);''', r'''int n;
cin >> n;
map<string, string> toEn;
for (int i = 0; i < n; i++) {
    string en, hi;
    cin >> en >> hi;
    toEn[hi] = en;
}
string q;
cin >> q;
if (toEn.count(q)) {
    cout << toEn[q] << endl;
} else {
    cout << "unknown" << endl;
}''', SC + r'''int n = sc.nextInt();
HashMap<String, String> toEn = new HashMap<>();
for (int i = 0; i < n; i++) {
    String en = sc.next();
    String hi = sc.next();
    toEn.put(hi, en);
}
System.out.println(toEn.getOrDefault(sc.next(), "unknown"));''', JS_LINES + r'''
const n = Number(lines[0]);
const toEn = new Map();
for (let i = 1; i <= n; i++) {
    const [en, hi] = lines[i].split(" ");
    toEn.set(hi, en);
}
const q = lines[n + 1];
console.log(toEn.has(q) ? toEn.get(q) : "unknown");''',
      hints={"c": ["Keep the two words in two arrays at the same position.", "Search the Hindi array and print the English word at that position."], "*": ["Store the Hindi word as the key.", "Then look it up."]},
      mistake={"c": "Searching the English array.", "*": "Storing English as the key, which needs a slow search."}, notes={"c": C_MAP}),
    # 18 total per item
    W((FIND, r'''int n;
scanf("%d", &n);
char items[100][50];
int totals[100];
int k = 0;
for (int i = 0; i < n; i++) {
    char item[50];
    int amount;
    scanf("%49s %d", item, &amount);
    int at = find(items, k, item);
    if (at == -1) {
        strcpy(items[k], item);
        totals[k] = amount;
        k++;
    } else {
        totals[at] += amount;
    }
}
for (int i = 0; i < k; i++) {
    printf("%s %d\n", items[i], totals[i]);
}'''), r'''int n;
cin >> n;
vector<string> order;
map<string, int> totals;
for (int i = 0; i < n; i++) {
    string item;
    int amount;
    cin >> item >> amount;
    if (totals.count(item) == 0) {
        order.push_back(item);
    }
    totals[item] += amount;
}
for (string x : order) {
    cout << x << " " << totals[x] << endl;
}''', SC + r'''int n = sc.nextInt();
LinkedHashMap<String, Integer> totals = new LinkedHashMap<>();
for (int i = 0; i < n; i++) {
    String item = sc.next();
    int amount = sc.nextInt();
    totals.put(item, totals.getOrDefault(item, 0) + amount);
}
for (String item : totals.keySet()) {
    System.out.println(item + " " + totals.get(item));
}''', JS_LINES + r'''
const n = Number(lines[0]);
const totals = new Map();
for (let i = 1; i <= n; i++) {
    const [item, amount] = lines[i].split(" ");
    totals.set(item, (totals.get(item) || 0) + Number(amount));
}
for (const [item, t] of totals) {
    console.log(item + " " + t);
}''',
      hints={"c": ["find gives the position of an item already seen, or -1.", "Add to the old total, or start a new one."], "cpp": ["totals[item] starts at 0 for a new item.", "A vector remembers the order items first appear."],
             "java": ["getOrDefault(item, 0) + amount adds up.", "LinkedHashMap keeps the order of first adding."], "javascript": ["(totals.get(item) || 0) + amount adds up.", "A Map keeps the order of first adding."]},
      mistake="Overwriting the amount instead of adding to it.", notes={"c": C_MAP, "cpp": CPP_ORDER, "java": J_ORDER, "javascript": JS_MAP}),
    # 19 first repeated letter
    W(r'''char s[200];
scanf("%199s", s);
int seen[256] = {0};
char answer = 0;
for (int i = 0; s[i] != '\0'; i++) {
    unsigned char ch = s[i];
    if (seen[ch]) {
        answer = s[i];
        break;
    }
    seen[ch] = 1;
}
if (answer) {
    printf("%c\n", answer);
} else {
    printf("none\n");
}''', r'''string s;
cin >> s;
set<char> seen;
string answer = "none";
for (char ch : s) {
    if (seen.count(ch)) {
        answer = string(1, ch);
        break;
    }
    seen.insert(ch);
}
cout << answer << endl;''', SC + r'''String s = sc.next();
HashSet<Character> seen = new HashSet<>();
String answer = "none";
for (char ch : s.toCharArray()) {
    if (seen.contains(ch)) {
        answer = String.valueOf(ch);
        break;
    }
    seen.add(ch);
}
System.out.println(answer);''', JS_LINES + r'''
const seen = new Set();
let answer = "none";
for (const ch of lines[0]) {
    if (seen.has(ch)) {
        answer = ch;
        break;
    }
    seen.add(ch);
}
console.log(answer);''',
      hints={"c": ["seen[ch] marks a letter as seen; there is one place for every char.", "Stop at the first letter already marked."], "*": ["Keep a set of letters seen so far.", "Stop at the first letter already in the set."]},
      mistake="Adding the letter to the set before checking it.", notes={"c": C_SET}),
    # 20 union and difference
    W(("int has(int *a, int n, int x) {\n    for (int i = 0; i < n; i++) {\n        if (a[i] == x) {\n            return 1;\n        }\n    }\n    return 0;\n}\n\n"
       "void show(int *a, int n) {\n    for (int i = 0; i < n; i++) {\n        for (int j = 0; j < n - 1 - i; j++) {\n            if (a[j] > a[j + 1]) {\n                int t = a[j];\n                a[j] = a[j + 1];\n                a[j + 1] = t;\n            }\n        }\n    }\n"
       "    for (int i = 0; i < n; i++) {\n        printf(i > 0 ? \" %d\" : \"%d\", a[i]);\n    }\n    printf(\"\\n\");\n}\n\n"
       "int readLine(int *a) {\n    char line[1000];\n    fgets(line, 1000, stdin);\n    int n = 0;\n    for (char *p = strtok(line, \" \\n\"); p != NULL; p = strtok(NULL, \" \\n\")) {\n        int x = atoi(p);\n        if (!has(a, n, x)) {\n            a[n++] = x;\n        }\n    }\n    return n;\n}",
       r'''int a[100], b[100], both[200], only[100], common[100];
int na = readLine(a);
int nb = readLine(b);
int k1 = 0, k2 = 0, k3 = 0;
for (int i = 0; i < na; i++) {
    both[k1++] = a[i];
    if (has(b, nb, a[i])) {
        common[k3++] = a[i];
    } else {
        only[k2++] = a[i];
    }
}
for (int i = 0; i < nb; i++) {
    if (!has(a, na, b[i])) {
        both[k1++] = b[i];
    }
}
show(both, k1);
show(only, k2);
show(common, k3);'''),
      ("void show(set<int> s) {\n    bool first = true;\n    for (int x : s) {\n        cout << (first ? \"\" : \" \") << x;\n        first = false;\n    }\n    cout << endl;\n}\n\n"
       "set<int> readLine() {\n    string line;\n    getline(cin, line);\n    istringstream in(line);\n    set<int> s;\n    int x;\n    while (in >> x) {\n        s.insert(x);\n    }\n    return s;\n}",
       r'''set<int> a = readLine();
set<int> b = readLine();
set<int> both = a, only, common;
for (int x : b) {
    both.insert(x);
}
for (int x : a) {
    if (b.count(x)) {
        common.insert(x);
    } else {
        only.insert(x);
    }
}
show(both);
show(only);
show(common);'''),
      ("static TreeSet<Integer> readLine(Scanner sc) {\n    TreeSet<Integer> s = new TreeSet<>();\n    for (String p : sc.nextLine().trim().split(\" \")) {\n        s.add(Integer.parseInt(p));\n    }\n    return s;\n}\n\n"
       "static void show(TreeSet<Integer> s) {\n    StringBuilder out = new StringBuilder();\n    for (int x : s) {\n        if (out.length() > 0) {\n            out.append(\" \");\n        }\n        out.append(x);\n    }\n    System.out.println(out);\n}",
       SC + r'''TreeSet<Integer> a = readLine(sc);
TreeSet<Integer> b = readLine(sc);
TreeSet<Integer> both = new TreeSet<>(a);
both.addAll(b);
TreeSet<Integer> only = new TreeSet<>(a);
only.removeAll(b);
TreeSet<Integer> common = new TreeSet<>(a);
common.retainAll(b);
show(both);
show(only);
show(common);'''),
      ("function show(s) {\n    console.log([...s].sort((x, y) => x - y).join(\" \"));\n}",
       JS_LINES + r'''
const a = new Set(lines[0].trim().split(" ").map(Number));
const b = new Set(lines[1].trim().split(" ").map(Number));
show(new Set([...a, ...b]));
show([...a].filter((x) => !b.has(x)));
show([...a].filter((x) => b.has(x)));'''),
      hints={"c": ["has() checks whether a number is already in an array.", "Sort each result as numbers before printing."], "cpp": ["A set<int> keeps the numbers sorted as numbers.", "count tells if a number is in the other set."],
             "java": ["addAll is union, removeAll is difference, retainAll keeps the numbers in both.", "Copy a first, so each result starts from it."], "javascript": ["[...a, ...b] puts both into one list; a Set drops repeats.", "Sort with (x, y) => x - y so numbers sort as numbers."]},
      mistake={"c": "Comparing the numbers as text, which puts 10 before 9.", "cpp": "Using set<string>, which sorts 10 before 9.",
               "java": "Changing a itself with removeAll, so the next result starts from the wrong set.", "javascript": "Using sort() alone, which sorts numbers as text and puts 10 before 9."},
      notes={"c": "C has no set: has() skips repeats and two loops sort each result.", "java": "addAll, removeAll and retainAll change the set they are called on, so each result starts from a copy of a."}),
    # 21 word lengths map
    W(C_WORDS.replace("words", "all") + r'''char *words[100];
int k = 0;
for (int i = 0; i < n; i++) {
    int seen = 0;
    for (int j = 0; j < k; j++) {
        if (strcmp(words[j], all[i]) == 0) {
            seen = 1;
        }
    }
    if (!seen) {
        words[k++] = all[i];
    }
}
for (int i = 0; i < k; i++) {
    for (int j = 0; j < k - 1 - i; j++) {
        int la = strlen(words[j]), lb = strlen(words[j + 1]);
        if (la > lb || (la == lb && strcmp(words[j], words[j + 1]) > 0)) {
            char *t = words[j];
            words[j] = words[j + 1];
            words[j + 1] = t;
        }
    }
}
for (int i = 0; i < k; i++) {
    printf("%s %d\n", words[i], (int) strlen(words[i]));
}''', r'''set<pair<int, string>> byLength;
string w;
while (cin >> w) {
    byLength.insert({(int) w.size(), w});
}
for (auto p : byLength) {
    cout << p.second << " " << p.first << endl;
}''', J_WORDS + r'''HashMap<String, Integer> lengths = new HashMap<>();
for (String w : words) {
    lengths.put(w, w.length());
}
ArrayList<String> keys = new ArrayList<>(lengths.keySet());
Collections.sort(keys);
keys.sort((x, y) -> lengths.get(x) - lengths.get(y));
for (String w : keys) {
    System.out.println(w + " " + lengths.get(w));
}''', JS_WORDS + r'''const lengths = new Map();
for (const w of words) {
    lengths.set(w, w.length);
}
const keys = [...lengths.keys()].sort();
keys.sort((x, y) => lengths.get(x) - lengths.get(y));
for (const w of keys) {
    console.log(w + " " + lengths.get(w));
}''', text={"*": "Read a line of words. Keep each different word once with its length, then print the words sorted by length (shortest first; ties alphabetically), one per line as `<word> <length>`."},
      hints={"c": ["First keep each word once.", "Swap two words when the first is longer, or as long and later in the alphabet."], "cpp": ["A set of pairs sorts by the first value, then the second.", "Put the length first and the word second."],
             "java": ["Sort the words alphabetically first.", "Then sort by length: Java's list sort keeps the order of equal items."], "javascript": ["Sort the words alphabetically first.", "Then sort by length: sort keeps the order of equal items."]},
      mistake="Sorting only by length, which leaves ties in the order they came.",
      notes={"c": "C has no map or sort for words, so a loop drops repeats and two loops sort by length, then alphabetically.", "cpp": "A pair holds two values; a set of pairs sorts by the first, then the second, which is just the order wanted here.",
             "java": "Sorting a list is stable: words of the same length stay in the alphabetical order of the first sort.", "javascript": "Array sort is stable: words of the same length stay in the alphabetical order of the first sort."}),
    # 22 anagram groups
    W(r'''char words[100][50];
char keys[100][50];
char groups[100][1000];
int n = 0, k = 0;
while (scanf("%49s", words[n]) == 1) {
    char key[50];
    strcpy(key, words[n]);
    int len = strlen(key);
    for (int i = 0; i < len; i++) {
        for (int j = 0; j < len - 1 - i; j++) {
            if (key[j] > key[j + 1]) {
                char t = key[j];
                key[j] = key[j + 1];
                key[j + 1] = t;
            }
        }
    }
    int at = -1;
    for (int i = 0; i < k; i++) {
        if (strcmp(keys[i], key) == 0) {
            at = i;
        }
    }
    if (at == -1) {
        strcpy(keys[k], key);
        strcpy(groups[k], words[n]);
        k++;
    } else {
        strcat(groups[at], " ");
        strcat(groups[at], words[n]);
    }
    n++;
}
for (int i = 0; i < k; i++) {
    printf("%s\n", groups[i]);
}''', r'''vector<string> order;
map<string, string> groups;
string w;
while (cin >> w) {
    string key = w;
    sort(key.begin(), key.end());
    if (groups.count(key) == 0) {
        order.push_back(key);
        groups[key] = w;
    } else {
        groups[key] += " " + w;
    }
}
for (string key : order) {
    cout << groups[key] << endl;
}''', J_WORDS + r'''LinkedHashMap<String, ArrayList<String>> groups = new LinkedHashMap<>();
for (String w : words) {
    char[] letters = w.toCharArray();
    Arrays.sort(letters);
    String key = new String(letters);
    if (!groups.containsKey(key)) {
        groups.put(key, new ArrayList<>());
    }
    groups.get(key).add(w);
}
for (ArrayList<String> g : groups.values()) {
    System.out.println(String.join(" ", g));
}''', JS_WORDS + r'''const groups = new Map();
for (const w of words) {
    const key = [...w].sort().join("");
    if (!groups.has(key)) {
        groups.set(key, []);
    }
    groups.get(key).push(w);
}
for (const g of groups.values()) {
    console.log(g.join(" "));
}''',
      hints={"*": ["Sorted letters make a key that anagrams share.", "Group the words by that key."]},
      mistake={"c": "Comparing only the length or the first letter, which puts different words together.", "*": "Using a set of letters as the key, which ignores how many times a letter appears."},
      notes={"c": "C has no map of lists: each group is kept as one text, and strcat adds a space and the next word.", "cpp": CPP_ORDER + " Each group is kept as one string.", "java": J_ORDER, "javascript": JS_MAP}),
    # 23 two sum
    W(r'''int nums[100];
int n = 0;
char line[1000];
fgets(line, 1000, stdin);
for (char *p = strtok(line, " \n"); p != NULL; p = strtok(NULL, " \n")) {
    nums[n++] = atoi(p);
}
int target;
scanf("%d", &target);
int seenVal[100], seenPos[100];
int k = 0;
int ai = -1, aj = -1;
for (int j = 0; j < n && ai == -1; j++) {
    int need = target - nums[j];
    for (int s = 0; s < k; s++) {
        if (seenVal[s] == need) {
            ai = seenPos[s];
            aj = j;
            break;
        }
    }
    seenVal[k] = nums[j];
    seenPos[k] = j;
    k++;
}
if (ai == -1) {
    printf("none\n");
} else {
    printf("%d %d\n", ai, aj);
}''', r'''string line;
getline(cin, line);
istringstream in(line);
vector<int> nums;
int x;
while (in >> x) {
    nums.push_back(x);
}
int target;
cin >> target;
unordered_map<int, int> seen;
string answer = "none";
for (int j = 0; j < (int) nums.size(); j++) {
    int need = target - nums[j];
    if (seen.count(need)) {
        answer = to_string(seen[need]) + " " + to_string(j);
        break;
    }
    if (seen.count(nums[j]) == 0) {
        seen[nums[j]] = j;
    }
}
cout << answer << endl;''', SC + r'''String[] parts = sc.nextLine().trim().split(" ");
int target = sc.nextInt();
HashMap<Integer, Integer> seen = new HashMap<>();
String answer = "none";
for (int j = 0; j < parts.length; j++) {
    int num = Integer.parseInt(parts[j]);
    int need = target - num;
    if (seen.containsKey(need)) {
        answer = seen.get(need) + " " + j;
        break;
    }
    if (!seen.containsKey(num)) {
        seen.put(num, j);
    }
}
System.out.println(answer);''', JS_LINES + r'''
const nums = lines[0].trim().split(" ").map(Number);
const target = Number(lines[1]);
const seen = new Map();
let answer = "none";
for (let j = 0; j < nums.length; j++) {
    const need = target - nums[j];
    if (seen.has(need)) {
        answer = seen.get(need) + " " + j;
        break;
    }
    if (!seen.has(nums[j])) {
        seen.set(nums[j], j);
    }
}
console.log(answer);''', text={"c": "Read a line of whole numbers and a target on the next line. Print the positions (starting at 0) of the first pair of different positions whose numbers add up to the target, as `<i> <j>` with i < j, or `none`. Keep the numbers seen so far with their positions."},
      hints={"c": ["For each number, the partner you need is target minus it.", "Look for that partner among the numbers seen so far."], "*": ["For each number, the partner you need is target minus it.", "Store each number's first position in a map."]},
      mistake="Adding the number before checking, which pairs a number with itself.",
      notes={"c": "C has no map: the numbers seen so far and their positions go in two arrays, and a loop looks the partner up.", "cpp": "unordered_map is a map with no order; it is quicker when the order does not matter."}),
    # 24 inventory update
    W((FIND, r'''int n;
scanf("%d", &n);
char items[100][50];
int stock[100];
for (int i = 0; i < n; i++) {
    scanf("%49s %d", items[i], &stock[i]);
}
int m;
scanf("%d", &m);
for (int i = 0; i < m; i++) {
    char item[50];
    int sold;
    scanf("%49s %d", item, &sold);
    int at = find(items, n, item);
    if (at != -1) {
        stock[at] -= sold;
        if (stock[at] < 0) {
            stock[at] = 0;
        }
    }
}
for (int i = 0; i < n; i++) {
    if (stock[i] > 0) {
        printf("%s %d\n", items[i], stock[i]);
    }
}'''), r'''int n;
cin >> n;
vector<string> order;
map<string, int> stock;
for (int i = 0; i < n; i++) {
    string item;
    int c;
    cin >> item >> c;
    order.push_back(item);
    stock[item] = c;
}
int m;
cin >> m;
for (int i = 0; i < m; i++) {
    string item;
    int sold;
    cin >> item >> sold;
    if (stock.count(item)) {
        stock[item] = max(0, stock[item] - sold);
    }
}
for (string item : order) {
    if (stock[item] > 0) {
        cout << item << " " << stock[item] << endl;
    }
}''', SC + r'''int n = sc.nextInt();
LinkedHashMap<String, Integer> stock = new LinkedHashMap<>();
for (int i = 0; i < n; i++) {
    String item = sc.next();
    stock.put(item, sc.nextInt());
}
int m = sc.nextInt();
for (int i = 0; i < m; i++) {
    String item = sc.next();
    int sold = sc.nextInt();
    if (stock.containsKey(item)) {
        stock.put(item, Math.max(0, stock.get(item) - sold));
    }
}
for (String item : stock.keySet()) {
    if (stock.get(item) > 0) {
        System.out.println(item + " " + stock.get(item));
    }
}''', JS_LINES + r'''
const n = Number(lines[0]);
const stock = new Map();
for (let i = 1; i <= n; i++) {
    const [item, c] = lines[i].split(" ");
    stock.set(item, Number(c));
}
const m = Number(lines[n + 1]);
for (let i = n + 2; i < n + 2 + m; i++) {
    const [item, sold] = lines[i].split(" ");
    if (stock.has(item)) {
        stock.set(item, Math.max(0, stock.get(item) - Number(sold)));
    }
}
for (const [item, c] of stock) {
    if (c > 0) {
        console.log(item + " " + c);
    }
}''', text={"*": "Read n, then n lines of `<item> <count>` as the stock. Then read m and m lines of `<item> <sold>`. Take the sales off the stock (never below 0) and print the items with stock left, in their original order, as `<item> <count>`."},
      hints={"c": ["Read the stock into two arrays first.", "If a count goes below 0, set it to 0."], "*": ["Read the stock into a map first.", "max(0, ...) keeps the stock from going below 0."]},
      mistake="Adding sold items that were never in the stock.", notes={"c": C_MAP, "cpp": CPP_ORDER, "java": J_ORDER, "javascript": JS_MAP}),
    # 25 roman numerals
    W(("int value(char ch) {\n    switch (ch) {\n        case 'I': return 1;\n        case 'V': return 5;\n        case 'X': return 10;\n        case 'L': return 50;\n        case 'C': return 100;\n        case 'D': return 500;\n        default: return 1000;\n    }\n}",
       r'''char s[100];
scanf("%99s", s);
int len = strlen(s);
int total = 0;
for (int i = 0; i < len; i++) {
    int v = value(s[i]);
    if (i + 1 < len && v < value(s[i + 1])) {
        total -= v;
    } else {
        total += v;
    }
}
printf("%d\n", total);'''), r'''map<char, int> values = {{'I', 1}, {'V', 5}, {'X', 10}, {'L', 50}, {'C', 100}, {'D', 500}, {'M', 1000}};
string s;
cin >> s;
int total = 0;
for (int i = 0; i < (int) s.size(); i++) {
    int v = values[s[i]];
    if (i + 1 < (int) s.size() && v < values[s[i + 1]]) {
        total -= v;
    } else {
        total += v;
    }
}
cout << total << endl;''', SC + r'''Map<Character, Integer> values = Map.of('I', 1, 'V', 5, 'X', 10, 'L', 50, 'C', 100, 'D', 500, 'M', 1000);
String s = sc.next();
int total = 0;
for (int i = 0; i < s.length(); i++) {
    int v = values.get(s.charAt(i));
    if (i + 1 < s.length() && v < values.get(s.charAt(i + 1))) {
        total -= v;
    } else {
        total += v;
    }
}
System.out.println(total);''', JS_LINES + r'''
const values = new Map([["I", 1], ["V", 5], ["X", 10], ["L", 50], ["C", 100], ["D", 500], ["M", 1000]]);
const s = lines[0];
let total = 0;
for (let i = 0; i < s.length; i++) {
    const v = values.get(s[i]);
    if (i + 1 < s.length && v < values.get(s[i + 1])) {
        total -= v;
    } else {
        total += v;
    }
}
console.log(total);''',
      hints={"c": ["A function with a switch gives the value of each letter.", "If a letter is smaller than the next one, subtract it."], "*": ["Store the value of each letter in a map.", "If a letter is smaller than the next one, subtract it."]},
      mistake="Looking at the next letter when there is none, past the end of the text.",
      notes={"c": "C has no map, so a small function with a switch gives each letter's value.", "java": "Map.of makes a small map that cannot be changed later."}),
]

_CH9 = {"c": ("has(b, nb, a[i]) &&", "!has(b, nb, a[i]) &&"), "cpp": ("b.count(x) == 1", "b.count(x) == 0"), "java": ("a.retainAll(b)", "a.removeAll(b)"), "javascript": ("b.has(w))", "!b.has(w))")}
PROBLEMS[8]["start"] = {lang: PROBLEMS[8]["code"][lang].replace(*_CH9[lang]) for lang in LANGS}
