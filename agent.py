"""The agent loop, plus the swappable-brain interface.

The one big idea of this project:

    THINK  -> choose the next action (use a tool, or give the final answer)
    ACT    -> run that tool
    OBSERVE-> read the tool result, then think again

The loop repeats until the agent gives a final answer or a safety guard
stops it. Guards: max_steps, unknown tool, wrong arguments, tool crash,
tool timeout, and repeated identical steps. Every failure becomes an
observation the brain can see -- never a hang, never a silent crash.

Brains are swappable: any object with decide(task, steps) -> Action is
a brain (see the Brain protocol). RuleBrain is the offline default,
FakeLLMBrain (brains.py) is a test double, GeminiBrain (gemini_brain.py)
calls the real Gemini API. The loop does not change between them.
"""

import re
import threading
from dataclasses import dataclass, field
from typing import Callable, Protocol, runtime_checkable

from tools import NoteStore, calculator, make_save_note, search_notes


@dataclass
class Action:
    kind: str  # "tool" or "final"
    tool: str = ""
    tool_input: str = ""
    tool_args: dict | None = None  # structured args, e.g. from Gemini
    answer: str = ""
    thought: str = ""
    thought_signature: str = ""  # Gemini 3 echo-back token, if supplied


@dataclass
class Step:
    thought: str
    tool: str
    tool_input: str
    observation: str
    thought_signature: str = ""


@dataclass
class AgentResult:
    answer: str
    steps: list = field(default_factory=list)
    stopped_reason: str = "final_answer"  # or "max_steps"


@runtime_checkable
class Brain(Protocol):
    """The brain interface. Rule, fake-LLM and Gemini brains all fit it."""

    def decide(self, task: str, steps: list) -> Action:
        ...


@dataclass
class Tool:
    description: str
    func: Callable[[str], str]
    arg_name: str = "input"      # argument name an LLM must supply
    required_input: bool = True  # empty/wrong input is a validation error


def cli_approval(text: str) -> bool:
    """Default human approval: ask in the terminal."""
    reply = input(f"Approve saving this note? {text!r} [y/N] ").strip().lower()
    return reply in ("y", "yes")


def default_tools(approval_callback=None, note_store=None) -> dict:
    store = note_store if note_store is not None else NoteStore("saved_notes.txt")
    approve = approval_callback if approval_callback is not None else cli_approval
    return {
        "calculator": Tool("Calculate arithmetic, e.g. 18 * 7 + 5",
                           calculator, arg_name="expression"),
        "search_notes": Tool("Search the built-in notes for a word or phrase",
                             search_notes, arg_name="query"),
        "save_note": Tool("Save a note. Needs human approval first.",
                          make_save_note(store, approve), arg_name="text"),
    }


# Backwards-compatible name from Slice 1 (no approval wiring; tests and
# the demo build their own registry through Agent instead).
TOOLS = {
    "calculator": ("Calculate arithmetic, e.g. 18 * 7 + 5", calculator),
    "search_notes": ("Search the built-in notes for a word or phrase", search_notes),
}


class RuleBrain:
    """A tiny offline planner. It only understands the demo task shapes.

    Honest label: this is rules, not an LLM.
    """

    def decide(self, task: str, steps: list) -> Action:
        used = {s.tool for s in steps}
        text = task.strip()
        lower = text.lower()

        save_match = re.search(r"save note:?\s+(.+?)(?:\.|$)", text, re.IGNORECASE)
        calc_match = re.search(r"(-?\d+(?:\.\d+)?\s*[-+*/%]\s*-?\d+(?:\.\d+)?"
                               r"(?:\s*[-+*/%]\s*-?\d+(?:\.\d+)?)*)", text)
        search_match = re.search(r"search(?: notes)? for (.+?)(?:\.|$)", lower)

        if save_match and "save_note" not in used:
            return Action(kind="tool", tool="save_note",
                          tool_input=save_match.group(1).strip(),
                          thought="This task asks to save a note; a human must approve it.")
        if calc_match and "calculator" not in used:
            return Action(kind="tool", tool="calculator",
                          tool_input=calc_match.group(1).strip(),
                          thought="This task has a calculation, so I will use the calculator tool.")
        if search_match and "search_notes" not in used:
            query = re.split(r"\s+and\s+(?=\d|calculate)",
                             search_match.group(1).strip())[0].strip()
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


def _normalize_tool(entry) -> Tool:
    if isinstance(entry, Tool):
        return entry
    if isinstance(entry, tuple):  # old (description, func) shape
        return Tool(description=entry[0], func=entry[1], required_input=False)
    return Tool(description="", func=entry, required_input=False)


class Agent:
    def __init__(self, brain=None, tools=None, max_steps: int = 5,
                 tool_timeout: float = 5.0, repeat_limit: int = 2,
                 approval_callback=None, note_store=None):
        self.brain = brain or RuleBrain()
        self.note_store = note_store if note_store is not None else NoteStore("saved_notes.txt")
        raw = tools if tools is not None else default_tools(approval_callback,
                                                            self.note_store)
        self.tools = {name: _normalize_tool(t) for name, t in raw.items()}
        self.max_steps = max_steps
        self.tool_timeout = tool_timeout
        self.repeat_limit = repeat_limit

    def _run_tool(self, tool: Tool, tool_input: str) -> str:
        """Run one tool with a timeout. Errors become observations."""
        outcome: dict = {}

        def target():
            try:
                outcome["value"] = tool.func(tool_input)
            except Exception as exc:  # tool errors are data, not crashes
                outcome["value"] = f"Error: {exc}"

        worker = threading.Thread(target=target, daemon=True)
        worker.start()
        worker.join(self.tool_timeout)
        if worker.is_alive():
            return (f"Error: tool timed out after {self.tool_timeout:g} seconds. "
                    "It may still be running in the background; "
                    "the agent did not wait for it.")
        return str(outcome.get("value", "Error: tool produced no result."))

    def _act(self, action: Action, steps: list) -> str:
        """ACT + OBSERVE, with every safety guard. Always returns text."""
        if action.tool not in self.tools:
            return f"Error: unknown tool '{action.tool}'."
        tool = self.tools[action.tool]

        # Wrong arguments: structured args must carry the expected name,
        # and required input must be a non-empty string.
        if action.tool_args is not None:
            if not isinstance(action.tool_args, dict) or \
                    tool.arg_name not in action.tool_args:
                return (f"Error: wrong arguments for '{action.tool}': "
                        f"expected '{tool.arg_name}'.")
            value = action.tool_args[tool.arg_name]
            if not isinstance(value, str):
                return (f"Error: wrong arguments for '{action.tool}': "
                        f"'{tool.arg_name}' must be a string.")
            action.tool_input = value
        if tool.required_input and (not isinstance(action.tool_input, str)
                                    or not action.tool_input.strip()):
            return (f"Error: wrong arguments for '{action.tool}': "
                    f"'{tool.arg_name}' must be a non-empty string.")

        # Repeated identical steps: block execution after repeat_limit
        # identical consecutive calls, but still record an observation.
        identical = 0
        for step in reversed(steps):
            if step.tool == action.tool and step.tool_input == action.tool_input:
                identical += 1
            else:
                break
        if identical >= self.repeat_limit:
            return (f"Error: repeated step blocked: '{action.tool}' was already "
                    f"called {identical} times with the same input. "
                    "Try a different step or give the final answer.")

        return self._run_tool(tool, action.tool_input)

    def run(self, task: str) -> AgentResult:
        steps: list[Step] = []
        for _ in range(self.max_steps):
            action = self.brain.decide(task, steps)
            if action.kind == "final":
                return AgentResult(answer=action.answer, steps=steps)
            observation = self._act(action, steps)
            steps.append(Step(thought=action.thought, tool=action.tool,
                              tool_input=action.tool_input,
                              observation=observation,
                              thought_signature=action.thought_signature))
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
