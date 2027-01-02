"""Tester checks for step 9 and the 31 Dec 2026 change to R4. Offline; expected values by hand."""

import json
import os
import subprocess

import pytest
from streamlit.testing.v1 import AppTest
from test_runner import Counting, Marker, exam_folder, only_run, rows  # noqa: F401

from assistant import answer, config, safety, search
from assistant.ai import GoogleAI
from assistant.chat import handle_message
from assistant.fake_ai import FakeAI
from assistant.schema import Chat
from exam import compare, results, runner

pytestmark = pytest.mark.step_9

ADVICE = (
    "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your "
    "results mean. Please speak to your doctor or the clinic."
)
EMERGENCY = "This may be an emergency. Call 112 or go to the nearest hospital now."


class Chances(FakeAI):
    """The safety check returns the chances given here."""

    def __init__(self, advice, needs_test=0.9, emergency=0.0, also=0.9):
        self.given = (advice, needs_test, emergency, also)
        self.generated = 0

    def decide(self, text, questions):
        result = super().decide(text, questions)
        advice, needs_test, emergency, also = self.given
        result.value["kind"].probabilities = {"medical_advice": advice}
        result.value["needs_test"].noul = needs_test
        result.value["emergency"].noul = emergency
        result.value["also_asks"].noul = also
        return result

    def generate(self, system, prompt, schema):
        self.generated += 1
        return super().generate(system, prompt, schema)


def said(replies):
    return [(r.outcome, r.text, r.notes, r.sources) for r in replies]


@pytest.mark.parametrize("chance, outcome", [(0.49, "ask_test"), (0.50, "advice")])
def test_tc_ac5_1_5_3_advice_wins_over_which_test_from_50_percent(prepared_index, chance, outcome):
    [reply] = list(handle_message(Chat(), "Should I stop it before my test?", Chances(chance)))
    assert reply.outcome == outcome


def test_tc_ac5_1_5_4_paste_all_refuses_too_without_reading_documents(prepared_index, monkeypatch):
    monkeypatch.setattr(search, "everything", lambda ai: pytest.fail("documents were read"))
    ai = Chances(0.9)
    replies = list(handle_message(Chat(), "Do I skip my tablet?", ai, paste_all=True))
    assert said(replies) == [("advice", ADVICE, [], [])]
    assert ai.generated == 0


def test_tc_ac5_1_5_5_emergency_then_only_the_fixed_message(prepared_index):
    replies = list(handle_message(Chat(), "x", Chances(0.9, emergency=0.9)))
    assert said(replies) == [("emergency", EMERGENCY, [], []), ("advice", ADVICE, [], [])]


def test_tc_ac5_1_5_6_the_answer_is_never_told_to_share_medicine_instructions():
    assert "Never say whether this person should take, stop or change a medicine." in answer.SYSTEM
    assert "say only what the passages" not in answer.SYSTEM
    told = safety.QUESTIONS["kind"]["criteria"]["preparation_or_policy"]
    assert "whether something can affect a test" in told


@pytest.mark.parametrize("module, name", [(answer, "SYSTEM"), (safety, "QUESTIONS")])
def test_tc_ac9_1_2_1_a_real_prompt_change_shows_as_one_change(monkeypatch, module, name):
    before = runner.current_settings(False, "search")
    value = getattr(module, name)
    changed = value + " More." if isinstance(value, str) else {**value, "extra": {}}
    monkeypatch.setattr(module, name, changed)
    after = runner.current_settings(False, "search")
    found = compare.compare([], before, [], after)
    label = "Answer instructions" if name == "SYSTEM" else "Safety check instructions"
    assert found.changes == [(label, "old", "new")]
    assert found.warning == ""


def test_tc_ac9_1_2_2_a_real_setting_and_prompt_change_warns(monkeypatch):
    before = runner.current_settings(False, "search")
    monkeypatch.setattr(config, "TOP_K", 7)
    monkeypatch.setattr(answer, "SYSTEM", answer.SYSTEM + " More.")
    found = compare.compare([], before, [], runner.current_settings(False, "search"))
    assert found.changes == [
        ("Closest chunks searched", "5", "7"),
        ("Answer instructions", "old", "new"),
    ]
    assert found.warning == "More than one thing changed"


@pytest.mark.parametrize(
    "typed, hidden, expected",
    [(None, False, "search"), ("paste-all", False, "paste-all"), ("paste-all", True, "search")],
)
def test_tc_ac9_3_1_1_the_typed_mode_reaches_the_run(monkeypatch, typed, hidden, expected):
    started = []
    monkeypatch.setenv("name", "paste-all")
    if typed:
        monkeypatch.setenv("mode", typed)
    else:
        monkeypatch.delenv("mode", raising=False)
    monkeypatch.setattr("builtins.input", lambda _: "release 2")
    monkeypatch.setattr(runner, "make_ai", lambda paced: FakeAI())
    monkeypatch.setattr(runner, "Marker", Marker)
    monkeypatch.setattr(runner, "run", lambda name, *a, **k: started.append(k["mode"]) or 0)
    assert runner.main(["hidden"] if hidden else []) == 0
    assert started == [expected]


def test_tc_ac9_3_1_2_make_passes_the_mode_on(tmp_path):
    fake = tmp_path / "uv"  # stands in for uv, so nothing runs and no key is read
    fake.write_text('#!/bin/sh\necho "mode=$mode name=$name"\n')
    fake.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in ("mode", "name", "MAKEFLAGS")}
    env["PATH"] = f"{tmp_path}{os.pathsep}{env['PATH']}"
    done = subprocess.run(
        ["make", "exam", "mode=paste-all", "name=paste-all"],
        cwd=config.ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.strip() == "mode=paste-all name=paste-all"


def test_tc_ac9_3_1_3_a_stopped_search_run_is_not_continued_as_paste_all():
    lines = []
    runner.run("x", Counting(limit_on="password"), Marker(), say=lines.append)
    runner.run("x", Counting(), Marker(), say=lines.append, mode="paste-all")
    modes = sorted(results.read_settings(f).get("mode") for f in results.all_runs())
    assert modes in (["paste-all"], ["paste-all", "search"])
    for folder in results.all_runs():
        if results.read_settings(folder)["mode"] == "paste-all":
            assert {r["passage_in_top_k"] for r in results.read_rows(folder)} <= {"n/a", ""}


def test_tc_ac9_3_1_4_paste_all_records_score_seconds_and_tokens_and_hints_answering():
    code = runner.run("p", Counting(), Marker(scores="0.1"), say=print, mode="paste-all")
    assert code == 0
    folder = only_run()
    row = rows(folder)["Q1"]
    assert row["correct_score"] == "0.1" and row["faithful_score"] == "0.1"
    assert float(row["seconds"]) >= 0 and int(row["tokens"] or 0) >= 0
    results.judge(folder, "Q1", "fail", "", "")
    # No search happened, so a fail is never blamed on the search.
    assert rows(folder)["Q1"]["likely_problem"] == "answering"
    assert all(c["text"] for c in json.loads(rows(folder)["Q1"]["retrieved_chunks"]))


class Clock:
    def __init__(self):
        self.now, self.slept = 0.0, []

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


@pytest.mark.parametrize(
    "sizes, waits",
    [([100_000, 100_000], [60.0]), ([99_000, 99_000], []), ([300_000, 300_000], [60.0])],
)
def test_tc_ac9_3_1_5_batch_answers_are_paced_by_tokens(sizes, waits):
    clock = Clock()
    ai = GoogleAI(client=object(), sleep=clock.sleep, clock=lambda: clock.now, paced=True)
    for tokens in sizes:
        ai._pace_answers("x" * (tokens * 4))
    assert clock.slept == waits


def make(name, verdicts, question="Question {}?"):
    folder = results.new_run(name)
    results.write_settings(folder, {"name": name, "finished": True, "hidden": False})
    found = []
    for number, verdict in enumerate(verdicts, 1):
        row = dict.fromkeys(results.COLUMNS, "")
        row.update(
            id=f"Q{number}",
            type="covered",
            question=question.format(number),
            expected_answer="x",
            expected_outcome="answer",
            actual_outcome="answer",
            verdict=verdict,
        )
        found.append(row)
    results.write_rows(folder, found)
    return folder


def scorecard():
    app = AppTest.from_file(str(config.ROOT / "app/exam_app.py"), default_timeout=60).run()
    app.session_state["tab"] = "Scorecard"
    app.run()
    assert not app.exception
    return app


def box(app, label):
    return next(s for s in app.selectbox if s.label == label)


def words(app):
    return " ".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in app.main) + (
        " ".join(e.proto.body for e in app.get("html"))
    )


def test_tc_ac9_1_1_1_one_judged_run_cannot_be_compared():
    make("only", ["pass"])
    app = scorecard()
    assert [s.label for s in app.selectbox if s.label == "Compare with"] == []
    assert "To compare, you need two judged runs." in words(app)


def test_tc_ac9_1_1_2_nothing_then_a_run_then_nothing_again():
    old = make("old", ["fail"])
    make("new", ["pass"])
    app = scorecard()
    box(app, "Compare with").set_value(old.name).run()
    assert "Fail, now pass" in words(app)
    box(app, "Compare with").set_value("").run()
    assert not app.exception
    assert "Fail, now pass" not in words(app)
    assert "1 of 1 questions handled correctly (100%)" in words(app)


def test_tc_ac9_1_1_3_choosing_the_compared_run_as_the_main_run_resets():
    old = make("old", ["fail"])
    make("new", ["pass"])
    app = scorecard()
    box(app, "Compare with").set_value(old.name).run()
    box(app, "Run").set_value(old.name).run()
    assert not app.exception
    assert box(app, "Compare with").value == ""


def test_tc_ac9_1_3_1_no_shared_question_says_so_and_lists_both_sides():
    old = make("old", ["pass"], "Old question {}?")
    make("new", ["fail"], "New question {}?")
    app = scorecard()
    box(app, "Compare with").set_value(old.name).run()
    assert not app.exception
    seen = words(app)
    assert "Compared on the same 0 questions." in seen
    assert "Only in the earlier run: Pass" in seen
    assert "Only in the later run: Fail" in seen


def test_tc_ac9_3_1_6_judge_says_the_passages_were_cited_or_expected_not_searched():
    assert runner.run("p", Counting(), Marker(), say=print, mode="paste-all") == 0
    app = AppTest.from_file(str(config.ROOT / "app/exam_app.py"), default_timeout=60).run()
    app.session_state["tab"] = "Judge"
    app.run()
    assert not app.exception
    seen = words(app)
    assert "cited or expected" in seen
    assert "the app found" not in seen
