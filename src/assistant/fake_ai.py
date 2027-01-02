"""Offline stand-in for tests (APP_FAKE_AI=1). Fully repeatable."""

import hashlib
import html
import re
import time
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel

from assistant import config, messages
from assistant.ai import AiUnavailable
from assistant.schema import Result, Usage

# Its own short lists, kept apart from safety.py's so a mistake there can't hide here.
EMERGENCY = r"chest pain|can't breathe|unconscious|fainted"
ADVICE = r"painkiller|which medicine|is that bad|do i need a|\b(tablet|pill)\b"
ASKS = r"\b(fast|eat|drink|medicine|painkiller|tablet|report)\b"
TESTS = r"fasting (?:blood )?sugar|mri|hba1c|thyroid"


def _rewrite(question: str, chat: list[str]) -> dict[str, Any]:
    """A follow-up takes the last test the patient named; "first test" takes the first."""
    said = [line.removeprefix("Patient: ") for line in chat if line.startswith("Patient: ")]
    earlier = [name for line in said for name in re.findall(TESTS, line, re.IGNORECASE)]
    here = re.search(TESTS, question, re.IGNORECASE)
    pointing = re.search(r"\b(it|precautions|first test)\b", question, re.IGNORECASE)
    test, full = "", question
    if here:
        test = here.group()
        if chat and chat[-1] == f"Assistant: {messages.M_WHICHTEST}":
            full = f"{said[-1]} For {question}"
    elif pointing and earlier:
        test = earlier[0] if "first test" in question.lower() else earlier[-1]
        full = f"{question} ({test})"
    return {"standalone_question": full, "test_name": test, "unclear": bool(pointing) and not test}


def _check(text: str, call: str) -> None:
    """ "[fail]" fails every call; "[fail:decide]", "[fail:embed]", "[fail:answer]" just one."""
    if "[slow]" in text:  # lets a browser test see the waiting state
        time.sleep(1)
    if "[fail]" in text or f"[fail:{call}]" in text:
        raise AiUnavailable("other", "asked to fail")


def _vector(text: str) -> list[float]:
    vector = [0.0] * config.EMBED_DIMENSIONS
    for word in re.findall(r"\w+", text.lower()):
        index = int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big")
        vector[index % config.EMBED_DIMENSIONS] += 1.0
    length = sum(v * v for v in vector) ** 0.5 or 1.0
    return [v / length for v in vector]


class FakeAI:
    embed_model = "fake"
    min_similarity = config.FAKE_MIN_SIMILARITY

    def decide(self, text: str, questions: dict[str, Any]) -> Result:
        _check(text, "decide")
        lower = text.lower()

        def found(pattern: str) -> float:
            return 0.9 if re.search(pattern, lower) else 0.0

        chances = {
            "emergency": found(EMERGENCY),
            "also_asks": found(ASKS),
            "needs_test": 0.0 if re.search(TESTS, lower) else found(r"precautions"),
        }
        if found(ADVICE):
            kind = "medical_advice"
        else:
            kind = "preparation_or_policy"
        answers = {}
        for name, question in questions.items():
            if question["type"] == "noul":
                answers[name] = SimpleNamespace(noul=chances.get(name, 0.0))
            else:
                answers[name] = SimpleNamespace(choice=kind, probabilities={kind: 1.0})
        return Result(answers, Usage("fake", 0.0))

    def embed(self, texts: Sequence[Any], kind: str) -> Result:
        joined = [t if kind == "question" else " ".join(t) for t in texts]
        for text in joined:
            _check(text, "embed")
        return Result([_vector(t) for t in joined], Usage("fake", 0.0))

    def generate(self, system: str, prompt: str, schema: type[BaseModel]) -> Result:
        if "standalone_question" in schema.model_fields:
            blocks = dict(re.findall(r"<(chat|question)>\n(.*?)\n</\1>", prompt, re.DOTALL))
            chat, question = (html.unescape(blocks[tag]) for tag in ("chat", "question"))
            _check(question, "rewrite")
            return Result(schema(**_rewrite(question, chat.split("\n"))), Usage("fake", 0.0))
        _check(prompt, "answer")
        if "chunk_ids" in schema.model_fields:  # an answer: copy the first passage
            first = re.search(r'<passage id="C1".*?>\n(.*?)\n</passage>', prompt, re.DOTALL)
            text = html.unescape(first.group(1)) if first else ""
            words = " ".join(text.split()[: config.MAX_ANSWER_WORDS])
            value = schema(coverage="full", answer=words, chunk_ids=["C1"], missing="")
        else:
            value = schema(**{name: "ok" for name in schema.model_fields})
        return Result(value, Usage("fake", 0.0))
