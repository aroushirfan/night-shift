"""Which satellites the crew looks after. The list is in config.py, changes made on the page are saved in data/fleet.json."""
import json

from .config import FLEET, MAX_FLEET, MY_FLEET


def _mine():
    try:
        saved = json.loads(MY_FLEET.read_text(encoding="utf-8"))
        return {int(k): tuple(v) for k, v in saved["added"].items()}, {int(i) for i in saved["off"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}, set()


def everything():
    """Every satellite we know, with True if the crew watches it."""
    added, off = _mine()
    return {i: (about, i not in off) for i, about in {**FLEET, **added}.items()}


def current():
    return {i: about for i, (about, on) in everything().items() if on}


def switch(cat_id, on, name=None):
    """Turns a satellite on or off. A new one needs a name, which comes from the public list and not from the visitor."""
    added, off = _mine()
    if on and cat_id not in current() and len(current()) >= MAX_FLEET:
        raise ValueError(f"The crew can look after {MAX_FLEET} satellites at most. Take one off first.")
    if not on and set(current()) == {cat_id}:
        raise ValueError("The crew needs at least one satellite.")
    if on and cat_id not in FLEET and cat_id not in added:
        if not name:
            raise ValueError("That satellite is not in the public list.")
        added[cat_id] = (name, "", "Added by you")
    (off.discard if on else off.add)(cat_id)
    if not on and cat_id in added:
        del added[cat_id]
        off.discard(cat_id)
    MY_FLEET.parent.mkdir(parents=True, exist_ok=True)
    MY_FLEET.write_text(json.dumps({"added": added, "off": sorted(off)}, indent=1), encoding="utf-8")
