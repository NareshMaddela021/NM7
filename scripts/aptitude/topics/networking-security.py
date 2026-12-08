"""Networking and security: 40 easy, 40 medium, 20 hard questions on the OSI and TCP/IP models, IP addressing and
subnetting, protocols and ports, DNS, HTTPS and TLS, Wi-Fi, firewalls, encryption and hashing, phishing and malware,
and passwords and MFA.

Build with:  python3 scripts/aptitude/build_topic.py networking-security scripts/aptitude/topics/networking-security.py --balance

Every IP addressing and subnetting question carries "ip": a function that works the answer out with Python's
ipaddress module; the builder refuses to write unless exactly one option equals what it returns.
"""

import ipaddress as ipa
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from techkit import Topic  # noqa: E402

t = Topic(seconds={"easy": 30, "medium": 45, "hard": 75})
add = t.add


def net(s):
    return ipa.ip_network(s, strict=False)


def usable(s):
    return net(s).num_addresses - 2


def only(options, test):
    """The one option (an address) for which test(ip_address) is true."""
    hits = [o for o in options if test(ipa.ip_address(o))]
    return hits[0] if len(hits) == 1 else f"{len(hits)} options fit"


def ipq(level, text, right, wrong, hints, solution, shortcut, fn):
    return add(level, "ip-addressing", text, right, wrong, hints, solution, shortcut, ip=fn, extra_seconds=30)


# ============================================ EASY ============================================

add("easy", "osi", "How many layers does the OSI model have?", "7",
    [("4", "Four is the TCP/IP model."), ("5", "Five is a common 'hybrid' teaching model, not OSI."), ("6", "OSI has one more layer.")],
    ["Physical is the bottom layer.", "Application is the top layer.", "Please Do Not Throw Sausage Pizza Away."],
    "The OSI model has 7 layers: Physical, Data Link, Network, Transport, Session, Presentation, Application.",
    "OSI 7, TCP/IP 4.")
add("easy", "osi", "At which OSI layer does a router mainly work?", "Network layer (Layer 3)",
    [("Data Link layer (Layer 2)", "Switches forward by MAC address at Layer 2; routers use IP addresses."),
     ("Physical layer (Layer 1)", "Layer 1 is cables and signals, like hubs and repeaters."),
     ("Transport layer (Layer 4)", "Layer 4 is TCP and UDP between programs.")],
    ["Routers forward packets between networks.", "They read IP addresses.", "IP lives at Layer 3."],
    "A router chooses paths between networks using IP addresses, which belong to the Network layer (Layer 3).",
    "Hub L1, switch L2, router L3.")
add("easy", "osi", "A network switch forwards frames using which address?", "MAC address",
    [("IP address", "Routers forward by IP address; a basic switch uses MAC addresses."),
     ("Port number", "Port numbers identify programs at the Transport layer."),
     ("Domain name", "Domain names are turned into IP addresses by DNS.")],
    ["Switches work at Layer 2.", "Layer 2 addresses are burned into network cards.", "They are written like 3C:52:82:1A:00:F4."],
    "A switch learns which MAC address is on which port and forwards each frame only to the right port.",
    "Switch = MAC, router = IP.")
add("easy", "tcpip", "Which transport protocol is connection-oriented and resends lost data?", "TCP",
    [("UDP", "UDP sends without a connection and does not resend lost data."),
     ("IP", "IP is the Network layer and gives no delivery guarantee."),
     ("ICMP", "ICMP carries error and test messages such as ping.")],
    ["It sets up a connection first.", "It numbers bytes and waits for acknowledgements.", "Web pages and email use it."],
    "TCP sets up a connection (three-way handshake), numbers the data, and resends anything not acknowledged, so data arrives complete and in order.",
    "TCP = reliable, UDP = fast.")
add("easy", "tcpip", "Which protocol is usually better for live video calls, where a late packet is useless?", "UDP",
    [("TCP", "TCP would wait to resend lost packets, causing freezes in a live call."),
     ("FTP", "FTP transfers files."),
     ("SMTP", "SMTP sends email.")],
    ["Speed matters more than perfect delivery.", "Resending old video frames is pointless.", "It has no connection setup."],
    "Live audio and video prefer UDP: it adds little delay, and a lost packet is simply skipped instead of being resent late.",
    "Real time = UDP.")
add("easy", "ports", "Which port does HTTPS use by default?", "443",
    [("80", "80 is plain HTTP."), ("21", "21 is FTP control."), ("25", "25 is SMTP for sending mail.")],
    ["It is not 80.", "It is the secure web port.", "Four hundred and forty-three."],
    "HTTPS (HTTP over TLS) listens on port 443 by default; plain HTTP uses 80.", "HTTP 80, HTTPS 443.")
add("easy", "ports", "SSH, used to log in to a remote server securely, uses which default port?", "22",
    [("23", "23 is Telnet, which sends everything in plain text."), ("21", "21 is FTP."), ("3389", "3389 is Remote Desktop (RDP).")],
    ["It is just below Telnet's port.", "FTP is 21.", "Twenty-two."],
    "SSH uses TCP port 22. Telnet (23) did the same job without encryption, so SSH replaced it.", "FTP 21, SSH 22, Telnet 23, SMTP 25.")
add("easy", "ports", "DNS queries are sent to which port?", "53",
    [("67", "67 is the DHCP server port."), ("110", "110 is POP3."), ("8080", "8080 is a common alternative web port.")],
    ["It is a two-digit port.", "DNS uses UDP for most queries.", "Fifty-three."],
    "DNS listens on port 53 (UDP for normal queries, TCP for large replies and zone transfers).", "DNS 53.")
add("easy", "dns", "What does DNS do?", "Turns a domain name into an IP address",
    [("Gives a computer an IP address when it joins", "That is DHCP."),
     ("Encrypts web traffic", "That is TLS."),
     ("Finds the MAC address of an IP address", "That is ARP.")],
    ["You type a name, the computer needs a number.", "It is like a phone book.", "Domain Name System."],
    "DNS (Domain Name System) looks up names like mail.example.org and returns their IP addresses.",
    "DNS: name to number.")
add("easy", "dns", "Which device service automatically gives a laptop its IP address, gateway and DNS server when it joins Wi-Fi?", "DHCP",
    [("DNS", "DNS turns names into IP addresses."),
     ("NAT", "NAT translates private addresses to a public one."),
     ("ARP", "ARP maps IP addresses to MAC addresses.")],
    ["It hands out settings automatically.", "Its steps are Discover, Offer, Request, Acknowledge.", "Dynamic Host Configuration Protocol."],
    "DHCP leases an IP address and the other network settings to devices automatically.",
    "DHCP gives the address, DNS finds names.")
add("easy", "ip-basics", "How many bits long is an IPv4 address?", "32",
    [("64", "64 bits is half an IPv6 address."), ("128", "128 bits is IPv6."), ("48", "48 bits is a MAC address.")],
    ["Four numbers of 8 bits each.", "Each number is 0 to 255.", "4 x 8."],
    "An IPv4 address has 4 octets of 8 bits: 32 bits in all.", "IPv4 32, MAC 48, IPv6 128.")
add("easy", "ip-basics", "How many bits long is a MAC address?", "48",
    [("32", "32 bits is IPv4."), ("64", "64 bits is not the MAC length."), ("128", "128 bits is IPv6.")],
    ["It is written as six pairs of hex digits.", "Each pair is 8 bits.", "6 x 8."],
    "A MAC address is 6 bytes, written like 3C:52:82:1A:00:F4: 48 bits.", "Six hex pairs = 48 bits.")
ipq("easy", "How many usable host addresses does the network **192.168.1.0/24** have?", "254",
    [("256", "Forgot to remove the network and broadcast addresses."), ("255", "Removed only one of the two reserved addresses."), ("24", "24 is the prefix length, not a host count.")],
    ["/24 leaves 8 bits for hosts.", "2^8 = 256 addresses.", "Take away the network and broadcast addresses."],
    "A /24 has 2^8 = 256 addresses; the first (network) and last (broadcast) cannot be given to hosts, leaving 254.",
    "Usable hosts = 2^(32 - prefix) - 2.", lambda: usable("192.168.1.0/24"))
ipq("easy", "Write the prefix **/24** as a dotted-decimal subnet mask.", "255.255.255.0",
    [("255.255.0.0", "That is /16."), ("255.0.0.0", "That is /8."), ("255.255.255.255", "That is /32, a single address.")],
    ["/24 means 24 ones from the left.", "Each 255 is 8 ones.", "Three 255s, then a 0."],
    "24 one-bits fill the first three octets: 255.255.255.0.", "/8 = 255.0.0.0, /16 = 255.255.0.0, /24 = 255.255.255.0.",
    lambda: str(net("0.0.0.0/24").netmask))
ipq("easy", "A school laboratory PC has the address **192.168.10.77/24**. What is its network address?", "192.168.10.0",
    [("192.168.10.255", "That is the broadcast address."), ("192.168.0.0", "That would be a /16 network."), ("192.168.10.1", "That is usually the first host, often the gateway, not the network address.")],
    ["A /24 keeps the first three octets.", "Set the host part to 0.", "Only the last octet changes."],
    "With /24 the first three octets are the network; setting the last octet to 0 gives 192.168.10.0.",
    "/24: replace the last number with 0.", lambda: str(net("192.168.10.77/24").network_address))
ipq("easy", "Which of these is the IPv4 loopback address a computer uses to talk to itself?", "127.0.0.1",
    [("192.168.0.1", "A common home router address."), ("10.0.0.1", "A private address on a network."), ("0.0.0.0", "Means 'any address' or 'not set', not loopback.")],
    ["It never leaves the computer.", "Its name is localhost.", "It starts with 127."],
    "127.0.0.1 (localhost) is the loopback address: traffic sent to it stays inside the same computer.",
    "127.x.x.x = me.", lambda: only(["127.0.0.1", "192.168.0.1", "10.0.0.1", "0.0.0.0"], lambda a: a.is_loopback))
ipq("easy", "IPv6 was introduced because the world ran short of IPv4 addresses. What is the size of one IPv6 address, in bits?", "128",
    [("64", "64 bits is the usual size of an IPv6 network prefix, half the address."), ("32", "32 bits is IPv4."), ("48", "48 bits is a MAC address.")],
    ["It is four times IPv4.", "It is written as 8 groups of 4 hex digits.", "8 x 16."],
    "An IPv6 address has 8 groups of 16 bits: 128 bits.", "IPv6 = 4 x IPv4.", lambda: ipa.ip_address("::1").max_prefixlen)

add("easy", "devices", "Which device joins two different networks and forwards packets between them, such as a home network and the internet?", "Router",
    [("Hub", "A hub repeats signals to every port of one network."),
     ("Switch", "A switch connects devices inside one network."),
     ("Repeater", "A repeater boosts a signal on the same network.")],
    ["It works with IP addresses.", "Your home Wi-Fi box contains one.", "It routes between networks."],
    "A router connects networks and decides where each packet goes next using IP addresses.", "Between networks = router.")
add("easy", "devices", "What is the main difference between a hub and a switch?",
    "A hub sends data to every port; a switch sends it only to the port of the destination",
    [("A hub is faster than a switch", "A hub shares bandwidth and causes collisions, so it is slower."),
     ("A switch works only with Wi-Fi", "Switches are usually wired."),
     ("A hub reads IP addresses", "A hub does not read any address.")],
    ["One of them is 'dumb'.", "The other learns MAC addresses.", "Sending to everyone wastes bandwidth."],
    "A hub repeats every frame out of every port; a switch learns MAC addresses and forwards each frame only where it needs to go.",
    "Hub shouts, switch whispers.")
add("easy", "types", "A network that covers one office building or a college campus is called a:", "LAN",
    [("WAN", "A WAN spans cities or countries."), ("MAN", "A MAN covers a city."), ("PAN", "A PAN covers a few metres around one person, like Bluetooth.")],
    ["It is the smallest of the common building-level networks.", "L stands for local.", "Local Area Network."],
    "A Local Area Network (LAN) covers a small area such as a building or campus.", "PAN < LAN < MAN < WAN.")
add("easy", "tools", "The **ping** command checks whether a host is reachable. Which protocol does it use?", "ICMP",
    [("TCP", "ping does not open a TCP connection."), ("FTP", "FTP transfers files."), ("DHCP", "DHCP gives out addresses.")],
    ["It sends echo requests.", "The same protocol reports 'destination unreachable'.", "Internet Control Message Protocol."],
    "ping sends ICMP Echo Request packets and waits for Echo Reply packets, reporting the round-trip time.",
    "ping = ICMP echo.")
add("easy", "web", "What does the S in HTTPS add to HTTP?", "Encryption using TLS",
    [("Faster page loading", "Security, not speed, is the point."),
     ("Search engine support", "S does not mean search."),
     ("A static website", "S does not mean static.")],
    ["S stands for Secure.", "A padlock shows in the browser.", "It uses TLS."],
    "HTTPS is HTTP sent over TLS, which encrypts the data and proves the server's identity with a certificate.",
    "HTTPS = HTTP + TLS.")
add("easy", "web", "What does a padlock next to a website's address in the browser tell you?",
    "The connection to the site is encrypted",
    [("The website is safe and honest", "A scam site can also have a padlock; it only means the link is encrypted."),
     ("The site has no viruses", "A padlock says nothing about the content."),
     ("The government has approved the site", "Certificates are issued by certificate authorities, not as government approval.")],
    ["It is about the connection, not the owner.", "Phishing sites can get certificates too.", "Check the domain name as well."],
    "The padlock means the site uses HTTPS, so traffic between you and the site is encrypted. It does not prove the site is honest, so still check the domain.",
    "Padlock = private line, not a good person.")
add("easy", "wifi", "Which Wi-Fi security setting is the strongest choice for a home router today?", "WPA3",
    [("WEP", "WEP can be cracked in minutes."), ("WPA", "The first WPA is outdated."), ("Open (no password)", "An open network lets anyone join and read unencrypted traffic.")],
    ["Higher numbers are newer.", "WEP is the oldest and weakest.", "The newest standard is number 3."],
    "WPA3 is the newest Wi-Fi security standard; use WPA2 only if a device cannot do WPA3, and never WEP.",
    "WEP < WPA < WPA2 < WPA3.")
add("easy", "wifi", "What is an SSID?", "The name of a Wi-Fi network",
    [("The Wi-Fi password", "The password is the pre-shared key."), ("The router's IP address", "The SSID is a name, not an address."), ("The speed of the network", "The SSID says nothing about speed.")],
    ["You see it in the list of networks.", "Service Set Identifier.", "For example, 'Hostel-WiFi'."],
    "The SSID (Service Set Identifier) is the network name that appears in the list of available Wi-Fi networks.",
    "SSID = Wi-Fi name.")
add("easy", "firewall", "What does a firewall do?", "Allows or blocks network traffic based on rules",
    [("Removes viruses from files", "That is antivirus software."),
     ("Speeds up the internet", "A firewall filters traffic; it does not add speed."),
     ("Backs up data", "Backup software copies data.")],
    ["It sits between networks.", "It checks traffic against rules.", "Allow or deny."],
    "A firewall inspects traffic and allows or blocks it by rules such as source, destination, port and connection state.",
    "Firewall = gatekeeper with rules.")
add("easy", "malware", "An email says your bank account will be closed today unless you click a link and enter your PIN. What is this?", "Phishing",
    [("Spam filtering", "Spam filtering is a defence, not the attack."),
     ("A software update", "Banks never ask for a PIN through an email link."),
     ("Two-factor authentication", "2FA protects logins; it does not ask for your PIN by email.")],
    ["It creates urgency.", "It asks for secret details.", "It pretends to be a trusted brand."],
    "Phishing tricks people into giving passwords or PINs through fake messages that look trusted and create panic.",
    "Urgent + link + secret details = phishing.")
add("easy", "malware", "Which malware locks or encrypts your files and demands payment to unlock them?", "Ransomware",
    [("Spyware", "Spyware secretly watches what you do."),
     ("Adware", "Adware shows unwanted adverts."),
     ("A worm", "A worm spreads by itself across networks; it may carry ransomware but is not defined by the ransom.")],
    ["It asks for a ransom.", "Offline backups are the best defence.", "Files become unreadable."],
    "Ransomware encrypts files (or locks the system) and demands payment. Offline backups and updates are the main defences.",
    "Ransom = ransomware.")
add("easy", "malware", "What is the difference between a virus and a worm?",
    "A virus needs a host file and a user action; a worm spreads by itself over networks",
    [("A worm needs a host file; a virus does not", "This is the wrong way round."),
     ("They are the same thing", "They spread in different ways."),
     ("A virus only affects phones", "Viruses affect many systems.")],
    ["Think about how each one spreads.", "One attaches to programs or documents.", "The other copies itself across the network."],
    "A virus attaches to a file and runs when the file is opened; a worm copies itself from machine to machine without help.",
    "Worms crawl on their own.")
add("easy", "passwords", "Which password is the strongest?", "a long passphrase such as 'Mango!Train7Sky*River'",
    [("'Password@123'", "Common words with predictable add-ons are guessed quickly."),
     ("Your date of birth", "Personal details are easy to find and guess."),
     ("'qwerty'", "Keyboard patterns are among the first guesses.")],
    ["Length matters most.", "Avoid personal details and common words.", "Mix unrelated words and symbols."],
    "Length and unpredictability make a password strong. A long passphrase of unrelated words with symbols is hard to guess and easy to remember.",
    "Long and random beats short and clever.")
add("easy", "passwords", "Multi-factor authentication (MFA) asks for:", "Two or more different kinds of proof, such as a password and a code on your phone",
    [("Two passwords", "Two passwords are the same kind of proof (something you know)."),
     ("A longer password", "A longer password is still one factor."),
     ("Your username twice", "A username is not secret.")],
    ["Factors are know, have, are.", "A password is something you know.", "A phone code is something you have."],
    "MFA combines factors of different kinds: something you know (password), have (phone, key) or are (fingerprint). A stolen password alone is then not enough.",
    "Know + have (+ are).")
add("easy", "crypto", "What is hashing mainly used for?", "Making a fixed-size fingerprint of data that cannot be reversed",
    [("Hiding data so it can be decrypted later", "That is encryption; a hash cannot be turned back."),
     ("Compressing files", "Compression can be undone; hashing cannot."),
     ("Speeding up downloads", "Hashing does not change speed.")],
    ["The same input always gives the same output.", "You cannot get the input back.", "Used to store passwords and check files."],
    "A hash function such as SHA-256 turns any input into a fixed-size value. It is one-way, so it suits password storage and integrity checks.",
    "Encrypt = lock with a key; hash = one-way fingerprint.")
add("easy", "crypto", "In symmetric encryption:", "The same key encrypts and decrypts",
    [("A public key encrypts and a private key decrypts", "That is asymmetric encryption."),
     ("No key is used", "All encryption uses a key."),
     ("The data cannot be decrypted", "That describes hashing.")],
    ["Symmetric means the same on both sides.", "AES is an example.", "Both sides must share the key safely."],
    "Symmetric encryption (such as AES) uses one shared secret key for both encrypting and decrypting.",
    "Symmetric = one shared key, asymmetric = a key pair.")
add("easy", "security-basics", "In security, what does the CIA triad stand for?", "Confidentiality, Integrity, Availability",
    [("Control, Identity, Access", "These are related ideas, not the triad."),
     ("Cyber, Internet, Antivirus", "These are not the three goals."),
     ("Certificates, Identity, Authentication", "Authentication supports the goals but is not one of the three.")],
    ["They are the three goals of security.", "Keep secrets, keep data correct, keep systems up.", "C, I, A."],
    "Confidentiality (only the right people see it), Integrity (it is not changed wrongly) and Availability (it is there when needed).",
    "Secret, correct, up.")

add("easy", "osi", "Cables, connectors and the electrical or light signals on them belong to which OSI layer?", "Physical (Layer 1)",
    [("Data Link (Layer 2)", "Layer 2 deals with frames and MAC addresses, not the signals themselves."),
     ("Network (Layer 3)", "Layer 3 deals with IP addresses and routing."),
     ("Application (Layer 7)", "Layer 7 is where user programs talk, such as web browsers.")],
    ["It is the bottom layer.", "It moves raw bits.", "Copper, fibre and radio."],
    "The Physical layer carries raw bits as electrical, light or radio signals over cables, connectors and the air.",
    "Layer 1 = what you can touch.")
add("easy", "types", "In a star topology, every computer connects to one central switch. What happens if that switch fails?", "The whole network stops working",
    [("Only one computer stops working", "That is what happens if one computer's cable fails, not the centre."),
     ("Nothing, traffic goes around a ring", "A star has no ring to go around."),
     ("The network gets faster", "Losing the centre cannot speed anything up.")],
    ["Every link goes through the centre.", "There is no other path.", "It is a single point of failure."],
    "In a star, all traffic passes through the central device, so if it fails every computer loses the network; a single cable failure affects only one computer.",
    "Star: centre fails, all fail.")
add("easy", "types", "On a network, what does latency measure?", "The delay before data reaches the other end",
    [("How much data can be sent per second", "That is bandwidth."),
     ("How many devices are connected", "That is the network size."),
     ("How strong the Wi-Fi password is", "Passwords have nothing to do with latency.")],
    ["It is measured in milliseconds.", "ping shows it.", "Low is good for games and calls."],
    "Latency is the time data takes to travel (often measured as round-trip time by ping); bandwidth is how much data can flow per second.",
    "Latency = delay, bandwidth = width of the pipe.")
add("easy", "ports", "Which protocol does an email program use to send a message to the mail server?", "SMTP",
    [("POP3", "POP3 downloads mail from the server."),
     ("IMAP", "IMAP reads mail kept on the server."),
     ("FTP", "FTP transfers files.")],
    ["Sending, not receiving.", "Simple Mail Transfer Protocol.", "Ports 25 or 587."],
    "SMTP sends mail (client to server and server to server); POP3 and IMAP are for reading it.",
    "SMTP sends, POP3 / IMAP receive.")
add("easy", "malware", "You get an SMS saying your electricity will be cut tonight unless you call a number and pay a 'pending bill'. What is this called?", "Smishing (SMS phishing)",
    [("Spoofing a MAC address", "MAC spoofing is about network cards, not messages."),
     ("A software update", "Utilities do not demand urgent payments through unknown numbers."),
     ("Two-factor authentication", "2FA protects logins; it does not demand payments.")],
    ["It is phishing by text message.", "It creates panic to rush you.", "Check with the official website or office instead."],
    "Smishing is phishing over SMS: a fake urgent message pushes you to call, click or pay. Verify through official channels.",
    "SMS + urgency + payment = smishing.")
add("easy", "security-basics", "Why should you install security updates (patches) for your phone and laptop soon after they come out?",
    "They fix known flaws that attackers can use",
    [("They only change how the screen looks", "Security updates fix vulnerabilities, not just looks."),
     ("They make the battery last longer", "That is not their purpose."),
     ("They remove the need for passwords", "Updates do not replace passwords.")],
    ["Once a flaw is published, attackers look for unpatched devices.", "The update closes the hole.", "Delay leaves the hole open."],
    "Patches fix vulnerabilities. After a fix is released, the flaw becomes widely known, so unpatched devices are easy targets.",
    "Patch early, patch often.")

# ============================================ MEDIUM ============================================

add("medium", "osi", "Encryption and data format conversion belong to which OSI layer?", "Presentation (Layer 6)",
    [("Session (Layer 5)", "Session manages dialogues between programs."),
     ("Application (Layer 7)", "Application is where protocols like HTTP sit."),
     ("Transport (Layer 4)", "Transport handles end-to-end delivery.")],
    ["It is just below the Application layer.", "It presents data in a form the application can use.", "Layer 6."],
    "The Presentation layer (Layer 6) deals with data formats, compression and encryption.", "6 = how data looks.")
add("medium", "osi", "In OSI terms, a unit of data at the Transport layer (TCP) is called a:", "Segment",
    [("Frame", "A frame is the Layer 2 unit."), ("Packet", "A packet is the Layer 3 unit."), ("Bit", "Bits are Layer 1.")],
    ["Layer 2 is frames, Layer 3 is packets.", "Layer 4 splits data into pieces.", "TCP pieces."],
    "Units by layer: bits (1), frames (2), packets (3), segments for TCP or datagrams for UDP (4).",
    "Bits, frames, packets, segments.")
add("medium", "tcpip", "What is the correct order of TCP's three-way handshake?", "SYN, SYN-ACK, ACK",
    [("ACK, SYN, SYN-ACK", "The client starts with SYN."),
     ("SYN, ACK, FIN", "FIN closes a connection."),
     ("SYN-ACK, SYN, ACK", "The server's SYN-ACK answers the client's SYN.")],
    ["The client asks to synchronise first.", "The server agrees and asks back.", "The client confirms."],
    "The client sends SYN, the server replies SYN-ACK, and the client answers ACK; then data flows.",
    "Ask, agree, confirm.")
add("medium", "tcpip", "The TCP/IP model's Application layer covers which OSI layers?", "Application, Presentation and Session",
    [("Only Application", "TCP/IP folds three OSI layers into its Application layer."),
     ("Transport and Network", "Those map to TCP/IP's Transport and Internet layers."),
     ("Data Link and Physical", "Those map to TCP/IP's Link (Network Access) layer.")],
    ["TCP/IP has 4 layers, OSI has 7.", "The top of TCP/IP absorbs the top three of OSI.", "5, 6 and 7."],
    "TCP/IP's Application layer = OSI 5, 6, 7; Transport = 4; Internet = 3; Link = 2 and 1.",
    "Top 3 OSI = TCP/IP Application.")
add("medium", "ports", "Which pair of ports does an email client use to receive mail with IMAP and with POP3 (without TLS)?", "IMAP 143, POP3 110",
    [("IMAP 110, POP3 143", "The numbers are swapped."),
     ("IMAP 25, POP3 587", "25 and 587 are SMTP ports for sending."),
     ("IMAP 993, POP3 995", "Those are the TLS versions of IMAP and POP3.")],
    ["Both are for receiving, not sending.", "POP3 is the lower number.", "The secure versions are 993 and 995."],
    "IMAP uses 143 (993 with TLS) and POP3 uses 110 (995 with TLS). SMTP for sending uses 25 or 587.",
    "POP3 110, IMAP 143, SMTP 25.")
add("medium", "ports", "Windows Remote Desktop (RDP) listens on which port by default?", "3389",
    [("22", "22 is SSH."), ("8080", "8080 is a common alternative HTTP port."), ("445", "445 is SMB file sharing.")],
    ["It is a four-digit port.", "It is often attacked when left open to the internet.", "33-89."],
    "RDP uses TCP port 3389. Leaving it open to the internet invites brute-force attacks.", "RDP 3389.")
add("medium", "dns", "Which DNS record tells other mail servers where to deliver email for a domain?", "MX",
    [("A", "An A record maps a name to an IPv4 address."), ("CNAME", "A CNAME makes one name an alias of another."), ("TXT", "TXT holds text such as SPF rules, not the mail server.")],
    ["Mail eXchanger.", "It points to the mail server's name.", "It has a priority number."],
    "An MX (Mail Exchanger) record names the mail servers for a domain, each with a priority.",
    "MX = mail.")
add("medium", "dns", "Which DNS record maps a host name to an IPv6 address?", "AAAA",
    [("A", "A maps to an IPv4 address."), ("PTR", "PTR maps an address back to a name."), ("MX", "MX is for mail servers.")],
    ["IPv6 is four times as long as IPv4.", "The IPv4 record is A.", "So the IPv6 record is four As."],
    "An AAAA ('quad A') record maps a name to an IPv6 address; an A record maps to IPv4.", "A = IPv4, AAAA = IPv6.")
add("medium", "dns", "What is a CNAME record?", "An alias that points one domain name to another domain name",
    [("A record that points a name directly to an IP address", "That is an A or AAAA record."),
     ("The record for mail servers", "That is MX."),
     ("A record that maps an IP address to a name", "That is PTR (reverse DNS).")],
    ["Canonical name.", "It points at another name, not an address.", "For example, shop points to stores.host.in."],
    "A CNAME makes one name an alias of another (the canonical name); the lookup then continues with that name.",
    "CNAME = nickname.")
add("medium", "dns", "Your browser needs the IP address of a site it has never visited. Which is asked last, after the root and top-level-domain servers point the way?",
    "The domain's authoritative name server",
    [("The root server", "The root server only points to the top-level domain servers."),
     ("The DHCP server", "DHCP gives out addresses; it does not resolve names."),
     ("The web server itself", "The web server's address is what we are looking for.")],
    ["The lookup goes from general to specific.", "Root, then .in or .com, then ...", "The server that holds the domain's own records."],
    "A resolver asks a root server, which points to the top-level domain servers, which point to the domain's authoritative name server; that server gives the final answer.",
    "Root, TLD, authoritative.")
add("medium", "ip-basics", "What does ARP do on a local network?", "Finds the MAC address for a known IP address",
    [("Finds the IP address for a domain name", "That is DNS."),
     ("Assigns IP addresses", "That is DHCP."),
     ("Translates private addresses to public", "That is NAT.")],
    ["It works on the local network only.", "It broadcasts 'who has this IP?'", "The answer is a hardware address."],
    "ARP (Address Resolution Protocol) broadcasts a request for an IP address and gets back the MAC address to send frames to.",
    "ARP: IP to MAC.")
add("medium", "ip-basics", "What does NAT on a home router do?", "Lets many devices with private addresses share one public IP address",
    [("Encrypts all traffic", "NAT rewrites addresses; it does not encrypt."),
     ("Gives devices their IP addresses", "That is DHCP."),
     ("Blocks phishing emails", "NAT does not inspect email.")],
    ["Private addresses cannot be used on the internet.", "The router rewrites the source address.", "Network Address Translation."],
    "NAT rewrites private source addresses to the router's public address (and back for replies), so a whole home can use one public IP.",
    "Many private, one public.")
add("medium", "ip-basics", "What is a default gateway?", "The router address a device sends traffic to when the destination is on another network",
    [("The DNS server's address", "The DNS server answers name lookups."),
     ("The first address of every network", "The gateway is often .1 by habit, but it is defined as the router, not by position."),
     ("The device's own IP address", "A device does not send traffic for other networks to itself.")],
    ["Local traffic goes directly.", "Everything else goes through one door.", "That door is a router."],
    "A device sends packets for other networks to its default gateway, the local router, which forwards them on.",
    "Not local? Send it to the gateway.")

ipq("medium", "A lab network is **192.168.50.0/26**. How many usable host addresses does it give?", "62",
    [("64", "Forgot to remove the network and broadcast addresses."), ("126", "That is a /25."), ("30", "That is a /27.")],
    ["32 - 26 = 6 host bits.", "2^6 = 64 addresses.", "Take away 2."],
    "/26 leaves 6 host bits: 2^6 = 64 addresses, minus network and broadcast = 62 usable.",
    "2^(32 - 26) - 2.", lambda: usable("192.168.50.0/26"))
ipq("medium", "What is the dotted-decimal subnet mask for **/27**?", "255.255.255.224",
    [("255.255.255.240", "That is /28."), ("255.255.255.192", "That is /26."), ("255.255.255.248", "That is /29.")],
    ["The first 24 bits are 255.255.255.", "3 more one-bits in the last octet.", "128 + 64 + 32."],
    "/27 = 24 ones plus 3 more: 128 + 64 + 32 = 224, so 255.255.255.224.",
    "Last octet for /25 to /30: 128, 192, 224, 240, 248, 252.", lambda: str(net("0.0.0.0/27").netmask))
ipq("medium", "A subnet mask of **255.255.255.240** is the same as which prefix length?", "/28",
    [("/24", "That is 255.255.255.0."), ("/27", "That is 255.255.255.224."), ("/30", "That is 255.255.255.252.")],
    ["Count the one-bits.", "240 = 11110000.", "24 + 4."],
    "255.255.255 gives 24 ones and 240 (11110000) gives 4 more: /28.",
    "240 has four ones.", lambda: "/" + str(net("0.0.0.0/255.255.255.240").prefixlen))
ipq("medium", "A host has the address **172.16.45.200** with prefix **/20**. What is its network address?", "172.16.32.0",
    [("172.16.45.0", "That treats it as a /24."), ("172.16.0.0", "That treats it as a /16."), ("172.16.48.0", "That is the next /20 block, after this one.")],
    ["/20 keeps 4 bits of the third octet.", "Blocks of 16 in the third octet: 0, 16, 32, 48.", "45 falls in the block starting at 32."],
    "/20 means the third octet moves in steps of 16. 45 lies in 32 to 47, so the network is 172.16.32.0.",
    "Block size = 256 - mask octet (256 - 240 = 16).", lambda: str(net("172.16.45.200/20").network_address))
ipq("medium", "What is the broadcast address of the subnet that contains **192.168.5.130/25**?", "192.168.5.255",
    [("192.168.5.127", "That is the broadcast of the first half (0 to 127)."), ("192.168.5.128", "That is the network address."), ("192.168.5.254", "That is the last usable host.")],
    ["/25 splits the last octet into 0-127 and 128-255.", "130 is in the upper half.", "The broadcast is the last address of the block."],
    "/25 blocks are 0-127 and 128-255. 130 is in 128-255, so the broadcast is 192.168.5.255.",
    "Broadcast = next network - 1.", lambda: str(net("192.168.5.130/25").broadcast_address))
ipq("medium", "Which of these addresses is a private IPv4 address?", "172.20.1.5",
    [("172.32.1.5", "The private block is 172.16.0.0 to 172.31.255.255; 172.32 is outside it."), ("192.169.1.1", "The private block is 192.168.x.x, not 192.169."), ("11.0.0.1", "The private block is 10.x.x.x, not 11.")],
    ["Private blocks: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16.", "172.16 to 172.31 is private.", "Check each second octet carefully."],
    "Private ranges are 10.0.0.0/8, 172.16.0.0/12 (172.16 to 172.31) and 192.168.0.0/16. Only 172.20.1.5 falls inside one.",
    "10, 172.16-31, 192.168.",
    lambda: only(["172.20.1.5", "172.32.1.5", "192.169.1.1", "11.0.0.1"], lambda a: a.is_private))
ipq("medium", "PC1 is **192.168.1.70/26**. Which address is on the same subnet, so PC1 can reach it without a router?", "192.168.1.100",
    [("192.168.1.130", "130 is in the next block (128 to 191)."), ("192.168.1.60", "60 is in the block before (0 to 63)."), ("192.168.2.70", "The third octet differs, so it is another network.")],
    ["/26 blocks in the last octet: 0, 64, 128, 192.", "70 is in 64 to 127.", "Which option is also in 64 to 127?"],
    "/26 makes blocks of 64. 192.168.1.70 is in 64-127, and so is 192.168.1.100.",
    "Same block of 64 = same /26.",
    lambda: only(["192.168.1.100", "192.168.1.130", "192.168.1.60", "192.168.2.70"], lambda a: a in net("192.168.1.70/26")))
ipq("medium", "How many /27 subnets can a single /24 network be divided into?", "8",
    [("3", "3 is the number of extra bits; 2^3 subnets are made."), ("27", "27 is the new prefix length."), ("32", "32 is the size of each /27, not the number of subnets.")],
    ["Borrow 27 - 24 = 3 bits.", "Each borrowed bit doubles the subnets.", "2^3."],
    "Going from /24 to /27 borrows 3 bits, giving 2^3 = 8 subnets of 32 addresses each.",
    "Subnets = 2^(new prefix - old prefix).", lambda: len(list(net("192.168.0.0/24").subnets(new_prefix=27))))
ipq("medium", "In the network **10.1.1.0/29**, what is the first usable host address?", "10.1.1.1",
    [("10.1.1.0", "That is the network address itself."), ("10.1.1.7", "That is the broadcast address."), ("10.1.1.8", "That is the next /29 network.")],
    ["A /29 has 8 addresses: .0 to .7.", "The first is the network address.", "The next one is the first host."],
    "10.1.1.0/29 runs from .0 (network) to .7 (broadcast); the first usable host is 10.1.1.1.",
    "First host = network + 1.", lambda: str(next(net("10.1.1.0/29").hosts())))
ipq("medium", "What is the last usable host address in **192.168.0.64/26**?", "192.168.0.126",
    [("192.168.0.127", "That is the broadcast address."), ("192.168.0.63", "That belongs to the previous block."), ("192.168.0.128", "That is the next network.")],
    ["A /26 block has 64 addresses.", "64 + 63 = 127 is the broadcast.", "One less than the broadcast."],
    "192.168.0.64/26 runs from .64 to .127 (broadcast), so the last usable host is .126.",
    "Last host = broadcast - 1.", lambda: str(list(net("192.168.0.64/26").hosts())[-1]))
ipq("medium", "A department needs 50 usable host addresses in one subnet, wasting as few as possible. Which prefix should it get?", "/26",
    [("/27", "A /27 gives only 30 usable hosts."), ("/25", "A /25 works but wastes many more addresses (126 usable)."), ("/28", "A /28 gives only 14 usable hosts.")],
    ["Find the smallest block with at least 52 addresses.", "64 is the first power of two above 52.", "2^6 = 64 means 6 host bits."],
    "50 hosts + network + broadcast = 52 addresses, so the block needs 64 (2^6). 6 host bits leave a /26 (62 usable).",
    "Hosts + 2, round up to a power of two.",
    lambda: "/" + str(max(p for p in range(1, 31) if usable(f"10.0.0.0/{p}") >= 50)))
ipq("medium", "A Windows PC that could not reach a DHCP server gave itself an address. Which of these is that kind of self-assigned (link-local) address?", "169.254.12.7",
    [("192.168.1.12", "A normal private address, usually from a DHCP server."), ("10.0.12.7", "A private address, not link-local."), ("127.0.12.7", "That is in the loopback range.")],
    ["The range is 169.254.0.0/16.", "It is also called APIPA.", "It means DHCP failed."],
    "When DHCP fails, Windows picks an APIPA address from 169.254.0.0/16, which works only on the local link.",
    "169.254 = no DHCP reply.",
    lambda: only(["169.254.12.7", "192.168.1.12", "10.0.12.7", "127.0.12.7"], lambda a: a.is_link_local))

add("medium", "web", "In the TLS handshake for an HTTPS site, what does the server's certificate prove?",
    "That the public key belongs to the named website, as vouched for by a certificate authority",
    [("That the website is free of malware", "A certificate proves identity of the domain, not safety of content."),
     ("That the password you type is correct", "Certificates do not check passwords."),
     ("That the connection is faster", "Certificates are about trust, not speed.")],
    ["It is signed by a trusted third party.", "The browser checks the name on it.", "It ties a public key to a domain."],
    "The certificate binds the site's public key to its domain name and is signed by a certificate authority the browser trusts, so you know you are talking to that domain.",
    "Certificate = ID card for a domain.")
add("medium", "web", "Why does TLS use asymmetric encryption at the start and symmetric encryption for the rest of the session?",
    "Asymmetric methods safely agree a shared key; symmetric encryption is much faster for the bulk of the data",
    [("Symmetric encryption is less secure, so it is used only for small data", "Symmetric ciphers like AES are strong; they are used for the bulk because they are fast."),
     ("Asymmetric encryption cannot encrypt anything", "It can, but it is slow."),
     ("Browsers do not support symmetric encryption", "All browsers do.")],
    ["One kind is slow but solves key sharing.", "The other is fast but needs a shared key.", "Use the slow one to set up the fast one."],
    "Public-key methods let both sides agree a secret key over an open network; then fast symmetric encryption (such as AES) protects the session.",
    "Slow to set up, fast to talk.")
add("medium", "crypto", "Why are passwords stored with a salt before hashing?",
    "So that the same password gives different hashes, defeating precomputed tables",
    [("So the password can be decrypted later", "Hashes are not decrypted, salted or not."),
     ("To make the hash shorter", "A salt does not shorten the hash."),
     ("So users do not need MFA", "Salting protects stored hashes; it does not replace MFA.")],
    ["A salt is random data added to each password.", "Two users with 'india123' should not have the same hash.", "Rainbow tables stop working."],
    "A unique random salt per user is mixed in before hashing, so identical passwords get different hashes and precomputed (rainbow) tables are useless.",
    "Salt = unique random extra before hashing.")
add("medium", "crypto", "In public-key (asymmetric) encryption, to send Meera a secret message you encrypt it with:", "Meera's public key",
    [("Meera's private key", "Only Meera has her private key."),
     ("Your own private key", "That signs a message; anyone with your public key could read it."),
     ("Your own public key", "Then only you could decrypt it.")],
    ["The public key can be shared with anyone.", "Only the private key can undo it.", "Only Meera should read it."],
    "Encrypt with the recipient's public key; only the matching private key, which only Meera holds, can decrypt it.",
    "Encrypt to their public key, sign with your private key.")
add("medium", "crypto", "A digital signature mainly proves:", "Who sent the message and that it was not changed",
    [("That the message is secret", "A signature does not hide the message; encryption does."),
     ("That the message arrived quickly", "Signatures are about trust, not speed."),
     ("That the receiver read the message", "That would be a read receipt.")],
    ["It is made with the sender's private key.", "Anyone can check it with the public key.", "Authenticity and integrity."],
    "The sender signs a hash of the message with their private key; anyone with the public key can verify the sender and that nothing changed.",
    "Signature = who + unchanged.")
add("medium", "crypto", "Why is MD5 no longer recommended for security?", "Collisions (two inputs with the same hash) can be produced easily",
    [("It is too slow", "MD5 is fast; speed is part of the problem for passwords."),
     ("It can be decrypted with a key", "Hashes have no key to decrypt with."),
     ("Its output is too long", "MD5 is only 128 bits.")],
    ["A good hash should make collisions practically impossible.", "Researchers break MD5 that way in seconds.", "Use SHA-256 instead."],
    "MD5 is broken: attackers can create different inputs with the same hash. Use SHA-256 or newer, and slow hashes like bcrypt for passwords.",
    "MD5 and SHA-1 are retired.")
add("medium", "firewall", "What is the difference between an IDS and an IPS?",
    "An IDS detects and alerts; an IPS sits in the traffic path and can block attacks",
    [("An IDS blocks; an IPS only alerts", "This is the wrong way round."),
     ("They are antivirus programs", "They watch network traffic, not files on a disk."),
     ("An IPS gives out IP addresses", "IPS means Intrusion Prevention System.")],
    ["D is for detection, P is for prevention.", "One only watches a copy of traffic.", "The other stands inline."],
    "An Intrusion Detection System watches and raises alerts; an Intrusion Prevention System sits inline and drops malicious traffic.",
    "Detect = alarm, prevent = lock.")
add("medium", "firewall", "A stateful firewall differs from a simple packet filter because it:",
    "Remembers connections and allows reply traffic for connections started from inside",
    [("Checks every packet against antivirus signatures", "That is deep inspection or antivirus, not what 'stateful' means."),
     ("Only works on Wi-Fi", "Firewalls work on any network."),
     ("Encrypts all traffic", "Firewalls filter; VPNs encrypt.")],
    ["State means memory of connections.", "Replies to your own requests are allowed in.", "Unrequested inbound traffic is dropped."],
    "A stateful firewall tracks each connection, so replies to connections started inside are allowed while unrequested inbound traffic is blocked.",
    "Stateful = remembers who asked.")
add("medium", "firewall", "What does a VPN do when you use public Wi-Fi at a railway station?",
    "Creates an encrypted tunnel from your device to the VPN server",
    [("Makes your device immune to malware", "A VPN does not stop you running malware."),
     ("Speeds up the Wi-Fi", "Encryption usually adds a little delay."),
     ("Turns HTTP into HTTPS on the website", "The website still decides whether it uses HTTPS.")],
    ["Others on the same Wi-Fi cannot read the traffic.", "The traffic is wrapped and encrypted.", "Virtual Private Network."],
    "A VPN encrypts traffic between your device and the VPN server, so people on the same Wi-Fi cannot read or change it.",
    "VPN = private tunnel over a public network.")
add("medium", "wifi", "What is a practical difference between the 2.4 GHz and 5 GHz Wi-Fi bands?",
    "2.4 GHz reaches farther through walls; 5 GHz is faster but has shorter range",
    [("5 GHz reaches farther; 2.4 GHz is faster", "This is the wrong way round."),
     ("They are the same except for the name", "They differ in range, speed and interference."),
     ("5 GHz works only outdoors", "5 GHz is common indoors.")],
    ["Higher frequency signals fade faster through walls.", "Higher frequency bands have more room for speed.", "2.4 GHz is crowded but long-range."],
    "Lower frequency (2.4 GHz) travels farther and passes walls better; 5 GHz offers more channels and speed over shorter distances.",
    "2.4 far, 5 fast.")
add("medium", "attacks", "Thousands of hacked devices flood a college website with requests so real students cannot use it. This is a:", "DDoS attack",
    [("Phishing attack", "Phishing tricks people into giving details."),
     ("SQL injection", "SQL injection attacks a database through input fields."),
     ("Man-in-the-middle attack", "MITM intercepts traffic between two parties.")],
    ["The aim is to make the site unavailable.", "The traffic comes from many places at once.", "Distributed Denial of Service."],
    "A Distributed Denial of Service attack overwhelms a service with traffic from many machines (a botnet), hitting availability.",
    "Many machines, one flood = DDoS.")
add("medium", "attacks", "An attacker types **' OR '1'='1** into a login form's username box to log in without a password. What attack is this?", "SQL injection",
    [("Cross-site scripting", "XSS injects scripts into web pages viewed by other users."),
     ("Brute force", "Brute force tries many passwords."),
     ("DDoS", "DDoS floods a service with traffic.")],
    ["The input changes a database query.", "The quote breaks out of the string.", "Parameterised queries prevent it."],
    "The input changes the SQL query so its condition is always true. Parameterised (prepared) queries treat input as data, which stops SQL injection.",
    "Input inside a query = SQL injection.")
add("medium", "attacks", "A caller says he is from the IT help desk and asks an employee for her password to 'fix her account'. What is this?", "Social engineering",
    [("A brute-force attack", "No passwords are being guessed."),
     ("A software bug", "No software is at fault; a person is being tricked."),
     ("Encryption", "Nothing is being encrypted.")],
    ["The attack targets the person, not the computer.", "Real IT staff never need your password.", "Pretending to be someone trusted."],
    "Social engineering manipulates people into giving access. Help desks never need your password; verify the caller through an official number.",
    "Never share a password, whoever asks.")
add("medium", "passwords", "Which of these is an example of the 'something you are' factor?", "A fingerprint scan",
    [("A one-time code from an app", "That is something you have (the phone)."),
     ("A PIN", "That is something you know."),
     ("A security key on a keyring", "That is something you have.")],
    ["Know, have, are.", "'Are' means part of your body.", "Biometrics."],
    "Biometrics such as fingerprints or face scans are 'something you are'; PINs are 'know'; phones and keys are 'have'.",
    "Body = are.")
add("medium", "passwords", "Why is using the same password on many sites dangerous?",
    "If one site leaks it, attackers try it on your other accounts",
    [("Sites refuse passwords used elsewhere", "Sites cannot see your other passwords."),
     ("It makes the password shorter", "Reuse does not change length."),
     ("Browsers block reused passwords", "Browsers may warn, but the danger is credential stuffing.")],
    ["Leaks happen often.", "Attackers try leaked email and password pairs everywhere.", "This is called credential stuffing."],
    "When one site is breached, attackers try the same email and password on other services (credential stuffing). A password manager makes unique passwords easy.",
    "One site, one password.")

# ============================================ HARD ============================================

ipq("hard", "Find the network address of the host **10.45.200.17/13**.", "10.40.0.0",
    [("10.45.0.0", "That treats it as a /16."), ("10.0.0.0", "That treats it as a /8."), ("10.32.0.0", "With /13 the second octet moves in steps of 8, so 45 is in the block starting at 40.")],
    ["/13 = 8 bits of the first octet + 5 of the second.", "The second octet moves in steps of 2^(16 - 13) = 8.", "Blocks: 32, 40, 48 ..."],
    "/13 leaves 3 host bits in the second octet, so blocks are 8 wide: 40 to 47 contains 45. The network is 10.40.0.0.",
    "Block size = 256 - mask octet (256 - 248 = 8).", lambda: str(net("10.45.200.17/13").network_address))
ipq("hard", "How many usable host addresses are in a **/21** subnet?", "2046",
    [("2048", "Forgot to remove the network and broadcast addresses."), ("1022", "That is a /22."), ("4094", "That is a /20.")],
    ["32 - 21 = 11 host bits.", "2^11 = 2048.", "Subtract 2."],
    "/21 leaves 11 host bits: 2^11 = 2048 addresses, 2046 usable.", "2^(32 - p) - 2.", lambda: usable("172.16.0.0/21"))
ipq("hard", "A router has the four routes 192.168.4.0/24, 192.168.5.0/24, 192.168.6.0/24 and 192.168.7.0/24. Which single summary route covers exactly these four?", "192.168.4.0/22",
    [("192.168.0.0/22", "That covers 192.168.0.0 to 192.168.3.255, not 4 to 7."), ("192.168.4.0/23", "A /23 covers only two /24s (4 and 5)."), ("192.168.4.0/21", "A /21 covers eight /24s, from 0 to 7, more than these four.")],
    ["Four /24s need 2 fewer prefix bits.", "24 - 2 = 22.", "Does the block start at 4? 4 is a multiple of 4."],
    "Four contiguous /24s starting at a multiple of 4 (192.168.4) summarise to one /22: 192.168.4.0/22 covers 4.0 to 7.255.",
    "2^k networks aligned on a 2^k boundary = prefix - k.",
    lambda: str(next(ipa.collapse_addresses([net(f"192.168.{k}.0/24") for k in range(4, 8)]))))
ipq("hard", "A /24 must be split into equal subnets that each hold at least 30 hosts. What is the largest number of such subnets?", "8",
    [("4", "That uses /26 subnets, larger than needed."), ("16", "A /28 holds only 14 hosts."), ("7", "Subnet counts are powers of two here.")],
    ["30 hosts + 2 = 32 addresses.", "32 addresses = a /27.", "How many /27s in a /24?"],
    "Each subnet needs 32 addresses (30 usable), which is a /27. A /24 holds 2^(27 - 24) = 8 of them.",
    "Size the subnet, then count.",
    lambda: len(list(net("192.168.0.0/24").subnets(new_prefix=max(p for p in range(24, 31) if usable(f"192.168.0.0/{p}") >= 30)))))
ipq("hard", "What is the broadcast address of the network **172.16.0.0/14**?", "172.19.255.255",
    [("172.16.255.255", "That is the broadcast of a /16."), ("172.31.255.255", "That is the end of the whole private 172.16.0.0/12 block."), ("172.17.255.255", "That is the broadcast of a /15.")],
    ["/14 leaves 2 host bits in the second octet.", "The block covers 4 values of the second octet.", "16, 17, 18, 19."],
    "/14 spans 4 values of the second octet: 172.16 to 172.19. The last address is 172.19.255.255.",
    "Last address = start + block size - 1.", lambda: str(net("172.16.0.0/14").broadcast_address))
ipq("hard", "192.168.10.0/24 is divided into /28 subnets, numbered from the first one (192.168.10.0/28). Which is the 5th subnet?", "192.168.10.64/28",
    [("192.168.10.80/28", "That is the 6th; the first one starts at 0."), ("192.168.10.48/28", "That is the 4th."), ("192.168.10.5/28", "Subnets start at multiples of 16, not at the subnet number.")],
    ["Each /28 has 16 addresses.", "Subnet n starts at 16 x (n - 1).", "16 x 4."],
    "/28 blocks start at 0, 16, 32, 48, 64 ... so the 5th starts at 64: 192.168.10.64/28.",
    "nth block start = (n - 1) x block size.", lambda: str(list(net("192.168.10.0/24").subnets(new_prefix=28))[4]))
ipq("hard", "What is the shortest valid way to write the IPv6 address **2001:0db8:0000:0000:0000:ff00:0042:8329**?", "2001:db8::ff00:42:8329",
    [("2001:db8:0:0:0:ff00:42:8329", "Valid, but not the shortest: the run of zero groups can be written as ::."), ("2001:db8::ff00::42:8329", ":: can be used only once in an address."), ("2001:db8:ff00:42:8329", "The zero groups cannot simply be dropped without ::.")],
    ["Drop leading zeros in each group.", "Replace the longest run of zero groups with ::.", ":: may appear only once."],
    "Drop leading zeros (0db8 is db8, 0042 is 42) and replace the three zero groups with :: once: 2001:db8::ff00:42:8329.",
    "Leading zeros go; one :: for the longest zero run.", lambda: str(ipa.ip_address("2001:0db8:0000:0000:0000:ff00:0042:8329")))
ipq("hard", "An organisation receives the IPv6 prefix **2001:db8:abcd::/48** and gives each site a /64. How many /64 subnets does it have?", "65536",
    [("16", "That counts 4 bits; 64 - 48 = 16 bits are available."), ("256", "That is 2^8."), ("4096", "That is 2^12.")],
    ["Subnet bits = 64 - 48.", "That is 16 bits.", "2^16."],
    "From /48 to /64 there are 16 bits for subnets: 2^16 = 65,536 /64 subnets.",
    "Subnets = 2^(new prefix - old prefix).",
    lambda: net("2001:db8:abcd::/48").num_addresses // net("2001:db8:abcd::/64").num_addresses)

add("hard", "web", "A site serves HTTPS, but someone on the same café Wi-Fi strips users down to plain HTTP when they type the address without 'https'. Which header helps prevent this?",
    "HTTP Strict Transport Security (HSTS)",
    [("Content-Type", "Content-Type says what kind of data is sent."),
     ("Cache-Control", "Cache-Control controls caching."),
     ("Set-Cookie", "Set-Cookie stores cookies; it does not force HTTPS.")],
    ["The browser should remember to always use HTTPS.", "It stops downgrade (SSL stripping) attacks.", "Strict Transport Security."],
    "HSTS tells the browser to use only HTTPS for the site for a set time, so a downgrade to plain HTTP is refused.",
    "HSTS = always HTTPS for this site.")
add("hard", "crypto", "Which is the best way for a website to store user passwords?",
    "A slow, salted password hash such as bcrypt or Argon2",
    [("AES encryption with the key on the same server", "Anyone who steals the server can decrypt every password."),
     ("SHA-256 without a salt", "Unsalted fast hashes fall to precomputed tables and fast guessing."),
     ("Plain text in a protected database", "One breach exposes every password.")],
    ["Passwords should never be recoverable.", "Fast hashes let attackers guess billions per second.", "Choose something deliberately slow with a salt."],
    "Password hashes should be one-way, salted and deliberately slow (bcrypt, scrypt, Argon2) so stolen hashes are expensive to crack.",
    "Slow + salted + one-way.")
add("hard", "crypto", "Perfect forward secrecy in TLS means:",
    "If the server's private key is stolen later, past recorded sessions still cannot be decrypted",
    [("The certificate never expires", "Certificates still expire."),
     ("Messages can never be modified", "Integrity is a separate property."),
     ("The server keeps every session key forever", "The point is that session keys are not kept or derivable later.")],
    ["Each session uses a fresh, temporary key.", "The long-term key only signs, it does not encrypt the session key.", "Ephemeral Diffie-Hellman gives it."],
    "With ephemeral key exchange (ECDHE), each session key is temporary and never sent, so stealing the long-term key later does not unlock old recorded traffic.",
    "Fresh keys per session = forward secrecy.")
add("hard", "attacks", "On a website's comment box, an attacker posts a script that runs in other visitors' browsers and steals their session cookies. What attack is this, and a key defence?",
    "Stored cross-site scripting (XSS); encode output and use a Content Security Policy",
    [("SQL injection; use a firewall", "The script runs in browsers, not in the database."),
     ("DDoS; add more servers", "No flood of traffic is involved."),
     ("Phishing; train users", "Victims do nothing unusual; the site itself serves the script.")],
    ["The script is saved on the site and shown to others.", "It runs in the victim's browser.", "Escape user content when you display it."],
    "Stored XSS saves malicious script in the site's content. Encoding output, validating input, HttpOnly cookies and a Content Security Policy defend against it.",
    "Script in a page from user input = XSS.")
add("hard", "attacks", "An attacker on the same Wi-Fi sends fake ARP replies so that a victim's traffic goes through the attacker's laptop. What is this?",
    "ARP spoofing, used for a man-in-the-middle attack",
    [("DNS over HTTPS", "DoH is a privacy feature, not an attack."),
     ("A brute-force attack on the Wi-Fi password", "The attacker is already on the network."),
     ("A DHCP lease renewal", "DHCP renewals are normal operation.")],
    ["ARP has no authentication.", "The attacker claims to be the gateway's MAC.", "Traffic passes through the attacker."],
    "ARP spoofing poisons the victim's ARP cache so the attacker's MAC is tied to the gateway's IP; traffic then flows through the attacker (man in the middle).",
    "Fake ARP = man in the middle.")
add("hard", "security-basics", "A new intern needs to read sales reports only. Giving her just read access to that folder follows which principle?", "Least privilege",
    [("Defence in depth", "Defence in depth means several layers of security."),
     ("Security through obscurity", "That means relying on secrecy of design."),
     ("Separation of duties", "That splits a task so no one person can complete a risky action alone.")],
    ["Give only what the job needs.", "Nothing more.", "It limits the damage if her account is misused."],
    "Least privilege grants each user only the access needed for the job, limiting damage from mistakes or stolen accounts.",
    "Only what is needed, only while needed.")
add("hard", "security-basics", "A software flaw is being exploited before the vendor has released any fix. This is a:", "Zero-day vulnerability",
    [("Patched vulnerability", "A patched flaw already has a fix."),
     ("False positive", "A false positive is an alert with no real attack."),
     ("Denial of service", "DoS describes an effect, not a fix status.")],
    ["The vendor has had no days to fix it.", "No patch exists yet.", "Zero days."],
    "A zero-day is a flaw attackers use before a fix exists; defences then rely on layers like least privilege, monitoring and segmentation.",
    "No patch yet = zero-day.")
add("hard", "firewall", "A company puts its public web server in a separate network zone between the internet and its internal network. What is this zone called?", "DMZ (demilitarised zone)",
    [("VLAN trunk", "A trunk carries several VLANs over one link."),
     ("Intranet", "The intranet is the internal network."),
     ("Loopback network", "Loopback is a device talking to itself.")],
    ["Public servers are more likely to be attacked.", "If hacked, they should not reach internal systems.", "A buffer zone."],
    "A DMZ holds public-facing servers behind a firewall, separated from the internal network, so a compromised server does not give direct internal access.",
    "Public servers in the buffer zone.")
add("hard", "wifi", "Why is WPA3-Personal stronger than WPA2-Personal against someone who captured the Wi-Fi handshake?",
    "Its SAE handshake stops offline password guessing from a captured handshake",
    [("It uses a longer SSID", "The SSID length has nothing to do with it."),
     ("It hides the network from scans", "Hiding the SSID is not part of WPA3 and is weak anyway."),
     ("It turns off encryption for speed", "WPA3 keeps encryption on.")],
    ["With WPA2, a captured handshake can be cracked offline.", "WPA3 replaces the pre-shared key handshake.", "Simultaneous Authentication of Equals."],
    "WPA3-Personal uses SAE (Simultaneous Authentication of Equals), so a captured handshake cannot be used to guess the password offline.",
    "WPA3 SAE = no offline cracking.")
add("hard", "passwords", "Which second factor resists phishing best?",
    "A hardware security key (FIDO2 / passkey) bound to the real site",
    [("A code sent by SMS", "SMS codes can be typed into a fake site or stolen by SIM swap."),
     ("A one-time code from an authenticator app", "Better than SMS, but a fake site can still ask for the code."),
     ("Security questions", "Answers are often guessable or public.")],
    ["Some factors can be typed into a fake page.", "One kind checks the website's real domain.", "It uses public-key cryptography."],
    "FIDO2 keys and passkeys sign a challenge tied to the real site's domain, so a look-alike phishing site gets nothing usable.",
    "Passkeys check the domain for you.")
add("hard", "ports", "A server runs DHCP. Which ports do the DHCP server and client use?", "Server 67, client 68 (UDP)",
    [("Server 68, client 67 (UDP)", "The numbers are swapped."),
     ("Server 53, client 54 (UDP)", "53 is DNS."),
     ("Server 80, client 8080 (TCP)", "Those are web ports.")],
    ["DHCP uses UDP.", "The server's port is the lower one.", "Sixty-seven and sixty-eight."],
    "DHCP servers listen on UDP 67 and clients use UDP 68.", "DHCP 67/68, DNS 53.")

add("hard", "tools", "How does traceroute (tracert on Windows) find each router on the path to a host?",
    "It sends packets with TTL 1, 2, 3 ... and each router that drops one sends back an ICMP Time Exceeded message",
    [("It asks DNS for the list of routers", "DNS knows names and addresses, not paths."),
     ("Each router adds its name to the packet", "IPv4 packets do not collect router names."),
     ("It reads the routing table of every router", "It has no access to other routers' tables.")],
    ["TTL drops by one at each router.", "At zero the router discards the packet and reports back.", "Raise the TTL one step at a time."],
    "traceroute sends probes with increasing TTL; the router where TTL reaches 0 returns ICMP Time Exceeded, revealing itself, hop by hop.",
    "Rising TTL reveals each hop.")

QUESTIONS = t.done()
