import numpy as np
from sklearn.dummy import DummyRegressor

from .price_model import build_fare_pipeline, parse_fare_observation


MIN_VALID_OBSERVATIONS = 30
MIN_TRAIN_OBSERVATIONS = 20
MIN_TEST_OBSERVATIONS = 5
MIN_TIME_GROUPS = 3


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    errors = predicted - actual
    denominator = np.abs(actual) + np.abs(predicted)
    smape = np.divide(
        200 * np.abs(errors),
        denominator,
        out=np.zeros_like(errors),
        where=denominator != 0,
    )
    return {
        "mae_inr": round(float(np.mean(np.abs(errors))), 2),
        "rmse_inr": round(float(np.sqrt(np.mean(np.square(errors)))), 2),
        "smape_percent": round(float(np.mean(smape)), 2),
    }


def evaluate_fare_model(
    rows: list[dict],
    origin: str,
    destination: str,
    test_fraction: float = 0.2,
) -> dict:
    """Compare the fare Random Forest with a median baseline on a chronological holdout."""
    if not 0 < test_fraction < 0.5:
        raise ValueError("test_fraction must be greater than 0 and less than 0.5.")

    observations = []
    dropped_observations = 0
    for row in rows:
        try:
            observations.append(parse_fare_observation(row))
        except (KeyError, TypeError, ValueError, OverflowError):
            dropped_observations += 1

    observations.sort(key=lambda item: item[0])
    time_groups = sorted({item[0] for item in observations})
    report = {
        "status": "insufficient_data",
        "route": {"origin": origin, "destination": destination},
        "currency": "INR",
        "observations": {
            "received": len(rows),
            "valid": len(observations),
            "dropped": dropped_observations,
            "train": 0,
            "test": 0,
        },
        "split": {
            "strategy": "chronological_by_observed_at",
            "test_fraction": test_fraction,
        },
        "models": {},
        "message": "",
    }
    if len(observations) < MIN_VALID_OBSERVATIONS:
        report["message"] = (
            f"Need at least {MIN_VALID_OBSERVATIONS} valid live INR observations; "
            f"found {len(observations)}."
        )
        return report
    if len(time_groups) < MIN_TIME_GROUPS:
        report["message"] = (
            f"Need at least {MIN_TIME_GROUPS} distinct observation timestamps "
            "for a chronological holdout."
        )
        return report

    split_index = min(
        max(int(len(time_groups) * (1 - test_fraction)), 1),
        len(time_groups) - 1,
    )
    test_from = time_groups[split_index]
    train = [item for item in observations if item[0] < test_from]
    test = [item for item in observations if item[0] >= test_from]
    report["observations"].update(train=len(train), test=len(test))
    report["split"].update(
        train_through=train[-1][0].isoformat(sep=" ") if train else None,
        test_from=test_from.isoformat(sep=" "),
    )
    if len(train) < MIN_TRAIN_OBSERVATIONS or len(test) < MIN_TEST_OBSERVATIONS:
        report["message"] = (
            f"Holdout needs at least {MIN_TRAIN_OBSERVATIONS} training and "
            f"{MIN_TEST_OBSERVATIONS} test observations; found {len(train)} and {len(test)}."
        )
        return report

    features_train = np.asarray([item[1] for item in train])
    prices_train = np.asarray([item[2] for item in train])
    features_test = np.asarray([item[1] for item in test])
    prices_test = np.asarray([item[2] for item in test])

    model = build_fare_pipeline()
    baseline = DummyRegressor(strategy="median")
    model.fit(features_train, prices_train)
    baseline.fit(features_train, prices_train)

    model_metrics = _metrics(prices_test, model.predict(features_test))
    baseline_metrics = _metrics(prices_test, baseline.predict(features_test))
    baseline_mae = baseline_metrics["mae_inr"]
    improvement = (
        round((baseline_mae - model_metrics["mae_inr"]) / baseline_mae * 100, 2)
        if baseline_mae > 0
        else None
    )
    report.update(
        status="evaluated",
        models={
            "random_forest_v1": model_metrics,
            "median_baseline": baseline_metrics,
        },
        mae_improvement_vs_baseline_percent=improvement,
        holdout_result=(
            "beats_median_baseline"
            if model_metrics["mae_inr"] < baseline_mae
            else "does_not_beat_median_baseline"
        ),
        message=(
            "Chronological holdout results are a diagnostic, not a guarantee of future "
            "fare accuracy."
        ),
    )
    return report
