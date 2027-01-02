"""The patient screen."""

import html
import re
from datetime import datetime
from urllib.parse import quote

import streamlit as st

from assistant import config, messages
from assistant.chat import handle_message
from assistant.schema import Chat, Hit, Reply, Source

st.set_page_config(page_title="Health Farm Diagnostics", page_icon="🩺")

# HTML tags here are our own. Anything from a user, a model or a document goes through
# html.escape first, so it can only ever show as plain words.
STYLE = """<style>
header[data-testid="stHeader"] {display: none}
.block-container {max-width: 752px; padding: 0 16px}
/* White header bar across the whole page, with a line under it. */
.top {padding: 10px 0; margin: 0;
      border-image: linear-gradient(#FFFFFF calc(100% - 1px), #DDE3E8 0) fill 0 // 0 50vw}
.top h1 {font-size: 18px; font-weight: 600; padding: 0; margin: 0}
.top h1 a {display: none}  /* Streamlit's link icon: an extra Tab stop */
.top p {font-size: 14px; color: #52606D; margin: 0}
.it {background: #FFFFFF; border: 1px solid #DDE3E8; border-radius: 18px;
     border-bottom-left-radius: 4px; padding: 14px 16px; font-size: 17px;
     width: fit-content; max-width: 92%; overflow-wrap: anywhere; white-space: pre-line}
.me {background: #0B7285; color: #FFFFFF; border-radius: 18px; border-bottom-right-radius: 4px;
     padding: 12px 16px; margin: 8px 0 0 auto; width: fit-content; max-width: 88%;
     overflow-wrap: anywhere; white-space: pre-wrap}
.it.answer {padding: 0; white-space: normal}
.it.answer > p {padding: 14px 16px; margin: 0; white-space: pre-line}
.it.note, .it.ask, .it.err {display: grid; grid-template-columns: 22px 1fr; gap: 10px;
                            font-size: 16px}
.it.note {background: #EEF2F5}
.it.ask {background: #FFF8E1; border-color: #B08800}
.it.err {border: 2px solid #52606D}
.it + .it {margin-top: 12px}
.it.note.solo {display: block; padding: 0}
.it.solo > p {display: grid; grid-template-columns: 22px 1fr; gap: 10px; margin: 0;
              padding: 14px 16px}
.src .how {border-top: 1px solid #DDE3E8; margin: 0 -16px -12px}
.it .how > details {border: 0}
.it .how summary {color: #52606D; white-space: normal; line-height: 1.35}
.how .body {padding: 4px 16px 12px; font-size: 14px}
.how dl {display: grid; grid-template-columns: auto 1fr; gap: 4px 16px; margin: 0 0 8px}
.how dt, .how dd {margin: 0; font-weight: 400}
.how ol {padding-left: 20px}
.how li {margin-bottom: 6px; font-size: 14px}
.it.sos {background: #FDECEC; border: 2px solid #C92A2A; color: #8F1D1D; font-weight: 600;
         white-space: normal}
.it.sos p {margin: 0}
.it.sos b {display: block; font-size: 22px; line-height: 1.25; margin-top: 4px}
.it.sos a {color: inherit; text-decoration: underline}
.ico {width: 22px; height: 22px; margin-top: 1px; flex: none; background: #52606D;
      mask: var(--shape) center / contain no-repeat}
.it.ask > .ico {background: #7A5D00}
.it details {border-top: 1px solid #DDE3E8}
.it summary {display: flex; align-items: center; gap: 8px; min-height: 44px; padding: 0 16px;
             cursor: pointer; list-style: none; font-size: 14px; font-weight: 500;
             color: #0A6173; white-space: nowrap}
.it summary::-webkit-details-marker {display: none}
.it summary .ico {width: 16px; height: 16px; margin: 0; background: currentColor}
.it details[open] > summary .ico {transform: rotate(90deg)}
.it summary:hover {background: #F0F6F8}
.it summary:focus-visible {outline: 3px solid #0B7285; outline-offset: -3px}
.src {padding: 2px 16px 12px; font-size: 16px}
.src h2 {font-size: 15px; font-weight: 600; line-height: 1.4; margin: 0; padding: 0}
.src h2 a {display: none}
.src h2 ~ h2 {margin-top: 12px}
.src .where {font-size: 14px; color: #52606D; margin: 0 0 4px}
.src p, .src ul, .src ol {margin: 0 0 8px}
.src p {white-space: pre-wrap}  /* indented sub-steps keep their own lines */
.src table {width: 100%; border-collapse: collapse; margin: 0 0 8px; font-size: 14px}
.src th, .src td {border: 1px solid #DDE3E8; padding: 4px 8px; text-align: left;
                  font-weight: 400; vertical-align: top}
.wait {display: flex; align-items: center; gap: 10px; font-size: 16px; color: #52606D}
/* The header stays at the top while the chat scrolls, so "New chat" is always in reach. */
div:has(> .st-key-bar) {position: sticky; top: 16px; z-index: 100}
/* Streamlit pulls the next element up: not here, or the header's line is cut off. */
.st-key-bar [data-testid="stMarkdownContainer"] {margin-bottom: 0}
/* -16px: the gap above from the style block */
.st-key-bar {position: relative; margin-top: -16px; background: #FFFFFF;
             box-shadow: 0 0 0 100vmax #FFFFFF; clip-path: inset(0 -100vmax -1px)}
/* A small phone: 112 stays under the header while its long answer is read. */
[class*="st-key-turn-"] div:has(> [data-testid="stHtml"] > .it.sos) {position: sticky;
                                                                     top: 108px; z-index: 90}
@media (min-width: 450px) {
  [class*="st-key-turn-"] div:has(> [data-testid="stHtml"] > .it.sos) {top: 86px}
}
/* A line reached with the keyboard stops below the header, and below 112 (BUG-012). */
.stMain {scroll-padding-top: 116px}
.stMain:has(.it.sos) {scroll-padding-top: 240px}
.st-key-new_chat {position: absolute; top: 10px; right: 0; width: auto !important}
.st-key-new_chat button {min-height: 44px; border-radius: 22px; border: 1px solid #87939E;
                         background: #FFFFFF; font-weight: 500}
/* A title row as tall as the button, so the notice starts below it. */
.top h1 {padding-right: 112px; min-height: 44px; display: flex; align-items: center}
.spin {width: 18px; height: 18px; border: 3px solid #C3CDD5; border-top-color: #0B7285;
       border-radius: 50%; flex: none; animation: turn 1s linear infinite}
@keyframes turn {to {transform: rotate(1turn)}}
@media (prefers-reduced-motion: reduce) {.spin {animation: none}}
[data-testid="stBottom"] > div {background: #FFFFFF; border-top: 1px solid #DDE3E8}
[data-testid="stBottomBlockContainer"] {max-width: 752px; padding: 12px 16px}
[data-testid="stChatInput"] > div {border-radius: 26px; border: 1px solid #87939E;
                                   background: #FFFFFF}
[data-testid="stChatInputSubmitButton"],
[data-testid="stChatInputSubmitButton"]:disabled {background: #0B7285; color: #FFFFFF;
                                                  border-radius: 50%; opacity: 1}
</style>"""


def shape(paths: str) -> str:
    """One of our icons as a CSS mask: Streamlit removes drawings from HTML."""
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        f"stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'>{paths}</svg>"
    )
    return f'url("data:image/svg+xml,{quote(svg)}")'


ICONS = {
    "chevron": "<path d='M9 5l7 7-7 7'/>",
    "info": "<circle cx='12' cy='12' r='9'/><path d='M12 11v5M12 7.6v.2'/>",
    "ask": "<circle cx='12' cy='12' r='9'/>"
    "<path d='M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.1.9-1.1 1.8M12 16.6v.2'/>",
    "error": "<path d='M12 4l9 16H3z'/><path d='M12 10v4M12 17v.2'/>",
}
STYLE += (
    "<style>"
    + "".join(f".ico.i-{name} {{--shape: {shape(paths)}}}" for name, paths in ICONS.items())
    + "</style>"
)


def icon(name: str) -> str:
    return f'<i class="ico i-{name}" aria-hidden="true"></i>'


def emergency_html(text: str) -> str:
    """The fixed words, with the second sentence large and "Call 112" as a phone link."""
    first, rest = html.escape(text).split(". ", 1)
    rest = rest.replace("Call 112", '<a href="tel:112">Call 112</a>')
    return f'<div class="it sos" role="alert"><p>{first}. <b>{rest}</b></p></div>'


LOOKS = {
    "advice": ("note", icon("info")),
    "not_found": ("note", icon("info")),
    "invalid": ("ask", icon("ask")),
    "error": ("err", icon("error")),
    "ask_test": ("ask", icon("ask")),
}
SNIPPET_CHARS = 150


def bubble(text: str, look: str = "", mark: str = "") -> str:
    words = f"<span>{html.escape(text)}</span>" if mark else html.escape(text)
    return f'<div class="it {look}">{mark}{words}</div>'


def _rows(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip("|").split("|")]


def document_html(text: str) -> str:
    """The clinic's words, keeping tables and lists. Never links, images or bold."""
    out = []
    for block in text.split("\n\n"):
        lines = block.split("\n")
        if all(line.startswith("|") for line in lines):
            cells = [_rows(line) for line in lines if not re.fullmatch(r"[|\s:-]+", line)]
            rows = []
            for number, row in enumerate(cells):
                tag = "th" if number == 0 else "td"
                rows.append("".join(f"<{tag}>{html.escape(cell)}</{tag}>" for cell in row))
            out.append("<table>" + "".join(f"<tr>{row}</tr>" for row in rows) + "</table>")
            continue
        for marker, tag in ((r"- ", "ul"), (r"\d+\. ", "ol")):
            if all(re.match(marker, line) for line in lines):
                items = "".join(
                    f"<li>{html.escape(re.sub('^' + marker, '', line))}</li>" for line in lines
                )
                out.append(f"<{tag}>{items}</{tag}>")
                break
        else:
            out.append(f"<p>{html.escape(block)}</p>")
    return "".join(out)


def source_html(source: Source) -> str:
    heading = f'{source.chapter}, section "{source.section}"'
    return (
        f"<h2>{html.escape(heading)}</h2>"
        f'<p class="where">{html.escape(source.title)}, page {source.page}</p>'
        f"{document_html(source.text)}"
    )


def snippet(text: str) -> str:
    """The start of a chunk, cut between words."""
    words = " ".join(re.sub(r"\||-{3,}", " ", text).split())  # no table marks
    if len(words) <= SNIPPET_CHARS:
        return words
    return words[:SNIPPET_CHARS].rsplit(" ", 1)[0] + "…"


def chunk_html(hit: Hit) -> str:
    chunk = hit.chunk
    start = datetime.strptime(str(chunk.start_date), "%Y%m%d")
    where = (
        f'{chunk.chapter}, "{chunk.section}" ({chunk.title}, version {chunk.version}, '
        f"from {start.day} {start:%b %Y}, page {chunk.page}): "
    )
    return (
        f"<li>{html.escape(where)}<q>{html.escape(snippet(chunk.text))}</q>, "
        f"similarity {hit.similarity:.2f}</li>"
    )


def how_html(reply: Reply) -> str:
    """For reviewers: what was searched, how safe it looked and what was found."""
    safety = reply.trace["safety"]
    if reply.trace["nothing_close"]:
        found = f"<p>{html.escape(messages.M_NOCHUNKS)}</p>"
    else:
        found = f"<ol>{''.join(map(chunk_html, reply.trace['chunks']))}</ol>"
    return (
        f'<div class="how"><details><summary>{icon("chevron")}'
        f'<span>{html.escape(messages.M_HOWMADE)}</span></summary><div class="body">'
        f"<dl><dt>Searched for</dt><dd>{html.escape(reply.trace['question'])}</dd>"
        f"<dt>Safety check</dt><dd>Emergency {safety['emergency']:.0%}, "
        f"medical advice {safety['medical_advice']:.0%}</dd></dl>{found}</div></details></div>"
    )


def reply_html(reply: Reply) -> str:
    # Only a reply that searched has something to show a reviewer.
    how = how_html(reply) if "nothing_close" in reply.trace else ""
    if reply.outcome == "emergency":
        out = emergency_html(reply.text)
    elif reply.sources:
        out = (
            f'<div class="it answer"><p>{html.escape(reply.text)}</p>'
            f"<details><summary>{icon('chevron')}<span>{html.escape(messages.M_WHERE)}</span></summary>"
            f'<div class="src">{"".join(map(source_html, reply.sources))}{how}</div>'
            "</details></div>"
        )
    elif how:
        out = (
            f'<div class="it note solo"><p>{icon("info")}<span>{html.escape(reply.text)}</span></p>'
            f"{how}</div>"
        )
    else:
        look, mark = LOOKS.get(reply.outcome, ("", ""))
        out = bubble(reply.text, look, mark)
    return out + "".join(bubble(note, "note", icon("info")) for note in reply.notes)


def show(question: str, replies: list[Reply]) -> None:
    if question:
        st.html(f'<div class="me">{html.escape(question)}</div>')
    for reply in replies:
        st.html(reply_html(reply))


st.markdown(STYLE, unsafe_allow_html=True)
with st.container(key="bar"):
    st.markdown(
        f'<div class="top"><h1>Health Farm Diagnostics</h1>'
        f"<p>{html.escape(messages.M_NOTICE)}</p></div>",
        unsafe_allow_html=True,
    )
    # A click drops the chat, so the run that follows starts a fresh one.
    st.button("New chat", key="new_chat", on_click=lambda: st.session_state.pop("chat", None))
st.markdown(bubble(messages.M_GREETING), unsafe_allow_html=True)

# One per browser tab, never written to disk: a refresh starts a new chat.
chat = st.session_state.setdefault("chat", Chat())
# Each turn in its own box, so its "Call 112" stays on screen only while that turn does.
for number, (question, replies) in enumerate(chat.turns):
    with st.container(key=f"turn-{number}"):
        show(question, replies)

# "disable" turns sending off until the reply is on the screen.
asked = st.chat_input("Type your question here", max_chars=config.MAX_CHARS, submit_mode="disable")
if asked is not None:
    with st.container(key=f"turn-{len(chat.turns)}"):
        if asked.strip():
            st.html(f'<div class="me">{html.escape(asked.strip())}</div>')
        shown = st.container()
        waiting = st.empty()
        waiting.html(
            f'<div class="it wait" role="status"><span class="spin"></span>'
            f"{html.escape(messages.M_LOADING)}</div>"
        )
        # One at a time, so "Call 112" is on the screen before any search starts.
        for reply in handle_message(chat, asked):
            shown.html(reply_html(reply))
        waiting.empty()
