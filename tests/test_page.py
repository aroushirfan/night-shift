"""The page must also work on GitHub Pages, where only plain files exist."""
import json
import re

from fastapi.testclient import TestClient

from nightshift import app as web
from nightshift.config import DEMO, FLEET, ROOT
from nightshift.saved import LIST, MINUTES, SKY, fleet_file


def test_saved_files_fit_the_saved_night():
    night, sky = (json.loads(p.read_text(encoding="utf-8")) for p in (DEMO, SKY))
    assert json.loads(LIST.read_text(encoding="utf-8")) == fleet_file()
    assert sky["night"] == night["summary"]["started_at"]
    assert {s["id"] for s in sky["satellites"]} == set(FLEET)
    assert all(len(s["track"]) == MINUTES + 1 for s in sky["satellites"])


def test_the_page_finds_its_files_here_too():
    client = TestClient(web.create(demo=True))
    page = client.get("/").text
    files = re.findall(r'(?:src|href)="(web/[^"]+)"', page)
    assert len(files) >= 4 and all(client.get("/" + f).status_code == 200 for f in files)


def test_nothing_skips_the_saved_files():
    """A path that starts with / breaks on GitHub Pages, so only api.js may talk to the program."""
    for f in (ROOT / "web").glob("*.js"):
        assert not re.search(r"""fetch\(["`']/""", f.read_text(encoding="utf-8")), f.name
