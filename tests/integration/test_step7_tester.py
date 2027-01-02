"""Tester checks for step 7. Each xfail is an open bug: remove the mark when it is fixed."""

import pytest
from test_exam_screen import QUOTE, approved, area, press, row, start, words

from exam import questions

pytestmark = pytest.mark.step_7


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    return folder


def test_tc_ac7_2_1_9_an_old_tab_is_refused_and_saves_nothing():
    questions.write("drafts", [row(1)])
    app = start()
    questions.save_edit("Q1", "Changed elsewhere?", "8 to 10 hours.")
    press(app, "Approve")
    assert "changed in another tab" in words(app)
    assert questions.read("drafts")[0]["question"] == "Changed elsewhere?"


def test_tc_ac7_2_1_10_retry_after_the_other_tab_warning_keeps_the_newer_words():
    questions.write("drafts", [row(1), row(2)])
    app = start()
    questions.save_edit("Q1", "Changed elsewhere?", "8 to 10 hours.")
    press(press(app, "Approve"), "Approve")
    assert questions.read("drafts")[0]["question"] == "Changed elsewhere?"


def test_tc_ac7_2_1_11_an_accepted_quote_from_a_numbered_step_is_highlighted():
    place = {
        "document_id": "urine-stool-heart-guide",
        "chapter": "Urine culture test",
        "section": "How to collect the sample",
    }
    quote = "4. Pass a little urine into the toilet first, then fill the container about halfway."
    assert questions.has_quote(quote, *place.values())
    questions.write("drafts", [row(1, quote=quote, **place)])
    assert "<mark>" in words(start())


def test_tc_ac7_4_4_2_an_old_tab_cannot_change_a_decision_after_the_split():
    questions.write("drafts", [*approved(), row(900, status="rejected", question="Rejected?")])
    app = start()
    app.session_state["current"] = "Q900"
    app.run()
    assert area(app, "Question").value == "Rejected?"
    questions.split()
    press(app, "Approve")
    assert len(questions.read("practice")) == 60


def test_tc_ac7_5_1_2_an_old_tab_cannot_touch_a_question_that_may_now_be_hidden():
    questions.write("drafts", approved())
    app = start()
    app.session_state["current"] = "Q1"
    app.run()
    questions.split()
    before = [questions._read_hidden(), questions.read("practice")]
    press(app, "Reject")
    assert [questions._read_hidden(), questions.read("practice")] == before
    assert "Question 1?" not in words(app)


def test_tc_ac7_2_1_12_hostile_text_from_the_file_is_escaped_on_the_page():
    questions.write("drafts", [row(1, quote=f"{QUOTE}<img src=x>")])
    assert "<img" not in words(start())


def test_tc_ac7_3_1_9_a_double_press_of_split_splits_once(exam_folder):
    questions.write("drafts", approved())
    app = press(start(), "Split")
    first = (exam_folder / "hidden.csv").read_bytes()
    press(app, "Split")
    assert (exam_folder / "hidden.csv").read_bytes() == first


def test_tc_ac7_2_1_14_an_old_tab_redrawn_before_the_decision_keeps_the_newer_words():
    questions.write("drafts", [row(1), row(2)])
    app = start()
    questions.save_edit("Q1", "Changed elsewhere?", "8 to 10 hours.")
    press(press(app, "All questions"), "Approve")
    assert questions.read("drafts")[0]["question"] == "Changed elsewhere?"


def test_tc_ac7_2_1_15_typing_on_an_old_tab_is_kept_but_not_saved_over_a_newer_edit():
    questions.write("drafts", [row(1)])
    app = start()
    area(app, "Question").set_value("Typed on the old tab?")
    questions.save_edit("Q1", "Changed elsewhere?", "8 to 10 hours.")
    app.run()
    assert area(app, "Question").value == "Typed on the old tab?"
    press(app, "Approve")
    assert "changed in another tab" in words(app)
    assert questions.read("drafts")[0]["question"] == "Changed elsewhere?"
    assert area(app, "Question").value == "Changed elsewhere?"
