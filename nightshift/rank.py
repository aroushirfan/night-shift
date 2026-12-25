"""Puts the warnings in order, with reasons a person can read. Plain code, no AI."""
import math

from . import rules
from .config import ATTENTION, SERIOUS

CANNOT_STEER = ("piece of space junk", "old rocket part", "switched-off satellite")


def change(now_km, earlier):
    """Compares with what an earlier night said about the SAME pass. None if we never saw it."""
    if not earlier:
        return None
    then = float(earlier[0]["km"])
    big = abs(now_km - then) > max(.05, .2 * then)
    word = "same" if not big else "closer" if now_km < then else "further"
    points = [round(float(e["km"]), 3) for e in reversed(earlier)] + [round(now_km, 3)]
    return {"word": word, "then": round(then, 3), "nights": len(earlier), "points": points}


def score(w, own=None, moved=None):
    """Returns (0 to 100, reasons). Higher means look at it first."""
    points, why = 0.0, []
    size = (math.log10(max(w["worst"], 1e-12)) - math.log10(ATTENTION)) / 5
    points += 50 * min(1, max(0, size))
    if w["worst"] >= 1e-3:
        why.append("high chance")
    if w["hours"] <= 24:
        points += 25
        why.append("within a day")
    elif w["hours"] <= 48:
        points += 17
        why.append("within two days")
    elif w["hours"] <= 96:
        points += 7
    if rules.out_of_date(own):
        points -= 40
        why = ["probably out of date"]
    elif own and own["km"] <= 1:
        points += 10
        why.append("our maths agrees it is close")
    if w["other_kind"] in CANNOT_STEER:
        points += 8
        why.append("the other one cannot steer")
    if moved and moved["word"] == "closer":
        points += 7
        why.append("closer than last time")
    if moved and moved["word"] == "further":
        points -= 5
        why.append("further than last time")
    if w["worst"] < SERIOUS:
        points = min(points, 45)
    return round(min(100, max(0, points))), why
