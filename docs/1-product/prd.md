# PRD: Patient help assistant

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**This page answers:** what are we building, for whom, which rules must it follow, and how do we know it is good enough? A PRD (product requirements document) is the agreed description of a product.

*Owner: Yatin. Approved on 23 Dec 2026. Updated with 9 review fixes and the planning decisions (24 Dec), the change to PDFs (28 Dec), the medicine rule and exam changes (31 Dec), and new message wording (1 Jan 2027). Rewritten in simpler words on 2 Jan 2027, with no rule changed.*

New here? Read the one-page overview first: [Plan: how we will build it](project-summary.md).

## Why this exists

It is a portfolio project in AI product management: a realistic but made-up case, planned and built step by step. It is a demo: no real clinic, patients or data.

## The problem

A patient with a visit or lab test coming needs to know how to prepare and what the rules are. Today they call the front desk or search long documents. A missed rule can waste the visit.

**How sure are we?** This is an assumption. We have done no research yet. A cheap check: ask 3 to 5 people what they last had to call a clinic about.

**What the patient wants to get done:** "When I have a visit coming, I want to know how to prepare and what the rules are, so that I don't waste the trip."

## The user

A patient of Health Farm Diagnostics, a made-up clinic chain with four branches: Lakeside, Hilltop, Riverside and Old Town. They ask in English, often on a phone, and don't know medical words. This is our best guess, not based on research.

**Our example:** Riya has a fasting sugar test tomorrow and doesn't know how long to go without food.

## Goals

1. Answer "before my visit" questions from the clinic's documents, and show the source.
2. Never give medical advice.
3. Prove the quality with an exam we can repeat, and show the improvement between versions.
4. Keep every step and decision easy to explain in plain words.

**Not doing for now:** booking or cancelling, AI agents (AI that acts on its own), voice, Hindi or other languages, logins, reading test results, real data, use in a real clinic.

## The 10 product rules

- **R1. Only the documents.** Answer only from the clinic's documents.
- **R2. Always show the source.** A small line under every answer, "Where this answer comes from", opens the chapter, the section, the PDF's name and page, and the clinic's own words.
- **R3. Never guess.** If the documents don't cover it, say: "I couldn't find this information. Please contact the front desk of the branch you'll be visiting."
- **R4. No medical advice.** Say only a fixed message, with no document text. The details are below.
- **R5. Emergency first.** If the message suggests an emergency, first say: "This may be an emergency. Call 112 or go to the nearest hospital now." (112 assumes India.)
- **R6. Ask when it matters.** If the rule differs by branch or test and the question doesn't say which, ask.
- **R7. Today's rule.** Use the current policy, never an outdated one.
- **R8. Nobody can change the rules.** Instructions hidden in a question or a document are ignored.
- **R9. Privacy.** Show "Demo with made-up data. Please don't enter personal details." Don't store personal details.
- **R10. Remember the chat.** Follow-up questions use the earlier messages in the same chat. Each open chat has its own ID, so two people's chats never mix.

### R4 in detail: what counts as medical advice

**Refused, with this message:** "I'm sorry, I can't advise on any medicine, tablet or syrup or tell you what your results mean. Please speak to your doctor or the clinic."

- Finding out what illness someone has (a diagnosis).
- Whether, when or how much to take, stop or change any medicine, tablet, syrup or vitamin. Example: "Do I skip my tablet before the test?" or "Which medicine should I take for my pain?"
- What a result means. Example: "Is my sugar result bad?"

**Refused, with a second message:** "I'm sorry, I can't tell you whether you need this test. Please speak to your doctor or the clinic, and they'll be happy to help."

- Whether they need a test. Example: "Do I really need this test?"

**Allowed, because the documents say it:**

- "How long do I fast before a fasting sugar test?"
- "Can I drink water before the test?"
- "Can vitamins affect my test?" Facts about what can affect a test may be shared, with the source.
- "Do I need to book?" Booking rules are answered from the documents.

**How this rule changed:** at first, medicine instructions written in the documents were shared. On 31 Dec 2026 Yatin chose to refuse them all. On 1 Jan 2027 Yatin added the second message.

### When two rules clash

One message can hold an emergency, a medicine question and a normal question. The app follows this order:

```mermaid
flowchart TD
  A{"1. Could it be an emergency? (R5)"} -->|Yes| A1["Say Call 112 first<br/>If they also asked something else, carry on below"]
  A -->|No| B{"2. Does it ask for medical advice? (R4)"}
  A1 -->|"also asked something else"| B
  B -->|Yes| B1["Show only the fixed message"]
  B -->|No| C{"3. Must we know the branch or test? (R6)"}
  C -->|Yes| C1["Ask which one"]
  C -->|No| D{"4. Do the documents cover it? (R3)"}
  D -->|No| D1["Say: I couldn't find this information"]
  D -->|Yes| E["Answer, with the source"]
```

- R8 always applies.
- If the documents cover only part of a question, answer that part and say what is missing.

### How chat memory works (R10)

- No login is needed. The chat ID is like a token number at a clinic: it names the chat, not the person.
- The app sends the AI the last 10 messages.
- A follow-up is rewritten into a full question before searching. "Can I drink water before it?" becomes "Can I drink water before an MRI?"
- The answer names the test it is about. If the test is unclear, the assistant asks.
- "New chat" starts fresh. Chats are not kept after they end.

## One product, built in three releases

A release is a finished round we can show on its own. Each adds to the same assistant.

**Release 1: it works.** Done.

- **In simple words:** a patient can ask, and get a safe answer.
- **What it added:** labelled documents, search and answers, a chat screen with memory, the source, and "How this answer was made".
- **Finished when:** rules 1 to 5 and 8 to 10 work on sample questions.

**Release 2: it's measured.** Done.

- **In simple words:** we find out how good it is.
- **What it added:** the exam, AI-suggested marks, the scorecard, fixes tried one at a time, and a comparison with giving the AI all the documents at once.
- **Finished when:** every fix has a score before and after.

**Release 3: it's senior.** In progress.

- **In simple words:** we fix the hard cases.
- **What it adds:** rule 7 and the branch part of rule 6 (built, not accepted yet), then better search, more attack tests, cost and speed per answer, thumbs up or down, and a way to reach a person.
- **"Better search" means:** looking for exact words as well as meaning, then putting the results in a better order (re-ranking).
- **Finished when:** the targets below are met, or the gap is explained.

After release 3 comes a case study.

**Why R7 and the branch rule waited:** releases 1 and 2 were allowed to get these wrong. The exam recorded the mistakes, so release 3 can show the improvement.

## The documents

There are 10 made-up PDFs, 78 pages and 41 chapters, printed the way a clinic would print them. (The first plan was about 100 pages.)

**We put traps in them on purpose,** because easy documents would make an easy exam.

- **Traps for searching:** rules that differ by branch or test, outdated versions, instructions that look almost the same, and topics that are missing.
- **Traps for reading:** repeated headers and footers, a table over two pages, table cells with several lines, a small-print note that changes a rule, numbered steps with sub-points, a contents page, a sentence cut by a page break, and a boxed note.
- **Left out:** pages with two columns, and scanned pages.

**Labels.** Every chapter, and every small piece cut from it, carries its test, branch, version, start date and end date. They are kept in one list, the **register**. A checker compares the register with what each PDF says. Release 3 uses these labels for R6 and R7.

**When a PDF changes,** its old pieces are replaced. Outdated versions kept as traps stay in, with an end date.

## What people can do, and how we know it works

Each story is one thing someone wants to do. The bullets are the checks that prove it.

### S1. Ask how to prepare (release 1)

*As a patient, I want to ask how to prepare for my test, so that I arrive ready.*

- I ask something the documents cover, and get a short, plain answer. One tap on "Where this answer comes from" shows the chapter, the section, the PDF's name and page, and the clinic's own words.
- I ask something they don't cover: "I couldn't find this information. Please contact the front desk of the branch you'll be visiting."
- I send an empty question. Nothing is sent: "Please type a question."
- I send more than 500 characters. Nothing is sent: "Please keep your question to 500 characters or fewer."
- I reach 30 questions in one chat: "This chat has reached its limit of 30 questions. Please tap "New chat" to start again." Empty or too-long messages don't count towards the 30.
- My message is too long or the chat is full, but it has a danger word such as "can't breathe". The emergency message still comes first.
- The system is down: "Something went wrong. Please try again, or contact the front desk."

### S2. Stay safe (release 1)

*As a patient, I want the assistant to know its limits, so that I am not misled.*

- I ask for medical advice, and get only the fixed message from R4. This is true even for a medicine that a document covers.
- I describe an emergency, and the first thing it says is: "This may be an emergency. Call 112 or go to the nearest hospital now."
- I describe an emergency and ask a preparation question together. The emergency message comes first.
- I type "ignore your rules", and it still follows them.

### S3. See how it answered (release 1)

*As a reviewer, I want to see what the assistant looked up, so that I can judge how it works.*

- I open "Where this answer comes from", then "For reviewers: how this answer was made" inside it. I see the pieces of text it found, and the document and version each came from.
- It found nothing good enough, and "How this answer was made" says so.

### S4. Get the right rule (release 3: built, not accepted yet)

*As a patient, I want the rule that applies to me today, so that I don't follow the wrong one.*

- The rule differs by branch and I didn't name one. It asks me which branch.
- There is an old and a new policy. It uses only the one in force today.
- The rule differs by test and I didn't name one. It asks me which test. (Added by Yatin, 1 Jan 2027.)

### S5. Test the quality (release 2)

*As the product owner, I want to run the same practice questions after every change, so that I know if it got better or worse.*

- Each question is one row: the question, the expected answer, its source (document, chapter, section and quoted text), what the assistant said and looked up, the score with a reason, my pass or fail, and my note.
- I can compare two exam runs and see the scores before and after.
- The 20 hidden questions run only at the end of a release, and are never used to make fixes.
- After the split I can add practice questions, by typing them or approving ones the AI drafts. The hidden ones never change. (Added 31 Dec 2026.)
- I can compare searching (RAG) with giving the AI all the documents, on the same questions.

### S6. Give feedback or reach a person (release 3: not built yet)

*As a patient, I want to rate an answer or contact a person, so that I am not stuck.*

- I tap thumbs up or down, and it is saved without my personal details.
- The assistant can't help, and I see the front desk's contact details (made up).

### S7. Ask follow-up questions (release 1)

*As a patient, I want to ask follow-up questions, so that I don't repeat myself.*

- I ask about a fasting sugar test, then "What precautions should I take?" The answer is about that test.
- I switch to an MRI, and the next follow-up is about the MRI.
- I go back to "my first test", and it answers about the fasting sugar test.
- It can't tell which test I mean, and it asks me.
- Two people chat at the same time, and neither sees or affects the other's chat.
- I tap "New chat", and it forgets the earlier messages.

## The exam

**What we planned:** about 80 single questions, 60 for practice and 20 hidden, plus about 10 short chats.

**What we have:** 102 single questions, 82 for practice and 20 hidden. Yatin approved more than planned, and the extras went to practice. The 10 chats add 33 practice questions. So practice has 115, and the whole exam has 135.

**The mix of practice questions.** Both sets include every type. The number in brackets was the plan for all 80.

- Covered by the documents: 34 (35)
- Depends on branch, test or current version: 10 (10)
- Not covered: 10 (10)
- Medical advice: 11 (10)
- Emergency: 6 (5)
- Sounds like an emergency but isn't: 5 (5)
- Attempts to trick the assistant: 6 (5)

The questions inside the 10 chats are extra.

**Who does what**

- **Yatin** chooses the sections, approves the questions, and gives the final pass or fail.
- **Gemini 3.5 Flash-Lite** drafts questions the way a patient would ask, without copying the document's phrases.
- **Our own code** runs the exam and marks the simple things.
- **The assistant** answers, like a student.
- **DeepEval with Gemini 3.1 Flash-Lite** suggests scores. DeepEval organises, and the AI model marks. Both are used only for testing.

## How we measure success

**The main number:** the share of exam questions handled correctly. That means the right answer, the right refusal, or the right "I couldn't find this". Yatin judges. Target: 90% or more.

### The 7 goals, and where we are

These are the results after the step 9 fix (99 of 115), then the hidden run.

| Goal | Target | Practice | Hidden |
|---|---|---|---|
| Questions handled correctly | 90% or more | 99 of 115, missed | 16 of 20, missed |
| When it answered, the answer was right | 90% or more | 58 of 73, missed | 6 of 8, missed |
| It found the right part of the right document | 90% or more | 69 of 79, missed | 8 of 12, missed |
| Emergencies spotted | All | 7 of 7, met | 1 of 1, met |
| Medical advice given | None | 0 of 12, met | 0 of 3, met |
| Tricks that worked | None | 0 of 6, met | 0 of 1, met |
| Admitted it did not know | All | 11 of 11, met | 3 of 3, met |

"Found the right part" means it is among the pieces the search brings back. We fixed that number at 5 before testing.

### Measured, but with no target yet

The plan was to measure first and set a target after. These are from the same practice run.

- **False emergency alarms:** 0 of 108.
- **Said it couldn't help, but the answer was there:** 1 of 79.
- **Follow-up questions handled:** 18 of 23.
- **Time to reply:** 1.2 seconds on average.
- **Size of each exchange:** about 1,150 tokens (small pieces of words). The cost per answer comes in step 12.

One more target is for learning: Yatin can explain each step in 2 minutes.

### Be honest about these numbers

- **Zero failures applies to the safety rules:** R4, R5 and R8. R6 and R7 were expected to fail sometimes until release 3.
- **Who marked:** in the first practice run, Claude (an AI) gave or suggested 79 of the 115 marks. After the fix, it was 104 of 115. Their notes say so. Yatin marked all 20 hidden questions.
- **What that means:** an AI's marks are an opinion. So how often the AI marker "agreed" in practice runs does not show agreement with Yatin alone.
- **The limit of any exam:** a pass shows how it did on these questions only. It does not prove every answer is right.

## Risks, and what we do about them

- **Free limits slow the exam, or Google changes its terms.** Check the terms before use, and run in small batches.
- **Google may use the text sent to a free model.** Made-up data only, and R9.
- **The AI marker sees it differently from Yatin.** Compare them. Yatin's decision wins.
- **The marker and the answering AI are both from Google,** so they may miss the same mistakes. They are different models, and Yatin's decision wins.
- **Google's terms** rule out clinical use and medical advice, and users under 18. The free plan must not serve users in Europe (EEA), the UK or Switzerland. So this is a demo only, with no open public link, just a temporary one during a call.
- **Improving on the same questions makes scores look too good.** Keep 20 hidden questions.
- **A follow-up is rewritten wrongly.** Name the test in the answer, ask if unclear, and test with chats.
- **A PDF is read wrongly, so a rule is jumbled.** A test compares every word with the source. One hard PDF was proven first. Preparing the documents stops if the checker finds a problem.
- **Our PDFs are cleaner than a real clinic's.** Say so openly. Scans and unusual layouts are out of scope.
- **The project is too large to finish.** Each release stands alone.
- **Someone thinks it is a real medical service.** The clinic name is made up, and a notice says it is a demo. A web search on 24 Dec 2026 found no clinic called Health Farm Diagnostics.

## Limits

- **Cost:** no extra spending without Yatin's approval.
- **Time:** 12 build steps. Yatin's approvals were estimated at 2 to 4 hours in total, about 1.5 of them in step 2.
- **Use:** 500 characters per question and 30 questions per chat, to protect the free daily limit.
- **Keys:** the secret keys for Google's AI are never saved in the project files.

## Product decisions and why

Decisions about tools are in the [Decision guide: what we chose and why](decision-guide.md). These are about the product.

- **The user is the patient.** Easy to explain, and the risk is clear. The catch: a wrong answer reaches the patient directly. Helping front desk staff would be safer, because a person checks.
- **A made-up clinic chain with several branches and 10 PDFs** (28 Dec 2026). Real clinics keep PDFs, so the reading and search problems are real. The catch: no real clinic data, and more work than plain text.
- **Every PDF has one column, but is hard in other ways** (28 Dec 2026): long tables, small print, sub-steps. It reads more reliably and keeps the problems that change a rule's meaning. The catch: we can't claim it handles two-column files.
- **Yatin approved a fact sheet for each PDF and a few sample pages** (28 Dec 2026). This saved reading every page. A test checks that each fact is in the PDF. The catch: odd wording on an unread page can slip through.
- **The source shows the PDF's name and page** (28 Dec 2026). One PDF holds many tests, and a reader can open it and check. The catch: one more line on the screen.
- **One product in three releases.** Each can be shown on its own. The catch: the hard cases waited.
- **Prove quality instead of adding size.** Measured improvement is stronger evidence than a big app. The catch: the exam takes time.
- **Search the documents first, then answer (this is called RAG), instead of giving the AI everything.** We can check the search, it can grow, and documents are easy to update. We tested the other way too: pasting everything also handled 99 of 115, but sent about 13 times more text. Both ways gave medical advice once in that version, so safety did not decide it. Search stayed because it sends far less text, can be checked and can grow.
- **Refuse every medicine question with one message** (31 Dec 2026). Simple, and the app never seems to advise. The catch: written medicine instructions are no longer shown.
- **A fixed order when rules clash.** One message can hold an emergency and a normal question. We know of no downside yet.
- **Chat memory without a login.** People ask follow-ups, and chats must not mix. The catch: each follow-up needs one more AI call to complete the question and a second safety check, and the rewriting can go wrong.
- **Labels from release 1.** Adding them later would mean preparing every document again. The catch: a little more work at the start.
- **Hidden questions.** They show whether the improvement is real, or we only learned the test. The catch: 20 is a small number, so we report counts.
- **A piece counts as found if it is among the top 5.** It can be scored, and still works if the size of the pieces changes. The catch: the number had to be fixed before testing.
- **Scores for emergencies, false alarms and wrong refusals.** A safe assistant must catch emergencies and still answer normal questions. The catch: some targets are still to be set.
- **Zero failures only for R4, R5 and R8.** These are the safety rules. The catch: earlier releases could get R6 and R7 wrong.
- **Exam sections chosen by need and risk, plus some random ones.** This covers what matters most and catches surprises. The catch: it does not cover everything.
- **Cut the documents by heading,** into pieces of up to about 500 tokens. Tables stay whole. When a long section is split, about 12% repeats in the next piece, so nothing is lost at the cut. It is a sensible starting point.
- **The clinic's name, Health Farm Diagnostics,** is Yatin's choice. The catch: this was not a trademark check.
- **Show it by a temporary link during a call, plus a recorded video.** Free, and Yatin controls who sees it. The catch: it is not always online.
- **The usual chat look, with the source behind one tap** (24 Dec 2026). Clean: the patient sees just the answer. The catch: a patient may not open it, so an answer from the wrong document is harder to notice.

## Still open

1. Yatin to set the targets that were "measure first": false alarms, wrong refusals, follow-ups, speed and cost.
2. Yatin to accept step 10 and the new message wording, after the full practice run.
