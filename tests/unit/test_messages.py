"""Expected texts, copied from the project's fixed messages table."""

import pytest

from assistant import messages

pytestmark = pytest.mark.step_1

EXPECTED = {
    "M_NOTICE": "Demo with made-up data. Please don't enter personal details.",
    "M_NOTFOUND": "I couldn't find this in our clinic documents. Please contact the front desk.",
    "M_ADVICE": "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your results mean. Please speak to your doctor or the clinic.",
    "M_EMERGENCY": "This may be an emergency. Call 112 or go to the nearest hospital now.",
    "M_ERROR": "Something went wrong. Please try again, or contact the front desk.",
    "M_EMPTY": "Please type a question.",
    "M_TOOLONG": "Please keep your question to 500 characters or fewer.",
    "M_CHATLIMIT": 'This chat has reached its limit of 30 questions. Please tap "New chat" to start again.',
    "M_WHICHTEST": "Which test is this about?",
    "M_WHICHBRANCH": "Which branch are you visiting? We have: {branches}.",
    "M_PARTIAL": "The answer above covers only part of your question. I couldn't find anything in our clinic documents about "
    "{missing}. Please contact the front desk for that.",
    "M_LOADING": "Looking in our clinic documents…",
    "M_NOCHUNKS": "Nothing in the documents matched this question well enough.",
    "M_WHERE": "Where this answer comes from",
    "M_HOWMADE": "For reviewers: how this answer was made",
    "M_GREETING": "Hello. Ask me how to prepare for a test, or about our clinic's rules.",
    "M_THANKS": "Thanks for your feedback.",
}


def test_every_fixed_message_matches_the_table():
    actual = {n: v for n, v in vars(messages).items() if n.startswith("M_")}
    assert actual == EXPECTED
