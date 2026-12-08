from datetime import date
from functools import lru_cache
import math
import re

import httpx


class ExchangeRateProvider:
    """Fetches daily reference rates for display-only INR fare estimates."""

    BASE_URL = "https://api.frankfurter.dev/v2"
    SOURCE = "Frankfurter reference rate"

    @staticmethod
    @lru_cache(maxsize=128)
    def _fetch_rate(base_currency: str, cache_day: str) -> tuple[float, str]:
        with httpx.Client(timeout=8.0) as client:
            response = client.get(
                f"{ExchangeRateProvider.BASE_URL}/rate/{base_currency}/INR"
            )
            response.raise_for_status()
            payload = response.json()

        rate = float(payload["rate"])
        rate_date = str(payload["date"])
        if (
            payload.get("base") != base_currency
            or payload.get("quote") != "INR"
            or not math.isfinite(rate)
            or rate <= 0
        ):
            raise ValueError("Exchange-rate provider returned an invalid INR rate.")
        date.fromisoformat(rate_date)
        return rate, rate_date

    def rate_to_inr(self, currency: str) -> dict:
        base_currency = currency.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", base_currency):
            raise ValueError("Provider returned an invalid ISO currency code.")
        if base_currency == "INR":
            return {
                "rate": 1.0,
                "rate_date": None,
                "provider": "Duffel native INR",
            }

        rate, rate_date = self._fetch_rate(base_currency, date.today().isoformat())
        return {
            "rate": rate,
            "rate_date": rate_date,
            "provider": self.SOURCE,
        }
