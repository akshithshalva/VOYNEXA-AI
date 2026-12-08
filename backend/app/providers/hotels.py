import httpx
from ..config import settings

class HotelDiscoveryProvider:
    """Aggregates real accommodation place records, not room inventory or rates."""
    def search(self, city: str, limit: int = 15):
        results, sources, errors = [], [], []
        if settings.geoapify_api_key:
            try:
                with httpx.Client(timeout=settings.request_timeout_seconds) as client:
                    geo = client.get("https://api.geoapify.com/v1/geocode/search", params={"text":city,"format":"json","limit":1,"apiKey":settings.geoapify_api_key})
                    geo.raise_for_status(); rows = geo.json().get("results", [])
                    if rows:
                        loc = rows[0]
                        places = client.get("https://api.geoapify.com/v2/places", params={"categories":"accommodation.hotel,accommodation.hostel,accommodation.guest_house,accommodation.apartment","filter":f"circle:{loc['lon']},{loc['lat']},12000","limit":limit,"apiKey":settings.geoapify_api_key})
                        places.raise_for_status()
                        for f in places.json().get("features", []):
                            props=f.get("properties", {})
                            results.append(self._record(props,"Geoapify"))
                        sources.append("Geoapify")
            except (httpx.HTTPError, KeyError, ValueError) as exc:
                errors.append(f"Geoapify: {str(exc)[:180]}")
        # OpenStreetMap Overpass is the no-key discovery fallback.
        try:
            with httpx.Client(timeout=settings.request_timeout_seconds) as client:
                geo = client.get("https://geocoding-api.open-meteo.com/v1/search", params={"name":city,"count":1,"language":"en","format":"json"})
                geo.raise_for_status(); rows=geo.json().get("results", [])
                if rows:
                    lat, lon = rows[0]["latitude"], rows[0]["longitude"]
                    query=(f'[out:json][timeout:20];(node["tourism"~"hotel|hostel|guest_house|apartment"](around:12000,{lat},{lon});way["tourism"~"hotel|hostel|guest_house|apartment"](around:12000,{lat},{lon});relation["tourism"~"hotel|hostel|guest_house|apartment"](around:12000,{lat},{lon}););out center tags {limit};')
                    osm=client.post(settings.overpass_url,data={"data":query},headers={"User-Agent":"VoynexaAI/1.0 (travel research demo)"})
                    osm.raise_for_status()
                    for el in osm.json().get("elements",[]):
                        tags=el.get("tags",{}); center=el.get("center",{})
                        props={"name":tags.get("name"),"street":tags.get("addr:street"),"city":tags.get("addr:city",city),"lat":el.get("lat",center.get("lat")),"lon":el.get("lon",center.get("lon")),"categories":[tags.get("tourism","accommodation")],"website":tags.get("website"),"phone":tags.get("phone"),"osm_type":el.get("type"),"osm_id":el.get("id")}
                        results.append(self._record(props,"OpenStreetMap"))
                    sources.append("OpenStreetMap/Overpass")
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            errors.append(f"OpenStreetMap: {str(exc)[:180]}")
        dedup={}
        for item in results:
            key=(item.get("name") or "").casefold(), round(item.get("latitude") or 0,3), round(item.get("longitude") or 0,3)
            if item.get("name"): dedup.setdefault(key,item)
        items=list(dedup.values())[:limit]
        return items,{"providers":sources,"status":"discovered" if items else "unavailable","properties_returned":len(items),"errors":errors,"data_type":"property_discovery_only","message":"These are real accommodation place listings. Free discovery sources do not provide verified room availability, rates, or booking inventory."}

    @staticmethod
    def _record(p, source):
        cats=p.get("categories") or []
        return {"id":str(p.get("place_id") or f"{source}-{p.get('osm_id') or p.get('name')}"),"name":p.get("name") or "Unnamed accommodation","category":(cats[-1] if cats else "accommodation").split(".")[-1].replace("_"," ").title(),"area":p.get("suburb") or p.get("district") or p.get("city") or "","address":p.get("formatted") or p.get("street") or "","latitude":p.get("lat") or p.get("lat"),"longitude":p.get("lon"),"website":p.get("website"),"phone":p.get("phone"),"provider":source,"price_per_night":None,"availability":"not_provided","rating":p.get("rating")}
