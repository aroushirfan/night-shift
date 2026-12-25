"""A pretend AI, so tests are free and always give the same result."""
import json
from types import SimpleNamespace as N


def says(**answer):
    return N(content=json.dumps(answer), tool_calls=None)


def looks_up(name):
    return N(content="", tool_calls=[N(id="c1", function=N(name=name, arguments="{}"))])


class FakeBrain:
    model, tokens = "fake", 0

    def __init__(self, *replies):
        self.replies, self.calls, self.sent = list(replies), 0, []

    def ask(self, messages, tools=None, wants_json=False):
        self.calls += 1
        self.sent.append(messages)
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(r, Exception):
            raise r
        return r, {"tokens": 10, "ms": 1}
