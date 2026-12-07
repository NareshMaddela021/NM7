#!/usr/bin/env python3
"""Generator for the Game Developer learning path (roadmap + quiz). Run: python3 scripts/paths/game-developer.py"""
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

ID = "game-developer"


def build():
    S = []
    S.append(step(1, "C# for Unity", "4 weeks",
        ["Variables and types", "Conditions and loops", "Methods", "Classes and objects", "Lists and arrays", "Inheritance and interfaces", "Enums",
         "Visual Studio or Rider with Unity"],
        ["Delegates and events", "Coroutines vs async", "Generics", "Structs vs classes in games", "LINQ and when to avoid it in hot code"],
        ["Write small console programs first, then the same ideas inside Unity.", "Name things clearly: playerHealth, not ph."],
        ["Copying whole scripts from videos without understanding them.", "Putting all game code in one giant script."],
        ["A health and damage system with events", "An inventory built from a List of item classes"],
        [web("C# documentation (Microsoft Learn)", "https://learn.microsoft.com/en-us/dotnet/csharp/"), web("Unity Learn (free)", "https://learn.unity.com"),
         yt("Brackeys", "Brackeys"), yt("Code Monkey", "CodeMonkeyUnity"), yt("freeCodeCamp", "freecodecamp")],
        note="Unity is the most common engine for mobile and indie games, and it uses C#. Unreal and C++ come later in step 8."))
    S.append(step(2, "Maths and physics for games", "3 weeks",
        ["Coordinate systems (2D and 3D)", "Vectors and vector maths", "Distance and normalising", "Dot product", "Angles and trigonometry (sin, cos, atan2)",
         "Lerp and interpolation", "Delta time and frame rate"],
        ["Cross product", "Quaternions for rotation", "Matrices and transforms", "Easing curves", "Random numbers and noise"],
        ["Draw vectors on paper before writing the code.", "Use Gizmos in Unity to see your directions and ranges."],
        ["Moving objects by a fixed amount per frame without delta time.", "Avoiding maths; small games still need vectors every day."],
        ["An enemy that knows if the player is in front or behind", "A smooth camera that follows with easing"],
        [web("Khan Academy: linear algebra (free)", "https://www.khanacademy.org/math/linear-algebra"),
         yt("Freya Holmer", "Acegikmo"), yt("3Blue1Brown", "3blue1brown"), yt("Sebastian Lague", "SebastianLague")]))
    S.append(step(3, "Unity basics", "4 weeks",
        ["Unity Hub and installing Unity", "The Editor windows", "GameObjects and components", "Transform (position, rotation, scale)",
         "MonoBehaviour lifecycle (Awake, Start, Update)", "Prefabs", "Scenes and scene loading", "Inspector and SerializeField"],
        ["Tags and layers", "Package Manager", "Version control for Unity (Git LFS)", "Debugging with the Console and breakpoints"],
        ["Finish the official Unity Essentials pathway first.", "Make tiny games: one mechanic, one screen, one week."],
        ["Starting with a huge open-world dream game.", "Skipping version control until something breaks."],
        ["Changing scenes while keeping the score", "A prefab variant for a stronger enemy"],
        [web("Unity Learn: Unity Essentials", "https://learn.unity.com/pathway/unity-essentials"), web("Unity Manual", "https://docs.unity3d.com/Manual/index.html"),
         web("Unity Scripting API", "https://docs.unity3d.com/ScriptReference/"), yt("Unity", "unity"), yt("Brackeys", "Brackeys")],
        milestone="Game developer intern"))
    S.append(step(4, "Gameplay programming", "5 weeks",
        ["Input System", "Rigidbody and colliders", "Collisions and triggers", "Character movement and jumping", "Camera follow with Cinemachine",
         "Animator and animation states", "UI with Canvas and TextMeshPro", "Spawning and destroying objects"],
        ["Raycasting", "NavMesh AI pathfinding", "Object pooling", "Particle effects", "Game feel (screen shake and feedback)"],
        ["Make controls feel good before adding more content.", "Tune values in the Inspector while the game runs."],
        ["Moving Rigidbodies by changing the Transform directly.", "Calling GetComponent or Find every frame in Update."],
        ["Coyote time and jump buffering in a platformer", "Enemies that chase the player around walls"],
        [web("Unity Learn: Junior Programmer", "https://learn.unity.com/pathway/junior-programmer"), yt("Code Monkey", "CodeMonkeyUnity"), yt("Brackeys", "Brackeys"), yt("Game Maker's Toolkit", "GMTK")],
        milestone="Junior Game Developer, Unity Developer"))
    S.append(step(5, "Art, audio and level design", "3 weeks",
        ["Sprites and sprite sheets", "Tilemaps for 2D levels", "Importing 3D models (FBX)", "Materials and shaders basics", "Lighting basics",
         "Audio sources and mixers", "Level design basics"],
        ["Shader Graph", "Post-processing", "Blender basics for developers", "Playtesting and feedback", "Writing a short game design document"],
        ["Use free asset packs so you can focus on code and design.", "Watch people play without helping them."],
        ["Spending weeks on art before the game is fun.", "Using assets without checking their licence."],
        ["A level that teaches a mechanic without any text", "Footstep sounds that change on grass and stone"],
        [web("Kenney free game assets", "https://kenney.nl/assets"), web("Blender tutorials (official)", "https://www.blender.org/support/tutorials/"),
         yt("Blender Guru", "blenderguru"), yt("Game Maker's Toolkit", "GMTK"), yt("GDC", "Gdconf")]))
    S.append(step(6, "Game architecture and patterns", "3 weeks",
        ["Game states (menu, play, pause, game over)", "Finite state machines", "Singletons and their risks", "ScriptableObjects for data",
         "C# events for decoupling", "Saving and loading (PlayerPrefs, JSON)"],
        ["Component-based design", "Command pattern (undo and replays)", "Addressables and asset loading", "Unit tests with Unity Test Framework",
         "Git workflow in a game team"],
        ["Keep data (ScriptableObjects) apart from behaviour (MonoBehaviours).", "Refactor your last project once you learn a pattern."],
        ["A GameManager that knows about everything.", "Saving sensitive or paid data only on the device."],
        ["An enemy AI with Patrol, Chase and Attack states", "Save files that still load after a game update"],
        [web("Unity Manual", "https://docs.unity3d.com/Manual/index.html"),
         web("Game Programming Patterns (free online book)", "https://gameprogrammingpatterns.com"), yt("Code Monkey", "CodeMonkeyUnity"), yt("Unity", "unity")]))
    S.append(step(7, "Mobile games: performance and publishing", "4 weeks",
        ["Building for Android", "Touch input", "Screen sizes and safe areas", "Profiler basics", "Draw calls and batching",
         "Texture compression and build size", "Ads (rewarded and interstitial)", "In-app purchases", "Publishing on Google Play"],
        ["Analytics and retention (D1, D7)", "Remote config and live ops", "Optimising for low-end Android phones", "iOS builds and the App Store"],
        ["Test on a low-cost Android phone every week.", "Profile first, then optimise what the Profiler shows."],
        ["Showing ads so often that players leave.", "Guessing at performance problems without the Profiler."],
        ["A steady 60 FPS on a budget phone", "A rewarded ad that players actually like"],
        [web("Unity for Android", "https://docs.unity3d.com/Manual/android.html"), web("Unity Profiler manual", "https://docs.unity3d.com/Manual/Profiler.html"),
         web("Play Console Help", "https://support.google.com/googleplay/android-developer/"), yt("Unity", "unity"), yt("Code Monkey", "CodeMonkeyUnity")],
        milestone="Mobile Game Developer"))
    S.append(step(8, "Unreal Engine, C++ and multiplayer", "4 weeks",
        ["Unreal Engine editor basics", "Blueprints visual scripting", "C++ basics (pointers, references, classes)", "Unreal C++ classes (Actor, Pawn, Component)",
         "Multiplayer basics (client, server, host)", "Netcode for GameObjects"],
        ["Lag, latency and client-side prediction", "Godot as a free open-source engine", "Game jams", "PC publishing on Steam"],
        ["Learn Blueprints first, then move core logic to C++.", "Join a game jam to finish a game in a weekend."],
        ["Starting a big multiplayer game as your first project.", "Trusting the client in an online game."],
        ["Two players online with a host and a client", "A Blueprint door that opens with a key pickup"],
        [web("Unreal Engine documentation", "https://dev.epicgames.com/documentation/en-us/unreal-engine"),
         web("Unity Netcode for GameObjects docs", "https://docs-multiplayer.unity3d.com"), web("Godot documentation", "https://docs.godotengine.org"),
         web("learncpp.com (free C++ tutorial)", "https://www.learncpp.com"), yt("Unreal Engine", "UnrealEngine")]))
    projects = [
        {"id": "s9-2d-platformer", "title": "2D platformer",
         "brief": "Three levels with Tilemaps, tight jump controls, enemies, coins, checkpoints, a main menu and saved progress."},
        {"id": "s9-hyper-casual-mobile-game", "title": "Hyper-casual mobile game",
         "brief": "One-touch game for Android with rewarded ads in test mode, analytics events and a steady frame rate on a budget phone."},
        {"id": "s9-3d-top-down-shooter", "title": "3D top-down shooter",
         "brief": "NavMesh enemies, object pooling for bullets, Cinemachine camera, waves that get harder and a game-over screen."},
        {"id": "s9-gully-cricket-mini-game", "title": "Gully cricket mini-game",
         "brief": "A short Indian street-cricket game with batting timing, scoring and two-player play on one device or online with Netcode."},
    ]
    S.append(projects_step("8 weeks", "Game Developer (junior), Unity Developer",
        "A project ticks only when you add its GitHub link and a playable build or gameplay video link.", "Playable build or video link", projects,
        ["Put a 30-second gameplay video at the top of each README.", "Upload a playable build on itch.io or a WebGL page."],
        ["Tutorial games with only the art changed.", "Unfinished games with no menu or game-over screen."],
        ["A devlog of what you changed after playtesting", "A game made in a 48-hour game jam"],
        [web("itch.io game jams", "https://itch.io/jams"), web("Unity Learn", "https://learn.unity.com")]))
    S.append(interview_step("2 weeks", "Game idea -> Core loop -> Systems and architecture -> Performance -> Testing -> Release and live ops",
        ["C# and OOP basics", "Game maths (vectors and physics)", "Unity engine knowledge", "Gameplay coding task", "Game design discussion",
         "Showing and explaining your games"],
        ["Bring a playable build and walk through one system's code.", "Explain the Unity lifecycle and Update vs FixedUpdate clearly."],
        ["Saying you made a game when you followed one tutorial.", "Talking only about ideas, with nothing playable."],
        ["Explaining how you reached 60 FPS on a budget phone", "Talking about what playtesters taught you"]))
    road = {
        "id": ID, "title": "Game Developer",
        "line": "Make games for mobile, PC and consoles: C#, game maths, Unity, gameplay programming, art and audio, architecture, mobile performance and publishing, plus Unreal and C++ basics. 10 steps, {N} topics, practice questions in every step.",
        "motto": "Finish small games. A finished game teaches more than a dream game.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Student or new graduate who loves games", "time": "8-9 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in C#, C++ or another language", "time": "5-6 months", "quick": ["s1", "s2"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works as a developer, or makes games in another engine", "time": "3-4 months", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: few studios hire freshers without proof. Also apply for Unity Developer intern, Game Tester and Junior Gameplay Programmer roles, and keep playable builds ready to share.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Write clean C# for games", "Use vectors and game maths with confidence", "Build 2D and 3D games in Unity",
                   "Structure game code with states, events and data assets", "Optimise and publish mobile games", "Know the basics of Unreal, C++ and multiplayer"],
        "steps": S,
    }

    Z = []
    Z.append(quiz_step(1, "gcsharp", [
        Q("easy", "Which C# keyword declares a whole-number variable, like lives = 3?", "int", ["float", "string", "bool"], "float holds decimals like 2.5f."),
        Q("easy", "What is an enum good for in a game?", "A fixed set of named values, like Idle, Running and Jumping", ["Storing images", "Playing sounds", "Saving to disk"], "Enums make state code readable."),
        Q("medium", "What does this C# code print?", "3", ["2", "4", "1"], "3 - 1 = 2, then ++ makes it 3.",
          code="int lives = 3;\nlives -= 1;\nlives++;\nConsole.WriteLine(lives);", hand=True),
        Q("medium", "What does this C# code print?", "100", ["40", "10", "1000"], "10 + 20 + 30 + 40 = 100.",
          code="int score = 0;\nfor (int i = 1; i <= 4; i++)\n{\n    score += i * 10;\n}\nConsole.WriteLine(score);", hand=True),
        Q("easy", "A Unity script attached to a GameObject usually inherits from…", "MonoBehaviour", ["ScriptableObject", "Console", "Program"], "That gives you Start, Update and other callbacks."),
        Q("medium", "Why is Vector3 a struct and not a class in Unity?", "It is small value data; structs are copied by value and avoid garbage collection allocations",
          ["Structs can be null", "Classes cannot hold numbers", "Structs are only for UI"], "Lots of small allocations cause GC spikes."),
        Q("medium", "What does a C# event let you do in a game?", "Let one object announce something, like PlayerDied, and others react without direct references",
          ["Run code on another computer", "Save the game", "Draw sprites"], "Events keep systems loosely coupled."),
        Q("hard", "Why avoid LINQ queries inside Update() in a mobile game?", "They can allocate memory every frame and cause garbage collection stutters",
          ["LINQ does not work in Unity", "LINQ is only for databases", "Update() cannot call methods"], "Cache results or use simple loops in hot code."),
        Q("hard", "What does yield return new WaitForSeconds(2) do inside a Unity coroutine?", "Pauses that coroutine for 2 seconds without freezing the game",
          ["Freezes the whole game for 2 seconds", "Restarts the scene", "Waits 2 frames"], "Other scripts keep running meanwhile."),
        Q("easy", "Which collection grows as you add enemies at run time?", "List<Enemy>", ["const Enemy", "enum Enemy", "a fixed-size array literal only"], "Arrays have a fixed size once created."),
    ], ["Write 15 small C# console programs: a dice roller, a health and damage system, an inventory with a List and a high-score sorter.",
        "Model a small RPG with an abstract Character class, Player and Enemy subclasses and an IDamageable interface."]))
    Z.append(quiz_step(2, "gamemath", [
        Q("easy", "What is the length (magnitude) of the vector (3, 4)?", "5", ["7", "12", "25"], "sqrt(3*3 + 4*4) = sqrt(25) = 5.", verify="str(int(math.hypot(3, 4)))"),
        Q("easy", "What does normalising a vector do?", "Keeps its direction and makes its length 1", ["Makes it point up", "Sets it to zero", "Doubles its length"], "Use it for directions, then multiply by speed."),
        Q("medium", "What is the dot product of (1, 0) and (0, 1)?", "0", ["1", "-1", "2"], "1*0 + 0*1 = 0: the vectors are at 90 degrees.", verify="str(1*0 + 0*1)"),
        Q("medium", "A player moves at 5 units per second and deltaTime is 0.02. How far does it move this frame?", "0.1", ["5", "0.25", "2.5"], "distance = speed x time = 5 x 0.02.", verify="str(5 * 0.02)"),
        Q("medium", "Why multiply movement by Time.deltaTime?", "So speed stays the same at 30 FPS and at 60 FPS", ["To make the game slower", "To save memory", "Unity needs it to compile"], "Without it, faster devices move objects faster."),
        Q("easy", "What does Mathf.Lerp(0, 10, 0.5f) return?", "5", ["0.5", "10", "15"], "Halfway between 0 and 10.", verify="str(int(0 + (10 - 0) * 0.5))"),
        Q("medium", "The dot product of two normalised vectors is negative. What does that tell you?", "They point more than 90 degrees apart, for example the enemy is behind you",
          ["They are the same vector", "One of them is zero", "They are exactly parallel"], "Positive means in front, zero means to the side."),
        Q("hard", "Which function gives the angle to a target from dx and dy and handles all four quadrants?", "atan2(dy, dx)", ["atan(dy / dx)", "sin(dx)", "sqrt(dx * dx + dy * dy)"], "atan alone loses the quadrant and fails when dx is 0."),
        Q("hard", "Why do engines use quaternions for rotation instead of only Euler angles?", "They avoid gimbal lock and interpolate smoothly", ["They use less code to type", "They work only in 2D", "They make physics optional"], "The Inspector shows Euler angles for humans."),
        Q("easy", "In Unity's default 3D setup, which axis points up?", "Y", ["X", "Z", "W"], "Z is forward, X is right."),
    ], ["Write a script that turns an enemy to face the player using vectors and atan2, then moves it towards the player at a fixed speed.",
        "Build a homing missile and a smooth camera follow with Lerp, and compare how they feel at 30 and 60 FPS."]))
    Z.append(quiz_step(3, "unity", [
        Q("easy", "In Unity, every object in a scene is a…", "GameObject", ["Sprite", "Prefab only", "Scene"], "Components give GameObjects their behaviour."),
        Q("easy", "Which component stores position, rotation and scale?", "Transform", ["Rigidbody", "Collider", "Animator"], "Every GameObject has one."),
        Q("medium", "When a scene loads, which of these runs first on a script?", "Awake", ["Start", "Update", "LateUpdate"], "Awake, then OnEnable, then Start before the first Update."),
        Q("medium", "What is a prefab?", "A saved, reusable GameObject template; edits to it update every copy", ["A finished build", "A type of light", "A sound file"], "Use prefabs for enemies, bullets and pickups."),
        Q("medium", "What does [SerializeField] private float speed; do?", "Shows the private field in the Inspector so you can tune it", ["Makes the field public to all scripts", "Saves it to disk", "Makes it constant"], "Keep fields private and still editable."),
        Q("easy", "Which window lists every GameObject in the open scene?", "Hierarchy", ["Project", "Inspector", "Console"], "The Project window shows assets on disk."),
        Q("medium", "How often does Update() run?", "Once per frame", ["Once per second", "Only at start", "Only when you click"], "Frame times vary, so use deltaTime."),
        Q("hard", "Physics code that applies forces to a Rigidbody should usually go in…", "FixedUpdate()", ["Update()", "Awake()", "OnGUI()"], "FixedUpdate runs in step with the physics engine."),
        Q("hard", "Why use Git LFS in a Unity project?", "Large binary files like textures and audio are stored efficiently instead of bloating the repository",
          ["Unity cannot open Git projects without it", "It compiles C# faster", "It replaces the Package Manager"], "Also add a Unity .gitignore."),
        Q("easy", "What does SceneManager.LoadScene(\"Level2\") do?", "Loads the scene named Level2", ["Saves the scene", "Deletes Level2", "Builds the game"], "Add the scene to Build Settings first."),
    ], ["Build a roll-a-ball game: a player ball, collectibles, a score on screen and a win message, using prefabs.",
        "Add a main menu scene, a game scene and a game-over scene, and move between them with buttons."]))
    Z.append(quiz_step(4, "gameplay", [
        Q("easy", "Which component makes an object fall under gravity?", "Rigidbody", ["Transform", "MeshRenderer", "AudioSource"], "Use Rigidbody2D for 2D games."),
        Q("easy", "What does ticking Is Trigger on a collider do?", "It detects overlaps (OnTriggerEnter) but does not block movement", ["It makes the object invisible", "It deletes the object", "It adds gravity"], "Good for pickups and checkpoints."),
        Q("medium", "What does OnCollisionEnter need to fire?", "Colliders on both objects and a Rigidbody on at least one", ["Only a Transform", "An Animator", "A Canvas"], "Triggers have the same Rigidbody rule."),
        Q("medium", "What is Cinemachine used for?", "Smart cameras that follow, frame and shake without writing camera code", ["Recording videos", "Playing music", "Building levels"], "Virtual cameras can blend between shots."),
        Q("medium", "What is raycasting used for?", "Checking what a line from a point hits, like aiming or ground checks", ["Lighting the scene", "Loading scenes", "Compressing textures"], "Use a layer mask to ignore some objects."),
        Q("easy", "What is TextMeshPro used for?", "Sharp, flexible text in UI and in the game world", ["Physics", "Networking", "Saving data"], "It stays crisp at any size."),
        Q("medium", "What does an Animator Controller hold?", "Animation states and transitions driven by parameters like Speed or IsJumping", ["Sound effects", "Level layouts", "Save files"], "Scripts set the parameters."),
        Q("hard", "Bullets are created and destroyed hundreds of times a second and the game stutters. What helps most?", "Object pooling: reuse disabled bullets instead of Instantiate and Destroy",
          ["Bigger bullet sprites", "More Update methods", "Lower music volume"], "Fewer allocations, fewer garbage collection spikes."),
        Q("hard", "How do you make a 3D enemy walk around walls to reach the player?", "Bake a NavMesh and move the enemy with a NavMeshAgent", ["Move it in a straight line with Transform", "Use a Canvas", "Turn off its collider"], "The agent finds a path for you."),
        Q("easy", "Particle systems are good for…", "effects like fire, smoke, sparks and dust", ["saving games", "reading input", "loading scenes"], "Keep particle counts low on mobile."),
    ], ["Build a 2D platformer level with running, jumping, a ground check, coins, a patrolling enemy and a health bar.",
        "Add object pooling for projectiles, a Cinemachine camera with screen shake on hit, and particle effects."]))
    Z.append(quiz_step(5, "art", [
        Q("easy", "What is a sprite sheet?", "One image that holds many sprites or animation frames", ["A list of scripts", "A level map", "A sound file"], "Fewer textures can also mean fewer draw calls."),
        Q("easy", "What do Tilemaps help you do?", "Paint 2D levels quickly from a grid of tiles", ["Write C# faster", "Record audio", "Publish games"], "Add a Tilemap Collider for solid ground."),
        Q("medium", "FBX is a common file format for…", "3D models and animations", ["Music", "Save files", "Fonts"], "Export from Blender and import into Unity."),
        Q("medium", "What does a material decide in Unity?", "How a surface looks, using a shader and its settings like colour and texture", ["How heavy an object is", "How loud a sound is", "Which scene loads"], "Many objects can share one material."),
        Q("medium", "Why is baked lighting good for mobile games?", "Lighting is worked out ahead of time into lightmaps, so it is cheap while playing", ["It makes lights move", "It removes all shadows", "It needs no textures"], "Use real-time lights sparingly."),
        Q("easy", "What does an AudioMixer let you do?", "Group sounds like music and effects and control their volume, for example from a settings menu", ["Draw sprites", "Write shaders", "Save scores"], "Expose volume parameters to scripts."),
        Q("medium", "What does playtesting mean?", "Watching real players try your game and noting where they get stuck or bored", ["Testing only on your own PC", "Reading reviews after launch", "Running unit tests"], "Watch silently; do not explain."),
        Q("hard", "What does Shader Graph let you do?", "Build shaders visually with nodes, without writing shader code", ["Draw 2D art", "Edit audio", "Profile memory"], "Good for water, dissolve and glow effects."),
        Q("hard", "Players fail in the first minute of your game. A good level design fix is…", "teach one mechanic at a time in a safe space before adding danger",
          ["add more enemies", "remove the tutorial", "make the screen darker"], "Introduce, practise, then test."),
        Q("easy", "Which free tool do many developers use to make or fix 3D models?", "Blender", ["Postman", "Excel", "Notepad"], "Learn basic edits and exporting."),
    ], ["Build a 2D level with a Tilemap, an animated character from a sprite sheet, background music and sound effects through an AudioMixer.",
        "Run a playtest with 5 friends, write down 10 problems you saw and fix the top 3."]))
    Z.append(quiz_step(6, "arch", [
        Q("easy", "An enemy's finite state machine might have which states?", "Patrol, Chase and Attack", ["Red, Green and Blue", "Save, Load and Quit", "Awake, Start and Update"], "Each state has its own logic and exits."),
        Q("easy", "What are ScriptableObjects useful for?", "Shared data assets like weapon stats or level settings, edited in the Inspector", ["Physics", "Networking", "Particle effects"], "Designers can tune data without code changes."),
        Q("medium", "What is a common problem with too many singletons?", "Hidden dependencies that make code hard to test and change", ["They use too much disk", "They stop the game from building", "They cannot hold data"], "Use them for a few true managers only."),
        Q("medium", "What is PlayerPrefs fine for?", "Small settings like volume; not big or sensitive save data", ["Large save files", "Purchase records", "Online leaderboards"], "Use JSON files or a server for real saves."),
        Q("medium", "What does JsonUtility help with when saving progress?", "Turning a serialisable class into text you can write to a file and read back", ["Drawing the UI", "Compressing textures", "Running physics"], "Save to Application.persistentDataPath."),
        Q("easy", "Which line is a common way to pause gameplay in Unity?", "Time.timeScale = 0;", ["Application.Quit();", "Destroy(gameObject);", "Debug.Log(\"pause\");"], "UI can still run with unscaled time."),
        Q("medium", "What does the command pattern help with?", "Undo, replays and remapping input by wrapping actions as objects", ["Faster rendering", "Smaller builds", "Loading textures"], "Each command knows how to do and undo itself."),
        Q("hard", "Why use an event like OnScoreChanged instead of the UI checking the score every frame?", "The UI updates only when needed and systems stay decoupled",
          ["Events make scores bigger", "Update() cannot read numbers", "UI cannot run every frame"], "Less work and cleaner code."),
        Q("hard", "How do Addressables help a mobile game?", "They load assets on demand, even from a server, cutting install size and memory", ["They add multiplayer", "They write C# for you", "They remove the need for scenes"], "Load what the current level needs."),
        Q("easy", "What does the Unity Test Framework let you do?", "Write automated tests for game code in edit mode and play mode", ["Design levels", "Compose music", "Publish to stores"], "Test damage, scoring and save logic."),
    ], ["Refactor your platformer: a GameManager state machine (Menu, Playing, Paused, GameOver), ScriptableObjects for enemy stats, and events for score and health.",
        "Save and load level, coins and settings to a JSON file, and write 5 tests with Unity Test Framework."]))
    Z.append(quiz_step(7, "mobilegame", [
        Q("easy", "What does Unity's Profiler help you see?", "What uses CPU, GPU and memory each frame", ["Player reviews", "Your source code history", "Store downloads"], "Profile on a real device for true numbers."),
        Q("easy", "What is a rewarded ad?", "An ad the player chooses to watch for a reward, like an extra life", ["An ad that plays every 10 seconds", "A banner that never closes", "A paid app"], "Players accept ads they choose."),
        Q("medium", "Too many draw calls are hurting performance. What helps?", "Batching: share materials and use sprite atlases so objects draw together", ["Add more lights", "Use bigger textures", "Call Update more often"], "Check the Frame Debugger to count them."),
        Q("medium", "Why do safe areas matter on phones?", "Notches and rounded corners can hide UI", ["They save battery", "They make text bigger", "They stop ads"], "Keep buttons inside Screen.safeArea."),
        Q("medium", "What does D1 retention of 35% mean?", "35% of new players came back the day after installing", ["35% of players paid", "The game crashed for 35%", "35% finished level 1"], "D1, D7 and D30 show if a game keeps players."),
        Q("easy", "What does remote config let you do?", "Change values like difficulty or rewards from a server without a new build", ["Write code on the phone", "Draw sprites", "Record audio"], "Good for tuning and events."),
        Q("medium", "What does texture compression such as ASTC or ETC2 do on Android?", "Cuts memory use and build size with a small loss in quality", ["Makes textures bigger", "Adds animations", "Turns 2D into 3D"], "Pick formats your target phones support."),
        Q("hard", "Your game runs at 20 FPS on a low-end phone. What should you do first?", "Profile on that phone to find the real bottleneck before changing code",
          ["Rewrite everything in C++", "Remove all sounds", "Lower the price"], "Fix what the data shows, not what you guess."),
        Q("hard", "Why check in-app purchases with test accounts and server-side receipt checks?", "To make sure purchases work and cannot be faked by modified game clients",
          ["To show more ads", "To make the game load faster", "Stores do not allow purchases otherwise"], "Never trust the client for paid items."),
        Q("easy", "How can a Unity game read touch input?", "Through Input.touches or the Input System's touch support", ["Only with OnMouseOver", "With Console.ReadLine", "With PlayerPrefs"], "Test with real fingers on a real phone."),
    ], ["Build your game for Android, test it on a low-cost phone and use the Profiler to reach a steady 30 or 60 FPS.",
        "Add rewarded ads in test mode and analytics events (level start, complete, fail), then publish to Play Console internal testing."]))
    Z.append(quiz_step(8, "unreal", [
        Q("easy", "What are Blueprints in Unreal Engine?", "Visual scripting with nodes", ["3D models", "Sound files", "Level lighting only"], "Many games mix Blueprints and C++."),
        Q("easy", "Which language does Unreal Engine use for game code?", "C++", ["C#", "Dart", "PHP"], "Blueprints sit on top of the C++ classes."),
        Q("medium", "What does this C++ code print?", "9", ["5", "The address of a", "Error"], "p points to a, so *p = 9 changes a.",
          code="int a = 5;\nint* p = &a;\n*p = 9;\nstd::cout << a;", lang="cpp"),
        Q("medium", "What is an Actor in Unreal Engine?", "Any object that can be placed in a level", ["Only the player character", "A sound effect", "A material"], "Pawns and Characters are kinds of Actors."),
        Q("medium", "In multiplayer, what does an authoritative server mean?", "The server decides the true game state; clients send their input", ["Every client decides its own score", "There is no server", "The fastest player decides"], "This stops most cheating."),
        Q("easy", "What is Godot?", "A free, open-source game engine", ["A paid art tool", "A phone brand", "A C++ compiler"], "It uses GDScript and also supports C#."),
        Q("medium", "What does client-side prediction do?", "Moves the player instantly on their own screen and corrects it when the server replies", ["Guesses the winner", "Predicts crashes", "Downloads levels early"], "It hides network delay."),
        Q("hard", "What does this C++ program print?", "150", ["100", "50", "Error"], "int& passes s by reference, so the function changes s itself.",
          code="void addBonus(int& score) { score += 50; }\n\nint main() {\n    int s = 100;\n    addBonus(s);\n    std::cout << s;\n}", lang="cpp"),
        Q("hard", "Why do Unreal teams often use Blueprints and C++ together?", "C++ for core systems and speed, Blueprints for quick design changes", ["Blueprints cannot run in builds", "C++ cannot make games", "It is required by consoles"], "Expose C++ functions to Blueprints."),
        Q("easy", "What is a game jam?", "An event where you make a game on a theme in a fixed time, like 48 hours", ["A music festival", "A gaming chair", "A type of bug"], "Great for finishing games and meeting teams."),
    ], ["Make a small Unreal Engine level with Blueprints: a door that opens after a key pickup and a simple timer on screen.",
        "Add two-player online play to a small Unity game with Netcode for GameObjects (host and client on one PC)."]))
    Z.append(quiz_step(9, "proj", [
        Q("easy", "What makes a game project stand out?", "A playable build or gameplay video, a finished loop with menus, and clean code on GitHub", ["Only concept art", "A huge unfinished game", "A tutorial copy"], "Studios want to play it."),
        Q("medium", "Which description of a game project is strongest?", "Built a 2D platformer in Unity with 3 levels, pooled enemies and JSON saves; 60 FPS on a budget phone; playable on itch.io",
          ["Made a game in Unity", "Know C# and Unity", "Played many games"], "Specific, measured and checkable."),
        Q("easy", "A game project README should include…", "A gameplay GIF or video, controls, features, how to build it and the play link",
          ["Only the game name", "Your store account password", "Nothing; the game explains itself"], "Make it easy to try in a minute."),
        Q("medium", "An interviewer asks why you used a state machine for your enemy. A good answer…", "explains the problem it solved and how it made adding a new state easy",
          ["says every game has one", "says the video used it", "avoids the question"], "Show you understood the design."),
        Q("medium", "Before sharing your game's link, what should you check?", "It runs smoothly on a budget phone or a normal PC and has no game-breaking bugs",
          ["It runs only in the Unity Editor", "It has no menu", "It needs your PC to run"], "First impressions matter."),
    ], []))
    return road, Z


if __name__ == "__main__":
    road, Z = build()
    road, quiz, n = finish(road, Z)
    write(ID, road, quiz)
    print(ID, "topics", n)
