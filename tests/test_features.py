import tempfile, unittest
import detect
from server import App


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.app = App(":memory:")
        self.a, self.b = [self.call("register", {"name": n, "password": "password1"})[1]["token"] for n in ("asha", "bala")]

    def call(self, path, body=None, token=""):
        return self.app.handle("GET" if body is None else "POST", "/api/" + path, body or {}, token)

    def test_route_without_hazard_comes_first(self):
        place = {"kind": "pothole", "lat": 17.0, "lon": 79.005}
        self.call("incidents", place, self.a); self.call("incidents", place, self.b)
        line = lambda lat: {"distance": 1000, "duration": 60 if lat == 17.0 else 90,
                            "geometry": {"coordinates": [[79.0, lat], [79.01, lat]]}}
        self.app.fetch = lambda url: {"routes": [line(17.0), line(17.01)]}  # MOCKED map service
        found = self.call("routes?lat=17&lon=79&to_lat=17&to_lon=79.01&mode=car", token=self.a)[1]["routes"]
        self.assertEqual([len(r["hazards"]) for r in found], [0, 1])

    def test_emergency_is_private(self):
        _, e = self.call("emergency", {"lat": 17, "lon": 79}, self.a)
        self.assertEqual(self.call("emergency/confirm", {"id": e["id"]}, self.b)[0], 403)
        self.assertEqual(self.call("emergency/cancel", {"id": e["id"]}, self.a)[1]["status"], "cancelled")

    def test_detection_and_evidence(self):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"video")
        self.assertIsNone(detect.record(self.app, 0.2, 17, 79, "asha", f.name))
        _, evidence = detect.record(self.app, 0.9, 17, 79, "asha", f.name)
        self.assertEqual(self.call("evidence?id=" + evidence, token=self.b)[0], 403)
        with open(f.name, "ab") as g:
            g.write(b"tampered")
        self.assertFalse(self.call("evidence?id=" + evidence, token=self.a)[1]["intact"])

    def test_admin_needs_moderator(self):
        self.assertEqual(self.call("admin/stats", token=self.a)[0], 403)
