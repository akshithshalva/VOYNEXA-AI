import json
from datetime import date, datetime, timedelta
from types import SimpleNamespace

from app.schemas import TripRequest
from app.schemas import ChatRequest
from app.ml.price_model import FlightPriceModel
from app.agents.travel_agents import ItineraryAgent, BudgetAgent
from app.providers.duffel import DuffelProvider
from app.providers.attractions import AttractionProvider
from app.orchestrator import TravelOrchestrator
from app.database import init_db
from app.config import Settings
from app.providers.gemini import GeminiProvider

init_db()

def test_orchestrator_graph_compiles():
    orchestrator=TravelOrchestrator(FlightPriceModel())
    assert orchestrator.graph is not None

def test_itinerary_route_stops_follow_named_itinerary_order():
    attractions=[
        {"name":"Unlisted lookout","latitude":15.5,"longitude":73.7},
        {"name":"Baga Beach","latitude":15.56,"longitude":73.75},
        {"name":"Candolim Beach","latitude":15.52,"longitude":73.76},
    ]
    itinerary=[
        {"activities":[{"title":"Candolim Beach","place_name":"Candolim Beach"},{"title":"Lunch","place_name":None}]},
        {"activities":[{"title":"Baga Beach","place_name":"Baga Beach"}]},
    ]

    stops=TravelOrchestrator._route_stops(itinerary,attractions)

    assert [place["name"] for place in stops]==["Candolim Beach","Baga Beach"]

def test_itinerary_agent_routes_only_mapped_itinerary_stops(monkeypatch):
    orchestrator=TravelOrchestrator(FlightPriceModel())
    attractions=[
        {"name":"Unlisted lookout","latitude":15.5,"longitude":73.7},
        {"name":"Candolim Beach","latitude":15.52,"longitude":73.76},
    ]
    itinerary=[{"activities":[{"title":"Candolim Beach","place_name":"Candolim Beach"}]}]
    routed=[]
    monkeypatch.setattr(orchestrator.itinerary,"run",lambda *_args:(itinerary,{"source":"test"}))
    monkeypatch.setattr(orchestrator.attractions,"route",lambda places:routed.extend(places) or {"status":"routed","geometry":[]})

    result=orchestrator._itinerary({"req":request(),"attractions":attractions})

    assert [place["name"] for place in routed]==["Candolim Beach"]
    assert result["route"]["itinerary_stops"]==["Candolim Beach"]
    assert result["events"][0]["details"]["route_stops"]==1

def test_orchestrator_runs_independent_agents_and_keeps_stream_events(monkeypatch):
    import app.orchestrator as workflow
    from threading import Barrier

    orchestrator=TravelOrchestrator(FlightPriceModel())
    concurrent_start=Barrier(3)
    def fake_flight(*_args):
        concurrent_start.wait(timeout=5)
        return [],{"status":"empty"},{}
    def fake_hotel(*_args):
        concurrent_start.wait(timeout=5)
        return [],{"status":"empty"}
    def fake_discovery(*_args):
        concurrent_start.wait(timeout=5)
        return [],{"status":"empty"}
    monkeypatch.setattr(orchestrator.flight,"run",fake_flight)
    monkeypatch.setattr(orchestrator.hotel,"run",fake_hotel)
    monkeypatch.setattr(orchestrator.attractions,"search",fake_discovery)
    monkeypatch.setattr(orchestrator.attractions,"route",lambda *_args:{"status":"unavailable"})
    monkeypatch.setattr(orchestrator.itinerary,"run",lambda *_args:([],{"source":"test"}))
    monkeypatch.setattr(orchestrator.budget,"run",lambda *_args:{"budget_status":"incomplete"})
    monkeypatch.setattr(orchestrator.recommendation,"run",lambda *_args:[])
    monkeypatch.setattr(orchestrator.reviewer,"run",lambda *_args:{"approved":True})
    monkeypatch.setattr(workflow,"save_fares",lambda *_args:None)

    result=orchestrator.plan(request())
    expected={
        "LangGraph Orchestrator",
        "Flight Agent",
        "Hotel Agent",
        "Destination Agent",
        "Itinerary Agent",
        "Budget Agent",
        "Recommendation Agent",
        "Reviewer Agent",
    }

    assert {event["agent"] for event in result["agent_events"]}==expected
    streamed=list(orchestrator.plan_stream(request()))
    assert {item["event"]["agent"] for item in streamed if item["type"]=="agent_event"}==expected-{"LangGraph Orchestrator"}
    assert streamed[-1]["type"]=="complete"

def request():
    return TripRequest(request="Plan a short trip for me", origin="Hyderabad", destination="Goa", departure_date=date.today()+timedelta(days=40), days=3, travelers=2, budget=25000)

def test_trip_request_validation():
    req=request(); assert req.days==3 and req.origin=="Hyderabad"

def test_explore_endpoint_separates_curated_highlights_from_provider_places(monkeypatch):
    import app.main as main

    class FakeAttractionProvider:
        def search(self,destination,limit,offset):
            assert destination=="Goa"
            assert limit==12
            assert offset==0
            return [{"name":"Provider Place","provider":"Geoapify"}],{
                "status":"discovered",
                "providers":["Geoapify"],
                "errors":[],
            }

    monkeypatch.setattr(main,"AttractionProvider",FakeAttractionProvider)
    result=main.explore_destination("Goa",12,0)
    assert result["status"]=="ready"
    assert result["places"]==[{"name":"Provider Place","provider":"Geoapify"}]
    assert result["highlights"][0]["name"]=="Candolim Beach"
    assert result["highlights"][0]["data_type"]=="general_suggestion"
    assert result["provider"]["providers"]==["Geoapify"]
    assert result["top_picks"][0]["name"]=="Candolim Beach"

def test_explore_endpoint_recommends_curated_paris_landmarks(monkeypatch):
    import app.main as main

    class FakeAttractionProvider:
        def search(self,destination,limit,offset):
            return [{"name":"Provider Sculpture","provider":"Geoapify"}],{
                "status":"discovered",
                "providers":["Geoapify"],
                "errors":[],
            }

    monkeypatch.setattr(main,"AttractionProvider",FakeAttractionProvider)
    result=main.explore_destination("Paris, France",12,0)

    assert [place["name"] for place in result["top_picks"]][:3]==[
        "Eiffel Tower","Louvre Museum","Notre-Dame Cathedral"
    ]
    assert all(place["data_type"]=="general_suggestion" for place in result["top_picks"])
    assert result["places"]==[{"name":"Provider Sculpture","provider":"Geoapify"}]
    assert result["recommendation_basis"]=="Curated destination highlights"

def test_explore_endpoint_recommends_gokarna_beaches(monkeypatch):
    import app.main as main

    class FakeAttractionProvider:
        def search(self,destination,limit,offset):
            return [],{"status":"unavailable","providers":[],"errors":[]}

    monkeypatch.setattr(main,"AttractionProvider",FakeAttractionProvider)
    result=main.explore_destination("Gokarna",12,0)
    names={place["name"] for place in result["top_picks"]}

    assert {"Gokarna Main Beach","Kudle Beach","Om Beach","Half Moon Beach","Paradise Beach"}.issubset(names)
    assert result["status"]=="ready"
    assert all(place["data_type"]=="general_suggestion" for place in result["top_picks"])

def test_explore_endpoint_recommends_manali_highlights(monkeypatch):
    import app.main as main

    class FakeAttractionProvider:
        def search(self,destination,limit,offset):
            return [],{"status":"unavailable","providers":[],"errors":[]}

    monkeypatch.setattr(main,"AttractionProvider",FakeAttractionProvider)
    result=main.explore_destination("Manali, Himachal Pradesh",12,0)
    names={place["name"] for place in result["top_picks"]}

    assert {"Hidimba Devi Temple","Manu Temple","Solang Valley","Jogini Falls","Naggar Castle"}.issubset(names)
    assert result["status"]=="ready"
    assert all(place["data_type"]=="general_suggestion" for place in result["top_picks"])

def test_destination_search_suggests_india_and_international_places():
    from app.destination_highlights import search_destinations

    destinations=search_destinations("",limit=30)
    india=search_destinations("India",limit=30)
    tokyo=search_destinations("tokyo",limit=5)

    assert len(destinations)>=30
    assert any(item["destination"]=="Jaipur, India" for item in india)
    assert any(item["destination"]=="Gokarna, India" for item in india)
    assert tokyo[0]["destination"]=="Tokyo, Japan"
    assert "Senso-ji Temple" in tokyo[0]["highlights"]

def test_destination_api_returns_search_suggestions():
    import app.main as main

    result=main.destinations("new york",10)

    assert result["items"][0]["destination"]=="New York, United States"
    assert "Statue of Liberty" in result["items"][0]["highlights"]

def test_explore_endpoint_returns_pagination_and_category_ranked_picks(monkeypatch):
    import app.main as main

    class FakeAttractionProvider:
        def search(self,destination,limit,offset):
            assert (destination,limit,offset)==("Testville",2,4)
            return [
                {"id":"museum","name":"City Museum","category":"museum","categories":["tourism.attraction.museum"]},
                {"id":"cafe","name":"Cafe","category":"restaurant","categories":["catering.restaurant"]},
            ],{"providers":["Geoapify"],"has_more":True,"errors":[]}

        top_picks=staticmethod(AttractionProvider.top_picks)

    monkeypatch.setattr(main,"AttractionProvider",FakeAttractionProvider)
    result=main.explore_destination("Testville",2,4)
    assert result["next_offset"]==6
    assert result["has_more"] is True
    assert [place["name"] for place in result["top_picks"]]==["City Museum"]

def test_attraction_provider_uses_boundary_filter_and_offset(monkeypatch):
    import app.providers.attractions as attractions

    class FakeResponse:
        def __init__(self,payload): self.payload=payload
        def raise_for_status(self): pass
        def json(self): return self.payload

    class FakeClient:
        place_params=None
        def __init__(self,timeout): pass
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def get(self,url,params):
            if url.endswith("/geocode/search"):
                return FakeResponse({"results":[{"place_id":"city-boundary","lat":48.85,"lon":2.35,"bbox":{"lon1":2.2,"lat1":48.75,"lon2":2.45,"lat2":48.95}}]})
            type(self).place_params=params
            return FakeResponse({"features":[{
                "properties":{
                    "name":"City Museum",
                    "categories":["tourism.attraction","tourism.attraction.museum"],
                    "formatted":"City Museum, Paris, France",
                    "city":"Paris",
                    "country":"France",
                    "distance":250,
                    "place_id":"museum-place-id",
                    "phone":"+33123456789",
                    "datasource":{"raw":{"opening_hours":"Mo-Su 09:00-18:00"}},
                },
                "geometry":{"coordinates":[2.35,48.85]},
            }]})

    monkeypatch.setattr(attractions,"settings",SimpleNamespace(
        geoapify_api_key="test-key",
        request_timeout_seconds=10,
        overpass_url="https://overpass.test",
    ))
    monkeypatch.setattr(attractions.httpx,"Client",FakeClient)
    places,meta=AttractionProvider().search("Paris",limit=10,offset=20)

    assert FakeClient.place_params["categories"]=="tourism,entertainment,leisure.park"
    assert FakeClient.place_params["filter"]=="place:city-boundary"
    assert FakeClient.place_params["offset"]==20
    assert FakeClient.place_params["limit"]==11
    assert places[0]["opening_hours"]=="Mo-Su 09:00-18:00"
    assert places[0]["phone"]=="+33123456789"
    assert places[0]["latitude"]==48.85 and places[0]["longitude"]==2.35
    assert meta["coverage"]==["Geoapify destination boundary"]
    assert meta["destination_area"]=={"center":[2.35,48.85],"bounds":[[2.2,48.75],[2.45,48.95]],"zoom":10.5,"provider":"Geoapify"}

def test_attraction_provider_returns_geocoded_area_without_geoapify(monkeypatch):
    import app.providers.attractions as attractions

    class FakeResponse:
        def __init__(self,payload): self.payload=payload
        def raise_for_status(self): pass
        def json(self): return self.payload

    class FakeClient:
        def __init__(self,timeout): pass
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def get(self,url,params):
            return FakeResponse({"results":[{"latitude":35.6762,"longitude":139.6503,"feature_code":"PPLC"}]})
        def post(self,url,data,headers):
            return FakeResponse({"elements":[{"type":"node","lat":35.68,"lon":139.65,"tags":{"name":"City Museum","tourism":"museum"}}]})

    monkeypatch.setattr(attractions,"settings",SimpleNamespace(
        geoapify_api_key="",
        request_timeout_seconds=10,
        overpass_url="https://overpass.test",
    ))
    monkeypatch.setattr(attractions.httpx,"Client",FakeClient)
    _,meta=AttractionProvider().search("Tokyo",limit=10,offset=0)

    assert meta["destination_area"]=={"center":[139.6503,35.6762],"bounds":None,"zoom":10.5,"provider":"Open-Meteo"}

def test_attraction_provider_backfills_and_prioritizes_sights_over_restaurants(monkeypatch):
    import app.providers.attractions as attractions

    class FakeResponse:
        def __init__(self,payload): self.payload=payload
        def raise_for_status(self): pass
        def json(self): return self.payload

    class FakeClient:
        def __init__(self,timeout): pass
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def get(self,url,params):
            if url.endswith("/geocode/search"):
                return FakeResponse({"results":[{"place_id":"paris-boundary","lat":48.85,"lon":2.35}]})
            if url.endswith("/v2/places"):
                return FakeResponse({"features":[
                    {"properties":{"name":"Cafe Central","categories":["catering.restaurant"]},"geometry":{"coordinates":[2.36,48.86]}},
                    {"properties":{"name":"Bistro Paris","categories":["catering.restaurant"]},"geometry":{"coordinates":[2.37,48.87]}},
                ]})
            return FakeResponse({"results":[{"latitude":48.85,"longitude":2.35}]})
        def post(self,url,data,headers):
            assert "around:25000,48.85,2.35" in data["data"]
            return FakeResponse({"elements":[
                {"type":"node","lat":48.86,"lon":2.34,"tags":{"name":"City Museum","tourism":"museum"}},
                {"type":"node","lat":48.87,"lon":2.33,"tags":{"name":"Historic Monument","historic":"monument"}},
                {"type":"node","lat":48.88,"lon":2.32,"tags":{"name":"Cafe Overpass","amenity":"cafe"}},
            ]})

    monkeypatch.setattr(attractions,"settings",SimpleNamespace(
        geoapify_api_key="test-key",
        request_timeout_seconds=10,
        overpass_url="https://overpass.test",
    ))
    monkeypatch.setattr(attractions.httpx,"Client",FakeClient)
    places,meta=AttractionProvider().search("Paris",limit=2,offset=0)

    assert [place["name"] for place in places]==["City Museum","Historic Monument"]
    assert [place["name"] for place in AttractionProvider.top_picks(places)]==["City Museum","Historic Monument"]
    assert meta["providers"]==["Geoapify","OpenStreetMap/Overpass"]

def test_top_picks_exclude_food_and_roundabouts():
    places=[
        {"name":"City Museum","category":"museum","categories":["tourism.attraction.museum"]},
        {"name":"Cafe Central","category":"restaurant","categories":["catering.restaurant"]},
        {"name":"Central Roundabout","category":"statue","categories":["tourism.attraction.statue"]},
    ]
    picks=AttractionProvider.top_picks(places)
    assert [place["name"] for place in picks]==["City Museum"]

def test_price_model_withholds_forecast_without_observations():
    result=FlightPriceModel().predict("route-that-does-not-exist","nowhere",date.today()+timedelta(days=30),1)
    assert result["status"]=="collecting_data" and result["predicted_price"] is None

def test_fallback_itinerary_uses_only_named_top_picks(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider=None))
    req=request().model_copy(update={"destination":"Chennai"})
    plan,meta=ItineraryAgent().run(req,[])
    assert len(plan)==3
    assert all(day["activities"]==[] for day in plan)
    assert all("No additional named top-pick" in day["notes"] for day in plan)
    assert meta["status"]=="fallback"


def test_fallback_itinerary_filters_unwanted_places_and_never_repeats(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider=None))
    req=request().model_copy(update={"destination":"Chennai","days":2})
    plan,meta=ItineraryAgent().run(req,[
        {"name":"Kapaleeshwarar Temple","category":"temple","address":"Mylapore"},
        {"name":"Government Museum Chennai","category":"museum","address":"Egmore"},
        {"name":"Central Roundabout","category":"temple"},
        {"name":"Unnamed place","category":"viewpoint"},
    ])
    names=[activity["place_name"] for day in plan for activity in day["activities"]]

    assert names==["Kapaleeshwarar Temple","Government Museum Chennai"]
    assert len(names)==len(set(names))
    assert meta["places_supplied"]==2


def test_goa_itinerary_prioritizes_named_beaches_for_selected_days():
    req=request().model_copy(update={"days":5})
    plan,meta=ItineraryAgent().run(req,[{"name":"Dr. B. R. Ambedkar Roundabout"}])
    named_places=[activity["place_name"] for day in plan for activity in day["activities"] if activity.get("place_name")]
    assert len(plan)==req.days
    assert set(named_places)=={"Candolim Beach","Calangute Beach","Baga Beach","Anjuna Beach","Vagator Beach","Colva Beach","Benaulim Beach","Agonda Beach","Palolem Beach"}
    assert len(named_places)==len(set(named_places))
    assert plan[-1]["activities"][-1]["title"]=="Return journey"
    assert all("One nearby beach stop" not in activity["title"] for day in plan for activity in day["activities"])
    assert "Dr. B. R. Ambedkar Roundabout" not in named_places
    assert meta["source"]=="Curated Goa beach highlights"
    assert meta["provider_verified"] is False
    assert meta["highlights_scheduled"]==meta["highlights_total"]==9
    assert meta["coverage_complete"] is True

def test_goa_itinerary_day_count_matches_selected_duration():
    for days in (1,2,3,4,5,7,30):
        req=request().model_copy(update={"days":days})
        plan,_=ItineraryAgent().run(req,[])
        assert len(plan)==days
        assert [day["day"] for day in plan]==list(range(1,days+1))

def test_gokarna_itinerary_uses_named_beaches_not_unrelated_discoveries(monkeypatch):
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider="openai"))
    req=request().model_copy(update={"destination":"GOKARNA","days":5})
    plan,meta=ItineraryAgent().run(req,[
        {"name":"Chariot","category":"attraction"},
        {"name":"Lake","category":"viewpoint"},
        {"name":"Unnamed place","category":"viewpoint"},
    ])
    names={
        activity["place_name"]
        for day in plan
        for activity in day["activities"]
        if activity.get("place_name")
    }

    assert len(plan)==req.days
    assert {"Gokarna Main Beach","Kudle Beach","Om Beach","Half Moon Beach","Paradise Beach","Mahabaleshwar Temple"}.issubset(names)
    assert not names.intersection({"Chariot","Lake","Unnamed place"})
    assert len(names)==sum(len(day["activities"]) for day in plan)==6
    assert meta["source"]=="Curated Gokarna beach highlights"
    assert meta["provider_verified"] is False
    assert meta["coverage_complete"] is True
    for days in (1,2,7):
        extended_plan,_=ItineraryAgent().run(req.model_copy(update={"days":days}),[])
        assert len(extended_plan)==days
        scheduled=[
            activity["place_name"]
            for day in extended_plan
            for activity in day["activities"]
            if activity.get("place_name")
        ]
        assert len(scheduled)==len(set(scheduled))
        assert all(len(day["activities"])<=3 for day in extended_plan)

def test_manali_itinerary_uses_signature_places_not_trail_records(monkeypatch):
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider="openai"))
    req=request().model_copy(update={"destination":"MANALI","days":5})
    plan,meta=ItineraryAgent().run(req,[
        {"name":"Manali viewpoint","category":"viewpoint"},
        {"name":"Scenic meadow","category":"viewpoint"},
        {"name":"Unnamed place","category":"viewpoint"},
    ])
    names={
        activity["place_name"]
        for day in plan
        for activity in day["activities"]
        if activity.get("place_name")
    }

    assert len(plan)==req.days
    assert {"Hidimba Devi Temple","Manu Temple","Solang Valley","Jogini Falls","Naggar Castle","Mall Road","Old Manali","Van Vihar National Park","Vashisht Hot Springs"}.issubset(names)
    assert not names.intersection({"Manali viewpoint","Scenic meadow","Unnamed place"})
    assert len(names)==sum(len(day["activities"]) for day in plan)==9
    assert meta["source"]=="Curated Manali destination highlights"
    assert meta["provider_verified"] is False
    assert meta["coverage_complete"] is True

def test_agra_itinerary_has_named_sights_throughout_five_days(monkeypatch):
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider=None))
    req=request().model_copy(update={"destination":"Agra, India","days":5})
    plan,meta=ItineraryAgent().run(req,[])

    assert len(plan)==5
    assert all(len(day["activities"])==3 for day in plan)
    assert all(all(activity.get("place_name") for activity in day["activities"]) for day in plan)
    assert any("Fatehpur Sikri" in day["notes"] for day in plan)
    assert meta["source"]=="Curated Agra heritage highlights"
    named=[activity["place_name"] for day in plan for activity in day["activities"]]
    assert len(named)==len(set(named))==15
    assert meta["highlights_scheduled"]==meta["highlights_total"]==15
    assert meta["coverage_complete"] is True

def test_curated_jaipur_itinerary_uses_known_highlights(monkeypatch):
    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(selected_ai_provider="gemini"))
    req=request().model_copy(update={"destination":"Jaipur, India","days":3})
    plan,meta=ItineraryAgent().run(req,[])
    names={
        activity["place_name"]
        for day in plan
        for activity in day["activities"]
        if activity.get("place_name")
    }

    assert len(plan)==3
    assert {"Amber Fort","Hawa Mahal","City Palace","Jantar Mantar","Nahargarh Fort"}.issubset(names)
    assert meta["source"]=="Curated destination highlights"
    assert meta["provider_verified"] is False
    assert meta["highlights_scheduled"]==meta["highlights_total"]==8
    assert meta["coverage_complete"] is True
    assert all("Flexible time" not in activity["title"] for day in plan for activity in day["activities"])


def test_short_trip_reports_curated_highlights_that_do_not_fit():
    req=request().model_copy(update={"destination":"Agra, India","days":2})
    plan,meta=ItineraryAgent().run(req,[])
    named=[activity["place_name"] for day in plan for activity in day["activities"]]

    assert len(plan)==2
    assert len(named)==6
    assert len(named)==len(set(named))
    assert meta["highlights_scheduled"]==6
    assert meta["highlights_total"]==15
    assert meta["coverage_complete"] is False
    assert meta["highlights_not_scheduled"]

def test_auto_ai_provider_prefers_gemini_then_openai():
    gemini=Settings(_env_file=None,gemini_api_key="gemini-test-key",openai_api_key="openai-test-key")
    openai=Settings(_env_file=None,gemini_api_key=None,openai_api_key="openai-test-key")
    assert gemini.selected_ai_provider=="gemini"
    assert openai.selected_ai_provider=="openai"

def test_chat_uses_selected_gemini_provider(monkeypatch):
    import app.main as main

    class FakeGeminiProvider:
        def __init__(self,*args): pass
        def generate_json(self,system_instruction,prompt,**kwargs):
            assert "never call it an estimate or say it is subject to change" in system_instruction
            assert "Never invent named cafes, restaurants or other businesses" in system_instruction
            assert "Format replies with Markdown" in system_instruction
            assert "Baga Beach" in prompt
            assert "2026-12-10" in prompt
            return json.dumps({"reply":"Hello from Gemini","itinerary":None})

    monkeypatch.setattr(main,"get_trip",lambda _trip_id,_user_id="local":{
        "request":"Plan a Goa trip",
        "origin":"Hyderabad",
        "destination":"Goa",
        "days":5,
        "result":{
            "parsed_request":{"departure_date":"2026-12-10","days":5},
            "itinerary":[],
            "attractions":[{"name":"Baga Beach"}],
        },
    })
    monkeypatch.setattr(main,"settings",SimpleNamespace(
        selected_ai_provider="gemini",
        gemini_api_key="gemini-test-key",
        gemini_model="gemini-3.8-flash",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr(main,"GeminiProvider",FakeGeminiProvider)
    response=main.travel_chat(ChatRequest(message="Recommend beaches for my trip",trip_id=1),{"sub":"local","email":"local@tripmind.invalid","name":"Local"})
    assert response["source"]=="Gemini"
    assert response["reply"]=="Hello from Gemini"

def test_itinerary_agent_uses_selected_gemini_provider(monkeypatch):
    class FakeGeminiProvider:
        def __init__(self,*args): pass
        def generate_json(self,*args,**kwargs):
            return json.dumps({"days":[{"day":1},{"day":2},{"day":3}]})

    monkeypatch.setattr("app.agents.travel_agents.settings",SimpleNamespace(
        selected_ai_provider="gemini",
        gemini_api_key="gemini-test-key",
        gemini_model="gemini-3.8-flash",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr("app.agents.travel_agents.GeminiProvider",FakeGeminiProvider)
    req=request().model_copy(update={"destination":"Chennai"})
    plan,meta=ItineraryAgent().run(req,[])
    assert len(plan)==3
    assert meta["source"]=="Gemini + discovered attractions"

def test_goa_beach_chat_replaces_unnamed_model_places(monkeypatch):
    import app.main as main

    class FakeGeminiProvider:
        def __init__(self,*args): pass
        def generate_json(self,*args,**kwargs):
            return json.dumps({
                "reply":"Updated.",
                "itinerary":[{"day":day,"activities":[{"place_name":"Unnamed place"}]} for day in range(1,6)],
            })

    saved_trip={
        "request":"Plan a Goa trip",
        "origin":"Hyderabad",
        "destination":"Goa",
        "days":5,
        "result":{"parsed_request":{"departure_date":"2027-01-01"},"itinerary":[]},
    }
    monkeypatch.setattr(main,"get_trip",lambda _trip_id,_user_id="local":saved_trip)
    monkeypatch.setattr(main,"update_trip_result",lambda *_args:None)
    monkeypatch.setattr(main,"settings",SimpleNamespace(
        selected_ai_provider="gemini",
        gemini_api_key="gemini-test-key",
        gemini_model="gemini-3.8-flash",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr(main,"GeminiProvider",FakeGeminiProvider)

    response=main.travel_chat(ChatRequest(message="Please cover more beaches in Goa",trip_id=1),{"sub":"local","email":"local@tripmind.invalid","name":"Local"})
    places=[
        activity["place_name"]
        for day in response["updated_result"]["itinerary"]
        for activity in day["activities"]
        if activity.get("place_name")
    ]
    assert response["trip_updated"] is True
    assert "Calangute Beach" in places
    assert "Unnamed place" not in places
    assert "Colva Beach" in response["reply"]

def test_gokarna_beach_chat_replaces_unnamed_model_places(monkeypatch):
    import app.main as main

    class FakeGeminiProvider:
        def __init__(self,*args): pass
        def generate_json(self,*args,**kwargs):
            return json.dumps({
                "reply":"Updated.",
                "itinerary":[{"day":day,"activities":[{"place_name":"Unnamed place"}]} for day in range(1,6)],
            })

    saved_trip={
        "request":"Plan a Gokarna trip",
        "origin":"Hyderabad",
        "destination":"Gokarna",
        "days":5,
        "result":{"parsed_request":{"departure_date":"2027-01-01"},"itinerary":[]},
    }
    monkeypatch.setattr(main,"get_trip",lambda _trip_id,_user_id="local":saved_trip)
    monkeypatch.setattr(main,"update_trip_result",lambda *_args:None)
    monkeypatch.setattr(main,"settings",SimpleNamespace(
        selected_ai_provider="gemini",
        gemini_api_key="gemini-test-key",
        gemini_model="gemini-3.8-flash",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr(main,"GeminiProvider",FakeGeminiProvider)

    response=main.travel_chat(ChatRequest(message="Please cover more beaches in Gokarna",trip_id=1),{"sub":"local","email":"local@tripmind.invalid","name":"Local"})
    places=[
        activity["place_name"]
        for day in response["updated_result"]["itinerary"]
        for activity in day["activities"]
        if activity.get("place_name")
    ]
    assert response["trip_updated"] is True
    assert {"Kudle Beach","Om Beach","Paradise Beach"}.issubset(set(places))
    assert "Unnamed place" not in places
    assert response["updated_result"]["itinerary_source"]["source"]=="Curated Gokarna beach highlights (conversational revision)"

def test_gemini_provider_sends_json_generation_request(monkeypatch):
    class FakeResponse:
        status_code=200
        def raise_for_status(self): pass
        def json(self):
            return {"candidates":[{"content":{"parts":[{"text":"{\"reply\":\"hello\"}"}]}}]}

    class FakeClient:
        def __init__(self,timeout):
            assert timeout.read>=60
            self.timeout=timeout
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def post(self,url,headers,json):
            assert url.endswith("/models/gemini-3.8-flash:generateContent")
            assert headers=={"x-goog-api-key":"gemini-test-key"}
            assert json["generationConfig"]["responseMimeType"]=="application/json"
            return FakeResponse()

    monkeypatch.setattr("app.providers.gemini.httpx.Client",FakeClient)
    provider=GeminiProvider("gemini-test-key","gemini-3.8-flash",10)
    assert provider.generate_json("system","prompt")=="{\"reply\":\"hello\"}"

def test_gemini_provider_retries_temporary_503(monkeypatch):
    class FakeResponse:
        def __init__(self,status_code):
            self.status_code=status_code
        def raise_for_status(self): raise AssertionError("Unexpected HTTP error")
        def json(self):
            return {"candidates":[{"content":{"parts":[{"text":"{\"reply\":\"recovered\"}"}]}}]}

    class FakeClient:
        def __init__(self,timeout): self.responses=iter([FakeResponse(503),FakeResponse(200)])
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def post(self,*args,**kwargs): return next(self.responses)

    delays=[]
    monkeypatch.setattr("app.providers.gemini.httpx.Client",FakeClient)
    monkeypatch.setattr("app.providers.gemini.time.sleep",delays.append)
    provider=GeminiProvider("gemini-test-key","gemini-3.8-flash",10)
    assert provider.generate_json("system","prompt")=="{\"reply\":\"recovered\"}"
    assert delays==[0.5]

def test_budget_excludes_sandbox_and_unquoted_hotel_cost():
    req=request(); fake=[{"price":1000,"currency":"INR","live_mode":False}]
    result=BudgetAgent().run(req,fake,[])
    assert result["flight"] is None and result["hotel"] is None
    assert result["budget_status"]=="incomplete"

def test_duffel_airport_mapping():
    assert DuffelProvider._airport_code("Hyderabad")=="HYD"
    assert DuffelProvider._airport_code("BOM")=="BOM"
    assert DuffelProvider._airport_code("Agra, India")=="AGR"
    assert DuffelProvider._airport_code("Jaipur, India")=="JAI"
    assert DuffelProvider._airport_candidates("Agra, India")==["AGR","DEL"]

def test_duffel_search_falls_back_to_delhi_for_agra_when_no_agra_offers(monkeypatch):
    import app.providers.duffel as duffel

    class FakeResponse:
        status_code=200
        def __init__(self,destination):
            self.destination=destination
        def raise_for_status(self): pass
        def json(self):
            return {"data":{"offers":[],"live_mode":False,"searched":self.destination}}

    class FakeClient:
        searched=[]
        def __init__(self,timeout): pass
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def post(self,url,headers,json):
            destination=json["data"]["slices"][0]["destination"]
            type(self).searched.append(destination)
            return FakeResponse(destination)

    monkeypatch.setattr(duffel,"settings",SimpleNamespace(
        duffel_configured=True,
        duffel_access_token="test-token",
        duffel_environment="test",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr(duffel.httpx,"Client",FakeClient)
    req=request().model_copy(update={"destination":"Agra, India"})

    offers,meta=DuffelProvider().search(req)

    assert FakeClient.searched==["AGR","DEL"]
    assert offers==[]
    assert meta["destination_airport_code"]=="DEL"
    assert meta["airport_fallback"] is True
    assert "Agra (AGR) or Delhi (DEL)" in meta["message"]

def test_duffel_agra_fallback_discloses_delhi_transfer_when_offers_exist(monkeypatch):
    import app.providers.duffel as duffel

    class FakeResponse:
        status_code=200
        def __init__(self,destination):
            self.destination=destination
        def raise_for_status(self): pass
        def json(self):
            offers=[]
            if self.destination=="DEL":
                offers=[{
                    "id":"delhi-offer",
                    "total_amount":"12000",
                    "total_currency":"INR",
                    "slices":[
                        {"segments":[{"operating_carrier":{"name":"Sample Air"},"departing_at":"2027-01-07T08:00:00"}]},
                        {"segments":[{"operating_carrier":{"name":"Sample Air"},"arriving_at":"2027-01-12T18:00:00"}]},
                    ],
                }]
            return {"data":{"offers":offers,"live_mode":False}}

    class FakeClient:
        def __init__(self,timeout): pass
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def post(self,url,headers,json):
            return FakeResponse(json["data"]["slices"][0]["destination"])

    monkeypatch.setattr(duffel,"settings",SimpleNamespace(
        duffel_configured=True,
        duffel_access_token="test-token",
        duffel_environment="test",
        request_timeout_seconds=10,
    ))
    monkeypatch.setattr(duffel.httpx,"Client",FakeClient)
    req=request().model_copy(update={"destination":"Agra, India"})

    offers,meta=DuffelProvider().search(req)

    assert len(offers)==1
    assert offers[0]["airline"]=="Sample Air"
    assert meta["destination_airport_code"]=="DEL"
    assert meta["destination_airport_name"]=="Delhi Indira Gandhi International Airport"
    assert meta["airport_fallback"] is True
    assert "separate ground transfer" in meta["message"]


def test_saved_trips_are_isolated_by_user(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    import app.database as database

    test_engine=create_engine(
        "sqlite://",
        connect_args={"check_same_thread":False},
        poolclass=StaticPool,
    )
    database.metadata.create_all(test_engine)
    monkeypatch.setattr(database,"engine",test_engine)
    data={
        "request":"Plan a Goa trip",
        "origin":"Hyderabad",
        "destination":"Goa",
        "days":3,
        "travelers":2,
        "budget":25000,
    }

    trip_id=database.save_trip(data,{"itinerary":[]},"google-user-one")

    assert database.get_trip(trip_id,"google-user-one")["user_id"]=="google-user-one"
    assert database.get_trip(trip_id,"google-user-two") is None
    assert database.list_trips("google-user-two")==[]
    assert database.update_trip_result(trip_id,{"itinerary":[{"day":1}]},"google-user-two") is False
    assert database.update_trip_result(trip_id,{"itinerary":[{"day":1}]},"google-user-one") is True
    assert database.get_trip(trip_id,"google-user-one")["result"]["itinerary"]==[{"day":1}]

def test_fare_observation_timestamps_remain_usable_by_model(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    import app.database as database

    test_engine=create_engine(
        "sqlite://",
        connect_args={"check_same_thread":False},
        poolclass=StaticPool,
    )
    database.metadata.create_all(test_engine)
    monkeypatch.setattr(database,"engine",test_engine)
    req=SimpleNamespace(
        origin="Hyderabad",
        destination="Goa",
        departure_date=date.today(),
        travelers=2,
    )
    database.save_fares(req,[{
        "price":12000,
        "currency":"INR",
        "live_mode":True,
        "departure_date":date.today().isoformat(),
    }])

    rows=database.get_fares("hyderabad","GOA")
    assert len(rows)==1
    assert isinstance(rows[0]["observed_at"],str)
    datetime.fromisoformat(rows[0]["observed_at"])

def test_rate_limits_are_shared_and_scoped_by_user(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    import app.database as database

    test_engine=create_engine(
        "sqlite://",
        connect_args={"check_same_thread":False},
        poolclass=StaticPool,
    )
    database.metadata.create_all(test_engine)
    monkeypatch.setattr(database,"engine",test_engine)

    assert database.consume_rate_limit("user-one","plan",2,3600) is True
    assert database.consume_rate_limit("user-one","plan",2,3600) is True
    assert database.consume_rate_limit("user-one","plan",2,3600) is False
    assert database.consume_rate_limit("user-two","plan",2,3600) is True


def test_authentication_requires_a_valid_signed_session(monkeypatch):
    from fastapi import HTTPException
    from starlette.requests import Request
    import app.auth as auth

    monkeypatch.setattr(auth,"settings",SimpleNamespace(authentication_required=True))
    anonymous=Request({"type":"http","method":"GET","path":"/","headers":[],"session":{}})
    try:
        auth.current_user(anonymous)
        assert False,"Unauthenticated access should be rejected"
    except HTTPException as exc:
        assert exc.status_code==401

    signed_in=Request({
        "type":"http",
        "method":"GET",
        "path":"/",
        "headers":[],
        "session":{"user":{
            "sub":"google-user-one",
            "email":"traveler@example.com",
            "name":"Traveler",
            "expires_at":9999999999,
        }},
    })
    assert auth.current_user(signed_in)["sub"]=="google-user-one"

def test_explore_api_requires_authentication_in_saas_mode(monkeypatch):
    from fastapi.testclient import TestClient
    import app.auth as auth
    import app.main as main

    monkeypatch.setattr(auth,"settings",SimpleNamespace(authentication_required=True))
    with TestClient(main.app) as client:
        response=client.get("/api/explore?destination=Goa")

    assert response.status_code==401

def test_production_settings_require_postgres_oauth_and_secure_sessions():
    valid=Settings(
        _env_file=None,
        app_env="production",
        database_url="postgresql://tripmind:secret@db.example/tripmind",
        google_client_id="client-id",
        google_client_secret="client-secret",
        google_redirect_uri="https://tripmind.example/api/auth/callback",
        session_secret_key="a-secure-session-key-with-more-than-32-characters",
        secure_cookies=True,
        frontend_url="https://tripmind.example",
        cors_origins="https://tripmind.example",
    )
    invalid=Settings(_env_file=None,app_env="production")

    assert valid.production_configuration_errors()==[]
    assert len(invalid.production_configuration_errors())>=6
