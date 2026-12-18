# GroundCheck — AI Answer Verification Tool

GroundCheck checks an AI-generated answer against a supplied English support policy. It returns each candidate claim, a verdict, the relevant policy excerpt when available, and a reason. It runs locally using deterministic Python rules, with no model downloads, API keys, or network calls.

## Run the demo

From the repository root, use Python 3.10 or newer. The demo needs only the standard library.

```bash
python main.py
```

The default [parcel locker example](examples/mixed.json) prints a JSON report with five claims. Here is how to read it.

| Claim | Verdict | Why |
| --- | --- | --- |
| Locker pickup is free. | Supported | The policy says the same thing. |
| We offer 24/7 phone support. | Partially Supported | The policy confirms phone support but gives no hours. |
| Parcels remain in lockers for 72 hours. | Contradicted | The policy specifies 48 hours. |
| Customers earn reward points. | Unsupported | The policy says nothing about rewards. |
| Home delivery is available. | Contradicted | The policy explicitly rules out home delivery. |

Try the [library booking](examples/supported.json) and [bicycle rental](examples/unsupported.json) examples to compare equivalent wording and invented benefits.

```bash
python main.py --example supported
python main.py --example unsupported
python main.py --example mixed
python main.py --help
```

## Check your own answer

Supply both text arguments together. Omit `--example` when using custom text.

```bash
python main.py --reference "Refunds take 7 days." --answer "Refunds take 14 days."
```

```json
{
  "results": [
    {
      "claim": "Refunds take 14 days.",
      "verdict": "Contradicted",
      "evidence": "Refunds take 7 days.",
      "reason": "The claim says 14 days, but the policy says 7 days."
    }
  ],
  "summary": {
    "total_claims": 1,
    "supported": 0,
    "partially_supported": 0,
    "unsupported": 0,
    "contradicted": 1
  }
}
```

For longer policies, call the same function directly from Python.

```python
from groundcheck import check_answer

report = check_answer(
    reference="Refunds take 7 days.",
    answer="Refunds take 14 days.",
)
print(report["results"][0]["verdict"])  # Contradicted
```

Results follow the answer's claim order. A blank answer yields zero claims. A blank reference leaves claims unsupported. An **Unsupported** verdict means the checker could not establish the claim. The evidence field can contain a related but inconclusive excerpt, or `null` if no candidate was found.

## How it works

1. **Extract statements.** [claims.py](groundcheck/claims.py) handles lines, list markers and sentence boundaries. It splits selected clauses joined by “and” or “but” and keeps recognized conditional sentences together to avoid dropping restrictions.
2. **Rank evidence.** [evidence.py](groundcheck/evidence.py) prepares topic sets once per policy. It ranks excerpts by shared topics divided by claim topics (coverage), then shared topics divided by excerpt topics (precision). Ties retain document order. Numbers and common units are excluded from topic scoring so a matching duration alone cannot connect delivery to refunds.
3. **Verify facts.** [verifier.py](groundcheck/verifier.py) checks ordered wording, selected paraphrases, simple negation and aligned quantities. For example, “1 hour” and “60 minutes” compare equally. Business days remain separate. If retrieval finds nothing, a fallback checks topicless excerpts with the same wording around numerical positions.
4. **Resolve the verdict.** A matching base statement with an extra `24/7`, `free` or `unlimited` qualifier can receive partial support. If one excerpt supports the claim and another contradicts it, GroundCheck returns Unsupported and flags the conflict. [main.py](main.py) prints the report as JSON.

“Card refunds require approval” covers both topics in “Card refunds take 7 days.” The policy still gives no duration, so the verdict is Unsupported. Retrieval scores measure word overlap and never establish support on their own.

For **C** claims, **R** policy excerpts, average text length **L** and at most **K** matching candidates per claim, typical retrieval and verification cost is approximately `O(RL + C(RL + K log K))`. Scanning the policy is practical for short documents. Long compound sentences can also trigger repeated work during extraction.

## Run the tests

Only the [test suite](tests/) requires an external package. In a Python environment of your choice, run

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

The tests cover extraction, ranking, verdicts and CLI execution. Regression cases include lost subscription conditions and statements with both a payment amount and a delay. Passing these examples does not measure accuracy on unseen policies.

## Limits and next steps

- The rules target short English statements. Unfamiliar synonyms, pronouns and conditions spanning multiple sentences can cause missed or incorrect verdicts.
- To preserve shared restrictions, sentences starting with “For” or containing markers like “except” stay together. This can leave several facts in a single result.
- Different deadlines, ranges and inequalities can overlap. Recognized bounds with different values are left Unsupported. One narrow rule flags an exact refund duration that exceeds a stated processing deadline. General interval reasoning and currency conversion remain out of scope.
- The checker evaluates claims present in the answer. It does not identify omitted policy facts or determine whether the policy itself is correct.
- A useful next step is an independently labeled set of support answers. Measure false support and evidence retrieval separately before adding more paraphrase rules or semantic retrieval.
