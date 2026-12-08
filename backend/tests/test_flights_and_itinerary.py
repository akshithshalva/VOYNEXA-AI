from datetime import date
from types import SimpleNamespace

import app.providers.duffel as duffel
import app.providers.exchange_rates as exchange_rates
from app.agents.travel_agents import BudgetAgent
from app.destination_highlights import goa_beach_itinerary


def trip_request():
    return SimpleNamespace(
        origin="Hyderabad",
        destination="Goa",
        departure_date=date(2027, 1, 7),
        days=5,
        travelers=2,
        budget=30000,
        cabin_class="economy",
    )


def test_goa_city_name_resolves_to_goi_without_reinterpreting_explicit_iata_code():
    assert duffel.DuffelProvider._airport_code("Goa") == "GOI"
    assert duffel.DuffelProvider._airport_code("Goa, India") == "GOI"
    assert duffel.DuffelProvider._airport_code("GOA") == "GOA"
    assert duffel.DuffelProvider._airport_candidates("Goa") == ["GOI", "GOX"]


def duffel_offer(currency="INR"):
    return {
        "id": "test-offer",
        "total_amount": "12000.00",
        "total_currency": currency,
        "slices": [
            {"segments": [{"operating_carrier": {"name": "Sample Air"}, "departing_at": "2027-01-07T08:00:00"}]},
            {"segments": [{"operating_carrier": {"name": "Sample Air"}, "arriving_at": "2027-01-12T18:00:00"}]},
        ],
    }


def test_goa_flight_search_tries_mopa_when_dabolim_has_no_offers(monkeypatch):
    searched = []

    class FakeResponse:
        status_code = 200

        def __init__(self, destination):
            self.destination = destination

        def raise_for_status(self):
            pass

        def json(self):
            offers = [duffel_offer()] if self.destination == "GOX" else []
            return {"data": {"offers": offers, "live_mode": False}}

    class FakeClient:
        def __init__(self, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def post(self, _url, headers, json):
            destination = json["data"]["slices"][0]["destination"]
            searched.append(destination)
            return FakeResponse(destination)

    monkeypatch.setattr(
        duffel,
        "settings",
        SimpleNamespace(
            duffel_configured=True,
            duffel_access_token="test-token",
            duffel_environment="test",
            request_timeout_seconds=10,
        ),
    )
    monkeypatch.setattr(duffel.httpx, "Client", FakeClient)

    offers, meta = duffel.DuffelProvider().search(trip_request())

    assert searched == ["GOI", "GOX"]
    assert len(offers) == 1
    assert offers[0]["price_in_inr"] == 12000
    assert offers[0]["fx_conversion"]["status"] == "native_inr"
    assert meta["destination_airport_code"] == "GOX"
    assert meta["destination_airports_searched"] == ["GOI", "GOX"]
    assert "Mopa (GOX)" in meta["message"]


def test_foreign_duffel_fare_gets_an_inr_reference_estimate_and_budget_provenance():
    provider = duffel.DuffelProvider()
    provider.exchange_rates = SimpleNamespace(
        rate_to_inr=lambda currency: {
            "rate": 85.5,
            "rate_date": "2026-12-07",
            "provider": "Frankfurter reference rate",
        }
    )
    offer = provider._add_inr_estimate({"price": 100.1, "currency": "USD"})

    assert offer["price"] == 100.1
    assert offer["currency"] == "USD"
    assert offer["price_in_inr"] == 8558.55
    assert offer["fx_conversion"]["is_estimate"] is True

    budget = BudgetAgent().run(trip_request(), [{**offer, "live_mode": True}], [])
    assert budget["flight"] == 8558.55
    assert budget["flight_quote_type"] == "live_provider_quote_fx_estimate"
    assert any("estimate" in note for note in budget["notes"])


def test_unavailable_exchange_rate_preserves_the_provider_price_and_discloses_failure():
    provider = duffel.DuffelProvider()

    def unavailable(_currency):
        raise ValueError("Reference rate unavailable")

    provider.exchange_rates = SimpleNamespace(rate_to_inr=unavailable)
    offer = provider._add_inr_estimate({"price": 100, "currency": "USD"})

    assert offer["price_in_inr"] is None
    assert offer["price"] == 100
    assert offer["currency"] == "USD"
    assert offer["fx_conversion"]["status"] == "unavailable"


def test_reference_rate_provider_uses_dated_json_and_caches_daily(monkeypatch):
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"base": "USD", "quote": "INR", "rate": 92.5, "date": "2026-12-08"}

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 8.0

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def get(self, url):
            calls.append(url)
            return FakeResponse()

    monkeypatch.setattr(exchange_rates.httpx, "Client", FakeClient)
    exchange_rates.ExchangeRateProvider._fetch_rate.cache_clear()
    provider = exchange_rates.ExchangeRateProvider()

    first = provider.rate_to_inr("USD")
    second = provider.rate_to_inr("USD")

    assert first == {
        "rate": 92.5,
        "rate_date": "2026-12-08",
        "provider": "Frankfurter reference rate",
    }
    assert second == first
    assert calls == ["https://api.frankfurter.dev/v2/rate/USD/INR"]
    exchange_rates.ExchangeRateProvider._fetch_rate.cache_clear()


def test_goa_fifth_day_keeps_departure_buffer_without_repeating_a_beach():
    final_day = goa_beach_itinerary(5, date(2027, 1, 7))[-1]

    assert len(final_day["activities"]) == 2
    assert final_day["activities"][0]["title"] == "Check out and transfer"
    assert final_day["activities"][1]["title"] == "Return journey"
    assert all(activity.get("place_name") is None for activity in final_day["activities"])
