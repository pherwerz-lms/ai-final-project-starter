"""Saved model replies: play them back without a key, or record them with one.

Supplied by the course. You need not change it. Your product calls a model like this:

    reply = model(question, turn, request)

- question  the user's question, exactly as your product cleaned it
- turn      0 for the first call for this question, 1 for the next, and so on
- request   whatever your live model needs. The replay does not look at it

A reply is a dictionary, the same for every vendor:

    {"text": "...", "tool_calls": [{"id": "...", "name": "...", "input": {...}}],
     "model": "...", "input_tokens": 0, "output_tokens": 0, "seconds": 0.0}
"""

import hashlib
import json
from datetime import date
from pathlib import Path


class NotRecorded(Exception):
    """There is no saved reply. Record it with a key, or ask another question."""


def fingerprint(*parts):
    """A short name for the instructions and the tools. It changes when they change."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


class Replay:
    """Plays the replies of a file. It refuses replies that were made with other instructions."""

    def __init__(self, path, prompt):
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
        if saved["prompt"] != prompt:
            raise NotRecorded(f"{path} was recorded with other instructions ({saved['prompt']}, now {prompt}). Record the replies again.")
        self.replies = saved["replies"]

    def __call__(self, question, turn, request=None):
        turns = self.replies.get(question, [])
        if turn >= len(turns):
            raise NotRecorded(f"No saved reply number {turn + 1} for this question: {question[:80]}")
        return turns[turn]


class Recorder:
    """Calls a live model and saves each reply at once, so that a crash loses nothing."""

    def __init__(self, live, path, prompt):
        self.live, self.path = live, Path(path)
        self.saved = {"prompt": prompt, "recorded": str(date.today()), "replies": {}}
        if self.path.exists():
            old = json.loads(self.path.read_text(encoding="utf-8"))
            if old["prompt"] == prompt:
                self.saved = old

    def __call__(self, question, turn, request=None):
        reply = self.live(question, turn, request)
        turns = self.saved["replies"].setdefault(question, [])
        del turns[turn:]
        turns.append(reply)
        self.path.write_text(json.dumps(self.saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return reply
