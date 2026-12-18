"""Check claims in an AI answer against a reference document."""

import re
from decimal import Decimal
from typing import Literal, NamedTuple, TypedDict

from .claims import extract_claims, normalize
from .evidence import Excerpt, prepare_reference, rank_evidence


Verdict = Literal["Supported", "Partially Supported", "Unsupported", "Contradicted"]


class ClaimResult(TypedDict):
    claim: str
    verdict: Verdict
    evidence: str | None
    reason: str


class Summary(TypedDict):
    total_claims: int
    supported: int
    partially_supported: int
    unsupported: int
    contradicted: int


class Report(TypedDict):
    results: list[ClaimResult]
    summary: Summary


class Quantity(NamedTuple):
    unit: str
    value: Decimal
    label: str


# Compare quantities in their original positions in otherwise identical rules.
_VALUE = re.compile(
    r"(?P<currency>[₹$€£] )?(?P<number>\d+(?:\.\d+)?)"
    r"(?P<unit> (?:business days?|days?|hours?|weeks?|minutes?|%))?(?!\w)"
)
_TIME = {"minute": 1, "hour": 60, "day": 1440, "week": 10080}
_BOUNDS = re.compile(
    r"\b(within|by|before|under|over|least|most|between|than|minimum|maximum|"
    r"above|below|up to|roughly|about|approximately)\b|# (?:to|through) #"
)


def _wording(text: str) -> str:
    # Preserve the range separator before normalization drops punctuation.
    text = re.sub(r"(?<=[\d%])\s*[-–—]\s*(?=[₹$€£]?\s*\d)", " to ", text)
    text = re.sub(r"\b(days?|weeks?|hours?|minutes?)\s*[-–—]\s*(?=\d)", r"\1 to ", text, flags=re.I)
    for symbol, phrase in (("<=", "at most"), (">=", "at least"), ("≤", "at most"),
                           ("≥", "at least"), ("<", "under"), (">", "over")):
        text = text.replace(symbol, f" {phrase} ")
    words = " ".join(normalize(text))
    words = re.sub(r"\brefund takes\b", "refunds take", words)
    words = re.sub(r"\bpermitted\b", "allowed", words)
    return re.sub(r"\bunavailable\b", "not available", words)


def _quantity(match: re.Match[str]) -> Quantity | None:
    unit = (match["currency"] or match["unit"] or "").strip().rstrip("s")
    if not unit:
        return None
    value = Decimal(match["number"])
    if unit in _TIME:
        value *= _TIME[unit]
        unit = "minutes"
    return Quantity(unit, value, match[0])


def _compare_values(claim: str, evidence: str) -> tuple[Verdict, str] | None:
    """Require aligned units and wording before comparing each quantity."""
    if re.search(r"\b(not|never|no|or)\b", claim):
        return None
    left = _VALUE.sub("#", claim)
    right = _VALUE.sub("#", evidence)
    deadline = left == "refunds take #" and right == "refunds are processed within #"
    if left != right and not deadline:
        return None
    if "#" not in left:
        return None

    pairs = []
    for a, b in zip(_VALUE.finditer(claim), _VALUE.finditer(evidence)):
        actual, policy = _quantity(a), _quantity(b)
        if not actual or not policy or actual.unit != policy.unit:
            return None
        pairs.append((actual, policy))

    for actual, policy in pairs:
        # A deadline alone cannot establish a specific shorter processing time.
        if deadline and (actual.unit not in {"minutes", "business day"} or actual.value <= policy.value):
            return None
        if actual.value != policy.value:
            # Two different limits or overlapping ranges can both be true.
            if not deadline and _BOUNDS.search(left):
                return None
            return "Contradicted", f"The claim says {actual.label}, but the policy says {policy.label}."
    return "Supported", "The same rule specifies equivalent quantities."


def _compare(claim: str, evidence: str) -> tuple[Verdict, str] | None:
    """Compare ordered wording. Return no decision when the rules cannot align it."""
    if claim == evidence:
        return "Supported", "The statements match after normalization."

    for negative, positive in ((claim, evidence), (evidence, claim)):
        words = negative.split()
        if words.count("not") != 1 or "not only" in negative:
            continue
        words.remove("not")
        affirmative = " ".join(words)
        affirmative = re.sub(r"\bdoes apply\b", "applies", affirmative)
        affirmative = re.sub(r"\bdo apply\b", "apply", affirmative)
        affirmative = re.sub(r"\bdoes cover\b", "covers", affirmative)
        if affirmative == positive:
            return "Contradicted", "One statement negates the same policy rule."

    numeric = _compare_values(claim, evidence)
    if numeric:
        return numeric

    # Only remove an approved extra detail if the whole remaining assertion matches.
    for detail in ("24/7", "free", "unlimited"):
        words = claim.split()
        if detail in words and "not" not in words:
            words.remove(detail)
            if " ".join(words) == evidence:
                return "Partially Supported", f"The policy confirms the base claim but omits '{detail}'."
    return None


def _verify(claim: str, policy: list[Excerpt]) -> ClaimResult:
    wording = _wording(claim)
    matches = rank_evidence(claim, policy)
    candidates = [match.text for match in matches]
    # Generic-only rules like "Customers receive ₹500 after 7 days" have no
    # topic words. Allow only identical wording around the numerical slots.
    if not candidates:
        template = _VALUE.sub("#", wording)
        candidates = [
            excerpt.text for excerpt in policy
            if not excerpt.topics and _VALUE.sub("#", _wording(excerpt.text)) == template
        ]
    decisions: dict[Verdict, tuple[str, str]] = {}
    for text in candidates:
        result = _compare(wording, _wording(text))
        if result:
            verdict, reason = result
            decisions.setdefault(verdict, (text, reason))

    if "Supported" in decisions and "Contradicted" in decisions:
        evidence, _ = decisions["Supported"]
        reason = f"Conflicting policy statement: {decisions['Contradicted'][0]}"
        verdict = "Unsupported"
    elif decisions:
        priority: tuple[Verdict, ...] = ("Supported", "Contradicted", "Partially Supported")
        verdict = next(v for v in priority if v in decisions)
        evidence, reason = decisions[verdict]
    else:
        verdict = "Unsupported"
        evidence = candidates[0] if candidates else None
        reason = ("The related excerpt does not establish the same assertion and conditions."
                  if candidates else "No shared policy topic was found.")
    return ClaimResult(claim=claim, verdict=verdict, evidence=evidence, reason=reason)


def check_answer(reference: str, answer: str) -> Report:
    """Verify each candidate claim in answer order and count the verdicts."""
    policy = prepare_reference(reference)
    results = [_verify(claim, policy) for claim in extract_claims(answer)]
    verdicts = [result["verdict"] for result in results]
    return {
        "results": results,
        "summary": {
            "total_claims": len(results),
            "supported": verdicts.count("Supported"),
            "partially_supported": verdicts.count("Partially Supported"),
            "unsupported": verdicts.count("Unsupported"),
            "contradicted": verdicts.count("Contradicted"),
        },
    }
