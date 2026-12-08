from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import httpx
import re
from ..config import settings
from .exchange_rates import ExchangeRateProvider

# Extend this map as needed. Duffel requires IATA airport/city codes.
AIRPORT_CODES = {
    "hyderabad":"HYD", "goa":"GOI", "mumbai":"BOM", "delhi":"DEL",
    "bengaluru":"BLR", "bangalore":"BLR", "chennai":"MAA", "kolkata":"CCU",
    "pune":"PNQ", "ahmedabad":"AMD", "jaipur":"JAI", "kochi":"COK",
    "cochin":"COK", "lucknow":"LKO", "varanasi":"VNS", "visakhapatnam":"VTZ",
    "vizag":"VTZ", "bhubaneswar":"BBI", "indore":"IDR", "nagpur":"NAG",
    "amritsar":"ATQ", "srinagar":"SXR", "thiruvananthapuram":"TRV",
    "agra":"AGR",
}

AIRPORT_FALLBACKS = {
    "AGR": ("DEL",),
    "GOI": ("GOX",),
}

AIRPORT_NAMES = {
    "AGR": "Agra Airport",
    "DEL": "Delhi Indira Gandhi International Airport",
    "GOI": "Goa Dabolim Airport",
    "GOX": "Manohar International Airport (Mopa)",
}

class DuffelProvider:
    def __init__(self):
        self.base_url = "https://api.duffel.com"
        self.exchange_rates = ExchangeRateProvider()

    @property
    def configured(self):
        return settings.duffel_configured

    def _date(self, req):
        if req.departure_date:
            return req.departure_date
        today = date.today()
        year = today.year if req.travel_month >= today.month else today.year + 1
        candidate = date(year, req.travel_month, min(today.day, 28))
        return candidate if candidate >= today + timedelta(days=1) else today + timedelta(days=30)

    def search(self, req):
        if not self.configured:
            return [], {"provider":"Duffel", "status":"not_configured", "message":"Set DUFFEL_ACCESS_TOKEN in backend/.env. A duffel_test_ token returns sandbox test inventory; live fares require live provider access."}
        origin = self._airport_code(req.origin)
        destination_codes = self._airport_candidates(req.destination)
        if not origin or not destination_codes:
            missing = req.origin if not origin else req.destination
            return [], {"provider":"Duffel", "status":"invalid_airport", "message":f"No IATA code is configured for {missing}. Add its airport code to app/providers/duffel.py."}
        departure = self._date(req)
        return_date = departure + timedelta(days=req.days)
        headers = {"Authorization":f"Bearer {settings.duffel_access_token}","Duffel-Version":"v2","Accept":"application/json","Content-Type":"application/json"}
        try:
            body = {}
            destination_code = destination_codes[0]
            searched_destinations = []
            with httpx.Client(timeout=settings.request_timeout_seconds) as client:
                for candidate in destination_codes:
                    searched_destinations.append(candidate)
                    payload = {"data": {
                        "passengers": [{"type":"adult"} for _ in range(req.travelers)],
                        "slices": [
                            {"origin":origin,"destination":candidate,"departure_date":departure.isoformat()},
                            {"origin":candidate,"destination":origin,"departure_date":return_date.isoformat()}
                        ],
                        "cabin_class":getattr(req,"cabin_class","economy")
                    }}
                    response = client.post(f"{self.base_url}/air/offer_requests", headers=headers, json=payload)
                    try:
                        response.raise_for_status()
                    except httpx.HTTPStatusError as exc:
                        if candidate != destination_codes[-1] and exc.response.status_code in (400, 404):
                            continue
                        raise
                    body = response.json().get("data", {})
                    destination_code = candidate
                    if body.get("offers") or candidate == destination_codes[-1]:
                        break
            raw = body.get("offers") or []
            request_live = bool(body.get("live_mode"))
            offers = [
                self._add_inr_estimate(self._normalize(offer, req, request_live))
                for offer in raw
            ]
            offers.sort(
                key=lambda offer: (
                    offer.get("price_in_inr") is None,
                    offer.get("price_in_inr")
                    if offer.get("price_in_inr") is not None
                    else float(offer.get("price") or 0),
                )
            )
            mode = "live" if request_live else "sandbox"
            used_fallback = destination_code != destination_codes[0]
            if used_fallback:
                if destination_codes[0] == "AGR":
                    message = (
                        "No offers returned to Agra (AGR); showing offers to Delhi (DEL). "
                        "A separate ground transfer from Delhi to Agra is required."
                        if offers
                        else "No offers returned for Agra (AGR) or Delhi (DEL)."
                    )
                elif destination_codes[0] == "GOI":
                    message = (
                        "No offers returned to Dabolim (GOI); showing offers to Mopa (GOX). "
                        "Check ground-transfer time from the airport to your Goa stay."
                        if offers
                        else "No offers returned for either Goa airport: Dabolim (GOI) or Mopa (GOX)."
                    )
                else:
                    message = (
                        f"No offers returned to {AIRPORT_NAMES.get(destination_codes[0], destination_codes[0])} "
                        f"({destination_codes[0]}); showing offers to "
                        f"{AIRPORT_NAMES.get(destination_code, destination_code)} ({destination_code})."
                        if offers
                        else "No offers returned for the requested or alternate destination airports."
                    )
            else:
                message="Provider offers returned. Prices and availability can change; revalidate with the provider." if offers else "No flight offers were returned for this route and date."
            conversion_summary = self._conversion_summary(offers)
            if conversion_summary["unconverted_offers"]:
                message += (
                    f" INR reference conversion was unavailable for "
                    f"{', '.join(conversion_summary['unconverted_currencies'])}; "
                    "those offers retain their provider currency."
                )
            elif conversion_summary["converted_offers"]:
                message += " INR amounts use daily reference exchange rates and are estimates."
            return offers[:20], {
                "provider": "Duffel",
                "status": mode,
                "environment": settings.duffel_environment,
                "live_mode": request_live,
                "offer_request_id": body.get("id"),
                "offers_returned": len(offers),
                "destination_airport_code": destination_code,
                "destination_airport_name": AIRPORT_NAMES.get(destination_code, destination_code),
                "destination_airports_searched": searched_destinations,
                "airport_fallback": used_fallback,
                "currency_conversion": conversion_summary,
                "message": message,
            }
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500]
            return [], {"provider":"Duffel", "status":"provider_error", "http_status":exc.response.status_code,"message":detail}
        except (httpx.HTTPError, ValueError) as exc:
            return [], {"provider":"Duffel", "status":"unavailable", "message":str(exc)[:400]}

    @staticmethod
    def _airport_code(value):
        value = value.strip()
        if re.fullmatch(r"[A-Za-z]{3}", value) and value.isupper():
            return value
        city = value.split(",",1)[0].strip().casefold()
        if city in AIRPORT_CODES:
            return AIRPORT_CODES[city]
        if re.fullmatch(r"[A-Za-z]{3}", value):
            return value.upper()
        return next(
            (code for name,code in AIRPORT_CODES.items() if city.startswith(f"{name} ")),
            None,
        )

    @classmethod
    def _airport_candidates(cls, value):
        primary = cls._airport_code(value)
        if not primary:
            return []
        return [primary,*AIRPORT_FALLBACKS.get(primary,())]

    @staticmethod
    def _normalize(offer, req, request_live=False):
        slices = offer.get("slices", [])
        segments = [seg for sl in slices for seg in sl.get("segments", [])]
        first = segments[0] if segments else {}
        last = segments[-1] if segments else {}
        airline = (first.get("operating_carrier") or first.get("marketing_carrier") or {}).get("name", "Airline")
        dep = (first.get("departing_at") or "")
        arr = (last.get("arriving_at") or "")
        return {"id":offer.get("id"),"airline":airline,"price":float(offer.get("total_amount") or 0),"currency":offer.get("total_currency"),"departure":dep,"arrival":arr,"duration":None,"stops":max(len(s.get("segments",[]))-1 for s in slices) if slices else 0,"total_for_group":float(offer.get("total_amount") or 0),"passengers":req.travelers,"provider":"Duffel","inventory_type":"live" if request_live else "sandbox","live_mode":request_live,"departure_date":(slices[0].get("segments") or [{}])[0].get("departing_at", "")[:10] if slices else None,"offer_id":offer.get("id"),"expires_at":offer.get("expires_at"),"slices":slices}

    def _add_inr_estimate(self, offer):
        source_currency = offer.get("currency")
        if not source_currency:
            offer.update(
                price_in_inr=None,
                fx_conversion={
                    "status": "unavailable",
                    "message": "Duffel did not provide a currency for this offer.",
                },
            )
            return offer
        if source_currency.upper() == "INR":
            offer.update(
                price_in_inr=offer["price"],
                fx_conversion={
                    "status": "native_inr",
                    "source_currency": "INR",
                    "target_currency": "INR",
                    "rate": 1.0,
                    "rate_date": None,
                    "provider": "Duffel",
                    "is_estimate": False,
                },
            )
            return offer

        try:
            conversion = self.exchange_rates.rate_to_inr(source_currency)
            amount_in_inr = (
                Decimal(str(offer["price"])) * Decimal(str(conversion["rate"]))
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (httpx.HTTPError, KeyError, TypeError, ValueError, OverflowError):
            offer.update(
                price_in_inr=None,
                fx_conversion={
                    "status": "unavailable",
                    "source_currency": source_currency,
                    "target_currency": "INR",
                    "message": f"No INR reference rate is available for {source_currency}.",
                },
            )
            return offer

        offer.update(
            price_in_inr=float(amount_in_inr),
            fx_conversion={
                "status": "converted",
                "source_currency": source_currency,
                "target_currency": "INR",
                "rate": conversion["rate"],
                "rate_date": conversion["rate_date"],
                "provider": conversion["provider"],
                "is_estimate": True,
            },
        )
        return offer

    @staticmethod
    def _conversion_summary(offers):
        statuses = [offer.get("fx_conversion", {}).get("status") for offer in offers]
        unconverted_currencies = sorted({
            offer.get("currency")
            for offer in offers
            if offer.get("price_in_inr") is None and offer.get("currency")
        })
        converted = statuses.count("converted")
        native = statuses.count("native_inr")
        unconverted = len(offers) - converted - native
        status = (
            "unavailable"
            if unconverted and not converted and not native
            else "partial"
            if unconverted
            else "reference_rate"
            if converted
            else "native_inr"
            if native
            else "no_offers"
        )
        return {
            "status": status,
            "target_currency": "INR",
            "provider": "Frankfurter reference rates",
            "converted_offers": converted,
            "native_inr_offers": native,
            "unconverted_offers": unconverted,
            "unconverted_currencies": unconverted_currencies,
        }
