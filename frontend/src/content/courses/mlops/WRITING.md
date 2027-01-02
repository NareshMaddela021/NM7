# Writing the MLOps course

This guide is for everyone who writes MLOps course content. Follow it exactly: the tests check most of it
(`src/lib/mlopscourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`, and this
course's own rules in `src/lib/mlopscourse/check.js`). The course is built like the NLP course
(`content/courses/nl/WRITING.md`), which is built like Deep learning and Machine learning; where they differ, this file
says so. The finished sample is 7.3 Data drift: copy its shape and depth.

The source of every lesson is the video script (`mlops-lessons.md`, one section per video: the exact voice lines,
code, tables, graphs and numbers, and at the end the real project files and `flats.csv`). Pages and videos must
match: teach the same examples and numbers, with a bit more detail, never word for word.

The course is a DRAFT until Naresh says it goes live: every part goes in as a draft pull request.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know Python (nm7 Python course) and the machine learning basics
(nm7 Machine learning course: features and labels, train and test, linear regression, overfitting, a first prediction
API), and nothing about running a model for real users yet. Telugu-first, long format.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Telugu leads every sentence** of the step text and of the Start here pages. Every sentence starts in Telugu;
  English appears only for technical words. Never write an English sentence followed by its Telugu in brackets. A
  step's text opens with a Telugu sentence (checked). Practice questions, quizzes, key points and the recap are in
  English (as in Machine learning, Deep learning and NLP).
- **New words: the English term is the heading.** Students use the English word, so each step-through file has
  `words`, 1 to 6 entries `{ "en": "data drift", "meaning": "..." }`: the English term as students will meet it
  (PSI, distribution, seed, config file), with no Telugu heading, and one plain meaning below it. There is no `te`
  field (checked by `wordsProblems` in `lib/mlopscourse/check.js`; a bracket gloss only when it is the short name or
  the code, like `virtual environment (venv)` or `percentile (p50, p95, p99)`).
- **Never coin a Telugu name for a technical term**, in a step, a cheat sheet, a quiz, a key point, the recap or a
  Start here page: not "స్థిరత్వ సూచిక" for PSI, "పంపిణీ" for distribution, "విత్తనం number" for seed or "అమరికల
  file" for config file. Write the English term inside the Telugu sentence ("PSI 0.2 దాటితే ..."), and explain it in
  plain Telugu the first time. Ordinary Telugu words that are not the name of a term stay Telugu.
- **calculate and count, never the లెక్క forms**: not లెక్క, లెక్కలు, లెక్కించి, లెక్కిస్తుంది, but "average
  calculate చేస్తుంది", "rows count చేయండి" (checked: `TEXTBOOK_TELUGU` in `lib/mlopscourse/check.js`).
- **Study words in everyday English, never the textbook Telugu word.** Use these English words as they are, inside
  Telugu sentences ("సగటు" is not used; "average" is), and write data numbers in English digits (1,087, 2.69, 0.2):

  box, ratio, percent, average, difference, count, wrong, new, old, empty, value, number, row, table, list, example, test, formula, equal, part, result, rule, warning, loss, free, calculate
- Indian examples (UPI, food delivery, a kirana shop, Hyderabad flats, a farmer's leaf photo, festivals, monsoon),
  made-up names, no real companies or brands, no emojis, no arrows (`->`, `=>`, the arrow sign: write "then" or "to").
- **Never put real-looking passwords or keys in code**: no password, token or key, not even a fake one that looks
  real (`sk-...`, `ghp_...`, `AKIA...`, `password = "..."`). Secrets come from the platform: `${{ secrets.GITHUB_TOKEN }}` in a workflow,
  `os.environ["API_KEY"]` in Python, with a sentence saying where the value is kept (checked).
- No links out of nm7 (checked: no `http`, `www.` or `.com`). Write "the Docker website", never its address. Inside
  code only (a step's code and output, a cheat sheet example, a solution), an address on the student's own computer
  is allowed as the video shows it: `http://localhost:5000`, `http://localhost:8000/predict`, or a Compose service by
  its name and port, `http://api:8000` (`CODE_ADDRESSES` in `lib/mlopscourse/check.js`); never in the text.
- Telugu text shows in Noto Sans Telugu everywhere, also inside code (`src/styles/teluguFont.test.js`).
- Lesson titles are fixed: they match the video files (`content/mlopscourse/videos.txt`, "<number> <title>.mp4", which
  Admin's Upload many matches on the number, so a file name that drops a comma, "9.1 Kubernetes the idea.mp4", still
  finds its slot). Never change a title in `order.json`, `course.json` or `videos.txt` (checked against the syllabus).

## 1. Numbers must match the videos

The videos were recorded with real runs of the project (scikit-learn, MLflow, DVC, FastAPI, Docker, GitHub Actions),
some with simulated data, and a few with examples. **Every number a lesson reports is the video's number, with the
video's label, exactly**:

- **real**: the video ran it. Say so: "వీడియోలో నిజంగా run చేస్తే ..." (the real run).
- **simulated**: made by a small simulation in the video. Say "simulated" in the text and in the title of any step
  with a graph (the graph's own title stays exactly the video's GRAPH line).
- **example**: an illustration, never a real run or a real price. Say "example" with the everyday English word
  inside the Telugu sentence ("ఇది ఒక example"), never the textbook Telugu word. **Kubernetes in 9.1
  is an example, not a real run; the LLM prices in 9.3 are examples, not real prices.**
- made-up data: the data was made by nm7 (flats.csv, months.csv). Say "made-up data" where the video does.

Never a new number in place of a video's, never a number without its label. Practice problems compute their own
numbers on the course data, and those numbers are whatever the generator prints.

| Lesson | The video's numbers (use exactly, with the label) |
| --- | --- |
| 0.1 What is MLOps | notebook model error 2.69 lakh; one flat real 69.3, model 66.6; the same model month by month 2.6, 3.0, 4.5, 9.7 lakh (made-up data) |
| 0.2 MLOps around you in India | food time 32 minutes; 4 km dry 24, rain 38, no rain data 24 (example) |
| 0.3 Your tools | Python 3.13.18; mlflow 3.19.0, dvc 3.68.0, fastapi 0.170.9, evidently 0.7.23, pytest 9.2.0 (real) |
| 1.1 Why notebooks break | size mean 100.7 then 9.35 (graph 1084, 101, 9); 64.8 and -4.8 lakh; no seed errors 3.09, 3.07, 2.61, 2.86, 2.74, 3.34; with seed 2.69; cell order 72.0 against 84.0 (real) |
| 1.2 Folders, scripts and settings | error 2.69 twice; features: size only 4.27, size and metro 3.4, all three 2.69 (real) |
| 1.3 Virtual environments and versions | `np.float_` AttributeError; scikit-learn 1.10.0 against 1.7.2: the warning, then RandomForest TypeError; requirements joblib 1.6.0, numpy 2.6.0, pandas 3.1.2, scikit-learn 1.10.0, scipy 1.18.1 (real) |
| 1.4 Testing data and models | "5 passed in 0.75s"; one bad row: error 10923.68 (graph 3 against 10924); 2 failed, 3 passed; 40 zeros give 6.04 (real) |
| 2.1 Why results get lost | tree depth errors 8.13, 5.88, 4.97, 4.38, 4.05, 3.84, 3.48, 3.78, 3.88 (real); the notebook page is an example |
| 2.2 MLflow tracking | linear 2.69, tree 3 4.97, tree full 3.96, forest 50 3.06, forest 300 3.0; the skops trusted types error (real) |
| 2.3 Comparing runs | train/test linear 2.86/2.69, forest 1.24/3.0, tree full 0.01/3.96; one answer 0.5, 3.5, 26.1 ms (linear, forest 50, forest 300); size 0.001 MB against 35 MB; worst 10.1, 11.5, 21.2; a tie 2.69 against 2.72, another seed 2.75 (real) |
| 2.4 The model registry | version 1 created; live prices 67.0, 69.5, 67.0; the alias "liv" not found (real) |
| 3.1 Why data needs versions | 1200 rows 2.69, 1800 rows 3.18; hashes 11a0cd5dc45e4b605e8e... and 14c0584b613208235437...; shuffled rows 2.75 (real) |
| 3.2 DVC step by step | md5 11a0cd5dc45e4b605e8e118de0eac48b, size 21849; the `dvc pull` failure and its fix (real) |
| 3.3 Rebuilding an old result | a lost key: 3.18, 2.75, 2.75; the `dvc repro` output (real) |
| 4.1 Live or overnight predictions | 20,000 flats: 7.4 s one by one against 0.001 s each in a batch (real) |
| 4.2 An API that does not break | 60 ms against 12 ms; health false and code 500 (real) |
| 4.3 Checking the inputs | 69.5 against 7531.0; size 0 gives -5.8, size 112 gives 1.2; the 422 messages; "1200" accepted, 69.5; training range 450 to 1,666 (real) |
| 4.4 Overnight batch predictions | 20000 read, 19995 priced, 5 rejected (ids 11, 78, 501, 9001 ...); too many bad rows stop; output row 1, 924.0, 4.3, 4, 49.4 (real) |
| 5.1 What a container is | Python 3.13.18; memory 121 MB, libraries 390, image 720 (real) |
| 5.2 Writing a Dockerfile | builds 27.9 s, 0.4 s, 0.5 s; a good order 0.5 s against a bad one 41.5 s (real) |
| 5.3 Running the model in Docker | the docker outputs and the three errors, as shown (real) |
| 5.4 Docker Compose | "1200 sq ft flat: 69.5 lakh"; the localhost mistake (real) |
| 6.1 GitHub Actions | the YAML error, as shown (real); push 1 5 passed, push 2 2 failed, 3 passed (example) |
| 6.2 A quality gate for models | four models at the gate: same 2.69, no age 3.4, tree 5 4.05, forest 3.0, live + 0.1 = 2.79; the average hiding a group: 3.36, small 3.93, big 3.4, far 6.38, worst 20.7 (real); metrics.json 2.69, worst 10.1, groups small 2.65, big 2.91, far 2.46 (example) |
| 6.3 Building and publishing the image | the image name `ghcr.io/naresh/flat-price:<tag>` as the workflow shows it (real) |
| 6.4 Safe releases and rollback | v1 2.79 against v2 5.10 (real run); 2060 against 11, v2 served 50 (simulated) |
| 7.1 Logs and health checks | log line time 2027-01-01T15:24:38, id 03a118fa, ms 70.1; three requests 70.1, 0.8, 3.0 ms (real) |
| 7.2 Speed and errors | average 113, p50 41, p95 79, p99 2070 ms; 40 slow rows (simulated); 500 errors of 100,000 = 0.5 percent and an SLO of 3.6 hours are examples |
| 7.3 Data drift | average size 1,087, 1,124, 1,238, 1,406 and error 2.6, 3.0, 4.5, 9.7 lakh (made-up data); five boxes 20 each against September 1, 3, 7, 14, 75 percent; PSI by hand 0.069 + 0.041 + 0.067 = 0.177; the real run 0.03, 0.04, 0.56, 1.83; example 3 PSI 0.03, error 9.0 lakh (real); too few rows: 20 flats 54 percent false alarms, 300 flats 0 (real) |
| 7.4 When the model gets worse | errors Jan to Aug 2.8, 2.6, 2.9, 3.7, 5.0, 6.3, 7.8, 9.6; bias Feb 0.3, Mar 0.9, May 4.7, Jun 6.1, Aug 9.6; all 300: 2.8, 2.9, 5.0, 9.6 against 20 asked: 2.4, 2.6, 6.0, 10.6; PSI 0.00 to 0.02 (simulated) |
| 7.5 Alerts that help | rule A 29 false and 1 real, rule B 0 and 1; rule C 0 false, the first hour; normal 1 percent, 8 percent for 12 hours (simulated) |
| 8.1 When to retrain | never 5.43; monthly 3.23 with 12 retrains; a trigger at 4 gives 3.54 with 3 (simulated, the monthly series as shown) |
| 8.2 A retraining pipeline | run 1: 2.87 against 2.89, STOP; run 2: 3.99 against 8.06, version 2 published; run 3: 5 percent bad rows (60 prices in rupees), STOP (real run) |
| 8.3 Old model vs new model | 2.77 / 4.69 and 7.76 / 3.86; wins 0.95; A 3.86, B 3.31 over 2000 resamples; 52 percent of 50 (simulated); the group table (example) |
| 9.1 Kubernetes, the idea | pods 2, 6, 14, 20, 2 (example; Kubernetes is never a real run in this course) |
| 9.2 Feature stores, the idea | 13.20 against 2.93; 2.52 against 2.93; 6,200 against 66,700 gives 745 lakh (simulated) |
| 9.3 LLMOps - prompts, tests and cost | 48 of 50 against 41 of 50; cost Rs 2700, 1800, 1260 at the example prices 100 and 400 per million tokens; 10,000 requests, 1500 and 300 tokens, the prompt cut to 600, 30 percent cached (example prices, never real prices) |
| 10.1 Project - flat price service | error 2.69, p95 79 ms (real) |
| 10.2 Project - drift watcher | day 1: 0.01, 0.02, 0.02, rows 300; day 2: 0.05, 0.43 ALERT, 0.01; day 3: size 7.37 (real run) |

When the numbers of a table above are not enough for a step, read the lesson's section of the script; never invent.

## 2. The 10.1 step 6 rule: students break the project themselves

In 10.1 Project - flat price service, step 6 asks the student to break the finished project on purpose (for example:
a price in rupees in one row, the `age` column removed, a wrong model path, and one good change). **The question is
which step catches each break** (the data test, the quality gate, the API check, the health check, or nothing).
**The answer sits behind a reveal** (the step's `guess`, shown only with the reveal frames), and it is the result of
really running the project with each break, written down from that run: never guessed. If a break is caught by
nothing, say so; that is a finding.

## 3. The lesson order and "what it teaches"

A lesson may use only what it or an earlier lesson taught. Every lesson uses the one project: the Hyderabad flat price
app (`flats.csv`, 1200 rows; `size, metro_km, age` to `price` in lakh; LinearRegression, `test_size` 0.25, `seed` 7).

| Lesson | Teaches |
| --- | --- |
| 0.1 What is MLOps | MLOps = taking a model live and keeping it correct; the loop data, train, deploy, watch; code, data and model all change |
| 0.2 MLOps around you in India | live models in a day; fresh data, speed, safety, cost; the four questions |
| 0.3 Your tools | the seven tools, one job each; the venv, the installs, the versions; the project folder |
| 1.1 Why notebooks break | hidden state, cell order, no seed; restart and run all |
| 1.2 Folders, scripts and settings | data/, src/, tests/, models/, config.yaml; `train.py` from the command line; `.gitignore`, keys in `.env` |
| 1.3 Virtual environments and versions | venv, `pip freeze`, pinned `requirements.txt`, version errors |
| 1.4 Testing data and models | pytest; tests for data (ranges, missing) and for the model (bigger costs more, error limit) |
| 2.1 Why results get lost | a run = code, data, settings, result; why a notebook page is not enough |
| 2.2 MLflow tracking | `log_param`, `log_metric`, `log_model`; the MLflow UI |
| 2.3 Comparing runs | test error, train against test, speed and size, the worst answer, a tie |
| 2.4 The model registry | versions and the `live` alias; going back by moving the alias |
| 3.1 Why data needs versions | the same code, other data, another result; hashes |
| 3.2 DVC step by step | `dvc init`, `dvc add`, the `.dvc` token, `dvc push` and `pull` |
| 3.3 Rebuilding an old result | `git checkout` and `dvc checkout`; `dvc.yaml` and `dvc repro` |
| 4.1 Live or overnight predictions | online against batch; when each fits |
| 4.2 An API that does not break | FastAPI `/predict` and `/health`; load the model once |
| 4.3 Checking the inputs | pydantic `Field` limits from the training range; 422 |
| 4.4 Overnight batch predictions | `batch.py`: checks, rejected rows, stop on too many bad rows, write then rename |
| 5.1 What a container is | image and container; same setup everywhere |
| 5.2 Writing a Dockerfile | FROM, WORKDIR, COPY, RUN, CMD; layer order and the cache |
| 5.3 Running the model in Docker | `docker run -p`, logs, the common errors |
| 5.4 Docker Compose | two services, `depends_on` with a health check, service names, not localhost |
| 6.1 GitHub Actions | a workflow that runs pytest on every push |
| 6.2 A quality gate for models | `metrics.json` against `live_metrics.json`; limits, not worse than live, every group |
| 6.3 Building and publishing the image | a tag starts a release; build and push the image |
| 6.4 Safe releases and rollback | canary, a small share first, the rollback rule |
| 7.1 Logs and health checks | one JSON log line per request; request ids; health |
| 7.2 Speed and errors | percentiles p50, p95, p99; error rate; an SLO |
| 7.3 Data drift | five equal boxes on the training data; PSI; the 0.1 and 0.2 rule; look at the data; too few rows |
| 7.4 When the model gets worse | error once the real price comes; bias (which side); enough rows |
| 7.5 Alerts that help | alert rules: how long and how much; false alarms against missed ones |
| 8.1 When to retrain | never, on a calendar, or on a trigger; which data window |
| 8.2 A retraining pipeline | `retrain.py`: collect, check, train, gate against live, publish |
| 8.3 Old model vs new model | the same test month; wins; resampling; groups; a small live share |
| 9.1 Kubernetes, the idea | pods, replicas, scaling (example only) |
| 9.2 Feature stores, the idea | the same feature in training and live; leaks from the future; units |
| 9.3 LLMOps - prompts, tests and cost | prompt versions, tests for answers, token cost and caching (example prices) |
| 10.1 Project - flat price service | the whole project end to end; step 6 breaks it (section 2) |
| 10.2 Project - drift watcher | `watch.py` every day: PSI per column, the square metres check, exit code |
| 10.3 MLOps interview questions | the course in interview answers |

## 4. The course data (`content/mlopscourse/datasets.json`)

Defined once; the full files are in `content/mlopscourse/data/`. Practice problems make their own rows with the
**same file name and the same columns** (a subset is fine; checked) and may read the two JSON files with their keys.
Read CSVs with pandas (`pd.read_csv`) or `csv.DictReader`.

| File | Rows are | Columns | Used in |
| --- | --- | --- | --- |
| `flats.csv` | the project data: 1200 made-up Hyderabad flats (the real file of the videos, md5 11a0cd5d...) | `size, metro_km, age, price` | everywhere |
| `months.csv` | the 7.3 video's made-up data: 300 flats asked for in each of Jan, Mar, Jun, Sep | `month, size, metro_km, age, price` | 7.3, 7.4, 8.x, 10.2 |
| `requests.csv` | the 7.2 video's simulated log: 1000 API answers (average 113 ms, p50 41, p95 79, p99 2070, 40 slow, 5 errors) | `time, id, path, code, ms` | 7.1, 7.2, 7.5 |
| `runs.csv` | training runs to compare (linear, tree full and forest 300 carry the 2.3 numbers; the rest made up) | `run, model, seed, train_error, error, worst, ms, size_mb` | 2.x |
| `hourly.csv` | requests and errors per hour (made up) | `hour, requests, errors` | 7.2, 7.5 |
| `sales.csv` | flats sold, with the live model's price (made up) | `month, size, metro_km, age, price, predicted` | 7.4, 8.x |
| `llm_calls.csv` | calls of an LLM helper (made up; prices are examples) | `call_id, prompt, input_tokens, output_tokens, cached, passed` | 9.3 |
| `metrics.json` | the new model's numbers for the gate | `error, worst, by_group` (groups below) | 6.2, 8.2 |
| `live_metrics.json` | the live model's numbers | `error, worst, by_group` | 6.2, 8.2 |

**The groups of `by_group` are the same everywhere** (6.2, 8.2, 10.1 and every practice problem): `small` = size
under 900, `big` = size 1250 or more, `far` = metro_km above 8. On the project's test part (LinearRegression,
`test_size` 0.25, `seed` 7) they give the video's example file: error 2.69, worst 10.1, small 2.65, big 2.91, far 2.46.

To add a column or a file, add it to `datasets.json` (with its meaning and a small sample) in the same pull request.
The real project files (train.py, app.py, batch.py, gate.py, retrain.py, watch.py, the tests, Dockerfile,
compose.yaml, the two workflows) are in `content/mlopscourse/project/`, exactly as the videos show them, to quote in
lessons; the app never imports them.

## 5. Where things live

| What | File |
| --- | --- |
| Course order (Start here, chapters, lessons, numbers, exam rules) | `content/mlopscourse/order.json` |
| The 40 video file names | `content/mlopscourse/videos.txt` |
| The course data | `content/mlopscourse/datasets.json`, `content/mlopscourse/data/` |
| The real project files | `content/mlopscourse/project/` |
| Step-through (Understand) and new words | `content/courses/mlops/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/mlops/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/mlopscourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/mlops/quizzes/mlops-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 to 0.3, three videos with read-along pages) | `content/mlopscourse/start/*.json` |

Chapter 0 of the syllabus is Start here: 0.1 to 0.3 (`mlops-start-what`, `mlops-start-india`, `mlops-start-tools`)
are videos with a read-along page, no practice and no quiz. Then Chapters 1 to 10, 37 lessons (40 video slots in
all). Lesson ids are `mlops-<chapter>-<n>` (`mlops-7-3` is 7.3). There is no quick check and there are no grand
assignments. A lesson is finished when its course file has `"finished": true`; then all three of its files are
checked. When a chapter is finished, add `"quiz": "mlops-q<n>"` to that chapter in
`content/courses/mlops/course.json`, and run `cd backend && uv run python scripts/dsacourse_keys.py --course mlops`
so the server knows the new lessons. The course stays a Coming soon placeholder in the role programs until the last
part removes `mlops` from the placeholders of both `programs.json` files.

## 6. Lesson anatomy (every lesson, in this order)

1. **Intro card** (course file `intro`): a picture (`caption`), a one-line `example`, the `name` and a one-line
   `definition`, and `usedIn` with Indian uses.
2. **Watch**: the video (until it is uploaded, the step-through stands in).
3. **Understand** (step-through, 4 to 7 steps). Together the steps cover: what it is (picture), why it is needed,
   where it is used (Indian examples), how it works step by step (code steps), 2 to 3 worked examples with code that
   the step text explains line by line, one `guess` step (the video's check question), one `mistake` step (the
   common mistake and its fix), and the last step names the idea. Then `keyPoints` and `recap`.
4. **Cheat sheet** and **5-question quiz** (extras).
5. **Practise**: 10 problems, 4 Easy, 4 Medium, 2 Hard.
6. **Assignment**: 1 bigger problem (Medium or Hard) that joins this lesson with earlier ones, usually on a course
   file.

Easy = one idea, a few lines, one formula. Medium = a loop, two ideas together, or a decision from numbers. Hard = a
small workflow on a course file with careful output (a report, a gate, a watcher).

## 7. Practice: plain Python, numpy and pandas in the browser

MLflow, DVC, FastAPI, uvicorn, pydantic, Docker, GitHub Actions, Evidently, pytest and Kubernetes do not run in the
browser's Python (Pyodide). So every practice problem and assignment is a Python program in which **the student writes
the MLOps logic**: input checks, comparing runs, picking a version, percentiles, error rate, PSI, a quality gate,
release and rollback rules, retrain triggers, old model against new model, token cost.

- Plain Python (`math`, `json`, `csv`, `statistics`, `collections` ...): leave `"packages"` out. Add `"numpy"` and
  `"pandas"` when the solution imports them, and `"scikit-learn"` only where the Machine learning course runs it the
  same way (`LinearRegression`, `train_test_split`, `metrics`). Never `mlflow`, `dvc`, `fastapi`, `pydantic`,
  `docker`, `evidently`, `pytest`, `yaml` or `torch` (checked).
- **Every test gives its own data**: input lines read with `input()` or course files in the test's `files`. Other data
  in every test, so a program that prints a fixed answer fails the hidden tests (checked). The problem's `files` are
  the first test's. A file is at most 20,000 characters: use a part of `flats.csv` (300 rows) and of `months.csv`.
- **Numbers with decimals need a `tolerance`** (absolute: `0.01` for 2 decimals, `0.001` for 3). Say the rounding in
  the prompt. Words, labels and line counts must match exactly. Write the word percent, never a `%` right after a
  number (checked: the tolerance compare splits on spaces).
- **Stable on every machine**: no answer on a rounding edge, no ties unless the prompt breaks them, random numbers
  seeded (`random.seed(0)`, `np.random.default_rng(0)`, `random_state=0`; checked).
- Print plain values (f-strings, `round`, `int`). Never a dtype, a numpy repr (`np.float64(0.5)`), `nan` or `inf`
  (checked).
- Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `7.3.1` ... `7.3.10`, the assignment
  `Assignment 7.3`. We write **6 tests**, the first 3 are the examples, each with a `why` that walks through the
  numbers. Hints: idea, approach, outline. Tutorial: 2 to 6 steps and a why.
- **Every number is computed by running code**, never typed: a generator script builds the rows, runs the solution
  on each test and fills `out` and the example `why` texts (the 7.3 generator is the model).
- `lib/mlopscourse/solutions.test.js` runs every solution, starter and "printed answer" in python3 with the browser's
  harness. The solution must pass every test; the starter and a printed first answer must fail; no cheat sheet
  example may pass a problem.

## 8. The tools' code: to read, with the own computer note and guided steps

The step-through and the cheat sheet show MLflow, DVC, FastAPI, pydantic, Docker, Compose, GitHub Actions YAML,
pytest and Evidently code **as comments** inside a program that runs in plain Python, after a line such as
`# MLflow, to read (run it on your own computer):`, so the step still runs in the browser (checked: a step program
imports only the standard library, numpy, pandas and sklearn, and a step that shows such code says "own computer").

- Give the student guided steps for their own computer in the step text or key points: the command to type, what it
  prints in the video, and the common error with its fix (as the video shows it).
- The numbers of that code are the video's (section 1), said so in the text.
- Every step-through program must print exactly its `answer` in python3 (checked).

## 9. Links, not repeats

Some ideas belong to other nm7 courses. Name the course and the lesson (number and title) in one sentence and move on;
never teach them again here. nm7 has no links out, so this is text with the nm7 page path, not a web address.

| Idea | Say |
| --- | --- |
| Git basics (commit, branch, push) | the Git and GitHub course, "Git and GitHub basics" (`/me/courses/git`), chapters 1 to 4 (`git-2-3` git commit, `git-4-1` branches) |
| A first prediction API (saving a model, FastAPI) | Machine learning course, 19.1 Saving a model and 19.2 A prediction API (`/me/courses/ml/ml-19-1`, `/me/courses/ml/ml-19-2`) |
| Smaller models (quantisation, pruning) | Deep learning course, 16.3 Making models smaller (`/me/courses/dl/dl-16-3`) |
| An LLM app endpoint, and caching | GenAI engineering course, 10.1 A FastAPI endpoint and 10.3 Cost, caching and logs (`/me/courses/ge/ge-10-1`, `/me/courses/ge/ge-10-3`) |

## 10. The step-through (`content/courses/mlops/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (the English term, then its meaning), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (data built inline so it is on screen; at most 40 lines) and `answer` what it
really prints (the generator runs it). `frames` and `revealFrames` are written by `node scripts/mlops-steps.mjs
<id>`; never by hand. Step text at most 700 characters: explain the code line by line there.

**Code left, graph right.** Where the video shows CODE LEFT, GRAPH RIGHT, give the step a `chart`:

```json
"chart": { "kind": "line", "title": "PSI, month by month", "labels": ["Jan", "Mar", "Jun", "Sep"],
           "series": [{ "name": "psi", "values": [0.03, 0.04, 0.56, 1.83] }],
           "line": { "name": "alarm line 0.2", "value": 0.2 } }
```

`kind` is `bars` or `line`, 2 to 12 labels, 1 to 3 series with one number per label, an optional level `line`
(checked by `chartProblems` in `lib/gecourse/check.js`). The page then puts the code on the left and the graph on
the right, stacked on phones (`ChartView.jsx`); a guess step shows its graph only with the reveal. Use the graph's
numbers and labels exactly as the video's GRAPH line gives them.

## 11. Cheat sheet and quiz (`content/courses/mlops/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`; a tool example is comments only, with the own computer
note), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right answer (vary its position) and an
`explain`. **A cheat sheet example never solves a practice problem of the same lesson** (checked twice:
`lib/lessons/cheatSheetLeak.test.js` and `lib/mlopscourse/solutions.test.js`).

## 12. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "mlops-q7", "course": "mlops", "chapter": 7, "title": "Chapter 7 quiz: Watching a live
  model", "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons,
  no answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.mlops-q7`. Until a
  chapter's quiz is written, the chapter lists no quiz (the page shows it as coming soon).
- The final exam (`content/courses/mlops/exam.json`): it opens only when every chapter is done, 85 percent to pass,
  3 tries, 24 hours between. Passing it earns the course certificate "MLOps, step by step". The bank has 50
  multiple-choice questions, 5 per chapter (ids `mlops-ch<n>-m1` to `-m5`; every bank keeps 40 to 60 questions,
  `lib/lessons/extras/examValidate.js`); a try takes 30 of them, 3 from every chapter (`settings.mix`, one rule per
  chapter; 26 of 30 right is 86.7 percent and passes, 25 is 83.3 and fails). The answers are in the file but no
  browser code imports it: `scripts/lesson_extras.py` copies it to `backend/app/lessons/course_tests.json` and the
  server marks the paper. Every number in a question is computed and checked by a script, and no exam question
  repeats a chapter quiz question.

## 13. Checks

```
node scripts/mlops-steps.mjs && node scripts/mlops-steps.mjs --check
OMP_NUM_THREADS=1 npx vitest run src/lib/mlopscourse src/lib/lessons/cheatSheetLeak.test.js \
  src/pages/me/courses/mode/MlopsCourseMode.test.jsx src/pages/me/courses/ChartView.test.jsx src/styles/teluguFont.test.js
cd ../backend && uv run python scripts/dsacourse_keys.py --course mlops && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_mlopscourse.py
```
