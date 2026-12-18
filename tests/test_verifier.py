import pytest

from groundcheck import check_answer


@pytest.mark.parametrize(("policy", "answer"), [
    ("For premium members, shipping is free and returns are free.", "Returns are free."),
    ("Except for clearance items, returns are free and exchanges are available.",
     "Exchanges are available."),
])
def test_shared_restriction_stays_in_evidence(policy, answer):
    result, = check_answer(policy, answer)["results"]
    assert result["verdict"] == "Unsupported"
    assert result["evidence"] == policy
    identical, = check_answer(policy, policy)["results"]
    assert identical["verdict"] == "Supported"


@pytest.mark.parametrize(("policy", "answer"), [
    ("Delivery arrives within 3 days.", "Delivery arrives within 5 days."),
    ("Refunds are processed within 7 days.", "Refunds are processed within 3 days."),
    ("Delivery takes 2 days to 5 days.", "Delivery takes 3 days to 6 days."),
    ("Delivery takes 2 days–5 days.", "Delivery takes 3 days–6 days."),
    ("Shipping costs $5–$10.", "Shipping costs $7–$12."),
    ("Delivery takes at least 2 days.", "Delivery takes at least 3 days."),
    ("Delivery takes <= 5 days.", "Delivery takes <= 7 days."),
    ("Delivery takes a maximum of 5 days.", "Delivery takes a maximum of 7 days."),
])
def test_different_bounds_are_inconclusive(policy, answer):
    result, = check_answer(policy, answer)["results"]
    assert result["verdict"] == "Unsupported"


@pytest.mark.parametrize(("policy", "claim", "expected"), [
    ("Returns are permitted.", "Returns are allowed.", "Supported"),
    ("Refunds take 24 hours.", "Refunds take 1 day.", "Supported"),
    ("Shipping isn't free.", "Shipping is not free.", "Supported"),
    ("Customers may pay.", "Customers may pay.", "Supported"),
    ("Refunds take 7 days.", "Refunds take 14 days.", "Contradicted"),
    ("Returns are allowed within 30 days.", "Returns are allowed within 30 hours.", "Unsupported"),
    ("Delivery takes 30 days.", "Delivery takes 30 hours.", "Contradicted"),
    ("Shipping costs ₹100.", "Shipping costs ₹150.", "Contradicted"),
    ("Shipping is unavailable.", "Shipping is available.", "Contradicted"),
    ("Customers can cancel.", "Customers cannot cancel.", "Contradicted"),
    ("The discount applies.", "The discount does not apply.", "Contradicted"),
    ("Delivery takes < 5 days.", "Delivery takes > 5 days.", "Unsupported"),
    ("Shipping costs $5.", "Shipping costs €5.", "Unsupported"),
    ("Delivery takes 3-5 days.", "Delivery takes 5 days.", "Unsupported"),
    ("We offer support.", "We offer free support.", "Partially Supported"),
    ("Customers pay for shipping.", "The company pays for shipping.", "Unsupported"),
    ("Card refunds require approval.", "Card refunds take 7 days.", "Unsupported"),
    ("Refunds take 7 business days.", "Refunds take 7 days.", "Unsupported"),
    ("Refunds take 7 days.", "Premium refunds take 3 days.", "Unsupported"),
    ("Returns require receipts.", "Returns are free.", "Unsupported"),
    ("", "Returns are free.", "Unsupported"),
])
def test_verdict(policy, claim, expected):
    result, = check_answer(policy, claim)["results"]
    assert result["verdict"] == expected
    assert result["reason"]


def test_mixed_report():
    policy = "Returns are free. We offer customer support. Refunds take 7 days."
    answer = ("Returns are free. We offer 24/7 customer support. "
              "Gift wrapping is free. Refunds take 14 days.")
    report = check_answer(policy, answer)
    assert report["summary"] == dict(total_claims=4, supported=1, partially_supported=1,
                                     unsupported=1, contradicted=1)
    first, second, third, fourth = report["results"]
    assert first["verdict"] == "Supported"
    assert "24/7" in second["reason"]
    assert third["evidence"] is None
    assert fourth["evidence"] == "Refunds take 7 days."
    assert "14 days" in fourth["reason"] and "7 days" in fourth["reason"]


def test_later_candidate_can_establish_claim():
    policy = "Shipping costs ₹100. Shipping is available."
    result, = check_answer(policy, "Shipping is available.")["results"]
    assert result["evidence"] == "Shipping is available."
    assert result["verdict"] == "Supported"


def test_conflicting_policy_is_inconclusive():
    policy = "Refunds take 7 days. Refunds take 5 days."
    result, = check_answer(policy, "Refunds take 5 days.")["results"]
    assert result["verdict"] == "Unsupported"
    assert "7 days" in result["reason"]


def test_blank_answer_has_no_claims():
    report = check_answer("Returns are allowed.", "  \n ")

    assert report == {
        "results": [],
        "summary": {
            "total_claims": 0,
            "supported": 0,
            "partially_supported": 0,
            "unsupported": 0,
            "contradicted": 0,
        },
    }
