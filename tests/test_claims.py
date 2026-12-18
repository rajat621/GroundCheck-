import pytest

from groundcheck.claims import extract_claims, normalize


@pytest.mark.parametrize(("answer", "expected"), [
    ("  \n", []),
    ("Need help? Shipping is free.", ["Shipping is free."]),
    ("1. Returns are free.\n• Keep your receipt\n- Refunds take 7 days",
     ["Returns are free.", "Keep your receipt", "Refunds take 7 days"]),
    ("Delivery costs ₹49.50. Pickup is free.", ["Delivery costs ₹49.50.", "Pickup is free."]),
    ("Refunds take 7 days and shipping is free.", ["Refunds take 7 days", "shipping is free."]),
    ("Returns are free, but exchanges are not.", ["Returns are free", "exchanges are not."]),
    ("Customers must provide a receipt and valid identification.",
     ["Customers must provide a receipt and valid identification."]),
    ("We offer pickup and delivery and returns are free.",
     ["We offer pickup and delivery", "returns are free."]),
])
def test_extract_claims(answer, expected):
    assert extract_claims(answer) == expected


@pytest.mark.parametrize(("text", "expected"), [
    ("  The   REFUND is free! ", ["refund", "is", "free"]),
    ("Shipping isn’t free.", ["shipping", "is", "not", "free"]),
    ("You cannot cancel.", ["you", "can", "not", "cancel"]),
    ("Only within 7 business days", ["only", "within", "7", "business", "days"]),
    ("₹1,250.50 and 10%", ["₹", "1250.50", "and", "10", "%"]),
    ("24/7 support", ["24/7", "support"]),
    ("3-5 days", ["3", "5", "days"]),
])
def test_normalize(text, expected):
    assert normalize(text) == expected
