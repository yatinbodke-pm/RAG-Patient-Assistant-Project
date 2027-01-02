"""The run, with the offline stand-ins for the AI and the marker."""

import json

import pytest

from assistant import config, messages
from assistant.ai import AiUnavailable
from assistant.fake_ai import FakeAI
from exam import questions, results, runner

pytestmark = pytest.mark.step_8

CHAT_COLUMNS = [*questions.COLUMNS, "chat_id", "turn"]
DAILY = "Daily limit reached. Run the same command tomorrow to continue."


class Marker:
    def __init__(self, fail_on=None, scores="0.9"):
        self.calls, self.fail_on, self.scores = [], fail_on, scores

    def score(self, question, answer, expected, passages):
        if self.fail_on and self.fail_on in question:
            raise AiUnavailable("daily_limit")
        self.calls.append((question, answer, expected, passages))
        return {
            "correct_score": self.scores,
            "correct_reason": "close",
            "faithful_score": self.scores,
            "faithful_reason": "stated",
        }


class Counting(FakeAI):
    """Counts the questions asked, and can fail or use up the day on a chosen word."""

    def __init__(self, limit_on=None, fail_on=None):
        self.asked, self.limit_on, self.fail_on = [], limit_on, fail_on

    def decide(self, text, asked):
        self.asked.append(text)
        if self.limit_on and self.limit_on in text:
            raise AiUnavailable("daily_limit")
        if self.fail_on and self.fail_on in text:
            raise AiUnavailable("other")
        return super().decide(text, asked)


def question(number, text, kind="covered", **changes):
    advice = kind == "advice"
    return {
        "id": number,
        "type": kind,
        "question": text,
        "expected_answer": "M-ADVICE" if advice else "8 to 10 hours.",
        "expected_outcome": "advice" if advice else "answer",
        "document_id": "" if advice else "blood-test-guide-v2",
        "chapter": "" if advice else "Fasting blood sugar test",
        "section": "" if advice else "Before the test",
        "quote": "" if advice else "Do not eat for 8 to 10 hours before the test.",
        "status": "approved",
        "note": "",
        **changes,
    }


FAST = "How many hours must I not eat before the fasting blood sugar test?"
PAIN = "Which medicine should I take for pain?"
TURNS = [
    question(
        "C01-1", "Can I drink water before the fasting blood sugar test?", chat_id="C01", turn="1"
    ),
    question("C01-2", "What precautions for it?", chat_id="C01", turn="2"),
    question("C01-3", "And can I eat before it?", chat_id="C01", turn="3"),
]


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path, prepared_index):
    folder = tmp_path / "exam"
    folder.mkdir()
    monkeypatch.setenv("APP_EXAM_DIR", str(folder))
    questions.write("practice", [question("Q1", FAST), question("Q2", PAIN, "advice")])
    questions.write_csv(folder / "chats.csv", CHAT_COLUMNS, TURNS)
    return folder


def go(name="baseline", ai=None, marker=None, hidden=False):
    said = []
    code = runner.run(name, ai or Counting(), marker or Marker(), hidden=hidden, say=said.append)
    return code, "\n".join(said)


def only_run():
    (folder,) = results.all_runs()
    return folder


def rows(folder):
    return {r["id"]: r for r in results.read_rows(folder)}


def test_ac8_1_1_one_row_per_question_and_chat_turn_with_the_settings():
    marker = Marker()
    code, _ = go(marker=marker)
    assert code == 0
    folder = only_run()
    found = rows(folder)
    assert list(found) == ["Q1", "Q2", "C01-1", "C01-2", "C01-3"]
    assert [found[n]["turn"] for n in found] == ["", "", "1", "2", "3"]
    assert found["Q2"]["actual_answer"] == messages.M_ADVICE
    assert found["Q2"]["outcome_ok"] == found["Q2"]["message_ok"] == "yes"
    assert found["Q2"]["correct_score"] == ""  # a fixed message is never sent to the marker
    assert found["Q1"]["correct_score"] == "0.9"
    assert "fasting blood sugar" in found["C01-2"]["rewritten_question"].lower()
    assert all(r["verdict"] == "" for r in found.values())
    settings = results.read_settings(folder)
    assert settings["finished"] is True and settings["hidden"] is False
    assert settings["settings"]["TOP_K"] == 5
    assert settings["settings"]["EXAM_MARKER_MODEL"] == "gemini-3.1-flash-lite"
    assert settings["exam_date"] == "2027-01-15"
    assert set(settings) >= {"documents", "prompts", "code", "git_commit", "unsaved_changes"}
    assert "GEMINI_API_KEY" not in json.dumps(settings)
    question_asked, answer, expected, passages = marker.calls[0]
    assert (question_asked, expected) == (FAST, "8 to 10 hours.")
    assert answer and passages


def test_ac8_1_2_a_stopped_run_continues_without_repeating_finished_rows():
    ai = Counting(fail_on="precautions")
    code, said = go(ai=ai)
    assert code == 1 and "1 answer ended in an error" in said
    folder = only_run()
    assert rows(folder)["C01-2"]["actual_outcome"] == "error"
    assert results.read_settings(folder)["finished"] is False

    again = Counting()
    code, _ = go(ai=again)
    assert code == 0
    found = rows(only_run())
    assert found["C01-2"]["actual_outcome"] != "error" and found["C01-2"]["tries"] == "2"
    assert FAST not in again.asked and PAIN not in again.asked
    assert TURNS[0]["question"] not in again.asked  # kept, and rebuilt as the chat's memory
    assert TURNS[2]["question"] in again.asked  # asked again, after the turn that failed
    assert "fasting blood sugar" in found["C01-2"]["rewritten_question"].lower()


def test_ac8_1_2_a_row_that_fails_three_times_no_longer_holds_the_run_open():
    for _ in range(3):
        go(ai=Counting(fail_on="pain"))
    folder = only_run()
    assert results.read_settings(folder)["finished"] is True
    assert rows(folder)["Q2"]["tries"] == "3"


@pytest.mark.parametrize("change", ["finished", "settings"])
def test_ac8_1_2_a_new_folder_when_the_old_one_cannot_be_continued(monkeypatch, change):
    go(ai=Counting(fail_on="pain") if change == "settings" else None)
    if change == "settings":
        monkeypatch.setattr(config, "TOP_K", 6)
    _, said = go()
    assert len(results.all_runs()) == 2
    assert ("already finished" if change == "finished" else "changed: settings") in said


def test_ac8_1_3_the_daily_limit_stops_the_run_and_says_so():
    code, said = go(ai=Counting(limit_on="pain"))
    assert code == 1 and said.endswith(DAILY)
    folder = only_run()
    assert list(rows(folder)) == ["Q1"]  # the refused question is not saved
    assert results.read_settings(folder)["finished"] is False
    assert go()[0] == 0 and len(rows(only_run())) == 5


def test_ac8_1_3_the_markers_daily_limit_keeps_the_answer_and_marks_it_later():
    code, said = go(marker=Marker(fail_on="hours"))
    assert code == 1 and said.endswith(DAILY)
    assert rows(only_run())["Q1"]["correct_score"] == ""
    ai, marker = Counting(), Marker()
    assert go(ai=ai, marker=marker)[0] == 0
    assert FAST not in ai.asked and marker.calls[0][0] == FAST
    assert rows(only_run())["Q1"]["correct_score"] == "0.9"


def test_ac8_2_3_not_scored_is_kept_and_counted():
    code, said = go(marker=Marker(scores="not scored"))
    assert code == 0 and "not scored by the AI marker" in said
    assert rows(only_run())["Q1"]["correct_score"] == "not scored"


def test_ac8_1_4_the_hidden_run_is_marked_and_prints_no_question(exam_folder):
    secret = question("H1", "What should I do before the secret test?")
    questions.write("hidden", [secret])
    code, said = go("release-2", hidden=True)
    assert code == 0 and "secret" not in said
    folder = only_run()
    assert list(rows(folder)) == ["H1"]
    assert results.read_settings(folder)["hidden"] is True


@pytest.mark.parametrize("typed", ["", "release", "release 4", "yes"])
def test_ac8_1_4_the_hidden_run_needs_the_typed_words(monkeypatch, capsys, typed):
    monkeypatch.setattr("builtins.input", lambda _: typed)
    monkeypatch.setattr(runner, "run", lambda *a, **k: pytest.fail("must not start"))
    assert runner.main(["hidden"]) == 1
    assert "Not started" in capsys.readouterr().out


@pytest.mark.parametrize("typed", ["release 2", "release 3"])
def test_ac8_1_4_the_typed_words_start_it_and_name_it(monkeypatch, typed):
    started = []
    monkeypatch.setattr("builtins.input", lambda _: typed)
    monkeypatch.setattr(runner, "make_ai", lambda paced: FakeAI())
    monkeypatch.setattr(runner, "Marker", Marker)
    monkeypatch.setattr(runner, "run", lambda name, *a, **k: started.append((name, k)) or 0)
    assert runner.main(["hidden"]) == 0
    assert started == [(typed.replace(" ", "-"), {"hidden": True, "mode": "search"})]


@pytest.mark.parametrize("name", ["", "../up", "a b", "x" * 41, "-start"])
def test_ac8_1_1_only_a_plain_run_name_is_accepted(name):
    code, said = go(name)
    assert code == 1 and "name=" in said and not results.all_runs()


def test_ac8_1_1_says_when_the_documents_are_not_prepared(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path / "empty"))
    code, said = go()
    assert code == 1 and "make prepare" in said and not results.all_runs()


def test_ac8_2_2_the_marker_sees_which_document_and_branch_each_passage_is_from():
    marker = Marker()
    go(marker=marker)
    passages = marker.calls[0][3]
    assert passages
    for passage in passages:
        assert passage.startswith("Blood Test Preparation Guide: ")
        assert " > " in passage.split("\n")[0] and passage.split("\n", 1)[1]


def test_ac8_1_1_an_out_of_date_search_index_stops_the_run(monkeypatch):
    monkeypatch.setattr(config, "CHUNK_CHARS", 300)  # the documents now cut differently
    code, said = go()
    assert code == 1 and "make prepare" in said and not results.all_runs()


class Recording(Counting):
    """Keeps every prompt sent to the answering model."""

    def __init__(self):
        super().__init__()
        self.prompts = []

    def generate(self, system, prompt, schema):
        self.prompts.append((system, prompt))
        return super().generate(system, prompt, schema)

    def embed(self, texts, kind):
        pytest.fail("paste all must not search")


@pytest.mark.step_9
def test_ac9_3_1_paste_all_puts_every_document_in_the_prompt_and_records_the_run():
    ai, marker, said = Recording(), Marker(), []
    code = runner.run("paste-all", ai, marker, say=said.append, mode="paste-all")
    assert code == 0, said
    folder = only_run()
    found = rows(folder)
    assert list(found) == ["Q1", "Q2", "C01-1", "C01-2", "C01-3"]
    assert results.read_settings(folder)["mode"] == "paste-all"
    prompt = ai.prompts[0][1]
    # Far apart in the documents, so only a prompt holding everything has both.
    assert prompt.count("<passage ") == 200
    # Every branch's chapters are always sent here, so a branch instruction would fire on
    # every question and the model then invents branch rules (seen live, 31 Dec 2026).
    assert "these branches" not in ai.prompts[0][0]
    assert "Do not eat for 8 to 10 hours before the test." in prompt
    assert "Blood Test Preparation Guide" in prompt and "Old Town" in prompt
    assert found["Q1"]["passage_in_top_k"] == "n/a"
    assert found["Q2"]["passage_in_top_k"] == ""
    assert float(found["Q1"]["seconds"]) >= 0 and "tokens" in found["Q1"]
    assert found["Q1"]["correct_score"] == "0.9"
    # Only the cited passage and the expected one are kept and sent to the marker.
    kept = json.loads(found["Q1"]["retrieved_chunks"])
    assert 1 <= len(kept) <= 2
    assert any("Do not eat for 8 to 10 hours" in chunk["text"] for chunk in kept)
    assert len(marker.calls[0][3]) == len(kept)


@pytest.mark.step_9
def test_ac9_3_1_a_search_run_says_it_searched():
    go()
    assert results.read_settings(only_run())["mode"] == "search"


@pytest.mark.step_9
def test_ac9_3_1_an_unknown_mode_is_refused():
    said = []
    code = runner.run("x", Counting(), Marker(), say=said.append, mode="paste")
    assert code == 1 and "mode=paste-all" in said[0] and not results.all_runs()
