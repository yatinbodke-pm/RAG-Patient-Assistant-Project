# Step 4: Answer one question with its source (risk: High, AI)

- **S4.1** As a patient, I want a short answer with its source, so that I can trust and check it. (PRD-S1)
  - AC4.1.1 Given a covered question, when I ask it, then I get a plain answer of at most 120 words and M-WHERE below it, closed until tapped. Opening it shows, for each source used, "{chapter}, section "{section}"", then in grey "{PDF title}, page {n}", then that chunk's text.
  - AC4.1.2 Given a question the documents don't cover, when I ask it, then I get exactly M-NOTFOUND and no M-WHERE.
  - AC4.1.3 Given a question only partly covered, when I ask it, then I get the covered part with its source, then M-PARTIAL.
  - AC4.1.4 Given the model names a chunk it was not given, or none, when code checks it, then the patient sees M-NOTFOUND.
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

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: length cap and plain text for the `{missing}` part of M-PARTIAL.
- M: rules for answers over 120 words, a mix of real and unreal chunk ids, and "partial" with nothing missing.
- M: temperature 0, recorded in settings.
- M: turn off sending while the app is working (check in the build).
- M: the browser-test server uses the real `data/` folder and today's date. Give it a temporary folder, `APP_TODAY` and a prepared stand-in index.
- L: show document text without bold, or make the reader keep bold.
- L: AC4.1.1 shows the whole chunk, which can start mid-sentence because of overlap. Decide it with the step 6 snippet point.
- M: checks for icons, the 320-pixel line and the 44-pixel tap height, and in step 5 the `tel:112` link and emergency colours.
