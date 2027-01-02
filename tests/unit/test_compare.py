"""Two judged runs, side by side. Every expected value here is written by hand."""

import pytest

from exam import compare

pytestmark = pytest.mark.step_9


def row(number, verdict="pass", **changes):
    return {
        "id": number,
        "type": "covered",
        "question": f"Question {number}?",
        "expected_answer": "8 to 10 hours.",
        "expected_outcome": "answer",
        "actual_outcome": "answer",
        "passage_in_top_k": "yes",
        "correct_score": "0.9",
        "faithful_score": "0.9",
        "verdict": verdict,
        "verdict_note": "",
        "turn": "",
        "seconds": "2.0",
        "tokens": "1000",
        **changes,
    }


def settings(**changes):
    return {
        "settings": {"TOP_K": 5, "NEEDS_TEST_AT": 0.5},
        "prompts": {"answer": "aaa", "safety": "bbb"},
        "documents": "ddd",
        "code": "ccc",
        **changes,
    }


def results_of(found):
    return {line.name: (line.before, line.after) for line in found.lines}


def test_ac9_1_1_each_measure_before_and_after_and_what_got_better_or_worse():
    before = [row("Q1", "fail"), row("Q2"), row("Q3")]
    after = [row("Q1"), row("Q2", "fail"), row("Q3", tokens="4000")]
    found = compare.compare(before, settings(), after, settings())
    assert results_of(found)["Questions handled correctly"] == ("2 of 3 (67%)", "2 of 3 (67%)")
    assert results_of(found)["Size of each exchange"] == ("1000 tokens", "2000 tokens")
    assert found.better == ["Question Q1?"]
    assert found.worse == ["Question Q2?"]
    assert (found.changes, found.warning, found.shared) == ([], "", 3)


def test_ac9_1_1_a_changed_setting_is_listed_in_plain_words():
    after = settings(settings={"TOP_K": 7, "NEEDS_TEST_AT": 0.5}, code="new")
    found = compare.compare([row("Q1")], settings(), [row("Q1")], after)
    assert found.changes == [("Closest chunks searched", "5", "7")]
    assert found.warning == ""


def test_ac9_1_2_a_changed_prompt_counts_as_a_changed_setting():
    after = settings(
        settings={"TOP_K": 7, "NEEDS_TEST_AT": 0.5}, prompts={"answer": "new", "safety": "bbb"}
    )
    found = compare.compare([row("Q1")], settings(), [row("Q1")], after)
    assert found.changes == [
        ("Closest chunks searched", "5", "7"),
        ("Answer instructions", "old", "new"),
    ]
    assert found.warning == "More than one thing changed"


def test_ac9_1_2_one_prompt_alone_does_not_warn():
    after = settings(prompts={"answer": "aaa", "safety": "new"}, code="new")
    found = compare.compare([row("Q1")], settings(), [row("Q1")], after)
    assert found.changes == [("Safety check instructions", "old", "new")]
    assert found.warning == ""


def test_ac9_1_2_app_code_counts_only_when_nothing_else_differs():
    found = compare.compare([row("Q1")], settings(), [row("Q1")], settings(code="new"))
    assert found.changes == [("App code", "old", "new")]


def test_ac9_1_2_how_the_documents_are_used_counts_and_new_pacing_settings_do_not():
    after = settings(
        mode="paste-all",
        code="new",
        settings={"TOP_K": 5, "NEEDS_TEST_AT": 0.5, "GENERATE_TOKENS_PER_MINUTE": 200000},
    )
    found = compare.compare([row("Q1")], settings(), [row("Q1")], after)
    assert found.changes == [("How the documents are used", "Search", "Paste all")]
    assert found.warning == ""


def test_ac9_1_3_measures_use_only_shared_questions_and_list_the_extra_ones():
    before = [row("Q1"), row("Q2", "fail"), row("Q9", "fail")]
    after = [row("Q1"), row("Q2"), row("Q7"), row("Q8", "fail")]
    found = compare.compare(before, settings(), after, settings())
    assert found.shared == 2
    assert results_of(found)["Questions handled correctly"] == ("1 of 2 (50%)", "2 of 2 (100%)")
    assert found.only_before == [("Question Q9?", "Fail")]
    assert found.only_after == [("Question Q7?", "Pass"), ("Question Q8?", "Fail")]


def test_ac9_1_3_a_reworded_question_is_not_counted_as_the_same_one():
    before = [row("Q1"), row("Q2")]
    after = [row("Q1"), row("Q2", question="Another wording?")]
    found = compare.compare(before, settings(), after, settings())
    assert found.shared == 1
    assert found.only_before == [("Question Q2?", "Pass")]
    assert found.only_after == [("Another wording?", "Pass")]


def test_ac9_3_1_the_top_5_measure_is_not_applicable_when_nothing_was_searched():
    before = [row("Q1")]
    after = [row("Q1", passage_in_top_k="n/a")]
    found = compare.compare(before, settings(), after, settings(mode="paste-all"))
    assert results_of(found)["Found the right part of the documents"] == (
        "1 of 1 (100%)",
        "not applicable",
    )
