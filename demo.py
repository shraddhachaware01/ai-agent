"""Run the Slice 1 agent.

Usage:
    python3 demo.py
    python3 demo.py "What is 18 * 7 + 5?"
    python3 demo.py "Calculate 12 * 8 and search notes for dsa"
"""

import sys

from agent import Agent, format_trace

DEFAULT_TASKS = [
    "What is 18 * 7 + 5?",
    "Search notes for leave policy",
    "Calculate 12 * 8 and search notes for dsa",
]


def main() -> None:
    tasks = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else DEFAULT_TASKS
    agent = Agent()
    for task in tasks:
        print(format_trace(task, agent.run(task)))
        print()


if __name__ == "__main__":
    main()
