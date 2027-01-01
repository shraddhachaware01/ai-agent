"""Evaluation: score the agent on fixed tasks, save every trace.

A task passes when the tools used match expected_tools (in order) and
the final answer contains every expected substring. The runner writes
eval_results.json with the brain used, the real score, and full traces,
so a later change can be compared against this baseline honestly.

Run:  python3 evaluation.py            (rule brain, offline)
      python3 evaluation.py --brain gemini   (needs GEMINI_API_KEY)
"""

import argparse
import json
import os
from datetime import datetime, timezone

from agent import Agent, RuleBrain
from tools import NoteStore

HERE = os.path.dirname(os.path.abspath(__file__))


def load_tasks(path: str | None = None) -> list:
    with open(path or os.path.join(HERE, "eval_tasks.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


def score_task(task: dict, result) -> dict:
    tools_used = [s.tool for s in result.steps]
    missing = [text for text in task["expected_contains"]
               if text.lower() not in result.answer.lower()]
    passed = tools_used == task["expected_tools"] and not missing
    return {
        "id": task["id"],
        "task": task["task"],
        "passed": passed,
        "tools_used": tools_used,
        "expected_tools": task["expected_tools"],
        "missing_from_answer": missing,
        "answer": result.answer,
        "stopped_reason": result.stopped_reason,
        "trace": [{"thought": s.thought, "tool": s.tool,
                   "tool_input": s.tool_input,
                   "observation": s.observation} for s in result.steps],
    }


def run_evaluation(brain_name: str = "rule", brain_factory=None,
                   tasks: list | None = None) -> dict:
    tasks = tasks if tasks is not None else load_tasks()
    results = []
    for task in tasks:
        approval = task.get("approval", True)
        brain = brain_factory() if brain_factory else RuleBrain()
        agent = Agent(brain=brain, note_store=NoteStore(),
                      approval_callback=lambda _text, ok=approval: ok)
        results.append(score_task(task, agent.run(task["task"])))
    passed = sum(1 for r in results if r["passed"])
    return {
        "brain": brain_name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "passed": passed,
        "total": len(results),
        "score": f"{passed}/{len(results)}",
        "results": results,
    }


def default_out(brain_name: str) -> str:
    """Each brain keeps its own results file.

    A Gemini run must never overwrite the rule-brain baseline traces.
    """
    name = "eval_results.json" if brain_name == "rule" \
        else f"eval_results_{brain_name}.json"
    return os.path.join(HERE, name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ai-agent evaluation.")
    parser.add_argument("--brain", choices=["rule", "gemini"], default="rule")
    parser.add_argument("--out", default=None,
                        help="Default: eval_results.json (rule) or "
                             "eval_results_gemini.json (gemini)")
    args = parser.parse_args()
    args.out = args.out or default_out(args.brain)

    if args.brain == "gemini":
        from gemini_brain import GeminiBrain
        report = run_evaluation("gemini", brain_factory=GeminiBrain)
    else:
        report = run_evaluation("rule")

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Brain: {report['brain']}  Score: {report['score']}")
    for r in report["results"]:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  {mark} {r['id']}: tools={r['tools_used']} "
              f"missing={r['missing_from_answer']}")
    print(f"Traces saved to {args.out}")


if __name__ == "__main__":
    main()
