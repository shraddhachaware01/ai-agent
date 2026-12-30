# AI Agent — built slice by slice

A learning project: how does an AI agent actually work, from the inside?
Built one small, tested slice at a time. Private while learning; it will
be published when every part can be explained without notes.

## Slice 1 — the agent loop (done)

The one big idea:

    THINK -> choose the next action
    ACT -> run a tool
    OBSERVE -> read the tool result, then think again

The loop repeats until the agent answers, or a safety guard
(`max_steps`) stops it. An agent must never loop forever.

Tools in this slice:

- `calculator` — safe arithmetic (no `eval`, code is rejected)
- `search_notes` — search a small set of built-in notes

A task can use two tools one after the other, for example:
"Calculate 12 * 8 and search notes for dsa".

### Honest limit

Slice 1 uses a simple rule-based planner ("brain"), **not an LLM**.
That is deliberate: the loop, tools, trace and safety guard can be seen
and tested with no API key. Slice 2 replaces the brain with a real LLM;
the loop and tools stay the same.

## Lesson

- [Lesson 1 — Reading one agent trace](docs/lesson-1-trace.md):
  a real run walked through step by step, why OBSERVE must follow ACT,
  and 3 self-check questions.
- [Lesson 2 — The loop's safety guards](docs/lesson-2-safety-guards.md):
  `max_steps`, unknown tools and tool crashes as observations, tested
  with a fake brain that forces each failure.

## Run it

No installation needed — Python 3 only.

    python3 demo.py
    python3 demo.py "What is 18 * 7 + 5?"
    python3 -m unittest discover -s tests -v   # 16 tests

## Roadmap

1. Agent loop + tools + trace + safety guard ✅
2. Real LLM brain (tool calling) — same loop, smarter planner
3. Memory — remember earlier turns and facts
4. Planning — break a big task into steps before acting
5. Safety — human approval before risky actions, prompt-injection tests
6. Evaluation — a test set that scores task success, not vibes

Light for now: fancy UI and multi-agent systems.
