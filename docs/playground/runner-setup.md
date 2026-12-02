# Code Playground step B: set up Nm7's own code runner

The playground runs Python, JavaScript, SQL and the web languages **in the browser** (step A). C, C++, Java, Go and
Node need a real compiler, so they run on **Nm7's own runner server**: a small Linux server that only runs
[Piston](https://github.com/engineer-man/piston) (open source, MIT licence) behind Nm7's signing proxy. No paid
code-execution API is used.

It must be a **separate machine** from the Render API, because Piston needs a *privileged* Docker container to build its
sandboxes (Linux namespaces + cgroups), and the 512 MB API server must never run anyone's code.

```
nm7-api (Render)  --HTTPS, signed-->  Caddy :443  -->  proxy (checks signature, sets limits)  -->  Piston (no internet)
```

What each run gets (set in `runner/piston.env` and again by the proxy, tested in `backend/tests/test_runner.py`):

| Limit | Value |
| --- | --- |
| Sandbox | a fresh isolate box per run, deleted after; its own user, processes and mounts |
| Network | none (`PISTON_DISABLE_NETWORKING=true`; Piston's container also has no route out) |
| Files | read-only, except the run's own box / tmp directory; 1 MB per file, 64 open files |
| Time | 10 s to compile, 10 s to run (wall and CPU) |
| Memory | 256 MB |
| Processes | 64 (no fork bombs) |
| Output | 64 KB of stdout and of stderr |
| At once | 4 programs on the server, 2 at once from the API (+ 8 waiting, then "busy, press Run again") |

---

## What you (Naresh) must do

About an hour, once. You need: a card for the server provider, access to the DNS of nm7.si, and Render.

### 1. Pick the provider

Prices are **approximate, from memory, and change** (and VAT / GST is extra). **Check the price on the provider's own
page before you buy.** Anything below needs a plain Linux virtual machine where you are root, which is what Piston
needs.

| Provider | Plan | Approx. price / month | Fits? | Notes |
| --- | --- | --- | --- | --- |
| **Hetzner Cloud** (recommended) | **CX22** (2 vCPU, 4 GB RAM, 40 GB, ~20 TB traffic), or the plan that replaced it (Hetzner renames plans now and then, e.g. CX23) | **≈ €4–6** (≈ ₹400–600) | Yes | Cheapest reliable full VM with root; privileged Docker and cgroups work. Germany / Finland: ~150–200 ms from Render Singapore, fine for a 10 s run. Hetzner's Singapore location is closer but uses dearer CPX plans (≈ €8–15) with less traffic. |
| DigitalOcean | Basic droplet 2 vCPU / 4 GB in Bangalore or Singapore (2 GB / 1 vCPU works for light use) | ≈ US$ 24 (2 GB: ≈ US$ 12) | Yes | Close to Render Singapore and to users in India; 3–5 times Hetzner's price. |
| AWS Lightsail | 2 GB or 4 GB in Mumbai | ≈ US$ 12–24 | Yes | Like DigitalOcean. |
| Oracle Cloud Free Tier | Ampere A1 (ARM, up to 4 cores / 24 GB free) | ₹0 | **Not recommended** | Free, but ARM: Piston's language packages are built for x86-64, so they may not run (uncertain). Free accounts can be hard to get approved and idle free machines can be reclaimed. |
| Fly.io Machines | shared-cpu, 2–4 GB | ≈ US$ 10–25 | **Uncertain** | Each Machine is a Firecracker micro-VM; Piston's isolate sandboxes might work as root inside it, but Docker-in-Fly with privileged containers is not a normal setup. Not worth the risk. |
| Render | any web service | — | **No** | Render's services can't run privileged containers or manage cgroups, so Piston can't build its sandboxes there. |

**Recommendation: Hetzner Cloud, CX22 (or its current equivalent with 2 vCPU / 4 GB), Ubuntu 24.04, in Germany or
Finland.** If you later want lower latency from India, move to DigitalOcean Bangalore; only `RUNNER_URL` changes.

### 2. Create the server (Hetzner Cloud console)

1. Sign up at https://www.hetzner.com/cloud (they may ask for ID verification) → **New project** "nm7-runner".
2. **Security → SSH keys → Add**: paste your public key (`cat ~/.ssh/id_ed25519.pub` on your laptop; make one with
   `ssh-keygen -t ed25519` if you have none). Don't use a password login.
3. **Firewalls → Create firewall** "runner":
   - Inbound **TCP 443** from **Any IPv4 / Any IPv6** (the only public port: HTTPS to the proxy).
   - Inbound **TCP 22** from **your own IP only** (`curl ifconfig.me` on your laptop shows it). Change it when your IP
     changes; for a few minutes you can use the console's web terminal instead.
   - Nothing else. Port 80 stays closed (Caddy gets its certificate over 443). Outbound: leave as is.
4. **Servers → Add server**: Location Nuremberg / Falkenstein / Helsinki · Image **Ubuntu 24.04** · Type **Shared vCPU,
   x86 (Intel/AMD) → CX22** (not the Arm "CAX" plans) · Networking: public IPv4 + IPv6 · SSH key: yours · Firewall:
   "runner" · Name `nm7-runner` → **Create & buy**. Note its IPv4 address.

### 3. Point a name at it

Where nm7.si's DNS is managed (for example Vercel → Domains → nm7.si, if Vercel holds it), add:

| Type | Name | Value |
| --- | --- | --- |
| A | `runner` | the server's IPv4 address |

Wait until `ping runner.nm7.si` on your laptop shows that address (usually a few minutes).

### 4. Install Docker on the server

```bash
ssh root@runner.nm7.si
apt-get update && apt-get -y upgrade
apt-get install -y unattended-upgrades && dpkg-reconfigure -f noninteractive unattended-upgrades   # security updates
curl -fsSL https://get.docker.com | sh          # Docker Engine + the compose plugin (Docker's official script)
docker compose version                          # should print v2.x
# a second firewall on the machine itself (the Hetzner firewall is the main one)
ufw default deny incoming && ufw allow from YOUR.IP.ADDRESS to any port 22 proto tcp && ufw allow 443/tcp && ufw --force enable
stat -fc %T /sys/fs/cgroup                      # should print cgroup2fs (Piston needs cgroup v2; Ubuntu 24.04 has it)
```

### 5. Copy the runner and start it

From your laptop, in the NM7 repository:

```bash
scp -r runner root@runner.nm7.si:/opt/nm7-runner
```

On the server:

```bash
cd /opt/nm7-runner
cp runner.env.example runner.env && chmod 600 runner.env
openssl rand -hex 32            # copy this: it is RUNNER_SECRET (here AND on Render). Never share or commit it.
nano runner.env                 # paste it after RUNNER_SECRET=, and check RUNNER_DOMAIN=runner.nm7.si
docker compose up -d --build
docker compose ps               # piston, proxy and caddy "running"
# pin the Piston image so an update never arrives by surprise:
docker inspect --format '{{index .RepoDigests 0}}' ghcr.io/engineer-man/piston:latest
#   then in docker-compose.yml replace "ghcr.io/engineer-man/piston:latest" with the printed "...@sha256:..." value
```

### 6. Install the languages

```bash
./install-packages.sh
```

It connects Piston to the internet only while it downloads, prints the versions Piston offers, installs the ones in
`packages.txt` (gcc for C and C++, Java, Go, Node, and Python for Vetting Trust coding tasks), then disconnects it. If a
version in `packages.txt` is not in the printed list, change it to one that is and run the script again. Takes 5–15
minutes.

### 7. Test it on the server

```bash
docker compose exec -T proxy python -I selftest.py
```

Every line should say **PASS**: hello in each language, no network, 10 s limit, 256 MB limit, fork bomb contained,
unsigned request refused. From your laptop:

```bash
curl -s https://runner.nm7.si/health      # must answer {"error": "unsigned"}: up, HTTPS works, and it refuses strangers
```

### 8. Set the env vars on Render

Render → **nm7 API** → Environment → add (names only here; the values are yours):

| Variable | What |
| --- | --- |
| `RUNNER_URL` | `https://runner.nm7.si` |
| `RUNNER_SECRET` | the same value as in the server's `runner.env` (32+ characters) |
| `RUNNER_MONTHLY_COST` | the server's monthly price as a number, e.g. what Hetzner shows (only for Admin's cost line) |
| `RUNNER_COST_CURRENCY` | optional, default `EUR` (use `USD` for DigitalOcean) |
| `RUNNER_CONCURRENT` | optional, default `2` (programs at once from the API) |
| `RUNNER_QUEUE_MAX` | optional, default `8` (programs waiting, then "busy") |

Save → Render redeploys.

### 9. Check from Admin, then switch on

1. nm7.si → Admin → **Code runner** (Setup group). "Render > Environment" should show `RUNNER_URL: set`,
   `RUNNER_SECRET: set`.
2. **Check the runner now** → "Up · 6 languages installed: …".
3. Press **Test run** for C, C++, Java, Go and Node → each says "works". (This works while the switch is off.)
4. When the playground page (step A) is live: tick **Let people run C, C++, Java, Go and Node** → Save. It is **off by
   default**; while off, or without the env vars, the playground shows "coming soon" for these languages.
5. Optional: Admin → Skill checks → Vetting Trust → Coding tasks → Code sandbox **"Nm7 runner"** to run the coding
   tasks' tests on this server instead of Judge0 (Python, JavaScript, Java and C++; SQL problems need Judge0).

---

## Looking after it

- **Updates:** Ubuntu security updates install themselves (unattended-upgrades). Every few months:
  `cd /opt/nm7-runner && docker compose pull caddy && docker compose up -d --build`. Update Piston only on purpose
  (change the pinned digest), then run `selftest.py` again.
- **Change the secret** (if it ever leaks): new `openssl rand -hex 32` → `runner.env` → `docker compose up -d` → the same
  value in Render. Runs fail for the minute in between ("runner didn't answer"); nothing is lost.
- **Logs:** `docker compose logs --tail 100 proxy` (one line per request, never the code; "refused a request: …" shows
  unsigned, expired or replayed calls).
- **Only nm7-api can use it:** every request needs a fresh signature (HMAC-SHA256 with `RUNNER_SECRET`, timestamp,
  one-time nonce, valid 60 s). For a second lock, put Render's outbound IP addresses (Render → nm7 API → Connect →
  Outbound) in `RUNNER_ALLOWED_IPS` in `runner.env`.
- **Nothing is stored on the runner.** Each run's box is deleted when it finishes. nm7-api keeps one record per run
  (language, time taken, result, error kind; never the code, input or output) for 90 days, shown in Admin.

## Troubleshooting

| You see | Do |
| --- | --- |
| Admin: "Not reachable · auth" | `RUNNER_SECRET` differs between Render and `runner.env`, or the server clock is off (`timedatectl` should say "synchronized: yes"). |
| Admin: "Not reachable · unreachable / timeout" | DNS not pointing at the server, port 443 closed in the Hetzner firewall, or `docker compose ps` shows something stopped. |
| `selftest.py`: a language FAILs with "runtime is unknown" | That package isn't installed: check `packages.txt` against the list `install-packages.sh` printed. |
| `selftest.py`: Java fails with a memory error | Raise `PISTON_COMPILE_MEMORY_LIMIT` / `PISTON_RUN_MEMORY_LIMIT` to 536870912 (512 MB) in `piston.env` and `RUNNER_MAX_MEMORY_MB` / `RUNNER_MAX_COMPILE_MEMORY_MB` in `runner.env`, then `docker compose up -d`. (The tests in the repo then need the same change; ask for it in a PR.) |
| Piston logs mention cgroups | The host isn't on cgroup v2 (`stat -fc %T /sys/fs/cgroup` must print `cgroup2fs`). Use Ubuntu 24.04. |

**Not verified yet (needs checking on the real server):** the exact Piston package versions available today, that the
Piston image's current version reads every `PISTON_*` setting in `piston.env` (names as in Piston's README,
"Configuration"), and the Java memory need under 256 MB. `selftest.py` checks all three.
