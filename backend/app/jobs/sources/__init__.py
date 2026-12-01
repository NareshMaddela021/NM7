# ruff: noqa: E501  (one source a line)
"""The non-IT source pack: public job lists of big employers in India in logistics and delivery, retail,
hospitals, BPO / customer support, manufacturing and hotels, read from their official hiring systems.

Rules every source here follows:
- a public list only (no sign-in, no CAPTCHA), served by the employer's own hiring system for its careers page;
  never a job board (Naukri, Indeed, LinkedIn and the like are refused by polite.NEVER and by nm7.si itself);
- robots.txt is read before the list, every run (polite.Polite.robots_check), and `robots` below records what it
  said when the source was added;
- 3 s between two requests to one host, 403 / 429 leaves the host alone for the day (as the existing collector);
- each source has a key; Admin -> Settings -> Job collector can switch any of them off (site setting
  seek.collector_sources_off). A switched-off source is skipped by the collector and its jobs are refused by nm7.si.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    key: str  # stable id, used by the on/off switch and sent with each job as source_key
    employer: str
    sector: str  # logistics · retail · healthcare · bpo · manufacturing · hospitality
    kind: str  # smartrecruiters · greenhouse · lever · workday · amazon
    board: str  # the employer's id in that system (workday: host/tenant/site)
    robots: str = ""  # what robots.txt said when it was added, and the date

    @property
    def list_url(self) -> str:
        if self.kind == "smartrecruiters":
            return f"https://api.smartrecruiters.com/v1/companies/{self.board}/postings?country=in&limit=100&offset=0"
        if self.kind == "greenhouse":
            return f"https://boards-api.greenhouse.io/v1/boards/{self.board}/jobs?content=true"
        if self.kind == "lever":
            return f"https://api.lever.co/v0/postings/{self.board}?mode=json"
        if self.kind == "workday":
            host, tenant, site = self.board.split("/")[:3]
            return f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
        if self.kind == "amazon":
            return "https://www.amazon.jobs/en/search.json?country=IND&result_limit=100&offset=0&sort=recent"
        raise ValueError(self.kind)


SECTORS = ("logistics", "retail", "healthcare", "bpo", "manufacturing", "hospitality")

# Checked live (public list fetched, robots.txt read, parsed by adapters.py) before being added.
SOURCES: tuple[Source, ...] = ()


def _c(key: str, employer: str, sector: str, kind: str, board: str) -> Source:
    return Source(key, employer, sector, kind, board)


# Tried for the probe (report --candidates); not used by collect.
CANDIDATES: tuple[Source, ...] = (
    _c("bosch-in", "Bosch", "manufacturing", "smartrecruiters", "BoschGroup"),
    _c("teleperformance-in", "Teleperformance", "bpo", "smartrecruiters", "Teleperformance"),
    _c("foundever-in", "Foundever", "bpo", "smartrecruiters", "Foundever"),
    _c("startek-in", "Startek", "bpo", "smartrecruiters", "Startek"),
    _c("concentrix-sr", "Concentrix", "bpo", "smartrecruiters", "Concentrix"),
    _c("accor-in", "Accor", "hospitality", "smartrecruiters", "AccorHotel"),
    _c("ikea-in", "IKEA", "retail", "smartrecruiters", "IKEA"),
    _c("decathlon-in", "Decathlon", "retail", "smartrecruiters", "Decathlon"),
    _c("hm-in", "H&M", "retail", "smartrecruiters", "HMGroup"),
    _c("sgs-in", "SGS", "manufacturing", "smartrecruiters", "SGS"),
    _c("eurofins-in", "Eurofins", "healthcare", "smartrecruiters", "Eurofins"),
    _c("securitas-in", "Securitas", "manufacturing", "smartrecruiters", "Securitas"),
    _c("continental-in", "Continental", "manufacturing", "smartrecruiters", "Continental"),
    _c("sodexo-in", "Sodexo", "hospitality", "smartrecruiters", "Sodexo"),
    _c("wurth-in", "Wurth", "retail", "smartrecruiters", "Wurth"),
    _c("delhivery-lv", "Delhivery", "logistics", "lever", "delhivery"),
    _c("shadowfax-lv", "Shadowfax", "logistics", "lever", "shadowfax"),
    _c("zepto-lv", "Zepto", "logistics", "lever", "zeptonow"),
    _c("porter-lv", "Porter", "logistics", "lever", "porter"),
    _c("rapido-lv", "Rapido", "logistics", "lever", "rapido"),
    _c("meesho-lv", "Meesho", "retail", "lever", "meesho"),
    _c("lenskart-lv", "Lenskart", "retail", "lever", "lenskart"),
    _c("licious-lv", "Licious", "retail", "lever", "licious"),
    _c("cars24-lv", "Cars24", "retail", "lever", "cars24"),
    _c("spinny-lv", "Spinny", "retail", "lever", "spinny"),
    _c("urbancompany-lv", "Urban Company", "retail", "lever", "urbancompany"),
    _c("pristyn-lv", "Pristyn Care", "healthcare", "lever", "pristyncare"),
    _c("practo-lv", "Practo", "healthcare", "lever", "practo"),
    _c("cultfit-lv", "Cult.fit", "healthcare", "lever", "cultfit"),
    _c("udaan-lv", "Udaan", "logistics", "lever", "udaan"),
    _c("blackbuck-lv", "BlackBuck", "logistics", "lever", "blackbuck"),
    _c("xpressbees-lv", "Xpressbees", "logistics", "lever", "xpressbees"),
    _c("ecomexpress-lv", "Ecom Express", "logistics", "lever", "ecomexpress"),
    _c("bigbasket-lv", "BigBasket", "retail", "lever", "bigbasket"),
    _c("rebelfoods-lv", "Rebel Foods", "hospitality", "lever", "rebelfoods"),
    _c("countrydelight-lv", "Country Delight", "logistics", "lever", "countrydelight"),
    _c("swiggy-lv", "Swiggy", "logistics", "lever", "swiggy"),
    _c("ather-lv", "Ather Energy", "manufacturing", "lever", "atherenergy"),
    _c("medplus-lv", "MedPlus", "healthcare", "lever", "medplus"),
    _c("tata1mg-lv", "Tata 1mg", "healthcare", "lever", "1mg"),
    _c("rapido-gh", "Rapido", "logistics", "greenhouse", "rapido"),
    _c("zepto-gh", "Zepto", "logistics", "greenhouse", "zepto"),
    _c("porter-gh", "Porter", "logistics", "greenhouse", "porter"),
    _c("urbancompany-gh", "Urban Company", "retail", "greenhouse", "urbancompany"),
    _c("meesho-gh", "Meesho", "retail", "greenhouse", "meesho"),
    _c("swiggy-gh", "Swiggy", "logistics", "greenhouse", "swiggy"),
    _c("licious-gh", "Licious", "retail", "greenhouse", "licious"),
    _c("boat-gh", "boAt", "retail", "greenhouse", "boat"),
    _c("cultfit-gh", "Cult.fit", "healthcare", "greenhouse", "cultfit"),
    _c("pristyn-gh", "Pristyn Care", "healthcare", "greenhouse", "pristyncare"),
    _c("ola-gh", "Ola Electric", "manufacturing", "greenhouse", "olaelectric"),
    _c("blinkit-gh", "Blinkit", "logistics", "greenhouse", "blinkit"),
    _c("amazon-in", "Amazon", "logistics", "amazon", "india"),
    _c("dhl-wd", "DHL", "logistics", "workday", "dhl.wd1.myworkdayjobs.com/dhl/DHL_Careers"),
    _c("philips-wd", "Philips", "healthcare", "workday", "philips.wd3.myworkdayjobs.com/philips/jobs-and-careers"),
    _c("concentrix-wd", "Concentrix", "bpo", "workday", "concentrix.wd3.myworkdayjobs.com/concentrix/External"),
    _c(
        "schneider-wd",
        "Schneider Electric",
        "manufacturing",
        "workday",
        "schneiderelectric.wd3.myworkdayjobs.com/schneiderelectric/External",
    ),
    _c("abb-wd", "ABB", "manufacturing", "workday", "abb.wd3.myworkdayjobs.com/abb/External"),
    _c(
        "sutherland-wd",
        "Sutherland",
        "bpo",
        "workday",
        "sutherland.wd1.myworkdayjobs.com/sutherland/Sutherland_Careers",
    ),
    _c("genpact-wd", "Genpact", "bpo", "workday", "genpact.wd5.myworkdayjobs.com/genpact/Genpact_Careers"),
    _c("marriott-wd", "Marriott", "hospitality", "workday", "marriott.wd5.myworkdayjobs.com/marriott/MarriottCareers"),
)
