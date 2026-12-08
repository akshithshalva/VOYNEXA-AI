import httpx
from ..config import settings

class AttractionProvider:
    def search(self, city: str, limit: int = 40, offset: int = 0):
        results=[]; sources=[]; errors=[]; coverage=[]; destination_area=None; geoapify_completed=False; osm_completed=False
        provider_limit=limit+1
        if settings.geoapify_api_key:
            try:
                with httpx.Client(timeout=settings.request_timeout_seconds) as c:
                    g=c.get("https://api.geoapify.com/v1/geocode/search",params={"text":city,"format":"json","limit":1,"apiKey":settings.geoapify_api_key});g.raise_for_status()
                    rows=g.json().get("results",[])
                    if rows:
                        p=rows[0]
                        try:
                            center=[float(p["lon"]),float(p["lat"])]
                            bbox=p.get("bbox") or {}
                            bounds=[[float(bbox["lon1"]),float(bbox["lat1"])],[float(bbox["lon2"]),float(bbox["lat2"])]] if isinstance(bbox,dict) and all(key in bbox for key in ("lon1","lat1","lon2","lat2")) else None
                            destination_area={"center":center,"bounds":bounds,"zoom":10.5,"provider":"Geoapify"}
                        except (KeyError,TypeError,ValueError):
                            destination_area=None
                        place_id=p.get("place_id")
                        place_filter=f"place:{place_id}" if place_id else f"circle:{p['lon']},{p['lat']},30000"
                        r=c.get("https://api.geoapify.com/v2/places",params={"categories":"tourism,entertainment,leisure.park","filter":place_filter,"limit":provider_limit,"offset":offset,"apiKey":settings.geoapify_api_key});r.raise_for_status()
                        geoapify_completed=True
                        for f in r.json().get("features",[]):
                            x=f.get("properties",{}); coords=f.get("geometry",{}).get("coordinates",[None,None])
                            raw=x.get("datasource",{}).get("raw",{})
                            details={
                                "city":x.get("city"),"state":x.get("state"),"country":x.get("country"),
                                "postcode":x.get("postcode"),"place_id":x.get("place_id"),
                                "distance_meters":x.get("distance"),
                                "phone":x.get("phone") or raw.get("phone"),
                                "email":x.get("email") or raw.get("email"),
                                "description":x.get("description") or raw.get("description"),
                            }
                            results.append(self._item(x.get("name"),x.get("categories",[]),x.get("formatted"),coords[1],coords[0],"Geoapify",x.get("website"),x.get("opening_hours") or raw.get("opening_hours"),details))
                        sources.append("Geoapify")
                        coverage.append("Geoapify destination boundary" if place_id else "30 km search radius")
            except Exception as e: errors.append(f"Geoapify: {str(e)[:150]}")
        if not geoapify_completed or not self.top_picks(results, limit=1):
            try:
                with httpx.Client(timeout=settings.request_timeout_seconds) as c:
                    g=c.get("https://geocoding-api.open-meteo.com/v1/search",params={"name":city,"count":1,"language":"en","format":"json"});g.raise_for_status(); rows=g.json().get("results",[])
                    if rows:
                        location=rows[0]
                        lat,lon=location["latitude"],location["longitude"]
                        if destination_area is None:
                            feature_code=str(location.get("feature_code") or "")
                            zoom=8.5 if feature_code=="ADM1" else 9.5 if feature_code.startswith("ADM") else 10.5
                            destination_area={"center":[float(lon),float(lat)],"bounds":None,"zoom":zoom,"provider":"Open-Meteo"}
                        request_limit=min(offset+provider_limit,601)
                        q=f'[out:json][timeout:20];(node["tourism"~"attraction|museum|viewpoint|artwork"](around:25000,{lat},{lon});way["tourism"~"attraction|museum|viewpoint"](around:25000,{lat},{lon});node["historic"](around:25000,{lat},{lon});way["historic"](around:25000,{lat},{lon});node["natural"="beach"](around:25000,{lat},{lon});way["natural"="beach"](around:25000,{lat},{lon});node["leisure"="park"](around:25000,{lat},{lon}););out center tags {request_limit};'
                        r=c.post(settings.overpass_url,data={"data":q},headers={"User-Agent":"VoynexaAI/2.0 travel planner"});r.raise_for_status()
                        for el in r.json().get("elements",[]):
                            t=el.get("tags",{}); center=el.get("center",{})
                            category=t.get("tourism") or t.get("historic") or t.get("natural") or t.get("leisure") or "attraction"
                            details={
                                "city":t.get("addr:city"),"state":t.get("addr:state"),"country":t.get("addr:country"),
                                "postcode":t.get("addr:postcode"),
                                "phone":t.get("phone") or t.get("contact:phone"),
                                "email":t.get("email") or t.get("contact:email"),
                                "description":t.get("description"),
                            }
                            results.append(self._item(t.get("name"),[category],t.get("addr:full") or t.get("addr:street"),el.get("lat",center.get("lat")),el.get("lon",center.get("lon")),"OpenStreetMap",t.get("website") or t.get("contact:website"),t.get("opening_hours"),details))
                        osm_completed=True
                        sources.append("OpenStreetMap/Overpass")
                        coverage.append("OpenStreetMap within 25 km of the geocoded center")
            except Exception as e: errors.append(f"OpenStreetMap: {str(e)[:150]}")
        seen=set(); unique=[]
        for x in results:
            key=(x.get("name","").casefold(),round(x.get("latitude") or 0,3),round(x.get("longitude") or 0,3))
            if x.get("name") and key not in seen: seen.add(key);unique.append(x)
        if osm_completed:
            unique.sort(key=lambda place: self._recommendation_score(place), reverse=True)
        if geoapify_completed and not osm_completed:
            page=unique[:limit]
            has_more=len(unique)>limit
        else:
            page=unique[offset:offset+limit]
            has_more=len(unique)>offset+limit
        return page,{"providers":sources,"status":"discovered" if page else "unavailable","count":len(page),"offset":offset,"limit":limit,"coverage":coverage,"destination_area":destination_area,"data_type":"place_discovery","errors":errors,"message":"Provider coverage varies by destination. Results are not an exhaustive world directory or popularity ranking; verify opening hours, admission and access with the venue."}

    @staticmethod
    def _item(name,categories,address,lat,lon,provider,website,hours,details=None):
        cats=categories if isinstance(categories,list) else [categories]
        place={"id":f"{provider}-{name}-{lat}","name":name or "Unnamed place","category":str(cats[-1] if cats else "attraction").split(".")[-1],"categories":cats,"address":address or "","latitude":lat,"longitude":lon,"provider":provider,"website":website,"opening_hours":hours,"availability":"not_provided","data_type":"place_discovery"}
        place.update({key:value for key,value in (details or {}).items() if value is not None})
        return place

    @staticmethod
    def _recommendation_score(place):
        strong_categories={"attraction","museum","viewpoint","historic","heritage","beach","waterfall","monument","temple","castle","nature_reserve","national_park"}
        supporting_categories={"park","artwork","statue","garden","church","memorial"}
        name=(place.get("name") or "").casefold()
        if not name or "roundabout" in name or name=="unnamed place":
            return 0
        categories={str(value).casefold().split(".")[-1] for value in place.get("categories",[])}
        categories.add(str(place.get("category") or "").casefold().split(".")[-1])
        if categories & strong_categories:
            return 2
        if categories & supporting_categories:
            return 1
        return 0

    @staticmethod
    def top_picks(places, limit=8):
        picks=[
            (AttractionProvider._recommendation_score(place),place)
            for place in places
        ]
        picks=[(score,place) for score,place in picks if score]
        picks.sort(key=lambda item:item[0],reverse=True)
        return [
            {
                **place,
                "recommendation_reason":(
                    "Recommended from attraction, culture, or nature categories"
                    if score == 2 else "Recommended from public-interest place categories"
                ),
            }
            for score,place in picks[:limit]
        ]

    def route(self, places):
        points=[p for p in places if p.get("latitude") is not None and p.get("longitude") is not None][:10]
        if len(points)<2: return {"status":"insufficient_coordinates","geometry":[],"distance_km":None,"duration_minutes":None,"provider":"OSRM"}
        coords=";".join(f"{p['longitude']},{p['latitude']}" for p in points)
        try:
            with httpx.Client(timeout=settings.request_timeout_seconds) as c:
                r=c.get(f"https://router.project-osrm.org/route/v1/driving/{coords}",params={"overview":"full","geometries":"geojson","steps":"false"},headers={"User-Agent":"VoynexaAI/2.0"});r.raise_for_status(); route=r.json().get("routes",[])[0]
            return {"status":"routed","geometry":[[lat,lon] for lon,lat in route["geometry"]["coordinates"]],"distance_km":round(route["distance"]/1000,1),"duration_minutes":round(route["duration"]/60),"provider":"OSRM","profile":"driving"}
        except Exception as e: return {"status":"unavailable","geometry":[],"distance_km":None,"duration_minutes":None,"provider":"OSRM","message":str(e)[:180]}
