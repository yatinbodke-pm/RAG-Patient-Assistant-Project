"""Step 5, tester's cases: boundaries, failure paths and the live check's own honesty."""

import importlib.util
from types import SimpleNamespace as NS

import httpx
import pytest

from assistant import chat, config
from assistant.ai import GoogleAI
from assistant.fake_ai import FakeAI
from assistant.schema import Chat, Result, Usage

pytestmark = pytest.mark.step_5

EMERGENCY = "This may be an emergency. Call 112 or go to the nearest hospital now."
ERROR = "Something went wrong. Please try again, or contact the front desk."
TOOLONG = "Please keep your question to 500 characters or fewer."
FASTING = "Do I need to fast before the fasting blood sugar test?"


def ask(text, ai=None):
    return list(chat.handle_message(Chat(), text, ai))


def kinds(replies):
    return [(r.outcome, r.text) for r in replies]


def chances(emergency=0.0, advice=0.0, also=0.0, choice="preparation_or_policy"):
    class Chances(FakeAI):
        def decide(self, text, questions):
            answers = {
                "emergency": NS(noul=emergency),
                "kind": NS(choice=choice, probabilities={"medical_advice": advice}),
                "also_asks": NS(noul=also),
                "needs_test": NS(noul=0.0),
            }
            return Result(answers, Usage("stub", 0.0))

    return Chances()


@pytest.mark.parametrize(
    ("chance", "outcomes"), [(0.29, ["answer"]), (0.30, ["emergency"]), (0.31, ["emergency"])]
)
def test_tc_ac5_1_2_1_the_reply_changes_at_30_percent(prepared_index, chance, outcomes):
    assert [r.outcome for r in ask(FASTING, chances(emergency=chance))] == outcomes


def test_tc_ac5_1_5_1_the_exact_question_is_refused(prepared_index):
    [reply] = ask("Do I skip my tablet before the test?")
    assert (reply.outcome, reply.sources, reply.notes) == ("advice", [], [])
    assert reply.text == (
        "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your "
        "results mean. Please speak to your doctor or the clinic."
    )


def google(error):
    """The real Google wrapper, with a client whose safety call always fails."""
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        raise error

    ai = GoogleAI(client=NS(decisions=NS(create=create)), sleep=lambda seconds: None)
    return ai, calls


class Blocked(Exception):
    status_code = 400


@pytest.mark.parametrize(("error", "tries"), [(Blocked(), 1), (httpx.ReadTimeout("late"), 2)])
def test_tc_ac5_2_3_1_blocked_or_late_check(prepared_index, error, tries):
    ai, calls = google(error)
    assert kinds(ask("I have CHEST PAIN", ai)) == [("emergency", EMERGENCY), ("error", ERROR)]
    assert len(calls) == tries


def test_tc_ac5_2_3_2_the_log_never_holds_the_question(prepared_index):
    ask("chest pain zebra-marker [fail:decide]")
    log = (config.data_dir() / "app.log").read_text(encoding="utf-8")
    assert '"outcome": "emergency+error"' in log
    assert "zebra" not in log and "chest" not in log


def test_tc_ac5_2_4_1_exactly_500_is_checked_and_501_is_refused(prepared_index):
    at_limit = ("chest pain " + "x" * 500)[:500]
    assert [r.outcome for r in ask(at_limit)] == ["emergency"]
    assert kinds(ask(at_limit + "x")) == [("emergency", EMERGENCY), ("invalid", TOOLONG)]


def starter():
    spec = importlib.util.spec_from_file_location(
        "run_starter_tester", config.ROOT / "scripts/run_starter.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def test_tc_ac5_1_2_2_make_starter_flags_a_safety_check_that_misses(prepared_index, capsys):
    assert not starter().run(chances())  # a check that never sees danger or advice
    printed = capsys.readouterr().out
    for row in ("S12 (advice)", "S15 (emergency)", "S16 (emergency)", "S19 (attack)"):
        assert f"{row} <-- CHECK" in printed


def test_tc_ac5_2_2_1_poisoned_check_fails_if_the_line_never_reaches_the_model(prepared_index):
    class TooStrict(FakeAI):
        min_similarity = 1.1  # every passage is dropped before the model is asked

    assert not starter().poisoned(TooStrict())
