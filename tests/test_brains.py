"""LLM interface slice: one loop, swappable brains."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Agent, Brain, RuleBrain
from brains import FakeLLMBrain
from gemini_brain import GeminiBrain
from tools import NoteStore


class BrainInterfaceTests(unittest.TestCase):
    def test_all_brains_fit_the_interface(self):
        for brain in (RuleBrain(), FakeLLMBrain([]),
                      GeminiBrain(api_key="test", transport=lambda *a: {})):
            self.assertIsInstance(brain, Brain)

    def test_fake_llm_brain_drives_the_same_loop(self):
        brain = FakeLLMBrain([
            {"tool": "calculator", "args": {"expression": "12 * 8"}},
            {"tool": "search_notes", "args": {"query": "dsa"}},
            {"final": "96, and DSA starts with arrays."},
        ])
        result = Agent(brain=brain, note_store=NoteStore(),
                       approval_callback=lambda _t: True).run("combined task")
        self.assertEqual([s.tool for s in result.steps],
                         ["calculator", "search_notes"])
        self.assertIn("12 * 8 = 96", result.steps[0].observation)
        self.assertEqual(result.answer, "96, and DSA starts with arrays.")

    def test_rule_and_fake_brains_reach_same_tool_result(self):
        task = "What is 18 * 7 + 5?"
        rule = Agent(note_store=NoteStore(),
                     approval_callback=lambda _t: True).run(task)
        fake = Agent(brain=FakeLLMBrain([
            {"tool": "calculator", "args": {"expression": "18 * 7 + 5"}}]),
            note_store=NoteStore(),
            approval_callback=lambda _t: True).run(task)
        self.assertEqual(rule.steps[0].observation, fake.steps[0].observation)


if __name__ == "__main__":
    unittest.main()
