#!/usr/bin/env python3
"""Generator for the .NET Developer learning path (roadmap + quiz). Run: python3 scripts/paths/dotnet-developer.py"""
import json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def sl(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40].strip('-')


def yt(name, handle, lang='English'):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=''):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


NM7 = [
    {"kind": "nm7", "title": "Nm7 Practice tests", "url": "/me/practice", "note": "Timed practice questions"},
    {"kind": "nm7", "title": "Nm7 Interview preparation", "url": "/me/feedback", "note": "Practise and get feedback on your answers"},
]


def step(n, title, time, core, adv, pro, avoid, edge, resources, milestone='', note=''):
    return {
        "n": n, "title": title, "time": time, "milestone": milestone, "note": note,
        "groups": [
            {"label": "Core", "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in core]},
            {"label": "Advanced", "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in adv]},
        ],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge},
        "resources": resources, "id": f"s{n}",
    }


def projects_step(time, milestone, note, demo_label, projects, pro, avoid, edge, resources):
    return {
        "n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo_label,
        "projects": projects,
        "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": resources, "id": "s9",
    }


def interview_step(time, framework, rounds, pro, avoid, edge):
    return {
        "n": 10, "title": "Interview preparation on Nm7", "time": time, "milestone": "", "note": "", "framework": framework,
        "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in rounds]}],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": NM7, "id": "s10",
    }


# Where the right answer sits, rotated per step so it is spread over all four slots.
SLOTS = [1, 3, 0, 2, 3, 1, 2, 0]


def Q(level, q, right, wrong, why, code='', **check):
    """right: the correct option; wrong: three wrong options. check: how the generator's checker verifies code
    (lang='js'|'php'|'sql'|'cpp' with optional setup, verify=python expression, or hand=True)."""
    return {"level": level, "q": q, "right": right, "wrong": wrong, "why": why, "code": code, "check": check}


def quiz_step(n, key, qs, tasks):
    out = []
    for i, x in enumerate(qs):
        slot = SLOTS[(i + 3 * n) % len(SLOTS)]
        opts = list(x["wrong"])
        opts.insert(slot, x["right"])
        out.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts,
                    "answer": slot, "why": x["why"], "_check": x["check"]})
    return {"key": key, "questions": out, "tasks": tasks}


def finish(road, quiz_steps):
    """Fills in the topic count, returns (road, quiz) with the checker-only fields removed from the quiz."""
    n = sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])
    road["line"] = road["line"].replace("{N}", str(n))
    ids = [t["id"] for s in road["steps"] for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    quiz = {"passPct": 70, "steps": {}}
    for i, st in enumerate(quiz_steps):
        quiz["steps"][f"s{i + 1}"] = {"key": st["key"], "questions": [{k: v for k, v in q.items() if k != "_check"} for q in st["questions"]], "tasks": st["tasks"]}
    return road, quiz, n


def write(road_id, road, quiz):
    for kind, data in (("roadmaps", road), ("quizzes", quiz)):
        path = os.path.join(ROOT, "frontend", "src", "content", kind, road_id + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

ID = "dotnet-developer"


def build():
    S = []
    S.append(step(1, "C# basics", "4 weeks",
        ["Installing the .NET SDK and Visual Studio or VS Code", "dotnet new and dotnet run", "Variables and data types", "Strings and interpolation",
         "If, switch and loops", "Methods and parameters", "Arrays and List<T>", "Nullable types"],
        ["Value vs reference types", "Switch expressions and pattern matching", "Records", "Debugging in Visual Studio", "Git and GitHub basics"],
        ["Write a small console program every day for the first three weeks.", "Use the debugger and breakpoints instead of guessing."],
        ["Learning old .NET Framework tutorials first; start with modern .NET.", "Ignoring compiler warnings about nulls."],
        ["Modelling an order with a record and the with keyword", "A switch expression that turns marks into grades"],
        [web("C# documentation (Microsoft Learn)", "https://learn.microsoft.com/en-us/dotnet/csharp/"),
         web("A tour of C#", "https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/"),
         yt("dotnet", "dotnet"), yt("IAmTimCorey", "IAmTimCorey"), yt("freeCodeCamp", "freecodecamp")],
        note="Learn modern .NET (8 and later, the long-term support versions). It runs on Windows, Linux and macOS."))
    S.append(step(2, "OOP, LINQ and async in C#", "4 weeks",
        ["Classes and objects", "Properties", "Constructors", "Inheritance and polymorphism", "Interfaces", "Exceptions and try/catch",
         "Dictionary<TKey, TValue>", "LINQ basics (Where, Select, OrderBy)"],
        ["Generics", "Delegates, lambdas and events", "async and await with Task", "Extension methods", "IEnumerable and deferred execution"],
        ["Write one small program per OOP idea and explain it out loud.", "Rewrite loops as LINQ, then check both give the same answer."],
        ["Deep inheritance chains when an interface would do.", "Catching Exception and hiding the error."],
        ["A bank account system with custom exceptions", "Calling three APIs in parallel with Task.WhenAll"],
        [web("Object-oriented programming in C#", "https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/tutorials/oop"),
         web("LINQ overview", "https://learn.microsoft.com/en-us/dotnet/csharp/linq/"),
         web("Asynchronous programming with async and await", "https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/"),
         yt("kudvenkat", "Csharp-video-tutorialsBlogspot"), yt("IAmTimCorey", "IAmTimCorey")],
        milestone=".NET intern"))
    S.append(step(3, "SQL Server and databases", "3 weeks",
        ["Installing SQL Server Express and SSMS", "Tables, keys and data types", "SELECT, WHERE and ORDER BY", "INSERT, UPDATE and DELETE",
         "Joins", "GROUP BY and aggregates", "Normalisation basics"],
        ["Indexes", "Stored procedures", "Transactions", "Views", "Query execution plans"],
        ["Write every query by hand before using a designer.", "Keep a file of useful queries you can reuse."],
        ["SELECT * in application code.", "Building SQL by joining strings with user input."],
        ["A report of monthly sales by city", "Finding a slow query with the execution plan"],
        [web("SQL Server documentation", "https://learn.microsoft.com/en-us/sql/sql-server/"),
         web("Transact-SQL reference", "https://learn.microsoft.com/en-us/sql/t-sql/language-reference"),
         yt("kudvenkat", "Csharp-video-tutorialsBlogspot"), yt("freeCodeCamp", "freecodecamp")]))
    S.append(step(4, "Entity Framework Core", "3 weeks",
        ["What an ORM does", "DbContext and DbSet", "Code-first models", "Migrations", "CRUD with EF Core",
         "Relationships (one-to-many, many-to-many)", "LINQ queries to SQL"],
        ["Eager loading with Include", "AsNoTracking for read-only queries", "The N+1 query problem", "Raw SQL and Dapper", "Seeding data"],
        ["Log the SQL EF Core sends and read it.", "Use async methods like ToListAsync in web apps."],
        ["Loading whole tables into memory and filtering in C#.", "Editing the database by hand when you use migrations."],
        ["Fixing an N+1 problem with a projection", "Running migrations safely in production"],
        [web("Entity Framework Core docs", "https://learn.microsoft.com/en-us/ef/core/"), web("EF Core getting started", "https://learn.microsoft.com/en-us/ef/core/get-started/overview/first-app"),
         yt("Milan Jovanovic", "MilanJovanovicTech"), yt("IAmTimCorey", "IAmTimCorey")]))
    S.append(step(5, "ASP.NET Core Web API", "4 weeks",
        ["HTTP and REST basics", "Creating a Web API project", "Controllers and routing", "Minimal APIs", "Model binding and validation",
         "Dependency injection", "Swagger and OpenAPI", "Status codes and ProblemDetails"],
        ["The middleware pipeline", "Configuration and appsettings.json", "Logging with ILogger and Serilog", "API versioning", "Caching and rate limiting"],
        ["Test every endpoint in Swagger or Postman as you build it.", "Return the right status code, not 200 for everything."],
        ["Fat controllers with all the business logic inside.", "Returning EF entities straight from the API."],
        ["Global error handling that returns ProblemDetails", "A rate limit on a login endpoint"],
        [web("ASP.NET Core documentation", "https://learn.microsoft.com/en-us/aspnet/core/"),
         web("Tutorial: create a web API", "https://learn.microsoft.com/en-us/aspnet/core/tutorials/first-web-api"),
         yt("Nick Chapsas", "nickchapsas"), yt("Raw Coding", "RawCoding"), yt("dotnet", "dotnet")],
        milestone="Junior .NET Developer"))
    S.append(step(6, "MVC, Razor Pages and Blazor", "3 weeks",
        ["The MVC pattern", "Razor views and layouts", "Razor Pages", "Tag helpers and forms", "Client-side validation", "Blazor components",
         "Blazor Server vs WebAssembly"],
        ["Partial views and view components", "Blazor state and events", "Calling your API from Blazor", "SignalR real-time updates", "Bootstrap for layouts"],
        ["Pick one UI style per project and learn it well.", "Keep views simple; do the work in services."],
        ["Business logic inside Razor views.", "Forgetting server-side validation because the browser checks it."],
        ["Live token numbers for a clinic queue with SignalR", "A Blazor table with search and paging"],
        [web("ASP.NET Core MVC overview", "https://learn.microsoft.com/en-us/aspnet/core/mvc/overview"),
         web("Razor Pages introduction", "https://learn.microsoft.com/en-us/aspnet/core/razor-pages/"),
         web("Blazor documentation", "https://learn.microsoft.com/en-us/aspnet/core/blazor/"), yt("IAmTimCorey", "IAmTimCorey"), yt("dotnet", "dotnet")]))
    S.append(step(7, "Security, testing and architecture", "4 weeks",
        ["ASP.NET Core Identity", "JWT authentication", "Authorization with roles and policies", "Unit tests with xUnit", "Mocking with Moq",
         "Integration tests with WebApplicationFactory", "Clean architecture layers"],
        ["OWASP top risks in .NET apps", "Secrets with user-secrets and Key Vault", "Background services", "SOLID principles", "Global error handling"],
        ["Write tests for the service layer first; they give the most value.", "Keep secrets out of Git from the first commit."],
        ["Rolling your own password hashing.", "Testing only by clicking around in the browser."],
        ["Refresh tokens for a mobile app", "A nightly job that sends reminder emails"],
        [web("ASP.NET Core security", "https://learn.microsoft.com/en-us/aspnet/core/security/"), web("Testing in .NET", "https://learn.microsoft.com/en-us/dotnet/core/testing/"),
         web("xUnit.net", "https://xunit.net"), web("OWASP Top 10", "https://owasp.org/www-project-top-ten/"), yt("Milan Jovanovic", "MilanJovanovicTech")],
        milestone=".NET Developer"))
    S.append(step(8, "Azure, Docker and DevOps", "3 weeks",
        ["Publishing with dotnet publish", "Docker images for .NET", "Azure App Service", "Azure SQL Database", "CI/CD with GitHub Actions or Azure DevOps",
         "Health checks", "Application Insights"],
        ["Azure Functions", "Queues with Azure Service Bus", "Microservices basics", ".NET performance and profiling", "Moving from .NET Framework to modern .NET"],
        ["Deploy something small early, then improve it.", "Use free tiers and set a budget alert on your Azure account."],
        ["Deploying by copying files by hand.", "Putting connection strings in the Docker image."],
        ["A zero-downtime deploy with deployment slots", "An order queue that keeps working when invoicing is down"],
        [web("Azure App Service docs", "https://learn.microsoft.com/en-us/azure/app-service/"), web(".NET and Docker", "https://learn.microsoft.com/en-us/dotnet/core/docker/introduction"),
         web("GitHub Actions docs", "https://docs.github.com/en/actions"), web("Microsoft Learn training (free)", "https://learn.microsoft.com/en-us/training/"),
         yt("Microsoft Azure", "MicrosoftAzure")]))
    projects = [
        {"id": "s9-leave-management-system", "title": "Leave management system",
         "brief": "ASP.NET Core MVC with Identity and SQL Server: employees apply for leave, managers approve, and HR sees a monthly report."},
        {"id": "s9-shop-orders-api", "title": "Shop orders API",
         "brief": "Web API with EF Core, JWT login, Swagger, prices in rupees with a GST field, pagination, validation and 20 xUnit tests."},
        {"id": "s9-clinic-booking-in-blazor", "title": "Clinic booking in Blazor",
         "brief": "Patients pick a doctor and slot; the reception screen updates live with SignalR; admin manages doctors and timings."},
        {"id": "s9-billing-app-on-azure", "title": "Billing app on Azure",
         "brief": "Invoice app in Docker, deployed to Azure App Service with Azure SQL, GitHub Actions CI/CD, health checks and Application Insights."},
    ]
    S.append(projects_step("6 weeks", ".NET Developer (fresher), ASP.NET Developer",
        "A project ticks only when you add its GitHub link and a live demo or Swagger link.", "Live demo or Swagger link", projects,
        ["Write a README with an architecture diagram, how to run it and sample logins.", "Seed demo data so anyone can try it in a minute."],
        ["Tutorial copies with only the name changed.", "Projects with secrets in appsettings.json on GitHub."],
        ["Show the same API used by both MVC and Blazor", "A short video walking through one feature end to end"],
        [web(".NET application architecture guides", "https://dotnet.microsoft.com/en-us/learn/dotnet/architecture-guides"),
         web("eShop reference app", "https://github.com/dotnet/eShop")]))
    S.append(interview_step("2 weeks", "Requirements -> API design -> Data model -> Security -> Testing -> Deployment",
        ["C# and OOP fundamentals", "LINQ and async", "SQL and EF Core", "ASP.NET Core Web API and MVC", "Live coding (small API or C# problem)",
         "Explaining your own projects"],
        ["Explain the request pipeline from browser to database for one of your projects.", "Be ready to write a LINQ query and its SQL on paper."],
        ["Saying you know .NET Core when you have only used Web Forms.", "Not knowing the difference between Scoped, Transient and Singleton."],
        ["Explaining how you would scale an API to 10x users", "Talking about a production bug you traced with logs"]))
    road = {
        "id": ID, "title": ".NET Developer",
        "line": "Build business apps and websites with C# and .NET: OOP, LINQ, SQL Server, Entity Framework Core, ASP.NET Core Web API, MVC and Blazor, security, testing and Azure. 10 steps, {N} topics, practice questions in every step.",
        "motto": "Many banks, insurers and IT services companies build on .NET. Build what they need.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": "7-8 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in Java, C++ or another language", "time": "4-5 months", "quick": ["s1", "s2"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds .NET Framework or other backend apps", "time": "2-3 months", "known": ["s1", "s2", "s3"]},
        ],
        "freshersTip": "Tip for freshers: also apply for .NET trainee, ASP.NET Developer, C# Developer and Software Engineer trainee roles. IT services companies hire many .NET freshers every year.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Write clean C# with OOP, LINQ and async", "Design SQL Server tables and queries", "Use Entity Framework Core well",
                   "Build secure REST APIs with ASP.NET Core", "Build web UI with MVC, Razor Pages or Blazor", "Test, containerise and deploy to Azure"],
        "steps": S,
    }

    Z = []
    Z.append(quiz_step(1, "csharp", [
        Q("easy", "Which command creates a new C# console app?", "dotnet new console", ["dotnet create app", "npm init console", "dotnet build console"], "Then dotnet run builds and runs it."),
        Q("easy", "Which C# type stores true or false?", "bool", ["bit", "int", "string"], "bool has only true and false."),
        Q("medium", "What does this C# code print?", "3", ["3.5", "4", "3.0"], "Dividing two ints gives an int; the fraction is dropped.",
          code="int a = 7, b = 2;\nConsole.WriteLine(a / b);", hand=True),
        Q("medium", "What does this C# code print?", "Hi Meera, you have 5 alerts", ["Hi {name}, you have {2 + 3} alerts", "Hi Meera, you have 2 + 3 alerts", "Hi name, you have 5 alerts"],
          "The $ prefix runs expressions inside braces.", code='string name = "Meera";\nConsole.WriteLine($"Hi {name}, you have {2 + 3} alerts");', hand=True),
        Q("easy", "What does int? mean in C#?", "An int that can also hold null", ["An int that is optional to declare", "A random int", "An int array"], "Nullable value types are written with ?."),
        Q("medium", "What does this C# code print?", "4", ["3", "60", "5"], "Add puts one more item in the list, so Count is 4.",
          code="var scores = new List<int> { 40, 75, 90 };\nscores.Add(60);\nConsole.WriteLine(scores.Count);", hand=True),
        Q("medium", "Which is true about value types and reference types?", "Assigning a struct copies its data; assigning a class object copies the reference",
          ["Both always copy all the data", "Classes are stored only on the stack", "Structs cannot have methods"], "Two variables can point to the same class object."),
        Q("hard", "What does this C# code print?", "B", ["A", "C", "82"], "The first arm that matches wins: 82 is not >= 90 but is >= 75.",
          code='int marks = 82;\nstring grade = marks switch\n{\n    >= 90 => "A",\n    >= 75 => "B",\n    _ => "C"\n};\nConsole.WriteLine(grade);', hand=True),
        Q("hard", "What does a C# record give you over a normal class?", "Value-based equality and easy copies with the with keyword",
          ["Faster loops", "Automatic database tables", "Thread safety for free"], "Two records with the same values are equal."),
        Q("easy", "Which tool lets you pause code at a line and inspect variables?", "A breakpoint in the debugger", ["Console.Clear()", "NuGet", "git log"], "Press F9 in Visual Studio to set one."),
    ], ["Write 20 small C# console programs: GST-inclusive price, simple interest, grade from marks, reversing a string and similar.",
        "Build a console menu for a mobile recharge shop: list plans, pick one and print a receipt in rupees."]))
    Z.append(quiz_step(2, "oop", [
        Q("easy", "What does an interface define in C#?", "A contract of members that classes promise to implement", ["A database table", "A screen layout", "A private variable"], "Code against interfaces to swap implementations."),
        Q("medium", "What does this C# code print?", "24,16,40", ["5,12,8,20", "12,8,20", "24,40"], "Where keeps 12, 8 and 20; Select doubles each, in order.",
          code='var nums = new[] { 5, 12, 8, 20 };\nvar r = nums.Where(n => n > 7).Select(n => n * 2);\nConsole.WriteLine(string.Join(",", r));', hand=True),
        Q("easy", "Which collection stores items by key, like PIN code to city?", "Dictionary<TKey, TValue>", ["List<T>", "Queue<T>", "Stack<T>"], "Lookups by key are fast."),
        Q("medium", "What does await do inside an async method?", "Frees the thread while the Task runs, then continues when it finishes",
          ["Blocks the thread until the Task is done", "Starts a new process", "Cancels the Task"], "That is why async web apps handle more requests."),
        Q("medium", "When does a finally block run?", "Whether or not an exception was thrown", ["Only when there is an exception", "Only when there is no exception", "Only in Debug builds"], "Use it, or using, to release resources."),
        Q("easy", "public string Name { get; set; } is…", "an auto-implemented property", ["a method", "a constructor", "an event"], "The compiler adds a hidden backing field."),
        Q("medium", "What does polymorphism let you do?", "Call the same method on different types and get each type's own behaviour",
          ["Run code on many machines", "Use many languages in one file", "Store many values in one variable"], "Virtual and override methods are one way."),
        Q("hard", "What does deferred execution in LINQ mean?", "The query runs only when you enumerate it, for example with foreach or ToList()",
          ["The query runs on a background thread", "The query runs at compile time", "The query is cached forever"], "Changing the source before enumerating changes the result."),
        Q("hard", "Why avoid .Result or .Wait() on a Task in ASP.NET Core code?", "It blocks a thread and can starve the thread pool or deadlock; use await",
          ["It is slower to type", "It does not compile", "It deletes the Task"], "Async all the way down."),
        Q("easy", "How does a class inherit from another class in C#?", "With a colon, as in class Manager : Employee", ["With extends", "With inherits", "With implements"], "C# allows one base class and many interfaces."),
    ], ["Model a bank account system with classes, an interface for interest and custom exceptions for low balance.",
        "Load 50 sample orders into a List and answer 5 questions with LINQ: top city by sales, average order value and similar."]))
    Z.append(quiz_step(3, "sqlserver", [
        Q("easy", "Which SQL keyword filters rows?", "WHERE", ["ORDER BY", "JOIN", "AS"], "WHERE runs before GROUP BY; HAVING filters groups."),
        Q("medium", "orders(id, city, amount) has (1, 'Pune', 500), (2, 'Delhi', 300), (3, 'Pune', 200). What does this return?", "Delhi 300, Pune 700",
          ["Pune 700", "Delhi 300, Pune 500, Pune 200", "Pune 500, Delhi 300"], "GROUP BY makes one row per city and SUM adds the amounts.",
          code="SELECT city, SUM(amount) FROM orders GROUP BY city ORDER BY city;", lang="sql",
          setup="CREATE TABLE orders(id, city, amount); INSERT INTO orders VALUES (1,'Pune',500),(2,'Delhi',300),(3,'Pune',200);"),
        Q("easy", "What does a primary key do?", "Uniquely identifies each row and cannot be null", ["Encrypts the table", "Sorts the table forever", "Links two databases"], "Use an int identity or a GUID."),
        Q("medium", "students(name, marks) has ('Anu', 78), ('Bala', 91), ('Chitra', 65). What does this return?", "2", ["3", "1", "169"],
          "Anu and Bala have 70 or more.", code="SELECT COUNT(*) FROM students WHERE marks >= 70;", lang="sql",
          setup="CREATE TABLE students(name, marks); INSERT INTO students VALUES ('Anu',78),('Bala',91),('Chitra',65);"),
        Q("medium", "What does an INNER JOIN return?", "Only rows that have a match in both tables", ["All rows from both tables", "Only rows from the left table", "Rows with no match"], "LEFT JOIN keeps unmatched left rows too."),
        Q("easy", "Which free Microsoft tool do you use to write queries and manage SQL Server?", "SQL Server Management Studio (SSMS)", ["Excel", "Paint", "Postman"], "Azure Data Studio is another option."),
        Q("medium", "customers(id, name) has (1, 'Asha'), (2, 'Vikram'); orders(id, customer_id) has (10, 1), (11, 1). What does this return?", "Asha 2, Vikram 0",
          ["Asha 2", "Asha 1, Vikram 1", "Vikram 0"], "LEFT JOIN keeps Vikram; COUNT(o.id) ignores the NULL.",
          code="SELECT c.name, COUNT(o.id) FROM customers c\nLEFT JOIN orders o ON o.customer_id = c.id\nGROUP BY c.name ORDER BY c.name;", lang="sql",
          setup="CREATE TABLE customers(id, name); CREATE TABLE orders(id, customer_id); INSERT INTO customers VALUES (1,'Asha'),(2,'Vikram'); INSERT INTO orders VALUES (10,1),(11,1);"),
        Q("hard", "Why use a transaction when moving 500 rupees between two accounts?", "Both updates succeed together or are rolled back together",
          ["It makes the query run faster", "It hides the data from admins", "It is needed for every SELECT"], "No money should vanish if the second update fails."),
        Q("hard", "What does an index on orders(customer_id) mainly do?", "Speeds up lookups and joins on customer_id, at some cost to inserts and updates",
          ["Stops duplicate orders", "Encrypts customer_id", "Backs up the table"], "Indexes trade write speed and space for read speed."),
        Q("easy", "Which statement changes data in existing rows?", "UPDATE", ["INSERT", "SELECT", "CREATE"], "Always check the WHERE clause first."),
    ], ["Design tables for a college library (books, members, loans) in SQL Server with keys, then write 10 queries including joins and GROUP BY.",
        "Write a stored procedure that issues a book inside a transaction and rolls back if the book is already issued."]))
    Z.append(quiz_step(4, "efcore", [
        Q("easy", "What does an ORM like EF Core do?", "Maps C# classes to tables so you can query with C# instead of raw SQL", ["Draws web pages", "Hosts your API", "Writes unit tests"], "EF Core turns LINQ into SQL."),
        Q("easy", "Which EF Core class represents a session with the database?", "DbContext", ["HttpContext", "ControllerBase", "ILogger"], "It tracks changes and saves them."),
        Q("medium", "Which command creates a new EF Core migration?", "dotnet ef migrations add AddOrders", ["dotnet ef database drop", "dotnet new migration", "dotnet run migrate"], "dotnet ef database update applies it."),
        Q("medium", "In your DbContext, DbSet<Product> Products usually maps to…", "a Products table", ["a Products API", "a Razor page", "a JSON file"], "Each DbSet is a table you can query."),
        Q("medium", "What does .Include(o => o.Customer) do in a query?", "Loads the related Customer in the same query (eager loading)", ["Adds a new customer", "Deletes the customer", "Joins two databases"], "Without it, Customer may be null."),
        Q("easy", "After changing tracked entities, what saves them to the database?", "SaveChanges() or SaveChangesAsync()", ["Commit()", "Flush()", "Refresh()"], "EF sends the inserts and updates then."),
        Q("medium", "When is AsNoTracking() a good choice?", "For read-only queries, because EF skips change tracking and uses less memory", ["For every update", "For deleting rows", "Never"], "Good for list pages and reports."),
        Q("hard", "What is the N+1 query problem?", "One query loads a list, then one more query runs for each item to load related data",
          ["A query that returns one extra row", "A bug in primary keys", "Running N+1 migrations"], "Fix it with Include or a projection."),
        Q("hard", "Why prefer LINQ or FromSqlInterpolated over SQL built by joining strings?", "They send values as parameters, which stops SQL injection",
          ["They are shorter to type", "They work without a database", "They skip validation"], "Never join user input into SQL."),
        Q("easy", "What does code-first mean in EF Core?", "You write C# classes first and EF Core creates the schema through migrations",
          ["You write SQL first", "You draw tables in a designer only", "You write tests first"], "Database-first starts from an existing database."),
    ], ["Build a code-first EF Core model for a hospital OPD: patients, doctors and appointments, with migrations and seed data.",
        "Log the SQL EF Core sends for a list page, find an N+1 problem and fix it with Include or a projection."]))
    Z.append(quiz_step(5, "webapi", [
        Q("easy", "Which HTTP method usually creates a new resource?", "POST", ["GET", "DELETE", "HEAD"], "PUT or PATCH update; DELETE removes."),
        Q("easy", "What does Swagger (OpenAPI) give an ASP.NET Core API?", "A web page that documents your endpoints and lets you try them", ["A database", "A login system", "A mobile app"], "Great for testing and for frontend teams."),
        Q("medium", "With [ApiController], a request missing a [Required] field gets…", "400 Bad Request automatically, with validation details", ["200 OK", "500 Internal Server Error", "302 Redirect"], "Model validation runs before your action."),
        Q("medium", "Which status code fits 'order not found'?", "404 Not Found", ["200 OK", "201 Created", "500 Internal Server Error"], "Return NotFound() from the action."),
        Q("medium", "What does builder.Services.AddScoped<IOrderService, OrderService>() mean?", "One OrderService is created per HTTP request and injected where needed",
          ["One OrderService for the whole app", "A new OrderService for every method call", "OrderService runs in the background"], "Scoped fits services that use DbContext."),
        Q("easy", "Where are settings like connection strings usually kept?", "appsettings.json and environment-specific files or variables", ["Hard-coded in controllers", "In wwwroot", "In the .csproj file"], "Secrets go in user-secrets or Key Vault."),
        Q("medium", "What are Minimal APIs?", "A short way to map endpoints like app.MapGet(\"/items\", ...) without controllers", ["APIs with only one endpoint", "APIs without JSON", "Old ASP.NET Web Forms"], "Good for small services."),
        Q("hard", "Middleware order matters. Which order is correct?", "UseAuthentication before UseAuthorization",
          ["UseAuthorization before UseAuthentication", "Authentication after the endpoints run", "Order never matters"], "You must know who the user is before checking what they may do."),
        Q("hard", "Why is registering a service that holds a DbContext as Singleton a bug?", "DbContext is not thread-safe and should live for one request (Scoped)",
          ["Singletons cannot be injected", "It makes the app use more threads", "Singletons are deleted after each request"], "A singleton would share one DbContext across all users."),
        Q("easy", "Which interface do you inject to write logs in ASP.NET Core?", "ILogger<T>", ["IEnumerable<T>", "IActionResult", "IDisposable"], "Use structured messages with placeholders."),
    ], ["Build a Web API for bus ticket booking: routes, buses and bookings, with validation, Swagger and correct status codes.",
        "Add global error handling that returns ProblemDetails, structured logging with Serilog and a rate limit on the booking endpoint."]))
    Z.append(quiz_step(6, "webui", [
        Q("easy", "In MVC, what does the controller do?", "Handles the request, works with the model and picks a view", ["Stores the data on disk", "Draws CSS", "Runs SQL Server"], "Models hold data; views show it."),
        Q("easy", "Razor files mix HTML with which language?", "C#", ["Python", "Java", "PHP"], "Razor uses @ to switch to C#."),
        Q("medium", "What is _Layout.cshtml used for?", "The shared page frame (header, menu, footer) around every view", ["The database schema", "Unit tests", "App settings"], "Views render inside @RenderBody()."),
        Q("medium", "What does a tag helper like asp-for on an input do?", "Binds the field to a model property and writes the right name and id", ["Adds CSS animations", "Encrypts the field", "Sends an email"], "It also adds validation attributes."),
        Q("medium", "What does Blazor let you do?", "Build interactive web UI with C# components instead of JavaScript for most logic", ["Build Android apps only", "Write SQL in HTML", "Host databases"], "Components are .razor files."),
        Q("easy", "How are Razor Pages organised?", "Each page has its own .cshtml file and PageModel class", ["One controller for the whole site", "Only JavaScript files", "One huge HTML file"], "Good for page-focused sites."),
        Q("medium", "How is Blazor WebAssembly different from Blazor Server?", "WebAssembly runs .NET in the browser; Server runs on the server and sends UI updates over SignalR",
          ["They are the same thing", "Server runs in the browser", "WebAssembly needs Internet Explorer"], "Each has trade-offs in load time and server cost."),
        Q("hard", "Why add [ValidateAntiForgeryToken] to a form POST action?", "To block cross-site request forgery (CSRF)", ["To speed up the form", "To validate email format", "To log the user out"], "The form carries a token the attacker cannot guess."),
        Q("hard", "When is SignalR the right tool?", "When the server must push live updates to browsers, like token numbers in a clinic queue",
          ["For storing files", "For sending SMS", "For database backups"], "It picks WebSockets when it can."),
        Q("easy", "Where do static files like CSS and images go in ASP.NET Core?", "wwwroot", ["Controllers", "bin", "obj"], "app.UseStaticFiles() serves them."),
    ], ["Build an MVC student marks portal: add students, enter marks and show a report card page, with a shared layout and validation.",
        "Rebuild one page as a Blazor component with live search over the student list."]))
    Z.append(quiz_step(7, "secure", [
        Q("easy", "What is the difference between authentication and authorization?", "Authentication checks who you are; authorization checks what you may do",
          ["They mean the same thing", "Authorization happens first", "Authentication is only for admins"], "Login first, then permissions."),
        Q("easy", "[Authorize(Roles = \"Admin\")] on an action means…", "only signed-in users in the Admin role can call it", ["anyone can call it", "it runs only on Mondays", "it is hidden from Swagger"], "Policies give finer control."),
        Q("medium", "What is a JWT?", "A signed token with claims that the API can verify without a session store", ["A database table", "A type of cookie banner", "A C# compiler"], "Keep it short-lived and use HTTPS."),
        Q("medium", "In xUnit, a simple test method is marked with…", "[Fact]", ["[Test]", "[TestMethod]", "@Test"], "[Theory] runs one test with many inputs."),
        Q("medium", "Why mock a repository with Moq in a service unit test?", "To test the service logic alone, quickly, without a real database",
          ["To make the database faster", "To skip writing assertions", "To deploy the app"], "Integration tests cover the real database."),
        Q("easy", "Where should an API secret live during local development?", "In dotnet user-secrets (and Key Vault in Azure)", ["In appsettings.json pushed to GitHub", "In a code comment", "In the README"], "Leaked keys get abused within minutes."),
        Q("medium", "What is WebApplicationFactory used for?", "Integration tests that run your API in memory and call it with HttpClient", ["Creating new projects", "Building Docker images", "Writing Razor views"], "It tests routing, filters and DI together."),
        Q("hard", "In clean architecture, which way do dependencies point?", "Inward: UI and infrastructure depend on the core domain, not the other way",
          ["Outward: the domain depends on the database", "Both ways equally", "Only to the UI"], "The core stays free of frameworks."),
        Q("hard", "An app must send reminder SMS every morning. What fits best inside an ASP.NET Core app?", "A hosted background service (BackgroundService)",
          ["A loop inside a controller action", "A Razor view", "A static constructor"], "It starts with the app and runs on its own."),
        Q("easy", "What does the S in SOLID stand for?", "Single responsibility", ["Simple syntax", "Secure storage", "Static methods"], "A class should have one reason to change."),
    ], ["Add JWT login with ASP.NET Core Identity to your bus booking API, with User and Admin roles.",
        "Write 15 xUnit tests with Moq for the booking service and 3 integration tests with WebApplicationFactory."]))
    Z.append(quiz_step(8, "azure", [
        Q("easy", "Which command builds a release-ready output of your app?", "dotnet publish -c Release", ["dotnet new release", "dotnet test", "dotnet clean"], "The output folder is what you deploy."),
        Q("easy", "What is Azure App Service?", "A managed platform to host web apps and APIs without managing servers", ["A code editor", "A database only", "A mobile phone OS"], "It has a free tier for learning."),
        Q("medium", "Why put a .NET API in a Docker image?", "It runs the same way on your laptop, in CI and in the cloud", ["It makes C# compile faster", "Docker writes your tests", "Azure needs it for all apps"], "One image, many environments."),
        Q("medium", "Why add a health check endpoint like /health?", "Load balancers and monitors can see whether the app is up", ["To show the home page", "To log users in", "To speed up queries"], "AddHealthChecks() and MapHealthChecks() set it up."),
        Q("medium", "What does Application Insights show?", "Requests, failures, slow calls and exceptions from your live app", ["Only your source code", "Your Azure bill", "Your Git history"], "Use it to find production problems quickly."),
        Q("easy", "A CI pipeline usually runs on every push to…", "restore, build and test the code", ["delete old branches", "email every user", "reset the database"], "CD then deploys if all steps pass."),
        Q("medium", "What are Azure Functions good for?", "Small event-driven jobs, like resizing an uploaded image, billed per run", ["Hosting a full database", "Writing Razor views", "Replacing Git"], "They scale to zero when idle."),
        Q("hard", "Why put a queue (Azure Service Bus) between the order API and the invoice service?", "Orders are still accepted if invoicing is slow or down; work is processed later",
          ["Queues make SQL faster", "It removes the need for logging", "It encrypts every order"], "Queues decouple services and absorb spikes."),
        Q("hard", "A company runs .NET Framework 4.8 on Windows servers. What is a key reason to move to modern .NET?", "Cross-platform hosting (Linux, containers), better performance and new features",
          [".NET Framework apps stop running next year", "Modern .NET has no C#", "Windows servers cannot run modern .NET"], "Plan the move service by service."),
        Q("easy", "What is Azure SQL Database?", "A managed SQL Server database in the cloud", ["A spreadsheet", "A JavaScript library", "A CI tool"], "Backups and patching are handled for you."),
    ], ["Containerise your API with a Dockerfile and deploy it to Azure App Service (free tier) with a cloud database.",
        "Add a GitHub Actions workflow that builds, tests and deploys on every push to main, and connect Application Insights."]))
    Z.append(quiz_step(9, "proj", [
        Q("easy", "What makes a .NET project stand out?", "A live demo or Swagger link, clean layers, tests and a clear README", ["Only screenshots", "A long list of NuGet packages", "A tutorial copy"], "Interviewers want to try it."),
        Q("medium", "Which description of a .NET project is strongest?", "Built a leave management system in ASP.NET Core MVC with Identity, EF Core and SQL Server; 40 xUnit tests; deployed on Azure",
          ["Made a .NET website", "Know C# and SQL", "Used Visual Studio"], "Specific, measured and checkable."),
        Q("easy", "A .NET project README should include…", "What it does, how to run it, sample logins, architecture and the live link",
          ["The production connection string", "Only the title", "Your passwords"], "Keep secrets out of the repository."),
        Q("medium", "An interviewer asks why you used EF Core instead of Dapper. A good answer…", "explains your needs and one trade-off, like speed of development vs control of SQL",
          ["says EF Core is always better", "says the tutorial used it", "avoids the question"], "Show you understood the choice."),
        Q("medium", "Before sharing your API link, what should you check?", "Swagger works, demo data is seeded and errors return clear messages, not stack traces",
          ["It works only on your laptop", "Debug mode is on in production", "Every endpoint returns 200"], "First impressions matter."),
    ], []))
    return road, Z


if __name__ == "__main__":
    road, Z = build()
    road, quiz, n = finish(road, Z)
    write(ID, road, quiz)
    print(ID, "topics", n)
