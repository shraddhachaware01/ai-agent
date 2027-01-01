"""Evaluation slice: scorer correctness and a real baseline run."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import AgentResult, Step
from evaluation import default_out, load_tasks, run_evaluation, score_task


class ScorerTests(unittest.TestCase):
    def test_pass_needs_tools_and_substrings(self):
        task = {"id": "t", "task": "x", "expected_tools": ["calculator"],
                "expected_contains": ["42"]}
        good = AgentResult(answer="It is 42.",
                           steps=[Step("", "calculator", "6*7", "6*7 = 42")])
        self.assertTrue(score_task(task, good)["passed"])

        wrong_tool = AgentResult(answer="It is 42.", steps=[])
        self.assertFalse(score_task(task, wrong_tool)["passed"])

        wrong_answer = AgentResult(
            answer="It is 41.",
            steps=[Step("", "calculator", "6*7", "6*7 = 42")])
        scored = score_task(task, wrong_answer)
        self.assertFalse(scored["passed"])
        self.assertEqual(scored["missing_from_answer"], ["42"])


class OutputFileTests(unittest.TestCase):
    def test_gemini_run_never_overwrites_rule_baseline(self):
        self.assertTrue(default_out("rule").endswith("eval_results.json"))
        self.assertTrue(
            default_out("gemini").endswith("eval_results_gemini.json"))


class BaselineTests(unittest.TestCase):
    def test_task_file_has_10_to_15_tasks(self):
        self.assertTrue(10 <= len(load_tasks()) <= 15)

    def test_rule_brain_baseline_is_real_and_labelled(self):
        report = run_evaluation("rule")
        self.assertEqual(report["brain"], "rule")
        self.assertEqual(report["total"], len(load_tasks()))
        # The word-numbers task is a known rule-brain limit; the
        # baseline must show it as a failure, not hide it.
        by_id = {r["id"]: r for r in report["results"]}
        self.assertFalse(by_id["hard-words"]["passed"])
        self.assertTrue(by_id["save-reject"]["passed"])
        self.assertEqual(report["passed"],
                         sum(1 for r in report["results"] if r["passed"]))


if __name__ == "__main__":
    unittest.main()
