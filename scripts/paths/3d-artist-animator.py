#!/usr/bin/env python3
"""3D Artist / Animator: writes the roadmap and quiz JSON.

python3 scripts/paths/3d-artist-animator.py            write both files
python3 scripts/paths/3d-artist-animator.py --verify   also recompute every number question (exact fractions where money or percent is involved)
"""

import json
import re
import sys
from fractions import Fraction as F  # noqa: F401 - used inside the chk expressions
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, gs):
    return [{"label": label, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in topics]} for label, topics in gs]


def step(n, title, time, gs, tips, resources, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, gs), "tips": tips, "resources": resources,
            "id": f"s{n}", "milestone": milestone, "note": note}


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}


def projects_step(time, milestone, note, demo_label, projects, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo_label,
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


def P(pid, title, brief):
    return {"id": f"s9-{pid}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=(python expression, expected text in the correct option))
def Q(level, q, correct, wrong, why, chk=None):
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, chk=chk)

ROLE = "3d-artist-animator"

# ---------------------------------------------------------------- roadmap

BLENDER = web("Blender manual (official)", "https://docs.blender.org/manual/en/latest/")
BSTUDIO = web("Blender Studio (training and open films)", "https://studio.blender.org/")
SUBSTANCE = web("Adobe Substance 3D Painter docs", "https://helpx.adobe.com/substance-3d-painter/home.html")
UNREAL = web("Unreal Engine learning (Epic, free)", "https://dev.epicgames.com/community/unreal-engine/learning")

S = []
S.append(step(1, "Art fundamentals for 3D", "2-3 weeks",
    [("Core", ["Form, shape and silhouette", "Anatomy and proportion basics", "Perspective", "Light, shadow and value", "Colour theory for 3D",
               "Reference gathering and moodboards", "Sketching for 3D"]),
     ("Advanced", ["Composition and camera framing", "Gesture drawing for animators", "Indian art and culture as reference"])],
    tips(["Draw for 15 minutes a day: simple forms, hands and people at a railway station or market.", "Collect references before every model; guessing shows."],
         ["Skipping fundamentals and hoping software will fix weak shapes.", "Using one blurry image as your only reference."],
         ["A character that reads clearly as a black silhouette", "A scene lit to tell the time of day without a clock"]),
    [BSTUDIO, web("Proko (anatomy and figure drawing)", "https://www.proko.com/"), yt("Blender Guru", "blenderguru"), yt("FlippedNormals", "FlippedNormals")],
    note="Blender is free and runs on most laptops, so you can start today. Strong art basics are what make reels stand out."))
S.append(step(2, "Blender basics", "2-3 weeks",
    [("Core", ["Interface and navigation", "Object mode, edit mode and other modes", "Transform tools and pivots", "Modifiers (mirror, array, subdivision, bevel)",
               "Collections and scene organisation", "Saving, versions and file structure", "Blender and Maya: where studios use each"]),
     ("Advanced", ["Useful add-ons", "Keyboard shortcuts for speed", "Python scripting overview"])],
    tips(["Follow one complete beginner series end to end before jumping between tutorials.", "Learn the shortcuts (G, R, S, Tab, Ctrl+A) in the first week."],
         ["Tutorial hopping without finishing anything.", "Never saving versions; one crash can cost a day."],
         ["Modelling a full room in your first month", "Knowing enough Maya to work in a studio that uses it"]),
    [BLENDER, BSTUDIO, yt("Blender", "BlenderOfficial"), yt("Grant Abbitt", "grabbitt"), yt("Blender Guru", "blenderguru")]))
S.append(step(3, "3D modelling", "3-4 weeks",
    [("Core", ["Topology and edge loops", "Quads, tris and n-gons", "Hard-surface modelling", "Organic modelling", "Sculpting basics", "Retopology", "Polycount budgets"]),
     ("Advanced", ["Booleans and clean-up", "Kitbashing", "Modelling from blueprints and references", "Maya modelling basics"])],
    tips(["Block out big shapes first; add detail only when the silhouette works.", "Keep clean quad topology on anything that will bend or be animated."],
         ["Adding tiny details to a model with wrong proportions.", "Messy n-gons on character faces."],
         ["An auto-rickshaw or street cart modelled from real photos", "A clean retopology of your own sculpt"]),
    [BLENDER, yt("Grant Abbitt", "grabbitt"), yt("Ryan King Art", "RyanKingArt"), yt("CG Cookie", "cgcookie"), yt("FlippedNormals", "FlippedNormals")],
    milestone="3D Modeller (junior)"))
S.append(step(4, "UVs, texturing and materials", "3 weeks",
    [("Core", ["UV unwrapping and seams", "Texel density", "PBR materials (base colour, roughness, metallic, normal)", "Shader nodes in Blender",
               "Baking normal and AO maps", "Substance 3D Painter basics", "Texture resolution and formats"]),
     ("Advanced", ["Procedural textures", "UDIMs", "Trim sheets and tileable textures"])],
    tips(["Keep texel density consistent so no part looks blurrier than the rest.", "Add wear where real objects get touched, scratched or dusty."],
         ["Stretched UVs and visible seams on the front of a model.", "Perfectly clean textures that look fake."],
         ["A rusty, painted metal prop that tells a story", "Baking a high-poly sculpt onto a game-ready mesh"]),
    [BLENDER, SUBSTANCE, web("Poly Haven (free textures and HDRIs)", "https://polyhaven.com/"), yt("Ryan King Art", "RyanKingArt"), yt("CG Boost", "CGBoost")]))
S.append(step(5, "Lighting and rendering", "2-3 weeks",
    [("Core", ["Three-point lighting", "HDRI lighting", "Cycles vs Eevee", "Samples, noise and denoising", "Camera settings (focal length, depth of field)",
               "Render passes and compositing", "Colour management (Filmic, AgX)"]),
     ("Advanced", ["Render time planning and render farms", "Look development", "Product visualisation lighting"])],
    tips(["Light in grey (clay) first; if it looks good without textures, it will look great with them.", "Plan render time before you promise a deadline."],
         ["Cranking samples to the maximum instead of using denoising.", "Rendering a final animation without a quick low-quality test first."],
         ["A photoreal product shot of a pressure cooker or phone", "A night street scene lit with warm shop lights"]),
    [BLENDER, web("Poly Haven HDRIs", "https://polyhaven.com/hdris"), yt("Blender Guru", "blenderguru"), yt("Polyfjord", "Polyfjord")]))
S.append(step(6, "Rigging and animation", "4 weeks",
    [("Core", ["12 principles of animation", "Keyframes and the graph editor", "Bouncing ball and pendulum", "Walk cycle", "Armatures and bones", "Weight painting", "IK and FK"]),
     ("Advanced", ["Facial animation and lip sync", "Mixamo and motion capture clean-up", "Acting and body mechanics", "Animation in Maya (overview)"])],
    tips(["Animate the bouncing ball until it feels heavy; then do it again with a bowling ball and a balloon.", "Film yourself acting the shot and use it as reference."],
         ["Starting with a full dialogue scene before you can animate a walk.", "Leaving default linear or overly smooth curves everywhere."],
         ["A walk that shows the character's mood", "A 10-second lip-sync shot with clear acting"]),
    [BLENDER, web("Mixamo (free rigs and motion)", "https://www.mixamo.com/"), yt("Alan Becker Tutorials", "AlanBeckerTutorials"), yt("CG Cookie", "cgcookie"),
     yt("Default Cube", "DefaultCube")],
    milestone="Junior 3D Animator"))
S.append(step(7, "Game assets, VFX and real-time", "3 weeks",
    [("Core", ["Game-ready asset workflow", "LODs and polycount limits", "Exporting FBX and glTF", "Unreal Engine and Unity import basics",
               "Simulation basics (cloth, rigid body, smoke)", "Geometry nodes basics", "Compositing and VFX integration"]),
     ("Advanced", ["Camera tracking", "Houdini (overview)", "Real-time scenes for virtual production"])],
    tips(["Check every asset inside the engine, not only in Blender.", "Keep simulations small and fast while testing, then raise quality."],
         ["Wrong scale and pivots that make assets useless in the engine.", "Huge 8K textures on small props."],
         ["An asset that drops into Unreal with correct scale, materials and LODs", "A 3D object tracked into your own phone footage"]),
    [UNREAL, web("Unity Learn (free)", "https://learn.unity.com/"), web("SideFX Houdini: learn", "https://www.sidefx.com/learn/"), yt("Unreal Engine", "UnrealEngine"),
     yt("Default Cube", "DefaultCube")]))
S.append(step(8, "Studio pipeline and work", "2 weeks",
    [("Core", ["Studio pipeline from modelling to compositing", "Departments and roles in animation and VFX", "Naming conventions and versions", "Reviews and dailies",
               "Asset briefs and reference sheets", "Freelance quotes in rupees"]),
     ("Advanced", ["Production tracking tools", "Render and deadline planning", "AI tools in 3D and their limits"])],
    tips(["Name files the studio way from day one: asset, part, version.", "Take notes in dailies and reply with the fixed version, notes ticked off."],
         ["Arguing with every note in a review.", "Promising delivery dates without checking render time."],
         ["Turning around supervisor notes the same day", "A freelance quote that covers revisions and render costs"]),
    [BSTUDIO, web("ArtStation (3D artist portfolios)", "https://www.artstation.com/"), yt("FlippedNormals", "FlippedNormals")],
    milestone="3D Artist, 3D Animator"))

PROJECTS = [
    P("game-ready-prop", "Game-ready prop",
      "An Indian street food cart or auto-rickshaw: low-poly model under a set triangle budget, baked normals, PBR textures and LODs, imported into Unreal or Unity."),
    P("character-model", "Stylised character model",
      "Sculpt, retopologise, unwrap and texture a stylised character, then render a turntable with clay and final passes."),
    P("animation-shot", "Animation shot",
      "A walk cycle plus a 10-second acting shot with lip sync on a free rig, with your reference video shown side by side."),
    P("product-viz", "Product visualisation",
      "A photoreal 10-second product animation (a pressure cooker, phone or sneaker) with studio lighting and a final still for an ad."),
]
S.append(projects_step("6-8 weeks", "3D Artist (junior), Junior Animator, 3D Generalist",
    "A project ticks only when you add its project files link and a render, turntable or showreel link.", "Showreel or ArtStation link", PROJECTS,
    tips(["Make a 60-90 second showreel with your best work first, and wireframes or breakdowns for each piece.", "Specialise your reel for the job: modelling, animation or lighting."],
         ["Reels padded with tutorial copies like the default donut.", "Shots with no wireframe or breakdown, so nobody can tell what you did."],
         ["A breakdown showing clay, wireframe, textures and final", "One asset taken all the way into a game engine"]),
    [web("ArtStation", "https://www.artstation.com/"), BSTUDIO]))
S.append(interview_step("1-2 weeks", "Brief and reference -> Blockout -> Detail -> Textures and look -> Lighting and render -> Review and polish",
    ["Showreel review", "Art test (model, texture or animate in a time limit)", "Software questions (Blender, Maya, Substance)", "Technical questions: topology, UVs and rendering",
     "Pipeline and feedback scenarios", "Explaining your breakdowns"],
    tips(["Practise a timed art test: a prop from reference in 6-8 hours, with a breakdown.", "Explain one reel piece with the framework, including problems you solved."],
         ["Claiming studio pipeline experience you don't have.", "Getting defensive when your reel is critiqued."],
         ["Explaining how you hit a polycount or render-time limit", "Showing how you used reference for an animation"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "3D Artist / Animator",
    "line": f"Make 3D models and animation for games, films and ads: art basics, Blender, modelling, texturing, lighting and rendering, rigging and animation, game assets and VFX, and studio pipelines. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Strong basics, clean topology, honest breakdowns.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Student or graduate who likes art, games or films; animation, BFA or any degree", "time": "7-9 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already works in design, video or junior 3D roles", "time": "5-6 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already models or animates in Blender or Maya for work", "time": "2-3 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip: studios hire on the strength of your showreel, often after an art test. Freshers should also apply for 3D Generalist trainee, Junior Modeller, Texturing Artist and Rotoscopy or Paint artist roles in animation and VFX studios.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Model clean hard-surface and organic assets", "Unwrap, texture and bake PBR materials", "Light and render scenes in Cycles and Eevee",
               "Rig and animate characters with the 12 principles", "Make game-ready assets that work in Unreal or Unity", "Work in a studio pipeline with reviews and versions"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("tdart", [
    Q("easy", "In character design, silhouette means...", "the solid outline shape, which should read clearly even as a black shape",
      ["the character's backstory", "the texture on the clothes", "the camera's lens"], "Clear silhouettes read instantly in games and films."),
    Q("easy", "In art, value means...", "how light or dark something is", ["how much the artwork costs", "how saturated a colour is", "the size of the canvas"],
      "Good value contrast makes forms readable."),
    Q("easy", "Why collect reference images before modelling?", "Real references give correct shapes, proportions and details", ["They replace the need to model",
      "Studios ban working without them", "They make renders faster"], "Guessing shows in the final model."),
    Q("easy", "A realistic adult figure is commonly drawn about how many heads tall?", "7.5 to 8 heads", ["3 heads", "5 heads", "12 heads"],
      "Stylised characters change these proportions on purpose."),
    Q("medium", "The dark shape an object throws onto the floor is the...", "cast shadow", ["core shadow", "highlight", "reflected light"],
      "The core shadow is the darkest part on the object itself."),
    Q("medium", "In two-point perspective, vertical lines...", "stay vertical, while horizontal edges go to two vanishing points",
      ["meet at one vanishing point", "curve towards the horizon", "disappear"], "Three-point perspective adds a vertical vanishing point."),
    Q("medium", "Why do animators practise gesture drawing?", "It captures movement and the line of action quickly", ["It makes textures sharper",
      "It replaces rigging", "It speeds up rendering"], "Strong poses start with a clear line of action."),
    Q("medium", "Warm key light with cool shadows in a scene...", "creates natural colour contrast, like sunlight with blue sky fill",
      ["always looks wrong", "only works in black and white", "removes all shadows"], "Colour temperature contrast adds depth."),
    Q("hard", "A character reads poorly in a fast action shot. Which fix helps most?", "Strengthen the pose's silhouette and line of action so it reads instantly",
      ["Add more texture detail", "Increase render samples", "Add more lights"], "Readable poses matter more than detail at speed."),
    Q("hard", "You are designing a game asset based on a festival tradition or deity. What should you take care of?",
      "Research it properly, use respectful references and check with people who know the culture", ["Copy the first image you find",
      "Change it randomly so nobody notices", "Avoid references entirely"], "Respect and accuracy avoid offending players."),
])
QS["s2"] = ("tdblender", [
    Q("easy", "In Blender, which key switches between Object Mode and Edit Mode?", "Tab", ["Shift", "F12", "Esc"], "Tab toggles edit mode for the selected object."),
    Q("easy", "Which modifier lets you model only one half of a symmetrical object?", "Mirror", ["Array", "Decimate", "Wireframe"],
      "Mirror copies your edits to the other side."),
    Q("easy", "What does F12 do in Blender?", "Renders the current frame", ["Saves the file", "Deletes the object", "Opens the shader editor"],
      "Ctrl+F12 renders the animation."),
    Q("easy", "Collections in Blender are used to...", "group objects so you can hide, show or render them together", ["store textures online",
      "animate cameras", "unwrap UVs"], "Organised scenes are easier to hand over."),
    Q("medium", "The Subdivision Surface modifier...", "smooths a mesh by splitting faces, leaving the original cage editable until you apply it",
      ["reduces polygons", "adds random noise", "creates UVs automatically"], "It is non-destructive while it stays in the stack."),
    Q("medium", "Why keep modifiers live instead of applying them early?", "You can still change their settings later", ["Applied modifiers render faster always",
      "Blender deletes live modifiers on save", "Live modifiers can't be exported"], "Non-destructive work keeps options open."),
    Q("medium", "In Blender, G, R and S do what?", "Move, rotate and scale", ["Group, render and save", "Grid, rig and sculpt", "Glow, reflect and shade"],
      "Add X, Y or Z to lock an axis."),
    Q("medium", "Many studios use Maya for animation. Why can it still make sense to learn Blender first?",
      "It's free, covers the whole pipeline, and the core skills carry over to Maya", ["Studios never use Maya", "Blender files open in every app",
      "Maya can't animate"], "Learn concepts, then pick up the studio's tool."),
    Q("hard", "A scaled object gives uneven bevels and odd modifier results. What should you usually do?", "Apply the scale (Ctrl+A, Scale) so it reads 1, 1, 1",
      ["Add more subdivisions", "Delete the modifier stack", "Rotate it 90 degrees"], "Many tools assume unit scale."),
    Q("hard", "Blender has a Python API. Which is a sensible first script for an artist?", "Batch-renaming or batch-exporting many objects",
      ["Rewriting Blender's renderer", "Writing a new operating system", "Replacing all modelling with code"], "Automate repetitive tasks first."),
])
QS["s3"] = ("tdmodel", [
    Q("easy", "Good topology for an animated character is mostly made of...", "quads with clean edge loops", ["random triangles", "n-gons with many sides",
      "overlapping faces"], "Quads deform and subdivide predictably."),
    Q("easy", "Retopology means...", "building a clean, lower-poly mesh over a detailed sculpt", ["painting textures", "rigging bones", "rendering in Cycles"],
      "The clean mesh is used for UVs, rigging and games."),
    Q("easy", "Hard-surface modelling is used for...", "man-made objects like vehicles, gadgets and furniture", ["faces and muscles", "hair only", "liquids"],
      "Organic modelling covers characters and creatures."),
    Q("easy", "Digital sculpting is mainly used for...", "organic detail like faces, muscles and cloth folds", ["exporting FBX", "setting up lights",
      "editing video"], "Blender sculpt mode and ZBrush are common tools."),
    Q("medium", "A 3,000-quad model is sent to a game engine. About how many triangles is that?", "6,000", ["3,000", "1,500", "12,000"],
      "Each quad splits into 2 triangles.", chk=("3000 * 2", "6000")),
    Q("medium", "A 500-quad base mesh gets Subdivision Surface level 2. How many quads does it have?", "8,000", ["1,000", "2,000", "4,000"],
      "Each level multiplies quads by 4: 500 x 4 x 4.", chk=("500 * 4 ** 2", "8000")),
    Q("medium", "Why do edge loops around the eyes and mouth matter?", "They let the face deform cleanly when animated", ["They make textures brighter",
      "They reduce file size", "They are needed for rendering"], "Loops follow the muscles."),
    Q("medium", "Why are n-gons (faces with more than 4 sides) risky?", "They can shade badly and break when subdivided or deformed",
      ["They can't be coloured", "Blender deletes them", "They double render time always"], "Fine on flat, static parts; avoid on deforming areas."),
    Q("hard", "A boolean cut leaves long thin triangles and shading artefacts. What helps?",
      "Clean the topology, add support loops, or use bevels with weighted normals", ["Increase render samples", "Add a brighter light",
      "Scale the object up"], "Shading follows the topology."),
    Q("hard", "A mobile game wants a prop under 2,000 triangles; yours has 9,000. What do you do first?",
      "Remove hidden faces and unneeded loops, and move small details into a baked normal map", ["Send it anyway", "Decimate to 10% and ignore the shading",
      "Delete half the model"], "Keep the silhouette; bake the detail."),
])
QS["s4"] = ("tdtexture", [
    Q("easy", "UV unwrapping means...", "flattening a 3D surface into 2D so a texture can be applied", ["rotating the model", "adding bones", "rendering the scene"],
      "Like cutting and flattening a cardboard box."),
    Q("easy", "In PBR materials, the roughness map controls...", "how sharp or blurry the reflections are", ["the object's size", "the polygon count",
      "the animation speed"], "Low roughness looks glossy; high looks matte."),
    Q("easy", "A normal map...", "fakes small surface detail by changing how light hits the surface, without extra polygons", ["adds real geometry",
      "sets the base colour", "controls transparency only"], "Game assets rely on normal maps."),
    Q("easy", "Substance 3D Painter is used for...", "painting textures directly on 3D models", ["rigging characters", "editing videos", "modelling buildings"],
      "It exports PBR maps for engines and renderers."),
    Q("medium", "A 2048 px texture covers a 2 m wide wall. What is the texel density?", "1024 px per metre", ["2048 px per metre", "512 px per metre", "4096 px per metre"],
      "2048 / 2 = 1024.", chk=("F(2048, 2)", "1024")),
    Q("medium", "Where should UV seams usually go?", "Where they are hidden, like under arms or along natural edges", ["Across the middle of the face",
      "On the front of a logo", "Anywhere; seams never show"], "Hide seams where the camera rarely looks."),
    Q("medium", "Metallic map values in PBR are usually...", "0 for non-metals or 1 for metals, with few values in between", ["always 0.5", "random noise",
      "the same as the roughness map"], "In-between values are for dirt or transitions."),
    Q("medium", "Baking, in texturing, means...", "transferring detail like normals and AO from a high-poly model onto a low-poly model's textures",
      ["cooking the render longer", "merging all objects", "deleting UVs"], "Baking gives detail at a low polycount."),
    Q("hard", "An uncompressed 4096 x 4096 RGBA texture at 8 bits per channel uses about how much memory?", "64 MB", ["16 MB", "32 MB", "256 MB"],
      "4096 x 4096 pixels x 4 bytes = 67,108,864 bytes = 64 MiB.", chk=("F(4096 * 4096 * 4, 1024 * 1024)", "64")),
    Q("hard", "A long wall in a game level looks blurry and repetitive. What do environment artists often use?",
      "Tileable textures and trim sheets, with decals to break up repetition", ["One giant 16K texture", "No textures at all",
      "A new unique model for every metre"], "Reuse smartly, then add variation."),
])
QS["s5"] = ("tdrender", [
    Q("easy", "Three-point lighting uses...", "a key light, a fill light and a rim (back) light", ["three cameras", "three HDRIs", "three render engines"],
      "A classic start for products and characters."),
    Q("easy", "An HDRI is used to...", "light a scene with a 360-degree photo of a real place", ["add bones to a model", "compress textures", "edit audio"],
      "HDRIs give natural light and reflections."),
    Q("easy", "Which Blender render engine is a path tracer for realistic light?", "Cycles", ["Eevee", "Workbench", "Grease Pencil"],
      "Eevee is a real-time engine."),
    Q("easy", "Denoising...", "removes render noise so you can use fewer samples", ["adds film grain", "reduces polygons", "mutes the audio"],
      "OpenImageDenoise and OptiX are common denoisers."),
    Q("medium", "Compared with a 24 mm lens, an 85 mm lens...", "flattens perspective and is flattering for portraits", ["shows a much wider view",
      "makes close objects look huge", "removes depth of field"], "Wide lenses exaggerate distance."),
    Q("medium", "Render passes like diffuse, specular and AO let you...", "adjust parts of the image separately in compositing", ["skip lighting",
      "animate faster", "unwrap UVs"], "Fix things in comp without re-rendering."),
    Q("medium", "A 5-second shot at 24 fps takes 3 minutes per frame. How long will it take to render?", "6 hours", ["2 hours", "3 hours", "12 hours"],
      "120 frames x 3 minutes = 360 minutes = 6 hours.", chk=("F(5 * 24 * 3, 60)", "6")),
    Q("medium", "Why use a view transform like AgX or Filmic in Blender?", "It handles bright highlights and colour more naturally than the plain Standard transform",
      ["It makes renders smaller", "It adds motion blur", "It turns on denoising"], "Highlights roll off instead of clipping harshly."),
    Q("hard", "A client wants a quick product animation for social media on a tight deadline. Which engine choice is sensible?",
      "Eevee for speed if the look is good enough; Cycles when accurate reflections and light matter", ["Always Cycles at 10,000 samples",
      "Workbench for the final", "Render each frame twice"], "Match the engine to the brief and the deadline."),
    Q("hard", "A render farm charges ₹4 per frame. What does a 1-minute animation at 25 fps cost?", "₹6,000", ["₹1,500", "₹2,400", "₹60,000"],
      "60 x 25 = 1,500 frames, x ₹4 = ₹6,000.", chk=("60 * 25 * 4", "6000")),
])
QS["s6"] = ("tdanim", [
    Q("easy", "Squash and stretch shows...", "weight and flexibility, like a ball squashing when it lands", ["the camera zooming", "texture resolution",
      "the render engine"], "Keep the volume roughly the same."),
    Q("easy", "In a walk cycle, the contact pose is when...", "the front heel first touches the ground", ["both feet are in the air", "the character sits",
      "the arms stop moving"], "Contact, down, passing and up are the key poses."),
    Q("easy", "Weight painting controls...", "how much each bone moves each part of the mesh", ["the model's colour", "the scene's gravity", "the file size"],
      "Bad weights cause ugly bending."),
    Q("easy", "An armature in Blender is...", "a skeleton of bones used to pose and animate a model", ["a type of light", "a texture map", "a camera lens"],
      "Rigging builds controls on top of it."),
    Q("medium", "IK (inverse kinematics) is best for...", "keeping feet or hands planted, like a foot staying on the ground", ["smooth arm swings in a walk",
      "texture painting", "camera tracking"], "FK is often better for free arcs like arm swings."),
    Q("medium", "At 24 fps, a 24-frame walk cycle has two steps. How many frames is each step?", "12", ["6", "24", "48"],
      "24 / 2 = 12 frames per step.", chk=("F(24, 2)", "12")),
    Q("medium", "The graph editor (F-curves) is used to...", "control speed and easing between keyframes", ["paint textures", "add bones", "set render samples"],
      "Curves show exactly how values change over time."),
    Q("medium", "Lip sync is usually animated by...", "matching mouth shapes to the main sounds (phonemes) in the dialogue", ["moving the jaw randomly",
      "only blinking", "scaling the head"], "Hit the key shapes, not every letter."),
    Q("hard", "A character's jump feels floaty. What usually fixes it?", "Fix the spacing: fast near the ground, slower at the top of the arc, with strong anticipation and landing",
      ["Make every frame evenly spaced", "Add more motion blur", "Slow the whole jump down"], "Gravity means fast near the ground and slow at the peak."),
    Q("hard", "Motion capture from Mixamo looks stiff and the feet slide. What do you do?",
      "Clean the curves, lock foot contacts with IK and add your own acting on top", ["Use it as it is", "Speed it up 2x", "Delete the feet"],
      "Mocap is a starting point, not the final animation."),
])
QS["s7"] = ("tdgame", [
    Q("easy", "LODs are...", "lower-detail versions of a model shown when it is far from the camera", ["lighting presets", "animation layers", "sound files"],
      "They keep games running smoothly."),
    Q("easy", "Which formats are common for exporting 3D models to game engines?", "FBX and glTF", ["PSD and AI", "MP4 and MOV", "DOCX and PDF"],
      "glTF is also popular for the web."),
    Q("easy", "A rigid body simulation is used for...", "solid objects falling, colliding and bouncing", ["cloth and flags", "smoke", "hair"],
      "Cloth and smoke have their own simulators."),
    Q("easy", "Geometry Nodes in Blender are used for...", "procedural modelling and scattering, like placing rocks and trees by rules", ["editing sound",
      "colour grading video", "rigging faces only"], "Change a rule and the whole result updates."),
    Q("medium", "Your asset imports into Unreal 100 times too small. What is the most likely cause?", "A unit scale mismatch in the export settings",
      ["The texture is too small", "The model has no UVs", "The lights are off"], "Set units and apply scale before export."),
    Q("medium", "Camera tracking is used to...", "match a 3D camera to real footage so 3D objects sit in the shot", ["follow the animator's eyes",
      "record mocap", "count frames"], "Blender has a built-in motion tracker."),
    Q("medium", "Why put a game prop's pivot (origin) at its base?", "So it sits on the ground and rotates and places correctly in the engine",
      ["It makes textures sharper", "It reduces polycount", "Engines need it in the centre of the scene"], "Level designers place assets by their pivot."),
    Q("medium", "Which software is widely used in studios for heavy procedural effects like destruction and fluids?", "Houdini", ["Photoshop", "Lightroom", "Premiere Pro"],
      "SideFX offers a free learning edition."),
    Q("hard", "Virtual production LED walls show 3D sets rendered live. Which skill matters most for building those sets?",
      "Optimised real-time scenes in Unreal Engine that hold a steady frame rate", ["Offline renders at 4,000 samples", "Only 2D compositing",
      "Hand-drawn backgrounds"], "Real-time performance is the hard limit."),
    Q("hard", "A cloth simulation passes through the character's body. What helps?", "Add or fix the collision object, raise collision quality and check both are at real scale",
      ["Lower the frame rate", "Delete the body", "Increase the texture size"], "Collisions depend on settings and scale."),
])
QS["s8"] = ("tdpipe", [
    Q("easy", "A typical 3D animation pipeline order is...", "modelling, texturing, rigging, animation, lighting, rendering, compositing",
      ["rendering, modelling, rigging, texturing", "compositing first, then modelling", "animation before modelling"], "Each stage feeds the next."),
    Q("easy", "Dailies are...", "regular review sessions where artists show work and get notes", ["daily render logs", "a type of texture", "lunch meetings"],
      "Fast feedback keeps the show on track."),
    Q("easy", "Why use names like char_hero_body_v012.blend?", "Everyone can find the right asset and version quickly", ["Blender needs underscores",
      "It makes files smaller", "It hides the file"], "Pipelines often depend on naming rules."),
    Q("easy", "An asset brief usually includes...", "references, size, polycount or quality limits, style and deadline", ["the artist's salary",
      "only the asset name", "nothing; artists guess"], "Clear briefs cut rework."),
    Q("medium", "A supervisor gives notes on your model. What should you do?", "Confirm the notes, fix them and show the update with each note ticked off",
      ["Argue every point", "Ignore small notes", "Start a new model"], "Clear responses build trust."),
    Q("medium", "You charge ₹3,500 per prop. A client orders 8 props with a 15% rush fee. What is the total before tax?", "₹32,200", ["₹28,000", "₹28,420", "₹30,000"],
      "8 x ₹3,500 = ₹28,000, plus 15% = ₹32,200.", chk=("8 * 3500 * F(115, 100)", "32200")),
    Q("medium", "Production tracking tools in studios are used for...", "assigning tasks, tracking versions and collecting review notes", ["rendering frames",
      "sculpting", "paying taxes"], "Supervisors and producers see the status of every shot."),
    Q("medium", "Can you use AI-generated textures or models in client work?", "Only if the tool's licence allows it and the client agrees; check quality and originality",
      ["Always, without telling anyone", "Never under any condition", "Only if you rename the files"], "Rights and disclosure still matter."),
    Q("hard", "A shot needs 2,400 frames at 10 minutes each. You have 5 days and 4 machines running all day. Can you make it?",
      "Yes: 400 machine-hours split over 4 machines is 100 hours, under the 120 available, with little spare time", ["No: it needs 400 hours per machine",
      "Yes, with 3 days to spare", "No: it needs 24,000 hours"], "Always plan render time with a safety margin.", chk=("F(2400 * 10, 60 * 4)", "100")),
    Q("hard", "A day before delivery, the client asks for a big model change on an approved shot. What do you do?",
      "Explain the effect on time and cost (re-texture, re-render), offer options and get written agreement", ["Quietly skip the change",
      "Make the change and miss the deadline without telling them", "Refuse to talk"], "Late changes need clear trade-offs."),
])

TASKS = {
    "s1": ["Do 30 one-minute gesture drawings of people (from life or photos) and 10 studies of simple objects under one light.",
           "Make a reference board (PureRef or a simple slide) for a prop you will model, with front, side and detail photos."],
    "s2": ["Follow a complete beginner Blender series and model a simple room with furniture using modifiers.",
           "Set up a project folder and naming scheme, and save at least 5 versions of your scene as you work."],
    "s3": ["Model a hard-surface prop (a pressure cooker or a ceiling fan) with clean quads and show the wireframe.",
           "Sculpt a simple head or creature and retopologise it into clean quads under 5,000 faces."],
    "s4": ["Unwrap your step 3 prop with hidden seams and even texel density, and show the UV layout.",
           "Bake a high-poly sculpt onto a low-poly mesh and texture it in Substance 3D Painter or Blender."],
    "s5": ["Light the same model three ways (three-point, HDRI, dramatic night) and compare render times.",
           "Render a still with passes and adjust it in Blender's compositor; show before and after."],
    "s6": ["Animate a bouncing ball, then a heavy ball and a light ball, each with squash and stretch.",
           "Animate a walk cycle on a free rig and record a reference video of yourself walking."],
    "s7": ["Export your textured prop as FBX or glTF and import it into Unreal or Unity with correct scale, materials and an LOD.",
           "Track a short phone video in Blender and place a 3D object in it with matching shadows."],
    "s8": ["Write an asset brief and a quote in rupees for 5 game props, including revisions and delivery format.",
           "Run a mock daily with a friend: show work, collect notes and deliver a fixed version with notes ticked off."],
}

QS["s9"] = ("tdproj", [
    Q("easy", "What should a 3D showreel include for each piece?", "The final render plus a wireframe, clay or breakdown, and a note on your role",
      ["Only the final render", "Only the software logos", "Music with no visuals"], "Studios need to see what you made."),
    Q("medium", "Which showreel caption is the strongest?", "Game-ready auto-rickshaw: 4,800 tris, 2K PBR textures, baked normals, 3 LODs, tested in Unreal",
      ["Made a 3D model", "Know Blender", "Did some renders"], "Numbers and tools show professional work."),
    Q("easy", "Which work should you leave out of your reel?", "Tutorial copies with nothing of your own", ["Your best original model", "A clean breakdown",
      "An animation with reference"], "Recruiters recognise popular tutorial projects."),
    Q("medium", "Applying for an animator role, what should the reel focus on?", "Animation shots: body mechanics, acting and lip sync", ["Mostly texture work",
      "Logo designs", "Photography"], "Specialise the reel for the job."),
    Q("hard", "An interviewer asks how you kept your prop under the triangle budget. What is the best answer?",
      "I kept the silhouette loops, removed hidden faces and baked small details into normal maps, going from 9,000 to 4,800 tris", ["I used Decimate at 10%",
      "I didn't check the budget", "The engine fixed it"], "Explain the method and the result."),
])


def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        if k < 9:
            assert len(qs) == 10 and sum(x["level"] == "hard" for x in qs) == 2, sid
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            assert len(opts) == 3, (sid, i)
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def fmt(v):
    if isinstance(v, F) and v.denominator == 1:
        v = int(v)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, F):
        v = float(v)
    if isinstance(v, float):
        v = round(v, 2)
    return str(v)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if not x["chk"]:
                continue
            expr, want = x["chk"]
            got = fmt(eval(expr))  # noqa: S307 - our own constant expressions
            ok = got == want and want.replace(",", "") in x["correct"].replace(",", "")
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got} want {want}")
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
