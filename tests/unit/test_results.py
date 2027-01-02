import pytest

from exam import questions, results

pytestmark = pytest.mark.step_8


@pytest.fixture(autouse=True)
def exam_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_EXAM_DIR", str(tmp_path / "exam"))


def row(number="Q1", **changes):
    return {
        "id": number,
        "type": "covered",
        "question": "How long must I fast?",
        "expected_answer": "8 to 10 hours.",
        "expected_outcome": "answer",
        "actual_outcome": "answer",
        "actual_answer": "For 8 to 10 hours.",
        "outcome_ok": "yes",
        "passage_in_top_k": "yes",
        "correct_score": "0.1",
        "faithful_score": "0.9",
        **changes,
    }


def run(name, *rows, finished=True):
    folder = results.new_run(name)
    results.write_settings(folder, {"name": name, "finished": finished, "hidden": False})
    results.write_rows(folder, list(rows))
    return folder


def stored(folder, number="Q1"):
    return next(r for r in results.read_rows(folder) if r["id"] == number)


def test_ac8_1_1_each_run_gets_its_own_folder():
    first, second = run("baseline"), run("baseline")
    assert first != second
    assert first.name.endswith("-baseline") and len(first.name) > len("-baseline") + 16
    assert first.parent.name == "runs"


def test_ac8_3_2_a_verdict_is_saved_with_the_note():
    folder = run("baseline", row())
    results.judge(folder, "Q1", "pass", "  Right hours. ", "")
    assert (stored(folder)["verdict"], stored(folder)["verdict_note"]) == ("pass", "Right hours.")
    assert stored(folder)["likely_problem"] == ""


def test_ac8_3_4_a_fail_fills_the_likely_problem():
    folder = run("baseline", row())
    results.judge(folder, "Q1", "fail", "", "")
    assert stored(folder)["likely_problem"] == "answering"


def test_ac8_3_6_changing_the_mark_moves_the_likely_problem():
    folder = run("baseline", row())
    results.judge(folder, "Q1", "fail", "note", "")
    results.judge(folder, "Q1", "pass", "note", "fail")
    assert (stored(folder)["verdict"], stored(folder)["likely_problem"]) == ("pass", "")
    results.judge(folder, "Q1", "fail", "note", "pass")
    assert stored(folder)["likely_problem"] == "answering"


def test_ac8_3_2_an_old_tab_cannot_overwrite_a_newer_verdict():
    folder = run("baseline", row())
    results.judge(folder, "Q1", "pass", "", "")
    with pytest.raises(questions.Changed):
        results.judge(folder, "Q1", "fail", "", "")
    assert stored(folder)["verdict"] == "pass"


@pytest.mark.parametrize("verdict", ["", "maybe", "PASS"])
def test_ac8_3_2_only_pass_or_fail_is_saved(verdict):
    folder = run("baseline", row())
    with pytest.raises(ValueError):
        results.judge(folder, "Q1", verdict, "", "")
    assert stored(folder)["verdict"] == ""


def test_ac8_3_3_the_same_answer_keeps_my_verdict():
    old = run("baseline", row(), row("Q2"), row("Q3"))
    for number in ("Q1", "Q2", "Q3"):
        results.judge(old, number, "fail", f"note {number}", "")
    new = run(
        "fix-1",
        row(correct_score="1.0", passage_in_top_k="no"),
        row("Q2", actual_answer="For 12 hours."),
        row("Q3", expected_answer="10 hours."),
    )
    results.carry_over(new)
    kept = stored(new)
    assert (kept["verdict"], kept["carried"], kept["verdict_note"]) == ("fail", "yes", "note Q1")
    assert kept["likely_problem"] == "search"  # worked out again from this run's marks
    assert stored(new, "Q2")["verdict"] == stored(new, "Q3")["verdict"] == ""


def test_ac8_3_3_the_newest_earlier_verdict_wins_and_mine_here_is_kept():
    first = run("baseline", row(), row("Q2"))
    results.judge(first, "Q1", "fail", "", "")
    results.judge(first, "Q2", "fail", "", "")
    second = run("fix-1", row())
    results.judge(second, "Q1", "pass", "", "")
    third = run("fix-2", row(), row("Q2"))
    results.judge(third, "Q2", "pass", "", "")
    results.carry_over(third)
    assert (stored(third)["verdict"], stored(third)["carried"]) == ("pass", "yes")
    assert (stored(third, "Q2")["verdict"], stored(third, "Q2")["carried"]) == ("pass", "")
    results.carry_over(first)  # a later run never writes back into an earlier one
    assert stored(first)["carried"] == ""


def test_ac8_3_1_only_finished_runs_are_listed_newest_first():
    run("baseline", row())
    run("half", row(), finished=False)
    run("fix-1", row())
    assert [folder.name.split("-", 4)[-1] for folder in results.finished_runs()] == [
        "fix-1",
        "baseline",
    ]


def test_ac8_3_1_a_damaged_run_file_is_named():
    folder = run("baseline", row())
    (folder / "results.csv").write_text("id,type\nQ1\n", encoding="utf-8")
    with pytest.raises(questions.BadFile, match=f"{folder.name}/results.csv"):
        results.read_rows(folder)
