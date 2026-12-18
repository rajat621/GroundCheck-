"""Run GroundCheck on a bundled example or a pair of text arguments."""

import argparse
import json
from pathlib import Path

from groundcheck import check_answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Check an AI answer against a policy and print JSON.")
    parser.add_argument("--example", choices=("supported", "unsupported", "mixed"),
                        help="Run a bundled example (default: mixed).")
    parser.add_argument("--reference", help="Reference policy text, in quotes.")
    parser.add_argument("--answer", help="AI answer text, in quotes.")
    args = parser.parse_args()

    if args.reference is not None or args.answer is not None:
        if args.example:
            parser.error("Use either --example or custom text.")
        if args.reference is None or args.answer is None:
            parser.error("Provide both --reference and --answer.")
        reference, answer = args.reference, args.answer
    else:
        name = args.example or "mixed"
        path = Path(__file__).resolve().parent / "examples" / f"{name}.json"
        try:
            with path.open(encoding="utf-8") as file:
                example = json.load(file)
            reference, answer = example["reference"], example["answer"]
            if not isinstance(reference, str) or not isinstance(answer, str):
                parser.error(f"{path.name} requires string values for reference and answer.")
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(f"Cannot load {path.name}: {error}")

    report = check_answer(reference, answer)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
