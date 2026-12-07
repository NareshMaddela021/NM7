# Generator for the Machine Learning Engineer learning path: writes
# frontend/src/content/roadmaps/ml-engineer.json and frontend/src/content/quizzes/ml-engineer.json.
# Run: python3 scripts/paths/ml-engineer.py
import json
import os
import re

RID = "ml-engineer"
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


PYDOC = web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/")
NUMPY = web("NumPy: the absolute basics", "https://numpy.org/doc/stable/user/absolute_beginners.html")
SKL = web("scikit-learn user guide", "https://scikit-learn.org/stable/user_guide.html")
MLCC = web("Google Machine Learning Crash Course", "https://developers.google.com/machine-learning/crash-course")
NG = web("Machine Learning Specialization by Andrew Ng (Coursera, free to audit)", "https://www.coursera.org/specializations/machine-learning-introduction")
TORCH = web("PyTorch tutorials", "https://pytorch.org/tutorials/")
D2L = web("Dive into Deep Learning (free book)", "https://d2l.ai/")
FASTAI = web("Practical Deep Learning (fast.ai, free)", "https://course.fast.ai/")
NPTEL = web("NPTEL (free IIT courses, search Machine Learning or Deep Learning)", "https://nptel.ac.in/")
MWML = web("Made With ML (MLOps course)", "https://madewithml.com/")
MLFLOW = web("MLflow documentation", "https://mlflow.org/docs/latest/")
DVC = web("DVC documentation", "https://dvc.org/doc")
ZOOM = web("MLOps Zoomcamp (DataTalksClub, free)", "https://github.com/DataTalksClub/mlops-zoomcamp")
RULES = web("Rules of Machine Learning (Google)", "https://developers.google.com/machine-learning/guides/rules-of-ml")
FAPI = web("FastAPI tutorial", "https://fastapi.tiangolo.com/tutorial/")
DOCKER = web("Docker get started", "https://docs.docker.com/get-started/")
K8S = web("Kubernetes documentation", "https://kubernetes.io/docs/home/")
AIRFLOW = web("Apache Airflow documentation", "https://airflow.apache.org/docs/")
SPARK = web("Apache Spark documentation", "https://spark.apache.org/docs/latest/")
HFC = web("Hugging Face LLM course", "https://huggingface.co/learn/llm-course")
WANDB = web("Weights & Biases courses", "https://wandb.ai/site/courses/")
SM = web("Amazon SageMaker documentation", "https://docs.aws.amazon.com/sagemaker/")
VERTEX = web("Vertex AI documentation", "https://cloud.google.com/vertex-ai/docs")
AZML = web("Azure Machine Learning documentation", "https://learn.microsoft.com/en-us/azure/machine-learning/")
YT_CS = yt("Corey Schafer", "coreyms")
YT_CWH = yt("CodeWithHarry", "CodeWithHarry", "Hindi")
YT_SQ = yt("StatQuest", "statquest")
YT_3B = yt("3Blue1Brown", "3blue1brown")
YT_KAR = yt("Andrej Karpathy", "AndrejKarpathy")
YT_CX = yt("CampusX", "campusx-official", "Hindi")
YT_KN = yt("Krish Naik", "krishnaik06")
YT_NANA = yt("TechWorld with Nana", "TechWorldwithNana")
YT_DLAI = yt("DeepLearning.AI", "Deeplearningai")
YT_FCC = yt("freeCodeCamp", "freecodecamp")

S = [
    step(1, "Python and software engineering for ML", "4 weeks",
         ["Python data structures", "Functions and classes", "NumPy arrays and vectorisation", "Pandas for data prep",
          "Git and GitHub", "Virtual environments and dependencies", "Writing tests with pytest", "Linux command line basics"],
         ["Type hints", "Packaging code as modules", "Profiling and speeding up code", "Linting and formatting (ruff, black)",
          "Logging"],
         ["Write ML code as functions and modules from the start, not one long notebook.",
          "Learn NumPy shapes and broadcasting well: most ML bugs are shape bugs."],
         ["Notebooks with cells that only work when run in a secret order.", "Skipping Git and tests because 'it is just ML'."],
         ["Pre-commit hooks for formatting and tests", "Working on a remote GPU machine over SSH"],
         [PYDOC, NUMPY, YT_CS, YT_CWH, YT_FCC]),
    step(2, "Maths and classical machine learning", "5 weeks",
         ["Linear algebra for ML", "Probability and statistics", "Gradient descent", "Linear and logistic regression",
          "Decision trees and random forests", "Gradient boosting (XGBoost, LightGBM)", "Train, validation and test splits",
          "Metrics (precision, recall, F1, ROC-AUC)", "Cross-validation", "scikit-learn pipelines"],
         ["Regularisation (L1, L2)", "Imbalanced data", "Hyperparameter tuning", "Feature importance and SHAP",
          "Clustering and PCA"],
         ["Always start with a simple baseline and beat it before trying deep learning.",
          "Pick the metric from the business cost of mistakes, not from habit."],
         ["Looking at the test set while tuning.", "Reporting accuracy on heavily imbalanced data."],
         ["Calibrating predicted probabilities", "Quantile regression for ranges"],
         [NG, MLCC, SKL, YT_SQ, YT_3B, YT_CX],
         milestone="ML intern, Data Scientist trainee"),
    step(3, "Deep learning with PyTorch", "5 weeks",
         ["Tensors and autograd", "Neural network layers", "Loss functions and optimisers", "Training loop",
          "Dataset and DataLoader", "CNN basics", "Overfitting: dropout and early stopping", "GPU training"],
         ["Transformers and attention", "Transfer learning and fine-tuning", "Mixed precision training",
          "Learning rate schedules", "Saving and loading checkpoints"],
         ["Write the training loop by hand once before using a high-level trainer.",
          "Overfit a tiny batch first: if the model can't, there is a bug."],
         ["Training for hours without checking a validation curve.", "Forgetting model.eval() during validation."],
         ["Gradient accumulation for big batches on small GPUs", "torch.compile for faster training"],
         [TORCH, D2L, FASTAI, YT_KAR, YT_CX, NPTEL]),
    step(4, "Data and feature pipelines", "3 weeks",
         ["SQL for ML data", "Data cleaning and validation", "Feature engineering", "Data leakage",
          "Batch processing with Spark basics", "Data versioning (DVC)", "Train-serving skew"],
         ["Feature stores", "Streaming features (Kafka basics)", "Data quality checks (Great Expectations)",
          "Labelling data"],
         ["Use the same feature code for training and serving.",
          "Check every feature: would I know this value at prediction time?"],
         ["Random splits for time-based problems.", "Features built from columns filled after the event you predict."],
         ["Point-in-time correct joins", "Polars for fast single-machine data work"],
         [SPARK, DVC, web("Great Expectations", "https://greatexpectations.io/"), YT_KN]),
    step(5, "Experiments and training at scale", "3 weeks",
         ["Experiment tracking with MLflow", "Weights & Biases", "Reproducibility (seeds, configs, data versions)",
          "Model registry", "Hyperparameter search (Optuna)", "Baselines and error analysis"],
         ["Distributed training (DDP)", "Training on cloud GPUs", "Cost of training", "Model cards"],
         ["Log every run: code version, data version, parameters and metrics.",
          "Spend more time on error analysis than on tuning."],
         ["Keeping results in a spreadsheet you update by hand.", "Leaving cloud GPUs running overnight with nothing to do."],
         ["Spot or preemptible instances to cut training cost", "Early-stopping bad trials with pruning"],
         [MLFLOW, WANDB, MWML, YT_DLAI]),
    step(6, "Model serving and deployment", "4 weeks",
         ["Batch vs real-time inference", "Serving a model with FastAPI", "Docker for ML",
          "Model formats (pickle, ONNX, TorchScript)", "Latency and throughput", "Cloud deployment", "Load testing"],
         ["Kubernetes basics", "Model servers (Triton, TorchServe, BentoML)", "Quantisation and pruning",
          "Caching and batching requests", "A/B and shadow deployments"],
         ["Measure p95 latency, not just the average.", "Load the model once at startup, not per request."],
         ["Projects that only run on your laptop.", "Shipping a model without input validation."],
         ["Autoscaling on GPU nodes", "Serving several models behind one endpoint"],
         [FAPI, DOCKER, K8S, YT_NANA],
         milestone="Junior ML Engineer"),
    step(7, "MLOps: pipelines and monitoring", "4 weeks",
         ["CI/CD for ML", "ML pipelines (Airflow or Kubeflow)", "Automated retraining", "Monitoring model performance",
          "Data drift and concept drift", "Logging predictions", "Rollback"],
         ["Drift tools (for example Evidently)", "Infrastructure as code (Terraform)", "Responsible AI and bias checks",
          "Data privacy (DPDP Act basics)", "Incident response for ML"],
         ["Log inputs, outputs and model version for every prediction.",
          "Promote a new model only if it beats the current one on a fixed test set."],
         ["Retraining automatically with no quality gate.", "Monitoring only server CPU and not model quality."],
         ["Delayed-label monitoring when the truth arrives weeks later", "Canary releases for models"],
         [ZOOM, AIRFLOW, RULES, MWML]),
    step(8, "LLMs and cloud ML platforms", "3 weeks",
         ["How LLMs work", "Embeddings and vector search", "Fine-tuning with LoRA", "Serving LLMs (vLLM)",
          "Evaluating LLM outputs", "Cloud ML platforms (SageMaker, Vertex AI, Azure ML)"],
         ["RAG pipelines", "Distillation", "GPU memory maths", "Recommendation systems basics"],
         ["Try the cheapest approach first: prompt, then RAG, then fine-tuning.",
          "Pick one cloud ML platform and learn it well."],
         ["Fine-tuning when a better prompt or RAG would do.", "Leaving paid endpoints running after a demo."],
         ["Serving small models on CPU", "Multi-LoRA serving on one GPU"],
         [HFC, SM, VERTEX, AZML, YT_KAR],
         milestone="ML Engineer"),
]

projects = [
    {"id": "s9-price-prediction-service", "title": "Price prediction service",
     "brief": "A used-car or house price model with a scikit-learn pipeline, MLflow tracking, a FastAPI service in Docker, CI tests and a public link."},
    {"id": "s9-image-classifier-with-pytorch", "title": "Image classifier with PyTorch",
     "brief": "Transfer learning on a real dataset (for example crop leaf diseases), exported to ONNX, with a latency and accuracy report."},
    {"id": "s9-retraining-pipeline-with-monitoring", "title": "Retraining pipeline with monitoring",
     "brief": "A scheduled pipeline (Airflow or Prefect) that retrains, compares with the current model, promotes only if better and reports drift."},
    {"id": "s9-fine-tuned-text-model", "title": "Fine-tuned text model",
     "brief": "Fine-tune a small model with LoRA to sort Hindi and English support tickets into categories; compare with a simple baseline and serve it."},
]
S.append({"n": 9, "title": "Projects", "time": "6-8 weeks", "milestone": "ML Engineer (junior), AI/ML Engineer",
          "note": "A project ticks only when you add its GitHub link and a live demo or API link.",
          "demoLabel": "Live demo or API link", "projects": projects,
          "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
          "tips": {"pro": ["Each README: problem, architecture diagram, metrics, how to run, and what you would improve.",
                           "Show the engineering: tests, tracking, Docker and monitoring, not just a notebook."],
                   "avoid": ["Tutorial copies with only the dataset changed.", "Model files of hundreds of MB committed to Git."],
                   "edge": ["A short demo video for each project", "A load test report with p50 and p95 latency"]},
          "resources": [web("Hugging Face Spaces (free demo hosting)", "https://huggingface.co/spaces"),
                        web("Open Government Data India", "https://data.gov.in/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2-3 weeks",
          "framework": "Problem -> Data -> Model -> Training -> Serving -> Monitoring",
          "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in [
              "Python and coding round", "ML fundamentals", "Deep learning", "ML system design",
              "MLOps and deployment", "Explaining your own projects"]]}],
          "tips": {"pro": ["For system design, start with the business goal and the metric, then data, model, serving and monitoring.",
                           "Explain each project in 3 minutes with the framework, including what went wrong."],
                   "avoid": ["Naming the biggest model for every problem.", "Forgetting latency, cost and monitoring in design answers."],
                   "edge": ["Designing a fraud model that answers in under 100 ms", "Explaining how you would retrain when labels arrive late"]},
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

R = "₹"
QUIZ = {
    "s1": ("mle-py", [
        Q("easy", "What does this print?", ["[1, 2, 3, 4]", "[1, 2, 3]", "[4]", "Error"], "b and a point to the same list.", code="a = [1, 2, 3]\nb = a\nb.append(4)\nprint(a)", lang="py"),
        Q("medium", "What does this print?", ["[[-1.5, -1.5, -1.5], [1.5, 1.5, 1.5]]", "[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]", "[[-1.0, 0.0, 1.0], [-1.0, 0.0, 1.0]]", "Error: shapes do not match"], "Column means [2.5, 3.5, 4.5] broadcast across both rows.", code="import numpy as np\nx = np.array([[1, 2, 3], [4, 5, 6]])\nprint((x - x.mean(axis=0)).tolist())", lang="py"),
        Q("easy", "What does this print?", ["(3, 4) [1, 5, 9]", "(4, 3) [4, 5, 6, 7]", "(3, 4) [4, 5, 6, 7]", "(12,) [1, 5, 9]"], "x[:, 1] takes column 1 of every row.", code="import numpy as np\nx = np.arange(12).reshape(3, 4)\nprint(x.shape, x[:, 1].tolist())", lang="py"),
        Q("medium", "What does this print?", ["{'Delhi': 20, 'Pune': 40}", "{'Pune': 40, 'Delhi': 20}", "{'Pune': 30, 'Delhi': 20}", "{'Delhi': 20, 'Pune': 10}"], "groupby sorts keys and sums each group.", code="import pandas as pd\ndf = pd.DataFrame({\"city\": [\"Pune\", \"Delhi\", \"Pune\"], \"sales\": [10, 20, 30]})\nprint(df.groupby(\"city\")[\"sales\"].sum().to_dict())", lang="py"),
        Q("easy", "Training code works on your laptop but fails on the server, which has a different scikit-learn version. Best fix?", ["Pin exact package versions in a lock or requirements file and build the same environment everywhere", "Install the latest version of everything", "Copy your laptop's site-packages folder", "Rewrite the model in another language"], "Reproducible environments prevent this class of bug."),
        Q("hard", "What does this print?", ["[1, 2]", "[2]", "[1]", "Error"], "The default list is created once and shared between calls.", code="def add(item, bag=[]):\n    bag.append(item)\n    return bag\n\nadd(1)\nprint(add(2))", lang="py"),
        Q("medium", "In pytest, how do you check that a function returns the right value?", ["With a plain assert statement, like assert predict(x) == 1", "With print and reading the output", "With try and except only", "pytest checks automatically without any statement"], "pytest rewrites assert to show helpful failure messages."),
        Q("medium", "What does this print?", ["[3, 0, 4, 0]", "[3, -1, 4, -2]", "[0, -1, 0, -2]", "[True, False, True, False]"], "np.where picks x where the condition holds, else 0.", code="import numpy as np\nx = np.array([3, -1, 4, -2])\nprint(np.where(x > 0, x, 0).tolist())", lang="py"),
        Q("hard", "What does this print?", ["30 0", "30 30", "10 10", "Error"], "A generator can be used only once; the second sum gets nothing.", code="nums = [1, 2, 3, 4]\ngen = (n * n for n in nums)\nprint(sum(gen), sum(gen))", lang="py"),
        Q("easy", "Which command shows GPU memory use and running processes on an NVIDIA machine?", ["nvidia-smi", "top -gpu", "lsgpu", "python --gpu"], "Check it before and during training."),
    ], ["Turn a notebook model into a small Python package with functions, type hints, a requirements file and 5 pytest tests; push it to GitHub.",
        "Time a Python loop and a NumPy version of the same calculation on 1 million numbers, and write down the speed-up."]),
    "s2": ("mle-ml", [
        Q("easy", "Predicting whether a UPI transaction is fraud (yes or no) is…", ["binary classification", "regression", "clustering", "dimensionality reduction"], "Two classes means binary classification."),
        Q("medium", "What does this print?", ["0.5 0.33", "0.33 0.5", "0.5 0.5", "0.67 0.33"], "Precision 1/2 (one of two predicted 1s is right); recall 1/3 (one of three real 1s found).", code="from sklearn.metrics import precision_score, recall_score\ny_true = [1, 1, 1, 0, 0, 0]\ny_pred = [1, 0, 0, 1, 0, 0]\nprint(round(precision_score(y_true, y_pred), 2), round(recall_score(y_true, y_pred), 2))", lang="py"),
        Q("easy", "What does this print?", ["1.6", "2.4", "0.4", "1.96"], "New weight = old weight minus learning rate times gradient.", code="w, grad, lr = 2.0, 4.0, 0.1\nw = w - lr * grad\nprint(round(w, 2))", lang="py"),
        Q("medium", "Why wrap preprocessing and the model in one scikit-learn Pipeline?", ["The same steps run in training, cross-validation and prediction, and preprocessing is fit only on training data", "It makes the model more complex", "Pipelines are required to use pandas", "It removes the need for a test set"], "It prevents leakage and serving mismatches."),
        Q("easy", "Gradient boosting builds trees…", ["one after another, each one fixing the errors of the previous ones", "all at once on random samples and averages them", "only one deep tree", "without using the target"], "Random forests average independent trees; boosting adds trees in sequence."),
        Q("medium", "A model's ROC-AUC is 0.5. This means…", ["it ranks positives and negatives no better than random guessing", "it is 50% accurate on every class", "it is perfect", "it predicts only positives"], "1.0 is perfect ranking; 0.5 is chance."),
        Q("easy", "The validation set is used for…", ["choosing models and hyperparameters, while the test set is kept for the final check", "training the model", "storing raw data", "nothing, it is optional decoration"], "Touch the test set only once, at the end."),
        Q("medium", "What does this print?", ["[-1.22, 0.0, 1.22]", "[0.0, 0.5, 1.0]", "[-1.0, 0.0, 1.0]", "[1.0, 2.0, 3.0]"], "StandardScaler subtracts the mean (2) and divides by the population standard deviation (0.816).", code="from sklearn.preprocessing import StandardScaler\nimport numpy as np\nX = np.array([[1.0], [2.0], [3.0]])\nprint(StandardScaler().fit_transform(X).ravel().round(2).tolist())", lang="py"),
        Q("hard", "In scikit-learn, class_weight='balanced' does what?", ["gives mistakes on the rare class more weight in the loss", "deletes rows of the common class", "copies the rare class rows 10 times", "changes the test set"], "Weights are inversely proportional to class frequency."),
        Q("hard", "SHAP values for one prediction show…", ["how much each feature pushed that prediction up or down from the average prediction", "the training time of each feature", "which rows are duplicates", "the model's accuracy"], "They give local, additive explanations."),
    ], ["Train logistic regression, random forest and LightGBM inside scikit-learn Pipelines on one tabular dataset; compare them with 5-fold cross-validation on F1 and ROC-AUC.",
        "Plot a precision-recall curve for your best model and choose a threshold for a business goal, such as catching 80% of fraud; explain the trade-off."]),
    "s3": ("mle-dl", [
        Q("easy", "In PyTorch, loss.backward()…", ["computes gradients of the loss for every parameter that requires grad", "updates the weights", "loads data", "saves the model"], "optimizer.step() then updates the weights."),
        Q("easy", "Why call optimizer.zero_grad() in every training step?", ["PyTorch adds new gradients to old ones unless you clear them", "It sets the learning rate to zero", "It deletes the model", "It is only needed on CPU"], "Forgetting it mixes gradients across steps."),
        Q("medium", "Why call model.eval() before validation?", ["It switches layers like dropout and batch norm to inference behaviour", "It stops gradients by itself", "It moves the model to GPU", "It saves a checkpoint"], "Use torch.no_grad() as well to save memory."),
        Q("medium", "Wrapping inference in torch.no_grad()…", ["stops tracking gradients, saving memory and time", "makes predictions more accurate", "trains the model faster", "turns off the GPU"], "No backward pass is needed at inference."),
        Q("easy", "A PyTorch DataLoader…", ["batches, shuffles and loads data, optionally with several worker processes", "defines the model layers", "computes the loss", "plots the results"], "The Dataset returns one item; the DataLoader makes batches."),
        Q("medium", "What does this print?", ["30 32 16", "32 32 32", "30 30 15", "29 31 16"], "Output = (n + 2p - k) // s + 1.", code="def conv_out(n, k, s=1, p=0):\n    return (n + 2 * p - k) // s + 1\n\nprint(conv_out(32, 3), conv_out(32, 3, p=1), conv_out(32, 3, s=2, p=1))", lang="py"),
        Q("medium", "How many trainable parameters does a fully connected layer from 100 inputs to 10 outputs (with bias) have?", ["1,010", "1,000", "110", "10,100"], "100 x 10 weights plus 10 biases."),
        Q("easy", "Early stopping means…", ["stopping training when validation loss stops improving for a set number of epochs", "stopping after the first epoch always", "stopping when training loss is zero", "stopping the GPU to save power"], "Keep the checkpoint with the best validation score."),
        Q("hard", "Mixed precision training (FP16 or BF16)…", ["speeds up training and cuts GPU memory by using 16-bit numbers for most operations, with loss scaling or BF16 for stability", "always reduces accuracy a lot", "only works on CPU", "removes the need for an optimiser"], "Modern GPUs have fast 16-bit tensor cores."),
        Q("hard", "You fine-tune a pretrained model on 2,000 labelled images. A good plan is…", ["train a new head with most layers frozen, then unfreeze some layers with a small learning rate", "train all layers from random weights with a high learning rate", "use the pretrained model with no training at all for a new task", "remove all pretrained layers"], "This keeps useful features and avoids destroying them early."),
    ], ["Write a full PyTorch training loop by hand (Dataset, DataLoader, model, loss, optimiser, validation, early stopping) for a small image or text dataset.",
        "Train the same model on CPU and on a free cloud GPU (for example Google Colab) and compare time per epoch."]),
    "s4": ("mle-data", [
        Q("medium", "You predict whether a customer will cancel next month. Which feature leaks the answer?", ["account_closed_date, filled in after the customer leaves", "number of logins last month", "plan price", "city"], "It is not known at prediction time."),
        Q("medium", "What does this SQL return (rows in order)?", ["(1, 2, 200.0) and (2, 1, 50.0)", "(1, 1, 100.0) and (2, 1, 50.0)", "(1, 2, 400.0) and (2, 1, 50.0)", "(1, 3, 150.0)"], "Grouped by user: user 1 has 2 orders averaging 200.", code="CREATE TABLE orders(user_id INT, amount INT, day TEXT);\nINSERT INTO orders VALUES (1, 100, '2026-01-01'), (1, 300, '2026-01-05'), (2, 50, '2026-01-02');\nSELECT user_id, COUNT(*), AVG(amount) FROM orders GROUP BY user_id ORDER BY user_id;", lang="sql"),
        Q("medium", "What does this print?", ["[nan, 15.0, 25.0, 35.0]", "[15.0, 25.0, 35.0, nan]", "[10.0, 15.0, 25.0, 35.0]", "[25.0, 25.0, 25.0, 25.0]"], "A window of 2 has no full window at the first row.", code="import pandas as pd\ns = pd.Series([10, 20, 30, 40])\nprint(s.rolling(2).mean().tolist())", lang="py"),
        Q("easy", "Train-serving skew means…", ["features are computed differently in training and in production, so the model sees different data", "the server is slower than the laptop", "the training set is too large", "the model has too many layers"], "Share one feature code path for both."),
        Q("easy", "DVC is mainly used for…", ["versioning datasets and models alongside Git", "drawing charts", "serving APIs", "writing SQL"], "Git tracks small pointer files; data lives in remote storage."),
        Q("medium", "A feature store helps by…", ["storing features once and serving the same values for training and real-time prediction", "replacing the database entirely", "training models automatically", "labelling images"], "It also keeps point-in-time correct history."),
        Q("easy", "What does this print?", ["['city_Chennai', 'city_Kochi']", "['city']", "['Chennai', 'Kochi', 'Chennai']", "['city_0', 'city_1']"], "get_dummies makes one column per category.", code="import pandas as pd\ndf = pd.DataFrame({\"city\": [\"Chennai\", \"Kochi\", \"Chennai\"]})\nprint(pd.get_dummies(df, columns=[\"city\"]).columns.tolist())", lang="py"),
        Q("hard", "You predict next week's demand for a Bengaluru grocery store. How should you split the data?", ["Train on older dates and validate on later dates, never shuffling across time", "Shuffle all rows randomly", "Use only the latest week for training", "Validate on the same rows you trained on"], "Random splits leak future information."),
        Q("hard", "In Spark, transformations like filter and select…", ["only build a plan; nothing runs until an action like count() or write()", "run immediately on each call", "always write to disk", "cannot be chained"], "Lazy evaluation lets Spark optimise the whole plan."),
        Q("easy", "Which is a useful data quality check in an ML pipeline?", ["Fail the run if more than 5% of price values are missing", "Never check data, only the model", "Delete all rows with any missing value always", "Check only the column names"], "Catching bad data early protects the model."),
    ], ["Build a feature pipeline that reads raw orders from a database, creates 5 customer features (like orders in the last 30 days) and versions the output with DVC.",
        "Find and remove one source of leakage in a past project, and measure how the test score changes."]),
    "s5": ("mle-exp", [
        Q("easy", "MLflow tracking records…", ["parameters, metrics and artifacts like model files for each run", "only the final accuracy", "user passwords", "GPU temperature only"], "Compare runs side by side in the UI."),
        Q("easy", "A model registry…", ["keeps model versions with stages or aliases like staging and production", "stores raw images", "is a type of GPU", "replaces Git"], "Deployment pulls a specific registered version."),
        Q("medium", "The same code gives different accuracy on every run. What should you fix first?", ["Set random seeds and log the data version and config", "Buy a bigger GPU", "Change the model", "Delete the logs"], "Reproducibility comes before tuning."),
        Q("medium", "Bayesian search tools like Optuna differ from grid search because they…", ["pick the next settings from earlier results, so they need fewer trials", "try every combination", "need no objective metric", "only work for linear models"], "They also support pruning bad trials early."),
        Q("medium", "What does this print?", ["True", "False", "Error", "[True True True]"], "The same seed gives the same random numbers.", code="import numpy as np\na = np.random.default_rng(42).integers(0, 100, 3)\nb = np.random.default_rng(42).integers(0, 100, 3)\nprint((a == b).all())", lang="py"),
        Q("easy", "A baseline model is…", ["a simple model, like predicting the average, that complex models must beat", "the final production model", "a model trained on the test set", "the largest model available"], "Without a baseline you can't judge progress."),
        Q("easy", "Error analysis means…", ["studying the examples the model gets wrong to find patterns to fix", "counting lines of code", "deleting wrong predictions", "only plotting the loss"], "It often points to data problems."),
        Q("medium", "PyTorch DistributedDataParallel (DDP)…", ["runs a copy of the model on each GPU on part of the batch and averages gradients", "splits one layer across CPUs", "trains several unrelated models", "only works for inference"], "It is the standard way to train on many GPUs."),
        Q("hard", "After tuning on the same validation set 200 times, accuracy moved from 91.2% to 91.5%. The main risk is…", ["overfitting to the validation set; confirm on an untouched test set", "the GPU will break", "the data will change by itself", "nothing, more tuning is always better"], "Small gains after many trials are often noise."),
        Q("hard", "A good model card includes…", ["intended use, training data, metrics across groups, limits and risks", "only the model's file size", "the team's salaries", "the source code"], "It helps others use the model safely."),
    ], ["Track 20 runs of one model in MLflow with different hyperparameters, register the best one and load it back by version.",
        "Run an Optuna study with 30 trials and write a short note: best settings, gain over the baseline and the time it cost."]),
    "s6": ("mle-serve", [
        Q("easy", "Which is a good fit for batch inference?", ["Scoring all customers every night for a marketing list", "Checking a payment for fraud while the user waits", "A chatbot reply", "Unlocking a phone with face ID"], "Batch jobs run on a schedule over many rows."),
        Q("easy", "Which needs real-time inference?", ["Checking a UPI payment for fraud within a few hundred milliseconds", "A monthly sales forecast", "A weekly churn list", "Yearly budget planning"], "The user is waiting for the answer."),
        Q("medium", "In a FastAPI model service, where should the model be loaded?", ["Once when the app starts, not inside every request", "Inside every request", "In the browser", "In a database trigger"], "Loading per request adds seconds of latency."),
        Q("medium", "p95 latency of 300 ms means…", ["95% of requests finish in 300 ms or less", "the average is 300 ms", "95 requests take 300 ms in total", "the slowest request takes 300 ms"], "Tail latency matters to users."),
        Q("medium", "What does this print?", ["130.0 280.0", "280.0 130.0", "150.0 280.0", "130.0 130.0"], "One slow request pulls the mean far above the median.", code="import numpy as np\nlat = np.array([100, 120, 130, 150, 900])\nprint(np.median(lat), lat.mean())", lang="py"),
        Q("easy", "ONNX is…", ["an open model format that runs in many runtimes, like ONNX Runtime", "a cloud provider", "a Python web framework", "a data labelling tool"], "Export once, run on many platforms."),
        Q("easy", "A Docker image for a model service should contain…", ["the code, pinned dependencies and the model (or a way to fetch it at start)", "your laptop's whole home folder", "API keys written in the Dockerfile", "the training dataset always"], "Keep secrets out of images."),
        Q("medium", "INT8 quantisation…", ["stores weights as 8-bit integers, making the model smaller and faster with a small accuracy cost", "doubles model size", "only changes the input images", "is the same as pruning"], "Always re-check accuracy after quantising."),
        Q("hard", "In a shadow deployment…", ["the new model gets a copy of live traffic but users only see the old model's answers", "the new model replaces the old one for everyone at once", "the model runs only at night", "users choose which model to use"], "Compare both safely before switching."),
        Q("hard", "Dynamic batching on a GPU model server…", ["groups requests that arrive close together into one batch, raising throughput at a small latency cost", "sends each request to a different GPU", "trains the model on live data", "turns off the GPU between requests"], "Servers like Triton support it."),
    ], ["Serve your model with FastAPI in Docker: a /predict endpoint with input validation, a /health endpoint and the model loaded once at startup.",
        "Load test the API (for example with Locust) and report p50 and p95 latency at 10 and 50 users."]),
    "s7": ("mle-ops", [
        Q("easy", "Data drift is when…", ["the input data distribution changes, for example new customer types after expanding to new cities", "the server clock is wrong", "the model file is deleted", "the code has a syntax error"], "Inputs change even if the model does not."),
        Q("easy", "Concept drift is when…", ["the relationship between inputs and the target changes, like fraudsters changing tactics", "the data gets bigger", "the GPU gets slower", "the team changes"], "The same inputs now mean something different."),
        Q("medium", "Why log each prediction with its inputs and model version?", ["To debug issues, measure accuracy when labels arrive and detect drift", "To make the API slower", "Because Git needs it", "To train on the test set"], "You can't monitor what you don't record."),
        Q("medium", "A CI pipeline for an ML repo should run…", ["code tests, data checks and a small train-and-evaluate test before merging", "only a spell check", "full training on all data for every commit", "nothing, ML can't be tested"], "Fast checks catch most breakages."),
        Q("medium", "What does this print?", ["5.1", "8.8", "1.7", "0.5"], "Mean shift 8.8 divided by the training standard deviation 1.72.", code="import numpy as np\ntrain = np.array([20, 22, 25, 23, 21])\nlive = np.array([30, 32, 29, 31, 33])\nprint(round(abs(live.mean() - train.mean()) / train.std(), 1))", lang="py"),
        Q("easy", "Rollback means…", ["switching back quickly to the last good model version when the new one misbehaves", "deleting all models", "retraining from scratch", "turning off monitoring"], "Keep old versions in the registry."),
        Q("easy", "An Airflow DAG is…", ["a set of tasks with dependencies that runs on a schedule", "a type of neural network", "a GPU driver", "a database index"], "DAG means directed acyclic graph."),
        Q("medium", "Automated retraining should…", ["retrain on a schedule or trigger, then deploy only if the new model beats the current one on a fixed test set", "deploy every new model immediately", "run only when the CEO asks", "skip evaluation to save time"], "A quality gate prevents silent regressions."),
        Q("hard", "Under India's Digital Personal Data Protection (DPDP) Act, 2023, personal data used in an ML system should be…", ["processed for a stated purpose with consent or another allowed ground, kept only as long as needed, and protected", "collected freely with no purpose", "kept forever in case it is useful", "shared publicly to improve models"], "Purpose, minimal data and safeguards are the core ideas."),
        Q("hard", "A loan model approves 60% of similar applicants from one group and 30% from another. The first step is…", ["investigate features and data for bias and measure metrics per group before release", "release it and see", "remove the monitoring", "add more layers"], "Fairness checks belong in the release process."),
    ], ["Build an Airflow (or Prefect) pipeline that retrains your model weekly, evaluates it against the current model and promotes it only if better.",
        "Create a drift report comparing last month's inputs with the training data (for example with Evidently) and set an alert threshold."]),
    "s8": ("mle-llm", [
        Q("medium", "For semantic search over 1 lakh support tickets, you usually store…", ["an embedding vector per ticket in a vector index and find nearest neighbours of the query", "every ticket as an image", "only ticket ids", "one big text file searched with Ctrl+F"], "Similar meanings land close together in vector space."),
        Q("easy", "LoRA fine-tuning…", ["trains small added low-rank matrices instead of all weights, cutting memory and cost", "retrains every weight from scratch", "removes layers from the model", "only changes the tokenizer"], "Adapters are a few MB and easy to swap."),
        Q("medium", "Roughly how much GPU memory do the weights of a 7-billion-parameter model need in 16-bit precision?", ["14 GB", "7 GB", "28 GB", "3.5 GB"], "2 bytes per parameter; activations and KV cache need more."),
        Q("medium", "vLLM speeds up LLM serving mainly through…", ["efficient KV-cache memory management (PagedAttention) and continuous batching", "smaller tokenizers", "running on CPU only", "removing attention"], "More requests fit on one GPU."),
        Q("easy", "SageMaker, Vertex AI and Azure Machine Learning are…", ["managed cloud platforms to train, deploy and monitor ML models", "programming languages", "annotation tools", "databases only"], "Pick one and learn it well."),
        Q("medium", "What does this print?", ["0.5", "1.0", "0.0", "0.71"], "Dot product 1 divided by (sqrt 2 x sqrt 2).", code="import numpy as np\na = np.array([1.0, 0.0, 1.0])\nb = np.array([1.0, 1.0, 0.0])\nprint(round(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), 2))", lang="py"),
        Q("easy", "Knowledge distillation means…", ["training a small student model to copy a large teacher model's outputs", "cleaning text data", "removing duplicate rows", "compressing images"], "You get a cheaper model with most of the quality."),
        Q("easy", "Collaborative filtering recommends items based on…", ["patterns of what similar users liked", "only the item's price", "random choice", "the item's file size"], "Used for products, movies and songs."),
        Q("hard", "How should you evaluate a fine-tuned LLM before shipping it?", ["Compare it with the base model on a held-out task test set, plus human or LLM-judge review of samples", "Check that training loss went down", "Ask it one question", "Measure only its file size"], "Training loss alone does not show task quality."),
        Q("hard", "A bot must answer from company policies that change every week. The best approach is…", ["RAG, because updated documents can be indexed without retraining", "fine-tune the model every day", "train a model from scratch", "hard-code the answers"], "Fine-tuning suits style and format; RAG suits changing facts."),
    ], ["Fine-tune a small open model (for example DistilBERT, or a small LLM with LoRA) to sort support tickets into 5 categories; compare with a TF-IDF plus logistic regression baseline.",
        "Deploy one model on a cloud ML platform's free tier or a free Hugging Face Space, call it from a script, then delete any paid endpoint."]),
    "s9": ("mle-proj", [
        Q("easy", "What makes an ML engineering project stand out?", ["A deployed model with an API, tests, tracking, monitoring and a README with an architecture diagram", "A notebook with 99% accuracy", "A long list of libraries", "A copied tutorial"], "Engineers are hired for systems, not notebooks."),
        Q("medium", "Which way of describing an ML engineering project is strongest?", [f"Built a used-car price API (LightGBM, MAE {R}38,000) with MLflow tracking, FastAPI in Docker, CI tests and weekly retraining; p95 latency 45 ms", "Made an ML model", "Know PyTorch and TensorFlow", "Did a machine learning course"], "Specific numbers that can be checked."),
        Q("easy", "Your trained model file is 400 MB. In GitHub you should…", ["keep it out of Git and store it in a model registry, DVC remote or release asset", "commit it in the main branch", "split it into 400 commits", "email it to the interviewer"], "Repos should stay small and clean."),
        Q("medium", "In an interview, explain your project as…", ["problem -> data -> model -> training -> serving -> monitoring", "a list of libraries", "only the final accuracy", "how many hours it took"], "The framework shows end-to-end thinking."),
        Q("hard", "The interviewer asks how you would know your deployed model got worse. The best answer…", ["track input drift and prediction distribution, compare predictions with real outcomes when labels arrive, and alert on drops", "wait for users to complain", "retrain every hour without checks", "check the server's CPU only"], "Monitoring model quality is a core ML engineer skill."),
    ], []),
}


def main():
    topics = sum(len(g["topics"]) for s in S for g in s["groups"])
    ids = [t["id"] for s in S for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), "duplicate topic ids"
    road = {
        "id": RID, "title": "Machine Learning Engineer",
        "line": f"Train, ship and run machine learning models: Python, classical ML, PyTorch, data pipelines, experiment tracking, serving, MLOps and LLMs. 10 steps, {topics} topics, practice questions in every step.",
        "motto": "A model is not done until it is running, monitored and useful.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "B.Tech or M.Tech student or graduate who codes", "time": "7-9 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in Python as a developer or analyst", "time": "4-6 months", "quick": ["s1"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds ML models or backend systems", "time": "2-3 months", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: few companies hire ML Engineer freshers directly. Also apply for AI/ML intern, Data Scientist trainee, Data Engineer and Python Developer roles while you learn, and grow into ML engineering.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Write clean, tested Python for ML", "Train and compare classical and deep learning models",
                   "Build reliable data and feature pipelines", "Track experiments and register models",
                   "Serve models as fast, monitored APIs", "Fine-tune and deploy modern models on the cloud"],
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
