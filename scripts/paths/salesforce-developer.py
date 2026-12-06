# Generator for the Salesforce Developer learning path: writes
# frontend/src/content/roadmaps/salesforce-developer.json and frontend/src/content/quizzes/salesforce-developer.json.
# Run: python3 scripts/paths/salesforce-developer.py
import json
import os
import re

RID = "salesforce-developer"
HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "..", "..", "frontend", "src", "content")


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, core, adv):
    return [{"label": lab, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in ts]} for lab, ts in (("Core", core), ("Advanced", adv))]


def step(n, title, time, core, adv, pro, avoid, edge, res, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, core, adv),
            "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": res,
            "id": f"s{n}", "milestone": milestone, "note": note}


def Q(level, q, opts, why, code="", lang=""):
    """opts[0] is the right answer; the builder moves it to a spread-out slot."""
    return {"level": level, "q": q, "opts": opts, "why": why, "code": code, "lang": lang}


PAT = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2]


def build_quiz(qs_by_step):
    steps = {}
    for sid, (key, qs, tasks) in qs_by_step.items():
        n = int(sid[1:])
        out = []
        for i, q in enumerate(qs):
            pos = PAT[(i + n) % len(PAT)]
            right, rest = q["opts"][0], q["opts"][1:]
            options = rest[:pos] + [right] + rest[pos:]
            out.append({"id": f"{key}-{i + 1}", "level": q["level"], "q": q["q"], "code": q["code"],
                        "options": options, "answer": pos, "why": q["why"]})
        steps[sid] = {"key": key, "questions": out, "tasks": tasks}
    return {"passPct": 70, "steps": steps}


TRAIL = web("Trailhead (free Salesforce learning)", "https://trailhead.salesforce.com/")
DOCS = web("Salesforce Developers documentation", "https://developer.salesforce.com/docs")
HELP = web("Salesforce Help", "https://help.salesforce.com/")
APEX = web("Apex Developer Guide", "https://developer.salesforce.com/docs/atlas.en-us.apexcode.meta/apexcode/")
SOQL = web("SOQL and SOSL Reference", "https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/")
LWC = web("Lightning Web Components Developer Guide", "https://developer.salesforce.com/docs/platform/lwc/guide")
CLI = web("Salesforce CLI", "https://developer.salesforce.com/tools/salesforcecli")
YT_SF = yt("Salesforce", "salesforce")
YT_SUP = yt("Salesforce Support", "SalesforceSupport")
YT_AH = yt("Apex Hours", "ApexHours")
YT_FCC = yt("freeCodeCamp", "freecodecamp")

S = [
    step(1, "Salesforce platform and CRM basics", "3 weeks",
         ["What CRM is", "Salesforce clouds (Sales, Service, Experience)", "Orgs and the free Developer Edition",
          "Standard objects (Account, Contact, Lead, Opportunity, Case)", "Lead to opportunity process",
          "Setup menu and Object Manager", "Apps, tabs and Lightning App Builder", "Reports and dashboards"],
         ["Multi-tenant architecture", "Three releases a year", "AppExchange", "Agentforce and Einstein AI overview"],
         ["Sign up for a free Developer Edition org on day one and click through every Setup page you read about.",
          "Learn how a sales team actually works: lead, call, quote, deal. The objects make sense after that."],
         ["Jumping into Apex before you know what admins can do with clicks.",
          "Practising only in Trailhead Playgrounds and never building something of your own."],
         ["Dynamic dashboards that show each manager their own team", "Reading release notes for new features"],
         [TRAIL, HELP, YT_SF, YT_SUP],
         note="Salesforce developers start as admins. Know what clicks can do before you write code."),
    step(2, "Admin: data model and security", "4 weeks",
         ["Custom objects and fields", "Field types and formula fields", "Lookup vs master-detail relationships",
          "Roll-up summary fields", "Validation rules", "Record types and page layouts", "Profiles and permission sets",
          "Organization-wide defaults (OWD)", "Role hierarchy", "Sharing rules"],
         ["Permission set groups", "Junction objects (many-to-many)", "Data Import Wizard and Data Loader",
          "Duplicate and matching rules"],
         ["Draw the data model on paper before you create a single field.",
          "Test security by logging in as a user with Login As, not by guessing."],
         ["Giving everyone the System Administrator profile to make an error go away.",
          "Using a lookup when the child must not exist without the parent (that is master-detail)."],
         ["Restriction rules for record access", "Field history tracking for audits"],
         [TRAIL, HELP, YT_SUP, YT_SF],
         milestone="Salesforce Admin trainee, Junior Salesforce Administrator"),
    step(3, "Automation with Flow", "3 weeks",
         ["When to use Flow vs Apex", "Record-triggered flows", "Screen flows", "Scheduled flows",
          "Before-save vs after-save flows", "Decision and loop elements", "Get, create and update records",
          "Approval processes"],
         ["Subflows and autolaunched flows", "Fault paths and error handling", "Order of execution",
          "Avoiding DML and queries inside loops in Flow"],
         ["Use before-save flows for same-record field updates: they are much faster.",
          "Add a fault path to every flow that touches data."],
         ["Building new automation in Workflow Rules or Process Builder.",
          "Several record-triggered flows on one object with no clear order."],
         ["Flow trigger explorer to see all flows on an object", "Calling Apex from Flow with invocable methods"],
         [TRAIL, HELP, YT_SUP],
         note="Workflow Rules and Process Builder are retired. Build new automation in Flow."),
    step(4, "Apex programming", "5 weeks",
         ["Apex syntax and data types", "Collections (List, Set, Map)", "Classes and methods", "SOQL basics",
          "Relationship queries", "SOSL", "DML statements and Database methods", "Exception handling",
          "Governor limits", "Sharing keywords (with and without sharing)"],
         ["Interfaces and virtual classes", "Dynamic SOQL and Schema methods", "SOQL injection prevention",
          "User mode and field-level security in Apex"],
         ["Think in sets of records, not one record: every method should handle 200 at once.",
          "Read the debug log: it shows every query, DML and CPU time used."],
         ["SOQL queries or DML inside a for loop.", "Hard-coding record Ids in code."],
         ["WITH USER_MODE in SOQL", "Custom metadata types instead of hard-coded settings"],
         [APEX, SOQL, TRAIL, YT_AH],
         milestone="Junior Salesforce Developer",
         note="Apex looks like Java. If you know Java or C#, this step goes fast."),
    step(5, "Triggers, async Apex and testing", "4 weeks",
         ["Apex triggers", "Trigger context variables", "Before vs after triggers", "Bulkified triggers",
          "One trigger per object with a handler class", "Recursion control", "Test classes and @isTest",
          "Test data and Test.startTest()", "75% code coverage rule", "Future methods"],
         ["Queueable Apex", "Batch Apex", "Scheduled Apex", "Mocking callouts in tests"],
         ["Test with 200 records, not 1, so you catch bulk problems early.",
          "Assert real results in tests; coverage without asserts proves nothing."],
         ["Logic written directly inside the trigger body.", "Tests that depend on existing org data."],
         ["Trigger frameworks used in big orgs", "Apex Replay Debugger in VS Code"],
         [APEX, TRAIL, YT_AH]),
    step(6, "Lightning Web Components", "5 weeks",
         ["HTML, CSS and modern JavaScript refresher", "LWC file structure", "Decorators (@api, @track, @wire)",
          "Data binding and events", "Lightning base components", "Lightning Data Service (lightning-record-form)",
          "Calling Apex from LWC", "Parent-child communication", "Placing components with Lightning App Builder"],
         ["Lightning Message Service", "Navigation service", "Jest tests for LWC", "Lightning Design System (SLDS)"],
         ["Learn modern JavaScript first: arrow functions, promises, spread and modules.",
          "Use base components and Lightning Data Service before writing Apex."],
         ["Changing an @api property inside the child component.", "Calling Apex for data that Lightning Data Service already gives you."],
         ["Reading old Aura components in existing orgs", "LWC on Experience Cloud sites"],
         [LWC, TRAIL, web("JavaScript.info (modern JavaScript)", "https://javascript.info/"), YT_AH, YT_FCC]),
    step(7, "Integration and APIs", "3 weeks",
         ["REST and SOAP API basics", "Connected apps and OAuth", "Named credentials", "Apex REST callouts",
          "Exposing Apex REST services", "JSON parsing in Apex", "Bulk API for large data",
          "Testing Salesforce APIs with Postman"],
         ["Change Data Capture", "Platform events", "Integration patterns (request-reply, fire-and-forget)",
          "MuleSoft overview"],
         ["Keep endpoints and secrets in named credentials, never in code.",
          "Draw the data flow between systems before you write a callout."],
         ["Making callouts directly from a trigger.", "Using the normal REST API to load millions of records."],
         ["External services from an OpenAPI spec", "Retry and error logging for failed callouts"],
         [DOCS, APEX, TRAIL, web("Postman Academy", "https://academy.postman.com/")]),
    step(8, "DevOps, deployment and certification", "3 weeks",
         ["Sandbox types", "Change sets", "Salesforce CLI (sf)", "Salesforce DX project structure", "Scratch orgs",
          "VS Code with Salesforce Extensions", "Git for metadata", "Deployment and validation",
          "Platform Developer I certification"],
         ["DevOps Center", "Unlocked packages", "CI/CD with GitHub Actions", "Static code analysis (Salesforce Code Analyzer)"],
         ["Keep all metadata in Git from your first project.",
          "Validate a deployment first, then quick-deploy in a quiet window."],
         ["Making changes directly in production.", "Deploying without running tests in a sandbox first."],
         ["Administrator certification as a first credential", "Agentforce features for developers"],
         [CLI, TRAIL, DOCS, web("GitHub Actions documentation", "https://docs.github.com/en/actions")],
         milestone="Salesforce Developer"),
]

projects = [
    {"id": "s9-recruitment-app", "title": "Recruitment app",
     "brief": "Custom objects for Job, Candidate and Application, validation rules, a record-triggered flow, permission sets and a hiring dashboard."},
    {"id": "s9-service-desk-with-case-automation", "title": "Service desk with case automation",
     "brief": "Case assignment and escalation with Flow, a bulk-safe Apex trigger with a handler class, and test classes above 85% coverage."},
    {"id": "s9-lwc-product-search", "title": "LWC product search",
     "brief": "A Lightning Web Component with filters, Apex with @wire, a child card component with events, and Jest tests."},
    {"id": "s9-api-integration", "title": "API integration",
     "brief": "Call a public exchange-rate or pincode API from Apex with a named credential, a scheduled Queueable job and mocked callout tests."},
]
S.append({"n": 9, "title": "Projects", "time": "5-6 weeks", "milestone": "Salesforce Developer (fresher), Salesforce Admin",
          "note": "A project ticks only when you add its GitHub link and a demo video link.",
          "demoLabel": "Demo video link", "projects": projects,
          "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
          "tips": {"pro": ["Keep each project in a Salesforce DX repo with a README: requirement, data model, automation and tests.",
                           "Record a 3-minute demo video walking through the app as a user would."],
                   "avoid": ["Trailhead badges presented as projects.", "Real customer data in a demo org."],
                   "edge": ["An Experience Cloud page for external users", "A superbadge on the same topic as your project"]},
          "resources": [TRAIL, web("GitHub", "https://github.com/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Requirement -> Clicks or code -> Data model -> Security -> Limits -> Testing",
          "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in [
              "Admin and data model", "Flow and automation", "Apex, SOQL and triggers", "Lightning Web Components",
              "Scenario round (limits and bulk data)", "Explaining your own projects"]]}],
          "tips": {"pro": ["For every scenario, say first whether you would use clicks (Flow) or code (Apex), and why.",
                           "Know the main governor limits by heart and how you stay under them."],
                   "avoid": ["Claiming certifications or superbadges you don't have.", "Writing a trigger answer with SOQL inside a loop."],
                   "edge": ["Explaining how you would handle 1 lakh records", "Talking about a deployment that failed and how you fixed it"]},
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

QUIZ = {
    "s1": ("sf-crm", [
        Q("easy", "In Salesforce, a Lead is…", ["a possible customer who is not yet qualified", "a closed deal", "a support complaint", "a product in the price book"], "Qualified leads are converted into accounts, contacts and opportunities."),
        Q("easy", "Which standard object tracks a possible deal with an amount, stage and close date?", ["Opportunity", "Case", "Contact", "Campaign"], "Opportunities drive the sales pipeline."),
        Q("easy", "A customer calls to complain that a delivered product is broken. This is usually logged as a…", ["Case", "Lead", "Opportunity", "Quote"], "Cases are the core object of Service Cloud."),
        Q("easy", "Where can you practise Salesforce for free?", ["A Developer Edition org or a Trailhead Playground", "Only in your employer's production org", "Only after buying a licence", "In a Full sandbox you create yourself"], "Developer Edition orgs are free and never expire if you log in."),
        Q("medium", "When you convert a Lead, Salesforce can create…", ["an Account, a Contact and optionally an Opportunity", "only a Case", "a new user", "a report"], "Conversion turns one lead record into the sales objects."),
        Q("medium", "How many major Salesforce releases come out each year?", ["Three (Spring, Summer, Winter)", "One", "Two", "Twelve"], "Each release brings new features to every org."),
        Q("medium", "When you create a report, the report type decides…", ["which objects and fields the report can use", "the chart colours", "who owns the report", "how often the org is backed up"], "Pick or build the right report type first."),
        Q("medium", "Salesforce is multi-tenant. This means…", ["many customers share the same infrastructure while their data stays separate", "each customer gets a separate data centre", "only one company can use it", "you must install it on your own server"], "It is also why governor limits exist."),
        Q("hard", "A sales head in Mumbai wants one dashboard where each regional manager sees only their own team's numbers. What fits best?", ["A dynamic dashboard that runs as the logged-in user", "One copy of the dashboard per manager", "Export to Excel every day", "Make all data public"], "Dynamic dashboards respect each viewer's access."),
        Q("hard", "Before installing a managed package from AppExchange in production, you should first…", ["install and test it in a sandbox", "delete old data", "give all users admin access", "turn off validation rules"], "Packages can add objects, automation and permissions."),
    ], ["Sign up for a free Developer Edition org. Create a Lead, convert it, and look at the Account, Contact and Opportunity it created.",
        "Build a report of Opportunities by stage and a dashboard with two charts on it."]),
    "s2": ("sf-admin", [
        Q("easy", "In which relationship are child records deleted when the parent record is deleted?", ["Master-detail", "Lookup", "Hierarchical", "External lookup"], "In master-detail the child cannot exist without its parent."),
        Q("medium", "Roll-up summary fields can be created on the parent side of which relationship?", ["Master-detail", "Lookup", "Self lookup", "Any relationship"], "Lookups need Flow or Apex for roll-ups."),
        Q("easy", "A validation rule stops a record from saving when its formula returns…", ["TRUE", "FALSE", "blank", "zero"], "Write the formula to describe the bad data."),
        Q("medium", "The OWD for Account is Private. By default, who can see an account record?", ["Its owner, users above the owner in the role hierarchy, and admins", "Every user", "Only the admin", "Nobody"], "Sharing rules can open access further."),
        Q("medium", "Profile vs permission set: which is true?", ["A user has exactly one profile; permission sets add extra access on top", "A user can have many profiles", "Permission sets remove access", "Profiles are only for admins"], "Keep profiles minimal and grant access with permission sets."),
        Q("easy", "Record types let you…", ["show different picklist values and page layouts for different business processes", "store files", "send emails", "create users"], "Example: Retail and Corporate customers on Account."),
        Q("medium", "A junction object is…", ["a custom object with two master-detail relationships, used for many-to-many", "a report folder", "a type of flow", "a deleted record"], "Example: Students and Courses linked by Enrollment."),
        Q("easy", "The Data Import Wizard can import up to how many records at a time?", ["50,000", "500", "5,000,000", "1,000"], "For more, use Data Loader."),
        Q("hard", "Sharing rules can…", ["only open up access beyond the OWD, never restrict it", "restrict access below the OWD", "change field-level security", "delete records"], "Start strict with OWD, then open with sharing."),
        Q("hard", "What does this formula field return when Amount is exactly 100000?", ["Small", "Large", "Error", "Blank"], "100000 is not greater than 100000.", code='IF(Amount > 100000, "Large", "Small")', lang="formula"),
    ], ["Build a custom object Course with a master-detail child Enrollment, and a roll-up summary field for the number of students enrolled.",
        "Create a permission set that lets a support user edit Cases but not delete them. Assign it and test with Login As."]),
    "s3": ("sf-flow", [
        Q("easy", "Which flow runs automatically when a record is created or updated?", ["Record-triggered flow", "Screen flow", "Login flow", "Report flow"], "It is the click-based replacement for most triggers."),
        Q("easy", "Which flow shows screens to collect input from a user?", ["Screen flow", "Scheduled flow", "Platform event flow", "Before-save flow"], "Screen flows can sit on a record page or a utility bar."),
        Q("medium", "A before-save record-triggered flow is best for…", ["updating fields on the same record quickly, without extra DML", "sending emails", "creating related records", "calling external APIs"], "It runs before the record is saved."),
        Q("medium", "What is the status of Workflow Rules and Process Builder?", ["They are retired; new automation should be built in Flow", "They are the newest tools", "They replaced Flow", "They only work in Apex"], "Salesforce provides a tool to migrate them to Flow."),
        Q("medium", "Why is an Update Records element inside a Loop risky?", ["Each pass can use a DML statement and hit governor limits", "Loops cannot read records", "It changes the page layout", "It deletes the flow"], "Collect changes in a collection and update once after the loop."),
        Q("easy", "A Decision element in Flow…", ["takes different paths based on conditions", "stores files", "creates a user", "runs a report"], "Like an if-else in code."),
        Q("easy", "Which is a good use of a scheduled-triggered flow?", ["Every night, mark invoices older than 30 days as overdue", "Show a form to a user", "Validate a field while typing", "Draw a chart"], "Scheduled flows run at a set time on a batch of records."),
        Q("medium", "A fault path in a flow…", ["runs when an element fails, so you can log the error or show a clear message", "runs before every element", "makes the flow faster", "skips validation rules"], "Without it, users see a generic error."),
        Q("hard", "When a record is saved, which of these runs before custom validation rules?", ["Before-save record-triggered flows", "After-save record-triggered flows", "After triggers", "Roll-up summary calculation"], "Before-save flows and before triggers come before custom validation in the order of execution."),
        Q("hard", "When an Opportunity becomes Closed Won, create a Project record and notify the owner. The logic is simple. Best first choice?", ["An after-save record-triggered flow", "A Batch Apex job", "A manual daily task", "A new custom app"], "Use clicks when they are enough; move to Apex for complex or high-volume logic."),
    ], ["Build a record-triggered flow: when a Case has priority High, assign it to a queue and post a notification to the owner.",
        "Build a screen flow that collects a customer's details and creates a Lead, with a fault path that shows a clear error."]),
    "s4": ("sf-apex", [
        Q("easy", "Apex is…", ["a strongly typed, object-oriented language that runs on Salesforce servers", "a JavaScript library for the browser", "a database", "a reporting tool"], "Its syntax is close to Java."),
        Q("medium", "What does this Apex code print in the debug log?", ["3", "4", "2", "Error"], "A Set keeps only unique values: 3, 1, 2.", code="List<Integer> nums = new List<Integer>{3, 1, 3, 2};\nSet<Integer> s = new Set<Integer>(nums);\nSystem.debug(s.size());", lang="apex"),
        Q("medium", "What does this Apex code print in the debug log?", ["25", "10", "35", "null"], "put() with an existing key replaces the old value.", code="Map<String, Integer> stock = new Map<String, Integer>();\nstock.put('pen', 10);\nstock.put('pen', 25);\nSystem.debug(stock.get('pen'));", lang="apex"),
        Q("easy", "How many SOQL queries can one synchronous Apex transaction run?", ["100", "150", "50", "1,000"], "150 is the DML statement limit."),
        Q("medium", "Which SOQL query gets each Contact with its Account's name?", ["SELECT Name, Account.Name FROM Contact", "SELECT Name FROM Contact JOIN Account", "SELECT Contact.Name, Account.* FROM Contact, Account", "SELECT Name FROM Account.Contact"], "Child-to-parent uses dot notation on the relationship."),
        Q("medium", "Which query gets each Account with its Contacts?", ["SELECT Name, (SELECT LastName FROM Contacts) FROM Account", "SELECT Name, Contacts.LastName FROM Account", "SELECT * FROM Account, Contact", "SELECT Name FROM Account WHERE Contacts"], "Parent-to-child uses a subquery on the child relationship name."),
        Q("easy", "SOSL differs from SOQL because SOSL…", ["searches text across several objects at once", "can only read one record", "changes data", "runs only in reports"], "Use SOSL for search boxes, SOQL for exact queries."),
        Q("medium", "Database.insert(records, false) means…", ["allow partial success: good records save and failed ones return errors", "roll back everything on any error", "insert without running triggers", "insert only the first record"], "Check the SaveResult list for errors."),
        Q("hard", "Why is a SOQL query inside a for loop over Trigger.new dangerous?", ["With 200 records it runs 200 queries and breaks the 100-query limit", "SOQL is not allowed in classes", "It makes records read-only", "It only fails in sandboxes"], "Query once with a set of Ids before the loop."),
        Q("hard", "A class is declared 'with sharing'. Which is true?", ["It enforces record-level sharing for the running user, but not field-level security by itself", "It enforces both sharing and field-level security", "It ignores all access rules", "It makes the class run as admin"], "Use WITH USER_MODE or stripInaccessible for field and object permissions."),
    ], ["Write an Apex method that takes a set of Account Ids and returns a Map of Account Id to the number of open Cases, using one SOQL query.",
        "Run it from Anonymous Apex and read the debug log: note how many SOQL queries and how much CPU time it used."]),
    "s5": ("sf-trigger", [
        Q("easy", "Trigger.new holds…", ["the new versions of the records in insert and update triggers", "only deleted records", "the trigger's name", "all records in the org"], "In before triggers you can change these records directly."),
        Q("medium", "To set a field on records being inserted without an extra DML, use a…", ["before insert trigger", "after insert trigger", "scheduled job", "report"], "Changes in before triggers are saved with the record."),
        Q("easy", "Before deploying Apex to production, overall test coverage must be at least…", ["75%", "50%", "90%", "100%"], "And every trigger needs some coverage."),
        Q("easy", "Trigger.oldMap is…", ["a map of Id to the old version of each record, in update and delete triggers", "a list of new records", "available in insert triggers", "a custom setting"], "Compare old and new values to detect changes."),
        Q("medium", "A bulkified trigger…", ["handles all records together with collections, with queries and DML outside loops", "processes only the first record", "runs once per field", "avoids test classes"], "Data Loader can send 200 records in one trigger call."),
        Q("medium", "A @future method…", ["runs later in its own transaction, for example to make a callout after a save", "runs before the trigger", "returns a value to the caller", "runs only in tests"], "Future methods take only primitive parameters."),
        Q("medium", "Batch Apex is best for…", ["processing millions of records in chunks (default 200 per batch)", "showing a screen to users", "a single quick update", "styling a page"], "Each batch gets its own governor limits."),
        Q("medium", "Test.startTest() and Test.stopTest()…", ["give the code between them fresh governor limits, and finish async jobs at stopTest", "create test data", "skip assertions", "deploy the code"], "Put the action you are testing between them."),
        Q("hard", "Queueable Apex is often chosen over @future because Queueable…", ["accepts complex objects, returns a job Id and can chain another job", "runs faster than synchronous code", "has no limits", "does not need tests"], "Chaining lets you split long work into steps."),
        Q("hard", "An after update trigger on Account updates the same Accounts again, with no guard. What happens?", ["The trigger fires again and can keep looping until it hits a limit or error", "Nothing, Salesforce ignores the update", "The org is locked", "Only the first record updates"], "Use a static set of processed Ids to stop recursion."),
    ], ["Write a bulk-safe trigger with a handler class: when an Opportunity is Closed Won, create a follow-up Task for the owner. Test it with 200 records.",
        "Write a Batch Apex class that marks Leads untouched for 90 days as Stale, and schedule it to run every Sunday night."]),
    "s6": ("sf-lwc", [
        Q("easy", "In LWC, the @api decorator makes a property…", ["public, so a parent component can set it", "private to the component", "saved to the database", "a CSS class"], "@api properties are the component's public interface."),
        Q("medium", "@wire is used to…", ["read data reactively, for example from an Apex method or Lightning Data Service", "write CSS", "create a trigger", "send an email"], "When parameters change, the wire runs again."),
        Q("medium", "What does this JavaScript print?", ["Pen,Bag", "Pen,Book,Bag", "Book", "2,5"], "filter keeps items with qty > 0, map takes their names.", code="const items = [{name: 'Pen', qty: 2}, {name: 'Book', qty: 0}, {name: 'Bag', qty: 5}];\nconst inStock = items.filter(i => i.qty > 0).map(i => i.name);\nconsole.log(inStock.join(','));", lang="js"),
        Q("medium", "What does this JavaScript print?", ["Retail Banking", "Banking Banking", "Retail Retail", "undefined Banking"], "The spread makes a new object; the original is unchanged.", code="const rec = { Name: 'Acme', Industry: 'Retail' };\nconst copy = { ...rec, Industry: 'Banking' };\nconsole.log(rec.Industry, copy.Industry);", lang="js"),
        Q("easy", "A child component tells its parent that something happened by…", ["dispatching a CustomEvent", "changing the parent's @api property", "writing to the database", "reloading the page"], "Data goes down through properties, events go up."),
        Q("easy", "Which base component shows, edits and saves a record with almost no code?", ["lightning-record-form", "lightning-map", "lightning-icon", "lightning-badge"], "It uses Lightning Data Service, so no Apex is needed."),
        Q("medium", "To call an Apex method from LWC, the method must be…", ["static and annotated with @AuraEnabled", "a trigger", "private and non-static", "inside a test class"], "Add cacheable=true to use it with @wire."),
        Q("hard", "What does this JavaScript print (one item per line)?", ["A D C B", "A B C D", "A C D B", "A D B C"], "Sync code first, then promise callbacks (microtasks), then timers.", code="console.log('A');\nsetTimeout(() => console.log('B'), 0);\nPromise.resolve().then(() => console.log('C'));\nconsole.log('D');", lang="js"),
        Q("easy", "Lightning Message Service is used to…", ["communicate between components that are not in the same parent-child tree", "send SMS", "store files", "schedule jobs"], "It works across the page, including Aura and Visualforce."),
        Q("hard", "A child needs to change a value it received through an @api property. The right approach is…", ["fire an event and let the parent, which owns the value, change it", "change the @api property directly", "copy the parent's code", "use a global variable"], "Treat @api values as read-only in the child."),
    ], ["Build an LWC that lists the user's open Cases with @wire and an Apex method, with loading and error states.",
        "Add a child card component for each Case that fires a custom event on click, and show the selected Case details in the parent."]),
    "s7": ("sf-int", [
        Q("easy", "A named credential stores…", ["the endpoint URL and authentication for a callout, so secrets stay out of code", "a user's password", "a report filter", "a page layout"], "Apex then calls callout:MyCredential/path."),
        Q("medium", "Without a named credential, what must be set up before an Apex callout to an external URL?", ["A Remote Site Setting for that URL", "A new profile", "A record type", "Nothing"], "Salesforce blocks unknown endpoints."),
        Q("easy", "In the Salesforce REST API, which HTTP method updates fields on an existing record?", ["PATCH", "GET", "DELETE", "HEAD"], "POST creates, PATCH updates, DELETE removes."),
        Q("medium", "Which API is best to load 2 million records from another system?", ["Bulk API", "One REST call per record", "SOAP API one at a time", "Manual entry"], "Bulk API processes records in large asynchronous batches."),
        Q("medium", "Which annotation exposes an Apex class as a REST service?", ["@RestResource(urlMapping='/orders/*')", "@AuraEnabled", "@isTest", "@future"], "Methods inside use @HttpGet, @HttpPost and so on."),
        Q("easy", "A connected app is used to…", ["let an external application connect to Salesforce through OAuth", "create dashboards", "store images", "write validation rules"], "It defines the client id, scopes and policies."),
        Q("medium", "Change Data Capture…", ["publishes events when records are created, updated, deleted or undeleted, so other systems stay in sync", "copies the org to a sandbox", "checks code coverage", "deletes old data"], "Subscribers get the changed fields."),
        Q("easy", "JSON.deserialize in Apex…", ["turns a JSON string into Apex objects", "sends an HTTP request", "creates a field", "encrypts data"], "JSON.serialize does the opposite."),
        Q("hard", "Your trigger saves records and then must call an external API. Why can't it call the API directly from the trigger?", ["Synchronous callouts are not allowed from triggers; use @future(callout=true) or Queueable", "Triggers cannot read records", "APIs only work in reports", "It is allowed and recommended"], "Async Apex makes the callout in a separate transaction."),
        Q("hard", "Which is a fire-and-forget integration?", ["Salesforce publishes a platform event when an order is placed, and the warehouse system picks it up later", "A page waits for a live credit check before saving", "A user exports a report", "A screen flow asks for input"], "The sender does not wait for a reply."),
    ], ["Call a free public API (for example exchange rates) from Apex using a named credential, parse the JSON and save the result in a custom object.",
        "Expose an Apex REST endpoint that returns open Opportunities for an Account, and test it from Postman using OAuth."]),
    "s8": ("sf-devops", [
        Q("easy", "Which sandbox is a full copy of production, including all data?", ["Full sandbox", "Developer sandbox", "Developer Pro sandbox", "Scratch org"], "Full sandboxes are used for UAT and performance testing."),
        Q("easy", "Change sets move metadata between…", ["connected orgs, such as a sandbox and its production org", "any two unrelated orgs", "Git branches", "Excel files"], "They are click-based and need a deployment connection."),
        Q("medium", "Scratch orgs are…", ["short-lived, source-driven orgs created from the CLI for development and testing", "permanent production copies", "free production orgs", "report folders"], "They are defined by a project scratch-org definition file."),
        Q("medium", "Which Salesforce CLI command deploys local source to an org?", ["sf project deploy start", "sf org push all", "git push salesforce", "sfdx deploy everything"], "sf project retrieve start pulls metadata back."),
        Q("easy", "A Developer sandbox copies…", ["metadata (configuration and code) but not production data", "all production data", "only reports", "nothing at all"], "It is small and refreshes daily."),
        Q("medium", "A validate-only deployment…", ["runs the deployment checks and tests without saving changes, so you can quick-deploy later", "deletes old metadata", "skips all tests", "only works in sandboxes"], "Useful to prepare a release window."),
        Q("medium", "Why keep Salesforce metadata in Git?", ["History, code review and the ability to roll back", "Git makes the org faster", "It replaces sandboxes", "Salesforce requires it for login"], "Git is the source of truth in modern Salesforce DevOps."),
        Q("easy", "The Platform Developer I certification mainly tests…", ["Apex, SOQL, triggers, LWC basics and the data model", "Marketing emails", "Hardware networking", "Accounting standards"], "Admins usually start with the Administrator certification."),
        Q("hard", "Unlocked packages are used to…", ["group related metadata into versioned packages you can install and upgrade across orgs", "unlock user accounts", "remove licences", "bypass tests"], "They suit modular, source-driven development."),
        Q("hard", "A production deployment fails: 'Average test coverage across all Apex Classes and Triggers is 68%'. The right fix is…", ["write meaningful tests to raise coverage to at least 75%, then deploy again", "delete all asserts", "turn off tests in production", "deploy at night"], "Coverage must be real; empty tests hide bugs."),
    ], ["Set up a Salesforce DX project in VS Code, connect it to your Developer org, and deploy one Apex class and one LWC with the sf CLI.",
        "Push the project to GitHub and add a GitHub Actions workflow that validates a deployment on every pull request."]),
    "s9": ("sf-proj", [
        Q("easy", "What makes a Salesforce project convincing in an interview?", ["A demo video plus a GitHub repo with metadata, tests and a README explaining the design", "A list of Trailhead badges", "Screenshots of Setup pages only", "A copied tutorial"], "Interviewers want to see what you built and why."),
        Q("medium", "Which way of describing a Salesforce project is strongest?", ["Built a recruitment app with 3 custom objects, 2 record-triggered flows, a bulk-safe trigger with 92% test coverage and an LWC search page", "Made a Salesforce app", "Know Apex and LWC", "Did Trailhead modules"], "Specific, measurable and easy to check."),
        Q("easy", "Which should never be committed to a public GitHub repo?", ["Org passwords, security tokens or consumer secrets", "Apex classes", "LWC files", "The README"], "Use environment variables or a secure store."),
        Q("medium", "An interviewer asks why you used Apex instead of Flow. A good answer…", ["explains the requirement, why Flow was not enough, and the trade-off", "says Apex is always better", "says you did not know Flow", "avoids the question"], "Clicks first, code when needed, is the expected mindset."),
        Q("hard", "Your demo org has real customer data from an internship client. Before recording the demo you should…", ["replace it with made-up sample data", "blur only the names", "record anyway", "share the org login instead"], "Never show real client data."),
    ], []),
}


def main():
    topics = sum(len(g["topics"]) for s in S for g in s["groups"])
    ids = [t["id"] for s in S for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), "duplicate topic ids"
    road = {
        "id": RID, "title": "Salesforce Developer",
        "line": f"Build on Salesforce for sales and service teams: admin basics, data model and security, Flow, Apex, triggers, Lightning Web Components, integrations and DevOps. 10 steps, {topics} topics, practice questions in every step.",
        "motto": "Clicks first, code when it counts.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": "6-7 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in Java, JavaScript or another language", "time": "3-4 months", "quick": ["s1"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works as a Salesforce admin or junior developer", "time": "6-8 weeks", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: also apply for Salesforce Admin, Salesforce Trainee and CRM Support roles. Many IT service companies and Salesforce partner firms in Hyderabad, Bengaluru, Pune and other cities hire freshers and train them on live client projects.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Set up objects, fields, security and reports", "Automate business processes with Flow",
                   "Write bulk-safe Apex, SOQL and triggers with tests", "Build Lightning Web Components",
                   "Integrate Salesforce with other systems through APIs", "Deploy changes safely with Salesforce CLI and Git"],
        "steps": S,
    }
    with open(os.path.join(CONTENT, "roadmaps", f"{RID}.json"), "w") as f:
        json.dump(road, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(CONTENT, "quizzes", f"{RID}.json"), "w") as f:
        json.dump(build_quiz(QUIZ), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(RID, "topics", topics)


if __name__ == "__main__":
    main()
