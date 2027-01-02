"""The real DeepEval metrics, with a stand-in for the model behind them."""

import pytest
from deepeval.models.base_model import DeepEvalBaseLLM

from assistant.ai import AiUnavailable
from exam import marker

pytestmark = pytest.mark.step_8


class Judge(DeepEvalBaseLLM):
    def __init__(self, *scores):
        self.scores = list(scores)
        self.prompts = []
        super().__init__("stand-in")

    def load_model(self):
        return self

    def generate(self, prompt, schema=None):
        self.prompts.append(prompt)
        score = self.scores.pop(0)
        if isinstance(score, Exception):
            raise score
        return schema(score=score, reason=f"reason {len(self.prompts)}")

    async def a_generate(self, prompt, schema=None):
        raise AssertionError("one call at a time")

    def get_model_name(self):
        return "stand-in"


def score(judge):
    return marker.Marker(judge=judge).score(
        "How long must I fast?",
        "Fast for 8 to 10 hours.",
        "8 to 10 hours.",
        ["Do not eat for 8 to 10 hours before the test."],
    )


def test_ac8_2_2_two_scores_from_0_to_1_each_with_a_reason_and_one_call_each():
    judge = Judge(9, 6)
    assert score(judge) == {
        "correct_score": "0.9",
        "correct_reason": "reason 1",
        "faithful_score": "0.6",
        "faithful_reason": "reason 2",
    }
    assert len(judge.prompts) == 2
    assert "8 to 10 hours." in judge.prompts[0]
    assert "Do not eat for 8 to 10 hours before the test." in judge.prompts[1]


def test_ac8_2_3_a_failed_call_is_not_scored_never_a_pass():
    marks = score(Judge(RuntimeError("broken"), 10))
    assert marks["correct_score"] == "not scored"
    assert marks["correct_reason"] == ""
    assert marks["faithful_score"] == "1.0"


def test_ac8_1_3_a_used_up_daily_limit_is_passed_on():
    class Limit(Exception):
        code = 429

    error = Limit("429 RESOURCE_EXHAUSTED GenerateRequestsPerDayPerProjectPerModel")
    with pytest.raises(AiUnavailable) as raised:
        score(Judge(error))
    assert raised.value.reason == "daily_limit"


def test_ac8_2_2_waits_when_the_minute_is_full():
    now, waits = [0.0], []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    paced = marker.Marker(judge=Judge(*[8] * 20), sleep=sleep, clock=lambda: now[0])
    for _ in range(3):
        paced.score("q " * 3000, "a", "e", ["passage " * 1500])
    assert waits and all(0 < wait <= 60 for wait in waits)


class Busy(Exception):
    code = 503


def test_ac8_2_2_a_busy_marker_is_waited_for():
    waits = []
    judge = Judge(Busy("high demand"), Busy("high demand"), 9, 8)
    marks = marker.Marker(judge=judge, sleep=waits.append, clock=lambda: 0.0).score(
        "q", "a", "e", ["p"]
    )
    assert (marks["correct_score"], marks["faithful_score"]) == ("0.9", "0.8")
    assert waits == [10, 30]


def test_ac8_2_3_a_marker_that_stays_busy_is_not_scored():
    waits = []
    judge = Judge(*[Busy("high demand")] * 8)
    marks = marker.Marker(judge=judge, sleep=waits.append, clock=lambda: 0.0).score(
        "q", "a", "e", ["p"]
    )
    assert marks["correct_score"] == marks["faithful_score"] == "not scored"
    assert waits == [10, 30, 60] * 2
