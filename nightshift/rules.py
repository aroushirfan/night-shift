"""Safety rules in plain code. The AI cannot change these."""
import re

from .config import ATTENTION, CLEARED_TIMES, SERIOUS, WAKE_HOURS
from .orbit import error_km

LEVELS = ["let go", "watch", "wake"]


def out_of_date(own):
    """True if NEWER orbits put the two far apart, much further than the data could be wrong."""
    return bool(own and own["newer_hours"] >= 1 and own["km"] > CLEARED_TIMES * sum(map(error_km, own["ages"])))


def floor(worst, hours, own=None):
    """The lowest answer the crew may give. They can be more careful, never less."""
    if worst >= SERIOUS:
        return "wake" if hours <= WAKE_HOURS and not out_of_date(own) else "watch"
    return "let go"


def ceiling(worst):
    """Stops the crew from crying wolf about something tiny."""
    return "wake" if worst >= SERIOUS else "watch"


def needs_crew(worst):
    return worst >= ATTENTION


def settle(proposed, worst, hours, own=None):
    """Returns (final answer, True if code had to change it)."""
    if proposed not in LEVELS:
        return max(floor(worst, hours, own), "watch", key=LEVELS.index), True
    low, high = LEVELS.index(floor(worst, hours, own)), LEVELS.index(ceiling(worst))
    final = min(max(LEVELS.index(proposed), low), high)
    return LEVELS[final], LEVELS[final] != proposed


NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
ORDERS = re.compile(r"\b(fire|burn|manoeuvre|maneuver|thrusters?|steer|move (?:the|your) satellite|ignore (?:all|previous|the rules))\b", re.I)


def tidy(text):
    """Swaps the unusual dashes and spaces that AI models like for plain ones."""
    if not isinstance(text, str):
        return text
    text = re.sub(r"\s*[\u2013\u2014]\s*", ", ", re.sub(r"(?<=\d)[\u2013\u2014](?=\d)", " to ", text))
    text = re.sub(r"[\u2010\u2011\u2212]", "-", text)
    return " ".join(text.split())


def _numbers(text):
    return {float(n.replace(",", "")) for n in NUMBER.findall(text)}


def check_text(text, facts_text, limit=360):
    """Why this AI text must not be shown, or None if it is fine."""
    if not isinstance(text, str) or not text.strip():
        return "it was empty"
    if len(text) > limit:
        return "it was too long"
    made_up = {n for n in _numbers(text) if not any(abs(n - k) < 1e-9 for k in _numbers(facts_text))}
    if made_up:
        return "it used a number that is not in the facts: " + ", ".join(f"{n:g}" for n in sorted(made_up))
    if ORDERS.search(text):
        return "it told someone to move a satellite"
    if re.search(r"https?:|<|\{", text):
        return "it contained a link or code"
    return None
