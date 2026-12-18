"""Rank policy excerpts by topic overlap. A match can agree or disagree."""

from typing import NamedTuple

from .claims import extract_claims, normalize


# Ignore these only for retrieval. Keep the original text for verification.
_GENERIC = set("""
    i we you they it this that our your customer customers
    and or but if for to of in on at by from with within after before only
    is are was were be been do does has have can may must will should
    no not never take takes cost costs offer offers get receive processed
    available allowed permitted free require requires required provided
    business day days hour hours week weeks month months year years
    minute minutes percent
""".split())


class Excerpt(NamedTuple):
    text: str
    topics: frozenset[str]


class Match(NamedTuple):
    text: str
    coverage: float
    precision: float


def _topics(text: str) -> frozenset[str]:
    return frozenset(
        "refunds" if word == "refund" else word
        for word in normalize(text) if word.isalpha() and word not in _GENERIC
    )


def prepare_reference(reference: str) -> list[Excerpt]:
    """Compute topic sets once for reuse across all answer claims."""
    return [Excerpt(text, _topics(text)) for text in extract_claims(reference)]


def rank_evidence(claim: str, excerpts: list[Excerpt]) -> list[Match]:
    """Prefer higher claim coverage, then precision, then document order."""
    topics = _topics(claim)
    matches = []
    for excerpt in excerpts:
        shared = len(topics & excerpt.topics)
        if not shared:
            continue
        coverage = shared / len(topics)
        precision = shared / len(excerpt.topics)
        matches.append(Match(excerpt.text, coverage, precision))

    # Python's stable sort keeps the original order for equal scores.
    return sorted(matches, key=lambda m: (m.coverage, m.precision), reverse=True)
