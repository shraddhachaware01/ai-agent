"""Safety slice: wrong arguments, timeout, repeated steps."""

import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Agent
from brains import FakeLLMBrain
from tools import NoteStore


def agent_with(brain, **kwargs):
    return Agent(brain=brain, note_store=NoteStore(),
                 approval_callback=lambda _t: True, **kwargs)


class SafetyTests(unittest.TestCase):
    def test_wrong_argument_name_is_an_observation(self):
        brain = FakeLLMBrain([
            {"tool": "calculator", "args": {"expr": "2 + 2"}},
            {"final": "I used the wrong argument name."},
        ])
        result = agent_with(brain).run("add")
        self.assertIn("wrong arguments", result.steps[0].observation)
        self.assertIn("expression", result.steps[0].observation)

    def test_empty_input_is_an_observation(self):
        brain = FakeLLMBrain([
            {"tool": "search_notes", "args": {"query": "   "}},
            {"final": "Empty query."},
        ])
        result = agent_with(brain).run("search")
        self.assertIn("wrong arguments", result.steps[0].observation)

    def test_non_string_argument_is_an_observation(self):
        brain = FakeLLMBrain([
            {"tool": "calculator", "args": {"expression": 42}},
            {"final": "Not a string."},
        ])
        result = agent_with(brain).run("add")
        self.assertIn("must be a string", result.steps[0].observation)

    def test_slow_tool_times_out_instead_of_hanging(self):
        def slow(_input):
            time.sleep(2)
            return "too late"

        brain = FakeLLMBrain([
            {"tool": "slow", "input": "go"},
            {"final": "It timed out."},
        ])
        tools = {"slow": ("sleeps", slow)}
        start = time.time()
        result = Agent(brain=brain, tools=tools, tool_timeout=0.2).run("go")
        self.assertLess(time.time() - start, 1.5)
        self.assertIn("timed out", result.steps[0].observation)

    def test_repeated_identical_step_is_blocked(self):
        calls = {"count": 0}

        def counting(_input):
            calls["count"] += 1
            return "counted"

        brain = FakeLLMBrain([
            {"tool": "count", "input": "same"},
            {"tool": "count", "input": "same"},
            {"tool": "count", "input": "same"},
            {"final": "Stopped repeating."},
        ])
        tools = {"count": ("counts calls", counting)}
        result = Agent(brain=brain, tools=tools, repeat_limit=2).run("repeat")
        self.assertEqual(calls["count"], 2)  # third call never executed
        self.assertIn("repeated step blocked", result.steps[2].observation)
        self.assertEqual(result.answer, "Stopped repeating.")


if __name__ == "__main__":
    unittest.main()
