"""Counting a source's India jobs by role family and city, with the same words nm7.si's /jobs search uses
(search_terms.json), so "jobs found today" means the family a job will be found under on the site."""

import re
from collections import Counter
from typing import Any

from app.jobs import searchtext as T
from app.jobs.collector import cities_of

IT = frozenset(
    {
        "data_analyst",
        "data_scientist",
        "data_engineer",
        "software_developer",
        "java_developer",
        "frontend_developer",
        "mobile_developer",
        "tester",
        "devops",
        "system_admin",
        "product_manager",
    }  # fmt: skip
)


# IT words in titles the role families don't name ("Applied Science Manager", "Solutions Architect, AWS")
IT_WORDS = re.compile(
    r"\b(software|sde|developer|programmer|data (scien|engineer|platform)|machine learning|ml|ai|genai|llm|"
    r"applied scien\w*|research scien\w*|cloud|aws|azure|devops|sre|cyber|security engineer|solutions? architect|"
    r"architect|full stack|front ?end|back ?end|firmware|embedded|sap|salesforce|servicenow|workday config\w*|"
    r"it (lead|analyst|intern|manager|support)|qa|sdet|automation test\w*|test engineer\w*|network engineer|"
    r"system(s)? engineer|database|bie|business intelligence)\b",
    re.I,
)


def is_it(title: str) -> bool:
    """An IT job: its role family is an IT one, or its title has an IT word."""
    return family_of(title) in IT or bool(IT_WORDS.search(title or ""))


def family_of(title: str) -> str:
    """The first role family named in the title, reading left to right and preferring the longest term ("Customer
    Service Associate" -> customer_support, "Staff Nurse" -> nurse); "other" when none is."""
    toks = T.tokens(title)
    idx = T.term_index()
    n = T.max_term_len()
    for i in range(len(toks)):
        for k in range(min(n, len(toks) - i), 0, -1):
            fams = idx.get(tuple(toks[i : i + k]))
            if fams:
                return fams[0]
    return "other"


def city_of(location: str) -> str:
    found, work = cities_of(location)
    return found[0] if found else ("Remote" if work == "remote" else "not stated")


def summarise(rows: list[dict]) -> dict[str, Any]:
    it_rows = [r for r in rows if is_it(r["title"])]
    fams = Counter(family_of(r["title"]) for r in rows if not is_it(r["title"]))
    cities = Counter(city_of(r["location"]) for r in rows if not is_it(r["title"]))
    it = len(it_rows)
    other = fams.get("other", 0)
    return {
        "india": len(rows),
        "nonIt": len(rows) - it - other,  # a named non-IT family (warehouse, nurse, delivery, BPO ...)
        "it": it,
        "other": other,  # no family in the title
        "families": dict(fams.most_common()),  # the non-IT ones the pack takes
        "cities": dict(cities.most_common(12)),
        "withPageText": sum(1 for r in rows if len(r.get("page_text") or "") >= 300),
    }
