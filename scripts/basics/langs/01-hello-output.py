from kit import CPP, JAVA, JS, C, X, bug, predict

LEARN = {
    "c": [
        "A C program starts running at main and runs its lines from top to bottom.",
        "printf(\"Hello\\n\") shows text. \\n inside the quotes starts a new line; without it the next text stays on the same line.",
        "#include <stdio.h> at the top makes printf available. Every statement ends with a semicolon.",
        "To print a number, put %d in the text and the number after a comma: printf(\"Age %d\\n\", 20).",
    ],
    "cpp": [
        "A C++ program starts running at main and runs its lines from top to bottom.",
        "cout << \"Hello\" << endl; shows text. endl (or \"\\n\") starts a new line.",
        "#include <iostream> and using namespace std; at the top make cout available. Statements end with a semicolon.",
        "Chain several values with <<: cout << \"Age \" << 20 << endl; puts no space by itself, so add it inside the quotes.",
    ],
    "java": [
        "A Java program is a class. It starts running at main inside public class Main.",
        "System.out.println(\"Hello\"); shows text and then starts a new line.",
        "System.out.print(\"Hi\"); shows text and stays on the same line.",
        "Join text and numbers with +: System.out.println(\"Age \" + 20); puts no space by itself.",
    ],
    "javascript": [
        "A JavaScript program runs its lines from top to bottom.",
        "console.log(\"Hello\") shows text and then starts a new line. console.log() with nothing inside prints an empty line.",
        "Separate several values with commas: console.log(\"Age\", 20) puts one space between them.",
        "process.stdout.write(\"Hi\") shows text without starting a new line.",
    ],
}
EXAMPLE = {
    "c": C(r'''
printf("Hello, World!\n");
printf("I am learning C.\n");
printf("Age %d\n", 20);
printf("a-b-c\n");
'''),
    "cpp": CPP(r'''
cout << "Hello, World!" << endl;
cout << "I am learning C++." << endl;
cout << "Age " << 20 << endl;
cout << "a" << "-" << "b" << endl;
'''),
    "java": JAVA(r'''
System.out.println("Hello, World!");
System.out.println("I am learning Java.");
System.out.println("Age " + 20);
System.out.print("a-");
System.out.println("b");
'''),
    "javascript": JS(r'''
console.log("Hello, World!");
console.log("I am learning JavaScript.");
console.log("Age", 20);
process.stdout.write("a-");
console.log("b");
'''),
}
CHECKPOINT = {
    "c": [
        predict("What does this print?", C(r'''printf("Good");
printf("morning\n");'''), ["Goodmorning", "Good morning", "Good\nmorning", "morning"], 0,
                "printf only starts a new line where you write \\n, so the two words are joined."),
        predict("What does this print?", C(r'''printf("%d\n", 7);'''), ["%d", "7", "%d 7", "d7"], 1,
                "%d is replaced by the number after the comma."),
        predict("What does this print?", C(r'''printf("A\nB\n");'''), ["A B", "AB", "A\nB", "A\\nB"], 2,
                "Each \\n starts a new line, so A and B are on two lines."),
        bug("Which line has the bug?", C(r'''printf("Hi\n");
printf("Bye\n")'''), ["Line 4", "Line 5", "Both lines", "No bug"], 1,
            "Line 5 has no semicolon at the end. Every statement in C ends with ;."),
        bug("Why does this code fail?", C(r'''Printf("Hello\n");'''), ["The text is too short", "C is case-sensitive: it is printf, in small letters", "printf needs two lines", "The quotes must be single quotes"], 1,
            "Printf with a capital P is a different, unknown name."),
    ],
    "cpp": [
        predict("What does this print?", CPP(r'''cout << "Good" << "morning" << endl;'''), ["Goodmorning", "Good morning", "Good\nmorning", "morning"], 0,
                "cout puts nothing between the pieces, so the two words are joined."),
        predict("What does this print?", CPP(r'''cout << "A";
cout << "B" << endl;'''), ["A\nB", "AB", "A B", "B"], 1,
                "Only endl starts a new line, so B comes right after A."),
        predict("What does this print?", CPP(r'''cout << 1 << "+" << 2 << endl;'''), ["3", "1 + 2", "1+2", "12"], 2,
                "Nothing is added up: each piece is printed as it is."),
        bug("Which line has the bug?", CPP(r'''cout << "Hi" << endl;
cout >> "Bye" << endl;'''), ["Line 5", "Line 6", "Both lines", "No bug"], 1,
            "cout uses << to send text out. >> is for cin, reading input."),
        bug("Why does this code fail?", CPP(r'''cout << "Hello << endl;'''), ["cout needs a capital C", "The closing quote is missing", "endl must come first", "Text cannot be printed"], 1,
            "Every opening quote needs a closing quote: \"Hello\"."),
    ],
    "java": [
        predict("What does this print?", JAVA(r'''System.out.print("Good");
System.out.println("morning");'''), ["Goodmorning", "Good morning", "Good\nmorning", "morning"], 0,
                "print does not start a new line, so morning comes right after Good."),
        predict("What does this print?", JAVA(r'''System.out.println("Age " + 5);'''), ["Age5", "Age 5", "Age + 5", "An error"], 1,
                "+ joins the text and the number. The space is inside the quotes."),
        predict("What does this print?", JAVA(r'''System.out.println("1" + 2 + 3);'''), ["6", "123", "15", "1 2 3"], 1,
                "Once the left side is text, + joins: \"1\" + 2 is \"12\", then \"123\"."),
        bug("Which line has the bug?", JAVA(r'''System.out.println("Hi");
system.out.println("Bye");'''), ["Line 3", "Line 4", "Both lines", "No bug"], 1,
            "Java is case-sensitive: System starts with a capital S."),
        bug("Why does this code fail?", JAVA(r'''System.out.println("Hello")'''), ["println needs a capital P", "The semicolon at the end is missing", "Text needs single quotes", "There must be two lines"], 1,
            "Every statement in Java ends with ;."),
    ],
    "javascript": [
        predict("What does this print?", JS(r'''console.log("Good", "morning");'''), ["Goodmorning", "Good morning", "Good, morning", "Good\nmorning"], 1,
                "Values separated by commas are printed with one space between them."),
        predict("What does this print?", JS(r'''process.stdout.write("A");
console.log("B");'''), ["A\nB", "AB", "A B", "B"], 1,
                "process.stdout.write does not start a new line, so B comes right after A."),
        predict("What does this print?", JS(r'''console.log(1 + 2, "1" + "2");'''), ["3 3", "12 12", "3 12", "1+2 12"], 2,
                "Numbers are added; text in quotes is joined."),
        bug("Which line has the bug?", JS(r'''console.log("Hi");
Console.log("Bye");'''), ["Line 1", "Line 2", "Both lines", "No bug"], 1,
            "JavaScript is case-sensitive: console is written in small letters."),
        bug("Why does this code fail?", JS(r'''console.log("Hello);'''), ["log needs a capital L", "The closing quote is missing", "Text cannot be printed", "There must be two lines"], 1,
            "Every opening quote needs a closing quote: \"Hello\"."),
    ],
}

PROBLEMS = [
    X(C(r'''printf("Hello, World!\n");'''), CPP(r'''cout << "Hello, World!" << endl;'''),
      JAVA(r'''System.out.println("Hello, World!");'''), JS(r'''console.log("Hello, World!");''')),
    X(C(r'''printf("Welcome to Nm7\n");
printf("Let us learn to code\n");'''),
      CPP(r'''cout << "Welcome to Nm7" << endl;
cout << "Let us learn to code" << endl;'''),
      JAVA(r'''System.out.println("Welcome to Nm7");
System.out.println("Let us learn to code");'''),
      JS(r'''console.log("Welcome to Nm7");
console.log("Let us learn to code");'''),
      text="Type this program. Each line of output ends with a new line, so each sentence is on its own line.",
      hints=["There are two lines that print, one for each sentence.", "Check the spelling of every word inside the quotes."],
      mistake={"c": "Forgetting \\n at the end of the first text. Then both sentences come out on the same line.",
               "cpp": "Forgetting endl after the first text. Then both sentences come out on the same line.",
               "java": "Using System.out.print for the first line. print does not start a new line.",
               "javascript": "Putting both sentences into one console.log with a comma. Then they come out on the same line."}),
    X(C(r'''printf("I love C\n");'''), CPP(r'''cout << "I love C++" << endl;'''),
      JAVA(r'''System.out.println("I love Java");'''), JS(r'''console.log("I love JavaScript");'''),
      start={
          "c": [('C\\n");', 'C\\n);')], "cpp": [('C++" <<', 'C++ <<')], "java": [('Java");', 'Java);')], "javascript": [('JavaScript");', 'JavaScript);')]},
      text={"c": "This program should print `I love C`, but it does not compile. Fix it.",
            "cpp": "This program should print `I love C++`, but it does not compile. Fix it.",
            "java": "This program should print `I love Java`, but it does not compile. Fix it.",
            "javascript": "This program should print `I love JavaScript`, but it does not run. Fix it."},
      own=True),
    X(C(r'''printf("Good morning\n");'''), CPP(r'''cout << "Good morning" << endl;'''),
      JAVA(r'''System.out.println("Good morning");'''), JS(r'''console.log("Good morning");'''),
      start={"c": [("printf", "Printf")], "cpp": [("cout", "Cout")], "java": [("System", "system")], "javascript": [("console", "Console")]},
      hints={"c": ["C cares about capital and small letters.", "The command is printf, all in small letters."],
             "cpp": ["C++ cares about capital and small letters.", "It is cout, all in small letters."],
             "java": ["Java cares about capital and small letters.", "System starts with a capital S; out and println are small."],
             "javascript": ["JavaScript cares about capital and small letters.", "It is console.log, all in small letters."]}),
    X(C(r'''printf("%d-%d-%d\n", 10, 20, 30);'''), CPP(r'''cout << 10 << "-" << 20 << "-" << 30 << endl;'''),
      JAVA(r'''System.out.println(10 + "-" + 20 + "-" + 30);'''), JS(r'''console.log(10 + "-" + 20 + "-" + 30);'''),
      start={"c": [("%d-%d-%d", "%d %d %d")], "cpp": [('"-"', '" "'), ('"-"', '" "')], "java": [('10 + "-"', '10 + " "'), ('20 + "-"', '20 + " "')],
             "javascript": [('10 + "-" + 20 + "-" + 30', '10, 20, 30')]},
      text="This program prints `10 20 30`. Change it so it prints `10-20-30` instead: a dash between the numbers, not a space.",
      hints={"c": ["The text before the comma says what goes between the numbers.", "Put a dash where each space is: %d-%d-%d."],
             "cpp": ["The piece between two numbers is what gets printed between them.", "Send \"-\" instead of \" \"."],
             "java": ["The text joined between two numbers is what gets printed between them.", "Join \"-\" instead of \" \"."],
             "javascript": ["Commas in console.log always put a space. Join the pieces with + instead.", "10 + \"-\" + 20 gives the text 10-20."]},
      mistake="Printing the text \"10-20-30\" in one piece. It prints the same thing, but the task is to change how the numbers are joined."),
    X(C(r'''printf("Name: Asha\n");
printf("City: Pune\n");
printf("\n");
printf("Thank you\n");'''),
      CPP(r'''cout << "Name: Asha" << endl;
cout << "City: Pune" << endl;
cout << endl;
cout << "Thank you" << endl;'''),
      JAVA(r'''System.out.println("Name: Asha");
System.out.println("City: Pune");
System.out.println();
System.out.println("Thank you");'''),
      JS(r'''console.log("Name: Asha");
console.log("City: Pune");
console.log();
console.log("Thank you");'''),
      hints={"c": ["Print each line with its own \\n at the end.", "printf(\"\\n\") prints the empty line."],
             "cpp": ["Use one cout line for each line of output.", "cout << endl; on its own prints the empty line."],
             "java": ["Use one System.out.println for each line.", "System.out.println() with nothing inside prints the empty line."],
             "javascript": ["Use one console.log for each line.", "console.log() with nothing inside prints the empty line."]},
      mistake="Forgetting the empty line, or printing a space for it. Print a line with nothing on it."),
]
