"""Tools the agent can use.

A tool is a small, safe function. The agent does not do maths or search
by guessing -- it calls a tool and reads the tool's result (observation).
"""

import ast
import operator

# Small built-in notes for the first slice. Later slices can search real files.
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
    expression = expression.strip()
    if not expression:
        raise ValueError("Calculator needs an expression.")
    tree = ast.parse(expression, mode="eval")
    result = _eval_node(tree.body)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{expression} = {result}"


def search_notes(query: str) -> str:
    """Search the built-in notes. Returns the matching note, or a clear miss."""
    query = query.strip().lower()
    if not query:
        raise ValueError("Search needs a word or phrase.")
    for title, text in NOTES.items():
        if query in title or query in text.lower():
            return f"[{title}] {text}"
    return f"No note found for '{query}'."
