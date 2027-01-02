# Step 10: Right branch and current policy (risk: High, AI and data)

**Explain first** (from the plan check): the branch a patient names is remembered for that chat.

- **S10.1** As a patient, I want the rule for my branch, so that I don't follow the wrong one. (PRD-S4)
  - AC10.1.1 Given I ask "How do I prepare for an MRI?" without a branch, when rules differ, then I get M-WHICHBRANCH listing only Lakeside and Hilltop.
  - AC10.1.2 Given I reply "Hilltop", when it answers, then it uses the Hilltop guide and remembers the branch for this chat.
  - AC10.1.3 Given the rule is the same everywhere, when I ask, then it does not ask for a branch.
  - AC10.1.4 Given I name a branch with no chapter on that topic, when I ask, then I get M-NOTFOUND, not another branch's rule.
- **S10.2** As a patient, I want today's policy, so that I don't follow an old one.
  - AC10.2.1 Given old, current and future cancellation policies, when I ask on 15 Jan 2027, then only version 2 is searched and shown.
  - AC10.2.2 Given the date is 1 Apr 2027, when I ask, then only version 3 is used.
- **S10.3** As a patient, I want to be asked which test, so that I don't get another test's rule. (Added by Yatin, 1 Jan 2027)
  - AC10.3.1 Given the rules the answer would use differ between tests and I named none, then I get M-WHICHTEST.
  - AC10.3.2 Given they concern one test, or the same rule, then it does not ask.
  - AC10.3.3 Given I was just asked M-WHICHTEST, then it does not ask again.
- **Mechanism:** dates are filtered in Chroma before ranking (start date on or before today, end date on or after today), never by the AI. Add a `branch` choice question to the safety call (the four branches or "none named"). If the best chunk's topic has chapters for two or more branches (counted from the register, for today's date) and none is named, ask. If one is named, search only `all` plus that branch. A named branch is saved in `chat.branch` and used until the patient names another. After M-WHICHBRANCH, a bare reply such as "Hilltop" is joined to the waiting question by the rewrite.
- **Files:** change `search.py`, `store.py`, `safety.py`, `rewrite.py`, `chat.py`, `schema.py`, `fake_ai.py`, `app/chat_app.py`, `tests/unit/test_safety.py`, `tests/e2e/test_journeys.py`; create `tests/integration/test_right_rule.py`.
- **Data changes:** none; labels exist since step 2.
- **Tests:** `test_ac10_1_1` to `test_ac10_2_2`. Live: a practice run compared with the end of release 2.

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: code rule: if a topic has branch chapters but none for the named branch, show M-NOTFOUND.
- M: check the branch rule on every chunk found, not only the best one.
