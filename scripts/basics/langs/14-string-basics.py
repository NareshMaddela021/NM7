from kit import CPP, JAVA, JS, LANGS, P4, C, X, bug, predict, reads

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}
WRAP = {"c": C, "cpp": CPP, "java": JAVA, "javascript": JS}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def Q(spec, c, cpp, java, js, mut=(), **kw):
    """One problem written out per language; each program first reads spec (see reads)."""
    def head(lang):
        sp = spec.get(lang, spec.get("*")) if isinstance(spec, dict) else spec
        return reads(lang, sp, mut=mut) + "\n" if sp else ""

    code = [WRAP[lang](head(lang) + body.strip("\n")) for lang, body in zip(LANGS, (c, cpp, java, js))]
    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: WRAP[lang](head(lang) + b.strip("\n")) for lang, b in zip(LANGS, st)}
    return X(*code, **kw)


def ex(c, cpp, java, js):
    return {lang: WRAP[lang](b.strip("\n")) for lang, b in zip(LANGS, (c, cpp, java, js))}


LEARN = {
    "c": [
        "A C text is an array of chars that ends with the char '\\0': char s[100] = \"cat\";. strlen(s) gives its length (from <string.h>).",
        "Positions start at 0: s[0] is the first char and s[strlen(s) - 1] the last. Single chars use single quotes: 'a'.",
        "There are no text methods: you go through the chars with a loop. toupper(ch) and tolower(ch) from <ctype.h> change one char.",
        "printf(\"%s\", s) prints a text and printf(\"%c\", ch) one char. printf(\"%.3s\", s + 1) prints 3 chars starting at position 1.",
        "Compare texts with strcmp(a, b) == 0 and copy one into another with strcpy(dest, src); = and == do not work on texts.",
    ],
    "cpp": [
        "A string holds text: string s = \"cat\";. s.size() gives its length and s[0] its first char.",
        "Positions start at 0: s[s.size() - 1] (or s.back()) is the last char. Single chars use single quotes: 'a'.",
        "s.substr(start, count) gives a piece: s.substr(1, 3) is 3 chars starting at position 1. s.find(x) gives the position of x, or string::npos.",
        "A string can change in place: s[0] = 'J'; works. toupper(ch) and tolower(ch) change one char, so a loop changes the whole string.",
        "Join with +, and compare with ==. A number must become text first: to_string(20).",
    ],
    "java": [
        "A String holds text: String s = \"cat\";. s.length() gives its length and s.charAt(0) its first char.",
        "Positions start at 0: s.charAt(s.length() - 1) is the last char. s.substring(1, 4) is the piece from position 1 up to (not including) 4.",
        "Useful methods: toUpperCase(), toLowerCase(), trim(), replace(a, b), indexOf(x), contains(x), split(\" \").",
        "A String can never change. Methods return a new String, so save it: s = s.toUpperCase();.",
        "Join with +, which also turns numbers into text. Compare with equals, never with ==.",
    ],
    "javascript": [
        "Text goes in quotes: const s = \"cat\";. s.length gives its length and s[0] its first character.",
        "Positions start at 0: s[s.length - 1] is the last character. s.slice(1, 4) is the piece from position 1 up to (not including) 4.",
        "Useful methods: toUpperCase(), toLowerCase(), trim(), replaceAll(a, b), indexOf(x), includes(x), split(\" \").",
        "Text can never change. Methods return new text, so save it: s = s.toUpperCase(); (s must then be let, not const).",
        "Join with + or with a template in backticks: `${name} is ${age}`. Compare with ===.",
    ],
}

EXAMPLE = ex(r'''char s[] = "Program";
printf("%d\n", (int) strlen(s));
printf("%c %c\n", s[0], s[strlen(s) - 1]);
printf("%.3s\n", s + 1);
for (int i = 0; s[i] != '\0'; i++) {
    s[i] = toupper(s[i]);
}
printf("%s\n", s);''', r'''string s = "Program";
cout << s.size() << endl;
cout << s[0] << " " << s.back() << endl;
cout << s.substr(1, 3) << endl;
for (char &ch : s) {
    ch = toupper(ch);
}
cout << s << endl;''', r'''String s = "Program";
System.out.println(s.length());
System.out.println(s.charAt(0) + " " + s.charAt(s.length() - 1));
System.out.println(s.substring(1, 4));
System.out.println(s.toUpperCase());''', r'''const s = "Program";
console.log(s.length);
console.log(s[0] + " " + s[s.length - 1]);
console.log(s.slice(1, 4));
console.log(s.toUpperCase());''')

_P1 = ex('char s[] = "hello";\nprintf("%c\\n", s[1]);', 'string s = "hello";\ncout << s[1] << endl;', 'String s = "hello";\nSystem.out.println(s.charAt(1));',
         'const s = "hello";\nconsole.log(s[1]);')
_P2 = ex('char s[] = "banana";\nprintf("%.3s\\n", s + 1);', 'string s = "banana";\ncout << s.substr(1, 3) << endl;', 'String s = "banana";\nSystem.out.println(s.substring(1, 4));',
         'const s = "banana";\nconsole.log(s.slice(1, 4));')
_P3 = ex('char s[] = "code";\ntoupper(s[0]);\nprintf("%s\\n", s);', 'string s = "code";\ntoupper(s[0]);\ncout << s << endl;', 'String s = "code";\ns.toUpperCase();\nSystem.out.println(s);',
         'const s = "code";\ns.toUpperCase();\nconsole.log(s);')
_B1 = ex('char s[] = "cat";\nprintf("%c\\n", s[3]);', 'string s = "cat";\ncout << s[3] << endl;', 'String s = "cat";\nSystem.out.println(s.charAt(3));', 'const s = "cat";\nconsole.log(s[3]);')
_B2 = ex('char s[] = "cat";\ns[0] = "J";\nprintf("%s\\n", s);', 'string s = "cat";\ns[0] = "J";\ncout << s << endl;', 'String s = "cat";\ns.charAt(0) = \'J\';\nSystem.out.println(s);',
         'let s = "cat";\ns[0] = "J";\nconsole.log(s);')
P3WHY = {"c": "toupper gives the capital letter but does not change s[0]; save it: s[0] = toupper(s[0]);",
         "cpp": "toupper gives the capital letter but does not change s[0]; save it: s[0] = toupper(s[0]);",
         "java": "toUpperCase returns a new String; s itself does not change.", "javascript": "toUpperCase returns new text; s itself does not change."}
B2WHY = {"c": "\"J\" in double quotes is a text, not a char. Write s[0] = 'J';.", "cpp": "\"J\" in double quotes is a text, not a char. Write s[0] = 'J';.",
         "java": "A String cannot be changed; build a new one: s = \"J\" + s.substring(1);.", "javascript": "Text cannot be changed, so this line does nothing; build new text: s = \"J\" + s.slice(1);."}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["h", "e", "l", "An error"], 1, "Positions start at 0, so position 1 is the second letter."),
        predict("What does this print?", _P2[lang], ["ana", "anan", "ban", "nan"], 0, "The piece starts at position 1 and has 3 letters."),
        predict("What does this print?", _P3[lang], ["CODE", "code", "Code", "An error"], 1, P3WHY[lang]),
        bug("This should print the last letter. What is wrong?", _B1[lang], ["Position 3 is past the end; the last letter is at position 2", "s must be in capitals", "The print needs quotes", "Nothing is wrong"], 0,
            "\"cat\" has positions 0, 1 and 2."),
        bug("This should change the first letter to J. Which line has the bug?", _B2[lang], lines(lang, 1, 2, 3) + ["No bug"], 1, B2WHY[lang]),
    ]
    for lang in LANGS
}

LOOPUP = {"c": "for (int i = 0; {0}[i] != '\\0'; i++) {{\n    {0}[i] = toupper({0}[i]);\n}}", "cpp": "for (char &ch : {0}) {{\n    ch = toupper(ch);\n}}"}

PROBLEMS = [
    Q("w:w", r'''printf("%d\n", (int) strlen(w));
printf("%c\n", w[0]);
printf("%c\n", w[strlen(w) - 1]);''', r'''cout << w.size() << endl;
cout << w[0] << endl;
cout << w[w.size() - 1] << endl;''', r'''System.out.println(w.length());
System.out.println(w.charAt(0));
System.out.println(w.charAt(w.length() - 1));''', r'''console.log(w.length);
console.log(w[0]);
console.log(w[w.length - 1]);''',
      hints={"c": ["strlen(w) gives the number of chars.", "The last char is at position strlen(w) - 1."], "cpp": ["w.size() gives the number of chars.", "The last char is at position w.size() - 1."],
             "java": ["w.length() gives the number of chars.", "The last char is w.charAt(w.length() - 1)."], "javascript": ["w.length gives the number of characters.", "The last character is w[w.length - 1]."]},
      mistake="Using the length itself as a position, which is one past the end."),
    Q("l:s", r'''for (int i = 0; s[i] != '\0'; i++) {
    s[i] = toupper(s[i]);
}
printf("%s\n", s);
for (int i = 0; s[i] != '\0'; i++) {
    s[i] = tolower(s[i]);
}
printf("%s\n", s);''', r'''for (char &ch : s) {
    ch = toupper(ch);
}
cout << s << endl;
for (char &ch : s) {
    ch = tolower(ch);
}
cout << s << endl;''', r'''System.out.println(s.toUpperCase());
System.out.println(s.toLowerCase());''', r'''console.log(s.toUpperCase());
console.log(s.toLowerCase());''',
      hints={"c": ["toupper changes one char, so a loop changes them all.", "Save each one back: s[i] = toupper(s[i]);"], "cpp": ["toupper changes one char, so a loop changes them all.", "for (char &ch : s) lets the loop change each char."],
             "*": ["toUpperCase() and toLowerCase() return new text.", "Remember the brackets after the method name."]},
      mistake={"c": "Writing toupper(s[i]); without saving it, which changes nothing.", "cpp": "Writing for (char ch : s) without &, which changes a copy and not the string.",
               "*": "Leaving out the brackets, so the method is not called."}),
    Q("w:w", r'''printf("%.3s\n", w);
printf("%s\n", w + 3);''', r'''cout << w.substr(0, 3) << endl;
cout << w.substr(3) << endl;''', r'''System.out.println(w.substring(0, 3));
System.out.println(w.substring(3));''', r'''console.log(w.slice(0, 3));
console.log(w.slice(3));''',
      hints={"c": ["%.3s prints at most 3 chars of a text.", "w + 3 is the text starting at position 3."], "cpp": ["w.substr(0, 3) is 3 chars from position 0.", "w.substr(3) is everything from position 3."],
             "java": ["w.substring(0, 3) is from position 0 up to 3.", "w.substring(3) is everything from position 3."], "javascript": ["w.slice(0, 3) is from position 0 up to 3.", "w.slice(3) is everything from position 3."]},
      mistake={"*": "Asking for 2 chars for the first three letters.", "java": "Writing substring(0, 2) for the first three letters. The end position is not included.",
               "javascript": "Writing slice(0, 2) for the first three letters. The end position is not included."}),
    Q({"*": "w:name", "java": "l:name"}, LOOPUP["c"].format("name") + '\nprintf("%s\\n", name);', LOOPUP["cpp"].format("name") + "\ncout << name << endl;",
      'name = name.trim().toUpperCase();\nSystem.out.println(name);', 'name = name.trim().toUpperCase();\nconsole.log(name);', mut=("name",),
      start=("for (int i = 0; name[i] != '\\0'; i++) {\n    toupper(name[i]);\n}\nprintf(\"%s\\n\", name);", "for (char ch : name) {\n    ch = toupper(ch);\n}\ncout << name << endl;",
             "name.trim();\nname.toUpperCase();\nSystem.out.println(name);", "name.trim();\nname.toUpperCase();\nconsole.log(name);"),
      text={"c": "This program should read a name (there may be spaces around it) and print it in capitals. It prints the name unchanged. Fix it.",
            "cpp": "This program should read a name (there may be spaces around it) and print it in capitals. It prints the name unchanged. Fix it."},
      hints={"c": ["toupper gives a new char; it does not change the one you pass it.", "Save it back: name[i] = toupper(name[i]);"],
             "cpp": ["for (char ch : name) works on a copy of each char.", "Write for (char &ch : name) so the loop changes the string itself."],
             "*": ["String methods do not change the original.", "Save the result back into name."]},
      mistake={"c": "Thinking toupper(name[i]) changes name by itself.", "cpp": "Thinking the loop changes name without the &.", "*": "Thinking trim() changes name by itself."},
      notes={"c": "scanf with %s reads one word, so the spaces around the name are skipped already.", "cpp": "cin >> reads one word, so the spaces around the name are skipped already.",
             "java": "The name is read with nextLine(), so it keeps its spaces until trim() removes them.", "javascript": "The line keeps its spaces until trim() removes them."}),
    Q("w:w", 'printf("%c\\n", w[strlen(w) - 1]);', "cout << w[w.size() - 1] << endl;", "System.out.println(w.charAt(w.length() - 1));", "console.log(w[w.length - 1]);",
      start=('printf("%c\\n", w[strlen(w)]);', "cout << w[w.size()] << endl;", "System.out.println(w.charAt(w.length()));", "console.log(w[w.length]);"),
      text={"c": "This program should print the last letter of the word read. It prints the wrong thing. Fix it.", "cpp": "This program should print the last letter of the word read. It prints the wrong thing. Fix it.",
            "java": "This program should print the last letter of the word read. It crashes. Fix it.", "javascript": "This program should print the last letter of the word read. It prints undefined. Fix it."},
      hints={"*": ["The last position is one less than the length.", "Subtract 1 from the length."]}, mistake="Thinking positions start at 1.",
      notes={"c": "w[strlen(w)] is the '\\0' that ends every C text, not a letter.", "cpp": "w[w.size()] is past the last letter; C++ does not stop you, it just gives a wrong char.",
             "javascript": "A position past the end gives undefined instead of an error."}),
    Q("w:name", 'int age;\nscanf("%d", &age);\nprintf("%s is %d\\n", name, age);', 'int age;\ncin >> age;\ncout << name + " is " + to_string(age) << endl;',
      'int age = Integer.parseInt(sc.next());\nSystem.out.println(name + " is " + age);', "const age = Number(lines[1]);\nconsole.log(`${name} is ${age}`);",
      start=('int age;\nscanf("%d", &age);\nprintf("%s is %c\\n", name, age);', 'int age;\ncin >> age;\ncout << name + " is " + age << endl;',
             'int age = sc.next();\nSystem.out.println(name + " is " + age);', "const age = Number(lines[1]);\nconsole.log('${name} is ${age}');"),
      text={"c": "This program should read a name and an age and print `<name> is <age>`. It prints a strange character instead of the age. Fix it.",
            "cpp": "This program should read a name and an age and print `<name> is <age>`. It prints a strange character instead of the age. Fix it.",
            "java": "This program should read a name and an age and print `<name> is <age>`. It does not compile. Fix it.",
            "javascript": "This program should read a name and an age and print `<name> is <age>`. It prints the names of the variables instead of their values. Fix it."},
      hints={"c": ["%c prints one char; the char with code 20 is not the number 20.", "Whole numbers print with %d."], "cpp": ["Adding a number to a string adds one char with that code.", "Turn age into text with to_string(age)."],
             "java": ["sc.next() gives a String, and a String cannot go into an int.", "Turn it into a number with Integer.parseInt, or read it with sc.nextInt()."],
             "javascript": ["${...} only works inside backticks.", "Use backticks ` instead of single quotes."]},
      mistake={"c": "Printing age with %s, which treats the number as a text and can crash.", "cpp": "Writing \" is \" + age, which still adds one char.",
               "java": "Making age a String, which compiles but cannot be used for maths.", "javascript": "Using double quotes, which also prints the names of the variables."},
      notes={"java": "This version reads the age with sc.next() and turns it into a number with Integer.parseInt."}),
    Q("w:w", 'int count = 0;\nfor (int i = 0; w[i] != \'\\0\'; i++) {\n    if (tolower(w[i]) == \'a\') {\n        count++;\n    }\n}\nprintf("%d\\n", count);',
      "int count = 0;\nfor (char ch : w) {\n    if (tolower(ch) == 'a') {\n        count++;\n    }\n}\ncout << count << endl;",
      "int count = 0;\nfor (char ch : w.toLowerCase().toCharArray()) {\n    if (ch == 'a') {\n        count++;\n    }\n}\nSystem.out.println(count);",
      'let count = 0;\nfor (const ch of w.toLowerCase()) {\n    if (ch === "a") {\n        count++;\n    }\n}\nconsole.log(count);',
      start=('int count = 0;\nfor (int i = 0; w[i] != \'\\0\'; i++) {\n    if (w[i] == \'a\') {\n        count++;\n    }\n}\nprintf("%d\\n", count);',
             "int count = 0;\nfor (char ch : w) {\n    if (ch == 'a') {\n        count++;\n    }\n}\ncout << count << endl;",
             "int count = 0;\nfor (char ch : w.toCharArray()) {\n    if (ch == 'a') {\n        count++;\n    }\n}\nSystem.out.println(count);",
             'let count = 0;\nfor (const ch of w) {\n    if (ch === "a") {\n        count++;\n    }\n}\nconsole.log(count);'),
      hints={"*": ["Comparing chars is case-sensitive: 'A' is not 'a'.", "Turn each char to small letters first."], "java": ["Comparing chars is case-sensitive: 'A' is not 'a'.", "Turn the word to small letters first."],
             "javascript": ["Comparing text is case-sensitive: \"A\" is not \"a\".", "Turn the word to small letters first."]},
      mistake="Lowering only the \"a\", which is already small."),
    Q("l:s", r'''for (int i = 0; s[i] != '\0'; i++) {
    if (strncmp(s + i, "bad", 3) == 0) {
        printf("good");
        i += 2;
    } else {
        printf("%c", s[i]);
    }
}
printf("\n");''', r'''size_t at = s.find("bad");
while (at != string::npos) {
    s.replace(at, 3, "good");
    at = s.find("bad", at + 4);
}
cout << s << endl;''', r'''System.out.println(s.replace("bad", "good"));''', r'''console.log(s.replaceAll("bad", "good"));''',
      start=('printf("%s\\n", s);', "cout << s << endl;", "System.out.println(s);", "console.log(s);"),
      hints={"c": ["strncmp(s + i, \"bad\", 3) == 0 is true when bad starts at position i.", "Then print good and skip the other two letters of bad."],
             "cpp": ["s.find(\"bad\") gives the position of bad, or string::npos.", "s.replace(at, 3, \"good\") swaps the 3 letters at that position for good; repeat until there are no more."],
             "java": ["replace(old, new) returns a new String.", "It replaces every match, not just the first."], "javascript": ["replaceAll(old, new) returns new text.", "replace without All changes only the first match."]},
      mistake={"*": "Swapping the two words, so good becomes bad.", "javascript": "Using replace, which changes only the first bad."},
      notes={"c": "C has no replace for texts, so this prints the line char by char and prints good wherever bad starts.",
             "cpp": "string has no replace-all, so a loop finds each bad and replaces it."}),
    Q("w:w", 'for (int i = strlen(w) - 1; i >= 0; i--) {\n    printf("%c", w[i]);\n}\nprintf("\\n");', "reverse(w.begin(), w.end());\ncout << w << endl;",
      "System.out.println(new StringBuilder(w).reverse().toString());", 'console.log(w.split("").reverse().join(""));',
      start=('printf("%s\\n", w);', "cout << w << endl;", "System.out.println(w);", "console.log(w);"),
      text={"c": "This program prints the word it reads. Change it to print the word backwards, with a loop that goes from the last position to 0.",
            "cpp": "This program prints the word it reads. Change it to print the word backwards, using reverse from <algorithm>.",
            "java": "This program prints the word it reads. Change it to print the word backwards, using a StringBuilder and its reverse().",
            "javascript": "This program prints the word it reads. Change it to print the word backwards, by splitting it into letters, reversing them and joining them again."},
      hints={"c": ["Start at strlen(w) - 1 and count down with i--.", "Print each char with %c, then one new line."], "cpp": ["reverse(w.begin(), w.end()) turns the string around in place.", "Then print w."],
             "java": ["new StringBuilder(w).reverse() gives the reversed text.", "toString() turns it back into a String."],
             "javascript": ["w.split(\"\") gives an array of letters.", "reverse() turns the array around and join(\"\") makes text again."]},
      mistake={"*": "Printing only the last letter instead of all of them backwards."}),
    Q("w:w", 'w[0] = toupper(w[0]);\nfor (int i = 1; w[i] != \'\\0\'; i++) {\n    w[i] = tolower(w[i]);\n}\nprintf("%s\\n", w);',
      "w[0] = toupper(w[0]);\nfor (int i = 1; i < (int) w.size(); i++) {\n    w[i] = tolower(w[i]);\n}\ncout << w << endl;",
      "System.out.println(w.substring(0, 1).toUpperCase() + w.substring(1).toLowerCase());", "console.log(w[0].toUpperCase() + w.slice(1).toLowerCase());",
      start=(LOOPUP["c"].format("w") + '\nprintf("%s\\n", w);', LOOPUP["cpp"].format("w") + "\ncout << w << endl;", "System.out.println(w.toUpperCase());", "console.log(w.toUpperCase());"),
      text="This program prints the word in capitals. Change it so only the first letter is a capital and the rest are small, without a ready-made function for it.",
      hints={"c": ["Make w[0] a capital and every char from position 1 small.", "The loop for the small letters starts at i = 1."],
             "cpp": ["Make w[0] a capital and every char from position 1 small.", "The loop for the small letters starts at i = 1."],
             "java": ["Split the word into the first letter, substring(0, 1), and the rest, substring(1).", "Upper the first part, lower the rest, then join with +."],
             "javascript": ["Split the word into the first letter, w[0], and the rest, w.slice(1).", "Upper the first part, lower the rest, then join with +."]},
      mistake="Changing the second letter (position 1) into a capital instead of the first."),
    Q("w:first w:last", 'printf("%c.%c.\\n", toupper(first[0]), toupper(last[0]));', "cout << (char) toupper(first[0]) << \".\" << (char) toupper(last[0]) << \".\" << endl;",
      'System.out.println(Character.toUpperCase(first.charAt(0)) + "." + Character.toUpperCase(last.charAt(0)) + ".");',
      'console.log(first[0].toUpperCase() + "." + last[0].toUpperCase() + ".");',
      hints={"c": ["The initial is position 0 of each name.", "printf(\"%c.%c.\") prints two chars, each with a dot."], "cpp": ["The initial is position 0 of each name.", "toupper gives a number, so (char) turns it back into a char for cout."],
             "*": ["The initial is position 0 of each name.", "Join the parts with + and \".\"."]},
      mistake={"*": "Forgetting the last dot.", "cpp": "Leaving out (char), which prints the code of the letter, like 65, instead of A."}),
    P4("l:s", r'''int count = 0;
FOREACH(ch, s) {
    if (INSTR("aeiouAEIOU", ch)) {
        count++;
    }
}
sayn(count);''', hints=["Check each character against both small and capital vowels.", "Count it when it is one of \"aeiouAEIOU\"."]),
    Q("w:w", r'''int n = strlen(w);
int same = 1;
for (int i = 0; i < n; i++) {
    if (tolower(w[i]) != tolower(w[n - 1 - i])) {
        same = 0;
    }
}
printf(same ? "Yes\n" : "No\n");''', r'''for (char &ch : w) {
    ch = tolower(ch);
}
string rev = w;
reverse(rev.begin(), rev.end());
if (w == rev) {
    cout << "Yes" << endl;
} else {
    cout << "No" << endl;
}''', r'''w = w.toLowerCase();
String rev = new StringBuilder(w).reverse().toString();
if (w.equals(rev)) {
    System.out.println("Yes");
} else {
    System.out.println("No");
}''', r'''w = w.toLowerCase();
const rev = w.split("").reverse().join("");
if (w === rev) {
    console.log("Yes");
} else {
    console.log("No");
}''', mut=("w",),
      hints={"c": ["Compare position i with position n - 1 - i.", "Lower both chars with tolower before comparing."], "cpp": ["Lower the word, then make a reversed copy with reverse.", "Compare the word with its reverse."],
             "java": ["Lower the word, then reverse it with a StringBuilder.", "Compare the two with equals."], "javascript": ["Lower the word, then reverse it with split, reverse and join.", "Compare the two with ===."]},
      mistake="Lowering only one side of the comparison.", notes={"c": "printf(same ? \"Yes\\n\" : \"No\\n\") picks one of the two texts: a ? b : c is b when a is true, else c."}),
    Q("", 'int count = 0;\nchar w[100];\nwhile (scanf("%99s", w) == 1) {\n    count++;\n}\nprintf("%d\\n", count);', 'int count = 0;\nstring w;\nwhile (cin >> w) {\n    count++;\n}\ncout << count << endl;',
      'Scanner sc = new Scanner(System.in);\nString line = sc.nextLine().trim();\nSystem.out.println(line.split("\\\\s+").length);',
      'const lines = require("fs").readFileSync(0, "utf8").split("\\n");\nconsole.log(lines[0].trim().split(/\\s+/).length);',
      hints={"c": ["scanf(\"%99s\") reads one word and skips any spaces before it.", "Count how many words it reads before there are no more."], "cpp": ["cin >> w reads one word and skips any spaces before it.", "Count how many words it reads."],
             "java": ["trim() removes the spaces at the ends.", "split(\"\\\\s+\") splits on one or more spaces."], "javascript": ["trim() removes the spaces at the ends.", "split(/\\s+/) splits on one or more spaces."]},
      mistake={"*": "Counting spaces, which goes wrong when there are several spaces in a row.", "java": "Using split(\" \"), which gives empty pieces when there are several spaces.",
               "javascript": "Using split(\" \"), which gives empty pieces when there are several spaces."}),
    Q("w:w c:ch", 'char *at = strchr(w, ch);\nif (at == NULL) {\n    printf("-1\\n");\n} else {\n    printf("%d\\n", (int) (at - w));\n}',
      'size_t at = w.find(ch);\nif (at == string::npos) {\n    cout << -1 << endl;\n} else {\n    cout << at << endl;\n}', "System.out.println(w.indexOf(ch));", "console.log(w.indexOf(ch));",
      text={"c": "Read a word and a letter on two lines. Print the position of the first time the letter appears using strchr, or `-1` if it is not there.",
            "cpp": "Read a word and a letter on two lines. Print the position of the first time the letter appears using find, or `-1` if it is not there.",
            "java": "Read a word and a letter on two lines. Print the position of the first time the letter appears using indexOf, or `-1` if it is not there.",
            "javascript": "Read a word and a letter on two lines. Print the position of the first time the letter appears using indexOf, or `-1` if it is not there."},
      hints={"c": ["strchr(w, ch) gives a pointer to the first ch, or NULL.", "The pointer minus w is the position."], "cpp": ["w.find(ch) gives the position, or string::npos.", "Print -1 yourself when it is npos."],
             "*": ["indexOf gives the position, or -1.", "Positions start at 0."]},
      mistake={"c": "Printing the pointer itself instead of its distance from w.", "cpp": "Printing npos as it is, which is a huge number, not -1.", "*": "Adding 1 to the position. Positions start at 0."}),
    Q("w:w", 'printf("%c\\n", w[strlen(w) / 2]);', "cout << w[w.size() / 2] << endl;", "System.out.println(w.charAt(w.length() / 2));", "console.log(w[Math.floor(w.length / 2)]);",
      hints={"*": ["The middle position is the length divided by 2.", "With whole numbers, / already drops the half."], "javascript": ["The middle position is the length divided by 2.", "Math.floor drops the half so the position is a whole number."]},
      mistake={"*": "Adding 1 to the middle position. Positions start at 0.", "javascript": "Using w.length / 2 as it is, which can be 2.5, and there is no position 2.5."}),
    Q("l:s", 'for (int i = 0; s[i] != \'\\0\'; i++) {\n    if (s[i] != \' \') {\n        printf("%c", s[i]);\n    }\n}\nprintf("\\n");',
      'string out = "";\nfor (char ch : s) {\n    if (ch != \' \') {\n        out += ch;\n    }\n}\ncout << out << endl;', 'System.out.println(s.replace(" ", ""));', 'console.log(s.replaceAll(" ", ""));',
      hints={"c": ["Go through the line char by char.", "Print every char that is not ' '."], "cpp": ["Go through the line char by char.", "Add every char that is not ' ' to a new string."],
             "java": ["Replace each space with nothing.", "replace(\" \", \"\")"], "javascript": ["Replace each space with nothing.", "replaceAll(\" \", \"\")"]},
      mistake={"*": "Skipping only the spaces at the ends.", "java": "Using trim(), which removes spaces only at the ends.", "javascript": "Using trim(), which removes spaces only at the ends."}),
    Q("w:e", 'char *at = strchr(e, \'@\');\n*at = \'\\0\';\nprintf("%s\\n", e);\nprintf("%s\\n", at + 1);',
      'size_t at = e.find("@");\ncout << e.substr(0, at) << endl;\ncout << e.substr(at + 1) << endl;', 'int at = e.indexOf("@");\nSystem.out.println(e.substring(0, at));\nSystem.out.println(e.substring(at + 1));',
      'const at = e.indexOf("@");\nconsole.log(e.slice(0, at));\nconsole.log(e.slice(at + 1));',
      hints={"c": ["strchr(e, '@') gives a pointer to the @.", "Put '\\0' there to end the user name; the domain starts one after it."], "*": ["Find the position of @.", "Take the piece before it and the piece after it."]},
      mistake="Starting the domain at the @ instead of one after it, which keeps the @ in the domain."),
    Q("l:s", r'''for (int i = 0; s[i] != '\0'; i++) {
    if (isupper(s[i])) {
        s[i] = tolower(s[i]);
    } else if (islower(s[i])) {
        s[i] = toupper(s[i]);
    }
}
printf("%s\n", s);''', r'''for (char &ch : s) {
    if (isupper(ch)) {
        ch = tolower(ch);
    } else if (islower(ch)) {
        ch = toupper(ch);
    }
}
cout << s << endl;''', r'''String out = "";
for (char ch : s.toCharArray()) {
    if (Character.isUpperCase(ch)) {
        out += Character.toLowerCase(ch);
    } else if (Character.isLowerCase(ch)) {
        out += Character.toUpperCase(ch);
    } else {
        out += ch;
    }
}
System.out.println(out);''', r'''let out = "";
for (const ch of s) {
    if (ch >= "A" && ch <= "Z") {
        out += ch.toLowerCase();
    } else if (ch >= "a" && ch <= "z") {
        out += ch.toUpperCase();
    } else {
        out += ch;
    }
}
console.log(out);''', text="Read a line and print it with small letters turned to capitals and capitals turned to small, other characters unchanged. Use a loop, not a ready-made function.",
      hints={"c": ["isupper(ch) and islower(ch) test one char.", "Change each char in place."], "cpp": ["isupper(ch) and islower(ch) test one char.", "for (char &ch : s) lets the loop change each char."],
             "java": ["Character.isUpperCase(ch) and Character.isLowerCase(ch) test one char.", "Build a new String one char at a time."],
             "javascript": ["ch >= \"A\" && ch <= \"Z\" is true for a capital letter.", "Build new text one character at a time."]},
      mistake="Using two ifs instead of if / else if, which turns a letter back again."),
    P4("w:p", r'''for (int i = 0; i < LEN(p); i++) {
    if (i < LEN(p) - 4) {
        saw("*");
    } else {
        sawf("%c", AT(p, i));
    }
}
say("");''', hints=["The last 4 digits are at positions length - 4 to length - 1.", "Print a * for every position before them."], mistake="Hiding the last 4 digits instead of the first ones."),
    P4("", r'''STR best = "";
READWORDS(w) {
    if (LEN(w) > LEN(best)) {
        SET(best, w);
    }
}
sayf("%s %d", best, LEN(best));''', hints=["Keep the best word so far.", "Use > so ties keep the earlier word."]),
    P4("w:w", r'''for (int i = 0; i < LEN(w); i++) {
    bool before = false;
    for (int j = 0; j < i; j++) {
        if (AT(w, j) == AT(w, i)) {
            before = true;
        }
    }
    if (!before) {
        int count = 0;
        for (int j = 0; j < LEN(w); j++) {
            if (AT(w, j) == AT(w, i)) {
                count++;
            }
        }
        sayf("%c %d", AT(w, i), count);
    }
}''', hints=["A letter is new if it does not appear at any earlier position.", "For each new letter, count it over the whole word."]),
    Q("w:w i:k", r'''for (int i = 0; w[i] != '\0'; i++) {
    w[i] = (w[i] - 'a' + k) % 26 + 'a';
}
printf("%s\n", w);''', r'''for (char &ch : w) {
    ch = (ch - 'a' + k) % 26 + 'a';
}
cout << w << endl;''', r'''String out = "";
for (char ch : w.toCharArray()) {
    out += (char) ((ch - 'a' + k) % 26 + 'a');
}
System.out.println(out);''', r'''let out = "";
for (const ch of w) {
    out += String.fromCharCode((ch.charCodeAt(0) - 97 + k) % 26 + 97);
}
console.log(out);''',
      text={"*": "Read a word in small letters and a whole number k on two lines. Shift every letter k places forward in the alphabet, wrapping from z to a, and print the result. Work with the codes of the chars: ch - 'a' is 0 for a and 25 for z.",
            "javascript": "Read a word in small letters and a whole number k on two lines. Shift every letter k places forward in the alphabet, wrapping from z to a, and print the result. Use charCodeAt and String.fromCharCode (the code of a is 97)."},
      hints={"*": ["ch - 'a' gives 0 to 25.", "Add k, take % 26, and add 'a' back."], "javascript": ["ch.charCodeAt(0) - 97 gives 0 to 25.", "Add k, take % 26, add 97 back and turn it into a letter with String.fromCharCode."]},
      notes={"java": "Maths on chars gives an int, so (char) turns the code back into a char."}),
    Q("w:a w:b", r'''int count[26] = {0};
for (int i = 0; a[i] != '\0'; i++) {
    count[tolower(a[i]) - 'a']++;
}
for (int i = 0; b[i] != '\0'; i++) {
    count[tolower(b[i]) - 'a']--;
}
int same = 1;
for (int i = 0; i < 26; i++) {
    if (count[i] != 0) {
        same = 0;
    }
}
printf(same ? "Yes\n" : "No\n");''', r'''for (char &ch : a) {
    ch = tolower(ch);
}
for (char &ch : b) {
    ch = tolower(ch);
}
sort(a.begin(), a.end());
sort(b.begin(), b.end());
if (a == b) {
    cout << "Yes" << endl;
} else {
    cout << "No" << endl;
}''', r'''char[] x = a.toLowerCase().toCharArray();
char[] y = b.toLowerCase().toCharArray();
Arrays.sort(x);
Arrays.sort(y);
if (Arrays.equals(x, y)) {
    System.out.println("Yes");
} else {
    System.out.println("No");
}''', r'''const x = a.toLowerCase().split("").sort().join("");
const y = b.toLowerCase().split("").sort().join("");
if (x === y) {
    console.log("Yes");
} else {
    console.log("No");
}''', hints={"c": ["Count each letter of a up and each letter of b down in an array of 26.", "If every count ends at 0, the words use the same letters."],
             "cpp": ["Sorting the letters puts them in the same order.", "sort(a.begin(), a.end()) sorts the letters of a."],
             "java": ["Sorting the letters puts them in the same order.", "Arrays.sort sorts a char array and Arrays.equals compares two."],
             "javascript": ["Sorting the letters puts them in the same order.", "split(\"\"), sort() and join(\"\") give the letters in order."]},
      mistake="Comparing only the lengths, which says Yes for any two words of the same length.",
      notes={"c": "Instead of sorting, this counts the letters: count[0] is for a, count[1] for b, and so on."}),
    P4("w:w", r'''int i = 0;
while (i < LEN(w)) {
    int j = i;
    while (j < LEN(w) && AT(w, j) == AT(w, i)) {
        j++;
    }
    sawf("%c%d", AT(w, i), j - i);
    i = j;
}
say("");''', hints=["Find where each run of the same letter ends.", "The run length is the end position minus the start; print the letter and the length."]),
]
