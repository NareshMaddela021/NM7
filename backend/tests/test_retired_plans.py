"""Expert rewrite, Career Launch and the LinkedIn pack are not sold any more (owner, 23 Dec 2026): a new order, an
upgrade or a code for any of them is refused, whatever the prices switch says."""

import pytest

from app.orders import pricing
from tests.conftest import signup


@pytest.fixture
async def customer(client, outbox):
    await signup(client, outbox)
    return client


@pytest.fixture
def retired(monkeypatch):
    monkeypatch.setattr("app.orders.pricing.RETIRED", ("launch", "expert", "linkedin_pack"))


def test_the_real_list():
    import ast
    import inspect

    src = inspect.getsource(pricing)
    line = next(x for x in src.splitlines() if x.startswith("RETIRED = "))
    assert set(ast.literal_eval(line.split("=", 1)[1].strip())) == {"launch", "expert", "linkedin_pack"}


async def test_new_orders_for_retired_plans_are_refused(retired, customer, razorpay):
    for plan in ("expert", "launch", "linkedin_pack"):
        r = await customer.post("/api/orders", json={"planId": plan, "role": "Data Analyst", "addons": []})
        assert r.status_code == 409 and r.json()["error"]["code"] == "plan_retired", r.text
    r = await customer.post("/api/orders", json={"planId": "diy", "addons": []})
    assert r.status_code == 201, r.text


def test_signup_referral_rewards_are_retired():
    import inspect

    from app.me import rewards

    assert "RETIRED = True" in inspect.getsource(rewards)
