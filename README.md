# AI Agent — how an agent works inside

[![tests](https://github.com/shraddhachaware01/ai-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/shraddhachaware01/ai-agent/actions/workflows/tests.yml)

A learning project: an agent that works step by step instead of
answering in one shot.

    THINK -> choose the next action (use a tool, or answer)
    ACT -> run that tool
    OBSERVE -> read the tool result, then think again

The loop repeats until the agent answers or a safety guard stops it.

**Live demo:** https://shraddhachaware01.github.io/ai-agent/ — runs
the offline rule brain in your browser (same logic as the Python
demo, honestly not an LLM; Gemini is mock-tested only, see limits).

Public for portfolio; learning still in progress.
**Code-complete is not interview-ready:** the explain-back list in
[docs/interview.md](docs/interview.md) is still pending, starting
with why OBSERVE must follow ACT.

## Architecture

| File | What it does |
|---|---|
| `agent.py` | The loop, the `Brain` interface, `RuleBrain`, safety guards, trace formatting |
| `brains.py` | `FakeLLMBrain` — a scripted test double, not a model |
| `gemini_brain.py` | `GeminiBrain` — real Gemini function calling, key from environment only |
| `tools.py` | `calculator` (safe, rejects code), `search_notes`, `save_note` with human approval |
| `evaluation.py` + `eval_tasks.json` | 14 fixed tasks, scorer, saved traces in `eval_results.json` |
| `demo.py` | Command-line demo for all three brains |
| `tests/` | 38 unit tests, standard library only, no network |
| `.github/workflows/tests.yml` | CI: unit tests + offline evaluation on Python 3.11/3.12 |

Brains are swappable: any object with `decide(task, steps) -> Action`
fits the `Brain` interface, and the loop does not change between the
rule brain, the fake-LLM double, and Gemini.

## What one run looks like

Real output of `python3 demo.py "Calculate 12 * 8 and search notes for dsa"`
(rule brain, offline):

    Task: Calculate 12 * 8 and search notes for dsa
      Step 1 THINK:   This task has a calculation, so I will use the calculator tool.
      Step 1 ACT:     calculator('12 * 8')
      Step 1 OBSERVE: 12 * 8 = 96
      Step 2 THINK:   This task asks about my notes, so I will use the search tool.
      Step 2 ACT:     search_notes('dsa')
      Step 2 OBSERVE: [dsa plan] DSA plan: arrays and hashing first, ...
    Final answer: 12 * 8 = 96; [dsa plan] DSA plan: ...

OBSERVE is the point: the second decision is made from the real tool
result, not a guess. Skip it and the brain decides blind — it can
repeat a tool, miss an error, or answer from imagination.

## Safety guards

Every failure becomes an observation the brain can see — never a hang,
never a silent crash:

- `max_steps` — a looping brain is stopped
- unknown tool — recorded as an error observation
- wrong arguments — missing/empty/non-string input is rejected before the tool runs
- tool crash — the exception text becomes the observation
- tool timeout — a slow tool is abandoned after `tool_timeout` seconds
  (the thread is a daemon; Python cannot kill it, and the observation
  says so honestly)
- repeated identical steps — after `repeat_limit` identical calls the
  tool is not executed again; the brain is told to change step or answer

## Human approval

`save_note` is the one tool that changes state. It writes only after
the approval callback returns True. In the demo that callback asks in
the terminal; tests inject approve/reject. A reject changes nothing —
a test proves the note list and the file are byte-identical before
and after.

## Evaluation baseline

`python3 evaluation.py` runs 14 tasks (calculator, search, combined,
unknown-task refusal, save approve/reject, and one word-numbers task)
and saves full traces to `eval_results.json`.

Real baseline, actually run on 2026-12-30 with the **rule brain**:
**13/14**. The one failure is honest and expected: "What is twelve
plus eight?" — the rule brain cannot read number words. That is the
kind of task the Gemini brain exists for; its score is not claimed
until it is run live with a key.

## Run it

No installation needed — Python 3 standard library only.

    python3 demo.py
    python3 demo.py "What is 18 * 7 + 5?"
    python3 demo.py --brain fake
    python3 evaluation.py
    python3 -m unittest discover -s tests -v   # 38 tests

### Gemini brain

The key comes only from the environment, never from Git
(`.env` is gitignored; do not commit a key):

    export GEMINI_API_KEY="your-key-here"
    python3 demo.py --brain gemini "What is 18 * 7 + 5?"
    python3 evaluation.py --brain gemini

Default model: `gemini-3.6-flash` (the earlier `gemini-2.0-flash`
default was shut down by Google on 2026-06-01). Optional:
`GEMINI_MODEL` overrides it. The exact owner-run checklist to
live-verify Gemini is in
[docs/gemini-live-test.md](docs/gemini-live-test.md); a Gemini
evaluation writes `eval_results_gemini.json` and never overwrites
the rule-brain baseline.

## Honest limits

- The default brain is **rules, not an LLM**. It only understands the
  demo task shapes (calculations with digits, "search notes for ...",
  "save note: ...").
- `FakeLLMBrain` is a **script**, used to test the loop. It does not think.
- `GeminiBrain` is real API client code with function-calling request
  building and response parsing, but in this repo it is verified only
  with a **mocked transport** in tests. It has **not** been
  live-verified against the real Gemini API yet, because no key was
  available to the test run. No Gemini score or behaviour is claimed
  until a live run is done and recorded.
- Notes search covers three built-in notes, not real files.
- No memory, no planning, no LangGraph, no multi-agent, no vector
  database, no UI — by design. Memory/planning get added only if
  evaluation shows a need.
- Explain-backs are pending (see docs/interview.md). Until they are
  done, this project must not be described as interview-ready.

## Lessons

- [Lesson 1 — Reading one agent trace](docs/lesson-1-trace.md)
- [Lesson 2 — The loop's safety guards](docs/lesson-2-safety-guards.md)
- [Interview answers and explain-back queue](docs/interview.md)
- [Gemini live-test checklist](docs/gemini-live-test.md)
