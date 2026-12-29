from datetime import date

import pytest

from assistant import config

pytestmark = pytest.mark.step_1


def test_app_today_pretends_the_date(monkeypatch):
    monkeypatch.setenv("APP_TODAY", "2027-04-01")
    assert config.today() == date(2027, 4, 1)


def test_data_dir_follows_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path / "x"))
    assert config.data_dir() == tmp_path / "x"


def test_screen_listens_on_this_computer_only():
    text = (config.ROOT / ".streamlit/config.toml").read_text()
    assert 'address = "127.0.0.1"' in text
    assert "gatherUsageStats = false" in text
