from datetime import datetime, timedelta, timezone

import httpx
import pytest

from nightshift import feed

HEAD = "NORAD_CAT_ID_1,OBJECT_NAME_1,DSE_1,NORAD_CAT_ID_2,OBJECT_NAME_2,DSE_2,TCA,TCA_RANGE,TCA_RELATIVE_SPEED,MAX_PROB,DILUTION\n"
A = "43804,SUOMI-100 [+],2.5,64449,STARLINK-34459 [+],1.8,2026-12-25 10:32:09.843,0.365,12.644,6.232E-04,0.138\n"
B = "64449,STARLINK-34459 [+],2.6,43804,SUOMI-100 [+],3.1,2026-12-26 10:32:09.843,0.900,12.644,1.0E-05,0.138\n"
JUNK = "43804,SUOMI-100 [+],x,1,ODD [+],1,not a date,0.3,1,2,0\n"
NOW = datetime(2026, 12, 25, 3, tzinfo=timezone.utc)


def test_bad_lines_are_counted_not_guessed():
    rows, bad = feed.parse_list(HEAD + A + JUNK)
    assert (len(rows), bad) == (1, 1)


def test_new_format_is_an_error():
    with pytest.raises(feed.FeedError):
        feed.parse_list("<html>hello</html>")


def test_same_pair_kept_once_with_the_worst_and_either_order():
    found, total = feed.fleet_warnings(feed.parse_list(HEAD + B + A)[0], NOW)
    assert total == 2 and len(found) == 1
    assert found[0]["worst"] == 6.232e-4 and found[0]["other"] == "STARLINK-34459"


def test_past_passes_are_skipped():
    assert feed.fleet_warnings(feed.parse_list(HEAD + A)[0], NOW + timedelta(days=2)) == ([], 0)


def test_names_from_outside_are_cleaned():
    assert feed.clean_name("SAT<script>{ignore}\n[x]") == "SAT script ignore x"
    assert len(feed.clean_name("A" * 200)) == 40


@pytest.mark.parametrize("raw,kind", [
    ("FENGYUN 1C DEB [-]", "piece of space junk"), ("SL-14 R/B [-]", "old rocket part"),
    ("AQUA [+]", "working satellite"), ("UK-DMC [-]", "switched-off satellite"), ("X [?]", "unknown object")])
def test_kinds(raw, kind):
    assert feed.kind_of(*feed.split_status(raw)) == kind


def test_we_stop_when_the_site_says_no(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: httpx.Response(403))
    with pytest.raises(feed.FeedError):
        feed._get("https://celestrak.org/x")
