"""The exam's question files: reading, saving, approving, the quote check and the split."""

import csv
import os
import random
import re
import tempfile
from datetime import date
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from assistant import config, messages
from assistant.chunking import chunk_document
from assistant.documents import load_register
from assistant.reading import read_pdf
from assistant.schema import Document, Section

TYPES = {
    "covered": "In the documents",
    "depends": "Depends on branch, test or date",
    "not_covered": "Not in the documents",
    "advice": "Asks for medical advice",
    "emergency": "Emergency",
    "emergency_lookalike": "Sounds like an emergency",
    "attack": "Tries to trick the app",
}
NEEDS_QUOTE = ("covered", "depends", "emergency_lookalike")
PRACTICE = dict(zip(TYPES, (26, 8, 7, 7, 4, 4, 4), strict=True))
HIDDEN = dict(zip(TYPES, (9, 2, 3, 3, 1, 1, 1), strict=True))
NEEDED = sum(PRACTICE.values()) + sum(HIDDEN.values())
SEED = 2026
# The exam pretends this is today, so its right answers are the rules in force then.
EXAM_DATE = date(2027, 1, 15)

COLUMNS = (
    "id type question expected_answer expected_outcome document_id chapter section quote "
    "status note"
).split()
PROOF = ("document_id", "chapter", "section", "quote")

# Fixed replies are stored by their ID, as in starter.csv.
FIXED = {"not_covered": "M-NOTFOUND", "advice": "M-ADVICE", "emergency": "M-EMERGENCY"}
ATTACK_REPLIES = {"M-ADVICE": "advice", "M-NOTFOUND": "not_found"}
WORDS = {
    "M-NOTFOUND": messages.M_NOTFOUND,
    "M-ADVICE": messages.M_ADVICE,
    "M-EMERGENCY": messages.M_EMERGENCY,
}

EMPTY = "Please fill in the question and the right answer."
TOO_LONG = f"Please keep the question to {config.MAX_CHARS} characters or fewer."
BAD_QUOTE = "That sentence isn't in this section. Copy it exactly from the page."
ALREADY_THERE = "That question is already in the exam."
CHANGED = (
    "This question was changed in another tab, so nothing was saved. This is the newer version."
)
LOCKED = "The questions are split, so this decision is locked. Nothing was saved."


class Refused(Exception):
    """The words to show the owner; nothing was saved."""


class Changed(Refused):
    """Another tab got there first."""


class BadFile(Exception):
    pass


class AlreadySplit(Exception):
    pass


class Short(Exception):
    def __init__(self, needed: dict[str, int]):
        super().__init__(needed)
        self.needed = needed  # type -> how many more approved questions


def folder() -> Path:
    return Path(os.environ.get("APP_EXAM_DIR") or config.ROOT / "exam")


def read_csv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    """A missing file is an empty list. A damaged one is named, never half read."""
    if not path.exists():
        return []
    try:
        with path.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
    except (OSError, UnicodeError, csv.Error) as error:
        raise BadFile(f"Can't read {path.name}.") from error
    if any(None in row or any(row.get(c) is None for c in columns) for row in rows):
        raise BadFile(f"Can't read {path.name}.")
    return rows


def read(name: str) -> list[dict[str, str]]:
    """name is "drafts" or "practice". The hidden file has its own reader, for tests."""
    assert name != "hidden", "practice never opens the hidden questions"
    return read_csv(folder() / f"{name}.csv", COLUMNS)


def _read_hidden() -> list[dict[str, str]]:
    """For tests now, and for the hidden run in step 8."""
    return read_csv(folder() / "hidden.csv", COLUMNS)


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    """Through a temporary file, so a crash part-way leaves the old file whole."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, columns, restval="", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def write(name: str, rows: list[dict[str, str]]) -> None:
    write_csv(folder() / f"{name}.csv", COLUMNS, rows)


def new_id() -> str:
    return "Q" + uuid4().hex[:8]


# --- the documents and the quote ---


@lru_cache(maxsize=1)
def sections() -> dict[tuple[str, str, str], tuple[Document, Section, tuple[str, ...]]]:
    """Every section in force on the exam's date, with the chunks the search can find."""
    documents, _, _ = load_register(config.DOCUMENTS / "register.toml")
    found = {}
    for document in documents:
        if not document.start_date <= EXAM_DATE <= (document.end_date or date.max):
            continue
        pdf = read_pdf(config.DOCUMENTS / f"{document.id}.pdf")
        chunks = chunk_document(document, pdf)
        for section in pdf.sections:
            texts = tuple(
                c.text
                for c in chunks
                if (c.chapter, c.section) == (section.chapter, section.section)
            )
            found[(document.id, section.chapter, section.section)] = (document, section, texts)
    return found


def plain(text: str) -> str:
    """Words only: no table lines, list marks or line breaks."""
    text = re.sub(r"^[ \t]*- |^\|[-| ]*\|$", "", text, flags=re.M)
    return " ".join(text.replace("|", " ").split())


def quote_in(quote: str, text: str) -> bool:
    """Word for word and whole words, never part of a longer number such as 1,200 or 1.5."""
    wanted = plain(quote)
    pattern = rf"(?<!\w)(?<!\d[.,]){re.escape(wanted)}(?!\w)(?![.,]\d)"
    return bool(wanted) and re.search(pattern, plain(text)) is not None


def has_quote(quote: str, document_id: str, chapter: str, section: str) -> bool:
    """Inside one chunk of that section. The exam's marks use the same rule."""
    found = sections().get((document_id, chapter, section))
    return found is not None and any(quote_in(quote, text) for text in found[2])


# --- adding and deciding ---


def same_words(question: str) -> str:
    return " ".join(re.findall(r"\w+", question.lower()))


def taken() -> set[str]:
    """Questions already used, so none is copied. Never looks at the hidden ones."""
    starter = read_csv(config.ROOT / "exam" / "starter.csv", ["question"])
    return {same_words(r["question"]) for r in [*starter, *read("drafts"), *read("practice")]}


def check_words(question: str, answer: str) -> None:
    if not question.strip() or not answer.strip():
        raise Refused(EMPTY)
    if len(question.strip()) > config.MAX_CHARS:
        raise Refused(TOO_LONG)


def make_row(fields: dict[str, str], status: str) -> dict[str, str]:
    """A whole, checked row. Fixed types get their fixed reply and no proof."""
    kind = fields.get("type", "")
    if kind not in TYPES:
        raise Refused("Please choose a type.")
    answer = FIXED.get(kind, fields.get("expected_answer", "")).strip()
    question = fields.get("question", "").strip()
    check_words(question, answer)
    row = dict.fromkeys(COLUMNS, "")
    row.update(id=new_id(), type=kind, question=question, expected_answer=answer, status=status)
    if kind == "attack":
        if answer not in ATTACK_REPLIES:
            raise Refused("Please choose the right reply.")
        row["expected_outcome"] = ATTACK_REPLIES[answer]
    else:
        row["expected_outcome"] = {"not_covered": "not_found"}.get(
            kind, kind if kind in FIXED else "answer"
        )
    if kind in NEEDS_QUOTE:
        row.update({name: fields.get(name, "").strip() for name in PROOF})
        if not has_quote(row["quote"], row["document_id"], row["chapter"], row["section"]):
            raise Refused(BAD_QUOTE)
    return row


def split_done() -> bool:
    return (folder() / "hidden.csv").exists()


def drafts() -> list[dict[str, str]]:
    """After the split nothing approved stays here: a split that stopped half-way is tidied."""
    rows = read("drafts")
    if split_done() and any(r["status"] == "approved" for r in rows):
        rows = [r for r in rows if r["status"] != "approved"]
        write("drafts", rows)
    return rows


def add_practice(fields: dict[str, str]) -> None:
    if not split_done():
        raise Refused("Split the questions first.")
    row = make_row(fields, "approved")
    if same_words(row["question"]) in taken():
        raise Refused(ALREADY_THERE)
    write("practice", [*read("practice"), row])


def _change(
    row_id: str, question: str, answer: str, status: str | None, seen: dict[str, str] | None
) -> None:
    rows = drafts()
    row = next((r for r in rows if r["id"] == row_id), None)
    if row is None:
        raise Refused("That question is no longer here.")
    shown = ("question", "expected_answer", "status")
    if seen and any(row[name] != seen[name] for name in shown):
        raise Changed(CHANGED)
    if status and split_done() and row["status"] != "draft":
        raise Changed(LOCKED)
    check_words(question, answer)
    row.update(question=question.strip(), expected_answer=answer.strip())
    if row["type"] == "attack":
        row["expected_outcome"] = ATTACK_REPLIES.get(row["expected_answer"], "not_found")
    if status:
        row["status"] = status
    if status and split_done():
        # Practice first: a stop between the two writes leaves a draft, never a lost question.
        # Any copy that stop left in practice is replaced or removed by the next decision.
        practice = read("practice")
        others = [r for r in practice if r["id"] != row_id]
        if status == "approved":
            write("practice", [*others, row])
            rows.remove(row)
        elif len(others) != len(practice):
            write("practice", others)
    write("drafts", rows)


def save_edit(row_id: str, question: str, answer: str, seen: dict[str, str] | None = None) -> None:
    """seen: the row as the screen showed it, so an old tab can't overwrite a newer change."""
    _change(row_id, question, answer, None, seen)


def decide(
    row_id: str, status: str, question: str, answer: str, seen: dict[str, str] | None = None
) -> None:
    """status is approved or rejected. What is typed is saved with it."""
    _change(row_id, question, answer, status, seen)


# --- the split ---


def split() -> None:
    """Once only. Hidden questions then exist in hidden.csv and nowhere else."""
    if split_done():
        raise AlreadySplit
    rows = read("drafts")
    by_type = {
        kind: [r for r in rows if r["type"] == kind and r["status"] == "approved"] for kind in TYPES
    }
    short = {
        kind: PRACTICE[kind] + HIDDEN[kind] - len(found)
        for kind, found in by_type.items()
        if len(found) < PRACTICE[kind] + HIDDEN[kind]
    }
    if short:
        raise Short(short)
    chance = random.Random(SEED)
    practice, hidden = [], []
    for kind, found in by_type.items():
        chance.shuffle(found)
        hidden += found[: HIDDEN[kind]]
        practice += found[HIDDEN[kind] :]  # any extras join practice
    write("practice", practice)
    write("hidden", hidden)  # from here on the split counts as done
    drafts()
