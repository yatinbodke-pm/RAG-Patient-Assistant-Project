import pytest
from streamlit.testing.v1 import AppTest

from assistant import answer, config


def start():
    return AppTest.from_file(str(config.ROOT / "app/chat_app.py"), default_timeout=30).run()


def send(app, text):
    app.chat_input[0].set_value(text).run()
    assert not app.exception
    return shown(app)


def shown(app):
    """The chat's bubbles, as the HTML we wrote."""
    return " ".join(element.proto.body for element in app.get("html"))


@pytest.mark.step_1
def test_ac1_1_1_shows_notice_greeting_and_box():
    app = start()
    assert not app.exception
    text = " ".join(m.value for m in app.markdown)
    assert "Demo with made-up data. Please don&#x27;t enter personal details." in text
    assert "Hello. Ask me how to prepare for a test, or about our clinic&#x27;s rules." in text
    assert app.chat_input[0].placeholder == "Type your question here"


@pytest.mark.step_4
def test_ac4_1_1_shows_the_answer_and_a_closed_source_panel(prepared_index):
    body = send(start(), "Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    assert "Where this answer comes from" in body
    assert "<details" in body and "<details open" not in body
    assert "Fasting blood sugar test, section &quot;" in body
    assert "Blood Test Preparation Guide, page " in body
    assert "8 to 10 hours" in body


@pytest.mark.step_4
def test_ac4_1_2_not_found_has_no_source_panel(prepared_index):
    body = send(start(), "zzz qqq xxx")
    assert "I couldn&#x27;t find this in our clinic documents." in body
    assert "Where this answer comes from" not in body


@pytest.mark.step_4
def test_ac4_1_5_nothing_from_outside_becomes_a_link_image_or_tag(prepared_index, monkeypatch):
    nasty = '<img src="http://x.test/a.png"> <a href="http://x.test">tap</a> [go](http://x.test)'
    real = answer.answer

    def spoiled(question, hits, ai, **more):
        reply = real(question, hits, ai, **more)
        reply.text = nasty
        reply.sources[0].text = f"{nasty}\n\n- {nasty}\n\n| {nasty} | b |\n| --- | --- |"
        reply.sources[0].section = nasty
        reply.notes = [nasty]
        return reply

    monkeypatch.setattr(answer, "answer", spoiled)
    body = send(start(), f"{nasty} before the fasting blood sugar test")
    assert "<details" in body  # the spoiled answer really reached the screen
    assert "<img" not in body and "<a " not in body
    assert "&lt;img src=" in body and "&lt;a href=" in body


@pytest.mark.step_4
def test_ac4_1_5_tables_and_lists_still_show_as_such(prepared_index, monkeypatch):
    real = answer.answer

    def with_table(question, hits, ai, **more):
        reply = real(question, hits, ai, **more)
        reply.sources[0].text = (
            "Before.\n\n| What | Rule |\n| --- | --- |\n| Food | None |\n\n"
            "- One\n- Two\n\n1. First\n2. Second"
        )
        return reply

    monkeypatch.setattr(answer, "answer", with_table)
    body = send(start(), "fasting blood sugar test")
    assert "<th>What</th><th>Rule</th>" in body
    assert "<td>Food</td><td>None</td>" in body
    assert "<ul><li>One</li><li>Two</li></ul>" in body
    assert "<ol><li>First</li><li>Second</li></ol>" in body
    assert "<p>Before.</p>" in body and "---" not in body


@pytest.mark.step_4
def test_ac4_2_1_only_spaces_shows_please_type():
    body = send(start(), "   ")
    assert "Please type a question." in body
    assert 'class="me"' not in body


@pytest.mark.step_4
def test_ac4_2_2_the_box_stops_at_500():
    assert start().chat_input[0].proto.max_chars == 500


@pytest.mark.step_4
def test_ac4_2_3_shows_the_error_and_lets_the_patient_ask_again(prepared_index):
    app = start()
    body = send(app, "[fail]")
    assert "Something went wrong. Please try again, or contact the front desk." in body
    body = send(app, "Do not eat before the fasting blood sugar test?")
    assert "Where this answer comes from" in body
    assert "Something went wrong." in body  # the earlier turn stays on screen
