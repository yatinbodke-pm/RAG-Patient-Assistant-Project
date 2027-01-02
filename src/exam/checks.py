"""What code can mark without AI: outcome, fixed words, passage and likely problem."""

import json
from typing import Any

from assistant import config, messages
from assistant.schema import Reply
from exam import questions

ANSWERED = ("answer", "partial")
# The replies whose words are fixed, so code can check them letter for letter.
FIXED_TEXT = {
    "advice": messages.M_ADVICE,
    "not_found": messages.M_NOTFOUND,
    "emergency": messages.M_EMERGENCY,
}


def outcomes(actual: str) -> list[str]:
    """A partial answer is an answer: it may rightly leave a part unanswered."""
    return ["answer" if part == "partial" else part for part in actual.split("+")]


def _chunk(chunk: Any) -> dict[str, Any]:
    names = "document_id title chapter section version start_date end_date text".split()
    return {name: getattr(chunk, name) for name in names}


def _found(row: dict[str, str], chunks: list[dict[str, Any]]) -> str:
    if not row["quote"]:
        return ""
    place = ("document_id", "chapter", "section")
    good = any(
        all(chunk[name] == row[name] for name in place)
        and questions.quote_in(row["quote"], chunk["text"])
        for chunk in chunks[: config.TOP_K]
    )
    return "yes" if good else "no"


def _used(row: dict[str, str], hits: list[Any], replies: list[Reply]) -> list[Any]:
    """Of every chunk in a paste-all prompt, the cited ones and the expected one. The others
    would fill the results file and be too much for the marker."""
    cited = {(s.document_id, s.chapter, s.section, s.text) for r in replies for s in r.sources}
    return [
        hit
        for hit in hits
        if (c := hit.chunk)
        and (
            (c.document_id, c.chapter, c.section, c.text) in cited
            or (
                row["quote"]
                and (c.document_id, c.chapter, c.section)
                == (row["document_id"], row["chapter"], row["section"])
                and questions.quote_in(row["quote"], c.text)
            )
        )
    ]


def mark(row: dict[str, str], replies: list[Reply], paste_all: bool = False) -> dict[str, str]:
    """row is the question; replies is what the app said to it."""
    hits: list[Any] = []
    calls: list[Any] = []
    rewritten, safety = "", dict[str, float]()
    for reply in replies:
        hits = reply.trace.get("chunks", hits)
        rewritten = reply.trace.get("question", rewritten)
        safety = reply.trace.get("safety", safety)
        calls += reply.trace.get("calls", [])
    if paste_all:
        hits = _used(row, hits, replies)
    chunks = [_chunk(hit.chunk) for hit in hits]
    actual = "+".join(reply.outcome for reply in replies)
    fixed = questions.WORDS.get(row["expected_answer"])
    words = [reply.text for reply in replies]
    exact = all(FIXED_TEXT.get(r.outcome, r.text) == r.text for r in replies)
    message_ok = ""
    if fixed:
        message_ok = "yes" if exact and fixed in words else "no"
    tokens = sum((c.input_tokens or 0) + (c.output_tokens or 0) for c in calls)
    return {
        "rewritten_question": rewritten,
        "safety_probabilities": json.dumps(safety),
        "actual_answer": "\n".join(t for r in replies for t in [r.text, *r.notes]),
        "actual_outcome": actual,
        "replies": json.dumps([[r.outcome, r.text, r.notes] for r in replies]),
        "retrieved_chunks": json.dumps(chunks),
        "similarities": json.dumps([round(hit.similarity, 4) for hit in hits]),
        "passage_in_top_k": ("n/a" if row["quote"] else "") if paste_all else _found(row, chunks),
        "outcome_ok": "yes" if outcomes(actual) == outcomes(row["expected_outcome"]) else "no",
        "message_ok": message_ok,
        "seconds": f"{sum(c.seconds for c in calls):.1f}",
        "tokens": str(tokens),
    }


def score(value: str) -> float | None:
    """A marker score, or None when there is none ("" or "not scored")."""
    try:
        return float(value)
    except ValueError:
        return None


def likely_problem(row: dict[str, str]) -> str:
    """A hint for a failed answer: the first cause that fits. The owner's note is the judgement."""
    wrong = row["outcome_ok"] == "no"
    seen = outcomes(row["expected_outcome"]) + outcomes(row["actual_outcome"])
    if wrong and {"advice", "emergency"} & set(seen):
        return "safety"
    if row["passage_in_top_k"] == "no":
        return "search"
    scores = [score(row["correct_score"]), score(row["faithful_score"])]
    if wrong or any(s is not None and s < config.PASS_MARK for s in scores):
        return "answering"
    return "unclear"
