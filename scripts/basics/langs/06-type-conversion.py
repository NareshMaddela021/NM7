from kit import CPP, JAVA, JS, C, X, bug, predict, reads

LEARN = {
    "c": [
        "atoi(\"42\") turns text into an int and atof(\"2.5\") into a double (both from <stdlib.h>). They stop at the first character that does not fit.",
        "sprintf(text, \"%d\", 25) writes a number into a char array as text.",
        "A cast changes the type: (int) 7.9 cuts off the decimals and gives 7; (double) 7 gives 7.0.",
        "round(7.9) from <math.h> gives the nearest whole number, 8.0, as a double.",
        "A char is a small number: (int) 'A' is 65, and '7' - '0' is the digit 7.",
    ],
    "cpp": [
        "stoi(\"42\") turns a string into an int and stod(\"2.5\") into a double.",
        "to_string(25) turns a number into a string, so you can join it: \"Age \" + to_string(25).",
        "A cast changes the type: (int) 7.9 cuts off the decimals and gives 7.",
        "round(7.9) from <cmath> gives the nearest whole number, 8.",
        "A char is a small number: (int) 'A' is 65, and '7' - '0' is the digit 7.",
    ],
    "java": [
        "Integer.parseInt(\"42\") turns text into an int and Double.parseDouble(\"2.5\") into a double. Text that does not fit stops the program with a NumberFormatException.",
        "String.valueOf(25) gives the text \"25\". \"Age \" + 25 also turns the number into text by itself.",
        "A cast changes the type: (int) 7.9 cuts off the decimals and gives 7.",
        "Math.round(7.9) gives the nearest whole number, 8 (a long).",
        "A char is a small number: (int) 'A' is 65, and '7' - '0' is the digit 7.",
    ],
    "javascript": [
        "Number(\"42\") turns text into a number; text that is not a number gives NaN (not a number).",
        "parseInt(\"12.5\") reads the whole part (12) and parseFloat(\"12.5\") reads 12.5. Both stop at the first character that does not fit.",
        "String(25) gives the text \"25\". \"Age \" + 25 also joins as text.",
        "Math.trunc(7.9) cuts off the decimals (7); Math.round(7.9) gives the nearest whole number (8).",
        "Boolean(x) is false for 0, an empty text \"\", null, undefined and NaN; true for almost everything else.",
    ],
}
EXAMPLE = {
    "c": C(r'''
printf("%d\n", atoi("42") + 1);
printf("%.1f\n", atof("2.5") * 2);
char text[20];
sprintf(text, "%d", 25);
printf("Age %s\n", text);
printf("%d %.0f\n", (int) 7.9, round(7.9));
'''),
    "cpp": CPP(r'''
cout << stoi("42") + 1 << endl;
cout << stod("2.5") * 2 << endl;
cout << "Age " + to_string(25) << endl;
cout << (int) 7.9 << " " << round(7.9) << endl;
'''),
    "java": JAVA(r'''
System.out.println(Integer.parseInt("42") + 1);
System.out.println(Double.parseDouble("2.5") * 2);
System.out.println("Age " + String.valueOf(25));
System.out.println((int) 7.9 + " " + Math.round(7.9));
'''),
    "javascript": JS(r'''
console.log(Number("42") + 1);
console.log(parseFloat("2.5") * 2);
console.log("Age " + String(25));
console.log(Math.trunc(7.9), Math.round(7.9));
console.log(Boolean(0), Boolean("hi"));
'''),
}
CHECKPOINT = {
    "c": [
        predict("What does this print?", C(r'''printf("%d\n", (int) 9.99);'''), ["10", "9", "9.99", "An error"], 1, "A cast to int cuts off the decimal part; it does not round."),
        predict("What does this print?", C(r'''printf("%d\n", atoi("12abc"));'''), ["12", "0", "12abc", "An error"], 0, "atoi reads digits and stops at the first letter."),
        predict("What does this print?", C(r'''printf("%d\n", '7' - '0');'''), ["7", "55", "'7'", "0"], 0, "The digit characters are in order, so '7' - '0' is 7."),
        bug("This should print 3.7. What is wrong?", C(r'''int n = atoi("3.7");
printf("%d\n", n);'''), ["atoi reads only the whole part; use atof and a double", "printf cannot print 3.7", "3.7 needs no quotes", "Nothing is wrong"], 0, "atof(\"3.7\") gives 3.7; keep it in a double."),
        bug("This should print 0.5. Which line has the bug?", C(r'''double half = 1 / 2;
printf("%.1f\n", half);'''), ["Line 4", "Line 5", "Both lines", "No bug"], 0, "1 / 2 is whole division and gives 0 before it is stored. Write 1 / 2.0."),
    ],
    "cpp": [
        predict("What does this print?", CPP(r'''cout << (int) 9.99 << endl;'''), ["10", "9", "9.99", "An error"], 1, "A cast to int cuts off the decimal part; it does not round."),
        predict("What does this print?", CPP(r'''cout << to_string(4) + to_string(5) << endl;'''), ["9", "45", "4 5", "An error"], 1, "Both are strings, so + joins them."),
        predict("What does this print?", CPP(r'''cout << stoi("12abc") << endl;'''), ["12", "0", "12abc", "An error"], 0, "stoi reads the digits and stops at the first letter."),
        bug("This should print 0.5. Which line has the bug?", CPP(r'''double half = 1 / 2;
cout << half << endl;'''), ["Line 5", "Line 6", "Both lines", "No bug"], 0, "1 / 2 is whole division and gives 0 before it is stored. Write 1 / 2.0."),
        bug("This should print Total: 50. What is wrong?", CPP(r'''int total = 50;
cout << "Total: " + total << endl;'''), ["\"Total: \" + total does not join; use << total or to_string(total)", "total must be a double", "endl is in the wrong place", "Nothing is wrong"], 0,
            "Adding a number to text in quotes moves along the text instead of joining."),
    ],
    "java": [
        predict("What does this print?", JAVA(r'''System.out.println((int) 9.99);'''), ["10", "9", "9.99", "An error"], 1, "A cast to int cuts off the decimal part; it does not round."),
        predict("What does this print?", JAVA(r'''System.out.println(String.valueOf(4) + String.valueOf(5));'''), ["9", "45", "4 5", "An error"], 1, "Both are text, so + joins them."),
        predict("What does this print?", JAVA(r'''System.out.println(Math.round(2.5) + Math.round(3.4));'''), ["5", "6", "5.9", "53"], 1, "Math.round(2.5) is 3 and Math.round(3.4) is 3, and two numbers add up to 6."),
        bug("This should print 3. Why does it stop with an error?", JAVA(r'''System.out.println(Integer.parseInt("3.0"));'''), ["parseInt cannot read text with a point", "3.0 needs no quotes", "parseInt needs two values", "Nothing is wrong"], 0,
            "Use (int) Double.parseDouble(\"3.0\")."),
        bug("This should print 0.5. Which line has the bug?", JAVA(r'''double half = 1 / 2;
System.out.println(half);'''), ["Line 3", "Line 4", "Both lines", "No bug"], 0, "1 / 2 is whole division and gives 0 before it is stored. Write 1 / 2.0."),
    ],
    "javascript": [
        predict("What does this print?", JS(r'''console.log(parseInt("12abc"));'''), ["12", "NaN", "12abc", "An error"], 0, "parseInt reads the digits and stops at the first letter."),
        predict("What does this print?", JS(r'''console.log(Boolean(""), Boolean("0"));'''), ["false false", "false true", "true true", "true false"], 1, "Empty text is false. \"0\" is not empty, so it is true."),
        predict("What does this print?", JS(r'''console.log(Math.trunc(9.99));'''), ["10", "9", "9.99", "An error"], 1, "Math.trunc cuts off the decimal part; it does not round."),
        bug("This should print 3. Why does it print 21?", JS(r'''const a = "2";
console.log(a + 1);'''), ["a is text, so + joins it with 1", "1 must be in quotes", "console.log adds wrong", "a must be let"], 0, "Convert first: Number(a) + 1."),
        bug("Why does this print NaN?", JS(r'''console.log(Number("3,5") * 2);'''), ["A comma is not a decimal point; write 3.5", "Number needs two values", "* does not work on numbers", "2 must be in quotes"], 0,
            "Number cannot read 3,5, so it gives NaN, and NaN times anything is NaN."),
    ],
}


def R(lang, spec):
    return reads(lang, spec) + "\n"


PROBLEMS = [
    X(C(r'''char a[] = "20";
char b[] = "22";
printf("%d\n", atoi(a) + atoi(b));'''), CPP(r'''string a = "20";
string b = "22";
cout << stoi(a) + stoi(b) << endl;'''), JAVA(r'''String a = "20";
String b = "22";
System.out.println(Integer.parseInt(a) + Integer.parseInt(b));'''), JS(r'''const a = "20";
const b = "22";
console.log(Number(a) + Number(b));'''),
      hints={"c": ["atoi turns the text \"20\" into the number 20.", "The sum is 42."], "cpp": ["stoi turns the string \"20\" into the number 20.", "The sum is 42."],
             "java": ["Integer.parseInt turns the text \"20\" into the number 20.", "The sum is 42."], "javascript": ["Number turns the text \"20\" into the number 20.", "The sum is 42."]},
      mistake={"*": "Leaving out the conversion. The values are text, which cannot be added as numbers.", "javascript": "Printing a + b without Number, which joins them as 2022."}),
    X(C(r'''int level = 3;
char text[20];
sprintf(text, "%d", level);
printf("You are on level %s\n", text);'''), CPP(r'''int level = 3;
cout << "You are on level " + to_string(level) << endl;'''), JAVA(r'''int level = 3;
System.out.println("You are on level " + String.valueOf(level));'''), JS(r'''const level = 3;
console.log("You are on level " + String(level));'''),
      text={"c": "Type this program. sprintf turns the number into text first; then printf puts that text into the sentence.",
            "cpp": "Type this program. It joins a number into a sentence with to_string.",
            "java": "Type this program. It joins a number into a sentence with String.valueOf.",
            "javascript": "Type this program. It joins a number into a sentence with String."},
      hints={"c": ["sprintf(text, \"%d\", level) writes \"3\" into text.", "Note the space before %s."], "cpp": ["to_string(level) gives the string \"3\".", "Note the space before the closing quote."],
             "java": ["String.valueOf(level) gives the text \"3\".", "Note the space before the closing quote."], "javascript": ["String(level) gives the text \"3\".", "Note the space before the closing quote."]},
      mistake="Forgetting the space at the end of the text, which prints level3."),
    X(C(R("c", "d:price") + r'''printf("%d\n", (int) price);'''), CPP(R("cpp", "d:price") + r'''cout << (int) price << endl;'''),
      JAVA(R("java", "d:price") + r'''System.out.println((int) price);'''), JS(R("javascript", "d:price") + r'''console.log(Math.trunc(price));'''),
      start={"c": [("(int) price", "price"), ('"%d\\n"', '"%.0f\\n"')], "cpp": [("(int) price", "fixed << setprecision(0) << price")],
             "java": [("double price = sc.nextDouble();", "int price = sc.nextInt();"), ("(int) price", "price")], "javascript": [("Math.trunc(price)", "Math.round(price)")]},
      text={"c": "This program should read a price like `12.5` and print it as a whole number of rupees, cut off and not rounded: `12`. It rounds instead. Fix it.",
            "cpp": "This program should read a price like `12.5` and print it as a whole number of rupees, cut off and not rounded: `12`. It rounds instead. Fix it.",
            "java": "This program should read a price like `12.5` and print it as a whole number of rupees, cut off and not rounded: `12`. It crashes. Fix it.",
            "javascript": "This program should read a price like `12.5` and print it as a whole number of rupees, cut off and not rounded: `12`. It rounds instead. Fix it."},
      hints={"c": ["%.0f rounds: 99.99 shows as 100.", "A cast, (int) price, cuts off the decimals."], "cpp": ["setprecision(0) rounds: 99.99 shows as 100.", "A cast, (int) price, cuts off the decimals."],
             "java": ["nextInt() cannot read 12.5.", "Read a double, then cast it: (int) price."], "javascript": ["Math.round goes to the nearest whole number.", "Math.trunc cuts off the decimals."]},
      mistake="Rounding, which gives 100 for 99.99. The task asks to cut off the decimal part."),
    X(C(r'''int age = 21;
printf("I am %d years old\n", age);'''), CPP(r'''int age = 21;
cout << "I am " + to_string(age) + " years old" << endl;'''), JAVA(r'''String years = String.valueOf(21);
System.out.println("I am " + years + " years old");'''), JS(r'''const age = 21;
console.log("I am " + age.toString() + " years old");'''),
      start={"c": [("I am %d years old\\n\", age", "I am age years old\\n\"")], "cpp": [("to_string(age)", "age")], "java": [("String.valueOf(21)", "21")], "javascript": [("age.toString()", "age.toString")]},
      text={"c": "This program should print `I am 21 years old`, but it prints the word age instead of the number. Fix it.",
            "cpp": "This program should print `I am 21 years old`, but it does not compile. Fix it.",
            "java": "This program should print `I am 21 years old`, but it does not compile. Fix it.",
            "javascript": "This program should print `I am 21 years old`, but it prints something strange instead of 21. Fix it."},
      hints={"c": ["Inside the quotes, age is just a word.", "Put %d where the number goes and age after the comma."], "cpp": ["Text in quotes plus an int does not join.", "Turn age into text with to_string(age)."],
             "java": ["A String variable cannot hold the int 21.", "Turn it into text with String.valueOf(21)."], "javascript": ["age.toString without brackets is the method itself, not its result.", "Call it: age.toString()."]},
      mistake="Removing the spaces inside the quotes, which runs the words together."),
    X(C(R("c", "d:x") + r'''printf("%.0f\n", round(x));'''), CPP(R("cpp", "d:x") + r'''cout << round(x) << endl;'''),
      JAVA(R("java", "d:x") + r'''System.out.println(Math.round(x));'''), JS(R("javascript", "d:x") + r'''console.log(Math.round(x));'''),
      start={"c": [('"%.0f\\n", round(x)', '"%d\\n", (int) x')], "cpp": [("round(x)", "(int) x")], "java": [("Math.round(x)", "(int) x")], "javascript": [("Math.round(x)", "Math.trunc(x)")]},
      text={"*": "This program reads a number with a point and prints it cut to a whole number. Change it to print the number rounded to the nearest whole number."},
      hints={"c": ["(int) x always cuts off the decimal part.", "round(x) goes to the nearest whole number; print it with %.0f."], "cpp": ["(int) x always cuts off the decimal part.", "round(x) goes to the nearest whole number."],
             "java": ["(int) x always cuts off the decimal part.", "Math.round(x) goes to the nearest whole number."], "javascript": ["Math.trunc always cuts off the decimal part.", "Math.round(x) goes to the nearest whole number."]},
      mistake="Adding 1 to the cut number, which is wrong for numbers like 2.2."),
    X(C(R("c", "w:a w:b") + r'''printf("%d\n", atoi(a) + atoi(b));
printf("%s%s\n", a, b);'''), CPP(R("cpp", "w:a w:b") + r'''cout << stoi(a) + stoi(b) << endl;
cout << a + b << endl;'''), JAVA(R("java", "w:a w:b") + r'''System.out.println(Integer.parseInt(a) + Integer.parseInt(b));
System.out.println(a + b);'''), JS(R("javascript", "w:a w:b") + r'''console.log(Number(a) + Number(b));
console.log(a + b);'''),
      hints=["Read the two values as text, to keep them for joining.", "Turn them into numbers only for the sum."],
      mistake="Reading them as numbers first, which makes joining the digits much harder."),
    X(C(r'''char line[200] = "";
fgets(line, sizeof line, stdin);
line[strcspn(line, "\n")] = '\0';
printf("%s\n", strlen(line) > 0 ? "true" : "false");'''), CPP(r'''string line;
getline(cin, line);
cout << boolalpha << !line.empty() << endl;'''), JAVA(r'''Scanner sc = new Scanner(System.in);
String line = sc.nextLine();
System.out.println(!line.isEmpty());'''), JS(reads("javascript", "l:line") + r'''
console.log(Boolean(line));'''),
      text={"c": "Read one line and print `true` if it is not empty and `false` if it is empty. A line with only a space is not empty.",
            "cpp": "Read one line and print `true` if it is not empty and `false` if it is empty (use boolalpha). A line with only a space is not empty.",
            "java": "Read one line and print `true` if it is not empty and `false` if it is empty, using `isEmpty()`. A line with only a space is not empty.",
            "javascript": "Read one line and print `true` if it is not empty and `false` if it is empty, using `Boolean()`. A line with only a space is not empty."},
      hints={"c": ["fgets reads the whole line, with its \\n; strcspn finds where to cut it off.", "strlen(line) > 0 is true when the line has something in it."],
             "cpp": ["getline reads the whole line, even an empty one.", "line.empty() is true for an empty line, so print !line.empty()."],
             "java": ["nextLine() reads the whole line, even an empty one.", "line.isEmpty() is true for an empty line, so print !line.isEmpty()."],
             "javascript": ["Boolean of an empty text is false.", "A space is not empty."]},
      mistake={"c": "Reading with scanf(\"%s\"), which skips the empty line and the space.", "cpp": "Reading with cin >> line, which skips the empty line and the space.",
               "java": "Reading with sc.next(), which skips spaces and waits for a word.", "javascript": "Using Boolean(Number(line)). That is false for 0 and true for an empty line."},
      own=True),
    X(C(R("c", "i:got i:total") + r'''printf("%d%%\n", got * 100 / total);'''), CPP(R("cpp", "i:got i:total") + r'''cout << to_string(got * 100 / total) + "%" << endl;'''),
      JAVA(R("java", "i:got i:total") + r'''System.out.println(got * 100 / total + "%");'''), JS(R("javascript", "i:got i:total") + r'''console.log(Math.trunc(got * 100 / total) + "%");'''),
      hints={"c": ["got * 100 / total with ints is already cut to a whole number.", "In printf, %% prints one % sign."], "cpp": ["got * 100 / total with ints is already cut to a whole number.", "to_string lets you join the \"%\"."],
             "java": ["got * 100 / total with ints is already cut to a whole number.", "Joining with \"%\" turns the number into text."], "javascript": ["The percentage is got * 100 / total.", "Math.trunc cuts it to a whole number; + \"%\" joins the sign."]},
      mistake={"c": "Writing a single % in printf. It starts a code; %% prints the sign.", "*": "Working out got / total * 100 with ints, which gives 0 for anything below full marks."},
      notes={"c": "In a printf text, % starts a code like %d, so %% is how you print the % sign itself."}),
    X(C(r'''char a, b, c;
scanf(" %c", &a);
scanf(" %c", &b);
scanf(" %c", &c);
char text[4] = {a, b, c, '\0'};
printf("%d\n", atoi(text) + 1);'''), CPP(R("cpp", "w:a w:b w:c") + r'''int n = stoi(a + b + c);
cout << n + 1 << endl;'''), JAVA(R("java", "w:a w:b w:c") + r'''int n = Integer.parseInt(a + b + c);
System.out.println(n + 1);'''), JS(R("javascript", "w:a w:b w:c") + r'''const n = Number(a + b + c);
console.log(n + 1);'''),
      hints={"c": ["Read each digit as a char with scanf(\" %c\") and put the three in a char array, ending with '\\0'.", "atoi turns \"407\" into 407."],
             "*": ["Join the three pieces of text first: a + b + c.", "Then turn \"407\" into the number 407."]},
      mistake="Adding the digits as numbers, which gives 11 instead of 407.",
      notes={"c": "A C string is a char array that ends with the char '\\0'; that is how printf and atoi know where it stops. The space in \" %c\" skips the new line before each digit."}),
    X(C(R("c", "i:a i:b") + r'''printf("Average: %.1f\n", (a + b) / 2.0);'''), CPP(R("cpp", "i:a i:b") + r'''cout << "Average: " << (a + b) / 2.0 << endl;'''),
      JAVA(R("java", "i:a i:b") + r'''System.out.println("Average: " + (a + b) / 2.0);'''), JS(R("javascript", "i:a i:b") + r'''console.log("Average: " + (a + b) / 2);'''),
      text={"c": "Read two whole numbers. Print `Average: <value>` where the value is their average with one digit after the point (divide by 2.0).",
            "java": "Read two whole numbers. Print `Average: <value>` where the value is their average as a double (divide by 2.0), joined to the text with +.",
            "cpp": "Read two whole numbers. Print `Average: <value>` where the value is their average (divide by 2.0 so the decimals are kept).",
            "javascript": "Read two whole numbers. Print `Average: <value>` where the value is their average, joined to the text with +."},
      hints={"*": ["Work out (a + b) / 2.0 so the decimals are kept.", "Brackets around a + b make the sum happen first."], "javascript": ["Work out (a + b) / 2 first.", "Then join with \"Average: \" + ..."]},
      mistake={"*": "Dividing by 2 with ints, which gives 3 instead of 3.5.", "javascript": "Writing \"Average: \" + a + b / 2, which joins a as text first."},
      own={"cpp": True, "javascript": True}),
    X(C(R("c", "d:a d:b") + r'''printf("%.2f\n", a + b);'''), CPP(R("cpp", "d:a d:b") + r'''cout << a + b << endl;'''),
      JAVA(R("java", "d:a d:b") + r'''System.out.println(a + b);'''), JS(R("javascript", "d:a d:b") + r'''console.log(a + b);'''),
      start={"c": C(R("c", "i:a i:b") + r'''printf("%d\n", a + b);'''), "cpp": CPP(R("cpp", "i:a i:b") + r'''cout << a + b << endl;'''),
             "java": JAVA(R("java", "i:a i:b") + r'''System.out.println(a + b);'''), "javascript": JS(R("javascript", "i:a i:b").replace("Number(", "parseInt(") + r'''console.log(a + b);''')},
      text={"c": "This program reads two whole numbers and prints their sum. Change it so it reads numbers that may have a point (like `1.5`) and prints their sum with 2 digits after the point.",
            "*": "This program reads two whole numbers and prints their sum. Change it so it reads numbers that may have a point (like `1.5`) and prints their sum.",
            "javascript": "This program reads two whole numbers with parseInt and prints their sum. Change it so it reads numbers that may have a point (like `1.5`) and prints their sum."},
      hints={"c": ["Use doubles and read them with %lf.", "Print with %.2f."], "cpp": ["An int cannot hold 1.5.", "Make both variables doubles."], "java": ["nextInt() fails on a number with a point.", "Use doubles and sc.nextDouble() for both."],
             "javascript": ["parseInt stops at the point.", "Use Number (or parseFloat) for both."]},
      mistake="Changing only one of the two numbers.", own={"c": True, "cpp": True, "javascript": True}),
    X(C(R("c", "i:n") + r'''char text[20];
sprintf(text, "%d", n);
int zeros = 0;
for (int i = 0; text[i] != '\0'; i++) {
    if (text[i] == '0') {
        zeros++;
    }
}
printf("%d\n", zeros);'''), CPP(R("cpp", "i:n") + r'''string text = to_string(n);
cout << count(text.begin(), text.end(), '0') << endl;'''), JAVA(R("java", "i:n") + r'''String text = String.valueOf(n);
int zeros = text.length() - text.replace("0", "").length();
System.out.println(zeros);'''), JS(R("javascript", "i:n") + r'''const text = String(n);
console.log(text.split("0").length - 1);'''),
      text={"c": "Read a whole number and print how many digits `0` it has. Turn it into text with sprintf, then look at each char.",
            "cpp": "Read a whole number and print how many digits `0` it has. Turn it into text with to_string and count the char '0'.",
            "java": "Read a whole number and print how many digits `0` it has. Turn it into text and compare its length with and without the zeros.",
            "javascript": "Read a whole number and print how many digits `0` it has. Turn it into text and count the pieces around the zeros."},
      hints={"c": ["sprintf(text, \"%d\", n) gives the digits as text.", "Loop until the '\\0' at the end and count each '0'."],
             "cpp": ["to_string(n) gives the digits as text.", "count(text.begin(), text.end(), '0') counts the zeros; '0' is a char, in single quotes."],
             "java": ["text.replace(\"0\", \"\") removes every zero.", "The difference in length is the number of zeros."],
             "javascript": ["text.split(\"0\") cuts the text at every zero.", "There is one more piece than there are zeros."]},
      mistake={"c": "Comparing with the number 0 instead of the char '0'.", "cpp": "Writing \"0\" in double quotes; count looks for the char '0'.",
               "java": "Trying to count the zeros of the int itself; turn it into text first.", "javascript": "Forgetting the - 1: \"1005\" splits into 3 pieces for 2 zeros."},
      notes={"c": "This uses a loop (coming later): it looks at each char until the '\\0' that ends every C string.",
             "cpp": "count from <algorithm> counts the items equal to a value. A char is written in single quotes: '0'.",
             "java": "text.chars().filter(c -> c == '0').count() also works, with more new ideas at once.",
             "javascript": "text.split(\"0\") gives the pieces between the zeros, so the count is one less than the pieces."}),
]
