from datetime import date, timedelta
from typing import Any


GOA_BEACH_CLUSTERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("North Goa", ("Candolim Beach", "Calangute Beach", "Baga Beach")),
    ("North Goa", ("Anjuna Beach", "Vagator Beach")),
    ("South Goa", ("Colva Beach", "Benaulim Beach")),
    ("South Goa", ("Agonda Beach", "Palolem Beach")),
)

PARIS_HIGHLIGHTS: tuple[tuple[str, str], ...] = (
    ("Eiffel Tower", "Champ de Mars"),
    ("Louvre Museum", "Louvre"),
    ("Notre-Dame Cathedral", "Île de la Cité"),
    ("Musée d'Orsay", "Saint-Germain-des-Prés"),
    ("Arc de Triomphe", "Champs-Élysées"),
    ("Sacré-Cœur Basilica", "Montmartre"),
    ("Sainte-Chapelle", "Île de la Cité"),
    ("Luxembourg Gardens", "Latin Quarter"),
)

GOKARNA_HIGHLIGHTS: tuple[tuple[str, str, str], ...] = (
    ("Gokarna Main Beach", "Gokarna town", "Beach"),
    ("Kudle Beach", "South of Gokarna town", "Beach"),
    ("Om Beach", "South of Gokarna town", "Beach"),
    ("Half Moon Beach", "Coast south of Om Beach", "Beach"),
    ("Paradise Beach", "Coast south of Om Beach", "Beach"),
    ("Mahabaleshwar Temple", "Gokarna town", "Temple"),
)

AGRA_HIGHLIGHTS: tuple[tuple[str, str, str], ...] = (
    ("Taj Mahal", "Taj Ganj", "Monument"),
    ("Agra Fort", "Rakabganj", "Fort"),
    ("Fatehpur Sikri", "Fatehpur Sikri", "Historic city"),
    ("Itimad-ud-Daulah's Tomb", "Moti Bagh", "Tomb"),
    ("Mehtab Bagh", "Across the Yamuna", "Garden"),
    ("Tomb of Akbar the Great", "Sikandra", "Tomb"),
    ("Jama Masjid, Agra", "Old Agra", "Mosque"),
    ("Chini Ka Rauza", "Etmadpur", "Tomb"),
    ("Mankameshwar Temple", "Rawatpara", "Temple"),
    ("Ram Bagh", "Dayalbagh", "Garden"),
    ("Guru Ka Tal", "Sikandra", "Historic site"),
    ("Taj Museum", "Taj Mahal complex", "Museum"),
    ("Jama Masjid, Fatehpur Sikri", "Fatehpur Sikri", "Mosque"),
    ("Panch Mahal", "Fatehpur Sikri", "Palace"),
    ("Buland Darwaza", "Fatehpur Sikri", "Monument"),
)

AGRA_DAY_PLACES: tuple[tuple[str, ...], ...] = (
    ("Taj Mahal", "Mehtab Bagh", "Taj Museum"),
    ("Agra Fort", "Jama Masjid, Agra", "Itimad-ud-Daulah's Tomb"),
    ("Fatehpur Sikri", "Jama Masjid, Fatehpur Sikri", "Panch Mahal"),
    ("Buland Darwaza", "Tomb of Akbar the Great", "Guru Ka Tal"),
    ("Chini Ka Rauza", "Mankameshwar Temple", "Ram Bagh"),
)

MANALI_HIGHLIGHTS: tuple[tuple[str, str, str], ...] = (
    ("Hidimba Devi Temple", "Old Manali", "Temple"),
    ("Manu Temple", "Old Manali", "Temple"),
    ("Old Manali", "Old Manali", "Neighbourhood"),
    ("Mall Road", "Manali", "Promenade"),
    ("Van Vihar National Park", "Mall Road", "Park"),
    ("Jogini Falls", "Vashisht", "Waterfall"),
    ("Solang Valley", "Solang", "Valley"),
    ("Naggar Castle", "Naggar", "Castle"),
    ("Vashisht Hot Springs", "Vashisht", "Hot spring"),
)

MANALI_DAY_PLACES: tuple[tuple[str, ...], ...] = (
    ("Hidimba Devi Temple", "Manu Temple", "Old Manali"),
    ("Mall Road", "Van Vihar National Park"),
    ("Solang Valley",),
    ("Jogini Falls", "Vashisht Hot Springs"),
    ("Naggar Castle",),
)

DESTINATION_PROFILES: tuple[dict[str, Any], ...] = (
    {
        "city": "Goa", "country": "India", "aliases": ("goa", "goa india"),
        "highlights": tuple((place, area, "Beach") for area, beaches in GOA_BEACH_CLUSTERS for place in beaches),
    },
    {
        "city": "Gokarna", "country": "India", "aliases": ("gokarna", "gokarna india", "gokarna karnataka", "gokarna karnataka india"),
        "highlights": GOKARNA_HIGHLIGHTS,
    },
    {
        "city": "Manali", "country": "India", "aliases": ("manali", "manali india", "manali himachal pradesh", "manali himachal pradesh india"),
        "highlights": MANALI_HIGHLIGHTS,
    },
    {
        "city": "Jaipur", "country": "India", "aliases": ("jaipur", "jaipur india", "jaipur rajasthan", "jaipur rajasthan india"),
        "highlights": (
            ("Amber Fort", "Amer", "Fort"), ("Hawa Mahal", "Pink City", "Palace"),
            ("City Palace", "Pink City", "Palace"), ("Jantar Mantar", "Pink City", "Historic site"),
            ("Nahargarh Fort", "Aravalli Hills", "Fort"), ("Jal Mahal", "Man Sagar Lake", "Palace"),
            ("Albert Hall Museum", "Ram Niwas Garden", "Museum"), ("Bapu Bazaar", "Pink City", "Market"),
        ),
    },
    {
        "city": "Agra", "country": "India", "aliases": ("agra", "agra india", "agra uttar pradesh", "agra uttar pradesh india"),
        "highlights": AGRA_HIGHLIGHTS,
    },
    {
        "city": "Delhi", "country": "India", "aliases": ("delhi", "new delhi", "delhi india", "new delhi india"),
        "highlights": (
            ("Red Fort", "Old Delhi", "Fort"), ("Qutub Minar", "Mehrauli", "Monument"),
            ("Humayun's Tomb", "Nizamuddin", "Tomb"), ("India Gate", "Central Delhi", "Monument"),
            ("Jama Masjid", "Old Delhi", "Mosque"), ("Lotus Temple", "Kalkaji", "Temple"),
            ("Akshardham", "East Delhi", "Temple"), ("Chandni Chowk", "Old Delhi", "Market"),
        ),
    },
    {
        "city": "Mumbai", "country": "India", "aliases": ("mumbai", "mumbai india", "bombay"),
        "highlights": (
            ("Gateway of India", "Colaba", "Monument"), ("Elephanta Caves", "Elephanta Island", "Caves"),
            ("Chhatrapati Shivaji Maharaj Terminus", "Fort", "Historic station"), ("Marine Drive", "South Mumbai", "Waterfront"),
            ("Siddhivinayak Temple", "Prabhadevi", "Temple"), ("Sanjay Gandhi National Park", "Borivali", "Nature reserve"),
        ),
    },
    {
        "city": "Varanasi", "country": "India", "aliases": ("varanasi", "varanasi india", "banaras", "kashi"),
        "highlights": (
            ("Dashashwamedh Ghat", "Old City", "Ghat"), ("Kashi Vishwanath Temple", "Vishwanath Gali", "Temple"),
            ("Assi Ghat", "Assi", "Ghat"), ("Sarnath", "Sarnath", "Buddhist site"),
            ("Manikarnika Ghat", "Old City", "Ghat"),
        ),
    },
    {
        "city": "Udaipur", "country": "India", "aliases": ("udaipur", "udaipur india", "udaipur rajasthan"),
        "highlights": (
            ("City Palace", "Lake Pichola", "Palace"), ("Lake Pichola", "Old City", "Lake"),
            ("Jag Mandir", "Lake Pichola", "Palace"), ("Saheliyon-ki-Bari", "Fateh Sagar", "Garden"),
            ("Fateh Sagar Lake", "Udaipur", "Lake"), ("Sajjangarh Monsoon Palace", "Bansdara Hills", "Palace"),
        ),
    },
    {
        "city": "Jaisalmer", "country": "India", "aliases": ("jaisalmer", "jaisalmer india", "jaisalmer rajasthan"),
        "highlights": (
            ("Jaisalmer Fort", "Sonar Qila", "Fort"), ("Patwon Ki Haveli", "Old City", "Haveli"),
            ("Gadisar Lake", "Jaisalmer", "Lake"), ("Sam Sand Dunes", "Sam", "Desert"),
            ("Kuldhara", "Jaisalmer district", "Historic village"),
        ),
    },
    {
        "city": "Leh", "country": "India", "aliases": ("leh", "leh india", "leh ladakh", "ladakh"),
        "highlights": (
            ("Leh Palace", "Leh Old Town", "Palace"), ("Shanti Stupa", "Changspa", "Stupa"),
            ("Thiksey Monastery", "Thiksey", "Monastery"), ("Hemis Monastery", "Hemis", "Monastery"),
            ("Pangong Tso", "Changthang", "Lake"), ("Nubra Valley", "Nubra", "Valley"),
        ),
    },
    {
        "city": "Srinagar", "country": "India", "aliases": ("srinagar", "srinagar india", "srinagar kashmir"),
        "highlights": (
            ("Dal Lake", "Srinagar", "Lake"), ("Mughal Gardens", "Srinagar", "Garden"),
            ("Shankaracharya Temple", "Zabarwan Range", "Temple"), ("Hazratbal Shrine", "Dal Lake", "Shrine"),
            ("Pari Mahal", "Zabarwan Range", "Historic garden"),
        ),
    },
    {
        "city": "Rishikesh", "country": "India", "aliases": ("rishikesh", "rishikesh india", "rishikesh uttarakhand"),
        "highlights": (
            ("Lakshman Jhula", "Tapovan", "Bridge"), ("Ram Jhula", "Swarg Ashram", "Bridge"),
            ("Triveni Ghat", "Rishikesh", "Ghat"), ("Neelkanth Mahadev Temple", "Pauri Garhwal", "Temple"),
            ("Beatles Ashram", "Swarg Ashram", "Historic site"),
        ),
    },
    {
        "city": "Kochi", "country": "India", "aliases": ("kochi", "kochi india", "kochi kerala", "cochin"),
        "highlights": (
            ("Fort Kochi", "Fort Kochi", "Historic district"), ("Chinese Fishing Nets", "Fort Kochi waterfront", "Landmark"),
            ("Mattancherry Palace", "Mattancherry", "Palace"), ("Paradesi Synagogue", "Jew Town", "Historic site"),
            ("Marine Drive", "Ernakulam", "Waterfront"),
        ),
    },
    {
        "city": "Munnar", "country": "India", "aliases": ("munnar", "munnar india", "munnar kerala"),
        "highlights": (
            ("Eravikulam National Park", "Rajamalai", "National park"), ("Mattupetty Dam", "Mattupetty", "Dam"),
            ("Tea Museum", "Nallathanni Estate", "Museum"), ("Top Station", "Kannan Devan Hills", "Viewpoint"),
            ("Anamudi Peak", "Eravikulam", "Mountain"),
        ),
    },
    {
        "city": "Alappuzha", "country": "India", "aliases": ("alappuzha", "alappuzha india", "alleppey", "alleppey kerala"),
        "highlights": (
            ("Alappuzha Beach", "Alappuzha", "Beach"), ("Vembanad Lake", "Kuttanad", "Lake"),
            ("Kuttanad Backwaters", "Kuttanad", "Backwaters"), ("Krishnapuram Palace", "Kayamkulam", "Palace"),
        ),
    },
    {
        "city": "Hampi", "country": "India", "aliases": ("hampi", "hampi india", "hampi karnataka"),
        "highlights": (
            ("Virupaksha Temple", "Hampi Bazaar", "Temple"), ("Vijaya Vittala Temple", "Hampi", "Temple"),
            ("Stone Chariot", "Vijaya Vittala Temple", "Monument"), ("Hemakuta Hill", "Hampi", "Historic hill"),
            ("Lotus Mahal", "Zenana Enclosure", "Palace"),
        ),
    },
    {
        "city": "Mysuru", "country": "India", "aliases": ("mysuru", "mysore", "mysuru india", "mysore india"),
        "highlights": (
            ("Mysore Palace", "Mysuru city", "Palace"), ("Chamundeshwari Temple", "Chamundi Hill", "Temple"),
            ("Brindavan Gardens", "Krishnarajasagara", "Garden"), ("St. Philomena's Cathedral", "Mysuru", "Church"),
        ),
    },
    {
        "city": "Ooty", "country": "India", "aliases": ("ooty", "ooty india", "udhagamandalam"),
        "highlights": (
            ("Nilgiri Mountain Railway", "Ooty", "Heritage railway"), ("Government Botanical Garden", "Ooty", "Garden"),
            ("Doddabetta Peak", "Nilgiri Hills", "Mountain"), ("Ooty Lake", "Ooty", "Lake"),
        ),
    },
    {
        "city": "Darjeeling", "country": "India", "aliases": ("darjeeling", "darjeeling india", "darjeeling west bengal"),
        "highlights": (
            ("Tiger Hill", "Ghoom", "Viewpoint"), ("Darjeeling Himalayan Railway", "Darjeeling", "Heritage railway"),
            ("Batasia Loop", "Ghoom", "Landmark"), ("Peace Pagoda", "Jalapahar", "Pagoda"),
            ("Padmaja Naidu Himalayan Zoological Park", "Darjeeling", "Zoo"),
        ),
    },
    {
        "city": "Amritsar", "country": "India", "aliases": ("amritsar", "amritsar india", "amritsar punjab"),
        "highlights": (
            ("Golden Temple", "Amritsar", "Temple"), ("Jallianwala Bagh", "Old City", "Memorial"),
            ("Wagah-Attari Border", "Attari", "Border ceremony"), ("Partition Museum", "Town Hall", "Museum"),
        ),
    },
    {
        "city": "Shimla", "country": "India", "aliases": ("shimla", "shimla india", "shimla himachal pradesh"),
        "highlights": (
            ("The Ridge", "Shimla", "Promenade"), ("Christ Church", "The Ridge", "Church"),
            ("Jakhu Temple", "Jakhu Hill", "Temple"), ("Kalka-Shimla Railway", "Shimla", "Heritage railway"),
            ("Kufri", "Shimla district", "Hill station"),
        ),
    },
    {
        "city": "Paris", "country": "France", "aliases": ("paris", "paris france", "paris fr"),
        "highlights": tuple((place, area, "Landmark") for place, area in PARIS_HIGHLIGHTS),
    },
    {
        "city": "Tokyo", "country": "Japan", "aliases": ("tokyo", "tokyo japan"),
        "highlights": (
            ("Senso-ji Temple", "Asakusa", "Temple"), ("Meiji Jingu", "Shibuya", "Shrine"),
            ("Shibuya Crossing", "Shibuya", "Landmark"), ("Tokyo Skytree", "Sumida", "Tower"),
            ("Shinjuku Gyoen National Garden", "Shinjuku", "Garden"), ("teamLab Planets", "Toyosu", "Museum"),
        ),
    },
    {
        "city": "Kyoto", "country": "Japan", "aliases": ("kyoto", "kyoto japan"),
        "highlights": (
            ("Fushimi Inari Taisha", "Fushimi", "Shrine"), ("Kinkaku-ji", "Kita", "Temple"),
            ("Kiyomizu-dera", "Higashiyama", "Temple"), ("Arashiyama Bamboo Grove", "Arashiyama", "Nature"),
            ("Gion", "Higashiyama", "Historic district"),
        ),
    },
    {
        "city": "Rome", "country": "Italy", "aliases": ("rome", "rome italy", "roma"),
        "highlights": (
            ("Colosseum", "Monti", "Monument"), ("Roman Forum", "Monti", "Historic site"),
            ("Pantheon", "Centro Storico", "Monument"), ("Trevi Fountain", "Trevi", "Landmark"),
            ("Vatican Museums", "Vatican City", "Museum"), ("St. Peter's Basilica", "Vatican City", "Basilica"),
        ),
    },
    {
        "city": "London", "country": "United Kingdom", "aliases": ("london", "london uk", "london england", "london united kingdom"),
        "highlights": (
            ("Tower of London", "Tower Hill", "Historic site"), ("British Museum", "Bloomsbury", "Museum"),
            ("Westminster Abbey", "Westminster", "Abbey"), ("Buckingham Palace", "Westminster", "Palace"),
            ("Tower Bridge", "Tower Bridge Road", "Bridge"), ("National Gallery", "Trafalgar Square", "Museum"),
        ),
    },
    {
        "city": "New York", "country": "United States", "aliases": ("new york", "new york usa", "new york city", "nyc"),
        "highlights": (
            ("Statue of Liberty", "Liberty Island", "Monument"), ("Central Park", "Manhattan", "Park"),
            ("Metropolitan Museum of Art", "Upper East Side", "Museum"), ("Times Square", "Midtown Manhattan", "Landmark"),
            ("Empire State Building", "Midtown Manhattan", "Landmark"), ("Brooklyn Bridge", "Brooklyn-Manhattan", "Bridge"),
        ),
    },
    {
        "city": "Singapore", "country": "Singapore", "aliases": ("singapore", "singapore city"),
        "highlights": (
            ("Gardens by the Bay", "Marina Bay", "Garden"), ("Marina Bay Sands SkyPark", "Marina Bay", "Landmark"),
            ("Singapore Botanic Gardens", "Tanglin", "Garden"), ("Merlion Park", "Marina Bay", "Landmark"),
            ("Chinatown", "Central Area", "Historic district"),
        ),
    },
    {
        "city": "Bali", "country": "Indonesia", "aliases": ("bali", "bali indonesia", "denpasar", "ubud"),
        "highlights": (
            ("Uluwatu Temple", "Pecatu", "Temple"), ("Tegallalang Rice Terraces", "Ubud", "Landscape"),
            ("Tirta Empul Temple", "Tampaksiring", "Temple"), ("Ubud Monkey Forest", "Ubud", "Nature"),
            ("Tanah Lot", "Tabanan", "Temple"), ("Kuta Beach", "Kuta", "Beach"),
        ),
    },
    {
        "city": "Bangkok", "country": "Thailand", "aliases": ("bangkok", "bangkok thailand"),
        "highlights": (
            ("Grand Palace", "Phra Nakhon", "Palace"), ("Wat Arun", "Thonburi", "Temple"),
            ("Wat Pho", "Phra Nakhon", "Temple"), ("Chatuchak Weekend Market", "Chatuchak", "Market"),
            ("Jim Thompson House", "Pathum Wan", "Museum"),
        ),
    },
    {
        "city": "Dubai", "country": "United Arab Emirates", "aliases": ("dubai", "dubai uae", "dubai united arab emirates"),
        "highlights": (
            ("Burj Khalifa", "Downtown Dubai", "Landmark"), ("Dubai Mall", "Downtown Dubai", "Shopping"),
            ("Museum of the Future", "Trade Centre", "Museum"), ("Al Fahidi Historical Neighbourhood", "Bur Dubai", "Historic district"),
            ("Dubai Creek", "Deira and Bur Dubai", "Waterfront"),
        ),
    },
    {
        "city": "Cape Town", "country": "South Africa", "aliases": ("cape town", "cape town south africa"),
        "highlights": (
            ("Table Mountain", "Table Mountain National Park", "Mountain"), ("Robben Island", "Table Bay", "Historic site"),
            ("Kirstenbosch National Botanical Garden", "Newlands", "Garden"), ("V&A Waterfront", "City Bowl", "Waterfront"),
            ("Cape Point", "Cape of Good Hope", "Nature reserve"),
        ),
    },
    {
        "city": "Sydney", "country": "Australia", "aliases": ("sydney", "sydney australia"),
        "highlights": (
            ("Sydney Opera House", "Circular Quay", "Landmark"), ("Sydney Harbour Bridge", "The Rocks", "Bridge"),
            ("Bondi Beach", "Bondi", "Beach"), ("Royal Botanic Garden Sydney", "Sydney CBD", "Garden"),
            ("Taronga Zoo", "Mosman", "Zoo"),
        ),
    },
    {
        "city": "Barcelona", "country": "Spain", "aliases": ("barcelona", "barcelona spain"),
        "highlights": (
            ("Sagrada Família", "Eixample", "Basilica"), ("Park Güell", "Gràcia", "Park"),
            ("Casa Batlló", "Passeig de Gràcia", "Landmark"), ("Gothic Quarter", "Ciutat Vella", "Historic district"),
            ("Montjuïc", "Sants-Montjuïc", "Hill"),
        ),
    },
    {
        "city": "Istanbul", "country": "Türkiye", "aliases": ("istanbul", "istanbul turkey", "istanbul türkiye"),
        "highlights": (
            ("Hagia Sophia", "Sultanahmet", "Historic site"), ("Blue Mosque", "Sultanahmet", "Mosque"),
            ("Topkapi Palace", "Sultanahmet", "Palace"), ("Grand Bazaar", "Fatih", "Market"),
            ("Basilica Cistern", "Sultanahmet", "Historic site"),
        ),
    },
)


def is_goa_destination(destination: str) -> bool:
    return "goa" in destination.casefold()


def is_gokarna_destination(destination: str) -> bool:
    normalized = " ".join(destination.casefold().replace(",", " ").split())
    return normalized in {
        "gokarna",
        "gokarna india",
        "gokarna karnataka",
        "gokarna karnataka india",
    }


def is_agra_destination(destination: str) -> bool:
    return _normalize_destination(destination) in {
        "agra",
        "agra india",
        "agra uttar pradesh",
        "agra uttar pradesh india",
    }


def is_manali_destination(destination: str) -> bool:
    normalized = " ".join(destination.casefold().replace(",", " ").split())
    return normalized in {
        "manali",
        "manali india",
        "manali himachal pradesh",
        "manali himachal pradesh india",
    } or normalized.endswith(" manali")


def _normalize_destination(value: str) -> str:
    return " ".join(value.casefold().replace(",", " ").split())


def _destination_profile(destination: str) -> dict[str, Any] | None:
    normalized = _normalize_destination(destination)
    for profile in DESTINATION_PROFILES:
        if normalized in {_normalize_destination(alias) for alias in profile["aliases"]}:
            return profile
    return None


def search_destinations(query: str = "", limit: int = 12) -> list[dict[str, Any]]:
    normalized_query = _normalize_destination(query)
    matches = []
    for profile in DESTINATION_PROFILES:
        searchable = (
            profile["city"],
            profile["country"],
            *profile["aliases"],
            *(highlight[0] for highlight in profile["highlights"]),
        )
        normalized_values = [_normalize_destination(value) for value in searchable]
        if normalized_query and not any(normalized_query in value for value in normalized_values):
            continue
        matches.append({
            "destination": f'{profile["city"]}, {profile["country"]}',
            "city": profile["city"],
            "country": profile["country"],
            "highlights": [highlight[0] for highlight in profile["highlights"][:4]],
        })
    if normalized_query:
        matches.sort(key=lambda item: (
            not _normalize_destination(item["city"]).startswith(normalized_query),
            item["city"],
        ))
    return matches[:limit]


def destination_highlights(destination: str) -> list[dict[str, str]]:
    profile = _destination_profile(destination)
    if not profile:
        return []
    return [
        {
            "name": place,
            "area": area,
            "category": category,
            "source": "VOYNEXA AI curated destination highlights",
            "data_type": "general_suggestion",
        }
        for place, area, category in profile["highlights"]
    ]


def _spread_highlights(
    highlights: list[tuple[str, str, str]],
    days: int,
    max_per_day: int = 3,
) -> tuple[list[list[tuple[str, str, str]]], list[tuple[str, str, str]]]:
    scheduled_count = min(len(highlights), days * max_per_day)
    scheduled = highlights[:scheduled_count]
    base_count, extra_days = divmod(scheduled_count, days)
    daily_highlights = []
    offset = 0
    for index in range(days):
        count = base_count + (1 if index < extra_days else 0)
        daily_highlights.append(scheduled[offset:offset + count])
        offset += count
    return daily_highlights, highlights[scheduled_count:]


def _curated_highlight_itinerary(
    city: str,
    highlights: list[tuple[str, str, str]],
    days: int,
    departure_date: date | str | None,
    theme: str,
    notes: str,
    day_groups: list[list[tuple[str, str, str]]] | None = None,
) -> list[dict[str, Any]]:
    if days < 1:
        raise ValueError("days must be at least one")
    if isinstance(departure_date, str):
        departure_date = date.fromisoformat(departure_date)

    if day_groups and days == len(day_groups):
        daily_highlights = day_groups
        scheduled = {place for group in day_groups for place in group}
        not_scheduled = [place for place in highlights if place not in scheduled]
    else:
        daily_highlights, not_scheduled = _spread_highlights(highlights, days)
    itinerary = []
    for index, places in enumerate(daily_highlights):
        day_date = departure_date + timedelta(days=index) if departure_date else None
        date_label = day_date.strftime("%a, %d %b") if day_date else None
        activities = [
            {
                "time": time,
                "title": name,
                "description": f"Explore {name} in {area}. Confirm current opening hours, access and local conditions before visiting.",
                "place_name": name,
                "place_category": category.casefold(),
                "estimated_cost_inr": None,
                "duration_minutes": 120,
            }
            for time, (name, area, category) in zip(
                ("Morning", "Afternoon", "Evening"),
                places,
            )
        ]
        day_notes = [notes]
        if index == 0:
            day_notes.append("Arrival-day visits depend on your arrival and check-in time.")
        if index == days - 1:
            day_notes.append("On departure day, keep a transfer buffer and skip visits if travel timing is tight.")
        if index == 0 and not_scheduled:
            missed_names = ", ".join(place[0] for place in not_scheduled)
            day_notes.append(
                f"The selected duration fits {len(highlights) - len(not_scheduled)} of "
                f"{len(highlights)} curated highlights at up to three stops per day. "
                f"Not scheduled: {missed_names}."
            )
        title = f"{city} highlights · Day {index + 1}"
        if date_label:
            title = f"{title} · {date_label}"
        itinerary.append({
            "day": index + 1,
            "title": title,
            "theme": theme,
            "activities": activities,
            "notes": " ".join(day_notes),
        })
    return itinerary


def itinerary_highlight_coverage(
    itinerary: list[dict[str, Any]],
    destination: str,
) -> dict[str, Any]:
    highlights = destination_highlights(destination)
    if not highlights:
        return {}
    scheduled = {
        activity.get("place_name")
        for day in itinerary
        for activity in day.get("activities", [])
        if activity.get("place_name")
    }
    all_names = [highlight["name"] for highlight in highlights]
    not_scheduled = [name for name in all_names if name not in scheduled]
    return {
        "highlights_total": len(all_names),
        "highlights_scheduled": len(all_names) - len(not_scheduled),
        "highlights_not_scheduled": not_scheduled,
        "coverage_complete": not not_scheduled,
    }


def goa_beach_itinerary(days: int, departure_date: date | str | None = None) -> list[dict[str, Any]]:
    if days < 1:
        raise ValueError("days must be at least one")
    if isinstance(departure_date, str):
        departure_date = date.fromisoformat(departure_date)

    highlights = [
        (place, region, "Beach")
        for region, beaches in GOA_BEACH_CLUSTERS
        for place in beaches
    ]
    departure_day = days >= 5
    sightseeing_days = days - 1 if departure_day else days
    daily_highlights, not_scheduled = _spread_highlights(highlights, sightseeing_days)
    itinerary = []
    for index in range(days):
        day_date = departure_date + timedelta(days=index) if departure_date else None
        date_label = day_date.strftime("%a, %d %b") if day_date else None
        if departure_day and index == days - 1:
            title = "Check out and departure"
            activities = [
                {
                    "time": "Morning",
                    "title": "Check out and transfer",
                    "description": "Allow time to collect luggage and travel to your departure terminal.",
                    "place_name": None,
                    "place_category": "transfer",
                    "estimated_cost_inr": None,
                    "duration_minutes": 90,
                },
                {
                    "time": "Departure",
                    "title": "Return journey",
                    "description": "Confirm your departure time and terminal; keep a transfer buffer.",
                    "place_name": None,
                    "place_category": "departure",
                    "estimated_cost_inr": None,
                    "duration_minutes": 0,
                },
            ]
            day_notes = ["Keep this day clear for checkout and your return journey."]
        else:
            places = daily_highlights[index]
            region = places[0][1] if places else "Goa"
            title = f"{region} beach day"
            activities = [
                {
                    "time": time,
                    "title": name,
                    "description": f"Visit {name} as part of a {area} coastal day. Choose the pace based on your starting location.",
                    "place_name": name,
                    "place_category": category.casefold(),
                    "estimated_cost_inr": None,
                    "duration_minutes": 120,
                }
                for time, (name, area, category) in zip(
                    ("09:00", "13:00", "16:30"),
                    places,
                )
            ]
            day_notes = [
                "Curated Goa beach suggestions, not live provider-verified listings. Confirm access, local conditions and travel time before setting out."
            ]
            if index == 0:
                day_notes.append("Arrival-day beach stops depend on your arrival and check-in time.")
        if index == 0 and not_scheduled:
            day_notes.append(
                f"The selected duration fits {len(highlights) - len(not_scheduled)} of "
                f"{len(highlights)} curated beaches at up to three stops per day. "
                f"Not scheduled: {', '.join(place[0] for place in not_scheduled)}."
            )
        if index == days - 1 and not departure_day:
            day_notes.append("On departure day, keep a transfer buffer and skip visits if travel timing is tight.")
        if date_label:
            title = f"{title} · {date_label}"
        itinerary.append({
            "day": index + 1,
            "title": title,
            "theme": "Goa's signature coastal highlights",
            "activities": activities,
            "notes": " ".join(day_notes),
        })
    return itinerary


def gokarna_beach_itinerary(days: int, departure_date: date | str | None = None) -> list[dict[str, Any]]:
    highlights = [(place, area, category) for place, area, category in GOKARNA_HIGHLIGHTS]
    itinerary = _curated_highlight_itinerary(
        "Gokarna",
        highlights,
        days,
        departure_date,
        "Gokarna's named beaches and town highlights",
        "Curated Gokarna suggestions, not live provider-verified listings. Confirm local access, weather and transport before visiting.",
    )
    for day in itinerary:
        if any(
            activity.get("place_name") in {"Half Moon Beach", "Paradise Beach"}
            for activity in day["activities"]
        ):
            day["notes"] += " Access to Half Moon Beach and Paradise Beach can depend on trail or boat conditions; confirm locally before heading out."
    return itinerary


def agra_itinerary(days: int, departure_date: date | str | None = None) -> list[dict[str, Any]]:
    highlights_by_name = {
        name: (name, area, category)
        for name, area, category in AGRA_HIGHLIGHTS
    }
    highlights = [
        highlights_by_name[name]
        for day_places in AGRA_DAY_PLACES
        for name in day_places
    ]
    day_groups = [
        [highlights_by_name[name] for name in day_places]
        for day_places in AGRA_DAY_PLACES
    ]
    itinerary = _curated_highlight_itinerary(
        "Agra",
        highlights,
        days,
        departure_date,
        "Agra's Mughal heritage and landmark circuit",
        "Curated Agra suggestions, not live provider-verified listings. Confirm opening hours, ticket rules and transport before visiting.",
        day_groups,
    )
    for day in itinerary:
        if any(
            activity.get("place_name") in {
                "Fatehpur Sikri",
                "Jama Masjid, Fatehpur Sikri",
                "Panch Mahal",
                "Buland Darwaza",
            }
            for activity in day["activities"]
        ):
            day["notes"] += " Fatehpur Sikri is an out-of-town excursion; allow for road travel and verify local conditions."
    return itinerary


def gokarna_beach_itinerary_summary(itinerary: list[dict[str, Any]]) -> str:
    lines = ["### Gokarna beach-focused plan"]
    for day in itinerary:
        places = [activity["place_name"] for activity in day["activities"] if activity.get("place_name")]
        places_text = ", ".join(places) if places else "No additional curated stop scheduled"
        lines.append(f"- **Day {day['day']} — {day['title']}**: {places_text}.")
    lines.append("\nCheck local access for Half Moon Beach and Paradise Beach before departure.")
    return "\n".join(lines)


def manali_itinerary(days: int, departure_date: date | str | None = None) -> list[dict[str, Any]]:
    highlights = [
        next(highlight for highlight in MANALI_HIGHLIGHTS if highlight[0] == name)
        for day_places in MANALI_DAY_PLACES
        for name in day_places
    ]
    day_groups = [
        [
            next(highlight for highlight in MANALI_HIGHLIGHTS if highlight[0] == name)
            for name in day_places
        ]
        for day_places in MANALI_DAY_PLACES
    ]
    itinerary = _curated_highlight_itinerary(
        "Manali",
        highlights,
        days,
        departure_date,
        "Manali's temples, valleys, waterfalls and town highlights",
        "Curated Manali suggestions, not live provider-verified listings. Confirm opening hours, admission, weather and road conditions before visiting.",
        day_groups,
    )
    for day in itinerary:
        if any(
            activity.get("place_name") in {"Solang Valley", "Jogini Falls", "Naggar Castle"}
            for activity in day["activities"]
        ):
            day["notes"] += " Mountain routes and trail access can change with weather; confirm locally before departure."
    return itinerary


def manali_itinerary_summary(itinerary: list[dict[str, Any]]) -> str:
    lines = ["### Manali highlights plan"]
    for day in itinerary:
        places = [activity["place_name"] for activity in day["activities"] if activity.get("place_name")]
        places_text = ", ".join(places) if places else "No additional curated stop scheduled"
        lines.append(f"- **Day {day['day']} — {day['title']}**: {places_text}.")
    lines.append("\nMountain weather and road conditions can affect Solang Valley, Jogini Falls and Naggar day trips.")
    return "\n".join(lines)


def destination_itinerary(destination: str, days: int, departure_date: date | str | None = None) -> list[dict[str, Any]] | None:
    profile = _destination_profile(destination)
    if not profile:
        return None
    return _curated_highlight_itinerary(
        profile["city"],
        list(profile["highlights"]),
        days,
        departure_date,
        f'{profile["city"]} signature highlights',
        "Curated destination suggestions, not live provider-verified listings. Confirm opening hours, access, transport and local conditions before visiting.",
    )


def goa_beach_itinerary_summary(itinerary: list[dict[str, Any]]) -> str:
    lines = ["### Goa beach-focused plan"]
    for day in itinerary:
        places = [activity["place_name"] for activity in day["activities"] if activity.get("place_name")]
        places_text = ", ".join(places) if places else "Checkout and return journey; no repeated beach stop planned"
        lines.append(f"- **Day {day['day']} — {day['title']}**: {places_text}.")
    lines.append("\nArrival and departure day visits depend on your actual timings.")
    return "\n".join(lines)
