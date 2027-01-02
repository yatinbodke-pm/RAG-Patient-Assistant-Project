"""The exam screen's Judge and Scorecard tabs, on hand-written runs."""

import json

import pytest
from streamlit.testing.v1 import AppTest

from assistant import config
from exam import results

pytestmark = pytest.mark.step_8

SECRETS = ("REASON-CORRECT", "REASON-FAITHFUL", "0.31", "0.87", "Likely problem")


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    return folder


def row(number, text, kind="covered", **changes):
    chunk = {
        "document_id": "blood-test-guide-v1",
        "title": "Blood Test Preparation Guide",
        "chapter": "Fasting blood sugar test",
        "section": "Before the test",
        "version": 1,
        "start_date": 20250101,
        "end_date": 20261031,
        "text": "Do not eat for 10 to 12 hours before the test.",
    }
    return {
        "id": number,
        "type": kind,
        "question": text,
        "expected_answer": "8 to 10 hours.",
        "expected_outcome": "answer",
        "actual_outcome": "answer",
        "actual_answer": f"Answer to {number}.",
        "retrieved_chunks": json.dumps([chunk]),
        "outcome_ok": "yes",
        "passage_in_top_k": "yes",
        "correct_score": "0.31",
        "correct_reason": "REASON-CORRECT",
        "faithful_score": "0.87",
        "faithful_reason": "REASON-FAITHFUL",
        "seconds": "3.0",
        "tokens": "900",
        **changes,
    }


ROWS = [row("Q1", "First question?"), row("Q2", "Second question?")]


def make_run(name="baseline", rows=ROWS, finished=True, hidden=False):
    folder = results.new_run(name)
    results.write_settings(folder, {"name": name, "finished": finished, "hidden": hidden})
    results.write_rows(folder, rows)
    return folder


def open_tab(tab):
    app = AppTest.from_file(str(config.ROOT / "app/exam_app.py"), default_timeout=60).run()
    app.session_state["tab"] = tab
    app.run()
    assert not app.exception
    return app


def press(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception
    return app


def words(app):
    parts = [e.proto.body for e in app.get("html")]
    for kind in (
        app.subheader,
        app.markdown,
        app.caption,
        app.error,
        app.warning,
        app.info,
        app.success,
    ):
        parts += [e.value for e in kind]
    return " ".join(parts)


def labels(app):
    return [b.label for b in app.button]


def stored(folder, number="Q1"):
    return next(r for r in results.read_rows(folder) if r["id"] == number)


def test_ac8_3_1_no_runs_yet():
    assert "No runs yet. Run make exam." in words(open_tab("Judge"))


def test_ac8_3_1_an_unfinished_run_is_not_offered():
    make_run(finished=False)
    assert "No runs yet. Run make exam." in words(open_tab("Judge"))


def test_ac8_3_1_the_ai_score_is_hidden_until_i_decide():
    make_run()
    app = open_tab("Judge")
    seen = words(app)
    for part in ("First question?", "8 to 10 hours.", "Answer to Q1.", "10 to 12 hours"):
        assert part in seen
    assert "Blood Test Preparation Guide, version 1, ended 31 Oct 2026" in seen
    assert "AI score hidden until you decide" in seen
    assert not [secret for secret in SECRETS if secret in seen]
    press(app, "All questions")
    assert not [secret for secret in SECRETS if secret in words(app)]


def test_ac8_3_2_pass_saves_the_note_and_shows_the_score():
    folder = make_run()
    app = open_tab("Judge")
    app.text_area[0].input("Looks right.").run()
    press(app, "Pass")
    assert (stored(folder)["verdict"], stored(folder)["verdict_note"]) == ("pass", "Looks right.")
    seen = words(app)
    for part in ("You marked this pass", "0.31", "REASON-CORRECT", "0.87", "REASON-FAITHFUL"):
        assert part in seen
    assert "Likely problem" not in seen
    press(app, "Next answer")
    assert "Second question?" in words(app)


def test_ac8_3_4_a_fail_shows_the_likely_problem():
    folder = make_run()
    app = press(open_tab("Judge"), "Fail")
    assert stored(folder)["likely_problem"] == "answering"
    assert "Likely problem: answering" in words(app)


def test_ac8_3_6_the_mark_can_be_changed():
    folder = make_run()
    app = press(open_tab("Judge"), "Fail")
    press(app, "Change to pass")
    assert (stored(folder)["verdict"], stored(folder)["likely_problem"]) == ("pass", "")
    assert "Change to fail" in labels(app)


def test_ac8_2_3_not_scored_is_said_after_my_verdict():
    unscored = row(
        "Q1",
        "First question?",
        correct_score="not scored",
        correct_reason="",
        faithful_score="not scored",
        faithful_reason="",
    )
    make_run(rows=[unscored])
    app = press(open_tab("Judge"), "Pass")
    assert "Not scored: the AI marker failed on this answer." in words(app)
    assert "Every answer is judged." in words(app)


def test_ac8_3_3_an_earlier_verdict_shows_as_carried_over():
    old = make_run()
    results.judge(old, "Q1", "pass", "", "")
    new = make_run("fix-1")
    app = open_tab("Judge")
    assert stored(new)["carried"] == "yes"
    press(app, "All questions")
    next(b for b in app.button if b.label == "1\\. First question?").click().run()
    assert "carried over" in words(app) and "You marked this pass" in words(app)


def test_ac8_3_5_the_list_groups_by_type_and_opens_a_question():
    make_run(rows=[*ROWS, row("Q3", "Third question?", "advice")])
    app = press(open_tab("Judge"), "All questions")
    seen = words(app)
    assert "**In the documents** · 0 of 2 judged" in seen
    assert "**Asks for medical advice** · 0 of 1 judged" in seen
    next(b for b in app.button if b.label == "3\\. Third question?").click().run()
    assert "Answer to Q3." in words(app)


def test_ac8_3_5_the_list_and_the_question_show_the_same_number():
    make_run(rows=[row("Q9", "Advice question?", "advice"), *ROWS])
    app = press(open_tab("Judge"), "All questions")
    listed = [label for label in labels(app) if "question?" in label]
    assert listed == ["1\\. First question?", "2\\. Second question?", "3\\. Advice question?"]
    assert "Question 1 of 3" in words(app)
    press(app, "3\\. Advice question?")
    assert "Question 3 of 3" in words(app)


def test_ac8_3_1_a_chat_turn_shows_what_came_before():
    turns = [
        row("C03-1", "I have a sugar test.", chat_id="C03", turn="1"),
        row("C03-2", "Can I drink water?", chat_id="C03", turn="2"),
    ]
    results.judge(make_run(rows=turns), "C03-1", "pass", "", "")
    seen = words(open_tab("Judge"))
    assert "Chat 3, turn 2 of 2" in seen
    assert "Earlier in this chat" in seen and "Answer to C03-1." in seen


def test_ac8_1_4_a_hidden_run_says_so():
    make_run("release-2", hidden=True)
    assert "Final test (hidden questions)" in words(open_tab("Judge"))


def test_ac8_3_1_a_damaged_run_is_named():
    folder = make_run()
    (folder / "results.csv").write_text("id\nQ1\n", encoding="utf-8")
    app = open_tab("Judge")
    assert f"exam/runs/{folder.name}/results.csv" in app.error[0].value.replace("\\", "")


def test_ac8_4_1_needs_a_judged_run_first():
    make_run()
    app = open_tab("Scorecard")
    assert "You need at least one judged run." in words(app)
    press(app, "Go to Judge")
    assert "First question?" in words(app)


def test_ac8_4_2_no_score_while_verdicts_are_missing():
    results.judge(make_run(), "Q1", "pass", "", "")
    app = open_tab("Scorecard")
    assert app.warning[0].value == "1 answer still needs your verdict"
    assert "right," not in words(app) and "Go to Judge" in labels(app)


def test_ac8_4_1_the_scorecard_of_a_judged_run():
    folder = make_run()
    results.judge(folder, "Q1", "pass", "", "")
    results.judge(folder, "Q2", "fail", "", "")
    seen = words(open_tab("Scorecard"))
    assert "1 of 2 questions handled correctly (50%)" in seen
    assert "Goals met: 1 of 3." in seen
    assert "<b>Answers that were right</b>" in seen
    assert "When it did give an answer, how often that answer was right." in seen
    assert "90% or more" in seen and "Missed" in seen
    assert "To compare, you need two judged runs." in seen
    assert "<td>In the documents</td><td>1 of 2</td>" in seen


def test_ac8_3_1_each_passage_names_its_document_and_branch():
    chunk = json.loads(ROWS[0]["retrieved_chunks"])[0] | {"title": "MRI Guide, Lakeside branch"}
    make_run(rows=[row("Q1", "First question?", retrieved_chunks=json.dumps([chunk]))])
    assert "MRI Guide, Lakeside branch, version 1, ended 31 Oct 2026" in words(open_tab("Judge"))


def judged_pair():
    old = make_run()
    new = make_run("fix-1", rows=[*ROWS, row("Q3", "Added later?")])
    for folder, verdicts in ((old, ("fail", "pass")), (new, ("pass", "fail", "pass"))):
        for number, verdict in zip(("Q1", "Q2", "Q3"), verdicts, strict=False):
            results.judge(folder, number, verdict, "", "")
    return old, new


def compare_with(app, folder):
    next(s for s in app.selectbox if s.label == "Compare with").set_value(folder.name).run()
    assert not app.exception
    return app


@pytest.mark.step_9
def test_ac9_1_1_two_judged_runs_are_shown_side_by_side():
    old, new = judged_pair()
    app = open_tab("Scorecard")
    app = compare_with(app, old)
    seen = words(app)
    # The older run is "Before", whichever of the two was picked first.
    assert "<td>1 of 2 (50%)</td><td>1 of 2 (50%)</td>" in seen
    assert "First question?</td><td>Fail, now pass" in seen
    assert "Second question?</td><td>Pass, now fail" in seen
    assert "Compared on the same 2 questions." in seen
    assert "Added later?</td><td>Only in the later run: Pass" in seen
    assert "More than one thing changed" not in seen


@pytest.mark.step_9
def test_ac9_1_2_two_changes_are_warned_about():
    old, new = judged_pair()
    for folder, mode, prompt in ((old, "search", "a"), (new, "paste-all", "b")):
        results.write_settings(
            folder, {"finished": True, "mode": mode, "prompts": {"answer": prompt}}
        )
    app = compare_with(open_tab("Scorecard"), old)
    seen = words(app)
    assert "More than one thing changed" in seen
    assert "How the documents are used</td><td>Search</td><td>Paste all" in seen


@pytest.mark.step_9
def test_ac9_1_1_only_fully_judged_runs_of_the_same_kind_are_offered():
    old, new = judged_pair()
    make_run("unjudged", rows=[row("Q1", "First question?", actual_answer="New words.")])
    hidden = make_run("release-2", hidden=True)
    results.judge(hidden, "Q1", "pass", "", "")
    results.judge(hidden, "Q2", "pass", "", "")
    app = open_tab("Scorecard")
    next(s for s in app.selectbox if s.label == "Run").set_value(new.name).run()
    offered = next(s for s in app.selectbox if s.label == "Compare with").options
    assert offered == ["Nothing", results_label(old)]


def results_label(folder):
    """The folder "2027-01-15-101500-baseline" as the screen names it, written out by hand."""
    stamp = folder.name
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    day = f"{int(stamp[8:10])} {months[int(stamp[5:7]) - 1]} {stamp[:4]}"
    return f"{stamp[18:]} ({day}, {stamp[11:13]}:{stamp[13:15]})"
