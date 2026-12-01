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
    _c("maersk-wd", "Maersk", "logistics", "workday", "maersk.wd3.myworkdayjobs.com/maersk/Maersk_Careers"),
    _c("jci-wd", "Johnson Controls", "manufacturing", "workday", "jci.wd5.myworkdayjobs.com/jci/JCI"),
    _c("carrier-wd", "Carrier", "manufacturing", "workday", "carrier.wd5.myworkdayjobs.com/carrier/jobs"),
    _c("3m-wd", "3M", "manufacturing", "workday", "3m.wd1.myworkdayjobs.com/3m/Search"),
    _c("abbott-wd", "Abbott", "healthcare", "workday", "abbott.wd5.myworkdayjobs.com/abbott/abbottcareers"),
    _c(
        "medtronic-wd",
        "Medtronic",
        "healthcare",
        "workday",
        "medtronic.wd1.myworkdayjobs.com/medtronic/MedtronicCareers",
    ),
    _c("bdx-wd", "BD", "healthcare", "workday", "bdx.wd1.myworkdayjobs.com/bdx/EXTERNAL_CAREER_SITE_INDIA"),
    _c("novartis-wd", "Novartis", "healthcare", "workday", "novartis.wd3.myworkdayjobs.com/novartis/Novartis_Careers"),
    _c("philips-wd", "Philips", "healthcare", "workday", "philips.wd3.myworkdayjobs.com/philips/jobs-and-careers"),
    _c("mdlz-wd", "Mondelez", "manufacturing", "workday", "mdlz.wd3.myworkdayjobs.com/mdlz/External"),
    _c(
        "unilever-wd",
        "Unilever",
        "manufacturing",
        "workday",
        "unilever.wd3.myworkdayjobs.com/unilever/Unilever_Experienced_Professionals",
    ),
    _c("pfizer-wd", "Pfizer", "healthcare", "workday", "pfizer.wd1.myworkdayjobs.com/pfizer/PfizerCareers"),
    _c("flextronics-wd", "Flex", "manufacturing", "workday", "flextronics.wd1.myworkdayjobs.com/flextronics/Careers"),
    _c("jabil-wd", "Jabil", "manufacturing", "workday", "jabil.wd5.myworkdayjobs.com/jabil/Jabil_Careers"),
    _c("aptiv-wd", "Aptiv", "manufacturing", "workday", "aptiv.wd5.myworkdayjobs.com/aptiv/APTIV_CAREERS"),
    _c("cat-wd", "Caterpillar", "manufacturing", "workday", "cat.wd5.myworkdayjobs.com/cat/CaterpillarCareers"),
    _c(
        "volvogroup-wd",
        "Volvo Group",
        "manufacturing",
        "workday",
        "volvogroup.wd3.myworkdayjobs.com/volvogroup/volvogroup",
    ),
    _c("deere-wd", "John Deere", "manufacturing", "workday", "deere.wd5.myworkdayjobs.com/deere/External"),
    _c("johndeere-wd", "John Deere", "manufacturing", "workday", "johndeere.wd5.myworkdayjobs.com/johndeere/External"),
    _c("agco-wd", "AGCO", "manufacturing", "workday", "agco.wd3.myworkdayjobs.com/agco/AGCO"),
    _c("cnhind-wd", "CNH", "manufacturing", "workday", "cnhind.wd5.myworkdayjobs.com/cnhind/CNH_Careers"),
    _c("timken-wd", "Timken", "manufacturing", "workday", "timken.wd5.myworkdayjobs.com/timken/Timken"),
    _c(
        "kennametal-wd",
        "Kennametal",
        "manufacturing",
        "workday",
        "kennametal.wd1.myworkdayjobs.com/kennametal/Kennametal",
    ),
    _c("wabtec-wd", "Wabtec", "manufacturing", "workday", "wabtec.wd1.myworkdayjobs.com/wabtec/wabtec_careers"),
    _c("parker-wd", "Parker Hannifin", "manufacturing", "workday", "parker.wd5.myworkdayjobs.com/parker/Parker"),
    _c("sanmina-wd", "Sanmina", "manufacturing", "workday", "sanmina.wd1.myworkdayjobs.com/sanmina/Sanmina"),
    _c(
        "celestica-wd",
        "Celestica",
        "manufacturing",
        "workday",
        "celestica.wd3.myworkdayjobs.com/celestica/Celestica_Careers",
    ),
    _c("lear-wd", "Lear", "manufacturing", "workday", "lear.wd1.myworkdayjobs.com/lear/Lear"),
    _c("expeditors-wd", "Expeditors", "logistics", "workday", "expeditors.wd5.myworkdayjobs.com/expeditors/Expeditors"),
    _c("dsv-wd", "DSV", "logistics", "workday", "dsv.wd3.myworkdayjobs.com/dsv/DSV"),
    _c("taskus-external-wd", "TaskUs", "bpo", "workday", "taskus.wd1.myworkdayjobs.com/taskus/External"),
    _c("taskus-taskuscareer-wd", "TaskUs", "bpo", "workday", "taskus.wd1.myworkdayjobs.com/taskus/TaskUsCareers"),
    _c("fedex-fxe-amea_ext-wd", "FedEx", "logistics", "workday", "fedex.wd1.myworkdayjobs.com/fedex/FXE-AMEA_External"),
    _c("fedex-fedex_career-wd", "FedEx", "logistics", "workday", "fedex.wd1.myworkdayjobs.com/fedex/FedEx_Careers"),
    _c("exlservice-wd", "EXL", "bpo", "workday", "exlservice.wd1.myworkdayjobs.com/exlservice/EXL"),
    _c("kone-wd", "KONE", "manufacturing", "workday", "kone.wd3.myworkdayjobs.com/kone/Careers"),
    _c("honeywell-wd", "Honeywell", "manufacturing", "workday", "honeywell.wd5.myworkdayjobs.com/honeywell/Honeywell"),
    _c("hilti-wd", "Hilti", "manufacturing", "workday", "hilti.wd3.myworkdayjobs.com/hilti/Hilti_Careers"),
    _c("danaher-wd", "Danaher", "healthcare", "workday", "danaher.wd1.myworkdayjobs.com/danaher/DanaherJobs"),
    _c(
        "thermofisher-wd",
        "Thermo Fisher",
        "healthcare",
        "workday",
        "thermofisher.wd5.myworkdayjobs.com/thermofisher/ThermoFisherCareers",
    ),
    _c("stryker-wd", "Stryker", "healthcare", "workday", "stryker.wd1.myworkdayjobs.com/stryker/StrykerCareers"),
    _c(
        "bostonscientific-wd",
        "Boston Scientific",
        "healthcare",
        "workday",
        "bostonscientific.wd1.myworkdayjobs.com/bostonscientific/BSCI",
    ),
    _c(
        "zimmerbiomet-wd",
        "Zimmer Biomet",
        "healthcare",
        "workday",
        "zimmerbiomet.wd5.myworkdayjobs.com/zimmerbiomet/External",
    ),
    _c(
        "cardinalhealth-wd",
        "Cardinal Health",
        "healthcare",
        "workday",
        "cardinalhealth.wd1.myworkdayjobs.com/cardinalhealth/EXT",
    ),
)
