"""Ready resumes: searches with no result are counted per word for Admin, with nothing personal kept."""

from app.core.db import READY_SEARCHES
from app.ready_searches import clean_word


def test_clean_word_drops_anything_personal():
    assert clean_word("  B.Sc   Agriculture ") == "b.sc agriculture"
    assert clean_word("a") is None
    assert clean_word("asha@example.com") is None
    assert clean_word("9876543210") is None


async def test_missed_searches_are_counted_for_admin(client, db, make_client, admin_client):
    for q in ("BSc Agriculture", "bsc agriculture", "Fashion design", "9876543210"):
        assert (await client.post("/api/public/ready-resumes/missed", json={"q": q})).status_code == 204
    rows = await db[READY_SEARCHES].find().to_list(None)
    assert sorted((r["q"], r["n"]) for r in rows) == [("bsc agriculture", 2), ("fashion design", 1)]
    assert all(set(r) == {"_id", "day", "q", "n"} for r in rows)  # no user, no address
    adm = await admin_client()
    words = (await adm.get("/api/admin/ready-resume-searches")).json()["words"]
    assert [(w["q"], w["n"]) for w in words] == [("bsc agriculture", 2), ("fashion design", 1)]
    assert (await make_client().get("/api/admin/ready-resume-searches")).status_code in (401, 403)
