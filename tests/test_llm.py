from types import SimpleNamespace as N

import pytest

from nightshift import llm


class Refused(Exception):
    def __init__(self, code, wait="0"):
        self.status_code, self.response = code, N(headers={"retry-after": wait})


def brain(*replies, **limits):
    replies, sent = list(replies), []

    def create(**k):
        sent.append(k)
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return N(choices=[N(message=r)], usage=N(total_tokens=50))
    b = llm.Brain(N(chat=N(completions=N(create=create))), **limits)
    return b, sent


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


def test_broken_reply_is_asked_again_without_tools():
    b, sent = brain(Refused(400), "ok")
    assert b.ask([], tools=[1])[0] == "ok" and "tools" not in sent[1] and b.calls == 2


def test_busy_is_retried_and_not_counted():
    b, _ = brain(Refused(429), "ok")
    b.ask([])
    assert b.calls == 1


def test_gives_up_after_one_retry_and_on_other_errors():
    with pytest.raises(Refused):
        brain(Refused(429), Refused(429))[0].ask([])
    with pytest.raises(Refused):
        brain(Refused(401), "ok")[0].ask([])


def test_daily_limit_stops_at_once():
    with pytest.raises(llm.OutOfBudget):
        brain(Refused(429, "3000"), "ok")[0].ask([])


def test_our_own_limits():
    b, _ = brain("a", "b", max_calls=1)
    b.ask([])
    with pytest.raises(llm.OutOfBudget):
        b.ask([])


def test_read_json():
    assert llm.read_json('Sure! {"a": 1} done') == {"a": 1}
    assert llm.read_json("no") == llm.read_json(None) == llm.read_json("[1]") == {}
