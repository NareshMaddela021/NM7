#!/usr/bin/env python3
"""Generator for the Flutter / React Native Developer learning path (roadmap + quiz). Run: python3 scripts/paths/flutter-react-native-developer.py"""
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

ID = "flutter-react-native-developer"


def build():
    S = []
    S.append(step(1, "Dart fundamentals", "4 weeks",
        ["Variables (var, final, const)", "Types and null safety", "Functions and named parameters", "Control flow and loops",
         "Lists, Sets and Maps", "Classes and constructors", "String interpolation"],
        ["Futures and async/await", "Streams", "Mixins and extensions", "Generics", "Records and pattern matching"],
        ["Write small programs in DartPad every day for two weeks.", "Prefer final; make a value changeable only when it must change."],
        ["Using ! to silence null errors without thinking.", "Jumping into Flutter before you are comfortable with async/await."],
        ["Modelling an order status with an enum and a switch expression", "Reading a JSON string into a Dart class by hand"],
        [web("Dart language tour (official)", "https://dart.dev/language"), web("DartPad (run Dart in the browser)", "https://dartpad.dev"),
         yt("Flutter", "flutterdev"), yt("freeCodeCamp", "freecodecamp"), yt("Rivaan Ranawat", "RivaanRanawat")],
        note="Flutter apps are written in Dart. Learn the language first; it pays off in every later step."))
    S.append(step(2, "Flutter basics and widgets", "4 weeks",
        ["Installing Flutter with Android Studio or VS Code", "flutter doctor and project structure", "Widgets and the widget tree",
         "StatelessWidget", "StatefulWidget and setState", "MaterialApp and Scaffold", "Text, Image and Icon", "Buttons and gestures"],
        ["BuildContext", "Widget lifecycle (initState, dispose)", "Hot reload and hot restart", "Themes and dark mode", "pubspec.yaml and packages"],
        ["Run every app on a real, low-cost Android phone, not only the emulator.", "Read the error in the console fully before searching for it."],
        ["Putting a whole screen in one giant build method.", "Adding a package for every small thing."],
        ["A screen that looks right in dark mode and with large fonts", "Cleaning up controllers in dispose"],
        [web("Flutter documentation", "https://docs.flutter.dev"), web("Flutter: get started", "https://docs.flutter.dev/get-started"),
         web("Widget catalog", "https://docs.flutter.dev/ui/widgets"), yt("Flutter", "flutterdev"), yt("Mitch Koko", "createdbykoko")],
        milestone="Flutter intern"))
    S.append(step(3, "Layouts, navigation and forms", "4 weeks",
        ["Row, Column and Stack", "Container, Padding and SizedBox", "Expanded and Flexible", "ListView and ListView.builder", "GridView",
         "Navigator push and pop", "Routing with go_router", "Forms and TextFormField validation"],
        ["Responsive layouts with MediaQuery and LayoutBuilder", "Slivers and CustomScrollView", "Implicit animations",
         "Passing data between screens", "Bottom navigation and tabs"],
        ["Sketch the screen as boxes of rows and columns before you code it.", "Test on a small phone and a tablet size early."],
        ["Fixing overflow errors by guessing pixel sizes.", "Building long lists with a Column instead of ListView.builder."],
        ["A layout that works in portrait and landscape", "Opening a screen from a deep link with go_router"],
        [web("Layouts in Flutter", "https://docs.flutter.dev/ui/layout"), web("Navigation and routing", "https://docs.flutter.dev/ui/navigation"),
         web("go_router package", "https://pub.dev/packages/go_router"), yt("Flutter", "flutterdev"), yt("Rivaan Ranawat", "RivaanRanawat")],
        milestone="Junior Flutter Developer"))
    S.append(step(4, "State management", "3 weeks",
        ["Ephemeral vs app state", "Lifting state up", "InheritedWidget idea", "Provider and ChangeNotifier", "Riverpod basics",
         "Bloc and Cubit basics", "Immutable state with copyWith"],
        ["Riverpod AsyncValue", "Bloc events and states", "Choosing a state solution", "Separating UI, logic and data layers",
         "Dependency injection with get_it"],
        ["Learn one solution well (Riverpod or Bloc) before trying others.", "Keep business logic out of widgets so you can test it."],
        ["Global variables for app state.", "Rebuilding the whole screen for one small change."],
        ["Sharing a cart between three screens", "Showing loading, data and error from one async provider"],
        [web("State management in Flutter", "https://docs.flutter.dev/data-and-backend/state-mgmt/intro"), web("Riverpod docs", "https://riverpod.dev"),
         web("Bloc library docs", "https://bloclibrary.dev"), yt("Reso Coder", "ResoCoder"), yt("Flutter", "flutterdev")]))
    S.append(step(5, "Networking, APIs and Firebase", "4 weeks",
        ["REST APIs and JSON", "http package", "Dio", "JSON to Dart models (fromJson, toJson)", "FutureBuilder",
         "Loading, error and empty states", "Firebase setup with FlutterFire", "Firebase Authentication"],
        ["Cloud Firestore", "Push notifications (FCM)", "Dio interceptors and tokens", "Code generation with json_serializable",
         "Pagination and pull to refresh"],
        ["Map API data to your own model classes right away.", "Test on slow mobile data, not just office Wi-Fi."],
        ["Calling the API inside build().", "Putting API keys or secrets directly in the app code."],
        ["Refreshing an expired login token", "Firestore rules that let users read only their own data"],
        [web("Fetch data from the internet (Flutter cookbook)", "https://docs.flutter.dev/cookbook/networking/fetch-data"),
         web("Add Firebase to your Flutter app", "https://firebase.google.com/docs/flutter/setup"), web("Dio package", "https://pub.dev/packages/dio"),
         yt("Firebase", "Firebase"), yt("Rivaan Ranawat", "RivaanRanawat")]))
    S.append(step(6, "Local storage, offline and device features", "3 weeks",
        ["shared_preferences", "SQLite with sqflite or Drift", "Hive key-value boxes", "flutter_secure_storage", "Offline-first caching",
         "Runtime permissions", "Camera and image picker"],
        ["Platform channels (calling native code)", "Location and maps", "Background tasks", "Local notifications", "Deep links"],
        ["Show saved data first, then refresh from the network.", "Ask for a permission only when the user needs that feature."],
        ["Storing tokens in plain shared_preferences.", "Changing a database table without a migration."],
        ["An app that works on a train with no signal", "Calling a Kotlin or Swift API through a platform channel"],
        [web("Persist data with SQLite (Flutter cookbook)", "https://docs.flutter.dev/cookbook/persistence/sqlite"), web("Platform channels", "https://docs.flutter.dev/platform-integration/platform-channels"),
         web("Drift docs", "https://drift.simonbinder.eu"), yt("Flutter", "flutterdev")]))
    S.append(step(7, "React Native essentials", "4 weeks",
        ["Modern JavaScript (let/const, arrow functions, destructuring)", "TypeScript basics", "React components and props",
         "useState and useEffect", "View, Text, Image and StyleSheet", "Flexbox in React Native", "FlatList", "Expo and Expo Go",
         "React Navigation"],
        ["Data fetching with TanStack Query", "AsyncStorage", "Native modules and the New Architecture", "Zustand or Redux Toolkit",
         "Flutter vs React Native trade-offs"],
        ["Start with Expo; move to a bare project only when you need custom native code.", "Learn React basics well; the same ideas work in React Native."],
        ["Rendering long lists with ScrollView and map.", "Mixing many state libraries in one small app."],
        ["The same screen in Flutter and React Native, and what felt different", "An over-the-air update with EAS Update"],
        [web("React Native docs", "https://reactnative.dev/docs/getting-started"), web("Expo docs", "https://docs.expo.dev"),
         web("React Navigation docs", "https://reactnavigation.org"), yt("notJust.dev", "notjustdev"), yt("The Net Ninja", "NetNinja"),
         yt("Thapa Technical", "ThapaTechnical", "Hindi")],
        note="Most cross-platform jobs in India ask for Flutter or React Native; many ask for both. Knowing the second one widens your job search."))
    S.append(step(8, "Testing, performance and publishing", "3 weeks",
        ["Unit tests in Dart", "Widget tests", "Integration tests", "Debugging with Flutter DevTools", "Release builds (APK, AAB and IPA)",
         "App signing (Android keystore, iOS certificates)", "Play Console and App Store Connect"],
        ["Jest and React Native Testing Library", "Performance (const widgets, fewer rebuilds)", "Crashlytics",
         "CI/CD with GitHub Actions or Codemagic", "Over-the-air updates with EAS Update"],
        ["Start with internal testing on Play and TestFlight before a public launch.", "Write tests for logic classes first; they are fast and stable."],
        ["Losing your Android signing key.", "Shipping debug builds or logs with private data."],
        ["A staged rollout to 10% of users", "Cutting app size for low-storage phones"],
        [web("Testing Flutter apps", "https://docs.flutter.dev/testing/overview"), web("Build and release an Android app", "https://docs.flutter.dev/deployment/android"),
         web("Build and release an iOS app", "https://docs.flutter.dev/deployment/ios"), web("Play Console Help", "https://support.google.com/googleplay/android-developer/"),
         web("App Store Connect Help", "https://developer.apple.com/help/app-store-connect/")],
        milestone="Flutter Developer, React Native Developer"))
    projects = [
        {"id": "s9-hostel-bill-splitter", "title": "Hostel bill splitter",
         "brief": "Split rent, food and electricity between roommates in rupees with Flutter, Riverpod and Hive; works offline and shows who owes whom."},
        {"id": "s9-food-ordering-app", "title": "Food ordering app",
         "brief": "Menu from a public or mock API, cart, checkout screen, order history and dark mode, built with Bloc and go_router."},
        {"id": "s9-chat-app-with-firebase", "title": "Chat app with Firebase",
         "brief": "Phone or email login, real-time chats in Firestore, image messages, push notifications and security rules."},
        {"id": "s9-react-native-job-board", "title": "React Native job board",
         "brief": "Expo app that lists jobs from an API with search, filters, saved jobs and React Navigation; built with EAS and shared as an APK."},
    ]
    S.append(projects_step("6 weeks", "Flutter Developer (fresher), Mobile App Developer",
        "A project ticks only when you add its GitHub link and a Play Store, APK or TestFlight link.", "Play Store, APK or TestFlight link",
        projects,
        ["Add a screen recording GIF and an architecture diagram to each README.", "Write tests for at least the state and logic classes."],
        ["Tutorial clones with only the name changed.", "Apps that crash without internet or on a small screen."],
        ["Hindi or Telugu strings with Flutter localisation", "The same feature built in both Flutter and React Native"],
        [web("Flutter samples", "https://github.com/flutter/samples"), web("Material Design 3", "https://m3.material.io/")]))
    S.append(interview_step("2 weeks", "Requirements -> Screens and widgets -> State -> Data (API and storage) -> Edge cases -> Testing and release",
        ["Dart and JavaScript basics", "Flutter widgets and lifecycle", "State management", "React Native basics",
         "Live coding (list and detail screen)", "Explaining your own apps"],
        ["Explain why you chose your state management, with one trade-off.", "Be ready to build a list-and-detail screen live in 30 minutes."],
        ["Claiming React Native when you only did one tutorial.", "Ignoring loading, error and empty states."],
        ["Explaining how your app works offline", "Talking about a crash you found and fixed"]))
    road = {
        "id": ID, "title": "Flutter / React Native Developer",
        "line": "Build one app that runs on Android and iPhone: Dart and Flutter first, then React Native, state management, APIs, Firebase, offline storage, testing and publishing on both stores. 10 steps, {N} topics, practice questions in every step.",
        "motto": "One codebase, two stores. Ship to every phone in India.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": "7-8 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in JavaScript, Java or another language", "time": "4-5 months", "quick": ["s1", "s2"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds Android, iOS or web apps", "time": "2-3 months", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: also apply for Flutter intern, Mobile App Developer trainee and React Native intern roles. One app people can install, even a small one, is strong proof.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Write clean Dart and modern JavaScript", "Build Flutter screens with good layouts and navigation",
                   "Manage state with Riverpod or Bloc", "Call APIs and use Firebase, with offline storage",
                   "Build a React Native app with Expo", "Test and publish apps on Google Play and the App Store"],
        "steps": S,
    }

    Z = []
    Z.append(quiz_step(1, "dart", [
        Q("easy", "In Dart, what is the difference between final and const?", "const must be known at compile time; final is set once at run time",
          ["final can be reassigned, const cannot", "They are exactly the same", "const works only for strings"], "Use const for fixed values like padding; final for values computed once."),
        Q("easy", "What does the type String? mean in Dart?", "A String that can also be null", ["An optional import", "A list of strings", "A String that is checked only in release builds"], "The ? marks a nullable type under sound null safety."),
        Q("medium", "What does this Dart code print?", "Hyderabad", ["null", "Error", "An empty line"], "?? gives the right side when the left side is null.",
          code="String? city;\nprint(city ?? 'Hyderabad');", hand=True),
        Q("medium", "What does this Dart code print?", "2", ["3", "1", "[85, 92]"], "where keeps 85 and 92; length counts them.",
          code="var marks = [70, 85, 92];\nprint(marks.where((m) => m > 80).length);", hand=True),
        Q("easy", "Which keyword makes an async function wait for a Future to finish?", "await", ["yield", "defer", "wait"], "await pauses the async function until the Future completes."),
        Q("medium", "How are named parameters written in a Dart function?", "Inside curly braces { }, and they can be marked required",
          ["Inside square brackets only", "Inside angle brackets < >", "With a colon before each name in the call only"], "Square brackets are for optional positional parameters."),
        Q("medium", "What does this Dart code print?", "Hello, ASHA!", ["Hello, ${name.toUpperCase()}!", "Hello, name.toUpperCase()!", "Hello, name!"], "${...} runs the expression inside the string.",
          code="final name = 'Asha';\nprint('Hello, ${name.toUpperCase()}!');", hand=True),
        Q("hard", "How is a Stream different from a Future?", "A Stream can deliver many values over time; a Future gives one value",
          ["A Stream always runs on another thread", "A Stream can never fail", "A Stream is only for reading files"], "Use Streams for things like live chat messages or location updates."),
        Q("hard", "What does a mixin let you do in Dart?", "Reuse a set of methods in several classes with the with keyword, without a deep class chain",
          ["Run two classes at the same time", "Mix Dart and Java code in one file", "Change a class at run time"], "Mixins share behaviour across unrelated classes."),
        Q("easy", "Where can you run Dart code in the browser without installing anything?", "DartPad", ["Play Console", "Xcode", "Firebase console"], "DartPad is the official online Dart editor."),
    ], ["Write 20 small Dart programs in DartPad: strings, lists, maps, classes and null safety.",
        "Model a train ticket booking (passenger, berth, fare in rupees) with classes and an async function that fakes a 2-second payment."]))
    Z.append(quiz_step(2, "widgets", [
        Q("easy", "In Flutter, almost everything you see on screen is a…", "Widget", ["Activity", "View controller", "Fragment"], "Flutter builds the whole UI from a tree of widgets."),
        Q("easy", "Which command checks that your Flutter setup is complete?", "flutter doctor", ["flutter check", "flutter setup", "dart verify"], "It lists missing tools like the Android SDK or Xcode."),
        Q("medium", "When should you use a StatefulWidget instead of a StatelessWidget?", "When the widget holds data that changes while it is on screen",
          ["When it shows an image", "When it is the first screen", "Always, because it is faster"], "Stateless widgets only depend on what they are given."),
        Q("medium", "What does setState() do?", "Tells Flutter the state changed so the widget rebuilds", ["Saves data to disk", "Restarts the app", "Sends the state to the server"], "Change the value inside the setState callback."),
        Q("easy", "Hot reload is useful because it…", "updates the running app in about a second and keeps its state", ["publishes the app", "clears all app data", "makes a release build"], "Hot restart resets the state; hot reload keeps it."),
        Q("medium", "Where do you add a package like http to a Flutter project?", "pubspec.yaml", ["AndroidManifest.xml", "main.dart only", "Info.plist"], "Then run flutter pub get, or use flutter pub add."),
        Q("medium", "Which widget gives a screen an app bar, a body and a floating action button?", "Scaffold", ["Container", "Column", "Padding"], "Scaffold is the basic Material screen layout."),
        Q("hard", "Where should you release a TextEditingController or AnimationController?", "In the dispose() method of the State",
          ["In build()", "In initState()", "Nowhere; it never needs cleaning up"], "Not disposing them leaks memory and listeners."),
        Q("hard", "Why write const Text('Hi') instead of Text('Hi') when you can?", "Flutter can reuse the same instance and skip rebuilding it",
          ["It makes the text bold", "Hot reload needs it", "It hides the widget in release mode"], "const widgets are created once at compile time."),
        Q("easy", "Which file is the usual starting point of a Flutter app?", "lib/main.dart", ["android/app.java", "index.html", "pubspec.lock"], "main() calls runApp() with your root widget."),
    ], ["Build the counter app, then turn it into a chai order counter with plus, minus and reset buttons.",
        "Build a profile card screen with a photo, name, city and two buttons, and test it on a real phone in light and dark mode."]))
    Z.append(quiz_step(3, "layout", [
        Q("easy", "Which widget places its children one below the other?", "Column", ["Row", "Stack", "AppBar"], "Row is side by side; Column is top to bottom."),
        Q("easy", "Which widget lets children overlap, like a badge on an icon?", "Stack", ["Column", "Wrap", "ListView"], "Use Positioned inside a Stack to place children."),
        Q("medium", "Inside a Row, what does wrapping a child in Expanded do?", "The child takes the remaining free space", ["The child scrolls", "The child wraps to the next line", "The child becomes invisible"], "flex sets how the space is shared."),
        Q("medium", "For a list of 5,000 products, which is the right choice?", "ListView.builder", ["A Column with 5,000 children", "A SingleChildScrollView with a Column", "A Stack"], "builder creates only the items on screen."),
        Q("easy", "Which call opens a new screen on top of the current one?", "Navigator.push", ["Navigator.pop", "setState", "runApp"], "pop goes back to the previous screen."),
        Q("medium", "You see 'A RenderFlex overflowed by 40 pixels' on a small phone. A good fix is…", "make the content scroll, or use Expanded or Flexible so it fits",
          ["ignore it, it only shows in debug mode", "make the font bigger", "restart the emulator"], "The content really is cut off for users too."),
        Q("medium", "How does a TextFormField show an error like 'Enter a 10-digit mobile number'?", "Its validator returns the error text, and the Form's validate() runs it",
          ["You print the error in the console", "You throw an exception", "Flutter checks phone numbers by itself"], "Return null from the validator when the value is fine."),
        Q("hard", "Which widget lets you change the layout based on the space its parent gives it?", "LayoutBuilder", ["Padding", "Center", "SizedBox"], "Use it to switch between phone and tablet layouts."),
        Q("hard", "Why use go_router instead of only Navigator.push?", "It handles URL-based routes, deep links and web paths in one place",
          ["It makes apps run faster", "Android requires it", "It replaces state management"], "Routes are declared once and can be opened from a link."),
        Q("easy", "Which widget adds space around a single child?", "Padding", ["Opacity", "ClipRect", "Hero"], "Padding takes EdgeInsets like EdgeInsets.all(16)."),
    ], ["Rebuild the home screen of a food delivery app: search bar, category chips, a grid of restaurants and a bottom navigation bar.",
        "Build a sign-up form with name, 10-digit mobile number, email and PIN code checks, then open a welcome screen that shows the name."]))
    Z.append(quiz_step(4, "state", [
        Q("easy", "Which of these is fine to keep inside one widget with setState?", "Whether one checkbox on the screen is ticked",
          ["The logged-in user used on every screen", "A cart shown on three screens", "The app language"], "Shared state belongs in a state management solution."),
        Q("easy", "In Provider, which class tells listeners that its data changed?", "ChangeNotifier", ["StatelessWidget", "Navigator", "MediaQuery"], "Call notifyListeners() after changing the data."),
        Q("medium", "What does notifyListeners() do?", "Tells the widgets listening to the model to rebuild", ["Shows a push notification", "Saves the model to disk", "Logs the user out"], "Only listening widgets rebuild."),
        Q("medium", "In Bloc, the UI sends ___ and receives ___.", "events; states", ["states; events", "widgets; futures", "routes; themes"], "The bloc turns each event into new states."),
        Q("medium", "Why keep state immutable and create new copies with copyWith?", "Each change makes a new object, so changes are easy to track and compare",
          ["It uses less memory every time", "Dart requires it", "It removes the need for tests"], "Comparing old and new state is simple and safe."),
        Q("easy", "In Riverpod, what does ref.watch(provider) inside build do?", "Rebuilds the widget when the provider's value changes",
          ["Reads the value once and never updates", "Deletes the provider", "Opens a new screen"], "Use ref.read inside callbacks like onPressed."),
        Q("medium", "What is a Cubit?", "A simpler Bloc that changes state through methods instead of events", ["A Flutter layout widget", "A Firebase database", "A test runner"], "Start with Cubit; move to Bloc when events help."),
        Q("hard", "Riverpod's AsyncValue is helpful because it…", "models the loading, data and error states of async work in one type",
          ["caches images automatically", "makes API calls faster", "replaces the http package"], "Use when() to show each state in the UI."),
        Q("hard", "Your whole screen rebuilds when one counter changes. A good fix is…", "watch only the small part that changes, with select or a smaller Consumer",
          ["put everything in one big setState", "turn off hot reload", "use more global variables"], "Smaller rebuilds keep scrolling smooth."),
        Q("easy", "What does lifting state up mean?", "Moving state to the nearest common parent so sibling widgets can share it",
          ["Saving state to the cloud", "Making state a global variable", "Moving state into main()"], "The parent passes the value and a callback down."),
    ], ["Build a shopping cart with Provider or Riverpod: add, remove, quantity and a total in rupees shared across two screens.",
        "Rewrite the same cart with Cubit, write 5 tests for it, and note which version was easier to test and why."]))
    Z.append(quiz_step(5, "api", [
        Q("easy", "Which data format do most REST APIs return?", "JSON", ["CSV", "PDF", "DOCX"], "Decode it with jsonDecode and map it to models."),
        Q("easy", "Which Flutter widget builds UI from the result of a Future?", "FutureBuilder", ["ListTile", "SafeArea", "Hero"], "It gives you a snapshot with data, error or waiting."),
        Q("medium", "Why write a fromJson factory on a model class?", "To turn the API's Map into a typed Dart object with checked fields",
          ["To make the API faster", "To encrypt the data", "Flutter cannot show a Map"], "Typed models catch mistakes early."),
        Q("medium", "An API returns HTTP 401. What does that usually mean?", "Not logged in, or the token is invalid or expired", ["The server crashed", "The page was not found", "The request worked"], "Refresh the token or send the user to login."),
        Q("medium", "An API call fails because the phone is offline. What should the screen show?", "A clear message with a Retry button",
          ["A blank screen", "A spinner that never stops", "The raw error stack trace"], "Every network screen needs loading, error and empty states."),
        Q("easy", "Which Firebase product handles login with phone OTP or Google?", "Firebase Authentication", ["Cloud Firestore", "Crashlytics", "Firebase Hosting"], "Firestore stores data; Auth signs users in."),
        Q("medium", "Where should a Flutter app call the API?", "In a repository or service class, not inside build()",
          ["Inside build(), so data is always fresh", "In main.dart only", "Inside the widget's constructor"], "build() can run many times per second."),
        Q("hard", "Why add a Dio interceptor?", "To attach the auth token to every request and handle 401 refresh in one place",
          ["To compress images", "To draw the loading spinner", "To store data offline"], "Interceptors run for every request and response."),
        Q("hard", "Why do Firestore security rules matter so much?", "The app talks to the database directly, so rules decide who can read or write each document",
          ["They make queries faster", "They are only needed on iOS", "They replace Firebase Authentication"], "Open rules let anyone read or delete your data."),
        Q("easy", "Besides http, which package is a popular Flutter HTTP client?", "Dio", ["Hive", "Provider", "go_router"], "Dio adds interceptors, timeouts and cancellation."),
    ], ["Build a weather or cricket score app from a free public API with model classes, loading, error and retry states.",
        "Add Firebase login and save each user's favourites in Firestore, with rules that let users read only their own data."]))
    Z.append(quiz_step(6, "offline", [
        Q("easy", "Which package suits a small setting like dark mode on or off?", "shared_preferences", ["sqflite", "Dio", "Cloud Firestore"], "It stores small key-value pairs."),
        Q("easy", "Where should a Flutter app store a login token?", "flutter_secure_storage", ["shared_preferences in plain text", "A global variable", "A text file in Downloads"], "It uses the Android Keystore and iOS Keychain."),
        Q("medium", "For a notes app with search and thousands of rows, a good local store is…", "SQLite through sqflite or Drift", ["shared_preferences", "A single JSON string", "Global variables"], "SQL handles search, sorting and many rows well."),
        Q("medium", "What does offline-first mean?", "The app shows saved local data first and syncs with the server when online",
          ["The app never uses the internet", "The app works only in flight mode", "The app downloads everything at install"], "Users on weak networks still get a fast app."),
        Q("medium", "When should the app ask for camera permission?", "Just before the user takes a photo, with a short reason",
          ["At first launch, for every permission", "Never; Flutter has it already", "After the app crashes"], "Asking in context gets more people to say yes."),
        Q("easy", "What does the image_picker package let a user do?", "Pick a photo from the gallery or take one with the camera", ["Edit videos", "Scan barcodes only", "Upload to Play Store"], "Remember to add the iOS usage description."),
        Q("medium", "A platform channel is used to…", "call native Android (Kotlin) or iOS (Swift) code from Dart", ["talk to another Flutter app", "stream videos", "switch themes"], "Use it when no package covers a native feature."),
        Q("hard", "You added a column to your SQLite table and existing users' apps now crash. What was missing?", "A database migration that upgrades the old schema version",
          ["A new app icon", "More RAM", "A bigger font"], "Increase the version and write the upgrade step."),
        Q("hard", "A link like myshop://order/42 is tapped. What should a deep link setup do?", "Open the app straight on order 42's screen",
          ["Open the browser only", "Reinstall the app", "Clear the cart"], "Handle the route in go_router or your navigation."),
        Q("easy", "What are local notifications?", "Notifications scheduled by the app on the phone itself, without a server", ["Emails", "SMS from the telecom company", "Firestore documents"], "FCM is for server-sent push notifications."),
    ], ["Make your notes or cart app fully offline with sqflite or Drift, and sync to Firestore when the internet returns.",
        "Add a profile photo with image_picker and a daily reminder notification at a time the user chooses."]))
    Z.append(quiz_step(7, "rn", [
        Q("medium", "What does this JavaScript print?", "Pune", ["Ravi", "undefined", "{ city: 'Pune' }"], "Destructuring pulls the city property into a variable.",
          code="const user = { name: 'Ravi', city: 'Pune' };\nconst { city } = user;\nconsole.log(city);", lang="js"),
        Q("medium", "What does this JavaScript print?", "450", ["120,80,250", "0", "370"], "reduce adds each price to the running sum, starting at 0.",
          code="const prices = [120, 80, 250];\nconst total = prices.reduce((sum, p) => sum + p, 0);\nconsole.log(total);", lang="js"),
        Q("easy", "In React Native, which component is closest to a div on the web?", "View", ["Text", "Section", "Span"], "View is the basic layout box."),
        Q("easy", "In React Native, plain text on screen must be inside…", "a Text component", ["a View only", "a div", "a StyleSheet"], "Raw strings outside Text cause an error."),
        Q("medium", "What does this JavaScript print?", "4", ["5", "3", "undefined"], "The spread made a new array before 9 was pushed into a.",
          code="const a = [1, 2, 3];\nconst b = [...a, 4];\na.push(9);\nconsole.log(b.length);", lang="js"),
        Q("easy", "Which component renders long lists efficiently in React Native?", "FlatList", ["ScrollView with map", "View", "ListView.builder"], "FlatList renders only what is near the screen."),
        Q("easy", "What does Expo Go let you do during development?", "Run your app on a real phone by scanning a QR code", ["Publish to the App Store", "Write Dart code", "Host a website"], "No Android Studio or Xcode needed to start."),
        Q("medium", "useEffect(() => { load(); }, []) runs load…", "once, after the first render", ["on every render", "never", "before the first render"], "The empty array means no dependencies change."),
        Q("hard", "What does this JavaScript print, in order?", "A D C B", ["A B C D", "A D B C", "A C D B"], "Sync code first, then promise callbacks (microtasks), then timers.",
          code="console.log('A');\nsetTimeout(() => console.log('B'), 0);\nPromise.resolve().then(() => console.log('C'));\nconsole.log('D');", lang="js", join=" "),
        Q("hard", "Calling setCount(count + 1) twice in one click adds only 1. Why, and what is the fix?", "Both calls read the same old count; use setCount(c => c + 1)",
          ["React ignores the second call; use a global variable", "count is a string; use parseInt", "State can change only once per app"], "The updater form always gets the latest value."),
    ], ["Build a to-do app in React Native with Expo: add, tick and delete, a FlatList, and AsyncStorage so tasks stay after closing.",
        "Add React Navigation with a list screen and a detail screen, and write down three things that felt different from Flutter."]))
    Z.append(quiz_step(8, "ship", [
        Q("easy", "Which Flutter test checks one widget's UI without a real device?", "A widget test", ["An integration test", "A manual test", "A load test"], "Widget tests are fast and run on your computer."),
        Q("easy", "Which file format does Google Play want for new app uploads?", "AAB (Android App Bundle)", ["IPA", "DMG", "JAR"], "Play builds optimised APKs from the bundle."),
        Q("medium", "What is App Store Connect used for?", "Uploading iOS builds, TestFlight testing and store listings", ["Writing Swift code", "Hosting your API", "Designing icons"], "It is Apple's portal for publishing."),
        Q("medium", "Why must you keep your Android upload keystore safe and backed up?", "Every update must be signed with it; losing it can block or delay updates",
          ["It makes the app load faster", "Play deletes the app without it", "It stores user passwords"], "Keep it out of Git and back it up safely."),
        Q("medium", "What does Flutter DevTools help you do?", "Inspect the widget tree and find slow frames and memory problems", ["Publish the app", "Design the logo", "Write backend code"], "Use the performance view on a real device in profile mode."),
        Q("easy", "Which Apple tool lets testers install beta builds of your iOS app?", "TestFlight", ["Play Console", "Cloud Firestore", "Expo Snack"], "Upload a build to App Store Connect, then invite testers."),
        Q("medium", "In a Jest test, what does expect(sum(2, 3)).toBe(5) check?", "That sum(2, 3) returns 5", ["That the test runs 5 times", "That sum takes 5 seconds", "That 2 and 3 are numbers"], "toBe compares with ===."),
        Q("hard", "Your Flutter list scrolls with jank. Which change helps most?", "Build items lazily with ListView.builder and use const widgets where possible",
          ["Call setState more often", "Wrap the list in another ScrollView", "Make animations longer"], "Less work per frame means smoother scrolling."),
        Q("hard", "What can an over-the-air update with EAS Update change without a store release?", "JavaScript code and assets, not native code",
          ["Native code and permissions", "The app icon and package name", "Anything in the app"], "Native changes still need a new store build."),
        Q("easy", "What does a CI pipeline such as GitHub Actions do for your app?", "Runs the tests and builds automatically on every push", ["Designs the UI", "Answers user reviews", "Buys a domain"], "Broken code is caught before it ships."),
    ], ["Write 10 unit tests and 3 widget tests for your Flutter cart app and run them in GitHub Actions on every push.",
        "Publish one app to Play Console internal testing with a store listing, privacy policy and data safety form."]))
    Z.append(quiz_step(9, "proj", [
        Q("easy", "What makes a cross-platform app project stand out?", "An app people can install, with clear state management, tests and a good README",
          ["Only screenshots", "A long list of packages", "A tutorial copy with a new name"], "Interviewers like to install and try it."),
        Q("medium", "Which description of a Flutter project is strongest?", "Built a bill splitter in Flutter with Riverpod and Hive; works offline; 25 tests in CI; live on Play internal testing",
          ["Made a Flutter app", "Know Dart and Flutter", "Used Android Studio and VS Code"], "Specific, measured and checkable."),
        Q("easy", "A Flutter project README should include…", "An install link, screenshots or a GIF, features, architecture and how to run it",
          ["Your keystore and passwords", "Only the title", "Nothing; the code explains itself"], "Never commit keys or secrets."),
        Q("medium", "An interviewer asks why you used Riverpod. A good answer…", "explains the problem it solved and one trade-off you noticed",
          ["says everyone uses it", "says the tutorial used it", "avoids the question"], "Show that you made a choice, not a copy."),
        Q("medium", "Before you share your app's link, what should you check?", "It runs on a low-cost Android phone and handles no internet without crashing",
          ["It has the most packages possible", "It runs only on your own phone", "It has no README"], "Most users in India are on budget phones and patchy networks."),
    ], []))
    return road, Z


if __name__ == "__main__":
    road, Z = build()
    road, quiz, n = finish(road, Z)
    write(ID, road, quiz)
    print(ID, "topics", n)
