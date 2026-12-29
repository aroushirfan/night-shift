"""Saves two small files for the public page, which has no program behind it.

Run after saving a new example night: python -m nightshift.saved
"""
import json
from datetime import datetime

from . import feed, orbit
from .config import DEMO, FLEET, ROOT

SKY = ROOT / "data" / "saved_sky.json"
LIST = ROOT / "data" / "saved_fleet.json"
MINUTES = 100


def fleet_file():
    """Only the satellites that come with the project, never the ones somebody added at home."""
    return {"satellites": [{"id": i, "name": a[0], "country": a[1], "about": a[2], "on": True} for i, a in FLEET.items()],
            "can_change": False, "most": len(FLEET)}


def sky_file():
    """Where everybody was on the saved night, one point per minute."""
    start = datetime.fromisoformat(json.loads(DEMO.read_text(encoding="utf-8"))["summary"]["started_at"])
    out = [{"id": i, "name": a[0], "track": orbit.track(saved, start, 0, MINUTES)}
           for i, a in FLEET.items() if (saved := feed.saved_orbit(i))]
    return {"night": start.isoformat(), "sun": orbit.sun_spot(start), "satellites": out}


if __name__ == "__main__":
    for path, data in ((SKY, sky_file()), (LIST, fleet_file())):
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{path.name}: {len(data['satellites'])} satellites")
