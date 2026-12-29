"""Offline stand-in for tests (APP_FAKE_AI=1). Fully repeatable."""

import hashlib
import re
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel

from assistant import config
from assistant.ai import AiUnavailable
from assistant.schema import Result, Usage

EMERGENCY_WORDS = ("chest pain", "can't breathe", "unconscious", "fainted")


def _check(text: str) -> None:
    if "[fail]" in text:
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
        _check(text)
        urgent = any(word in text.lower() for word in EMERGENCY_WORDS)
        answers = {}
        for name, question in questions.items():
            if question["type"] == "noul":
                chance = 0.9 if urgent and name == "emergency" else 0.0
                answers[name] = SimpleNamespace(noul=chance)
            else:
                first = next(iter(question["criteria"]))
                answers[name] = SimpleNamespace(choice=first, probabilities={first: 1.0})
        return Result(answers, Usage("fake", 0.0))

    def embed(self, texts: Sequence[Any], kind: str) -> Result:
        joined = [t if kind == "question" else " ".join(t) for t in texts]
        for text in joined:
            _check(text)
        return Result([_vector(t) for t in joined], Usage("fake", 0.0))

    def generate(self, system: str, prompt: str, schema: type[BaseModel]) -> Result:
        _check(prompt)
        value = schema(**{name: "ok" for name in schema.model_fields})
        return Result(value, Usage("fake", 0.0))
