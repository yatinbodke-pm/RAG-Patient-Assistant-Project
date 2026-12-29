# Step 7: Exam sheet (risk: Normal)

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
- **Also:** 10 multi-question chats of 3 to 5 turns in `exam/chats.csv`, approved by Yatin. No question copies a starter question.
- **Files:** create `app/exam_app.py`, `src/exam/{__init__,draft,questions}.py`, `exam/{sections,drafts,practice,hidden,chats}.csv`, `tests/unit/{test_draft,test_questions}.py`, `tests/integration/test_exam_screen.py`; change `Makefile`, `tests/e2e/test_journeys.py`.
- **Data changes:** the exam CSV format in Data model.
- **Tests:** `test_ac7_1_2` to `test_ac7_3_4`, including `test_ac7_1_4`; J5 in the browser. AC7.1.1 is live.

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: draft only from documents current on 15 Jan 2027.
- M: say how a quote from a table is written, and what happens when a quote falls across two chunks. As written, AC8.2.1 would mark both as not found.
- M: say who drafts and approves `chats.csv`, and which run uses it.
- M: tests for the exam screen's empty and error texts (steps 7 to 9).
- M: save CSV files through a temporary file, so a crash loses nothing.
- L: say what happens with more than 80 approved questions; compare unrounded percentages.
