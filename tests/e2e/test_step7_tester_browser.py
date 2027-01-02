"""Tester browser checks for step 7, on its own temporary exam folder."""

import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config

pytestmark = pytest.mark.step_7
URL = "http://127.0.0.1:8597"


@pytest.fixture(scope="module")
def exam(tmp_path_factory):
    folder = tmp_path_factory.mktemp("exam-tester")
    head = (
        "id,type,question,expected_answer,expected_outcome,document_id,chapter,section,quote,"
        "status,note\n"
    )
    rows = "".join(f"Q{n},advice,Is {n} high?,M-ADVICE,advice,,,,,approved,\n" for n in range(40))
    rows += "Q99,advice,Is 99 high?,M-ADVICE,advice,,,,,draft,\n"
    (folder / "drafts.csv").write_text(head + rows, encoding="utf-8")
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_EXAM_DIR": str(folder)}
    command = [sys.executable, "-m", "streamlit", "run", "app/exam_app.py", "--server.port=8597"]
    server = subprocess.Popen(command + ["--server.headless=true"], cwd=config.ROOT, env=env)
    for _ in range(100):
        try:
            urllib.request.urlopen(URL + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    yield folder
    server.terminate()
    server.wait()


def test_tc_ac7_2_1_13_half_way_shows_a_teal_progress_bar(exam, page):
    page.goto(URL)
    bar = page.get_by_role("progressbar")
    expect(bar).to_be_visible()
    colours = bar.evaluate(
        "e => [...e.querySelectorAll('div')].map(d => getComputedStyle(d).backgroundColor)"
    )
    assert "rgb(11, 114, 133)" in colours


def test_tc_ac7_4_1_2_the_list_tells_a_screen_reader_each_status(exam, page):
    page.goto(URL)
    page.get_by_role("button", name="All questions").click()
    item = page.get_by_role("button", name="Is 1 high?")
    expect(item).to_be_visible()
    assert "approved" in item.aria_snapshot().lower()


def test_tc_ac7_4_1_3_no_sideways_scroll_on_a_phone(exam, page):
    page.set_viewport_size({"width": 360, "height": 740})
    page.goto(URL)
    page.get_by_role("button", name="All questions").click()
    expect(page.get_by_role("button", name="Is 1 high?")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
