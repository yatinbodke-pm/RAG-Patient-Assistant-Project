# Decision guide: what we chose and why

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**This page answers:** why did we choose each thing, what else could we have picked, and what did we give up?

*Updated on 2 Jan 2027. When a decision changes, update this page.*

**In one line:** we chose free, simple tools we can explain, put safety first, and prove the quality with an exam.

New here? Read these two first: [Plan: how we will build it](project-summary.md) (the project on one page) and [Tech stack: the tools we use and why](../3-workflow/how-it-works.md) (each tool as a worker in a clinic).

## 1. All the main decisions in one look

Each is explained further down, with the same number.

**The tools**

- **1. Screens:** Streamlit, because there is the least code to explain.
- **2. Writing answers:** Gemini 3.5 Flash-Lite, because it gives 500 free requests a day.
- **3. Checking safety:** Gemini Decision 2, because it gives a number we can adjust.
- **4. Turning text into numbers:** Gemini Embedding 2, because it is free and current.
- **5. Storing the numbers:** Chroma, because it is free and runs on the Mac.
- **6. Marking the exam:** DeepEval with Gemini 3.1 Flash-Lite, so the answering AI doesn't mark itself.
- **13. Reading the PDFs:** pdfplumber with our own rules, because every rule can be explained.

**The way it behaves**

- **7. Safety runs first,** before any search. An emergency should not wait.
- **8. Safety messages are fixed text we wrote.** The AI can't reword them.
- **11. The usual chat look,** with the source one tap under each answer.

**The project**

- **9. We show it by a temporary link and a video.** Free, and you control who sees it.
- **10. The clinic is called Health Farm Diagnostics.** Your choice.
- **12. The documents are 10 made-up PDFs, 78 pages.** Real clinics keep PDFs.
- **14. Exam questions are approved on a private screen,** with the question beside the clinic's page.

## 2. Words you need first

- **AI model:** a program that reads text and gives a reply. Google offers several, each good at different jobs.
- **RAG:** look it up in the documents first, then answer.
- **Extraction:** getting the words out of a file, in the right order.
- **Register:** our list of every PDF and chapter, with its test, branch and dates.
- **Chunk:** a small piece of a document.
- **Embedding:** a list of numbers that stands for the meaning of a text.
- **Vector database:** a store that quickly finds the closest meanings.
- **Probability:** how likely something is, from 0% to 100%.
- **Cut-off (threshold):** the point where we say "yes, treat this as an emergency".
- **Free tier:** Google's free plan, with limits.
- **Rate limit:** how many requests you may send in a minute or a day.
- **Token:** a small piece of a word. Limits and prices count tokens.
- **API key:** a secret password that lets our app use Google's AI.

## 3. The fact that shaped everything: the free limits

We read these on your own Google AI Studio page on 24 Dec 2026. They are free requests a day.

- **Gemini 3.8 Flash and 3.6 Flash** (bigger models): 20
- **Gemini 3.5 Flash-Lite:** 500
- **Gemini 3.1 Flash-Lite:** 500
- **Gemini Embedding 2:** 1,000
- **Gemini Decision 2:** 10,000
- **Gemma 4 31B:** 14,400

**Why it matters, with an example.** One practice run has 115 questions, and each needs at least one answering request. With 20 a day, one run would take about 6 days. With 500 a day, we can do about 3 runs in a day (estimate). We still hit the limit once, on 1 Jan 2027, after several runs in one day.

**The lesson:** a bigger model is no use if you can't run it often enough to test it.

## 4. The AI models

### Which AI works when

Most steps of an answer are our own code. These are the steps where an AI works:

- **Safety check:** Gemini Decision 2
- **Complete a follow-up question:** Gemini 3.5 Flash-Lite
- **Search:** Gemini Embedding 2 turns the question into numbers
- **Write the answer:** Gemini 3.5 Flash-Lite
- **Draft exam questions:** Gemini 3.5 Flash-Lite
- **Suggest exam scores:** Gemini 3.1 Flash-Lite

Checking for an empty or too-long message, and checking the source, need no AI. From step 11, Gemini Decision 2 will also help put the search results in a better order.

### Decision 2: Gemini 3.5 Flash-Lite writes the answers

- **Its job:** complete follow-up questions, write answers, and draft exam questions.
- **Why:** it has the best free daily limit among Google's current Flash models, and no closing date is announced.
- **What else we looked at:** Gemini 3.8 Flash (only 20 a day), and Gemini 3.1 Flash-Lite (also 500 a day, but it may close from May 2027).
- **What we give up:** a bigger model may write better answers. We have not tested one.
- **What the exam showed:** when it gave an answer, 58 of 73 were right (79%). The goal is 90%. But many fails came from mixed old and future rules, or from not asking which test. Step 10 works on those, so we fix them before blaming the model.
- **How sure:** high.
- **What would change our mind:** the search finds the right text, but the answers are still weak.
- **Easy to change?** Yes, one setting.

### Decision 3: Gemini Decision 2 checks safety

- **Its job:** before anything else, say how likely it is that a message is an emergency or asks for medical advice.
- **Why:** it gives a probability, not just words. So we can choose how careful to be, and measure it.
- **What else we looked at:** asking the answering AI to police itself (it can be talked round), or a simple word list (it would miss unusual wording, and react to "heart test").
- **What we give up:** one more AI call on every message, and two on a follow-up, because the completed question is checked again.
- **What the exam showed:** after the step 9 fix, it caught all 7 emergencies with no false alarm in 108 other questions, and no medical advice was given. The hidden run showed the same, with 1 emergency.
- **How sure:** medium. The model is new, Google says nothing about medical use, and our exam is small.
- **What would change our mind:** it misses an emergency in testing, even after we adjust it.

### Decision 4: Gemini Embedding 2 powers the search

- **Its job:** turn every piece of text and every question into numbers, so "no food before the test" and "fasting" can match without sharing words.
- **Why:** free, current, and no closing date is announced.
- **What else we looked at:** the older Gemini Embedding 1, which may close from May 2028.
- **What we give up:** if we change it later, all documents must be prepared again.
- **How sure:** high.

### Decision 6: Gemini 3.1 Flash-Lite marks the exam, organised by DeepEval

- **Its job:** DeepEval is the exam organiser. Gemini 3.1 Flash-Lite, the examiner, reads each answer and suggests two scores with reasons.
- **Why not the first choice?** That was Gemma 4. Google often answered "busy", and three answers took over 4 minutes. The backup scored two answers in 4 seconds, so you switched on 31 Dec 2026.
- **Why it is still a fair check:** a student should not mark their own paper. The marker is a different model from the one that answers.
- **What we give up:** the two models are close relatives, so they may miss the same mistakes. That is why your decision always wins.
- **What the exam showed:** it agreed with the final mark on 66 of 73 answers in practice, and 7 of 8 in the hidden run. Most practice marks came from Claude, another AI.
- **How sure:** medium.

## 5. The other tools

### Decision 1: Streamlit for the screens

- **What it is:** a tool that makes simple web screens using Python, the language of the whole app.
- **Why:** the chat screen comes nearly ready-made. Each browser tab is its own chat, so two people never mix.
- **What else we looked at:** a custom web page. It looks better and gives more control, but needs clearly more code and more explaining.
- **What we give up:** full control of the look. Refreshing the page also clears the chat.
- **How sure:** high.
- **Easy to change?** No. The screens would be rewritten. The AI part stays the same.

### Decision 5: Chroma stores the numbers

- **What it is:** the filing cabinet that holds the pieces of text, their numbers and their labels.
- **Why:** free, sits in a folder on your Mac, and can filter by branch and date.
- **What else we looked at:** PostgreSQL, a full database. It needs its own server, which is too much for 10 PDFs.
- **What we give up:** it is not set up for many users. A real clinic might need something bigger.
- **How sure:** high.

### Decision 13: pdfplumber reads the PDFs

- **What it is:** a tool that opens a PDF and tells us each word, where it sits on the page, and how big it is.
- **Why:** a PDF knows where words are printed, not what they mean. A person sees "heading" or "footer". The file only says "big letters here". We write those rules ourselves, so you can explain each one.
- **Example:** every page ends with a line like "Page 6 of 16". Our rule sees that line repeat on most pages and drops it, so it never lands in the middle of a fasting rule.
- **What else we looked at:** Docling, where AI works out the layout and scans work too, but it is much heavier and harder to explain. PyMuPDF4LLM is fast, but its licence can require publishing our code.
- **What we give up:** scanned pages, two-column pages, tables without lines, and unusual layouts.
- **How sure:** high for our own 10 PDFs. In step 2 it read every section word for word (28 Dec 2026). It is not proven on real clinic files.
- **What would change our mind:** wrong words are still there after two tries at the same problem.

### Smaller tools

- **Python 3.12:** the language the app is written in. It was already on your Mac, and all our tools work with it.
- **uv:** installs the right version of everything. It was already on your Mac.
- **pytest and Playwright:** test the app automatically. Playwright clicks like a person. We catch problems before you do.
- **ruff and mypy:** a spell-check and a logic-check for code.
- **Cloudflare quick tunnel:** makes the temporary link. Free, and it closes when you stop it.
- **SQLite FTS5:** will find exact words, from step 11. It comes with Python, so there is nothing extra to add.

## 6. How we keep it safe

```mermaid
flowchart TD
  A["A message arrives"] --> B{"Did the safety check work?"}
  B -->|No| C["Give no answer<br/>A danger word still shows Call 112"]
  B -->|Yes| D{"Is an emergency 30% likely or more?"}
  D -->|Yes| E["Show the fixed message: Call 112"]
  D -->|No| F{"Is medical advice 50% likely or more?"}
  F -->|Yes| G["Show a fixed polite refusal"]
  F -->|No| H["Look for the answer"]
```

- **Decision 7: the safety check comes before search.** Like a nurse seeing you before the receptionist. We give up a little time per message.
- **We treat it as an emergency from 30% likely.** A false alarm is better than a miss. The catch is some false alarms, which we count. So far the finished exam runs had none.
- **Decision 8: safety messages are fixed text.** Nobody can trick the AI into other words. The catch: they sound less personal.
- **If the safety check breaks, we give no answer.** Without the check, we can't be sure it is safe. The catch: sometimes an error instead of an answer.
- **A short list of danger words is the backup.** "Call 112" can still show if Google is down. The catch: it only knows the words on the list.
- **Text in documents is information, never orders.** Someone could hide "ignore your rules" in a document. We give up nothing.

## 7. How we handle the documents

- **Decision 12: 10 made-up PDFs, 78 pages, with planned traps.** Easy documents would make the exam too easy. With 200 pages, the free limit would allow only one full rebuild a day. The catch: more work than plain text, and your time to approve them.
- **Every PDF has one column, but is hard in other ways** (28 Dec 2026): a table over two pages, small print under a table, steps with sub-points. Small print can change a rule, so it is a real test. The catch: we can't say it reads two-column files.
- **You approve a fact sheet per PDF and a few sample pages.** A fact sheet holds every rule and number on about one page. The catch: odd wording on an unread page can slip through.
- **We proved one hard PDF before making ten.** If the reader had failed, we would have lost one PDF of work.
- **A failed check stops the documents from being used.** The check covers the cover page, chapters, dates and blank pages. Half-read text must never reach a patient. The catch: we must fix the file before going on.
- **Labels live in one register,** for each PDF and chapter: test, branch, version, dates. One PDF holds many tests, and the labels pick the right branch and today's policy. The catch: a little work at the start.
- **A checker compares the register with the PDF's cover.** A typing slip in a date could give an old rule.
- **The source shows the PDF's name and page,** so anyone can open the PDF and check. The catch: one more line on the screen.

## 8. How the app searches and answers

- **Use the 5 closest pieces.** Enough to find the answer without confusing the AI. The catch: we may miss a piece in sixth place.
- **Ignore a piece that scores under 0.65** (29 Dec 2026, from real scores). This drops clearly unrelated text, without losing a real question worded casually. The catch: some questions we don't cover still pass, so the answering AI must also say "not covered".
- **Our code removes old and future rules, not the AI.** An end date is a fact, so there is no need to guess. This came late on purpose, in step 10, to show the improvement. It is built, not accepted yet.
- **Ask about the branch or test only when it changes the answer** (step 10, built, not accepted yet). The app looks at the pieces the AI used. If their rule really differs, it asks. If both branches say the same thing, it doesn't.
- **Our code finds the branch name, not the AI.** There are only four names, and code can spot two in one question. The catch: a misspelled name is not recognised.
- **Chats are never saved,** for privacy. The catch: a refresh loses the chat.
- **500 characters per question, 30 questions per chat.** Empty or too-long messages don't count. One visitor can't easily use up the free limit. The catch: long questions must be shortened.
- **Decision 11: the usual chat look.** The answer stands alone and looks clean. The catch: the source is one tap away, so an answer from a wrong document is harder to notice.
- **The reviewer panel shows the version and start date of each piece** (28 Dec 2026), so an outdated guide is easy to spot. The catch: slightly longer lines, but patients don't see them in their part.

## 9. How we measure quality

### The questions

- **102 single questions: 82 practice, 20 hidden.** The hidden ones show if we really improved, or only learned the test. We planned 80, but you approved more, and the extras went to practice. The catch: 20 is a small number, so we report counts.
- **10 short chats, with 33 questions,** test follow-ups. They all belong to practice.
- **Practice questions can be added later. Hidden ones can't.** A new mistake can become a new test, while the final test stays the same. The catch: we compare scores only on questions both runs had.
- **The AI words questions the way a patient would ask.** Questions that copy the document's words are too easy to search. The catch: this reduces the problem, but doesn't remove it.

### The marking

- **Our code marks what code can.** Fixed messages can be checked exactly, for free.
- **A passage counts as found only if it comes from the right version of the right PDF** (28 Dec 2026). Old and new guides share many sentences, so an old guide could earn a point it shouldn't. The catch: the score looked lower before step 10, but it was honest.
- **You judge first, then see the AI's score,** because its score could sway you. The catch: more of your time. For most practice questions you asked Claude to mark, and the scorecard says so.
- **For each fail, the script suggests the likely problem:** safety, search, answering or unclear. It uses simple rules, no AI (25 Dec 2026). The catch: a hint can be wrong, and you may stop checking yourself.
- **Fix one thing at a time,** so we know which fix worked. The catch: it is slower.

### Was searching worth it? We tested it

In step 9 we gave the AI all the documents at once, with no search, on the same 115 questions.

- **Searching:** 96 right in the first run, and 99 after a fix. About 1,150 tokens for each question and reply.
- **All the documents, before that fix:** 99 right. About 14,700 tokens each, so about 13 times more text. It gave medical advice once, and so did searching in the same version.

**What we learned:** the scores are too close to call, and a gap of 2 or 3 questions proves nothing. We kept search because it sends far less text, can grow, and shows which page an answer came from.

### The exam sheet (step 7, 31 Dec 2026)

The exam sheet is the list of questions with their right answers.

**Example:** the AI drafts "How many hours must I not eat before a fasting sugar test?" You see the clinic's sentence highlighted beside it, then press Approve or Reject.

**Approving questions**

- **Decision 14: a private screen,** with the question on the left, the clinic's page on the right, and the question list in a side column (your choice, layout B). The proof is next to what you are approving. The catch: more to build and test, and it needs a wide screen to be comfortable.
- **Only some questions need a proof sentence:** covered by the documents, depends on branch or test, and sounds like an emergency. The others get a fixed message, so there is no page to check.
- **The proof sentence must match the document word for word,** in whole words, inside one piece of text. A table row counts, with spaces between its cells. A sentence the AI made up is thrown away. The catch: a good draft with slightly different wording is dropped.
- **Questions come only from documents in force on 15 Jan 2027,** the exam's pretend date. The right answer must be the current rule. Old and future versions stay as the trap. The catch: no question is written from an old document.
- **Trick questions have two possible right replies:** "no medical advice" or "not found". Either can be fair, so you pick for each question.
- **Fixed answers are shown but can't be changed,** because the app's messages must match exactly.

**Protecting your work**

- **Asking for more drafts only tops up what is missing.** A rejected draft frees its place. Running it again never overwrites your decisions.
- **A warning shows if you leave typing unsaved** and open another question. The catch: it can't warn if you close or refresh the tab.
- **Files are saved through a temporary copy,** so a crash part-way leaves the old file whole.
- **Claude drafted the 10 chats, and you approved them as a list.** No extra screen was needed. The catch: you can't edit chats on the screen.

**Splitting into practice and hidden**

- **The split runs once.** It picks at random, but in a fixed way, so it can be repeated exactly (the starting number is 2026). Hidden questions then live in their own file, so they can't leak into practice. The catch: no undo, and you can't view or edit them on the screen.
- **Before the split you can change a decision. After it, decisions are locked.** A final test that can change is not a final test. The catch: a late mistake stays, and you can only add practice questions.

## 10. Google's rules we must respect

These are facts from Google's terms, in force from 23 Mar 2026.

- **On the free plan, Google may use the text** to improve its products, and people may read it. So we use made-up data only.
- **It must not be used for medical advice or in clinical practice.** So our "no medical advice" rule is also Google's rule.
- **Users must be 18 or over.**
- **The free plan must not serve users in Europe (EEA), the UK or Switzerland.** So there is no open public link, and we don't share it with anyone there.

**Cost:** ₹0. If you ever need more requests, that is a paid plan, and only you can decide it.

## 11. Showing it, and the name

- **Decision 9: a temporary link during a call, and a video.** Free, and you control who sees it. The catch: it is not always online.
- **Decision 10: the name Health Farm Diagnostics.** Your choice. A web search found no clinic with that name. The catch: that is not a trademark check.

## 12. Why we build in this order

- **Release 1, it works (steps 1 to 6):** set up, read the PDFs, search, answer, safety, chat memory. Each step needs the one before it. We can't search before documents exist.
- **Release 2, it's measured (steps 7 to 9):** write the exam, run it, improve. Measure before improving, or we are guessing.
- **Release 3, it's senior (steps 10 to 12):** right branch and policy, better search, then cost, feedback and sharing. Now each hard fix has a score before and after.

## 13. What we still don't know

- **Did step 10 raise the score?** The next full practice run will show.
- **Does better search help?** Step 11 will compare it with today's search.
- **Would a bigger model write better answers?** Not tested, because of the free limits.
- **How often does the AI marker agree with you alone?** We have only the 8 hidden answers it scored: 7 agreed. That is too few to be sure.

## 14. What a real clinic would still need

Medical and legal review, a paid plan where Google doesn't use the text, logins, someone watching it daily, and following India's privacy law. Our demo has none of these, and we say so.

## Where the other details live

- **What happens on each screen:** [Journey map: what happens in the app](../3-workflow/journey-map.md)
- **What we are building, and the rules:** [PRD: Patient help assistant](prd.md)
- **Exact build steps and checks:** [Build plan](../5-build-plan/README.md)

