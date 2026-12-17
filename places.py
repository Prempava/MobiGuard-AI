"""Returns real map places for the assistant, so the page can mark them."""
import json
import os
import re
import time
from urllib.request import Request, urlopen

WORDS = {
    "fuel": r"petrol|diesel|fuel|gas station|petrol bunk",
    "hotel": r"hotels?|lodge|place to stay|accommodation",
    "restaurant": r"restaurants?|food|cafes?|hungry|eat",
    "ev_charging": r"ev charg\w*|charging station",
    "vehicle_repair": r"mechanic|puncture|car repair|tyres?|garage",
    "parking": r"parking",
    "toilets": r"toilets?|washrooms?|restrooms?",
    "hospital": r"hospitals?",
    "medical": r"clinics?|pharmacy|pharmacies|medical|doctors?|chemist",
    "bank_atm": r"atms?|banks?",
    "emergency": r"police|fire station",
    "bus_stop": r"bus[ -]?stops?|bus[ -]?stands?|bus[ -]?stations?",
    "train_station": r"railway stations?|train stations?",
    "taxi": r"taxi|cab stand",
}
# These need the normal assistant (routing, hazards, safety questions).
OTHER = r"\b(route|directions?|way to|go to|along|safe|safety|hazards?|potholes?|road)\b"


def categories(text):
    t = text.lower()
    if re.search(OTHER, t):
        return []
    found = [c for c, words in WORDS.items() if re.search(rf"\b(?:{words})\b", t)]
    if not found and re.search(r"everything|all (places|services)", t):
        return ["all"]
    return found


SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
CACHE = {}  # url -> (time, data); avoids repeating the same request


def fetch(url, opener=urlopen):
    """GET for routing and search; place queries try each Overpass server once."""
    agent = {"User-Agent": "MobiGuard-AI-student-project/0.1 " + os.getenv("OSM_CONTACT", "")}
    saved = CACHE.get(url)
    if saved and time.time() - saved[0] < 600:
        return saved[1]
    base, _, query = url.partition("?data=")
    targets = SERVERS if base.endswith("/api/interpreter") else [None]
    for server in targets:
        request = Request(server, ("data=" + query).encode(), agent) if server else Request(url, headers=agent)
        try:
            with opener(request, timeout=30) as r:
                data = json.load(r)
            if "error" in str(data.get("remark", "") if isinstance(data, dict) else ""):
                raise OSError(data["remark"])
            CACHE[url] = (time.time(), data)
            return data
        except (OSError, ValueError) as e:
            print("MAP SERVICE ERROR:", server or url.split("?")[0], "->", e)
    raise OSError("map service unavailable")


def install(features):
    search, handle = features.nearby_places, features.handle
    found = []  # safe because server.py handles one request at a time

    def nearby_places(*args, **kwargs):
        results = search(*args, **kwargs)
        found.extend(results)
        return results

    def new_handle(app, method, path, q, body, name, role):
        if body.get("mode") == "cycle":
            body = {**body, "mode": "bike"}
        if q.get("mode") == ["cycle"]:
            q = {**q, "mode": ["bike"]}
        if path != "/api/assistant":
            return handle(app, method, path, q, body, name, role)
        found.clear()
        wanted = categories(str(body["text"]))
        if not wanted:  # the AI answers; keep any places its tools looked up
            code, data = handle(app, method, path, q, body, name, role)
            return code, {**data, "places": unique(found)}
        km = re.search(r"(\d+(?:\.\d+)?)\s*km", str(body["text"]).lower())
        radius = int(min(max(float(km[1]) * 1000, 100), 50000)) if km else 5000
        failed = []
        for category in wanted:
            try:
                nearby_places(app, body["lat"], body["lon"], category=category, radius=radius)
            except (OSError, ValueError):
                failed.append(category)
        places = unique(found)
        reply = f"Marked {len(places)} mapped place(s) within {radius / 1000:g} km (straight-line)."
        if failed:
            reply += f" Could not load: {', '.join(failed)}. Try again shortly."
        return 200, {"reply": reply, "places": places, "engine": "OpenStreetMap data"}

    features.nearby_places, features.handle, features.http_json = nearby_places, new_handle, fetch


def unique(places):
    return list({(p["osm_type"], p["osm_id"]): p for p in places}.values())
