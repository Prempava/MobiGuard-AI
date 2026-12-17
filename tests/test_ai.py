import unittest
import ai
from server import App


class AITests(unittest.TestCase):
    def test_tool_loop_with_mocked_model(self):
        sent = []

        def send(payload, key):  # MOCKED: no real model call
            sent.append(len(payload["messages"]))
            if len(sent) == 1:
                return {"content": [{"type": "tool_use", "id": "t1", "name": "hazards", "input": {}}]}
            self.assertEqual(payload["messages"][-1]["content"][0]["tool_use_id"], "t1")
            return {"content": [{"type": "text", "text": "No reports nearby."}]}

        self.assertEqual(ai.ask(App(":memory:"), "hazards?", (17, 79), "k", send), "No reports nearby.")
        self.assertEqual(sent, [1, 3])


class OpenAIStyleTests(unittest.TestCase):
    def test_tool_loop_with_mocked_model(self):
        def send(payload, key):  # MOCKED: no real model call
            if payload["messages"][-1]["role"] == "user":
                call = {"id": "c1", "type": "function", "function": {"name": "hazards", "arguments": "{}"}}
                return {"choices": [{"message": {"content": None, "tool_calls": [call]}}]}
            self.assertEqual(payload["messages"][-1]["tool_call_id"], "c1")
            return {"choices": [{"message": {"content": "No reports nearby."}}]}

        self.assertEqual(ai.ask_openai(App(":memory:"), "hazards?", (17, 79), "k", send), "No reports nearby.")
