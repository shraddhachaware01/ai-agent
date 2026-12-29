"""Trace/loop behaviour tests for Lesson 1.

Only behaviours the code actually has: steps recorded in order,
max_steps guard, and tool errors/unknown tools becoming observations
instead of crashes.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Action, Agent, format_trace


class RejectedInputBrain:
    """Asks the calculator to run code, then answers from the observation."""

    def decide(self, task, steps):
        if not steps:
            return Action(kind="tool", tool="calculator",
                          tool_input="__import__('os').system('echo hi')",
                          thought="try running code")
        return Action(kind="final", answer=steps[0].observation, thought="done")


class AlwaysToolBrain:
    def decide(self, task, steps):
        return Action(kind="tool", tool="search_notes", tool_input="dsa",
                      thought="search again")


class TraceTests(unittest.TestCase):
    def test_steps_recorded_in_order_with_observations(self):
        result = Agent().run("Calculate 12 * 8 and search notes for dsa")
        self.assertEqual([s.tool for s in result.steps],
                         ["calculator", "search_notes"])
        self.assertEqual(result.steps[0].observation, "12 * 8 = 96")
        self.assertIn("arrays and hashing", result.steps[1].observation)
        self.assertEqual(result.stopped_reason, "final_answer")

    def test_format_trace_shows_think_act_observe_in_order(self):
        task = "Calculate 12 * 8 and search notes for dsa"
        trace = format_trace(task, Agent().run(task))
        positions = [trace.index(marker) for marker in (
            "Step 1 THINK", "Step 1 ACT", "Step 1 OBSERVE",
            "Step 2 THINK", "Step 2 ACT", "Step 2 OBSERVE",
            "Final answer")]
        self.assertEqual(positions, sorted(positions))

    def test_max_steps_guard_stops_loop_and_keeps_trace(self):
        result = Agent(brain=AlwaysToolBrain(), max_steps=2).run("loop")
        self.assertEqual(result.stopped_reason, "max_steps")
        self.assertEqual(len(result.steps), 2)
        self.assertIn("maximum number of steps", result.answer)

    def test_rejected_tool_input_is_observed_not_crashed(self):
        result = Agent(brain=RejectedInputBrain()).run("run code")
        self.assertEqual(len(result.steps), 1)
        self.assertTrue(result.steps[0].observation.startswith("Error:"))
        self.assertEqual(result.answer, result.steps[0].observation)

    def test_unknown_tool_is_observed_not_crashed(self):
        class UnknownBrain:
            def decide(self, task, steps):
                if not steps:
                    return Action(kind="tool", tool="teleport",
                                  tool_input="home", thought="teleport")
                return Action(kind="final", answer=steps[0].observation,
                              thought="done")

        result = Agent(brain=UnknownBrain()).run("go home")
        self.assertIn("unknown tool 'teleport'", result.steps[0].observation)


if __name__ == "__main__":
    unittest.main()
