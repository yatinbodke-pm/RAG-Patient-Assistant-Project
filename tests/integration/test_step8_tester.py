"""Tester checks for step 8. Includes the checks for BUG-021 and BUG-022."""

import json

import pytest
from test_judge_screen import make_run, open_tab, row, words
from test_runner import (
    CHAT_COLUMNS,
    FAST,
    PAIN,
    TURNS,
    Counting,
    Marker,
    go,
    only_run,
    question,
    rows,
)

from assistant import config
from assistant.ai import AiUnavailable
from assistant.schema import Chunk, Hit, Reply
from exam import checks, questions, results, runner

pytestmark = pytest.mark.step_8


@pytest.fixture
def runner_files(monkeypatch, tmp_path, prepared_index):
    (tmp_path / "exam").mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(tmp_path / "exam"))
    questions.write("practice", [question("Q1", FAST), question("Q2", PAIN, "advice")])
    questions.write_csv(tmp_path / "exam" / "chats.csv", CHAT_COLUMNS, TURNS)


@pytest.fixture
def screen_folder(monkeypatch, tmp_path):
    (tmp_path / "exam").mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(tmp_path / "exam"))


def test_tc_ac8_2_1_5_the_right_sentence_under_another_chapter_does_not_count():
    sentence = "Do not eat for 8 to 10 hours before the test."
    place = {"document_id": "guide", "section": "Before the test", "quote": sentence}
    chunk = Chunk(
        id="guide#1.1.1",
        text=sentence,
        document_id="guide",
        title="Guide",
        chapter="Lipid profile test",
        section="Before the test",
        page=3,
        topic="lipid",
        test="Lipid profile",
        branch="all",
        version=2,
        start_date=20261101,
        end_date=99991231,
    )
    reply = Reply("answer", sentence, trace={"chunks": [Hit(chunk, 0.9)]})
    wanted = {**place, "expected_answer": "8 to 10 hours.", "expected_outcome": "answer"}
    right = checks.mark({**wanted, "chapter": "Lipid profile test"}, [reply])
    wrong = checks.mark({**wanted, "chapter": "Fasting blood sugar test"}, [reply])
    assert (right["passage_in_top_k"], wrong["passage_in_top_k"]) == ("yes", "no")


@pytest.mark.parametrize("call", ["embed", "generate"])
def test_tc_ac8_1_3_4_a_daily_limit_on_any_model_stops_the_run(runner_files, call):
    ai = Counting()

    def used_up(*args, **kwargs):
        raise AiUnavailable("daily_limit")

    setattr(ai, call, used_up)
    code, said = go(ai=ai)
    assert code == 1 and said.endswith(runner.DAILY_LIMIT)
    assert not rows(only_run())


@pytest.mark.parametrize("part", ["documents", "prompts", "code"])
def test_tc_ac8_1_2_5_changed_files_start_a_new_run(runner_files, part):
    go(ai=Counting(fail_on="pain"))
    folder = only_run()
    settings = results.read_settings(folder)
    results.write_settings(folder, {**settings, part: "something else"})
    _, said = go()
    assert f"changed: {part}" in said and len(results.all_runs()) == 2


def test_tc_ac8_2_2_6_the_marker_is_asked_the_full_follow_up_question(runner_files):
    marker = Marker()
    go(marker=marker)
    found = rows(only_run())
    rewritten = found["C01-2"]["rewritten_question"]
    assert rewritten != TURNS[1]["question"]
    asked = [call[0] for call in marker.calls]
    assert rewritten in asked and TURNS[1]["question"] not in asked


def test_tc_ac8_2_2_7_passages_below_the_cut_off_are_not_shown_to_the_marker(runner_files):
    ai, marker = Counting(), Marker()
    ai.min_similarity = 0.52  # the stand-in's scores for the first question straddle this
    go(ai=ai, marker=marker)
    found = json.loads(rows(only_run())["Q1"]["similarities"])
    close = [s for s in found if s >= ai.min_similarity]
    assert marker.calls[0][0] == FAST
    assert 0 < len(close) < len(found)
    assert len(marker.calls[0][3]) == len(close)


def test_tc_ac8_1_2_6_a_question_added_between_runs_is_answered(runner_files):
    go(ai=Counting(fail_on="pain"))
    extra = question("Q9", "Which scans use X-rays?")
    questions.write("practice", [*questions.read("practice"), extra])
    ai = Counting()
    assert go(ai=ai)[0] == 0
    assert "Q9" in rows(only_run()) and FAST not in ai.asked


def test_tc_ac8_3_1_10_the_scorecard_does_not_move_me_to_another_run(screen_folder):
    old = make_run("baseline")
    for number in ("Q1", "Q2"):
        results.judge(old, number, "pass", "", "")
    changed = [row(r, f"Newer {r}?", actual_answer="Different.") for r in ("Q1", "Q2")]
    make_run("fix-1", rows=changed)
    app = open_tab("Judge")
    assert "Newer Q1?" in words(app)
    app.session_state["tab"] = "Scorecard"
    app.run()
    app.session_state["tab"] = "Judge"
    app.run()
    assert "Newer Q1?" in words(app)


@pytest.mark.parametrize("cell, tab", [("retrieved_chunks", "Judge"), ("seconds", "Scorecard")])
def test_tc_ac8_3_1_11_a_damaged_cell_is_named_like_a_damaged_file(screen_folder, cell, tab):
    folder = make_run(rows=[row("Q1", "First question?", **{cell: "[{oops", "verdict": "pass"})])
    app = open_tab(tab)
    assert folder.name in " ".join(e.value for e in app.error).replace("\\", "")


def test_tc_ac8_4_1_6_not_scored_answers_are_counted_on_the_scorecard(screen_folder):
    folder = make_run(rows=[row("Q1", "First question?", correct_score="not scored")])
    results.judge(folder, "Q1", "pass", "", "")
    app = open_tab("Scorecard")
    assert "Answers not scored by the AI marker: 1." in words(app)
    assert config.PASS_MARK == 0.7 and "Go to Judge" not in [b.label for b in app.button]
