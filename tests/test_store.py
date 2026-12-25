"""Uses a real PostgreSQL in a temporary folder."""
from datetime import datetime, timezone

import pytest

from fakes import FakeBrain, says
from nightshift import night
from nightshift.store import Store
from test_feed import A, B, HEAD, NOW


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    import pixeltable_pgserver
    server = pixeltable_pgserver.get_server(tmp_path_factory.mktemp("pg"))
    yield Store(server.get_uri())
    server.cleanup()


def test_a_whole_night(store):
    assert store.latest() is None
    brain = lambda: FakeBrain(says(say="Too close.", doubt="Old data.", trust="low", answer="wake", why="Close pass."))  # noqa: E731
    args = dict(now=NOW, say=lambda _: None, get_orbit=lambda _: None, listing=(HEAD + A + B, "today"))
    night.run(store, brain(), **args)
    n = store.latest()
    case = n["cases"][0]
    assert case["answer"] == "wake" and len(case["steps"]) == 7 and case["human"] is None
    assert case["score"] > 40 and "within a day" in case["reasons"] and len(case["tries"]["dots"]) > 100
    assert "Suomi-100" in " ".join(n["summary"]["note"])
    assert store.decide(case["id"], "watch") and not store.decide(999999, "watch")
    assert store.memory(43804, 64449)[0]["human"] == "watch"
    night.run(store, None, **{**args, "listing": (HEAD + A.replace("0.365", "0.200") + B, "later")})      # without AI, and closer than before
    again = store.latest()["cases"][0]
    assert again["moved"]["word"] == "closer" and again["moved"]["points"] == [.365, .2] and again["answer"] == "wake"
    assert store.latest()["summary"]["captain"]["keys"][0] == [43804, 64449]


def w(sat, other, worst, hours):
    return dict(sat_id=sat, other_id=other, worst=worst, hours=hours, other_kind="working satellite")


def test_urgent_ones_are_never_cut_off_and_later_ones_keep_a_place():
    many = [w(1, i, 5e-4, 5) for i in range(15)] + [w(1, 50, 1.0, 100), w(2, 99, 1e-6, 5)]
    got = [x["other_id"] for x in night.pick(many, 10)]
    assert got == [*range(15), 50, 99]


def test_note_is_honest_about_unread_serious_ones():
    text = " ".join(night.note([], 900, [w(1, 1, .5, 100), w(1, 2, 1e-6, 5)]))
    assert "did not show 1 other serious" in text and "other 1 were" in text
