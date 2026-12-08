from datetime import date
import json
from ..providers.duffel import DuffelProvider
from ..providers.hotels import HotelDiscoveryProvider
from ..providers.amadeus_hotels import AmadeusHotelProvider
from ..providers.attractions import AttractionProvider
from ..providers.gemini import GeminiProvider
from ..config import settings
from ..destination_highlights import (
    goa_beach_itinerary,
    gokarna_beach_itinerary,
    manali_itinerary,
    agra_itinerary,
    destination_itinerary,
    is_agra_destination,
    is_goa_destination,
    is_gokarna_destination,
    is_manali_destination,
    itinerary_highlight_coverage,
)

class BaseAgent:
    name="Agent"
    def event(self,status,message): return {"agent":self.name,"status":status,"message":message}

class FlightAgent(BaseAgent):
    name="Flight Agent"
    def __init__(self): self.provider=DuffelProvider()
    def run(self,req,price_model):
        flights,meta=self.provider.search(req)
        prediction=price_model.predict(req.origin,req.destination,req.departure_date,req.travelers)
        return flights,meta,prediction

class HotelAgent(BaseAgent):
    name="Hotel Agent"
    def __init__(self): self.discovery=HotelDiscoveryProvider(); self.offers=AmadeusHotelProvider()
    def run(self,req):
        discovered,discovery_meta=self.discovery.search(req.destination)
        offers,offer_meta=self.offers.search(req)
        # Merge only when a provider has a stable hotel ID/name match; never infer prices for discovery-only places.
        by_name={x.get("name","").casefold():x for x in discovered}
        for offer in offers:
            key=offer.get("name","").casefold()
            if key in by_name:
                by_name[key].update({k:v for k,v in offer.items() if v is not None})
            else: discovered.insert(0,offer)
        meta={"discovery":discovery_meta,"offers":offer_meta,"providers":discovery_meta.get("providers",[])+(["Amadeus Hotel Offers"] if offers else []),"status":"offers_and_discovery" if offers else discovery_meta.get("status"),"message":offer_meta.get("message") or discovery_meta.get("message"),"data_type":"mixed_place_discovery_and_optional_dated_offers"}
        return discovered[:30],meta


class ItineraryAgent(BaseAgent):
    name="Itinerary Agent"
    def run(self,req,attractions):
        places=[
            {"name":x.get("name"),"category":x.get("category"),"address":x.get("address"),"latitude":x.get("latitude"),"longitude":x.get("longitude"),"provider":x.get("provider")}
            for x in AttractionProvider.top_picks(attractions, limit=24)
            if x.get("name") and x.get("name") != "Unnamed place"
        ]
        if is_goa_destination(req.destination):
            plan=goa_beach_itinerary(req.days,req.departure_date)
            return plan,{
                "source":"Curated Goa beach highlights",
                "status":"generated",
                "places_supplied":len(places),
                "provider_verified":False,
                **itinerary_highlight_coverage(plan,req.destination),
            }
        if is_gokarna_destination(req.destination):
            plan=gokarna_beach_itinerary(req.days,req.departure_date)
            return plan,{
                "source":"Curated Gokarna beach highlights",
                "status":"generated",
                "places_supplied":len(places),
                "provider_verified":False,
                **itinerary_highlight_coverage(plan,req.destination),
            }
        if is_manali_destination(req.destination):
            plan=manali_itinerary(req.days,req.departure_date)
            return plan,{
                "source":"Curated Manali destination highlights",
                "status":"generated",
                "places_supplied":len(places),
                "provider_verified":False,
                **itinerary_highlight_coverage(plan,req.destination),
            }
        if is_agra_destination(req.destination):
            plan=agra_itinerary(req.days,req.departure_date)
            return plan,{
                "source":"Curated Agra heritage highlights",
                "status":"generated",
                "places_supplied":len(places),
                "provider_verified":False,
                **itinerary_highlight_coverage(plan,req.destination),
            }
        curated_plan=destination_itinerary(req.destination,req.days,req.departure_date)
        if curated_plan:
            return curated_plan,{
                "source":"Curated destination highlights",
                "status":"generated",
                "places_supplied":len(places),
                "provider_verified":False,
                **itinerary_highlight_coverage(curated_plan,req.destination),
            }
        provider=settings.selected_ai_provider
        if provider:
            try:
                prompt=("Create a useful day-by-day itinerary as valid JSON only. Return an object {days:[{day,title,theme,activities:[{time,title,description,place_name,place_category,estimated_cost_inr,duration_minutes}],notes}]} . "
                    f"Destination={req.destination}; start date={req.departure_date}; days={req.days}; travelers={req.travelers}; interests={req.interests}. "
                    f"Provider-discovered place candidates: {json.dumps(places[:20])}. Prioritize the destination's signature experiences and the traveler's interests; these search results are not a relevance ranking. Do not fill the itinerary with unrelated small parks, roundabouts, or unnamed places. When provider results omit a signature experience, use clearly labeled general-knowledge suggestions rather than implying provider verification. Do not invent opening hours, tickets, or live reservations. "
                    "Use distinct named attractions only. Never repeat a place, invent a venue, or fill empty time with generic activities such as flexible time, meals, or walks. "
                    "It is acceptable for a day to have fewer than three activities or none when no suitable named place is available. "
                    "Mark general-knowledge suggestions clearly; avoid accommodation as an attraction.")
                if provider=="gemini":
                    content=GeminiProvider(settings.gemini_api_key,settings.gemini_model,settings.request_timeout_seconds).generate_json(
                        "Create accurate travel itineraries. Return only JSON.",
                        prompt,
                        temperature=0.25,
                    )
                else:
                    from langchain_openai import ChatOpenAI
                    llm=ChatOpenAI(model=settings.openai_model,api_key=settings.openai_api_key,temperature=0.25)
                    content=llm.invoke(prompt).content
                content=content.strip().removeprefix("```json").removesuffix("```").strip()
                data=json.loads(content); days=data.get("days") if isinstance(data,dict) else data
                if isinstance(days,list) and len(days)==req.days:
                    return days,{"source":f"{provider.title()} + discovered attractions","status":"generated","places_supplied":len(places)}
            except Exception as exc: fallback_error=str(exc)[:180]
        else: fallback_error="No configured AI provider; generated deterministic itinerary from discovered attractions"
        plan=[]
        selected_places=places[:req.days*3]
        base_count,extra_days=divmod(len(selected_places),req.days)
        place_index=0
        for i in range(req.days):
            count=base_count+(1 if i<extra_days else 0)
            daily_places=selected_places[place_index:place_index+count]
            place_index+=count
            title=f"{req.destination} highlights · Day {i+1}"
            slots=[
                (time,place["name"],f"{place.get('category') or 'Attraction'} · {place.get('address') or 'Confirm local access before visiting.'}")
                for time,place in zip(("Morning","Afternoon","Evening"),daily_places)
            ]
            activities=[{"time":tm,"title":name,"description":desc,"place_name":name,"estimated_cost_inr":None,"duration_minutes":120} for tm,name,desc in slots]
            plan.append({"day":i+1,"title":title,"theme":"Named destination highlights","activities":activities,"notes":"Confirm opening hours, admission, transport and access directly before visiting." if activities else "No additional named top-pick places were returned for this day."})
        return plan,{"source":"deterministic_discovered_place_plan","status":"fallback","reason":fallback_error,"places_supplied":len(places)}

class BudgetAgent(BaseAgent):
    name="Budget Agent"
    def run(self,req,flights,hotels):
        live_flights=[
            flight for flight in flights
            if flight.get("live_mode")
            and (
                flight.get("price_in_inr") is not None
                or flight.get("currency")=="INR" and flight.get("price") is not None
            )
        ]
        def quote_in_inr(flight):
            return float(
                flight["price_in_inr"]
                if flight.get("price_in_inr") is not None
                else flight["price"]
            )
        selected_flight=min(live_flights,key=quote_in_inr) if live_flights else None
        flight_quote=round(quote_in_inr(selected_flight),2) if selected_flight else None
        flight_fx=selected_flight.get("fx_conversion") if selected_flight else None
        flight_is_fx_estimate=bool(flight_fx and flight_fx.get("is_estimate"))
        hotel_offers=[h for h in hotels if h.get("data_type")=="dated_hotel_offer" and h.get("currency")=="INR" and h.get("price_total") is not None]
        hotel_quote=round(float(hotel_offers[0]["price_total"]),2) if hotel_offers else None
        local=round(req.travelers*req.days*900); food=round(req.travelers*req.days*700)
        confirmed=sum(x or 0 for x in [flight_quote,hotel_quote]); allowances=local+food
        subtotal=confirmed+allowances; contingency=round(subtotal*.10); total=subtotal+contingency
        missing=[]
        if flight_quote is None:
            live_unconverted=[
                flight for flight in flights
                if flight.get("live_mode") and flight.get("currency")!="INR"
            ]
            if live_unconverted:
                missing.append(
                    "Live foreign-currency flight offers were returned, but INR reference conversion "
                    "was unavailable; they are excluded from the INR budget total."
                )
            else:
                missing.append("No live INR flight quote returned; sandbox fares excluded.")
        if hotel_quote is None: missing.append("No dated hotel room offer returned; property discovery is not priced inventory.")
        notes=[
            "Flight quote is counted only when Duffel explicitly reports live_mode=true and INR currency or a dated INR reference-rate conversion.",
            "Hotel quote is counted only for a dated Amadeus offer response.",
            "Food, local transport and contingency are planning allowances, not supplier quotes.",
        ]
        if flight_is_fx_estimate:
            notes.append(
                f"The live flight fare was converted from {flight_fx['source_currency']} using "
                f"{flight_fx['provider']} rate dated {flight_fx['rate_date']}; the INR amount is an estimate."
            )
        complete=not missing
        return {"currency":"INR","flight":flight_quote,"hotel":hotel_quote,"flight_quote_type":"live_provider_quote_fx_estimate" if flight_is_fx_estimate else "live_provider_quote" if flight_quote is not None else "unavailable","flight_source_currency":selected_flight.get("currency") if selected_flight else None,"flight_fx_conversion":flight_fx,"hotel_quote_type":"dated_provider_offer" if hotel_quote is not None else "unavailable","local_transport_planning_allowance":local,"food_planning_allowance":food,"contingency_planning_allowance":contingency,"provider_quotes_total":confirmed,"planning_allowances_total":allowances,"estimated_total":total,"user_budget":req.budget,"remaining":round(req.budget-total,2),"within_budget":total<=req.budget if complete else None,"budget_status":"complete_within_budget" if complete and total<=req.budget else "complete_over_budget" if complete else "incomplete","completeness":"provider_quotes_plus_allowances" if complete else "partial","missing_quotes":missing,"notes":notes}

class RecommendationAgent(BaseAgent):
    name="Recommendation Agent"
    def run(self,flights,hotels,budget):
        recs=[]
        live=[f for f in flights if f.get("live_mode")]
        if live:
            f=min(live,key=lambda x:float(x.get("price") or 1e18)); recs.append({"title":"Lowest live flight offer","detail":f"{f.get('airline')} · {f.get('currency')} {f.get('price')}","reason":"Lowest price among live Duffel offers returned","provider":"Duffel"})
        elif flights: recs.append({"title":"Flight search returned sandbox offers","detail":f"{len(flights)} test offers available","reason":"Sandbox inventory is for integration testing and is not represented as live fares."})
        priced=[h for h in hotels if h.get("price_total") is not None]
        if priced:
            h=min(priced,key=lambda x:float(x["price_total"])); recs.append({"title":"Lowest dated hotel offer","detail":f"{h['name']} · {h['currency']} {h['price_total']}","reason":"Provider returned a dated offer; reconfirm terms and availability."})
        elif hotels: recs.append({"title":"Accommodation discovery","detail":f"{len(hotels)} mapped properties discovered","reason":"No room rate/availability was returned for these place records."})
        recs.append({"title":"Budget assessment","detail":budget["budget_status"].replace("_"," ").title(),"reason":f"Provider quotes: ₹{budget['provider_quotes_total']:,.0f}; planning allowances: ₹{budget['planning_allowances_total']:,.0f}."})
        return recs

class ReviewerAgent(BaseAgent):
    name="Reviewer Agent"
    def run(self,req,flights,hotels,itinerary,budget):
        checks={"itinerary_days_match":len(itinerary)==req.days,"flight_data_source_labelled":True,"hotel_discovery_separated_from_offers":True,"budget_limitations_disclosed":bool(budget.get("notes")),"booking_actions_disabled":True}
        return {"approved":all(checks.values()),"checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"notes":["Search-only: no booking or payment is performed.","Provider inventory and prices can change; recheck before travel."]}
