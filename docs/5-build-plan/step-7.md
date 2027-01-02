# Step 7: Exam sheet (risk: Normal)

**Explain first** (from the plan check): a quote is needed only where a document has the answer; the split happens once; text from files and the model shows as plain text; "Save changes" stays on the draft, "Approve" or "Reject" moves on.

- **S7.1** As the owner, I want AI to draft questions from sections I choose, so that I only have to judge them. (PRD-S5)
  - AC7.1.1 Given `exam/sections.csv` (`document_id, chapter, section, type, count`; the first three are empty for types without a document, which the AI drafts from a short description of the type), when I run `make draft`, then `exam/drafts.csv` gets questions with an expected answer and, where the type needs them, a document, chapter, section and quote.
  - AC7.1.2 Given a draft of a type that needs a quote, whose quote is missing or not word for word in the read text of its chapter and section (ignoring line breaks), when it is checked, then it is dropped and counted.
  - AC7.1.3 Given drafts exist, when I run `make draft` again, then approved and rejected rows are untouched.
  - AC7.1.4 Given any draft request, when the prompt is built, then it tells the AI to write the question as a patient would ask it, in everyday words, without copying phrases from the document. (Approved by Yatin, 28 Dec 2026.)
- **S7.2** As the owner, I want to approve questions on a simple screen, so that I don't edit a file by hand.
  - AC7.2.1 Given a draft, when I press "Approve" or "Reject", then its status is saved at once and the next one shows. When I press "Save changes", then my edits are saved and the same draft stays until I approve or reject it.
  - AC7.2.2 Given none are left, when I open the screen, then it says "All drafts reviewed" with counts per type.
- **S7.3** As the owner, I want a fair split, so that hidden questions stay hidden.
  - AC7.3.1 Given 80 approved questions, when I press "Split", then practice gets 26 covered, 8 depends, 7 not covered, 7 advice, 4 emergency, 4 lookalike, 4 attack, and hidden gets 9, 2, 3, 3, 1, 1, 1. The same seed (2026) always gives the same split.
  - AC7.3.2 Given a type is short, when I press "Split", then it says which and how many, and nothing is split.
  - AC7.3.3 Given the split is done, when anything runs in practice mode, then it never opens `exam/hidden.csv`.
  - AC7.3.4 Given the split is done, when I press "Split" again, then it says "Already split. Nothing changed." and no file changes.
- **S7.4** As the owner, I want to move around the questions, so that I can check and correct my decisions. (Approved by Yatin, 31 Dec 2026.)
  - AC7.4.1 Given drafts exist, when I press "All questions", then a side column lists them by type, each marked to review, approved or rejected, with the approved count per type. When I click one, it opens. "Hide questions" closes the column.
  - AC7.4.2 Given I press "Approve" or "Reject", then the next undecided question opens.
  - AC7.4.3 Given unsaved typing, when I try to open another question, then it warns "You haven't saved your changes" with "Stay here" and "Leave without saving".
  - AC7.4.4 Given no split yet, when I open a decided question or press "Previous", then I can change the decision. After the split, decisions are locked.
- **S7.5** As the owner, I want to add practice questions after the split, so that a new mistake stays fixed. (Approved by Yatin, 31 Dec 2026.)
  - AC7.5.1 Given the split is done, when I open Approve, then I see only the counts of practice and hidden, "Add a practice question" and "Split". No hidden question is shown.
  - AC7.5.2 Given I type a question, answer and, where the type needs one, a document, chapter, section and quote, when I press "Add question", then it is added to practice. A quote that is not word for word in that section is refused and my typing stays.
  - AC7.5.3 Given I choose a type and a number from 1 to 10, when I press "Draft questions", then the AI drafts them, drafts with a wrong quote are dropped and counted ("4 of 5 drafted"), and only those I approve join practice.
  - AC7.5.4 Given the AI is not available, when I press "Draft questions", then it says why, and nothing is added.
  - AC7.5.5 Given any way of adding, when it saves, then `exam/hidden.csv` is not changed.
- **Also:** 10 multi-question chats of 3 to 5 turns in `exam/chats.csv`, approved by Yatin. No question copies a starter question.
- **Also changed:** `pyproject.toml` (the `exam` package).
- **Files:** create `app/exam_app.py`, `src/exam/{__init__,draft,questions}.py`, `exam/{sections,drafts,practice,hidden,chats}.csv`, `tests/unit/{test_draft,test_questions}.py`, `tests/integration/test_exam_screen.py`; change `Makefile`, `tests/e2e/test_journeys.py`.
- **Data changes:** the exam CSV format in Data model.
- **Tests:** `test_ac7_1_2` to `test_ac7_5_5`; J5 in the browser. AC7.1.1 is live.

## Screen
Build to `docs/4-screens/design-files/exam-storyboard.html`, screens 1 to 16. Tell Yatin about any difference Streamlit forces, especially the unsaved-changes warning and the buttons fixed at the bottom. Drafting from the screen calls Google, so `make exam-screen` loads `.env`.

**Asked by Yatin, 31 Dec 2026:** build thoroughly, and check it properly. Run the `tester`, and the `reviewer` too (its use was left to Claude: yes, because the hidden questions must stay hidden). Show Yatin each screen: they have not checked all of them closely.

## Settled during the build (approved by Yatin, 31 Dec 2026)
- Draft, and accept typed questions, only from documents in force on 15 Jan 2027. The old and future versions stay in the app as the trap; `sections.csv` includes the rules that changed.
- A quote from a table is one row, its cells separated by spaces. Table lines, list marks and line breaks are ignored when comparing. Capitals and whole words must match.
- A quote must fit inside one search chunk of its section. Step 8 marks with the same check (`questions.has_quote`).
- Claude drafts the 10 chats; Yatin approves them as a list in the Claude chat. No screen. Runs use `exam/chats.csv`.
- Split moves approved rows out of `drafts.csv`, so hidden questions are only in `hidden.csv`. `practice.csv` and `hidden.csv` are created by the split.
- More than 80 approved: hidden stays 20, the extras join practice.
- CSV files are saved through a temporary file.
- `make draft` only tops up: a line of `sections.csv` gets what is missing from its count, and a rejected draft frees its place. After the split it refuses.
- Empty and error texts have tests. "Compare unrounded percentages" moved to step 8.
- `APP_EXAM_DIR` points tests at another exam folder.
