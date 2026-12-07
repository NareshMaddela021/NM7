#!/usr/bin/env python3
"""DevOps Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/devops-engineer.py            write both files
python3 scripts/paths/devops-engineer.py --verify   also run every code question (bash, python) and check its answer
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROLE = "devops-engineer"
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

NANA = yt("TechWorld with Nana", "TechWorldwithNana")
ABHISHEK = yt("Abhishek Veeramalla", "AbhishekVeeramalla")
KUNAL = yt("Kunal Kushwaha", "KunalKushwaha")

S = []
S.append(step(1, "Linux and shell scripting", "3-4 weeks",
    [("Core", ["Linux file system and paths", "Files, permissions and ownership", "Users, groups and sudo", "Processes and signals", "Package managers (apt, dnf)",
               "systemd services and journalctl", "Bash scripting basics", "Pipes, redirection, grep, awk and sed"]),
     ("Advanced", ["Cron and scheduled jobs", "Exit codes and set -euo pipefail", "Disk, memory and log troubleshooting", "SSH keys and server hardening",
                   "Editing on servers with vim or nano"])],
    dict(pro=["Run a Linux VM or WSL and do everything in the terminal for a month.", "Write a small script for every task you repeat twice."],
         avoid=["Copying commands like rm -rf without knowing what they do.", "Scripts with no error checks that keep going after a failure."],
         edge=["One-line pipelines that answer questions from logs", "Finding why a service fails at boot in minutes"]),
    [web("Linux Journey (free)", "https://linuxjourney.com/"), web("Introduction to Linux (Linux Foundation, free)", "https://training.linuxfoundation.org/training/introduction-to-linux/"),
     web("Bash reference manual (GNU)", "https://www.gnu.org/software/bash/manual/"), yt("freeCodeCamp", "freecodecamp"), yt("NetworkChuck", "NetworkChuck"),
     yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")],
    note="Almost every server, container and pipeline runs Linux. Use it daily, not only in videos."))
S.append(step(2, "Networking and Git", "2-3 weeks",
    [("Core", ["IP addresses, subnets and CIDR", "DNS", "HTTP, HTTPS and status codes", "Ports and common protocols", "Load balancers and reverse proxies",
               "Git basics: commit, branch, merge", "Pull requests and code review"]),
     ("Advanced", ["Merge conflicts and rebase", "Branching strategies (trunk-based, GitFlow)", "Debugging with curl, dig and ss", "Nginx basics",
                   "TLS certificates and Let's Encrypt"])],
    dict(pro=["Use Git for everything, even your notes and scripts.", "When a site fails, check DNS, then the port, then the app, in that order."],
         avoid=["Force-pushing to shared branches.", "Committing passwords or keys, even 'just for a test'."],
         edge=["Explaining what happens when you type a URL, step by step", "Resolving a messy merge conflict calmly"]),
    [web("Pro Git book (free)", "https://git-scm.com/book/en/v2"), web("GitHub Skills (free courses)", "https://skills.github.com/"),
     web("HTTP guide (MDN)", "https://developer.mozilla.org/en-US/docs/Web/HTTP"), web("Nginx documentation", "https://nginx.org/en/docs/"), KUNAL,
     yt("CodeWithHarry", "CodeWithHarry", "Hindi")]))
S.append(step(3, "Automation with Python and YAML", "2-3 weeks",
    [("Core", ["Python basics for DevOps", "Working with files and JSON", "Calling APIs with requests", "Running shell commands from Python", "YAML syntax",
               "Environment variables and config files"]),
     ("Advanced", ["Command-line tools with argparse", "Error handling and logging in scripts", "Cloud SDK scripting (boto3 or Azure SDK)", "Jinja2 templates",
                   "Makefiles"])],
    dict(pro=["Automate one real chore: backups, health checks or a report.", "Read secrets from environment variables, never from the script."],
         avoid=["Huge scripts with no functions or logging.", "Unquoted YAML values like yes, no or on that turn into true or false."],
         edge=["A small CLI tool your team actually uses", "Scripts that are safe to run twice"]),
    [web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"), web("Requests documentation", "https://requests.readthedocs.io/"),
     web("Boto3 documentation (AWS SDK for Python)", "https://boto3.amazonaws.com/v1/documentation/api/latest/index.html"), yt("Corey Schafer", "coreyms"),
     yt("CodeWithHarry", "CodeWithHarry", "Hindi")]))
S.append(step(4, "CI/CD pipelines", "3-4 weeks",
    [("Core", ["What CI and CD are", "GitHub Actions workflows", "Jobs, steps and runners", "Running tests and linting in CI", "Build artifacts and versioning",
               "Jenkins pipelines (Jenkinsfile)", "Secrets in pipelines"]),
     ("Advanced", ["Caching and matrix builds", "Deployment strategies: blue-green, canary, rolling", "GitLab CI basics", "Environments and manual approvals",
                   "Semantic versioning and release notes"])],
    dict(pro=["Keep the pipeline fast: under 10 minutes for every pull request.", "Fail early: lint and unit tests before slow steps."],
         avoid=["Secrets written in pipeline files.", "Deploying straight to production with no tests or rollback plan."],
         edge=["Canary releases with automatic rollback", "One reusable workflow shared by many repos"]),
    [web("GitHub Actions documentation", "https://docs.github.com/en/actions"), web("Jenkins user documentation", "https://www.jenkins.io/doc/"),
     web("GitLab CI/CD documentation", "https://docs.gitlab.com/ee/ci/"), web("Continuous Integration (Martin Fowler)", "https://martinfowler.com/articles/continuousIntegration.html"),
     NANA, ABHISHEK],
    milestone="Build and Release Engineer, DevOps intern"))
S.append(step(5, "Docker and containers", "3 weeks",
    [("Core", ["Containers vs virtual machines", "Images, containers and registries", "Writing a Dockerfile", "Ports, volumes and environment variables",
               "Docker Compose for multi-container apps", "Docker networking basics"]),
     ("Advanced", ["Multi-stage builds", "Small and secure base images", "Image tagging strategy", "Health checks", "Scanning images with Trivy"])],
    dict(pro=["Put rarely changing steps first in the Dockerfile so caching works.", "Tag images with the Git commit or version, not only latest."],
         avoid=["Running apps as root inside containers.", "Saving database data inside a container with no volume."],
         edge=["Cutting an image from 1 GB to under 150 MB", "A Compose file that starts the whole app with one command"]),
    [web("Docker: get started (official docs)", "https://docs.docker.com/get-started/"), web("Dockerfile reference", "https://docs.docker.com/reference/dockerfile/"),
     web("Trivy (open-source scanner)", "https://trivy.dev/"), NANA, yt("TrainWithShubham", "TrainWithShubham", "Hindi")]))
S.append(step(6, "Kubernetes", "4-5 weeks",
    [("Core", ["Why Kubernetes", "Pods, ReplicaSets and Deployments", "Services and Ingress", "ConfigMaps and Secrets", "kubectl essentials",
               "Namespaces and resource limits", "Liveness and readiness probes"]),
     ("Advanced", ["Helm charts", "Horizontal Pod Autoscaler", "Persistent volumes", "RBAC basics", "GitOps with Argo CD", "Managed Kubernetes (EKS, AKS, GKE)"])],
    dict(pro=["Practise on minikube or kind on your laptop; it costs nothing.", "Learn to debug with kubectl describe, logs and events first."],
         avoid=["Pods with no resource requests or limits.", "Storing real passwords in plain ConfigMaps."],
         edge=["Zero-downtime rolling updates with good probes", "Rolling back a bad release in one command"]),
    [web("Kubernetes basics tutorial (official)", "https://kubernetes.io/docs/tutorials/kubernetes-basics/"),
     web("kubectl quick reference", "https://kubernetes.io/docs/reference/kubectl/quick-reference/"), web("Helm documentation", "https://helm.sh/docs/"),
     web("minikube documentation", "https://minikube.sigs.k8s.io/docs/"), NANA, KUNAL, ABHISHEK],
    milestone="Junior DevOps Engineer"))
S.append(step(7, "Cloud and infrastructure as code", "4 weeks",
    [("Core", ["Core cloud services (compute, storage, network)", "IAM and least privilege", "VPC, subnets and security groups",
               "Terraform basics: providers, resources, plan, apply", "Terraform state and remote backends", "Ansible playbooks and inventory"]),
     ("Advanced", ["Terraform modules and variables", "Multiple environments (dev, staging, prod)", "Ansible roles and idempotency", "Cost basics and tagging",
                   "Policy as code basics"])],
    dict(pro=["Set a billing alert before you create anything.", "Run terraform plan and read it fully before every apply."],
         avoid=["Clicking changes in the console that Terraform doesn't know about.", "Leaving practice servers running for weeks."],
         edge=["Reusable Terraform modules for a whole team", "Rebuilding an environment from code in minutes"]),
    [web("Terraform tutorials (HashiCorp, free)", "https://developer.hashicorp.com/terraform/tutorials"),
     web("Ansible getting started (official docs)", "https://docs.ansible.com/ansible/latest/getting_started/index.html"), web("AWS Skill Builder (free courses)", "https://skillbuilder.aws/"),
     web("Microsoft Learn: Azure DevOps Engineer Expert (AZ-400)", "https://learn.microsoft.com/en-us/credentials/certifications/devops-engineer/"), ABHISHEK, yt("freeCodeCamp", "freecodecamp")],
    note="Pick one cloud (AWS or Azure) for this step. Terraform and Ansible work the same way on both."))
S.append(step(8, "Monitoring, security and reliability", "3 weeks",
    [("Core", ["Metrics, logs and traces", "Prometheus basics", "Grafana dashboards", "Alerts that matter", "Central logging (ELK or Loki)",
               "Incident response and on-call basics", "DevSecOps: secrets, scanning and least privilege"]),
     ("Advanced", ["SLIs, SLOs and error budgets", "Blameless postmortems", "OpenTelemetry basics", "Backup and disaster recovery", "Dependency and code scanning in CI"])],
    dict(pro=["Alert on what users feel (errors, slowness), not on every CPU spike.", "Write a short postmortem for every real incident, even small ones."],
         avoid=["Alerts nobody acts on; people learn to ignore them.", "Backups that have never been test-restored."],
         edge=["An SLO dashboard managers understand", "Catching a leaked secret in CI before it ships"]),
    [web("Prometheus documentation", "https://prometheus.io/docs/introduction/overview/"), web("Grafana documentation", "https://grafana.com/docs/grafana/latest/"),
     web("Site Reliability Engineering book (Google, free)", "https://sre.google/sre-book/table-of-contents/"), web("OpenTelemetry documentation", "https://opentelemetry.io/docs/"),
     web("OWASP Top 10", "https://owasp.org/www-project-top-ten/"), NANA],
    milestone="DevOps Engineer"))

PROJECTS = [
    {"id": "s9-ci-cd-pipeline-for-a-web-app", "title": "CI/CD pipeline for a web app",
     "brief": "A GitHub Actions pipeline that lints, tests, builds a Docker image, scans it, pushes it to a registry and deploys to a server on every merge to main."},
    {"id": "s9-kubernetes-deployment-with-helm", "title": "Kubernetes deployment with Helm",
     "brief": "Deploy a 3-tier app (frontend, API, database) on minikube or a managed cluster with Helm, Ingress, probes, autoscaling and secrets."},
    {"id": "s9-terraform-cloud-infrastructure", "title": "Terraform cloud infrastructure",
     "brief": "Terraform modules for a VPC, subnets, a load balancer and servers with remote state, plus an Ansible playbook to configure them; destroy after the demo."},
    {"id": "s9-monitoring-and-alerting-stack", "title": "Monitoring and alerting stack",
     "brief": "Prometheus and Grafana for your app with a dashboard, 3 alerts tied to SLOs and a short postmortem of a failure you caused on purpose."},
]
S.append({"n": 9, "title": "Projects", "time": "5-6 weeks", "milestone": "DevOps Engineer (fresher), Build and Release Engineer",
          "note": "A project ticks only when you add its GitHub link and a live link, pipeline run or demo video link.", "demoLabel": "Live, pipeline or video link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": dict(pro=["Write a README with an architecture diagram, how to run it and what broke along the way.", "Record a short video of the pipeline running end to end."],
                       avoid=["Cloud keys in the repo.", "Leaving cloud resources running after the demo."],
                       edge=["Showing a rollback live", "Measuring build time before and after caching"]),
          "resources": [web("GitHub Actions documentation", "https://docs.github.com/en/actions"), web("Kubernetes documentation", "https://kubernetes.io/docs/home/")],
          "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Requirement -> Pipeline -> Infrastructure -> Deployment -> Monitoring -> Security -> Rollback",
          "groups": groups(10, [("Rounds", ["Linux and scripting", "Git and CI/CD", "Docker and Kubernetes", "Cloud, Terraform and Ansible",
                                            "Troubleshooting scenarios", "Explaining your own projects"])]),
          "tips": dict(pro=["Practise troubleshooting stories: 'the deploy failed, what do you check first?'", "Draw your pipeline and architecture while you explain them."],
                       avoid=["Listing tools without saying why you chose them.", "Claiming Kubernetes experience from videos only."],
                       edge=["Explaining a real outage you caused in a lab and how you fixed it", "Comparing two deployment strategies and their trade-offs"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "DevOps Engineer",
    "line": f"Automate how software is built, tested, shipped and run: Linux and shell scripting, networking and Git, Python automation, CI/CD pipelines, Docker, Kubernetes, Terraform and Ansible on the cloud, monitoring and DevSecOps. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Automate the boring parts. Ship small, ship often, sleep well.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Student or new graduate (B.Tech, BCA, MCA)", "time": "7-9 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in IT support, testing or development", "time": "4-5 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already manages Linux servers or deployments", "time": "2-3 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: few companies hire freshers straight into DevOps. Also apply for Cloud Support Associate, Build and Release Engineer, Linux Administrator and DevOps trainee roles, and grow from there.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Work fast in Linux and write Bash and Python automation", "Use Git branches and pull requests like a team", "Build CI/CD pipelines that test and deploy every change",
               "Package apps with Docker and run them on Kubernetes", "Create cloud infrastructure with Terraform and configure it with Ansible",
               "Monitor systems, handle incidents and keep pipelines secure"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", lang="")
# lang "bash" / "python": running `code` must print `correct` (whitespace collapsed); "none" output must be empty.

SLOTS = [3, 1, 2, 0, 0, 2, 1, 3, 2, 0, 1, 3]


def Q(level, q, correct, wrong, why, code="", lang="", expect=None):
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang, expect=expect)


QS = {}
QS["s1"] = ("shell", [
    Q("easy", "What does this print?", "15", ["x * y", "53", "8"], "$(( )) does integer arithmetic in Bash.", "x=5\ny=3\necho $((x * y))", "bash"),
    Q("easy", "Which command shows the last 50 lines of app.log and keeps printing new lines as they arrive?", "tail -n 50 -f app.log",
      ["head -n 50 app.log", "cat -50 app.log", "less +50 app.log"], "-f follows the file live."),
    Q("medium", "What does this print?", "3 web", ["1 cache", "web", "5"], "uniq -c counts repeats after sort; sort -rn puts the biggest count first.",
      "printf 'web\\ndb\\nweb\\ncache\\nweb\\n' | sort | uniq -c | sort -rn | head -1", "bash"),
    Q("medium", "A file has permissions -rw-r-----. Who can read it?", "The owner and members of the file's group", ["Everyone", "Only root", "Only the owner"],
      "rw- for the owner, r-- for the group, --- for others."),
    Q("medium", "What does this print?", "a-b-c-", ["a b c", "abc", "a-b-c"], "echo -n prints without a newline, so the parts join on one line.",
      "for f in a b c; do\n  echo -n \"$f-\"\ndone\necho", "bash"),
    Q("easy", "Which signal does kill send when you don't name one?", "SIGTERM (15), asking the process to stop cleanly", ["SIGKILL (9)", "SIGHUP (1)", "SIGSTOP (19)"],
      "Use kill -9 only when a process ignores SIGTERM."),
    Q("medium", "What does this script print?", "Nothing; it stops at false", ["done", "false", "An error, then done"],
      "With set -e the script exits as soon as a command fails.", "set -e\nfalse\necho \"done\"", "bash", expect=""),
    Q("easy", "Which command makes the nginx service start at every boot?", "systemctl enable nginx", ["systemctl start nginx", "service boot nginx", "journalctl -u nginx"],
      "start runs it now; enable sets it to start at boot."),
    Q("hard", "What does this print?", "75", ["100", "30", "45"], "awk adds column 2 only where it is above 28: 30 + 45.",
      "printf 'ram 30\\nsita 45\\nravi 25\\n' | awk '$2 > 28 {sum += $2} END {print sum}'", "bash"),
    Q("hard", "A script works when you run it but fails from cron with 'command not found'. What is the most likely cause?",
      "cron runs with a minimal PATH; use full paths or set PATH in the script", ["cron can't run Bash", "The server clock is wrong", "The script needs chmod 777"],
      "cron's environment is not your login shell's environment."),
])
QS["s2"] = ("netgit", [
    Q("easy", "Which HTTP status code family means the server itself failed?", "5xx, such as 500 or 503", ["2xx, such as 200", "3xx, such as 301", "4xx, such as 404"],
      "4xx means the request was wrong; 5xx means the server had a problem."),
    Q("medium", "How many IP addresses are in a /26 block?", "64", ["26", "32", "128"], "32 - 26 = 6 host bits, and 2^6 = 64.",
      "import ipaddress\nprint(ipaddress.ip_network('10.0.0.0/26').num_addresses)", "python"),
    Q("medium", "What does this print?", "False", ["True", "10.0.1.0", "An error"], "10.0.1.0/24 covers 10.0.1.0 to 10.0.1.255 only.",
      "import ipaddress\nnet = ipaddress.ip_network('10.0.1.0/24')\nprint(ipaddress.ip_address('10.0.2.5') in net)", "python"),
    Q("easy", "Which Git command shows your current branch and which files have changed?", "git status", ["git push", "git init", "git clone"],
      "Run it often; it also tells you what is staged."),
    Q("medium", "Main has 3 commits. You create a feature branch, add 2 commits there, then switch back to main. How many commits does git log show on main?", "3",
      ["5", "2", "0"], "Commits on the feature branch are not on main until you merge."),
    Q("easy", "What is DNS used for?", "Turning a name like example.com into an IP address", ["Encrypting traffic", "Storing passwords", "Compressing files"],
      "Many 'site down' problems are really DNS problems."),
    Q("medium", "What does git revert <commit> do?", "Creates a new commit that undoes that commit, keeping history",
      ["Deletes the commit from history", "Resets the whole repo", "Pushes the commit"], "Safe for shared branches, unlike rewriting history."),
    Q("easy", "Why put a reverse proxy like Nginx in front of an app server?", "For TLS, routing requests and serving static files",
      ["To compile code", "To store database rows", "To run cron jobs"], "It also adds caching, limits and load balancing."),
    Q("hard", "An app works by IP address but not by name from one office. dig app.example.com there shows an old IP. What is the most likely cause?",
      "A stale DNS cache, or the old record's TTL hasn't expired yet", ["The app crashed", "Port 22 is closed", "Git is out of date"],
      "Lower the TTL before planned IP changes."),
    Q("hard", "Others also work on your feature branch. What is the safest way to bring in the latest main?",
      "Merge main into the branch (rebase only branches no one else has pulled)", ["Rebase, then git push --force", "Delete and recreate the branch daily",
                                                                                   "Copy changed files by hand"],
      "Force-pushing rewritten history breaks other people's copies."),
])
QS["s3"] = ("pyauto", [
    Q("easy", "What does this print?", "3", ["2", "web1", "['web1', 'web2', 'db1']"], "len counts list items.",
      "servers = ['web1', 'web2', 'db1']\nprint(len(servers))", "python"),
    Q("medium", "What does this print?", "6", ["33", "replicas", "3"], "json.loads gives a dict; replicas is the number 3.",
      "import json\ndata = json.loads('{\"replicas\": 3, \"env\": \"prod\"}')\nprint(data['replicas'] * 2)", "python"),
    Q("medium", "What does this print?", "['web1', 'web2']", ["['web1']", "['db1', 'cache1']", "2"], "The list comprehension keeps names starting with web.",
      "hosts = ['web1', 'db1', 'web2', 'cache1']\nprint([h for h in hosts if h.startswith('web')])", "python"),
    Q("easy", "In YAML, what does indentation show?", "Nesting: which keys belong under which parent", ["Comments", "Nothing; it is only for looks", "Where strings start"],
      "Use spaces, never tabs, and keep them consistent."),
    Q("medium", "What does this print?", "443", ["80", "['80', '443']", "ports"], "ports is a list; index 1 is the second item.",
      "import yaml\ndoc = yaml.safe_load('''\nports:\n  - 80\n  - 443\n''')\nprint(doc['ports'][1])", "python"),
    Q("easy", "Why should a script read a password from an environment variable instead of having it written in the code?",
      "So the secret isn't stored in Git and can differ per environment", ["It makes the script faster", "Python can't store strings",
                                                                           "Environment variables are always encrypted"],
      "Keep secrets in a secret store or CI secrets, never in code."),
    Q("medium", "What does this print?", "3", ["0", "1", "None"], "returncode is the exit code of the command.",
      "import subprocess\nr = subprocess.run(['bash', '-c', 'exit 3'])\nprint(r.returncode)", "python"),
    Q("easy", "Which Python library is most often used to call a REST API?", "requests", ["numpy", "matplotlib", "tkinter"],
      "requests.get(url, timeout=5) is the usual start."),
    Q("hard", "What does this print?", "3 -1", ["3 2", "5 2", "2 -1"], "retry(5) returns on the third loop (i == 2); retry(2) never reaches i == 2.",
      "def retry(times):\n    attempts = 0\n    for i in range(times):\n        attempts += 1\n        if i == 2:\n            return attempts\n    return -1\n\nprint(retry(5), retry(2))",
      "python"),
    Q("hard", "What does this print?", "{'country': False}", ["{'country': 'NO'}", "{'country': None}", "An error"],
      "PyYAML follows YAML 1.1, where NO means false. Quote values like 'NO', 'yes' and 'on'.", "import yaml\nprint(yaml.safe_load('country: NO'))", "python"),
])
QS["s4"] = ("cicd", [
    Q("easy", "What does continuous integration mean?", "Every change is merged often and checked automatically by builds and tests",
      ["Deploying once a year", "Testing only by hand before release", "Writing code without Git"], "Small, frequent merges find problems early."),
    Q("easy", "Where do GitHub Actions workflow files live in a repo?", ".github/workflows/", [".git/hooks/", "src/actions/", "/etc/github/"],
      "Each YAML file there is one workflow."),
    Q("medium", "When does the test job in this workflow run?", "On every push to main and on pull requests", ["Only when someone clicks Run", "Every night", "Only on tags"],
      "The on: block lists the events: push to main, and pull_request.",
      "on:\n  push:\n    branches: [main]\n  pull_request:\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: npm test"),
    Q("medium", "Where should a deploy token used by the pipeline be kept?", "In the CI tool's encrypted secrets, read as a variable at run time",
      ["In the workflow YAML file", "In the README", "In a public Gist"], "Secrets are hidden in logs and never stored in the repo."),
    Q("easy", "What happens in a canary deployment?", "A small share of users get the new version first while you watch metrics",
      ["Everyone gets the new version at once", "The old version is deleted first", "Only testers ever see it"], "If metrics look bad, you roll back before most users notice."),
    Q("medium", "How does blue-green deployment let you roll back quickly?", "By switching traffic back to the old (blue) environment",
      ["By rebuilding the old version from scratch", "By restoring a database backup only", "By asking users to clear their cache"], "Both versions stay ready side by side."),
    Q("medium", "What is a matrix build in CI used for?", "Running the same job on several versions or platforms, like Python 3.11 and 3.12",
      ["Encrypting secrets", "Merging branches", "Drawing a pipeline diagram"], "One job definition, many combinations."),
    Q("easy", "In a Jenkinsfile, what goes inside the stages block?", "The ordered steps of the pipeline, such as Build, Test and Deploy",
      ["The list of Jenkins users", "Plugin downloads", "The server's IP address"], "Each stage shows up separately in the Jenkins UI."),
    Q("hard", "Version 2.4.1 of a library adds a new feature with no breaking changes. Under semantic versioning, what is the next version?", "2.5.0",
      ["2.4.2", "3.0.0", "2.4.1.1"], "MAJOR.MINOR.PATCH: new features bump MINOR and reset PATCH."),
    Q("hard", "A pipeline takes 25 minutes, and 15 of them are spent reinstalling the same dependencies every run. What is the best first fix?",
      "Cache dependencies, keyed on the lock file", ["Remove the tests", "Run the pipeline once a week", "Delete the lock file"],
      "The cache is rebuilt only when the lock file changes."),
])
QS["s5"] = ("docker", [
    Q("easy", "How is a container different from a virtual machine?", "It shares the host's kernel, so it is lighter and starts faster",
      ["It has its own full kernel", "It can't run Linux apps", "It needs its own physical server"], "VMs virtualise hardware; containers isolate processes."),
    Q("easy", "Which command lists running containers?", "docker ps", ["docker images", "docker build", "docker rm"], "docker ps -a also shows stopped ones."),
    Q("medium", "What does docker run -p 8080:80 nginx mean?", "Port 8080 on the host goes to port 80 inside the container",
      ["Container port 8080 goes to host port 80", "nginx runs 8080 copies", "The image is 80 MB"], "The format is host:container."),
    Q("medium", "Why copy requirements.txt and install packages before copying the rest of the code in a Dockerfile?",
      "So the install layer stays cached when only the code changes", ["Docker needs files in alphabetical order", "It makes the image public",
                                                                       "Python requires it"],
      "Layers rebuild from the first changed step onwards."),
    Q("medium", "A database container's data disappears when the container is removed. What fixes it?", "Store the data in a volume",
      ["Restart Docker", "Use a bigger image", "Run the container as root"], "Container file systems are temporary; volumes persist."),
    Q("easy", "What is Docker Compose used for?", "Defining and running multi-container apps from one YAML file",
      ["Building Kubernetes clusters", "Writing Python code", "Replacing Git"], "docker compose up starts every service together."),
    Q("medium", "What is the main benefit of a multi-stage build?", "The final image keeps only what's needed to run, not the build tools, so it is smaller",
      ["It builds several apps at once", "It lets you edit running images", "It skips the Dockerfile"], "Smaller images pull faster and have fewer vulnerabilities."),
    Q("easy", "Why avoid deploying images tagged only :latest in production?", "The tag can point to a different image later, so deploys aren't repeatable",
      ["It is slower to pull", "Docker doesn't allow it", "It deletes old images"], "Use a version or commit tag you can roll back to."),
    Q("hard", "In Compose, the api service connects to the database at localhost:5432 and fails, though the db service is running. Why?",
      "Inside a container, localhost is that container itself; use the service name, like db:5432", ["Docker reserves port 5432", "Compose doesn't support databases",
                                                                                                       "The api image is too new"],
      "Compose gives each service a DNS name on the shared network."),
    Q("hard", "A Dockerfile has ENTRYPOINT [\"python\", \"app.py\"] and CMD [\"--port\", \"8000\"]. What runs with: docker run img --port 9000?",
      "python app.py --port 9000", ["python app.py --port 8000", "--port 9000", "python app.py --port 8000 --port 9000"],
      "Arguments after the image name replace CMD and are added to ENTRYPOINT."),
])
QS["s6"] = ("kube", [
    Q("easy", "What is the smallest unit you deploy in Kubernetes?", "A Pod", ["A Node", "A Cluster", "A Namespace"], "A Pod wraps one or more containers."),
    Q("easy", "Which object keeps 3 copies of your app running and handles rolling updates?", "Deployment", ["ConfigMap", "Secret", "Namespace"],
      "A Deployment manages ReplicaSets for you."),
    Q("medium", "Where can a Service of type ClusterIP be reached from?", "Only from inside the cluster", ["Directly from the internet", "Only from the control plane",
                                                                                                           "From every node's public IP on a fixed port"],
      "Use Ingress, LoadBalancer or NodePort for outside traffic."),
    Q("medium", "A pod shows CrashLoopBackOff. What should you run first?", "kubectl logs <pod> --previous, and kubectl describe pod <pod>",
      ["kubectl delete namespace default", "docker system prune", "kubectl scale --replicas=0"], "The previous container's logs show why it crashed."),
    Q("easy", "Non-secret settings like LOG_LEVEL belong in a...", "ConfigMap", ["Secret", "PersistentVolume", "Ingress"], "Secrets are for passwords and keys."),
    Q("medium", "What happens when a readiness probe fails?", "The pod stops getting traffic until it is ready again, without a restart",
      ["The pod restarts immediately", "The Deployment is deleted", "The cluster adds nodes"], "A failing liveness probe is what restarts a container."),
    Q("medium", "In this container spec, what is the most memory the container may use?", "512Mi", ["256Mi", "250m", "768Mi"],
      "requests is what the scheduler reserves; limits is the cap.", "resources:\n  requests:\n    memory: \"256Mi\"\n    cpu: \"250m\"\n  limits:\n    memory: \"512Mi\"\n    cpu: \"500m\""),
    Q("easy", "What is Helm?", "A package manager for Kubernetes that installs apps from charts", ["A container runtime", "A monitoring tool", "A cloud provider"],
      "Charts are templates plus a values file."),
    Q("hard", "Kubernetes Secrets are stored base64-encoded by default. What does that mean for security?",
      "Base64 is encoding, not encryption; limit access with RBAC and turn on encryption at rest", ["They are fully encrypted already", "No one can read them",
                                                                                                     "They are safe to commit to Git"],
      "Anyone who can read the Secret can decode it in one command."),
    Q("hard", "An HPA targets 50% CPU. 2 pods are running at 90% CPU each. About how many pods will it scale to?", "4", ["2", "3", "8"],
      "desired = ceil(2 x 90 / 50) = ceil(3.6) = 4.", "import math\nprint(math.ceil(2 * 90 / 50))", "python"),
])
QS["s7"] = ("infra", [
    Q("easy", "Before an apply, you run terraform plan. What does it do?", "Shows what Terraform will create, change or destroy, without doing it",
      ["Applies the changes right away", "Deletes the state file", "Installs Terraform"], "Read the plan before every apply."),
    Q("easy", "What does the principle of least privilege mean?", "Give each user or service only the permissions it needs",
      ["Give everyone admin to save time", "Use one shared root account", "Remove all passwords"], "Smaller permissions mean smaller damage if a key leaks."),
    Q("medium", "Why keep Terraform state in a remote backend with locking when working in a team?", "So everyone uses the same state and two people can't apply at once",
      ["It makes Terraform install faster", "Local state is not allowed", "It removes the need for plan"], "Two applies on one state can corrupt it."),
    Q("medium", "A security group allows inbound port 22 from 0.0.0.0/0. What is the risk?",
      "SSH is open to the whole internet; limit it to known IPs or use a bastion or session manager", ["None; port 22 is for web traffic", "It blocks all traffic",
                                                                                                        "It only allows outbound traffic"],
      "Bots scan for open SSH all day."),
    Q("easy", "How does Ansible usually connect to Linux servers?", "Over SSH, with no agent installed on the servers",
      ["Through an agent required on each server", "Over FTP", "Over Bluetooth"], "Agentless is one reason Ansible is easy to start with."),
    Q("medium", "When is an Ansible task idempotent?", "When running it again makes no changes if the server is already in the right state",
      ["When it runs only once ever", "When it always restarts the server", "When it deletes old files every time"], "Run a playbook twice; the second run should show changed=0."),
    Q("medium", "With this Terraform code and no other input, how many instances are created?", "1", ["3", "4", "0"],
      "var.env defaults to dev, so the condition picks 1.",
      "variable \"env\" {\n  default = \"dev\"\n}\n\nresource \"aws_instance\" \"web\" {\n  count         = var.env == \"prod\" ? 3 : 1\n  ami           = \"ami-123456\"\n  instance_type = \"t3.micro\"\n}"),
    Q("easy", "Why tag cloud resources with project and owner?", "To track costs and know who owns what", ["Tags make servers faster", "Servers can't start without tags",
                                                                                                          "Tags replace IAM"],
      "Untagged resources are how surprise bills happen."),
    Q("hard", "Someone changed a server's size by hand in the cloud console. What does the next terraform plan show?",
      "Drift: it plans to change the server back to what the code says", ["It updates your code automatically", "Nothing; Terraform ignores console changes",
                                                                           "It deletes the state file"],
      "Make changes in code, or update the code to match."),
    Q("hard", "You rename a resource block from aws_instance.web to aws_instance.app. What does a plain plan show?",
      "Destroy the old instance and create a new one, unless you add a moved block or use terraform state mv", ["No changes", "An in-place rename",
                                                                                                                 "An error that blocks every plan"],
      "Terraform tracks resources by address; tell it about the move."),
])
QS["s8"] = ("observe", [
    Q("easy", "Which tool stores time-series metrics and is often used with Grafana?", "Prometheus", ["Git", "Terraform", "Ansible"],
      "Prometheus scrapes metrics; Grafana draws them."),
    Q("easy", "What does a blameless postmortem focus on?", "What happened and how to stop it happening again, not who to blame",
      ["Finding someone to punish", "Hiding the incident", "Only the customer emails"], "People share more when they aren't afraid."),
    Q("medium", "An SLO of 99.9% monthly availability allows about how much downtime in a 30-day month?", "About 43 minutes",
      ["About 4 minutes", "About 7 hours", "About 1 day"], "30 x 24 x 60 x 0.001 = 43.2 minutes.", "print(f'About {round(30 * 24 * 60 * 0.001)} minutes')", "python"),
    Q("medium", "Which alert is worth waking someone at 3 AM?", "Checkout error rate above 5% for 5 minutes",
      ["CPU above 70% for 10 seconds on one server", "A disk that is 40% full", "A new user signed up"], "Page on user pain; send the rest to a dashboard or ticket."),
    Q("easy", "Logs, metrics and traces are often called...", "the three pillars of observability", ["the three kinds of backup", "three Git branches", "three CI stages"],
      "Together they tell you what broke and where."),
    Q("medium", "What does this Prometheus query show?", "The per-second rate of HTTP 500 responses over the last 5 minutes",
      ["Total 500 errors since the server started", "Average response time", "The number of servers"], "rate() turns a growing counter into a per-second rate.",
      "rate(http_requests_total{status=\"500\"}[5m])"),
    Q("medium", "A secret API key was pushed to a public GitHub repo. What do you do first?", "Revoke and rotate the key at once, then clean it from history",
      ["Delete the file and hope no one saw it", "Make the repo private and stop there", "Wait for the next release"], "Bots find leaked keys within minutes."),
    Q("easy", "What does an image or dependency scan in CI look for?", "Known vulnerabilities (CVEs) in packages and base images",
      ["Spelling mistakes in comments", "Slow SQL queries", "Unused Git branches"], "Fail the build on high or critical findings."),
    Q("hard", "Your SLO is 99.9% and by day 10 you have used 80% of this month's error budget. What is a sensible response?",
      "Slow down risky releases and put effort into reliability until the budget recovers", ["Release features faster", "Quietly change the SLO to 90%",
                                                                                              "Turn off the alerts"],
      "The error budget is a shared signal to balance speed and stability."),
    Q("hard", "Backups run every night, but no one has tried a restore in a year. What is the real risk?",
      "You don't know if the backups work or how long a restore takes; test restores regularly", ["None; backups always work", "Backups use too little disk",
                                                                                                  "Restores aren't needed in the cloud"],
      "A backup is only proven by a successful restore."),
])
QS["s9"] = ("devproj", [
    Q("easy", "What makes a DevOps project stand out in an interview?", "A clear README with a diagram, a working pipeline and proof it ran (logs, screenshots or a video)",
      ["A list of 20 tools with no working demo", "Only a certificate", "Copied code with the name changed"], "Show it working and explain why each part is there."),
    Q("medium", "After a cloud demo, what should you do to avoid a surprise bill?", "Destroy the resources (terraform destroy) and keep a billing alert on",
      ["Leave everything running", "Delete only the README", "Share the account password"], "Rebuild from code next time you need it."),
    Q("medium", "Your pipeline needs a cloud key. How should the public repo handle it?", "Keep it in CI secrets or use OIDC roles; never commit it",
      ["Commit it in a hidden file", "Put it in the README for others", "Base64-encode it in the YAML"], "Base64 is not protection."),
    Q("easy", "The interviewer asks what you would improve in your project. What is a strong answer?",
      "Name a real gap, like no canary releases yet, and how you would add it", ["Nothing, it's perfect", "I don't know", "Add more tools"],
      "Knowing the limits of your work shows experience."),
    Q("hard", "Your Kubernetes demo fails live because the image can't be pulled. What is the best move?",
      "Stay calm, check kubectl describe for the error, explain the likely cause (tag or registry login) and how you'd fix it",
      ["Blame the cloud", "End the interview", "Say it works on your laptop and move on"], "Calm troubleshooting is the real skill on show."),
])

TASKS = {
    "s1": ["Write a Bash script that reports disk use, memory and the top 5 CPU processes, and exits with code 1 if any disk is above 80% full.",
           "Create a systemd service for a small Python web app, enable it at boot, break it on purpose and find the cause with journalctl."],
    "s2": ["Set up a GitHub repo with a protected main branch, open two pull requests from feature branches, cause and resolve a merge conflict, and note the steps in the README.",
           "Debug a local Nginx site with curl, dig and ss: change its port, break a name in /etc/hosts and fix it, and note what each command showed."],
    "s3": ["Write a Python script that reads a YAML list of URLs, checks each with requests and writes a JSON report; exit with code 1 if any check fails.",
           "Turn the script into a CLI with argparse (--file, --timeout), add logging, and run it from cron every 15 minutes."],
    "s4": ["Create a GitHub Actions workflow that runs lint and tests on every pull request and builds a release artifact on merge to main, with a status badge in the README.",
           "Write a Jenkinsfile with Build, Test and Deploy stages for the same app, run it in Jenkins inside Docker, and add a manual approval before Deploy."],
    "s5": ["Write a multi-stage Dockerfile for a small Python or Node API on a slim base image, running as a non-root user, and compare image sizes before and after.",
           "Write a docker-compose.yml with the API, PostgreSQL on a volume and Nginx in front; scan the API image with Trivy and fix one finding."],
    "s6": ["On minikube or kind, deploy an app with a Deployment, Service, ConfigMap and Secret, add liveness and readiness probes, and do a rolling update to a new tag.",
           "Package the same app as a Helm chart with dev and prod values files, install both into separate namespaces, and set CPU and memory limits."],
    "s7": ["Write Terraform for a VPC with public and private subnets, a security group and one free-tier server, with variables, outputs and remote state; plan, apply and destroy.",
           "Write an Ansible playbook with a role that installs Nginx and deploys a templated config and a static site; run it twice to show changed=0."],
    "s8": ["Run Prometheus, Grafana and Node Exporter with Docker Compose, build a dashboard for CPU, memory and request rate, and add one alert rule.",
           "Add secret scanning, dependency scanning and a Trivy image scan to your pipeline, fail on high findings, and write a one-page postmortem for a failure you cause on purpose."],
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
            if not x["lang"]:
                continue
            cmd = ["bash", "-c", x["code"]] if x["lang"] == "bash" else ["python3", "-I", "-c", x["code"]]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            got = " ".join(res.stdout.split())
            want = x["correct"] if x["expect"] is None else x["expect"]
            ok = got == want
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {want!r}")
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
