"""GeminiBrain: a real LLM brain using Gemini function calling.

The API key comes ONLY from the GEMINI_API_KEY environment variable.
It is sent in the x-goog-api-key header, never in the URL, and never
written to Git (.env is in .gitignore).

Verification level (honest): this code is unit-tested with a mocked
transport that returns recorded-shape Gemini responses. It has NOT
been live-verified against the real Gemini API in this repo's tests,
because no key is available to the test run. To live-verify, set
GEMINI_API_KEY in your shell and run:  python3 demo.py --brain gemini
"""

import json
import os
import urllib.request

from agent import Action

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
# gemini-2.0-flash was shut down on 2026-06-01; Google's deprecation
# page names gemini-3.6-flash as its replacement on the Gemini API.
# Override with GEMINI_MODEL if Google retires this one too.
DEFAULT_MODEL = "gemini-3.6-flash"

# Argument name each tool declares; history sent back to Gemini must
# use these names, not a generic "input".
ARG_NAMES = {"calculator": "expression", "search_notes": "query",
             "save_note": "text"}

# Tool declarations sent to Gemini. Names and argument names must match
# the registry in agent.default_tools.
TOOL_DECLARATIONS = [
    {
        "name": "calculator",
        "description": "Calculate arithmetic, e.g. 18 * 7 + 5",
        "parameters": {
            "type": "OBJECT",
            "properties": {"expression": {"type": "STRING"}},
            "required": ["expression"],
        },
    },
    {
        "name": "search_notes",
        "description": "Search the built-in notes for a word or phrase",
        "parameters": {
            "type": "OBJECT",
            "properties": {"query": {"type": "STRING"}},
            "required": ["query"],
        },
    },
    {
        "name": "save_note",
        "description": "Save a note. A human must approve before it is saved.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"text": {"type": "STRING"}},
            "required": ["text"],
        },
    },
]

SYSTEM_PROMPT = (
    "You are a small agent. Use the tools when they fit the task. "
    "After a tool result, either call another tool or give the final "
    "answer using the tool results. If no tool fits, say so honestly."
)


def _default_transport(url: str, headers: dict, payload: dict) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


class GeminiBrain:
    """decide() builds the conversation, calls Gemini, parses one action.

    transport is injectable so tests can mock the network completely.
    """

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 transport=None):
        self.api_key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY")
        self.model = model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
        self.transport = transport or _default_transport

    def build_payload(self, task: str, steps: list) -> dict:
        contents = [{"role": "user", "parts": [{"text": task}]}]
        for step in steps:
            arg_name = ARG_NAMES.get(step.tool, "input")
            part = {"functionCall": {"name": step.tool,
                                     "args": {arg_name: step.tool_input}}}
            # Gemini 3 models can attach a thought signature to a
            # function call; it must be echoed back unchanged.
            signature = getattr(step, "thought_signature", "")
            if signature:
                part["thoughtSignature"] = signature
            contents.append({"role": "model", "parts": [part]})
            contents.append({"role": "user", "parts": [
                {"functionResponse": {"name": step.tool,
                                      "response": {"result": step.observation}}}]})
        return {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
            "tools": [{"functionDeclarations": TOOL_DECLARATIONS}],
        }

    @staticmethod
    def parse_response(data: dict) -> Action:
        try:
            parts = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError):
            return Action(kind="final",
                          answer="Gemini returned an unexpected response shape.",
                          thought="Could not parse the model response.")
        for part in parts:
            call = part.get("functionCall")
            if call:
                args = call.get("args") or {}
                tool_input = next(
                    (v for v in args.values() if isinstance(v, str)), "")
                return Action(kind="tool", tool=call.get("name", ""),
                              tool_input=tool_input, tool_args=args,
                              thought=f"Gemini chose the {call.get('name')} tool.",
                              thought_signature=part.get("thoughtSignature", ""))
        text = "".join(p.get("text", "") for p in parts).strip()
        return Action(kind="final", answer=text or "Gemini gave no answer.",
                      thought="Gemini answered without a tool.")

    def decide(self, task: str, steps: list) -> Action:
        if not self.api_key:
            return Action(
                kind="final",
                answer="GEMINI_API_KEY is not set, so the Gemini brain "
                       "cannot run. Set it in your shell environment "
                       "(never in Git) and try again.",
                thought="No API key in the environment.")
        url = f"{API_BASE}/{self.model}:generateContent"
        headers = {"x-goog-api-key": self.api_key}
        try:
            data = self.transport(url, headers, self.build_payload(task, steps))
        except Exception as exc:
            return Action(kind="final",
                          answer=f"Gemini request failed: {exc}",
                          thought="The API call failed; reporting honestly.")
        return self.parse_response(data)
