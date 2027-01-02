from types import SimpleNamespace as NS

import httpx
import pytest
from pydantic import BaseModel

from assistant.ai import AiUnavailable, GoogleAI, make_ai
from assistant.fake_ai import FakeAI

pytestmark = pytest.mark.step_1


class Refused(Exception):
    def __init__(self, status_code, text=""):
        super().__init__(text)
        self.status_code = status_code


class Reply(BaseModel):
    answer: str


def decision_reply():
    return NS(
        answers={"emergency": NS(type="noul", noul=0.9)},
        usage=NS(total_input_tokens=12, total_output_tokens=3),
    )


def make(outcomes):
    """A GoogleAI whose Google client gives these outcomes, one per call."""
    calls, waits = [], []

    def call(**kwargs):
        calls.append(kwargs)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    client = NS(
        decisions=NS(create=call),
        models=NS(generate_content=call, embed_content=call),
    )
    return GoogleAI(client=client, sleep=waits.append), calls, waits


QUESTIONS = {"emergency": {"type": "noul", "instructions": "Emergency?"}}


def test_decide_retries_once_then_gives_up():
    ai, calls, waits = make([Refused(503), Refused(503), Refused(503)])
    with pytest.raises(AiUnavailable) as error:
        ai.decide("hello", QUESTIONS)
    assert (len(calls), waits, error.value.reason) == (2, [1], "other")


def test_decide_succeeds_on_the_retry_and_reports_usage():
    ai, calls, _ = make([httpx.ReadTimeout("slow"), decision_reply()])
    result = ai.decide("hello", QUESTIONS)
    assert result.value["emergency"].noul == 0.9
    assert (result.usage.model, result.usage.input_tokens, result.usage.output_tokens) == (
        "gemini-decision-2",
        12,
        3,
    )
    assert calls[0]["timeout"] == 5


def test_generate_retries_twice():
    ai, calls, waits = make([Refused(500), Refused(500), Refused(500)])
    with pytest.raises(AiUnavailable):
        ai.generate("rules", "prompt", Reply)
    assert (len(calls), waits) == (3, [1, 3])


def test_bad_request_is_not_retried():
    ai, calls, _ = make([Refused(400)])
    with pytest.raises(AiUnavailable):
        ai.decide("hello", QUESTIONS)
    assert len(calls) == 1


def test_reply_that_does_not_match_the_schema_is_not_retried():
    ai, calls, _ = make([NS(text='{"wrong": 1}', usage_metadata=None)])
    with pytest.raises(AiUnavailable):
        ai.generate("rules", "prompt", Reply)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "quota, reason",
    [
        ("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "daily_limit"),
        ("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "minute_limit"),
        ("something else", "other"),
    ],
)
def test_limit_reason(quota, reason):
    ai, _, _ = make([Refused(429, quota)] * 3)
    with pytest.raises(AiUnavailable) as error:
        ai.generate("rules", "prompt", Reply)
    assert error.value.reason == reason


def test_embed_sends_one_text_per_call():
    """gemini-embedding-2 merges a list into one vector, so never send a list."""
    one = NS(embeddings=[NS(values=[0.5] * 768)], usage_metadata=None)
    ai, calls, _ = make([one, one])
    result = ai.embed(["a", "b"], "question")
    assert [c["contents"] for c in calls] == [
        "task: search result | query: a",
        "task: search result | query: b",
    ]
    assert len(result.value) == 2
    assert result.usage.input_tokens is None


def test_embed_formats_documents_with_their_title():
    one = NS(embeddings=[NS(values=[0.5] * 768)], usage_metadata=None)
    ai, calls, _ = make([one])
    ai.embed([("MRI", "No metal.")], "document")
    assert calls[0]["contents"] == "title: MRI | text: No metal."


def test_stand_in_is_repeatable_and_can_fail():
    ai = FakeAI()
    assert ai.embed(["fasting"], "question").value == ai.embed(["fasting"], "question").value
    assert len(ai.embed(["fasting"], "question").value[0]) == 768
    with pytest.raises(AiUnavailable):
        ai.decide("[fail] hello", QUESTIONS)


def paced(replies, paced_on=True):
    """A GoogleAI with a pretend clock that only moves when it sleeps."""
    now, waits = [0.0], []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    vector = NS(embeddings=[NS(values=[0.0] * 768)])
    client = NS(models=NS(embed_content=lambda **kwargs: vector))
    ai = GoogleAI(client=client, sleep=sleep, clock=lambda: now[0], paced=paced_on)
    return ai, waits


@pytest.mark.step_3
def test_batch_embeds_wait_at_100_a_minute():
    ai, waits = paced(101)
    for _ in range(100):
        ai.embed(["hi"], "question")
    assert waits == []
    ai.embed(["hi"], "question")
    assert waits == [60]


@pytest.mark.step_3
def test_batch_embeds_wait_at_30000_tokens_a_minute():
    ai, waits = paced(3)
    long = "x" * 56_000  # about 14,000 tokens
    ai.embed([long, long], "question")
    assert waits == []
    ai.embed([long], "question")
    assert waits == [60]


@pytest.mark.step_3
def test_the_chat_screen_never_waits_for_a_limit():
    ai, waits = paced(101, paced_on=False)
    for _ in range(101):
        ai.embed(["hi"], "question")
    assert waits == []


@pytest.mark.step_3
def test_each_ai_names_its_own_embedding_model_and_cut_off():
    real, stand_in = GoogleAI(client=NS()), FakeAI()
    assert (real.embed_model, real.min_similarity) == ("gemini-embedding-2", 0.65)
    assert stand_in.embed_model == "fake"
    assert stand_in.min_similarity == 0.10


@pytest.mark.step_3
def test_make_ai_gives_the_stand_in_or_names_the_missing_key(monkeypatch):
    assert isinstance(make_ai(), FakeAI)
    monkeypatch.delenv("APP_FAKE_AI")
    with pytest.raises(AiUnavailable, match="No key found. Add GEMINI_API_KEY to .env"):
        make_ai()


@pytest.mark.step_4
def test_ac4_2_3_a_batch_waits_after_15_answers_and_the_chat_never_does():
    good = NS(text='{"answer": "ok"}', usage_metadata=None)
    for paced, expected in ((True, [60.0]), (False, [])):
        waits, now = [], [0.0]

        def wait(seconds, waits=waits, now=now):
            waits.append(seconds)
            now[0] += seconds

        client = NS(models=NS(generate_content=lambda **kwargs: good))
        ai = GoogleAI(client=client, sleep=wait, clock=lambda now=now: now[0], paced=paced)
        for _ in range(16):
            ai.generate("rules", "prompt", Reply)
        assert waits == expected
