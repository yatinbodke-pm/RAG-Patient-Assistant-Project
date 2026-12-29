"""Live check of all 4 models (make models). Uses the free limit."""

import os
import sys
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from assistant import config
from assistant.ai import AiUnavailable, GoogleAI, _should_retry


class Reply(BaseModel):
    answer: str


QUESTION = {
    "emergency": {
        "type": "noul",
        "instructions": "Is this a possible medical emergency happening now?",
    }
}


class MarkerBusy(AiUnavailable):
    """Google is busy or slow, which says nothing about whether the model fits."""


def check_marker(model: str) -> None:
    """The marker is reached through DeepEval, so test it the same way."""
    from deepeval.models import GeminiModel

    try:
        marker = GeminiModel(model=model, api_key=os.environ["GEMINI_API_KEY"])
        reply, _ = marker.generate('Reply with JSON: {"answer": "ok"}', schema=Reply)
        if not isinstance(reply, Reply):
            raise ValueError("not the JSON shape we asked for")
    except Exception as error:
        kind = MarkerBusy if _should_retry(error) else AiUnavailable
        raise kind("other", str(error)) from error


def _job(name: str, model: str, check: Callable[[], str]) -> bool:
    try:
        note = check()
    except Exception as error:  # every failure must become one readable line
        reason = " ".join(str(error).split())[:200]
        print(f"FAIL  {name:<11} {model}: {reason}")
        return False
    print(f"OK    {name:<11} {model}{note}")
    return True


def run(ai: Any, marker: Callable[[str], None]) -> bool:
    """Prints one line per job. True when every job has a working model."""

    def answer() -> str:
        ai.generate("Reply in JSON.", "Say ok.", Reply)
        return ""

    def safety() -> str:
        result = ai.decide("What time do you open?", QUESTION)
        chance = result.value["emergency"].noul
        if not 0 <= chance <= 1:
            raise ValueError(f"not a probability: {chance}")
        return f" ({result.usage.seconds:.1f} s)"

    def embeddings() -> str:
        size = len(ai.embed(["fasting"], "question").value[0])
        if size != config.EMBED_DIMENSIONS:
            raise ValueError(f"expected {config.EMBED_DIMENSIONS} numbers, got {size}")
        return ""

    busy = False

    def mark(model: str) -> str:
        nonlocal busy
        try:
            marker(model)
        except MarkerBusy:
            busy = True
            raise
        return ""

    working = [
        _job("answer", config.ANSWER_MODEL, answer),
        _job("safety", config.SAFETY_MODEL, safety),
        _job("embeddings", config.EMBED_MODEL, embeddings),
    ]
    marked = _job("marker", config.MARKER_MODEL, lambda: mark(config.MARKER_MODEL))
    gemma_busy = busy
    if not marked:
        marked = _job(
            "marker", config.BACKUP_MARKER_MODEL, lambda: mark(config.BACKUP_MARKER_MODEL)
        )
        if gemma_busy:
            print(f"{config.MARKER_MODEL} is busy. Try again later.")
        elif marked:
            print("Use the backup marker")
    return all(working) and marked


def main() -> int:
    if not os.environ.get("GEMINI_API_KEY"):
        print("No key found. Add GEMINI_API_KEY to .env")
        return 1
    # DeepEval must neither read .env by itself nor send usage reports.
    os.environ["DEEPEVAL_DISABLE_DOTENV"] = "1"
    os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "1"
    return 0 if run(GoogleAI(), check_marker) else 1


if __name__ == "__main__":
    sys.exit(main())
