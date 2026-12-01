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
    _c("amazon-in", "Amazon", "logistics", "amazon", "india"),
    _c("meesho-lv", "Meesho", "retail", "lever", "meesho"),
    _c("porter-lv", "Porter", "logistics", "lever", "porter"),
    _c("philips-wd", "Philips", "healthcare", "workday", "philips.wd3.myworkdayjobs.com/philips/jobs-and-careers"),
    _c("abbott-wd", "Abbott", "healthcare", "workday", "abbott.wd5.myworkdayjobs.com/abbott/abbottcareers"),
    _c("sanofi-wd", "Sanofi", "healthcare", "workday", "sanofi.wd3.myworkdayjobs.com/sanofi/SanofiCareers"),
    _c("novartis-wd", "Novartis", "healthcare", "workday", "novartis.wd3.myworkdayjobs.com/novartis/Novartis_Careers"),
    _c("pfizer-wd", "Pfizer", "healthcare", "workday", "pfizer.wd1.myworkdayjobs.com/pfizer/PfizerCareers"),
    _c(
        "astrazeneca-wd",
        "AstraZeneca",
        "healthcare",
        "workday",
        "astrazeneca.wd3.myworkdayjobs.com/astrazeneca/Careers",
    ),
    _c(
        "medtronic-wd",
        "Medtronic",
        "healthcare",
        "workday",
        "medtronic.wd1.myworkdayjobs.com/medtronic/MedtronicCareers",
    ),
    _c("baxter-wd", "Baxter", "healthcare", "workday", "baxter.wd1.myworkdayjobs.com/baxter/baxter"),
    _c("bdx-wd", "BD", "healthcare", "workday", "bdx.wd1.myworkdayjobs.com/bdx/EXTERNAL_CAREER_SITE_INDIA"),
    _c("coke-wd", "Coca-Cola", "manufacturing", "workday", "coke.wd1.myworkdayjobs.com/coke/coca-cola-careers"),
    _c(
        "kimberlyclark-wd",
        "Kimberly-Clark",
        "manufacturing",
        "workday",
        "kimberlyclark.wd1.myworkdayjobs.com/kimberlyclark/GLOBAL",
    ),
    _c("3m-wd", "3M", "manufacturing", "workday", "3m.wd1.myworkdayjobs.com/3m/Search"),
    _c(
        "unilever-wd",
        "Unilever",
        "manufacturing",
        "workday",
        "unilever.wd3.myworkdayjobs.com/unilever/Unilever_Experienced_Professionals",
    ),
    _c("mdlz-wd", "Mondelez", "manufacturing", "workday", "mdlz.wd3.myworkdayjobs.com/mdlz/External"),
    _c("maersk-wd", "Maersk", "logistics", "workday", "maersk.wd3.myworkdayjobs.com/maersk/Maersk_Careers"),
    _c("diageo-wd", "Diageo", "manufacturing", "workday", "diageo.wd3.myworkdayjobs.com/diageo/Diageo_Careers"),
    _c("cargill-wd", "Cargill", "manufacturing", "workday", "cargill.wd5.myworkdayjobs.com/cargill/Cargill"),
    _c("ttec-wd", "TTEC", "bpo", "workday", "ttec.wd5.myworkdayjobs.com/ttec/TTEC_Careers"),
    _c("taskus-wd", "TaskUs", "bpo", "workday", "taskus.wd1.myworkdayjobs.com/taskus/TaskUs_Careers"),
    _c("concentrix-wd", "Concentrix", "bpo", "workday", "concentrix.wd1.myworkdayjobs.com/concentrix/External"),
    _c("alorica-wd", "Alorica", "bpo", "workday", "alorica.wd1.myworkdayjobs.com/alorica/External"),
    _c("conduent-wd", "Conduent", "bpo", "workday", "conduent.wd1.myworkdayjobs.com/conduent/External"),
    _c("foundever-wd", "Foundever", "bpo", "workday", "foundever.wd3.myworkdayjobs.com/foundever/Foundever"),
    _c("wns-wd", "WNS", "bpo", "workday", "wns.wd3.myworkdayjobs.com/wns/WNS_Careers"),
    _c("ihg-wd", "IHG", "hospitality", "workday", "ihg.wd1.myworkdayjobs.com/ihg/IHG"),
    _c("hyatt-wd", "Hyatt", "hospitality", "workday", "hyatt.wd5.myworkdayjobs.com/hyatt/Hyatt"),
    _c("ups-wd", "UPS", "logistics", "workday", "ups.wd5.myworkdayjobs.com/ups/UPS"),
    _c("fedex-wd", "FedEx", "logistics", "workday", "fedex.wd1.myworkdayjobs.com/fedex/FXE-IN_External"),
    _c("dpworld-wd", "DP World", "logistics", "workday", "dpworld.wd3.myworkdayjobs.com/dpworld/DPW"),
    _c("ikea-wd", "IKEA", "retail", "workday", "ikea.wd3.myworkdayjobs.com/ikea/IKEA"),
    _c("hm-wd", "H&M", "retail", "workday", "hm.wd3.myworkdayjobs.com/hm/HM"),
    _c(
        "schaeffler-wd",
        "Schaeffler",
        "manufacturing",
        "workday",
        "schaeffler.wd3.myworkdayjobs.com/schaeffler/Schaeffler",
    ),
    _c(
        "hitachienergy-wd",
        "Hitachi Energy",
        "manufacturing",
        "workday",
        "hitachienergy.wd3.myworkdayjobs.com/hitachienergy/Hitachi_Energy",
    ),
    _c("ge-wd", "GE Aerospace", "manufacturing", "workday", "ge.wd5.myworkdayjobs.com/ge/GE_ExternalSite"),
    _c("gehc-wd", "GE HealthCare", "healthcare", "workday", "gehc.wd5.myworkdayjobs.com/gehc/GEHC_ExternalSite"),
    _c(
        "siemens-healthineers-wd",
        "Siemens Healthineers",
        "healthcare",
        "workday",
        "siemens-healthineers.wd3.myworkdayjobs.com/siemens-healthineers/Careers",
    ),
    _c("whirlpool-wd", "Whirlpool", "manufacturing", "workday", "whirlpool.wd1.myworkdayjobs.com/whirlpool/Whirlpool"),
    _c("carrier-wd", "Carrier", "manufacturing", "workday", "carrier.wd5.myworkdayjobs.com/carrier/jobs"),
    _c("otis-wd", "Otis", "manufacturing", "workday", "otis.wd5.myworkdayjobs.com/otis/REC_Ext_Gateway"),
    _c("jci-wd", "Johnson Controls", "manufacturing", "workday", "jci.wd5.myworkdayjobs.com/jci/JCI"),
    _c("eaton-wd", "Eaton", "manufacturing", "workday", "eaton.wd1.myworkdayjobs.com/eaton/Eaton"),
    _c("emerson-wd", "Emerson", "manufacturing", "workday", "emerson.wd5.myworkdayjobs.com/emerson/Emerson"),
    _c("alcon-wd", "Alcon", "healthcare", "workday", "alcon.wd5.myworkdayjobs.com/alcon/careers_alcon"),
    _c("bayer-wd", "Bayer", "healthcare", "workday", "bayer.wd3.myworkdayjobs.com/bayer/Bayer_Careers"),
    _c("gsk-wd", "GSK", "healthcare", "workday", "gsk.wd5.myworkdayjobs.com/gsk/GSKCareers"),
    _c("dhl-wd", "DHL", "logistics", "workday", "dhl.wd3.myworkdayjobs.com/dhl/DHL"),
    _c("shiprocket-lv", "Shiprocket", "logistics", "lever", "shiprocket"),
    _c("loadshare-lv", "LoadShare", "logistics", "lever", "loadshare"),
    _c("elasticrun-lv", "ElasticRun", "logistics", "lever", "elasticrun"),
    _c("jumbotail-lv", "Jumbotail", "retail", "lever", "jumbotail"),
    _c("ninjacart-lv", "Ninjacart", "logistics", "lever", "ninjacart"),
    _c("dealshare-lv", "DealShare", "retail", "lever", "dealshare"),
    _c("magicpin-lv", "magicpin", "retail", "lever", "magicpin"),
    _c("snabbit-lv", "Snabbit", "retail", "lever", "snabbit"),
    _c("upgrad-lv", "upGrad", "bpo", "lever", "upgrad"),
    _c("vahan-lv", "Vahan", "bpo", "lever", "vahan"),
    _c("zomato-lv", "Zomato", "logistics", "lever", "zomato"),
    _c("dunzo-lv", "Dunzo", "logistics", "lever", "dunzo"),
    _c("pronto-lv", "Pronto", "retail", "lever", "pronto"),
    _c("firstcry-lv", "FirstCry", "retail", "lever", "firstcry"),
    _c("nykaa-lv", "Nykaa", "retail", "lever", "nykaa"),
    _c("bluestone-lv", "BlueStone", "retail", "lever", "bluestone"),
    _c("tata-cliq-lv", "Tata CLiQ", "retail", "lever", "tata-cliq"),
    _c("myntra-lv", "Myntra", "retail", "lever", "myntra"),
    _c("apollo247-lv", "Apollo 24|7", "healthcare", "lever", "apollo247"),
    _c("healthifyme-lv", "HealthifyMe", "healthcare", "lever", "healthifyme"),
    _c("portea-lv", "Portea", "healthcare", "lever", "portea"),
    _c("ekincare-lv", "ekincare", "healthcare", "lever", "ekincare"),
    _c("onsurity-lv", "Onsurity", "healthcare", "lever", "onsurity"),
    _c("innovaccer-lv", "Innovaccer", "healthcare", "lever", "innovaccer"),
)
