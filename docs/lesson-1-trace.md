# Lesson 1 — Reading one agent trace

An agent is not magic. It is a loop that repeats three moves:

- **THINK** — choose the next action: use a tool, or give the final answer.
- **ACT** — actually run that tool.
- **OBSERVE** — read what the tool returned, then think again with that
  new information.

## One real run

This is the actual output of:

```bash
python3 demo.py "Calculate 12 * 8 and search notes for dsa"
```

```text
Task: Calculate 12 * 8 and search notes for dsa
  Step 1 THINK:   This task has a calculation, so I will use the calculator tool.
  Step 1 ACT:     calculator('12 * 8')
  Step 1 OBSERVE: 12 * 8 = 96
  Step 2 THINK:   This task asks about my notes, so I will use the search tool.
  Step 2 ACT:     search_notes('dsa')
  Step 2 OBSERVE: [dsa plan] DSA plan: arrays and hashing first, then two pointers, sliding window, stacks, trees, graphs and dynamic programming.
Final answer: 12 * 8 = 96; [dsa plan] DSA plan: arrays and hashing first, then two pointers, sliding window, stacks, trees, graphs and dynamic programming.
```

Walk through it slowly:

1. **Step 1 THINK** — the task has two jobs (a calculation and a notes
   search). The brain picks one tool first: `calculator`. It does not
   guess `96` itself.
2. **Step 1 ACT** — the calculator tool runs with input `'12 * 8'`.
3. **Step 1 OBSERVE** — the tool's result, `12 * 8 = 96`, is saved as a
   step. Now the agent *knows* something it did not know before.
4. **Step 2 THINK** — because the observation is saved, the brain can see
   "calculation done, search still left" and picks `search_notes` next.
5. **Step 2 ACT / OBSERVE** — the search runs and its result is saved too.
6. **Final answer** — with both observations saved, the brain stops using
   tools and answers using exactly what the tools returned.

## Why OBSERVE must follow ACT

Acting without observing is like sending a message and never reading the
reply. Three things break:

- **The next THINK is blind.** In step 2, the brain only knows the
  calculation is finished because step 1's observation is in the list of
  steps it receives. Without OBSERVE, it could repeat the same tool
  forever or answer before doing the work.
- **Errors become invisible.** If a tool fails (unknown tool, rejected
  calculator input), this code saves the error text as the observation
  instead of crashing. The brain can then see the problem and decide what
  to do. No OBSERVE means no chance to recover.
- **The final answer would be a guess.** The answer here is built from
  the observations, not invented. That is the whole point of tools: the
  agent reports what the tool said.

That is also why the loop needs `max_steps`: if THINK keeps choosing
tools and never chooses "final answer", the guard stops the loop instead
of letting it run forever.

Honest limit: in Slice 1 the "brain" is a simple rule-based planner, not
an LLM. The loop, tools, trace and guard are real; the thinking is rules.

## Self-check (answer in your own words, no notes)

1. In the trace above, what exactly does the brain receive at Step 2
   THINK that it did not have at Step 1 THINK?
2. If OBSERVE were deleted, name two things that could go wrong.
3. A tool returns an error. In this code, does the program crash, or
   does something else happen? What, and why is that better?
