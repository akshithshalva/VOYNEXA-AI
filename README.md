# VOYNEXA AI — Agentic Travel Intelligence 3.0

A full-stack, search-only travel intelligence workspace built with React/Vite and FastAPI. It includes six specialist LangGraph agents, Duffel flight integration, OpenAI, an interactive dark UI, and the legacy airline demo.

## What's upgraded

- **Six original LangGraph agents preserved:** Flight, Hotel, Itinerary, Budget, Recommendation and Reviewer.
- **Parallel workflow execution:** independent flight, hotel and destination discovery run concurrently; downstream planning, budgeting, recommendation and review wait for their required inputs.
- **Streaming execution trace:** `POST /api/trips/plan/stream` streams newline-delimited events as LangGraph nodes finish, including elapsed time and provider metadata. A destination-enrichment node supplies mapped attractions and route geometry; it is not a replacement for the six agents.
- **Flight intelligence:** Duffel round-trip offer search, cabin selection, offer expiry and explicit live-vs-sandbox labeling. The displayed fare is the round-trip total for the whole party, with a per-traveler breakdown. Goa searches Dabolim (GOI) and, when needed, Mopa (GOX); Agra (AGR) searches Delhi (DEL) only as an explicitly disclosed alternative requiring a separate ground transfer. Duffel returns prices in the account's billing currency; non-INR offers receive a separately labeled INR estimate using a dated Frankfurter reference rate. Sandbox prices are test data, not real fares; genuine current offers require Duffel live access. Provider prices are never adjusted to make them appear cheaper.
- **Hotels:** Geoapify and OpenStreetMap provide property discovery. Optional Amadeus Hotel Offers integration can return dated room offers, price and rating only if Amadeus has enabled the relevant API products for the supplied credentials. Place discovery is never presented as availability.
- **Maps and routes:** MapLibre GL JS with OpenFreeMap/OpenStreetMap vector tiles provides a rotatable 2D/tilted 3D map, 3D building extrusions where mapped, numbered itinerary-stop markers linked to the day plan, distinct discovery/hotel pins, and a high-contrast indicative OSRM route ordered through matched itinerary stops. The initial/reset view uses provider-geocoded destination bounds or center, then the center of mapped attractions as a fallback; Goa also has regional bounds. Users can zoom or pan freely. Stops without matching provider coordinates cannot be routed; routes are not turn-by-turn navigation.
- **Explore:** Search any city, region, or country for paginated place records, top picks, and available contact/location details. A curated catalog of 30+ Indian and international destinations provides signature highlights; provider records remain separate from general suggestions. `GET /api/explore?destination=Goa&limit=40&offset=0` returns the first results page.
- **Destination search:** The trip planner destination field offers searchable suggestions from the curated catalog. `GET /api/destinations?query=Jaipur&limit=10` returns matching destinations with sample highlights.
- **Day planner:** Uses distinct curated signature highlights for catalog destinations (including Goa, Gokarna and Manali), and Gemini/OpenAI plus named top-pick discovery results outside the catalog. It avoids repeated places and generic filler, schedules up to three named stops per day, and reports highlights that do not fit the selected duration. Arrival/departure timing can reduce sightseeing time; curated suggestions are not provider-verified.
- **Budget optimizer:** Separates live supplier quotes from food/transport/contingency allowances and shows missing quote gaps.
- **Conversational assistant:** Gemini- or OpenAI-backed contextual travel Q&A for the current saved trip. It does not claim to modify provider inventory or book travel.
- **Saved trips and PDF:** PostgreSQL-ready persistence with Alembic migrations, account-scoped saved trips, and downloadable PDF reports. SQLite remains the local-development default.
- **Google sign-in:** production mode requires Google OAuth; signed, HTTP-only session cookies protect trip planning, chat, saved trips and PDFs.
- **Deployment foundation:** Render Blueprint, PostgreSQL-backed per-user request limits, health/readiness endpoints, request-ID JSON logs, security headers, non-root multi-stage container, and backend/frontend CI builds.
- **Search-only safety:** No ticketing, order creation, hotel booking or payment endpoints exist.
- **Fare-model evaluation:** A CLI evaluates the experimental Random Forest against a median baseline using a chronological holdout grouped by observation timestamp. It reports MAE, RMSE, sMAPE, sample counts, dropped rows and the model-vs-baseline result; it refuses to report metrics when the live INR dataset is too small.

Run the evaluation from `backend/` after live fare observations have accumulated:

```powershell
python scripts/evaluate_price_model.py --origin Hyderabad --destination Goa
```

The holdout report is a diagnostic only, not a claim that the model is production-accurate. It uses saved live INR provider observations, excludes malformed, non-INR and post-departure records, and keeps fares captured at the same timestamp together to reduce leakage between the training and test sets.

## Data/provider truthfulness

| Capability | Integration | Data returned | Important limitation |
|---|---|---|---|
| Flights | Duffel | Current offers returned by configured token | Test mode is sandbox; genuine live inventory requires Duffel live access. Offers can expire/change. |
| INR display conversion | Frankfurter reference rates | Dated indicative INR equivalent for foreign-currency Duffel offers | Reference rates are not the supplier's settlement amount. The original Duffel amount and currency remain visible; verify the final price with the provider. |
| Hotel discovery | Geoapify / OpenStreetMap | Real mapped accommodation places | No verified room availability or rates. |
| Dated hotel offers | Amadeus Hotel Offers (optional) | Dated offers, total amount, rating when returned | Requires Amadeus API credentials and the relevant Hotel Search products to be enabled. A sales inquiry alone is not access. Confirm supported endpoints and terms with Amadeus. |
| Attractions | Geoapify / OpenStreetMap Overpass | Mapped points of interest | Coverage varies; opening hours/admission must be verified with venue. |
| Routes | OSRM public routing service | Indicative driving geometry, distance and duration | Public demo service has usage limits; route is not a traffic-aware navigation guarantee. |
| AI | Gemini or OpenAI | Itinerary and conversational responses | Provider API access and billing are separate from consumer chat subscriptions. |
| Fare model | scikit-learn Random Forest | Experimental forecast after 30 route-specific live INR observations | Minimum sample threshold is not a guarantee of predictive quality. Forecast is withheld until enough data exists. |
| Fare evaluation | Time-ordered holdout + median baseline | MAE, RMSE, sMAPE and holdout comparison for one route | Requires enough valid historical observations across multiple collection times; no benchmark result is claimed until run on real data. |
| Persistence | SQLite locally; managed PostgreSQL on Render | Saved plans and fare observations; trips are scoped by Google account | Apply Alembic migrations before deploying; configure managed backups and connection limits. |

## Project structure

```text
tripmind-ai/
├── backend/
│   ├── app/
│   │   ├── agents/travel_agents.py
│   │   ├── providers/duffel.py
│   │   ├── providers/hotels.py
│   │   ├── providers/amadeus_hotels.py
│   │   ├── providers/attractions.py
│   │   ├── ml/price_model.py
│   │   ├── config.py
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── orchestrator.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── migrations/               # Alembic schema and ownership/rate-limit migrations
│   ├── tests/test_core.py
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                    # React/Vite, MapLibre 3D map, streamed agent trace, chat and saved trips
├── .github/workflows/ci.yml     # Backend tests and frontend production build
├── render.yaml                  # Render web service and managed PostgreSQL
├── legacy-airline/               # Original static demo preserved
└── docker-compose.yml
```

## 1. Requirements

- Windows 10/11 or Linux/macOS
- Python 3.12 recommended
- Node.js 20+
- npm
- Optional Docker Desktop
- Provider keys as needed (Gemini or OpenAI, Duffel, Geoapify, Amadeus)

Python 3.14 is not recommended for this environment because scientific Python wheels may not be available for every dependency.

## 2. Windows PowerShell setup

Extract the ZIP. Open PowerShell in the `tripmind-ai` project root.

### Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Fill only credentials you actually have. In `AI_PROVIDER=auto` mode, Gemini is preferred when `GEMINI_API_KEY` is set; otherwise OpenAI is used if configured.

```dotenv
AI_PROVIDER=auto
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.8-flash

OPENAI_API_KEY=sk-your-real-key
OPENAI_MODEL=gpt-4o-mini

DUFFEL_ACCESS_TOKEN=duffel_test_or_live_token
DUFFEL_ENVIRONMENT=test

GEOAPIFY_API_KEY=

# Leave empty until Amadeus issues eligible credentials and API access.
AMADEUS_CLIENT_ID=
AMADEUS_CLIENT_SECRET=
AMADEUS_ENVIRONMENT=test

DATABASE_PATH=./tripmind.db
DATABASE_URL=sqlite:///./tripmind.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
FRONTEND_URL=http://localhost:5173
APP_ENV=development
REQUIRE_AUTH=false
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=
SESSION_SECRET_KEY=
SESSION_MAX_AGE_SECONDS=43200
SECURE_COOKIES=false
TRANSACTION_ENVIRONMENT=sandbox
PAYMENT_MODE=sandbox_only
REQUEST_TIMEOUT_SECONDS=25
```

Never put API keys in React/Vite variables or commit `.env` to Git. The local profile does not require Google OAuth. Production mode requires Google credentials, an HTTPS callback, a 32+ character session secret, HTTPS cookies, and PostgreSQL.

Start the API:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Check <http://localhost:8000/api/health> and API docs at <http://localhost:8000/docs>.

### Frontend (second PowerShell window)

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

### Run backend tests

In the backend virtual environment:

```powershell
pytest -q
```

## 3. Provider setup

### Duffel flights

1. Create/sign in to a Duffel developer account: <https://duffel.com/>.
2. Create a test token for integration testing and set `DUFFEL_ENVIRONMENT=test`.
3. Test offers are sandbox data, not real available fares.
4. For genuine live offers, obtain Duffel live access, use the live token, and set `DUFFEL_ENVIRONMENT=live`.
5. Only provider responses explicitly marked `live_mode=true` are treated as live fare quotes.

### Geoapify and OpenStreetMap

Geoapify key is optional: <https://myprojects.geoapify.com/>. Without it, Open-Meteo geocoding and Overpass are used as discovery fallbacks. Public community services may rate-limit.

### Gemini or OpenAI

Create a Gemini API key in Google AI Studio and set `GEMINI_API_KEY`. Gemini is selected automatically when its key is configured. Set `AI_PROVIDER=openai` or `AI_PROVIDER=gemini` to force a provider; `AI_PROVIDER=auto` prefers Gemini and uses OpenAI when only the OpenAI key is configured. Restart the backend after editing `.env`.

### Amadeus hotel rates

Your Amadeus contact/sales inquiry is not an API credential. Keep `AMADEUS_CLIENT_ID` and `AMADEUS_CLIENT_SECRET` blank until Amadeus issues credentials and confirms Hotel Search API access. The connector uses OAuth client credentials and hotel-by-city / hotel-offers endpoints; endpoint/product availability can depend on the Enterprise agreement and Amadeus account configuration. If Amadeus provides a different API base URL or product-specific instructions, update the environment and connector accordingly. Do not assume a sales contact form grants access.

## 4. API endpoints

- `GET /api/health` — provider and feature status
- `GET /api/health/ready` — database readiness check
- `GET /api/auth/me` — current authentication status
- `GET /api/auth/login` and `GET /api/auth/callback` — Google OAuth flow
- `POST /api/auth/logout` — clear the signed-in session
- `POST /api/trips/plan` — synchronous trip planning
- `POST /api/trips/plan/stream` — NDJSON streaming LangGraph events and final result
- `GET /api/explore?destination={name}&limit=40&offset=0` — paginated place records, category-based top picks, and curated highlights
- `GET /api/trips` — saved trip list
- `GET /api/trips/{trip_id}` — saved trip detail
- `GET /api/trips/{trip_id}/pdf` — PDF report
- `POST /api/chat` — contextual travel assistant

Example trip request:

```json
{
  "request": "Plan a 4-day food and sightseeing trip from Hyderabad to Mumbai under INR 30000",
  "origin": "Hyderabad",
  "destination": "Mumbai",
  "departure_date": "2027-01-15",
  "days": 4,
  "travelers": 2,
  "budget": 30000,
  "currency": "INR",
  "hotel_rooms": 1,
  "cabin_class": "economy",
  "interests": ["food", "sightseeing"]
}
```

## 5. Docker local deployment

Create `backend/.env` as above, then from project root:

```powershell
docker compose up --build
```

- Frontend: <http://localhost:8080>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

The SQLite database is stored in the Docker named volume for local development. The backend image also contains the built frontend. Stop with `Ctrl+C` or `docker compose down`; keep the volume to preserve local saved trips.

## 6. Cloud deployment

`render.yaml` describes a single Render Docker web service (FastAPI API plus built React app), managed PostgreSQL, and a pre-deploy Alembic migration. Review Render's current service/database pricing before creating resources; the template selects paid production plans. To deploy:

1. Create a Google OAuth web client. Add the deployed HTTPS origin and `/api/auth/callback` URL to Google's OAuth settings.
2. Import the Blueprint from this repository in Render. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `FRONTEND_URL`, and `CORS_ORIGINS` in Render's secret/environment settings. Keep the session secret generated by Render.
3. Use the same HTTPS service origin for `FRONTEND_URL` and `CORS_ORIGINS`; set `GOOGLE_REDIRECT_URI` to `https://<your-service-host>/api/auth/callback`.
4. Confirm Duffel and Amadeus remain in test mode. Never set production transaction/payment credentials for this sandbox configuration.

The Render startup check refuses production without Google OAuth, a secure session secret/cookie, HTTPS URLs and PostgreSQL. Render runs migrations before deploying the new service. API docs are disabled in production. Keep `.env` files out of source control and rotate credentials that have ever been pasted into a chat or committed.

## Production readiness boundaries

This is a hardened deployment foundation, not a completed travel-commerce or ML platform. The current app still has no durable job queue/checkpoint store, operational metrics/alerts, evaluated and versioned ML training pipeline, airline/hotel order creation, or payment gateway integration. Authenticated requests are limited per account (8 plans/hour, 60 chats/hour, 120 Explore searches/hour) using shared PostgreSQL counters. Do not treat fare predictions as validated, mapped hotels as availability, or sandbox offers as live inventory. Booking/payment actions remain disabled; `TRANSACTION_ENVIRONMENT=sandbox` and `PAYMENT_MODE=sandbox_only` are enforced.

## 7. Search-only guarantees

This application does not create flight orders, hotel reservations, tickets or payments. Flight offers and hotel offers are time-sensitive. Accommodation place listings are not inventory. Map routes are indicative. All costs labelled as allowances are estimates, not supplier quotes. Sandbox transaction configuration is reserved for a future explicitly-confirmed booking integration; it does not create a simulated reservation.
