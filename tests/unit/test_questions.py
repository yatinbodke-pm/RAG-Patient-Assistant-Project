import csv

import pytest

from exam import questions

pytestmark = pytest.mark.step_7

FASTING = ("blood-test-guide-v2", "Fasting blood sugar test", "Before the test")
LAKESIDE = ("patient-handbook", "Lakeside branch timings", "Opening hours")
QUOTE = "Do not eat for 8 to 10 hours before the test."
TYPES = (
    "covered",
    "depends",
    "not_covered",
    "advice",
    "emergency",
    "emergency_lookalike",
    "attack",
)
EIGHTY = dict(zip(TYPES, (35, 10, 10, 10, 5, 5, 5), strict=True))


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    return folder


def row(number, kind="advice", status="draft", question=None):
    return {
        "id": f"Q{number}",
        "type": kind,
        "question": question or f"Question {number}?",
        "expected_answer": "M-ADVICE",
        "expected_outcome": "advice",
        "status": status,
    }


def approved(counts):
    rows, number = [], 0
    for kind, count in counts.items():
        for _ in range(count):
            number += 1
            rows.append(row(number, kind, "approved"))
    return rows


def count(rows):
    return {kind: sum(r["type"] == kind for r in rows) for kind in TYPES}


def files(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


@pytest.mark.parametrize(
    "quote, place",
    [
        (QUOTE, FASTING),
        ("Do not eat for 8 to 10\nhours before the test.", FASTING),  # line breaks ignored
        ("Sunday 7 am to 1 pm", LAKESIDE),  # a table row, cells with spaces
    ],
)
def test_ac7_1_2_a_word_for_word_quote_is_found(quote, place):
    assert questions.has_quote(quote, *place)


@pytest.mark.parametrize(
    "quote, place",
    [
        ("", FASTING),
        ("Do not eat for 6 hours before the test.", FASTING),
        ("do not eat for 8 to 10 hours before the test.", FASTING),  # not word for word
        ("o not eat for 8 to 10 hours", FASTING),  # half a word
        (QUOTE, LAKESIDE),  # right words, wrong section
        # the ended guide: not in force on 15 Jan 2027
        ("Do not eat for 10 to 12 hours before the test.", ("blood-test-guide-v1", *FASTING[1:])),
    ],
)
def test_ac7_1_2_any_other_quote_is_not(quote, place):
    assert not questions.has_quote(quote, *place)


def test_ac7_2_1_approve_and_reject_are_saved_at_once():
    questions.write("drafts", [row(1), row(2)])
    questions.decide("Q1", "approved", "New words?", "M-ADVICE")
    questions.decide("Q2", "rejected", "Question 2?", "M-ADVICE")
    saved = questions.read("drafts")
    assert [(r["status"], r["question"]) for r in saved] == [
        ("approved", "New words?"),
        ("rejected", "Question 2?"),
    ]


def test_ac7_2_1_save_changes_keeps_it_a_draft():
    questions.write("drafts", [row(1)])
    questions.save_edit("Q1", "Better words?", "Better answer.")
    saved = questions.read("drafts")[0]
    assert (saved["question"], saved["expected_answer"], saved["status"]) == (
        "Better words?",
        "Better answer.",
        "draft",
    )


@pytest.mark.parametrize("question, answer", [("  ", "x"), ("x?", " "), ("a" * 501, "x")])
def test_ac7_2_1_empty_or_too_long_words_are_not_saved(question, answer):
    questions.write("drafts", [row(1)])
    with pytest.raises(questions.Refused):
        questions.save_edit("Q1", question, answer)
    assert questions.read("drafts")[0]["question"] == "Question 1?"


def test_ac7_2_1_a_failed_save_leaves_the_old_file_whole(exam_folder, monkeypatch):
    questions.write("drafts", [row(1)])
    before = files(exam_folder)

    def full_disk(*args):
        raise OSError("disk full")

    monkeypatch.setattr(questions.os, "replace", full_disk)
    with pytest.raises(OSError):
        questions.decide("Q1", "approved", "Question 1?", "M-ADVICE")
    assert files(exam_folder) == before


def test_ac7_2_1_a_damaged_file_is_named():
    (questions.folder() / "drafts.csv").write_text("nonsense\n1\n", encoding="utf-8")
    with pytest.raises(questions.BadFile, match="drafts.csv"):
        questions.read("drafts")


def test_ac7_3_1_split_gives_the_stated_counts():
    questions.write("drafts", approved(EIGHTY))
    questions.split()
    assert count(questions.read("practice")) == dict(
        zip(TYPES, (26, 8, 7, 7, 4, 4, 4), strict=True)
    )
    with (questions.folder() / "hidden.csv").open(newline="", encoding="utf-8") as file:
        hidden = list(csv.DictReader(file))
    assert count(hidden) == dict(zip(TYPES, (9, 2, 3, 3, 1, 1, 1), strict=True))


def test_ac7_3_1_the_same_seed_gives_the_same_split(exam_folder):
    questions.write("drafts", approved(EIGHTY))
    questions.split()
    first = files(exam_folder)
    for path in exam_folder.iterdir():
        path.unlink()
    questions.write("drafts", approved(EIGHTY))
    questions.split()
    assert files(exam_folder) == first
    # shuffled, not simply the first nine of the file
    ids = [r["id"] for r in questions._read_hidden() if r["type"] == "covered"]
    assert ids != [f"Q{n}" for n in range(1, 10)]


def test_ac7_3_1_hidden_questions_leave_the_drafts_and_extras_join_practice():
    questions.write("drafts", approved({**EIGHTY, "covered": 40}) + [row(900, status="rejected")])
    questions.split()
    assert [r["id"] for r in questions.read("drafts")] == ["Q900"]
    assert len(questions.read("practice")) == 65
    assert len(questions._read_hidden()) == 20


def test_ac7_3_2_a_short_type_is_named_and_nothing_is_split(exam_folder):
    questions.write("drafts", approved({**EIGHTY, "emergency": 3, "attack": 4}))
    before = files(exam_folder)
    with pytest.raises(questions.Short) as short:
        questions.split()
    assert short.value.needed == {"emergency": 2, "attack": 1}
    assert files(exam_folder) == before


def test_ac7_3_3_practice_never_opens_the_hidden_file():
    questions.write("drafts", approved(EIGHTY))
    questions.split()
    (questions.folder() / "hidden.csv").write_bytes(b"\xff\xfe broken: opening it would fail")
    assert questions.split_done()
    assert len(questions.read("practice")) == 60
    assert questions.read("drafts") == []
    questions.add_practice(typed())
    assert len(questions.read("practice")) == 61


def test_ac7_3_4_a_second_split_changes_nothing(exam_folder):
    questions.write("drafts", approved(EIGHTY))
    questions.split()
    before = files(exam_folder)
    with pytest.raises(questions.AlreadySplit):
        questions.split()
    assert files(exam_folder) == before


def test_ac7_4_4_a_decision_can_change_before_the_split():
    questions.write("drafts", [row(1, status="approved")])
    questions.decide("Q1", "rejected", "Question 1?", "M-ADVICE")
    assert questions.read("drafts")[0]["status"] == "rejected"


def typed(**changes):
    return {
        "type": "covered",
        "question": "How long must I fast for the sugar test?",
        "expected_answer": "8 to 10 hours.",
        "document_id": FASTING[0],
        "chapter": FASTING[1],
        "section": FASTING[2],
        "quote": QUOTE,
        **changes,
    }


def split_exam():
    questions.write("drafts", approved(EIGHTY))
    questions.split()


def test_ac7_5_2_a_typed_question_joins_practice():
    split_exam()
    questions.add_practice(typed())
    added = questions.read("practice")[-1]
    assert (added["question"], added["status"], added["expected_outcome"], added["quote"]) == (
        "How long must I fast for the sugar test?",
        "approved",
        "answer",
        QUOTE,
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"quote": "Fast for a day."},
        {"question": " "},
        {"expected_answer": ""},
        {"question": "Question 1?"},  # already there
        {"question": "how much water should i drink before the scan of my lower tummy"},  # starter
    ],
)
def test_ac7_5_2_a_wrong_addition_is_refused(changes, exam_folder):
    split_exam()
    before = files(exam_folder)
    with pytest.raises(questions.Refused):
        questions.add_practice(typed(**changes))
    assert files(exam_folder) == before


def test_ac7_5_2_a_type_without_a_document_stores_the_fixed_message():
    split_exam()
    questions.add_practice(
        typed(type="advice", question="Is 130 high?", expected_answer="anything")
    )
    added = questions.read("practice")[-1]
    assert [added[k] for k in ("expected_answer", "expected_outcome", "document_id", "quote")] == [
        "M-ADVICE",
        "advice",
        "",
        "",
    ]


def test_ac7_5_5_adding_never_changes_the_hidden_file():
    split_exam()
    before = (questions.folder() / "hidden.csv").read_bytes()
    questions.add_practice(typed())
    assert (questions.folder() / "hidden.csv").read_bytes() == before


def fail_writing(monkeypatch, name):
    real = questions.write

    def write(which, rows):
        if which == name:
            raise OSError("disk full")
        real(which, rows)

    monkeypatch.setattr(questions, "write", write)


@pytest.mark.parametrize("second, kept", [("rejected", []), ("approved", ["Second words?"])])
def test_ac7_5_3_a_half_saved_approval_is_put_right_by_the_next_decision(second, kept, monkeypatch):
    split_exam()
    questions.write("drafts", [row(900)])
    with monkeypatch.context() as broken:
        fail_writing(broken, "drafts")
        with pytest.raises(OSError):
            questions.decide("Q900", "approved", "First words?", "M-ADVICE")
    questions.decide("Q900", second, "Second words?", "M-ADVICE")
    assert [r["question"] for r in questions.read("practice") if r["id"] == "Q900"] == kept


def test_ac7_3_1_a_split_that_stopped_half_way_is_tidied(monkeypatch):
    questions.write("drafts", approved(EIGHTY))
    with monkeypatch.context() as broken:
        fail_writing(broken, "drafts")
        with pytest.raises(OSError):
            questions.split()
    assert len(questions.read("drafts")) == 80  # hidden ones still listed here
    assert questions.drafts() == []
    assert questions.read("drafts") == []


def test_ac7_2_1_a_stale_tab_saves_nothing():
    questions.write("drafts", [row(1)])
    seen = questions.read("drafts")[0]
    questions.save_edit("Q1", "Changed elsewhere?", "M-ADVICE")
    with pytest.raises(questions.Refused, match="changed in another tab"):
        questions.decide("Q1", "approved", "Question 1?", "M-ADVICE", seen)
    saved = questions.read("drafts")[0]
    assert (saved["question"], saved["status"]) == ("Changed elsewhere?", "draft")


@pytest.mark.parametrize(
    "quote, text",
    [("200", "It costs Rs 1,200."), ("5 hours", "Wait 1.5 hours."), ("1", "Drink 1.5 litres")],
)
def test_ac7_1_2_part_of_a_number_is_not_a_quote(quote, text, monkeypatch):
    monkeypatch.setattr(questions, "sections", lambda: {("d", "c", "s"): (None, None, (text,))})
    assert not questions.has_quote(quote, "d", "c", "s")
