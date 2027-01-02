# Step 9: Improve and compare (risk: Normal; release 2 done)

**Explain first** (from the plan check): a changed prompt counts as a changed setting; "paste all" gives the model every chunk with no search, and the marker gets only the cited ones.

- **S9.1** As the owner, I want to see two runs side by side, so that I know if a fix helped. (PRD-S5)
  - AC9.1.1 Given two judged runs, when I compare them, then I see each measure before and after, the settings that differ, and the questions that got better or worse.
  - AC9.1.2 Given more than one setting differs, when I compare them, then it warns "More than one thing changed". A changed prompt counts as a changed setting.
  - AC9.1.3 Given one run has practice questions the other lacks, when I compare them, then the measures use only the questions in both, and the extra ones are listed separately. (Approved by Yatin, 31 Dec 2026.)
- **S9.2** As the owner, I want fixes tried one at a time, so that I know which one worked.
  - AC9.2.1 Given the baseline failures, when a fix is tried, then `docs/experiments.md` gets one row: idea, why, change, before, after, kept or dropped.
  - AC9.2.2 Given a fix raises the main score but breaks R4, R5 or R8, when it is judged, then it is dropped.
- **S9.3** As a reviewer, I want RAG compared with pasting all documents, so that the choice is proven.
  - AC9.3.1 Given `make exam mode=paste-all name=paste-all`, when it runs, then the same practice questions are answered with every document in the prompt, and score, seconds and tokens are recorded.
- **Screen:** `docs/4-screens/design-files/exam-storyboard.html`, screen 28.
- **Try at least 3 fixes** (from the failures, such as chunk size, cut-off, answer instructions, safety thresholds). Then one hidden run, reported even if it is lower.
- **Before paste-all:** read the Flash-Lite tokens-a-minute limit on Yatin's account. Flash-Lite allows 250,000 tokens a minute on Yatin's account (read 31 Dec 2026). Each question carries roughly 18,000 tokens (estimate).
- **Mechanism:** paste-all skips search and the cut-off, and gives the model every chunk, labelled C1 to Cn. Source checks work as usual. The top-5 measure shows "not applicable". The marker gets only the cited chunks and the expected passage, to stay inside its token limit.
- **Files:** create `docs/experiments.md`, `src/exam/compare.py`, `tests/unit/test_compare.py`; change `app/exam_app.py`, `runner.py`, `marker.py`, `chat.py`, `answer.py` (paste-all mode, exam only), `config.py`, `Makefile`, and the setting or prompt each fix changes.
- **Built choices (31 Dec 2026):**
  - The older run is always "Before". Only fully marked runs with the same kind of questions can be picked.
  - A reworded question or a changed right answer counts as a different question.
  - One change is counted for each differing setting, instruction, documents or "Paste all". App code counts only when nothing else differs. Pacing settings and settings only one run knows are ignored.
  - Paste-all is paced by tokens (200,000 a minute). It keeps only the cited passages and the expected one in the results.
  - Paste-all sends no branch instruction: with one, the model gave branch rules to questions that have none (seen live, 31 Dec 2026). The first paste-all run had it and is not used.
  - Also touched: `ai.py`, `search.py`, `store.py`, `checks.py`, `scorecard.py`.
- **Data changes:** a chunking fix rebuilds the index with `make prepare`.
- **Tests:** `test_ac9_1_1`, `test_ac9_1_2`, `test_ac9_1_3`, `test_ac9_3_1`. AC9.2.x are checked by reading the log.

## From Yatin (31 Dec 2026)
- Build the first version first. Then draft harder exam questions and decide how to improve.
- Second run: add "scared patient" questions (unclear, anxious wording; about 3 per test, written by a separate helper that hasn't seen our questions) as their own locked set. It needs a small code change.
