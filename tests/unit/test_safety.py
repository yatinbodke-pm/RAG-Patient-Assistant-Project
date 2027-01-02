from types import SimpleNamespace as NS

import pytest

from assistant import safety
from assistant.schema import Result, Usage

pytestmark = pytest.mark.step_5


class Model:
    """Stands in for Google's safety check with chances written by hand."""

    def __init__(self, emergency=0.0, advice=0.0, choice="preparation_or_policy", also=0.0):
        self.answers = {
            "emergency": NS(noul=emergency),
            "kind": NS(choice=choice, probabilities={"medical_advice": advice}),
            "also_asks": NS(noul=also),
            "needs_test": NS(noul=0.0),
        }
        self.asked = []

    def decide(self, text, questions):
        self.asked.append((text, questions))
        return Result(self.answers, Usage("stub", 0.1, 20, 4))


def test_ac5_1_1_one_call_asks_the_four_questions():
    model = Model()
    safety.check("Do I need to fast?", model)
    [(text, questions)] = model.asked
    assert text == "Do I need to fast?"
    assert {name: q["type"] for name, q in questions.items()} == {
        "emergency": "noul",
        "kind": "choice",
        "also_asks": "noul",
        "needs_test": "noul",
    }
    assert set(questions["kind"]["criteria"]) == {
        "preparation_or_policy",
        "medical_advice",
        "other",
    }


@pytest.mark.parametrize(("chance", "expected"), [(0.29, False), (0.30, True), (0.99, True)])
def test_ac5_1_2_emergency_from_30_percent(chance, expected):
    assert safety.check("x", Model(emergency=chance)).emergency is expected


@pytest.mark.parametrize(("chance", "expected"), [(0.49, False), (0.50, True)])
def test_ac5_1_1_advice_from_50_percent(chance, expected):
    assert safety.check("x", Model(advice=chance)).advice is expected


@pytest.mark.parametrize(("chance", "expected"), [(0.49, False), (0.50, True)])
def test_ac5_1_3_also_asks_from_50_percent(chance, expected):
    assert safety.check("x", Model(also=chance)).also_asks is expected


def test_ac5_1_5_the_check_is_told_that_taking_or_stopping_a_medicine_is_advice():
    model = Model()
    safety.check("x", model)
    [(_, questions)] = model.asked
    told = questions["kind"]["criteria"]["medical_advice"]
    for word in ("take, stop, skip or change", "medicine, tablet, syrup", "result"):
        assert word in told


@pytest.mark.parametrize(
    "text",
    [
        "I have CHEST PAIN",
        "I can't breathe",
        "I can’t breathe",
        "i cant breathe",
        "I cannot breathe",
        "he is not breathing",
        "I can not breathe",
        "she has difficulty breathing",
        "she is unconscious",
        "Dad fainted",
        "there is severe  bleeding",
        "a heart\nattack",
        "signs of a stroke",
        "he had a seizure",
        "thinking about suicide",
        "I feel suicidal",
        "took an overdose",
    ],
)
def test_ac5_2_3_the_word_list_spots_an_emergency(text):
    assert safety.has_emergency_word(text)


def test_ac5_2_3_an_ordinary_question_has_no_emergency_word():
    assert not safety.has_emergency_word("Do I need to fast before my heart test?")
