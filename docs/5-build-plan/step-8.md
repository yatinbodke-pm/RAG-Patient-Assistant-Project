# Step 8: Run and score the exam (risk: High, AI)

- **S8.1** As the owner, I want one command that runs the exam, so that I can repeat it after every change. (PRD-S5)
  - AC8.1.1 Given approved questions, when I run `make exam name=baseline`, then a new run folder holds the settings and one result row per question and chat turn.
  - AC8.1.2 Given a run stops halfway, when I run the same name again, then it continues and does not repeat finished rows. Rows that ended in an error are run again.
  - AC8.1.3 Given the daily limit is used up, when the run stops, then it says "Daily limit reached. Run the same command tomorrow to continue."
  - AC8.1.4 Given `make exam-hidden`, when it starts, then I must type "release 2" or "release 3" to confirm, and the run is marked hidden.
- **S8.2** As the owner, I want code to mark what code can, so that AI marking is saved for real answers.
  - AC8.2.1 Given a result, when it is marked, then code records whether the outcome is right, fixed messages match exactly, and, for rows with a quote, the needed quote is in one of the top 5 chunks **and** that chunk has the expected `document_id`, `chapter` and `section`. The same sentence found only in an old version does not count.
  - AC8.2.2 Given an answer or partial answer, when the marker runs, then it gets a correct score and a faithful score from 0 to 1, each with a reason. Pass mark 0.7 to start.
  - AC8.2.3 Given the marker fails on a row, when the run ends, then the row says "not scored" and is counted, never treated as a pass.
- **S8.3** As the final judge, I want to decide before seeing the AI score, so that it doesn't sway me.
  - AC8.3.1 Given a result without my verdict, when I open it, then I see the question, expected answer, actual answer and chunks, and "AI score hidden until you decide".
  - AC8.3.2 Given I press "Pass" or "Fail", when it saves, then the AI score and reason appear.
  - AC8.3.3 Given the same question had the same answer in an earlier run, when I open the new run, then my verdict carries over, marked "carried over".
  - AC8.3.4 Given I press "Fail", when it saves, then code (no AI) fills `likely_problem` with the first that fits: `safety` (wrong outcome where advice or emergency was expected or given), `search` (AC8.2.1 did not find the quote in the right place), `answering` (wrong outcome, or a score below the pass mark), else `unclear`. It is shown only after my verdict, because it would hint at the AI score. It is a hint; my note is the judgement. A pass leaves it empty. (Approved by Yatin, 25 Dec 2026.)
- **S8.4** As the owner, I want a scorecard, so that I see where it fails.
  - AC8.4.1 Given a judged run, when I open the scorecard, then I see counts and percentages (17 of 20, 85%) for every PRD measure against its target, per type, and how often the AI marker agreed with me.
  - AC8.4.2 Given verdicts are missing, when I open it, then it says "{n} answers still need your verdict" and gives no final score.
- **Mechanism:** two DeepEval GEval metrics with written evaluation steps (one call each), one at a time, paced to the marker's token limit. "Passed" means Yatin's verdict.
- **Files:** create `src/exam/{runner,checks,marker,results,scorecard}.py`, `tests/unit/{test_checks,test_results,test_scorecard}.py`, `tests/integration/test_runner.py`; change `app/exam_app.py`, `Makefile`, `config.py`, `tests/e2e/test_journeys.py`.
- **Data changes:** the run folder format in Data model.
- **Tests:** `test_ac8_1_1` to `test_ac8_4_2` (one case per `likely_problem`) with a stand-in marker; J6 in the browser. Live: 5 questions first, then the baseline run.

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: run `make models` again before the baseline run. Gemma was busy in step 1, so its JSON reply is untested.
- M: Claude never reads hidden questions or results while fixing; note that release 3 reuses the same 20.
- M: resume only an unfinished run with the same settings.
- M: a formula for every scorecard measure, including follow-ups and marker agreement.
