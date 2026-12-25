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
    brain = lambda: FakeBrain(says(doubt="Old data.", trust="low", answer="wake", why="Close pass."))  # noqa: E731
    args = dict(now=NOW, say=lambda _: None, get_orbit=lambda _: None, listing=(HEAD + A + B, "today"))
    night.run(store, brain(), **args)
    n = store.latest()
    case = n["cases"][0]
    assert case["answer"] == "wake" and len(case["steps"]) == 5 and case["human"] is None
    assert "Suomi-100" in " ".join(n["summary"]["note"])
    assert store.decide(case["id"], "watch") and not store.decide(999999, "watch")
    assert store.memory(43804, 64449)[0]["human"] == "watch"


def w(sat, other, worst, hours):
    return dict(sat_id=sat, other_id=other, worst=worst, hours=hours)


def test_urgent_ones_are_never_cut_off_and_later_ones_keep_a_place():
    many = [w(1, i, 5e-4, 5) for i in range(15)] + [w(1, 50, 1.0, 100), w(2, 99, 1e-6, 5)]
    got = [x["other_id"] for x in night.pick(many)]
    assert got == [*range(15), 50, 99]


def test_note_is_honest_about_unread_serious_ones():
    text = " ".join(night.note([], 900, [w(1, 1, .5, 100), w(1, 2, 1e-6, 5)]))
    assert "did not get to 1 other serious" in text and "other 1 were" in text
