# Step 4: Answer one question with its source (risk: High, AI)

- **S4.1** As a patient, I want a short answer with its source, so that I can trust and check it. (PRD-S1)
  - AC4.1.1 Given a covered question, when I ask it, then I get a plain answer of at most 120 words (a longer one is asked for again once; if still long it shows whole, so no exception is lost) and M-WHERE below it, closed until tapped. Opening it shows, for each source used, "{chapter}, section "{section}"", then in grey "{PDF title}, page {n}", then that chunk's text.
  - AC4.1.2 Given a question the documents don't cover, when I ask it, then I get exactly M-NOTFOUND and no M-WHERE.
  - AC4.1.3 Given a question only partly covered, when I ask it, then I get the covered part with its source, then M-PARTIAL.
  - AC4.1.4 Given the model names any chunk it was not given, or none, when code checks it, then the patient sees M-NOTFOUND.
  - AC4.1.5 Given an answer or a chunk contains HTML, a link or an image, when it shows, then nothing loads and nothing is clickable.
- **S4.2** As a patient, I want clear messages when something is wrong, so that I know what to do.
  - AC4.2.1 Given only spaces, when I send, then M-EMPTY shows and nothing goes to Google. With an empty box, the send button does nothing.
  - AC4.2.2 Given more than 500 characters reach the code, when it is checked, then M-TOOLONG shows and nothing goes to Google. The box itself stops at 500.
  - AC4.2.3 Given Google is down, the limit is used up or the documents aren't prepared, when I ask, then M-ERROR shows and I can ask again.
  - AC4.2.4 Given I sent a question, when the app is working, then M-LOADING shows until the reply appears.
- **Mechanism:** the answer model gets chunks named C1 to C5 inside marked quote blocks and returns `coverage` (full, partial, none), `answer`, `chunk_ids`, `missing`. Code turns ids into sources. `none` becomes M-NOTFOUND.
- **Files:** create `src/assistant/{answer,chat,log}.py`, `scripts/run_starter.py`, `tests/unit/test_answer.py`, `tests/integration/test_chat.py`; change `app/chat_app.py`, `schema.py`, `fake_ai.py`, `Makefile`, `tests/integration/test_chat_screen.py`, `tests/e2e/test_journeys.py`.
- **Data changes:** none; adds `data/app.log`.
- **Tests:** `test_ac4_1_1` to `test_ac4_2_4`; the log holds no question text; J1 in the browser. Live: `make starter`, 8 covered and 3 not covered reviewed by Yatin.

## Settled in the build (30 Dec 2026)
- `{missing}` is one line of plain text, 150 characters at most. "Partial" with nothing missing shows as a normal answer.
- Temperature is left at Google's default, as Google advises for Gemini 3 models.
- Sending is off while a reply is made (`st.chat_input(submit_mode="disable")`).
- Only chunks at or above the cut-off go to the model; with none, M-NOTFOUND and no model call.
- Source text shows without bold, with tables and lists kept. It is the whole chunk; step 6 revisits this.
- The browser tests use a temporary data folder, `APP_TODAY` and a stand-in index.
- Streamlit removes SVG from HTML, so icons are drawn with CSS.
