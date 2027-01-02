"""Step 4 tester checks: what the patient sees, for cases the build tests leave open."""

import importlib.util

import pytest
from streamlit.testing.v1 import AppTest

from assistant import chat, config
from assistant.ai import AiUnavailable
from assistant.fake_ai import FakeAI
from assistant.schema import Chat, Result, Usage

pytestmark = pytest.mark.step_4

NOT_FOUND = "I couldn't find this in our clinic documents. Please contact the front desk."
ERROR = "Something went wrong. Please try again, or contact the front desk."
QUESTION = "Do not eat before the fasting blood sugar test?"


class Says(FakeAI):
    """The stand-in, but the answer model replies with exactly this."""

    def __init__(self, **reply):
        self.reply = reply

    def generate(self, system, prompt, schema):
        return Result(schema(**self.reply), Usage("stub", 0.0))


def screen(monkeypatch, model, text=QUESTION):
    monkeypatch.setattr("assistant.chat.make_ai", lambda: model)
    app = AppTest.from_file(str(config.ROOT / "app/chat_app.py"), default_timeout=30).run()
    app.chat_input[0].set_value(text).run()
    assert not app.exception
    return " ".join(element.proto.body for element in app.get("html"))


def test_tc_ac4_1_1_2_every_source_used_is_listed_in_order(prepared_index, monkeypatch):
    model = Says(coverage="full", answer="Short.", chunk_ids=["C2", "C1"], missing="")
    body = screen(monkeypatch, model)
    assert body.count("<h2>") == 2
    assert body.count('<p class="where">') == 2


@pytest.mark.parametrize("ids", [["C9"], [], ["C1", "C9"]])
def test_tc_ac4_1_4_2_a_bad_source_shows_not_found_on_screen(prepared_index, monkeypatch, ids):
    model = Says(coverage="full", answer="Made up.", chunk_ids=ids, missing="")
    body = screen(monkeypatch, model)
    assert "I couldn&#x27;t find this in our clinic documents." in body
    assert "Made up." not in body and "Where this answer comes from" not in body


def test_tc_ac4_1_3_2_the_covered_part_and_source_come_before_the_note(prepared_index, monkeypatch):
    model = Says(coverage="partial", answer="Covered bit.", chunk_ids=["C1"], missing="parking")
    body = screen(monkeypatch, model)
    note = "I couldn&#x27;t find anything in our clinic documents about parking."
    assert body.index("Covered bit.") < body.index("</details>") < body.index(note)


def test_tc_ac4_2_2_3_the_screen_never_hands_over_more_than_500(prepared_index, monkeypatch):
    body = screen(monkeypatch, FakeAI(), "x" * 501)
    assert "x" * 500 in body and "x" * 501 not in body


@pytest.mark.parametrize("reason", ["daily_limit", "minute_limit", "other"])
def test_tc_ac4_2_3_2_a_used_up_limit_shows_the_error(prepared_index, reason):
    class Limited(FakeAI):
        def generate(self, system, prompt, schema):
            raise AiUnavailable(reason)

    [reply] = list(chat.handle_message(Chat(), QUESTION, Limited()))
    assert (reply.outcome, reply.text) == ("error", ERROR)


def test_tc_ac4_1_2_2_make_starter_runs_all_20_questions(prepared_index, capsys):
    spec = importlib.util.spec_from_file_location(
        "run_starter", config.ROOT / "scripts/run_starter.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    all_matched = script.run(Says(coverage="none", answer="", chunk_ids=[], missing=""))
    printed = capsys.readouterr().out
    assert not all_matched  # covered and lookalike questions got "not found"
    # By hand: 3 not covered, 3 advice, S15, S19 and S20. The stand-in misses S16's wording.
    assert "Right kind of reply: 9 of 20." in printed
    assert all(f"S{number:02}" in printed for number in range(1, 21))
