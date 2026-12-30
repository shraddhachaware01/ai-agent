"""Human approval slice: reject changes nothing, approve saves."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import Agent
from tools import NoteStore


class ApprovalTests(unittest.TestCase):
    def test_reject_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notes.txt")
            store = NoteStore(path)
            before = store.snapshot()
            agent = Agent(note_store=store,
                          approval_callback=lambda _t: False)
            result = agent.run("Save note: delete everything")
            self.assertIn("Rejected by human", result.answer)
            self.assertEqual(store.snapshot(), before)
            self.assertFalse(os.path.exists(path))

    def test_approve_saves_to_memory_and_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notes.txt")
            store = NoteStore(path)
            agent = Agent(note_store=store,
                          approval_callback=lambda _t: True)
            result = agent.run("Save note: revise arrays tomorrow")
            self.assertIn("Saved note", result.answer)
            self.assertEqual(store.notes, ["revise arrays tomorrow"])
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "revise arrays tomorrow\n")


if __name__ == "__main__":
    unittest.main()
