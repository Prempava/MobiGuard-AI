import unittest
from services.api.app.incidents import Incident, nearby_active


class IncidentTests(unittest.TestCase):
    def setUp(self):
        self.i = Incident("pothole", 17.9689, 79.5941)

    def test_same_reporter_does_not_corroborate(self):
        self.i.add_report("a"); self.i.add_report("a")
        self.assertEqual(self.i.status, "unverified")
        self.i.add_report("b")
        self.assertEqual(self.i.status, "corroborated")

    def test_reporter_cannot_self_verify(self):
        self.i.add_report("a")
        with self.assertRaises(PermissionError):
            self.i.verify("a", "moderator")

    def test_nearby_excludes_far_and_unverified(self):
        self.assertEqual(nearby_active([self.i], 17.9689, 79.5941), [])
        self.i.verify("m", "moderator")
        self.assertEqual(nearby_active([self.i], 17.9690, 79.5941), [self.i])
        self.assertEqual(nearby_active([self.i], 18.1, 79.5941), [])

    def test_bad_coordinates(self):
        with self.assertRaises(ValueError):
            Incident("pothole", 100, 0)
