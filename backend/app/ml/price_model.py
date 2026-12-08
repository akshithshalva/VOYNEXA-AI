from datetime import date, datetime, timezone
import math

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from ..database import get_fares


def parse_fare_observation(row: dict) -> tuple[datetime, list[float], float]:
    if row.get("currency") != "INR":
        raise ValueError("Only INR fare observations are supported.")

    observed_at = datetime.fromisoformat(str(row["observed_at"]).replace("Z", "+00:00"))
    if observed_at.tzinfo is not None:
        observed_at = observed_at.astimezone(timezone.utc).replace(tzinfo=None)
    departure = date.fromisoformat(str(row["departure_date"])[:10])
    if departure < observed_at.date():
        raise ValueError("Fare was observed after its departure date.")

    amount = float(row["amount"])
    travelers = int(row["travelers"])
    if not math.isfinite(amount) or amount <= 0 or travelers < 1:
        raise ValueError("Fare amount and traveler count must be positive.")

    features = [
        float(departure.month),
        float((departure - observed_at.date()).days),
        float(travelers),
    ]
    return observed_at, features, amount


def build_fare_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("impute", SimpleImputer()),
            (
                "rf",
                RandomForestRegressor(
                    n_estimators=120,
                    max_depth=8,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )


class FlightPriceModel:
    """Trains only from real INR live-mode provider fare observations."""
    MIN_OBSERVATIONS=30
    def predict(self, origin, destination, departure_date, travelers=1):
        rows=get_fares(origin,destination)
        if len(rows)<self.MIN_OBSERVATIONS:
            return {"status":"collecting_data","predicted_price":None,"currency":"INR","model":"RandomForestRegressor","training_data":"live_provider_fare_observations_only","observations":len(rows),"required_observations":self.MIN_OBSERVATIONS,"message":"Forecast withheld until enough real live fare observations have been collected."}
        X=[]; y=[]
        for r in rows:
            try:
                _, features, amount = parse_fare_observation(r)
                X.append(features)
                y.append(amount)
            except (ValueError,TypeError,KeyError,OverflowError): continue
        if len(y)<self.MIN_OBSERVATIONS:
            return {"status":"collecting_data","predicted_price":None,"currency":"INR","observations":len(y),"required_observations":self.MIN_OBSERVATIONS,"message":"Not enough valid dated live fare observations."}
        model=build_fare_pipeline()
        model.fit(np.asarray(X),np.asarray(y))
        target=departure_date or date.today()
        estimate=float(model.predict([[target.month,max((target-date.today()).days,0),travelers]])[0])
        return {"status":"estimated","predicted_price":round(estimate,2),"currency":"INR","model":"RandomForestRegressor","training_data":"live_provider_fare_observations_only","observations":len(y),"required_observations":self.MIN_OBSERVATIONS,"warning":"Historical observations are not a guaranteed quote; compare with current provider offers."}
