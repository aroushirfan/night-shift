import json
import time

import pytest
from fastapi.testclient import TestClient

from nightshift import app as web


class FakeStore:
    def __init__(self):
        self.done = []

    def latest(self):
        return {"id": 1, "cases": []}

    def decide(self, i, c):
        self.done.append((i, c))
        return i == 1


@pytest.fixture
def client():
    return TestClient(web.create(FakeStore(), run_night=lambda say: say("hello")))


def test_decisions(client):
    assert client.post("/api/cases/1/decision", json={"choice": "watch"}).json() == {"saved": True}
    assert client.post("/api/cases/9/decision", json={"choice": "watch"}).status_code == 404
    assert client.post("/api/cases/1/decision", json={"choice": "steer"}).status_code == 422


def test_fleet_can_be_changed_on_the_page(client, monkeypatch):
    monkeypatch.setattr(web.feed, "saved_names", lambda: {99: "AALTO-9 [+]"})
    assert client.post("/api/fleet", json={"id": 99, "on": True}).json() == {"saved": True}
    assert any(s["name"] == "AALTO-9" and s["on"] for s in client.get("/api/fleet").json()["satellites"])
    assert client.post("/api/fleet", json={"id": 98, "on": True}).status_code == 400
    assert client.get("/api/find?q=a").status_code == 422


def test_sky_uses_only_saved_orbits(client, monkeypatch):
    monkeypatch.setattr(web.feed, "saved_orbit", lambda i: None)
    assert client.get("/api/sky").json()["satellites"] == []


def test_other_websites_are_refused(client):
    assert client.get("/api/night", headers={"origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/night", headers={"host": "evil.example"}).status_code == 403


def test_one_night_at_a_time(monkeypatch):
    c = TestClient(web.create(FakeStore(), run_night=lambda say: time.sleep(0.5)))
    assert [c.post("/api/run").status_code for _ in range(2)] == [202, 409]


def test_a_failed_night_is_reported():
    c = TestClient(web.create(FakeStore(), run_night=lambda say: 1 / 0))
    c.post("/api/run")
    time.sleep(0.2)
    got = c.get("/api/run").json()
    assert got["error"] and not got["busy"]


def test_saved_example_needs_no_database(tmp_path, monkeypatch):
    f = tmp_path / "demo.json"
    f.write_text(json.dumps({"id": 7, "cases": []}))
    monkeypatch.setattr(web, "DEMO", f)
    c = TestClient(web.create(demo=True))
    assert c.get("/api/night").json()["saved_example"] is True
    assert c.post("/api/run").status_code == 409


def test_private_files_are_not_served(client):
    assert client.get("/../.env").status_code == 404 and client.get("/.env").status_code == 404
    assert client.get("/web/../.env").status_code == 404 and client.get("/data/demo_night.json").status_code == 404
