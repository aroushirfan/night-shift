"""Runs one whole night: get data, send each warning through the crew, write the morning note."""
import json
import sys
from datetime import timedelta

from . import feed, orbit, rules
from .config import DEMO, FLEET, MAX_CASES
from .crew import build, one_in


def pick(warnings, limit=MAX_CASES):
    """Every urgent one, then the most serious later ones, then the worst of each other satellite."""
    urgent = [w for w in warnings if rules.floor(w["worst"], w["hours"]) == "wake"]
    later = [w for w in warnings if rules.floor(w["worst"], w["hours"]) == "watch"]
    rest, seen = [], {w["sat_id"] for w in urgent + later}
    for w in warnings:
        if w["sat_id"] not in seen:
            seen.add(w["sat_id"])
            rest.append(w)
    # At least two places are kept for later ones, so a big one next week is not missed.
    room = max(2, limit - len(urgent))
    return urgent + (later[:max(1, room - 1)] + rest + later[max(1, room - 1):])[:room]


def picture(w, get_orbit):
    """Lines to draw on the globe. Missing orbits just mean no line."""
    out = {"sun": orbit.sun_spot(w["tca"])}
    for key, cat in (("mine", w["sat_id"]), ("theirs", w["other_id"])):
        try:
            out[key] = orbit.track(get_orbit(cat), w["tca"])
        except Exception:
            out[key] = []
    return out


def note(cases, total, unread):
    n = {level: sorted((c for c in cases if c["answer"] == level), key=lambda c: c["hours"]) for level in rules.LEVELS}
    lines = [f"Good morning. {total:,} close passes were listed for our {len(FLEET)} satellites. "
             f"The crew read the {len(cases)} that mattered most."]
    if n["wake"]:
        lines.append("Please look at " + ("this one" if len(n["wake"]) == 1 else f"these {len(n['wake'])}, soonest first") + ".")
    for c in n["wake"]:
        lines.append(f"{c['sat']} passes {c['other']} in {c['hours']} hours, about {c['km']:.2f} km apart. "
                     f"Worst case, the chance of a crash is {one_in(c['worst'])}.")
    if not n["wake"]:
        lines.append("Nothing needed waking you up for.")
    if n["watch"]:
        lines.append("We are keeping an eye on " + ", ".join(sorted({c["sat"] for c in n["watch"]})) + ".")
    serious = sum(rules.floor(w["worst"], w["hours"]) != "let go" for w in unread)
    if serious:
        lines.append(f"The crew did not get to {serious} other serious ones. They are all more than 48 hours away, "
                     "so check them with newer data tomorrow.")
    if len(unread) > serious:
        lines.append(f"The other {len(unread) - serious} were too unlikely to need a human.")
    return lines


def run(store, brain, now=None, say=print, get_orbit=feed.fetch_orbit, listing=None):
    now = now or orbit.now_utc()
    text, updated = listing or feed.fetch_list()
    rows, bad = feed.parse_list(text)
    warnings, total = feed.fleet_warnings(rows, now)
    for w in warnings:
        w["hours"] = max(1, round((w["tca"] - now) / timedelta(hours=1)))
    todo = pick(warnings)
    crew = build(brain, get_orbit, store.memory)
    night_id, cases = store.new_night(updated), []
    for i, w in enumerate(todo, 1):
        say(f"{i}/{len(todo)} {w['sat']} and {w['other']}")
        s = crew.invoke({"w": w})
        case = {**w, "tca": w["tca"].isoformat(), "ages": list(w["ages"]), "chance_text": one_in(w["worst"]),
                "own": s.get("own"), "doubt": s.get("doubt"), "trust": s.get("trust"),
                "proposed": s.get("proposed"), "answer": s["answer"], "changed": s["changed"], "why": s["why"],
                "picture": picture(w, get_orbit)}
        store.save_case(night_id, case, s["steps"])
        cases.append(case)
    unread = [w for w in warnings if w not in todo]
    store.finish(night_id, {
        "note": note(cases, total, unread), "total": total, "bad_lines": bad, "started_at": now.isoformat(),
        "calls": brain.calls, "tokens": brain.tokens, "model": brain.model})
    return night_id


def main():
    from .llm import Brain
    from .store import Store
    store = Store()
    run(store, Brain())
    night = store.latest()
    print("\n".join(night["summary"]["note"]))
    if "--save-demo" in sys.argv:
        DEMO.write_text(json.dumps(night, separators=(",", ":")), encoding="utf-8")
        print("saved", DEMO.name)


if __name__ == "__main__":
    main()
