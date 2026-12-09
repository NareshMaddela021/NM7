from kit import JAVA, JS_LINES, LANGS, X, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"


def mk(lang, v):
    """A main body, (top, body), or for Java ("", body, classes) with the classes after Main."""
    if isinstance(v, tuple) and len(v) == 3:
        return JAVA(v[1].strip("\n"), top=v[0].strip("\n"), after=v[2].strip("\n") + "\n")
    return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)


def W(c, cpp, java, js, **kw):
    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


def J(classes, body):
    return ("", body, classes)


JSL = JS_LINES + "\nlet pos = 0;\n"

N = {
    "c": "C has no classes: a struct holds the data, and plain functions take a pointer to the struct (p->field) to read or change it.",
    "cpp": "A C++ class lists its fields and methods; public: lets code outside the class use them. Inside a method, fields are used by name (this-> is optional).",
    "java": "Each Java class here sits in the same file after Main, without public. Inside a method, fields are used by name (this. is optional).",
    "javascript": "A JavaScript class has a constructor and methods; fields are set and read with this.",
}
N_KIND = {"c": "C has no inheritance: one struct has a kind field, and the functions check it to act differently for each kind."}
N_EMBED = {"c": "C has no inheritance: the child struct keeps the parent struct as its first field (base), and the child's functions call the parent's functions on it."}


def nt(c=None, cpp=None, java=None, js=None):
    """The standard notes, with a sentence added (or a note replaced, when it starts with '=')."""
    out = dict(N)
    for lang, v in zip(LANGS, (c, cpp, java, js)):
        if v:
            out[lang] = v[1:] if v.startswith("=") else out[lang] + " " + v
    return out


LEARN = {
    "c": [
        "C has no classes or objects. The usual way is a struct for the data, like struct Dog { char name[50]; };, and functions that work on it.",
        "A function that sets up or changes a struct takes a pointer: void initDog(struct Dog *d, const char *name). Inside, d->name means (*d).name.",
        "Call it with the address of the struct: initDog(&d, \"Moti\");. Passing the struct itself would only change a copy.",
        "There is no inheritance: a struct can keep another struct as a field (base), or have a kind field that the functions check.",
        "A global variable (outside every function) plays the part of something shared by all the structs, like a counter of how many were made.",
    ],
    "cpp": [
        "A class is a blueprint, and an object is one thing made from it: class Dog { ... }; then Dog d(\"Moti\");.",
        "A constructor has the class's name and runs when an object is made; it sets the fields: Dog(string n) { name = n; }.",
        "Methods are functions inside the class; they can use the fields directly: d.bark(). public: lets code outside use what follows; private: hides it.",
        "Inheritance: class Puppy : public Dog { ... }; gets everything from Dog. A virtual method can be overridden in the child, and Dog::bark() calls the parent's version.",
        "Overloading << lets cout print an object; a static field is shared by all objects of the class.",
    ],
    "java": [
        "A class is a blueprint, and an object is one thing made from it: class Dog { ... } then Dog d = new Dog(\"Moti\");.",
        "A constructor has the class's name and runs when an object is made; it sets the fields: Dog(String name) { this.name = name; }.",
        "Methods are functions inside the class; they can use the fields directly: d.bark(). private hides a field from code outside the class.",
        "Inheritance: class Puppy extends Dog { ... } gets everything from Dog and can override methods. super(...) runs the parent's constructor, super.bark() its method.",
        "toString() returns the text shown when an object is printed. A static field is shared by all objects; other fields belong to one object.",
    ],
    "javascript": [
        "A class is a blueprint, and an object is one thing made from it: class Dog { ... } then const d = new Dog(\"Moti\");.",
        "constructor(name) runs when an object is made and sets its fields: this.name = name;.",
        "Methods are functions inside the class, written without the word function; inside them, this is the object: d.bark().",
        "Inheritance: class Puppy extends Dog { ... } gets everything from Dog and can override methods. super(...) runs the parent's constructor, super.bark() its method.",
        "toString() returns the text String(obj) shows (console.log does not call it by itself). A static field is shared by the class; this fields belong to one object.",
    ],
}

DOG = {
    "c": ('struct Dog {\n    char name[50];\n};\n\nvoid initDog(struct Dog *d, const char *name) {\n    strcpy(d->name, name);\n}\n\nvoid bark(struct Dog *d) {\n    printf("%s says woof\\n", d->name);\n}',
          'struct Dog d;\ninitDog(&d, "Moti");\nprintf("%s\\n", d.name);\nbark(&d);'),
    "cpp": ('class Dog {\npublic:\n    string name;\n\n    Dog(string n) {\n        name = n;\n    }\n\n    string bark() {\n        return name + " says woof";\n    }\n};', 'Dog d("Moti");\ncout << d.name << endl;\ncout << d.bark() << endl;'),
    "java": J('class Dog {\n    String name;\n\n    Dog(String name) {\n        this.name = name;\n    }\n\n    String bark() {\n        return name + " says woof";\n    }\n}', 'Dog d = new Dog("Moti");\nSystem.out.println(d.name);\nSystem.out.println(d.bark());'),
    "javascript": ('class Dog {\n    constructor(name) {\n        this.name = name;\n    }\n\n    bark() {\n        return this.name + " says woof";\n    }\n}', 'const d = new Dog("Moti");\nconsole.log(d.name);\nconsole.log(d.bark());'),
}
EXAMPLE = {lang: mk(lang, DOG[lang]) for lang in LANGS}

_P1 = {"c": mk("c", ("struct Box {\n    int size;\n};", 'struct Box b = {3};\nb.size += 2;\nprintf("%d\\n", b.size);')),
       "cpp": mk("cpp", ("class Box {\npublic:\n    int size;\n\n    Box(int s) {\n        size = s;\n    }\n};", "Box b(3);\nb.size += 2;\ncout << b.size << endl;")),
       "java": mk("java", J("class Box {\n    int size;\n\n    Box(int size) {\n        this.size = size;\n    }\n}", "Box b = new Box(3);\nb.size += 2;\nSystem.out.println(b.size);")),
       "javascript": mk("javascript", ("class Box {\n    constructor(size) {\n        this.size = size;\n    }\n}", "const b = new Box(3);\nb.size += 2;\nconsole.log(b.size);"))}
_P2 = {"c": mk("c", ("struct Thing {\n    char kind;\n};\n\nchar hi(struct Thing t) {\n    if (t.kind == 'b') {\n        return 'B';\n    }\n    return 'A';\n}", "struct Thing a = {'a'};\nstruct Thing b = {'b'};\nprintf(\"%c%c\\n\", hi(a), hi(b));")),
       "cpp": mk("cpp", ('class A {\npublic:\n    virtual string hi() {\n        return "A";\n    }\n};\n\nclass B : public A {\npublic:\n    string hi() override {\n        return "B";\n    }\n};', "A a;\nB b;\ncout << a.hi() + b.hi() << endl;")),
       "java": mk("java", J('class A {\n    String hi() {\n        return "A";\n    }\n}\n\nclass B extends A {\n    String hi() {\n        return "B";\n    }\n}', "System.out.println(new A().hi() + new B().hi());")),
       "javascript": mk("javascript", ('class A {\n    hi() {\n        return "A";\n    }\n}\n\nclass B extends A {\n    hi() {\n        return "B";\n    }\n}', "console.log(new A().hi() + new B().hi());"))}
_P3 = {"c": mk("c", ("int made = 0;\n\nstruct C {\n    int id;\n};\n\nstruct C makeC(void) {\n    made++;\n    struct C c = {made};\n    return c;\n}", 'makeC();\nmakeC();\nprintf("%d\\n", made);')),
       "cpp": mk("cpp", ("class C {\npublic:\n    static int count;\n\n    C() {\n        count++;\n    }\n};\n\nint C::count = 0;", "C a;\nC b;\ncout << C::count << endl;")),
       "java": mk("java", J("class C {\n    static int count = 0;\n\n    C() {\n        count++;\n    }\n}", "new C();\nnew C();\nSystem.out.println(C.count);")),
       "javascript": mk("javascript", ("class C {\n    static count = 0;\n\n    constructor() {\n        C.count++;\n    }\n}", "new C();\nnew C();\nconsole.log(C.count);"))}
_B1 = {"c": mk("c", ("struct P {\n    int n;\n};\n\nint show() {\n    return p->n;\n}", 'struct P p = {1};\nprintf("%d\\n", show());')),
       "cpp": mk("cpp", ("class P {\npublic:\n    int n = 1;\n\n    static int show() {\n        return n;\n    }\n};", "cout << P::show() << endl;")),
       "java": mk("java", J("class P {\n    int n = 1;\n\n    static int show() {\n        return n;\n    }\n}", "System.out.println(P.show());")),
       "javascript": mk("javascript", ("class P {\n    constructor(n) {\n        this.n = n;\n    }\n\n    show() {\n        return n;\n    }\n}", "console.log(new P(1).show());"))}
_B1_MARK = {"c": ("int n;", "return p->n", "show());"), "cpp": ("int n = 1", "return n", "P::show()"), "java": ("int n = 1", "return n", "P.show()"), "javascript": ("this.n = n", "return n;", "new P(1)")}
_B1_WHY = {"c": "show has no parameter, so there is no p inside it. It needs struct P *p as a parameter.",
           "cpp": "A static method belongs to the class, not to one object, so it has no n to read.",
           "java": "A static method belongs to the class, not to one object, so it has no n to read.",
           "javascript": "n is not a variable inside show; the field is this.n."}
_B2 = {"c": mk("c", ("struct User {\n    char name[50];\n};\n\nvoid initUser(struct User u, const char *name) {\n    strcpy(u.name, name);\n}", 'struct User u = {""};\ninitUser(u, "Asha");\nprintf("%s\\n", u.name);')),
       "cpp": mk("cpp", ("class User {\npublic:\n    string name;\n\n    User(string name) {\n        name = name;\n    }\n};", 'cout << User("Asha").name << endl;')),
       "java": mk("java", J("class User {\n    String name;\n\n    User(String name) {\n        name = name;\n    }\n}", 'System.out.println(new User("Asha").name);')),
       "javascript": mk("javascript", ("class User {\n    constructor(name) {\n        name = name;\n    }\n}", 'console.log(new User("Asha").name);'))}
_B2_OPTS = {"c": ["initUser gets a copy of u; it must take a pointer, struct User *u, and be called with &u", "strcpy cannot copy names", "name must be global", "Nothing is wrong"],
            "cpp": ["It must be this->name = name; the parameter hides the field", "The constructor must return the name", "name must be global", "Nothing is wrong"],
            "java": ["It must be this.name = name; the parameter hides the field", "The constructor must return the name", "name must be static", "Nothing is wrong"],
            "javascript": ["It must be this.name = name", "The constructor must return the name", "name must be global", "Nothing is wrong"]}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["3", "5", "2", "An error"], 1, "The size starts at 3 and 2 is added to it."),
        predict("What does this print?", _P2[lang], ["AA", "AB", "BB", "BA"], 1, {"c": "hi checks the kind: a gives A and b gives B."}.get(lang, "B overrides hi, so the B object says B.")),
        predict("What does this print?", _P3[lang], ["0", "1", "2", "An error"], 2, {"c": "made is global, and each call adds 1."}.get(lang, "count is shared by the class, and each new object adds 1.")),
        bug("Which line causes an error?", _B1[lang], [line_of(_B1[lang], m) for m in _B1_MARK[lang]] + ["No line"], 1, _B1_WHY[lang]),
        bug("This should remember the name. What is wrong?", _B2[lang], _B2_OPTS[lang], 0, {"c": "Changing a copy leaves the original struct as it was."}.get(lang, "name = name gives the parameter its own value; the field stays empty.")),
    ]
    for lang in LANGS
}

# shapes used by several problems
RECT = {
    "c": "struct Rectangle {\n    int w;\n    int h;\n};\n\nint area(struct Rectangle *r) {\n    return r->w * r->h;\n}",
    "cpp": "class Rectangle {\npublic:\n    int w, h;\n\n    Rectangle(int w, int h) {\n        this->w = w;\n        this->h = h;\n    }\n\n    int area() {\n        return w * h;\n    }\n};",
    "java": "class Rectangle {\n    int w, h;\n\n    Rectangle(int w, int h) {\n        this.w = w;\n        this.h = h;\n    }\n\n    int area() {\n        return w * h;\n    }\n}",
    "javascript": "class Rectangle {\n    constructor(w, h) {\n        this.w = w;\n        this.h = h;\n    }\n\n    area() {\n        return this.w * this.h;\n    }\n}",
}
PERIM = {"c": "\n\nint perimeter(struct Rectangle *r) {\n    return 2 * (r->w + r->h);\n}", "cpp": "\n\n    int perimeter() {\n        return 2 * (w + h);\n    }",
         "java": "\n\n    int perimeter() {\n        return 2 * (w + h);\n    }", "javascript": "\n\n    perimeter() {\n        return 2 * (this.w + this.h);\n    }"}
READ_WH = {"c": 'int w, h;\nscanf("%d %d", &w, &h);\nstruct Rectangle r = {w, h};\n', "cpp": "int w, h;\ncin >> w >> h;\nRectangle r(w, h);\n",
           "java": SC + "Rectangle r = new Rectangle(sc.nextInt(), sc.nextInt());\n", "javascript": JS_LINES + "\nconst r = new Rectangle(Number(lines[0]), Number(lines[1]));\n"}
SHOW_AREA = {"c": 'printf("%d\\n", area(&r));', "cpp": "cout << r.area() << endl;", "java": "System.out.println(r.area());", "javascript": "console.log(r.area());"}
SHOW_PERIM = {"c": 'printf("%d\\n", perimeter(&r));', "cpp": "cout << r.perimeter() << endl;", "java": "System.out.println(r.perimeter());", "javascript": "console.log(r.perimeter());"}


def with_perim(lang, code):
    if lang in ("c",):
        return code + PERIM["c"]
    return code[: code.rstrip().rfind("}")].rstrip() + PERIM[lang] + "\n}" + (";" if lang == "cpp" else "")


def rect_prog(lang, perim=False):
    top = with_perim(lang, RECT[lang]) if perim else RECT[lang]
    body = READ_WH[lang] + SHOW_AREA[lang] + ("\n" + SHOW_PERIM[lang] if perim else "")
    return J(top, body) if lang == "java" else (top, body)


# a class with a name field and a speak method (inheritance problems)
ANIMAL = {
    "cpp": 'class Animal {\npublic:\n    string name;\n\n    Animal(string name) {\n        this->name = name;\n    }\n\n    virtual string speak() {\n        return name + " makes a sound";\n    }\n};',
    "java": 'class Animal {\n    String name;\n\n    Animal(String name) {\n        this.name = name;\n    }\n\n    String speak() {\n        return name + " makes a sound";\n    }\n}',
    "javascript": 'class Animal {\n    constructor(name) {\n        this.name = name;\n    }\n\n    speak() {\n        return this.name + " makes a sound";\n    }\n}',
}
ANIMAL_C = 'struct Animal {\n    char name[50];\n};\n\nvoid initAnimal(struct Animal *a, const char *name) {\n    strcpy(a->name, name);\n}\n\nvoid animalSpeak(struct Animal *a) {\n    printf("%s makes a sound\\n", a->name);\n}'


def cls_cpp(name, fields, ctor_args, ctor_body, methods="", extra=""):
    """A small C++ class: public fields, one constructor, then methods."""
    parts = [f"class {name} {{\npublic:"]
    parts.append("\n".join("    " + f for f in fields))
    if ctor_args is not None:
        body = "\n".join("        " + x for x in ctor_body.split("\n"))
        parts.append(f"\n    {name}({ctor_args}) {{\n{body}\n    }}")
    if methods:
        parts.append("\n" + "\n".join(("    " + x) if x else x for x in methods.strip("\n").split("\n")))
    return "\n".join(parts) + "\n};" + extra


def cls_java(name, fields, ctor_args, ctor_body, methods="", head=""):
    parts = [f"class {name}{head} {{"]
    parts.append("\n".join("    " + f for f in fields))
    if ctor_args is not None:
        body = "\n".join("        " + x for x in ctor_body.split("\n"))
        parts.append(f"\n    {name}({ctor_args}) {{\n{body}\n    }}")
    if methods:
        parts.append("\n" + "\n".join(("    " + x) if x else x for x in methods.strip("\n").split("\n")))
    return "\n".join(parts) + "\n}"


def cls_js(name, ctor_args, ctor_body, methods="", head=""):
    parts = [f"class {name}{head} {{"]
    if ctor_args is not None:
        body = "\n".join("        " + x for x in ctor_body.split("\n"))
        parts.append(f"    constructor({ctor_args}) {{\n{body}\n    }}")
    if methods:
        parts.append(("\n" if ctor_args is not None else "") + "\n".join(("    " + x) if x else x for x in methods.strip("\n").split("\n")))
    return "\n".join(parts) + "\n}"


STUDENT = {
    "c": 'struct Student {\n    char name[50];\n    int marks;\n};\n\nstruct Student makeStudent(const char *name, int marks) {\n    struct Student s;\n    strcpy(s.name, name);\n    s.marks = marks;\n    return s;\n}',
    "cpp": cls_cpp("Student", ["string name;", "int marks;"], "string name, int marks", "this->name = name;\nthis->marks = marks;"),
    "java": cls_java("Student", ["String name;", "int marks;"], "String name, int marks", "this.name = name;\nthis.marks = marks;"),
    "javascript": cls_js("Student", "name, marks", "this.name = name;\nthis.marks = marks;"),
}
BOOK = {
    "cpp": lambda body: cls_cpp("Book", ["string title;"], "string title", body),
    "java": lambda body: cls_java("Book", ["String title;"], "String title", body),
    "javascript": lambda body: cls_js("Book", "title", body),
}
CIRCLE = {
    "c": "struct Circle {\n    int r;\n};\n\ndouble circleArea(struct Circle *c) {\n    return 3.14159 * c->r * c->r;\n}",
    "cpp": cls_cpp("Circle", ["int r;"], "int r", "this->r = r;", "double area() {\n    return 3.14159 * r * r;\n}"),
    "java": cls_java("Circle", ["int r;"], "int r", "this.r = r;", "double area() {\n    return 3.14159 * r * r;\n}"),
    "javascript": cls_js("Circle", "r", "this.r = r;", "area() {\n    return 3.14159 * this.r * this.r;\n}"),
}
CIRCLE_MAIN = {"c": 'struct Circle c;\nscanf("%d", &c.r);\nprintf("%.2f\\n", circleArea(&c));', "cpp": "int r;\ncin >> r;\nCircle c(r);\ncout << fixed << setprecision(2) << c.area() << endl;",
               "java": SC + 'Circle c = new Circle(sc.nextInt());\nSystem.out.println(String.format("%.2f", c.area()));', "javascript": JS_LINES + "\nconst c = new Circle(Number(lines[0]));\nconsole.log(c.area().toFixed(2));"}
CIRCLE_BAD = {"c": ("circleArea(&c)", "circleArea()"), "cpp": ("c.area()", "c.area"), "java": ("c.area()", "c.area"), "javascript": ("c.area().toFixed(2)", "c.area")}

ITEM_C = 'struct Item {\n    char name[50];\n    int quantity;\n};\n\nstruct Item makeItemQty(const char *name, int quantity) {\n    struct Item it;\n    strcpy(it.name, name);\n    it.quantity = quantity;\n    return it;\n}'
ITEM_MAIN = {"c": 'struct Item a = makeItem("pen");\nstruct Item b = makeItemQty("book", 3);\nprintf("%s %d\\n", a.name, a.quantity);\nprintf("%s %d\\n", b.name, b.quantity);',
             "cpp": 'Item a("pen");\nItem b("book", 3);\ncout << a.name << " " << a.quantity << endl;\ncout << b.name << " " << b.quantity << endl;',
             "java": 'Item a = new Item("pen");\nItem b = new Item("book", 3);\nSystem.out.println(a.name + " " + a.quantity);\nSystem.out.println(b.name + " " + b.quantity);',
             "javascript": 'const a = new Item("pen");\nconst b = new Item("book", 3);\nconsole.log(a.name + " " + a.quantity);\nconsole.log(b.name + " " + b.quantity);'}

ACCOUNT_LOOP = {
    "c": 'struct Account acc = {0};\nchar cmd[20];\nint amount;\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    scanf("%d", &amount);\n    if (strcmp(cmd, "deposit") == 0) {\n        deposit(&acc, amount);\n    } else {\n        withdraw(&acc, amount);\n    }\n}\nprintf("%d\\n", acc.balance);',
    "cpp": 'Account acc;\nstring cmd;\nint amount;\nwhile (cin >> cmd && cmd != "end") {\n    cin >> amount;\n    if (cmd == "deposit") {\n        acc.deposit(amount);\n    } else {\n        acc.withdraw(amount);\n    }\n}\ncout << acc.balance << endl;',
    "java": SC + 'Account acc = new Account();\nwhile (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    int amount = sc.nextInt();\n    if (cmd.equals("deposit")) {\n        acc.deposit(amount);\n    } else {\n        acc.withdraw(amount);\n    }\n}\nSystem.out.println(acc.balance);',
    "javascript": JSL + 'const acc = new Account();\nwhile (lines[pos] !== "end") {\n    const [cmd, amount] = lines[pos++].split(" ");\n    if (cmd === "deposit") {\n        acc.deposit(Number(amount));\n    } else {\n        acc.withdraw(Number(amount));\n    }\n}\nconsole.log(acc.balance);',
}
WITHDRAW = 'if (amount > balance) {\n    PRINT("Not enough money");\n} else {\n    balance -= amount;\n}'
PR = {"cpp": lambda s: s.replace('PRINT("Not enough money");', 'cout << "Not enough money" << endl;'),
      "java": lambda s: s.replace('PRINT("Not enough money");', 'System.out.println("Not enough money");'),
      "javascript": lambda s: s.replace('PRINT("Not enough money");', 'console.log("Not enough money");').replace("balance", "this.balance")}


def ind(s, n=4):
    return "\n".join((" " * n + x) if x else x for x in s.split("\n"))


POINT_XY = {
    "cpp": cls_cpp("Point", ["int x, y;"], "int x, int y", "this->x = x;\nthis->y = y;"),
    "java": cls_java("Point", ["int x, y;"], "int x, int y", "this.x = x;\nthis.y = y;"),
    "javascript": cls_js("Point", "x, y", "this.x = x;\nthis.y = y;"),
}

PROBLEMS = [
    # 1 first class
    W(('struct Greeter {\n    const char *text;\n};\n\nvoid hello(struct Greeter *g) {\n    printf("%s\\n", g->text);\n}', 'struct Greeter g = {"Hello from an object"};\nhello(&g);'),
      (cls_cpp("Greeter", [], None, "", 'void hello() {\n    cout << "Hello from an object" << endl;\n}').replace("public:\n\n", "public:\n"), "Greeter g;\ng.hello();"),
      J(cls_java("Greeter", [], None, "", 'void hello() {\n    System.out.println("Hello from an object");\n}').replace("{\n\n", "{\n"), "Greeter g = new Greeter();\ng.hello();"),
      (cls_js("Greeter", None, "", 'hello() {\n    console.log("Hello from an object");\n}'), "const g = new Greeter();\ng.hello();"),
      title={"c": "First struct"}, text={"c": "Type this program. C has no classes: a struct holds the data, and a function takes a pointer to it and uses it."},
      hints={"c": ["struct Greeter has one field, text.", "hello(&g) passes the address of g; inside, g->text reads the field."], "cpp": ["public: lets main call hello.", "Make an object with Greeter g; and call the method with a dot."],
             "java": ["The class goes after Main in the same file.", "Make an object with new Greeter() and call the method with a dot."], "javascript": ["Methods are written without the word function.", "Make an object with new Greeter() and call the method with a dot."]},
      mistake={"c": "Writing g.text inside hello, where g is a pointer and needs g->text.", "cpp": "Forgetting public:, so main is not allowed to call hello.",
               "java": "Calling Greeter.hello() without an object, which needs a static method.", "javascript": "Forgetting new, which is an error for a class."},
      notes=N),
    # 2 constructor and fields
    W((STUDENT["c"], 'struct Student s = makeStudent("Asha", 90);\nprintf("%s\\n", s.name);\nprintf("%d\\n", s.marks);'),
      (STUDENT["cpp"], 'Student s("Asha", 90);\ncout << s.name << endl;\ncout << s.marks << endl;'),
      J(STUDENT["java"], 'Student s = new Student("Asha", 90);\nSystem.out.println(s.name);\nSystem.out.println(s.marks);'),
      (STUDENT["javascript"], 'const s = new Student("Asha", 90);\nconsole.log(s.name);\nconsole.log(s.marks);'),
      title={"c": "Make function and fields", "*": "Constructor and fields"},
      text={"c": "Type this program. A make function fills in a struct and returns it.", "cpp": "Type this program. The constructor sets the object's fields.",
            "java": "Type this program. The constructor sets the object's fields.", "javascript": "Type this program. The constructor sets the object's fields."},
      hints={"c": ["strcpy copies the name into the struct.", "The function returns the whole struct."], "cpp": ["The constructor has the class's name and no return type.", "this->name is the field; name alone is the parameter."],
             "java": ["The constructor has the class's name and no return type.", "this.name is the field; name alone is the parameter."], "javascript": ["constructor runs when new Student(...) is called.", "this.name = name stores the value on the object."]},
      mistake={"c": "Writing s.name = name, which cannot copy text in C.", "cpp": "Giving the constructor a return type like void, which makes it an ordinary method.",
               "java": "Giving the constructor a return type like void, which makes it an ordinary method.", "javascript": "Writing name = name, which does not store anything on the object."},
      notes=N),
    # 3 method using fields
    W(*[rect_prog(lang) for lang in LANGS], title={"c": "Function using fields", "*": "Method using fields"},
      text={"c": "Type this program. A function uses the struct's fields.", "*": "Type this program. A method uses the object's fields."},
      hints={"c": ["r->w reads a field through the pointer.", "Call it with area(&r)."], "javascript": ["Inside a method, read fields through this.", "Call it with brackets: r.area()."],
             "*": ["Inside a method, the fields can be used by name.", "Call it with brackets: r.area()."]},
      mistake={"c": "Passing r instead of &r.", "javascript": "Writing w * h inside area, which are not defined there.", "*": "Leaving out the brackets in r.area(), which does not call it."},
      notes=N),
    # 4 two objects
    W(("struct Counter {\n    int value;\n};\n\nvoid add(struct Counter *c) {\n    c->value++;\n}", 'struct Counter a = {0};\nstruct Counter b = {0};\nadd(&a);\nadd(&a);\nadd(&b);\nprintf("%d %d\\n", a.value, b.value);'),
      (cls_cpp("Counter", ["int value = 0;"], None, "", "void add() {\n    value++;\n}"), 'Counter a;\nCounter b;\na.add();\na.add();\nb.add();\ncout << a.value << " " << b.value << endl;'),
      J(cls_java("Counter", ["int value = 0;"], None, "", "void add() {\n    value++;\n}"), 'Counter a = new Counter();\nCounter b = new Counter();\na.add();\na.add();\nb.add();\nSystem.out.println(a.value + " " + b.value);'),
      (cls_js("Counter", "", "this.value = 0;", "add() {\n    this.value++;\n}"), 'const a = new Counter();\nconst b = new Counter();\na.add();\na.add();\nb.add();\nconsole.log(a.value + " " + b.value);'),
      text={"c": "Type this program. Two structs of one type keep their own values."},
      hints={"c": ["Each struct has its own value.", "add(&a) changes only a."], "*": ["Each object has its own value.", "a.add() changes only a."]}, mistake="Expecting both to show 3.", notes=N),
    # 5 fix the missing parameter / static / this
    W(('struct Dog {\n    char name[50];\n};\n\nconst char *getName(struct Dog *d) {\n    return d->name;\n}', 'struct Dog d = {"Moti"};\nprintf("%s\\n", getName(&d));'),
      (cls_cpp("Dog", ["string name;"], "string name", "this->name = name;", "string getName() {\n    return name;\n}"), 'cout << Dog("Moti").getName() << endl;'),
      J(cls_java("Dog", ["String name;"], "String name", "this.name = name;", "String getName() {\n    return name;\n}"), 'System.out.println(new Dog("Moti").getName());'),
      (cls_js("Dog", "name", "this.name = name;", "getName() {\n    return this.name;\n}"), 'console.log(new Dog("Moti").getName());'),
      start=(('struct Dog {\n    char name[50];\n};\n\nconst char *getName() {\n    return d->name;\n}', 'struct Dog d = {"Moti"};\nprintf("%s\\n", getName(&d));'),
             (cls_cpp("Dog", ["string name;"], "string name", "this->name = name;", "static string getName() {\n    return name;\n}"), 'cout << Dog("Moti").getName() << endl;'),
             J(cls_java("Dog", ["String name;"], "String name", "this.name = name;", "static String getName() {\n    return name;\n}"), 'System.out.println(new Dog("Moti").getName());'),
             (cls_js("Dog", "name", "this.name = name;", "getName() {\n    return name;\n}"), 'console.log(new Dog("Moti").getName());')),
      title={"c": "Fix the missing parameter", "cpp": "Fix the static method", "java": "Fix the static method", "javascript": "Fix the missing this"},
      text={"c": "This program should print the dog's name. It does not compile: getName has no dog to read. Fix the function.",
            "cpp": "This program should print the dog's name. It does not compile. Fix the method.", "java": "This program should print the dog's name. It does not compile. Fix the method.",
            "javascript": "This program should print the dog's name. It does not. Fix the method."},
      hints={"c": ["getName needs the dog as a parameter.", "const char *getName(struct Dog *d)"], "cpp": ["A static method belongs to the class, not to one dog.", "Remove static so the method can read name."],
             "java": ["A static method belongs to the class, not to one dog.", "Remove static so the method can read name."], "javascript": ["name alone is not the field.", "Return this.name."]},
      mistake={"c": "Adding the parameter but still writing d.name, where d is a pointer.", "*": "Making name static too, which would give every dog the same name.", "javascript": "Adding a parameter called name, which is never passed."},
      notes=nt(java=None, cpp="A static method has no object, so it cannot use the fields.", js="Inside a method, a field is always this.name.")),
    # 6 fix the field
    W(('struct Book {\n    char title[50];\n};\n\nvoid initBook(struct Book *b, const char *title) {\n    strcpy(b->title, title);\n}', 'struct Book b = {""};\ninitBook(&b, "C Basics");\nprintf("%s\\n", b.title);'),
      (BOOK["cpp"]("this->title = title;"), 'Book b("C++ Basics");\ncout << b.title << endl;'),
      J(BOOK["java"]("this.title = title;"), 'Book b = new Book("Java Basics");\nSystem.out.println(b.title);'),
      (BOOK["javascript"]("this.title = title;"), 'const b = new Book("JavaScript Basics");\nconsole.log(b.title);'),
      start=(('struct Book {\n    char title[50];\n};\n\nvoid initBook(struct Book b, const char *title) {\n    strcpy(b.title, title);\n}', 'struct Book b = {""};\ninitBook(b, "C Basics");\nprintf("%s\\n", b.title);'),
             (BOOK["cpp"]("title = title;"), 'Book b("C++ Basics");\ncout << b.title << endl;'),
             J(BOOK["java"]("title = title;"), 'Book b = new Book("Java Basics");\nSystem.out.println(b.title);'),
             (BOOK["javascript"]("title = title;"), 'const b = new Book("JavaScript Basics");\nconsole.log(b.title);')),
      own=True, title={"c": "Fix the copy", "*": "Fix the field"},
      text={"c": "This program should print the book title. It prints an empty line. Fix initBook.", "cpp": "This program should print the book title. It prints an empty line. Fix the constructor.",
            "java": "This program should print the book title. It prints null. Fix the constructor.", "javascript": "This program should print the book title. It prints undefined. Fix the constructor."},
      hints={"c": ["initBook gets a copy of the struct and fills in the copy.", "Take a pointer, struct Book *b, and call it with &b."], "cpp": ["title = title gives the parameter its own value.", "Store it in the field with this->title = title."],
             "java": ["title = title gives the parameter its own value.", "Store it in the field with this.title = title."], "javascript": ["title = title only changes the parameter.", "Store it on the object with this.title = title."]},
      mistake={"c": "Returning nothing and printing inside initBook, which hides the problem.", "*": "Making title global, which every book would share."},
      notes=nt(c="Passing a struct gives the function a copy; passing its address lets the function change the original.", cpp="A parameter with the same name as a field hides it; this-> reaches the field.",
               java="A parameter with the same name as a field hides it; this. reaches the field.")),
    # 7 fix the call
    W(*[(CIRCLE[lang], CIRCLE_MAIN[lang]) if lang != "java" else J(CIRCLE[lang], CIRCLE_MAIN[lang]) for lang in LANGS],
      start=tuple((CIRCLE[lang], CIRCLE_MAIN[lang].replace(*CIRCLE_BAD[lang])) if lang != "java" else J(CIRCLE[lang], CIRCLE_MAIN[lang].replace(*CIRCLE_BAD[lang])) for lang in LANGS),
      text={"c": "This program should print the circle's area with 2 decimals. It does not compile. Fix the call.", "cpp": "This program should print the circle's area with 2 decimals. It does not compile. Fix the call.",
            "java": "This program should print the circle's area with 2 decimals. It does not compile. Fix the call.", "javascript": "This program should print the circle's area with 2 decimals. It prints something strange. Fix the call."},
      hints={"c": ["circleArea needs the circle it should measure.", "Pass &c."], "javascript": ["c.area without brackets is the method itself.", "Call it with c.area() and then toFixed(2)."], "*": ["c.area without brackets is not a call.", "Call it with c.area()."]},
      mistake={"c": "Passing c instead of &c.", "*": "Adding the brackets but rounding before the call."}, notes=N),
    # 8 add a method
    W(*[rect_prog(lang, True) for lang in LANGS], start=tuple(rect_prog(lang) for lang in LANGS), title={"c": "Add a function"},
      text={"c": "This struct has only an area function. Add a `perimeter` function and print both for the rectangle read.", "*": "This class has only an area method. Add a `perimeter` method and print both for the rectangle read."},
      hints={"c": ["A new function works like area: it takes struct Rectangle *r.", "The perimeter is 2 times (w + h)."], "*": ["A new method goes inside the class, like area.", "The perimeter is 2 times (w + h)."]},
      mistake={"c": "Writing perimeter inside main, where C does not allow a function.", "*": "Writing perimeter outside the class."}, notes=N),
    # 9 a default
    W((ITEM_C + '\n\nstruct Item makeItem(const char *name) {\n    return makeItemQty(name, 1);\n}', ITEM_MAIN["c"]),
      (cls_cpp("Item", ["string name;", "int quantity;"], "string name, int quantity = 1", "this->name = name;\nthis->quantity = quantity;"), ITEM_MAIN["cpp"]),
      J(cls_java("Item", ["String name;", "int quantity;"], "String name, int quantity", "this.name = name;\nthis.quantity = quantity;", "Item(String name) {\n    this(name, 1);\n}"), ITEM_MAIN["java"]),
      (cls_js("Item", "name, quantity = 1", "this.name = name;\nthis.quantity = quantity;"), ITEM_MAIN["javascript"]),
      start=((ITEM_C, ITEM_MAIN["c"].replace('makeItem("pen")', 'makeItemQty("pen")')),
             (cls_cpp("Item", ["string name;", "int quantity;"], "string name, int quantity", "this->name = name;\nthis->quantity = quantity;"), ITEM_MAIN["cpp"]),
             J(cls_java("Item", ["String name;", "int quantity;"], "String name, int quantity", "this.name = name;\nthis.quantity = quantity;"), ITEM_MAIN["java"]),
             (cls_js("Item", "name, quantity", "this.name = name;\nthis.quantity = quantity;"), ITEM_MAIN["javascript"])),
      text={"c": "This program needs a quantity every time, so making the pen with only a name does not compile. Add a function makeItem(name) that gives quantity 1, and use it for the pen.",
            "cpp": "This class needs a quantity every time. Change the constructor so quantity defaults to 1.",
            "java": "This class needs a quantity every time. Add a second constructor that takes only the name and sets quantity to 1.",
            "javascript": "This class needs a quantity every time. Change the constructor so quantity defaults to 1."},
      hints={"c": ["C has no default values for parameters.", "makeItem(name) can just return makeItemQty(name, 1)."], "cpp": ["A default value is written in the parameter list.", "int quantity = 1"],
             "java": ["Java has no default values for parameters, but a class can have two constructors.", "this(name, 1); calls the other constructor."], "javascript": ["A default value is written in the parameter list.", "quantity = 1"]},
      mistake="Setting the quantity to 1 always, which ignores the 3.",
      notes=nt(c="C has no default parameters, so a second function fills in the 1.", cpp="A parameter with = 1 can be left out when calling.",
               java="Java has no default parameters, so a second constructor fills in the 1 (this(...) calls the other one).", js="A parameter with = 1 gets 1 when it is left out.")),
    # 10 bank account
    W(('struct Account {\n    int balance;\n};\n\nvoid deposit(struct Account *a, int amount) {\n    a->balance += amount;\n}\n\nvoid withdraw(struct Account *a, int amount) {\n    if (amount > a->balance) {\n        printf("Not enough money\\n");\n    } else {\n        a->balance -= amount;\n    }\n}', ACCOUNT_LOOP["c"]),
      (cls_cpp("Account", ["int balance = 0;"], None, "", "void deposit(int amount) {\n    balance += amount;\n}\n\nvoid withdraw(int amount) {\n" + ind(PR["cpp"](WITHDRAW)) + "\n}"), ACCOUNT_LOOP["cpp"]),
      J(cls_java("Account", ["int balance = 0;"], None, "", "void deposit(int amount) {\n    balance += amount;\n}\n\nvoid withdraw(int amount) {\n" + ind(PR["java"](WITHDRAW)) + "\n}"), ACCOUNT_LOOP["java"]),
      (cls_js("Account", "", "this.balance = 0;", "deposit(amount) {\n    this.balance += amount;\n}\n\nwithdraw(amount) {\n" + ind(PR["javascript"](WITHDRAW)) + "\n}"), ACCOUNT_LOOP["javascript"]),
      text={"c": "Write a struct `Account` with a balance starting at 0, a function `deposit(&acc, amount)`, and a function `withdraw(&acc, amount)` that prints `Not enough money` instead of going below 0. Read commands like `deposit 100` or `withdraw 30` until `end`, then print the balance."},
      hints={"c": ["Keep the balance in the struct and change it through the pointer.", "Check the balance before taking money out."], "javascript": ["Keep the balance as this.balance.", "Check the balance before taking money out."],
             "*": ["Keep the balance as a field.", "Check the balance before taking money out."]},
      mistake="Using a global balance, so two accounts would share it.", notes=N),
]

TEMP = {
    "c": "struct Temperature {\n    double c;\n};\n\ndouble toF(struct Temperature *t) {\n    return t->c * 9 / 5 + 32;\n}\n\nbool isHot(struct Temperature *t) {\n    return t->c > 30;\n}",
    "cpp": cls_cpp("Temperature", ["double c;"], "double c", "this->c = c;", "double toF() {\n    return c * 9 / 5 + 32;\n}\n\nbool isHot() {\n    return c > 30;\n}"),
    "java": cls_java("Temperature", ["double c;"], "double c", "this.c = c;", "double toF() {\n    return c * 9 / 5 + 32;\n}\n\nboolean isHot() {\n    return c > 30;\n}"),
    "javascript": cls_js("Temperature", "c", "this.c = c;", "toF() {\n    return (this.c * 9) / 5 + 32;\n}\n\nisHot() {\n    return this.c > 30;\n}"),
}
HOT = {"c": 'if (isHot(&t)) {\n    printf("Hot\\n");\n} else {\n    printf("Not hot\\n");\n}', "cpp": 'if (t.isHot()) {\n    cout << "Hot" << endl;\n} else {\n    cout << "Not hot" << endl;\n}',
       "java": 'if (t.isHot()) {\n    System.out.println("Hot");\n} else {\n    System.out.println("Not hot");\n}', "javascript": 'if (t.isHot()) {\n    console.log("Hot");\n} else {\n    console.log("Not hot");\n}'}
TEMP_MAIN = {"c": 'struct Temperature t;\nscanf("%lf", &t.c);\nprintf("%.1f\\n", toF(&t));\n', "cpp": "double c;\ncin >> c;\nTemperature t(c);\ncout << fixed << setprecision(1) << t.toF() << endl;\n",
             "java": SC + "Temperature t = new Temperature(sc.nextDouble());\nSystem.out.println(t.toF());\n", "javascript": JS_LINES + "\nconst t = new Temperature(Number(lines[0]));\nconsole.log(t.toF().toFixed(1));\n"}

BEST_STUDENT = {
    "c": 'int n;\nscanf("%d", &n);\nstruct Student s[100];\nfor (int i = 0; i < n; i++) {\n    char name[50];\n    int m;\n    scanf("%49s %d", name, &m);\n    s[i] = makeStudent(name, m);\n}\nint best = 0;\nfor (int i = 1; i < n; i++) {\n    if (s[i].marks > s[best].marks) {\n        best = i;\n    }\n}\nprintf("%s\\n", s[best].name);',
    "cpp": 'int n;\ncin >> n;\nvector<Student> students;\nfor (int i = 0; i < n; i++) {\n    string name;\n    int m;\n    cin >> name >> m;\n    students.push_back(Student(name, m));\n}\nStudent best = students[0];\nfor (Student s : students) {\n    if (s.marks > best.marks) {\n        best = s;\n    }\n}\ncout << best.name << endl;',
    "java": SC + 'int n = sc.nextInt();\nArrayList<Student> students = new ArrayList<>();\nfor (int i = 0; i < n; i++) {\n    String name = sc.next();\n    students.add(new Student(name, sc.nextInt()));\n}\nStudent best = students.get(0);\nfor (Student s : students) {\n    if (s.marks > best.marks) {\n        best = s;\n    }\n}\nSystem.out.println(best.name);',
    "javascript": JS_LINES + '\nconst n = Number(lines[0]);\nconst students = [];\nfor (let i = 1; i <= n; i++) {\n    const [name, m] = lines[i].split(" ");\n    students.push(new Student(name, Number(m)));\n}\nlet best = students[0];\nfor (const s of students) {\n    if (s.marks > best.marks) {\n        best = s;\n    }\n}\nconsole.log(best.name);',
}

POINT_PRINT = {
    "c": ("struct Point {\n    int x;\n    int y;\n};\n\nvoid printPoint(struct Point *p) {\n    printf(\"(%d, %d)\\n\", p->x, p->y);\n}", "struct Point p = {3, 4};\nprintPoint(&p);"),
    "cpp": (POINT_XY["cpp"] + '\n\nostream& operator<<(ostream& out, const Point& p) {\n    return out << "(" << p.x << ", " << p.y << ")";\n}', "Point p(3, 4);\ncout << p << endl;"),
    "java": J(cls_java("Point", ["int x, y;"], "int x, int y", "this.x = x;\nthis.y = y;", 'public String toString() {\n    return "(" + x + ", " + y + ")";\n}'), "Point p = new Point(3, 4);\nSystem.out.println(p);"),
    "javascript": (cls_js("Point", "x, y", "this.x = x;\nthis.y = y;", 'toString() {\n    return "(" + this.x + ", " + this.y + ")";\n}'), "const p = new Point(3, 4);\nconsole.log(String(p));"),
}

BOOK_STR = {
    "c": ('struct Book {\n    char title[50];\n};\n\nvoid describe(struct Book *b, char *out) {\n    sprintf(out, "Book: %s", b->title);\n}', 'struct Book b = {"C Basics"};\nchar text[100] = "";\ndescribe(&b, text);\nprintf("%s\\n", text);'),
    "cpp": (cls_cpp("Book", ["string title;"], "string title", "this->title = title;", 'string toString() {\n    return "Book: " + title;\n}'), 'Book b("C++ Basics");\ncout << b.toString() << endl;'),
    "java": J(cls_java("Book", ["String title;"], "String title", "this.title = title;", 'public String toString() {\n    return "Book: " + title;\n}'), 'System.out.println(new Book("Java Basics"));'),
    "javascript": (cls_js("Book", "title", "this.title = title;", 'toString() {\n    return "Book: " + this.title;\n}'), 'console.log(String(new Book("JavaScript Basics")));'),
}
BOOK_STR_BAD = {
    "c": ('sprintf(out, "Book: %s", b->title);', 'printf("Book: %s\\n", b->title);'),
    "cpp": ('string toString() {\n        return "Book: " + title;\n    }', 'void toString() {\n        cout << "Book: " << title << endl;\n    }'),
    "java": ('return "Book: " + title;', 'System.out.println("Book: " + title);\n        return null;'),
    "javascript": ('return "Book: " + this.title;', 'console.log("Book: " + this.title);'),
}


def swap_in(v, old, new):
    if len(v) == 3:
        return (v[0], v[1], v[2].replace(old, new))
    return (v[0].replace(old, new), v[1])


MONEY = {
    "c": ("struct Money {\n    int amount;\n};\n\nvoid printMoney(struct Money *m) {\n    printf(\"Rs %d\\n\", m->amount);\n}", 'struct Money m;\nscanf("%d", &m.amount);\nprintMoney(&m);'),
    "cpp": (cls_cpp("Money", ["int amount;"], "int amount", "this->amount = amount;") + '\n\nostream& operator<<(ostream& out, const Money& m) {\n    return out << "Rs " << m.amount;\n}', "int amount;\ncin >> amount;\nMoney m(amount);\ncout << m << endl;"),
    "java": J(cls_java("Money", ["int amount;"], "int amount", "this.amount = amount;", 'public String toString() {\n    return "Rs " + amount;\n}'), SC + "System.out.println(new Money(sc.nextInt()));"),
    "javascript": (cls_js("Money", "amount", "this.amount = amount;", 'toString() {\n    return "Rs " + this.amount;\n}'), JS_LINES + "\nconsole.log(String(new Money(Number(lines[0]))));"),
}
MONEY_START = {
    "c": ("struct Money {\n    int amount;\n};", 'struct Money m;\nscanf("%d", &m.amount);\nprintf("%d\\n", m.amount);'),
    "cpp": (cls_cpp("Money", ["int amount;"], "int amount", "this->amount = amount;"), "int amount;\ncin >> amount;\nMoney m(amount);\ncout << m.amount << endl;"),
    "java": J(cls_java("Money", ["int amount;"], "int amount", "this.amount = amount;"), SC + "System.out.println(new Money(sc.nextInt()));"),
    "javascript": (cls_js("Money", "amount", "this.amount = amount;"), JS_LINES + "\nconsole.log(String(new Money(Number(lines[0]))));"),
}

FRACTION = {
    "c": ("struct Fraction {\n    int a;\n    int b;\n};\n\nvoid printFraction(struct Fraction *f) {\n    printf(\"%d/%d\\n\", f->a, f->b);\n}\n\ndouble value(struct Fraction *f) {\n    return (double) f->a / f->b;\n}",
          'struct Fraction f;\nscanf("%d %d", &f.a, &f.b);\nprintFraction(&f);\nprintf("%.3f\\n", value(&f));'),
    "cpp": (cls_cpp("Fraction", ["int a, b;"], "int a, int b", "this->a = a;\nthis->b = b;", "double value() {\n    return (double) a / b;\n}") + '\n\nostream& operator<<(ostream& out, const Fraction& f) {\n    return out << f.a << "/" << f.b;\n}',
            "int a, b;\ncin >> a >> b;\nFraction f(a, b);\ncout << f << endl;\ncout << fixed << setprecision(3) << f.value() << endl;"),
    "java": J(cls_java("Fraction", ["int a, b;"], "int a, int b", "this.a = a;\nthis.b = b;", 'public String toString() {\n    return a + "/" + b;\n}\n\ndouble value() {\n    return (double) a / b;\n}'),
              SC + 'Fraction f = new Fraction(sc.nextInt(), sc.nextInt());\nSystem.out.println(f);\nSystem.out.println(String.format("%.3f", f.value()));'),
    "javascript": (cls_js("Fraction", "a, b", "this.a = a;\nthis.b = b;", 'toString() {\n    return this.a + "/" + this.b;\n}\n\nvalue() {\n    return this.a / this.b;\n}'),
                   JS_LINES + '\nconst [a, b] = lines[0].split(" ").map(Number);\nconst f = new Fraction(a, b);\nconsole.log(String(f));\nconsole.log(f.value().toFixed(3));'),
}

SAME = {"c": 'if (samePoint(&a, &b)) {\n    printf("Same\\n");\n} else {\n    printf("Different\\n");\n}', "cpp": 'if (a == b) {\n    cout << "Same" << endl;\n} else {\n    cout << "Different" << endl;\n}',
        "java": 'if (a.equals(b)) {\n    System.out.println("Same");\n} else {\n    System.out.println("Different");\n}', "javascript": 'if (a.equals(b)) {\n    console.log("Same");\n} else {\n    console.log("Different");\n}'}
EQUAL = {
    "c": ("struct Point {\n    int x;\n    int y;\n};\n\nbool samePoint(struct Point *p, struct Point *q) {\n    return p->x == q->x && p->y == q->y;\n}", 'struct Point a, b;\nscanf("%d %d %d %d", &a.x, &a.y, &b.x, &b.y);\n' + SAME["c"]),
    "cpp": (POINT_XY["cpp"].replace("    }\n};", "    }\n\n    bool operator==(const Point& other) const {\n        return x == other.x && y == other.y;\n    }\n};"), "int x1, y1, x2, y2;\ncin >> x1 >> y1 >> x2 >> y2;\nPoint a(x1, y1), b(x2, y2);\n" + SAME["cpp"]),
    "java": J(cls_java("Point", ["int x, y;"], "int x, int y", "this.x = x;\nthis.y = y;", "public boolean equals(Object o) {\n    Point other = (Point) o;\n    return x == other.x && y == other.y;\n}"), SC + "Point a = new Point(sc.nextInt(), sc.nextInt());\nPoint b = new Point(sc.nextInt(), sc.nextInt());\n" + SAME["java"]),
    "javascript": (cls_js("Point", "x, y", "this.x = x;\nthis.y = y;", "equals(other) {\n    return this.x === other.x && this.y === other.y;\n}"), JS_LINES + '\nconst a = new Point(...lines[0].split(" ").map(Number));\nconst b = new Point(...lines[1].split(" ").map(Number));\n' + SAME["javascript"]),
}

VECTOR = {
    "c": ("struct Vector {\n    int x;\n    int y;\n};\n\nstruct Vector addVectors(struct Vector a, struct Vector b) {\n    struct Vector sum = {a.x + b.x, a.y + b.y};\n    return sum;\n}\n\nvoid printVector(struct Vector v) {\n    printf(\"(%d, %d)\\n\", v.x, v.y);\n}",
          'struct Vector a, b;\nscanf("%d %d %d %d", &a.x, &a.y, &b.x, &b.y);\nprintVector(addVectors(a, b));'),
    "cpp": (cls_cpp("Vector", ["int x, y;"], "int x, int y", "this->x = x;\nthis->y = y;", "Vector operator+(const Vector& other) const {\n    return Vector(x + other.x, y + other.y);\n}") + '\n\nostream& operator<<(ostream& out, const Vector& v) {\n    return out << "(" << v.x << ", " << v.y << ")";\n}',
            "int x1, y1, x2, y2;\ncin >> x1 >> y1 >> x2 >> y2;\nVector a(x1, y1), b(x2, y2);\ncout << a + b << endl;"),
    "java": J(cls_java("Vector", ["int x, y;"], "int x, int y", "this.x = x;\nthis.y = y;", 'Vector add(Vector other) {\n    return new Vector(x + other.x, y + other.y);\n}\n\npublic String toString() {\n    return "(" + x + ", " + y + ")";\n}'),
              SC + "Vector a = new Vector(sc.nextInt(), sc.nextInt());\nVector b = new Vector(sc.nextInt(), sc.nextInt());\nSystem.out.println(a.add(b));"),
    "javascript": (cls_js("Vector", "x, y", "this.x = x;\nthis.y = y;", 'add(other) {\n    return new Vector(this.x + other.x, this.y + other.y);\n}\n\ntoString() {\n    return "(" + this.x + ", " + this.y + ")";\n}'),
                   JS_LINES + '\nconst a = new Vector(...lines[0].split(" ").map(Number));\nconst b = new Vector(...lines[1].split(" ").map(Number));\nconsole.log(String(a.add(b)));'),
}

PLAYER = {
    "c": ("struct Player {\n    char name[50];\n    int score;\n};\n\nbool lessThan(struct Player *a, struct Player *b) {\n    return a->score < b->score;\n}",
          'int n;\nscanf("%d", &n);\nstruct Player p[100];\nfor (int i = 0; i < n; i++) {\n    scanf("%49s %d", p[i].name, &p[i].score);\n}\nfor (int i = 0; i < n; i++) {\n    for (int j = 0; j < n - 1 - i; j++) {\n        if (lessThan(&p[j + 1], &p[j])) {\n            struct Player t = p[j];\n            p[j] = p[j + 1];\n            p[j + 1] = t;\n        }\n    }\n}\nfor (int i = 0; i < n; i++) {\n    printf("%s %d\\n", p[i].name, p[i].score);\n}'),
    "cpp": (cls_cpp("Player", ["string name;", "int score;"], "string name, int score", "this->name = name;\nthis->score = score;", "bool operator<(const Player& other) const {\n    return score < other.score;\n}") + '\n\nostream& operator<<(ostream& out, const Player& p) {\n    return out << p.name << " " << p.score;\n}',
            'int n;\ncin >> n;\nvector<Player> players;\nfor (int i = 0; i < n; i++) {\n    string name;\n    int score;\n    cin >> name >> score;\n    players.push_back(Player(name, score));\n}\nstable_sort(players.begin(), players.end());\nfor (Player p : players) {\n    cout << p << endl;\n}'),
    "java": J(cls_java("Player", ["String name;", "int score;"], "String name, int score", "this.name = name;\nthis.score = score;", 'public int compareTo(Player other) {\n    return score - other.score;\n}\n\npublic String toString() {\n    return name + " " + score;\n}', head=" implements Comparable<Player>"),
              SC + 'int n = sc.nextInt();\nArrayList<Player> players = new ArrayList<>();\nfor (int i = 0; i < n; i++) {\n    String name = sc.next();\n    players.add(new Player(name, sc.nextInt()));\n}\nCollections.sort(players);\nfor (Player p : players) {\n    System.out.println(p);\n}'),
    "javascript": (cls_js("Player", "name, score", "this.name = name;\nthis.score = score;", 'compareTo(other) {\n    return this.score - other.score;\n}\n\ntoString() {\n    return this.name + " " + this.score;\n}'),
                   JS_LINES + '\nconst n = Number(lines[0]);\nconst players = [];\nfor (let i = 1; i <= n; i++) {\n    const [name, score] = lines[i].split(" ");\n    players.push(new Player(name, Number(score)));\n}\nplayers.sort((a, b) => a.compareTo(b));\nfor (const p of players) {\n    console.log(String(p));\n}'),
}

TICKET = {
    "c": ("int sold = 0;\n\nstruct Ticket {\n    char seat[10];\n};\n\nstruct Ticket makeTicket(const char *seat) {\n    struct Ticket t;\n    strcpy(t.seat, seat);\n    sold++;\n    return t;\n}", 'makeTicket("A1");\nmakeTicket("A2");\nmakeTicket("B7");\nprintf("%d\\n", sold);'),
    "cpp": (cls_cpp("Ticket", ["static int sold;", "string seat;"], "string seat", "this->seat = seat;\nsold++;") + "\n\nint Ticket::sold = 0;", 'Ticket a("A1");\nTicket b("A2");\nTicket c("B7");\ncout << Ticket::sold << endl;'),
    "java": J(cls_java("Ticket", ["static int sold = 0;", "String seat;"], "String seat", "this.seat = seat;\nsold++;"), 'new Ticket("A1");\nnew Ticket("A2");\nnew Ticket("B7");\nSystem.out.println(Ticket.sold);'),
    "javascript": (cls_js("Ticket", "seat", "this.seat = seat;\nTicket.sold++;").replace("class Ticket {\n", "class Ticket {\n    static sold = 0;\n\n"), 'new Ticket("A1");\nnew Ticket("A2");\nnew Ticket("B7");\nconsole.log(Ticket.sold);'),
}

PROBLEMS += [
    # 11 temperature
    W(*[(TEMP[lang], TEMP_MAIN[lang] + HOT[lang]) if lang != "java" else J(TEMP[lang], TEMP_MAIN[lang] + HOT[lang]) for lang in LANGS], own={"c": True, "cpp": True, "javascript": True},
      text={"c": "Write a struct `Temperature` holding a value in Celsius, with functions `toF(&t)` (returns c * 9 / 5 + 32) and `isHot(&t)` (true above 30). Read a Celsius value and print the Fahrenheit value with 1 decimal and `Hot` or `Not hot`.",
            "cpp": "Write a class `Temperature` made with a value in Celsius, with methods `toF()` (returns c * 9 / 5 + 32) and `isHot()` (true above 30). Read a Celsius value and print the Fahrenheit value with 1 decimal and `Hot` or `Not hot`.",
            "java": "Write a class `Temperature` made with a value in Celsius, with methods `toF()` (returns c * 9 / 5 + 32) and `isHot()` (true above 30). Read a Celsius value and print the Fahrenheit value and `Hot` or `Not hot`.",
            "javascript": "Write a class `Temperature` made with a value in Celsius, with methods `toF()` (returns c * 9 / 5 + 32) and `isHot()` (true above 30). Read a Celsius value and print the Fahrenheit value with 1 decimal and `Hot` or `Not hot`."},
      hints={"c": ["Keep the Celsius value in the struct.", "Each function reads t->c."], "javascript": ["Store the Celsius value in the constructor.", "Each method uses this.c."], "*": ["Store the Celsius value in the constructor.", "Each method uses the field c."]},
      mistake="Using >= 30 for hot; the task says above 30.", notes=N),
    # 12 student list
    W(*[(STUDENT[lang], BEST_STUDENT[lang]) if lang != "java" else J(STUDENT[lang], BEST_STUDENT[lang]) for lang in LANGS],
      text={"c": "Write a struct `Student` with name and marks. Read n and n lines of `<name> <marks>`, make an array of Student structs, and print the name of the student with the highest marks.",
            "cpp": "Write a class `Student` with name and marks. Read n and n lines of `<name> <marks>`, make a vector of Student objects, and print the name of the student with the highest marks.",
            "java": "Write a class `Student` with name and marks. Read n and n lines of `<name> <marks>`, make a list of Student objects, and print the name of the student with the highest marks.",
            "javascript": "Write a class `Student` with name and marks. Read n and n lines of `<name> <marks>`, make an array of Student objects, and print the name of the student with the highest marks."},
      hints={"c": ["Make one struct per line.", "Compare s[i].marks to find the best."], "*": ["Make one object per line.", "Compare s.marks to find the best."]},
      mistake={"c": "Comparing the names instead of the marks.", "cpp": "Comparing objects directly with >, which the class does not define.", "java": "Comparing objects directly with >, which does not compile.",
               "javascript": "Comparing objects directly with >, which does not compare the marks."}, notes=N),
    # 13 printing an object
    W(*[POINT_PRINT[lang] for lang in LANGS], title={"c": "Printing a struct"},
      text={"c": "Type this program. A function prints the struct in a chosen form.", "cpp": "Type this program. Overloading << controls how cout prints an object.",
            "java": "Type this program. toString controls how an object prints.", "javascript": "Type this program. toString controls the text String(p) gives for an object."},
      hints={"c": ["printPoint gets a pointer to the point.", "It prints the brackets and the comma itself."], "cpp": ["operator<< gets the stream and the point, and returns the stream.", "cout << p then uses it."],
             "java": ["toString must return text, and be public.", "println(p) calls p.toString() for you."], "javascript": ["toString must return text.", "String(p) calls p.toString() for you."]},
      mistake={"c": "Printing p.x and p.y without the brackets.", "cpp": "Printing to cout inside operator<< instead of to out.", "java": "Printing inside toString instead of returning the text.",
               "javascript": "Writing console.log(p), which shows the fields instead of calling toString."},
      notes=nt(cpp="operator<< is written outside the class; it gets the stream and the object.", java="toString must be public because it overrides the one every object already has.",
               js="console.log(p) shows the fields; String(p) or \"\" + p uses toString.")),
    # 14 fix toString
    W(*[BOOK_STR[lang] for lang in LANGS], start=tuple(swap_in(BOOK_STR[lang], *BOOK_STR_BAD[lang]) for lang in LANGS), own=True,
      title={"c": "Fix the describe function", "*": "Fix toString"},
      text={"c": "This program should print `Book: C Basics`. It prints an extra empty line, because describe prints instead of filling in out. Fix describe.",
            "cpp": "This program should print `Book: C++ Basics`. It does not compile. Fix toString.", "java": "This program should print `Book: Java Basics`. It prints the text and then null. Fix toString.",
            "javascript": "This program should print `Book: JavaScript Basics`. It prints the text and then undefined. Fix toString."},
      hints={"c": ["describe should write the text into out.", "sprintf(out, ...) works like printf but writes into out."], "cpp": ["toString must return a string, not print it.", "Make it return \"Book: \" + title."],
             "java": ["toString must return the text, not print it.", "Return \"Book: \" + title."], "javascript": ["toString must return the text, not print it.", "Return \"Book: \" + this.title."]},
      mistake={"c": "Leaving out the printf in main, which hides the problem instead of fixing describe.", "*": "Keeping the print and adding a return, which prints the text twice."}, notes=N),
    # 15 nicer printing
    W(*[MONEY[lang] for lang in LANGS], start=tuple(MONEY_START[lang] for lang in LANGS),
      text={"c": "This program prints the bare amount. Add a function `printMoney` that prints the money as `Rs <amount>`, and use it.",
            "cpp": "This program prints only the number. Add an operator<< so cout << m prints `Rs <amount>`, and use it.",
            "java": "This class prints as something like `Money@1b6d3586`. Add toString so it prints as `Rs <amount>`.",
            "javascript": "This class turns into `[object Object]` with String. Add toString so it prints as `Rs <amount>`."},
      hints={"c": ["printMoney takes a pointer to the struct.", "printf(\"Rs %d\\n\", m->amount);"], "cpp": ["operator<< gets the stream and the money and returns the stream.", "out << \"Rs \" << m.amount"],
             "java": ["Add public String toString() that returns text.", "Return \"Rs \" + amount."], "javascript": ["Add a toString method that returns text.", "Return \"Rs \" + this.amount."]},
      mistake={"c": "Printing Rs and the amount in main, which skips the function.", "cpp": "Writing operator<< inside the class with one parameter.", "java": "Forgetting public, which does not compile.", "javascript": "Printing inside toString instead of returning the text."},
      notes=nt(java="An object with no toString prints its class name and a code, like Money@1b6d3586.", js="An object with no toString turns into [object Object].")),
    # 16 fraction
    W(*[FRACTION[lang] for lang in LANGS], own=True,
      text={"c": "Write a struct `Fraction` with a numerator and denominator, a function that prints it as `a/b`, and a function `value` that returns a / b with decimals. Read two whole numbers on one line and print the fraction and then its value with 3 decimals.",
            "cpp": "Write a class `Fraction` with a numerator and denominator, an operator<< that prints it as `a/b`, and a method `value()` that returns a / b with decimals. Read two whole numbers on one line and print the fraction and then its value with 3 decimals.",
            "java": "Write a class `Fraction` with a numerator and denominator, a toString that shows `a/b`, and a method `value()` that returns a / b with decimals. Read two whole numbers on one line and print the fraction and then its value with 3 decimals.",
            "javascript": "Write a class `Fraction` with a numerator and denominator, a toString that shows `a/b`, and a method `value()` that returns a / b. Read two whole numbers on one line and print the fraction and then its value with 3 decimals."},
      hints={"*": ["The printing joins the two numbers with /.", "value divides them, keeping the decimals."], "javascript": ["toString joins the two numbers with /.", "value divides them."]},
      mistake={"*": "Dividing two whole numbers without (double), which drops the decimal part.", "javascript": "Printing f.value() without toFixed(3)."}, notes=N),
    # 17 equal points
    W(*[EQUAL[lang] for lang in LANGS],
      text={"c": "Write a struct `Point` with x and y, and a function `samePoint(&a, &b)` that is true when both x and y match. Read two points as `x y` on two lines and print `Same` or `Different`.",
            "cpp": "Write a class `Point` with x and y, and an `operator==` that is true when both x and y match. Read two points as `x y` on two lines and print `Same` or `Different` using ==.",
            "java": "Write a class `Point` with x and y, and an `equals` method that is true when both x and y match. Read two points as `x y` on two lines and print `Same` or `Different` using equals.",
            "javascript": "Write a class `Point` with x and y, and an `equals(other)` method that is true when both x and y match. Read two points as `x y` on two lines and print `Same` or `Different` using equals."},
      hints={"c": ["Two structs cannot be compared with ==.", "Compare both fields in samePoint."], "cpp": ["Without operator==, a == b does not compile.", "Compare both fields inside it."],
             "java": ["Without equals, == and equals check whether they are the same object.", "Compare both fields inside equals."], "javascript": ["=== on two objects checks whether they are the same object.", "Compare both fields inside equals."]},
      mistake="Comparing only x.",
      notes=nt(c="C cannot compare two structs with ==, so a function compares the fields.", cpp="operator== teaches == how to compare two points.",
               java="equals(Object o) overrides the equals every object has; the (Point) cast turns o back into a Point.", js="JavaScript has no way to change what === does, so the class gets an equals method.")),
    # 18 adding vectors
    W(*[VECTOR[lang] for lang in LANGS],
      text={"c": "Write a struct `Vector` with x and y, a function `addVectors(a, b)` that returns a new Vector with the sums, and a function that prints it like `(x, y)`. Read two vectors on two lines and print their sum.",
            "cpp": "Write a class `Vector` with x and y, an `operator+` that returns a new Vector with the sums, and an operator<< that prints it like `(x, y)`. Read two vectors on two lines and print their sum.",
            "java": "Write a class `Vector` with x and y, a method `add(other)` that returns a new Vector with the sums, and a toString like `(x, y)`. Read two vectors on two lines and print their sum.",
            "javascript": "Write a class `Vector` with x and y, a method `add(other)` that returns a new Vector with the sums, and a toString like `(x, y)`. Read two vectors on two lines and print their sum."},
      hints={"c": ["addVectors gets two structs and returns a third.", "Do not change a or b."], "cpp": ["a + b calls a.operator+(b).", "Return a new Vector, do not change a."], "*": ["a.add(b) returns a new Vector.", "Do not change a."]},
      mistake="Changing the first vector instead of returning a new one.",
      notes=nt(c="C has no operators for structs, so a function adds them.", cpp="operator+ teaches + how to add two vectors.", java="Java cannot change what + does for a class, so the class gets an add method.",
               js="JavaScript cannot change what + does for a class, so the class gets an add method.")),
    # 19 sorting objects
    W(*[PLAYER[lang] for lang in LANGS],
      text={"c": "Write a struct `Player` with name and score, and a function `lessThan(&a, &b)` that is true when a's score is lower. Read n and n lines of `<name> <score>`, sort the players from lowest to highest score using lessThan, and print each as `<name> <score>`.",
            "cpp": "Write a class `Player` with name and score, an `operator<` that is true when this player's score is lower, and an operator<< showing `<name> <score>`. Read n and n lines of `<name> <score>`, sort the players with stable_sort and print them from lowest to highest score.",
            "java": "Write a class `Player` with name and score that implements Comparable, with compareTo comparing the scores and toString showing `<name> <score>`. Read n and n lines of `<name> <score>`, sort them with Collections.sort and print them from lowest to highest score.",
            "javascript": "Write a class `Player` with name and score, a method `compareTo(other)` that gives a negative number when this score is lower, and toString showing `<name> <score>`. Read n and n lines of `<name> <score>`, sort them using compareTo and print them from lowest to highest score."},
      hints={"c": ["lessThan compares the two scores.", "Two loops swap neighbours when the second is less than the first."], "cpp": ["stable_sort uses < to compare items, which calls operator<.", "Compare the scores inside it."],
             "java": ["Collections.sort uses compareTo.", "Return score - other.score."], "javascript": ["sort((a, b) => a.compareTo(b)) uses the method.", "Return this.score - other.score."]},
      mistake="Comparing names instead of scores, which sorts alphabetically.",
      notes=nt(c="C has no way to sort structs by a rule without extra work, so two loops sort with lessThan.", cpp="operator< teaches < how to compare two players.",
               java="Comparable<Player> tells Java the class can be sorted; compareTo gives a negative, zero or positive number.", js="sort takes a compare function, which here calls compareTo.")),
    # 20 a shared count
    W(*[TICKET[lang] for lang in LANGS], title={"c": "Global counter", "*": "Static field"},
      text={"c": "Type this program. A global variable counts every ticket made.", "*": "Type this program. A static field counts every object made."},
      hints={"c": ["sold is outside every function, so makeTicket can change it.", "Each call adds 1."], "cpp": ["static int sold belongs to the class, not to one ticket.", "It is given its first value outside the class: int Ticket::sold = 0;."],
             "java": ["static int sold belongs to the class, not to one ticket.", "Read it with Ticket.sold."], "javascript": ["static sold = 0 belongs to the class, not to one ticket.", "Change it with Ticket.sold, not this.sold."]},
      mistake={"c": "Declaring sold inside makeTicket, which starts it again at 0 every time.", "*": "Leaving out static, which gives every ticket its own count of 1.", "javascript": "Writing this.sold++, which makes a separate count on each object."},
      notes=nt(c="A global variable is the nearest thing C has to a value shared by every struct.", cpp="A static field is shared by all objects; in C++ it is defined once outside the class.")),
]

TEAM_MAIN = {"cpp": 'Team a("Red");\nTeam b("Blue");\na.members.push_back("Asha");\ncout << a.members.size() << " " << b.members.size() << endl;',
             "java": 'Team a = new Team("Red");\nTeam b = new Team("Blue");\na.members.add("Asha");\nSystem.out.println(a.members.size() + " " + b.members.size());',
             "javascript": 'const a = new Team("Red");\nconst b = new Team("Blue");\na.members.push("Asha");\nconsole.log(a.members.length + " " + b.members.length);'}
ORDER = {
    "c": ("int nextId = 1;\n\nstruct Order {\n    int id;\n};\n\nstruct Order makeOrder(void) {\n    struct Order o;\n    o.id = nextId;\n    nextId++;\n    return o;\n}", 'int n;\nscanf("%d", &n);\nfor (int i = 0; i < n; i++) {\n    struct Order o = makeOrder();\n    printf("Order %d\\n", o.id);\n}\nprintf("%d\\n", nextId - 1);'),
    "cpp": (cls_cpp("Order", ["static int nextId;", "int id;"], "", "id = nextId;\nnextId++;") + "\n\nint Order::nextId = 1;", 'int n;\ncin >> n;\nfor (int i = 0; i < n; i++) {\n    Order o;\n    cout << "Order " << o.id << endl;\n}\ncout << Order::nextId - 1 << endl;'),
    "java": J(cls_java("Order", ["static int nextId = 1;", "int id;"], "", "id = nextId;\nnextId++;"), SC + 'int n = sc.nextInt();\nfor (int i = 0; i < n; i++) {\n    Order o = new Order();\n    System.out.println("Order " + o.id);\n}\nSystem.out.println(Order.nextId - 1);'),
    "javascript": (cls_js("Order", "", "this.id = Order.nextId;\nOrder.nextId++;").replace("class Order {\n", "class Order {\n    static nextId = 1;\n\n"), JS_LINES + '\nconst n = Number(lines[0]);\nfor (let i = 0; i < n; i++) {\n    const o = new Order();\n    console.log("Order " + o.id);\n}\nconsole.log(Order.nextId - 1);'),
}
THERMO = {
    "c": ("struct Thermostat {\n    int temp;\n};\n\nvoid setTemp(struct Thermostat *th, int t) {\n    if (t >= 10 && t <= 30) {\n        th->temp = t;\n    }\n}\n\nint getTemp(struct Thermostat *th) {\n    return th->temp;\n}", 'struct Thermostat th = {20};\nsetTemp(&th, 25);\nsetTemp(&th, 99);\nprintf("%d\\n", getTemp(&th));'),
    "cpp": ("class Thermostat {\nprivate:\n    int temp = 20;\n\npublic:\n    void setTemp(int t) {\n        if (t >= 10 && t <= 30) {\n            temp = t;\n        }\n    }\n\n    int getTemp() {\n        return temp;\n    }\n};", "Thermostat th;\nth.setTemp(25);\nth.setTemp(99);\ncout << th.getTemp() << endl;"),
    "java": J("class Thermostat {\n    private int temp = 20;\n\n    void setTemp(int t) {\n        if (t >= 10 && t <= 30) {\n            temp = t;\n        }\n    }\n\n    int getTemp() {\n        return temp;\n    }\n}", "Thermostat th = new Thermostat();\nth.setTemp(25);\nth.setTemp(99);\nSystem.out.println(th.getTemp());"),
    "javascript": (cls_js("Thermostat", "", "this._temp = 20;", "setTemp(t) {\n    if (t >= 10 && t <= 30) {\n        this._temp = t;\n    }\n}\n\ngetTemp() {\n    return this._temp;\n}"), "const th = new Thermostat();\nth.setTemp(25);\nth.setTemp(99);\nconsole.log(th.getTemp());"),
}
AGE_CHECK = "if (a >= 0 && a <= 120) {\n    AGE = a;\n}"
PERSON_AGE = {
    "c": lambda body: ("struct Person {\n    int age;\n};\n\nvoid setAge(struct Person *p, int a) {\n" + ind(body.replace("AGE", "p->age")) + "\n}", 'struct Person p = {0};\nchar word[20];\nwhile (scanf("%19s", word) == 1 && strcmp(word, "end") != 0) {\n    setAge(&p, atoi(word));\n}\nprintf("%d\\n", p.age);'),
    "cpp": lambda body: (cls_cpp("Person", ["int age = 0;"], None, "", "void setAge(int a) {\n" + ind(body.replace("AGE", "age")) + "\n}"), 'Person p;\nstring word;\nwhile (cin >> word && word != "end") {\n    p.setAge(stoi(word));\n}\ncout << p.age << endl;'),
    "java": lambda body: J(cls_java("Person", ["int age = 0;"], None, "", "void setAge(int a) {\n" + ind(body.replace("AGE", "age")) + "\n}"), SC + 'Person p = new Person();\nwhile (true) {\n    String word = sc.next();\n    if (word.equals("end")) {\n        break;\n    }\n    p.setAge(Integer.parseInt(word));\n}\nSystem.out.println(p.age);'),
    "javascript": lambda body: (cls_js("Person", "", "this.age = 0;", "setAge(a) {\n" + ind(body.replace("AGE", "this.age")) + "\n}"), JSL + 'const p = new Person();\nwhile (lines[pos] !== "end") {\n    p.setAge(Number(lines[pos++]));\n}\nconsole.log(p.age);'),
}
STACK = {
    "c": ('struct Stack {\n    char items[100][50];\n    int n;\n};\n\nvoid push(struct Stack *s, const char *x) {\n    strcpy(s->items[s->n], x);\n    s->n++;\n}\n\nconst char *pop(struct Stack *s) {\n    if (s->n == 0) {\n        return "empty";\n    }\n    s->n--;\n    return s->items[s->n];\n}\n\nint size(struct Stack *s) {\n    return s->n;\n}',
          'struct Stack s;\ns.n = 0;\nchar cmd[20], word[50];\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    if (strcmp(cmd, "push") == 0) {\n        scanf("%49s", word);\n        push(&s, word);\n    } else if (strcmp(cmd, "pop") == 0) {\n        printf("%s\\n", pop(&s));\n    } else {\n        printf("%d\\n", size(&s));\n    }\n}'),
    "cpp": ('class Stack {\nprivate:\n    vector<string> items;\n\npublic:\n    void push(string x) {\n        items.push_back(x);\n    }\n\n    string pop() {\n        if (items.empty()) {\n            return "empty";\n        }\n        string top = items.back();\n        items.pop_back();\n        return top;\n    }\n\n    int size() {\n        return items.size();\n    }\n};',
            'Stack s;\nstring cmd, word;\nwhile (cin >> cmd && cmd != "end") {\n    if (cmd == "push") {\n        cin >> word;\n        s.push(word);\n    } else if (cmd == "pop") {\n        cout << s.pop() << endl;\n    } else {\n        cout << s.size() << endl;\n    }\n}'),
    "java": J('class Stack {\n    private ArrayList<String> items = new ArrayList<>();\n\n    void push(String x) {\n        items.add(x);\n    }\n\n    String pop() {\n        if (items.isEmpty()) {\n            return "empty";\n        }\n        return items.remove(items.size() - 1);\n    }\n\n    int size() {\n        return items.size();\n    }\n}',
              SC + 'Stack s = new Stack();\nwhile (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    if (cmd.equals("push")) {\n        s.push(sc.next());\n    } else if (cmd.equals("pop")) {\n        System.out.println(s.pop());\n    } else {\n        System.out.println(s.size());\n    }\n}'),
    "javascript": (cls_js("Stack", "", "this._items = [];", 'push(x) {\n    this._items.push(x);\n}\n\npop() {\n    if (this._items.length === 0) {\n        return "empty";\n    }\n    return this._items.pop();\n}\n\nsize() {\n    return this._items.length;\n}'),
                   JSL + 'const s = new Stack();\nwhile (lines[pos] !== "end") {\n    const parts = lines[pos++].split(" ");\n    if (parts[0] === "push") {\n        s.push(parts[1]);\n    } else if (parts[0] === "pop") {\n        console.log(s.pop());\n    } else {\n        console.log(s.size());\n    }\n}'),
}
CAT = {
    "c": ('struct Animal {\n    char name[50];\n    bool isCat;\n};\n\nvoid speak(struct Animal *a) {\n    if (a->isCat) {\n        printf("%s says meow\\n", a->name);\n    } else {\n        printf("%s makes a sound\\n", a->name);\n    }\n}', 'struct Animal a = {"Generic", false};\nstruct Animal c = {"Billi", true};\nspeak(&a);\nspeak(&c);'),
    "cpp": (ANIMAL["cpp"] + '\n\nclass Cat : public Animal {\npublic:\n    Cat(string name) : Animal(name) {\n    }\n\n    string speak() override {\n        return name + " says meow";\n    }\n};', 'Animal a("Generic");\nCat c("Billi");\ncout << a.speak() << endl;\ncout << c.speak() << endl;'),
    "java": J(ANIMAL["java"] + '\n\nclass Cat extends Animal {\n    Cat(String name) {\n        super(name);\n    }\n\n    String speak() {\n        return name + " says meow";\n    }\n}', 'System.out.println(new Animal("Generic").speak());\nSystem.out.println(new Cat("Billi").speak());'),
    "javascript": (ANIMAL["javascript"] + '\n\nclass Cat extends Animal {\n    speak() {\n        return this.name + " says meow";\n    }\n}', 'console.log(new Animal("Generic").speak());\nconsole.log(new Cat("Billi").speak());'),
}
PERSON_C = "struct Person {\n    char name[50];\n};\n\nvoid initPerson(struct Person *p, const char *name) {\n    strcpy(p->name, name);\n}"
PERSON = {
    "cpp": cls_cpp("Person", ["string name;"], "string name", "this->name = name;"),
    "java": cls_java("Person", ["String name;"], "String name", "this.name = name;"),
    "javascript": cls_js("Person", "name", "this.name = name;"),
}
SCHOOL = {
    "c": (PERSON_C + "\n\nstruct Student {\n    struct Person base;\n    char school[50];\n};\n\nvoid initStudent(struct Student *s, const char *name, const char *school) {\n    initPerson(&s->base, name);\n    strcpy(s->school, school);\n}", 'struct Student s;\ninitStudent(&s, "Asha", "City School");\nprintf("%s\\n", s.base.name);\nprintf("%s\\n", s.school);'),
    "cpp": (PERSON["cpp"] + '\n\nclass Student : public Person {\npublic:\n    string school;\n\n    Student(string name, string school) : Person(name) {\n        this->school = school;\n    }\n};', 'Student s("Asha", "City School");\ncout << s.name << endl;\ncout << s.school << endl;'),
    "java": J(PERSON["java"] + '\n\nclass Student extends Person {\n    String school;\n\n    Student(String name, String school) {\n        super(name);\n        this.school = school;\n    }\n}', 'Student s = new Student("Asha", "City School");\nSystem.out.println(s.name);\nSystem.out.println(s.school);'),
    "javascript": (PERSON["javascript"] + '\n\nclass Student extends Person {\n    constructor(name, school) {\n        super(name);\n        this.school = school;\n    }\n}', 'const s = new Student("Asha", "City School");\nconsole.log(s.name);\nconsole.log(s.school);'),
}
EMP_C = "struct Employee {\n    char name[50];\n};\n\nvoid initEmployee(struct Employee *e, const char *name) {\n    strcpy(e->name, name);\n}\n\nstruct Manager {\n    struct Employee base;\n    char team[50];\n};"
MANAGER = {
    "c": lambda call: (EMP_C + "\n\nvoid initManager(struct Manager *m, const char *name, const char *team) {\n" + call + "    strcpy(m->team, team);\n}", 'struct Manager m = {0};\ninitManager(&m, "Ravi", "Sales");\nprintf("%s %s\\n", m.base.name, m.team);'),
    "cpp": lambda call: (cls_cpp("Employee", ["string name;"], "string name", "this->name = name;") + "\n\nclass Manager : public Employee {\npublic:\n    string team;\n\n    Manager(string name, string team)" + call + " {\n        this->team = team;\n    }\n};", 'Manager m("Ravi", "Sales");\ncout << m.name << " " << m.team << endl;'),
    "java": lambda call: J(cls_java("Employee", ["String name;"], "String name", "this.name = name;") + "\n\nclass Manager extends Employee {\n    String team;\n\n    Manager(String name, String team) {\n" + call + "        this.team = team;\n    }\n}", 'Manager m = new Manager("Ravi", "Sales");\nSystem.out.println(m.name + " " + m.team);'),
    "javascript": lambda call: (cls_js("Employee", "name", "this.name = name;") + "\n\nclass Manager extends Employee {\n    constructor(name, team) {\n" + call + "        this.team = team;\n    }\n}", 'const m = new Manager("Ravi", "Sales");\nconsole.log(m.name + " " + m.team);'),
}
MANAGER_CALL = {"c": "    initEmployee(&m->base, name);\n", "cpp": " : Employee(name)", "java": "        super(name);\n", "javascript": "        super(name);\n"}
SQUARE = {
    "c": ("struct Rectangle {\n    int w;\n    int h;\n};\n\nstruct Rectangle makeRectangle(int w, int h) {\n    struct Rectangle r = {w, h};\n    return r;\n}\n\nstruct Rectangle makeSquare(int side) {\n    return makeRectangle(side, side);\n}\n\nint area(struct Rectangle r) {\n    return r.w * r.h;\n}", 'int side;\nscanf("%d", &side);\nprintf("%d\\n", area(makeSquare(side)));'),
    "cpp": (RECT["cpp"] + "\n\nclass Square : public Rectangle {\npublic:\n    Square(int side) : Rectangle(side, side) {\n    }\n};", "int side;\ncin >> side;\ncout << Square(side).area() << endl;"),
    "java": J(RECT["java"] + "\n\nclass Square extends Rectangle {\n    Square(int side) {\n        super(side, side);\n    }\n}", SC + "System.out.println(new Square(sc.nextInt()).area());"),
    "javascript": (RECT["javascript"] + "\n\nclass Square extends Rectangle {\n    constructor(side) {\n        super(side, side);\n    }\n}", JS_LINES + "\nconsole.log(new Square(Number(lines[0])).area());"),
}
DOG_OV = {
    "c": lambda own: (ANIMAL_C + "\n\nstruct Dog {\n    struct Animal base;\n};" + ('\n\nvoid dogSpeak(struct Dog *d) {\n    printf("%s says woof\\n", d->base.name);\n}' if own else ""),
                      'char name[50];\nscanf("%49s", name);\nstruct Dog d;\ninitAnimal(&d.base, name);\n' + ("dogSpeak(&d);" if own else "animalSpeak(&d.base);")),
    "cpp": lambda own: (ANIMAL["cpp"] + "\n\nclass Dog : public Animal {\npublic:\n    Dog(string name) : Animal(name) {\n    }" + ('\n\n    string speak() override {\n        return name + " says woof";\n    }' if own else "") + "\n};", "string name;\ncin >> name;\nDog d(name);\ncout << d.speak() << endl;"),
    "java": lambda own: J(ANIMAL["java"] + "\n\nclass Dog extends Animal {\n    Dog(String name) {\n        super(name);\n    }" + ('\n\n    String speak() {\n        return name + " says woof";\n    }' if own else "") + "\n}", SC + "System.out.println(new Dog(sc.next()).speak());"),
    "javascript": lambda own: (ANIMAL["javascript"] + "\n\nclass Dog extends Animal {" + ('\n    speak() {\n        return this.name + " says woof";\n    }\n' if own else "") + "}", JS_LINES + "\nconsole.log(new Dog(lines[0]).speak());"),
}

PROBLEMS += [
    # 21 fix the shared list
    W(('struct Team {\n    char name[20];\n    char members[10][50];\n    int count;\n};\n\nvoid addMember(struct Team *t, const char *name) {\n    strcpy(t->members[t->count], name);\n    t->count++;\n}', 'struct Team a = {"Red"};\nstruct Team b = {"Blue"};\naddMember(&a, "Asha");\nprintf("%d %d\\n", a.count, b.count);'),
      (cls_cpp("Team", ["string name;", "vector<string> members;"], "string name", "this->name = name;"), TEAM_MAIN["cpp"]),
      J(cls_java("Team", ["String name;", "ArrayList<String> members = new ArrayList<>();"], "String name", "this.name = name;"), TEAM_MAIN["java"]),
      (cls_js("Team", "name", "this.name = name;\nthis.members = [];"), TEAM_MAIN["javascript"]),
      start=(('int count = 0;\nchar members[10][50];\n\nstruct Team {\n    char name[20];\n};\n\nvoid addMember(struct Team *t, const char *name) {\n    strcpy(members[count], name);\n    count++;\n}', 'struct Team a = {"Red"};\nstruct Team b = {"Blue"};\naddMember(&a, "Asha");\nprintf("%d %d\\n", count, count);'),
             (cls_cpp("Team", ["string name;", "static vector<string> members;"], "string name", "this->name = name;") + "\n\nvector<string> Team::members;", TEAM_MAIN["cpp"]),
             J(cls_java("Team", ["String name;", "static ArrayList<String> members = new ArrayList<>();"], "String name", "this.name = name;"), TEAM_MAIN["java"]),
             ("const shared = [];\n\n" + cls_js("Team", "name", "this.name = name;\nthis.members = shared;"), TEAM_MAIN["javascript"])),
      text={"c": "Each team should have its own members, but the members are kept in global variables that every team shares. Fix it so each struct Team holds its own members and count.",
            "*": "Each team should have its own members, but adding to one team adds to all. Fix it so each object gets its own list."},
      hints={"c": ["Global variables are shared by every team.", "Move members and count into struct Team and use t->members and t->count."], "cpp": ["A static field is shared by every object.", "Remove static, so each Team has its own vector."],
             "java": ["A static field is shared by every object.", "Remove static, so each Team has its own list."], "javascript": ["Every team points to the same shared array.", "Make a new array in the constructor: this.members = [];."]},
      mistake={"c": "Keeping one global count, which every team still shares.", "*": "Thinking each object gets its own copy of a shared list.", "javascript": "Thinking each object gets its own copy of the array it is given."},
      notes=nt(c="A struct initialised with only some fields gets 0 in the rest, so count starts at 0.")),
    # 22 id numbers
    W(*[ORDER[lang] for lang in LANGS],
      text={"c": "Write a struct `Order` and a function `makeOrder()` that gives each new order an id: 1 for the first, 2 for the next, and so on, using a global counter. Read n and make n orders, printing `Order <id>` for each, then print the total number of orders.",
            "*": "Write a class `Order` that gives each new order an id: 1 for the first, 2 for the next, and so on, using a static field. Read n and make n orders, printing `Order <id>` for each, then print the total number of orders."},
      hints={"c": ["Copy the global counter into o.id, then add 1 to the counter.", "The total is the counter minus 1."], "*": ["Copy the static counter into id, then add 1 to the counter.", "The total is the counter minus 1."]},
      mistake="Adding 1 before copying, so the first id is 2.", notes=nt(c="A global variable is the nearest thing C has to a value shared by every struct.", cpp="The static field is defined once outside the class.")),
    # 23 private
    W(*[THERMO[lang] for lang in LANGS], title={"c": "Change it through functions", "cpp": "Private field", "java": "Private field"},
      text={"c": "Type this program. C cannot hide a field, so by habit the code changes temp only through setTemp, which checks the value.",
            "cpp": "Type this program. private: hides temp from code outside the class; the methods give safe access.",
            "java": "Type this program. private hides temp from code outside the class; the methods give safe access.",
            "javascript": "Type this program. A leading underscore means the field is meant for use inside the class only; the methods give safe access."},
      hints={"*": ["setTemp ignores values outside 10 to 30.", "So 99 is ignored and 25 stays."]}, mistake="Expecting 99, which the check rejects.",
      notes=nt(c="C has no private fields; keeping to the functions is a habit, not a rule.", cpp="Code outside the class cannot read th.temp; it must call getTemp().",
               java="Code outside the class cannot read th.temp; it must call getTemp().", js="JavaScript can make a field truly private by naming it #temp; the underscore is only a habit.")),
    # 24 validate in a setter
    W(*[PERSON_AGE[lang](AGE_CHECK) for lang in LANGS], start=tuple(PERSON_AGE[lang]("AGE = a;") for lang in LANGS),
      text={"c": "This struct's setAge function lets the age be set to anything. Change setAge so it ignores ages below 0 or above 120, then read ages one per line until `end` and print the final age.",
            "*": "This class lets the age be set to anything. Change setAge so it ignores ages below 0 or above 120, then read ages one per line until `end` and print the final age."},
      hints=["Only change the age when the value is sensible.", "Check a >= 0 && a <= 120."], mistake="Printing an error but still saving the bad age.", notes=N),
    # 25 stack
    W(*[STACK[lang] for lang in LANGS],
      text={"c": "Write a struct `Stack` with functions `push(&s, x)`, `pop(&s)` (returns the top item, or `empty` if there are none) and `size(&s)`. Read commands `push <word>`, `pop` or `size`, one per line, until `end`. Print the result of each pop and size."},
      hints={"c": ["Keep the items in an array with a count n.", "pop takes 1 from n and gives back the item there."], "cpp": ["Keep the items in a private vector.", "back() is the top; pop_back() removes it."],
             "java": ["Keep the items in a private ArrayList.", "remove(size() - 1) removes and returns the last item."], "javascript": ["Keep the items in an array inside the object.", "pop() removes and returns the last item."]},
      mistake={"c": "Popping when n is 0, which reads outside the array.", "*": "Popping from an empty list without checking, which crashes.", "javascript": "Popping from an empty array without checking, which gives undefined."}, notes=N),
    # 26 inheritance
    W(*[CAT[lang] for lang in LANGS], title={"c": "One struct, two kinds"},
      text={"c": "Type this program. C has no inheritance: a kind field (isCat) makes speak act differently for cats.", "*": "Type this program. A child class gets the parent's fields and methods and changes one."},
      hints={"c": ["isCat is true for the cat and false for the other animal.", "speak checks it."], "cpp": ["class Cat : public Animal means Cat inherits from Animal.", "virtual lets Cat's own speak replace the parent's."],
             "java": ["class Cat extends Animal means Cat inherits from Animal.", "Cat has its own speak, so it replaces the parent's."], "javascript": ["class Cat extends Animal means Cat inherits from Animal.", "Cat has its own speak, so it replaces the parent's."]},
      mistake={"c": "Forgetting the second value in the braces, so isCat is false for the cat.", "cpp": "Forgetting : Animal(name), so the parent part is not set up.", "java": "Forgetting super(name), which does not compile.",
               "javascript": "Forgetting extends Animal, so Cat has no constructor that takes a name."},
      notes={"c": N_KIND["c"], "cpp": "Cat(string name) : Animal(name) passes the name to the parent's constructor; virtual and override mark a method a child may replace.",
             "java": "A child's constructor must call super(...) when the parent has no constructor without parameters.", "javascript": "A child with no constructor of its own uses the parent's."}),
    # 27 using super
    W(*[SCHOOL[lang] for lang in LANGS], title={"c": "Setting up the parent part", "cpp": "Calling the parent constructor"},
      text={"c": "Type this program. A Student struct keeps a Person struct inside it, and initStudent calls initPerson to set up that part.",
            "cpp": "Type this program. : Person(name) runs the parent's constructor.", "java": "Type this program. super(name) runs the parent's constructor.", "javascript": "Type this program. super(name) runs the parent's constructor."},
      hints={"c": ["s->base is the Person part of the student.", "initPerson(&s->base, name) sets its name."], "cpp": ["Person(name) after the colon is the parent's constructor.", "Then the constructor sets the school."],
             "java": ["super(name) must be the first line of the constructor.", "Then it sets the school."], "javascript": ["super(name) must come before using this.", "Then it sets the school."]},
      mistake={"c": "Writing s.name, when the name is inside s.base.", "*": "Leaving out the parent call, so the name is never set."}, notes={"c": N_EMBED["c"], "cpp": N["cpp"], "java": N["java"], "javascript": N["javascript"]}),
    # 28 fix the parent call
    W(*[MANAGER[lang](MANAGER_CALL[lang]) for lang in LANGS], start=tuple(MANAGER[lang]("") for lang in LANGS),
      title={"c": "Fix the parent setup", "cpp": "Fix the parent constructor", "java": "Fix the super call", "javascript": "Fix the super call"},
      text={"c": "This program should print the manager's name and team. It prints no name, because initManager never sets up the Employee part. Fix initManager.",
            "cpp": "This program should print the manager's name and team. It does not compile. Fix the child's constructor.",
            "java": "This program should print the manager's name and team. It does not compile. Fix the child's constructor.",
            "javascript": "This program should print the manager's name and team. It crashes. Fix the child's constructor."},
      hints={"c": ["The Employee part is m->base.", "Call initEmployee(&m->base, name);."], "cpp": ["Employee has no constructor without a name.", "Add : Employee(name) after the parameter list."],
             "java": ["Employee has no constructor without a name.", "Call super(name); as the first line."], "javascript": ["A child's constructor must call super before using this.", "Call super(name); as the first line."]},
      mistake={"c": "Copying the name into m->team.", "*": "Setting the name by hand in the child, which skips whatever else the parent's setup does."}, notes={"c": N_EMBED["c"], "cpp": N["cpp"], "java": N["java"], "javascript": N["javascript"]}),
    # 29 fix the parent arguments
    W(*[SQUARE[lang] for lang in LANGS], start=tuple(swap_in(SQUARE[lang], "side, side", "side, 1") for lang in LANGS),
      text={"c": "A square should be a rectangle with equal sides. The area is wrong. Fix makeSquare.", "*": "Square should be a Rectangle with equal sides. The area is wrong. Fix the call to the parent."},
      hints=["A square has width and height both equal to the side.", "Pass side twice."], mistake={"c": "Changing area instead of fixing makeSquare.", "*": "Overriding area in Square instead of fixing the setup."},
      notes=nt(c="Here makeSquare simply uses makeRectangle; there is no inheritance in C.")),
    # 30 override a method
    W(*[DOG_OV[lang](True) for lang in LANGS], start=tuple(DOG_OV[lang](False) for lang in LANGS), title={"c": "A dog's own speak"},
      text={"c": "A dog uses the animal's speak function. Add a function dogSpeak so a dog says `<name> says woof`, and use it.", "*": "Dog uses the parent's speak. Change Dog so it says `<name> says woof`."},
      hints={"c": ["dogSpeak takes a struct Dog *.", "The name is in d->base.name."], "*": ["Give Dog its own speak method.", "It replaces the parent's one for dogs."]},
      mistake={"c": "Changing animalSpeak, which changes every animal.", "*": "Changing the parent's speak, which changes every animal."}, notes={"c": N_EMBED["c"], "cpp": N["cpp"] + " override checks that the parent really has a virtual speak.", "java": N["java"], "javascript": N["javascript"]}),
]

DESCRIBE = {
    "c": lambda own: (PERSON_C + '\n\nvoid personDescribe(struct Person *p, char *out) {\n    sprintf(out, "I am %s", p->name);\n}\n\nstruct Student {\n    struct Person base;\n    char school[50];\n};\n\nvoid initStudent(struct Student *s, const char *name, const char *school) {\n    initPerson(&s->base, name);\n    strcpy(s->school, school);\n}'
                      + ('\n\nvoid studentDescribe(struct Student *s, char *out) {\n    personDescribe(&s->base, out);\n    strcat(out, " from ");\n    strcat(out, s->school);\n}' if own else ""),
                      'char name[50], school[50];\nscanf(" %49[^\\n]", name);\nscanf(" %49[^\\n]", school);\nstruct Student s;\ninitStudent(&s, name, school);\nchar text[200];\n' + ("studentDescribe(&s, text);" if own else "personDescribe(&s.base, text);") + '\nprintf("%s\\n", text);'),
    "cpp": lambda own: ('class Person {\npublic:\n    string name;\n\n    Person(string name) {\n        this->name = name;\n    }\n\n    virtual string describe() {\n        return "I am " + name;\n    }\n};\n\nclass Student : public Person {\npublic:\n    string school;\n\n    Student(string name, string school) : Person(name) {\n        this->school = school;\n    }'
                        + ('\n\n    string describe() override {\n        return Person::describe() + " from " + school;\n    }' if own else "") + "\n};", "string name, school;\ngetline(cin, name);\ngetline(cin, school);\nStudent s(name, school);\ncout << s.describe() << endl;"),
    "java": lambda own: J('class Person {\n    String name;\n\n    Person(String name) {\n        this.name = name;\n    }\n\n    String describe() {\n        return "I am " + name;\n    }\n}\n\nclass Student extends Person {\n    String school;\n\n    Student(String name, String school) {\n        super(name);\n        this.school = school;\n    }'
                          + ('\n\n    String describe() {\n        return super.describe() + " from " + school;\n    }' if own else "") + "\n}", SC + "String name = sc.nextLine();\nString school = sc.nextLine();\nSystem.out.println(new Student(name, school).describe());"),
    "javascript": lambda own: ('class Person {\n    constructor(name) {\n        this.name = name;\n    }\n\n    describe() {\n        return "I am " + this.name;\n    }\n}\n\nclass Student extends Person {\n    constructor(name, school) {\n        super(name);\n        this.school = school;\n    }'
                               + ('\n\n    describe() {\n        return super.describe() + " from " + this.school;\n    }' if own else "") + "\n}", JS_LINES + "\nconsole.log(new Student(lines[0], lines[1]).describe());"),
}

SHAPES = {
    "c": ("struct Shape {\n    char kind;\n    int w, h, r;\n};\n\ndouble area(struct Shape *s) {\n    if (s->kind == 'r') {\n        return s->w * s->h;\n    }\n    if (s->kind == 'c') {\n        return 3.14 * s->r * s->r;\n    }\n    return 0;\n}",
          'char cmd[20];\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    struct Shape s = {0};\n    if (strcmp(cmd, "rect") == 0) {\n        s.kind = \'r\';\n        scanf("%d %d", &s.w, &s.h);\n    } else {\n        s.kind = \'c\';\n        scanf("%d", &s.r);\n    }\n    printf("%.2f\\n", area(&s));\n}'),
    "cpp": ("class Shape {\npublic:\n    virtual double area() {\n        return 0;\n    }\n\n    virtual ~Shape() {\n    }\n};\n\nclass Rect : public Shape {\npublic:\n    int w, h;\n\n    Rect(int w, int h) {\n        this->w = w;\n        this->h = h;\n    }\n\n    double area() override {\n        return w * h;\n    }\n};\n\nclass Circle : public Shape {\npublic:\n    int r;\n\n    Circle(int r) {\n        this->r = r;\n    }\n\n    double area() override {\n        return 3.14 * r * r;\n    }\n};",
            'string cmd;\ncout << fixed << setprecision(2);\nwhile (cin >> cmd && cmd != "end") {\n    Shape* s;\n    if (cmd == "rect") {\n        int w, h;\n        cin >> w >> h;\n        s = new Rect(w, h);\n    } else {\n        int r;\n        cin >> r;\n        s = new Circle(r);\n    }\n    cout << s->area() << endl;\n    delete s;\n}'),
    "java": J("class Shape {\n    double area() {\n        return 0;\n    }\n}\n\nclass Rect extends Shape {\n    int w, h;\n\n    Rect(int w, int h) {\n        this.w = w;\n        this.h = h;\n    }\n\n    double area() {\n        return w * h;\n    }\n}\n\nclass Circle extends Shape {\n    int r;\n\n    Circle(int r) {\n        this.r = r;\n    }\n\n    double area() {\n        return 3.14 * r * r;\n    }\n}",
              SC + 'while (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    Shape s;\n    if (cmd.equals("rect")) {\n        s = new Rect(sc.nextInt(), sc.nextInt());\n    } else {\n        s = new Circle(sc.nextInt());\n    }\n    System.out.println(String.format("%.2f", s.area()));\n}'),
    "javascript": ("class Shape {\n    area() {\n        return 0;\n    }\n}\n\nclass Rect extends Shape {\n    constructor(w, h) {\n        super();\n        this.w = w;\n        this.h = h;\n    }\n\n    area() {\n        return this.w * this.h;\n    }\n}\n\nclass Circle extends Shape {\n    constructor(r) {\n        super();\n        this.r = r;\n    }\n\n    area() {\n        return 3.14 * this.r * this.r;\n    }\n}",
                   JSL + 'while (lines[pos] !== "end") {\n    const parts = lines[pos++].split(" ").map((p, i) => (i === 0 ? p : Number(p)));\n    let s;\n    if (parts[0] === "rect") {\n        s = new Rect(parts[1], parts[2]);\n    } else {\n        s = new Circle(parts[1]);\n    }\n    console.log(s.area().toFixed(2));\n}'),
}

VEHICLE = {
    "c": ("struct Vehicle {\n    char name[50];\n    int wheels;\n};\n\nstruct Vehicle makeVehicle(const char *name, int wheels) {\n    struct Vehicle v;\n    strcpy(v.name, name);\n    v.wheels = wheels;\n    return v;\n}\n\nstruct Vehicle makeBike(const char *name) {\n    return makeVehicle(name, 2);\n}\n\nstruct Vehicle makeCar(const char *name) {\n    return makeVehicle(name, 4);\n}\n\nvoid describe(struct Vehicle *v) {\n    printf(\"%s has %d wheels\\n\", v->name, v->wheels);\n}",
          'char kind[20], name[50];\nscanf("%19s %49s", kind, name);\nstruct Vehicle v;\nif (strcmp(kind, "bike") == 0) {\n    v = makeBike(name);\n} else {\n    v = makeCar(name);\n}\ndescribe(&v);'),
    "cpp": ('class Vehicle {\npublic:\n    string name;\n    int wheels;\n\n    Vehicle(string name, int wheels) {\n        this->name = name;\n        this->wheels = wheels;\n    }\n\n    string describe() {\n        return name + " has " + to_string(wheels) + " wheels";\n    }\n};\n\nclass Bike : public Vehicle {\npublic:\n    Bike(string name) : Vehicle(name, 2) {\n    }\n};\n\nclass Car : public Vehicle {\npublic:\n    Car(string name) : Vehicle(name, 4) {\n    }\n};',
            'string kind, name;\ncin >> kind >> name;\nif (kind == "bike") {\n    cout << Bike(name).describe() << endl;\n} else {\n    cout << Car(name).describe() << endl;\n}'),
    "java": J('class Vehicle {\n    String name;\n    int wheels;\n\n    Vehicle(String name, int wheels) {\n        this.name = name;\n        this.wheels = wheels;\n    }\n\n    String describe() {\n        return name + " has " + wheels + " wheels";\n    }\n}\n\nclass Bike extends Vehicle {\n    Bike(String name) {\n        super(name, 2);\n    }\n}\n\nclass Car extends Vehicle {\n    Car(String name) {\n        super(name, 4);\n    }\n}',
              SC + 'String kind = sc.next();\nString name = sc.next();\nVehicle v;\nif (kind.equals("bike")) {\n    v = new Bike(name);\n} else {\n    v = new Car(name);\n}\nSystem.out.println(v.describe());'),
    "javascript": ('class Vehicle {\n    constructor(name, wheels) {\n        this.name = name;\n        this.wheels = wheels;\n    }\n\n    describe() {\n        return this.name + " has " + this.wheels + " wheels";\n    }\n}\n\nclass Bike extends Vehicle {\n    constructor(name) {\n        super(name, 2);\n    }\n}\n\nclass Car extends Vehicle {\n    constructor(name) {\n        super(name, 4);\n    }\n}',
                   JS_LINES + '\nlet v;\nif (lines[0] === "bike") {\n    v = new Bike(lines[1]);\n} else {\n    v = new Car(lines[1]);\n}\nconsole.log(v.describe());'),
}

PETS = {
    "c": ("struct Animal {\n    char kind;\n};\n\nconst char *speak(struct Animal *a) {\n    if (a->kind == 'd') {\n        return \"Woof\";\n    }\n    if (a->kind == 'c') {\n        return \"Meow\";\n    }\n    return \"...\";\n}",
          "struct Animal pets[] = {{'d'}, {'c'}, {'a'}, {'d'}};\nint dogs = 0;\nfor (int i = 0; i < 4; i++) {\n    printf(\"%s\\n\", speak(&pets[i]));\n    if (pets[i].kind == 'd') {\n        dogs++;\n    }\n}\nprintf(\"%d\\n\", dogs);"),
    "cpp": ('class Animal {\npublic:\n    virtual string speak() {\n        return "...";\n    }\n\n    virtual ~Animal() {\n    }\n};\n\nclass Dog : public Animal {\npublic:\n    string speak() override {\n        return "Woof";\n    }\n};\n\nclass Cat : public Animal {\npublic:\n    string speak() override {\n        return "Meow";\n    }\n};',
            "vector<Animal*> pets = {new Dog(), new Cat(), new Animal(), new Dog()};\nint dogs = 0;\nfor (Animal* p : pets) {\n    cout << p->speak() << endl;\n    if (dynamic_cast<Dog*>(p) != nullptr) {\n        dogs++;\n    }\n}\ncout << dogs << endl;\nfor (Animal* p : pets) {\n    delete p;\n}"),
    "java": J('class Animal {\n    String speak() {\n        return "...";\n    }\n}\n\nclass Dog extends Animal {\n    String speak() {\n        return "Woof";\n    }\n}\n\nclass Cat extends Animal {\n    String speak() {\n        return "Meow";\n    }\n}',
              "Animal[] pets = {new Dog(), new Cat(), new Animal(), new Dog()};\nint dogs = 0;\nfor (Animal p : pets) {\n    System.out.println(p.speak());\n    if (p instanceof Dog) {\n        dogs++;\n    }\n}\nSystem.out.println(dogs);"),
    "javascript": ('class Animal {\n    speak() {\n        return "...";\n    }\n}\n\nclass Dog extends Animal {\n    speak() {\n        return "Woof";\n    }\n}\n\nclass Cat extends Animal {\n    speak() {\n        return "Meow";\n    }\n}',
                   "const pets = [new Dog(), new Cat(), new Animal(), new Dog()];\nfor (const p of pets) {\n    console.log(p.speak());\n}\nconsole.log(pets.filter((p) => p instanceof Dog).length);"),
}

LIB_LOOP_C = 'struct Library lib;\nlib.n = 0;\nchar cmd[20], title[50];\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    scanf("%49s", title);\n    if (strcmp(cmd, "add") == 0) {\n        add(&lib, title);\n    } else if (strcmp(cmd, "borrow") == 0) {\n        borrow(&lib, title);\n    } else {\n        giveBack(&lib, title);\n    }\n}\nint first = 1;\nfor (int i = 0; i < lib.n; i++) {\n    if (lib.books[i].available) {\n        printf(first ? "%s" : " %s", lib.books[i].title);\n        first = 0;\n    }\n}\nprintf("\\n");'
LIBRARY = {
    "c": ('struct Book {\n    char title[50];\n    bool available;\n};\n\nstruct Library {\n    struct Book books[100];\n    int n;\n};\n\nstruct Book *find(struct Library *lib, const char *title) {\n    for (int i = 0; i < lib->n; i++) {\n        if (strcmp(lib->books[i].title, title) == 0) {\n            return &lib->books[i];\n        }\n    }\n    return NULL;\n}\n\nvoid add(struct Library *lib, const char *title) {\n    strcpy(lib->books[lib->n].title, title);\n    lib->books[lib->n].available = true;\n    lib->n++;\n}\n\nvoid borrow(struct Library *lib, const char *title) {\n    struct Book *b = find(lib, title);\n    if (b == NULL || !b->available) {\n        printf("Not available\\n");\n    } else {\n        b->available = false;\n        printf("Borrowed %s\\n", title);\n    }\n}\n\nvoid giveBack(struct Library *lib, const char *title) {\n    struct Book *b = find(lib, title);\n    if (b != NULL) {\n        b->available = true;\n    }\n}', LIB_LOOP_C),
    "cpp": ('class Book {\npublic:\n    string title;\n    bool available = true;\n\n    Book(string title) {\n        this->title = title;\n    }\n};\n\nclass Library {\npublic:\n    vector<Book> books;\n\n    Book* find(string title) {\n        for (Book& b : books) {\n            if (b.title == title) {\n                return &b;\n            }\n        }\n        return nullptr;\n    }\n\n    void add(Book book) {\n        books.push_back(book);\n    }\n\n    void borrow(string title) {\n        Book* b = find(title);\n        if (b == nullptr || !b->available) {\n            cout << "Not available" << endl;\n        } else {\n            b->available = false;\n            cout << "Borrowed " << title << endl;\n        }\n    }\n\n    void giveBack(string title) {\n        Book* b = find(title);\n        if (b != nullptr) {\n            b->available = true;\n        }\n    }\n};',
            'Library lib;\nstring cmd, title;\nwhile (cin >> cmd && cmd != "end") {\n    cin >> title;\n    if (cmd == "add") {\n        lib.add(Book(title));\n    } else if (cmd == "borrow") {\n        lib.borrow(title);\n    } else {\n        lib.giveBack(title);\n    }\n}\nstring out = "";\nfor (Book& b : lib.books) {\n    if (b.available) {\n        out += (out == "" ? "" : " ") + b.title;\n    }\n}\ncout << out << endl;'),
    "java": J('class Book {\n    String title;\n    boolean available = true;\n\n    Book(String title) {\n        this.title = title;\n    }\n}\n\nclass Library {\n    ArrayList<Book> books = new ArrayList<>();\n\n    Book find(String title) {\n        for (Book b : books) {\n            if (b.title.equals(title)) {\n                return b;\n            }\n        }\n        return null;\n    }\n\n    void add(Book book) {\n        books.add(book);\n    }\n\n    void borrow(String title) {\n        Book b = find(title);\n        if (b == null || !b.available) {\n            System.out.println("Not available");\n        } else {\n            b.available = false;\n            System.out.println("Borrowed " + title);\n        }\n    }\n\n    void giveBack(String title) {\n        Book b = find(title);\n        if (b != null) {\n            b.available = true;\n        }\n    }\n}',
              SC + 'Library lib = new Library();\nwhile (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    String title = sc.next();\n    if (cmd.equals("add")) {\n        lib.add(new Book(title));\n    } else if (cmd.equals("borrow")) {\n        lib.borrow(title);\n    } else {\n        lib.giveBack(title);\n    }\n}\nArrayList<String> left = new ArrayList<>();\nfor (Book b : lib.books) {\n    if (b.available) {\n        left.add(b.title);\n    }\n}\nSystem.out.println(String.join(" ", left));'),
    "javascript": ('class Book {\n    constructor(title) {\n        this.title = title;\n        this.available = true;\n    }\n}\n\nclass Library {\n    constructor() {\n        this.books = [];\n    }\n\n    find(title) {\n        for (const b of this.books) {\n            if (b.title === title) {\n                return b;\n            }\n        }\n        return null;\n    }\n\n    add(book) {\n        this.books.push(book);\n    }\n\n    borrow(title) {\n        const b = this.find(title);\n        if (b === null || !b.available) {\n            console.log("Not available");\n        } else {\n            b.available = false;\n            console.log("Borrowed " + title);\n        }\n    }\n\n    giveBack(title) {\n        const b = this.find(title);\n        if (b !== null) {\n            b.available = true;\n        }\n    }\n}',
                   JSL + 'const lib = new Library();\nwhile (lines[pos] !== "end") {\n    const [cmd, title] = lines[pos++].split(" ");\n    if (cmd === "add") {\n        lib.add(new Book(title));\n    } else if (cmd === "borrow") {\n        lib.borrow(title);\n    } else {\n        lib.giveBack(title);\n    }\n}\nconsole.log(lib.books.filter((b) => b.available).map((b) => b.title).join(" "));'),
}

CART = {
    "c": ("struct Item {\n    char name[50];\n    int price;\n    int qty;\n};\n\nstruct Cart {\n    struct Item items[100];\n    int n;\n};\n\nvoid cartAdd(struct Cart *c, const char *name, int price, int qty) {\n    strcpy(c->items[c->n].name, name);\n    c->items[c->n].price = price;\n    c->items[c->n].qty = qty;\n    c->n++;\n}\n\nint cartTotal(struct Cart *c) {\n    int total = 0;\n    for (int i = 0; i < c->n; i++) {\n        total += c->items[i].price * c->items[i].qty;\n    }\n    return total;\n}",
          'struct Cart cart;\ncart.n = 0;\nchar name[50];\nint price, qty;\nwhile (scanf("%49s", name) == 1 && strcmp(name, "done") != 0) {\n    scanf("%d %d", &price, &qty);\n    cartAdd(&cart, name, price, qty);\n}\nprintf("%d\\n%d\\n", cart.n, cartTotal(&cart));'),
    "cpp": ("struct Item {\n    string name;\n    int price;\n    int qty;\n};\n\nclass Cart {\npublic:\n    vector<Item> items;\n\n    void add(string name, int price, int qty) {\n        items.push_back({name, price, qty});\n    }\n\n    int total() {\n        int sum = 0;\n        for (Item it : items) {\n            sum += it.price * it.qty;\n        }\n        return sum;\n    }\n};",
            'Cart cart;\nstring name;\nint price, qty;\nwhile (cin >> name && name != "done") {\n    cin >> price >> qty;\n    cart.add(name, price, qty);\n}\ncout << cart.items.size() << endl;\ncout << cart.total() << endl;'),
    "java": J("class Item {\n    String name;\n    int price, qty;\n\n    Item(String name, int price, int qty) {\n        this.name = name;\n        this.price = price;\n        this.qty = qty;\n    }\n}\n\nclass Cart {\n    ArrayList<Item> items = new ArrayList<>();\n\n    void add(String name, int price, int qty) {\n        items.add(new Item(name, price, qty));\n    }\n\n    int total() {\n        int sum = 0;\n        for (Item it : items) {\n            sum += it.price * it.qty;\n        }\n        return sum;\n    }\n}",
              SC + 'Cart cart = new Cart();\nwhile (true) {\n    String name = sc.next();\n    if (name.equals("done")) {\n        break;\n    }\n    cart.add(name, sc.nextInt(), sc.nextInt());\n}\nSystem.out.println(cart.items.size());\nSystem.out.println(cart.total());'),
    "javascript": ("class Cart {\n    constructor() {\n        this.items = [];\n    }\n\n    add(name, price, qty) {\n        this.items.push({ name, price, qty });\n    }\n\n    total() {\n        let sum = 0;\n        for (const it of this.items) {\n            sum += it.price * it.qty;\n        }\n        return sum;\n    }\n}",
                   JSL + 'const cart = new Cart();\nwhile (lines[pos] !== "done") {\n    const [name, price, qty] = lines[pos++].split(" ");\n    cart.add(name, Number(price), Number(qty));\n}\nconsole.log(cart.items.length);\nconsole.log(cart.total());'),
}

QUEUE = {
    "c": ('struct Queue {\n    char people[100][50];\n    int front;\n    int back;\n};\n\nvoid join(struct Queue *q, const char *name) {\n    strcpy(q->people[q->back], name);\n    q->back++;\n}\n\nconst char *serve(struct Queue *q) {\n    if (q->front == q->back) {\n        return "nobody";\n    }\n    q->front++;\n    return q->people[q->front - 1];\n}\n\nint size(struct Queue *q) {\n    return q->back - q->front;\n}',
          'struct Queue q;\nq.front = 0;\nq.back = 0;\nchar cmd[20], name[50];\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    if (strcmp(cmd, "join") == 0) {\n        scanf("%49s", name);\n        join(&q, name);\n    } else {\n        printf("%s\\n", serve(&q));\n    }\n}\nprintf("%d\\n", size(&q));'),
    "cpp": ('class Queue {\npublic:\n    vector<string> people;\n\n    void join(string name) {\n        people.push_back(name);\n    }\n\n    string serve() {\n        if (people.empty()) {\n            return "nobody";\n        }\n        string first = people[0];\n        people.erase(people.begin());\n        return first;\n    }\n\n    int size() {\n        return people.size();\n    }\n};',
            'Queue q;\nstring cmd, name;\nwhile (cin >> cmd && cmd != "end") {\n    if (cmd == "join") {\n        cin >> name;\n        q.join(name);\n    } else {\n        cout << q.serve() << endl;\n    }\n}\ncout << q.size() << endl;'),
    "java": J('class Queue {\n    ArrayList<String> people = new ArrayList<>();\n\n    void join(String name) {\n        people.add(name);\n    }\n\n    String serve() {\n        if (people.isEmpty()) {\n            return "nobody";\n        }\n        return people.remove(0);\n    }\n\n    int size() {\n        return people.size();\n    }\n}',
              SC + 'Queue q = new Queue();\nwhile (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    if (cmd.equals("join")) {\n        q.join(sc.next());\n    } else {\n        System.out.println(q.serve());\n    }\n}\nSystem.out.println(q.size());'),
    "javascript": (cls_js("Queue", "", "this.people = [];", 'join(name) {\n    this.people.push(name);\n}\n\nserve() {\n    if (this.people.length === 0) {\n        return "nobody";\n    }\n    return this.people.shift();\n}\n\nsize() {\n    return this.people.length;\n}'),
                   JSL + 'const q = new Queue();\nwhile (lines[pos] !== "end") {\n    const parts = lines[pos++].split(" ");\n    if (parts[0] === "join") {\n        q.join(parts[1]);\n    } else {\n        console.log(q.serve());\n    }\n}\nconsole.log(q.size());'),
}

HERO = {
    "c": ("struct Hero {\n    char name[50];\n    int maxHp;\n    int hp;\n};\n\nvoid takeHit(struct Hero *h, int dmg) {\n    h->hp -= dmg;\n    if (h->hp < 0) {\n        h->hp = 0;\n    }\n}\n\nvoid heal(struct Hero *h, int n) {\n    h->hp += n;\n    if (h->hp > h->maxHp) {\n        h->hp = h->maxHp;\n    }\n}\n\nbool isAlive(struct Hero *h) {\n    return h->hp > 0;\n}",
          'struct Hero h;\nscanf("%49s %d", h.name, &h.hp);\nh.maxHp = h.hp;\nchar cmd[20];\nint n;\nwhile (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {\n    scanf("%d", &n);\n    if (strcmp(cmd, "hit") == 0) {\n        takeHit(&h, n);\n    } else {\n        heal(&h, n);\n    }\n    printf("%s %d\\n", h.name, h.hp);\n}\nif (isAlive(&h)) {\n    printf("alive\\n");\n} else {\n    printf("defeated\\n");\n}'),
    "cpp": (cls_cpp("Hero", ["string name;", "int maxHp, hp;"], "string name, int hp", "this->name = name;\nmaxHp = hp;\nthis->hp = hp;", "void takeHit(int dmg) {\n    hp = max(0, hp - dmg);\n}\n\nvoid heal(int n) {\n    hp = min(maxHp, hp + n);\n}\n\nbool isAlive() {\n    return hp > 0;\n}"),
            'string name;\nint hp;\ncin >> name >> hp;\nHero h(name, hp);\nstring cmd;\nint n;\nwhile (cin >> cmd && cmd != "end") {\n    cin >> n;\n    if (cmd == "hit") {\n        h.takeHit(n);\n    } else {\n        h.heal(n);\n    }\n    cout << h.name << " " << h.hp << endl;\n}\ncout << (h.isAlive() ? "alive" : "defeated") << endl;'),
    "java": J(cls_java("Hero", ["String name;", "int maxHp, hp;"], "String name, int hp", "this.name = name;\nmaxHp = hp;\nthis.hp = hp;", "void takeHit(int dmg) {\n    hp = Math.max(0, hp - dmg);\n}\n\nvoid heal(int n) {\n    hp = Math.min(maxHp, hp + n);\n}\n\nboolean isAlive() {\n    return hp > 0;\n}"),
              SC + 'String name = sc.next();\nHero h = new Hero(name, sc.nextInt());\nwhile (true) {\n    String cmd = sc.next();\n    if (cmd.equals("end")) {\n        break;\n    }\n    int n = sc.nextInt();\n    if (cmd.equals("hit")) {\n        h.takeHit(n);\n    } else {\n        h.heal(n);\n    }\n    System.out.println(h.name + " " + h.hp);\n}\nSystem.out.println(h.isAlive() ? "alive" : "defeated");'),
    "javascript": (cls_js("Hero", "name, hp", "this.name = name;\nthis.maxHp = hp;\nthis.hp = hp;", "takeHit(dmg) {\n    this.hp = Math.max(0, this.hp - dmg);\n}\n\nheal(n) {\n    this.hp = Math.min(this.maxHp, this.hp + n);\n}\n\nisAlive() {\n    return this.hp > 0;\n}"),
                   JS_LINES + '\nconst h = new Hero(lines[0], Number(lines[1]));\nlet pos = 2;\nwhile (lines[pos] !== "end") {\n    const [cmd, n] = lines[pos++].split(" ");\n    if (cmd === "hit") {\n        h.takeHit(Number(n));\n    } else {\n        h.heal(Number(n));\n    }\n    console.log(h.name + " " + h.hp);\n}\nconsole.log(h.isAlive() ? "alive" : "defeated");'),
}

STAFF = {
    "c": ("struct Employee {\n    char name[50];\n    int salary;\n    int bonus;\n    bool isManager;\n};\n\nint pay(struct Employee *e) {\n    if (e->isManager) {\n        return e->salary + e->bonus;\n    }\n    return e->salary;\n}",
          'struct Employee staff[100];\nint n = 0;\nchar kind[10];\nwhile (scanf("%9s", kind) == 1 && strcmp(kind, "end") != 0) {\n    struct Employee e = {"", 0, 0, false};\n    scanf("%49s %d", e.name, &e.salary);\n    if (strcmp(kind, "mgr") == 0) {\n        scanf("%d", &e.bonus);\n        e.isManager = true;\n    }\n    staff[n++] = e;\n}\nint total = 0;\nfor (int i = 0; i < n; i++) {\n    printf("%s %d\\n", staff[i].name, pay(&staff[i]));\n    total += pay(&staff[i]);\n}\nprintf("%d\\n", total);'),
    "cpp": ("class Employee {\npublic:\n    string name;\n    int salary;\n\n    Employee(string name, int salary) {\n        this->name = name;\n        this->salary = salary;\n    }\n\n    virtual int pay() {\n        return salary;\n    }\n\n    virtual ~Employee() {\n    }\n};\n\nclass Manager : public Employee {\npublic:\n    int bonus;\n\n    Manager(string name, int salary, int bonus) : Employee(name, salary) {\n        this->bonus = bonus;\n    }\n\n    int pay() override {\n        return Employee::pay() + bonus;\n    }\n};",
            'vector<Employee*> staff;\nstring kind, name;\nint salary, bonus;\nwhile (cin >> kind && kind != "end") {\n    cin >> name >> salary;\n    if (kind == "emp") {\n        staff.push_back(new Employee(name, salary));\n    } else {\n        cin >> bonus;\n        staff.push_back(new Manager(name, salary, bonus));\n    }\n}\nint total = 0;\nfor (Employee* s : staff) {\n    cout << s->name << " " << s->pay() << endl;\n    total += s->pay();\n}\ncout << total << endl;\nfor (Employee* s : staff) {\n    delete s;\n}'),
    "java": J("class Employee {\n    String name;\n    int salary;\n\n    Employee(String name, int salary) {\n        this.name = name;\n        this.salary = salary;\n    }\n\n    int pay() {\n        return salary;\n    }\n}\n\nclass Manager extends Employee {\n    int bonus;\n\n    Manager(String name, int salary, int bonus) {\n        super(name, salary);\n        this.bonus = bonus;\n    }\n\n    int pay() {\n        return super.pay() + bonus;\n    }\n}",
              SC + 'ArrayList<Employee> staff = new ArrayList<>();\nwhile (true) {\n    String kind = sc.next();\n    if (kind.equals("end")) {\n        break;\n    }\n    String name = sc.next();\n    int salary = sc.nextInt();\n    if (kind.equals("emp")) {\n        staff.add(new Employee(name, salary));\n    } else {\n        staff.add(new Manager(name, salary, sc.nextInt()));\n    }\n}\nint total = 0;\nfor (Employee s : staff) {\n    System.out.println(s.name + " " + s.pay());\n    total += s.pay();\n}\nSystem.out.println(total);'),
    "javascript": ("class Employee {\n    constructor(name, salary) {\n        this.name = name;\n        this.salary = salary;\n    }\n\n    pay() {\n        return this.salary;\n    }\n}\n\nclass Manager extends Employee {\n    constructor(name, salary, bonus) {\n        super(name, salary);\n        this.bonus = bonus;\n    }\n\n    pay() {\n        return super.pay() + this.bonus;\n    }\n}",
                   JSL + 'const staff = [];\nwhile (lines[pos] !== "end") {\n    const parts = lines[pos++].split(" ");\n    if (parts[0] === "emp") {\n        staff.push(new Employee(parts[1], Number(parts[2])));\n    } else {\n        staff.push(new Manager(parts[1], Number(parts[2]), Number(parts[3])));\n    }\n}\nlet total = 0;\nfor (const s of staff) {\n    console.log(s.name + " " + s.pay());\n    total += s.pay();\n}\nconsole.log(total);'),
}

MATRIX = {
    "c": ("struct Matrix {\n    int r, c;\n    int cells[10][10];\n};\n\nstruct Matrix readMatrix(int r, int c) {\n    struct Matrix m = {r, c};\n    for (int i = 0; i < r; i++) {\n        for (int j = 0; j < c; j++) {\n            scanf(\"%d\", &m.cells[i][j]);\n        }\n    }\n    return m;\n}\n\nstruct Matrix addMatrix(struct Matrix a, struct Matrix b) {\n    struct Matrix s = {a.r, a.c};\n    for (int i = 0; i < a.r; i++) {\n        for (int j = 0; j < a.c; j++) {\n            s.cells[i][j] = a.cells[i][j] + b.cells[i][j];\n        }\n    }\n    return s;\n}\n\nstruct Matrix transpose(struct Matrix a) {\n    struct Matrix t = {a.c, a.r};\n    for (int i = 0; i < a.r; i++) {\n        for (int j = 0; j < a.c; j++) {\n            t.cells[j][i] = a.cells[i][j];\n        }\n    }\n    return t;\n}\n\nvoid printMatrix(struct Matrix m) {\n    for (int i = 0; i < m.r; i++) {\n        for (int j = 0; j < m.c; j++) {\n            printf(j > 0 ? \" %d\" : \"%d\", m.cells[i][j]);\n        }\n        printf(\"\\n\");\n    }\n}",
          'int r, c;\nscanf("%d %d", &r, &c);\nstruct Matrix a = readMatrix(r, c);\nstruct Matrix b = readMatrix(r, c);\nstruct Matrix s = addMatrix(a, b);\nprintMatrix(s);\nprintMatrix(transpose(s));'),
    "cpp": ('class Matrix {\npublic:\n    vector<vector<int>> rows;\n\n    Matrix(vector<vector<int>> rows) {\n        this->rows = rows;\n    }\n\n    Matrix operator+(const Matrix& other) const {\n        vector<vector<int>> out = rows;\n        for (int i = 0; i < (int) rows.size(); i++) {\n            for (int j = 0; j < (int) rows[i].size(); j++) {\n                out[i][j] += other.rows[i][j];\n            }\n        }\n        return Matrix(out);\n    }\n\n    Matrix transpose() const {\n        vector<vector<int>> out(rows[0].size(), vector<int>(rows.size()));\n        for (int i = 0; i < (int) rows.size(); i++) {\n            for (int j = 0; j < (int) rows[i].size(); j++) {\n                out[j][i] = rows[i][j];\n            }\n        }\n        return Matrix(out);\n    }\n};\n\nostream& operator<<(ostream& out, const Matrix& m) {\n    for (int i = 0; i < (int) m.rows.size(); i++) {\n        for (int j = 0; j < (int) m.rows[i].size(); j++) {\n            out << (j > 0 ? " " : "") << m.rows[i][j];\n        }\n        if (i + 1 < (int) m.rows.size()) {\n            out << "\\n";\n        }\n    }\n    return out;\n}\n\nMatrix readMatrix(int r, int c) {\n    vector<vector<int>> rows(r, vector<int>(c));\n    for (int i = 0; i < r; i++) {\n        for (int j = 0; j < c; j++) {\n            cin >> rows[i][j];\n        }\n    }\n    return Matrix(rows);\n}',
            "int r, c;\ncin >> r >> c;\nMatrix a = readMatrix(r, c);\nMatrix b = readMatrix(r, c);\nMatrix s = a + b;\ncout << s << endl;\ncout << s.transpose() << endl;"),
    "java": ("static Matrix readMatrix(Scanner sc, int r, int c) {\n    int[][] rows = new int[r][c];\n    for (int i = 0; i < r; i++) {\n        for (int j = 0; j < c; j++) {\n            rows[i][j] = sc.nextInt();\n        }\n    }\n    return new Matrix(rows);\n}",
             SC + "int r = sc.nextInt();\nint c = sc.nextInt();\nMatrix a = readMatrix(sc, r, c);\nMatrix b = readMatrix(sc, r, c);\nMatrix s = a.add(b);\nSystem.out.println(s);\nSystem.out.println(s.transpose());",
             'class Matrix {\n    int[][] rows;\n\n    Matrix(int[][] rows) {\n        this.rows = rows;\n    }\n\n    Matrix add(Matrix other) {\n        int[][] out = new int[rows.length][rows[0].length];\n        for (int i = 0; i < rows.length; i++) {\n            for (int j = 0; j < rows[0].length; j++) {\n                out[i][j] = rows[i][j] + other.rows[i][j];\n            }\n        }\n        return new Matrix(out);\n    }\n\n    Matrix transpose() {\n        int[][] out = new int[rows[0].length][rows.length];\n        for (int i = 0; i < rows.length; i++) {\n            for (int j = 0; j < rows[0].length; j++) {\n                out[j][i] = rows[i][j];\n            }\n        }\n        return new Matrix(out);\n    }\n\n    public String toString() {\n        StringBuilder sb = new StringBuilder();\n        for (int i = 0; i < rows.length; i++) {\n            for (int j = 0; j < rows[i].length; j++) {\n                if (j > 0) {\n                    sb.append(" ");\n                }\n                sb.append(rows[i][j]);\n            }\n            if (i + 1 < rows.length) {\n                sb.append("\\n");\n            }\n        }\n        return sb.toString();\n    }\n}'),
    "javascript": ('class Matrix {\n    constructor(rows) {\n        this.rows = rows;\n    }\n\n    add(other) {\n        return new Matrix(this.rows.map((row, i) => row.map((x, j) => x + other.rows[i][j])));\n    }\n\n    transpose() {\n        return new Matrix(this.rows[0].map((_, j) => this.rows.map((row) => row[j])));\n    }\n\n    toString() {\n        return this.rows.map((row) => row.join(" ")).join("\\n");\n    }\n}',
                   JS_LINES + '\nconst [r] = lines[0].split(" ").map(Number);\nconst grid = (start) => lines.slice(start, start + r).map((line) => line.trim().split(" ").map(Number));\nconst s = new Matrix(grid(1)).add(new Matrix(grid(1 + r)));\nconsole.log(String(s));\nconsole.log(String(s.transpose()));'),
}

PROBLEMS += [
    # 31 extend with the parent's method
    W(*[DESCRIBE[lang](True) for lang in LANGS], start=tuple(DESCRIBE[lang](False) for lang in LANGS),
      title={"c": "Build on the parent's text", "cpp": "Extend with Person::describe"},
      text={"c": "This program prints only the person's text. Add a function `studentDescribe` that writes the person's text followed by ` from <school>`, by calling personDescribe first, and use it.",
            "cpp": "Change Student so describe returns the parent's text followed by ` from <school>`, using Person::describe().",
            "java": "Change Student so describe returns the parent's text followed by ` from <school>`, using super.describe().",
            "javascript": "Change Student so describe returns the parent's text followed by ` from <school>`, using super.describe()."},
      hints={"c": ["personDescribe(&s->base, out) writes \"I am <name>\" into out.", "strcat adds \" from \" and the school to the end."], "cpp": ["Person::describe() gives the parent's text.", "Add the school to the end."],
             "*": ["super.describe() gives the parent's text.", "Add the school to the end."]},
      mistake="Copying the parent's text by hand, which breaks if the parent changes.", notes={"c": N_EMBED["c"], "cpp": N["cpp"] + " Person::describe() calls the parent's version even inside an override.", "java": N["java"], "javascript": N["javascript"]}),
    # 32 shapes
    W(*[SHAPES[lang] for lang in LANGS], own=True,
      text={"c": "Write a struct `Shape` with a kind field (`r` for a rectangle with w and h, `c` for a circle with r) and a function `area` that checks the kind (use 3.14 for pi). Read lines like `rect 3 4` or `circle 2` until `end` and print each area with 2 decimals.",
            "*": "Write a class `Shape` with a method `area()` that returns 0, and two children: `Rect(w, h)` and `Circle(r)` (use 3.14 for pi) that override area. Read lines like `rect 3 4` or `circle 2` until `end` and print each area with 2 decimals."},
      hints={"c": ["area checks s->kind and uses the right formula.", "Fill in the fields the kind needs."], "*": ["Each child has its own area.", "The loop does not care which shape it has; it just calls area()."]},
      mistake={"c": "Forgetting to set the kind, so area returns 0.", "*": "Putting if checks inside one area method instead of using separate classes."},
      notes={"c": N_KIND["c"], "cpp": "A Shape* can point to a Rect or a Circle; because area is virtual, s->area() runs the right one. new makes the object and delete frees it.",
             "java": "A Shape variable can hold a Rect or a Circle, and s.area() runs the right one.", "javascript": "A child with its own constructor must call super() before using this."}),
    # 33 vehicles
    W(*[VEHICLE[lang] for lang in LANGS],
      text={"c": "Write a struct `Vehicle` with name and wheels, a function `describe` that prints `<name> has <wheels> wheels`, and functions `makeBike(name)` (2 wheels) and `makeCar(name)` (4 wheels) that use makeVehicle. Read a type (`bike` or `car`) and a name on two lines and print the description.",
            "cpp": "Write a class `Vehicle(name, wheels)` with `describe()` returning `<name> has <wheels> wheels`, and children `Bike(name)` (2 wheels) and `Car(name)` (4 wheels) that call the parent constructor. Read a type (`bike` or `car`) and a name on two lines and print the description.",
            "*": "Write a class `Vehicle(name, wheels)` with `describe()` returning `<name> has <wheels> wheels`, and children `Bike(name)` (2 wheels) and `Car(name)` (4 wheels) that use super(...). Read a type (`bike` or `car`) and a name on two lines and print the description."},
      hints={"c": ["makeBike passes 2 wheels to makeVehicle.", "describe is written once."], "*": ["Each child passes its number of wheels to the parent.", "describe lives only in Vehicle."]},
      mistake={"c": "Writing a describe for each kind.", "*": "Writing describe again in each child."}, notes={"c": "C has no inheritance: makeBike and makeCar fill in the wheels and use makeVehicle.", "cpp": N["cpp"], "java": N["java"], "javascript": N["javascript"]}),
    # 34 type check
    W(*[PETS[lang] for lang in LANGS], title={"c": "Count one kind", "cpp": "dynamic_cast check", "java": "instanceof check", "javascript": "instanceof check"},
      text={"c": "Using a struct `Animal` with a kind field (`d` for a dog, `c` for a cat, `a` for any other animal) and a function speak that returns `Woof`, `Meow` or `...`, make an array of a dog, a cat, an animal and a dog, print each speak, then print how many are dogs.",
            "cpp": "Using the classes `Animal`, `Dog` and `Cat` (each with a speak method returning `...`, `Woof` and `Meow`), make a vector of pointers to a Dog, a Cat, an Animal and a Dog, print each speak, then print how many are Dogs using dynamic_cast.",
            "java": "Using the classes `Animal`, `Dog extends Animal` and `Cat extends Animal` (each with a speak method returning `...`, `Woof` and `Meow`), make an array of a Dog, a Cat, an Animal and a Dog, print each speak, then print how many are Dogs using instanceof.",
            "javascript": "Using the classes `Animal`, `Dog extends Animal` and `Cat extends Animal` (each with a speak method returning `...`, `Woof` and `Meow`), make an array of a Dog, a Cat, an Animal and a Dog, print each speak, then print how many are Dogs using instanceof."},
      hints={"c": ["The kind field says which animal it is.", "Count the ones whose kind is d."], "cpp": ["dynamic_cast<Dog*>(p) gives nullptr when p is not a Dog.", "Count the ones that are not nullptr."],
             "java": ["p instanceof Dog is true for Dog objects.", "Count them in the loop."], "javascript": ["p instanceof Dog is true for Dog objects.", "filter keeps them; length counts them."]},
      mistake={"c": "Counting every animal.", "cpp": "Casting to Animal*, which works for all four.", "*": "Checking instanceof Animal, which is true for all four."},
      notes={"c": N_KIND["c"], "cpp": "dynamic_cast checks the real type behind a pointer; the class needs a virtual method for it to work.", "java": N["java"], "javascript": N["javascript"]}),
    # 35 library
    W(*[LIBRARY[lang] for lang in LANGS],
      text={"c": "Write structs `Book` (title, and available, which starts true) and `Library` (an array of books and a count), with functions `add`, `borrow` (prints `Borrowed <title>`, or `Not available` if missing or already borrowed) and `giveBack`. Read commands `add <title>`, `borrow <title>`, `return <title>` until `end` (titles are one word), then print the available titles in the order added, joined by spaces.",
            "*": "Write classes `Book(title)` with an `available` field (starts true) and `Library` with `add(book)`, `borrow(title)` (prints `Borrowed <title>`, or `Not available` if missing or already borrowed) and `giveBack(title)`. Read commands `add <title>`, `borrow <title>`, `return <title>` until `end` (titles are one word), then print the available titles in the order added, joined by spaces."},
      hints={"c": ["find gives a pointer to the book, or NULL.", "Change the book through that pointer."], "cpp": ["find gives a pointer to the book in the vector, or nullptr.", "for (Book& b : books) loops over the real books, not copies."],
             "*": ["Library keeps a list of Book objects.", "A helper method find(title) avoids repeating the search."]},
      mistake={"cpp": "Looping with for (Book b : books), which changes copies and leaves the books as they were.", "*": "Storing only titles, so there is nowhere to keep the available flag."},
      notes=nt(c="A function can give back a pointer into an array, or NULL when nothing matched.", cpp="Book& is a reference: the loop works on the books themselves.", java="find gives back null when no book matches.", js="find gives back null when no book matches.")),
    # 36 shopping cart
    W(*[CART[lang] for lang in LANGS],
      text={"c": "Write a struct `Cart` holding an array of items (each a struct with name, price and quantity), with functions `cartAdd(&cart, name, price, qty)` and `cartTotal(&cart)`. Read lines `<name> <price> <qty>` until `done`, then print the number of different items and the total cost.",
            "*": "Write a class `Cart` with `add(name, price, qty)` and `total()`. Read lines `<name> <price> <qty>` until `done`, then print the number of different items and the total cost."},
      hints={"c": ["Each item is a struct Item in the cart's array.", "cartTotal adds price times quantity for each item."], "cpp": ["Store each item as a small struct in a vector.", "total adds price times quantity for each item."],
             "java": ["Store each item as a small Item object in a list.", "total adds price times quantity for each item."], "javascript": ["Store each item as an object { name, price, qty }.", "total adds price times quantity for each item."]},
      mistake="Adding the prices without multiplying by the quantity.",
      notes=nt(c="Each item is a struct, the nearest thing C has to a fixed group of values.", cpp="A struct Item groups the three values; {name, price, qty} makes one.", java="Java has no tuples, so each item is a small Item class.", js="Each item is a small object; { name, price, qty } is short for { name: name, price: price, qty: qty }.")),
    # 37 queue
    W(*[QUEUE[lang] for lang in LANGS],
      text={"c": "Write a struct `Queue` with functions `join(&q, name)`, `serve(&q)` (returns the first name, or `nobody`) and `size(&q)`. Read commands `join <name>`, `serve` until `end`. Print each served name, then the number still waiting.",
            "*": "Write a class `Queue` with `join(name)`, `serve()` (returns the first name, or `nobody`) and `size()`. Read commands `join <name>`, `serve` until `end`. Print each served name, then the number still waiting using size()."},
      hints={"c": ["front is the next person to serve and back is where the next person joins.", "The number waiting is back - front."], "cpp": ["A queue serves the first person who joined.", "erase(people.begin()) removes the first item."],
             "java": ["A queue serves the first person who joined.", "remove(0) removes and returns the first item."], "javascript": ["A queue serves the first person who joined.", "shift() removes and returns the first item."]},
      mistake={"c": "Serving from the back, which serves the last person who joined.", "cpp": "Using pop_back, which serves the last person who joined.", "java": "Removing the last item, which serves the last person who joined.", "javascript": "Using pop(), which serves the last person who joined."},
      notes=nt(c="Two positions, front and back, keep track of the queue inside one array.")),
    # 38 game character
    W(*[HERO[lang] for lang in LANGS],
      text={"c": "Write a struct `Hero` with name, hp and the starting hp, and functions `takeHit(&h, dmg)` (hp never below 0), `heal(&h, n)` (hp never above the starting hp) and `isAlive(&h)`. Read the name and hp on two lines, then commands `hit <n>` or `heal <n>` until `end`. Print `<name> <hp>` after each command, and finally `alive` or `defeated`.",
            "*": "Write a class `Hero(name, hp)` with `takeHit(dmg)` (hp never below 0), `heal(n)` (hp never above the starting hp) and `isAlive()`. Read the name and hp on two lines, then commands `hit <n>` or `heal <n>` until `end`. Print `<name> <hp>` after each command, and finally `alive` or `defeated`."},
      hints={"c": ["Keep the starting hp as maxHp.", "Two ifs keep hp within the limits."], "*": ["Keep the starting hp as maxHp.", "max and min keep hp within limits."]},
      mistake="Letting heal go above the starting hp.", notes=N),
    # 39 employees and pay
    W(*[STAFF[lang] for lang in LANGS],
      text={"c": "Write a struct `Employee` with name, salary, bonus and a flag isManager, and a function `pay` that returns the salary, plus the bonus for a manager. Read lines `emp <name> <salary>` or `mgr <name> <salary> <bonus>` until `end`. Print each person's name and pay, then the total pay.",
            "cpp": "Write a class `Employee(name, salary)` with a virtual `pay()` returning the salary, and `Manager` (a child of Employee) that adds a bonus: pay() returns Employee::pay() + bonus. Read lines `emp <name> <salary>` or `mgr <name> <salary> <bonus>` until `end`. Print each person's name and pay, then the total pay.",
            "*": "Write a class `Employee(name, salary)` with `pay()` returning the salary, and `Manager extends Employee` that adds a bonus: pay() returns super.pay() + bonus. Read lines `emp <name> <salary>` or `mgr <name> <salary> <bonus>` until `end`. Print each person's name and pay, then the total pay."},
      hints={"c": ["pay checks isManager.", "Ordinary employees have bonus 0 and isManager false."], "cpp": ["Manager::pay can use Employee::pay().", "The loop calls pay() on each person without checking the type."],
             "*": ["Manager's pay can use super.pay().", "The loop calls pay() on each person without checking the type."]},
      mistake={"c": "Adding the bonus for everyone.", "*": "Storing the bonus on Employee, which every employee does not have."},
      notes={"c": N_KIND["c"], "cpp": "A vector of Employee* can hold Managers too; virtual pay runs the right version. delete frees each object at the end.", "java": N["java"], "javascript": N["javascript"]}),
    # 40 matrix
    W(*[MATRIX[lang] for lang in LANGS],
      text={"c": "Write a struct `Matrix` (rows, columns and the cells), with functions `addMatrix(a, b)` (adds matching cells), `transpose(a)` and `printMatrix(m)` (rows on separate lines, numbers separated by spaces). Read r and c, then two r by c grids. Print A + B, then the transpose of A + B.",
            "cpp": "Write a class `Matrix` made from a vector of rows, with an operator<< (rows on separate lines, numbers separated by spaces), an operator+ (adds matching cells) and transpose(). Read r and c, then two r by c grids. Print A + B, then the transpose of A + B.",
            "*": "Write a class `Matrix` made from its rows, with toString (rows on separate lines, numbers separated by spaces), add(other) (adds matching cells) and transpose(). Read r and c, then two r by c grids. Print A + B, then the transpose of A + B."},
      hints={"*": ["Add cell [i][j] of one to cell [i][j] of the other.", "The transpose puts cell [i][j] at [j][i]."], "javascript": ["map with the position adds matching cells.", "The transpose's row j is the j-th item of every row."]},
      mistake="Changing the first matrix inside add, which changes A too.",
      notes=nt(c="The struct holds a fixed 10 by 10 grid and says how much of it is used.", java="Java cannot change what + does for a class, so the class gets an add method.", js="JavaScript cannot change what + does for a class, so the class gets an add method.")),
]
