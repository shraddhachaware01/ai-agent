import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Action, Agent
from tools import calculator, search_notes


class CalculatorTests(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(calculator("18 * 7 + 5"), "18 * 7 + 5 = 131")

    def test_rejects_code(self):
        with self.assertRaises(Exception):
            calculator("__import__('os').system('echo hi')")


class SearchTests(unittest.TestCase):
    def test_finds_note(self):
        self.assertIn("18 paid leave days", search_notes("leave policy"))

    def test_clear_miss(self):
        self.assertIn("No note found", search_notes("cricket score"))


class LoopingBrain:
    """A brain that never finishes -- the safety guard must stop it."""

    def decide(self, task, steps):
        return Action(kind="tool", tool="calculator", tool_input="1 + 1",
                      thought="again")


class UnknownToolBrain:
    def decide(self, task, steps):
        if not steps:
            return Action(kind="tool", tool="teleport", tool_input="home",
                          thought="try teleport")
        return Action(kind="final", answer=steps[0].observation, thought="done")


class AgentTests(unittest.TestCase):
    def test_single_tool_task(self):
        result = Agent().run("What is 18 * 7 + 5?")
        self.assertEqual(result.answer, "18 * 7 + 5 = 131")
        self.assertEqual([s.tool for s in result.steps], ["calculator"])

    def test_two_tool_task_in_order(self):
        result = Agent().run("Calculate 12 * 8 and search notes for dsa")
        self.assertEqual([s.tool for s in result.steps],
                         ["calculator", "search_notes"])
        self.assertIn("12 * 8 = 96", result.answer)
        self.assertIn("arrays and hashing", result.answer)

    def test_max_steps_guard(self):
        result = Agent(brain=LoopingBrain(), max_steps=3).run("loop forever")
        self.assertEqual(result.stopped_reason, "max_steps")
        self.assertEqual(len(result.steps), 3)

    def test_unknown_tool_is_observation_not_crash(self):
        result = Agent(brain=UnknownToolBrain()).run("go home")
        self.assertIn("unknown tool", result.answer)


if __name__ == "__main__":
    unittest.main()
