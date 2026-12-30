# Lesson 2 — The loop's safety guards

Lesson 1 read one normal trace. This lesson is about the abnormal
traces: what stops an agent from running forever, calling tools that do
not exist, or crashing when a tool fails? Three guards, all in
`agent.py`, all now covered by `tests/test_loop_guards.py` using a fake
brain that forces each failure on purpose.

## Guard 1: `max_steps` — an agent must never loop forever

The loop runs `for _ in range(self.max_steps)`. If the brain never
gives a final answer, the loop still ends, with
`stopped_reason="max_steps"` and an honest answer saying so. With a
real LLM brain this matters more, not less: every step costs money and
time, and a confused model can repeat the same tool call endlessly.
The test uses a brain that always asks for the calculator; with
`max_steps=3` the run stops after exactly 3 steps.

## Guard 2: unknown tools are observations, not crashes

If the brain names a tool that is not in the registry, the loop does
not raise. It records `Error: unknown tool 'send_email'.` as the
observation, so the brain sees its mistake on the next THINK and can
choose a real tool instead. This is the same pattern real agent
frameworks use: tool errors are data fed back to the model, because
the model is the part that can recover.

## Guard 3: tool crashes are observations too

If a tool raises an exception, the loop catches it and records
`Error: <message>` as the observation. One broken tool must not kill
the whole run — and the error text is exactly what the brain needs to
decide whether to retry differently or give up honestly.

## The pattern to remember

THINK → ACT → OBSERVE only works if OBSERVE always happens, even when
ACT fails. Every guard above exists to protect that: the loop always
produces a next observation or a final answer, never a hang and never
a silent crash.

## Self-check (answer in your own words)

1. Why is `max_steps` a safety feature and not just a convenience?
2. Why feed a tool error back as an observation instead of stopping?
3. What could go wrong if unknown-tool errors were silently ignored
   and the step was not recorded in the trace?
