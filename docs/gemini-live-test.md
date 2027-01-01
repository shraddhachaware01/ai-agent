# Gemini live test — the one proof still missing

Status today: `GeminiBrain` is verified only with a mocked transport
in tests. No real Gemini call has been made from this repo, so no
Gemini behaviour or score is claimed anywhere. This page is the exact
checklist to change that. It needs a real API key, so only the repo
owner can run it.

## Rules

- The key lives only in your shell environment. Never paste it in
  chat, never commit it, never put it in a file in this repo
  (`.env` is gitignored, but the shell variable is safer).
- Default model is `gemini-3.6-flash` (the old `gemini-2.0-flash`
  default was shut down on 2026-06-01). If Google retires it, set
  `GEMINI_MODEL` to the current Flash model instead of editing code.

## Run it (Mac terminal, inside the project folder)

One command at a time:

    export GEMINI_API_KEY="paste-your-key-here"

    python3 demo.py --brain gemini "What is 18 * 7 + 5?"

    python3 demo.py --brain gemini "Calculate 12 * 8 and search notes for dsa"

    python3 evaluation.py --brain gemini

The evaluation writes `eval_results_gemini.json`. It does not touch
the rule-brain baseline in `eval_results.json`.

## What success looks like

- The trace shows THINK / ACT / OBSERVE steps where Gemini chose the
  calculator (and then search_notes) itself — that is real function
  calling, not the rule brain.
- The final answer uses the tool results (131; 96 plus the DSA note).
- The evaluation prints a real score out of 14, whatever it is.
  A lower-than-hoped score is still recorded honestly; the
  word-numbers task ("twelve plus eight") is the one the rule brain
  fails and Gemini is expected to pass — check that line either way.

## After the run

Record, in the README evaluation section and nowhere stronger:

- date, model name, demo result, evaluation score, and the
  `eval_results_gemini.json` traces file.
- Only then may any wording change from "mock-tested only" to
  "live-verified". Until this checklist is run, the honest label
  stays exactly as it is.
