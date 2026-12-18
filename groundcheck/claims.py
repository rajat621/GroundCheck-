"""Extract candidate claims and prepare comparison tokens for English policies."""

import re


_LIST_MARKER = re.compile(r"^(?:[-*•]|\d+[.)])\s+")
_BOUNDARY = re.compile(r"(?<=[.!?;])\s+")
_CONNECTOR = re.compile(r",?\s+(?:and|but)\s+", re.I)
_SHARED_RESTRICTION = re.compile(
    r"^for\b|\b(if|unless|when|provided that|only for|except|excluding)\b", re.I
)

# Require a possible subject before a familiar policy verb.
_CLAUSE = re.compile(
    r"\b\w+\s+(?:is|are|can|must|will|may|do|does|has|have|"
    r"takes?|costs?|requires?|includes?|offers?|pays?|receives?)\b",
    re.I,
)


def extract_claims(answer: str) -> list[str]:
    """Return candidate statements in order, treating each line as a separate item."""
    claims = []
    for line in answer.splitlines():
        item = _LIST_MARKER.sub("", line.strip())
        for sentence in _BOUNDARY.split(item):
            if not re.search(r"\w", sentence) or sentence.endswith("?"):
                continue
            # A condition can apply to both sides of a conjunction.
            if _SHARED_RESTRICTION.search(sentence):
                claims.append(sentence)
                continue

            # Split only when both sides look like independent statements.
            start = 0
            joins = list(_CONNECTOR.finditer(sentence))
            for index, join in enumerate(joins):
                left = sentence[start:join.start()]
                # A later clause must not turn a list item into a statement.
                end = joins[index + 1].start() if index + 1 < len(joins) else len(sentence)
                right = sentence[join.end():end]
                if _CLAUSE.search(left) and _CLAUSE.search(right):
                    claims.append(left)
                    start = join.end()
            claims.append(sentence[start:])
    return claims


_CONTRACTIONS = {
    "can't": "can not", "cannot": "can not", "won't": "will not",
    "isn't": "is not", "aren't": "are not", "doesn't": "does not",
    "don't": "do not", "mustn't": "must not", "shouldn't": "should not",
}
_TOKEN = re.compile(
    r"(?:(?<!\w)[+-])?\d+(?:,\d{3})*(?:\.\d+)?(?:/\d+)?|[^\W\d_]+|[₹$£€%]"
)


def normalize(text: str) -> list[str]:
    """Keep ordered tokens, including negation, quantities, units and qualifiers."""
    text = text.casefold().replace("’", "'")
    text = re.sub(
        r"\b[a-z]+(?:'[a-z]+)?\b",
        lambda match: _CONTRACTIONS.get(match[0], match[0]),
        text,
    )
    return [
        token.replace(",", "")
        for token in _TOKEN.findall(text)
        if token not in {"a", "an", "the"}
    ]
