import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import get_fares
from app.ml.evaluation import evaluate_fare_model


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate the experimental fare model on a chronological holdout."
    )
    parser.add_argument("--origin", required=True, help="Origin used when collecting fares.")
    parser.add_argument(
        "--destination",
        required=True,
        help="Destination used when collecting fares.",
    )
    parser.add_argument(
        "--test-fraction",
        type=float,
        default=0.2,
        help="Fraction of distinct observation timestamps reserved for holdout (default: 0.2).",
    )
    args = parser.parse_args()

    report = evaluate_fare_model(
        get_fares(args.origin, args.destination),
        origin=args.origin,
        destination=args.destination,
        test_fraction=args.test_fraction,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "evaluated" else 2


if __name__ == "__main__":
    raise SystemExit(main())
