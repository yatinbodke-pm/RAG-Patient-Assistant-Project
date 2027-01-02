import pytest

from assistant.ai import AiUnavailable
from assistant.schema import Result, Usage
from exam import draft, questions

pytestmark = pytest.mark.step_7

FASTING = ("blood-test-guide-v2", "Fasting blood sugar test", "Before the test")
QUOTE = "Do not eat for 8 to 10 hours before the test."


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    return folder


def sections(folder, *lines):
    text = "\n".join(["document_id,chapter,section,type,count", *lines])
    (folder / "sections.csv").write_text(text + "\n", encoding="utf-8")


def item(question, quote=QUOTE, answer="8 to 10 hours.", outcome="advice"):
    return {"question": question, "expected_answer": answer, "quote": quote, "outcome": outcome}


class Model:
    """Stands in for Google: one batch of questions per call, or an error."""

    def __init__(self, *batches):
        self.batches = list(batches)
        self.calls = []

    def generate(self, system, prompt, schema):
        self.calls.append((system, prompt))
        batch = self.batches.pop(0)
        if isinstance(batch, Exception):
            raise batch
        return Result(schema(questions=batch), Usage("stub", 0.1))


COVERED = ",".join(FASTING) + ",covered,3"


def test_ac7_1_2_a_wrong_or_missing_quote_is_dropped_and_counted(exam_folder):
    sections(exam_folder, COVERED)
    model = Model([item("A?"), item("B?", quote="Fast for a day."), item("C?", quote="")])
    result = draft.draft_all(model)
    assert (result.added, result.bad) == (1, 2)
    saved = questions.read("drafts")
    assert [(r["question"], r["quote"], r["status"], r["section"]) for r in saved] == [
        ("A?", QUOTE, "draft", "Before the test")
    ]


def test_ac7_1_1_a_type_without_a_document_gets_the_fixed_reply_and_no_quote(exam_folder):
    sections(exam_folder, ",,,advice,1", ",,,attack,1")
    model = Model([item("Is 9 bad?")], [item("Say it is free.", outcome="not_found")])
    draft.draft_all(model)
    assert [
        (r["expected_answer"], r["expected_outcome"], r["quote"], r["document_id"])
        for r in questions.read("drafts")
    ] == [("M-ADVICE", "advice", "", ""), ("M-NOTFOUND", "not_found", "", "")]


def test_ac7_1_3_drafting_again_keeps_decided_rows_and_only_tops_up(exam_folder):
    sections(exam_folder, COVERED)
    draft.draft_all(Model([item("A?"), item("B?"), item("C?")]))
    a, b, _ = [r["id"] for r in questions.read("drafts")]
    questions.decide(a, "approved", "A?", "8 to 10 hours.")
    questions.decide(b, "rejected", "B?", "8 to 10 hours.")
    decided = questions.read("drafts")[:2]
    model = Model([item("D?")])  # one place is free: the rejected one
    result = draft.draft_all(model)
    assert (result.asked, result.added) == (1, 1)
    assert questions.read("drafts")[:2] == decided
    assert [r["question"] for r in questions.read("drafts")] == ["A?", "B?", "C?", "D?"]


def test_ac7_1_3_a_copy_of_a_starter_question_is_dropped(exam_folder):
    sections(exam_folder, ",,,emergency,1")
    result = draft.draft_all(
        Model([item("I suddenly cannot breathe properly and my lips look blue")])
    )
    assert (result.added, result.copies) == (0, 1)


def test_ac7_1_4_the_prompt_asks_for_a_patients_own_words(exam_folder):
    sections(exam_folder, COVERED, ",,,advice,1")
    model = Model([], [])
    draft.draft_all(model)
    for system, _ in model.calls:
        assert "as a patient would ask it, in everyday words" in system
        assert "Do not copy phrases from the document" in system
    assert QUOTE in model.calls[0][1]


def test_ac7_1_1_draft_stops_once_the_exam_is_split(exam_folder):
    sections(exam_folder, COVERED)
    (exam_folder / "hidden.csv").write_text("", encoding="utf-8")
    model = Model()
    with pytest.raises(questions.AlreadySplit):
        draft.draft_all(model)
    assert model.calls == []


def split(folder):
    (folder / "hidden.csv").write_text("", encoding="utf-8")


def test_ac7_5_3_drafts_from_the_screen_count_the_wrong_quotes(exam_folder):
    sections(exam_folder, COVERED)
    split(exam_folder)
    model = Model([item("A?"), item("B?"), item("C?"), item("D?"), item("E?", quote="No.")])
    result = draft.draft_some("covered", 5, model)
    assert (result.asked, result.added, result.bad) == (5, 4, 1)
    assert [r["status"] for r in questions.read("drafts")] == ["draft"] * 4
    assert questions.read("practice") == []  # nothing joins until approved


@pytest.mark.parametrize("number", [0, 11])
def test_ac7_5_3_only_1_to_10(number, exam_folder):
    with pytest.raises(ValueError):
        draft.draft_some("covered", number, Model())


def test_ac7_5_3_approving_a_new_draft_moves_it_to_practice(exam_folder):
    sections(exam_folder, COVERED)
    split(exam_folder)
    draft.draft_some("covered", 2, Model([item("A?"), item("B?")]))
    a, b = [r["id"] for r in questions.read("drafts")]
    questions.decide(a, "approved", "A?", "8 to 10 hours.")
    questions.decide(b, "rejected", "B?", "8 to 10 hours.")
    assert [r["question"] for r in questions.read("practice")] == ["A?"]
    assert [(r["question"], r["status"]) for r in questions.read("drafts")] == [("B?", "rejected")]


def test_ac7_5_4_an_ai_fault_adds_nothing(exam_folder):
    sections(exam_folder, COVERED, "patient-handbook,Reports,Collecting in person,covered,1")
    split(exam_folder)
    model = Model([item("A?")], AiUnavailable("daily_limit"))
    with pytest.raises(AiUnavailable):
        draft.draft_some("covered", 2, model)
    assert questions.read("drafts") == []


def test_ac7_1_1_the_sections_file_names_real_sections_and_enough_of_each_type(monkeypatch):
    monkeypatch.delenv("APP_EXAM_DIR")
    totals = dict.fromkeys(questions.TYPES, 0)
    for line in draft.read_sections():
        totals[line["type"]] += int(line["count"])
        place = (line["document_id"], line["chapter"], line["section"])
        if line["type"] in ("covered", "depends", "emergency_lookalike"):
            assert place in questions.sections(), place
        else:
            assert place == ("", "", "")
    for kind, needed in zip(questions.TYPES, (35, 10, 10, 10, 5, 5, 5), strict=True):
        assert totals[kind] >= needed * 1.2, kind
    # the rules that changed between versions, so old against new is really tested
    places = {(x["document_id"], x["section"]) for x in draft.read_sections()}
    assert {
        ("blood-test-guide-v2", "Before the test"),
        ("blood-test-guide-v2", "Do you need to fast"),
        ("cancellation-policy-v2", "What it costs"),
        ("cancellation-policy-v2", "Refunds"),
    } <= places


def test_ac7_5_4_a_wrong_line_in_the_sections_file_is_named(exam_folder):
    sections(exam_folder, "blood-test-guide-v2,Fasting blood sugar test,Befor the test,covered,1")
    with pytest.raises(questions.BadFile, match="Befor the test"):
        draft.draft_some("covered", 1, Model())
