"""Cloud computing: 24 easy, 24 medium, 12 hard questions on IaaS / PaaS / SaaS, public, private and hybrid clouds,
regions and availability zones, scaling, load balancing, storage types, the shared responsibility model and the
basic AWS and Azure service names.

Build with:  python3 scripts/aptitude/build_topic.py cloud scripts/aptitude/topics/cloud.py --balance

The few questions with arithmetic (SLA downtime, instance counts) carry "check", which the builder works out.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from techkit import Topic  # noqa: E402

t = Topic(seconds={"easy": 30, "medium": 45, "hard": 75})
add = t.add

# ============================================ EASY ============================================

add("easy", "service-models", "A company rents virtual machines, storage and networks from a provider and installs its own operating system and software. Which service model is this?", "IaaS",
    [("SaaS", "With SaaS you just use finished software; you install nothing."),
     ("PaaS", "With PaaS the provider runs the operating system and runtime; you bring only code."),
     ("On-premises", "On-premises means owning the hardware in your own building.")],
    ["You manage the operating system yourself.", "You rent raw computing building blocks.", "Infrastructure as a Service."],
    "Infrastructure as a Service gives virtual machines, storage and networking; you manage the operating system, middleware and apps.",
    "IaaS = rent the computer.")
add("easy", "service-models", "Students use a web-based email and document suite in the browser without installing anything. Which model is this?", "SaaS",
    [("IaaS", "IaaS would mean renting virtual machines and setting them up."),
     ("PaaS", "PaaS is a platform for developers to deploy their own code."),
     ("Hybrid cloud", "Hybrid cloud is a deployment model, not a service model.")],
    ["The software is ready to use.", "The provider runs everything.", "Software as a Service."],
    "Software as a Service delivers complete applications over the internet; users only sign in and use them.",
    "SaaS = rent the finished software.")
add("easy", "service-models", "A developer uploads only her application code, and the provider handles servers, operating system and runtime. Which model is this?", "PaaS",
    [("SaaS", "SaaS users do not upload their own code."),
     ("IaaS", "In IaaS she would manage the operating system and runtime herself."),
     ("Private cloud", "Private cloud is a deployment model.")],
    ["She manages the code, not the servers.", "A platform to run apps on.", "Platform as a Service."],
    "Platform as a Service gives a ready runtime and tools; the developer deploys code and the provider manages everything underneath.",
    "PaaS = bring your code.")
add("easy", "deployment", "A cloud whose resources are shared by many customers over the internet and run by a provider is a:", "Public cloud",
    [("Private cloud", "A private cloud serves one organisation only."),
     ("Community cloud", "A community cloud is shared by a specific group with common needs."),
     ("On-premises data centre", "That is owned and run by the organisation itself.")],
    ["Anyone can sign up.", "The provider owns the hardware.", "Many tenants share it."],
    "A public cloud is owned by a provider and offered to many customers, each kept separate, over the internet.",
    "Public = many customers, one provider.")
add("easy", "deployment", "A bank keeps customer records in its own private cloud but runs its marketing website on a public cloud, with the two connected. This is a:", "Hybrid cloud",
    [("Public cloud", "Part of the setup is private."),
     ("Community cloud", "A community cloud is shared by organisations with common needs."),
     ("Multi-tenant SaaS", "That describes how a SaaS product is shared, not this mix.")],
    ["Two kinds of cloud work together.", "One private, one public.", "The word means a mix."],
    "A hybrid cloud combines private and public clouds that work together, so sensitive data can stay private while other workloads use public resources.",
    "Private + public, connected = hybrid.")
add("easy", "deployment", "A government department runs a cloud used only by its own staff, in its own data centre. This is a:", "Private cloud",
    [("Public cloud", "A public cloud serves many unrelated customers."),
     ("Hybrid cloud", "Nothing here is on a public cloud."),
     ("SaaS", "SaaS is a service model, not who the cloud is for.")],
    ["It serves one organisation.", "Others cannot use it.", "Dedicated to one owner."],
    "A private cloud gives cloud features (self-service, scaling) to a single organisation, on its own hardware or dedicated hosted hardware.",
    "One organisation only = private.")
add("easy", "basics", "Which is a key benefit of cloud computing over buying your own servers?", "Pay only for what you use and scale up or down quickly",
    [("You never need an internet connection", "Most cloud services are reached over the internet."),
     ("Security becomes entirely the provider's job", "Security is shared between provider and customer."),
     ("Costs are always lower in every case", "Cloud can cost more if resources are left running or sized badly.")],
    ["Think about large upfront purchases.", "Capacity can change in minutes.", "Pay-as-you-go."],
    "The cloud turns big upfront hardware costs into pay-as-you-go spending and lets capacity grow or shrink on demand.",
    "Rent, don't buy; resize anytime.")
add("easy", "basics", "In cloud billing, buying servers upfront is CapEx. Paying monthly for cloud use is:", "OpEx (operating expense)",
    [("CapEx (capital expense)", "CapEx is the upfront purchase the cloud avoids."),
     ("Depreciation", "Depreciation spreads the cost of bought assets over years."),
     ("A one-time licence", "Cloud use is billed as you go, not once.")],
    ["Cloud spending is ongoing.", "It is like a utility bill.", "Operating expense."],
    "Cloud services are usually an operating expense paid as you use them, instead of a capital expense for owned hardware.",
    "Own = CapEx, rent = OpEx.")
add("easy", "regions", "In AWS and Azure, what is a region?", "A geographic area with one or more data centres (availability zones)",
    [("A single server rack", "A region is far bigger than a rack."),
     ("A customer's account", "Accounts are separate from regions."),
     ("A type of storage", "Regions are locations, not storage types.")],
    ["Mumbai and Hyderabad are examples.", "Each has several separate data centres.", "Choose one close to your users."],
    "A region is a geographic location (for example Mumbai) containing several isolated data centres called availability zones.",
    "Region = city-sized location.")
add("easy", "regions", "Why might an Indian company choose a cloud region in India for its customer data?", "Lower latency for Indian users and data residency rules",
    [("Regions in India have no outages", "Every region can have outages."),
     ("Data stored in India is automatically encrypted", "Encryption is a setting, not a property of the location."),
     ("It removes the need for backups", "Backups are needed anywhere.")],
    ["Distance adds delay.", "Some laws want data kept in the country.", "Closer and compliant."],
    "A nearby region reduces latency for local users, and keeping data in India can help meet data residency requirements.",
    "Near users, inside the law.")
add("easy", "scaling", "Adding more servers to share the load is called:", "Horizontal scaling (scaling out)",
    [("Vertical scaling (scaling up)", "Vertical scaling makes one server bigger."),
     ("Load testing", "Load testing measures performance; it adds no capacity."),
     ("Caching", "Caching stores results to reuse; it does not add servers.")],
    ["More machines, not a bigger machine.", "Think of a row getting longer.", "Scale out."],
    "Horizontal scaling adds more instances behind a load balancer; vertical scaling gives one instance more CPU or memory.",
    "Out = more servers, up = bigger server.")
add("easy", "scaling", "Upgrading one virtual machine from 4 GB to 16 GB of memory is:", "Vertical scaling (scaling up)",
    [("Horizontal scaling (scaling out)", "No servers are added."),
     ("Auto scaling across zones", "Nothing is spread across zones here."),
     ("Load balancing", "A load balancer spreads traffic; it does not resize a machine.")],
    ["The same machine gets bigger.", "There is a limit to how big one machine can get.", "Scale up."],
    "Making one machine bigger (more CPU, memory) is vertical scaling. It is simple but has an upper limit and may need a restart.",
    "Bigger box = up.")
add("easy", "load-balancing", "What does a load balancer do?", "Spreads incoming traffic across several servers",
    [("Stores files for users", "Storage services store files."),
     ("Encrypts the database", "Databases are encrypted by their own settings."),
     ("Makes a single server faster", "It does not change one server's speed; it shares work among many.")],
    ["Think of a traffic police officer at a junction.", "No single server gets overloaded.", "It also skips unhealthy servers."],
    "A load balancer receives requests and distributes them across healthy servers, improving capacity and availability.",
    "Many servers, one entry point.")
add("easy", "storage", "Photos uploaded to an app are stored as files with metadata in a flat, highly scalable storage service such as Amazon S3. What type of storage is this?", "Object storage",
    [("Block storage", "Block storage is a disk attached to one virtual machine."),
     ("File storage", "File storage is a shared folder system with directories mounted by servers."),
     ("RAM", "Memory is not durable storage.")],
    ["Each item has data, metadata and a unique key.", "Accessed over HTTP APIs.", "S3 and Azure Blob are examples."],
    "Object storage keeps each file as an object with metadata and a key in a flat namespace. It scales almost without limit and suits photos, backups and logs.",
    "Objects in buckets = object storage.")
add("easy", "aws-azure", "Which AWS service provides virtual servers?", "Amazon EC2",
    [("Amazon S3", "S3 is object storage."),
     ("Amazon RDS", "RDS is a managed relational database."),
     ("AWS IAM", "IAM manages users and permissions.")],
    ["Elastic Compute Cloud.", "You choose an instance type.", "Its name has a 2 in it."],
    "Amazon EC2 (Elastic Compute Cloud) offers virtual machines called instances.", "EC2 = compute.")
add("easy", "aws-azure", "Which AWS service is object storage, where files are kept in buckets?", "Amazon S3",
    [("Amazon EC2", "EC2 provides virtual machines."),
     ("Amazon EBS", "EBS is block storage attached to EC2 instances."),
     ("AWS Lambda", "Lambda runs functions without servers.")],
    ["Simple Storage Service.", "Files go in buckets.", "Three S's, written as S3."],
    "Amazon S3 (Simple Storage Service) stores objects in buckets and is used for files, backups and static websites.",
    "S3 = buckets of files.")
add("easy", "aws-azure", "In Microsoft Azure, virtual machines are provided by which service?", "Azure Virtual Machines",
    [("Azure Blob Storage", "Blob Storage is object storage."),
     ("Azure Functions", "Functions is serverless code."),
     ("Microsoft Entra ID", "Entra ID (formerly Azure Active Directory) manages identities.")],
    ["The name says what it is.", "It is Azure's version of EC2.", "Virtual ..."],
    "Azure Virtual Machines is Azure's IaaS compute service, like Amazon EC2.", "EC2 on AWS = Virtual Machines on Azure.")
add("easy", "serverless", "In serverless computing (such as AWS Lambda or Azure Functions), what does the developer NOT have to manage?", "The servers that run the code",
    [("The application code", "The developer still writes the code."),
     ("The business logic", "That is still the developer's job."),
     ("Which events trigger the function", "The developer sets the triggers.")],
    ["Servers still exist.", "Someone else runs and scales them.", "You pay per run."],
    "Serverless means the provider runs, patches and scales the servers; the developer only supplies functions and pays per execution.",
    "Serverless = no servers to look after.")
add("easy", "shared-responsibility", "Under the shared responsibility model, who is responsible for the physical security of the cloud data centres?", "The cloud provider",
    [("The customer", "Customers never get into the provider's data centres."),
     ("The customer's internet provider", "The ISP carries traffic; it does not guard data centres."),
     ("Nobody; data centres are public", "Data centres are tightly guarded.")],
    ["Who owns the buildings?", "Customers cannot even enter them.", "Security 'of' the cloud."],
    "The provider is responsible for security of the cloud: buildings, hardware, network and the virtualisation layer.",
    "Provider: of the cloud; customer: in the cloud.")
add("easy", "shared-responsibility", "Under the shared responsibility model on IaaS, who must set strong passwords and permissions for the company's own cloud users?", "The customer",
    [("The cloud provider", "The provider gives the tools; the customer decides who gets access."),
     ("The data centre guards", "Guards protect buildings, not accounts."),
     ("No one; the cloud sets them automatically", "Permissions are configured by the customer.")],
    ["It is about your own accounts.", "Security 'in' the cloud.", "Identity and access are yours."],
    "Customers are responsible for security in the cloud: their identities, access permissions, data and (on IaaS) the operating systems and apps.",
    "Your users, your job.")
add("easy", "basics", "What does 'elasticity' mean in cloud computing?", "Resources grow and shrink automatically with demand",
    [("Data can be stretched to fit any disk", "Elasticity is about capacity, not data shape."),
     ("Prices never change", "Elasticity is about resources."),
     ("Servers are made of flexible hardware", "It is a software capability.")],
    ["Think of a rubber band.", "More users, more capacity; fewer users, less.", "Automatic, both ways."],
    "Elasticity is the ability to add and remove resources automatically as demand rises and falls, paying only for what is in use.",
    "Stretch with demand.")
add("easy", "cdn", "What does a content delivery network (CDN) such as Amazon CloudFront do?", "Caches content at edge locations close to users",
    [("Runs the main database", "Databases are separate services."),
     ("Sends marketing emails", "That is an email service."),
     ("Writes application code", "A CDN delivers content; it does not write code.")],
    ["Users far away get slow pages without it.", "Copies are kept in many cities.", "Edge locations."],
    "A CDN keeps copies of static content (images, videos, scripts) at edge locations worldwide so users get it from a nearby server.",
    "CDN = copies near users.")
add("easy", "virtualisation", "What software lets one physical server run several virtual machines?", "A hypervisor",
    [("A load balancer", "A load balancer spreads traffic."),
     ("A firewall", "A firewall filters traffic."),
     ("A compiler", "A compiler turns source code into a program.")],
    ["It sits between hardware and virtual machines.", "It shares CPU and memory among them.", "Examples: KVM, Hyper-V."],
    "A hypervisor (such as KVM, Hyper-V or Xen) divides one physical machine's resources into isolated virtual machines.",
    "Hypervisor = VM manager.")
add("easy", "containers", "How is a container different from a virtual machine?", "A container shares the host's operating system kernel; a VM has its own full OS",
    [("A container includes its own full operating system", "That describes a virtual machine."),
     ("Containers need special hardware", "They run on ordinary servers."),
     ("A VM starts faster than a container", "Containers usually start in seconds, VMs take longer.")],
    ["Containers are lighter.", "They package the app and its libraries.", "They share the host kernel."],
    "Containers package an app with its libraries but share the host's kernel, so they are lighter and start faster than VMs, which each run a full guest OS.",
    "Container = app + libraries; VM = app + whole OS.")

# ============================================ MEDIUM ============================================

add("medium", "regions", "What is an availability zone?", "One or more separate data centres within a region, with their own power and networking",
    [("A country where the cloud is allowed", "That is about regions and law, not zones."),
     ("A cache location for content", "That is an edge location."),
     ("A time slot when services are available", "Zones are physical locations.")],
    ["A region contains several of them.", "They are far enough apart to fail separately.", "Close enough for fast links."],
    "Availability zones are isolated locations inside a region with independent power, cooling and networking, linked by fast connections.",
    "Region > zones > data centres.")
add("medium", "regions", "Why deploy an application's servers across two availability zones instead of one?", "So it keeps running if one zone fails",
    [("To halve the bill", "Two zones usually cost slightly more, not less."),
     ("Because one zone cannot hold two servers", "A zone can hold many servers."),
     ("To make the app use less memory", "Zones do not change memory use.")],
    ["Zones fail independently.", "A power cut may hit one zone.", "High availability."],
    "Spreading servers across zones means a failure in one zone (power, network, flood) leaves the others serving users.",
    "Two zones, no single point of failure.")
add("medium", "scaling", "An auto scaling group is set to keep CPU near 60%. Traffic doubles in the evening. What does auto scaling do?", "Launches more instances, then removes them when traffic falls",
    [("Makes each instance bigger", "Auto scaling groups add or remove instances; they do not resize them."),
     ("Blocks extra users", "Its job is to serve them."),
     ("Sends an email and waits for approval", "It acts automatically by policy.")],
    ["It follows a target metric.", "More load, more instances.", "Less load, fewer instances."],
    "Target tracking adds instances when CPU rises above the target and removes them when it falls, so capacity follows demand.",
    "Auto scaling = automatic horizontal scaling.")
add("medium", "scaling", "Each web server can handle 250 requests per second. The expected peak is 2,100 requests per second. What is the fewest servers needed?", "9",
    [("8", "8 x 250 = 2,000, which is below 2,100."), ("10", "9 servers already handle 2,250."), ("84", "Divided the wrong way or forgot to divide by 25.")],
    ["Divide the peak by one server's capacity.", "2,100 / 250 = 8.4.", "Round up: a part server is not possible."],
    "2,100 / 250 = 8.4, so 8 servers are not enough; round up to 9 (9 x 250 = 2,250).",
    "Always round capacity up.", check="math.ceil(Fraction(2100, 250))", extra_seconds=30)
add("medium", "load-balancing", "Why does a load balancer run health checks on its servers?", "To stop sending traffic to servers that are not responding",
    [("To make the servers faster", "Checks detect problems; they do not speed servers up."),
     ("To back up the servers", "Backups are separate."),
     ("To check users' passwords", "Health checks test servers, not users.")],
    ["It regularly calls each server.", "A server that fails is taken out.", "It is added back when healthy."],
    "Health checks ping each server; failed servers are removed from rotation so users only reach healthy ones.",
    "Unhealthy servers get no traffic.")
add("medium", "load-balancing", "Which kind of load balancer can route requests by URL path, such as /api to one group and /images to another?", "An application (Layer 7) load balancer",
    [("A network (Layer 4) load balancer", "Layer 4 balancers see IP addresses and ports, not URL paths."),
     ("A DNS server", "DNS answers name lookups; it does not read paths."),
     ("A hypervisor", "A hypervisor runs virtual machines.")],
    ["The URL path is part of the HTTP request.", "HTTP is at the application layer.", "Layer 7."],
    "An application load balancer reads HTTP details (path, host, headers) and routes by rules; a network load balancer routes by IP and port only.",
    "Paths and headers = Layer 7.")
add("medium", "storage", "A database on a virtual machine needs a fast disk attached to that machine. Which storage type fits?", "Block storage (such as Amazon EBS or Azure Managed Disks)",
    [("Object storage", "Object storage is reached over APIs, not as a fast attached disk."),
     ("Archive storage", "Archive storage is slow to retrieve."),
     ("A CDN", "A CDN caches content for users.")],
    ["It behaves like a hard disk.", "The OS formats it with a file system.", "Low latency for databases."],
    "Block storage gives raw volumes attached to a VM, formatted by the OS, with low latency that suits databases.",
    "Disk for one VM = block.")
add("medium", "storage", "Several Linux servers need to read and write the same folder of shared files at the same time. Which storage type fits?", "File storage (such as Amazon EFS or Azure Files)",
    [("Block storage", "A block volume is usually attached to one server at a time."),
     ("Archive storage", "Archives are for rarely read data."),
     ("Instance store", "Instance storage is temporary and local to one machine.")],
    ["It is a shared file system.", "Servers mount it like a network drive.", "NFS or SMB."],
    "File storage offers a shared file system (NFS / SMB) that many servers can mount at once.",
    "Shared folder = file storage.")
add("medium", "storage", "A company must keep old audit records for 7 years but will almost never read them. Which storage class is the cheapest suitable choice?", "Archive storage (such as S3 Glacier Deep Archive or Azure Archive)",
    [("Standard object storage", "It is designed for frequent access and costs more to keep."),
     ("Premium SSD block storage", "Fast disks cost the most."),
     ("In-memory cache", "Memory is costly and not durable.")],
    ["The data is rarely read.", "Slow retrieval is acceptable.", "Cheapest per GB."],
    "Archive tiers cost very little per GB to store; retrieval takes hours and costs extra, which suits rarely read records.",
    "Cold data, cold storage.")
add("medium", "aws-azure", "Which AWS service lets you run code in response to events, paying only for the time the code runs?", "AWS Lambda",
    [("Amazon EC2", "EC2 instances are billed while running, even when idle."),
     ("Amazon RDS", "RDS is a managed database."),
     ("Amazon Route 53", "Route 53 is DNS.")],
    ["It is serverless.", "It runs functions.", "Named after a Greek letter."],
    "AWS Lambda runs functions on events (an upload, an API call) and bills per request and duration.", "Lambda = functions.")
add("medium", "aws-azure", "Which AWS service is used to create users and control what each one is allowed to do?", "AWS IAM",
    [("Amazon CloudWatch", "CloudWatch collects metrics and logs."),
     ("Amazon VPC", "VPC is a private network."),
     ("AWS CloudTrail", "CloudTrail records API calls for auditing; it does not grant permissions.")],
    ["Identity and Access Management.", "Users, groups, roles and policies.", "Three letters."],
    "AWS IAM manages identities and permission policies for users, groups and roles.", "IAM = who can do what.")
add("medium", "aws-azure", "Match the service to its job: Amazon Route 53 is:", "A DNS service",
    [("A content delivery network", "That is CloudFront."),
     ("A relational database", "That is RDS."),
     ("A monitoring service", "That is CloudWatch.")],
    ["DNS uses port 53.", "The name hints at the port.", "Domain names."],
    "Route 53 is AWS's DNS and domain registration service; the 53 refers to the DNS port.", "53 = DNS.")
add("medium", "aws-azure", "Which Azure service is the closest match to Amazon S3?", "Azure Blob Storage",
    [("Azure Virtual Machines", "That matches EC2."),
     ("Azure Functions", "That matches Lambda."),
     ("Azure SQL Database", "That matches RDS for SQL Server.")],
    ["S3 is object storage.", "Azure calls objects blobs.", "Binary large objects."],
    "Azure Blob Storage is Azure's object storage, comparable to Amazon S3.", "S3 = Blob.")
add("medium", "aws-azure", "What is Amazon RDS?", "A managed relational database service",
    [("A NoSQL key-value database", "That is DynamoDB."),
     ("A file sharing service", "That is EFS."),
     ("A virtual server", "That is EC2.")],
    ["Relational Database Service.", "It runs MySQL, PostgreSQL and others for you.", "Backups and patching are handled."],
    "Amazon RDS runs relational databases (MySQL, PostgreSQL, SQL Server and more) with backups, patching and failover managed by AWS.",
    "RDS = managed SQL database.")
add("medium", "aws-azure", "What is an Amazon VPC?", "A logically isolated private network in AWS where you place your resources",
    [("A VPN app for phones", "A VPC is a network in the cloud, not a phone app."),
     ("A virtual payment card", "It has nothing to do with payments."),
     ("A type of storage bucket", "Buckets belong to S3.")],
    ["Virtual Private Cloud.", "It has subnets and route tables.", "Your own network inside AWS."],
    "A Virtual Private Cloud is your own isolated network in AWS, with IP ranges, subnets, route tables and gateways you control.",
    "VPC = your private network in the cloud.")
add("medium", "shared-responsibility", "On a PaaS or SaaS service, compared with IaaS, the customer's share of security responsibility generally:", "Gets smaller, but data and user access stay with the customer",
    [("Becomes zero", "Customers always own their data and who can access it."),
     ("Gets larger", "The provider manages more layers, not fewer."),
     ("Stays exactly the same", "The split shifts with the service model.")],
    ["The provider manages more layers on PaaS and SaaS.", "Some things never move to the provider.", "Data and identities."],
    "The more the provider manages (IaaS to PaaS to SaaS), the less the customer handles, but data, accounts and access settings always remain the customer's job.",
    "Data and access are always yours.")
add("medium", "shared-responsibility", "A company's files leak because a storage bucket was left publicly readable. Under the shared responsibility model, whose failure is this?", "The customer's, because access settings are the customer's job",
    [("The provider's, because it hosts the data", "The provider secures the platform; bucket permissions are set by the customer."),
     ("The internet provider's", "The ISP only carries traffic."),
     ("Nobody's; public buckets are normal", "Sensitive data should never be public.")],
    ["Who chose the bucket's permissions?", "The provider gives private by default and warnings.", "Security in the cloud."],
    "Configuring access to your data is the customer's responsibility. Many cloud leaks come from misconfigured public storage, not provider failures.",
    "Misconfiguration is the customer's.")
add("medium", "pricing", "Which EC2 pricing option gives the deepest discount but can be stopped by AWS at short notice?", "Spot Instances",
    [("On-Demand Instances", "On-Demand is the full price with no interruption."),
     ("Reserved Instances", "Reserved instances are discounted for a term commitment, not interruptible."),
     ("Dedicated Hosts", "Dedicated Hosts cost more for a physical server of your own.")],
    ["It uses spare capacity.", "AWS can take it back with a short warning.", "Good for batch jobs that can restart."],
    "Spot Instances use spare capacity at large discounts but can be reclaimed with a two-minute warning, so they suit flexible, restartable work.",
    "Cheap but can vanish = Spot.")
add("medium", "sla", "A cloud service promises 99.9% availability over a 30-day month. What is the most downtime allowed in that month?", "43.2 minutes",
    [("4.32 minutes", "That is 99.99%."), ("432 minutes", "That is 99%."), ("72 minutes", "Used the wrong total or percentage.")],
    ["Downtime allowed is 0.1%.", "30 days = 43,200 minutes.", "0.1% of 43,200."],
    "30 x 24 x 60 = 43,200 minutes; 0.1% of that is 43.2 minutes.",
    "Each extra 9 divides the downtime by 10.", check="Fraction(30 * 24 * 60) * Fraction(1, 1000)", extra_seconds=30)
add("medium", "dr", "In disaster recovery, what does RPO (recovery point objective) measure?", "The maximum amount of data, in time, that may be lost",
    [("The maximum time to restore service", "That is RTO."),
     ("The cost of the backup system", "RPO is about data loss, not cost."),
     ("The number of backup copies", "RPO is a time window.")],
    ["Point = a point in time.", "How far back is the last good copy?", "Hourly backups give an RPO of one hour."],
    "RPO is how much data (measured in time) you can afford to lose; RTO is how long you can be down.",
    "RPO = data lost, RTO = time down.")
add("medium", "monitoring", "Which AWS service collects metrics and logs and can raise alarms, for example when CPU stays above 80%?", "Amazon CloudWatch",
    [("AWS IAM", "IAM manages permissions."),
     ("Amazon S3", "S3 stores objects."),
     ("Amazon CloudFront", "CloudFront is the CDN.")],
    ["It watches your resources.", "It draws graphs and sends alarms.", "Cloud + Watch."],
    "Amazon CloudWatch gathers metrics and logs, shows dashboards and triggers alarms or auto scaling actions.", "CloudWatch watches.")
add("medium", "security", "What does encryption 'at rest' protect, compared with encryption 'in transit'?", "Stored data on disks, rather than data moving over a network",
    [("Data moving over the network", "That is in transit."),
     ("Only passwords", "It covers any stored data."),
     ("Data while it is being processed in memory", "That is a different, newer area (confidential computing).")],
    ["At rest means sitting still.", "In transit means travelling.", "Disks and backups vs network links."],
    "At rest covers stored data (disks, databases, backups); in transit covers data travelling over networks, usually with TLS.",
    "Rest = stored, transit = moving.")
add("medium", "networking", "In an AWS VPC, a security group is:", "A virtual firewall that controls traffic to and from an instance",
    [("A group of users with the same password", "Users and groups are IAM, not security groups."),
     ("A backup of an instance", "That is a snapshot."),
     ("A list of regions", "Security groups filter traffic.")],
    ["It has inbound and outbound rules.", "It is attached to instances.", "It is stateful."],
    "A security group is a stateful virtual firewall attached to instances, with rules allowing specific inbound and outbound traffic.",
    "Security group = instance firewall.")
add("medium", "multi-cloud", "A company runs some workloads on AWS and others on Azure to avoid depending on one provider. This is:", "Multi-cloud",
    [("Hybrid cloud", "Hybrid mixes private and public cloud; this is two public providers."),
     ("Private cloud", "Neither provider here is a private cloud."),
     ("Community cloud", "A community cloud is shared by a group of organisations.")],
    ["More than one public provider.", "It reduces lock-in.", "Many clouds."],
    "Multi-cloud uses services from more than one cloud provider; hybrid cloud means combining private and public clouds.",
    "Many providers = multi-cloud.")

# ============================================ HARD ============================================

add("hard", "sla", "Two services in a chain must both work for an app to work. One has 99.9% availability and the other 99.5%. What is the best possible availability of the app?", "99.4005%",
    [("99.5%", "The chain is weaker than its weakest part when both are needed."),
     ("99.7%", "Averaging availabilities is wrong; they multiply."),
     ("99.9995%", "That would be the case if either one alone were enough (in parallel).")],
    ["Both must be up at the same time.", "Multiply the availabilities.", "0.999 x 0.995."],
    "For components in series, availabilities multiply: 0.999 x 0.995 = 0.994005, or 99.4005%.",
    "Series multiplies (worse); parallel helps.", check="Fraction(999, 1000) * Fraction(995, 1000) * 100", extra_seconds=30)
add("hard", "sla", "A service promises 99.99% availability over a 365-day year. About how much downtime is allowed in a year?", "52.56 minutes",
    [("5.256 minutes", "That is 99.999%."), ("525.6 minutes", "That is 99.9%."), ("8.76 minutes", "Mixed up hours and minutes.")],
    ["The allowed downtime is 0.01%.", "A year has 525,600 minutes.", "0.01% of 525,600."],
    "365 x 24 x 60 = 525,600 minutes; 0.01% of that is 52.56 minutes.",
    "Four nines: about 52 minutes a year.", check="Fraction(365 * 24 * 60) * Fraction(1, 10000)", extra_seconds=30)
add("hard", "dr", "An app has a 4-hour RTO and a 15-minute RPO. Which backup plan meets both most simply?",
    "Continuous or 15-minute database backups with a tested restore that finishes within 4 hours",
    [("A full backup once a day", "Daily backups could lose up to 24 hours of data, far beyond 15 minutes."),
     ("Weekly backups kept for a year", "Weekly backups break the RPO badly."),
     ("No backups, because the cloud never loses data", "Cloud services can and do fail; backups are the customer's job.")],
    ["RPO limits how far back the last copy may be.", "RTO limits how long restoring may take.", "Check both numbers."],
    "To lose at most 15 minutes of data, copies must be at most 15 minutes old; to recover within 4 hours, the restore must be tested to finish in time.",
    "RPO sets backup frequency, RTO sets restore speed.")
add("hard", "architecture", "A web app keeps each user's login session in the memory of whichever server they reached. After auto scaling adds servers, users keep getting logged out. What is the best fix?",
    "Store sessions in a shared store (such as a managed cache or database) so servers stay stateless",
    [("Turn off auto scaling", "That throws away elasticity instead of fixing the design."),
     ("Use a bigger single server", "Vertical scaling hits limits and creates a single point of failure."),
     ("Ask users to log in again", "That does not fix anything.")],
    ["Requests can land on any server.", "Local memory is not shared.", "Make servers stateless."],
    "Keeping state outside the servers (a shared cache like Redis or a database) lets any server handle any request, so scaling in and out does not lose sessions. Sticky sessions are a weaker workaround.",
    "Stateless servers scale cleanly.")
add("hard", "architecture", "A database server must survive the loss of a whole availability zone with almost no data loss. Which setup fits best?",
    "A multi-AZ deployment with a synchronous standby in another zone and automatic failover",
    [("A read replica in the same zone", "Same zone means it fails with the primary."),
     ("A nightly snapshot copied to another region", "Up to a day of data could be lost."),
     ("A bigger instance type", "Size does not protect against a zone outage.")],
    ["The copy must be in a different zone.", "Synchronous means every write is copied before it is confirmed.", "Failover should be automatic."],
    "A multi-AZ setup keeps a synchronous standby in another zone; if the primary's zone fails, the standby takes over with almost no data loss.",
    "Another zone + synchronous copy + failover.")
add("hard", "service-models", "On which service model is the customer responsible for patching the guest operating system?", "IaaS",
    [("SaaS", "The SaaS provider runs everything up to the application."),
     ("PaaS", "The PaaS provider patches the OS and runtime."),
     ("All three equally", "Responsibility shifts by model.")],
    ["Who installs the OS?", "In PaaS and SaaS the provider does.", "Only one model hands you the OS."],
    "On IaaS the customer manages the guest OS, including patches; on PaaS and SaaS the provider does.",
    "You installed it, you patch it.")
add("hard", "storage", "Which property of object storage makes it a poor choice for a database's data files?", "It has no low-latency, in-place block updates; objects are written and read whole over an API",
    [("It cannot store large files", "Object storage holds very large objects."),
     ("It is never durable", "Object storage is extremely durable."),
     ("It cannot be encrypted", "Objects can be encrypted.")],
    ["Databases change small pieces of files constantly.", "Object storage replaces whole objects.", "Access is over HTTP, not like a local disk."],
    "Databases need fast random reads and writes of small blocks. Object storage is accessed through APIs and updates whole objects, so block storage suits databases better.",
    "Databases want blocks, not objects.")
add("hard", "pricing", "A team runs a steady workload 24 hours a day for the next three years. Which pricing choice usually costs the least?", "A 3-year reserved instance or savings plan",
    [("On-Demand instances", "On-Demand is the most expensive for steady use."),
     ("Spot Instances only", "Spot can be interrupted, which a steady service cannot accept."),
     ("Buying a larger instance than needed", "Oversizing wastes money.")],
    ["The usage is predictable.", "Committing for a term earns a discount.", "Longer commitment, bigger discount."],
    "For predictable, always-on usage, committing to a 1- or 3-year term (reserved instances or savings plans) gives large discounts over On-Demand.",
    "Steady and long = commit.")
add("hard", "security", "An app on an EC2 instance needs to read one S3 bucket. What is the safest way to give it access?",
    "Attach an IAM role to the instance with a policy allowing read on that bucket only",
    [("Put an access key in the application code", "Keys in code leak through repositories and logs."),
     ("Make the bucket public", "Anyone could then read the data."),
     ("Use the account's root user credentials", "The root user should never be used by applications.")],
    ["Avoid long-lived keys in code.", "Roles give temporary credentials.", "Least privilege: one bucket, read only."],
    "An IAM role attached to the instance provides temporary, rotating credentials; a narrow policy (read, that bucket only) follows least privilege.",
    "Roles, not keys; narrow, not broad.")
add("hard", "cdn", "A global news site's images load slowly for readers in Europe, though its servers are in Mumbai. What is the most direct fix?", "Serve the images through a CDN with edge locations near the readers",
    [("Upgrade the Mumbai servers to bigger instances", "Distance, not server size, causes most of the delay."),
     ("Move the database to Europe", "The images are the slow part, not the database."),
     ("Compress the HTML", "The images are the main problem.")],
    ["The delay comes from distance.", "Bring copies closer to readers.", "Edge caching."],
    "A CDN caches the images at edge locations close to European readers, cutting latency without moving the origin.",
    "Distance problem = CDN.")
add("hard", "cost", "A company's cloud bill jumped because test servers kept running all weekend. Which practice best prevents this?", "Tag resources and schedule non-production servers to stop outside working hours",
    [("Switch everything to bigger instances", "Bigger instances cost more."),
     ("Move to on-premises servers", "Hardware costs continue even when idle."),
     ("Turn off all monitoring", "Monitoring helps find waste.")],
    ["You pay while resources run.", "Test servers are not needed at night.", "Automate the stop and start."],
    "Tagging shows who owns what, and scheduled stop / start for test environments avoids paying for idle hours; budgets and alerts catch surprises.",
    "Idle resources still bill: switch them off.")
add("hard", "architecture", "What does 'cloud-native' design usually mean?", "Building apps as small, independently deployable services (often containers) that scale and recover automatically",
    [("Moving existing VMs to the cloud without changes", "That is 'lift and shift'."),
     ("Running only on one provider's hardware", "Cloud-native is about design, not one provider."),
     ("Writing apps that never use the internet", "Cloud-native apps run on networks.")],
    ["Think microservices and containers.", "Automation and resilience are built in.", "Not just moving servers."],
    "Cloud-native apps use microservices, containers, managed services and automation so they scale, deploy and recover easily; lift and shift just moves old servers.",
    "Built for the cloud, not just moved to it.")

QUESTIONS = t.done()
