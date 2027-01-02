"""make exam and make exam-hidden: answer every exam question, mark it, save it. Calls Google."""

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from itertools import groupby
from pathlib import Path
from typing import Any

from assistant import answer, config, rewrite, safety, search, store
from assistant.ai import AiUnavailable, NoKey, make_ai
from assistant.chat import handle_message
from assistant.chunking import chunk_document
from assistant.documents import load_register
from assistant.prepare import content_hash
from assistant.reading import read_pdf
from assistant.schema import Chat, Reply
from exam import checks, questions, results
from exam.marker import CORRECT_STEPS, FAITHFUL_STEPS, NOT_SCORED, Marker

STALE = "The documents have changed since the search index was made. Run make prepare first."
DAILY_LIMIT = "Daily limit reached. Run the same command tomorrow to continue."
CONFIRM = ("release 2", "release 3")
NAME = r"[A-Za-z0-9][A-Za-z0-9-]{0,39}"
BAD_NAME = "Give the run a short name of letters, numbers and dashes, such as name=baseline."
MODES = ("search", "paste-all")
BAD_MODE = "The only other mode is mode=paste-all."
# What must be unchanged for a stopped run to be continued.
SAME = ("hidden", "mode", "settings", "documents", "prompts", "code")


class DailyLimit(Exception):
    pass


def _hash(*parts: str) -> str:
    return hashlib.sha256("\x00".join(parts).encode()).hexdigest()[:16]


def _documents() -> str:
    """From the words read and the register: reprinting a PDF changes the file, not its words."""
    register = config.DOCUMENTS / "register.toml"
    listed, _, _ = load_register(register)
    words = [repr(read_pdf(config.DOCUMENTS / f"{d.id}.pdf").sections) for d in listed]
    return _hash(register.read_text(encoding="utf-8"), *words)


def _git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=config.ROOT, capture_output=True, text=True)
    return done.stdout.strip()


def current_settings(hidden: bool, mode: str) -> dict[str, Any]:
    """Never a key: only config's own values and fingerprints."""
    values = {
        name: getattr(config, name)
        for name in dir(config)
        if name.isupper() and not isinstance(getattr(config, name), Path)
    }
    prompts = {
        "answer": answer.SYSTEM + answer.SHORTER + answer.URGENT + answer.BY_BRANCH,
        "rewrite": rewrite.SYSTEM,
        "safety": json.dumps(safety.QUESTIONS),
        "marker": "\n".join([*CORRECT_STEPS, *FAITHFUL_STEPS]),
    }
    code = sorted((config.ROOT / "src/assistant").glob("*.py"))
    found = {
        "hidden": hidden,
        "mode": mode,
        "exam_date": questions.EXAM_DATE.isoformat(),
        "settings": values,
        "documents": _documents(),
        "prompts": {name: _hash(text) for name, text in prompts.items()},
        "code": _hash(*(path.read_text(encoding="utf-8") for path in code)),
        "git_commit": _git("rev-parse", "HEAD"),
        "unsaved_changes": bool(_git("status", "--porcelain")),
    }
    return json.loads(json.dumps(found))  # as it will read back, so the two compare equal


def _not_ready(ai: Any) -> str:
    """Why the search index can't be used, or "". A stale one would mislead every comparison."""
    collection = store.get(store.open_client(), store.LIVE)
    if collection is None or collection.metadata["embed_model"] != ai.embed_model:
        return search.NOT_READY
    listed, _, _ = load_register(config.DOCUMENTS / "register.toml")
    now = Counter(
        content_hash(ai.embed_model, chunk)
        for d in listed
        for chunk in chunk_document(d, read_pdf(config.DOCUMENTS / f"{d.id}.pdf"))
    )
    return "" if Counter(store.hashes(collection)) == now else STALE


def _groups(hidden: bool) -> list[list[dict[str, str]]]:
    """Each practice question alone; the turns of a chat together, in order."""
    alone = questions._read_hidden() if hidden else questions.read("practice")
    groups = [[{**row, "chat_id": "", "turn": ""}] for row in alone]
    if not hidden:
        columns = [*questions.COLUMNS, "chat_id", "turn"]
        turns = questions.read_csv(questions.folder() / "chats.csv", columns)
        turns = sorted(
            (t for t in turns if t["status"] == "approved"),
            key=lambda t: (t["chat_id"], int(t["turn"])),
        )
        groups += [list(found) for _, found in groupby(turns, key=lambda t: t["chat_id"])]
    return groups


def _folder(name: str, settings: dict[str, Any], say: Callable[[str], None]) -> Path:
    """The unfinished run of this name when nothing has changed, else a new one."""
    earlier = [
        run
        for run in results.all_runs()
        if re.fullmatch(rf"\d{{4}}-\d\d-\d\d-\d{{6}}-{name}", run.name)
    ]
    if earlier:
        try:
            old = results.read_settings(earlier[-1])
            results.read_rows(earlier[-1])
        except questions.BadFile as error:
            say(f"{error} Starting a new run.")
        else:
            changed = [key for key in SAME if old.get(key) != settings[key]]
            if old.get("finished"):
                say(f"The last run named {name} is already finished. Starting a new one.")
            elif changed:
                say(f"Starting a new run, because these changed: {', '.join(changed)}.")
            else:
                say(f"Continuing {earlier[-1].name}.")
                return earlier[-1]
    folder = results.new_run(name)
    created = datetime.now().isoformat(timespec="seconds")
    results.write_settings(
        folder, {**settings, "name": name, "created": created, "finished": False}
    )
    return folder


def _failed(row: dict[str, str]) -> bool:
    return "error" in row["actual_outcome"].split("+")


def _mark(row: dict[str, str], ai: Any, marker: Any) -> bool:
    """Sends an unmarked answer to the AI marker. False when there is nothing to send."""
    replies = json.loads(row["replies"])
    given = [(text, notes) for kind, text, notes in replies if kind in checks.ANSWERED]
    if not given or row["correct_score"]:
        return False
    chunks = json.loads(row["retrieved_chunks"])
    close = json.loads(row["similarities"])
    # Headed as the answer model saw them: which document, branch and section each is from.
    passages = [
        f"{c['title']}: {c['chapter']} > {c['section']}\n{c['text']}"
        for c, s in zip(chunks, close, strict=True)
        if s >= ai.min_similarity
    ]
    expected = row["expected_answer"]
    try:
        row.update(
            marker.score(
                row["rewritten_question"] or row["question"],
                "\n".join(line for text, notes in given for line in [text, *notes]),
                questions.WORDS.get(expected, expected),
                passages,
            )
        )
    except AiUnavailable as error:
        raise DailyLimit from error
    return True


def _remember(chat: Chat, row: dict[str, str]) -> None:
    """Puts a saved turn back into the chat, as handle_message would have left it."""
    replies = [Reply(kind, text, notes) for kind, text, notes in json.loads(row["replies"])]
    chat.turns.append((row["question"].strip(), replies))
    chat.question_count += 1


def run(
    name: str,
    ai: Any,
    marker: Any,
    hidden: bool = False,
    say: Callable[[str], None] = print,
    mode: str = "search",
) -> int:
    """0 when every question has its answer. Saved after every step, so it can stop anywhere."""
    if not re.fullmatch(NAME, name):
        say(BAD_NAME)
        return 1
    if mode not in MODES:
        say(BAD_MODE)
        return 1
    before = os.environ.get("APP_TODAY")
    os.environ["APP_TODAY"] = questions.EXAM_DATE.isoformat()
    try:
        return _run(name, ai, marker, hidden, say, mode)
    except DailyLimit:
        say(DAILY_LIMIT)
        return 1
    except questions.BadFile as error:
        say(str(error))
        return 1
    finally:
        if before is None:
            del os.environ["APP_TODAY"]
        else:
            os.environ["APP_TODAY"] = before


def _run(
    name: str, ai: Any, marker: Any, hidden: bool, say: Callable[[str], None], mode: str
) -> int:
    if why := _not_ready(ai):
        say(why)
        return 1
    groups = _groups(hidden)
    total = sum(len(group) for group in groups)
    if not total:
        say("There are no approved questions to run.")
        return 1
    folder = _folder(name, current_settings(hidden, mode), say)
    done = {row["id"]: row for row in results.read_rows(folder)}
    order = [item["id"] for group in groups for item in group]

    def save() -> None:
        results.write_rows(folder, [done[key] for key in order if key in done])

    number = 0
    for group in groups:
        chat, again = Chat(), False
        for index, item in enumerate(group):
            number += 1
            old = done.get(item["id"])
            if not again and old and not _failed(old) and old["question"] == item["question"]:
                _remember(chat, old)
                if _mark(old, ai, marker):
                    save()
                continue
            if not again:
                # Later turns of this chat were answered with other memory: they go too.
                again = True
                for later in group[index + 1 :]:
                    done.pop(later["id"], None)
            say(f"Question {number} of {total}…")
            paste_all = mode == "paste-all"
            replies = list(handle_message(chat, item["question"], ai, paste_all))
            if any("daily_limit" in str(r.trace.get("error", "")) for r in replies):
                done.pop(item["id"], None)
                save()
                raise DailyLimit
            row = dict.fromkeys(results.COLUMNS, "")
            row.update(item)
            row.update(checks.mark(item, replies, paste_all))
            row["tries"] = str(int(old["tries"] or 0) + 1 if old else 1)
            done[item["id"]] = row
            save()
            if _mark(row, ai, marker):
                save()

    found = [done[key] for key in order]
    errors = sum(_failed(row) for row in found)
    finished = all(not _failed(r) or int(r["tries"]) >= config.ROW_TRIES for r in found)
    results.write_settings(folder, {**results.read_settings(folder), "finished": finished})
    unscored = sum(NOT_SCORED in (r["correct_score"], r["faithful_score"]) for r in found)
    if unscored:
        say(f"Answers not scored by the AI marker: {unscored}.")
    if errors:
        ended = "1 answer" if errors == 1 else f"{errors} answers"
        say(f"{ended} ended in an error.")
    if not finished:
        say("Run the same command again to retry. The run shows on the screen once it is done.")
        return 1
    say(f"Done: {total} answers in {folder.name}. Judge them with make exam-screen.")
    return 0


def main(args: list[str] | None = None) -> int:
    hidden = (sys.argv[1:] if args is None else args) == ["hidden"]
    name = os.environ.get("name", "").strip()
    if hidden:
        typed = input('This uses the hidden questions. Type "release 2" or "release 3": ').strip()
        if typed not in CONFIRM:
            print("Not started. The hidden questions were not opened.")
            return 1
        name = name or typed.replace(" ", "-")
    if not re.fullmatch(NAME, name):
        print(BAD_NAME)
        return 1
    mode = os.environ.get("mode", "").strip() or "search"
    if mode not in MODES:
        print(BAD_MODE)
        return 1
    try:
        ai = make_ai(paced=True)
        marker = Marker()
    except NoKey as error:
        print(error)
        return 1
    # The hidden test is always the real app.
    return run(name, ai, marker, hidden=hidden, mode="search" if hidden else mode)


if __name__ == "__main__":
    sys.exit(main())
