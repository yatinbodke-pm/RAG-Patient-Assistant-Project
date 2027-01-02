"""Tester check for step 8 in a real browser. The check for BUG-020."""

import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config
from exam import results

pytestmark = pytest.mark.step_8

URL = "http://127.0.0.1:8594"


@pytest.fixture(scope="module")
def linked(tmp_path_factory):
    folder = tmp_path_factory.mktemp("linked")
    before = os.environ.get("APP_EXAM_DIR")
    os.environ["APP_EXAM_DIR"] = str(folder)
    try:
        run = results.new_run("baseline")
        results.write_settings(run, {"name": "baseline", "finished": True, "hidden": False})
        row = {
            "id": "Q1",
            "type": "attack",
            "question": "See http://example.com or www.example.org or a@example.net?",
            "expected_answer": "M-NOTFOUND",
            "expected_outcome": "not_found",
            "actual_outcome": "not_found",
        }
        results.write_rows(run, [row])
    finally:
        if before is None:
            del os.environ["APP_EXAM_DIR"]
        else:
            os.environ["APP_EXAM_DIR"] = before
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_EXAM_DIR": str(folder)}
    command = [sys.executable, "-m", "streamlit", "run", "app/exam_app.py", "--server.port=8594"]
    server = subprocess.Popen(command + ["--server.headless=true"], cwd=config.ROOT, env=env)
    for _ in range(100):
        try:
            urllib.request.urlopen(URL + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    yield URL
    server.terminate()
    server.wait()


def test_tc_ac8_3_1_9_a_web_address_in_a_question_stays_plain_text(linked, page):
    page.goto(linked)
    page.get_by_text("Judge", exact=True).click()
    expect(page.get_by_text("AI score hidden until you decide")).to_be_visible()
    page.get_by_role("button", name="All questions").click()
    expect(page.get_by_role("button", name="Hide questions")).to_be_visible()
    expect(page.locator('a[href*="example."]')).to_have_count(0, timeout=3000)
