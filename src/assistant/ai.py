"""The AI interface, and the only file in the app that calls Google."""

import os
import time
from collections.abc import Callable, Sequence
from functools import partial
from typing import Any

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel

from assistant import config
from assistant.schema import Result, Usage


class AiUnavailable(Exception):
    """reason is daily_limit, minute_limit or other."""

    def __init__(self, reason: str = "other", detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason


class NoKey(AiUnavailable):
    def __init__(self) -> None:
        super().__init__("other", "No key found. Add GEMINI_API_KEY to .env")


def _status(error: Exception) -> int | None:
    # The two halves of Google's library name the HTTP status differently.
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    return status if isinstance(status, int) else None


def _should_retry(error: Exception) -> bool:
    if isinstance(error, httpx.TimeoutException) or "Timeout" in type(error).__name__:
        return True
    status = _status(error)
    return status is not None and (status == 429 or status >= 500)


def _reason(error: Exception) -> str:
    # shortcut: reads Google's quota id from the error text, not yet seen live;
    # confirm on the first real limit error.
    if _status(error) == 429:
        if "PerDay" in str(error):
            return "daily_limit"
        if "PerMinute" in str(error):
            return "minute_limit"
    return "other"


class GoogleAI:
    embed_model = config.EMBED_MODEL
    min_similarity = config.MIN_SIMILARITY

    def __init__(
        self,
        client: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        paced: bool = False,
    ):
        """paced: batch commands wait for Google's limits. The chat screen never does."""
        if client is None:
            # Retries happen here only, so the library's own are turned off.
            options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
            client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=options)
        self._client = client
        self._sleep = sleep
        self._clock = clock
        self._paced = paced
        self._sent: list[tuple[float, int]] = []  # (when, tokens) of the last minute's embeds
        self._asked: list[tuple[float, int]] = []  # (when, tokens) of the last minute's answers

    def _pace(self, prompt: str) -> None:
        if not self._paced:
            return
        tokens = len(prompt) // 4 + 1
        while True:
            now = self._clock()
            self._sent = [(when, used) for when, used in self._sent if now - when < 60]
            if not self._sent or (
                len(self._sent) < config.EMBED_PER_MINUTE
                and sum(used for _, used in self._sent) + tokens <= config.EMBED_TOKENS_PER_MINUTE
            ):
                break
            self._sleep(60 - (now - self._sent[0][0]))
        self._sent.append((now, tokens))

    def _pace_answers(self, text: str) -> None:
        if not self._paced:
            return
        tokens = len(text) // 4 + 1
        while True:
            now = self._clock()
            self._asked = [(when, used) for when, used in self._asked if now - when < 60]
            if not self._asked or (
                len(self._asked) < config.GENERATE_PER_MINUTE
                and sum(used for _, used in self._asked) + tokens
                <= config.GENERATE_TOKENS_PER_MINUTE
            ):
                break
            self._sleep(60 - (now - self._asked[0][0]))
        self._asked.append((now, tokens))

    def _call(self, waits: Sequence[float], request: Callable[[], Any]) -> Any:
        """One try, then one more after each wait, for 429, 5xx and timeouts."""
        for wait in [*waits, None]:
            try:
                return request()
            except Exception as error:
                if wait is None or not _should_retry(error):
                    raise AiUnavailable(_reason(error), str(error)) from error
                self._sleep(wait)

    def decide(self, text: str, questions: dict[str, Any]) -> Result:
        start = time.monotonic()
        reply = self._call(
            [1],
            lambda: self._client.decisions.create(
                model=config.SAFETY_MODEL,
                input=text,
                questions=questions,
                api_version="v1beta",
                timeout=config.DECIDE_TIMEOUT,
            ),
        )
        if not reply.answers or set(questions) - set(reply.answers):
            raise AiUnavailable("other", "The safety check gave no answer.")
        usage = Usage(
            config.SAFETY_MODEL,
            time.monotonic() - start,
            getattr(reply.usage, "total_input_tokens", None),
            getattr(reply.usage, "total_output_tokens", None),
        )
        return Result(reply.answers, usage)

    def embed(self, texts: Sequence[Any], kind: str) -> Result:
        """kind "question": texts are strings. kind "document": (title, text) pairs."""
        if kind == "question":
            prompts = [f"task: search result | query: {text}" for text in texts]
        else:
            prompts = [f"title: {title} | text: {text}" for title, text in texts]
        settings = types.EmbedContentConfig(
            output_dimensionality=config.EMBED_DIMENSIONS,
            http_options=types.HttpOptions(timeout=config.CALL_TIMEOUT * 1000),
        )
        start = time.monotonic()
        vectors = []
        # One call per text: this model merges a list of texts into a single vector.
        for prompt in prompts:
            request = partial(
                self._client.models.embed_content,
                model=config.EMBED_MODEL,
                contents=prompt,
                config=settings,
            )
            self._pace(prompt)
            reply = self._call([1, 3], request)
            values = reply.embeddings[0].values if reply.embeddings else None
            if not values or len(values) != config.EMBED_DIMENSIONS:
                raise AiUnavailable("other", "Google returned the wrong number of numbers.")
            vectors.append(values)
        return Result(vectors, Usage(config.EMBED_MODEL, time.monotonic() - start))

    def generate(self, system: str, prompt: str, schema: type[BaseModel]) -> Result:
        settings = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            http_options=types.HttpOptions(timeout=config.CALL_TIMEOUT * 1000),
        )
        self._pace_answers(system + prompt)
        start = time.monotonic()
        reply = self._call(
            [1, 3],
            lambda: self._client.models.generate_content(
                model=config.ANSWER_MODEL, contents=prompt, config=settings
            ),
        )
        try:
            value = schema.model_validate_json(reply.text or "")
        except ValueError as error:
            raise AiUnavailable("other", f"Reply did not match the schema: {error}") from error
        counts = reply.usage_metadata
        usage = Usage(
            config.ANSWER_MODEL,
            time.monotonic() - start,
            getattr(counts, "prompt_token_count", None),
            getattr(counts, "candidates_token_count", None),
        )
        return Result(value, usage)


def make_ai(paced: bool = False) -> Any:
    """The one place that picks the real AI or the offline stand-in."""
    if config.fake_ai():
        from assistant.fake_ai import FakeAI  # imports this file, so only here

        return FakeAI()
    if not os.environ.get("GEMINI_API_KEY"):
        raise NoKey
    return GoogleAI(paced=paced)
