import json

import pytest

from assistant import chat, config
from assistant.ai import AiUnavailable
from assistant.fake_ai import FakeAI
from assistant.schema import Chat

pytestmark = pytest.mark.step_4

ERROR = "Something went wrong. Please try again, or contact the front desk."


def ask(text, session=None, ai=None):
    session = session or Chat()
    return list(chat.handle_message(session, text, ai))


class NoCalls:
    """Any use of Google is a failure."""

    def __getattr__(self, name):
        raise AssertionError(f"Google was used: {name}")


def test_ac4_1_1_a_covered_question_is_answered_from_the_documents(prepared_index):
    [reply] = ask("Do not eat for 8 to 10 hours before the fasting blood sugar test?")
    assert reply.outcome == "answer"
    assert "8 to 10 hours" in reply.text
    assert reply.sources[0].chapter == "Fasting blood sugar test"


def test_ac4_2_1_only_spaces_asks_for_a_question_without_google():
    session = Chat()
    [reply] = ask("   \n ", session, NoCalls())
    assert (reply.outcome, reply.text) == ("invalid", "Please type a question.")
    assert session.question_count == 0


def test_ac4_2_2_501_characters_are_refused_without_google():
    [reply] = ask("x" * 501, ai=NoCalls())
    assert (reply.outcome, reply.text) == (
        "invalid",
        "Please keep your question to 500 characters or fewer.",
    )


def test_ac4_2_2_500_characters_are_accepted(prepared_index):
    session = Chat()
    [reply] = ask("x" * 500, session)
    assert reply.outcome != "invalid"
    assert session.question_count == 1


def test_ac4_2_3_google_down_shows_the_error_and_the_next_question_works(prepared_index):
    session = Chat()
    [failed] = ask("fasting [fail]", session)
    assert (failed.outcome, failed.text) == ("error", ERROR)
    [again] = ask("Do not eat before the fasting blood sugar test?", session)
    assert again.outcome == "answer"
    assert len(session.turns) == 2


def test_ac4_2_3_documents_not_prepared_shows_the_error():
    [reply] = ask("How long do I fast?")
    assert (reply.outcome, reply.text) == ("error", ERROR)


def test_ac4_2_3_no_key_shows_the_error(prepared_index, monkeypatch):
    monkeypatch.delenv("APP_FAKE_AI")
    [reply] = ask("How long do I fast?")
    assert reply.text == ERROR


def test_ac4_2_3_any_other_fault_shows_the_error_not_the_details(prepared_index):
    class Broken(FakeAI):
        def generate(self, system, prompt, schema):
            raise RuntimeError("secret internal detail")

    [reply] = ask("Do not eat before the fasting blood sugar test?", ai=Broken())
    assert (reply.outcome, reply.text) == ("error", ERROR)


def test_ac4_2_3_the_log_has_one_line_per_question_and_no_text(prepared_index):
    session = Chat()
    ask("Do not eat before the fasting blood sugar test? zebra", session)
    ask("zebra [fail]", session)
    raw = (config.data_dir() / "app.log").read_text(encoding="utf-8")
    lines = [json.loads(line) for line in raw.splitlines()]
    assert [line["outcome"] for line in lines] == ["answer", "error"]
    assert all(line["chat_id"] == session.chat_id for line in lines)
    assert set(lines[0]) == {"time", "chat_id", "outcome", "seconds", "tokens"}
    assert "zebra" not in raw and "8 to 10 hours" not in raw


def test_ac4_2_3_a_log_that_cannot_be_written_does_not_break_the_answer(
    prepared_index,
):
    (config.data_dir() / "app.log").mkdir()
    [reply] = ask("Do not eat before the fasting blood sugar test?")
    assert reply.outcome == "answer"


@pytest.mark.parametrize(
    ("fault", "written"),
    [
        (AiUnavailable("daily_limit", "secret zebra"), "AiUnavailable: daily_limit"),
        (AiUnavailable("minute_limit", "secret zebra"), "AiUnavailable: minute_limit"),
        (RuntimeError("secret zebra"), "RuntimeError"),
    ],
)
def test_ac4_2_3_the_log_says_why_without_the_message(prepared_index, fault, written):
    class Broken(FakeAI):
        def generate(self, system, prompt, schema):
            raise fault

    ask("Do not eat before the fasting blood sugar test?", ai=Broken())
    raw = (config.data_dir() / "app.log").read_text(encoding="utf-8")
    assert json.loads(raw)["error"] == written
    assert "zebra" not in raw
