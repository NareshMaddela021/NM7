from kit import CPP, JAVA, JS, C, X, bug, predict

LEARN = {
    "c": [
        "A variable is a named box for a value. In C you say its type first: int age = 20; holds a whole number.",
        "The = sign stores the value on the right in the name on the left. It is not 'equals' as in maths.",
        "You can change a variable later: age = age + 1; makes it one bigger.",
        "Text is a char array: char name[] = \"Asha\"; and printf prints it with %s.",
        "Names use letters, digits and _, cannot start with a digit, and are case-sensitive.",
    ],
    "cpp": [
        "A variable is a named box for a value. Say its type first: int age = 20; holds a whole number.",
        "string name = \"Asha\"; holds text (it needs #include <string>).",
        "The = sign stores the value on the right in the name on the left. age = age + 1; makes it one bigger.",
        "cout << age prints the value; cout << \"age\" prints the word age.",
        "Names use letters, digits and _, cannot start with a digit, and are case-sensitive.",
    ],
    "java": [
        "A variable is a named box for a value. Say its type first: int age = 20; holds a whole number.",
        "String name = \"Asha\"; holds text. String starts with a capital S.",
        "The = sign stores the value on the right in the name on the left. age = age + 1; makes it one bigger.",
        "System.out.println(age) prints the value; System.out.println(\"age\") prints the word age.",
        "Names use letters, digits and _, cannot start with a digit, and are case-sensitive.",
    ],
    "javascript": [
        "A variable is a named box for a value: let age = 20; makes a box called age.",
        "Use let for a value that will change and const for one that never changes.",
        "The = sign stores the value on the right in the name on the left. age = age + 1; makes it one bigger.",
        "console.log(age) prints the value; console.log(\"age\") prints the word age.",
        "Names use letters, digits, _ and $, cannot start with a digit, and are case-sensitive.",
    ],
}
EXAMPLE = {
    "c": C(r'''
char name[] = "Asha";
int age = 20;
printf("%s is %d\n", name, age);
age = age + 1;
printf("Next year: %d\n", age);
'''),
    "cpp": CPP(r'''
string name = "Asha";
int age = 20;
cout << name << " is " << age << endl;
age = age + 1;
cout << "Next year: " << age << endl;
'''),
    "java": JAVA(r'''
String name = "Asha";
int age = 20;
System.out.println(name + " is " + age);
age = age + 1;
System.out.println("Next year: " + age);
'''),
    "javascript": JS(r'''
const name = "Asha";
let age = 20;
console.log(name, "is", age);
age = age + 1;
console.log("Next year:", age);
'''),
}


def _cp(lang, x5, city, b2, bugline, digit):
    return [
        predict("What does this print?", x5, ["5", "3", "8", "x + 3"], 2, "x starts as 5, then x + 3 is 8 and is stored back in x."),
        predict("What does this print?", city, ["Delhi", "city", "\"city\"", "An error"], 1, "Inside quotes it is just the word city, not the variable."),
        predict("What does this print?", b2, ["2", "9", "a", "11"], 0, "b got the value 2 when b = a ran. Changing a later does not change b."),
        bug("Which line has the bug?", bugline[0], bugline[1], 1, "Names are case-sensitive: Total is not the same name as total."),
        bug("Why does this fail?", digit, ["Names cannot start with a digit", "Text needs single quotes", "The value is too long", "Ravi is a reserved word"], 0,
            "A variable name may contain digits but cannot start with one: second_place works."),
    ]


CHECKPOINT = {
    "c": _cp("c", C(r'''int x = 5;
x = x + 3;
printf("%d\n", x);'''), C(r'''char city[] = "Delhi";
printf("city\n");'''), C(r'''int a = 2;
int b = a;
a = 9;
printf("%d\n", b);'''), (C(r'''int total = 10;
printf("%d\n", Total);'''), ["Line 4", "Line 5", "Both lines", "No bug"]), C(r'''int 2nd_place = 1;
printf("%d\n", 2nd_place);''')),
    "cpp": _cp("cpp", CPP(r'''int x = 5;
x = x + 3;
cout << x << endl;'''), CPP(r'''string city = "Delhi";
cout << "city" << endl;'''), CPP(r'''int a = 2;
int b = a;
a = 9;
cout << b << endl;'''), (CPP(r'''int total = 10;
cout << Total << endl;'''), ["Line 5", "Line 6", "Both lines", "No bug"]), CPP(r'''string 2nd_place = "Ravi";
cout << 2nd_place << endl;''')),
    "java": _cp("java", JAVA(r'''int x = 5;
x = x + 3;
System.out.println(x);'''), JAVA(r'''String city = "Delhi";
System.out.println("city");'''), JAVA(r'''int a = 2;
int b = a;
a = 9;
System.out.println(b);'''), (JAVA(r'''int total = 10;
System.out.println(Total);'''), ["Line 3", "Line 4", "Both lines", "No bug"]), JAVA(r'''String 2nd_place = "Ravi";
System.out.println(2nd_place);''')),
    "javascript": _cp("javascript", JS(r'''let x = 5;
x = x + 3;
console.log(x);'''), JS(r'''const city = "Delhi";
console.log("city");'''), JS(r'''let a = 2;
let b = a;
a = 9;
console.log(b);'''), (JS(r'''const total = 10;
console.log(Total);'''), ["Line 1", "Line 2", "Both lines", "No bug"]), JS(r'''const 2nd_place = "Ravi";
console.log(2nd_place);''')),
}

PRINT_HINT = {"c": "printf(\"%d\\n\", score) prints what is inside the variable.", "cpp": "cout << score prints what is inside the variable.",
              "java": "System.out.println(score) prints what is inside the variable.", "javascript": "console.log(score) prints what is inside the variable."}

PROBLEMS = [
    X(C(r'''char name[] = "Ravi";
printf("%s\n", name);'''), CPP(r'''string name = "Ravi";
cout << name << endl;'''), JAVA(r'''String name = "Ravi";
System.out.println(name);'''), JS(r'''const name = "Ravi";
console.log(name);'''),
      hints={"c": ["Text in C is a char array: char name[] = \"Ravi\";", "%s in printf is replaced by the text in name."],
             "cpp": ["The variable name has no quotes; the text value has quotes.", "cout << name prints what is inside the variable."],
             "java": ["The variable name has no quotes; the text value has quotes.", "System.out.println(name) prints what is inside the variable."],
             "javascript": ["The variable name has no quotes; the text value has quotes.", "console.log(name) prints what is inside the variable."]},
      mistake="Putting quotes around name when printing. That prints the word name, not Ravi."),
    X(C(r'''int score = 10;
printf("%d\n", score);
score = 25;
printf("%d\n", score);'''), CPP(r'''int score = 10;
cout << score << endl;
score = 25;
cout << score << endl;'''), JAVA(r'''int score = 10;
System.out.println(score);
score = 25;
System.out.println(score);'''), JS(r'''let score = 10;
console.log(score);
score = 25;
console.log(score);'''),
      hints={k: ["The second = replaces the old value; the type is written only the first time." if k != "javascript" else "The second = replaces the old value; let is written only the first time.", v] for k, v in PRINT_HINT.items()}),
    X(C(r'''char city[] = "Pune";
printf("%s\n", city);'''), CPP(r'''string city = "Pune";
cout << city << endl;'''), JAVA(r'''String city = "Pune";
System.out.println(city);'''), JS(r'''const city = "Pune";
console.log(city);'''),
      start={
          "c": [("\", city)", "\", City)")], "cpp": [("<< city <<", "<< City <<")], "java": [("println(city)", "println(City)")], "javascript": [("log(city)", "log(City)")]},
      text={"c": "This program should print `Pune`, but it does not compile. Fix it.", "cpp": "This program should print `Pune`, but it does not compile. Fix it.",
            "java": "This program should print `Pune`, but it does not compile. Fix it.", "javascript": "This program should print `Pune`, but it stops with an error. Fix it."},
      hints=["Read the error: it says a name is not known (not declared or not defined).", "Capital and small letters must match exactly."]),
    X(C(r'''int marks = 100;
printf("%d\n", marks);'''), CPP(r'''int marks = 100;
cout << marks << endl;'''), JAVA(r'''int marks = 100;
System.out.println(marks);'''), JS(r'''const marks = 100;
console.log(marks);'''),
      start={"c": C(r'''printf("%d\n", marks);
int marks = 100;'''), "cpp": CPP(r'''cout << marks << endl;
int marks = 100;'''), "java": JAVA(r'''System.out.println(marks);
int marks = 100;'''), "javascript": JS(r'''console.log(marks);
const marks = 100;''')},
      text={"c": "This program should print `100`, but it does not compile. Fix it.", "cpp": "This program should print `100`, but it does not compile. Fix it.",
            "java": "This program should print `100`, but it does not compile. Fix it.", "javascript": "This program should print `100`, but it stops with an error. Fix it."},
      hints=["The program runs the lines from top to bottom.", "A variable must be made and given its value before it is used."]),
    X(C(r'''int count = 5;
count = count + 1;
printf("%d\n", count);'''), CPP(r'''int count = 5;
count = count + 1;
cout << count << endl;'''), JAVA(r'''int count = 5;
count = count + 1;
System.out.println(count);'''), JS(r'''let count = 5;
count = count + 1;
console.log(count);'''),
      start=[("count = count + 1;\n", "")]),
    X(C(r'''char item[] = "Pen";
int price = 10;
printf("%s %d\n", item, price);'''), CPP(r'''string item = "Pen";
int price = 10;
cout << item << " " << price << endl;'''), JAVA(r'''String item = "Pen";
int price = 10;
System.out.println(item + " " + price);'''), JS(r'''const item = "Pen";
const price = 10;
console.log(item, price);'''),
      hints={"c": ["Make the two variables first: a char array for the text and an int for the number.", "printf(\"%s %d\\n\", item, price) puts the text, a space and the number."],
             "cpp": ["Make a string and an int, one on each line.", "Print a space between them: cout << item << \" \" << price."],
             "java": ["Make a String and an int, one on each line.", "Join them with a space: item + \" \" + price."],
             "javascript": ["Make the two variables first, one on each line.", "console.log(item, price) puts a space between them."]},
      mistake="Printing the names in quotes. That prints the words item and price, not the values."),
    X(C(r'''int a = 3;
int b = 7;
int temp = a;
a = b;
b = temp;
printf("a = %d\n", a);
printf("b = %d\n", b);'''), CPP(r'''int a = 3;
int b = 7;
swap(a, b);
cout << "a = " << a << endl;
cout << "b = " << b << endl;'''), JAVA(r'''int a = 3;
int b = 7;
int temp = a;
a = b;
b = temp;
System.out.println("a = " + a);
System.out.println("b = " + b);'''), JS(r'''let a = 3;
let b = 7;
[a, b] = [b, a];
console.log("a =", a);
console.log("b =", b);'''),
      hints={"c": ["Use a third variable to hold one value for a moment.", "temp = a; a = b; b = temp;"],
             "cpp": ["Use a third variable to hold one value for a moment.", "C++ also has swap(a, b), which swaps the two."],
             "java": ["Use a third variable to hold one value for a moment.", "int temp = a; a = b; b = temp;"],
             "javascript": ["You can use a third variable to hold one value for a moment.", "JavaScript can also swap in one line: [a, b] = [b, a];"]},
      notes={"cpp": "swap from <algorithm> swaps two variables. A third variable works too.", "javascript": "[a, b] = [b, a] swaps by unpacking an array. A third variable works too."}),
    X(C(r'''int tea = 15;
int samosa = 20;
int total = tea + samosa;
printf("Total: %d\n", total);'''), CPP(r'''int tea = 15;
int samosa = 20;
int total = tea + samosa;
cout << "Total: " << total << endl;'''), JAVA(r'''int tea = 15;
int samosa = 20;
int total = tea + samosa;
System.out.println("Total: " + total);'''), JS(r'''const tea = 15;
const samosa = 20;
const total = tea + samosa;
console.log("Total:", total);'''),
      hints={"c": ["Make int tea = 15; and int samosa = 20;", "int total = tea + samosa; then printf(\"Total: %d\\n\", total);"],
             "cpp": ["Make int tea = 15; and int samosa = 20;", "int total = tea + samosa; then cout << \"Total: \" << total;"],
             "java": ["Make int tea = 15; and int samosa = 20;", "int total = tea + samosa; then print \"Total: \" + total."],
             "javascript": ["Make const tea = 15; and const samosa = 20;", "const total = tea + samosa; then console.log(\"Total:\", total);"]}),
    X(C(r'''int money = 100;
money = money - 20;
money = money + 70;
printf("%d\n", money);'''), CPP(r'''int money = 100;
money = money - 20;
money = money + 70;
cout << money << endl;'''), JAVA(r'''int money = 100;
money = money - 20;
money = money + 70;
System.out.println(money);'''), JS(r'''let money = 100;
money = money - 20;
money = money + 70;
console.log(money);'''),
      start=[("money + 70", "money + 10")]),
    X(C(r'''int x = 4;
int y = x * 2;
int z = y + x;
printf("%d %d %d\n", x, y, z);'''), CPP(r'''int x = 4;
int y = x * 2;
int z = y + x;
cout << x << " " << y << " " << z << endl;'''), JAVA(r'''int x = 4;
int y = x * 2;
int z = y + x;
System.out.println(x + " " + y + " " + z);'''), JS(r'''const x = 4;
const y = x * 2;
const z = y + x;
console.log(x, y, z);'''),
      notes={"java": "x + \" \" + y joins with text. Without the \" \" pieces, x + y + z would add the numbers."}),
]
