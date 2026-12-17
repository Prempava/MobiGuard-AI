"""Local demo server (standard library only): python server.py"""
import hashlib, hmac, json, os, re, secrets, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import features

from services.api.app.incidents import Incident, distance_m, nearby_active
from services.memory.service import MemoryUnavailable, PersonalMemory, RoadMemory, hindsight_from_env

KINDS = {"pothole", "waterlogging", "roadblock", "construction", "accident", "debris"}


def hashed(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


class App:
    def __init__(self, path="mobiguard.db", memory_client=None):
        self.db, self.memory = sqlite3.connect(path), memory_client
        self.fetch = features.http_json
        features.init(self.db)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt TEXT, hash TEXT, role TEXT DEFAULT 'user');
            CREATE TABLE IF NOT EXISTS tokens(token TEXT PRIMARY KEY, name TEXT);
            CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY, kind TEXT, lat REAL, lon REAL,
              description TEXT, status TEXT, reporters TEXT);""")

    def incidents(self):
        return [Incident(k, a, o, d, i, s, set(json.loads(r)))
                for i, k, a, o, d, s, r in self.db.execute("SELECT * FROM incidents")]

    def save(self, i):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO incidents VALUES(?,?,?,?,?,?,?)",
                            (i.id, i.kind, i.lat, i.lon, i.description, i.status, json.dumps(sorted(i.reporters))))

    def remember(self, fn):
        """Run a memory operation and say honestly what happened."""
        if not self.memory:
            return "not configured", []
        try:
            return "ok", fn() or []
        except MemoryUnavailable:
            return "unavailable", []

    def handle(self, method, url, body, token):
        u = urlparse(url)
        route = (method, u.path)
        try:
            if route in {("POST", "/api/register"), ("POST", "/api/login")}:
                return self.auth(u.path, body)
            row = self.db.execute("SELECT u.name,u.role FROM tokens t JOIN users u USING(name) WHERE token=?", (token,)).fetchone()
            if not row:
                return 401, {"error": "please log in"}
            name, role = row
            if route == ("POST", "/api/incidents"):
                if body["kind"] not in KINDS:
                    raise ValueError("unknown incident type")
                new = Incident(body["kind"], float(body["lat"]), float(body["lon"]), str(body.get("description", ""))[:300])
                same = [i for i in self.incidents() if i.kind == new.kind and i.status not in {"resolved", "rejected"}
                        and distance_m(i.lat, i.lon, new.lat, new.lon) <= 30]
                i = same[0] if same else new
                i.add_report(name)
                self.save(i)
                return 201, {"id": i.id, "status": i.status}
            if route == ("GET", "/api/incidents"):
                q = parse_qs(u.query)
                lat, lon = float(q["lat"][0]), float(q["lon"][0])
                near = [i for i in self.incidents() if distance_m(lat, lon, i.lat, i.lon) <= 1000 and i.status != "resolved"]
                ids = [i.id for i in nearby_active(near, lat, lon, 1000)]
                state, notes = self.remember(lambda: RoadMemory(self.memory).recall(ids)) if ids else ("not needed", [])
                return 200, {"memory": state, "notes": notes, "role": role, "incidents": [
                    {"id": i.id, "kind": i.kind, "lat": i.lat, "lon": i.lon, "status": i.status,
                     "description": i.description, "distance": round(distance_m(lat, lon, i.lat, i.lon))} for i in near]}
            if route in {("POST", "/api/verify"), ("POST", "/api/resolve")}:
                i = next(x for x in self.incidents() if x.id == body["id"])
                if u.path == "/api/verify":
                    i.verify(name, role)
                elif role == "moderator":
                    i.status = "resolved"
                else:
                    raise PermissionError("moderators only")
                self.save(i)
                return 200, {"status": i.status, "memory": self.remember(lambda: RoadMemory(self.memory).retain(i))[0]}
            if route == ("POST", "/api/preferences"):
                if body.get("consent") is not True:
                    raise PermissionError("consent required")
                return 200, {"memory": self.remember(lambda: PersonalMemory(self.memory, name).retain(str(body["text"])[:300], True))[0]}
            if route == ("GET", "/api/preferences"):
                state, notes = self.remember(lambda: PersonalMemory(self.memory, name).recall("travel preferences"))
                return 200, {"memory": state, "notes": notes}
            return features.handle(self, method, u.path, parse_qs(u.query), body, name, role)
        except PermissionError as e:
            return 403, {"error": str(e)}
        except (KeyError, ValueError, TypeError, StopIteration):
            return 400, {"error": "invalid request"}
        except OSError:
            return 502, {"error": "map service or file unavailable"}

    def auth(self, path, body):
        name, password = str(body["name"]), str(body["password"])
        if not re.fullmatch(r"\w{3,30}", name) or len(password) < 8:
            return 400, {"error": "name: 3+ letters or digits; password: 8+ characters"}
        row = self.db.execute("SELECT salt,hash FROM users WHERE name=?", (name,)).fetchone()
        with self.db:
            if path == "/api/register":
                if row:
                    return 409, {"error": "name taken"}
                salt = secrets.token_hex(16)
                self.db.execute("INSERT INTO users(name,salt,hash) VALUES(?,?,?)", (name, salt, hashed(password, salt)))
            elif not row or not hmac.compare_digest(row[1], hashed(password, row[0])):
                return 401, {"error": "wrong name or password"}
            token = secrets.token_urlsafe(32)
            self.db.execute("INSERT INTO tokens VALUES(?,?)", (token, name))
        return 200, {"token": token}


def make_server(app, port=8000):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, data, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def api(self):
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 <= size <= 10_000:
                    raise ValueError
                body = json.loads(self.rfile.read(size) or "{}")
            except ValueError:
                return self.reply(400, b'{"error":"bad body"}')
            code, data = app.handle(self.command, self.path, body, self.headers.get("Authorization", ""))
            self.reply(code, json.dumps(data).encode())

        def do_GET(self):
            if self.path == "/":
                with open(os.path.join(os.path.dirname(__file__), "apps/web/index.html"), "rb") as f:
                    return self.reply(200, f.read(), "text/html; charset=utf-8")
            self.api()

        do_POST = api

    return HTTPServer(("127.0.0.1", port), Handler)


def load_env(path):
    """Read KEY=value lines; values already set in the terminal win."""
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                key, sep, value = line.strip().partition("=")
                value = value.strip().strip("\"'")
                if sep and value and value != "replace-me" and not key.startswith("#"):
                    os.environ.setdefault(key.strip(), value)


if __name__ == "__main__":
    load_env(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    app = App()
    if sys.argv[1:2] == ["promote"]:
        with app.db:
            n = app.db.execute("UPDATE users SET role='moderator' WHERE name=?", (sys.argv[2],)).rowcount
        print("promoted" if n else "no such user")
    else:
        if os.getenv("HINDSIGHT_API_URL"):
            app.memory = hindsight_from_env()
        print("Open http://127.0.0.1:8000  (memory:", "on)" if app.memory else "off)")
        make_server(app).serve_forever()
