from kit import CPP, JAVA, JS, C, X, bug, predict

R = 'const lines = require("fs").readFileSync(0, "utf8").split("\\n");\n'

LEARN = {
    "c": [
        "scanf reads what the user types. scanf(\"%d\", &n); reads a whole number into n; note the & before the name.",
        "scanf(\"%lf\", &price); reads a double, and scanf(\"%49s\", name); reads one word into a char array (no & for an array).",
        "%s stops at the first space. To read a whole line with spaces, use fgets(line, sizeof line, stdin);.",
        "Each scanf reads the next value, whether it is on the same line or the next one.",
        "Here the tests type the input for you: the Testcase panel shows what your program will read.",
    ],
    "cpp": [
        "cin >> n; reads what the user types into n, as the type n has: int, double or string.",
        "cin >> a >> b; reads two values in a row, whether they are on one line or two.",
        "cin >> name; reads one word. getline(cin, line); reads a whole line, spaces and all.",
        "Here the tests type the input for you: the Testcase panel shows what your program will read.",
    ],
    "java": [
        "Make one reader at the start: Scanner sc = new Scanner(System.in); (it needs import java.util.Scanner;).",
        "sc.nextInt() reads a whole number, sc.nextDouble() a number with a point, sc.next() one word and sc.nextLine() the rest of the line.",
        "Each call reads the next value. After nextInt(), a nextLine() first gives the empty rest of that line.",
        "Here the tests type the input for you: the Testcase panel shows what your program will read.",
    ],
    "javascript": [
        "require(\"fs\").readFileSync(0, \"utf8\") reads everything the user typed, as one piece of text.",
        "Split it into lines: const lines = require(\"fs\").readFileSync(0, \"utf8\").split(\"\\n\"); then lines[0] is the first line.",
        "Input is always text. For a number, convert it: Number(lines[0]).",
        "Here the tests type the input for you: the Testcase panel shows each line your program will read.",
    ],
}
EXAMPLE = {
    "c": C(r'''
char name[50];
int age;
scanf("%49s", name);
scanf("%d", &age);
printf("Hello %s\n", name);
printf("In 5 years you will be %d\n", age + 5);
'''),
    "cpp": CPP(r'''
string name;
int age;
cin >> name >> age;
cout << "Hello " << name << endl;
cout << "In 5 years you will be " << age + 5 << endl;
'''),
    "java": JAVA(r'''
Scanner sc = new Scanner(System.in);
String name = sc.nextLine();
int age = sc.nextInt();
System.out.println("Hello " + name);
System.out.println("In 5 years you will be " + (age + 5));
'''),
    "javascript": JS(R + r'''
const name = lines[0];
const age = Number(lines[1]);
console.log("Hello", name);
console.log("In 5 years you will be", age + 5);
'''),
}
CHECKPOINT = {
    "c": [
        predict("What does this print?", C(r'''char text[] = "4";
int x = atoi(text);
printf("%d\n", x + x);'''), ["44", "8", "4", "An error"], 1, "atoi turns the text \"4\" into the number 4, so x + x is 8."),
        predict("What does this print?", C(r'''int a, b;
sscanf("3 4", "%d %d", &a, &b);
printf("%d\n", a * b);'''), ["34", "7", "12", "3 4"], 2, "sscanf reads like scanf, but from the text: a is 3 and b is 4."),
        predict("What does this print?", C(r'''printf("%d\n", atoi("12") + 1);'''), ["121", "13", "12 1", "An error"], 1, "atoi(\"12\") is the number 12, and 12 + 1 is 13."),
        bug("Which line has the bug?", C(r'''int n;
scanf("%d", n);
printf("%d\n", n * 2);'''), ["Line 4", "Line 5", "Line 6", "No bug"], 1, "scanf needs the address of n: scanf(\"%d\", &n);."),
        bug("The user types Asha Rao. Why does this print only Asha?", C(r'''char name[50];
scanf("%49s", name);
printf("%s\n", name);'''), ["%s stops at the first space; fgets reads the whole line", "name is too small", "printf cuts the text", "scanf reads only 4 letters"], 0,
            "%s reads one word. Use fgets(name, sizeof name, stdin); for a line with spaces."),
    ],
    "cpp": [
        predict("What does this print?", CPP(r'''string x = "4";
cout << x + x << endl;'''), ["8", "44", "4 4", "16"], 1, "x is a string, so + joins \"4\" and \"4\"."),
        predict("What does this print?", CPP(r'''int x = stoi("4");
cout << x + x << endl;'''), ["8", "44", "4", "An error"], 0, "stoi turns the text into a number, so 4 + 4 is 8."),
        predict("What does this print?", CPP(r'''istringstream in("3 4");
int a, b;
in >> a >> b;
cout << a * b << endl;'''), ["34", "7", "12", "3 4"], 2, "Reading from the text works like cin: a is 3 and b is 4."),
        bug("Which line has the bug?", CPP(r'''int n;
cin << n;
cout << n * 2 << endl;'''), ["Line 5", "Line 6", "Line 7", "No bug"], 1, "cin reads with >>: cin >> n;."),
        bug("The user types Asha Rao. Why does this print only Asha?", CPP(r'''string name;
cin >> name;
cout << name << endl;'''), ["cin >> reads one word; getline reads the whole line", "string holds only 4 letters", "cout cuts the text", "name must be char"], 0,
            "Use getline(cin, name); for a line with spaces."),
    ],
    "java": [
        predict("What does this print?", JAVA(r'''String x = "4";
System.out.println(x + x);'''), ["8", "44", "4 4", "16"], 1, "x is a String, so + joins \"4\" and \"4\"."),
        predict("What does this print?", JAVA(r'''int x = Integer.parseInt("4");
System.out.println(x + x);'''), ["8", "44", "4", "An error"], 0, "Integer.parseInt turns the text into a number, so 4 + 4 is 8."),
        predict("What does this print?", JAVA(r'''Scanner sc = new Scanner("3 4");
int a = sc.nextInt();
int b = sc.nextInt();
System.out.println(a * b);'''), ["34", "7", "12", "3 4"], 2, "A Scanner can read from text too: a is 3 and b is 4."),
        bug("Why does this not compile?", JAVA(r'''Scanner sc = new Scanner(System.in);
int n = sc.nextLine();
System.out.println(n * 2);'''), ["nextLine gives a String, which cannot go in an int", "Scanner needs two lines", "n * 2 is not allowed", "System.in is wrong"], 0,
            "Use sc.nextInt() to read a whole number."),
        bug("The user types 10. Why does this print 105?", JAVA(r'''Scanner sc = new Scanner(System.in);
String n = sc.nextLine();
System.out.println(n + 5);'''), ["n is text, so + joins it with 5", "nextLine adds a 5", "println adds the numbers wrong", "10 is too big"], 0,
            "Read a number with sc.nextInt(), or convert with Integer.parseInt(n)."),
    ],
    "javascript": [
        predict("What does this print?", JS(r'''const x = "4";
console.log(x + x);'''), ["8", "44", "4 4", "16"], 1, "Input is text, so x + x joins \"4\" and \"4\"."),
        predict("What does this print?", JS(r'''const x = Number("4");
console.log(x + x);'''), ["8", "44", "4", "An error"], 0, "Number turns the text into a number, so 4 + 4 is 8."),
        predict("What does this print?", JS(r'''const [a, b] = "3 4".split(" ").map(Number);
console.log(a * b);'''), ["34", "7", "12", "3 4"], 2, "split gives [\"3\", \"4\"]; map(Number) makes them numbers."),
        bug("The user types 10. Why does this print 105?", JS(R + r'''const n = lines[0];
console.log(n + 5);'''), ["n is text, so + joins it with 5", "readFileSync adds a 5", "console.log adds wrong", "10 is too big"], 0,
            "Convert first: const n = Number(lines[0]);."),
        bug("This should read two numbers on two lines and print their sum. Which line has the bug?", JS(R + r'''const a = Number(lines[0]);
const b = Number(lines[0]);
console.log(a + b);'''), ["Line 1", "Line 2", "Line 3", "No bug"], 2, "b must come from the second line, lines[1]."),
    ],
}

PROBLEMS = [
    X(C(r'''char name[50];
scanf("%49s", name);
printf("Hello, %s\n", name);'''), CPP(r'''string name;
cin >> name;
cout << "Hello, " << name << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String name = sc.nextLine();
System.out.println("Hello, " + name);'''), JS(R + r'''const name = lines[0];
console.log("Hello,", name);'''),
      hints={"c": ["scanf(\"%49s\", name) reads the name the test types (no & for a char array).", "%s in printf puts the name in."],
             "cpp": ["cin >> name reads the name the test types.", "Put the comma and space inside the quotes: \"Hello, \"."],
             "java": ["sc.nextLine() reads the line the test types.", "Put the comma and space inside the quotes: \"Hello, \"."],
             "javascript": ["lines[0] is the first line the test types.", "The comma in console.log adds a space after Hello,."]},
      mistake="Printing the word name inside the quotes. That prints name instead of the real name."),
    X(C(r'''int n;
scanf("%d", &n);
printf("%d\n", n * 2);'''), CPP(r'''int n;
cin >> n;
cout << n * 2 << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int n = sc.nextInt();
System.out.println(n * 2);'''), JS(R + r'''const n = Number(lines[0]);
console.log(n * 2);'''),
      hints={"c": ["scanf(\"%d\", &n) reads a whole number into n.", "n * 2 doubles it."], "cpp": ["cin >> n reads a whole number, because n is an int.", "n * 2 doubles it."],
             "java": ["sc.nextInt() reads a whole number.", "n * 2 doubles it."], "javascript": ["Number(lines[0]) turns the typed text into a number.", "n * 2 doubles it."]},
      mistake={"c": "Forgetting the & in scanf. scanf needs to know where n is.", "cpp": "Writing cin << n. Reading uses >>.",
               "java": "Using sc.nextLine(). It gives text, not a number.", "javascript": "Leaving out Number. \"4\" * 2 happens to work, but \"4\" + \"4\" would join."}),
    X(C(r'''int a, b;
scanf("%d", &a);
scanf("%d", &b);
printf("%d\n", a + b);'''), CPP(r'''int a, b;
cin >> a >> b;
cout << a + b << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int a = sc.nextInt();
int b = sc.nextInt();
System.out.println(a + b);'''), JS(R + r'''const a = Number(lines[0]);
const b = Number(lines[1]);
console.log(a + b);'''),
      start={"c": C(r'''char a[20], b[20];
scanf("%19s", a);
scanf("%19s", b);
printf("%s%s\n", a, b);'''), "cpp": CPP(r'''string a, b;
cin >> a >> b;
cout << a + b << endl;'''), "java": JAVA(r'''Scanner sc = new Scanner(System.in);
String a = sc.nextLine();
String b = sc.nextLine();
System.out.println(a + b);'''), "javascript": JS(R + r'''const a = lines[0];
const b = lines[1];
console.log(a + b);''')},
      hints={"*": ["The numbers are read as text, and text is joined, not added.", "Read them as whole numbers instead (int variables)."],
             "javascript": ["lines[0] is text, and text + text joins.", "Wrap each one in Number()."]},
      mistake="Converting only one of them. Text and a number still do not add up."),
    X(C(r'''double price;
scanf("%lf", &price);
printf("%.1f\n", price * 2);'''), CPP(r'''double price;
cin >> price;
cout << fixed << setprecision(1) << price * 2 << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
double price = sc.nextDouble();
System.out.println(price * 2);'''), JS(R + r'''const price = parseFloat(lines[0]);
console.log((price * 2).toFixed(1));'''),
      start={"c": C(r'''int price;
scanf("%d", &price);
printf("%d\n", price * 2);'''), "cpp": CPP(r'''int price;
cin >> price;
cout << price * 2 << endl;'''), "java": JAVA(r'''Scanner sc = new Scanner(System.in);
int price = sc.nextInt();
System.out.println(price * 2);'''), "javascript": JS(R + r'''const price = parseInt(lines[0]);
console.log((price * 2).toFixed(1));''')},
      text="This program reads a price like `12.5` and should print double the price, with one digit after the point (`25.0`). It reads the price the wrong way. Fix it.",
      hints={"c": ["%d reads only a whole number, so 12.5 stops at 12.", "Use a double and read it with %lf; print with %.1f."],
             "cpp": ["An int cannot hold 12.5.", "Make price a double and print it with one digit after the point."],
             "java": ["nextInt() cannot read a number with a point.", "Use a double and sc.nextDouble()."],
             "javascript": ["parseInt stops at the point, so 12.5 becomes 12.", "parseFloat (or Number) reads numbers like 12.5."]},
      mistake="Reading a whole number and then turning it into a double. The .5 is already lost."),
    X(C(r'''char name[50];
int age;
scanf("%49s", name);
scanf("%d", &age);
printf("Hi %s\n", name);
printf("Age %d\n", age);'''), CPP(r'''string name;
int age;
cin >> name >> age;
cout << "Hi " << name << endl;
cout << "Age " << age << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String name = sc.nextLine();
int age = sc.nextInt();
System.out.println("Hi " + name);
System.out.println("Age " + age);'''), JS(R + r'''const name = lines[0];
const age = lines[1];
console.log("Hi", name);
console.log("Age", age);'''),
      start={"c": C(r'''char name[50];
scanf("%49s", name);
printf("Hi %s\n", name);'''), "cpp": CPP(r'''string name;
cin >> name;
cout << "Hi " << name << endl;'''), "java": JAVA(r'''Scanner sc = new Scanner(System.in);
String name = sc.nextLine();
System.out.println("Hi " + name);'''), "javascript": JS(R + r'''const name = lines[0];
console.log("Hi", name);''')},
      hints={"*": ["The age is the next value the program reads.", "Read it after the name, then print a second line."],
             "javascript": ["The age is on the second line: lines[1].", "Add a second console.log."]},
      mistake="Reading the age before the name. The name is on the first line of input."),
    X(C(r'''int n;
scanf("%d", &n);
printf("%d\n", n * n);'''), CPP(r'''int n;
cin >> n;
cout << n * n << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int n = sc.nextInt();
System.out.println(n * n);'''), JS(R + r'''const n = Number(lines[0]);
console.log(n * n);'''),
      hints=["Read the whole number first.", "The square of n is n * n."],
      mistake="Writing n * 2. That doubles the number; the square is n * n."),
    X(C(r'''char first[50], last[50];
scanf("%49s", first);
scanf("%49s", last);
printf("%s %s\n", first, last);'''), CPP(r'''string first, last;
cin >> first >> last;
cout << first << " " << last << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String first = sc.nextLine();
String last = sc.nextLine();
System.out.println(first + " " + last);'''), JS(R + r'''const first = lines[0];
const last = lines[1];
console.log(first, last);'''),
      hints={"*": ["Read two names, one after the other.", "Print a space between them."], "javascript": ["The names are lines[0] and lines[1].", "console.log(first, last) adds the space for you."]},
      mistake="Printing the names stuck together without a space."),
    X(C(r'''int length, width;
scanf("%d", &length);
scanf("%d", &width);
printf("Area: %d\n", length * width);'''), CPP(r'''int length, width;
cin >> length >> width;
cout << "Area: " << length * width << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int length = sc.nextInt();
int width = sc.nextInt();
System.out.println("Area: " + length * width);'''), JS(R + r'''const length = Number(lines[0]);
const width = Number(lines[1]);
console.log("Area:", length * width);'''),
      hints=["Area is length times width.", "Print the text Area: and then the result."],
      notes={"java": "\"Area: \" + length * width works because * is done before +. With + instead of * you would need brackets."}),
    X(C(r'''int total;
scanf("%d", &total);
printf("%d hours %d minutes\n", total / 60, total % 60);'''), CPP(r'''int total;
cin >> total;
cout << total / 60 << " hours " << total % 60 << " minutes" << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int total = sc.nextInt();
System.out.println(total / 60 + " hours " + total % 60 + " minutes");'''), JS(R + r'''const total = Number(lines[0]);
console.log(Math.floor(total / 60), "hours", total % 60, "minutes");'''),
      hints={"*": ["/ between two ints gives the whole hours; % gives the minutes left over.", "135 / 60 is 2 and 135 % 60 is 15."],
             "javascript": ["Math.floor(total / 60) gives the whole hours; % gives the minutes left over.", "135 / 60 is 2.25, so Math.floor gives 2."]},
      mistake={"*": "Using a double for total. Then total / 60 is 2.25 hours instead of 2.", "javascript": "Leaving out Math.floor, which prints 2.25 hours instead of 2."}),
    X(C(r'''int a, b, c;
scanf("%d %d %d", &a, &b, &c);
printf("%.2f\n", (a + b + c) / 3.0);'''), CPP(r'''int a, b, c;
cin >> a >> b >> c;
cout << fixed << setprecision(2) << (a + b + c) / 3.0 << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int a = sc.nextInt();
int b = sc.nextInt();
int c = sc.nextInt();
System.out.printf("%.2f%n", (a + b + c) / 3.0);'''), JS(R + r'''const a = Number(lines[0]);
const b = Number(lines[1]);
const c = Number(lines[2]);
console.log(((a + b + c) / 3).toFixed(2));'''),
      hints={"c": ["Add them and divide by 3.0 (not 3, which would drop the decimals).", "%.2f shows exactly 2 digits after the point."],
             "cpp": ["Add them and divide by 3.0 (not 3, which would drop the decimals).", "fixed << setprecision(2) shows exactly 2 digits."],
             "java": ["Add them and divide by 3.0 (not 3, which would drop the decimals).", "System.out.printf(\"%.2f%n\", value) shows exactly 2 digits."],
             "javascript": ["Add them and divide by 3.", "toFixed(2) shows exactly 2 digits after the point."]},
      mistake={"*": "Dividing the int sum by 3. That drops the decimals before they are printed.", "javascript": "Writing a + b + c / 3, which divides only c by 3. Put brackets around the sum."}),
    X(C(r'''int a, b;
scanf("%d %d", &a, &b);
printf("%d\n", a * b);'''), CPP(r'''int a, b;
cin >> a >> b;
cout << a * b << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int a = sc.nextInt();
int b = sc.nextInt();
System.out.println(a * b);'''), JS(R + r'''const [a, b] = lines[0].split(" ").map(Number);
console.log(a * b);'''),
      hints={"c": ["scanf(\"%d %d\", &a, &b) reads two numbers from the same line.", "Then print a * b."],
             "cpp": ["cin >> a >> b reads two numbers, spaces are skipped.", "Then print a * b."],
             "java": ["Two sc.nextInt() calls read the two numbers; the space is skipped.", "Then print a * b."],
             "javascript": ["lines[0].split(\" \") breaks the line into pieces at the space.", ".map(Number) turns each piece into a number."]},
      mistake={"*": "Reading the whole line as one number. \"7 5\" is not a single number.",
               "javascript": "Calling Number on the whole line. \"7 5\" is not a single number, so it gives NaN."}),
    X(C(r'''char item[50];
int price, qty;
scanf("%49s", item);
scanf("%d", &price);
scanf("%d", &qty);
printf("%d x %s = %d\n", qty, item, price * qty);'''), CPP(r'''string item;
int price, qty;
cin >> item >> price >> qty;
cout << qty << " x " << item << " = " << price * qty << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String item = sc.nextLine();
int price = sc.nextInt();
int qty = sc.nextInt();
System.out.println(qty + " x " + item + " = " + price * qty);'''), JS(R + r'''const item = lines[0];
const price = Number(lines[1]);
const qty = Number(lines[2]);
console.log(qty, "x", item, "=", price * qty);'''),
      hints=["Read the three values in order: item, price, quantity.", "The total is price * qty; print the parts with spaces between them."],
      mistake="Reading the quantity before the price. The input order is item, price, quantity."),
]
