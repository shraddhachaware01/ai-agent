# Interview answers and explain-back queue

Code was finished in one build on 2026-12-30, by Shraddha's choice
after the trade-off was stated. That makes the code complete, not
Shraddha interview-ready. The explain-backs below are still owed, in
order. Do not claim a slice in an interview until its explain-back is
done in her own words.

## Explain-back queue (in order)

1. **OBSERVE after ACT** — why must the agent observe the tool result
   before thinking again? What goes wrong if it skips OBSERVE?
2. **Safety guards** — why is `max_steps` a safety feature, and why
   feed a tool error back as an observation instead of stopping?
3. **Brain interface** — what does `decide(task, steps) -> Action`
   promise, and why can rule, fake-LLM and Gemini brains share one loop?
4. **FakeLLMBrain** — what does a test double prove, and what does it
   not prove about a real LLM?
5. **Gemini tool calling** — how do tool declarations, a functionCall
   response, and a functionResponse observation fit together? Where
   does the API key live, and where must it never live?
6. **Wrong arguments / timeout / repeats** — why validate before
   running a tool, and why block a repeated identical step instead of
   executing it again?
7. **Human approval** — why does `save_note` need approval when the
   other tools do not, and how does the test prove a reject changes
   nothing?
8. **Evaluation** — what does the 13/14 rule-brain baseline mean, why
   is the word-numbers failure kept in the set, and why are traces
   saved with the score?

## Interview answers (2-3 lines each, use only after explain-back)

**Agent loop:** "My agent runs think, act, observe in a loop. The
brain chooses a tool, the loop runs it, and the result goes back as
an observation so the next decision uses real data, not a guess. A
max-steps guard stops it from looping forever."

**Brain interface:** "Every brain implements one method, decide, which
returns either a tool call or a final answer. Because the loop only
depends on that interface, I can swap a rule brain, a fake-LLM test
double, and Gemini without changing the loop."

**Fake LLM:** "FakeLLMBrain plays back scripted tool calls with no
network or key. It proves the loop, guards and scoring work with
LLM-shaped actions; it does not prove anything about a real model's
judgement."

**Gemini:** "GeminiBrain sends tool declarations with the task, parses
the functionCall it returns, and sends each tool result back as a
functionResponse. The key comes only from an environment variable and
is sent in a header. In this repo it is mock-tested, not yet
live-verified, and I say that honestly."

**Safety:** "Unknown tools, wrong arguments, crashes, timeouts and
repeated steps all become observations instead of hangs or crashes.
The brain sees its mistake and can recover, and the trace shows
exactly what happened."

**Human approval:** "save_note is the only tool that changes state, so
it writes only after a human approves. The reject test snapshots the
store before and after and proves nothing changed."

**Evaluation:** "I score 14 fixed tasks on tool sequence and expected
answer text, and save every trace. The rule brain baseline is 13/14;
the failure is number words, which rules cannot read. A score without
traces would not tell me why it failed."

**What I skipped and why:** "No LangGraph, multi-agent, vector DB or
UI. This project is for learning agent internals; memory and planning
get added only if evaluation shows a need, not because they sound
advanced."
