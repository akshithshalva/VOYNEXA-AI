from datetime import date, datetime, timedelta

from app.ml.evaluation import evaluate_fare_model
from app.ml.price_model import FlightPriceModel


def fare_rows(group_count=40, rows_per_group=1):
    rows = []
    first_observation = datetime(2026, 1, 1, 12)
    for group in range(group_count):
        observed_at = first_observation + timedelta(days=group)
        for duplicate in range(rows_per_group):
            rows.append(
                {
                    "currency": "INR",
                    "observed_at": observed_at.isoformat(sep=" "),
                    "departure_date": (observed_at.date() + timedelta(days=30 + group % 20)).isoformat(),
                    "amount": 8000 + group * 120 + duplicate * 10,
                    "travelers": 2,
                }
            )
    return rows


def test_fare_evaluation_uses_a_chronological_holdout_and_baseline():
    rows = fare_rows()

    report = evaluate_fare_model(rows, "HYD", "GOI")

    assert report["status"] == "evaluated"
    assert report["split"]["strategy"] == "chronological_by_observed_at"
    assert report["split"]["train_through"] < report["split"]["test_from"]
    assert report["observations"]["train"] + report["observations"]["test"] == len(rows)
    assert set(report["models"]) == {"random_forest_v1", "median_baseline"}
    assert report["models"]["random_forest_v1"]["mae_inr"] >= 0
    assert report["holdout_result"] in {
        "beats_median_baseline",
        "does_not_beat_median_baseline",
    }


def test_fare_evaluation_keeps_same_timestamp_rows_in_one_split_and_drops_bad_data():
    rows = fare_rows(group_count=10, rows_per_group=4)
    rows.extend(
        [
            {**rows[0], "currency": "USD"},
            {**rows[0], "departure_date": "2025-01-01"},
        ]
    )

    report = evaluate_fare_model(rows, "HYD", "GOI")

    assert report["status"] == "evaluated"
    assert report["observations"]["dropped"] == 2
    assert report["observations"]["valid"] == 40
    assert report["split"]["train_through"] < report["split"]["test_from"]
    assert report["observations"]["train"] + report["observations"]["test"] == 40


def test_fare_evaluation_withholds_metrics_when_dataset_is_too_small():
    report = evaluate_fare_model(fare_rows(group_count=12), "HYD", "GOI")

    assert report["status"] == "insufficient_data"
    assert report["models"] == {}
    assert "Need at least 30" in report["message"]


def test_serving_model_uses_the_same_validated_live_fare_features(monkeypatch):
    rows = fare_rows(group_count=35)
    rows[0]["currency"] = "USD"
    rows[1]["departure_date"] = "2025-01-01"
    monkeypatch.setattr("app.ml.price_model.get_fares", lambda *_args: rows)

    prediction = FlightPriceModel().predict(
        "HYD",
        "GOI",
        date.today() + timedelta(days=30),
        travelers=2,
    )

    assert prediction["status"] == "estimated"
    assert prediction["observations"] == 33
    assert prediction["predicted_price"] > 0
