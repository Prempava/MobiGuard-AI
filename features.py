"""Routing, transport, assistant, emergency, infrastructure, evidence, admin."""
import hashlib, json, os, re, time, uuid
from collections import Counter
from math import cos, hypot, radians
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from services.api.app.incidents import nearby_active
from math import cos, hypot, radians
from services.api.app.incidents import distance_m
from services.api.app.incidents import nearby_active, distance_m

PROFILES = {"walk": "foot", "bike": "bike", "car": "car"}  # OSM public routers (fair use only)


def http_json(url):
    with urlopen(Request(url, headers={"User-Agent": "MobiGuard-demo"}), timeout=10) as r:
        return json.load(r)


def init(db):
    db.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, type TEXT, owner TEXT, data TEXT)")


def put(app, kind, owner, data, rid=None):
    rid = rid or str(uuid.uuid4())
    with app.db:
        app.db.execute("INSERT OR REPLACE INTO records VALUES(?,?,?,?)", (rid, kind, owner, json.dumps(data)))
    return rid


def rows(app, kind):
    return [(i, o, json.loads(d)) for i, o, d in app.db.execute("SELECT id,owner,data FROM records WHERE type=?", (kind,))]


def one(app, kind, rid):
    return next((o, d) for i, o, d in rows(app, kind) if i == rid)


def near_line(point, line, limit=40):
    """Is (lat, lon) within limit metres of a route of [lon, lat] points?"""
    lat, lon = point
    xy = [((x - lon) * 111_320 * cos(radians(lat)), (y - lat) * 110_540) for x, y in line]
    for (ax, ay), (bx, by) in zip(xy, xy[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy or 1)))
        if hypot(ax + t * dx, ay + t * dy) <= limit:
            return True
    return False



def routes(app, a, b, mode):
    if mode not in PROFILES:
        raise ValueError(f"Unsupported transport mode: {mode}")

    host = PROFILES[mode]

    url = (
        f"https://routing.openstreetmap.de/routed-{host}/route/v1/driving/"
        f"{a[1]},{a[0]};{b[1]},{b[0]}"
        "?alternatives=true&overview=full&geometries=geojson"
    )

    data = app.fetch(url)

    if not isinstance(data, dict):
        raise TypeError("Invalid routing service response")

    if data.get("code") not in (None, "Ok"):
        raise ValueError(data.get("message", "Routing service error"))

    route_data = data.get("routes", [])

    if not route_data:
        raise ValueError("No route found for this transport mode.")

    active = [
        i for i in app.incidents()
        if i.status in {"verified", "corroborated"}
    ]

    found = []

    for r in route_data:
        geometry = r.get("geometry", {})
        line = geometry.get("coordinates", [])

        if not line:
            continue

        hazards = [
            {"id": i.id, "kind": i.kind}
            for i in active
            if near_line((i.lat, i.lon), line)
        ]

        found.append({
            "km": round(r["distance"] / 1000, 1),
            "minutes": round(r["duration"] / 60),
            "line": line,
            "hazards": hazards
        })

    if not found:
        raise ValueError("No usable route geometry was returned.")

    return sorted(
        found,
        key=lambda r: (len(r["hazards"]), r["minutes"])
    )

    if mode not in PROFILES:
        raise ValueError(f"Unsupported transport mode: {mode}")

    host = PROFILES[mode]

    url = (
        f"https://routing.openstreetmap.de/routed-{host}/route/v1/driving/"
        f"{a[1]},{a[0]};{b[1]},{b[0]}"
        "?alternatives=true&overview=full&geometries=geojson"
    )

    data = app.fetch(url)

    if not isinstance(data, dict) or data.get("code") != "Ok":
        raise ValueError(
            f"Routing service error: {data.get('message', 'Unable to calculate route')}"
            if isinstance(data, dict)
            else "Invalid routing service response"
        )

    route_data = data.get("routes", [])

    if not route_data:
        raise ValueError("No route found for this transport mode.")

    active = [
        i for i in app.incidents()
        if i.status in {"verified", "corroborated"}
    ]

    found = []

    for r in route_data:
        geometry = r.get("geometry", {})
        line = geometry.get("coordinates", [])

        if not line:
            continue

        hazards = [
            {"id": i.id, "kind": i.kind}
            for i in active
            if near_line((i.lat, i.lon), line)
        ]

        found.append({
            "km": round(r["distance"] / 1000, 1),
            "minutes": round(r["duration"] / 60),
            "line": line,
            "hazards": hazards
        })

    if not found:
        raise ValueError("No usable route geometry was returned.")

    return sorted(
        found,
        key=lambda r: (len(r["hazards"]), r["minutes"])
    )



def geocode(app, text):
    hit = app.fetch("https://nominatim.openstreetmap.org/search?" + urlencode({"q": text, "format": "json", "limit": 1}))
    if not hit:
        raise ValueError("place not found")
    return float(hit[0]["lat"]), float(hit[0]["lon"])



PLACE_CATEGORIES = {
    "fuel": [("amenity", "fuel")],
    "hotel": [("tourism", "hotel"), ("tourism", "guest_house"),
              ("tourism", "motel"), ("tourism", "hostel")],
    "restaurant": [("amenity", "restaurant"), ("amenity", "cafe"),
                   ("amenity", "fast_food")],
    "ev_charging": [("amenity", "charging_station")],
    "vehicle_repair": [("shop", "car_repair"), ("shop", "tyres"),
                       ("amenity", "car_repair")],
    "parking": [("amenity", "parking")],
    "toilets": [("amenity", "toilets")],
    "hospital": [("amenity", "hospital")],
    "medical": [("amenity", "clinic"), ("amenity", "doctors"),
                ("amenity", "pharmacy"), ("amenity", "hospital")],
    "bank_atm": [("amenity", "bank"), ("amenity", "atm")],
    "emergency": [("amenity", "police"), ("amenity", "fire_station")],
    "bus_stop": [("highway", "bus_stop"), ("amenity", "bus_station")],
    "train_station": [("railway", "station"), ("railway", "halt")],
    "taxi": [("amenity", "taxi")],
    "bike": [("shop", "bike"), ("amenity", "bike_parking")],
}

ALL_PLACE_FILTERS = [
    item for filters in PLACE_CATEGORIES.values() for item in filters
]


def nearby_places(app, lat, lon, category="all", radius=5000, limit=20):
    """Find mapped nearby services using OpenStreetMap Overpass data."""
    lat, lon = float(lat), float(lon)
    radius, limit = int(radius), int(limit)

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("invalid coordinates")
    if not 100 <= radius <= 50000:
        raise ValueError("radius must be between 100 and 50000 metres")
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")

    if category == "all":
        filters = ALL_PLACE_FILTERS
    elif category in PLACE_CATEGORIES:
        filters = PLACE_CATEGORIES[category]
    else:
        raise ValueError("unsupported place category")

    grouped = {}
    for key, value in filters:
        grouped.setdefault(key, []).append(value)

    selectors = []
    for key, values in grouped.items():
        values_pattern = "|".join(sorted(set(values)))
        selectors.append(
            f'nwr["{key}"~"^({values_pattern})$"]'
            f'(around:{radius},{lat},{lon});'
        )

    query = (
        "[out:json][timeout:20];("
        + "".join(selectors)
        + ");out center tags;"
    )

    url = "https://overpass-api.de/api/interpreter?data=" + quote(query)
    data = app.fetch(url)

    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        raise ValueError("invalid place data received")

    results = []
    seen = set()

    for element in data["elements"]:
        tags = element.get("tags") or {}
        key = (element.get("type"), element.get("id"))

        if key in seen:
            continue
        seen.add(key)

        if "lat" in element and "lon" in element:
            place_lat, place_lon = float(element["lat"]), float(element["lon"])
        elif element.get("center"):
            place_lat = float(element["center"]["lat"])
            place_lon = float(element["center"]["lon"])
        else:
            continue

        distance = distance_m(lat, lon, place_lat, place_lon)
        if distance > radius:
            continue

        if category == "all":
            matched_category = "other"
            for name, category_filters in PLACE_CATEGORIES.items():
                if any(tags.get(k) == v for k, v in category_filters):
                    matched_category = name
                    break
        else:
            matched_category = category

        place = {
            "name": tags.get("name") or tags.get("brand") or "Unnamed place",
            "category": matched_category,
            "lat": place_lat,
            "lon": place_lon,
            "distance_m": round(distance),
            "osm_type": element.get("type"),
            "osm_id": element.get("id"),
        }

        if tags.get("opening_hours"):
            place["opening_hours"] = tags["opening_hours"]

        results.append(place)

    results.sort(key=lambda item: item["distance_m"])
    return results[:limit]


def hospitals(app, lat, lon):
    """Backward-compatible hospital lookup."""
    places = nearby_places(
        app, lat, lon, category="hospital", radius=5000, limit=20
    )
    return [
        {"name": p["name"], "lat": p["lat"], "lon": p["lon"]}
        for p in places
    ]


def add_evidence(app, owner, path):
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return put(app, "evidence", owner, {"path": os.path.abspath(path), "sha256": digest, "shared": [], "log": []})


def assistant(app, text, here):
    """Rule-based, not an LLM: it only reports what the tools return."""
    t = text.lower()
    if "hospital" in t:
        return {"reply": "Hospitals within 5 km (OpenStreetMap)", "results": hospitals(app, *here)}
    place = re.search(r"\b(?:route|go|way) to (.+)", t)
    if place:
        best = routes(app, here, geocode(app, place[1]), "car")[0]
        return {"reply": f"{best['km']} km, about {best['minutes']} min without traffic data. "
                         f"{len(best['hazards'])} reported hazard(s) on it.", "results": best["hazards"]}
    if any(w in t for w in ("hazard", "pothole", "road")):
        found = [{"kind": i.kind, "status": i.status} for i in nearby_active(app.incidents(), *here, 1000)]
        return {"reply": f"{len(found)} active report(s) within 1 km. No report does not mean safe.", "results": found}
    return {"reply": "Ask about hazards, hospitals, or 'route to <place>'."}


def handle(app, method, path, q, body, name, role):
    arg = lambda k: body[k] if method == "POST" else q[k][0]
    here = lambda: (float(arg("lat")), float(arg("lon")))
    mod = role == "moderator"

    def need_mod():
        if not mod:
            raise PermissionError("moderators only")

    if path == "/api/search":
        return 200, dict(zip(("lat", "lon"), geocode(app, arg("q"))))
    if path == "/api/routes":
        return 200, {"routes": routes(app, here(), (float(arg("to_lat")), float(arg("to_lon"))), arg("mode")),
                     "note": "Fewest reported hazards first. No live traffic or closures."}
    if path == "/api/transport":
        end = (float(arg("to_lat")), float(arg("to_lon")))
        options = {m: {k: v for k, v in routes(app, here(), end, m)[0].items() if k != "line"} for m in PROFILES}
        return 200, {"options": options, "unavailable": "bus, metro, train, taxi and fares: no data source connected"}
    
    if path == "/api/assistant":
        text, key = str(arg("text"))[:300], os.getenv("ANTHROPIC_API_KEY")
        other = os.getenv("LLM_API_KEY")
        provider = os.getenv("LLM_PROVIDER", "").lower()

        if provider == "ollama":
            import ai
            try:
                return 200, {
                    "reply": ai.ask_ollama(app, text, here()),
                    "engine": os.getenv("LLM_MODEL", "qwen3:4b")
                }
            except Exception as e:
                print("========== MOBIGUARD OLLAMA ERROR ==========")
                print(type(e).__name__, str(e))
                import traceback
                traceback.print_exc()
                print("============================================")
                return 200, {
                    **assistant(app, text, here()),
                    "engine": "basic (Ollama error)"
                    }
            print("DEBUG PROVIDER:", repr(provider))
        if other and provider in ("", "openai", "groq", "openai-compatible"):
            import ai
            try:
                return 200, {
                    "reply": ai.ask_openai(app, text, here(), other),
                    "engine": os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
                }
            except (OSError, ValueError, KeyError, IndexError):
                return 200, {
                    **assistant(app, text, here()),
                    "engine": "basic (AI unreachable)"
                }

        if key and provider in ("", "anthropic"):
            import ai
            try:
                return 200, {
                    "reply": ai.ask(app, text, here(), key),
                    "engine": "Claude"
                }
            except (OSError, ValueError, KeyError, IndexError):
                return 200, {
                    **assistant(app, text, here()),
                    "engine": "basic (AI unreachable)"
                }

        return 200, {
            **assistant(app, text, here()),
            "engine": "basic (no AI provider configured)"
        }
    if path == "/api/hospitals":
        return 200, {"hospitals": hospitals(app, *here())}
    
    if path == "/api/places":
        places = nearby_places(
            app,
            *here(),
            category=arg("category") if "category" in (body if method == "POST" else q) else "all",
            radius=arg("radius") if "radius" in (body if method == "POST" else q) else 5000,
            limit=arg("limit") if "limit" in (body if method == "POST" else q) else 20,
        )
        return 200, {"places": places}

    if path == "/api/contacts" and method == "POST":
        put(app, "contact", name, {"name": str(body["name"])[:50], "phone": str(body["phone"])[:20]})
        return 201, {"saved": True}
    if path == "/api/emergency" and method == "POST":
        lat, lon = here()
        rid = put(app, "emergency", name, {"lat": lat, "lon": lon, "status": "pending", "time": time.time()})
        return 201, {"id": rid, "status": "pending", "note": "SIMULATION: nobody has been contacted"}
    if path in {"/api/emergency/confirm", "/api/emergency/cancel"} and method == "POST":
        owner, event = one(app, "emergency", body["id"])
        if owner != name or event["status"] != "pending":
            raise PermissionError("not your pending event")
        event["status"] = "cancelled" if path.endswith("cancel") else "simulated"
        put(app, "emergency", owner, event, body["id"])
        contacts = [d for _, o, d in rows(app, "contact") if o == name] if event["status"] == "simulated" else []
        return 200, {"status": event["status"], "would_notify": contacts, "note": "SIMULATION: nothing sent"}
    if path == "/api/infrastructure" and method == "POST":
        lat, lon = here()
        return 201, {"id": put(app, "place", name, {"name": str(body["name"])[:80], "category": str(body["category"])[:30],
                                                     "lat": lat, "lon": lon, "verified": False})}
    if path == "/api/infrastructure/verify" and method == "POST":
        need_mod()
        owner, place = one(app, "place", body["id"])
        put(app, "place", owner, {**place, "verified": True}, body["id"])
        return 200, {"verified": True}
    if path == "/api/infrastructure":
        return 200, {"places": [{"id": i, **d} for i, _, d in rows(app, "place")]}
    if path in {"/api/evidence", "/api/evidence/share"}:
        owner, item = one(app, "evidence", arg("id"))
        if name != owner and (path.endswith("share") or name not in item["shared"]):
            raise PermissionError("no access to this evidence")
        item["log"].append({"user": name, "action": "share" if path.endswith("share") else "view", "time": time.time()})
        if path.endswith("share"):
            item["shared"].append(str(body["user"]))
        put(app, "evidence", owner, item, arg("id"))
        with open(item["path"], "rb") as f:
            intact = hashlib.file_digest(f, "sha256").hexdigest() == item["sha256"]
        return 200, {"sha256": item["sha256"], "intact": intact, "log": item["log"]}
    if path == "/api/admin/stats":
        need_mod()
        all_ = app.incidents()
        spots = Counter(f"{i.lat:.3f},{i.lon:.3f}" for i in all_)
        return 200, {"by_status": Counter(i.status for i in all_), "by_type": Counter(i.kind for i in all_),
                     "repeat_locations": {k: v for k, v in spots.items() if v > 1},
                     "emergencies": len(rows(app, "emergency"))}
    return 404, {"error": "not found"}
import places, sys
places.install(sys.modules[__name__])