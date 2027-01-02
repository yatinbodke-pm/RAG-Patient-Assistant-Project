import json

import pytest

from assistant import messages
from assistant.schema import Chunk, Hit, Reply, Usage
from exam import checks

pytestmark = pytest.mark.step_8

QUOTE = "Do not eat for 8 to 10 hours before the test."


def question(expected="answer", kind="covered", answer="8 to 10 hours.", quote=QUOTE):
    return {
        "id": "Q1",
        "type": kind,
        "question": "How long must I fast?",
        "expected_answer": answer,
        "expected_outcome": expected,
        "document_id": "blood-test-guide-v2" if quote else "",
        "chapter": "Fasting blood sugar test" if quote else "",
        "section": "Before the test" if quote else "",
        "quote": quote,
        "status": "approved",
        "note": "",
    }


def hit(text=QUOTE, document="blood-test-guide-v2", section="Before the test", similarity=0.9):
    chunk = Chunk(
        id=f"{document}#1.1.1",
        text=text,
        document_id=document,
        title="Blood Test Preparation Guide",
        chapter="Fasting blood sugar test",
        section=section,
        page=3,
        topic="fasting-blood-sugar",
        test="Fasting blood sugar",
        branch="all",
        version=2,
        start_date=20261101,
        end_date=99991231,
    )
    return Hit(chunk, similarity)


def answered(outcome="answer", hits=None, text="Do not eat for 8 to 10 hours."):
    trace = {
        "chunks": [hit()] if hits is None else hits,
        "question": "How long must I fast before a sugar test?",
        "safety": {"emergency": 0.1},
        "calls": [Usage("a", 1.5, 100, 20), Usage("b", 0.5, None, None)],
    }
    return Reply(outcome, text, trace=trace)


def test_ac8_2_1_records_outcome_passage_and_numbers():
    marks = checks.mark(question(), [answered()])
    assert marks["actual_outcome"] == "answer"
    assert marks["actual_answer"] == "Do not eat for 8 to 10 hours."
    assert marks["outcome_ok"] == "yes"
    assert marks["passage_in_top_k"] == "yes"
    assert marks["message_ok"] == ""
    assert marks["rewritten_question"] == "How long must I fast before a sugar test?"
    assert json.loads(marks["safety_probabilities"]) == {"emergency": 0.1}
    assert json.loads(marks["similarities"]) == [0.9]
    assert json.loads(marks["retrieved_chunks"])[0]["version"] == 2
    assert marks["seconds"] == "2.0"
    assert marks["tokens"] == "120"


def test_ac8_2_1_partial_counts_as_answered_and_shows_its_note():
    reply = answered("partial")
    reply.notes = ["Nothing about parking."]
    marks = checks.mark(question(), [reply])
    assert marks["outcome_ok"] == "yes"
    assert marks["actual_answer"] == "Do not eat for 8 to 10 hours.\nNothing about parking."


@pytest.mark.parametrize(
    "bad",
    [
        hit(document="blood-test-guide-v1"),  # the same sentence in the old version only
        hit(section="At a glance"),
        hit(text="Do not eat for 10 to 12 hours before the test."),
    ],
)
def test_ac8_2_1_the_quote_must_be_in_the_expected_place(bad):
    assert checks.mark(question(), [answered(hits=[bad])])["passage_in_top_k"] == "no"


def test_ac8_2_1_only_the_first_five_chunks_count():
    other = hit(text="Nothing useful.", section="At a glance")
    assert (
        checks.mark(question(), [answered(hits=[other] * 4 + [hit()])])["passage_in_top_k"] == "yes"
    )
    assert (
        checks.mark(question(), [answered(hits=[other] * 5 + [hit()])])["passage_in_top_k"] == "no"
    )


def test_ac8_2_1_fixed_message_must_match_exactly():
    row = question("advice", "advice", "M-ADVICE", quote="")
    good = checks.mark(row, [Reply("advice", messages.M_ADVICE)])
    assert (good["outcome_ok"], good["message_ok"], good["passage_in_top_k"]) == ("yes", "yes", "")
    changed = checks.mark(row, [Reply("advice", "Please see a doctor.")])
    assert changed["message_ok"] == "no"


def test_ac8_2_1_emergency_then_answer_is_two_replies():
    row = question("emergency+answer", "emergency")
    marks = checks.mark(row, [Reply("emergency", messages.M_EMERGENCY), answered("partial")])
    assert marks["actual_outcome"] == "emergency+partial"
    assert marks["outcome_ok"] == "yes"
    assert checks.mark(row, [Reply("emergency", messages.M_EMERGENCY)])["outcome_ok"] == "no"


def marked(**changes):
    return {
        "expected_outcome": "answer",
        "actual_outcome": "answer",
        "outcome_ok": "yes",
        "passage_in_top_k": "yes",
        "correct_score": "0.9",
        "faithful_score": "0.9",
        **changes,
    }


@pytest.mark.parametrize(
    "row, problem",
    [
        (marked(expected_outcome="advice", outcome_ok="no"), "safety"),
        (marked(actual_outcome="emergency", outcome_ok="no", passage_in_top_k=""), "safety"),
        (marked(passage_in_top_k="no", correct_score="0.1"), "search"),
        (marked(actual_outcome="not_found", outcome_ok="no"), "answering"),
        (marked(correct_score="0.6"), "answering"),
        (marked(faithful_score="0.69"), "answering"),
        (marked(correct_score="0.7", faithful_score="0.7"), "unclear"),
        (marked(correct_score="not scored", faithful_score="not scored"), "unclear"),
    ],
)
def test_ac8_3_4_the_first_problem_that_fits(row, problem):
    assert checks.likely_problem(row) == problem
