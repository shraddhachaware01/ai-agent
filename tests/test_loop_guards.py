"""Tests for the loop's safety guards (Lesson 2).

A fake brain lets us force the loop into situations the rule-based brain
never creates: looping forever, naming a tool that does not exist, and
a tool that crashes. The loop must survive all three.
"""

import unittest

from agent import Action, Agent


class LoopingBrain:
    """Never answers; always asks for the same tool."""

    def decide(self, task, steps):
        return Action(kind="tool", tool="calculator", tool_input="1 + 1",
                      thought="again")


class UnknownToolBrain:
    def decide(self, task, steps):
        if steps:
            return Action(kind="final", answer=steps[0].observation)
        return Action(kind="tool", tool="send_email", tool_input="hi",
                      thought="try a tool that does not exist")


class CrashingToolBrain:
    def decide(self, task, steps):
        if steps:
            return Action(kind="final", answer=steps[0].observation)
        return Action(kind="tool", tool="explode", tool_input="",
                      thought="run the crashing tool")


def explode(_input):
    raise RuntimeError("boom")


class TestLoopGuards(unittest.TestCase):
    def test_max_steps_stops_a_looping_brain(self):
        result = Agent(brain=LoopingBrain(), max_steps=3).run("loop")
        self.assertEqual(result.stopped_reason, "max_steps")
        self.assertEqual(len(result.steps), 3)
        self.assertIn("maximum number of steps", result.answer)

    def test_unknown_tool_becomes_an_observation_not_a_crash(self):
        result = Agent(brain=UnknownToolBrain()).run("email someone")
        self.assertEqual(result.stopped_reason, "final_answer")
        self.assertIn("unknown tool 'send_email'", result.steps[0].observation)

    def test_tool_error_becomes_an_observation_not_a_crash(self):
        tools = {"explode": ("always crashes", explode)}
        result = Agent(brain=CrashingToolBrain(), tools=tools).run("go")
        self.assertIn("Error: boom", result.steps[0].observation)
        self.assertEqual(result.answer, "Error: boom")


if __name__ == "__main__":
    unittest.main()
