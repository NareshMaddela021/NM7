#!/usr/bin/env python3
"""Linux / System Administrator: writes the roadmap and quiz JSON.

python3 scripts/paths/linux-system-administrator.py            write both files
python3 scripts/paths/linux-system-administrator.py --verify   also run every code question and check its answer
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROLE = "linux-system-administrator"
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


# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Linux basics and the command line", time="3-4 weeks",
    note="Install a Linux virtual machine (Ubuntu Server or Rocky Linux) in VirtualBox and use it every day.",
    groups=groups(1, [("Core", ["Linux distributions (RHEL, Rocky, Ubuntu)", "File system layout (/etc, /var, /home)", "Navigating files (ls, cd, pwd, find)", "Viewing files (cat, less, head, tail)", "Copy, move and delete", "Editing with vim or nano", "Getting help (man, --help)", "Pipes and redirection"]),
                      ("Advanced", ["grep and regular expressions", "awk and sed basics", "Hard and soft links", "Archives (tar, gzip)", "Environment variables and PATH"])]),
    tips=dict(pro=["Use the terminal for everything for a month, even copying files.", "Read man pages: interviewers love asking about options like -r, -f and -h."],
              avoid=["Running commands you copied without knowing what they do, especially rm -rf.", "Working as root all day."],
              edge=["Using tmux to keep sessions alive", "Writing one-line pipelines to answer log questions"]),
    resources=[web("Linux Journey (free)", "https://linuxjourney.com/"), web("Introduction to Linux (Linux Foundation, free)", "https://training.linuxfoundation.org/training/introduction-to-linux/"),
               web("The Linux Command Line (free book)", "https://linuxcommand.org/tlcl.php"), yt("Learn Linux TV", "LearnLinuxTV"), yt("NetworkChuck", "NetworkChuck"),
               yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")]))
S.append(dict(n=2, title="Users, permissions and packages", time="3 weeks", milestone="L1 Technical Support, Linux Support trainee",
    groups=groups(2, [("Core", ["Users and groups (useradd, usermod)", "Passwords and /etc/shadow", "File permissions (chmod)", "Ownership (chown, chgrp)", "sudo and root", "Package managers (dnf, apt)", "Software repositories"]),
                      ("Advanced", ["umask", "Special permissions (SUID, SGID, sticky bit)", "Access control lists (setfacl)", "Password ageing (chage)", "Finding which package owns a file"])]),
    tips=dict(pro=["Practise permissions with two test users and a shared folder until 755, 644 and 2770 feel natural.", "Give people sudo for the commands they need, not full root."],
              avoid=["chmod 777 to make an error go away.", "Editing /etc/sudoers without visudo: one typo can lock everyone out."],
              edge=["Shared team folders with SGID and ACLs", "Local package mirrors for servers without internet"]),
    resources=[web("RHEL 9 documentation (Red Hat)", "https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9"), web("Ubuntu Server documentation", "https://documentation.ubuntu.com/server/"),
               web("Free RHEL for developers (Red Hat)", "https://developers.redhat.com/products/rhel/download"), yt("Learn Linux TV", "LearnLinuxTV")]))
S.append(dict(n=3, title="Processes, services and boot", time="3 weeks",
    groups=groups(3, [("Core", ["Processes (ps, top, htop)", "Signals and kill", "systemd units", "systemctl start, stop and enable", "Logs with journalctl", "Files in /var/log", "Scheduling with cron", "Boot process (UEFI, GRUB, kernel, systemd)"]),
                      ("Advanced", ["systemd targets", "Writing your own service unit", "systemd timers", "Resetting a lost root password", "Nice values and priority"])]),
    tips=dict(pro=["When something breaks, read the logs first: systemctl status, then journalctl -u.", "Write a small service unit for your own script; it teaches restart rules and logging."],
              avoid=["Using kill -9 as the first step.", "Rebooting a production server to fix an unknown problem without checking logs."],
              edge=["Restart=on-failure for self-healing services", "Reading boot times with systemd-analyze blame"]),
    resources=[web("systemd documentation", "https://systemd.io/"), web("Arch Wiki: systemd (useful on any distro)", "https://wiki.archlinux.org/title/Systemd"),
               yt("Learn Linux TV", "LearnLinuxTV"), yt("DistroTube", "DistroTube")]))
S.append(dict(n=4, title="Storage and file systems", time="3 weeks", milestone="Junior Linux Administrator",
    groups=groups(4, [("Core", ["Disks and partitions (lsblk, fdisk)", "File systems (ext4, XFS)", "Mounting and /etc/fstab", "Disk usage (df, du)", "LVM (PV, VG, LV)", "Extending a logical volume", "Swap space"]),
                      ("Advanced", ["RAID levels (0, 1, 5, 10)", "NFS shares", "Samba shares for Windows", "Disk quotas", "Inodes and deleted-but-open files"])]),
    tips=dict(pro=["Add spare virtual disks to your VM and practise LVM until you can extend a volume without notes.", "Run mount -a after every fstab change, before you reboot."],
              avoid=["Formatting the wrong disk: check lsblk twice.", "Filling / with logs; keep /var on its own volume on servers."],
              edge=["LVM snapshots before risky changes", "Finding the biggest folders fast with du -xh --max-depth=1"]),
    resources=[web("RHEL 9: Managing file systems", "https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/managing_file_systems/index"),
               web("Arch Wiki: LVM", "https://wiki.archlinux.org/title/LVM"), yt("Learn Linux TV", "LearnLinuxTV"), yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")]))
S.append(dict(n=5, title="Networking and remote access", time="3 weeks",
    groups=groups(5, [("Core", ["IP address, subnet and gateway", "Network setup with nmcli", "DNS and /etc/resolv.conf", "The /etc/hosts file", "SSH and key-based login", "Copying files (scp, rsync)", "Network checks (ping, ip, ss, traceroute)", "Firewalls (firewalld, ufw)"]),
                      ("Advanced", ["SSH hardening", "Time sync with chrony", "Testing web services with curl", "tcpdump basics", "Network bonding"])]),
    tips=dict(pro=["Troubleshoot in order: link, IP, gateway, DNS, port, service.", "Use SSH keys everywhere and turn off password login on public servers."],
              avoid=["Turning the firewall off instead of opening one port.", "Changing SSH settings on a remote server without a second session open."],
              edge=["SSH config files and jump hosts", "Checking TLS with openssl s_client"]),
    resources=[web("RHEL 9: Configuring and managing networking", "https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_and_managing_networking/index"),
               web("Cloudflare Learning Center (networking basics)", "https://www.cloudflare.com/learning/"), yt("NetworkChuck", "NetworkChuck"), yt("Learn Linux TV", "LearnLinuxTV")]))
S.append(dict(n=6, title="Security and hardening", time="2-3 weeks",
    groups=groups(6, [("Core", ["SELinux modes and contexts", "Patching and updates", "Least privilege", "Auditing logins (last, lastb, secure log)", "Fail2ban", "Password rules and PAM basics"]),
                      ("Advanced", ["auditd", "CIS benchmarks", "File integrity checks (AIDE)", "TLS certificates with Let's Encrypt", "Fixing SELinux denials"])]),
    tips=dict(pro=["Keep SELinux enforcing and learn to fix contexts; RHCSA-style interviews test this.", "Patch on a schedule and keep a list of what was updated."],
              avoid=["setenforce 0 as a permanent fix.", "Sharing one admin account among the whole team."],
              edge=["Automatic security updates with dnf-automatic or unattended-upgrades", "Hardening checks with OpenSCAP"]),
    resources=[web("RHEL 9: Using SELinux", "https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/using_selinux/index"),
               web("CIS Benchmarks", "https://www.cisecurity.org/cis-benchmarks"), web("Let's Encrypt: Getting started", "https://letsencrypt.org/getting-started/"), yt("Learn Linux TV", "LearnLinuxTV")]))
S.append(dict(n=7, title="Shell scripting and automation (Bash, Ansible)", time="4 weeks", milestone="Linux Administrator, System Administrator",
    groups=groups(7, [("Core", ["Bash script basics (shebang, variables)", "Conditions (if, test)", "Loops (for, while)", "Functions and arguments", "Exit codes", "Reading files line by line", "Running scripts on a schedule"]),
                      ("Advanced", ["Ansible inventory and ad-hoc commands", "Ansible playbooks", "Ansible roles and variables", "Git for scripts and configs", "Python for admin tasks"])]),
    tips=dict(pro=["Automate one real chore each week: user creation, log clean-up, health checks.", "Run shellcheck on every script."],
              avoid=["Scripts with hard-coded passwords.", "Ansible playbooks full of shell commands instead of modules."],
              edge=["set -euo pipefail for safer scripts", "Ansible Vault for secrets"]),
    resources=[web("GNU Bash manual", "https://www.gnu.org/software/bash/manual/"), web("Ansible documentation", "https://docs.ansible.com/"), web("ShellCheck", "https://www.shellcheck.net/"),
               yt("Learn Linux TV", "LearnLinuxTV"), yt("freeCodeCamp", "freecodecamp"), yt("Technical Guftgu", "TechnicalGuftgu", "Hindi")]))
S.append(dict(n=8, title="Web servers, backups, monitoring and Windows basics", time="4 weeks",
    groups=groups(8, [("Core", ["Apache or Nginx", "Hosting a site with MariaDB or MySQL", "Backups and restore tests", "Monitoring (Zabbix or Prometheus)", "Log rotation (logrotate)", "Troubleshooting a slow server"]),
                      ("Advanced", ["Containers with Podman or Docker", "Virtual machines with KVM", "Windows Server and Active Directory basics", "Cloud VMs (AWS EC2 or Azure VM)", "ITIL basics (incidents and changes)"])]),
    tips=dict(pro=["Restore a backup on a fresh VM once a month; an untested backup is a guess.", "Many Indian service companies run mixed Linux and Windows estates, so learn basic Active Directory too."],
              avoid=["Keeping backups only on the same server.", "Monitoring that alerts so often that everyone ignores it."],
              edge=["Ticket-driven work: writing clear incident and change notes", "Moving a small site from a VM to containers"]),
    resources=[web("Nginx documentation", "https://nginx.org/en/docs/"), web("Zabbix documentation", "https://www.zabbix.com/documentation/current/en/manual"),
               web("Windows Server (Microsoft Learn)", "https://learn.microsoft.com/en-us/windows-server/"), web("Docker: Get started", "https://docs.docker.com/get-started/"),
               yt("TechWorld with Nana", "TechWorldwithNana")]))
projects = [
    {"id": "s9-lamp-server-from-scratch", "title": "LAMP server from scratch", "brief": "Rocky Linux or Ubuntu Server with Apache, MariaDB and PHP hosting a small site over HTTPS, with firewalld and SELinux on."},
    {"id": "s9-automated-backup-system", "title": "Automated backup system", "brief": "A Bash script that backs up /etc and a database to dated archives, keeps 7 days, logs results, runs from a systemd timer and has a tested restore."},
    {"id": "s9-ansible-server-setup", "title": "Ansible server setup", "brief": "One playbook that creates users, installs packages, hardens SSH and sets up Nginx on 3 VMs in a single run."},
    {"id": "s9-server-monitoring-dashboard", "title": "Server monitoring dashboard", "brief": "Zabbix, or Prometheus with Grafana, watching 2-3 servers: CPU, memory, disk, service checks and an email alert."},
]
S.append(dict(n=9, title="Projects", time="4-5 weeks", milestone="System Administrator (fresher), Linux Support Engineer",
    note="A project ticks only when you add its GitHub link and a demo video or write-up link.", demoLabel="Demo video or write-up link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Put every script, config and playbook on GitHub with a clear README.", "Record a 3-minute video showing the setup working and one fault you fixed."],
              avoid=["Passwords, private keys or real server IPs in the repo.", "Projects with no proof that they run."],
              edge=["A diagram of your lab network", "A short write-up of one hard problem you solved"]),
    resources=[web("GitHub", "https://github.com/"), web("VirtualBox (free)", "https://www.virtualbox.org/")]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Symptom -> Check logs -> Find the cause -> Fix -> Verify -> Prevent",
    groups=groups(10, [("Rounds", ["Linux commands and file system", "Users, permissions and services", "Storage and LVM", "Networking and SSH", "Scenario troubleshooting (server down, disk full)", "Explaining your own projects"])]),
    tips=dict(pro=["Answer troubleshooting questions in order, out loud: what you check first and why.", "Know the commands for everyday tasks without looking them up."],
              avoid=["Saying 'I would reboot it' as the first answer.", "Claiming tools you have never used."],
              edge=["Explaining a real outage from your lab and how you prevented it", "Comparing RHEL and Ubuntu ways of doing the same task"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "5-6 months"
road = {
    "id": ROLE,
    "title": "Linux / System Administrator",
    "line": f"Keep servers running safely: Linux command line, users and permissions, services, storage, networking, security, Bash and Ansible, web servers, backups and monitoring. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Servers never sleep. A good admin makes sure nobody notices.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in IT support, helpdesk or NOC", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already manages Linux or Windows servers", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Linux Support Engineer, System Administrator trainee, L1/L2 Technical Support, NOC Engineer and Data Centre Operations roles while you learn. Many support jobs run in shifts, so ask about timings. Red Hat's RHCSA exam is well known with Indian employers.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Work fast on the Linux command line", "Manage users, permissions, packages and services", "Set up disks, LVM, file systems and backups",
               "Configure networking, SSH, firewalls and SELinux", "Automate tasks with Bash scripts and Ansible", "Troubleshoot slow or broken servers step by step"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, code="", lang="") -- the correct option is placed by SLOTS so answers spread.

SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, code="", lang=""):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code=code, lang=lang)


QS = {}
QS["s1"] = ("lxcmd", [
    Q("easy", "Which folder holds most system configuration files on Linux?", "/etc", ["/bin", "/home", "/tmp"], "/etc holds configs such as /etc/ssh/sshd_config and /etc/fstab."),
    Q("easy", "Which command shows the last 20 lines of /var/log/messages?", "tail -n 20 /var/log/messages", ["head -n 20 /var/log/messages", "less -20 /var/log/messages", "cat -20 /var/log/messages"], "tail shows the end of a file; tail -f follows new lines live."),
    Q("medium", "What does this print?", "3", ["4", "2", "1"], "sort puts the duplicate apples together, uniq removes the repeat, wc -l counts 3 lines.", "printf 'apple\\nbanana\\napple\\ncherry\\n' | sort | uniq | wc -l", "bash"),
    Q("medium", "What does 2>&1 do in: cmd > out.log 2>&1", "Sends errors to the same place as normal output", ["Runs the command twice", "Deletes the errors", "Sends output to the screen only"], "2 is stderr, 1 is stdout; both now go to out.log."),
    Q("medium", "What does this print?", "two", ["one", "three", "one two three"], "awk splits on spaces; $2 is the second field.", "echo \"one two three\" | awk '{print $2}'", "bash"),
    Q("easy", "Which command finds all files named nginx.conf under /etc?", "find /etc -name nginx.conf", ["grep nginx.conf /etc", "ls /etc nginx.conf", "cat /etc/nginx.conf -r"], "find searches folders by name, size, time and more."),
    Q("medium", "You delete the original file of a soft link. The link now…", "points to nothing (a broken link)", ["still shows the old content", "becomes a hard link", "is deleted too"], "A soft link stores a path; a hard link points to the same inode and keeps working."),
    Q("hard", "What does this print?", "a-b-c", ["a-b;c", "a,b-c", "a b c"], "[,;] matches either character and g replaces every match.", "echo \"a,b;c\" | sed 's/[,;]/-/g'", "bash"),
    Q("medium", "Which command creates a gzip-compressed archive logs.tar.gz of the folder logs?", "tar -czf logs.tar.gz logs", ["tar -xzf logs.tar.gz logs", "gzip -r logs", "zip -c logs.tar.gz logs"], "c = create, z = gzip, f = file name; x extracts."),
    Q("hard", "What does this print?", "5 HELLO", ["hello HELLO", "5 hello", "HELLO 5"], "${#X} is the length; ${X^^} makes it upper case (Bash 4 and later).", "X=hello\necho \"${#X} ${X^^}\"", "bash"),
])
QS["s2"] = ("lxperm", [
    Q("easy", "Which file stores user names, UIDs and home folders?", "/etc/passwd", ["/etc/shadow", "/etc/group", "/etc/sudoers"], "Password hashes live in /etc/shadow, readable only by root."),
    Q("medium", "What does chmod 640 report.txt give?", "Owner read and write, group read, others nothing", ["Owner read, write and run, group read and write, others nothing", "Owner read, group read and write, others nothing", "Everyone can read"], "6 = rw-, 4 = r--, 0 = ---."),
    Q("medium", "With umask 022, a new folder (default 777) gets which permission? The shell maths below works it out.", "755", ["777", "644", "022"], "umask removes bits: 777 minus write for group and others is 755. New files start at 666 and get 644.", "printf '%o\\n' $(( 0777 & ~0022 ))", "bash"),
    Q("easy", "Which command adds user ravi to the group devops without removing his other groups?", "usermod -aG devops ravi", ["usermod -G devops ravi", "groupadd devops ravi", "useradd -g devops ravi"], "Without -a, -G replaces all of his extra groups."),
    Q("medium", "The sticky bit on /tmp means…", "only a file's owner (or root) can delete it", ["files run as root", "the folder is read-only", "files are deleted at every boot"], "Everyone can write to /tmp, but nobody can delete other people's files."),
    Q("medium", "On Rocky Linux or RHEL, which command installs the httpd package?", "dnf install httpd", ["apt install httpd", "pacman -S httpd", "rpm --get httpd"], "dnf (or the older yum) is the RHEL package manager; Ubuntu uses apt and calls it apache2."),
    Q("easy", "Which file, edited with visudo, controls who can use sudo?", "/etc/sudoers", ["/etc/passwd", "/etc/hosts", "/etc/profile"], "visudo checks the syntax before saving; drop-in files go in /etc/sudoers.d/."),
    Q("hard", "A program has permissions -rwsr-xr-x and is owned by root. When a normal user runs it, it runs as…", "root, because of the SUID bit", ["the normal user", "nobody", "the group owner"], "The s in the owner's execute slot is SUID; passwd works this way. Audit SUID files often."),
    Q("medium", "Give user priya read access to /data/reports without changing its owner or group. Best tool?", "setfacl -m u:priya:rx /data/reports", ["chmod 777 /data/reports", "chown priya /data/reports", "usermod -d /data/reports priya"], "ACLs add one more user without opening the folder to everyone; x lets her enter the folder."),
    Q("hard", "Which command shows which package installed /usr/sbin/sshd on RHEL?", "rpm -qf /usr/sbin/sshd", ["rpm -ql sshd", "dnf owner sshd", "which -p sshd"], "rpm -qf finds the owning package; on Ubuntu use dpkg -S."),
])
QS["s3"] = ("lxsvc", [
    Q("easy", "Which command starts nginx now and also at every boot?", "systemctl enable --now nginx", ["systemctl start nginx", "systemctl restart nginx", "service nginx boot"], "start runs it now only; enable adds it to boot; --now does both."),
    Q("easy", "Which signal does kill -9 PID send?", "SIGKILL: stops the process at once, with no clean-up", ["SIGTERM: asks the process to stop politely", "SIGHUP: reloads its config", "SIGSTOP: pauses it"], "Try plain kill (SIGTERM, 15) first; use -9 only if it hangs."),
    Q("medium", "Which command shows the logs of the sshd service since the last boot?", "journalctl -u sshd -b", ["systemctl logs sshd", "tail -u sshd", "dmesg sshd"], "-u picks the unit, -b limits to this boot, -f follows live."),
    Q("medium", "The cron line '*/15 9-18 * * 1-5 /opt/check.sh' runs the script…", "every 15 minutes from 9:00 to 18:45, Monday to Friday", ["at 9:15 every day", "every 15 hours on weekdays", "15 times a day on weekends"], "Fields: minute, hour, day of month, month, day of week."),
    Q("medium", "In the boot order, what comes right after the firmware (BIOS or UEFI)?", "The boot loader (GRUB2)", ["systemd", "The login screen", "Your cron jobs"], "Firmware -> GRUB2 -> kernel and initramfs -> systemd -> services."),
    Q("medium", "A service failed to start. What should you run first?", "systemctl status app, then journalctl -u app for the error", ["Reboot the server", "Reinstall Linux", "kill -9 every process"], "The status and the journal almost always name the problem: a bad config line, a port in use, a permission."),
    Q("medium", "Which nice value gives a process the LOWEST CPU priority?", "19", ["-20", "0", "100"], "Nice runs from -20 (most favoured) to 19 (least); renice changes it later."),
    Q("hard", "Which setting makes a systemd service restart itself if it crashes?", "Restart=on-failure in the [Service] section", ["WantedBy=multi-user.target", "A line in /etc/fstab", "After=network.target"], "Add RestartSec= for a pause; run systemctl daemon-reload after editing units."),
    Q("easy", "Which systemd target is a normal server with networking and no desktop?", "multi-user.target", ["graphical.target", "rescue.target", "emergency.target"], "systemctl get-default shows the current default target."),
    Q("hard", "On RHEL 9 you must reset a forgotten root password at the console. The usual way is…", "Interrupt GRUB, add rd.break, remount /sysroot read-write, chroot, run passwd, then touch /.autorelabel", ["Log in as root with a blank password", "Delete /etc/shadow", "Boot normally and run sudo passwd as any user"], "The autorelabel fixes the SELinux label on /etc/shadow; without it logins can fail."),
])
QS["s4"] = ("lxdisk", [
    Q("easy", "Which command lists disks and partitions as a tree?", "lsblk", ["lscpu", "lsmod", "lsof"], "lsblk -f also shows file systems and UUIDs."),
    Q("easy", "df -h shows…", "free and used space on each mounted file system", ["the size of each folder", "memory use", "disk read speed"], "du -sh shows the size of a folder."),
    Q("medium", "In LVM, the order from disk upwards is…", "Physical volume -> volume group -> logical volume", ["Logical volume -> volume group -> physical volume", "Volume group -> partition -> logical volume", "File system -> physical volume -> volume group"], "pvcreate, vgcreate, lvcreate, then mkfs and mount."),
    Q("medium", "You extended an LV that holds an XFS file system. Which command grows the file system?", "xfs_growfs /mountpoint", ["resize2fs on the XFS volume", "mkfs.xfs again", "fsck -y"], "resize2fs is for ext4. lvextend -r grows the LV and the file system together."),
    Q("medium", "A wrong line in /etc/fstab can…", "stop the server booting normally, so test with mount -a first", ["only slow down logins", "erase the disk", "never cause problems"], "Use UUIDs, and add nofail for disks that may be missing."),
    Q("medium", "RAID 5 with four 2 TB disks gives about how much usable space?", "6 TB", ["8 TB", "4 TB", "2 TB"], "One disk's worth goes to parity: (4 - 1) x 2 TB."),
    Q("hard", "df shows 40% free, yet new files cannot be created. A likely cause is…", "The file system has run out of inodes (check df -i)", ["The CPU is busy", "Swap is full", "DNS is down"], "Millions of tiny files (old sessions, mail queues) can use up inodes before space."),
    Q("easy", "Which RAID level mirrors the same data on two disks?", "RAID 1", ["RAID 0", "RAID 5", "RAID 6"], "RAID 0 stripes with no safety; RAID 1 survives one disk failing. RAID is not a backup."),
    Q("medium", "To share a folder from a Linux server to Windows PCs in an office, you would use…", "Samba (SMB)", ["Swap", "cron", "LVM snapshots"], "NFS is the usual choice between Linux machines."),
    Q("hard", "The disk is full, but du adds up to much less than df shows as used. A common cause is…", "A deleted file still held open by a running process (find it with lsof +L1)", ["The disk is new", "Too many users are logged in", "The swap partition is too small"], "Space comes back when the process closes the file or restarts; truncate logs instead of deleting them."),
])
QS["s5"] = ("lxnet", [
    Q("easy", "Which command shows the IP addresses on a Linux server?", "ip addr", ["ipconfig /all", "lsblk", "uname -a"], "ip route shows the routes; ipconfig is Windows."),
    Q("easy", "Which file lists the DNS servers a Linux machine uses?", "/etc/resolv.conf", ["/etc/hosts.allow", "/etc/fstab", "/etc/dns.conf"], "On systemd-resolved systems, resolvectl status shows the real servers."),
    Q("medium", "Which command shows which program is listening on port 443?", "ss -tlnp | grep 443", ["ping 443", "df -h 443", "chmod 443"], "-t TCP, -l listening, -n numbers, -p process."),
    Q("medium", "For passwordless SSH login to a server, what do you copy to it?", "Your public key, with ssh-copy-id, into ~/.ssh/authorized_keys", ["Your private key", "The server's /etc/shadow", "Your root password in a text file"], "The private key never leaves your machine."),
    Q("medium", "On RHEL, how do you open port 8080/tcp permanently in firewalld?", "firewall-cmd --permanent --add-port=8080/tcp, then firewall-cmd --reload", ["iptables -F", "systemctl stop firewalld", "chmod 8080 /etc/firewalld"], "Without --permanent the rule is lost on reload or reboot."),
    Q("medium", "Why use rsync instead of scp for a nightly copy of a large folder?", "rsync sends only what changed, so repeat runs are much faster", ["rsync needs no network", "scp cannot copy folders", "rsync encrypts better than SSH"], "rsync -avz over SSH is the classic backup copy."),
    Q("hard", "ping 8.8.8.8 works but ping google.com fails. What is most likely wrong?", "DNS name resolution", ["The network cable", "The default gateway", "The CPU"], "Reaching an IP proves the link and gateway work; check /etc/resolv.conf and dig."),
    Q("easy", "Which line in /etc/ssh/sshd_config blocks direct root login over SSH?", "PermitRootLogin no", ["RootLogin false", "DenyRoot yes", "AllowRoot 0"], "Restart sshd after the change, with a second session still open."),
    Q("medium", "How many usable host addresses does a /26 subnet have?", "62", ["64", "30", "126"], "2^(32-26) = 64, minus the network and broadcast addresses."),
    Q("hard", "Logs on two servers show different times for the same event. What fixes this?", "Time sync with chrony (NTP) on every server", ["A bigger swap file", "Putting SELinux in permissive mode", "A new SSH key"], "chronyc sources shows the time servers; matching clocks matter for logs, TLS and Kerberos."),
])
QS["s6"] = ("lxsec", [
    Q("easy", "SELinux 'enforcing' mode means…", "rules are applied: violations are blocked and logged", ["SELinux is off", "violations are only logged", "only root is checked"], "Permissive mode only logs; getenforce shows the mode."),
    Q("easy", "On RHEL, which log file records SSH logins and sudo use?", "/var/log/secure", ["/var/log/boot.log", "/etc/login.defs", "/var/log/dnf.log"], "Ubuntu uses /var/log/auth.log."),
    Q("medium", "Apache's files moved to /web and SELinux now blocks them. The right fix is…", "Give /web the httpd_sys_content_t type with semanage fcontext, then restorecon", ["setenforce 0 for ever", "chmod 777 /web", "Turn off the firewall"], "semanage makes the label permanent; restorecon applies it."),
    Q("medium", "Fail2ban protects a server by…", "banning IPs that fail to log in many times", ["encrypting the disk", "updating packages", "backing up logs"], "It reads logs and adds firewall rules for a set time."),
    Q("medium", "Which command shows recent failed login attempts?", "lastb", ["who", "uptime", "lsblk"], "last shows successful logins; lastb reads /var/log/btmp."),
    Q("medium", "Least privilege for an app service means…", "run it as its own non-root user with only the access it needs", ["run it as root to avoid errors", "give everyone sudo", "share one admin password"], "If the app is hacked, the damage stays small."),
    Q("easy", "Which command installs only security updates on RHEL?", "dnf update --security", ["dnf remove --security", "dnf clean all", "rpm -e security"], "dnf updateinfo list shows pending security advisories."),
    Q("hard", "Where do you look first to see why SELinux denied something?", "/var/log/audit/audit.log, using ausearch -m AVC or sealert", ["/etc/selinux/config only", "~/.bashrc", "/var/log/dnf.log"], "AVC denial messages name the process, the file and both labels."),
    Q("medium", "CIS benchmarks are…", "published checklists of secure settings for an operating system", ["a speed test", "a Linux distribution", "a backup tool"], "Tools like OpenSCAP can scan a server against them."),
    Q("hard", "Let's Encrypt certificates last 90 days. What should an admin do?", "Automate renewal (certbot renew from a timer) and monitor the expiry date", ["Renew by hand once a year", "Use a self-signed certificate on the public site", "Turn off HTTPS when it expires"], "Expired certificates are one of the most common avoidable outages."),
])
QS["s7"] = ("lxbash", [
    Q("easy", "What does this print?", "Hello Asha / Hello $NAME", ["Hello Asha / Hello Asha", "Hello $NAME / Hello $NAME", "Hello $NAME / Hello Asha"], "Double quotes expand variables; single quotes keep text exactly. (/ marks a new line.)", "NAME=Asha\necho \"Hello $NAME\"\necho 'Hello $NAME'", "bash"),
    Q("easy", "What does exit 0 at the end of a script mean?", "The script finished successfully", ["The script failed", "Run the script again", "Delete the script"], "Any non-zero exit code means failure; cron and Ansible check this."),
    Q("medium", "What does this print?", "1 2 3", ["123", "1", "3 2 1"], "The loop prints each value with a space; the last echo ends the line.", "for i in 1 2 3; do\n  echo -n \"$i \"\ndone\necho", "bash"),
    Q("medium", "What does this print?", "big", ["small", "7", "an error"], "-gt means greater than for numbers.", "x=7\nif [ \"$x\" -gt 5 ]; then echo big; else echo small; fi", "bash"),
    Q("medium", "What does this print?", "1 / 0", ["0 / 1", "1 / 1", "0 / 0"], "$? holds the exit code of the last command: false gives 1, true gives 0. (/ marks a new line.)", "false\necho $?\ntrue\necho $?", "bash"),
    Q("medium", "What does this print?", "9", ["45", "$1 + $2", "4 5"], "$1 and $2 are the function's arguments; $(( )) does the maths.", "add() { echo $(( $1 + $2 )); }\nadd 4 5", "bash"),
    Q("medium", "What does this print?", "3", ["0", "1", "4"], "The loop reads one host per line from the here-document.", "count=0\nwhile read -r line; do\n  count=$((count+1))\ndone <<'EOF'\nweb01\nweb02\ndb01\nEOF\necho $count", "bash"),
    Q("hard", "What does this print?", "start", ["start / end", "end", "nothing at all"], "set -e stops the script at the first failing command, so 'end' never runs.", "set -e\necho start\nfalse\necho end", "bash"),
    Q("easy", "Ansible playbooks are written in…", "YAML", ["XML", "C", "HTML"], "Indentation matters in YAML; use spaces, not tabs."),
    Q("hard", "Why are Ansible modules such as ansible.builtin.package better than running shell commands?", "They are idempotent: running the playbook again makes no extra changes", ["They are faster to type", "They need no SSH", "They only work on Windows"], "Modules check the current state first and report changed only when they act."),
])
QS["s8"] = ("lxops", [
    Q("easy", "Which command checks an Nginx config for errors before reloading?", "nginx -t", ["nginx --check-all", "systemctl test nginx", "nginx -v"], "Apache's version is apachectl configtest."),
    Q("easy", "A backup is only useful if…", "you have tested restoring it", ["it sits on the same disk", "nobody ever checks it", "it is very large"], "Schedule restore tests just like backups."),
    Q("medium", "The 3-2-1 backup rule means…", "3 copies, on 2 kinds of storage, with 1 kept off-site", ["3 servers, 2 disks, 1 user", "back up 3 times a day for 2 days", "delete 3 backups every 2 weeks"], "Off-site (or offline) copies protect against fire, theft and ransomware."),
    Q("medium", "Load average on a 4-core server is 12. This means…", "far more work is waiting than the CPUs can handle; check top for the cause", ["the server is idle", "only 12% of the CPU is used", "the disk is 12% full"], "Compare load with the number of cores; processes waiting on disk also raise it."),
    Q("medium", "logrotate is used to…", "rotate, compress and delete old log files on a schedule", ["send logs to Google", "read logs live", "encrypt logs"], "Configs live in /etc/logrotate.d/."),
    Q("medium", "free -h shows little 'free' memory but a lot of 'available'. This means…", "Linux is using spare memory as cache and gives it back when needed", ["the server is out of memory", "swap is broken", "there is surely a memory leak"], "Watch 'available' and swap activity, not 'free'."),
    Q("hard", "What does this print?", "CPU / DISK", ["DISK", "CPU / MEM / DISK", "MEM"], "tr puts each metric on its own line; awk splits on ':' and prints names above 80. (/ marks a new line.)", "echo \"CPU:85 MEM:40 DISK:92\" | tr ' ' '\\n' | awk -F: '$2>80 {print $1}'", "bash"),
    Q("medium", "Podman differs from Docker mainly because…", "it runs containers without a central daemon and can run them rootless", ["it cannot run Docker images", "it only works on Windows", "it is a full virtual machine"], "Podman is the default container tool on RHEL."),
    Q("easy", "In Windows Server, Active Directory is used to…", "manage users, computers and logins centrally", ["host websites only", "back up disks", "replace the network cables"], "Linux servers can join AD with realmd and SSSD."),
    Q("hard", "A website on a Linux server is slow. A good order of checks is…", "Load and CPU (top), memory (free), disk I/O and space (iostat, df), then network and app logs", ["Reboot first and see", "Reinstall the web server", "Buy more RAM at once"], "Measure before you change anything, and note what you found."),
])
QS["s9"] = ("lxproj", [
    Q("easy", "What makes a sysadmin project convincing in an interview?", "Scripts and configs on GitHub, a setup diagram and proof it works (screenshots or a short video)", ["Only a list of commands you know", "A photo of a certificate", "A copied blog post"], "Show what you built and how you checked it."),
    Q("medium", "Which sysadmin project description is strongest?", "Built a LAMP server on Rocky Linux 9 with HTTPS, firewalld and SELinux enforcing; nightly backups tested by restoring to a second VM", ["Know Linux", "Did a Linux course", "Worked on servers"], "Specific, checkable and shows good habits."),
    Q("easy", "A sysadmin project README should include…", "What it does, a setup diagram, how to run it and what you would improve", ["Root passwords", "Only the title", "Nothing; the code explains itself"], "Make it easy for an interviewer to follow."),
    Q("medium", "In an interview, the best way to tell a troubleshooting story is…", "symptom -> logs checked -> cause found -> fix -> how you verified -> how you prevented it", ["say it just started working", "list every command you know", "blame the network team"], "The same order works for any outage question."),
    Q("hard", "Before pushing your Ansible project to a public GitHub repo, you should…", "Remove passwords and keys, and keep secrets in Ansible Vault or outside Git", ["Commit the private SSH key so others can test", "Put server IPs and the root password in the README", "Make it public first and clean up later"], "Anything pushed once can be copied, even if you delete it later."),
])

TASKS = {
    "s1": ["Install Rocky Linux or Ubuntu Server in VirtualBox, then explore /etc, /var/log and /home and write one line on what each folder holds.",
           "Using only grep, sort, uniq, head and wc, find the top 5 IP addresses in a sample web server access log; save the commands you used."],
    "s2": ["Create users asha and ravi and a group 'finance'; make a shared folder /srv/finance where both can create files and others cannot see anything.",
           "Install, update and remove a package with dnf or apt, then find which package owns /usr/bin/ssh and note the commands."],
    "s3": ["Write a tiny script and a systemd service unit for it with Restart=on-failure; kill the process and show in journalctl that it came back.",
           "Schedule a cron job (or systemd timer) that writes the date and uptime to a log every 10 minutes, and check it ran."],
    "s4": ["Add two virtual disks to your VM, build an LVM volume group, create an XFS logical volume, mount it through /etc/fstab, then extend it by 1 GB.",
           "Fill a test folder with large files, find the biggest ones with du and find, and write a short 'disk full' checklist."],
    "s5": ["Set a static IP with nmcli, set up SSH key login from your laptop, then turn off password login and root login.",
           "Open only ports 22 and 80 in firewalld or ufw, run a web server, and test it from another machine with curl and ss."],
    "s6": ["Serve a website from a non-standard folder with SELinux enforcing: find the denial in the audit log and fix the context properly.",
           "Install fail2ban for SSH, trigger a ban from a second VM with wrong passwords, then unban the IP."],
    "s7": ["Write a Bash script that reads a list of user names from a file, creates any that are missing and logs what it did; make it safe to run twice.",
           "Write an Ansible playbook that installs Nginx, copies an index page and starts the service on two VMs; run it twice and show 'changed=0' the second time."],
    "s8": ["Host a small PHP or static site on Nginx or Apache with a MariaDB database, then back up the site and database and restore both on a fresh VM.",
           "Set up Zabbix or Prometheus with node_exporter on two servers and create an alert for disk usage above 80%."],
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
