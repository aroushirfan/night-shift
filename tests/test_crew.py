from datetime import datetime, timezone

from fakes import FakeBrain, looks_up, says
from nightshift.crew import build, captain, one_in

W = dict(sat_id=43804, sat="Suomi-100", country="Finland", other_id=64449, other="STARLINK-34459",
         other_kind="working satellite", tca=datetime(2026, 12, 25, 10, tzinfo=timezone.utc),
         km=0.365, speed=12.644, worst=6.2e-4, ages=(2.5, 1.9), hours=7)


def go(*replies, memory=(), **change):
    brain = FakeBrain(*replies)
    s = build(brain, lambda _: None, lambda a, b: list(memory)).invoke({"w": {**W, **change}})
    return s, brain


def test_normal_case():
    s, brain = go(says(say="They pass at 0.36 km, that scares me."), says(doubt="The data is a little old.", trust="medium", agree=False),
                  says(answer="wake", why="They pass in 7 hours.", side="worrier"))
    assert (s["answer"], s["changed"], brain.calls, s["side"]) == ("wake", False, 3, "worrier")
    assert [x["who"] for x in s["steps"]] == ["Watcher", "Checker", "Historian", "Worrier", "Doubter", "Boss", "Guard"]


def test_they_hear_each_other():
    _, brain = go(says(say="I do not like this one."), says(doubt="I tested it, stay calm.", trust="high"), says(answer="wake", why="Close pass."))
    assert "I do not like this one." in brain.sent[1][-1]["content"]
    assert all(t in brain.sent[2][-1]["content"] for t in ("I do not like this one.", "I tested it, stay calm."))


def test_rules_decide_when_the_ai_rests():
    s = build(None, lambda _: None, lambda a, b: []).invoke({"w": dict(W)})
    assert s["answer"] == "wake" and not s["changed"] and "did not read" in s["steps"][-1]["what"]
    s, brain = go(says(), deep=False, worst=5e-6)
    assert s["answer"] == "watch" and brain.calls == 0


def test_historian_sees_that_it_comes_closer():
    past = [{"km": "0.90", "worst": "0.0001"}]
    s = build(None, lambda _: None, lambda a, b: [], lambda *_: past).invoke({"w": dict(W)})
    assert s["moved"]["word"] == "closer" and "from 0.90 km to 0.36 km" in s["facts"].replace("0.37", "0.36")


def test_new_tools_give_facts():
    s, _ = go(says(say="Hm."), looks_up("try_many_times"), says(doubt="Most tries missed.", trust="low"), says(answer="wake", why="Close pass."))
    assert "2000 times" in s["seen"][0]
    s, _ = go(says(say="Hm."), looks_up("who_can_steer"), says(doubt="Nobody can steer.", trust="low"), says(answer="wake", why="Close pass."),
              other="OLD R/B", other_kind="old rocket part")
    assert "nobody can steer it" in s["seen"][0]


def night_of(*rows):
    return [dict(sat_id=1, other_id=i, sat="A", other=f"OBJECT {i}", other_kind="old rocket part", hours=9, km=.4, worst=5e-4, answer=a, score=p, reasons=["soon"])
            for i, (a, p) in enumerate(rows, 1)]


def test_captain_may_choose_among_equals_but_not_hide_the_worst():
    cases = night_of(("wake", 90), ("wake", 80), ("wake", 70), ("wake", 60), ("watch", 99))
    good = captain(FakeBrain(says(first=[1, 3, 4], headline="A busy night", note="Start with the first one.")), cases)
    assert good["by"] == "ai" and [k[1] for k in good["keys"]] == [1, 3, 4] and good["headline"] == "A busy night"
    for bad in ([2, 3, 4], [1, 2, 5], [1, 1, 2], "x", [1, 2, 99]):
        got = captain(FakeBrain(says(first=bad, headline="Calm", note="All fine.")), cases)
        assert got["by"] == "rules" and [k[1] for k in got["keys"]] == [1, 2, 3]
    assert captain(None, cases)["keys"][0] == [1, 1] and captain(FakeBrain(RuntimeError("x")), cases)["by"] == "rules"


def test_tiny_ones_never_reach_the_ai():
    s, brain = go(says(), worst=1e-9)
    assert s["answer"] == "let go" and brain.calls == 0


def test_doubter_can_look_up_memory():
    s, brain = go(says(say="I worry."), looks_up("past_nights"), says(doubt="We have seen them before.", trust="high"),
                  says(answer="wake", why="Seen before."),
                  memory=[{"answer": "watch", "km": "0.51", "human": "watch"}])
    assert "0.51" in s["seen"][0] and "0.51" in brain.sent[2][-1]["content"]


def test_doubter_cannot_loop_forever():
    s, brain = go(looks_up("past_nights"))
    assert brain.calls <= 5 and s["answer"] == "wake"


def test_unknown_tool_is_harmless():
    s, _ = go(says(say="I worry."), looks_up("fire_thrusters"), says(doubt="Fine.", trust="high"), says(answer="wake", why="Close pass."))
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
