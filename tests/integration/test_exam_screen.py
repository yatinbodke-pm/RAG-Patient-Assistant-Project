import pytest
from streamlit.testing.v1 import AppTest

from assistant import ai, config
from assistant.ai import AiUnavailable
from assistant.schema import Result, Usage
from exam import questions

pytestmark = pytest.mark.step_7

FASTING = ("blood-test-guide-v2", "Fasting blood sugar test", "Before the test")
QUOTE = "Do not eat for 8 to 10 hours before the test."
TYPES = tuple(questions.TYPES)


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    return folder


def row(number, kind="covered", status="draft", **changes):
    proof = dict(
        zip(("document_id", "chapter", "section", "quote"), (*FASTING, QUOTE), strict=True)
    )
    if kind not in ("covered", "depends", "emergency_lookalike"):
        proof = {}
    return {
        "id": f"Q{number}",
        "type": kind,
        "question": f"Question {number}?",
        "expected_answer": "8 to 10 hours." if proof else "M-ADVICE",
        "expected_outcome": "answer" if proof else "advice",
        "status": status,
        **proof,
        **changes,
    }


def approved(**counts):
    full = dict(zip(TYPES, (35, 10, 10, 10, 5, 5, 5), strict=True)) | counts
    rows, number = [], 0
    for kind in TYPES:
        for _ in range(full[kind]):
            number += 1
            rows.append(row(number, kind, "approved"))
    return rows


def start():
    app = AppTest.from_file(str(config.ROOT / "app/exam_app.py"), default_timeout=60).run()
    assert not app.exception
    return app


def press(app, label):
    button = next(b for b in app.button if b.label == label)
    button.click().run()
    assert not app.exception
    return app


def words(app):
    """Everything written on the screen."""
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


def area(app, label):
    return next(a for a in app.text_area if a.label == label)


def status():
    return [r["status"] for r in questions.read("drafts")]


def test_ac7_2_1_no_drafts_yet():
    text = words(start())
    assert "No drafts yet. Run make draft." in text
    assert "Type that command in the Terminal. Drafts then appear here." in text


def test_ac7_2_1_shows_the_question_beside_the_clinics_page():
    questions.write("drafts", [row(1)])
    app = start()
    assert area(app, "Question").value == "Question 1?"
    assert area(app, "Right answer").value == "8 to 10 hours."
    text = words(app)
    assert "Blood Test Preparation Guide, version 2" in text
    assert "Fasting blood sugar test, Before the test" in text
    assert f"<mark>{QUOTE}</mark>" in text
    assert "0 of 80 approved" in text


def test_ac7_2_1_a_type_without_a_document():
    questions.write("drafts", [row(1, "advice")])
    app = start()
    assert "No document needed" in words(app)
    assert area(app, "Right answer").value == (
        "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your "
        "results mean. Please speak to your doctor or the clinic."
    )
    assert area(app, "Right answer").disabled


@pytest.mark.parametrize("label, saved", [("Approve", "approved"), ("Reject", "rejected")])
def test_ac7_2_1_a_decision_is_saved_and_the_next_one_shows(label, saved):
    questions.write("drafts", [row(1), row(2)])
    app = press(start(), label)
    assert status() == [saved, "draft"]
    assert area(app, "Question").value == "Question 2?"


def test_ac7_2_1_save_changes_stays_on_the_same_draft():
    questions.write("drafts", [row(1), row(2)])
    app = start()
    area(app, "Question").set_value("Clearer words?")
    press(app, "Save changes")
    assert questions.read("drafts")[0]["question"] == "Clearer words?"
    assert status() == ["draft", "draft"]
    assert area(app, "Question").value == "Clearer words?"


def test_ac7_2_1_a_save_that_fails_says_so_and_keeps_the_typing(monkeypatch):
    questions.write("drafts", [row(1), row(2)])
    app = start()
    area(app, "Question").set_value("Clearer words?")

    def full_disk(*args):
        raise OSError("disk full")

    monkeypatch.setattr(questions.os, "replace", full_disk)
    press(app, "Approve")
    assert "Couldn't save. Your last change was not stored." in words(app)
    assert area(app, "Question").value == "Clearer words?"
    assert status() == ["draft", "draft"]


def test_ac7_2_1_a_damaged_file_is_named(exam_folder):
    (exam_folder / "drafts.csv").write_text("nonsense\n1\n", encoding="utf-8")
    assert "Can't read drafts.csv." in words(start())


def test_ac7_2_2_all_reviewed_shows_counts_per_type():
    questions.write("drafts", [row(1, status="approved"), row(2, "advice", "rejected")])
    text = words(start())
    assert "All drafts reviewed" in text
    assert "<td>In the documents</td><td>1</td>" in text
    assert "<td>Asks for medical advice</td><td>0</td>" in text


def test_ac7_3_1_split_then_shows_only_counts():
    questions.write("drafts", approved())
    app = press(start(), "Split")
    text = words(app)
    assert "The questions are split" in text
    assert "<td>Practice</td><td>60</td>" in text and "<td>Hidden</td><td>20</td>" in text
    assert "Hidden questions are not shown here, and nothing can be added to them." in text
    assert "Question 1?" not in text and not app.text_area


def test_ac7_3_2_a_short_type_is_named():
    questions.write("drafts", approved(emergency=3))
    app = press(start(), "Split")
    assert (
        "Not split. Emergency needs 2 more. Draft more, approve them, then press Split again."
        in words(app)
    )
    assert not questions.split_done()


def test_ac7_3_4_pressing_split_again():
    questions.write("drafts", approved())
    app = press(press(start(), "Split"), "Split")
    assert "Already split. Nothing changed." in words(app)


def test_ac7_4_1_the_list_shows_each_question_and_opens_it():
    questions.write("drafts", [row(1, status="approved"), row(2), row(3, "advice", "rejected")])
    app = press(start(), "All questions")
    text = words(app)
    assert "1 of 35 approved" in text and "0 of 10 approved" in text
    listed = {b.proto.label: b.proto.icon for b in app.button if b.label.startswith("Question")}
    assert listed == {
        "Question 1?": ":material/check:",
        "Question 2?": ":material/radio_button_unchecked:",
        "Question 3?": ":material/close:",
    }
    press(app, "Question 3?")
    assert area(app, "Question").value == "Question 3?"
    press(app, "Hide questions")
    assert not [b for b in app.button if b.label == "Question 1?"]


def test_ac7_4_1_a_question_in_the_list_is_plain_text():
    questions.write("drafts", [row(1, question="See [here](http://x.test) :red[now]?")])
    app = press(start(), "All questions")
    label = next(b.label for b in app.button if "here" in b.label)
    assert r"\[here\]\(http" in label and r"\:red" in label


@pytest.mark.parametrize("label", ["Approve", "Reject"])
def test_ac7_4_2_the_next_undecided_one_opens(label):
    questions.write("drafts", [row(1), row(2, status="approved"), row(3)])
    app = press(start(), label)
    assert area(app, "Question").value == "Question 3?"


def test_ac7_4_3_unsaved_typing_is_warned_and_can_stay():
    questions.write("drafts", [row(1), row(2)])
    app = press(start(), "All questions")
    area(app, "Question").set_value("Half typed")
    press(app, "Question 2?")
    assert "If you leave this question, your typing is lost." in words(app)
    press(app, "Stay here")
    assert area(app, "Question").value == "Half typed"
    assert "your typing is lost" not in words(app)


def test_ac7_4_3_leaving_drops_the_typing():
    questions.write("drafts", [row(1), row(2)])
    app = press(start(), "All questions")
    area(app, "Question").set_value("Half typed")
    press(press(app, "Question 2?"), "Leave without saving")
    assert area(app, "Question").value == "Question 2?"
    assert questions.read("drafts")[0]["question"] == "Question 1?"


def test_ac7_4_4_previous_goes_back_and_the_decision_can_change():
    questions.write("drafts", [row(1), row(2)])
    app = press(press(start(), "Approve"), "Previous")
    assert area(app, "Question").value == "Question 1?"
    press(app, "Reject")
    assert status() == ["rejected", "draft"]


def split_exam(exam_folder, sections=True):
    questions.write("drafts", approved())
    questions.split()
    if sections:
        (exam_folder / "sections.csv").write_text(
            "document_id,chapter,section,type,count\n" + ",".join(FASTING) + ",covered,2\n",
            encoding="utf-8",
        )


def test_ac7_5_1_after_the_split_no_question_is_shown(exam_folder):
    split_exam(exam_folder)
    app = start()
    text = words(app)
    assert "<td>Practice</td><td>60</td>" in text and "<td>Hidden</td><td>20</td>" in text
    assert [b.label for b in app.button if not b.disabled] == ["Add a practice question", "Split"]
    assert "Question " not in text


def test_ac7_5_2_add_a_typed_question(exam_folder):
    split_exam(exam_folder)
    app = press(start(), "Add a practice question")
    area(app, "Question").set_value("How long must I fast for sugar?")
    area(app, "Right answer").set_value("8 to 10 hours.")
    area(app, "The clinic's sentence that proves it").set_value("Fast for a day.")
    place = next(s for s in app.selectbox if s.label == "Document, chapter and section")
    place.set_value(FASTING).run()
    press(app, "Add question")
    assert "That sentence isn't in this section. Copy it exactly from the page." in words(app)
    assert area(app, "Question").value == "How long must I fast for sugar?"
    assert len(questions.read("practice")) == 60

    area(app, "The clinic's sentence that proves it").set_value(QUOTE)
    press(app, "Add question")
    assert questions.read("practice")[-1]["question"] == "How long must I fast for sugar?"
    assert "Added. Practice now has 61 questions." in words(app)


class Model:
    def __init__(self, *batches):
        self.batches = list(batches)

    def generate(self, system, prompt, schema):
        batch = self.batches.pop(0)
        if isinstance(batch, Exception):
            raise batch
        return Result(schema(questions=batch), Usage("stub", 0.1))


def item(question, quote=QUOTE):
    return {"question": question, "expected_answer": "x", "quote": quote, "outcome": "advice"}


def draft_screen(app):
    press(app, "Add a practice question")
    app.button_group(key="way").set_value("Let the AI draft").run()
    return app


def test_ac7_5_3_draft_count_and_approve(exam_folder, monkeypatch):
    split_exam(exam_folder)
    model = Model([item("New one?"), item("Bad one?", "No.")])
    monkeypatch.setattr(ai, "make_ai", lambda paced=False: model)
    app = draft_screen(start())
    app.number_input[0].set_value(2).run()
    press(app, "Draft questions")
    text = words(app)
    assert "1 of 2 drafted. 1 was thrown away because its sentence wasn't in the document." in text
    assert "Draft 1 of 1" in text
    assert len(questions.read("practice")) == 60
    press(app, "Approve")
    assert questions.read("practice")[-1]["question"] == "New one?"


@pytest.mark.parametrize(
    "reason, words_shown",
    [
        ("daily_limit", "today's free limit is used up. Try tomorrow, or type the question"),
        ("minute_limit", "too many requests this minute. Wait a minute and try again."),
        ("other", "the AI isn't available. Try again, or type the question yourself."),
    ],
)
def test_ac7_5_4_says_why_and_adds_nothing(exam_folder, monkeypatch, reason, words_shown):
    split_exam(exam_folder)
    monkeypatch.setattr(ai, "make_ai", lambda paced=False: Model(AiUnavailable(reason)))
    app = press(draft_screen(start()), "Draft questions")
    text = words(app)
    assert f"Couldn't draft: {words_shown}" in text
    assert "Nothing was added. Your 60 practice questions are unchanged." in text
    assert questions.read("drafts") == []


def test_ac7_5_5_adding_leaves_the_hidden_file_alone(exam_folder, monkeypatch):
    split_exam(exam_folder)
    before = (exam_folder / "hidden.csv").read_bytes()
    model = Model([item("New one?"), item("New two?")])
    monkeypatch.setattr(ai, "make_ai", lambda paced=False: model)
    app = draft_screen(start())
    app.number_input[0].set_value(2).run()
    press(press(app, "Draft questions"), "Approve")
    assert (exam_folder / "hidden.csv").read_bytes() == before


def test_ac7_4_2_typing_is_kept_while_the_other_way_of_adding_is_open():
    questions.write("drafts", approved())
    app = start()
    press(app, "Split")
    press(app, "Add a practice question")
    area(app, "Question").set_value("Half typed?")
    app.run()
    app.button_group(key="way").set_value("Let the AI draft").run()
    app.button_group(key="way").set_value("Type it myself").run()
    assert area(app, "Question").value == "Half typed?"
