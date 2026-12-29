import os
import subprocess
import sys
import time
import urllib.request

import pytest
from playwright.sync_api import expect

from assistant import config

pytestmark = pytest.mark.step_1

URL = "http://127.0.0.1:8599"


@pytest.fixture(scope="module")
def app():
    env = {**os.environ, "APP_FAKE_AI": "1"}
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
