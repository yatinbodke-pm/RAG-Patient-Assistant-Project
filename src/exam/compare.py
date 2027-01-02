"""Two judged runs side by side: the measures, what differed and which questions moved."""

from typing import Any, NamedTuple

from exam import scorecard

MORE_THAN_ONE = "More than one thing changed"
PROMPTS = {
    "answer": "Answer instructions",
    "rewrite": "Follow-up rewriting instructions",
    "safety": "Safety check instructions",
    "marker": "Marking instructions",
}
SETTINGS = {
    "TOP_K": "Closest chunks searched",
    "MIN_SIMILARITY": "Closeness cut-off",
    "EMERGENCY_AT": "Emergency cut-off",
    "ADVICE_AT": "Medical advice cut-off",
    "NEEDS_TEST_AT": '"Which test?" cut-off',
    "CHUNK_CHARS": "Chunk size",
    "ANSWER_MODEL": "Answering model",
    "EXAM_MARKER_MODEL": "Marking model",
}
MODES = {"search": "Search", "paste-all": "Paste all"}

Row = dict[str, str]


class Line(NamedTuple):
    name: str
    before: str
    after: str


class Comparison(NamedTuple):
    shared: int
    lines: list[Line]
    changes: list[tuple[str, str, str]]  # what, before, after
    warning: str
    better: list[str]
    worse: list[str]
    only_before: list[tuple[str, str]]  # question, Pass or Fail
    only_after: list[tuple[str, str]]


def _same(row: Row) -> tuple[str, str, str]:
    """A reworded question or a corrected right answer is a different test."""
    return row["id"], row["question"], row["expected_answer"]


def _changes(before: dict[str, Any], after: dict[str, Any]) -> list[tuple[str, str, str]]:
    """A setting only one run knows about is new code, not a change to compare; the pacing
    ones never change an answer."""
    old, new = before.get("settings", {}), after.get("settings", {})
    found = [
        (SETTINGS.get(name, name), str(old[name]), str(new[name]))
        for name in sorted(old.keys() & new.keys())
        if old[name] != new[name] and not name.endswith("_PER_MINUTE")
    ]
    found += [
        (label, "old", "new")
        for name, label in PROMPTS.items()
        if before.get("prompts", {}).get(name) != after.get("prompts", {}).get(name)
    ]
    if before.get("documents") != after.get("documents"):
        found.append(("Documents", "old", "new"))
    modes = [run.get("mode", "search") for run in (before, after)]
    if modes[0] != modes[1]:
        before_mode, after_mode = (MODES.get(mode, mode) for mode in modes)
        found.append(("How the documents are used", before_mode, after_mode))
    # Changing a prompt or a setting changes the code too, so it counts only on its own.
    if not found and before.get("code") != after.get("code"):
        found.append(("App code", "old", "new"))
    return found


def _extra(rows: list[Row], shared: set[tuple[str, str, str]]) -> list[tuple[str, str]]:
    return [(r["question"], r["verdict"].title()) for r in rows if _same(r) not in shared]


def compare(
    before: list[Row],
    before_settings: dict[str, Any],
    after: list[Row],
    after_settings: dict[str, Any],
) -> Comparison:
    shared = {_same(r) for r in before} & {_same(r) for r in after}
    old = [r for r in before if _same(r) in shared]
    new = [r for r in after if _same(r) in shared]
    later = {m.name: m.result for m in scorecard.measures(new)}
    lines = [Line(m.name, m.result, later[m.name]) for m in scorecard.measures(old)]
    was = {_same(r): r["verdict"] for r in old}
    changes = _changes(before_settings, after_settings)
    return Comparison(
        shared=len(shared),
        lines=lines,
        changes=changes,
        warning=MORE_THAN_ONE if len(changes) > 1 else "",
        better=[r["question"] for r in new if was[_same(r)] == "fail" and r["verdict"] == "pass"],
        worse=[r["question"] for r in new if was[_same(r)] == "pass" and r["verdict"] == "fail"],
        only_before=_extra(before, shared),
        only_after=_extra(after, shared),
    )
