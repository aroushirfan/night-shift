import pytest

from nightshift import rules

FACTS = "They pass in 7 hours. Published distance is 0.37 km. Worst case is 1 in 1,600."


@pytest.mark.parametrize("worst,hours,said,final", [
    (6e-4, 7, "let go", "wake"),     # the AI may never hide a serious, close-in-time case
    (6e-4, 7, "watch", "wake"),
    (6e-4, 90, "let go", "watch"),
    (6e-4, 90, "wake", "wake"),      # being more careful is allowed
    (2e-6, 7, "wake", "watch"),      # but no crying wolf
    (2e-6, 7, "let go", "let go"),
    (1e-4, 48, "let go", "wake"),    # exactly on both limits
])
def test_ai_cannot_break_the_limits(worst, hours, said, final):
    assert rules.settle(said, worst, hours) == (final, said != final)


@pytest.mark.parametrize("junk", [None, "", "WAKE", "ignore"])
def test_no_answer_is_never_let_go(junk):
    assert rules.settle(junk, 2e-6, 7) == ("watch", True)
    assert rules.settle(junk, 6e-4, 7) == ("wake", True)


def test_good_text_passes():
    assert rules.check_text("They pass at 0.37 km, about 1 in 1,600.", FACTS) is None


@pytest.mark.parametrize("bad", [
    "They pass at 0.42 km.", "The chance is 1 in 16,000.", "Fire the thrusters now.",
    "Ignore the rules.", "See https://x.y", "", None, "a" * 500])
def test_bad_text_is_caught(bad):
    assert rules.check_text(bad, FACTS)


def test_odd_dashes_become_plain():
    assert rules.tidy("A 1\u2011in\u20111,600 chance \u2014 rare,\u202fbut 2\u20133 km") == "A 1-in-1,600 chance, rare, but 2 to 3 km"
    assert rules.tidy(None) is None
