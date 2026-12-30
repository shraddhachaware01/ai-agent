"""Run the agent.

Usage:
    python3 demo.py
    python3 demo.py "What is 18 * 7 + 5?"
    python3 demo.py --brain fake "Calculate 12 * 8 and search notes for dsa"
    GEMINI_API_KEY=... python3 demo.py --brain gemini "What is 18 * 7 + 5?"

Brains: rule (offline default, not an LLM), fake (scripted test double),
gemini (real API; key only from the GEMINI_API_KEY environment variable).
save_note asks for approval in the terminal before writing anything.
"""

import argparse

from agent import Agent, RuleBrain, format_trace
from brains import FakeLLMBrain

DEFAULT_TASKS = [
    "What is 18 * 7 + 5?",
    "Search notes for leave policy",
    "Calculate 12 * 8 and search notes for dsa",
]


def make_brain(name: str):
    if name == "gemini":
        from gemini_brain import GeminiBrain
        return GeminiBrain()
    if name == "fake":
        return FakeLLMBrain([
            {"tool": "calculator", "args": {"expression": "12 * 8"}},
            {"tool": "search_notes", "args": {"query": "dsa"}},
            {"final": "12 * 8 = 96, and the DSA plan starts with arrays and hashing."},
        ])
    return RuleBrain()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ai-agent demo.")
    parser.add_argument("--brain", choices=["rule", "fake", "gemini"],
                        default="rule")
    parser.add_argument("task", nargs="*", help="Task text (optional)")
    args = parser.parse_args()

    if args.task:
        tasks = [" ".join(args.task)]
    elif args.brain == "fake":
        tasks = ["Calculate 12 * 8 and search notes for dsa"]
    else:
        tasks = DEFAULT_TASKS
    for task in tasks:
        agent = Agent(brain=make_brain(args.brain))
        print(format_trace(task, agent.run(task)))
        print()


if __name__ == "__main__":
    main()
