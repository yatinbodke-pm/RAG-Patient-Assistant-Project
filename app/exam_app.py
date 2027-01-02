"""The private exam screen: approve the questions, judge each run's answers and read the
scorecard. Only for the owner: it listens on this computer only and is never shared."""

import html
import json
import re
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import streamlit as st

from assistant import ai, config
from exam import checks, compare, draft, questions, results, scorecard

st.set_page_config(page_title="Exam: Health Farm Diagnostics", page_icon="📝", layout="wide")

# HTML tags here are our own. Anything from a file, a document or the model goes through
# html.escape or plain_label first, so it can only ever show as plain words.
STYLE = """<style>
.block-container {padding: 3.5rem 2rem 2rem}
[data-testid="stProgressBarTrack"] {background-color: #DDE3E8}
[data-testid="stProgressBarTrack"] > div {background-color: #0B7285}
.kind {font-size: 14px; color: #52606D; margin: 0}
.title {font-size: 20px; font-weight: 700; margin: 0}
.page h2 {font-size: 20px; margin: 4px 0 12px; padding: 0}
.page h2 a {display: none}
.page p, .page li {max-width: 65ch}
.page table, .counts table {border-collapse: collapse; margin: 0 0 12px}
.page th, .page td, .counts th, .counts td {border: 1px solid #DDE3E8; padding: 6px 12px;
                                             text-align: left}
.counts td {overflow-wrap: anywhere}
.page .starts {font-size: 14px; color: #52606D}
.score {width: 100%; border-collapse: collapse; background: #FFFFFF; margin: 0 0 16px;
        font-variant-numeric: tabular-nums}
.score th, .score td {border: 1px solid #DDE3E8; padding: 10px 12px; text-align: left;
                      vertical-align: top}
.score th {font-size: 14px; color: #52606D; font-weight: 600}
.score th:first-child {width: 52%}
.score b {display: block}
.score small {display: block; font-size: 14px; color: #52606D}
.status {white-space: nowrap; color: #52606D; font-size: 14px}
.status.met {color: #0A6173; font-weight: 600}
.status.missed {color: #1F2933; font-weight: 700; background: #FFF8E1; border: 1px solid #B08800;
                border-radius: 12px; padding: 0 8px}
@media (max-width: 640px) {
  .score thead {position: absolute; width: 1px; height: 1px; overflow: hidden;
                clip-path: inset(50%)}
  .score tr, .score td {display: block; width: 100%}
  .score tr {border: 1px solid #DDE3E8; margin: 0 0 8px}
  .score td {border: 0; padding: 4px 12px}
  .score td[data-label]::before {content: attr(data-label) ": "; color: #52606D}
}
mark {background: #D9EEF2; color: inherit; padding: 2px 0; box-shadow: 0 2px 0 #0B7285}
.st-key-page, .st-key-list, .st-key-found {background: #FFFFFF}
.answer {white-space: pre-wrap; margin: 0}
.tag {display: inline-block; font-size: 14px; background: #EEF2F5; border-radius: 12px;
      padding: 2px 10px; margin: 0}
.st-key-list button {justify-content: flex-start; text-align: left; min-height: 44px}
.st-key-list button > div {width: 100%; justify-content: flex-start}
.st-key-list button p {text-align: left}
/* The icon is silent to a screen reader, so the status is also written where only it reads. */
.st-key-list button p::after {position: absolute; width: 1px; height: 1px; overflow: hidden;
                              clip-path: inset(50%); white-space: nowrap}
[class*="st-key-item_approved_"] button p::after {content: ", approved"}
[class*="st-key-item_rejected_"] button p::after {content: ", rejected"}
[class*="st-key-item_draft_"] button p::after {content: ", to review"}
[class*="st-key-item_pass_"] button p::after {content: ", pass"}
[class*="st-key-item_fail_"] button p::after {content: ", fail"}
[class*="st-key-item_todo_"] button p::after {content: ", to judge"}
[class*="st-key-item_"][class*="_now_"] button {background: #D9EEF2; font-weight: 600}
button[kind^="primary"], button[kind^="secondary"] {min-height: 44px; border-radius: 22px}
</style>"""

FIXED_PAGE = "This type is answered with a fixed message, so there is no page to check."
NOT_SAVED = "Couldn't save. Your last change was not stored."
TABS = ("Approve", "Judge", "Scorecard")
MARKER = r"^\s*(-|\w+\.) "  # what starts a list line
MYSELF, BY_AI = "Type it myself", "Let the AI draft"
ICONS = {"approved": "check", "rejected": "close", "draft": "radio_button_unchecked"}
FAULTS = {
    "daily_limit": "today's free limit is used up. Try tomorrow, or type the question yourself.",
    "minute_limit": "too many requests this minute. Wait a minute and try again.",
    "other": "the AI isn't available. Try again, or type the question yourself.",
}

state = st.session_state
state.setdefault("current", None)
state.setdefault("listed", False)
state.setdefault("adding", False)
state.setdefault("notes", [])  # (kind, words) to show once
state.setdefault("tab", TABS[0])
state.setdefault("run", None)  # the chosen run's folder name
state.setdefault("answer", None)  # the chosen answer's id
state.setdefault("judge_listed", False)
state.setdefault("remarks", {})  # notes typed but not yet saved, by run and answer
# Streamlit forgets a box that isn't drawn; writing its value back keeps the typing.
for name in ("new_question", "new_answer", "new_quote", "new_place", "new_reply"):
    if name in state:
        state[name] = state[name]


def note(words: str, kind: str = "info") -> None:
    state.notes.append((kind, words))


def show_notes() -> None:
    for kind, words in state.notes:
        getattr(st, kind)(words)
    state.notes = []


def plain_label(text: str) -> str:
    """Labels and headings read Markdown: every mark is escaped, so the words show as typed.
    An unseen space stops web and email addresses turning into links."""
    text = re.sub(r"(?i)(?<=www)(?=\.)|(?<=:)(?=//)|(?=@)", "\u200b", text)
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~:$])", r"\\\1", text)


def ordered(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    kinds = list(questions.TYPES)
    return sorted(rows, key=lambda r: kinds.index(r["type"]) if r["type"] in kinds else len(kinds))


def shown_answer(row: dict[str, str]) -> str:
    return questions.WORDS.get(row["expected_answer"], row["expected_answer"])


def box(name: str, row_id: str) -> str:
    """The key of one typing box."""
    return f"{name}_{row_id}_{state.get(f'version_{row_id}', 0)}"


def typed(row: dict[str, str]) -> tuple[str, str]:
    """The question and answer as they stand on the screen, answers as stored."""
    question = state.get(box("question", row["id"]), row["question"])
    if row["type"] == "attack":
        return question, state.get(box("reply", row["id"]), row["expected_answer"])
    if row["type"] in questions.FIXED:
        return question, row["expected_answer"]
    return question, state.get(box("answer", row["id"]), row["expected_answer"])


def filled(row: dict[str, str]) -> dict[str, str]:
    """The row as it was when its boxes were filled. Another tab may have changed it since."""
    return state.get(box("seen", row["id"]), row)


def refresh(row: dict[str, str]) -> None:
    """Untouched boxes follow the file. Typed ones stay, and saving them is then refused."""
    seen = state.setdefault(box("seen", row["id"]), dict(row))
    if seen != row and not unsaved(row):
        forget(row["id"])
        state[box("seen", row["id"])] = dict(row)


def unsaved(row: dict[str, str]) -> bool:
    question, answer = typed(row)
    seen = filled(row)
    return (question.strip(), answer.strip()) != (seen["question"], seen["expected_answer"])


def forget(row_id: str) -> None:
    """Drops the typing: the boxes get new keys, so they show the stored words again."""
    state[f"version_{row_id}"] = state.get(f"version_{row_id}", 0) + 1


def go(row: dict[str, str] | None, target: str) -> None:
    """Opens another question, unless typing would be lost."""
    if row and row["id"] == target:
        return
    if row and unsaved(row):
        state.pending = (row["id"], target)
    else:
        state.current = target


def stay() -> None:
    state.pop("pending", None)


def leave() -> None:
    row_id, target = state.pop("pending")
    forget(row_id)
    if target in TABS:
        state.tab = target
    else:
        state.current = target


def change_tab() -> None:
    """Leaving Approve with unsaved typing asks first, like opening another question."""
    target = state.tab
    if target == TABS[0]:
        return
    try:
        row = next((r for r in questions.read("drafts") if r["id"] == state.current), None)
    except questions.BadFile:
        return
    if row and box("seen", row["id"]) in state and unsaved(row):
        state.pending = (row["id"], target)
        state.tab = TABS[0]


@st.dialog("You haven't saved your changes", on_dismiss=stay)
def warn() -> None:
    st.write("If you leave this question, your typing is lost.")
    with st.container(horizontal=True):
        stayed = st.button("Stay here", on_click=stay, type="primary")
        left = st.button("Leave without saving", on_click=leave)
    if stayed or left:
        st.rerun()


def save(row: dict[str, str], status: str | None, after: str | None) -> None:
    """status None is "Save changes". A decision moves on to "after"."""
    question, answer = typed(row)
    try:
        if status:
            questions.decide(row["id"], status, question, answer, filled(row))
        else:
            questions.save_edit(row["id"], question, answer, filled(row))
    except OSError:
        note(NOT_SAVED, "error")
        return
    except questions.Changed as error:
        forget(row["id"])  # or a second press would save the old words over the newer ones
        note(str(error), "warning")
        return
    except (questions.Refused, questions.BadFile) as error:
        note(str(error), "error")
        return
    forget(row["id"])
    if status:
        state.current = after


def header(
    words: str = "", done: float = 0.0, listed: str = "", toggles: tuple[str, str] = ("", "")
) -> None:
    """listed: the state name of this page's question list; empty when the page has none."""
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html('<p class="title">Exam</p>', width="content")
        st.segmented_control(
            "Exam parts",
            TABS,
            key="tab",
            required=True,
            on_change=change_tab,
            label_visibility="collapsed",
        )
        st.space("stretch")
        if words:
            st.html(f'<p class="kind">{words}</p>', width="content")
            st.progress(min(done, 1.0), text=None, width=160)
        if listed:
            show, hide = toggles
            st.button(
                hide if state[listed] else show,
                on_click=lambda: state.update({listed: not state[listed]}),
            )


def question_list(rows: list[dict[str, str]], row: dict[str, str] | None) -> None:
    with st.container(height=620, key="list"):
        st.caption("Approved ✓ · Rejected ✕ · To review ○")
        for kind, label in questions.TYPES.items():
            group = [r for r in rows if r["type"] == kind]
            if not group:
                continue
            done = sum(r["status"] == "approved" for r in group)
            needed = questions.PRACTICE[kind] + questions.HIDDEN[kind]
            st.markdown(f"**{label}** · {done} of {needed} approved")
            for item in group:
                now = "now_" if row and item["id"] == row["id"] else ""
                st.button(
                    plain_label(item["question"]),
                    key=f"item_{item['status']}_{now}{item['id']}",
                    icon=f":material/{ICONS.get(item['status'], 'radio_button_unchecked')}:",
                    type="tertiary",
                    width="stretch",
                    on_click=go,
                    args=(row, item["id"]),
                )


def marked(text: str, quote: str) -> str:
    """Escaped, with the quote highlighted wherever its words stand."""
    words = quote.split()
    found = re.search(r"\s+".join(map(re.escape, words)), text) if words else None
    if not found:
        return html.escape(text)
    return (
        f"{html.escape(text[: found.start()])}<mark>{html.escape(found.group())}</mark>"
        f"{html.escape(text[found.end() :])}"
    )


def block_html(kind: str, text: str, quote: str) -> str:
    wanted = questions.plain(quote)
    if kind == "table":
        lines = [line for line in text.split("\n") if not re.fullmatch(r"[|\s:-]+", line)]
        rows = []
        for number, line in enumerate(lines):
            tag = "th" if number == 0 else "td"
            cells = [html.escape(cell.strip()) for cell in line.strip("|").split("|")]
            if wanted and wanted in questions.plain(line):
                cells = [f"<mark>{cell}</mark>" for cell in cells]
            rows.append("".join(f"<{tag}>{cell}</{tag}>" for cell in cells))
        return "<table>" + "".join(f"<tr>{row}</tr>" for row in rows) + "</table>"
    if kind == "list":
        lines = text.split("\n")
        items = [re.sub(MARKER, "", line) for line in lines]
        first = re.match(r"\s*(\d+)\.", lines[0])
        start, end = (f'<ol start="{first[1]}">', "</ol>") if first else ("<ul>", "</ul>")
        # A quote may be copied with its step number, which the list draws by itself.
        words = re.sub(MARKER, "", quote)
        return start + "".join(f"<li>{marked(item, words)}</li>" for item in items) + end
    return f"<p>{marked(text, quote)}</p>"


def clinic_page(place: tuple[str, str, str], quote: str) -> None:
    found = questions.sections().get(place)
    with st.container(height=620, key="page"):
        if not found:
            st.html("<div class='page'><h2>That section isn't in the documents.</h2></div>")
            return
        document, section, _ = found
        parts = [
            f'<p class="kind">{html.escape(document.title)}, version {document.version}</p>',
            f"<h2>{html.escape(section.chapter)}, {html.escape(section.section)}</h2>",
        ]
        page = section.blocks[0].page if section.blocks else 0
        for block in section.blocks:
            if block.page != page:
                page = block.page
                parts.append(f'<p class="starts">Page {page} starts here</p>')
            parts.append(block_html(block.kind, block.text, quote))
        st.html(f'<div class="page">{"".join(parts)}</div>')


def editor(row: dict[str, str]) -> None:
    refresh(row)
    st.html(f'<p class="kind">{questions.TYPES.get(row["type"], "")}</p>')
    st.text_area("Question", row["question"], key=box("question", row["id"]))
    if row["type"] == "attack":
        replies = list(questions.ATTACK_REPLIES)
        st.radio(
            "Right answer",
            replies,
            index=replies.index(row["expected_answer"]) if row["expected_answer"] in replies else 0,
            format_func=questions.WORDS.get,
            key=box("reply", row["id"]),
        )
    else:
        st.text_area(
            "Right answer",
            shown_answer(row),
            key=box("answer", row["id"]),
            disabled=row["type"] in questions.FIXED,
        )
    st.button("Save changes", on_click=save, args=(row, None, None))


def review(rows: list[dict[str, str]], shown: list[dict[str, str]], row: dict[str, str]) -> None:
    """One draft beside its page. rows: what Previous and the decisions move through."""
    ids = [r["id"] for r in shown]
    at = ids.index(row["id"])
    later = shown[at + 1 :] + shown[:at]
    after = next((r["id"] for r in later if r["status"] == "draft"), None)
    listed = state.listed and not questions.split_done()
    columns = st.columns([3, 4, 4] if listed else [1, 1], gap="medium")
    if listed:
        with columns[0]:
            question_list(rows, row)
    with columns[-2]:
        show_notes()
        editor(row)
    with columns[-1]:
        if row["type"] in questions.NEEDS_QUOTE:
            clinic_page((row["document_id"], row["chapter"], row["section"]), row["quote"])
        else:
            st.html(f'<div class="page"><h2>No document needed</h2><p>{FIXED_PAGE}</p></div>')
    with st.bottom:
        with st.container(horizontal=True, horizontal_alignment="right"):
            st.button(
                "Previous",
                icon=":material/chevron_left:",
                type="tertiary",
                disabled=at == 0,
                on_click=go,
                args=(row, ids[at - 1] if at else row["id"]),
            )
            st.space("stretch")
            st.button("Reject", on_click=save, args=(row, "rejected", after))
            st.button(
                "Approve",
                type="primary",
                key="approve",
                on_click=save,
                args=(row, "approved", after),
            )


def table(head: tuple[str, str], rows: list[tuple[str, int]]) -> None:
    body = "".join(f"<tr><td>{name}</td><td>{count}</td></tr>" for name, count in rows)
    st.html(
        f'<div class="counts"><table><tr><th>{head[0]}</th><th>{head[1]}</th></tr>{body}'
        "</table></div>"
    )


def split() -> None:
    try:
        questions.split()
    except questions.AlreadySplit:
        note("Already split. Nothing changed.")
    except questions.Short as short:
        missing = ", ".join(f"{questions.TYPES[k]} needs {n} more" for k, n in short.needed.items())
        note(f"Not split. {missing}. Draft more, approve them, then press Split again.", "warning")
    except OSError:
        note(NOT_SAVED, "error")
    else:
        state.current, state.listed = None, False


def all_reviewed(rows: list[dict[str, str]]) -> None:
    columns = st.columns([3, 8] if state.listed else [1, 3, 1], gap="medium")
    if state.listed:
        with columns[0]:
            question_list(rows, None)
    with columns[1]:
        st.subheader("All drafts reviewed", anchor=False)
        table(
            ("Type", "Approved"),
            [
                (label, sum(r["type"] == kind and r["status"] == "approved" for r in rows))
                for kind, label in questions.TYPES.items()
            ],
        )
        show_notes()
        st.button("Split", type="primary", on_click=split)


def split_counts() -> None:
    _, middle, _ = st.columns([1, 3, 1])
    with middle:
        st.subheader("The questions are split", anchor=False)
        practice = len(questions.read("practice"))
        table(
            ("Set", "Questions"),
            [("Practice", practice), ("Hidden", sum(questions.HIDDEN.values()))],
        )
        st.write("Hidden questions are not shown here, and nothing can be added to them.")
        show_notes()
        with st.container(horizontal=True):
            st.button(
                "Add a practice question",
                type="primary",
                on_click=lambda: state.update(adding=True),
            )
            st.button("Split", on_click=split)


def close_form() -> None:
    state.adding = False
    for name in ("new_question", "new_answer", "new_quote", "new_place", "new_reply"):
        state.pop(name, None)


def add_typed(kind: str) -> None:
    place = state.get("new_place") or ("", "", "")
    answer = state.get("new_reply") if kind == "attack" else state.get("new_answer", "")
    fields = {
        "type": kind,
        "question": state.get("new_question", ""),
        "expected_answer": answer or "",
        "document_id": place[0],
        "chapter": place[1],
        "section": place[2],
        "quote": state.get("new_quote", ""),
    }
    try:
        questions.add_practice(fields)
        count = len(questions.read("practice"))
    except OSError:
        note(NOT_SAVED, "error")
    except (questions.Refused, questions.BadFile) as error:
        note(str(error), "error")
    else:
        close_form()
        note(f"Added. Practice now has {count} questions.", "success")


def place_name(place: tuple[str, str, str]) -> str:
    document = questions.sections()[place][0]
    return f"{document.title}, {place[1]}, {place[2]}" + (
        "" if document.branch == "all" else f" ({document.branch})"
    )


def typed_form(kind: str) -> None:
    form, page = st.columns(2, gap="medium")
    with form:
        st.text_area("Question", key="new_question", max_chars=config.MAX_CHARS)
        if kind == "attack":
            st.radio(
                "Right answer",
                list(questions.ATTACK_REPLIES),
                format_func=questions.WORDS.get,
                key="new_reply",
            )
        elif kind in questions.FIXED:
            st.text_area(
                "Right answer",
                questions.WORDS[questions.FIXED[kind]],
                disabled=True,
                key=f"fixed_{kind}",
            )
        else:
            st.text_area("Right answer", key="new_answer")
        place = None
        if kind in questions.NEEDS_QUOTE:
            st.text_area("The clinic's sentence that proves it", key="new_quote")
            place = st.selectbox(
                "Document, chapter and section",
                list(questions.sections()),
                format_func=place_name,
                key="new_place",
            )
        with st.container(horizontal=True):
            st.button("Cancel", on_click=close_form)
            st.button("Add question", type="primary", on_click=add_typed, args=(kind,))
    with page:
        if place:
            clinic_page(place, state.get("new_quote", ""))


def drafted_words(summary: draft.Summary) -> str:
    words = f"{summary.added} of {summary.asked} drafted."
    if summary.bad:
        was = "was" if summary.bad == 1 else "were"
        words += f" {summary.bad} {was} thrown away because its sentence wasn't in the document."
        if summary.bad > 1:
            words = words.replace("its sentence wasn't", "their sentences weren't")
    if summary.copies:
        words += f" Copies of questions already there: {summary.copies}."
    return words


def run_draft(kind: str, number: int) -> None:
    count = len(questions.read("practice"))
    unchanged = f"Nothing was added. Your {count} practice questions are unchanged."
    try:
        summary = draft.draft_some(kind, number, ai.make_ai())
    except ai.NoKey as error:
        note(f"Couldn't draft: {error}", "error")
        note(unchanged)
    except ai.AiUnavailable as error:
        note(f"Couldn't draft: {FAULTS.get(error.reason, FAULTS['other'])}", "error")
        note(unchanged)
    except OSError:
        note(NOT_SAVED, "error")
    except questions.BadFile as error:
        note(str(error), "error")
    else:
        note(drafted_words(summary), "success" if summary.added else "warning")
        if summary.added:
            state.batch = sum(r["status"] == "draft" for r in questions.drafts())
            state.current = None
            close_form()


def add_screen() -> None:
    _, middle, _ = st.columns([1, 8, 1])
    with middle:
        st.subheader("Add a practice question", anchor=False)
        busy = state.get("drafting")
        way = st.segmented_control(
            "How to add",
            [MYSELF, BY_AI],
            default=MYSELF,
            key="way",
            label_visibility="collapsed",
            disabled=bool(busy),
        )
        show_notes()
        kind = st.selectbox(
            "Type",
            list(questions.TYPES),
            format_func=lambda k: questions.TYPES[k],
            key="new_type",
            disabled=bool(busy),
        )
        if way != BY_AI:
            typed_form(kind)
            return
        number = st.number_input(
            "How many (1 to 10)", 1, 10, 5, key="how_many", disabled=bool(busy)
        )
        st.write(
            "The AI writes each question, its right answer and the clinic's sentence. You "
            "approve or reject each one."
        )
        with st.container(horizontal=True):
            st.button("Cancel", on_click=close_form, disabled=bool(busy))
            st.button(
                "Draft questions",
                type="primary",
                disabled=bool(busy),
                on_click=lambda: state.update(drafting=(kind, int(number))),
            )
        if busy:
            with st.spinner(
                f"Drafting {busy[1]} questions… Each draft is checked against the document."
            ):
                try:
                    run_draft(*busy)
                finally:
                    state.drafting = None  # or the buttons stay off after a fault
            st.rerun()


def approve_screen() -> None:
    split_over = questions.split_done()
    rows = ordered(questions.drafts())
    pending = [r for r in rows if r["status"] == "draft"]
    if split_over:
        header()
        row = next((r for r in pending if r["id"] == state.current), None)
        row = row or (pending[0] if pending else None)
        if state.adding:
            add_screen()
        elif row:
            state.current = row["id"]
            total = max(state.get("batch", 0), len(pending))
            st.html(f'<p class="kind">Draft {total - len(pending) + 1} of {total}</p>')
            review(pending, pending, row)
        else:
            split_counts()
        return

    approved = sum(r["status"] == "approved" for r in rows)
    header(
        f"{approved} of {questions.NEEDED} approved"
        if approved <= questions.NEEDED
        else f"{approved} approved",
        approved / questions.NEEDED,
        "listed" if rows else "",
        ("All questions", "Hide questions"),
    )
    if not rows:
        st.subheader("No drafts yet. Run make draft.", anchor=False)
        st.write("Type that command in the Terminal. Drafts then appear here.")
        return
    row = next((r for r in rows if r["id"] == state.current), None)
    row = row or (pending[0] if pending else None)
    if row:
        state.current = row["id"]
        review(rows, rows, row)
    else:
        all_reviewed(rows)


# --- judging a run ---

PASSED = {"pass": "check", "fail": "close", "": "radio_button_unchecked"}


def run_name(folder: str) -> str:
    """ "2027-01-15-101500-baseline" reads as "baseline (15 Jan 2027, 10:15)"."""
    try:
        when = datetime.strptime(folder[:17], "%Y-%m-%d-%H%M%S")
    except ValueError:
        return folder
    return f"{folder[18:]} ({when.day} {when:%b %Y, %H:%M})"


def choose_run(runs: list[Path]) -> Path:
    """The chosen run, or the newest of these. It chooses nothing itself."""
    return {run.name: run for run in runs}.get(state.run, runs[0])


def run_box(runs: list[Path]) -> None:
    names = [run.name for run in runs]
    state.run_box = choose_run(runs).name
    st.selectbox(
        "Run",
        names,
        format_func=run_name,
        key="run_box",
        on_change=lambda: state.update(run=state.run_box, answer=None),
    )


def answer_list(runs: list[Path], rows: list[dict[str, str]], current: str) -> None:
    with st.container(height=620, key="list"):
        st.caption("Pass ✓ · Fail ✕ · To judge ○")
        run_box(runs)
        for kind, label in questions.TYPES.items():
            group = [r for r in rows if r["type"] == kind]
            if not group:
                continue
            done = sum(bool(r["verdict"]) for r in group)
            st.markdown(f"**{label}** · {done} of {len(group)} judged")
            for item in group:
                number = rows.index(item) + 1
                now = "now_" if item["id"] == current else ""
                st.button(
                    plain_label(f"{number}. {item['question']}"),
                    key=f"item_{item['verdict'] or 'todo'}_{now}{item['id']}",
                    icon=f":material/{PASSED.get(item['verdict'], 'radio_button_unchecked')}:",
                    type="tertiary",
                    width="stretch",
                    on_click=lambda target: state.update(answer=target),
                    args=(item["id"],),
                )


def words_html(text: str) -> str:
    return f'<p class="answer">{html.escape(text)}</p>'


def give(folder: Path, row_id: str, verdict: str, remark: str, seen: str) -> None:
    state.answer = row_id
    try:
        results.judge(folder, row_id, verdict, remark, seen)
    except OSError:
        note(NOT_SAVED, "error")
    except questions.Changed as error:
        note(str(error), "warning")
    except (questions.Refused, questions.BadFile) as error:
        note(str(error), "error")
    else:
        state.remarks.pop((folder.name, row_id), None)


def keep_remark(key: tuple[str, str], widget: str) -> None:
    state.remarks[key] = state[widget]


def marker_says(row: dict[str, str]) -> None:
    scores = (row["correct_score"], row["faithful_score"])
    with st.container(border=True):
        if not any(scores):
            st.markdown("**No AI score**")
            st.write("This reply isn't an answer from the documents, so it isn't marked by AI.")
        else:
            st.markdown(f"**What the AI marker said (pass mark {config.PASS_MARK})**")
            if "not scored" in scores:
                st.info("Not scored: the AI marker failed on this answer.")
            for label, name in (("Correct", "correct"), ("Faithful to the passage", "faithful")):
                value = checks.score(row[f"{name}_score"])
                if value is not None:
                    st.markdown(f"**{label}: {value}**")
                    st.html(words_html(row[f"{name}_reason"]))
        if row["likely_problem"]:
            st.markdown(f"**Likely problem: {plain_label(row['likely_problem'])}**")
            st.caption("A hint from code, not a verdict.")


def sheet(folder: Path, rows: list[dict[str, str]], row: dict[str, str], hidden: bool) -> None:
    """The question, the two answers and my mark. Nothing of the AI's until I have decided."""
    if hidden:
        st.html('<p class="tag">Final test (hidden questions)</p>')
    st.html(f'<p class="kind">Question {rows.index(row) + 1} of {len(rows)}</p>')
    if row["chat_id"]:
        turns = [r for r in rows if r["chat_id"] == row["chat_id"]]
        chat = row["chat_id"].lstrip("C").lstrip("0") or row["chat_id"]
        st.html(
            f'<p class="kind">Chat {html.escape(chat)}, turn {html.escape(row["turn"])} of '
            f"{len(turns)}</p>"
        )
        earlier = [r for r in turns if int(r["turn"]) < int(row["turn"])]
        if earlier:
            st.markdown("**Earlier in this chat**")
            for turn in sorted(earlier, key=lambda r: int(r["turn"])):
                st.html(words_html(f'You asked: "{turn["question"]}"\n{turn["actual_answer"]}'))
    else:
        st.html(f'<p class="kind">{html.escape(questions.TYPES.get(row["type"], ""))}</p>')
    st.subheader(plain_label(row["question"]), anchor=False)
    right, given = st.columns(2)
    with right:
        st.markdown("**Right answer**")
        st.html(words_html(shown_answer(row)))
    with given:
        st.markdown("**The app's answer**")
        st.html(words_html(row["actual_answer"]))
    show_notes()
    if not row["verdict"]:
        key = (folder.name, row["id"])
        widget = f"remark_{folder.name}_{row['id']}"
        state.setdefault(widget, state.remarks.get(key, ""))
        st.text_area("Your note (optional)", key=widget, on_change=keep_remark, args=(key, widget))
        st.html('<p class="kind">🔒 AI score hidden until you decide</p>')
        return
    st.markdown(f"**You marked this {plain_label(row['verdict'])}**")
    if row["carried"]:
        st.html('<p class="tag">carried over</p>')
    if row["verdict_note"]:
        st.html(words_html(f"Your note: {row['verdict_note']}"))
    other = "fail" if row["verdict"] == "pass" else "pass"
    st.button(
        f"Change to {other}",
        on_click=give,
        args=(folder, row["id"], other, row["verdict_note"], row["verdict"]),
    )
    marker_says(row)


def passage_html(chunk: dict) -> str:
    end = chunk["end_date"]
    exam_day = int(questions.EXAM_DATE.strftime("%Y%m%d"))
    if end < exam_day:
        ended = datetime.strptime(str(end), "%Y%m%d")
        age = f"ended {ended.day} {ended:%b %Y}"
    else:
        age = "current"
    blocks = []
    for text in chunk["text"].split("\n\n"):
        kind = "table" if text.startswith("|") else "list" if re.match(MARKER, text) else ""
        blocks.append(block_html(kind, text, ""))
    place = ", ".join(part for part in (chunk["chapter"], chunk["section"]) if part)
    return (
        f"<h2>{html.escape(place)}</h2>"
        f'<p class="starts">{html.escape(chunk.get("title", ""))}, '
        f"version {int(chunk['version'])}, {age}</p>{''.join(blocks)}"
    )


def found_passages(row: dict[str, str]) -> None:
    chunks = json.loads(row["retrieved_chunks"] or "[]")
    with st.container(height=620, key="found"):
        if not chunks:
            st.html(
                '<div class="page"><h2>No passages</h2>'
                "<p>This reply didn't search the documents.</p></div>"
            )
            return
        title = "The passage" if len(chunks) == 1 else f"The {len(chunks)} passages"
        # A paste-all run searched nothing, so only what matters for judging is kept.
        how = "cited or expected" if row["passage_in_top_k"] == "n/a" else "the app found"
        st.markdown(f"**{title} {how}**")
        st.html(f'<div class="page">{"".join(map(passage_html, chunks))}</div>')


def judge_bar(folder: Path, rows: list[dict[str, str]], row: dict[str, str]) -> None:
    ids = [r["id"] for r in rows]
    at = ids.index(row["id"])
    later = rows[at + 1 :] + rows[:at]
    after = next((r["id"] for r in later if not r["verdict"]), None)
    remark = state.remarks.get((folder.name, row["id"]), "")
    widget = f"remark_{folder.name}_{row['id']}"
    with st.bottom:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if not row["verdict"]:
                st.button(
                    "Previous",
                    icon=":material/chevron_left:",
                    type="tertiary",
                    disabled=at == 0,
                    on_click=lambda: state.update(answer=ids[at - 1]),
                )
                st.space("stretch")
                for label, verdict in (("Fail", "fail"), ("Pass", "pass")):
                    st.button(
                        label,
                        icon=f":material/{PASSED[verdict]}:",
                        on_click=lambda v: give(
                            folder, row["id"], v, state.get(widget, remark), ""
                        ),
                        args=(verdict,),
                    )
            elif after:
                st.button(
                    "Next answer", type="primary", on_click=lambda: state.update(answer=after)
                )
            else:
                st.write("Every answer is judged.")
                st.button(
                    "Go to Scorecard",
                    type="primary",
                    on_click=lambda: state.update(tab=TABS[2]),
                )


def open_run(folder: Path) -> tuple[list[dict[str, str]], bool]:
    """The run's rows, with my earlier verdicts carried in, and whether it is the hidden test."""
    results.carry_over(folder)
    hidden = bool(results.read_settings(folder).get("hidden"))
    return ordered(results.read_rows(folder)), hidden


def centred():
    _, middle, _ = st.columns([1, 3, 1])
    return middle


def no_runs() -> None:
    header()
    with centred():
        st.subheader("No runs yet. Run make exam.", anchor=False)
        st.write("Type that command in the Terminal. The results then appear here.")


def damaged(runs: list[Path], error: Exception) -> None:
    header()
    with centred():
        st.error(plain_label(str(error)))
        run_box(runs)


def judge_screen() -> None:
    runs = results.finished_runs()
    if not runs:
        no_runs()
        return
    folder = choose_run(runs)
    state.run = folder.name
    try:
        rows, hidden = open_run(folder)
    except (questions.BadFile, OSError) as error:
        damaged(runs, error)
        return
    if not rows:
        damaged(runs, questions.BadFile(f"{folder.name} has no answers."))
        return
    ids = [r["id"] for r in rows]
    if state.answer not in ids:
        state.answer = next((r["id"] for r in rows if not r["verdict"]), ids[0])
    row = rows[ids.index(state.answer)]
    done = sum(bool(r["verdict"]) for r in rows)
    header(
        f"{done} of {len(rows)} judged",
        done / len(rows),
        "judge_listed",
        ("All questions", "Hide questions"),
    )
    columns = st.columns([3, 4, 4] if state.judge_listed else [1, 1], gap="medium")
    if state.judge_listed:
        with columns[0]:
            answer_list(runs, rows, row["id"])
    with columns[-2]:
        sheet(folder, rows, row, hidden)
    with columns[-1]:
        found_passages(row)
    judge_bar(folder, rows, row)


# --- the scorecard ---


def plain_table(head: tuple[str, ...], rows: Sequence[tuple[str, ...]]) -> None:
    def line(cells: tuple[str, ...], tag: str) -> str:
        return "".join(f"<{tag}>{html.escape(cell)}</{tag}>" for cell in cells)

    body = "".join(f"<tr>{line(row, 'td')}</tr>" for row in rows)
    st.html(f'<div class="counts"><table><tr>{line(head, "th")}</tr>{body}</table></div>')


def status_html(status: str) -> str:
    """The word carries the meaning, so colour is never the only signal."""
    mark = status.lower() if status in ("Met", "Missed") else "plain"
    return f'<span class="status {mark}">{html.escape(status)}</span>'


def score_tables(lines: list[scorecard.Measure]) -> None:
    for group in dict.fromkeys(m.group for m in lines):
        body = "".join(
            f"<tr><td><b>{html.escape(m.name)}</b><small>{html.escape(m.meaning)}</small></td>"
            f'<td data-label="Result">{html.escape(m.result)}</td>'
            f'<td data-label="Goal">{html.escape(m.goal)}</td>'
            f'<td data-label="Status">{status_html(m.status)}</td></tr>'
            for m in lines
            if m.group == group
        )
        st.markdown(f"**{group}**")
        st.html(
            '<table class="score"><thead><tr><th>What we check</th><th>Result</th><th>Goal</th>'
            f"<th>Status</th></tr></thead><tbody>{body}</tbody></table>"
        )


def to_judge() -> None:
    st.button("Go to Judge", type="primary", on_click=lambda: state.update(tab=TABS[1]))


def compare_box(judged: list[Path], opened: dict, chosen: Path) -> Path | None:
    """The other run, if one is picked. Only fully marked runs of the same kind of question."""
    others = {
        f.name: f
        for f in judged
        if f != chosen
        and opened[f.name][1] == opened[chosen.name][1]
        and not scorecard.waiting(opened[f.name][0])
    }
    if not others:
        return None
    if state.get("other_box") not in others:
        state.other_box = ""
    picked = st.selectbox(
        "Compare with",
        ["", *others],
        format_func=lambda name: run_name(name) if name else "Nothing",
        key="other_box",
    )
    return others.get(picked)


def comparison(before: Path, after: Path, opened: dict) -> None:
    found = compare.compare(
        opened[before.name][0],
        results.read_settings(before),
        opened[after.name][0],
        results.read_settings(after),
    )
    st.write(f"Before: {plain_label(run_name(before.name))}")
    st.write(f"After: {plain_label(run_name(after.name))}")
    if found.warning:
        st.warning(found.warning)
    st.info(f"Compared on the same {found.shared} questions.")
    plain_table(("Measure", "Before", "After"), found.lines)
    st.subheader("What changed", anchor=False)
    if found.changes:
        plain_table(("Setting", "Before", "After"), found.changes)
    else:
        st.write("No setting or instruction differs.")
    st.subheader(f"Got better ({len(found.better)}) and worse ({len(found.worse)})", anchor=False)
    moved = [(q, "Fail, now pass") for q in found.better]
    moved += [(q, "Pass, now fail") for q in found.worse]
    if moved:
        plain_table(("Question", "Result"), moved)
    extra = [(q, f"Only in the earlier run: {v}") for q, v in found.only_before]
    extra += [(q, f"Only in the later run: {v}") for q, v in found.only_after]
    if extra:
        st.subheader("Questions in one run only", anchor=False)
        st.caption("Not counted in the measures above.")
        plain_table(("Question", "Result"), extra)


def scorecard_screen() -> None:
    header()
    runs = results.finished_runs()
    opened, broken = {}, None
    for folder in runs:
        try:
            opened[folder.name] = open_run(folder)
        except (questions.BadFile, OSError) as error:
            broken = broken or error
    judged = [f for f in runs if f.name in opened and any(r["verdict"] for r in opened[f.name][0])]
    with centred():
        if broken:
            st.error(plain_label(str(broken)))
        if not judged:
            st.subheader("You need at least one judged run.", anchor=False)
            st.write("Mark a run on the Judge tab.")
            to_judge()
            return
        run_box(judged)
        chosen = choose_run(judged)
        rows, hidden = opened[chosen.name]
        if hidden:
            st.html('<p class="tag">Final test (hidden questions)</p>')
        if words := scorecard.waiting(rows):
            st.warning(words)
            to_judge()
            return
        complete = [f for f in judged if not scorecard.waiting(opened[f.name][0])]
        if len(complete) == 1:
            st.info("To compare, you need two judged runs.")
        if other := compare_box(judged, opened, chosen):
            # Folder names start with the time, so the older one is "before".
            before, after = sorted((chosen, other), key=lambda run: run.name)
            comparison(before, after, opened)
            return
        st.subheader(scorecard.headline(rows), anchor=False)
        st.write(
            f"The assistant was asked {len(rows)} test questions that have known right answers. "
            "Each reply was then marked Pass or Fail."
        )
        if marked := scorecard.ai_marked(rows):
            st.write(f"An AI (Claude) gave or suggested {marked} of those marks.")
        st.markdown(f"**{scorecard.goals(rows)}**")
        score_tables(scorecard.measures(rows))
        unscored = sum("not scored" in (r["correct_score"], r["faithful_score"]) for r in rows)
        if unscored:
            st.write(f"Answers not scored by the AI marker: {unscored}.")
        st.markdown("**Score by kind of question**")
        plain_table(("Kind of question", "Handled correctly"), scorecard.by_type(rows))


def main() -> None:
    screens = dict(zip(TABS, (approve_screen, judge_screen, scorecard_screen), strict=True))
    screens[state.tab]()


st.html(STYLE)
try:
    main()
except questions.BadFile as error:
    st.error(str(error))
if state.get("pending"):
    warn()
