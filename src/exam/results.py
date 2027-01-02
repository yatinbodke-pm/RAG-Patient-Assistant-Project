"""The exam's run folders: the results, the settings and the owner's verdicts."""

import json
import os
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from exam import checks, questions

COLUMNS = [
    *questions.COLUMNS,
    *(
        "chat_id turn tries rewritten_question safety_probabilities actual_answer actual_outcome "
        "replies retrieved_chunks similarities passage_in_top_k outcome_ok message_ok "
        "correct_score correct_reason faithful_score faithful_reason verdict verdict_note "
        "carried likely_problem seconds tokens"
    ).split(),
]
VERDICTS = ("pass", "fail")
CHANGED = "This answer was marked in another tab, so nothing was saved. This is the newer mark."


def runs_folder() -> Path:
    return questions.folder() / "runs"


def new_run(name: str) -> Path:
    """<date>-<time>-<name>. Waits for the next second rather than share a time with another."""
    runs_folder().mkdir(parents=True, exist_ok=True)
    while True:
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        if not any(runs_folder().glob(f"{stamp}-*")):
            folder = runs_folder() / f"{stamp}-{name}"
            folder.mkdir()
            return folder
        time.sleep(0.1)


def _named(path: Path) -> str:
    return f"This run's file can't be read: exam/runs/{path.parent.name}/{path.name}"


def read_settings(run: Path) -> dict[str, Any]:
    path = run / "settings.json"
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise questions.BadFile(_named(path)) from error
    if not isinstance(found, dict):
        raise questions.BadFile(_named(path))
    return found


def write_settings(run: Path, settings: dict[str, Any]) -> None:
    handle, temporary = tempfile.mkstemp(dir=run, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2, sort_keys=True)
        os.replace(temporary, run / "settings.json")
    finally:
        Path(temporary).unlink(missing_ok=True)


def _check(row: dict[str, str]) -> None:
    """Fails on a cell the screen or the sums couldn't use. Empty cells are fine."""
    float(row["seconds"] or 0)
    int(row["tokens"] or 0)
    if row["chat_id"]:
        int(row["turn"])
    for chunk in json.loads(row["retrieved_chunks"] or "[]"):
        "".join((chunk["chapter"], chunk["section"], chunk["text"]))
        int(chunk["version"])
        datetime.strptime(str(chunk["end_date"]), "%Y%m%d")


def read_rows(run: Path) -> list[dict[str, str]]:
    path = run / "results.csv"
    try:
        rows = questions.read_csv(path, COLUMNS)
        for row in rows:
            _check(row)
    except (questions.BadFile, ValueError, KeyError, TypeError) as error:
        raise questions.BadFile(_named(path)) from error
    return rows


def write_rows(run: Path, rows: list[dict[str, str]]) -> None:
    questions.write_csv(run / "results.csv", COLUMNS, rows)


def all_runs() -> list[Path]:
    """Oldest first: the folder names start with the time."""
    if not runs_folder().exists():
        return []
    return sorted(path for path in runs_folder().iterdir() if path.is_dir())


def finished_runs() -> list[Path]:
    """Newest first. A damaged one is listed too, so the screen can say which file it is."""
    found = []
    for run in reversed(all_runs()):
        try:
            if read_settings(run).get("finished"):
                found.append(run)
        except questions.BadFile:
            if (run / "results.csv").exists():
                found.append(run)
    return found


def _give(row: dict[str, str], verdict: str, note: str, carried: str) -> None:
    row.update(verdict=verdict, verdict_note=note, carried=carried)
    row["likely_problem"] = checks.likely_problem(row) if verdict == "fail" else ""


def judge(run: Path, row_id: str, verdict: str, note: str, seen: str) -> None:
    """seen: the verdict the screen showed, so an old tab can't overwrite a newer one."""
    if verdict not in VERDICTS:
        raise ValueError("Pass or fail.")
    rows = read_rows(run)
    row = next((r for r in rows if r["id"] == row_id), None)
    if row is None:
        raise questions.Refused("That question is no longer in this run.")
    if row["verdict"] != seen:
        raise questions.Changed(CHANGED)
    _give(row, verdict, note.strip(), "")
    write_rows(run, rows)


SAME = ("question", "expected_answer", "actual_outcome", "actual_answer")


def carry_over(run: Path) -> None:
    """An unmarked answer takes my newest verdict on the same question and answer."""
    rows = read_rows(run)
    waiting = {r["id"]: r for r in rows if not r["verdict"]}
    changed = False
    for earlier in reversed([other for other in all_runs() if other.name < run.name]):
        if not waiting:
            break
        try:
            old_rows = read_rows(earlier)
        except questions.BadFile:
            continue  # the screen names it when that run is opened
        for old in old_rows:
            row = waiting.get(old["id"])
            if row and old["verdict"] and all(row[name] == old[name] for name in SAME):
                _give(row, old["verdict"], old["verdict_note"], "yes")
                del waiting[old["id"]]
                changed = True
    if changed:
        write_rows(run, rows)
