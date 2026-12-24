import json
import logging
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from time import perf_counter
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .schemas import TripRequest, ChatRequest
from .ml.price_model import FlightPriceModel
from .orchestrator import TravelOrchestrator
from .database import consume_rate_limit, engine, init_db, save_trip, list_trips, get_trip, update_trip_result
from .config import settings
from .auth import auth_status, current_user, google_callback, google_login, logout
from .providers.duffel import DuffelProvider
from .providers.amadeus_hotels import AmadeusHotelProvider
from .providers.gemini import GeminiProvider
from .providers.attractions import AttractionProvider
from .destination_highlights import destination_highlights, destination_itinerary, goa_beach_itinerary, goa_beach_itinerary_summary, gokarna_beach_itinerary, gokarna_beach_itinerary_summary, manali_itinerary, manali_itinerary_summary, is_goa_destination, is_gokarna_destination, is_manali_destination, itinerary_highlight_coverage, search_destinations

logger = logging.getLogger("voynexa.api")

@asynccontextmanager
async def lifespan(_: FastAPI):
    configuration_errors = settings.production_configuration_errors()
    if configuration_errors:
        raise RuntimeError(
            "Invalid production configuration: " + "; ".join(configuration_errors)
        )

    # Run pending Alembic migrations before accepting requests.
    init_db()

    yield

app=FastAPI(
    title="VOYNEXA AI API",
    version="3.0.0",
    description="Agentic travel intelligence with six LangGraph agents, Duffel flight search, hotel offers, maps, saved trips and conversational planning. Search-only; no booking or payments.",
    docs_url=None if settings.app_env == "production" else "/docs",
    redoc_url=None if settings.app_env == "production" else "/redoc",
    openapi_url=None if settings.app_env == "production" else "/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret_key or "local-development-session-key-change-me",
    session_cookie="tripmind_session",
    max_age=settings.session_max_age_seconds,
    same_site="lax",
    https_only=settings.secure_cookies,
)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origin_list,allow_credentials=True,allow_methods=["GET","POST"],allow_headers=["Content-Type"])
price_model=FlightPriceModel(); orchestrator=TravelOrchestrator(price_model)

app.add_api_route("/api/auth/login", google_login, methods=["GET"], name="google_login")
app.add_api_route("/api/auth/callback", google_callback, methods=["GET"], name="google_callback")
app.add_api_route("/api/auth/logout", logout, methods=["POST"])
app.add_api_route("/api/auth/me", auth_status, methods=["GET"])

@app.get("/api/health")
def health():
    return {"status":"ok","service":"VOYNEXA AI","version":"3.0.0","orchestration":"LangGraph","specialist_agents":["Flight Agent","Hotel Agent","Itinerary Agent","Budget Agent","Recommendation Agent","Reviewer Agent"],"ai_provider":settings.selected_ai_provider or "none","openai_configured":bool(settings.openai_api_key),"gemini_configured":bool(settings.gemini_api_key),"flight_provider":"Duffel","duffel_configured":DuffelProvider().configured,"duffel_environment":settings.duffel_environment,"hotel_discovery":["Geoapify","OpenStreetMap/Overpass"],"hotel_offers_provider":"Amadeus","amadeus_configured":AmadeusHotelProvider().configured,"booking_mode":"search_only","maps":"Leaflet + OpenStreetMap + OSRM","pdf_reports":True}

@app.get("/api/health/ready")
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            connection.execute(text("SELECT 1 FROM trips LIMIT 0"))
            connection.execute(text("SELECT 1 FROM fare_observations LIMIT 0"))
            connection.execute(text("SELECT 1 FROM api_rate_limits LIMIT 0"))
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status":"ready","database":"connected"}

@app.middleware("http")
async def add_security_headers(request, call_next):
    request_id = str(uuid4())
    started_at = perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if settings.app_env == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    logger.info(json.dumps({
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": round((perf_counter() - started_at) * 1000, 2),
    }))
    return response

def enforce_rate_limit(user_id: str, bucket: str, limit: int, window_seconds: int) -> None:
    if not consume_rate_limit(user_id, bucket, limit, window_seconds):
        raise HTTPException(status_code=429, detail="Request limit reached; please try again later")

def enforce_explore_rate_limit(user:dict=Depends(current_user)):
    enforce_rate_limit(user["sub"],"explore",120,3600)

@app.post("/api/trips/plan")
def create_plan(req:TripRequest, user:dict=Depends(current_user)):
    enforce_rate_limit(user["sub"],"trip_plan",8,3600)
    try:
        result=orchestrator.plan(req); trip_id=save_trip(req.model_dump(mode="json"),result,user["sub"])
        return {"trip_id":trip_id,**result}
    except Exception as exc:
        logger.exception("Trip planning failed")
        raise HTTPException(status_code=502,detail="Trip planning failed; please retry shortly") from exc

@app.post("/api/trips/plan/stream")
def create_plan_stream(req:TripRequest, user:dict=Depends(current_user)):
    enforce_rate_limit(user["sub"],"trip_plan",8,3600)
    def generate():
        try:
            for item in orchestrator.plan_stream(req):
                if item.get("type")=="complete":
                    result=item["result"]
                    trip_id=save_trip(req.model_dump(mode="json"),result,user["sub"])
                    item={**item,"trip_id":trip_id,"result":{**result,"trip_id":trip_id}}
                yield json.dumps(item,default=str)+"\n"
        except Exception as exc:
            logger.exception("Streaming trip planning failed")
            yield json.dumps({"type":"error","message":"Trip planning failed; please retry shortly"})+"\n"
    return StreamingResponse(generate(),media_type="application/x-ndjson",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@app.get("/api/trips")
def trips(user:dict=Depends(current_user)): return {"items":list_trips(user["sub"])}

@app.get("/api/destinations")
def destinations(query: str = Query(default="", max_length=100), limit: int = Query(default=12, ge=1, le=30)):
    return {"items":search_destinations(query,limit)}

@app.get("/api/explore",dependencies=[Depends(enforce_explore_rate_limit)])
def explore_destination(destination: str = Query(min_length=2, max_length=100), limit: int = Query(default=40, ge=1, le=100), offset: int = Query(default=0, ge=0, le=500)):
    destination=destination.strip()
    if len(destination)<2:
        raise HTTPException(status_code=422,detail="Destination must contain at least two characters")
    places,provider=AttractionProvider().search(destination,limit,offset)
    highlights=destination_highlights(destination)
    top_picks=(
        [{**place,"recommendation_reason":"Curated destination signature highlight"} for place in highlights]
        if highlights else AttractionProvider.top_picks(places)
    )
    return {
        "destination":destination,
        "status":"ready" if places or highlights else "unavailable",
        "highlights":highlights,
        "top_picks":top_picks,
        "places":places,
        "provider":provider,
        "has_more":provider.get("has_more",len(places)==limit),
        "next_offset":offset+len(places),
        "recommendation_basis":"Curated destination highlights" if highlights else "Place category relevance; not popularity data",
    }

@app.get("/api/trips/{trip_id}")
def trip_detail(trip_id:int, user:dict=Depends(current_user)):
    item=get_trip(trip_id,user["sub"])
    if not item: raise HTTPException(status_code=404,detail="Trip not found")
    return item

@app.post("/api/chat")
def travel_chat(req:ChatRequest, user:dict=Depends(current_user)):
    enforce_rate_limit(user["sub"],"travel_chat",60,3600)
    trip_context=req.context or {}; saved_item=None
    if req.trip_id:
        saved_item=get_trip(req.trip_id,user["sub"])
        if not saved_item: raise HTTPException(status_code=404,detail="Trip not found")
        result=saved_item.get("result",{})
        trip_context={
            "trip_id":req.trip_id,
            "request":saved_item.get("request"),
            "origin":saved_item.get("origin"),
            "destination":saved_item.get("destination"),
            "parsed_request":result.get("parsed_request",{}),
            "itinerary":result.get("itinerary",[]),
            "attractions":result.get("attractions",[])[:30],
            "attraction_provider":result.get("attraction_provider",{}),
            "budget":result.get("budget",{}),
            "flights":result.get("flights",[])[:5],
            "flight_provider":result.get("flight_provider",{}),
            "hotels":result.get("hotels",[])[:10],
            "hotel_provider":result.get("hotel_provider",{}),
        }
    provider=settings.selected_ai_provider
    if not provider:
        return {"reply":"I can help refine your VOYNEXA AI plan. Configure GEMINI_API_KEY or OPENAI_API_KEY to enable contextual AI responses. For now, use the planner to regenerate the trip with your preferred destination, duration, budget and interests.","source":"configuration_fallback","trip_updated":False}
    try:
        import httpx
        system=("You are VOYNEXA AI, a practical travel planning assistant. Use the supplied trip data as the source of truth. Answer the latest question directly in concise, plain language. "
                "For place recommendations, give a curated list grouped by area and relate it to the trip dates and itinerary when available. Do not claim the list is exhaustive. Treat provider-returned places as candidates, not a relevance ranking. Prioritize requested interests and destination-defining experiences (for example, beaches in Goa); do not fill plans with unrelated parks, roundabouts or 'Unnamed place' entries. If provider data omits a signature attraction, give a clearly labeled general-knowledge suggestion rather than implying provider verification. "
                "Never invent named cafes, restaurants or other businesses. Only name venues present in provider-returned place data; otherwise suggest an area or cuisine and say no named venue was verified. "
                "Format replies with Markdown: use a short heading, bold place names, and concise bullets or numbered days where useful. "
                "Do not repeat or summarize the whole itinerary in the reply when returning an updated itinerary; briefly state what changed. Do not mention flights, fares, hotel prices or availability unless the user asks about them. "
                "Never invent or estimate flight fares, hotel prices, room availability, opening hours, visa rules, route times or bookings. "
                "Only state a fare, hotel price or availability when it is explicitly present in the supplied provider data. If it is absent, say it was not returned or is unconfirmed; never call it an estimate or say it is subject to change. "
                "Sandbox offers are test data, not actual fares; never describe them as live/current travel prices. Clearly distinguish planning allowances from provider quotes. "
                "Return a JSON object only with keys: reply (string) and itinerary (array or null). If the user explicitly asks to change, add, remove or reorganize itinerary activities, or asks that a preference be included in the trip plan, return a complete revised itinerary array with exactly the same number of days as the current trip, each day shaped as {day,title,theme,activities:[{time,title,description,place_name,place_category,estimated_cost_inr,duration_minutes}],notes}. If they only ask for place recommendations, leave itinerary null. Keep all changes as planning suggestions, never claim a reservation.")
        if is_goa_destination(str(trip_context.get("destination", ""))):
            system += " For Goa itinerary revisions focused on beaches, use named beaches in North and South Goa and never use unnamed locations as substitutes."
        if is_gokarna_destination(str(trip_context.get("destination", ""))):
            system += " For Gokarna itinerary revisions focused on beaches, use named Gokarna beaches and town highlights, not unnamed viewpoint records."
        if is_manali_destination(str(trip_context.get("destination", ""))):
            system += " For Manali itinerary revisions, prioritize Hidimba Devi Temple, Manu Temple, Mall Road, Old Manali, Solang Valley, Jogini Falls, Naggar Castle and Vashisht; avoid unnamed viewpoint and trail records."
        messages=[{"role":"system","content":system},{"role":"system","content":"Current trip context JSON: "+json.dumps(trip_context,default=str)[:18000]}]
        for m in req.history[-12:]:
            if m.get("role") in ("user","assistant") and isinstance(m.get("content"),str): messages.append({"role":m["role"],"content":m["content"][:3000]})
        messages.append({"role":"user","content":req.message})
        if provider=="gemini":
            prompt="\n\n".join(f"{message['role'].upper()}: {message['content']}" for message in messages[1:])
            raw=GeminiProvider(settings.gemini_api_key,settings.gemini_model,settings.request_timeout_seconds).generate_json(system,prompt)
        else:
            with httpx.Client(timeout=settings.request_timeout_seconds) as client:
                r=client.post("https://api.openai.com/v1/chat/completions",headers={"Authorization":f"Bearer {settings.openai_api_key}"},json={"model":settings.openai_model,"messages":messages,"temperature":0.3,"response_format":{"type":"json_object"}})
                r.raise_for_status(); raw=r.json()["choices"][0]["message"]["content"]
        payload=json.loads(raw); reply=str(payload.get("reply") or "I could not prepare a response.")
        updated_result=None; itinerary=payload.get("itinerary")
        if saved_item and isinstance(itinerary,list) and len(itinerary)==int(saved_item.get("days",0)) and all(isinstance(d,dict) and isinstance(d.get("activities"),list) for d in itinerary):
            itinerary_source=f"{provider.title()} conversational revision"
            if is_goa_destination(str(saved_item.get("destination", ""))) and "beach" in req.message.casefold():
                saved_result=saved_item.get("result",{})
                parsed_request=saved_result.get("parsed_request",{})
                itinerary=goa_beach_itinerary(
                    int(saved_item["days"]),
                    parsed_request.get("departure_date"),
                )
                reply=goa_beach_itinerary_summary(itinerary)
                itinerary_source="Curated Goa beach highlights (conversational revision)"
            elif is_gokarna_destination(str(saved_item.get("destination", ""))) and "beach" in req.message.casefold():
                saved_result=saved_item.get("result",{})
                parsed_request=saved_result.get("parsed_request",{})
                itinerary=gokarna_beach_itinerary(
                    int(saved_item["days"]),
                    parsed_request.get("departure_date"),
                )
                reply=gokarna_beach_itinerary_summary(itinerary)
                itinerary_source="Curated Gokarna beach highlights (conversational revision)"
            elif is_manali_destination(str(saved_item.get("destination", ""))) and any(
                keyword in req.message.casefold()
                for keyword in ("manali", "hill", "mountain", "temple", "valley", "waterfall", "explore")
            ):
                saved_result=saved_item.get("result",{})
                parsed_request=saved_result.get("parsed_request",{})
                itinerary=manali_itinerary(
                    int(saved_item["days"]),
                    parsed_request.get("departure_date"),
                )
                reply=manali_itinerary_summary(itinerary)
                itinerary_source="Curated Manali destination highlights (conversational revision)"
            updated_result=saved_item.get("result",{}); updated_result["itinerary"]=itinerary
            updated_result["itinerary_source"]={"source":itinerary_source,"status":"updated_from_chat",**itinerary_highlight_coverage(itinerary,str(saved_item.get("destination","")))}
            update_trip_result(req.trip_id,updated_result,user["sub"])
            updated_result={**updated_result,"trip_id":req.trip_id}
        return {"reply":reply,"source":provider.title(),"trip_updated":updated_result is not None,"updated_result":updated_result}
    except Exception as exc:
        logger.exception("Travel assistant request failed")
        raise HTTPException(status_code=502,detail="Travel assistant unavailable; please retry shortly") from exc

@app.get("/api/trips/{trip_id}/pdf")
def trip_pdf(trip_id:int, user:dict=Depends(current_user)):
    item=get_trip(trip_id,user["sub"])
    if not item: raise HTTPException(status_code=404,detail="Trip not found")
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm)
        styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name="SmallMuted",parent=styles["BodyText"],textColor=colors.HexColor("#536579"),fontSize=8,leading=11))
        result=item["result"]; story=[Paragraph("VOYNEXA AI · Travel Intelligence Report",styles["Title"]),Spacer(1,5*mm),Paragraph(f"{item['origin']} → {item['destination']}",styles["Heading1"]),Paragraph(f"{item['days']} days · {item['travelers']} travelers · Trip #{trip_id}",styles["BodyText"]),Spacer(1,5*mm)]
        b=result.get("budget",{}); rows=[["Budget component","Amount (INR)"],["Live flight quote",str(b.get("flight") or "Not returned")],["Dated hotel offer",str(b.get("hotel") or "Not returned")],["Transport allowance",str(b.get("local_transport_planning_allowance",0))],["Food allowance",str(b.get("food_planning_allowance",0))],["Contingency",str(b.get("contingency_planning_allowance",0))],["Estimated total",str(b.get("estimated_total",0))]]
        t=Table(rows,colWidths=[90*mm,70*mm]); t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#16334b")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.3,colors.HexColor("#cbd5df")),("PADDING",(0,0),(-1,-1),7)])); story += [t,Spacer(1,6*mm),Paragraph("Day-by-day itinerary",styles["Heading2"])]
        for day in result.get("itinerary",[]):
            story.append(Paragraph(f"Day {day.get('day')}: {day.get('title','Explore')}",styles["Heading3"]))
            acts=day.get("activities",[])
            if isinstance(acts,list):
                for a in acts: story.append(Paragraph(f"{a.get('time','')} · {a.get('title','Activity')} — {a.get('description','')}",styles["BodyText"]))
            else: story.append(Paragraph(str(acts),styles["BodyText"]))
            story.append(Spacer(1,2*mm))
        story += [Spacer(1,4*mm),Paragraph("Flights and hotel offers are time-sensitive and must be reconfirmed with providers. Mapped places and indicative routes do not guarantee access or opening hours. This report does not make bookings or payments.",styles["SmallMuted"])]
        doc.build(story); buf.seek(0)
        return StreamingResponse(buf,media_type="application/pdf",headers={"Content-Disposition":f"attachment; filename=voynexa-ai-trip-{trip_id}.pdf"})
    except Exception as exc:
        logger.exception("PDF generation failed")
        raise HTTPException(status_code=500,detail="PDF report could not be generated") from exc


project_root = Path(__file__).resolve().parents[2]
container_frontend = Path(__file__).resolve().parents[1] / "frontend"
frontend_directory = project_root / "frontend" / "dist"
if not frontend_directory.is_dir():
    frontend_directory = container_frontend
if frontend_directory.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_directory), html=True), name="frontend")
