"""Slice 1: the agent loop.

The one big idea of this project:

    THINK  -> choose the next action (use a tool, or give the final answer)
    ACT    -> run that tool
    OBSERVE-> read the tool result, then think again

The loop repeats until the agent gives a final answer or hits max_steps.
max_steps is a safety guard: an agent must never loop forever.

Honest limit of Slice 1: the "brain" below is a simple rule-based planner,
not an LLM. It exists so you can see and test the loop with no API key.
Slice 2 replaces RuleBrain with a real LLM brain; the loop and tools stay.
"""

import re
from dataclasses import dataclass, field

from tools import calculator, search_notes

TOOLS = {
    "calculator": ("Calculate arithmetic, e.g. 18 * 7 + 5", calculator),
    "search_notes": ("Search the built-in notes for a word or phrase", search_notes),
}


@dataclass
class Action:
    kind: str  # "tool" or "final"
    tool: str = ""
    tool_input: str = ""
    answer: str = ""
    thought: str = ""


@dataclass
class Step:
    thought: str
    tool: str
    tool_input: str
    observation: str


@dataclass
class AgentResult:
    answer: str
    steps: list = field(default_factory=list)
    stopped_reason: str = "final_answer"  # or "max_steps"


class RuleBrain:
    """A tiny offline planner. It only understands the demo task shapes."""

    def decide(self, task: str, steps: list) -> Action:
        used = {s.tool for s in steps}
        text = task.strip()
        lower = text.lower()

        # A task can need two tools, one after the other.
        calc_match = re.search(r"(-?\d+(?:\.\d+)?\s*[-+*/%]\s*-?\d+(?:\.\d+)?"
                               r"(?:\s*[-+*/%]\s*-?\d+(?:\.\d+)?)*)", text)
        search_match = re.search(r"search(?: notes)? for (.+?)(?:\.|$)", lower)

        if calc_match and "calculator" not in used:
            return Action(kind="tool", tool="calculator",
                          tool_input=calc_match.group(1).strip(),
                          thought="This task has a calculation, so I will use the calculator tool.")
        if search_match and "search_notes" not in used:
            query = search_match.group(1).replace(" and calculate", "").strip()
            # In a combined task the maths part may sit after 'and'; keep the
            # search phrase clean by cutting it at ' and ' if digits follow.
            query = re.split(r"\s+and\s+(?=\d|calculate)", query)[0].strip()
            return Action(kind="tool", tool="search_notes", tool_input=query,
                          thought="This task asks about my notes, so I will use the search tool.")
        if steps:
            findings = "; ".join(s.observation for s in steps)
            return Action(kind="final", answer=findings,
                          thought="I have the tool results, so I can answer now.")
        return Action(kind="final",
                      answer="I do not know how to do that yet. "
                             "Try a calculation or 'search notes for ...'.",
                      thought="No tool fits this task.")


class Agent:
    def __init__(self, brain=None, tools=None, max_steps: int = 5):
        self.brain = brain or RuleBrain()
        self.tools = tools or TOOLS
        self.max_steps = max_steps

    def run(self, task: str) -> AgentResult:
        steps = []
        for _ in range(self.max_steps):
            action = self.brain.decide(task, steps)
            if action.kind == "final":
                return AgentResult(answer=action.answer, steps=steps)
            # ACT + OBSERVE. A tool error becomes an observation the agent
            # can see, instead of crashing the whole run.
            if action.tool not in self.tools:
                observation = f"Error: unknown tool '{action.tool}'."
            else:
                try:
                    observation = self.tools[action.tool][1](action.tool_input)
                except Exception as exc:  # tool errors are data, not crashes
                    observation = f"Error: {exc}"
            steps.append(Step(thought=action.thought, tool=action.tool,
                              tool_input=action.tool_input, observation=observation))
        return AgentResult(
            answer="I stopped because I reached the maximum number of steps.",
            steps=steps, stopped_reason="max_steps")


def format_trace(task: str, result: AgentResult) -> str:
    lines = [f"Task: {task}"]
    for i, step in enumerate(result.steps, 1):
        lines.append(f"  Step {i} THINK:   {step.thought}")
        lines.append(f"  Step {i} ACT:     {step.tool}({step.tool_input!r})")
        lines.append(f"  Step {i} OBSERVE: {step.observation}")
    lines.append(f"Final answer: {result.answer}")
    return "\n".join(lines)
