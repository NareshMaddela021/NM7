"""CS fundamentals: 40 easy, 40 medium, 20 hard questions on OOP, data types, data structures, sorting and
searching, complexity, DBMS (SQL, normalisation, keys, ACID), operating systems, REST and HTTP, and Git basics.

Build with:  python3 scripts/aptitude/build_topic.py cs-fundamentals scripts/aptitude/topics/cs-fundamentals.py --balance

Worked out by the builder (scripts/aptitude/tech_verify.py):
  - "sql": the tables and the query shown in the question's code block are built from the same data and run on
    SQLite; exactly one option must equal the result;
  - "complexity": the code shown is run for growing n with work() counting each unit of work, and the counts must fit
    exactly one growth class clearly (only snippets whose complexity is unambiguous);
  - "check": a few counts (binary search steps, bits) are worked out as arithmetic.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tech_verify import sql_table  # noqa: E402
from techkit import Topic  # noqa: E402

t = Topic(seconds={"easy": 30, "medium": 45, "hard": 75})
add = t.add

EMP = ("employees", ["id INTEGER", "name TEXT", "dept TEXT", "salary INTEGER"],
       [(1, "Asha", "IT", 62000), (2, "Ravi", "HR", 45000), (3, "Meena", "IT", 58000), (4, "Kabir", "Sales", None),
        (5, "Divya", "HR", 51000)])  # fmt: skip
ORD = ("orders", ["order_id INTEGER", "customer TEXT", "city TEXT", "amount INTEGER"],
       [(101, "Anil", "Pune", 1200), (102, "Sara", "Delhi", 800), (103, "Anil", "Pune", 450), (104, "Joseph", "Kochi", 2300),
        (105, "Sara", "Delhi", 1500), (106, "Lata", "Pune", 700)])  # fmt: skip
CUST = ("customers", ["cid INTEGER", "name TEXT"], [(1, "Arun"), (2, "Bela"), (3, "Chitra"), (4, "Dev")])
BUY = ("purchases", ["pid INTEGER", "cid INTEGER", "item TEXT"],
       [(11, 1, "Pen"), (12, 1, "Book"), (13, 3, "Bag"), (14, 5, "Lamp")])  # fmt: skip
MARKS = ("marks", ["roll INTEGER", "subject TEXT", "score INTEGER"],
         [(1, "Maths", 78), (1, "Physics", 64), (2, "Maths", 91), (2, "Physics", 55), (3, "Maths", 66), (3, "Physics", 82)])  # fmt: skip


def sqlq(level, text, tables, query, right, wrong, hints, solution, shortcut, rows=False):
    setup, shown = "", []
    for name, cols, data in tables:
        s, v = sql_table(name, cols, data)
        setup += s
        shown.append(v)
    code = "\n\n".join(shown) + "\n\n" + query
    return add(level, "sql", text, right, wrong, hints, solution, shortcut, code=code,
               sql={"setup": setup, "query": query, "rows": rows}, extra_seconds=30)


def bigo(level, text, python, right, wrong, hints, solution, shortcut):
    return add(level, "complexity", text, right, wrong, hints, solution, shortcut, code=python,
               complexity={"python": python}, extra_seconds=15)


# ============================================ EASY ============================================

add("easy", "oop", "Which OOP idea hides an object's data and allows access only through its methods?", "Encapsulation",
    [("Inheritance", "Inheritance lets a class reuse another class's members."),
     ("Polymorphism", "Polymorphism lets one call behave differently for different types."),
     ("Recursion", "Recursion is a function calling itself, not an OOP pillar.")],
    ["Think of private fields with getters and setters.", "The data is wrapped inside the class.", "Like a capsule."],
    "Encapsulation bundles data with the methods that use it and hides the data (for example private fields), so it can only change through those methods.",
    "Capsule = hide the data inside.")
add("easy", "oop", "A class Car gets all the fields and methods of a class Vehicle and adds its own. This is:", "Inheritance",
    [("Encapsulation", "Encapsulation is about hiding data."),
     ("Abstraction", "Abstraction shows only the essential features."),
     ("Overloading", "Overloading is several methods with one name and different parameters.")],
    ["Car is a kind of Vehicle.", "A child class and a parent class.", "It reuses the parent's code."],
    "Inheritance lets a child class (Car) reuse and extend a parent class (Vehicle): an 'is-a' relationship.",
    "Is-a = inheritance.")
add("easy", "oop", "What is a constructor?", "A special method that runs when an object is created, to set it up",
    [("A method that deletes an object", "That is a destructor (or the garbage collector's job)."),
     ("A method that must return a value", "Constructors do not declare a return type."),
     ("A static variable shared by all objects", "That is a class (static) variable.")],
    ["It runs on 'new'.", "It usually sets the starting values of fields.", "In Java it has the same name as the class."],
    "A constructor runs automatically when an object is created and initialises it; in Java and C++ it has the class's name and no return type.",
    "Constructor builds, destructor cleans up.")
add("easy", "oop", "Two methods in the same class are named add, one taking two integers and one taking three. This is:", "Method overloading",
    [("Method overriding", "Overriding redefines a parent's method in a child class with the same parameters."),
     ("Inheritance", "No parent and child class are involved."),
     ("Encapsulation", "This is about method names, not hidden data.")],
    ["Same name, same class.", "Different parameter lists.", "Decided when compiling."],
    "Overloading means several methods share a name but differ in their parameters, in the same class; the compiler picks one by the arguments.",
    "Overload = same name, different parameters.")
add("easy", "oop", "In OOP, what is an object?", "An instance of a class, with its own values for the class's fields",
    [("A blueprint that describes fields and methods", "That is a class."),
     ("A loop that repeats code", "Loops are control flow, not objects."),
     ("A file that stores the program", "Files hold code; objects exist when the program runs.")],
    ["A class is the plan.", "Many can be made from one class.", "Created with 'new' in Java."],
    "A class is a blueprint; an object is one instance of it with its own state, created at run time.",
    "Class = plan, object = the built thing.")
add("easy", "data-types", "In Java, how many bits does an int use?", "32",
    [("16", "16 bits is a short (and a char)."), ("64", "64 bits is a long."), ("8", "8 bits is a byte.")],
    ["byte 8, short 16, int ?, long 64.", "It is 4 bytes.", "4 x 8."],
    "Java's int is always 32 bits (4 bytes), whatever the machine.", "byte 8, short 16, int 32, long 64.")
add("easy", "data-types", "Which data type is best for storing a value like 98.6 in most languages?", "A floating-point type (float or double)",
    [("int", "An int stores whole numbers and would drop the .6."),
     ("char", "A char stores one character."),
     ("boolean", "A boolean stores true or false.")],
    ["The value has a decimal part.", "Whole-number types would lose it.", "Floating point."],
    "Numbers with fractions need a floating-point type such as float or double.", "Decimal point = float / double.")
add("easy", "data-structures", "Which data structure works on Last In, First Out (LIFO)?", "Stack",
    [("Queue", "A queue is First In, First Out."),
     ("Array", "An array allows access by index in any order."),
     ("Linked list", "A linked list is a way of storing items, not a LIFO rule by itself.")],
    ["Think of a pile of plates.", "You take the top one first.", "push and pop."],
    "A stack adds (push) and removes (pop) at the same end, so the last item added is the first removed.",
    "Stack = plates, queue = line at a counter.")
add("easy", "data-structures", "A shared office printer prints documents in the order they were sent. Which data structure models this?", "Queue",
    [("Stack", "A stack is Last In, First Out."),
     ("Tree", "A tree is a hierarchy, not a FIFO line."),
     ("Hash table", "A hash table stores key-value pairs.")],
    ["Think of a ticket counter line.", "The first person served is the one who came first.", "enqueue and dequeue."],
    "A queue adds at the rear and removes from the front, so items leave in the order they arrived.",
    "Queue = line.")
add("easy", "data-structures", "In an array of size n, accessing the element at a given index takes how long?", "O(1), constant time",
    [("O(n)", "There is no need to walk through the array; the address is computed."),
     ("O(log n)", "That is binary search, not index access."),
     ("O(n^2)", "Nothing here grows with the square of n.")],
    ["Arrays are stored in one block of memory.", "Address = start + index x size.", "One calculation."],
    "An array element's address is computed directly from the index, so access is O(1).", "Index = instant.")
add("easy", "data-structures", "What does each node of a singly linked list hold?", "Data and a pointer to the next node",
    [("Data and pointers to the next and previous nodes", "That is a doubly linked list."),
     ("Only data", "Without a pointer, nodes could not be linked."),
     ("An index number for direct access", "Linked lists do not support index access in O(1).")],
    ["Singly means one direction.", "Each node points onward.", "The last node points to null."],
    "A singly linked list node holds its value and a reference to the next node; the last points to null.",
    "Singly = next only, doubly = next and previous.")
add("easy", "searching", "Binary search works only when the list is:", "Sorted",
    [("Short", "Binary search is most useful on long lists."),
     ("Made of strings only", "It works on numbers too."),
     ("Stored in a linked list", "Linked lists make jumping to the middle slow; arrays suit binary search.")],
    ["It compares with the middle item.", "It throws away one half each time.", "That only works if the order is known."],
    "Binary search compares the target with the middle element and discards half; that is only valid if the list is sorted.",
    "No order, no binary search.")
add("easy", "sorting", "Which sorting algorithm repeatedly swaps neighbouring elements that are in the wrong order?", "Bubble sort",
    [("Merge sort", "Merge sort splits the list and merges sorted halves."),
     ("Quick sort", "Quick sort partitions around a pivot."),
     ("Binary search", "Binary search finds items; it does not sort.")],
    ["Large values move to the end each pass.", "Like bubbles rising.", "Compare pairs side by side."],
    "Bubble sort steps through the list swapping adjacent pairs that are out of order; each pass bubbles the largest remaining value to the end.",
    "Neighbour swaps = bubble.")
add("easy", "dbms", "In a relational database, a primary key:", "Uniquely identifies each row and cannot be NULL",
    [("Can repeat if the rows are different", "A primary key must be unique."),
     ("Links a table to another table's key", "That is a foreign key."),
     ("Must be a text column", "It can be any suitable type, often an integer.")],
    ["Every row needs one value of it.", "No two rows share it.", "It cannot be empty."],
    "A primary key uniquely identifies each row; its values must be unique and not NULL.", "Primary key = unique + not null.")
add("easy", "dbms", "A column in the orders table that holds a customer_id from the customers table is a:", "Foreign key",
    [("Primary key of orders", "orders has its own key, such as order_id."),
     ("Candidate key", "A candidate key could be a primary key of its own table."),
     ("Composite key", "A composite key is made of more than one column.")],
    ["It points to another table.", "It refers to that table's primary key.", "It keeps the link valid."],
    "A foreign key refers to the primary key of another table, linking the rows and keeping references valid.", "Foreign key = link to another table's key.")
add("easy", "dbms", "Which SQL command is used to read data from a table?", "SELECT",
    [("INSERT", "INSERT adds rows."), ("UPDATE", "UPDATE changes rows."), ("ALTER", "ALTER changes a table's structure.")],
    ["It is the most used SQL command.", "It is followed by column names and FROM.", "It selects data."],
    "SELECT reads (queries) data: SELECT columns FROM table WHERE condition.", "Read = SELECT.")
add("easy", "dbms", "CREATE, ALTER and DROP belong to which group of SQL commands?", "DDL (Data Definition Language)",
    [("DML (Data Manipulation Language)", "DML is INSERT, UPDATE, DELETE."),
     ("DCL (Data Control Language)", "DCL is GRANT and REVOKE."),
     ("TCL (Transaction Control Language)", "TCL is COMMIT and ROLLBACK.")],
    ["They change table structure, not rows.", "D for definition.", "Data Definition Language."],
    "DDL defines structure (CREATE, ALTER, DROP, TRUNCATE); DML changes data; DCL controls access; TCL controls transactions.",
    "Define = DDL, manipulate = DML.")
sqlq("easy", "How many rows does this query count?", [EMP], "SELECT COUNT(*) FROM employees;", "5",
     [("4", "COUNT(*) counts rows, including the one with a NULL salary."), ("1", "COUNT returns one row, but its value is the number of rows."), ("3", "Counted the departments instead of the rows.")],
     ["COUNT(*) counts every row.", "NULL values do not matter for COUNT(*).", "Count the rows in the table."],
     "COUNT(*) counts all rows: 5.", "COUNT(*) = rows; COUNT(column) skips NULLs.")
sqlq("easy", "Which names does this query return?", [EMP], "SELECT name FROM employees\nWHERE salary > 55000\nORDER BY name;",
     "Asha, Meena",
     [("Asha", "Meena's 58000 is also above 55000."), ("Asha, Meena, Kabir", "Kabir's salary is NULL, and NULL > 55000 is not true."), ("Asha, Meena, Divya", "Divya earns 51000, which is not above 55000.")],
     ["Check each salary against 55000.", "A NULL comparison is never true.", "Sort the names A to Z."],
     "Only Asha (62000) and Meena (58000) earn more than 55000. Kabir's NULL salary does not pass the condition. In name order: Asha, Meena.",
     "NULL never passes a WHERE comparison.")
sqlq("easy", "What does this query return?", [MARKS], "SELECT MAX(score) FROM marks\nWHERE subject = 'Physics';", "82",
     [("91", "91 is a Maths score; the WHERE keeps only Physics."), ("64", "That is the first Physics score, not the highest."), ("55", "That is the lowest Physics score.")],
     ["Keep only the Physics rows.", "Physics scores: 64, 55, 82.", "Take the largest."],
     "Physics scores are 64, 55 and 82; MAX gives 82.", "Filter first (WHERE), then aggregate.")
add("easy", "os", "What is the difference between a process and a thread?", "A process is a running program with its own memory; threads run inside a process and share its memory",
    [("A thread has its own separate memory; a process shares memory", "This is the wrong way round."),
     ("They are the same thing", "They differ in memory and cost."),
     ("A process runs only on servers", "Processes run on every computer.")],
    ["Opening a browser starts a process.", "Each tab may run several threads.", "Threads share the process's memory."],
    "A process has its own address space; threads are lighter units of execution inside a process that share its memory and resources.",
    "Process = house, threads = people in it.")
add("easy", "os", "What is the main job of an operating system?", "To manage hardware resources and provide services to programs",
    [("To compile programs", "Compilers do that."),
     ("To browse the internet", "Browsers do that, running on the OS."),
     ("To design web pages", "That is a design tool's job.")],
    ["Think of CPU, memory, disk and devices.", "Programs ask it for resources.", "Windows, Linux and Android are examples."],
    "An operating system manages the CPU, memory, storage and devices and offers services (files, processes, security) to programs.",
    "OS = manager between hardware and apps.")
add("easy", "rest", "Which HTTP method is normally used to fetch data without changing it?", "GET",
    [("POST", "POST usually creates something new."),
     ("DELETE", "DELETE removes a resource."),
     ("PUT", "PUT replaces a resource.")],
    ["It should be safe: no changes.", "Browsers use it to load pages.", "It is the simplest method."],
    "GET retrieves a resource and should not change anything on the server.", "Read = GET.")
add("easy", "rest", "A server replies with HTTP status **404**. What does it mean?", "The requested resource was not found",
    [("The server had an internal error", "That is 500."),
     ("The request succeeded", "That is 200."),
     ("You must log in first", "That is 401.")],
    ["4xx codes are client errors.", "It often means a wrong URL.", "Not Found."],
    "404 Not Found means the server has nothing at that address.", "2xx ok, 3xx redirect, 4xx your error, 5xx server error.")
add("easy", "rest", "Which HTTP status code means the request succeeded?", "200",
    [("301", "301 is a permanent redirect."), ("403", "403 means forbidden."), ("502", "502 is a bad gateway error.")],
    ["Success codes start with 2.", "It is the most common code.", "OK."],
    "200 OK means the request succeeded.", "2xx = success.")
add("easy", "git", "Which Git command makes a copy of a remote repository on your computer?", "git clone",
    [("git commit", "commit saves staged changes in your local history."),
     ("git push", "push sends your commits to the remote."),
     ("git init", "init creates a new empty repository.")],
    ["You are starting from someone else's repository.", "It copies the whole history.", "Like a clone of the original."],
    "git clone <url> downloads a full copy of a repository, including its history, and sets the remote as origin.",
    "Copy a repo = clone.")
add("easy", "git", "In Git, what does a commit do?", "Saves a snapshot of the staged changes in the local history",
    [("Uploads changes to the remote", "That is git push."),
     ("Downloads changes from the remote", "That is git pull or git fetch."),
     ("Deletes a branch", "That is git branch -d.")],
    ["It works on your own computer.", "Changes must be staged with git add first.", "It has a message."],
    "git commit records the staged changes as a new snapshot in the local repository with a message; git push shares it.",
    "add stages, commit saves, push shares.")
add("easy", "git", "Which Git command creates a new branch called feature?", "git branch feature",
    [("git commit feature", "commit saves changes, it does not make branches."),
     ("git merge feature", "merge joins a branch into the current one."),
     ("git clone feature", "clone copies a remote repository.")],
    ["The command is named after what it makes.", "It does not switch to the branch.", "git switch -c makes and switches."],
    "git branch feature creates the branch; git switch feature (or git checkout feature) moves to it, and git switch -c feature does both.",
    "branch makes, switch moves.")
add("easy", "complexity", "Linear search looks at each element one by one. What is its worst-case time complexity for n elements?", "O(n)",
    [("O(1)", "Only if the target is first; the worst case checks everything."),
     ("O(log n)", "That is binary search on sorted data."),
     ("O(n^2)", "Linear search goes through the list only once.")],
    ["The target may be last or missing.", "Every element is checked once.", "Grows in step with n."],
    "In the worst case linear search checks all n elements, so it is O(n).", "One pass = O(n).")
bigo("easy", "What is the time complexity of this function, in terms of n?",
     "def f(n):\n    for i in range(n):\n        work()", "O(n)",
     [("O(1)", "The loop runs n times, so the work grows with n."), ("O(n^2)", "There is only one loop."), ("O(log n)", "i goes up by 1, not doubling.")],
     ["Count how many times work() runs.", "The loop runs once per value of i.", "n times."],
     "work() runs once for each i from 0 to n - 1: n times, so O(n).", "One simple loop to n = O(n).")
bigo("easy", "Two loops, one inside the other. How does the running time grow?",
     "def f(n):\n    for i in range(n):\n        for j in range(n):\n            work()", "O(n^2)",
     [("O(n)", "The inner loop runs n times for each of the n outer steps."), ("O(2n)", "Nested loops multiply; they do not add."), ("O(n log n)", "Neither loop halves anything.")],
     ["The inner loop runs fully for each outer step.", "n x n.", "Nested loops multiply."],
     "The inner loop runs n times for each of n outer iterations: n x n = n^2 calls, so O(n^2).", "Nested loops to n = O(n^2).")
bigo("easy", "How does the work done by this function grow as n grows?",
     "def f(n):\n    total = 0\n    for k in range(10):\n        work()\n        total += k\n    return total", "O(1)",
     [("O(n)", "The loop runs 10 times whatever n is."), ("O(10n)", "n is never used in the loop."), ("O(log n)", "The work does not depend on n at all.")],
     ["Does the loop use n?", "It always runs 10 times.", "Fixed work = constant."],
     "The loop always runs 10 times, independent of n, so the time is constant: O(1).", "No dependence on n = O(1).")

add("easy", "rest", "Which HTTP method is used to remove a resource, such as a saved address?", "DELETE",
    [("GET", "GET only reads data."), ("POST", "POST usually creates something."), ("HEAD", "HEAD fetches only the headers of a GET.")],
    ["The method is named after the action.", "It is the opposite of creating.", "Remove = ..."],
    "DELETE asks the server to remove the resource at the URL.", "CRUD: POST create, GET read, PUT / PATCH update, DELETE delete.")
add("easy", "rest", "A server replies with **500 Internal Server Error**. Where is the problem most likely?", "On the server, for example an unhandled error in its code",
    [("In the client's request format", "Bad requests usually get 400."),
     ("The page does not exist", "That is 404."),
     ("The user is not logged in", "That is 401.")],
    ["5xx codes are server errors.", "The request may have been fine.", "Check the server logs."],
    "500 means the server failed while handling a request it could not complete, often a crash or bug in server code.", "5xx = the server's fault.")
add("easy", "data-structures", "Which data structure stores items in a hierarchy with one root and child nodes below it, like folders on a disk?", "Tree",
    [("Queue", "A queue is a line, not a hierarchy."),
     ("Stack", "A stack is a pile with one open end."),
     ("Array", "An array is a flat list of positions.")],
    ["Folders contain folders.", "One node at the top.", "Branches and leaves."],
    "A tree is a hierarchy: a root node with children, which can have their own children, ending at leaves.", "Hierarchy = tree.")
add("easy", "git", "Which Git command shows which files are changed, staged or untracked?", "git status",
    [("git log", "git log shows commit history."),
     ("git push", "git push uploads commits."),
     ("git clone", "git clone copies a repository.")],
    ["Run it often.", "It describes the current state.", "Its name means state."],
    "git status lists modified, staged and untracked files and the current branch.", "Lost? git status.")
add("easy", "os", "What is the kernel of an operating system?", "The core part that controls the CPU, memory and devices and runs with full privileges",
    [("The graphical desktop", "The desktop is a user program on top of the kernel."),
     ("The web browser", "A browser is an application."),
     ("A type of antivirus", "The kernel is not antivirus software.")],
    ["It is the heart of the OS.", "Programs reach hardware through it.", "Linux is a kernel."],
    "The kernel is the core of the OS: it manages processes, memory, devices and system calls, running in privileged mode.",
    "Kernel = core of the OS.")
sqlq("easy", "In what order are the cities listed by this query?", [ORD],
     "SELECT city FROM orders\nWHERE amount < 1000\nORDER BY amount;", "Pune, Pune, Delhi",
     [("Delhi, Pune, Pune", "ORDER BY amount sorts from the smallest amount up."), ("Pune, Delhi", "There are two Pune orders under 1000, and no DISTINCT."), ("Pune, Delhi, Pune", "Sort by amount: 450, 700, then 800.")],
     ["Keep amounts under 1000: 800, 450, 700.", "Sort them from small to large.", "450 Pune, 700 Pune, 800 Delhi."],
     "Orders under 1000 are 800 (Delhi), 450 (Pune) and 700 (Pune). Sorted by amount: Pune, Pune, Delhi.",
     "ORDER BY is ascending unless DESC is written.")

# ============================================ MEDIUM ============================================

add("medium", "oop", "A child class Dog redefines the speak() method it inherits from Animal, with the same signature. Which call behaviour does this enable?",
    "Runtime polymorphism (method overriding)",
    [("Compile-time polymorphism (overloading)", "Overloading changes the parameters; here they are the same."),
     ("Encapsulation", "Nothing is being hidden."),
     ("Multiple inheritance", "Dog has one parent here.")],
    ["Same name, same parameters, child class.", "Which version runs is decided by the object's real type.", "Decided while running."],
    "Overriding gives a child its own version of an inherited method; a call through an Animal reference runs Dog's speak() at run time (dynamic dispatch).",
    "Override = run time, overload = compile time.")
add("medium", "oop", "What is the key difference between an abstract class and an interface in Java (before Java 8 default methods)?",
    "An abstract class can have fields and implemented methods; an interface only declares methods (and constants)",
    [("An interface can have constructors; an abstract class cannot", "Interfaces cannot have constructors."),
     ("A class can extend many abstract classes", "Java allows extending only one class."),
     ("Objects can be created from an abstract class", "Neither can be instantiated directly.")],
    ["Think about state and code.", "A class implements many interfaces but extends one class.", "Interfaces describe what, not how."],
    "An abstract class can hold state and some implemented methods; an interface (classically) declares method signatures and constants only. A class extends one class but can implement many interfaces.",
    "Abstract class = partial class; interface = contract.")
add("medium", "oop", "Why does Java not allow a class to extend two classes?", "To avoid ambiguity when both parents have the same method (the diamond problem)",
    [("Because Java has no inheritance", "Java supports single class inheritance."),
     ("Because interfaces are slower", "Speed is not the reason."),
     ("Because a class can have only one method", "Classes can have many methods.")],
    ["Two parents might both define the same method.", "Which one should the child use?", "Named after a shape."],
    "If two parent classes define the same method, the child's call would be ambiguous (the diamond problem). Java allows one parent class and many interfaces instead.",
    "One parent class, many interfaces.")
add("medium", "oop", "In OOP, 'abstraction' means:", "Showing only the essential features and hiding the details of how they work",
    [("Copying code from a parent class", "That is inheritance."),
     ("Making every field public", "That is the opposite of hiding details."),
     ("Writing many methods with the same name", "That is overloading.")],
    ["You drive a car without knowing the engine design.", "The 'what', not the 'how'.", "Abstract classes and interfaces help."],
    "Abstraction exposes what an object does through a simple interface while hiding how it does it.", "Use it without knowing its insides.")
add("medium", "oop", "In Java, what does the 'static' keyword on a field mean?", "One copy is shared by all objects of the class",
    [("Its value can never change", "That is 'final'."),
     ("Each object gets its own copy", "That is a normal (instance) field."),
     ("It can be used only inside one method", "That describes a local variable.")],
    ["It belongs to the class itself.", "No object is needed to use it.", "Changing it is seen by every object."],
    "A static field belongs to the class, so all objects share one copy; it can be reached through the class name.",
    "static = class-level, final = cannot change.")
add("medium", "data-types", "What is the range of a Java byte?", "-128 to 127",
    [("0 to 255", "Java's byte is signed."), ("-127 to 128", "Two's complement has one more negative value."), ("-256 to 255", "8 bits give only 256 values in all.")],
    ["A byte has 8 bits.", "It is signed (two's complement).", "-2^7 to 2^7 - 1."],
    "8 signed bits in two's complement cover -2^7 to 2^7 - 1: -128 to 127.", "n signed bits: -2^(n-1) to 2^(n-1) - 1.",
    check="-(2 ** 7)", values=[-128, 0, -127, -256])
add("medium", "data-structures", "Which data structure gives average O(1) lookup of a value by its key?", "Hash table",
    [("Sorted array", "A sorted array needs binary search: O(log n)."),
     ("Linked list", "A linked list needs a walk: O(n)."),
     ("Binary search tree", "A balanced BST gives O(log n).")],
    ["A function turns the key into an index.", "Collisions are rare on average.", "Python dict and Java HashMap."],
    "A hash table maps a key through a hash function to a bucket, giving average O(1) insert and lookup (worst case O(n) with many collisions).",
    "Key lookup = hashing.")
add("medium", "data-structures", "An in-order traversal of a binary search tree visits the keys in what order?", "Ascending (sorted) order",
    [("The order they were inserted", "Insertion order is not preserved by in-order traversal."),
     ("Descending order", "That would be reverse in-order (right, root, left)."),
     ("Level by level from the root", "That is level-order (breadth-first) traversal.")],
    ["In-order is left, root, right.", "In a BST, left keys are smaller.", "So the result is sorted."],
    "In a BST every left subtree is smaller and every right subtree larger, so left-root-right visits keys in ascending order.",
    "BST + in-order = sorted.")
add("medium", "data-structures", "Which data structure is used for a breadth-first search (BFS) of a graph?", "Queue",
    [("Stack", "A stack gives depth-first search."),
     ("Heap", "A heap is used in Dijkstra's algorithm, not plain BFS."),
     ("Hash table only", "A set may track visited nodes, but the order comes from a queue.")],
    ["BFS visits neighbours level by level.", "The first nodes found are explored first.", "FIFO."],
    "BFS explores nodes in the order discovered, level by level, which needs a FIFO queue; DFS uses a stack (or recursion).",
    "BFS = queue, DFS = stack.")
add("medium", "data-structures", "In a max-heap, where is the largest element?", "At the root",
    [("At the last leaf", "Leaves hold smaller values."),
     ("In the middle of the array", "The array's first position holds the root."),
     ("Anywhere; heaps are unordered", "A heap keeps a parent at least as large as its children.")],
    ["Each parent is at least as large as its children.", "Follow parents upward.", "The top."],
    "In a max-heap every parent is at least its children, so the maximum is at the root (index 0 in an array).",
    "Max-heap: biggest on top.")
add("medium", "data-structures", "Which is a disadvantage of a linked list compared with an array?", "No direct access by index; reaching the k-th item takes O(k)",
    [("It cannot grow in size", "Linked lists grow easily."),
     ("Inserting at the front is slow", "Inserting at the front is O(1)."),
     ("It can hold only numbers", "It can hold any type.")],
    ["Arrays jump straight to an index.", "Lists must follow pointers.", "One node at a time."],
    "Linked lists must be walked from the head to reach a position, so index access is O(n); arrays give O(1) access.",
    "Lists insert fast, arrays index fast.")
add("medium", "sorting", "What is the worst-case time complexity of quick sort?", "O(n^2)",
    [("O(n log n)", "That is its average case, not its worst."), ("O(n)", "No comparison sort is O(n) in the worst case."), ("O(log n)", "Sorting needs at least n steps.")],
    ["It depends on the pivot.", "A bad pivot splits n into n - 1 and 0.", "That happens every level."],
    "If the pivot is always the smallest or largest element (for example a sorted list with the first element as pivot), the partitions are n - 1 and 0, giving O(n^2).",
    "Quick sort: average n log n, worst n^2.")
add("medium", "sorting", "Which sorting algorithm is O(n log n) in every case and stable, but needs O(n) extra space?", "Merge sort",
    [("Quick sort", "Quick sort's worst case is O(n^2) and it is not stable."),
     ("Heap sort", "Heap sort is O(n log n) but not stable."),
     ("Insertion sort", "Insertion sort is O(n^2) in the worst case.")],
    ["Divide in halves, sort, then merge.", "The merge needs a buffer.", "Always splits evenly."],
    "Merge sort always splits evenly and merges in O(n) per level, so it is O(n log n) in all cases; merging needs O(n) extra memory and keeps equal keys in order (stable).",
    "Merge sort: steady, stable, space-hungry.")
add("medium", "sorting", "A sorting algorithm is 'stable' if:", "Equal keys keep their original relative order",
    [("It never crashes", "Stability is about the order of equal keys."),
     ("It always runs in O(n log n)", "Speed is a different property."),
     ("It uses no extra memory", "That is 'in-place'.")],
    ["Think of sorting students by marks.", "Two students with equal marks.", "Do they stay in the same order as before?"],
    "A stable sort keeps items with equal keys in the order they had before sorting, which matters when sorting by several fields.",
    "Stable = ties keep their order.")
add("medium", "sorting", "Which simple sort runs in O(n) time on an array that is already sorted?", "Insertion sort",
    [("Selection sort", "Selection sort always scans for the minimum: O(n^2)."),
     ("Merge sort", "Merge sort is O(n log n) even on sorted input."),
     ("Heap sort", "Heap sort is O(n log n) regardless of order.")],
    ["Each new element is compared with the one before it.", "If it is already in place, it moves no further.", "One comparison per element."],
    "On sorted input, insertion sort compares each element once with its neighbour and moves nothing, so it takes O(n).",
    "Nearly sorted data: insertion sort shines.")
add("medium", "searching", "At most how many comparisons does binary search need to find a value in a sorted array of 1,000 elements?", "10",
    [("1000", "That is linear search's worst case."), ("500", "Binary search halves the range each step, not just once."), ("100", "Not related to halving.")],
    ["Each comparison halves the range.", "2^10 = 1024.", "How many halvings to get from 1,000 to 1?"],
    "Each step halves the search range. Since 2^9 = 512 < 1,000 <= 2^10 = 1,024, at most 10 comparisons are needed.",
    "Comparisons = ceiling of log2(n + 1).", check="math.ceil(math.log2(1001))", extra_seconds=15)
bigo("medium", "What is the time complexity of this loop?",
     "def f(n):\n    i = 1\n    while i < n:\n        work()\n        i = i * 2", "O(log n)",
     [("O(n)", "i doubles each time, so it reaches n in far fewer than n steps."), ("O(n/2)", "Doubling, not adding 2."), ("O(1)", "The number of steps still grows with n.")],
     ["i goes 1, 2, 4, 8 ...", "How many doublings reach n?", "log2 n."],
     "i doubles each pass, so the loop runs about log2 n times: O(log n).", "Doubling or halving loop = O(log n).")
bigo("medium", "Find the time complexity of this function.",
     "def f(n):\n    for i in range(n):\n        for j in range(i):\n            work()", "O(n^2)",
     [("O(n log n)", "The inner loop grows linearly with i, not logarithmically."), ("O(n)", "The inner loop runs up to n - 1 times."), ("O(log n)", "Nothing is halved.")],
     ["The inner loop runs i times.", "Total = 0 + 1 + ... + (n - 1).", "That is n(n - 1) / 2."],
     "work() runs 0 + 1 + ... + (n - 1) = n(n - 1)/2 times, which grows like n^2.", "Triangle of work is still O(n^2).")
bigo("medium", "These two loops run one after the other. What is the overall complexity?",
     "def f(n):\n    for i in range(n):\n        work()\n    for j in range(n):\n        work()", "O(n)",
     [("O(n^2)", "The loops are one after another, not nested."), ("O(2^n)", "Nothing doubles per step."), ("O(n log n)", "No loop is logarithmic.")],
     ["Loops in sequence add.", "n + n = 2n.", "Constants are dropped."],
     "The loops run n times each, one after the other: 2n steps, which is O(n).", "Sequential loops add; nested loops multiply.")
bigo("medium", "The inner loop doubles j each time. What is the time complexity?",
     "def f(n):\n    for i in range(n):\n        j = 1\n        while j < n:\n            work()\n            j = j * 2", "O(n log n)",
     [("O(n^2)", "The inner loop runs about log n times, not n."), ("O(log n)", "The outer loop still runs n times."), ("O(n)", "The inner loop adds a log n factor.")],
     ["The outer loop runs n times.", "The inner loop doubles: about log2 n steps.", "Multiply."],
     "n outer steps times about log2 n inner steps gives O(n log n).", "n times a doubling loop = n log n.")
sqlq("medium", "COUNT(*) and COUNT(column) differ here. What does this query return?", [EMP],
     "SELECT COUNT(salary) FROM employees;", "4",
     [("5", "COUNT(salary) skips the NULL salary."), ("0", "Only NULLs are skipped, not every row."), ("NULL", "COUNT never returns NULL.")],
     ["COUNT(column) counts non-NULL values.", "One salary is NULL.", "5 rows minus 1."],
     "COUNT(salary) ignores NULLs; Kabir's salary is NULL, so the answer is 4 (COUNT(*) would give 5).",
     "Aggregates skip NULLs (except COUNT(*)).")
sqlq("medium", "Which departments does this grouped query list?", [EMP],
     "SELECT dept FROM employees\nGROUP BY dept\nHAVING COUNT(*) > 1\nORDER BY dept;", "HR, IT",
     [("HR, IT, Sales", "Sales has only one employee."), ("IT", "HR also has two employees."), ("Sales", "HAVING keeps groups with more than one row.")],
     ["Group the rows by dept.", "Count rows per group.", "Keep groups with more than 1."],
     "Groups: IT 2, HR 2, Sales 1. HAVING COUNT(*) > 1 keeps HR and IT.", "WHERE filters rows, HAVING filters groups.")
sqlq("medium", "What total does this query return for Pune?", [ORD],
     "SELECT SUM(amount) FROM orders\nWHERE city = 'Pune';", "2350",
     [("1650", "Missed one of the three Pune orders."), ("6950", "Added every order, not just Pune."), ("3", "That is the count of Pune orders.")],
     ["Find the Pune rows.", "Orders 101, 103 and 106.", "1200 + 450 + 700."],
     "Pune orders are 1200, 450 and 700, which add to 2350.", "SUM after WHERE.")
sqlq("medium", "How many different cities does this query count?", [ORD],
     "SELECT COUNT(DISTINCT city) FROM orders;", "3",
     [("6", "That counts all rows, not distinct cities."), ("2", "Pune, Delhi and Kochi make three."), ("4", "There are four customers, but three cities.")],
     ["DISTINCT removes repeats.", "List the cities once each.", "Pune, Delhi, Kochi."],
     "The cities are Pune, Delhi and Kochi, so COUNT(DISTINCT city) is 3.", "COUNT(DISTINCT x) = number of different values.")
sqlq("medium", "This query is a common way to find the second-highest value. What does it return?", [ORD],
     "SELECT amount FROM orders\nORDER BY amount DESC\nLIMIT 1 OFFSET 1;", "1500",
     [("2300", "OFFSET 1 skips the highest."), ("1200", "That is the third highest."), ("800", "The sort is descending, not ascending.")],
     ["Sort amounts from high to low.", "2300, 1500, 1200 ...", "Skip one, take one."],
     "Sorted high to low: 2300, 1500, 1200, ... OFFSET 1 skips 2300 and LIMIT 1 takes 1500.", "ORDER BY DESC + OFFSET 1 = second highest.")
sqlq("medium", "How many rows does this INNER JOIN return?", [CUST, BUY],
     "SELECT c.name, p.item\nFROM customers c\nJOIN purchases p ON p.cid = c.cid;", "3",
     [("4", "Purchase 14 has cid 5, which matches no customer."), ("6", "Not every pair of rows is joined; only matching cids."), ("16", "That would be a cross join (4 x 4).")],
     ["INNER JOIN keeps only matching pairs.", "Check each purchase's cid.", "cid 5 has no customer."],
     "Purchases 11 and 12 match Arun, 13 matches Chitra, and 14 (cid 5) matches nobody: 3 rows.",
     "INNER JOIN = matches only.", rows=True)
sqlq("medium", "With a LEFT JOIN instead, how many rows come back?", [CUST, BUY],
     "SELECT c.name, p.item\nFROM customers c\nLEFT JOIN purchases p ON p.cid = c.cid;", "5",
     [("3", "That is the INNER JOIN; LEFT JOIN also keeps customers with no purchase."), ("4", "Arun has two purchases, so he appears twice."), ("6", "The purchase with cid 5 is not on the left side, so it is not added.")],
     ["Every customer appears at least once.", "Arun appears twice (two purchases).", "Bela and Dev appear once with NULL items."],
     "Arun 2 rows, Bela 1 (NULL item), Chitra 1, Dev 1 (NULL item): 5 rows. The orphan purchase (cid 5) is dropped because it is on the right side.",
     "LEFT JOIN keeps every left row.", rows=True)
add("medium", "dbms", "A table is in First Normal Form (1NF) when:", "Every column holds single, atomic values with no repeating groups",
    [("It has no partial dependencies", "That is the extra rule of 2NF."),
     ("It has no transitive dependencies", "That is the extra rule of 3NF."),
     ("It has at least one foreign key", "Foreign keys are not part of 1NF.")],
    ["Think of a phone column holding '98xxx, 97xxx'.", "Split it into one value per cell.", "Atomic values."],
    "1NF requires atomic values in each cell and no repeating groups; multiple phone numbers in one cell break it.",
    "1NF = one value per cell.")
add("medium", "dbms", "A table with key (student_id, course_id) also stores student_name, which depends only on student_id. Which normal form does this break?", "Second Normal Form (2NF)",
    [("First Normal Form (1NF)", "Values can still be atomic."),
     ("Third Normal Form (3NF) only", "It breaks 2NF first, because of the partial dependency."),
     ("BCNF only", "The problem is a partial dependency, caught already at 2NF.")],
    ["The key has two columns.", "student_name depends on part of the key.", "That is a partial dependency."],
    "2NF forbids non-key columns that depend on only part of a composite key. student_name depends on student_id alone, so move it to a students table.",
    "Partial dependency = 2NF problem.")
add("medium", "dbms", "In an employees table, dept_name depends on dept_id, which depends on emp_id (the key). Which normal form removes this?", "Third Normal Form (3NF)",
    [("First Normal Form (1NF)", "1NF is about atomic values."),
     ("Second Normal Form (2NF)", "2NF is about partial dependencies on a composite key; here the key is one column."),
     ("Fourth Normal Form (4NF)", "4NF deals with multi-valued dependencies.")],
    ["emp_id decides dept_id, and dept_id decides dept_name.", "dept_name depends on the key only through another column.", "That is a transitive dependency."],
    "3NF removes transitive dependencies: non-key columns must depend on the key directly. Move dept_name into a departments table keyed by dept_id.",
    "Transitive dependency = 3NF problem.")
add("medium", "dbms", "In ACID, which property means a transaction happens completely or not at all?", "Atomicity",
    [("Consistency", "Consistency keeps the database valid by its rules."),
     ("Isolation", "Isolation keeps concurrent transactions from interfering."),
     ("Durability", "Durability keeps committed data after a crash.")],
    ["Think of a money transfer: debit and credit.", "Both happen or neither does.", "Indivisible, like an atom."],
    "Atomicity: all operations in a transaction succeed together or are all rolled back.", "Atomic = all or nothing.")
add("medium", "dbms", "After a transaction commits, the power fails. When the database restarts, the committed data is still there. Which ACID property is this?", "Durability",
    [("Atomicity", "Atomicity is about all-or-nothing, not surviving crashes."),
     ("Isolation", "Isolation is about concurrent transactions."),
     ("Consistency", "Consistency is about valid states.")],
    ["Committed means permanent.", "Logs written to disk make it possible.", "It lasts."],
    "Durability guarantees that once committed, data survives crashes, usually through a write-ahead log on disk.", "Durable = survives a crash.")
add("medium", "dbms", "What is the difference between DELETE and TRUNCATE in SQL?", "DELETE removes chosen rows (with WHERE); TRUNCATE removes all rows at once and usually cannot use WHERE",
    [("TRUNCATE removes the table's structure too", "That is DROP."),
     ("DELETE removes the table's structure", "DELETE removes rows only."),
     ("They are exactly the same", "They differ in filtering, speed and logging.")],
    ["One can filter with WHERE.", "The other empties the whole table quickly.", "DROP removes the table itself."],
    "DELETE removes rows that match a WHERE (or all rows) one by one; TRUNCATE quickly empties the whole table; DROP removes the table itself.",
    "DELETE some, TRUNCATE all, DROP the table.")
add("medium", "os", "Which is NOT one of the four conditions needed for a deadlock?", "Preemption of resources",
    [("Mutual exclusion", "This is one of the four conditions."),
     ("Hold and wait", "This is one of the four conditions."),
     ("Circular wait", "This is one of the four conditions.")],
    ["The four are mutual exclusion, hold and wait, no preemption, circular wait.", "One option is the opposite of a condition.", "If resources can be taken away, deadlock breaks."],
    "Deadlock needs mutual exclusion, hold and wait, no preemption and circular wait. Allowing preemption breaks one of them, so it prevents deadlock.",
    "Remove any one condition, no deadlock.")
add("medium", "os", "Round-robin CPU scheduling gives each process:", "A fixed time slice in turn, then moves it to the back of the queue",
    [("The CPU until it finishes", "That is first-come, first-served (non-preemptive)."),
     ("The CPU in order of shortest job first", "That is SJF."),
     ("Priority by memory size", "Memory size does not set the order.")],
    ["Everyone gets a turn.", "Each turn has a time limit.", "Then back to the end of the line."],
    "Round robin gives each ready process a time quantum in turn; unfinished processes go to the back of the ready queue.",
    "Round robin = take turns, fixed slices.")
add("medium", "os", "What is virtual memory?", "A technique that lets programs use more memory than the physical RAM by keeping some pages on disk",
    [("Memory inside the CPU", "That is cache or registers."),
     ("Memory that exists only in the cloud", "Virtual memory is a local OS technique."),
     ("A faster kind of RAM chip", "It is a technique, not a chip.")],
    ["Programs see a large address space.", "Unused pages move to disk.", "Paging."],
    "Virtual memory gives each process a large address space, mapping pages to RAM or to disk (swap) and loading them when needed.",
    "Virtual memory = RAM + disk, managed by pages.")
add("medium", "os", "What is a semaphore used for?", "Controlling access to shared resources by several processes or threads",
    [("Storing files", "File systems store files."),
     ("Translating virtual addresses", "That is the MMU and page tables."),
     ("Scheduling disk reads", "That is disk scheduling.")],
    ["It is a counter with wait and signal operations.", "It prevents race conditions.", "A binary one works like a lock."],
    "A semaphore is a counter with atomic wait (P) and signal (V) operations used to synchronise access to shared resources.",
    "Semaphore = counter for synchronisation.")
add("medium", "rest", "A POST request successfully creates a new user. Which status code fits best?", "201 Created",
    [("200 OK", "200 is fine for general success, but 201 says a resource was created."),
     ("204 No Content", "204 means success with no body, typical for DELETE."),
     ("302 Found", "302 is a redirect.")],
    ["Something new now exists.", "It is a 2xx code.", "Its name says it."],
    "201 Created signals that the request created a new resource, often with a Location header pointing to it.", "Created = 201.")
add("medium", "rest", "Which status code means the client is logged in but not allowed to access the resource?", "403 Forbidden",
    [("401 Unauthorized", "401 means not authenticated (not logged in or bad credentials)."),
     ("404 Not Found", "404 means nothing is there."),
     ("500 Internal Server Error", "500 is a server-side failure.")],
    ["Identity is known.", "Permission is missing.", "Forbidden."],
    "401 means 'who are you?' (authentication needed); 403 means 'I know who you are, but you may not' (authorisation failed).",
    "401 = not logged in, 403 = not allowed.")
add("medium", "git", "What does git pull do?", "Fetches changes from the remote and merges them into the current branch",
    [("Uploads local commits to the remote", "That is git push."),
     ("Only downloads changes without merging", "That is git fetch."),
     ("Creates a new repository", "That is git init.")],
    ["It is two commands in one.", "fetch, then merge.", "It updates your branch."],
    "git pull = git fetch (download) + git merge (combine into the current branch); it can use rebase instead with --rebase.",
    "pull = fetch + merge.")
add("easy", "git", "What is the staging area (index) in Git?", "The place where changes are collected with git add before a commit",
    [("The remote server", "The remote is a separate repository."),
     ("A list of branches", "Branches are pointers to commits."),
     ("A backup folder", "It is not a backup.")],
    ["Files go there with git add.", "The next commit takes what is there.", "Between the working folder and the history."],
    "The staging area holds the exact changes that the next commit will record; git add puts changes there.", "Working folder, staging, commit.")
add("easy", "git", "What is a .gitignore file used for?", "Listing files and folders Git should not track, such as build output or secret files",
    [("Deleting files from the remote", "It does not delete anything."),
     ("Listing the project's contributors", "That is not its purpose."),
     ("Storing commit messages", "Commit messages live in the history.")],
    ["Some files should never be committed.", "node_modules and .env are common entries.", "Patterns, one per line."],
    "A .gitignore lists patterns of untracked files Git should ignore, like build folders, logs and local secret files.",
    "Never commit what .gitignore lists.")

# ============================================ HARD ============================================

bigo("hard", "This recursive function calls itself twice. What is its time complexity?",
     "def f(n):\n    if n <= 1:\n        work()\n        return\n    f(n - 1)\n    f(n - 1)", "O(2^n)",
     [("O(n)", "Each call makes two calls, so the number of calls doubles per level."), ("O(n^2)", "The call tree doubles at each of n levels: exponential, not quadratic."), ("O(log n)", "n only drops by 1 each level.")],
     ["Draw the call tree.", "Each level has twice as many calls.", "n levels."],
     "Each call spawns two calls with n - 1, so there are about 2^n calls: O(2^n).", "Two recursive calls on n - 1 = O(2^n).")
bigo("hard", "This function splits the problem in half twice and does linear work at each level. What is its complexity?",
     "def f(n):\n    if n <= 1:\n        work()\n        return\n    f(n // 2)\n    f(n // 2)\n    for i in range(n):\n        work()", "O(n log n)",
     [("O(n^2)", "Halving keeps each level's total at n, with log n levels."), ("O(n)", "There are log n levels, each with n work."), ("O(2^n)", "n halves each level, it does not drop by 1.")],
     ["T(n) = 2T(n/2) + n.", "Each level of the recursion does about n work.", "There are log2 n levels."],
     "T(n) = 2T(n/2) + O(n): about n work on each of log2 n levels, so O(n log n), like merge sort.", "2T(n/2) + n = n log n.")
bigo("hard", "What is the time complexity of this loop, which stops when i x i passes n?",
     "def f(n):\n    i = 1\n    while i * i <= n:\n        work()\n        i = i + 1", "O(√n)",
     [("O(n)", "The loop stops when i reaches about √n, not n."), ("O(log n)", "i grows by 1, not by doubling."), ("O(n^2)", "The loop runs fewer than n times.")],
     ["The loop runs while i^2 <= n.", "So i goes up to √n.", "One step per value of i."],
     "The loop continues while i^2 <= n, so it runs about √n times: O(√n).", "Loop to √n = O(√n).")
bigo("hard", "Here the inner loop's start depends on the outer loop. What is the complexity?",
     "def f(n):\n    i = n\n    while i > 0:\n        for j in range(i):\n            work()\n        i = i // 2", "O(n)",
     [("O(n log n)", "The inner loop shrinks by half each time: n + n/2 + n/4 + ... < 2n."), ("O(log n)", "The first inner loop alone runs n times."), ("O(n^2)", "The work halves each round.")],
     ["The inner loop runs i times.", "i goes n, n/2, n/4 ...", "Add up a halving series."],
     "Total work = n + n/2 + n/4 + ... which is less than 2n, so O(n).", "A halving series adds up to less than double the first term.")
sqlq("hard", "This NOT IN query surprises many people. How many names does it return?", [EMP],
     "SELECT name FROM employees\nWHERE salary NOT IN (\n  SELECT salary FROM employees WHERE dept = 'Sales'\n);", "0",
     [("4", "The subquery returns a NULL, which makes NOT IN unknown for every row."), ("5", "Even Kabir's own row is not returned."), ("1", "No row passes when the list has a NULL.")],
     ["What does the subquery return?", "Sales has only Kabir, whose salary is NULL.", "x NOT IN (NULL) is never true."],
     "The subquery returns (NULL). For any salary, 'x NOT IN (NULL)' is unknown, not true, so no row passes: 0 names. Use NOT EXISTS or filter NULLs.",
     "A NULL inside NOT IN empties the result.", rows=True)
sqlq("hard", "Which employees does this correlated subquery return?", [EMP],
     "SELECT name FROM employees e\nWHERE salary > (\n  SELECT AVG(salary) FROM employees\n  WHERE dept = e.dept\n)\nORDER BY name;", "Asha, Divya",
     [("Asha", "Divya earns more than the HR average too."), ("Asha, Divya, Meena", "Meena earns below the IT average of 60000."), ("Asha, Meena", "Meena is below the IT average; Divya is above the HR average.")],
     ["Work out each department's average.", "IT: (62000 + 58000) / 2 = 60000; HR: (45000 + 51000) / 2 = 48000.", "Compare each person with their own department."],
     "IT average 60000: Asha (62000) is above, Meena (58000) below. HR average 48000: Divya (51000) is above, Ravi below. Kabir's NULL never passes. Result: Asha, Divya.",
     "Correlated subquery = rerun per outer row.")
sqlq("hard", "The WHERE clause filters the right-hand table after a LEFT JOIN. How many rows are left?", [CUST, BUY],
     "SELECT c.name, p.item\nFROM customers c\nLEFT JOIN purchases p ON p.cid = c.cid\nWHERE p.item <> 'Pen';", "2",
     [("4", "Rows with a NULL item fail p.item <> 'Pen', so Bela and Dev drop out."), ("5", "That is the LEFT JOIN before the WHERE."), ("3", "Only Book and Bag survive, two rows.")],
     ["First do the LEFT JOIN: 5 rows.", "NULL <> 'Pen' is unknown, so those rows fail.", "Pen fails too."],
     "The LEFT JOIN gives Pen, Book, NULL (Bela), Bag, NULL (Dev). The WHERE drops Pen and both NULL rows, leaving Book and Bag: 2 rows. Put such a filter in the ON clause to keep unmatched customers.",
     "WHERE on the right table can undo a LEFT JOIN.", rows=True)
sqlq("hard", "Which roll numbers does this query return?", [MARKS],
     "SELECT roll FROM marks\nGROUP BY roll\nHAVING MIN(score) >= 60\nORDER BY roll;", "1, 3",
     [("1, 2, 3", "Roll 2 has a Physics score of 55."), ("2", "Roll 2 is the one that fails, with 55."), ("3", "Roll 1's lowest score is 64, which passes.")],
     ["Group by roll.", "Find each roll's lowest score.", "Keep those 60 or above."],
     "Lowest scores: roll 1 is 64, roll 2 is 55, roll 3 is 66. Rolls 1 and 3 have minimum 60 or more.",
     "HAVING MIN(x) >= k = every value passes.")
sqlq("hard", "UNION and UNION ALL differ. How many rows does this query return?", [ORD],
     "SELECT customer FROM orders WHERE city = 'Pune'\nUNION\nSELECT customer FROM orders WHERE amount > 1000;", "4",
     [("6", "That would be UNION ALL, which keeps duplicates."), ("3", "Joseph comes from the second part."), ("5", "UNION removes every duplicate, including Anil and Sara repeats.")],
     ["First part: Anil, Anil, Lata.", "Second part: Anil, Joseph, Sara.", "UNION removes duplicates."],
     "Pune gives Anil, Anil, Lata; amount > 1000 gives Anil, Joseph, Sara. UNION keeps distinct names: Anil, Lata, Joseph, Sara = 4 rows.",
     "UNION = distinct, UNION ALL = keep all.", rows=True)
add("hard", "dbms", "Two transactions read the same row; one updates it and commits while the other still works with the old value. Which ACID property guards against such interference?", "Isolation",
    [("Atomicity", "Atomicity is all-or-nothing within one transaction."),
     ("Durability", "Durability is about surviving crashes."),
     ("Normalisation", "Normalisation is a design process, not part of ACID.")],
    ["The problem is concurrent transactions.", "Each should behave as if alone.", "Isolation levels control how strictly."],
    "Isolation makes concurrent transactions behave as if run one after another; isolation levels (read committed, repeatable read, serializable) control which anomalies can occur.",
    "Concurrency problems = isolation.")
add("hard", "dbms", "What does an index on a column mainly trade off?", "Faster reads and searches for slower writes and more storage",
    [("Faster writes for slower reads", "Indexes speed up reads and slow down writes."),
     ("Less storage for faster everything", "Indexes take extra space."),
     ("Security for speed", "Indexes are about performance, not security.")],
    ["An index is an extra structure, often a B-tree.", "It must be updated on every insert and update.", "Reads can skip a full scan."],
    "An index (usually a B-tree) lets queries find rows without scanning the table, but every insert, update and delete must also update the index, and it uses space.",
    "Indexes: read fast, write slower.")
add("hard", "dbms", "A table has a candidate key (roll_no) and also (email). Which statement is true?", "Either could be chosen as the primary key; the other remains an alternate key",
    [("Both must be the primary key together", "Each alone already identifies rows."),
     ("Neither can be the primary key", "Any candidate key can be chosen."),
     ("Email becomes a foreign key automatically", "A foreign key refers to another table.")],
    ["A candidate key is a minimal unique identifier.", "A table can have several.", "One is chosen as primary."],
    "Each candidate key uniquely identifies rows. One is chosen as the primary key; the others become alternate (unique) keys.",
    "Candidates compete; one wins primary.")
add("hard", "os", "Three processes arrive at time 0 with burst times 8, 4 and 2 ms. Using non-preemptive Shortest Job First, what is the average waiting time?", "2.67 ms",
    [("6.67 ms", "That is first-come, first-served order (8, 4, 2)."), ("4 ms", "Waiting times are 0, 2 and 6, which average 8/3."), ("0 ms", "Only the first process waits 0.")],
    ["Run the shortest first: 2, 4, 8.", "Waiting times: 0, 2, 6.", "Average = 8 / 3."],
    "SJF runs 2, then 4, then 8 ms. Waits are 0, 2 and 2 + 4 = 6, so the average is 8/3 = 2.67 ms (rounded).",
    "SJF minimises average waiting time.", check="round(Fraction(0 + 2 + 6, 3), 2)", values=[2.67, 6.67, 4, 0], extra_seconds=30)
add("hard", "os", "What is thrashing in an operating system?", "The system spends most of its time swapping pages in and out instead of doing useful work",
    [("A CPU running at full speed on useful work", "High CPU use from real work is not thrashing."),
     ("A hard disk being formatted", "Formatting is a separate operation."),
     ("Two processes waiting for each other forever", "That is deadlock.")],
    ["It happens when memory is too small for the active pages.", "Page faults pile up.", "The disk is busy, the CPU is idle."],
    "Thrashing occurs when processes need more pages than fit in RAM: constant page faults keep the disk busy and useful work collapses.",
    "Too little RAM, too many page faults.")
add("hard", "rest", "Which HTTP methods are idempotent, meaning repeating the same request has the same effect as sending it once?", "GET, PUT and DELETE",
    [("POST and PATCH only", "POST usually creates a new resource each time; it is not idempotent."),
     ("Only POST", "POST is the classic non-idempotent method."),
     ("None; every request changes the server", "GET, PUT and DELETE are idempotent by definition.")],
    ["Deleting the same item twice leaves it deleted.", "PUT sets a resource to a given state.", "POST may create duplicates."],
    "GET, HEAD, PUT and DELETE are idempotent: repeating them leaves the server in the same state. POST (and usually PATCH) are not.",
    "PUT sets, POST adds.")
add("hard", "rest", "A REST API is described as 'stateless'. What does this mean?", "Each request carries everything the server needs; the server keeps no client session between requests",
    [("The server stores no data at all", "Servers still keep data in databases."),
     ("Requests cannot change data", "Stateless APIs can still create and update data."),
     ("Only GET requests are allowed", "All methods are allowed.")],
    ["Think about login tokens sent with every request.", "Any server can handle any request.", "No memory of the previous call."],
    "Statelessness means the server does not remember client context between requests; each request includes credentials and data needed, which helps scaling.",
    "Stateless = every request stands alone.")
add("hard", "git", "What is the difference between git merge and git rebase when bringing main's changes into a feature branch?",
    "Merge adds a merge commit and keeps history as it happened; rebase replays your commits on top of main for a straight line",
    [("Rebase deletes the main branch", "Rebase rewrites your branch's commits; it does not delete main."),
     ("Merge rewrites the commit hashes of main", "Merge leaves existing commits unchanged."),
     ("They are identical", "They produce different histories.")],
    ["One keeps history exactly, one rewrites your commits.", "Rewritten commits get new hashes.", "Do not rebase shared branches."],
    "Merge creates a merge commit joining both histories. Rebase re-applies your commits on top of main, giving a linear history with new commit hashes, so avoid rebasing branches others use.",
    "Merge preserves, rebase rewrites.")
add("hard", "git", "You pushed a bad commit to a shared main branch. What is the safest way to undo it?", "git revert the commit, which adds a new commit that undoes it",
    [("git reset --hard to an older commit and force-push", "Rewriting shared history breaks everyone else's copies."),
     ("Delete the repository and push again", "That destroys history for everyone."),
     ("git stash", "stash saves uncommitted local changes; it does not undo a pushed commit.")],
    ["Others may already have the commit.", "Do not rewrite shared history.", "Add a new commit that reverses it."],
    "git revert creates a new commit that undoes the bad one without rewriting history, so collaborators are not disrupted.",
    "Shared branch: revert, don't reset.")
add("hard", "data-structures", "Why can the worst-case lookup in a hash table become O(n)?", "If many keys collide into the same bucket, a lookup must scan them all",
    [("Because hash functions are always slow", "Hashing a key is usually O(1)."),
     ("Because the table is sorted", "Hash tables are not sorted."),
     ("Because keys must be numbers", "Keys can be strings or other types.")],
    ["Collisions put several keys in one bucket.", "In the worst case, all keys share one bucket.", "Then the bucket is a list of n items."],
    "With a poor hash or crafted input, many keys land in one bucket; lookup then scans that chain, which can be O(n). Good hashing and resizing keep it O(1) on average.",
    "Average O(1), worst O(n).")

add("hard", "dbms", "Why do most databases use B-trees (or B+ trees) for indexes rather than binary search trees?",
    "Each node holds many keys, so the tree is shallow and a lookup needs very few disk reads",
    [("B-trees need no sorting", "B-trees keep keys sorted."),
     ("Binary trees cannot store numbers", "They can store any comparable keys."),
     ("B-trees use less memory than any other structure", "Memory is not the main reason; disk reads are.")],
    ["Disk reads are slow compared with memory.", "A wide node fits one disk page.", "Fewer levels means fewer reads."],
    "A B-tree node stores hundreds of keys (a disk page), so even millions of rows need only 3 or 4 levels; each level is one disk read.",
    "Wide and shallow = few disk reads.")

QUESTIONS = t.done()
