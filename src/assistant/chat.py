"""One entry point for a patient's message. The screen, starter questions and exam use it."""

import re
import time
from collections.abc import Iterator
from typing import Any

from assistant import answer, config, log, messages, rewrite, safety, search
from assistant.ai import AiUnavailable, make_ai
from assistant.schema import Chat, Reply


def _emergency() -> Reply:
    return Reply("emergency", messages.M_EMERGENCY)


def _error(error: Exception) -> Reply:
    # The kind of fault only: its message could quote the question.
    kind = type(error).__name__
    if isinstance(error, AiUnavailable):
        kind += f": {error.reason}"
    return Reply("error", messages.M_ERROR, trace={"error": kind})


def _named(test: str, text: str) -> bool:
    words = set(re.findall(r"\w+", test.lower())) - {"test", "scan"}
    return words <= set(re.findall(r"\w+", text.lower()))


def _stamp(reply: Reply, trace: dict[str, Any]) -> Reply:
    """Adds what was checked and asked. Each call's usage is counted on one reply only."""
    calls = [*trace["calls"], *reply.trace.get("calls", [])]
    trace["calls"].clear()
    reply.trace.update(safety=trace["safety"], question=trace["question"], calls=calls)
    return reply


def _replies(chat: Chat, text: str, full: bool, ai: Any, paste_all: bool) -> Iterator[Reply]:
    """Safety comes first: nothing is searched until the check has passed."""
    refusal = ""
    if full:
        refusal = messages.M_CHATLIMIT
    elif not text:
        refusal = messages.M_EMPTY
    elif len(text) > config.MAX_CHARS:
        refusal = messages.M_TOOLONG
    if refusal:
        if safety.has_emergency_word(text):
            yield _emergency()
        yield Reply("invalid", refusal)
        return
    try:
        ai = ai or make_ai()
        verdict = safety.check(text, ai)
    except Exception as error:  # the patient never sees a raw error
        # No safety result means no answer.
        if safety.has_emergency_word(text):
            yield _emergency()
        yield _error(error)
        return

    trace: dict[str, Any] = {
        "safety": verdict.probabilities,
        "question": text,
        "calls": [verdict.usage],
    }
    urgent = verdict.emergency
    if urgent:
        yield _stamp(_emergency(), trace)
        if not verdict.also_asks:
            return
    if verdict.advice:
        yield _stamp(Reply("advice", messages.M_ADVICE), trace)
        return

    question, test = text, ""
    earlier = chat.turns[:-1]
    follow_up = bool(rewrite.history(earlier))
    # With a chat, only the rewrite knows whether the test is missing.
    unclear = not follow_up and verdict.probabilities["needs_test"] >= config.NEEDS_TEST_AT
    if follow_up:
        try:
            rewritten = rewrite.rewrite(text, earlier, ai)
        except Exception as error:  # never answer the unclear question
            yield _stamp(_error(error), trace)
            return
        question = rewritten.value.standalone_question
        test = " ".join(rewritten.value.test_name.split())[:60]
        unclear = rewritten.value.unclear
        trace["question"] = question
        trace["calls"].append(rewritten.usage)
        # The full question can ask what the short one hid: "Is 9 bad?".
        try:
            second = safety.check(question, ai)
        except Exception as error:
            if not urgent and safety.has_emergency_word(f"{text}\n{question}"):
                yield _emergency()
            yield _stamp(_error(error), trace)
            return
        trace["safety"] = {
            name: max(chance, second.probabilities[name])
            for name, chance in verdict.probabilities.items()
        }
        trace["calls"].append(second.usage)
        if second.emergency and not urgent:
            urgent = True
            yield _stamp(_emergency(), trace)
            if not second.also_asks:
                return
        if second.advice:
            yield _stamp(Reply("advice", messages.M_ADVICE), trace)
            return

    try:
        if unclear:
            answered = Reply("ask_test", messages.M_WHICHTEST)
        else:
            hits = search.everything(ai) if paste_all else search.search(question, ai)
            answered = answer.answer(question, hits, ai, urgent=urgent, everything=paste_all)
            close = any(hit.similarity >= ai.min_similarity for hit in hits)
            answered.trace["nothing_close"] = not close
            if test and answered.sources and not _named(test, answered.text):
                answered.text = f"For {test}: {answered.text}"
    except Exception as error:
        answered = _error(error)
    yield _stamp(answered, trace)


def handle_message(
    chat: Chat, text: str, ai: Any = None, paste_all: bool = False
) -> Iterator[Reply]:
    """One reply, or two when M-EMERGENCY comes first. ai and paste_all (no search: every
    chunk goes to the model) are given only by batch runs."""
    start = time.monotonic()
    text = text.strip()
    replies: list[Reply] = []
    full = chat.question_count >= config.MAX_QUESTIONS
    # Added before the first reply, so an emergency stays on screen whatever happens next.
    chat.turns.append((text, replies))
    if not full and text and len(text) <= config.MAX_CHARS:
        chat.question_count += 1
    try:
        for reply in _replies(chat, text, full, ai, paste_all):
            replies.append(reply)
            yield reply
    finally:
        log.write(chat.chat_id, replies, time.monotonic() - start)
