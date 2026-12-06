#!/usr/bin/env python3
"""Site Reliability Engineer (SRE): writes the roadmap and quiz JSON.

python3 scripts/paths/site-reliability-engineer.py            write both files
python3 scripts/paths/site-reliability-engineer.py --verify   also run every code question and check its answer
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROLE = "site-reliability-engineer"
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


SRE_BOOK = web("Site Reliability Engineering book (Google, free online)", "https://sre.google/sre-book/table-of-contents/")
SRE_WORKBOOK = web("The Site Reliability Workbook (Google, free online)", "https://sre.google/workbook/table-of-contents/")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Linux, networking and systems", time="4 weeks",
    note="SREs debug production at 2 a.m. Know Linux and networking deeply, not just the basics.",
    groups=groups(1, [("Core", ["Linux processes and signals", "File systems and disk I/O", "Memory, CPU and load average", "systemd and system logs", "TCP/IP, ports and sockets", "DNS resolution end to end", "HTTP and TLS", "Load balancers and reverse proxies"]),
                      ("Advanced", ["strace and lsof", "Performance tools (vmstat, iostat, sar)", "Kernel limits (ulimit, file descriptors)", "tcpdump and packet captures"])]),
    tips=dict(pro=["Learn the USE method: for each resource check utilisation, saturation and errors.", "Explain what happens when you type a URL, down to DNS, TCP, TLS and the load balancer."],
              avoid=["Restarting things before collecting evidence (logs, metrics, a thread dump).", "Treating networking as someone else's job."],
              edge=["Brendan Gregg's Linux performance tools map", "Reading /proc to see what a process is doing"]),
    resources=[web("Linux performance (Brendan Gregg)", "https://www.brendangregg.com/linuxperf.html"), web("Linux Journey (free)", "https://linuxjourney.com/"),
               web("Cloudflare Learning Center", "https://www.cloudflare.com/learning/"), yt("Learn Linux TV", "LearnLinuxTV"), yt("Abhishek Veeramalla", "AbhishekVeeramalla"),
               yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")]))
S.append(dict(n=2, title="Coding for SRE (Python, Bash, Go)", time="4 weeks",
    groups=groups(2, [("Core", ["Python scripting", "Bash scripting", "Working with JSON and YAML", "Calling REST APIs", "Git and pull requests", "Writing tests for scripts"]),
                      ("Advanced", ["Go basics", "Concurrency basics", "Building a small CLI tool", "Regular expressions for logs"])]),
    tips=dict(pro=["SRE is software engineering for operations: write real code with tests and reviews.", "Automate a task the second time you do it by hand."],
              avoid=["Huge Bash scripts for logic that belongs in Python or Go.", "Scripts that fail silently with no exit code or log."],
              edge=["Many cloud-native tools (Kubernetes, Prometheus, Terraform) are written in Go", "Structured logging in your own tools"]),
    resources=[web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/"), web("A Tour of Go (official)", "https://go.dev/tour/"),
               web("GNU Bash manual", "https://www.gnu.org/software/bash/manual/"), yt("Corey Schafer", "coreyms"), yt("freeCodeCamp", "freecodecamp"), yt("CodeWithHarry", "CodeWithHarry", "Hindi")]))
S.append(dict(n=3, title="SRE principles: SLIs, SLOs and error budgets", time="3 weeks", milestone="DevOps / SRE trainee, Production Support Engineer",
    groups=groups(3, [("Core", ["What SRE is (vs DevOps and operations)", "SLIs (latency, availability, errors)", "SLOs and SLAs", "Error budgets", "Toil and how to cut it", "The four golden signals", "Availability maths (the nines)"]),
                      ("Advanced", ["Error budget policies", "Burn-rate alerts", "User journeys as SLIs", "Production readiness reviews"])]),
    tips=dict(pro=["Read the free Google SRE book chapters on SLOs and toil; interviewers quote them.", "Pick SLIs from what users feel (failed payments, slow pages), not from CPU graphs."],
              avoid=["Setting 100% as a target.", "SLOs that nobody looks at or acts on."],
              edge=["Writing an error budget policy that product teams agree to", "Measuring SLIs at the load balancer vs in the client"]),
    resources=[SRE_BOOK, SRE_WORKBOOK, web("Site Reliability Engineering: Measuring and Managing Reliability (Google Cloud, Coursera audit)", "https://www.coursera.org/learn/site-reliability-engineering-slos"),
               yt("Google Cloud Tech", "googlecloudtech")]))
S.append(dict(n=4, title="Monitoring and observability", time="4 weeks",
    groups=groups(4, [("Core", ["Metrics, logs and traces", "Prometheus and PromQL", "Grafana dashboards", "Alerting rules and Alertmanager", "Centralised logging (ELK or Loki)", "Distributed tracing", "OpenTelemetry"]),
                      ("Advanced", ["Histograms and percentiles (p95, p99)", "Metric cardinality and cost", "Synthetic checks and uptime probes", "Alert fatigue and good alerts"])]),
    tips=dict(pro=["Every alert should need a human now and link to a runbook.", "Build one dashboard per service: golden signals on top, details below."],
              avoid=["Alerting on every CPU spike.", "Putting user IDs or request IDs in metric labels."],
              edge=["Exemplars that link a slow metric to a trace", "Recording rules to make heavy queries cheap"]),
    resources=[web("Prometheus documentation", "https://prometheus.io/docs/introduction/overview/"), web("Grafana documentation", "https://grafana.com/docs/grafana/latest/"),
               web("OpenTelemetry documentation", "https://opentelemetry.io/docs/"), yt("TechWorld with Nana", "TechWorldwithNana"), yt("Grafana", "Grafana")]))
S.append(dict(n=5, title="Containers and Kubernetes", time="5 weeks", milestone="Junior SRE, DevOps Engineer",
    groups=groups(5, [("Core", ["Docker images and containers", "Pods, Deployments and Services", "ConfigMaps and Secrets", "Liveness and readiness probes", "Resource requests and limits", "Horizontal Pod Autoscaler", "kubectl debugging (logs, describe, events)", "Ingress"]),
                      ("Advanced", ["Helm", "Pod disruption budgets", "Node failures and draining", "Service mesh basics (Istio, Linkerd)", "Managed Kubernetes (EKS, AKS, GKE)"])]),
    tips=dict(pro=["Run a local cluster with kind or minikube and break it on purpose: kill pods, fill nodes, bad images.", "Always set requests, limits and probes before going to production."],
              avoid=["Using the latest tag for images in production.", "Liveness probes that check a database, so one slow DB restarts every pod."],
              edge=["Topology spread so replicas land in different zones", "Debugging with kubectl debug and ephemeral containers"]),
    resources=[web("Kubernetes basics tutorial (official)", "https://kubernetes.io/docs/tutorials/kubernetes-basics/"), web("Introduction to Kubernetes (Linux Foundation, free)", "https://training.linuxfoundation.org/training/introduction-to-kubernetes/"),
               yt("Kunal Kushwaha", "KunalKushwaha"), yt("TechWorld with Nana", "TechWorldwithNana"), yt("Abhishek Veeramalla", "AbhishekVeeramalla"), yt("Piyush Garg", "piyushgargdev", "Hindi")]))
S.append(dict(n=6, title="Infrastructure as code and CI/CD", time="4 weeks",
    groups=groups(6, [("Core", ["Terraform basics (providers, resources, state)", "Terraform modules", "Configuration with Ansible", "CI/CD pipelines (GitHub Actions, Jenkins)", "Deployment strategies (rolling, blue-green, canary)", "Rollbacks", "GitOps with Argo CD"]),
                      ("Advanced", ["Feature flags", "Policy as code", "Secrets management (Vault, cloud secret stores)", "Immutable infrastructure"])]),
    tips=dict(pro=["Every change to infra goes through Git, review and a pipeline, never the console.", "Make rollback one command and practise it."],
              avoid=["Keeping Terraform state on one laptop.", "Deploying to all users at once with no canary."],
              edge=["Automatic canary analysis with metrics", "Drift detection on a schedule"]),
    resources=[web("Terraform tutorials (HashiCorp)", "https://developer.hashicorp.com/terraform/tutorials"), web("GitHub Actions documentation", "https://docs.github.com/en/actions"),
               web("Argo CD documentation", "https://argo-cd.readthedocs.io/"), yt("TechWorld with Nana", "TechWorldwithNana"), yt("Abhishek Veeramalla", "AbhishekVeeramalla")]))
S.append(dict(n=7, title="Incident response and on-call", time="3 weeks", milestone="Site Reliability Engineer",
    groups=groups(7, [("Core", ["On-call rotations and paging", "Incident severity levels", "Incident roles (commander, communications)", "Runbooks and playbooks", "Status pages and updates", "Blameless postmortems", "Action items and follow-up"]),
                      ("Advanced", ["MTTD, MTTR and MTBF", "Mitigate first, root cause later", "Five whys and contributing factors", "Game days"])]),
    tips=dict(pro=["In an incident, stop the bleeding first: roll back, fail over or scale.", "Write postmortems that a new joiner can learn from."],
              avoid=["Blaming a person instead of fixing the system that allowed the mistake.", "Postmortem action items with no owner or date."],
              edge=["Paging policies that respect sleep and avoid burnout", "Incident drills for festive-sale peaks on Indian e-commerce and payments apps"]),
    resources=[web("PagerDuty Incident Response guide (free)", "https://response.pagerduty.com/"), web("Atlassian incident management handbook", "https://www.atlassian.com/incident-management"),
               SRE_BOOK, yt("Google Cloud Tech", "googlecloudtech")]))
S.append(dict(n=8, title="Capacity, performance and resilience", time="4 weeks",
    groups=groups(8, [("Core", ["Capacity planning", "Load testing (k6, JMeter)", "Caching (Redis, CDN)", "Database reliability (replicas, backups, failover)", "Timeouts, retries and backoff", "Rate limiting and graceful degradation", "Multi-zone and multi-region design"]),
                      ("Advanced", ["Circuit breakers", "Chaos engineering", "Disaster recovery (RTO, RPO)", "Cost and reliability trade-offs"])]),
    tips=dict(pro=["Load test before every big event and keep headroom for peaks like festive sales or IPL match nights.", "Set a timeout on every network call."],
              avoid=["Retrying instantly without backoff, which turns a blip into an outage.", "Backups that have never been restored."],
              edge=["Load shedding by request priority", "Running chaos experiments in production with a small blast radius"]),
    resources=[web("k6 documentation (Grafana)", "https://grafana.com/docs/k6/latest/"), web("Principles of Chaos Engineering", "https://principlesofchaos.org/"),
               web("AWS Well-Architected: Reliability pillar", "https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html"), yt("ByteByteGo", "ByteByteGo")]))
projects = [
    {"id": "s9-slo-dashboard-for-a-web-app", "title": "SLO dashboard for a web app", "brief": "Instrument a small app with Prometheus metrics, define 2 SLOs, show the error budget left in Grafana and add burn-rate alerts."},
    {"id": "s9-kubernetes-app-with-autoscaling", "title": "Kubernetes app with autoscaling", "brief": "Deploy a 3-tier app on kind, minikube or a managed cluster with probes, limits and HPA, plus a load test that shows it scaling."},
    {"id": "s9-terraform-and-ci-cd-platform", "title": "Terraform and CI/CD platform", "brief": "Terraform builds the infrastructure; GitHub Actions tests and deploys with a canary or blue-green step and a one-command rollback."},
    {"id": "s9-incident-drill-and-postmortem", "title": "Incident drill and postmortem", "brief": "Break your own app on purpose (kill pods, fill a disk, add latency), handle it with a runbook and publish a blameless postmortem."},
]
S.append(dict(n=9, title="Projects", time="5-6 weeks", milestone="SRE (entry level), DevOps / SRE Engineer",
    note="A project ticks only when you add its GitHub link and a dashboard, demo video or write-up link.", demoLabel="Dashboard, video or write-up link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Show numbers: SLO targets, load test results, time to recover.", "Add a runbook and an architecture diagram to every repo."],
              avoid=["Cloud keys or kubeconfig files in the repo.", "Leaving clusters running and paying for them; a forgotten cluster can cost thousands of rupees a month."],
              edge=["A short video of an alert firing and you fixing it", "A teardown script anyone can run"]),
    resources=[web("GitHub", "https://github.com/"), web("kind: Kubernetes in Docker", "https://kind.sigs.k8s.io/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2-3 weeks", framework="Clarify -> Measure (SLIs) -> Design -> Failure modes -> Monitoring -> Recovery -> Trade-offs",
    groups=groups(10, [("Rounds", ["Linux and networking deep dive", "Coding and scripting round", "Live troubleshooting scenario", "Monitoring and SLO design", "System design for reliability", "Explaining incidents you handled"])]),
    tips=dict(pro=["Tell incident stories with the timeline: detect, mitigate, fix, follow-up.", "In design rounds, ask about scale and SLOs before drawing boxes."],
              avoid=["Saying a design will never fail.", "Naming tools without explaining what problem they solve."],
              edge=["Discussing error budgets with product teams", "Trading cost against extra nines"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "8-10 months"
road = {
    "id": ROLE,
    "title": "Site Reliability Engineer (SRE)",
    "line": f"Keep big apps fast, reliable and always up: Linux and networking, coding for automation, SLOs and error budgets, observability, Kubernetes, infrastructure as code, incident response and capacity planning. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Hope is not a strategy. Measure it, automate it, fix it for good.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Graduate with strong Linux and coding", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in DevOps, support, sysadmin or backend work", "time": "4-5 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs production systems or is on call", "time": "2-3 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip: SRE roles usually want 1-3 years of experience first. Freshers should also apply for DevOps trainee, Cloud Support, Linux Administrator, NOC and Production Support roles to build that experience. Most SRE teams share on-call, so ask how the rota works.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Define SLIs, SLOs and error budgets for a service", "Build monitoring, alerts and dashboards that matter", "Run and debug apps on Kubernetes",
               "Automate toil with Python, Bash and Terraform", "Lead incidents and write blameless postmortems", "Plan capacity and test failures before users find them"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", lang="") -- the correct option is placed by SLOTS so answers spread.

SLOTS = [3, 1, 2, 0, 0, 2, 1, 3, 2, 0, 1, 3]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


QS = {}
QS["s1"] = ("srelinux", [
    Q("easy", "Which command lists open files and the process holding each one?", "lsof", ["lsblk", "lscpu", "lsattr"], "lsof -i :8080 shows who holds a port."),
    Q("easy", "A process uses 100% CPU and must stop cleanly. Which signal do you send first?", "SIGTERM (plain kill PID)", ["SIGKILL (kill -9 PID)", "SIGSTOP", "SIGINT to PID 1"], "SIGTERM lets it finish requests and close files; SIGKILL is the last resort."),
    Q("medium", "An app logs 'Too many open files'. What do you check?", "The file descriptor limit (ulimit -n or LimitNOFILE) and whether the app leaks connections", ["Disk space only", "The DNS servers", "The CPU model"], "ls /proc/PID/fd | wc -l shows how many it holds now."),
    Q("medium", "Which tool shows the system calls a running process makes?", "strace -p PID", ["top -s", "dig", "du -h"], "Useful when a process hangs: you see what it is waiting on."),
    Q("medium", "iostat shows one disk near 100% util with high await. The bottleneck is…", "disk I/O", ["network bandwidth", "DNS", "CPU cache"], "Find the process with iotop or pidstat -d."),
    Q("medium", "What does the TLS handshake do before HTTP data flows?", "Agrees on encryption keys and checks the server's certificate", ["Compresses images", "Looks up DNS", "Assigns an IP address"], "Expired or wrong certificates fail here."),
    Q("medium", "What does this print?", "500", ["200", "404", "3"], "uniq -c counts each code; sort -rn puts the most common first; awk prints the code.", "printf '200\\n500\\n200\\n404\\n500\\n500\\n' | sort | uniq -c | sort -rn | head -1 | awk '{print $2}'", "bash"),
    Q("hard", "dig shows the new IP for api.example.com, but the app still connects to the old one after a DNS change. A likely reason is…", "The old record is still cached (TTL not expired) in the app, its runtime or a local resolver", ["The disk is full", "The TLS certificate is wrong", "The CPU is too slow"], "Lower the TTL before a planned move; some runtimes cache DNS for ever by default."),
    Q("easy", "A load balancer's health check is used to…", "send traffic only to backends that respond correctly", ["encrypt the disk", "count users", "rotate logs"], "Keep health checks cheap and about the instance itself."),
    Q("hard", "Your app was killed and the server shows high memory use. What tells you if the OOM killer did it and why?", "The kernel log (dmesg or journalctl -k) with the OOM killer messages", ["ls -l /proc", "The browser console", "The DNS cache"], "The message lists the killed process and its memory use; in Kubernetes the pod shows OOMKilled."),
])
QS["s2"] = ("srecode", [
    Q("easy", "What does this print?", "2", ["3", "1", "5"], "500 and 503 are both 5xx server errors.", "codes = [200, 200, 500, 200, 503]\nprint(sum(1 for c in codes if c >= 500))", "python"),
    Q("easy", "Why write tests for automation scripts?", "So a change does not silently break a tool that runs in production", ["Tests make scripts run faster", "Only to impress reviewers", "Tests replace monitoring"], "Run them in CI on every pull request."),
    Q("medium", "What does this print?", "220", ["300", "80", "500"], "max is 300 and min is 80.", "import json\ns = '{\"service\": \"checkout\", \"latency_ms\": [120, 80, 300]}'\nd = json.loads(s)\nprint(max(d[\"latency_ms\"]) - min(d[\"latency_ms\"]))", "python"),
    Q("medium", "What does this print?", "3", ["3000", "3.0", "None"], "The group captures 3000; // 1000 is whole-number division.", "import re\nline = \"2026-01-05 12:00:01 ERROR payment timeout after 3000ms\"\nm = re.search(r\"after (\\d+)ms\", line)\nprint(int(m.group(1)) // 1000)", "python"),
    Q("medium", "What does this print?", "ok 3", ["ok 1", "ok 5", "TimeoutError"], "The first two calls raise and are retried; the third succeeds, then the loop breaks.", "attempts = 0\ndef call():\n    global attempts\n    attempts += 1\n    if attempts < 3:\n        raise TimeoutError\n    return \"ok\"\nfor _ in range(5):\n    try:\n        print(call(), attempts)\n        break\n    except TimeoutError:\n        pass", "python"),
    Q("medium", "What does this print?", "api db", ["api web db", "web", "api"], "continue skips 'web' and moves to the next item.", "for svc in api web db; do\n  [ \"$svc\" = \"web\" ] && continue\n  echo -n \"$svc \"\ndone\necho", "bash"),
    Q("medium", "In Go, a goroutine is…", "a lightweight function running concurrently, managed by the Go runtime", ["Go's package manager", "a kind of loop", "a new OS process for each call"], "Start one with the go keyword; channels pass data between them."),
    Q("hard", "What does this print?", "('/a', 2)", ["('/b', 1)", "('/a', 3)", "('500', 3)"], "Only lines ending in 500 are counted: /b once, /a twice.", "from collections import Counter\nlogs = [\"GET /a 200\", \"GET /b 500\", \"POST /a 500\", \"GET /a 500\"]\nc = Counter(l.split()[1] for l in logs if l.endswith(\"500\"))\nprint(c.most_common(1)[0])", "python"),
    Q("easy", "Why open a pull request before changing production automation?", "Another engineer reviews it and CI tests it before it runs", ["It makes Git faster", "It deletes old branches", "It skips testing"], "Small, reviewed changes are easier to roll back."),
    Q("hard", "What does this print?", "300", ["2000", "115", "120"], "Sorted, the 9th of 10 values (nearest-rank p90) is 300. The one slow 2000 ms request would pull the mean up to about 323.", "lat = sorted([100, 120, 90, 300, 110, 95, 105, 2000, 115, 98])\np90 = lat[int(0.9 * len(lat)) - 1]\nprint(p90)", "python"),
])
QS["s3"] = ("slo", [
    Q("easy", "An SLO is…", "an internal target, like 99.9% of requests succeeding over 30 days", ["a legal contract with penalties", "a server name", "a log format"], "The SLA is the external contract; SLOs are usually stricter than SLAs."),
    Q("easy", "Which is a good SLI for a web API?", "The share of requests that succeed within 300 ms", ["Number of servers", "Lines of code", "Team size"], "Good SLIs measure what users feel."),
    Q("medium", "What does this print? (minutes of error budget in 30 days)", "43.2", ["4.3", "432.0", "43.0"], "0.1% of 43,200 minutes is 43.2 minutes.", "slo = 99.9\nminutes = 30 * 24 * 60\nprint(round(minutes * (100 - slo) / 100, 1))", "python"),
    Q("medium", "The error budget is used up halfway through the month. A typical error budget policy says…", "pause risky launches and spend effort on reliability until the budget recovers", ["ship more features faster", "delete the SLO", "ignore it until next quarter"], "The budget turns reliability into a shared decision between product and SRE."),
    Q("medium", "Which is the best example of toil?", "Restarting the same service by hand every night", ["Designing a new architecture", "Writing a postmortem", "Building a deployment pipeline"], "Toil is manual, repetitive, automatable and grows with the service."),
    Q("medium", "The four golden signals are…", "latency, traffic, errors and saturation", ["CPU, RAM, disk and network only", "uptime, cost, users and tickets", "logs, traces, events and builds"], "From the Google SRE book's monitoring chapter."),
    Q("hard", "What does this print? (burn rate)", "14.4", ["1.4", "144.0", "0.1"], "Errors arrive 14.4 times faster than the budget allows; for 1 hour that spends 2% of a 30-day budget, a common fast-burn page level.", "slo = 0.999\nbudget = 1 - slo\nerror_rate = 0.0144\nprint(round(error_rate / budget, 1))", "python"),
    Q("medium", "Why is 100% usually the wrong reliability target?", "It costs too much, blocks change, and users cannot tell 99.99% from 100%", ["Because 100% is easy", "Because monitoring cannot count to 100", "Because SLAs forbid it"], "Users' own networks and phones fail more often than that."),
    Q("easy", "Which company started the SRE practice and wrote the first SRE book?", "Google", ["Microsoft", "Netflix", "Amazon"], "Ben Treynor Sloss started the first SRE team at Google in 2003."),
    Q("hard", "What does this print? (two services in series)", "99.4", ["99.9", "99.5", "99.95"], "Dependencies in series multiply, so the whole is less reliable than either part.", "a = 0.999\nb = 0.995\nprint(round(a * b * 100, 2))", "python"),
])
QS["s4"] = ("obs", [
    Q("easy", "Which shows the path of one request across many services?", "Traces", ["Metrics", "Logs only", "Uptime checks"], "Each span in a trace is one step, with its timing."),
    Q("easy", "Prometheus collects metrics mainly by…", "pulling (scraping) /metrics endpoints on a schedule", ["reading emails", "users uploading CSV files", "the browser pushing them"], "Short batch jobs can use the Pushgateway."),
    Q("medium", "Which PromQL gives the per-second rate of HTTP requests over the last 5 minutes?", "rate(http_requests_total[5m])", ["sum(http_requests_total)", "http_requests_total[5m] / 5", "count(http_requests_total)"], "rate() works on counters and handles restarts."),
    Q("medium", "Why look at p99 latency and not only the average?", "The average hides the slow requests the unluckiest users feel", ["p99 is always smaller", "Grafana does not allow averages", "p99 counts only errors"], "At scale, 1% of users is a lot of people."),
    Q("medium", "A metric label like user_id with millions of values causes…", "high cardinality: too many time series, slow queries and big storage cost", ["faster dashboards", "nothing at all", "better alerts for free"], "Put such IDs in logs or traces instead."),
    Q("medium", "A good page-worthy alert is…", "urgent, needs a human now and is tied to user impact (an SLO)", ["CPU over 70% for one minute on any server", "every warning in the log", "a daily disk usage report"], "Everything else can be a ticket or a dashboard."),
    Q("easy", "OpenTelemetry is…", "an open standard and set of SDKs for traces, metrics and logs", ["a paid monitoring vendor", "a Kubernetes distribution", "a database"], "It lets you switch backends without changing app code."),
    Q("hard", "What does this print? (cumulative histogram buckets)", "0.3", ["0.1", "1.0", "inf"], "950 of 1000 requests took 0.3 s or less, so p95 falls in the 0.3 s bucket; histogram_quantile works this way.", "buckets = {0.1: 700, 0.3: 950, 1.0: 990, float(\"inf\"): 1000}\ntotal = 1000\np95 = next(le for le, count in buckets.items() if count >= 0.95 * total)\nprint(p95)", "python"),
    Q("medium", "A synthetic check (blackbox probe) is useful because it…", "tests the service from outside like a user, even when there is no real traffic", ["replaces all logs", "counts CPU cores", "stores traces"], "Run probes from more than one region."),
    Q("hard", "One database fails and Alertmanager sends 200 alerts. Which features cut the noise?", "Grouping and inhibition rules, so related alerts are bundled or muted", ["Turning off all alerts", "Adding more Grafana panels", "Scraping less often"], "Page on the cause, not on every symptom."),
])
QS["s5"] = ("k8s", [
    Q("easy", "The smallest deployable unit in Kubernetes is…", "a pod", ["a node", "a namespace", "a cluster"], "A pod holds one or more containers that share a network."),
    Q("easy", "Which command shows why a pod is stuck, with recent events?", "kubectl describe pod <name>", ["kubectl get nodes", "kubectl version", "kubectl apply -f"], "Events at the bottom show scheduling, image pull and probe failures."),
    Q("medium", "A pod is in CrashLoopBackOff. What do you check first?", "kubectl logs <pod> --previous, to see why the container exited", ["Delete the cluster", "Scale to 100 replicas", "Rename the namespace"], "--previous shows logs from the crashed container, not the new one."),
    Q("medium", "A failing readiness probe means…", "the pod is taken out of the Service's endpoints until it is ready again", ["the pod is restarted at once", "the node is deleted", "nothing happens"], "A failing liveness probe is what restarts the container."),
    Q("medium", "A container keeps getting OOMKilled. The usual cause is…", "it uses more memory than its memory limit", ["its CPU request is too low", "its image tag is latest", "its Service type is ClusterIP"], "Fix the leak or raise the limit based on measured use."),
    Q("medium", "The Horizontal Pod Autoscaler scales…", "the number of pod replicas, based on metrics such as CPU use", ["each node's disk size", "the number of clusters", "the image size"], "It needs resource requests set to work with CPU percentages."),
    Q("hard", "A pod stays Pending with 'Insufficient cpu'. This means…", "no node has enough unrequested CPU for the pod's CPU request", ["the container uses too much CPU while running", "the image cannot be pulled", "DNS is broken"], "Scheduling uses requests, not actual use; add nodes or lower requests."),
    Q("medium", "By default, a Kubernetes Secret is…", "only base64-encoded, so protect it with RBAC and encryption at rest", ["strongly encrypted with no setup", "visible to nobody, ever", "stored inside the container image"], "Many teams use an external secret store as well."),
    Q("easy", "kubectl drain <node> is used to…", "move pods off a node safely before maintenance", ["wipe the node's disk", "add a node", "restart every cluster"], "Run kubectl uncordon afterwards."),
    Q("hard", "A PodDisruptionBudget with minAvailable: 2 on a 3-replica Deployment means…", "a voluntary disruption like a drain can evict only one of those pods at a time", ["only 2 pods can ever run", "the pods never restart", "the Deployment scales down to 2"], "PDBs protect against voluntary disruptions, not node crashes."),
])
QS["s6"] = ("iac", [
    Q("easy", "What does terraform plan do?", "Shows the changes Terraform would make, without making them", ["Deletes everything", "Applies changes at once", "Installs Terraform"], "Review the plan in the pull request before apply."),
    Q("easy", "A canary release means…", "sending a small share of traffic to the new version first and watching its metrics", ["releasing to everyone at once", "releasing only at night", "deploying to a test laptop"], "If the canary looks bad, roll back before most users notice."),
    Q("medium", "Why keep Terraform state remotely with locking?", "So the team shares one state and two people cannot apply at the same time", ["To make plans faster only", "Because local state is illegal", "To hide resources from the cloud"], "Remote backends such as S3 or Terraform Cloud support locking."),
    Q("medium", "Blue-green deployment lets you…", "switch traffic to a fully ready new environment and switch back fast if it fails", ["run two colours of UI", "deploy without any servers", "skip testing"], "It needs double capacity during the switch."),
    Q("medium", "GitOps (for example with Argo CD) means…", "Git holds the desired state and a controller keeps the cluster matching it", ["engineers SSH into servers to edit files", "CI deletes the repo after deploy", "no version control"], "Rollback is a git revert."),
    Q("medium", "Someone changed a security group by hand in the console. Terraform calls this…", "drift: the next plan shows the difference from the code", ["a module", "a provider", "an output"], "Fix it in code, or import the change, so code stays the truth."),
    Q("hard", "Immutable infrastructure means…", "servers are not patched in place; you build a new image and replace them", ["servers can never be deleted", "config is edited live over SSH", "infrastructure has no versions"], "It removes snowflake servers that nobody can rebuild."),
    Q("medium", "Where should database passwords for a pipeline live?", "In a secret store (Vault or the cloud's secret manager), injected at runtime", ["In the Git repo", "In the Dockerfile", "In the README"], "Rotate them and keep access logged."),
    Q("easy", "Terraform modules help by…", "reusing tested building blocks across environments", ["making Terraform run on phones", "replacing state", "removing providers"], "Same module, different variables for dev, staging and prod."),
    Q("hard", "What does this print? (automatic canary check)", "rollback", ["promote", "error", "None"], "Canary error rate 1.2% is more than twice the baseline's 0.2%.", "baseline = {\"requests\": 10000, \"errors\": 20}\ncanary = {\"requests\": 500, \"errors\": 6}\nrate = lambda d: d[\"errors\"] / d[\"requests\"]\nprint(\"rollback\" if rate(canary) > 2 * rate(baseline) else \"promote\")", "python"),
])
QS["s7"] = ("incident", [
    Q("easy", "During an incident, the first priority is…", "to reduce user impact (roll back, fail over, scale), then find the root cause", ["to find who caused it", "to write the postmortem", "to refactor the code"], "Mitigate first; investigate when users are safe."),
    Q("easy", "A blameless postmortem focuses on…", "what happened, why the system allowed it and how to prevent it, without blaming people", ["finding a person to punish", "hiding the incident", "only the chat timeline"], "People share the truth only when they feel safe."),
    Q("medium", "The Incident Commander's job is to…", "coordinate the response, assign roles and make decisions, not type every fix", ["fix everything alone", "only update the status page", "write code for new features"], "Separate roles keep big incidents calm."),
    Q("medium", "A runbook is…", "step-by-step instructions for handling a known alert or task", ["a log of CPU use", "a type of load balancer", "a sprint plan"], "Link it from the alert itself."),
    Q("medium", "What does this print? (mean time to resolve, in minutes)", "60.0", ["65.67", "180.0", "5.67"], "Average of (65-5), (32-2) and (100-10): (60 + 30 + 90) / 3.", "incidents = [{\"detect\": 5, \"resolve\": 65}, {\"detect\": 2, \"resolve\": 32}, {\"detect\": 10, \"resolve\": 100}]\nprint(sum(i[\"resolve\"] - i[\"detect\"] for i in incidents) / len(incidents))", "python"),
    Q("medium", "SEV1 usually means…", "a major outage or data loss hitting many users: all hands now", ["a typo on a help page", "a slow internal report", "a planned change"], "Each company defines its own levels; know yours before you go on call."),
    Q("hard", "An alert fires at 3 a.m.; there is no runbook and the fix was a manual restart. The best follow-up is…", "write a runbook now, then automate the restart or fix the root cause so the page stops", ["mute the alert for ever", "keep restarting by hand each night", "remove the service's monitoring"], "Every page should lead to fewer pages next time."),
    Q("medium", "During a big outage, status page updates should be…", "regular, honest and in plain words, even if the update is 'still investigating'", ["posted only after the fix", "full of internal jargon", "left blank to avoid panic"], "Silence makes customers assume the worst."),
    Q("easy", "MTTD measures…", "how long it takes to detect a problem", ["how long a deploy takes", "mean time to delete data", "daily deploy count"], "Good alerts on SLOs cut MTTD."),
    Q("hard", "During an incident, two engineers start changing the same system at once. What prevents this?", "One Incident Commander who assigns work, with every change announced in the incident channel", ["Let everyone try fixes in parallel", "Turn off chat", "Wait until morning"], "Untracked parallel changes make incidents longer and confuse the timeline."),
])
QS["s8"] = ("resil", [
    Q("easy", "A cache like Redis in front of a database mainly…", "cuts database load and speeds up repeated reads", ["stores data permanently instead of the database", "encrypts traffic", "replaces backups"], "Plan for cache misses and expiry storms."),
    Q("easy", "In disaster recovery planning, RPO (Recovery Point Objective) means…", "the most data loss, measured in time, you can accept, such as 15 minutes", ["the time to restore service", "the number of replicas", "the cost of a region"], "RTO is how long recovery may take."),
    Q("medium", "What does this print? (exponential backoff delays in seconds)", "[1, 2, 4, 8, 16]", ["[1, 2, 3, 4, 5]", "[2, 4, 8, 16, 32]", "[1, 4, 9, 16, 25]"], "Each retry waits twice as long as the last.", "base = 1\nprint([base * 2 ** i for i in range(5)])", "python"),
    Q("medium", "Why add random jitter to retry delays?", "So thousands of clients do not retry at the same moment and overload the service again", ["To make logs look nicer", "Jitter speeds up the CPU", "To skip retries"], "Backoff plus jitter is the standard retry pattern."),
    Q("medium", "A circuit breaker…", "stops calling a failing dependency for a while and fails fast instead", ["cuts the power to a server", "doubles the retries", "restarts the database"], "It gives the dependency time to recover."),
    Q("medium", "Load testing before a big festive sale on an e-commerce app is done to…", "find the breaking point and bottlenecks before real users do", ["slow the site for users on purpose", "replace monitoring", "test the colour scheme"], "Test with realistic traffic: logins, search, cart, payment."),
    Q("hard", "What does this print? (pods needed for peak with 30% headroom)", "20", ["15", "19", "26"], "12000 x 1.3 / 800 = 19.5, rounded up to 20 pods.", "import math\npeak_rps = 12000\nper_pod_rps = 800\nheadroom = 0.3\nprint(math.ceil(peak_rps * (1 + headroom) / per_pod_rps))", "python"),
    Q("medium", "Chaos engineering means…", "injecting failures on purpose, in a controlled way, to find weaknesses", ["deploying without tests", "making random code changes", "removing monitoring"], "Start small, with a clear hypothesis and a stop button."),
    Q("easy", "Running an app across several availability zones protects against…", "one zone (data centre) failing", ["bugs in your code", "a bad deploy everywhere", "every region failing at once"], "Multi-region design protects against a whole region failing."),
    Q("hard", "Graceful degradation during overload means…", "turning off non-essential features (like recommendations) so core actions like checkout keep working", ["shutting the whole site down", "sending users random errors", "removing rate limits"], "Decide in advance which features can be switched off."),
])
QS["s9"] = ("sreproj", [
    Q("easy", "What makes an SRE project convincing in an interview?", "Real SLOs, dashboards, alerts, a runbook and proof from a load test or failure drill", ["A screenshot of a terminal", "A list of tools", "A copied tutorial with the name changed"], "Show how you measured and improved reliability."),
    Q("medium", "Which SRE project description is strongest?", "Set a 99.5% availability SLO for a Flask app, added burn-rate alerts, and a load test showed HPA scaling from 2 to 8 pods at 1,500 requests per second", ["Know Kubernetes", "Used Prometheus", "Did a DevOps course"], "Numbers and outcomes invite good follow-up questions."),
    Q("easy", "A good postmortem write-up includes…", "impact, timeline, root cause and contributing factors, what went well, and action items with owners", ["names of people to blame", "only the final fix", "no dates or numbers"], "Use the same template for your drill project."),
    Q("medium", "The best way to explain a reliability design in an interview is…", "clarify -> measure (SLIs) -> design -> failure modes -> monitoring -> recovery -> trade-offs", ["list every CNCF tool", "start with the cloud bill", "say it will never fail"], "Interviewers want to see how you think about failure."),
    Q("hard", "Before making your project repo public you should…", "remove cloud keys and kubeconfigs, use a secret store, and add a teardown step to avoid bills", ["commit the kubeconfig so others can test", "put the cloud keys in the README", "leave the cluster running for viewers"], "Leaked cloud keys are found by bots within minutes."),
])

TASKS = {
    "s1": ["On a Linux VM, run a small web app, then use ss, lsof, strace and journalctl to show its port, open files, system calls and logs; write what each told you.",
           "Trace one HTTPS request to a site you use: dig the DNS, curl -v the connection, and note the TCP, TLS and HTTP steps with timings."],
    "s2": ["Write a Python script that reads a web server access log and prints requests per minute, the error rate and the p95 response time; add 3 tests with pytest.",
           "Write a small CLI (Python or Go) that checks a list of URLs, prints status and latency, and exits non-zero if any fail; run it from a GitHub Actions workflow."],
    "s3": ["Pick an app you use daily (say a UPI or food delivery app) and write 3 SLIs and SLOs for it, with the error budget in minutes per month.",
           "Write a one-page error budget policy: what happens at 50%, 75% and 100% of the budget spent, and who decides."],
    "s4": ["Run Prometheus and Grafana with Docker Compose, scrape a demo app and node_exporter, and build a golden-signals dashboard.",
           "Write two alert rules in Prometheus (one fast-burn SLO alert, one disk-filling alert) and route them through Alertmanager to email or a chat webhook."],
    "s5": ["Deploy an app on kind or minikube with 3 replicas, readiness and liveness probes, requests and limits; delete a pod and watch it come back.",
           "Add an HPA, generate load with a simple loop or k6, and record the replica count going up and down."],
    "s6": ["Write Terraform for a small setup (a VM or container service plus networking) with remote state, plan it in a pull request and apply it from CI.",
           "Build a GitHub Actions pipeline that tests, builds a container image and deploys with a rolling update; then practise a rollback."],
    "s7": ["Write a runbook for 'API error rate high': checks, dashboards, likely causes and safe fixes, with exact commands.",
           "Run a tabletop drill with a friend: one plays the incident, the other is Incident Commander; then write a blameless postmortem."],
    "s8": ["Load test your app with k6, find the requests per second where p95 latency breaks your SLO, and write a capacity note with 30% headroom.",
           "Add timeouts, retries with backoff and jitter, and a simple circuit breaker to a service call; show the behaviour when the dependency is down."],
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
            got = " / ".join(line.rstrip() for line in res.stdout.strip().splitlines())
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
