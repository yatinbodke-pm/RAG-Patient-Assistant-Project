"""Tester's extra checks for step 6: reviewer panel escaping, versions, test names, logs."""

import pytest
from streamlit.testing.v1 import AppTest

from assistant import chat, config, search
from assistant.fake_ai import FakeAI
from assistant.schema import Chat, Chunk, Hit, Result, Usage

pytestmark = pytest.mark.step_6

NASTY = '<script>alert(1)</script></details><img src=x onerror=alert(2)> "q" & [a](http://x.y)'


def hit(text="Do not eat.", title="Guide", version=2, start=20261101, end=99991231):
    chunk = Chunk(
        "d#1.1.1", text, "d", title, title, title, 3, "t", "t", "all", version, start, end
    )
    return Hit(chunk, 0.9)


class Scripted(FakeAI):
    """A hand-written rewrite (question, test) and, if set, answer text and coverage."""

    def __init__(self, rewrite=None, answer=None, coverage="full", missing=""):
        self.rewrite, self.text, self.coverage, self.missing = rewrite, answer, coverage, missing

    def generate(self, system, prompt, schema):
        if "standalone_question" in schema.model_fields:
            question, test = self.rewrite
            value = schema(standalone_question=question, test_name=test, unclear=False)
            return Result(value, Usage("fake", 0.0))
        result = super().generate(system, prompt, schema)
        if self.text:
            result.value.answer = self.text
            result.value.coverage = self.coverage
            result.value.missing = self.missing
        return result


def screen(monkeypatch, ai, *messages):
    monkeypatch.setattr(chat, "make_ai", lambda: ai)
    app = AppTest.from_file(str(config.ROOT / "app/chat_app.py"), default_timeout=30).run()
    for message in messages:
        app.chat_input[0].set_value(message).run()
        assert not app.exception
    return " ".join(element.proto.body for element in app.get("html"))


def test_tc_ac6_3_1_1_question_and_document_text_are_escaped_in_the_panel(
    prepared_index, monkeypatch
):
    monkeypatch.setattr(search, "search", lambda question, ai: [hit(NASTY, title=NASTY)])
    ai = Scripted((NASTY, NASTY), answer=NASTY)
    body = screen(monkeypatch, ai, "How long do I fast?", "and then?")
    assert "<script" not in body and "<img" not in body
    assert "<dt>Searched for</dt><dd>&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert body.count("</details>") == body.count("<details>") == 4


@pytest.mark.parametrize("version, start, shown", [(1, 20260101, "version 1, from 1 Jan 2026")])
def test_tc_ac6_3_1_2_an_outdated_version_is_shown_as_used(
    prepared_index, monkeypatch, version, start, shown
):
    old = hit(version=version, start=start, end=20261031)
    monkeypatch.setattr(search, "search", lambda question, ai: [old])
    body = screen(monkeypatch, Scripted(), "How long do I fast?")
    assert shown in body and "page 3): " in body and "similarity 0.90" in body


@pytest.mark.parametrize(
    "text, shown",
    [("x" * 150, "x" * 150), ("word " * 31, ("word " * 30).strip() + "…")],
)
def test_tc_ac6_3_1_3_snippet_length(prepared_index, monkeypatch, text, shown):
    monkeypatch.setattr(search, "search", lambda question, ai: [hit(text)])
    body = screen(monkeypatch, Scripted(), "How long do I fast?")
    assert f"<q>{shown}</q>" in body


@pytest.mark.parametrize(
    "test, answer, coverage, expected",
    [
        ("MRI scan", "Before your MRI, drink water.", "full", "Before your MRI, drink water."),
        ("HbA1c", "No fasting.", "partial", "For HbA1c: No fasting."),
        ("MRI", "Yes.", "full", "For MRI: Yes."),
    ],
)
def test_tc_ac6_1_1_1_every_follow_up_answer_names_its_test(
    prepared_index, test, answer, coverage, expected
):
    ai = Scripted(
        ("Do not eat for 8 to 10 hours before the fasting blood sugar test?", test),
        answer=answer,
        coverage=coverage,
        missing="price",
    )
    session = Chat()
    list(chat.handle_message(session, "How do I prepare for an MRI?", Scripted()))
    [reply] = list(chat.handle_message(session, "And that?", ai))
    assert reply.text == expected


def test_tc_ac6_1_1_2_the_rewritten_question_is_not_logged(prepared_index):
    session = Chat()
    list(chat.handle_message(session, "How do I prepare for an MRI?", Scripted()))
    ai = Scripted(("Water before zebra scan?", "zebra"), answer="Yes.")
    list(chat.handle_message(session, "And that?", ai))
    log = (config.data_dir() / "app.log").read_text(encoding="utf-8")
    assert len(log.splitlines()) == 2 and "zebra" not in log and "MRI" not in log
