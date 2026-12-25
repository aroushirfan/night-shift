import pytest

from nightshift import fleet


@pytest.fixture(autouse=True)
def own_fleet_file(tmp_path, monkeypatch):
    """Tests never touch the satellites somebody chose on the page."""
    monkeypatch.setattr(fleet, "MY_FLEET", tmp_path / "fleet.json")
