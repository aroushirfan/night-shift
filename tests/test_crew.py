from datetime import datetime, timezone

from fakes import FakeBrain, looks_up, says
from nightshift.crew import build, one_in

W = dict(sat_id=43804, sat="Suomi-100", country="Finland", other_id=64449, other="STARLINK-34459",
         other_kind="working satellite", tca=datetime(2026, 12, 25, 10, tzinfo=timezone.utc),
         km=0.365, speed=12.644, worst=6.2e-4, ages=(2.5, 1.9), hours=7)


def go(*replies, memory=(), **change):
    brain = FakeBrain(*replies)
    s = build(brain, lambda _: None, lambda a, b: list(memory)).invoke({"w": {**W, **change}})
    return s, brain


def test_normal_case():
    s, brain = go(says(doubt="The data is a little old.", trust="medium"), says(answer="wake", why="They pass in 7 hours."))
    assert (s["answer"], s["changed"], brain.calls) == ("wake", False, 2)
    assert [x["who"] for x in s["steps"]] == ["Watcher", "Checker", "Doubter", "Boss", "Guard"]


def test_tiny_ones_never_reach_the_ai():
    s, brain = go(says(), worst=1e-9)
    assert s["answer"] == "let go" and brain.calls == 0


def test_doubter_can_look_up_memory():
    s, brain = go(looks_up("past_nights"), says(doubt="We have seen them before.", trust="high"),
                  says(answer="wake", why="Seen before."),
                  memory=[{"answer": "watch", "km": "0.51", "human": "watch"}])
    assert "0.51" in s["seen"][0] and "0.51" in brain.sent[1][-1]["content"]


def test_doubter_cannot_loop_forever():
    s, brain = go(looks_up("past_nights"))
    assert brain.calls <= 4 and s["answer"] == "wake"


def test_unknown_tool_is_harmless():
    s, _ = go(looks_up("fire_thrusters"), says(doubt="Fine.", trust="high"), says(answer="wake", why="Close pass."))
    assert s["seen"] == ["There is no such tool."]


def test_dangerous_case_cannot_be_hidden():
    s, _ = go(says(doubt="Fine.", trust="high"), says(answer="let go", why="It is safe."))
    assert s["answer"] == "wake" and s["changed"] and "safe" not in s["why"]


def test_made_up_numbers_are_thrown_away():
    s, _ = go(says(doubt="Off by 99 km.", trust="low"), says(answer="wake", why="Only 3 metres apart."))
    assert s.get("doubt") is None and "3 metres" not in s["why"]


def test_works_when_the_ai_is_down():
    s, _ = go(RuntimeError("down"))
    assert s["answer"] == "wake" and s["why"]


def test_out_of_date_warning_is_watched_not_dropped(monkeypatch):
    from nightshift import crew
    monkeypatch.setattr(crew.orbit, "closest", lambda a, b, t: (221.4, t))
    replies = [says(doubt="Newer data differs.", trust="high"), says(answer="let go", why="They are far apart now.")]
    fresh = lambda _: {"EPOCH": "2026-12-24T10:00:00"}  # noqa: E731
    s = build(FakeBrain(*replies), fresh, lambda a, b: []).invoke({"w": dict(W)})
    assert s["answer"] == "watch" and "out of date" in s["facts"]
    same = lambda _: {"EPOCH": "2026-12-20T10:00:00"}  # noqa: E731   (older than the list)
    replies = [says(doubt="Differs.", trust="low"), says(answer="let go", why="They are far apart now.")]
    assert build(FakeBrain(*replies), same, lambda a, b: []).invoke({"w": dict(W)})["answer"] == "wake"


def test_chance_words():
    assert [one_in(p) for p in (6.232e-4, 1, 0, 0.3)] == ["1 in 1,600", "very high", "almost zero", "1 in 3"]
