"""The Checker's maths. Plain code, no AI."""
import math
from datetime import datetime, timedelta, timezone

import numpy as np
from sgp4 import omm
from sgp4.api import Satrec, jday

from .config import BODY_RADIUS_KM, ERROR_AT_START_KM, ERROR_PER_DAY_KM, TRIES


def satrec(orbit):
    sat = Satrec()
    omm.initialize(sat, orbit)
    return sat


def _jd(t):
    return jday(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)


def position(sat, t):
    err, r, _ = sat.sgp4(*_jd(t))
    if err:
        raise ValueError(f"orbit could not be worked out (code {err})")
    return np.array(r)


def closest(orbit_a, orbit_b, around, minutes=20):
    """Our own answer for when and how close, searching around the published time."""
    a, b = satrec(orbit_a), satrec(orbit_b)
    centre, half, step = around, minutes * 60, 10.0
    dist = lambda t: float(np.linalg.norm(position(a, t) - position(b, t)))  # noqa: E731
    while True:
        n = round(half / step)
        km, best = min((dist(centre + timedelta(seconds=i * step)), i) for i in range(-n, n + 1))
        centre += timedelta(seconds=best * step)
        if step <= 0.001:
            return km, centre
        half, step = step, step / 10


def epoch(orbit):
    """When the orbit was measured."""
    return datetime.fromisoformat(orbit["EPOCH"]).replace(tzinfo=timezone.utc)


def error_km(age_days):
    """How far off a public orbit may be after this many days. A rule of thumb."""
    return ERROR_AT_START_KM + ERROR_PER_DAY_KM * max(0.0, age_days)


def rough_chance(km, ages):
    """Collision chance if both positions are as uncertain as error_km says.

    Simple round-blob version of the usual 2D formula. Good for showing how old data
    changes the picture, not good enough for steering anything.
    """
    var = sum(error_km(a) ** 2 for a in ages)
    return min(1.0, BODY_RADIUS_KM ** 2 / (2 * var) * math.exp(-km ** 2 / (2 * var)))


def tries(km, ages, seed=0, times=TRIES, dots=220):
    """Tries many times where the two could really pass, if both orbits are as wrong as error_km says.

    Works in the flat picture you get when you look along the direction they fly past each other.
    """
    dice = np.random.default_rng(seed)
    spread = math.sqrt(sum(error_km(a) ** 2 for a in ages))
    spots = dice.normal(0, spread, (times, 2)) + [km, 0]
    far = np.linalg.norm(spots, axis=1)
    return {"times": times, "near": int((far < 1).sum()), "usual": round(float(np.median(far)), 1),
            "dots": [[round(float(x), 2), round(float(y), 2)] for x, y in spots[:dots]]}


def _gmst(t):
    jd, fr = _jd(t)
    d = jd - 2451545.0 + fr
    return math.radians((280.46061837 + 360.98564736629 * d) % 360)


def ground(sat, t):
    """[longitude, latitude, height km], good enough for drawing."""
    x, y, z = position(sat, t)
    r = math.sqrt(x * x + y * y + z * z)
    lon = math.degrees(math.atan2(y, x) - _gmst(t))
    return [round((lon + 180) % 360 - 180, 2), round(math.degrees(math.asin(z / r)), 2), round(r - 6371.0)]


def track(orbit, centre, before=48, after=48, step=60):
    sat = satrec(orbit)
    out = []
    for m in range(-before * 60, after * 60 + 1, step):
        out.append(ground(sat, centre + timedelta(seconds=m)))
    return out


def sun_spot(t):
    """Where on Earth the sun is straight overhead."""
    jd, fr = _jd(t)
    n = jd - 2451545.0 + fr
    g = math.radians(357.528 + 0.9856003 * n)
    lam = math.radians(280.460 + 0.9856474 * n + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    eps = math.radians(23.439)
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    lon = math.degrees(ra - _gmst(t))
    return [round((lon + 180) % 360 - 180, 2), round(math.degrees(math.asin(math.sin(eps) * math.sin(lam))), 2)]


def now_utc():
    return datetime.now(timezone.utc)
