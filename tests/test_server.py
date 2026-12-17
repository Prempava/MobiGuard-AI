import json, threading, unittest
from urllib.request import Request, urlopen
from server import App, make_server

PLACE = {"kind": "pothole", "lat": 17.9689, "lon": 79.5941}
NEAR = "/api/incidents?lat=17.9689&lon=79.5941"


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.app = App(":memory:")

    def user(self, name):
        return self.app.handle("POST", "/api/register", {"name": name, "password": "password1"}, "")[1]["token"]

    def test_report_verify_warn(self):
        a, b, m = self.user("asha"), self.user("bala"), self.user("mod")
        self.app.db.execute("UPDATE users SET role='moderator' WHERE name='mod'")
        _, made = self.app.handle("POST", "/api/incidents", PLACE, a)
        self.assertEqual(self.app.handle("POST", "/api/verify", made, b)[0], 403)
        self.assertEqual(self.app.handle("POST", "/api/verify", made, m)[1], {"status": "verified", "memory": "not configured"})
        self.assertEqual(self.app.handle("GET", NEAR, {}, b)[1]["incidents"][0]["status"], "verified")
        self.app.handle("POST", "/api/resolve", made, m)
        self.assertEqual(self.app.handle("GET", NEAR, {}, b)[1]["incidents"], [])

    def test_auth_and_validation(self):
        a = self.user("asha")
        self.assertEqual(self.app.handle("GET", NEAR, {}, "bad")[0], 401)
        self.assertEqual(self.app.handle("POST", "/api/login", {"name": "asha", "password": "wrongpass"}, "")[0], 401)
        self.assertEqual(self.app.handle("POST", "/api/incidents", {**PLACE, "lat": 999}, a)[0], 400)

    def test_real_http(self):
        ready, port = threading.Event(), []

        def run():  # SQLite must be used in the thread that opened it
            server = make_server(App(":memory:"), 0)
            port.append(server.server_port); ready.set()
            server.handle_request(); server.handle_request(); server.server_close()

        thread = threading.Thread(target=run, daemon=True); thread.start(); ready.wait(5)
        base = f"http://127.0.0.1:{port[0]}"
        self.assertIn(b"MobiGuard", urlopen(base + "/", timeout=5).read())
        body = json.dumps({"name": "asha", "password": "password1"}).encode()
        self.assertIn("token", json.load(urlopen(Request(base + "/api/register", body), timeout=5)))
        thread.join(5)
