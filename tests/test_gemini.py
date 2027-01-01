"""Gemini slice: mocked transport only. No real API call in tests."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Agent, Step
from gemini_brain import DEFAULT_MODEL, GeminiBrain
from tools import NoteStore


def function_call_response(name, args):
    return {"candidates": [{"content": {"parts": [
        {"functionCall": {"name": name, "args": args}}]}}]}


def text_response(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


class GeminiBrainTests(unittest.TestCase):
    def test_function_call_becomes_a_tool_action(self):
        seen = {}

        def transport(url, headers, payload):
            seen["url"] = url
            seen["headers"] = headers
            seen["payload"] = payload
            return function_call_response("calculator",
                                          {"expression": "18 * 7 + 5"})

        brain = GeminiBrain(api_key="test-key", transport=transport)
        action = brain.decide("What is 18 * 7 + 5?", [])
        self.assertEqual(action.kind, "tool")
        self.assertEqual(action.tool, "calculator")
        self.assertEqual(action.tool_args, {"expression": "18 * 7 + 5"})
        # Key travels in the header, never in the URL.
        self.assertEqual(seen["headers"]["x-goog-api-key"], "test-key")
        self.assertNotIn("test-key", seen["url"])
        # All three tools are declared to the model.
        names = [d["name"] for d in
                 seen["payload"]["tools"][0]["functionDeclarations"]]
        self.assertEqual(names, ["calculator", "search_notes", "save_note"])

    def test_text_becomes_a_final_answer(self):
        brain = GeminiBrain(api_key="k",
                            transport=lambda *a: text_response("Hello."))
        action = brain.decide("hi", [])
        self.assertEqual((action.kind, action.answer), ("final", "Hello."))

    def test_observations_are_sent_back_as_function_responses(self):
        brain = GeminiBrain(api_key="k", transport=lambda *a: text_response("ok"))
        steps = [Step(thought="", tool="calculator",
                      tool_input="2 + 2", observation="2 + 2 = 4")]
        payload = brain.build_payload("What is 2 + 2?", steps)
        roles = [c["role"] for c in payload["contents"]]
        self.assertEqual(roles, ["user", "model", "user"])
        response = payload["contents"][2]["parts"][0]["functionResponse"]
        self.assertEqual(response["response"]["result"], "2 + 2 = 4")

    def test_history_uses_declared_arg_names_and_echoes_signature(self):
        brain = GeminiBrain(api_key="test-key",
                            transport=lambda *a: text_response("ok"))
        steps = [Step(thought="", tool="search_notes", tool_input="dsa",
                      observation="found", thought_signature="sig-1")]
        payload = brain.build_payload("Search notes for dsa", steps)
        part = payload["contents"][1]["parts"][0]
        # Declared argument name is "query", never a generic "input".
        self.assertEqual(part["functionCall"]["args"], {"query": "dsa"})
        self.assertEqual(part["thoughtSignature"], "sig-1")

    def test_default_model_is_not_the_shut_down_one(self):
        # gemini-2.0-flash was shut down 2026-06-01 (404 on live calls).
        self.assertNotIn("2.0", DEFAULT_MODEL)

    def test_missing_key_is_an_honest_final_answer(self):
        brain = GeminiBrain(api_key="", transport=lambda *a: text_response("x"))
        action = brain.decide("hi", [])
        self.assertEqual(action.kind, "final")
        self.assertIn("GEMINI_API_KEY is not set", action.answer)

    def test_transport_failure_is_reported_not_raised(self):
        def boom(*_args):
            raise RuntimeError("network down")

        brain = GeminiBrain(api_key="k", transport=boom)
        action = brain.decide("hi", [])
        self.assertIn("Gemini request failed", action.answer)

    def test_gemini_brain_drives_the_loop_with_mock_transport(self):
        replies = [function_call_response("calculator",
                                          {"expression": "6 * 7"}),
                   text_response("6 * 7 = 42.")]
        brain = GeminiBrain(api_key="k",
                            transport=lambda *a: replies.pop(0))
        result = Agent(brain=brain, note_store=NoteStore(),
                       approval_callback=lambda _t: True).run("What is 6 * 7?")
        self.assertEqual([s.tool for s in result.steps], ["calculator"])
        self.assertEqual(result.answer, "6 * 7 = 42.")


if __name__ == "__main__":
    unittest.main()
