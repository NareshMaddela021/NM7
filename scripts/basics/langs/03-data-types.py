from kit import CPP, JAVA, JS, C, X, bug, predict

LEARN = {
    "c": [
        "Every variable has a type, written before its name: int (whole numbers), double (numbers with a point), char (one character) and bool (true or false, from <stdbool.h>).",
        "Text is an array of char: char name[] = \"Nm7\";. A single char uses single quotes: 'A'.",
        "printf needs the right code for each type: %d for int, %f for double (%.2f for 2 digits), %c for char, %s for text.",
        "Dividing two ints gives an int: 7 / 2 is 3. Write 7 / 2.0 to get 3.5.",
        "sizeof(x) tells you how many bytes x takes, for example 4 for an int.",
    ],
    "cpp": [
        "Every variable has a type, written before its name: int (whole numbers), double (numbers with a point), char (one character), bool (true or false) and string (text).",
        "A single char uses single quotes, 'A'; a string uses double quotes, \"Nm7\".",
        "Dividing two ints gives an int: 7 / 2 is 3. Write 7 / 2.0 to get 3.5.",
        "cout prints a bool as 1 or 0; after cout << boolalpha it prints true or false.",
        "sizeof(x) tells you how many bytes x takes, for example 4 for an int.",
    ],
    "java": [
        "Every variable has a type, written before its name: int (whole numbers), double (numbers with a point), char (one character), boolean (true or false) and String (text).",
        "A char uses single quotes, 'A'; a String uses double quotes, \"Nm7\".",
        "Dividing two ints gives an int: 7 / 2 is 3. Write 7 / 2.0 to get 3.5.",
        "+ with a String joins: \"5\" + 5 is \"55\". With two numbers it adds.",
        "null means a String (or other object) variable holds nothing yet.",
    ],
    "javascript": [
        "Every value has a type: number (7 and 2.5 are both numbers), string (text in quotes), boolean (true or false).",
        "typeof x tells you the type of x as text: typeof 7 is \"number\".",
        "\"7\" in quotes is text: \"7\" + \"1\" gives \"71\", but 7 + 1 gives 8.",
        "Dividing gives the exact answer: 7 / 2 is 3.5. console.log(3.0) prints 3; toFixed(1) prints 3.0.",
        "null means 'no value'; a variable that was never given one is undefined.",
    ],
}
EXAMPLE = {
    "c": C(r'''
int count = 10;
double price = 3.5;
char grade = 'A';
bool open = true;
printf("%d %.1f %c %d\n", count, price, grade, open);
printf("%d %.1f\n", 7 / 2, 7 / 2.0);
'''),
    "cpp": CPP(r'''
int count = 10;
double price = 3.5;
char grade = 'A';
bool open = true;
string name = "Nm7";
cout << count << " " << price << " " << grade << " " << open << " " << name << endl;
cout << 7 / 2 << " " << 7 / 2.0 << endl;
'''),
    "java": JAVA(r'''
int count = 10;
double price = 3.5;
char grade = 'A';
boolean open = true;
String name = "Nm7";
System.out.println(count + " " + price + " " + grade + " " + open + " " + name);
System.out.println(7 / 2 + " " + 7 / 2.0);
'''),
    "javascript": JS(r'''
console.log(typeof 10);
console.log(typeof 3.5);
console.log(typeof "hi");
console.log(typeof true);
console.log("7" + "1", 7 + 1);
'''),
}
CHECKPOINT = {
    "c": [
        predict("What does this print?", C(r'''printf("%d\n", 7 / 2);'''), ["3.5", "3", "4", "3.0"], 1, "Both numbers are ints, so the part after the point is dropped."),
        predict("What does this print?", C(r'''printf("%.1f\n", 7 / 2.0);'''), ["3", "3.5", "4.0", "3.50"], 1, "2.0 is a double, so the division keeps the point; %.1f shows one digit after it."),
        predict("What does this print?", C(r'''char c = 'A';
printf("%d\n", c);'''), ["A", "65", "'A'", "An error"], 1, "A char is stored as a number. %d prints that number: 65 for A."),
        bug("This should print 3.9. Why does it print 3?", C(r'''int n = 3.9;
printf("%d\n", n);'''), ["An int cannot keep the part after the point", "printf cannot print numbers", "3.9 needs quotes", "The semicolon is missing"], 0,
            "n is an int, so 3.9 is cut to 3. Use double n = 3.9; and %.1f."),
        bug("Which line has the bug?", C(r'''char letter = "B";
printf("%c\n", letter);'''), ["Line 4", "Line 5", "Both lines", "No bug"], 0, "One char uses single quotes: 'B'. \"B\" is text."),
    ],
    "cpp": [
        predict("What does this print?", CPP(r'''cout << 7 / 2 << endl;'''), ["3.5", "3", "4", "3.0"], 1, "Both numbers are ints, so the part after the point is dropped."),
        predict("What does this print?", CPP(r'''cout << 7 / 2.0 << endl;'''), ["3", "3.5", "4", "3.50"], 1, "2.0 is a double, so the division keeps the point."),
        predict("What does this print?", CPP(r'''char c = 'A';
cout << c + 1 << endl;'''), ["B", "66", "A1", "An error"], 1, "A char is stored as a number (65 for A). c + 1 is the number 66."),
        bug("This should print 3.9. Why does it print 3?", CPP(r'''int n = 3.9;
cout << n << endl;'''), ["An int cannot keep the part after the point", "cout cannot print numbers", "3.9 needs quotes", "endl is wrong"], 0,
            "n is an int, so 3.9 is cut to 3. Use double n = 3.9;."),
        bug("Which line has the bug?", CPP(r'''string s = 'Hi';
cout << s << endl;'''), ["Line 5", "Line 6", "Both lines", "No bug"], 0, "Single quotes are for one char. Text uses double quotes: \"Hi\"."),
    ],
    "java": [
        predict("What does this print?", JAVA(r'''System.out.println(7 / 2);'''), ["3.5", "3", "4", "3.0"], 1, "Both numbers are ints, so the part after the point is dropped."),
        predict("What does this print?", JAVA(r'''System.out.println(7 / 2.0);'''), ["3", "3.5", "4.0", "3.50"], 1, "2.0 is a double, so the division keeps the point."),
        predict("What does this print?", JAVA(r'''System.out.println("5" + 5);'''), ["10", "55", "5 5", "An error"], 1, "With a String on one side, + joins: 55."),
        bug("Why does this not compile?", JAVA(r'''int n = 3.9;
System.out.println(n);'''), ["A double cannot be stored in an int without a cast", "println cannot print numbers", "3.9 needs quotes", "n is a reserved word"], 0,
            "Java refuses to lose the .9 silently. Use double n = 3.9;."),
        bug("Which line has the bug?", JAVA(r'''String s = 'Hi';
System.out.println(s);'''), ["Line 3", "Line 4", "Both lines", "No bug"], 0, "Single quotes are for one char. A String uses double quotes: \"Hi\"."),
    ],
    "javascript": [
        predict("What does this print?", JS(r'''console.log("5" + 5);'''), ["10", "55", "5 5", "An error"], 1, "With text on one side, + joins: 55."),
        predict("What does this print?", JS(r'''console.log("5" * 2);'''), ["55", "10", "52", "An error"], 1, "* only works on numbers, so \"5\" is turned into 5 first."),
        predict("What does this print?", JS(r'''console.log(typeof 3.5);'''), ["float", "number", "double", "string"], 1, "JavaScript has one type for all numbers: number."),
        bug("This should print true. Which line has the bug?", JS(r'''let done = True;
console.log(done);'''), ["Line 1", "Line 2", "Both lines", "No bug"], 0, "The boolean values are true and false in small letters."),
        bug("Why does this stop with an error?", JS(r'''const x = 5;
x = 6;
console.log(x);'''), ["x was made with const, so it cannot be given a new value", "6 is too big", "console.log needs text", "x needs quotes"], 0,
            "Use let for a value that changes."),
    ],
}

DIV_HINTS = {
    "c": ["10 / 4.0 is 2.5. With 10 / 4 (two ints) C gives 2.", "%.1f prints one digit after the point, so 3.0."],
    "cpp": ["10 / 4.0 is 2.5. With 10 / 4 (two ints) C++ gives 2.", "fixed << setprecision(1) prints one digit after the point, so 3.0."],
    "java": ["10 / 4.0 is 2.5. With 10 / 4 (two ints) Java gives 2.", "A double is printed with its point, so 9 / 3.0 prints 3.0."],
    "javascript": ["10 / 4 is 2.5.", "9 / 3 is the number 3; toFixed(1) shows it as 3.0."],
}

PROBLEMS = [
    X(C(r'''int whole = 42;
double price = 9.75;
char word[] = "Nm7";
bool ready = true;
printf("int %d\n", whole);
printf("double %.2f\n", price);
printf("text %s\n", word);
printf("bool %d\n", ready);'''),
      CPP(r'''int whole = 42;
double price = 9.75;
string word = "Nm7";
bool ready = true;
cout << "int " << whole << endl;
cout << "double " << price << endl;
cout << "string " << word << endl;
cout << "bool " << ready << endl;'''),
      JAVA(r'''int whole = 42;
double price = 9.75;
String word = "Nm7";
boolean ready = true;
System.out.println("int " + whole);
System.out.println("double " + price);
System.out.println("String " + word);
System.out.println("boolean " + ready);'''),
      JS(r'''console.log(typeof 42);
console.log(typeof 9.75);
console.log(typeof "Nm7");
console.log(typeof true);'''),
      text={"c": "Type this program. It keeps a value of each main type in its own variable and prints it with the right printf code.",
            "cpp": "Type this program. It keeps a value of each main type in its own variable and prints it.",
            "java": "Type this program. It keeps a value of each main type in its own variable and prints it.",
            "javascript": "Type this program. It prints the type of four values."},
      hints={"c": ["The type comes before each name: int, double, char[], bool.", "%d for int and bool, %.2f for double, %s for text."],
             "cpp": ["The type comes before each name: int, double, string, bool.", "cout prints the bool true as 1."],
             "java": ["The type comes before each name: int, double, String, boolean.", "String and System start with a capital letter."],
             "javascript": ["typeof goes before the value: typeof 42.", "Notice that 42 and 9.75 are both numbers."]},
      mistake={"c": "Printing the double with %d. Each type needs its own printf code.", "cpp": "Writing String with a capital S. In C++ it is string.",
               "java": "Writing string in small letters. In Java it is String.", "javascript": "Expecting int or float. JavaScript has one type for all numbers."},
      own=True),
    X(C(r'''char text[10] = "12";
strcat(text, "3");
printf("%s\n", text);
printf("%d\n", 12 + 3);'''), CPP(r'''string a = "12";
cout << a + "3" << endl;
cout << 12 + 3 << endl;'''), JAVA(r'''System.out.println("12" + "3");
System.out.println(12 + 3);'''), JS(r'''console.log("12" + "3");
console.log(12 + 3);'''),
      hints={"c": ["strcat adds the second text to the end of the first.", "The second line adds two numbers."],
             "*": ["The first line joins two pieces of text.", "The second line adds two numbers."]},
      notes={"c": "C cannot join text with +. strcat from <string.h> adds one text to the end of another (the array must be big enough)."}),
    X(C(r'''printf("%.1f\n", 10 / 4.0);
printf("%.1f\n", 9 / 3.0);'''), CPP(r'''cout << fixed << setprecision(1);
cout << 10 / 4.0 << endl;
cout << 9 / 3.0 << endl;'''), JAVA(r'''System.out.println(10 / 4.0);
System.out.println(9 / 3.0);'''), JS(r'''console.log(10 / 4);
console.log((9 / 3).toFixed(1));'''),
      text={"c": "Type this program. Dividing by a number with a point (a double) gives a double, and %.1f shows it with one digit after the point.",
            "cpp": "Type this program. Dividing by a number with a point (a double) gives a double; fixed and setprecision(1) show one digit after the point.",
            "java": "Type this program. Dividing by a number with a point (a double) gives a double, which is printed with its point.",
            "javascript": "Type this program. Division gives the exact answer; toFixed(1) shows a number with one digit after the point."},
      hints=DIV_HINTS,
      mistake={"c": "Writing 10 / 4 with two ints. That gives 2, not 2.5.", "cpp": "Writing 10 / 4 with two ints. That gives 2, not 2.5.",
               "java": "Writing 10 / 4 with two ints. That gives 2, not 2.5.", "javascript": "Expecting console.log(9 / 3) to print 3.0. It prints 3."}),
    X(C(r'''bool isOpen = true;
printf("%s\n", isOpen ? "true" : "false");'''), CPP(r'''bool isOpen = true;
cout << boolalpha << isOpen << endl;'''), JAVA(r'''boolean isOpen = true;
System.out.println(isOpen);'''), JS(r'''const isOpen = true;
console.log(isOpen);'''),
      start=[("= true;", "= True;")],
      text={"c": "This program should print `true`, but it does not compile. Fix it.", "cpp": "This program should print `true`, but it does not compile. Fix it.",
            "java": "This program should print `true`, but it does not compile. Fix it.", "javascript": "This program should print `true`, but it stops with an error. Fix it."},
      hints=["The error says a name is not known.", "The bool values are written in small letters."],
      mistake="Putting \"true\" in quotes. That makes it text, not a bool value.", own=True,
      notes={"c": "printf has no code for bool. isOpen ? \"true\" : \"false\" picks the text to print.", "cpp": "boolalpha makes cout print true and false instead of 1 and 0."}),
    X(C(r'''int score = 90;
printf("Score: %d\n", score);'''), CPP(r'''int score = 90;
cout << "Score: " << score << endl;'''), JAVA(r'''int score = 90;
System.out.println("Score: " + score);'''), JS(r'''const score = 90;
console.log("Score: " + score);'''),
      start=[("Score: ", "Score:")],
      text="This program should print `Score: 90`, but its output is not quite right. Fix the line that prints.",
      hints=["Compare the output with the expected output, character by character.", "A space is missing after the colon."],
      mistake="Adding the space before the colon instead of after it."),
    X(C(r'''double n = 7.0;
printf("%.1f\n", n);'''), CPP(r'''double n = 7.0;
cout << fixed << setprecision(1) << n << endl;'''), JAVA(r'''double n = 7.0;
System.out.println(n);'''), JS(r'''const n = 7;
console.log(n.toFixed(1));'''),
      start={"c": C(r'''int n = 7;
printf("%d\n", n);'''), "cpp": CPP(r'''int n = 7;
cout << n << endl;'''), "java": JAVA(r'''int n = 7;
System.out.println(n);'''), "javascript": JS(r'''const n = 7;
console.log(n);''')},
      text={"*": "This program prints `7`. Change it so that n is a double and the program prints `7.0`.",
            "javascript": "This program prints `7`. Change it so that it prints `7.0` (one digit after the point)."},
      hints={"c": ["Make n a double instead of an int.", "Print it with %.1f for one digit after the point."],
             "cpp": ["Make n a double instead of an int.", "cout << fixed << setprecision(1) shows one digit after the point."],
             "java": ["Make n a double: double n = 7.0;", "Java prints a double with its point."],
             "javascript": ["JavaScript prints the number 7.0 as 7.", "n.toFixed(1) gives the text 7.0."]},
      mistake="Printing the text \"7.0\" directly. The task is to change the number."),
    X(C(r'''double pi = 3.14;
printf("%zu\n", sizeof(pi));'''), CPP(r'''double pi = 3.14;
cout << sizeof(pi) << endl;'''), JAVA(r'''double pi = 3.14;
Object box = pi;
System.out.println(box.getClass().getSimpleName());'''), JS(r'''const pi = 3.14;
console.log(typeof pi);'''),
      text={"c": "Store `3.14` in a double variable `pi` and print how many bytes it takes, using `sizeof`. The output is `8`.",
            "cpp": "Store `3.14` in a double variable `pi` and print how many bytes it takes, using `sizeof`. The output is `8`.",
            "java": "Store `3.14` in a double variable `pi`, put it in an `Object` variable and print the name of its class with `getClass().getSimpleName()`. The output is `Double`.",
            "javascript": "Store `3.14` in a variable `pi` and print its type with `typeof`. The output is `number`."},
      hints={"c": ["Make the variable first: double pi = 3.14;", "sizeof gives a size_t; print it with %zu."],
             "cpp": ["Make the variable first: double pi = 3.14;", "cout << sizeof(pi) prints the number of bytes."],
             "java": ["Object box = pi; wraps the double in a Double object.", "box.getClass().getSimpleName() gives Double."],
             "javascript": ["Make the variable first.", "typeof pi gives the text number."]},
      mistake={"c": "Printing sizeof with %d. Use %zu for a size.", "cpp": "Printing pi itself instead of its size.",
               "java": "Calling getClass on the double directly; a plain double has no methods, so put it in an Object first.",
               "javascript": "Writing typeof(pi) is fine, but typeof \"pi\" with quotes gives string."},
      own=True),
    X(C(r'''int year = 2026;
char text[12];
sprintf(text, "%d", year);
printf("%zu\n", strlen(text));'''), CPP(r'''int year = 2026;
cout << to_string(year).length() << endl;'''), JAVA(r'''int year = 2026;
System.out.println(String.valueOf(year).length());'''), JS(r'''const year = 2026;
console.log(String(year).length);'''),
      text="Store the number `2026` in a variable. Turn it into text and print how many characters that text has. The output is `4`.",
      hints={"c": ["sprintf(text, \"%d\", year) writes the number into a char array.", "strlen(text) counts the characters."],
             "cpp": ["to_string(year) gives the text \"2026\".", ".length() counts its characters."],
             "java": ["String.valueOf(year) gives the text \"2026\".", ".length() counts its characters."],
             "javascript": ["String(year) gives the text \"2026\".", ".length counts its characters (no brackets)."]},
      mistake="Trying to count the characters of the number itself. A number has no length; turn it into text first."),
    X(C(r'''char a[] = "10";
char b[] = "3";
printf("%s%s\n", a, b);'''), CPP(r'''string a = "10";
string b = "3";
cout << a + b << endl;'''), JAVA(r'''String a = "10";
String b = "3";
System.out.println(a + b);'''), JS(r'''const a = "10";
const b = "3";
console.log(a + b);'''),
      start={"c": C(r'''int a = 10;
int b = 3;
printf("%d\n", a + b);'''), "cpp": CPP(r'''int a = 10;
int b = 3;
cout << a + b << endl;'''), "java": JAVA(r'''int a = 10;
int b = 3;
System.out.println(a + b);'''), "javascript": JS(r'''const a = 10;
const b = 3;
console.log(a + b);''')},
      hints={"c": ["Text values go inside quotes, in char arrays.", "printf(\"%s%s\\n\", a, b) prints one text right after the other."],
             "*": ["Text values go inside quotes (and the type becomes a text type).", "With text, + joins instead of adding."]},
      mistake="Printing \"103\" directly. The task is to change a and b into text."),
    X(C(r'''char *note = NULL;
printf("%s\n", note == NULL ? "NULL" : note);
printf("%d\n", note == NULL);'''), CPP(r'''string *note = nullptr;
cout << (note == nullptr ? "nullptr" : *note) << endl;
cout << boolalpha << (note == nullptr) << endl;'''), JAVA(r'''String note = null;
System.out.println(note);
System.out.println(note == null);'''), JS(r'''const note = null;
console.log(note);
console.log(note === null);'''),
      text={"c": "Make a pointer `note` that holds `NULL` (it points to nothing). Print `NULL` when it is NULL, and on the next line print the result of `note == NULL`. Output:\n\n```\nNULL\n1\n```",
            "cpp": "Make a pointer `note` that holds `nullptr` (it points to nothing). Print `nullptr` when it is nullptr, and on the next line print whether it is, with boolalpha. Output:\n\n```\nnullptr\ntrue\n```",
            "java": "Make a String variable `note` that holds `null`. Print `note`, and on the next line print whether it is null using `note == null`. Output:\n\n```\nnull\ntrue\n```",
            "javascript": "Make a variable `note` that holds `null`. Print `note`, and on the next line print whether it is null using `note === null`. Output:\n\n```\nnull\ntrue\n```"},
      hints={"c": ["char *note = NULL; makes a pointer to nothing.", "A comparison in C gives 1 for true."],
             "cpp": ["string *note = nullptr; makes a pointer to nothing.", "cout << boolalpha prints true instead of 1."],
             "java": ["null has no quotes and small letters.", "note == null gives true or false."],
             "javascript": ["null has no quotes and small letters.", "note === null gives true or false."]},
      mistake={"c": "Printing a NULL pointer with %s. Check for NULL first.", "cpp": "Printing *note when note is nullptr. Check first.",
               "java": "Writing note = \"null\". Then it is text, and note == null is false.", "javascript": "Writing note = \"null\". Then it is text, and note === null is false."},
      own=True),
    X(C(r'''printf("%zu %zu %zu\n", sizeof(int), sizeof(double), sizeof(char));'''),
      CPP(r'''cout << sizeof(int) << " " << sizeof(double) << " " << sizeof(char) << endl;'''),
      JAVA(r'''System.out.println(Integer.BYTES + " " + Double.BYTES + " " + Character.BYTES);'''),
      JS(r'''console.log(typeof 5, typeof "5", typeof true);'''),
      text={"c": "Print how many bytes an `int`, a `double` and a `char` take, on one line separated by spaces, using `sizeof`. The output is `4 8 1`.",
            "cpp": "Print how many bytes an `int`, a `double` and a `char` take, on one line separated by spaces, using `sizeof`. The output is `4 8 1`.",
            "java": "Print how many bytes an `int`, a `double` and a `char` take in Java, using `Integer.BYTES`, `Double.BYTES` and `Character.BYTES`, separated by spaces. The output is `4 8 2`.",
            "javascript": "Print the types of `5`, `\"5\"` and `true` on one line, separated by spaces, using `typeof`. The output is `number string boolean`."},
      hints={"c": ["sizeof(int) is the size of any int.", "Print all three with %zu in one printf."],
             "cpp": ["sizeof(int) is the size of any int.", "Put \" \" between the three values."],
             "java": ["Integer.BYTES is 4.", "A Java char takes 2 bytes, so Character.BYTES is 2."],
             "javascript": ["typeof 5 gives number.", "console.log with commas puts the spaces in."]},
      mistake={"c": "Expecting a char to take 4 bytes. A char is 1 byte.", "cpp": "Expecting a char to take 4 bytes. A char is 1 byte.",
               "java": "Adding the numbers: Integer.BYTES + Double.BYTES is 12. Join them with \" \".", "javascript": "Writing typeof(\"5\") without quotes inside, which gives number."},
      own=True),
    X(C(r'''double price = 17.75;
int whole = (int) price;
printf("%d\n", whole);
printf("%.2f\n", price - whole);'''), CPP(r'''double price = 17.75;
int whole = (int) price;
cout << whole << endl;
cout << fixed << setprecision(2) << price - whole << endl;'''), JAVA(r'''double price = 17.75;
int whole = (int) price;
System.out.println(whole);
System.out.printf("%.2f%n", price - whole);'''), JS(r'''const price = 17.75;
const whole = Math.trunc(price);
console.log(whole);
console.log((price - whole).toFixed(2));'''),
      text={"*": "Store `17.75` in `price`. Print the whole-number part (cast it to an int: `(int) price`) and, on the next line, the part that was cut off, with 2 digits after the point. Output:\n\n```\n17\n0.75\n```",
            "javascript": "Store `17.75` in `price`. Print the whole-number part using `Math.trunc(price)` and, on the next line, the part that was cut off, with 2 digits after the point. Output:\n\n```\n17\n0.75\n```"},
      hints={"*": ["(int) price cuts off everything after the point.", "price - whole is the part that was cut off; print it with 2 digits."],
             "javascript": ["Math.trunc cuts off everything after the point.", "(price - whole).toFixed(2) shows 2 digits."]},
      mistake="Expecting the cast to round up to 18. It always cuts the decimal part off.", own=True,
      notes={"java": "System.out.printf works like C's printf; %n is a new line.", "c": "(int) price is a cast: it turns the double into an int by cutting off the decimals."}),
]
