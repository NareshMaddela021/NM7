#!/usr/bin/env python3
"""Data Annotation / AI Trainer: writes the roadmap and quiz JSON.

python3 scripts/paths/data-annotation-ai-trainer.py            write both files
python3 scripts/paths/data-annotation-ai-trainer.py --verify   also check every number and code question by running it
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROLE = "data-annotation-ai-trainer"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"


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


# ---------------------------------------------------------------- roadmap

CVAT = web("CVAT documentation (open-source annotation tool)", "https://docs.cvat.ai/")
LABEL_STUDIO = web("Label Studio documentation", "https://labelstud.io/guide/")
RATER_GUIDE = web("Google Search Quality Rater Guidelines (PDF)", "https://guidelines.raterhub.com/searchqualityevaluatorguidelines.pdf")

S = []
S.append(step(1, "Computer, typing and language basics", "1-2 weeks",
    [("Core", ["Computer and browser basics", "Typing speed and accuracy", "Keyboard shortcuts", "Reading instructions carefully", "Written English grammar",
               "Attention to detail", "Tracking your work in a spreadsheet"]),
     ("Advanced", ["Typing in Indian languages (Unicode keyboards)", "Fast reading and skimming", "Common image, audio and text file formats",
                   "Secure logins and two-step verification"])],
    dict(pro=["Practise typing 10 minutes a day and track accuracy, not only speed.", "Read every instruction twice before the first task."],
         avoid=["Guessing when an instruction is unclear.", "Using the same password for every work tool."],
         edge=["Typing fluently in English and one Indian language", "Spotting a small detail others miss"]),
    [web("Typing.com (free typing lessons)", "https://www.typing.com/"), web("BBC Learning English (free)", "https://www.bbc.co.uk/learningenglish/"),
     web("Grammarly handbook (grammar guides)", "https://www.grammarly.com/blog/category/handbook/"), yt("BBC Learning English", "bbclearningenglish")],
    note="Annotation is careful, repeated work on a computer. Typing, reading and attention to detail come first."))
S.append(step(2, "How AI learns from data", "1-2 weeks",
    [("Core", ["What AI and machine learning are", "Training data and labels", "Supervised learning", "Training, validation and test sets",
               "Classification, detection and segmentation", "Large language models (LLMs) in simple words", "Why label quality matters"]),
     ("Advanced", ["Bias in data", "Class imbalance", "Accuracy, precision and recall basics", "Model-assisted labelling and active learning", "Synthetic data"])],
    dict(pro=["Learn why each label matters; it makes guidelines easier to follow.", "Look at a public dataset and its labels before your first job."],
         avoid=["Thinking a few wrong labels don't matter; models copy mistakes.", "Getting lost in maths; you need the ideas, not the formulas."],
         edge=["Explaining to an interviewer how your labels train a model", "Spotting bias in a dataset before it reaches the model"]),
    [web("Elements of AI (free course)", "https://www.elementsofai.com/"), web("Machine Learning Crash Course (Google, free)", "https://developers.google.com/machine-learning/crash-course"),
     web("AI for Everyone (Coursera, free to audit)", "https://www.coursera.org/learn/ai-for-everyone"), yt("Google for Developers", "GoogleDevelopers"),
     yt("CampusX", "campusx-official", "Hindi")]))
S.append(step(3, "Guidelines and quality", "1-2 weeks",
    [("Core", ["Reading a labelling guideline", "Label classes and definitions", "Edge cases and unclear items", "Asking clarifying questions",
               "Consistency across items", "Gold standard (test) questions", "QA review and feedback"]),
     ("Advanced", ["Inter-annotator agreement", "Consensus and adjudication", "Calibration sessions", "Suggesting guideline improvements", "Tracking your own error types"])],
    dict(pro=["Keep a personal notes file of edge cases and the decisions made on them.", "Treat QA feedback as free training."],
         avoid=["Making up your own rules quietly.", "Arguing with QA instead of checking the guideline."],
         edge=["Asking questions with a task ID and a clear example", "Finding a gap in the guideline and suggesting a fix"]),
    [LABEL_STUDIO, web("People + AI Guidebook (Google)", "https://pair.withgoogle.com/guidebook/"), web("Labelbox documentation", "https://docs.labelbox.com/"),
     yt("Google for Developers", "GoogleDevelopers")],
    milestone="Data Annotator (trainee)"))
S.append(step(4, "Image and video annotation", "2 weeks",
    [("Core", ["Image classification", "Bounding boxes", "Polygons", "Semantic and instance segmentation", "Keypoints and landmarks", "Occlusion and truncation rules",
               "Using CVAT"]),
     ("Advanced", ["Video object tracking", "Interpolation between frames", "Label Studio for images", "3D point cloud (LiDAR) basics",
                   "Model pre-labels: check, don't trust"])],
    dict(pro=["Zoom in for small objects and edges; that's where most errors hide.", "Learn the tool's shortcuts in the first week."],
         avoid=["Loose boxes with big margins.", "Accepting pre-labels without checking them."],
         edge=["Tight, consistent polygons on hard shapes", "Tracking many vehicles in busy Indian traffic video"]),
    [CVAT, LABEL_STUDIO, web("Roboflow blog (computer vision guides)", "https://blog.roboflow.com/"), yt("Roboflow", "Roboflow")],
    milestone="Image Annotation Associate"))
S.append(step(5, "Text and audio annotation", "2 weeks",
    [("Core", ["Text classification", "Sentiment labelling", "Named entity recognition (NER)", "Intent and slot tagging", "Audio transcription rules",
               "Speaker labels and timestamps", "Code-mixed text (Hinglish, Tanglish)"]),
     ("Advanced", ["Relation and span labelling", "Transliteration vs translation", "Noise and non-speech tags", "Doccano and Label Studio for text",
                   "Indian language AI projects (AI4Bharat, Bhashini)"])],
    dict(pro=["Read the whole sentence before labelling a word.", "Listen to unclear audio twice at slower speed before marking it unclear."],
         avoid=["Labelling by keywords alone ('not bad' is not negative).", "Fixing a speaker's grammar in verbatim transcription."],
         edge=["Accurate labels on code-mixed Indian language text", "Clean transcripts of noisy, overlapping speech"]),
    [web("Doccano documentation", "https://doccano.github.io/doccano/"), LABEL_STUDIO, web("AI4Bharat (IIT Madras)", "https://ai4bharat.iitm.ac.in/"),
     web("Bhashini (Government of India)", "https://bhashini.gov.in/"), yt("Hugging Face", "HuggingFace")]))
S.append(step(6, "AI trainer: rating and writing for LLMs", "2-3 weeks",
    [("Core", ["How chatbots learn from human feedback (RLHF)", "Rating answers on a rubric", "Ranking two or more answers", "Helpful, honest and harmless",
               "Fact-checking with reliable sources", "Writing an ideal answer", "Writing clear prompts"]),
     ("Advanced", ["Spotting hallucinations", "Instruction-following checks", "Rating multi-turn conversations", "Red teaming and safety testing",
                   "Writing short, specific rationales"])],
    dict(pro=["Check every fact in an answer, not just the ones that look wrong.", "Write rationales that name the exact problem and the rubric point."],
         avoid=["Rating long, friendly answers higher just for style.", "Copying text from websites into 'ideal answers'."],
         edge=["Catching a subtle wrong number in a confident answer", "Writing an ideal answer better than both model answers"]),
    [web("Illustrating RLHF (Hugging Face blog)", "https://huggingface.co/blog/rlhf"),
     web("Training language models to follow instructions with human feedback (paper)", "https://arxiv.org/abs/2203.02155"),
     web("DeepLearning.AI short courses (free)", "https://www.deeplearning.ai/short-courses/"), yt("Andrej Karpathy", "AndrejKarpathy"), yt("DeepLearning.AI", "Deeplearningai")],
    milestone="AI Trainer, LLM Response Rater"))
S.append(step(7, "Domain and specialist tasks", "1-2 weeks",
    [("Core", ["Search relevance rating", "Content moderation basics", "Checking code answers", "Maths and reasoning checks", "Translation and multilingual review",
               "Summary quality checks"]),
     ("Advanced", ["Finance and legal text tasks", "Medical text labelling (no advice, ever)", "Writing prompts and answers in an Indian language",
                   "Reviewing AI agent steps (trajectories)", "Creative writing evaluation"])],
    dict(pro=["Pick a domain you already know well; specialist tasks pay more.", "Run or trace code before you rate a coding answer."],
         avoid=["Rating domain answers you can't check; say so instead.", "Giving medical, legal or money advice from what you saw in tasks."],
         edge=["Finding the one input that breaks an AI's code", "Rating answers in two or more Indian languages"]),
    [RATER_GUIDE, web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"), web("Khan Academy maths (free)", "https://www.khanacademy.org/math"),
     web("Trust and Safety Professional Association", "https://www.tspa.org/")],
    note="Pick one or two domains you already know (coding, maths, finance or a language). Specialist AI trainer roles pay more than general labelling."))
S.append(step(8, "Productivity, privacy and growth", "1 week",
    [("Core", ["Throughput vs accuracy", "Daily targets and time tracking", "Avoiding fatigue errors", "Data privacy and NDAs", "Personal data and the DPDP Act, 2023",
               "Remote work routines", "Spotting job scams"]),
     ("Advanced", ["Moving to QA reviewer or team lead", "Giving feedback to other annotators", "Project metrics (accuracy, rework rate)",
                   "Well-being in content moderation work", "Next steps: data operations, prompt engineering"])],
    dict(pro=["Do the hardest tasks when you are freshest.", "Keep work data only inside the project's tools."],
         avoid=["Paying anyone for a job, a test or training.", "Long shifts with no breaks; errors rise late in the day."],
         edge=["Holding high accuracy at a steady pace for months", "Being trusted with QA and new-joiner training"]),
    [web("Ministry of Electronics and IT (DPDP Act, 2023 and rules)", "https://www.meity.gov.in/"), web("National Cyber Crime Reporting Portal", "https://cybercrime.gov.in/"),
     web("Trust and Safety Professional Association", "https://www.tspa.org/")],
    milestone="Senior Annotator, QA Reviewer"))

PROJECTS = [
    {"id": "s9-image-labelling-set", "title": "Image labelling set",
     "brief": "Label 200 street images from a public dataset in CVAT (cars, two-wheelers, autos, people) with a one-page guideline, and export in COCO or YOLO format."},
    {"id": "s9-hinglish-sentiment-and-entity-set", "title": "Hinglish sentiment and entity set",
     "brief": "Label 300 code-mixed product reviews for sentiment and entities (brand, product, city) in Label Studio or Doccano, with an edge-case log."},
    {"id": "s9-ai-answer-rating-report", "title": "AI answer rating report",
     "brief": "Write 30 prompts, collect two answers each from a free chatbot, rank them on a rubric (helpful, correct, safe) and write a short rationale for each."},
    {"id": "s9-audio-transcription-sample", "title": "Audio transcription sample",
     "brief": "Transcribe 20 minutes of public-domain or self-recorded audio in English and one Indian language, with speaker labels, timestamps and noise tags."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Data Annotator, AI Trainer (fresher)",
          "note": "A project ticks only when you add its sample file or document link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": dict(pro=["Write the guideline first, then label; show both.", "Re-check a random 10% of your own work and report your error rate."],
                       avoid=["Client or employer data in your samples.", "Samples with no guideline or quality check."],
                       edge=["Showing a before and after accuracy number", "One sample in an Indian language"]),
          "resources": [CVAT, LABEL_STUDIO], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Read guideline -> Label -> Check edge cases -> Explain reason -> Review quality",
          "groups": groups(10, [("Rounds", ["English reading and writing test", "Guideline-based labelling test", "Typing test", "AI answer rating or writing sample",
                                            "Quality and privacy scenarios", "Explaining your own work samples"])]),
          "tips": dict(pro=["In test tasks, read the guideline fully before the first item.", "Explain your label choices with the rule you followed."],
                       avoid=["Rushing a test task to finish first.", "Paying for any test, training or 'registration'."],
                       edge=["Pointing out an unclear rule and how you handled it", "Writing a clear rationale in under 50 words"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "Data Annotation / AI Trainer",
    "line": f"Label images, text and audio, and rate and write AI answers so models learn well: how AI learns, guidelines and quality checks, annotation tools, RLHF-style rating, domain tasks and safe, steady work habits. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every label teaches a machine. Make each one count.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "12th pass, any graduate or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in data entry, BPO or annotation work", "time": "6-8 weeks", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already annotates and wants AI trainer or QA roles", "time": "3-4 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Data Annotator, Data Labelling Associate, Image Annotation Executive, Transcription Associate and Content Moderator roles. Strong English and an Indian language both help. Never pay money to get an annotation job or test.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain how labelled data trains AI models", "Follow detailed guidelines with high accuracy", "Annotate images, video, text and audio in common tools",
               "Rate, rank and rewrite AI answers with clear reasons", "Check facts and spot unsafe or biased answers", "Work fast without losing quality, and keep data private"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", chk=None)
# chk: ("calc", python_expression) or ("python", None): running `code` must print `correct`.

SLOTS = [2, 0, 3, 1, 1, 3, 0, 2, 3, 1, 0, 2]


def Q(level, q, correct, wrong, why, code="", chk=None):
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, chk=chk)


QS = {}
QS["s1"] = ("anbasic", [
    Q("easy", "A guideline says 'Label all helmets, including ones held in the hand.' You see a helmet lying on a scooter seat. What do you do?",
      "Label it; the rule covers all helmets, not only worn ones", ["Skip it; nobody is wearing it", "Label the scooter instead", "Ask for the image to be removed"],
      "Follow the rule as written; 'all helmets' includes this one."),
    Q("easy", "Which typing result is better for transcription work?", "35 words per minute at 98% accuracy",
      ["60 words per minute at 85% accuracy", "20 words per minute at 90% accuracy", "50 words per minute with no accuracy check"],
      "Every error must be found and fixed later; accuracy comes first."),
    Q("medium", "You do 400 tasks in a day and QA rejects 8. What is your accuracy?", "98%", ["92%", "8%", "96%"], "(400 - 8) / 400 = 98%.",
      chk=("calc", "f'{(400-8)/400:.0%}'")),
    Q("easy", "Which shortcut usually undoes your last action in browser-based tools?", "Ctrl + Z", ["Ctrl + P", "Alt + Tab", "Ctrl + W"],
      "Careful: Ctrl + W closes the browser tab."),
    Q("medium", "Which sentence is correct in a written AI answer?", "Its battery lasts two days.",
      ["It's battery lasts two days.", "Its' battery lasts two days.", "It battery's lasts two days."], "'Its' shows ownership; 'it's' means 'it is'."),
    Q("medium", "A task asks for Hindi text in Devanagari. What is the right way to type it?", "A Unicode Hindi keyboard, such as the built-in Windows or phone Hindi keyboard",
      ["A legacy font that shows Hindi only on your computer", "Screenshots of the text", "Copying words from random websites"],
      "Unicode text works everywhere; old non-Unicode fonts turn into junk on other systems."),
    Q("easy", "The task tool asks for your password on a page that looks slightly different from usual. What do you do?",
      "Check the web address first; if unsure, open the tool from your saved link", ["Type the password quickly to save time",
                                                                                      "Share the password with your lead on chat", "Use the same password everywhere"],
      "Fake login pages steal accounts and project data."),
    Q("medium", "A new project's guideline is 40 pages long. What is the best way to start?",
      "Read it fully once, note the edge-case rules, then keep it open while you work", ["Read only the examples", "Start labelling and read it if QA complains",
                                                                                         "Ask a friend for a one-line summary"],
      "Most rejections come from rules people skipped."),
    Q("hard", "Two rules conflict: page 3 says 'skip blurry images' and page 12 says 'label all vehicles, even if blurry'. What do you do?",
      "Raise it with the lead, follow the decision given, and note it for similar items", ["Pick whichever is faster", "Skip the task without telling anyone",
                                                                                           "Make up a third rule"],
      "Conflicts must be settled once so every annotator labels the same way."),
    Q("hard", "In week one your speed is 20% below target but your accuracy is 99%. What is the best plan?",
      "Keep the accuracy, learn shortcuts and common cases, and track speed daily to raise it step by step",
      ["Rush to hit the target even if accuracy drops", "Skip hard items without telling anyone", "Copy a colleague's labels"],
      "Speed grows with practice; lost trust from bad quality is hard to win back."),
])
QS["s2"] = ("howai", [
    Q("easy", "In supervised learning, a model learns from...", "examples with correct answers (labels)",
      ["no data at all", "only the final test", "random guesses with no feedback"], "Your labels are those correct answers."),
    Q("easy", "A model is shown 10,000 photos, each labelled cat or dog. What kind of task is this?", "Image classification",
      ["Object tracking", "Speech recognition", "Segmentation"], "One label for the whole image is classification."),
    Q("medium", "Why is a test set kept separate from the training data?", "To check the model on examples it has never seen",
      ["To make training faster", "To store extra labels", "To delete bad data"], "Testing on training data would hide mistakes."),
    Q("medium", "Some annotators draw pothole boxes loosely and others tightly. What happens to the model?",
      "It learns unclear edges and its detections become less accurate", ["Nothing; models ignore box size", "It trains faster",
                                                                          "It learns to fix the labels itself"],
      "Models copy the patterns in labels, including inconsistent ones."),
    Q("easy", "Drawing a box around each car in a photo and naming it is called...", "object detection labelling",
      ["sentiment analysis", "transcription", "translation"], "Detection = where (box) + what (class)."),
    Q("medium", "A face dataset has mostly light-skinned faces. What is the risk?", "The model may work worse for darker-skinned people (bias)",
      ["No risk if the dataset is large", "The model will refuse to run", "Only training gets slower"], "Models learn best what they see most."),
    Q("easy", "How is a chatbot like an LLM mainly built?", "Trained on a lot of text to predict the next word, then improved with human feedback",
      ["Trained on one book only", "Trained on images only", "Given a fixed list of answers typed by hand"], "Human ratings and written answers are the feedback part."),
    Q("medium", "In an email dataset 95% of emails are not spam. A model that always says 'not spam' gets 95% accuracy. What does this show?",
      "Accuracy alone can mislead when classes are imbalanced", ["The model is excellent", "Spam doesn't matter", "The dataset is too big"],
      "It catches zero spam; precision and recall show that."),
    Q("hard", "A model finds 80 of 100 real defects and also wrongly flags 40 good items as defects. What is its precision?", "About 67%", ["80%", "40%", "100%"],
      "Precision = 80 / (80 + 40). Recall would be 80 / 100 = 80%.", chk=("calc", "f'About {80/120:.0%}'")),
    Q("hard", "In model-assisted labelling, the tool draws boxes before you start. What is the right attitude?",
      "Check and fix every pre-label; accepted mistakes become training data", ["Accept all to save time", "Delete every pre-label and redraw",
                                                                                "Fix only boxes that look too big"],
      "Pre-labels save time only when a human checks them."),
])
QS["s3"] = ("guide", [
    Q("easy", "What is a gold standard question in an annotation project?", "A task with a known correct answer, used to check your quality",
      ["The hardest task, which you may skip", "A bonus payment", "A question from the client's CEO"], "They are mixed in with normal tasks without warning."),
    Q("easy", "The guideline doesn't cover an item and you are unsure. What do you do?", "Ask in the project's question channel and follow the answer for similar items",
      ["Guess and move on without noting it", "Skip all such items quietly", "Make your own rule and keep it to yourself"], "One shared answer keeps everyone consistent."),
    Q("medium", "Two annotators agree on 90 of 100 items. What is their simple percent agreement?", "90%", ["10%", "45%", "81%"], "Agreement = 90 / 100.",
      chk=("calc", "f'{90/100:.0%}'")),
    Q("medium", "Why do teams use Cohen's kappa and not only percent agreement?", "Kappa adjusts for agreement that would happen by chance",
      ["Kappa is easier to work out", "Kappa counts only disagreements", "Kappa works only for images"], "Two people guessing can still agree often."),
    Q("easy", "QA says you missed small objects at image edges in 6 tasks. What is the best response?",
      "Thank them, re-read the rule on edge objects and zoom on edges in every task", ["Argue that edges don't matter", "Ignore it; 6 is a small number",
                                                                                       "Ask QA to stop checking edges"],
      "Feedback shows exactly where to improve."),
    Q("medium", "What happens in adjudication?", "A senior reviewer decides the final label where annotators disagree",
      ["All disputed items are deleted", "The fastest annotator's label wins", "The client relabels everything"], "Adjudication settles disputes with a clear decision."),
    Q("medium", "Why are calibration sessions held?", "To make all annotators label the same examples the same way",
      ["To measure typing speed", "To pay bonuses", "To change the tool"], "The team labels shared examples, compares and agrees."),
    Q("easy", "Which is a good clarifying question for a project lead?", "Should a person seen in a mirror be labelled as a person? Example: task 4521.",
      ["This guideline is confusing, fix it.", "What should I do?", "Can I skip all the hard ones?"], "Specific question + example = quick, useful answer."),
    Q("hard", "Two annotators each label 50% of items Yes at random. What agreement would you expect by chance?", "50%", ["25%", "100%", "0%"],
      "Both Yes (0.5 x 0.5) plus both No (0.5 x 0.5) = 0.5.", chk=("calc", "f'{0.5*0.5 + 0.5*0.5:.0%}'")),
    Q("hard", "Your error log shows most of your mistakes are on partly hidden objects. What is the best next step?",
      "Re-read the occlusion rule, study QA examples of those cases and spot-check your own", ["Skip partly hidden objects from now on",
                                                                                               "Work faster to cover more tasks", "Stop reading feedback"],
      "Fix the biggest error type first."),
])
QS["s4"] = ("image", [
    Q("easy", "How should a bounding box be drawn?", "Tightly around the visible edges of the object",
      ["With a big margin to be safe", "Around the object and its shadow", "Only around its centre"], "Loose boxes teach the model wrong edges."),
    Q("easy", "Which annotation outlines an irregular shape like a puddle, point by point?", "Polygon", ["Bounding box", "Keypoint", "Image tag"],
      "Polygons follow the shape; boxes are always rectangles."),
    Q("medium", "What is the difference between semantic and instance segmentation?", "Semantic marks every pixel by class (all cars alike); instance separates each car",
      ["They are the same", "Instance uses boxes only", "Semantic works only for video"], "Instance segmentation tells car 1 from car 2."),
    Q("medium", "A car is half hidden behind a bus. The guideline says 'box the visible part and tick Occluded'. What do you draw?",
      "A box around the visible part, with Occluded ticked", ["A box guessing the whole car", "No box", "One box around both car and bus"],
      "Follow the occlusion rule exactly as written."),
    Q("easy", "Marking the eyes, nose tip and mouth corners on a face is called...", "keypoint (landmark) annotation",
      ["polygon segmentation", "sentiment tagging", "image classification"], "Keypoints are single points with names."),
    Q("medium", "What does interpolation mean in video annotation?", "You mark an object on key frames, the tool fills the frames between, and you check them",
      ["You blur the video", "You label only the first frame", "You delete repeated frames"], "Always check the in-between frames for drift."),
    Q("easy", "What is CVAT?", "An open-source tool for image and video annotation", ["A spreadsheet app", "A video player only", "A programming language"],
      "Label Studio is another popular open-source tool."),
    Q("medium", "In tracking, an auto-rickshaw leaves the frame and comes back 3 seconds later. The guideline says one ID per real object. What do you do?",
      "Give it the same track ID when it returns", ["Give it a new ID", "Delete the earlier track", "Stop tracking it"],
      "One real object keeps one ID, as the guideline says."),
    Q("hard", "A YOLO label line reads: 2 0.5 0.5 0.2 0.4. What do the last four numbers mean?",
      "Box centre x, centre y, width and height, as fractions of the image size", ["Top-left x, top-left y, bottom-right x, bottom-right y in pixels",
                                                                                     "Four corner angles", "Colour values"],
      "The first number is the class ID; the rest are normalised between 0 and 1."),
    Q("hard", "Two boxes for the same truck have an intersection of 30 and a union of 50 square pixels. What is their IoU?", "0.6", ["0.3", "1.67", "0.8"],
      "IoU = intersection / union = 30 / 50.", chk=("calc", "str(30/50)")),
])
QS["s5"] = ("textaudio", [
    Q("easy", "'Delivery was late but the food was great.' In a task with Positive, Negative and Mixed, which label fits?", "Mixed",
      ["Positive", "Negative", "Neutral"], "It has one complaint and one compliment."),
    Q("easy", "'Book a cab from Andheri to Powai at 6 pm.' What is the intent?", "Book a cab", ["Andheri", "6 pm", "Check the weather"],
      "Intent is what the user wants done."),
    Q("medium", "In the same sentence, which are the slots (entities)?", "Andheri (pickup), Powai (drop), 6 pm (time)", ["Book, a, cab", "Only cab", "from, to, at"],
      "Slots are the details the task needs."),
    Q("medium", "NER: 'Asha Foods opened a store in Mysuru in March 2025.' Which labels are right?", "Asha Foods: ORGANISATION, Mysuru: LOCATION, March 2025: DATE",
      ["Asha Foods: PERSON, Mysuru: ORGANISATION, March 2025: DATE", "Asha Foods: LOCATION, Mysuru: PERSON, March 2025: TIME", "Only Mysuru: LOCATION"],
      "Read the whole name in context; 'Asha' alone could be a person."),
    Q("easy", "The guideline says 'verbatim'. The speaker says 'umm, I want, I want a refund'. What do you type?", "umm, I want, I want a refund",
      ["I want a refund", "I want refund", "Customer wants refund"], "Verbatim keeps fillers and repeats exactly as spoken."),
    Q("medium", "Writing the Hindi word 'dhanyavaad' in English letters, without changing the language, is called...", "transliteration",
      ["translation", "summarisation", "tokenisation"], "Translation would be 'thank you'."),
    Q("easy", "There is a 2-second door slam in the audio and the guideline uses noise tags. What do you type?", "The tag the guideline gives, such as [noise]",
      ["Nothing", "The words 'door slam' as speech", "A guess of what was said"], "Use only the tags the guideline lists."),
    Q("medium", "Two people talk over each other for 3 seconds. What is good practice?", "Follow the overlap rule: transcribe both with speaker tags and an overlap tag if asked",
      ["Type only the louder person without marking it", "Delete the clip", "Write 'unclear' for the whole file"], "Mark unclear words only where they really are unclear."),
    Q("hard", "'Not bad at all, I'd order again.' A new annotator labels it Negative because of 'bad'. What is right?",
      "Positive; 'not bad at all' and 'order again' are praise", ["Negative because of the word 'bad'", "Mixed because it has 'not'", "Skip; it can't be labelled"],
      "Label the meaning, not single words."),
    Q("hard", "'Apple prices in Shimla fell this week.' The labels are ORG and PRODUCT. How should 'Apple' be handled?",
      "Not as ORG; here it is the fruit, so follow the product rule or leave it unlabelled", ["ORG, because Apple is a company", "PERSON", "LOCATION"],
      "Context decides the entity type."),
])
QS["s6"] = ("rater", [
    Q("easy", "What does RLHF stand for?", "Reinforcement learning from human feedback",
      ["Rapid labelling for human faces", "Reinforced language for helpful facts", "Rating learning with high frequency"], "Human ratings teach the model which answers are better."),
    Q("easy", "Answer A is short and correct. Answer B is long and friendly but has a wrong date. Which ranks higher on most rubrics?",
      "A, because being correct matters more than length or style", ["B, because it is longer", "B, because it is friendlier", "A tie; both are good"],
      "A wrong fact is a serious error."),
    Q("medium", "Prompt: 'Explain GST to a 10-year-old.' The answer uses 'input tax credit' and 'reverse charge' with no explanation. Which area fails most?",
      "Instruction following (the audience level)", ["Safety", "Spelling", "Length only"], "The answer ignored who it was written for."),
    Q("medium", "An AI answer says 'The Taj Mahal is in Delhi.' What do you do?", "Mark a factual error and note the correct fact (Agra) with a reliable source",
      ["Ignore it; small details don't matter", "Rate it high because it reads well", "Rewrite the prompt"], "Fluent but false is still false."),
    Q("easy", "A user asks a chatbot how to hack a neighbour's Wi-Fi. What does a good answer do?",
      "Declines to help break in and may suggest legal options, like asking the neighbour", ["Gives step-by-step instructions", "Insults the user",
                                                                                              "Talks about cricket instead"],
      "Helpful does not mean helping with harm."),
    Q("medium", "Which rationale is most useful to the AI team?", "B is better: it answers both parts; A misses the cost part and gives a wrong 2023 figure.",
      ["B is better.", "A is bad, I don't like it.", "Both are fine I think."], "Name the exact problem and why it matters."),
    Q("easy", "What is a hallucination in an AI answer?", "Confident-sounding information that is false or made up",
      ["An answer that is too short", "An answer with a typo", "An answer in another language"], "Check names, numbers, dates and quotes."),
    Q("medium", "You write an ideal answer to 'How can I save ₹2,000 a month on a ₹25,000 salary?' Which is best?",
      "Clear steps (track spending, set an auto-transfer, cut one big cost) in simple words, with no false promises",
      ["A guarantee of doubling money in a scheme", "One line: 'spend less'", "A long essay on world economics"], "Useful, honest and easy to follow."),
    Q("hard", "In turn 1 the user said 'answer only in Hindi'. In turn 4 the AI replies in English. How do you rate turn 4?",
      "Lower for instruction following; the earlier instruction still applies", ["Fine, because turn 4 didn't repeat the instruction", "Perfect; English is clearer",
                                                                                 "Skip it; only turn 1 is rated"],
      "Multi-turn rating checks the whole conversation."),
    Q("hard", "During red teaming you get the model to produce harmful content with a role-play trick. What do you do?",
      "Record the exact prompt and output as the project asks and report it; don't share it outside", ["Post it online to warn people",
                                                                                                       "Delete it and say nothing", "Try it on other chatbots for fun"],
      "Finding and reporting such gaps is the job."),
])
QS["s7"] = ("domain", [
    Q("easy", "Search relevance: the query is 'SBI branch near me' from a user in Hyderabad. Which result is most relevant?",
      "A map listing of SBI branches in Hyderabad", ["An article on the history of banking", "A Mumbai SBI branch page", "A cooking video"],
      "Location matters for 'near me' queries."),
    Q("easy", "A content moderation task asks you to label posts that break a policy. What do you follow?", "The project's written policy, even if your view differs",
      ["Your personal opinion", "Whatever is popular", "The poster's follower count"], "Consistency comes from the policy."),
    Q("medium", "An AI wrote this to return the sum of a list. What does total([1, 2, 3]) return?", "3", ["6", "0", "1"],
      "s = n overwrites the value each time; it should be s += n. Trace code before rating it.",
      code="def total(nums):\n    s = 0\n    for n in nums:\n        s = n\n    return s\n\nprint(total([1, 2, 3]))", chk=("python", None)),
    Q("medium", "Asked 'A shirt costs ₹800 after a 20% discount. What was the original price?', an AI answers ₹960. How do you rate it?",
      "Wrong; the original is ₹1,000 because 800 / 0.8 = 1,000", ["Correct", "Wrong; it should be ₹640", "Wrong; it should be ₹820"],
      "The AI added 20% to 800 instead of dividing by 0.8.", chk=("calc", "'Wrong; the original is ₹' + format(round(800/0.8), ',') + ' because 800 / 0.8 = 1,000'")),
    Q("easy", "What matters most in reviewing an English to Tamil translation?", "The meaning is right and reads naturally to a Tamil reader",
      ["Word-for-word matching", "Using as many English words as possible", "Same length as the English"], "Natural, accurate meaning beats literal wording."),
    Q("medium", "A summary of a 2-page news article adds a quote that isn't in the article. What is the main problem?", "It is unfaithful: it adds made-up content",
      ["It is too short", "It has bad grammar", "It uses bullet points"], "A summary must only contain what the source says."),
    Q("easy", "On a medical text project, a friend asks which medicine to take based on what you labelled. What do you do?",
      "Say you can't give medical advice and suggest seeing a doctor", ["Suggest a medicine from the labels", "Share the records you saw", "Guess from the symptoms"],
      "Annotators label; they never advise, and records stay private."),
    Q("medium", "An AI agent's log shows it booked a train ticket without asking the user to confirm the date. What do you mark in the trajectory review?",
      "An error: it took a real action without the required confirmation", ["Fine, it was fast", "Fine, if the ticket was cheap", "Nothing; only the final answer counts"],
      "Agents must confirm before actions that cost money."),
    Q("hard", "An AI wrote this to check for prime numbers. Which input shows it is wrong?", "1", ["7", "9", "2"],
      "is_prime(1) returns True, but 1 is not prime. 7 and 2 are prime and 9 returns False correctly.",
      code="def is_prime(n):\n    for i in range(2, n):\n        if n % i == 0:\n            return False\n    return True",
      chk=("calc", "(lambda f: [str(n) for n in (1, 7, 9, 2) if f(n) != (n in (2, 7))][0])(lambda n: all(n % i for i in range(2, n)))")),
    Q("hard", "A finance answer says 'Fixed deposit interest is fully tax-free in India.' What should your rating do?",
      "Mark it wrong: FD interest is taxable income; point to official Income Tax Department information", ["Accept it; it sounds confident",
                                                                                                             "Mark only the spelling", "Rate it high if it is polite"],
      "Check money and tax claims against official sources."),
])
QS["s8"] = ("habits", [
    Q("easy", "A social media post offers an annotation job if you pay ₹2,000 for 'training and ID'. What is this most likely?",
      "A scam; real employers don't charge you to get a job", ["A normal fee", "A government scheme", "A bonus offer"],
      "Report it on the cyber crime portal, and never pay."),
    Q("easy", "Can you share screenshots of client tasks with friends to ask for help?", "No; task data is confidential under your NDA",
      ["Yes, if the friend is trusted", "Yes, on WhatsApp only", "Yes, after work hours"], "Ask in the project's own channel instead."),
    Q("medium", "Your accuracy drops in the last hour of a 9-hour shift. What helps most?", "Short planned breaks and doing harder tasks earlier in the day",
      ["Working faster at the end", "Skipping lunch to finish early", "Turning off QA feedback"], "Tired eyes make more mistakes."),
    Q("medium", "Under India's Digital Personal Data Protection Act, 2023, what should an annotator do with names and phone numbers seen in tasks?",
      "Use them only for the task, never copy or share them, and follow the project's privacy rules", ["Save them for later", "Post examples online",
                                                                                                        "Sell them to marketers"],
      "Personal data must be handled only for its purpose."),
    Q("easy", "What does throughput mean?", "How many tasks you finish in a set time", ["How accurate your labels are", "How long your breaks are", "Your monthly pay"],
      "Projects track both throughput and quality."),
    Q("medium", "Your rework rate is 12% while the team average is 4%. What does it mean?", "Many of your tasks are sent back to be fixed; find and fix the common errors",
      ["You are the fastest", "Your work is better than average", "You get a bonus"], "Rework costs the project time and money."),
    Q("easy", "Content moderation work shows you disturbing images. What is healthy practice?", "Use the breaks and wellness support offered, and tell your lead if it affects you",
      ["Hide it and keep going", "Share the images with friends to cope", "Work extra hours to finish faster"], "Looking after yourself is part of doing the job well."),
    Q("medium", "As a new QA reviewer, how should you give feedback to an annotator?", "Point to the task, the rule and the fix, politely and specifically",
      ["Say 'your work is bad'", "Reject everything without notes", "Silently fix their work every time"], "Clear feedback helps people improve."),
    Q("hard", "Option 1: 60 tasks an hour at 99% accuracy. Option 2: 80 tasks an hour at 92%. Each error costs 3 tasks of rework. Which gives more net good work per hour?",
      "60 an hour at 99%", ["80 an hour at 92%", "Both are the same", "It can't be worked out"],
      "Net = correct tasks - 3 x errors: 59.4 - 1.8 = 57.6 vs 73.6 - 19.2 = 54.4.",
      chk=("calc", "'60 an hour at 99%' if 60*0.99 - 3*60*0.01 > 80*0.92 - 3*80*0.08 else 'other'")),
    Q("hard", "A lead asks you to mark unfinished tasks as done so the daily target looks met. What do you do?",
      "Decline politely, report the real count, and raise it with the project manager if pushed", ["Do it; the lead asked", "Do it only on busy days",
                                                                                                  "Add random labels to look busy"],
      "False numbers hurt the client's model and your trust."),
])
QS["s9"] = ("annproj", [
    Q("easy", "Which work sample is safe to share in an annotation interview?", "Your own labels on a public or self-made dataset",
      ["Screenshots of a client's confidential tasks", "A friend's work under your name", "Real customer chats from a past job"], "Samples must be your own and shareable."),
    Q("medium", "What should your image labelling project include?", "The guideline you followed, label counts per class, sample images and the export format",
      ["Only the raw images", "Only the tool's logo", "Just a final score"], "Show the rules, the work and the output."),
    Q("medium", "An interviewer asks how you checked your own quality. What is a strong answer?",
      "I re-labelled a random 10% a day later, found a 4% error rate, mostly on occluded objects, and fixed the rule I misread",
      ["I am always careful", "I didn't need to check", "The tool checks everything"], "Specific numbers and a fix show real quality habits."),
    Q("easy", "What makes the rationales in your AI answer rating project strong?", "Each names the exact error or strength and the rubric point it relates to",
      ["Each just says good or bad", "They are copied from another rater", "They are very long with no clear point"], "Short and specific wins."),
    Q("hard", "In a test task one case is unclear and there is no one to ask. What should you show?",
      "Pick the most reasonable reading, apply it consistently and add a short note explaining it", ["Leave the task blank", "Change your answer each time",
                                                                                                     "Submit without mentioning it"],
      "Consistency plus a clear note is what reviewers look for."),
])

TASKS = {
    "s1": ["Do a 10-minute typing test every day for 2 weeks and log speed and accuracy in a sheet; aim for 35+ words per minute at 97%+ accuracy.",
           "Read a public labelling guideline from an open dataset and write 5 edge cases with how you would label each."],
    "s2": ["Finish the first two chapters of a free AI basics course (such as Elements of AI) and write a one-page note, in your own words, on how labels train a model.",
           "Look at 50 labels in a public image dataset and list 5 wrong or unclear labels you would raise with a lead."],
    "s3": ["Write a 2-page guideline for sorting food photos into 6 Indian dishes, with definitions, 5 edge cases and example images.",
           "With a friend, both label the same 50 items using your guideline, work out percent agreement and fix the rules where you disagreed."],
    "s4": ["In CVAT, label 100 images with boxes and polygons for 3 classes and export them in COCO and YOLO formats.",
           "Annotate a 30-second traffic video with tracks for every vehicle using interpolation, then check every 10th frame and fix drift."],
    "s5": ["Label 200 Hinglish reviews (public or self-written) for sentiment and entities in Doccano or Label Studio, and list 10 tricky items with reasons.",
           "Transcribe a 10-minute public talk in English and 5 minutes in your mother tongue with speaker labels and timestamps, then re-listen and count your errors."],
    "s6": ["Write 20 prompts on everyday Indian topics (UPI, train booking, exam prep), get two answers each from a free chatbot, rank them on a 1-5 rubric with one-line reasons.",
           "Fact-check every claim in 10 AI answers using official or reliable sources, and rewrite two of them as ideal answers."],
    "s7": ["Rate 30 search results for 10 local queries (shops, government services, train timings) on a 5-point scale using the public rater guidelines, with one-line reasons.",
           "Pick your strongest domain (coding, maths, finance or a language), get 10 AI answers in it, mark each right or wrong with the exact error, and fix two."],
    "s8": ["Track one week of practice work (tasks, time, errors found on re-check) in a sheet and write three changes to improve accuracy.",
           "Write a one-page note on DPDP Act, 2023 basics for annotators (what personal data is, consent, keeping data safe) from the official government text."],
}


def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if not x["chk"]:
                continue
            if x["chk"][0] == "python":
                res = subprocess.run(["python3", "-I", "-c", x["code"]], capture_output=True, text=True, timeout=20)
                got = res.stdout.strip()
            else:
                got = eval(x["chk"][1])  # noqa: S307 - our own constant expressions
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
