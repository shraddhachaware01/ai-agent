"""FakeLLMBrain: a test double for an LLM brain.

It plays back a script of actions, the way a real LLM would emit tool
calls and a final answer, but with no network and no API key. Tests use
it to prove the loop works unchanged with an LLM-shaped brain, and to
force failures (unknown tools, wrong arguments, repeats) on purpose.

Honest label: this is a script, not a model. Nothing here "thinks".
"""

from agent import Action


class FakeLLMBrain:
    """Script items are Action objects, or dicts like:
    {"tool": "calculator", "args": {"expression": "2 + 2"}}
    {"final": "The answer is 4."}
    """

    def __init__(self, script: list):
        self.script = list(script)
        self.calls = 0

    def decide(self, task: str, steps: list) -> Action:
        self.calls += 1
        if not self.script:
            findings = "; ".join(s.observation for s in steps)
            return Action(kind="final",
                          answer=findings or "No scripted action left.",
                          thought="Script finished; answering from observations.")
        item = self.script.pop(0)
        if isinstance(item, Action):
            return item
        if "final" in item:
            return Action(kind="final", answer=item["final"],
                          thought=item.get("thought", "I can answer now."))
        args = item.get("args")
        tool_input = item.get("input", "")
        if args and not tool_input:
            # First string value, so the trace stays readable. The loop
            # still validates the structured args by name.
            tool_input = next((v for v in args.values() if isinstance(v, str)), "")
        return Action(kind="tool", tool=item["tool"], tool_input=tool_input,
                      tool_args=args,
                      thought=item.get("thought", f"Calling {item['tool']}."))
