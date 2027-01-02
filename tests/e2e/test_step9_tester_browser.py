"""Tester check for step 9 in a real browser: the compare screen, wide and on a phone."""

import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config
from exam import results

pytestmark = pytest.mark.step_9

URL = "http://127.0.0.1:8593"
NASTY = (
    "<b>bold</b> See http://example.com? '; DROP TABLE x;-- "
    + "and a long ordinary sentence " * 12
    + "x" * 160  # BUG-025
)


@pytest.fixture(scope="module")
def two_runs(tmp_path_factory):
    folder = tmp_path_factory.mktemp("compare")
    before = os.environ.get("APP_EXAM_DIR")
    os.environ["APP_EXAM_DIR"] = str(folder)
    try:
        for name, verdict, mode in (("old", "fail", "search"), ("new", "pass", "paste-all")):
            run = results.new_run(name)
            settings = {"finished": True, "hidden": False, "mode": mode, "code": name}
            settings["prompts"] = {"answer": name}
            results.write_settings(run, settings)
            row = dict.fromkeys(results.COLUMNS, "")
            row.update(id="Q1", type="covered", question=NASTY, expected_answer="x")
            row.update(expected_outcome="answer", actual_outcome="answer", verdict=verdict)
            results.write_rows(run, [row])
    finally:
        if before is None:
            del os.environ["APP_EXAM_DIR"]
        else:
            os.environ["APP_EXAM_DIR"] = before
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_EXAM_DIR": str(folder)}
    command = [sys.executable, "-m", "streamlit", "run", "app/exam_app.py", "--server.port=8593"]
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


@pytest.mark.parametrize("width", [360, 1280])
def test_tc_ac9_1_1_4_compare_in_the_browser_by_keyboard(two_runs, page, width):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(two_runs)
    page.get_by_text("Scorecard", exact=True).click()
    picker = page.get_by_role("combobox", name="Compare with")
    picker.focus()
    picker.press("ArrowDown")
    expect(page.get_by_role("option", name="old")).to_be_visible()
    page.get_by_role("option", name="old").click()
    expect(page.get_by_text("More than one thing changed")).to_be_visible()
    expect(page.get_by_text("Compared on the same 1 questions.")).to_be_visible()
    expect(page.get_by_role("cell", name="Fail, now pass")).to_be_visible()
    expect(page.get_by_role("cell", name="Paste all")).to_be_visible()
    # Typed marks and addresses stay plain text.
    expect(page.locator(".counts b")).to_have_count(0)
    expect(page.locator('.counts a[href*="example."]')).to_have_count(0)
    page.screenshot(
        path=str(config.ROOT / f"test-results/step9-compare-{width}.png"), full_page=True
    )
    wider = page.evaluate(
        "() => [...document.querySelectorAll('.counts, [data-testid=stMain]')]"
        ".filter(e => e.scrollWidth > e.clientWidth + 1).length"
    )
    assert wider == 0
