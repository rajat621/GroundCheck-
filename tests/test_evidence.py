import pytest

from groundcheck.evidence import Match, prepare_reference, rank_evidence


def test_coverage_before_precision():
    policy = prepare_reference("Refunds take 14 days. Card refunds require bank approval.")
    assert rank_evidence("Card refunds take 14 days.", policy) == [
        Match("Card refunds require bank approval.", 1, 0.5),
        Match("Refunds take 14 days.", 0.5, 1),
    ]


def test_precision_then_document_order():
    policy = prepare_reference("Card refunds take 3 days. Refunds take 7 days. Refunds take 5 days.")
    assert rank_evidence("Refunds take 5 days.", policy) == [
        Match("Refunds take 7 days.", 1, 1),
        Match("Refunds take 5 days.", 1, 1),
        Match("Card refunds take 3 days.", 1, 0.5),
    ]


def test_reuse_reference_and_keep_conflicting_details():
    policy = prepare_reference("Delivery takes 14 days. Refunds take 7 days. Shipping isn't free.")
    assert rank_evidence("Refunds take 14 days.", policy) == [
        Match("Refunds take 7 days.", 1, 1)
    ]
    assert rank_evidence("Shipping is free.", policy) == [
        Match("Shipping isn't free.", 1, 1)
    ]


@pytest.mark.parametrize(("claim", "reference"), [
    ("", "Returns are allowed."),
    ("Returns are allowed.", ""),
    ("It takes 7 business days.", "Refunds take 7 business days."),
    ("Gift wrapping is free.", "Shipping is free."),
    ("Customers can cancel.", "Customers can collect points."),
])
def test_no_shared_topic(claim, reference):
    assert rank_evidence(claim, prepare_reference(reference)) == []
