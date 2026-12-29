# Step 12: Cost, feedback, contact and sharing (risk: Normal; release 3 done)

- **S12.1** As a reviewer, I want time and cost per answer, so that I can judge if it could run for real.
  - AC12.1.1 Given an answer, when I open "How this answer was made", then I see seconds, tokens and "Free here. About ${cost} on Google's paid tier (prices checked {date})".
- **S12.2** As a patient, I want to rate an answer or reach a person, so that I am not stuck. (PRD-S6)
  - AC12.2.1 Given an answer, when I tap thumbs up or down, then M-THANKS shows and `data/feedback.jsonl` gets the time, rating, outcome and document ids, never the question or answer.
  - AC12.2.2 Given M-NOTFOUND, M-ADVICE or M-ERROR, when it shows, then the made-up contact shows below: "Front desk (made up): frontdesk@healthfarm.example, 8 am to 6 pm."
- **S12.3** As the owner, I want a simple way to share the demo, so that I can show it to a reviewer.
  - AC12.3.1 Given the README's "Share with a reviewer" section, when I follow it, then a temporary link opens the patient app, the exam screen is not reachable from it, and Ctrl+C ends it.
- **Then:** final practice run, one hidden run, targets met or the gap explained in the PRD. Offer the `end-user` agent, `/audit-code`, a recorded video and the case study.
- **Files:** create `src/assistant/feedback.py`, `tests/unit/{test_feedback,test_cost}.py`; change `config.py` (prices), `messages.py`, `app/chat_app.py`, `README.md`, `docs/1-product/prd.md` (results), `tests/integration/test_chat_screen.py`, `tests/e2e/test_journeys.py`.
- **Data changes:** adds `data/feedback.jsonl`.
- **Tests:** `test_ac12_1_1`, `test_ac12_2_1`, `test_ac12_2_2`; J7 in the browser. AC12.3.1 by hand; ask Yatin before starting a link.

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: which replies get thumbs, what a second tap does, and whether M-PARTIAL shows the contact.
- L: give the contact line an ID in Fixed messages.
- L: name the step that sets the speed and cost targets.
