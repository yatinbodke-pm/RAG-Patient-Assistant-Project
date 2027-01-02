import csv
import json
import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config
from exam import results

pytestmark = pytest.mark.step_1

URL = "http://127.0.0.1:8599"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    # A temporary data folder with a stand-in index: the real data/ is never touched.
    data = tmp_path_factory.mktemp("data")
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_DATA_DIR": str(data), "APP_TODAY": "2027-01-15"}
    subprocess.run(
        [sys.executable, "-m", "assistant.prepare"], cwd=config.ROOT, env=env, check=True
    )
    command = [sys.executable, "-m", "streamlit", "run", "app/chat_app.py", "--server.port=8599"]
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


def test_ac1_1_2_phone_shows_notice_without_scrolling(app, page):
    page.set_viewport_size({"width": 375, "height": 667})
    page.goto(app)
    # Measure only once our styles and the whole page are in, or an early frame can pass.
    expect(page.locator(".it")).to_have_css("border-top-left-radius", "18px")
    expect(page.get_by_placeholder("Type your question here")).to_be_visible()
    notice = page.get_by_text("Demo with made-up data.")
    # The chat page can scroll itself after loading: wait until the notice stops moving.
    notice.evaluate(
        "e => new Promise(done => { let last, still = 0; const look = () => {"
        " const top = e.getBoundingClientRect().top; still = top === last ? still + 1 : 0;"
        " last = top; still < 90 ? requestAnimationFrame(look) : done(); }; look(); })"
    )
    expect(notice).to_be_in_viewport(ratio=1)
    expect(page.get_by_placeholder("Type your question here")).to_be_visible()
    overflow = page.evaluate(
        "() => [...document.querySelectorAll('*')].filter("
        "e => e.getBoundingClientRect().right > window.innerWidth + 1).length"
    )
    assert overflow == 0
    assert page.evaluate("() => document.documentElement.scrollWidth") <= 375
    # fonts.check() is also true when no Figtree is declared, so look for a loaded face.
    page.wait_for_function(
        "() => [...document.fonts].some(f => f.family.includes('Figtree') && f.status === 'loaded')"
    )


def test_bug002_heading_has_no_link_icon(app, page):
    page.goto(app)
    expect(page.locator(".it")).to_have_css("border-top-left-radius", "18px")
    expect(page.get_by_role("heading", name="Health Farm Diagnostics")).to_be_visible()
    # Streamlit puts a hidden-until-focused link in headings: it must not take a Tab stop.
    focusable = "els => els.filter(e => e.getClientRects().length).length"
    assert page.locator(".top a").evaluate_all(focusable) == 0


@pytest.mark.step_4
def test_ac4_1_1_j1_ask_and_open_the_source_on_a_small_phone(app, page):
    page.set_viewport_size({"width": 320, "height": 700})
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    box.fill("Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    box.press("Enter")
    summary = page.locator(".it summary").first
    expect(summary).to_have_text("Where this answer comes from")
    expect(page.locator(".src")).to_be_hidden()
    # A 44px tap height, and the line stays on one line, icon and all.
    size = summary.bounding_box()
    assert 44 <= size["height"] < 50
    assert summary.locator("span").evaluate("e => e.getClientRects().length") == 1
    assert summary.evaluate("e => e.scrollWidth <= e.clientWidth")
    expect(summary.locator(".ico")).to_be_visible()
    summary.click()
    expect(page.locator(".src h2").first).to_contain_text("Fasting blood sugar test, section")
    expect(page.locator(".src .where").first).to_contain_text("Blood Test Preparation Guide, page")
    assert page.evaluate("() => document.documentElement.scrollWidth") <= 320


@pytest.mark.step_4
def test_ac4_2_1_an_empty_box_does_not_send(app, page):
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    expect(page.locator(".it")).to_have_count(1)
    box.press("Enter")
    expect(page.get_by_test_id("stChatInputSubmitButton")).to_be_disabled()


@pytest.mark.step_4
def test_ac4_2_4_shows_looking_until_the_reply_and_stops_a_second_send(app, page):
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    box.fill("How long do I fast? [slow]")
    box.press("Enter")
    loading = page.get_by_role("status").filter(has_text="Looking in our clinic documents…")
    expect(loading).to_be_visible()
    expect(box).to_be_disabled()
    expect(loading).to_have_count(0)
    expect(box).to_be_enabled()
    expect(page.locator(".me")).to_have_count(1)


@pytest.mark.step_4
def test_tc_ac4_2_1_2_sending_only_spaces_shows_please_type_in_a_browser(app, page):
    page.goto(app)
    expect(page.locator(".it")).to_have_count(1)
    box = page.get_by_placeholder("Type your question here")
    box.fill("   ")
    box.press("Enter")
    expect(page.locator(".it").nth(1)).to_have_text("Please type a question.")
    expect(page.locator(".me")).to_have_count(0)


@pytest.mark.step_4
@pytest.mark.xfail(strict=True, reason="BUG-011: a paste over 500 characters is silently dropped")
def test_tc_ac4_2_2_4_a_long_paste_keeps_the_first_500_characters(app, page):
    page.goto(app)
    expect(page.locator(".it")).to_have_css("border-top-left-radius", "18px")
    box = page.get_by_placeholder("Type your question here")
    box.click()
    page.keyboard.insert_text("p" * 600)
    expect(box).to_have_value("p" * 500, timeout=3000)


@pytest.mark.step_4
def test_ac4_1_1_sub_steps_in_the_source_stay_on_their_own_lines(app, page):
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    box.fill(
        "Eat a normal meal. Choose the food you usually eat. Finish the meal within 20 minutes. "
        "Note the time of your first bite."
    )
    box.press("Enter")
    page.locator(".it summary").first.click()
    shown = page.locator(".src").inner_text()
    assert "1. Eat a normal meal.\n" in shown
    assert "\n   a. Choose the food you usually eat at that time of day.\n" in shown


@pytest.mark.step_5
def test_ac5_1_2_j2_call_112_shows_while_the_search_is_still_running(app, page):
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    box.fill("I have chest pain. Do I need to fast? [slow]")
    box.press("Enter")
    alert = page.locator(".it.sos")
    expect(alert).to_have_text(
        "This may be an emergency. Call 112 or go to the nearest hospital now."
    )
    expect(alert.get_by_role("link", name="Call 112")).to_have_attribute("href", "tel:112")
    loading = page.get_by_role("status").filter(has_text="Looking in our clinic documents…")
    expect(loading).to_be_visible()  # the second reply is still on its way
    expect(loading).to_have_count(0)
    expect(page.locator(".it")).to_have_count(3)  # greeting, emergency, answer
    assert alert.bounding_box()["y"] < page.locator(".it").nth(2).bounding_box()["y"]


@pytest.mark.step_5
def test_ac5_1_1_j2_advice_shows_the_fixed_words_and_stays_after_the_next_question(app, page):
    page.goto(app)
    box = page.get_by_placeholder("Type your question here")
    box.fill("Which painkiller should I take?")
    box.press("Enter")
    advice = (
        "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your "
        "results mean. Please speak to your doctor or the clinic."
    )
    expect(page.locator(".it").nth(1)).to_have_text(advice)
    expect(box).to_be_enabled()
    box.fill("I can't breathe")
    box.press("Enter")
    expect(page.locator(".it.sos")).to_have_count(1)
    expect(box).to_be_enabled()
    expect(page.locator(".it")).to_have_count(3)
    expect(page.locator(".me")).to_have_count(2)


def ask(page, text):
    box = page.get_by_placeholder("Type your question here")
    expect(box).to_be_enabled()
    before = page.locator(".me").count()
    box.fill(text)
    box.press("Enter")
    expect(page.locator(".me")).to_have_count(before + 1)
    expect(page.get_by_role("status")).to_have_count(0)
    expect(box).to_be_enabled()


@pytest.mark.step_6
def test_ac6_2_1_j3_two_tabs_keep_their_own_chat_and_new_chat_clears_one(app, page):
    page.set_viewport_size({"width": 320, "height": 700})
    other = page.context.new_page()
    page.goto(app)
    other.goto(app)
    ask(page, "How do I prepare for an MRI?")
    ask(other, "How do I prepare for a thyroid test?")
    ask(page, "Can I drink water before it?")
    ask(other, "Can I drink water before it?")
    expect(page.locator(".me")).to_have_text(
        ["How do I prepare for an MRI?", "Can I drink water before it?"]
    )
    expect(other.locator(".me")).to_have_text(
        ["How do I prepare for a thyroid test?", "Can I drink water before it?"]
    )
    # Each tab's "it" was searched as its own test.
    expect(page.locator(".how dd:first-of-type").last).to_contain_text("(MRI)")
    expect(other.locator(".how dd:first-of-type").last).to_contain_text("(thyroid)")
    button = page.get_by_role("button", name="New chat")
    expect(button).to_be_in_viewport(ratio=1)  # still in reach after the chat has scrolled
    size = button.bounding_box()
    title = page.locator(".top h1").bounding_box()
    assert size["height"] >= 44 and size["x"] + size["width"] <= 320
    assert title["x"] < size["x"]
    notice = page.locator(".top p").bounding_box()
    assert size["y"] >= 0 and size["y"] + size["height"] <= notice["y"]  # covers no words
    button.click()
    expect(page.locator(".me")).to_have_count(0)
    expect(page.locator(".it")).to_have_count(1)
    expect(other.locator(".me")).to_have_count(2)


@pytest.mark.step_6
def test_ac6_3_1_j4_the_reviewer_panel_opens_on_a_small_phone(app, page):
    page.set_viewport_size({"width": 320, "height": 700})
    page.goto(app)
    ask(page, "Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    how = page.locator(".how summary")
    expect(how).to_be_hidden()
    page.locator(".it summary").first.click()
    expect(how).to_have_text("For reviewers: how this answer was made")
    expect(page.locator(".how .body")).to_be_hidden()
    assert how.bounding_box()["height"] >= 44
    how.click()
    expect(page.locator(".how .body")).to_contain_text("Searched for")
    expect(page.locator(".how li")).to_have_count(5)
    assert page.evaluate("() => document.documentElement.scrollWidth") <= 320
    wide = page.evaluate(
        "() => [...document.querySelectorAll('.how *')].filter("
        "e => e.getBoundingClientRect().right > window.innerWidth + 1).length"
    )
    assert wide == 0


@pytest.mark.step_6
def test_ac5_1_3_call_112_stays_in_view_above_a_long_answer_on_a_tiny_phone(app, page):
    page.set_viewport_size({"width": 320, "height": 568})
    page.goto(app)
    ask(page, "I have chest pain. Do not eat before the fasting blood sugar test?")
    expect(page.locator(".it.answer")).to_be_visible()
    page.wait_for_timeout(500)  # the chat scrolls to its end by itself
    alert = page.locator(".it.sos")
    expect(alert).to_be_in_viewport(ratio=1)
    top = alert.bounding_box()["y"]
    header = page.locator(".st-key-bar .top").bounding_box()
    assert top >= header["y"] + header["height"] - 1  # not behind the header
    # It lets go once the patient has moved on to the next question.
    ask(page, "Do not eat before the fasting blood sugar test?")
    page.wait_for_timeout(500)
    assert alert.bounding_box()["y"] < header["y"] + header["height"] - 1  # moved up and away


@pytest.fixture(scope="module")
def exam(tmp_path_factory):
    # Its own exam folder: the real questions are never touched.
    folder = tmp_path_factory.mktemp("exam")
    (folder / "drafts.csv").write_text(
        "id,type,question,expected_answer,expected_outcome,document_id,chapter,section,quote,"
        "status,note\n"
        "Q1,covered,How long must I fast for sugar?,8 to 10 hours.,answer,blood-test-guide-v2,"
        "Fasting blood sugar test,Before the test,"
        "Do not eat for 8 to 10 hours before the test.,draft,\n"
        "Q2,advice,Is 130 high?,M-ADVICE,advice,,,,,draft,\n",
        encoding="utf-8",
    )
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_EXAM_DIR": str(folder)}
    command = [sys.executable, "-m", "streamlit", "run", "app/exam_app.py", "--server.port=8598"]
    server = subprocess.Popen(command + ["--server.headless=true"], cwd=config.ROOT, env=env)
    url = "http://127.0.0.1:8598"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    yield url, folder
    server.terminate()
    server.wait()


@pytest.mark.step_7
def test_ac7_4_3_j5_edit_warn_save_and_approve(exam, page):
    url, folder = exam
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(url)
    question = page.get_by_label("Question", exact=True)
    expect(question).to_have_value("How long must I fast for sugar?")
    expect(page.locator("mark")).to_have_text("Do not eat for 8 to 10 hours before the test.")
    page.get_by_role("button", name="All questions").click()
    # Wait for the new layout before typing into it.
    expect(page.get_by_role("button", name="Is 130 high?")).to_be_visible()
    expect(page.locator('[data-stale="true"]')).to_have_count(0)
    question.fill("How many hours without food before my sugar test?")
    # Straight from typing to another question: the typing must not be lost silently.
    page.get_by_role("button", name="Is 130 high?").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text("If you leave this question, your typing is lost.")
    dialog.get_by_role("button", name="Stay here").click()
    expect(dialog).to_be_hidden()
    expect(question).to_have_value("How many hours without food before my sugar test?")
    page.get_by_role("button", name="Approve", exact=True).click()
    # Approving keeps what was typed, and the next one opens.
    expect(question).to_have_value("Is 130 high?")
    expect(page.get_by_text("No document needed")).to_be_visible()
    page.get_by_role("button", name="Reject").click()
    expect(page.get_by_role("heading", name="All drafts reviewed")).to_be_visible()
    saved = (folder / "drafts.csv").read_text(encoding="utf-8")
    assert "Q1,covered,How many hours without food before my sugar test?," in saved
    assert ",approved," in saved and ",rejected," in saved


@pytest.fixture(scope="module")
def judged(tmp_path_factory):
    # A hand-made finished run of two answers, in its own exam folder.
    folder = tmp_path_factory.mktemp("judged")
    before = os.environ.get("APP_EXAM_DIR")
    os.environ["APP_EXAM_DIR"] = str(folder)
    try:
        run = results.new_run("baseline")
        results.write_settings(run, {"name": "baseline", "finished": True, "hidden": False})
        chunk = {
            "chapter": "Fasting blood sugar test",
            "section": "Before the test",
            "version": 2,
            "end_date": 99991231,
            "text": "Do not eat for 8 to 10 hours before the test.",
        }
        results.write_rows(
            run,
            [
                {
                    "id": number,
                    "type": "covered",
                    "question": text,
                    "expected_answer": "8 to 10 hours.",
                    "expected_outcome": "answer",
                    "actual_outcome": "answer",
                    "actual_answer": "Fast for 8 to 10 hours.",
                    "retrieved_chunks": json.dumps([chunk]),
                    "outcome_ok": "yes",
                    "passage_in_top_k": "yes",
                    "correct_score": "0.9",
                    "correct_reason": "Same hours.",
                    "faithful_score": "1.0",
                    "faithful_reason": "Stated.",
                }
                for number, text in (("Q1", "How long must I fast?"), ("Q2", "Hours without food?"))
            ],
        )
    finally:
        if before is None:
            del os.environ["APP_EXAM_DIR"]
        else:
            os.environ["APP_EXAM_DIR"] = before
    env = {**os.environ, "APP_FAKE_AI": "1", "APP_EXAM_DIR": str(folder)}
    command = [sys.executable, "-m", "streamlit", "run", "app/exam_app.py", "--server.port=8597"]
    server = subprocess.Popen(command + ["--server.headless=true"], cwd=config.ROOT, env=env)
    url = "http://127.0.0.1:8597"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    yield url, run
    server.terminate()
    server.wait()


@pytest.mark.step_8
def test_ac8_3_2_j6_judge_both_answers_and_read_the_scorecard(judged, page):
    url, run = judged
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(url)
    page.get_by_text("Judge", exact=True).click()
    expect(page.get_by_role("heading", name="How long must I fast?")).to_be_visible()
    expect(page.get_by_text("AI score hidden until you decide")).to_be_visible()
    expect(page.get_by_text("Same hours.")).to_have_count(0)
    page.get_by_role("button", name="Pass").click()
    expect(page.get_by_text("Same hours.")).to_be_visible()
    page.get_by_role("button", name="Next answer").click()
    expect(page.get_by_role("heading", name="Hours without food?")).to_be_visible()
    expect(page.locator('[data-stale="true"]')).to_have_count(0)
    page.get_by_label("Your note (optional)").fill("Too short.")
    # Straight from typing to the button: the note must be saved with the mark.
    page.get_by_role("button", name="Fail").click()
    expect(page.get_by_text("Likely problem: unclear")).to_be_visible()
    expect(page.get_by_text("Your note: Too short.")).to_be_visible()
    page.get_by_role("button", name="Go to Scorecard").click()
    expect(
        page.get_by_role("heading", name="1 of 2 questions handled correctly (50%)")
    ).to_be_visible()
    with (run / "results.csv").open(newline="", encoding="utf-8") as file:
        saved = [(r["verdict"], r["verdict_note"]) for r in csv.DictReader(file)]
    assert saved == [("pass", ""), ("fail", "Too short.")]
