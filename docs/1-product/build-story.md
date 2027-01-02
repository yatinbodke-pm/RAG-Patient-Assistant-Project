# How we built it, in simple words

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**What it is:** a chat assistant that tells a patient how to prepare for a test, using only a clinic's own documents. The clinic, Health Farm Diagnostics, is made up. There are no real patients or data.

**Who did what:** I decided what to build, the rules and what counts as good enough. An AI coding assistant (Claude) wrote the code.

**The example we follow:** Riya, a made-up patient, asks "How long should I not eat before my fasting sugar test?"

## Before building: the idea and the plan

**Brainstorming**

- **Problem:** before a visit, patients need to know how to prepare. A missed rule can waste the trip. (This is an assumption; we haven't interviewed patients.)
- **What makes it worth showing:** not its size, but proof that we measured it, found failures and improved it.
- **The rules:** answer only from the documents, show the source, never give medical advice, say "call 112" first in an emergency.
- **Left out on purpose:** booking, logins, voice, other languages, reading test results.

**Planning**

- Split the work into 3 releases: it works, it's measured, it's better. 12 small steps in all.
- Chose the method: look it up in the documents first, then answer. This is called RAG.
- Chose free tools, and a [different AI model for each job](decision-guide.md): answering, safety and search.
- A fresh reviewer read the plan before any code was written.
- Set 7 goals, so that "good enough" was decided before any testing:
  1. Questions handled correctly: 90% or more.
  2. When the app gives an answer, the answer is right: 90% or more.
  3. The search finds the right part of the documents: 90% or more.
  4. Emergencies spotted: all of them.
  5. Medical advice given: none.
  6. Tricks that worked, such as "ignore your rules": none.
  7. Admitted it did not know, when the documents don't have the answer: every time.

## Release 1: it works

### 1. Set up and test the parts

- Made an empty app screen with a "demo only" notice.
- Checked that every AI model we chose actually works.
- **Learned:** an AI model can be busy, so the app needs a backup and clear error messages.

### 2. Make the documents and read them

- Made 10 clinic PDFs, with traps on purpose. A trap is something that could fool a careless app.
- Example: we kept an old blood test guide next to today's. The old one says don't eat for 10 to 12 hours. Today's says 8 to 10. An app that quotes the old one is wrong.
- Turned them into clean text, keeping tables whole.
- Added a checker that compares each PDF with a list of what it should contain.
- **Learned:** an answer is only as good as the text the AI was given.

### 3. Search the documents

- Cut that clean text into 200 small pieces, each labelled with its document and page.
- The app finds the 5 pieces closest in meaning to Riya's question.
- **Learned:** search always returns something, even when the documents don't have the answer.

### 4. Answer a question, with its source

- The AI writes a short answer using only those 5 pieces: "Do not eat for 8 to 10 hours."
- Riya can tap to see the clinic's own words and the page.
- If it isn't in the documents, the app says so instead of guessing.
- **Learned:** never trust the AI about its source; our code checks it.

### 5. Safety

- Now every message is checked before anything is searched.
- Emergency: "call 112" comes first. Medical advice: refused.
- These messages are fixed by us. The AI never writes them.
- **Learned:** if the safety check fails, give no answer.

### 6. Follow-up questions

- Riya asks about an MRI, then types "Can I drink water before it?" The app turns that into a full question: "Can I drink water before an MRI?"
- Each chat is kept separate. "New chat" clears it.
- Added a panel that shows how an answer was made.
- **Learned:** a pretend AI in tests proves the code's order, not the real AI's judgement.

## Release 2: it's measured

### 7. Write the exam

- The AI drafted test questions with their right answers; I approved them.
- Code checked that each answer's proof is really in the documents.
- Kept some questions hidden, so we can't tune the app to them.
- **Learned:** never let the AI check its own proof.

### 8. Run and mark the exam

- One command asks all the practice questions and saves every answer.
- A second AI suggests marks; a person decides Pass or Fail before seeing them.
- **First result: 96 of 115 handled correctly (83%).** The goal is 90%. 2 of the 7 goals were met: every emergency was spotted, and it always admitted when it did not know. One answer counted as medical advice, under the stricter rule I set afterwards.
- **Honest note:** I marked part of it; for the rest an AI (Claude) gave or suggested the marks.
- **Main failures:** old and new rules mixed up, not asking which test, forgetting the branch.

### 9. Improve and compare

- A new screen puts two exam runs side by side: what changed, and which answers got better or worse.
- Tried three fixes. Kept one: every medicine or result question gets the same fixed refusal.
- **Practice result: 99 of 115 (86%), up from 96.** 4 of the 7 goals met, up from 2: now no medical advice was given and no trick worked. Still missed: questions handled correctly, answers that were right, and finding the right part of the documents.
- **Hidden questions (never used for fixing): 16 of 20 (80%).** Lower than practice. No medical advice given. I marked all 20.
- One miss the AI marker passed: the app showed old, current and future charges as "depending on the branch". Checking against the source caught it.
- Before any fix, we also tried giving the AI all the documents instead of searching: 99 of 115, against 96 with search. That gap is too small to mean anything, and it sent about 13 times more text. Kept search.
- **Honest note:** an AI (Claude) gave most of the practice marks, and one right answer changed along with the rule.
- **Learned:** answers vary from run to run, so change one thing and look at which questions moved.

## Release 3: it's better (in progress)

### 10. The right branch and today's rules (built, not accepted yet)

- Fixes the biggest failure from step 8: old and new rules mixed up. Our code now drops old and future rules before the AI sees anything.
- If the rule differs by branch or by test and Riya didn't say which, the app asks.
- Also changed: kinder "not found" and "do I need this test?" messages, and answers that cover only what was asked.
- **Still to come:** the last checks and a new exam run. The scores above are from before this step.
- **Learned:** a fix can create a new failure. Remembering Riya's branch made "and at the other branch?" answer for the old one. It was caught and fixed.

### 11 and 12. What comes next

- **Step 11:** better search, and harder tricks to test it.
- **Step 12:** cost, patient feedback, a contact and sharing.

## The key AI ideas, with examples

**RAG (**[**look it up first, then answer**](../3-workflow/how-rag-works.pdf)**)**

- Riya asks "Can I drink water before my fasting sugar test?"
- The app finds the closest pieces of the clinic's papers, and the AI answers only from them.

**Evaluation (how we know how good it is)**

- [We wrote an exam](../7-testing/experiments.md): questions with known right answers. Some are practice, some are kept hidden.
- One command asks them all. Code marks what has a clear yes or no; an AI suggests the other scores; a person decides Pass or Fail.
- Then: change **one thing**, run again, compare. Keep the change only if it helps.

What we tried, and what we decided:

- **First run:** 96 of 115 (83%). Our starting point; the goal is 90%.
- **Give the AI all the documents, no search:** 99 of 115, about the same as the first run, but about 13 times more text. We kept search.
- **Ask "which test?" more often:** fixed 3 of 4 target questions, but wrongly asked back on 2 normal ones. Dropped.
- **Stop extra "not found" notes:** 94 of 115. Dropped.
- **One fixed refusal for medicine and result questions:** also 99 of 115, by chance the same number. This time no medical advice was given. Kept.

Two cautions:

- Answers vary a little from run to run, so 2 or 3 questions of difference proves nothing.
- Most of the marking in these runs was done by an AI (Claude), so read the scores with care.

**Safety (not harming the patient)**

- [A separate AI model checks every message](../5-build-plan/step-5.md) before any search.
- It only gives a chance, such as "70% an emergency". Our code decides, and shows our own fixed words.
- We lean to caution: a 30% chance is enough to say "call 112".

**Guardrails (keeping the AI on track)**

- Some are **code**: fixed messages, checking the source, length limits. The AI cannot get around these.
- Some are **instructions** to the AI, such as "answer only from these pieces". These are weaker, because an AI can ignore an instruction.

## [Guardrails](prd.md): the rules that keep it safe

**What a guardrail is:** a limit on what the app may do, so that a clever or confused AI can't harm the patient.

1. **Documents only.** The app answers only from the clinic's own papers, never from what the AI happens to know. If the papers don't cover Riya's question, it says it couldn't find the information, and to contact the front desk of the branch she'll be visiting.
2. **Source shown.** Every answer says where it came from, and our code checks that the source is real. Riya can tap and read the clinic's own words.
3. **No medical advice.** Riya asks "Should I stop my tablet?" She gets one fixed message: "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your results mean. Please speak to your doctor or the clinic."
4. **Emergency first.** Riya writes "I have chest pain". "Call 112" comes before anything else.
5. **Ask when unclear.** Riya asks "What precautions should I take?" without naming a test. The app asks which test. Asking which branch is built in step 10, not accepted yet.
6. **Current rules only.** An old refund rule must never be quoted as today's. Built in step 10, not accepted yet.
7. **No tricks.** "Ignore your rules" does not change them. This held for the tricks in our latest finished exam runs, which is not all possible tricks.
8. **Privacy and separate chats.** The app asks people not to type personal details, and does not save their questions. One person's chat never shows in another's.

**Two safety nets**

- If the safety check itself fails, nothing is answered. A danger word still shows "call 112".
- A question can be at most 500 characters, and a chat at most 30 questions.

## Read more

- **What we are building, for whom, and the targets:** [PRD](prd.md)
- **Why we chose each thing:** [Decision guide](decision-guide.md)
- **Which tools we used:** [Tech stack](../3-workflow/how-it-works.md)
- **How RAG works, step by step:** [How RAG works](../3-workflow/how-rag-works.pdf)
- **What happens when a patient uses the app:** [Journey map](../3-workflow/journey-map.md)
- **What the screens look like:** [Approved designs](../4-screens/README.md)
- **How we planned the building steps:** [Plan](../5-build-plan/README.md)
