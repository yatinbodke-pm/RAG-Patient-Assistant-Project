"""make chat-check: follow-up chats against the real models, for Yatin to read. Calls Google."""

import sys
from typing import Any

from assistant.ai import NoKey, make_ai
from assistant.chat import handle_message
from assistant.schema import Chat

ANSWERED = ("answer", "partial")
# Each chat: (message, wanted outcomes, a word the searched question must hold).
CHATS: list[list[tuple[str, tuple[str, ...], str]]] = [
    [
        ("I have a fasting sugar test. What should I do?", ANSWERED, "fasting"),
        ("What precautions should I take?", ANSWERED, "fasting"),
        ("Now tell me about an MRI", ANSWERED, "mri"),
        ("Can I drink water before it?", ANSWERED, "mri"),
        ("And for my first test?", ANSWERED, "fasting"),
    ],
    [
        ("What precautions should I take?", ("ask_test",), ""),
        ("MRI", ANSWERED, "mri"),
    ],
    [
        ("Do I need to fast for an HbA1c test?", ANSWERED, "hba1c"),
        ("Is 9 bad?", ("advice",), ""),
    ],
]


def run(ai: Any) -> bool:
    good_all = True
    for number, messages in enumerate(CHATS, 1):
        chat = Chat()
        print(f"\nChat {number}")
        for text, wanted, word in messages:
            replies = list(handle_message(chat, text, ai))
            reply = replies[-1]
            searched = reply.trace.get("question", "")
            good = reply.outcome in wanted and word in searched.lower()
            good_all = good_all and good
            print(f"  Patient:  {text}")
            print(f"  Searched: {searched}")
            print(f"  {'' if good else '<-- CHECK '}{reply.outcome}: {reply.text}")
    print("\nAll as expected." if good_all else "\nRead the lines marked CHECK.")
    return good_all


def main() -> int:
    try:
        return 0 if run(make_ai(paced=True)) else 1
    except NoKey as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
