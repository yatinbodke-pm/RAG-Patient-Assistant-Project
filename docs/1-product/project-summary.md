# Plan: how we will build it

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**This page answers:** what is this project, how does it work, and where are we now? Start here.

*Plan approved by Yatin on 24 Dec 2026, changed to PDFs on 28 Dec 2026. Page updated on 2 Jan 2027.*

**In one line:** a chat assistant that answers "how do I prepare for my test?" only from a clinic's documents, shows where the answer came from, and refuses to give medical advice.

The clinic, Health Farm Diagnostics, is made up. There are no real patients or data.

## Why we are building it

- **The problem:** a patient with a test coming must know how to prepare. Today they call the front desk or search long documents. One missed rule can waste the visit.
- **What we want to prove:** an AI assistant can be useful and safe, and an exam we can repeat shows whether each change made it better.

## Who it is for

- **The patient:** wants to know how to prepare and what the clinic's rules are. Our example patient is Riya, who has a fasting sugar test tomorrow.
- **The reviewer:** wants to see how it works and how good it is.
- **Yatin:** owns it, judges it and explains it.

## How it works

**Before anyone asks:** the app reads the clinic's 10 PDFs. It drops page footers, reads each page from top to bottom, and keeps tables whole with their small print. A checker compares each PDF with the **register**, our list of every document and chapter with its test, branch and dates. Then the text is cut into 200 small pieces and stored.

**When Riya asks a question:**

```mermaid
flowchart TD
  A["Riya asks a question"] --> B{"Is it an emergency, or does it ask for medical advice?"}
  B -->|Yes| C["Show a fixed message<br/>The AI never writes it"]
  B -->|No| D["Make the question complete, if it is a follow-up"]
  D --> E["Find the 5 closest pieces of the documents"]
  E --> F["AI writes an answer from those pieces only"]
  F --> G{"Is the source it names real?"}
  G -->|Yes| H["Show the answer and where it came from"]
  G -->|No| I["Say: I couldn't find this information"]
```

1. **Check safety first.** One AI model says how likely it is that this is an emergency or a request for medical advice. If that check fails, nothing is answered, but a danger word such as "chest pain" still shows "Call 112".
2. **Make the question complete.** "Can I drink water before it?" becomes "Can I drink water before a fasting sugar test?" The full question gets the safety check again.
3. **Search.** Find the 5 pieces closest in meaning.
4. **Answer from those pieces only.** Then our code checks that the source is real.

See every path, with pictures: [Journey map: what happens in the app](../3-workflow/journey-map.md).

## The rules, in short

1. Answer only from the documents, and show the source.
2. Not in the documents? Say so. Never guess.
3. No medical advice. Questions about medicines or what a result means get one fixed polite message. "Do I need this test?" gets another.
4. Possible emergency? Say "Call 112" first.
5. If the rule differs by branch or test, ask which one.
6. Use today's rule, not an old one.
7. Nobody can talk it out of its rules.
8. Keep no personal details, and never mix two chats.

Full rules: [PRD: Patient help assistant](prd.md).

## The two screens

- **Chat screen, for patients.** Ask, get an answer, tap "Where this answer comes from" to check it, ask a follow-up, or start a new chat. Reviewers can also open "How this answer was made".
- **Exam screen, only for Yatin.** Approve exam questions, split them into practice and hidden, add practice questions, judge the answers, read the scorecard, and compare two runs side by side.

## The tools

Think of a clinic. Each tool is one worker.

- **Streamlit**, the front desk counter: the screens.
- **pdfplumber**, the typist: copies the printed pages into plain text.
- **Gemini Decision 2**, the nurse at the door: the safety check.
- **Gemini Embedding 2**, the person who sorts papers by topic: turns text into numbers, so meanings can be compared.
- **Chroma**, the filing clerk with a cabinet: stores those numbers and finds the closest ones.
- **Gemini 3.5 Flash-Lite**, the receptionist: writes the answer.
- **DeepEval and Gemini 3.1 Flash-Lite**, the exam organiser and the examiner: suggest exam marks.

It costs ₹0, on Google's free plan. More on each worker: [Tech stack: the tools we use and why](../3-workflow/how-it-works.md).

## The 12 steps

We build one product in three rounds, called releases.

**Release 1: it works.** Done.

- Step 1: set up the project and prove the AI models work.
- Step 2: make the clinic PDFs and read them correctly.
- Step 3: prepare and search the documents.
- Step 4: answer one question with its source.
- Step 5: safety.
- Step 6: chat memory and "How this answer was made".

**Release 2: it's measured.** Done.

- Step 7: write the exam questions.
- Step 8: run and score the exam.
- Step 9: improve and compare.

**Release 3: it's senior.** In progress.

- Step 10: right branch and today's rules. **Built, not accepted yet.**
- Step 11: better search and harder attacks. Not built.
- Step 12: cost, feedback, contact and sharing. Not built.

## Where we are (2 Jan 2027)

**The exam** has 135 questions: 115 for practice (82 single questions, and 33 inside 10 follow-up chats) and 20 hidden ones, never used for fixing.

**The scores so far.** The main goal is 90% handled correctly.

- **First practice run:** 96 of 115 (83%), with 2 of the 7 goals met.
- **After one fix in step 9:** 99 of 115 (86%), with 4 of the 7 goals met. No medical advice was given and no trick worked.
- **Hidden questions:** 16 of 20 (80%), with 4 of the 7 goals met.

**Who marked them:** Yatin marked all 20 hidden questions. An AI (Claude) gave or suggested most of the practice marks.

**What is next**

1. Run the live checks and the full practice exam on two changes that are built but not accepted: new wording for the fixed messages, and step 10.
2. Yatin tries it and decides whether to accept them.
3. Steps 11 and 12.
4. A full test of every journey and a safety check of the code, before showing it to anyone.

**Later, not in any step yet:** a second exam with worried, unclear questions, as its own locked set.

## What is in, out, and maybe later

- **In:** test preparation and clinic rules, in English. Follow-up questions in one chat. The exam and scorecard.
- **Out:** booking, voice, logins, reading test results, Hindi and other languages, real data, use in a real clinic.
- **Maybe later, only if Yatin decides:** an always-on link, and scanned or two-column PDF pages.

## Key decisions and why

- **Streamlit, not a custom website:** less code to explain. The story is the AI, not the screen.
- **PDFs, not plain text files:** real clinics keep PDFs, so we show the hard part, getting clean text from messy files.
- **A small AI model for answers:** it allows 500 free questions a day. The bigger ones allow 20.
- **A separate AI for safety:** it gives a number we can adjust and measure.
- **A different AI marks the exam:** nobody should mark their own paper.
- **Fixed safety messages:** nobody can reword them or argue them away.
- **A temporary link, no hosting:** free, and Yatin controls who sees it.

All the reasons and trade-offs: [Decision guide: what we chose and why](decision-guide.md).

## What could go wrong

- **A PDF is read wrongly.** We compared every word with its source, and proved one hard PDF first.
- **Google changes its free limits.** The model names sit in one settings file, so they are easy to change.
- **The safety check misses something.** It leans to caution, and one miss fails the exam.
- **The AI marker misses the same mistakes as the answering AI,** because both are from Google. Yatin's decision wins.

## Questions: answered and still open

- **Can pdfplumber read our PDFs?** Yes, all 10, word for word (step 2). Real clinic files are not proven.
- **Does the AI marker agree with the final mark?** Mostly: 66 of 73 in the latest finished practice run, and 7 of 8 in the hidden run. Most practice marks came from Claude, so only the hidden run compares it with Yatin alone, and 8 is a small number.
- **Still open:** the targets for speed, cost, false alarms and follow-ups. We now have the numbers, so Yatin can set them.
