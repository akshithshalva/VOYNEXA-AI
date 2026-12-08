import operator
import re
import unicodedata
from typing import Annotated, TypedDict, Any
from time import perf_counter
from langgraph.graph import StateGraph, START, END
from .agents.travel_agents import FlightAgent, HotelAgent, ItineraryAgent, BudgetAgent, RecommendationAgent, ReviewerAgent
from .providers.attractions import AttractionProvider
from .database import save_fares

class TripState(TypedDict, total=False):
    req: Any; flights: list; flight_meta: dict; price_prediction: dict; hotels: list; hotel_meta: dict
    attractions: list; attraction_meta: dict; route: dict; itinerary: list; itinerary_meta: dict
    budget: dict; recommendations: list; review: dict
    events: Annotated[list, operator.add]; status: str

class TravelOrchestrator:
    def __init__(self,price_model):
        self.price_model=price_model; self.flight=FlightAgent(); self.hotel=HotelAgent(); self.itinerary=ItineraryAgent()
        self.budget=BudgetAgent(); self.recommendation=RecommendationAgent(); self.reviewer=ReviewerAgent(); self.attractions=AttractionProvider()
        graph=StateGraph(TripState)
        for name,fn in [("flight",self._flight),("hotel",self._hotel),("discover_attractions",self._attractions),("create_itinerary",self._itinerary),("calculate_budget",self._budget),("create_recommendations",self._recommendations),("review_plan",self._review)]: graph.add_node(name,fn)
        graph.add_edge(START,"flight")
        graph.add_edge(START,"hotel")
        graph.add_edge(START,"discover_attractions")
        graph.add_edge(["flight","hotel"],"calculate_budget")
        graph.add_edge("discover_attractions","create_itinerary")
        graph.add_edge(["flight","hotel","calculate_budget"],"create_recommendations")
        graph.add_edge(["create_itinerary","create_recommendations"],"review_plan")
        graph.add_edge("review_plan",END)
        self.graph=graph.compile()

    def _run(self,state,agent,fn,summary):
        start=perf_counter(); result=fn(); elapsed=round((perf_counter()-start)*1000)
        status=result.pop("_status","completed")
        event={"agent":agent,"status":status,"message":summary(result),"duration_ms":elapsed,"details":result.get("_event_details",{})}
        result.pop("_event_details",None)
        return {**result,"events":[event]}
    def _flight(self,s):
        def run():
            flights,meta,pred=self.flight.run(s["req"],self.price_model); save_fares(s["req"],flights)
            return {"flights":flights,"flight_meta":meta,"price_prediction":pred,"_status":"completed" if flights else "warning","_event_details":{"provider":"Duffel","offers":len(flights),"mode":meta.get("status")}}
        return self._run(s,"Flight Agent",run,lambda x:f"Duffel returned {len(x['flights'])} offers ({x['flight_meta'].get('status')}). {x['flight_meta'].get('message','')}")
    def _hotel(self,s):
        def run():
            hotels,meta=self.hotel.run(s["req"]); return {"hotels":hotels,"hotel_meta":meta,"_status":"completed" if hotels else "warning","_event_details":{"properties":len(hotels),"dated_offers":sum(1 for h in hotels if h.get('data_type')=='dated_hotel_offer')}}
        return self._run(s,"Hotel Agent",run,lambda x:f"Returned {len(x['hotels'])} accommodation records; {sum(1 for h in x['hotels'] if h.get('data_type')=='dated_hotel_offer')} have dated provider offers.")
    def _attractions(self,s):
        def run():
            places,meta=self.attractions.search(s["req"].destination)
            return {"attractions":places,"attraction_meta":meta,"_status":"completed" if places else "warning","_event_details":{"places":len(places)}}
        return self._run(s,"Destination Agent",run,lambda x:f"Discovered {len(x['attractions'])} mapped attractions.")
    def _itinerary(self,s):
        def run():
            itinerary,itinerary_meta=self.itinerary.run(s["req"],s.get("attractions",[]))
            route_stops=self._route_stops(itinerary,s.get("attractions",[]))
            route={**self.attractions.route(route_stops),"itinerary_stops":[place.get("name") for place in route_stops]}
            return {"itinerary":itinerary,"itinerary_meta":itinerary_meta,"route":route,"_event_details":{"route_stops":len(route_stops),"route_status":route.get("status")}}
        return self._run(s,"Itinerary Agent",run,lambda x:f"Prepared {len(x['itinerary'])} days using {x['itinerary_meta'].get('source')}; mapped {x['_event_details']['route_stops']} itinerary stops for the route.")
    @staticmethod
    def _route_stops(itinerary,attractions):
        places_by_name={}
        def place_key(value):
            normalized=unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode("ascii").casefold()
            return " ".join(re.sub(r"[^a-z0-9]+"," ",normalized).split())
        for place in attractions:
            if isinstance(place,dict):
                name=place_key(place.get("name"))
                if name:
                    places_by_name.setdefault(name,place)
        stops=[]; seen=set()
        for day in itinerary:
            activities=day.get("activities",[]) if isinstance(day,dict) else []
            if not isinstance(activities,list):
                continue
            for activity in activities:
                if not isinstance(activity,dict):
                    continue
                name=place_key(activity.get("place_name") or activity.get("title"))
                place=places_by_name.get(name)
                if not place:
                    continue
                try:
                    latitude=float(place.get("latitude"))
                    longitude=float(place.get("longitude"))
                except (TypeError,ValueError):
                    continue
                if not -90<=latitude<=90 or not -180<=longitude<=180:
                    continue
                key=(name,latitude,longitude)
                if key not in seen:
                    stops.append(place); seen.add(key)
        return stops[:10]
    def _budget(self,s): return self._run(s,"Budget Agent",lambda:{"budget":self.budget.run(s["req"],s.get("flights",[]),s.get("hotels",[]))},lambda x:"Separated live provider quotes from planning allowances and unquoted costs.")
    def _recommendations(self,s): return self._run(s,"Recommendation Agent",lambda:{"recommendations":self.recommendation.run(s.get("flights",[]),s.get("hotels",[]),s["budget"])},lambda x:f"Created {len(x['recommendations'])} recommendations with source labels.")
    def _review(self,s):
        def run():
            review=self.reviewer.run(s["req"],s.get("flights",[]),s.get("hotels",[]),s.get("itinerary",[]),s["budget"])
            return {"review":review,"status":"completed" if review["approved"] else "needs_review","_status":"completed" if review["approved"] else "warning"}
        return self._run(s,"Reviewer Agent",run,lambda x:"Validated itinerary structure, provider provenance, budget limitations and search-only behavior.")
    def _payload(self,req,s):
        return {"status":s.get("status","completed"),"parsed_request":req.model_dump(mode="json"),"flights":s.get("flights",[]),"flight_provider":s.get("flight_meta",{}),"hotels":s.get("hotels",[]),"hotel_provider":s.get("hotel_meta",{}),"attractions":s.get("attractions",[]),"attraction_provider":s.get("attraction_meta",{}),"route":s.get("route",{}),"itinerary":s.get("itinerary",[]),"itinerary_source":s.get("itinerary_meta",{}),"budget":s.get("budget",{}),"recommendations":s.get("recommendations",[]),"price_prediction":s.get("price_prediction",{}),"review":s.get("review",{}),"agent_events":s.get("events",[]),"disclaimer":"Search-only travel planning. Duffel sandbox offers are not live fares. Hotel place discovery does not guarantee room availability; only dated provider offers are priced. Map routes are indicative. Confirm opening hours, fares, hotel terms and route conditions directly with providers. No booking or payment is performed."}

    def _initial(self,req):
        return {"req":req,"events":[{"agent":"LangGraph Orchestrator","status":"completed","message":"Validated request; dispatching six specialist agents and destination enrichment through LangGraph.","duration_ms":0}]}

    def plan(self,req):
        state=self.graph.invoke(self._initial(req))
        return self._payload(req,state)

    def plan_stream(self,req):
        state=self._initial(req)
        for update in self.graph.stream(state,stream_mode="updates"):
            for node,delta in update.items():
                event=(delta.get("events") or [{}])[-1]
                state.update({key:value for key,value in delta.items() if key!="events"})
                state["events"].extend(delta.get("events",[]))
                yield {"type":"agent_event","node":node,"event":event}
        yield {"type":"complete","result":self._payload(req,state)}
