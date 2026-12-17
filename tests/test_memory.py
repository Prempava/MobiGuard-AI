"""MOCKED tests: they check our logic, not a live Hindsight server."""
import unittest
from unittest.mock import MagicMock
from services.api.app.incidents import Incident
from services.memory.service import MemoryUnavailable, PersonalMemory, RoadMemory


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.client = MagicMock()

    def test_road_retain_hides_reporter_and_needs_verification(self):
        i = Incident("pothole", 1, 1)
        i.add_report("secret-user")
        with self.assertRaises(ValueError):
            RoadMemory(self.client).retain(i)
        i.verify("m", "moderator")
        RoadMemory(self.client).retain(i)
        self.assertNotIn("secret-user", str(self.client.retain.call_args))

    def test_empty_recall_makes_no_call(self):
        self.assertEqual(RoadMemory(self.client).recall([]), [])
        self.client.recall.assert_not_called()

    def test_users_get_separate_banks(self):
        PersonalMemory(self.client, "a").retain("prefers bus", consent=True)
        PersonalMemory(self.client, "b").recall("transport")
        self.assertNotEqual(self.client.retain.call_args.kwargs["bank_id"],
                            self.client.recall.call_args.kwargs["bank_id"])

    def test_consent_required(self):
        with self.assertRaises(PermissionError):
            PersonalMemory(self.client, "a").retain("x", consent=False)

    def test_failures_are_reported(self):
        self.client.retain.side_effect = self.client.recall.side_effect = ConnectionError()
        memory = PersonalMemory(self.client, "a")
        with self.assertRaises(MemoryUnavailable):
            memory.retain("x", consent=True)
        with self.assertRaises(MemoryUnavailable):
            memory.recall("x")
