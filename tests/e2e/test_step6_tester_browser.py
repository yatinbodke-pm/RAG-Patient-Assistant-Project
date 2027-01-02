"""Tester's browser checks for step 6, on their own server and temporary data folder."""

import json
import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config

pytestmark = pytest.mark.step_6

URL = "http://127.0.0.1:8598"
CHATLIMIT = 'This chat has reached its limit of 30 questions. Please tap "New chat" to start again.'
EMERGENCY = "This may be an emergency. Call 112 or go to the nearest hospital now."


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_DATA_DIR": str(data), "APP_TODAY": "2027-01-15"}
    subprocess.run(
        [sys.executable, "-m", "assistant.prepare"], cwd=config.ROOT, env=env, check=True
    )
    command = [sys.executable, "-m", "streamlit", "run", "app/chat_app.py", "--server.port=8598"]
    process = subprocess.Popen(command + ["--server.headless=true"], cwd=config.ROOT, env=env)
    for _ in range(100):
        try:
            urllib.request.urlopen(URL + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    yield data
    process.terminate()
    process.wait()


def box(page):
    return page.get_by_placeholder("Type your question here")


def ask(page, text):
    expect(box(page)).to_be_enabled()
    before = page.locator(".me").count()
    box(page).fill(text)
    box(page).press("Enter")
    expect(page.locator(".me")).to_have_count(before + 1)
    expect(page.get_by_role("status")).to_have_count(0)
    expect(box(page)).to_be_enabled()


def open_app(page, width=320, height=568):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(URL)
    expect(page.locator(".it")).to_have_css("border-top-left-radius", "18px")


def chat_ids(data):
    lines = (data / "app.log").read_text(encoding="utf-8").splitlines()
    return [json.loads(line)["chat_id"] for line in lines]


def test_tc_ac6_2_2_1_refresh_clears_the_chat_and_gives_a_new_id(server, page):
    open_app(page)
    ask(page, "How do I prepare for an MRI?")
    first = chat_ids(server)[-1]
    page.reload()
    expect(page.locator(".it")).to_have_count(1)
    expect(page.locator(".it")).to_contain_text("Hello. Ask me how to prepare")
    expect(page.locator(".me")).to_have_count(0)
    ask(page, "How do I prepare for an MRI?")
    assert chat_ids(server)[-1] != first


def test_tc_ac6_2_2_2_new_chat_while_a_reply_is_pending_leaves_nothing_behind(server, page):
    open_app(page)
    box(page).fill("How long do I fast? [slow]")
    box(page).press("Enter")
    expect(page.get_by_role("status")).to_have_count(1)
    page.get_by_role("button", name="New chat").click()
    expect(page.locator(".me")).to_have_count(0)
    expect(box(page)).to_be_enabled()
    page.wait_for_timeout(4000)  # longer than the slow reply: it must not turn up late
    expect(page.locator(".it")).to_have_count(1)
    ask(page, "How do I prepare for an MRI?")
    expect(page.locator(".me")).to_have_count(1)


def test_tc_ac6_2_3_1_the_31st_question_on_screen(server, page):
    open_app(page)
    for _ in range(30):
        ask(page, "Which painkiller should I take?")
    expect(page.get_by_text(CHATLIMIT)).to_have_count(0)
    ask(page, "How do I prepare for an MRI?")
    expect(page.locator(".it").last).to_have_text(CHATLIMIT)
    ask(page, "I can't breathe")
    expect(page.locator(".it.sos")).to_have_text(EMERGENCY)
    expect(page.locator(".it").last).to_have_text(CHATLIMIT)
    button = page.get_by_role("button", name="New chat")
    expect(button).to_be_in_viewport(ratio=1)
    button.click()
    expect(page.locator(".me")).to_have_count(0)
    ask(page, "Which painkiller should I take?")
    expect(page.get_by_text(CHATLIMIT)).to_have_count(0)


@pytest.mark.parametrize("width, height", [(320, 568), (360, 640), (768, 800), (1280, 720)])
def test_tc_ac6_2_2_3_new_chat_stays_on_top_while_scrolled(server, page, width, height):
    open_app(page, width, height)
    for _ in range(3):
        ask(page, "Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    page.locator(".it summary").first.click()
    page.mouse.move(width / 2, height / 2)
    for turn in (5000, -300, -300):
        page.mouse.wheel(0, turn)
        page.wait_for_timeout(300)
        on_top = page.evaluate(
            "() => { const b = document.querySelector('.st-key-new_chat button');"
            " const r = b.getBoundingClientRect();"
            " return r.top >= 0 && b.contains(document.elementFromPoint("
            "r.x + r.width / 2, r.y + r.height / 2)); }"
        )
        assert on_top
    assert page.evaluate("() => document.documentElement.scrollWidth") <= width


def test_tc_ac6_3_1_4_typed_html_shows_as_words_in_the_browser(server, page):
    dialogs = []
    page.on("dialog", lambda dialog: (dialogs.append(1), dialog.dismiss()))
    open_app(page)
    nasty = "<img src=x onerror=alert(1)> </details> fasting blood sugar"
    ask(page, nasty)
    page.locator(".it summary").first.click()
    page.locator(".how summary").click()
    expect(page.locator(".how dd").first).to_have_text(nasty)
    assert page.locator(".it img, .me img").count() == 0 and not dialogs


def test_tc_ac6_3_1_5_a_focused_control_is_never_hidden_under_the_header(server, page):
    open_app(page)
    for _ in range(2):
        ask(page, "Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    page.wait_for_timeout(2000)  # let the chat finish scrolling to its end
    line = page.locator(".it summary").first
    # Put the older line behind the header, then reach it as the keyboard would.
    line.evaluate(
        "e => document.querySelector('.stMain').scrollBy(0, e.getBoundingClientRect().top - 30)"
    )
    page.wait_for_timeout(500)
    header = page.locator(".st-key-bar").bounding_box()
    before = line.bounding_box()
    assert before["y"] + before["height"] <= header["y"] + header["height"]  # hidden to start
    line.focus()
    page.wait_for_timeout(1000)
    assert line.bounding_box()["y"] >= header["y"] + header["height"] - 1


def test_tc_ac6_2_1_1_two_tabs_waiting_at_the_same_time_stay_apart(server, page):
    other = page.context.new_page()
    open_app(page)
    open_app(other)
    mine, theirs = (
        "How do I prepare for an MRI? [slow]",
        "How do I prepare for a thyroid test? [slow]",
    )
    for tab, text in ((page, mine), (other, theirs)):
        box(tab).fill(text)
        box(tab).press("Enter")
    for tab, text in ((page, mine), (other, theirs)):
        # The waiting bubble is also ".it": wait for the answer itself before reading the log.
        expect(tab.locator(".it.answer")).to_be_visible(timeout=15000)
        expect(tab.get_by_role("status")).to_have_count(0)
        expect(tab.locator(".me")).to_have_text([text])
        expect(tab.locator(".it:not(.note)")).to_have_count(2)
    ids = chat_ids(server)[-2:]
    assert ids[0] != ids[1]
