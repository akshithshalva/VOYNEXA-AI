"""Optional Amadeus hotel-offer connector. Requires eligible Amadeus API credentials."""
from datetime import timedelta
import httpx
from ..config import settings
from .duffel import AIRPORT_CODES

class AmadeusHotelProvider:
    def __init__(self):
        self.base = settings.amadeus_base_url

    @property
    def configured(self):
        return settings.amadeus_configured

    def _token(self, client):
        response = client.post(f"{self.base}/v1/security/oauth2/token", data={
            "grant_type": "client_credentials",
            "client_id": settings.amadeus_client_id,
            "client_secret": settings.amadeus_client_secret,
        }, headers={"Content-Type": "application/x-www-form-urlencoded"})
        response.raise_for_status()
        return response.json()["access_token"]

    def search(self, req, limit=12):
        if not self.configured:
            return [], {"provider":"Amadeus","status":"not_configured","data_type":"no_live_inventory","message":"Add eligible Amadeus Hotel Search API credentials after access is granted. Hotel discovery records are not room offers."}
        city_code = AIRPORT_CODES.get(req.destination.casefold())
        if not city_code:
            return [], {"provider":"Amadeus","status":"unsupported_city","message":f"No city/airport code mapping for {req.destination}.","data_type":"hotel_offers"}
        checkin = req.departure_date
        if not checkin:
            from datetime import date
            checkin = date.today() + timedelta(days=30)
        checkout = checkin + timedelta(days=req.days)
        try:
            with httpx.Client(timeout=settings.request_timeout_seconds) as client:
                token = self._token(client)
                headers = {"Authorization":f"Bearer {token}","Accept":"application/json"}
                hotel_resp = client.get(f"{self.base}/v1/reference-data/locations/hotels/by-city",params={"cityCode":city_code,"radius":20,"radiusUnit":"KM","hotelSource":"ALL"},headers=headers)
                hotel_resp.raise_for_status()
                hotels = hotel_resp.json().get("data", [])[:50]
                ids = [x.get("hotelId") for x in hotels if x.get("hotelId")]
                if not ids:
                    return [], {"provider":"Amadeus","status":"no_hotels","message":"Amadeus returned no hotel IDs for this city.","data_type":"hotel_offers"}
                offers_resp = client.get(f"{self.base}/v3/shopping/hotel-offers",params={
                    "hotelIds":",".join(ids[:limit]),"adults":min(req.travelers,9),"checkInDate":checkin.isoformat(),
                    "checkOutDate":checkout.isoformat(),"roomQuantity":min(req.hotel_rooms,9),"currency":"INR","bestRateOnly":"true"
                },headers=headers)
                offers_resp.raise_for_status()
                raw = offers_resp.json().get("data", [])
            normalized=[]
            for item in raw:
                hotel=item.get("hotel",{}); offers=item.get("offers",[])
                if not offers: continue
                offer=min(offers,key=lambda x:float(x.get("price",{}).get("total") or 1e18))
                price=offer.get("price",{})
                normalized.append({
                    "id":hotel.get("hotelId"),"name":hotel.get("name"),"category":hotel.get("type","hotel"),
                    "address":", ".join(filter(None,[(hotel.get("address",{}).get("lines") or [None])[0],hotel.get("address",{}).get("cityName")])),
                    "latitude":hotel.get("latitude"),"longitude":hotel.get("longitude"),"rating":hotel.get("rating"),
                    "price_total":float(price.get("total")) if price.get("total") else None,"currency":price.get("currency","INR"),
                    "price_per_night":round(float(price.get("total"))/max(req.days,1),2) if price.get("total") else None,
                    "availability":"offer_returned","provider":"Amadeus","offer_id":offer.get("id"),
                    "room_type":offer.get("room",{}).get("typeEstimated",{}).get("category"),
                    "cancellation":offer.get("policies",{}).get("cancellations"),"check_in":checkin.isoformat(),"check_out":checkout.isoformat(),
                    "booking_url":None,"data_type":"dated_hotel_offer","last_checked":"provider_response"
                })
            normalized.sort(key=lambda x:x.get("price_total") or 1e18)
            return normalized, {"provider":"Amadeus","status":"offers_returned" if normalized else "no_offers","offers_returned":len(normalized),"check_in":checkin.isoformat(),"check_out":checkout.isoformat(),"data_type":"dated_hotel_offers","message":"Rates and availability are provider responses and may change; recheck before any external booking."}
        except httpx.HTTPStatusError as exc:
            return [], {"provider":"Amadeus","status":"provider_error","http_status":exc.response.status_code,"message":exc.response.text[:500],"data_type":"hotel_offers"}
        except (httpx.HTTPError,ValueError,KeyError) as exc:
            return [], {"provider":"Amadeus","status":"unavailable","message":str(exc)[:350],"data_type":"hotel_offers"}
