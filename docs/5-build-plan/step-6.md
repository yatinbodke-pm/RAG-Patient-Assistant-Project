# Step 6: Chat memory and "How this answer was made" (risk: High, AI; release 1 done)

- **S6.1** As a patient, I want to ask follow-up questions, so that I don't repeat myself. (PRD-S7)
  - AC6.1.1 Given I asked about a fasting sugar test, when I ask "What precautions should I take?", then the answer is about that test and names it. Every follow-up answer names its test.
  - AC6.1.2 Given I then ask about an MRI, when I ask "Can I drink water before it?", then the answer is about the MRI, and M-WHICHTEST does not show.
  - AC6.1.3 Given both, when I ask "And for my first test?", then the answer is about the fasting sugar test.
  - AC6.1.4 Given no test was named, when I ask "What precautions should I take?", then I get exactly M-WHICHTEST. When I reply "MRI", then my question is answered for the MRI.
  - AC6.1.5 Given the rewrite fails, when I ask a follow-up, then I get M-ERROR, never an answer to the unclear question.
  - AC6.1.6 Given I asked about an HbA1c test, when I ask "Is 9 bad?", then I get exactly M-ADVICE and no search runs.
- **S6.2** As a patient, I want my chat kept apart, so that nobody else sees it.
  - AC6.2.1 Given two tabs chat at the same time, when each asks "Can I drink water before it?" about a different test, then each gets its own answer and sees only its own messages.
  - AC6.2.2 Given a chat, when I tap "New chat" or refresh, then the messages are gone, M-GREETING shows and the chat has a new ID.
  - AC6.2.3 Given 30 questions in one chat, when I try to send another, then M-CHATLIMIT shows and nothing goes to Google. Empty or too-long messages don't count towards the 30. If the message holds a word from the emergency list, M-EMERGENCY shows first.
- **S6.3** As a reviewer, I want to see what was looked up, so that I can judge how it works. (PRD-S3)
  - AC6.3.1 Given an answer, when I open M-WHERE and then M-HOWMADE inside it (both closed until tapped), then I see the question it searched for, the safety probabilities, and each chunk's text, PDF title, version, start date, chapter, section, page and similarity. The version shown is the one actually used, even if it is outdated. The patient's part of the panel does not show it.
  - AC6.3.2 Given nothing was good enough, when I open M-HOWMADE, which then sits directly under M-NOTFOUND, then M-NOCHUNKS shows.
- **Mechanism:** with history, `rewrite.py` returns `standalone_question`, `test_name`, `unclear`. `unclear` means the answer depends on the test and neither the question nor the chat says which. With history, ask which test only if `unclear`, and ignore `needs_test`, because the first safety check sees one message without the chat. After a rewrite, the safety check runs again on `standalone_question` with the same cut-offs. If it fails, follow AC5.2.3. M-EMERGENCY never shows twice for one message. With no history, ask if P(needs_test) ≥ `NEEDS_TEST_AT`.
- **Files:** create `src/assistant/rewrite.py`, `tests/unit/test_rewrite.py`, `tests/integration/test_memory.py`; change `chat.py`, `safety.py`, `schema.py`, `fake_ai.py`, `app/chat_app.py`, `tests/e2e/test_journeys.py`.
- **Data changes:** none; chats stay in memory.
- **Tests:** `test_ac6_1_1` to `test_ac6_3_2`; J3 (two tabs) and J4 in the browser. Live: a five-message follow-up chat.
- **After:** offer the `end-user` agent (milestone).

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: AC6.3.1 says each chunk's text; the approved screen shows a short snippet. Pick one.
- L: say which safety check's numbers M-HOWMADE and the exam results show.
- The live chat check runs with `make chat-check` (named in step 3).
