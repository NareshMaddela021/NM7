"""Auto Apply Replies inbox: each email reply labelled conversation / task / interview / offer / rejected. The rules
first (English and the common romanised Hindi and Telugu phrases), the AI only when the rules are unsure (mocked here;
counted in the AI allowance and skipped when it is used up), the candidate's correction kept as final, a "rejected"
label never touching the application, the response rate (inbox and admin) and the latest interview reply per item."""

from datetime import timedelta

import pytest

from app.autoapply import replies, stats
from app.core import ai_quota
from app.core.config import get_settings
from app.core.db import AI_USAGE, APPLICATIONS, AUTO_REPLIES
from app.core.time import now
from tests.test_auto_apply_a6 import ok
from tests.test_auto_apply_a7 import application, item, notice
from tests.test_auto_apply_v2 import V2, tester

RULES = [
    # (subject, text, label) — None: the rules are unsure
    ("Interview invitation", "We'd like to invite you to an interview on Friday.", "interview"),
    ("Re: Application", "Are you free for a quick call? calendly.com/orbit/30", "interview"),
    ("Re", "Your call is scheduled for Monday 10 AM.", "interview"),
    ("Re", "Please pick a slot that works for you.", "interview"),
    ("Re", "Kal aapka interview hoga, 11 baje.", "interview"),
    ("Re", "Repu interview untundi, 10 gantalaku.", "interview"),
    ("Re", "Please complete the coding test at hackerrank.com/test/abc", "task"),
    ("Re", "Kindly fill the attached form: forms.gle/abc", "task"),
    ("Re", "Here is a take-home assignment, due in 3 days.", "task"),
    ("Re", "Kripya yeh form bhar dijiye.", "task"),
    ("Re", "Ee form fill cheyyandi.", "task"),
    ("Offer", "We are pleased to offer you the role. The offer letter is attached.", "offer"),
    ("Re", "Badhai ho, aapka selection ho gaya hai!", "offer"),
    ("Re", "Abhinandanalu, meeru select ayyaru.", "offer"),
    ("Re", "Unfortunately we are moving forward with other candidates.", "rejected"),
    ("Re", "After the interview, we regret to inform you…", "rejected"),  # the rejection wins
    ("Re", "Afsos, is baar aapka selection nahi hua.", "rejected"),
    ("Re", "Kshaminchandi, meeru select avvaledu.", "rejected"),
    ("Re", "Could you please share your notice period?", "conversation"),
    ("Thanks", "Thank you for applying. We will contact you for an interview if you are shortlisted.", "conversation"),
    ("Re", "Dhanyavaad, apni expected salary batayein.", "conversation"),
    ("Re", "Mee current CTC cheppandi.", "conversation"),
    ("Re", "Aalasyaniki kshaminchandi, mee notice period cheppandi.", "conversation"),  # "sorry" is no rejection
    ("Re", "Finish the online test, then we will schedule an interview.", None),  # task and interview: unsure
    ("Re", "Noted.", None),
]


@pytest.mark.parametrize(("subject", "text", "label"), RULES)
def test_rules_table(subject, text, label):
    assert replies.rules_label(subject, text) == label


def test_kind_follows_the_label():
    assert replies.kind_of("interview") == "interview"
    assert replies.kind_of("rejected") == "rejection"
    assert replies.kind_of("offer") == "offer"
    assert replies.kind_of("conversation", "Re", "Could you please share your CV?") == "question"
    assert replies.kind_of("conversation", "Re", "Noted.") == "other"
    assert replies.label_of({"kind": "rejection", "text": "x"}) == "rejected"  # an older reply without a label
    assert replies.label_of({"label": "task", "text": "Unfortunately"}) == "task"


async def test_ai_fallback_only_when_unsure_and_quota(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    calls = []

    async def fake(subject, text):
        calls.append(text)
        return "task"

    monkeypatch.setattr(replies, "call_model", fake)
    assert await replies.classify(db, "lu1", "Re", "Kal aapka interview hoga.") == ("interview", "rules")
    assert calls == []
    txt = "Finish the online test, then we will schedule an interview."
    assert await replies.classify(db, "lu1", "Re", txt) == ("task", "ai")
    assert calls == [txt]
    assert len(replies.prompt("s", "x" * 9000)) < 2000  # a small prompt
    day = ai_quota.today()
    assert (await db[AI_USAGE].find_one({"_id": f"{day}|person|autoapply_reply|lu1"}))["n"] == 1
    # the allowance used up: no call, nothing guessed
    monkeypatch.setitem(ai_quota.PER_PERSON, "autoapply_reply", 0)
    assert await replies.classify(db, "lu2", "Re", txt) == ("conversation", "rules")
    assert len(calls) == 1


async def test_correction_is_final_and_rejected_changes_nothing(client, outbox, db):
    uid = await tester(client, outbox, db)
    it = await item(db, uid, channel_v2="email", company="Kappa")
    app = await application(db, uid, it)
    t = now()
    await db[AUTO_REPLIES].insert_one({"_id": "lr1", "user_id": uid, "item_id": it["_id"], "company": "Kappa",
                                       "subject": "Re", "text": "Unfortunately the role is on hold.",
                                       "received_at": t})  # fmt: skip
    assert await replies.store_label(db, "lr1", "rejected", "rules", "Re", "Unfortunately")
    d = ok(await client.get(f"{V2}/inbox"))
    row = d["items"][0]
    assert row["replyLabel"] == "rejected" and row["replyLabelBy"] == "rules" and d["labels"]["rejected"] == 1
    # a "rejected" label never marks the application
    assert (await db[APPLICATIONS].find_one({"_id": app["_id"]}))["status"] == "applied"
    # the candidate corrects it: kept, and the rules / AI never overwrite it
    d = ok(await client.post(f"{V2}/inbox/label", json={"id": row["id"], "label": "conversation"}))
    assert d["items"][0]["replyLabel"] == "conversation" and d["items"][0]["replyLabelBy"] == "user"
    assert not await replies.store_label(db, "lr1", "interview", "ai")
    r = await db[AUTO_REPLIES].find_one({"_id": "lr1"})
    assert (r["label"], r["label_by"]) == ("conversation", "user")
    assert (await db[APPLICATIONS].find_one({"_id": app["_id"]}))["status"] == "applied"
    # someone else's reply, or a bad label
    await db[AUTO_REPLIES].insert_one({"_id": "lr2", "user_id": "other", "subject": "", "text": "", "received_at": t})
    assert (await client.post(f"{V2}/inbox/label", json={"id": "r:lr2", "label": "task"})).status_code == 404
    assert (await client.post(f"{V2}/inbox/label", json={"id": "r:lr1", "label": "maybe"})).status_code == 422
    # only the candidate's tap marks it "not selected"
    ok(await client.post(f"{V2}/tracker/{it['_id']}/status", json={"status": "rejected"}))
    assert (await db[APPLICATIONS].find_one({"_id": app["_id"]}))["status"] == "rejected"


async def test_response_rate_and_latest_interview(client, outbox, db):
    uid = await tester(client, outbox, db)
    t = now()
    a = await item(db, uid, channel_v2="email", replied_at=t)
    b = await item(db, uid, channel_v2="internal")
    c = await item(db, uid, channel_v2="internal", notices=[notice("rejected", "Not this time.", t)])
    p = await item(db, uid, channel_v2="partner", replied_at=t)  # not counted: not Nm7 or email
    await application(db, uid, a)
    await application(db, uid, b)
    await application(db, uid, c, status="rejected")
    await application(db, uid, p)
    rr = await stats.response_rate(db, uid)
    assert rr == {"replies": 2, "sent": 3, "rate": 66.7}
    d = ok(await client.get(f"{V2}/inbox"))
    assert d["responseRate"]["rate"] == 66.7
    rejected_row = next(e for e in d["items"] if e["itemId"] == c["_id"])
    assert rejected_row["replyLabel"] == "rejected"
    assert (await stats.response_rate(db, "nobody"))["rate"] is None
    people = await stats.response_people(db, now() + timedelta(seconds=1))
    assert any(x["id"] == uid and x["sent"] == 3 and x["replies"] == 2 for x in people)
    sec = await stats.section(db, now() + timedelta(seconds=1))
    assert sec["responses"]["sent"] >= 3
    # the newest interview-labelled reply per item
    for rid, at in (("li1", t - timedelta(hours=3)), ("li2", t - timedelta(hours=1))):
        await db[AUTO_REPLIES].insert_one({"_id": rid, "user_id": uid, "item_id": a["_id"], "subject": rid,
                                           "text": "Interview", "received_at": at, "label": "interview",
                                           "label_by": "rules"})  # fmt: skip
    await db[AUTO_REPLIES].insert_one({"_id": "li3", "user_id": uid, "item_id": b["_id"], "subject": "x", "text": "",
                                       "received_at": t, "label": "task", "label_by": "rules"})  # fmt: skip
    got = await replies.latest_interviews(db, uid)
    assert set(got) == {a["_id"]} and got[a["_id"]]["id"] == "li2"
    assert await replies.latest_interviews(db, uid, [b["_id"]]) == {}
