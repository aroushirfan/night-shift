from datetime import datetime, timedelta, timezone

import pytest

from nightshift import orbit

SUOMI = dict(OBJECT_NAME="SUOMI-100", OBJECT_ID="2018-099AY", EPOCH="2026-12-22T21:39:02.992608",
             MEAN_MOTION="15.32483011", ECCENTRICITY=".0008359", INCLINATION="97.3951", RA_OF_ASC_NODE="56.8596",
             ARG_OF_PERICENTER="338.2685", MEAN_ANOMALY="21.8201", EPHEMERIS_TYPE="0", CLASSIFICATION_TYPE="U",
             NORAD_CAT_ID="43804", ELEMENT_SET_NO="999", REV_AT_EPOCH="44228", BSTAR=".14358E-3",
             MEAN_MOTION_DOT=".4428E-4", MEAN_MOTION_DDOT="0")
T = datetime(2026, 12, 25, 10, tzinfo=timezone.utc)


def test_height_makes_sense():
    assert all(400 < p[2] < 600 and abs(p[1]) < 84 for p in orbit.track(SUOMI, T, step=300))


def test_finds_the_closest_moment():
    other = {**SUOMI, "INCLINATION": "60"}
    km, when = orbit.closest(SUOMI, other, T)
    a, b = orbit.satrec(SUOMI), orbit.satrec(other)
    for sec in (-600, -5, -0.1, 0.1, 5, 600):
        t = when + timedelta(seconds=sec)
        assert abs(orbit.position(a, t) - orbit.position(b, t)).max() * 1.8 > km


def test_older_data_means_more_error():
    assert orbit.error_km(5) > orbit.error_km(1) > orbit.error_km(-3) > 0
    assert 0 < orbit.rough_chance(5, (1, 1)) < orbit.rough_chance(0.1, (1, 1)) < 1


@pytest.mark.parametrize("t,lon,lat", [
    (datetime(2026, 12, 21, 12, tzinfo=timezone.utc), 0, -23.4),
    (datetime(2026, 6, 21, 0, tzinfo=timezone.utc), 180, 23.4)])
def test_sun_is_in_the_right_place(t, lon, lat):
    got = orbit.sun_spot(t)
    assert min(abs(got[0] - lon), 360 - abs(got[0] - lon)) < 2 and abs(got[1] - lat) < 0.2
