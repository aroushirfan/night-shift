"""Gets public data from CelesTrak, politely.

Their rules (https://celestrak.org/usage-policy.php): download once per update, only what
you need, ask for compressed data, and stop at once if the server answers with an error.
"""
import csv
import io
import json
import re
import time
from datetime import datetime, timezone

import httpx

from .config import FLEET, RAW

BASE = "https://celestrak.org"
LIST_URL = f"{BASE}/SOCRATES/sort-minRange.csv"
DIR_URL = f"{BASE}/SOCRATES/jsonDir.php"
ORBIT_HOURS = 2


class FeedError(RuntimeError):
    """The data source said no, or sent something we do not understand."""


def _get(url, timeout=60):
    # No name, email or project link is sent, only a plain client name.
    r = httpx.get(url, timeout=timeout, follow_redirects=False,
                  headers={"User-Agent": "night-shift-demo", "Accept-Encoding": "gzip"})
    if r.status_code != 200:
        raise FeedError(f"CelesTrak answered {r.status_code}, so we stopped asking.")
    return r


def clean_name(text):
    """Names come from outside. Keep only plain characters and a short length."""
    text = re.sub(r"[^A-Za-z0-9 ()/+.,&-]", " ", str(text))
    return " ".join(text.split())[:40] or "UNKNOWN"


def split_status(raw):
    m = re.fullmatch(r"(.*?)\s*\[(.)\]\s*", raw)
    return (clean_name(m[1]), m[2]) if m else (clean_name(raw), "?")


def kind_of(name, status):
    if re.search(r"\bDEB\b", name):
        return "piece of space junk"
    if re.search(r"R/B", name):
        return "old rocket part"
    if status in "+PBSX":
        return "working satellite"
    return "switched-off satellite" if status in "-D" else "unknown object"


def parse_list(text):
    """Turns the CSV into dictionaries. Bad lines are counted, never guessed."""
    rows, bad = [], 0
    for r in csv.DictReader(io.StringIO(text)):
        try:
            row = {
                "ids": (int(r["NORAD_CAT_ID_1"]), int(r["NORAD_CAT_ID_2"])),
                "names": (r["OBJECT_NAME_1"], r["OBJECT_NAME_2"]),
                "ages": (float(r["DSE_1"]), float(r["DSE_2"])),
                "tca": datetime.fromisoformat(r["TCA"]).replace(tzinfo=timezone.utc),
                "km": float(r["TCA_RANGE"]),
                "speed": float(r["TCA_RELATIVE_SPEED"]),
                "worst": float(r["MAX_PROB"]),
            }
            if not (0 <= row["worst"] <= 1 and row["km"] >= 0):
                raise ValueError
            rows.append(row)
        except (KeyError, TypeError, ValueError):
            bad += 1
    if not rows:
        raise FeedError("The close-pass list was empty or in a new format.")
    return rows, bad


def fetch_list(force=False):
    """Returns (text, updated_at). Downloads only when CelesTrak has a newer file."""
    RAW.mkdir(parents=True, exist_ok=True)
    data, meta = RAW / "socrates.csv", RAW / "socrates.json"
    known = json.loads(meta.read_text()) if meta.exists() else {}
    if data.exists() and known and not force and time.time() - known.get("checked", 0) < 3600:
        return data.read_text(encoding="utf-8"), known["updated"]
    updated = _get(DIR_URL, 20).json()[0]["FILE_MTIME"]
    if not data.exists() or known.get("updated") != updated:
        data.write_text(_get(LIST_URL, 90).text, encoding="utf-8")
    meta.write_text(json.dumps({"updated": updated, "checked": time.time()}))
    return data.read_text(encoding="utf-8"), updated


def fetch_orbit(cat_id):
    """Orbit numbers for one object, saved for two hours. None if there are none."""
    folder = RAW / "orbits"
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / f"{int(cat_id)}.csv"
    if not f.exists() or time.time() - f.stat().st_mtime > ORBIT_HOURS * 3600:
        time.sleep(0.4)
        f.write_text(_get(f"{BASE}/NORAD/elements/gp.php?CATNR={int(cat_id)}&FORMAT=csv", 20).text,
                     encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8"))))
    return rows[0] if rows and rows[0].get("MEAN_MOTION") else None


def saved_orbit(cat_id):
    """The orbit we already have, however old. Never downloads."""
    f = RAW / "orbits" / f"{int(cat_id)}.csv"
    rows = list(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8")))) if f.exists() else []
    return rows[0] if rows and rows[0].get("MEAN_MOTION") else None


_seen = {}


def saved_names():
    """{number: name} of everything in the list we already have. Read once per file, because it is big."""
    f = RAW / "socrates.csv"
    if not f.exists():
        return {}
    stamp = f.stat().st_mtime
    if _seen.get("stamp") != stamp:
        names = {}
        for r in csv.DictReader(io.StringIO(f.read_text(encoding="utf-8"))):
            for n in "12":
                if (r.get(f"NORAD_CAT_ID_{n}") or "").isdigit():
                    names.setdefault(int(r[f"NORAD_CAT_ID_{n}"]), r[f"OBJECT_NAME_{n}"])
        _seen.update(stamp=stamp, names=names)
    return _seen["names"]


def find(words, limit=12):
    """Working satellites whose name has these words."""
    words = str(words).upper().split()
    out = []
    for number, raw in saved_names().items():
        name, status = split_status(raw)
        if words and all(w in name.upper() or w == str(number) for w in words) and kind_of(name, status) == "working satellite":
            out.append({"id": number, "name": name})
    return sorted(out, key=lambda x: (len(x["name"]), x["name"]))[:limit]


def fleet_warnings(rows, now, fleet=FLEET):
    """Future passes of our satellites. If the same two meet often, keep the worst one."""
    worst, total = {}, 0
    for r in rows:
        if r["tca"] <= now:
            continue
        for mine in (0, 1):
            if r["ids"][mine] not in fleet:
                continue
            total += 1
            other = 1 - mine
            name, status = split_status(r["names"][other])
            w = {
                "sat_id": r["ids"][mine], "sat": fleet[r["ids"][mine]][0],
                "country": fleet[r["ids"][mine]][1],
                "other_id": r["ids"][other], "other": name, "other_kind": kind_of(name, status),
                "tca": r["tca"], "km": r["km"], "speed": r["speed"], "worst": r["worst"],
                "ages": (r["ages"][mine], r["ages"][other]),
            }
            key = (w["sat_id"], w["other_id"])
            if key not in worst or w["worst"] > worst[key]["worst"]:
                worst[key] = w
    return sorted(worst.values(), key=lambda w: -w["worst"]), total
