import pytest

from nightshift import feed, fleet, orbit, rank
from nightshift.config import FLEET


def test_switching_satellites():
    assert len(fleet.current()) == len(FLEET) >= 40
    fleet.switch(43804, False)
    assert 43804 not in fleet.current() and fleet.everything()[43804][1] is False
    fleet.switch(43804, True)
    fleet.switch(99, True, "AALTO-9")
    assert fleet.current()[99][0] == "AALTO-9"
    fleet.switch(99, False)
    assert 99 not in fleet.everything()


def test_unknown_and_too_many_are_refused(monkeypatch):
    with pytest.raises(ValueError, match="not in the public list"):
        fleet.switch(99, True)
    monkeypatch.setattr(fleet, "MAX_FLEET", len(FLEET))
    with pytest.raises(ValueError, match="at most"):
        fleet.switch(99, True, "NEW")


def test_a_broken_file_is_ignored():
    fleet.MY_FLEET.write_text("oops")
    assert len(fleet.current()) == len(FLEET)


def test_find(tmp_path, monkeypatch):
    monkeypatch.setattr(feed, "RAW", tmp_path)
    (tmp_path / "socrates.csv").write_text("NORAD_CAT_ID_1,OBJECT_NAME_1,NORAD_CAT_ID_2,OBJECT_NAME_2\n1,AALTO-1 [+],2,AALTO DEB [-]\n")
    assert feed.find("aalto") == [{"id": 1, "name": "AALTO-1"}] and feed.find("") == []


W = dict(worst=5e-4, hours=10, other_kind="working satellite")


def test_order_makes_sense():
    base = rank.score(W)[0]
    assert rank.score({**W, "worst": 5e-3})[0] > base > rank.score({**W, "hours": 100})[0]
    assert rank.score({**W, "other_kind": "old rocket part"})[0] > base
    assert rank.score(W, moved={"word": "closer"})[0] > base > rank.score(W, moved={"word": "further"})[0]
    assert rank.score({**W, "worst": 5e-5})[0] <= 45


def test_out_of_date_goes_down():
    points, why = rank.score(W, {"km": 200, "ages": [1, 1], "newer_hours": 5})
    assert points < rank.score(W)[0] and "probably out of date" in why


def test_many_tries():
    near, far = orbit.tries(0, (0, 0)), orbit.tries(50, (0, 0))
    assert near["near"] > 200 and far["near"] == 0 and 48 < far["usual"] < 52
    assert orbit.tries(1, (2, 2), 7) == orbit.tries(1, (2, 2), 7)
