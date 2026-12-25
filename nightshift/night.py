"""Runs one whole night: get data, send each warning through the crew, write the morning note."""
import json
import sys
from datetime import timedelta

from . import feed, fleet, orbit, rank, rules
from .config import DEMO, MAX_CASES, MAX_CHECKS, MAX_SHOWN, SERIOUS
from .crew import build, captain, one_in


def pick(warnings, limit=MAX_SHOWN):
    """Every urgent one, then the ones with the most points. A few later ones always keep a place."""
    urgent = [w for w in warnings if rules.floor(w["worst"], w["hours"]) == "wake"]
    rest = sorted((w for w in warnings if w not in urgent), key=lambda w: (-(w["worst"] >= SERIOUS), -rank.score(w)[0]))
    return sorted(urgent, key=lambda w: -rank.score(w)[0]) + rest[:max(2, limit - len(urgent))]


def picture(w, get_orbit):
    """Lines to draw on the globe. Missing orbits just mean no line."""
    out = {"sun": orbit.sun_spot(w["tca"])}
    for key, cat in (("mine", w["sat_id"]), ("theirs", w["other_id"])):
        try:
            out[key] = orbit.track(get_orbit(cat), w["tca"])
        except Exception:
            out[key] = []
    return out


def note(cases, total, unread, watched=None):
    n = {level: sorted((c for c in cases if c["answer"] == level), key=lambda c: c["hours"]) for level in rules.LEVELS}
    lines = [f"Good morning. {total:,} close passes were listed for our {watched or len(fleet.current())} satellites. "
             f"Here are the {len(cases)} that matter most."]
    read = sum(c.get("deep", True) for c in cases)
    lines.append(f"The AI crew argued about {read} of them. The safety rules decided the others." if read else
                 "The AI was resting tonight, so the safety rules decided alone.")
    if n["wake"]:
        lines.append(f"{len(n['wake'])} of them are serious and happen within 48 hours. They belong to "
                     + ", ".join(sorted({c["sat"] for c in n["wake"]})) + ".")
    else:
        lines.append("Nothing needed waking you up for.")
    if n["watch"]:
        lines.append("We are keeping an eye on " + ", ".join(sorted({c["sat"] for c in n["watch"]})) + ".")
    serious = sum(rules.floor(w["worst"], w["hours"]) != "let go" for w in unread)
    if serious:
        lines.append(f"We did not show {serious} other serious ones. They are all more than 48 hours away, "
                     "so check them with newer data tomorrow.")
    if len(unread) > serious:
        lines.append(f"The other {len(unread) - serious:,} were too unlikely to need a human.")
    return lines


def run(store, brain, now=None, say=print, get_orbit=feed.fetch_orbit, listing=None):
    now = now or orbit.now_utc()
    text, updated = listing or feed.fetch_list()
    ours = fleet.current()
    rows, bad = feed.parse_list(text)
    warnings, total = feed.fleet_warnings(rows, now, ours)
    for w in warnings:
        w["hours"] = max(1, round((w["tca"] - now) / timedelta(hours=1)))
    todo = pick(warnings)
    crew = build(brain, get_orbit, store.memory, store.same_pass)
    night_id, cases = store.new_night(updated), []
    for i, w in enumerate(todo, 1):
        say(f"{i}/{len(todo)} {w['sat']} and {w['other']}")
        w["deep"], w["check"] = brain is not None and i <= MAX_CASES and not getattr(brain, "tired", False), i <= MAX_CHECKS
        s = crew.invoke({"w": w})
        points, reasons = rank.score(w, s.get("own"), s.get("moved"))
        case = {**w, "tca": w["tca"].isoformat(), "ages": list(w["ages"]), "chance_text": one_in(w["worst"]),
                "own": s.get("own"), "score": points, "reasons": reasons, "moved": s.get("moved"), "tries": s.get("tries"),
                "worry": s.get("worry"), "agree": s.get("agree"), "side": s.get("side"), "doubt": s.get("doubt"), "trust": s.get("trust"),
                "proposed": s.get("proposed"), "answer": s["answer"], "changed": s["changed"], "why": s["why"],
                "picture": picture(w, get_orbit) if w["check"] else {"sun": orbit.sun_spot(w["tca"]), "mine": [], "theirs": []}}
        store.save_case(night_id, case, s["steps"])
        cases.append(case)
    say("the Captain is looking at the whole night")
    top = captain(None if getattr(brain, "tired", False) else brain, cases)
    if get_orbit is feed.fetch_orbit:
        say("where everybody is right now")
        for i in ours:                       # so that the globe can show the whole fleet
            try:
                feed.fetch_orbit(i)
            except feed.FeedError:
                break
    unread = [w for w in warnings if w not in todo]
    store.finish(night_id, {
        "note": note(cases, total, unread, len(ours)), "captain": top, "watched": len(ours), "total": total, "bad_lines": bad, "started_at": now.isoformat(),
        "calls": brain.calls if brain else 0, "tokens": brain.tokens if brain else 0, "model": brain.model if brain else "none, only the rules"})
    return night_id


def main():
    from .llm import Brain
    from .store import Store
    store = Store()
    run(store, None if "--no-ai" in sys.argv else Brain())
    night = store.latest()
    print("\n".join(night["summary"]["note"]))
    if "--save-demo" in sys.argv:
        DEMO.write_text(json.dumps(night, separators=(",", ":")), encoding="utf-8")
        print("saved", DEMO.name)


if __name__ == "__main__":
    main()
