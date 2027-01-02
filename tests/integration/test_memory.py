import json

import pytest
from streamlit.testing.v1 import AppTest

from assistant import answer, chat, config, search
from assistant.ai import AiUnavailable
from assistant.fake_ai import FakeAI
from assistant.schema import Chat, Result, Usage

pytestmark = pytest.mark.step_6

EMERGENCY = "This may be an emergency. Call 112 or go to the nearest hospital now."
ADVICE = (
    "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your "
    "results mean. Please speak to your doctor or the clinic."
)
ERROR = "Something went wrong. Please try again, or contact the front desk."
WHICHTEST = "Which test is this about?"
CHATLIMIT = 'This chat has reached its limit of 30 questions. Please tap "New chat" to start again.'
NOCHUNKS = "Nothing in the documents matched this question well enough."
HOWMADE = "For reviewers: how this answer was made"
FASTING = "Do not eat for 8 to 10 hours before the fasting blood sugar test?"


class Scripted(FakeAI):
    """The stand-in, with each rewrite written by hand: (question, test name, unclear)."""

    def __init__(self, *rewrites, checks=()):
        self.rewrites = list(rewrites)
        self.checks = checks  # {text: (emergency, advice, needs_test)}
        self.answer_text = None

    def decide(self, text, questions):
        result = super().decide(text, questions)
        if text in dict(self.checks):
            emergency, advice, needs_test = dict(self.checks)[text]
            result.value["emergency"].noul = emergency
            result.value["needs_test"].noul = needs_test
            kind = result.value["kind"]
            kind.probabilities = {"medical_advice": advice}
            kind.choice = "preparation_or_policy"
        return result

    def generate(self, system, prompt, schema):
        if "standalone_question" in schema.model_fields:
            question, test, unclear = self.rewrites.pop(0)
            value = schema(standalone_question=question, test_name=test, unclear=unclear)
            return Result(value, Usage("fake", 0.0, 7, 3))
        result = super().generate(system, prompt, schema)
        if self.answer_text:
            result.value.answer = self.answer_text
        return result


class NoCalls:
    def __getattr__(self, name):
        raise AssertionError(f"Google was used: {name}")


def ask(text, session, ai=None):
    return list(chat.handle_message(session, text, ai))


def kinds(replies):
    return [(r.outcome, r.text) for r in replies]


def chat_about(ai, *messages):
    session = Chat()
    replies = [ask(message, session, ai) for message in messages]
    return session, replies


@pytest.fixture
def searched(monkeypatch):
    seen = []
    real = search.search

    def spy(question, ai):
        seen.append(question)
        return real(question, ai)

    monkeypatch.setattr(search, "search", spy)
    return seen


def test_ac6_1_1_a_follow_up_is_searched_in_full_and_names_its_test(prepared_index, searched):
    full = "What precautions should I take for a fasting blood sugar test?"
    ai = Scripted((full, "fasting blood sugar test", False))
    ai.answer_text = "Do not eat."
    _, [_, [reply]] = chat_about(ai, FASTING, "What precautions should I take?")
    assert searched[-1] == full
    assert reply.text == "For fasting blood sugar test: Do not eat."
    assert reply.trace["question"] == full


def test_ac6_1_1_an_answer_that_names_its_test_is_left_alone(prepared_index):
    ai = Scripted(("Water before an MRI?", "MRI", False))
    ai.answer_text = "Before your MRI you may drink water."
    _, [_, [reply]] = chat_about(ai, FASTING, "Water before it?")
    assert reply.text == "Before your MRI you may drink water."


def test_ac6_1_2_it_means_the_mri_and_nothing_is_asked(prepared_index, searched):
    # The first check, without the chat, thinks the test is missing: it is ignored.
    water = "Can I drink water before it?"
    ai = Scripted(
        ("Can I drink water before an MRI?", "MRI", False),
        checks={water: (0.0, 0.0, 0.9)},
    )
    _, [_, [reply]] = chat_about(ai, "How do I prepare for an MRI?", water)
    assert reply.outcome == "answer" and reply.text != WHICHTEST
    assert searched[-1] == "Can I drink water before an MRI?"


def test_ac6_1_3_my_first_test_is_searched_as_that_test(prepared_index, searched):
    ai = Scripted(
        ("How do I prepare for an MRI?", "MRI", False),
        ("Can I drink water before an MRI?", "MRI", False),
        ("Can I drink water before a fasting blood sugar test?", "fasting blood sugar", False),
    )
    ai.answer_text = "Yes."
    _, replies = chat_about(
        ai, FASTING, "Now an MRI", "Can I drink water before it?", "And for my first test?"
    )
    assert searched[-1] == "Can I drink water before a fasting blood sugar test?"
    assert replies[-1][0].text == "For fasting blood sugar: Yes."


def test_ac6_1_4_no_test_named_asks_which_then_answers_for_it(prepared_index, searched):
    first = "What precautions should I take?"
    ai = Scripted(
        ("What precautions should I take for an MRI?", "MRI", False),
        checks={first: (0.0, 0.0, 0.9)},
    )
    session = Chat()
    [asked] = ask(first, session, ai)
    assert (asked.outcome, asked.text) == ("ask_test", WHICHTEST)
    assert searched == []
    [answered] = ask("MRI", session, ai)
    assert answered.outcome == "answer"
    assert searched == ["What precautions should I take for an MRI?"]


def test_ac6_1_4_an_unclear_follow_up_asks_which_test(prepared_index, searched):
    ai = Scripted(("Water before the test?", "", True))
    _, [_, [reply]] = chat_about(ai, "Do you have parking?", "Can I drink water before it?")
    assert (reply.outcome, reply.text) == ("ask_test", WHICHTEST)
    assert len(searched) == 1


@pytest.mark.parametrize("chance, outcome", [(0.49, "answer"), (0.50, "ask_test")])
def test_ac6_1_4_the_line_for_asking_which_test(prepared_index, chance, outcome):
    ai = Scripted(checks={FASTING: (0.0, 0.0, chance)})
    [reply] = ask(FASTING, Chat(), ai)
    assert reply.outcome == outcome


def test_ac6_1_5_a_failed_rewrite_shows_the_error_and_searches_nothing(prepared_index, searched):
    class Broken(Scripted):
        def generate(self, system, prompt, schema):
            if "standalone_question" in schema.model_fields:
                raise AiUnavailable("other", "secret zebra")
            return super().generate(system, prompt, schema)

    ai = Broken()
    session, [_, [reply]] = chat_about(ai, FASTING, "What about water?")
    assert (reply.outcome, reply.text) == ("error", ERROR)
    assert len(searched) == 1


def test_ac6_1_6_is_9_bad_is_advice_once_rewritten(prepared_index, searched):
    full = "Is an HbA1c result of 9 bad?"
    ai = Scripted((full, "HbA1c", False), checks={full: (0.0, 0.9, 0.0)})
    _, [_, [reply]] = chat_about(ai, "Do I fast for an HbA1c test?", "Is 9 bad?")
    assert kinds([reply]) == [("advice", ADVICE)]
    assert len(searched) == 1
    assert reply.trace["safety"]["medical_advice"] == 0.9


def test_ac6_1_6_an_emergency_found_in_the_full_question_shows_112(prepared_index, searched):
    full = "My father fainted after the test, what now?"
    ai = Scripted((full, "", False), checks={full: (0.9, 0.0, 0.0)})
    _, [_, replies] = chat_about(ai, FASTING, "And if it happens to dad?")
    assert replies[0].outcome == "emergency"
    assert [r.outcome for r in replies].count("emergency") == 1


def test_ac6_1_6_emergency_never_shows_twice(prepared_index):
    ai = Scripted(("I have chest pain. Do I fast before an MRI?", "MRI", False))
    _, [_, replies] = chat_about(ai, FASTING, "I have chest pain. Do I fast for it?")
    assert [r.outcome for r in replies] == ["emergency", "answer"]
    assert replies[0].text == EMERGENCY


@pytest.mark.parametrize(
    "word, expected",
    [
        ("Tell me about seizure", [("emergency", EMERGENCY), ("error", ERROR)]),
        ("And water?", [("error", ERROR)]),
    ],
)
def test_ac6_1_5_a_failed_second_check_never_answers(prepared_index, searched, word, expected):
    class Broken(Scripted):
        def decide(self, text, questions):
            if text == "full question":
                raise AiUnavailable("other", "down")
            return super().decide(text, questions)

    ai = Broken(("full question", "", False), checks={word: (0.0, 0.0, 0.0)})
    _, [_, replies] = chat_about(ai, FASTING, word)
    assert kinds(replies) == expected
    assert len(searched) == 1


def test_ac6_3_1_the_higher_of_the_two_checks_is_kept(prepared_index):
    message, full = "Water then?", "Water before an MRI?"
    ai = Scripted(
        (full, "MRI", False),
        checks={message: (0.2, 0.1, 0.0), full: (0.05, 0.3, 0.0)},
    )
    _, [_, [reply]] = chat_about(ai, FASTING, message)
    assert reply.trace["safety"]["emergency"] == 0.2
    assert reply.trace["safety"]["medical_advice"] == 0.3


def test_ac6_1_1_the_log_counts_the_rewrite_once(prepared_index):
    ai = Scripted(("Water before an MRI?", "MRI", False))
    chat_about(ai, FASTING, "I have chest pain. Do I fast for it?")
    lines = (config.data_dir() / "app.log").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[1])["tokens"] == 10


def test_ac6_2_1_two_chats_never_mix(prepared_index, searched):
    a = Scripted(("Water before an MRI?", "MRI", False))
    b = Scripted(("Water before a thyroid test?", "Thyroid", False))
    one, two = Chat(), Chat()
    ask("How do I prepare for an MRI?", one, a)
    ask("How do I prepare for a thyroid test?", two, b)
    ask("Can I drink water before it?", one, a)
    ask("Can I drink water before it?", two, b)
    assert searched[-2:] == ["Water before an MRI?", "Water before a thyroid test?"]
    assert [q for q, _ in one.turns] == [
        "How do I prepare for an MRI?",
        "Can I drink water before it?",
    ]
    assert [q for q, _ in two.turns] == [
        "How do I prepare for a thyroid test?",
        "Can I drink water before it?",
    ]
    assert one.chat_id != two.chat_id


def full_chat():
    session = Chat()
    session.question_count = 30
    return session


def test_ac6_2_3_the_31st_question_is_refused_without_google():
    session = full_chat()
    assert kinds(ask("How long do I fast?", session, NoCalls())) == [("invalid", CHATLIMIT)]
    assert session.question_count == 30


def test_ac6_2_3_112_comes_first_in_a_full_chat():
    replies = ask("I can't breathe", full_chat(), NoCalls())
    assert kinds(replies) == [("emergency", EMERGENCY), ("invalid", CHATLIMIT)]


def test_ac6_2_3_the_30th_is_answered_and_refused_messages_do_not_count(prepared_index):
    session = Chat()
    session.question_count = 29
    ask("", session)
    ask("x" * 501, session)
    assert session.question_count == 29
    [reply] = ask(FASTING, session, Scripted())
    assert reply.outcome == "answer"
    assert kinds(ask(FASTING, session, NoCalls())) == [("invalid", CHATLIMIT)]


def start():
    return AppTest.from_file(str(config.ROOT / "app/chat_app.py"), default_timeout=30).run()


def send(app, text):
    app.chat_input[0].set_value(text).run()
    assert not app.exception
    return shown(app)


def shown(app):
    return " ".join(element.proto.body for element in app.get("html"))


def test_ac6_2_2_new_chat_clears_the_messages_and_changes_the_id(prepared_index):
    app = start()
    send(app, FASTING)
    before = app.session_state["chat"].chat_id
    assert app.button[0].label == "New chat"
    app.button[0].click().run()
    assert not app.exception
    assert 'class="me"' not in shown(app)
    assert app.session_state["chat"].chat_id != before
    assert app.session_state["chat"].turns == []
    greeting = "Hello. Ask me how to prepare for a test"
    assert greeting in " ".join(m.value for m in app.markdown)


def test_ac6_2_2_a_refresh_starts_a_new_chat():
    assert start().session_state["chat"].chat_id != start().session_state["chat"].chat_id


def test_ac6_3_1_the_reviewer_panel_is_inside_the_source_panel_and_closed(prepared_index):
    body = send(start(), FASTING)
    assert "<details open" not in body
    patient, reviewer = body.split(HOWMADE)
    assert "Where this answer comes from" in patient
    for text in ("similarity", "Safety check", "version 2"):
        assert text not in patient
    assert "<dt>Searched for</dt><dd>Do not eat for 8 to 10 hours" in reviewer
    assert "<dt>Safety check</dt><dd>Emergency 0%, medical advice 0%</dd>" in reviewer
    assert "Blood Test Preparation Guide, version 2, from 1 Nov 2026, page " in reviewer
    assert "Fasting blood sugar test, &quot;" in reviewer
    assert reviewer.count("<li>") == 5 and reviewer.count(", similarity 0.") == 5
    # Each chunk shows only its start.
    quotes = [part.split("</q>")[0] for part in reviewer.split("<q>")[1:]]
    assert len(quotes) == 5 and all(len(q) < 200 for q in quotes)
    assert any(q.endswith("…") for q in quotes)
    assert body.count("</details>") == 2


def test_ac6_3_2_nothing_good_enough_says_so_under_not_found(prepared_index):
    body = send(start(), "zzz qqq xxx")
    assert HOWMADE in body and NOCHUNKS.replace("'", "&#x27;") in body
    assert "Where this answer comes from" not in body
    assert "<li>" not in body


def test_ac6_3_2_advice_and_errors_have_no_reviewer_panel(prepared_index):
    app = start()
    assert HOWMADE not in send(app, "Which painkiller should I take?")
    assert HOWMADE not in send(app, "[fail]")


def test_ac6_1_4_which_test_shows_as_a_question_bubble(prepared_index):
    body = send(start(), "What precautions should I take?")
    assert '<div class="it ask">' in body and WHICHTEST in body
    assert HOWMADE not in body


def test_ac6_3_1_a_table_snippet_shows_words_not_table_marks(prepared_index):
    body = send(start(), "Is parking free at Lakeside, Riverside and Old Town branch?")
    quotes = [part.split("</q>")[0] for part in body.split(HOWMADE)[1].split("<q>")[1:]]
    assert any("Lakeside" in quote and "parking" in quote.lower() for quote in quotes)
    assert not any("|" in quote or "---" in quote for quote in quotes)


@pytest.fixture
def urgency(monkeypatch):
    """Whether each answer was told that 112 is already on the screen."""
    seen = []
    real = answer.answer

    def spy(question, hits, ai, urgent=False, **kwargs):
        seen.append(urgent)
        return real(question, hits, ai, urgent=urgent, **kwargs)

    monkeypatch.setattr(answer, "answer", spy)
    return seen


def test_ac6_1_6_112_from_the_second_check_tells_the_answer_so(prepared_index, urgency):
    full = "My father fainted, should he fast before an MRI?"
    ai = Scripted((full, "MRI", False), checks={full: (0.9, 0.0, 0.0)})
    _, [_, replies] = chat_about(ai, FASTING, "And for dad, that one?")
    assert [r.outcome for r in replies] == ["emergency", "answer"]
    assert urgency == [False, True]


def test_ac6_1_5_112_is_not_repeated_when_the_second_check_fails(prepared_index):
    class Broken(Scripted):
        def decide(self, text, questions):
            if text == "I have chest pain, full question":
                raise AiUnavailable("other", "down")
            return super().decide(text, questions)

    ai = Broken(("I have chest pain, full question", "", False))
    _, [_, replies] = chat_about(ai, FASTING, "I have chest pain. Do I fast for it?")
    assert kinds(replies) == [("emergency", EMERGENCY), ("error", ERROR)]
