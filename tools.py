"""Tools the agent can use.

A tool is a small, safe function. The agent does not do maths or search
by guessing -- it calls a tool and reads the tool's result (observation).
"""

import ast
import operator
import os

# Small built-in notes. Later versions can search real files.
NOTES = {
    "leave policy": "Employees get 18 paid leave days per year. "
    "Leave longer than 3 days needs manager approval.",
    "dsa plan": "DSA plan: arrays and hashing first, then two pointers, "
    "sliding window, stacks, trees, graphs and dynamic programming.",
    "interview": "Interview rule: explain your idea in simple words first, "
    "then write code, then test with one small example.",
}

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_eval_node(node.operand))
    raise ValueError("Only numbers and + - * / % ** are allowed.")


def calculator(expression: str) -> str:
    """Safely calculate an arithmetic expression, e.g. '18 * 7 + 5'."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Calculator needs a non-empty expression string.")
    expression = expression.strip()
    tree = ast.parse(expression, mode="eval")
    result = _eval_node(tree.body)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{expression} = {result}"


def search_notes(query: str) -> str:
    """Search the built-in notes. Returns the matching note, or a clear miss."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search needs a non-empty word or phrase.")
    query = query.strip().lower()
    for title, text in NOTES.items():
        if query in title or query in text.lower():
            return f"[{title}] {text}"
    return f"No note found for '{query}'."


class NoteStore:
    """Where approved notes go: a list in memory, plus a file if given."""

    def __init__(self, path: str | None = None):
        self.path = path
        self.notes: list[str] = []

    def save(self, text: str) -> None:
        self.notes.append(text)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")

    def snapshot(self) -> tuple:
        """State fingerprint, so tests can prove a reject changed nothing."""
        file_text = ""
        if self.path and os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                file_text = fh.read()
        return (tuple(self.notes), file_text)


def make_save_note(store: NoteStore, approval_callback):
    """Build the save_note tool.

    This is the one tool that changes state, so it writes ONLY after
    approval_callback(text) returns True. A reject changes nothing:
    no list entry, no file write.
    """

    def save_note(text: str) -> str:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("save_note needs non-empty text.")
        text = text.strip()
        if not approval_callback(text):
            return "Rejected by human: note was not saved."
        store.save(text)
        return f"Saved note: {text}"

    return save_note
