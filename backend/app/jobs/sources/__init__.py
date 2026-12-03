# ruff: noqa: E501  (one source a line)
"""The non-IT source pack: public job lists of big employers in India in logistics and delivery, retail,
hospitals, BPO / customer support, manufacturing and hotels, read from their official hiring systems.

Rules every source here follows:
- a public list only (no sign-in, no CAPTCHA): the JSON the employer's own careers page loads;
  never a job board (Naukri, Indeed, LinkedIn and the like are refused by polite.NEVER and by nm7.si itself);
- robots.txt is read before the list, every run (polite.Polite.robots_check), and `robots` below records what it
  said when the source was added;
- 3 s between two requests to one host, 403 / 429 leaves the host alone for the day (as the existing collector);
- only non-IT jobs are taken from these lists (an IT role family or an IT word in the title is left out: report.is_it);
- each source has a key; Admin -> Settings -> Job collector can switch any of them off (site setting
  seek.collector_sources_off). A switched-off source is skipped by the collector and its jobs are refused by nm7.si.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    key: str  # stable id, used by the on/off switch and sent with each job as source_key
    employer: str
    sector: str  # logistics · manufacturing · healthcare (SECTORS)
    kind: str  # workday · amazon (adapters.py)
    board: str  # workday: host/tenant/site
    robots: str = ""  # what robots.txt said when it was added

    @property
    def list_url(self) -> str:
        if self.kind == "workday":
            host, tenant, site = self.board.split("/")[:3]
            return f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
        if self.kind == "amazon":
            return "https://www.amazon.jobs/en/search.json?country=IND&result_limit=100&offset=0&sort=recent"
        raise ValueError(self.kind)


SECTORS = ("logistics", "retail", "healthcare", "bpo", "manufacturing", "hospitality")

WD_ROBOTS = "1 Dec 2026: robots.txt 200, no rule for /wday/cxs/ (allowed)"
# Each one checked live on 1 Dec 2026 (GitHub Actions, job-sources workflow): robots.txt read and allowing the list,
# the public list fetched and read by adapters.py, India jobs counted by role family.
SOURCES: tuple[Source, ...] = (
    Source("amazon-in", "Amazon", "logistics", "amazon", "india",
           "1 Dec 2026: robots.txt 200, disallows only /internal pages and AhrefsBot; /en/search.json allowed"),
    Source("maersk-in", "Maersk", "logistics", "workday", "maersk.wd3.myworkdayjobs.com/maersk/Maersk_Careers", WD_ROBOTS),
    Source("jabil-in", "Jabil", "manufacturing", "workday", "jabil.wd5.myworkdayjobs.com/jabil/Jabil_Careers", WD_ROBOTS),
    Source("jci-in", "Johnson Controls", "manufacturing", "workday", "jci.wd5.myworkdayjobs.com/jci/JCI", WD_ROBOTS),
    Source("kone-in", "KONE", "manufacturing", "workday", "kone.wd3.myworkdayjobs.com/kone/Careers", WD_ROBOTS),
    Source("caterpillar-in", "Caterpillar", "manufacturing", "workday", "cat.wd5.myworkdayjobs.com/cat/CaterpillarCareers", WD_ROBOTS),
    Source("flex-in", "Flex", "manufacturing", "workday", "flextronics.wd1.myworkdayjobs.com/flextronics/Careers", WD_ROBOTS),
    Source("abbott-in", "Abbott", "healthcare", "workday", "abbott.wd5.myworkdayjobs.com/abbott/abbottcareers", WD_ROBOTS),
)  # fmt: skip

# Tried on 1 Dec 2026 and not added, with the reason (kept so nobody tries them again blindly).
REJECTED: tuple[tuple[str, str], ...] = (
    ("SmartRecruiters (Bosch, Teleperformance, Foundever, Startek, Accor, IKEA, Decathlon, H&M, SGS, Securitas, Sodexo ...)",
     "api.smartrecruiters.com robots.txt: only LinkedInBot may read /v1/companies/, everyone else Disallow: /"),
    ("Lever / Greenhouse boards of Indian employers (Delhivery, Shadowfax, Zepto, Rapido, Swiggy, Zomato, Licious, "
     "Lenskart, Urban Company, Pristyn Care, Practo, Xpressbees, Ecom Express, BigBasket, Nykaa, Myntra ...)",
     "no public board under those names (404); Meesho's Lever board is real but mostly tech and head-office roles"),
    ("Darwinbox careers (Apollo, Manipal, Firstsource and other hospitals / BPOs)",
     "Darwinbox has no public job-list API; its API needs a per-company key"),
    ("Workday: DHL, Concentrix, Sutherland, Genpact, Marriott, IHG, Hyatt, UPS, IKEA, H&M, Volvo, Deere, Eaton, Otis, "
     "Honeywell, Boston Scientific and others", "no Workday site at the address tried (robots.txt 422)"),
    ("Workday: Hilti", "robots.txt 401: site off limits"),
    ("Workday: TaskUs, FedEx, Emerson, Wabtec, ABB", "the company is on Workday but the public site name is unknown"),
    ("Workday: Philips, Medtronic, Novartis, GSK, Thermo Fisher, Stryker, Danaher, Sanofi, AstraZeneca, 3M, Aptiv, "
     "Carrier, Mondelez, Unilever, Pfizer, BD, Baxter, Alcon, GE HealthCare",
     "readable, but India lists are mostly IT, head-office or senior roles: few warehouse, technician or support jobs"),
)  # fmt: skip
