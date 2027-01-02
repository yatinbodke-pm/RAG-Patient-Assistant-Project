# Tech stack: the tools we use and why

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**This page answers:** which tools do we use, and what does each one do? No knowledge of computers needed.

*Updated on 2 Jan 2027.*

**In one line:** the app is like a small clinic, and each tool is one worker with one job.

**What is built:** everything on this page, except the two parts marked "step 11" and "step 12". The branch question and "today's rules only" (step 10) are built, but not accepted yet.

## What is a "tech stack"?

To cook a meal you need ingredients, a pan and a stove. To make an app you need tools too. The full set of tools is called the **tech stack**.

## Six words to know first

- **Front end:** the part people see and touch. In the clinic, it is the front desk, where Riya stands.
- **Back end:** the part that works behind the scenes. In the clinic, it is the rooms marked "Staff only". Riya never sees them.
- **AI model:** a program that has learned from lots of text, so it can read, judge or write. It is like a worker who can read and think a bit, but can make mistakes.
- **Database:** a place to keep information and find it again. It is a filing cabinet.
- **Programming language:** the words we use to give a computer instructions. It is the language the staff speak.
- **Code:** the instructions themselves. It is the rule book.

## 1. Meet the workers

Picture a clinic. Riya, our example patient, walks in with a question.

**There are two places.** Every job happens in one of them.

- **Your Mac** is the clinic building. The app, the papers and the filing cabinet are here.
- **Google's computers** are an outside office. The AI models work there. Our app sends them text over the internet, and they send a result back.

```mermaid
flowchart LR
  R["Riya"] <--> S["Streamlit<br/>the front desk counter"]
  subgraph Mac["Your Mac: the clinic building"]
    S <--> M["Our own code<br/>the manager with a rule book"]
    P["pdfplumber<br/>the typist"] --> M
    M <--> C["Chroma<br/>the filing clerk"]
  end
  subgraph Google["Google's computers: the outside office"]
    D["Gemini Decision 2<br/>the nurse at the door"]
    E["Gemini Embedding 2<br/>the sorter"]
    F["Gemini 3.5 Flash-Lite<br/>the receptionist"]
  end
  M <-->|"over the internet"| Google
```

**Look at the middle:** our own code carries everything. The workers never talk to each other.

### At the front desk (front end)

**Streamlit, the front desk counter.** A kit for building screens. It works on your Mac.

- **Does:** shows the chat, takes Riya's question, shows the reply. It remembers the chat while the tab is open.
- **Does not:** think or search.

**This is the only worker Riya ever sees.** Everyone else works behind the door.

### Behind the door, on your Mac (back end)

**Our own code, the manager with a rule book.** The instructions we wrote for this app.

- **Does:** tidies what the typist copied, cuts the papers into pieces, passes work between everyone, applies the rules, and checks the source.
- **Does not:** write answers. It only shows our fixed messages.

**pdfplumber, the typist.** A tool that reads PDFs. It is not an AI.

- **Does:** opens a PDF and reports every word, where it sits on the page and how big it is. It finds tables that have drawn lines.
- **Does not:** know what is a heading or a footer. Our own code works that out. It can't read scanned pages.

**Chroma, the filing clerk with a cabinet.** A database.

- **Does:** stores the pieces with their numbers, and finds the 5 closest to a question.
- **Does not:** make the numbers or write answers.

### Behind the door, at Google (back end)

**Gemini Decision 2, the nurse at the door.** An AI model.

- **Does:** answers four questions in one call, with numbers. Is it an emergency? What kind of question is it (preparation or clinic rules, medical advice, "do I need this test?", or something else)? Is there another question besides the emergency? Is the test's name missing?
- **Does not:** decide what Riya sees. Our own code does that, using the numbers.

**Gemini Embedding 2, the person who sorts papers by topic.** An AI model.

- **Does:** turns text into a list of 768 numbers that stand for its meaning.
- **Does not:** store the numbers or search.

**Gemini 3.5 Flash-Lite, the receptionist, writing in the back office.** An AI model.

- **Does:** reads the pieces and writes the reply. It also completes follow-up questions, and drafted the exam questions.
- **Does not:** search. It sees only the pieces we hand it.

### Only for testing (neither front end nor back end)

**DeepEval, the exam organiser.** A testing tool on your Mac.

- **Does:** sends each exam answer to the examiner and collects the scores.
- **Does not:** judge by itself.

**Gemini 3.1 Flash-Lite, the examiner.** An AI model at Google.

- **Does:** reads an exam answer and suggests two scores with reasons.
- **Does not:** have the final say. You do.

**Gemma 4, the spare examiner.** An AI model at Google. It was our first choice, but Google often replied "busy", so it is not used now (31 Dec 2026).

### The language everyone speaks

**Python** is the programming language. It runs our own code, Streamlit, pdfplumber, Chroma and DeepEval, all on your Mac. It is not a worker with its own step.

### Chroma and your Mac: who stores what?

Chroma is the filing clerk. Your Mac is the building where the cabinet stands. Chroma decides how to file each piece and how to find it. The files themselves sit on your Mac's disk, in the project's `data/` folder. There is no Chroma website or account.

## 2. The whole job, from start to end

There are three parts.

- **Part A:** getting the papers ready. This happens before Riya arrives.
- **Part B:** answering Riya. This happens each time Riya asks.
- **Part C:** marking the exam. This is only for testing.

### Part A: getting the papers ready

This is done once, and again whenever a paper changes. Our example is the "Blood Test Preparation Guide", a 16-page PDF. One chapter is "Fasting blood sugar test".

```mermaid
flowchart TD
  A1["A1. You and Claude make the PDF<br/>and its library card, the register"] --> A2["A2. pdfplumber copies every word"]
  A2 --> A3["A3. Our code tidies the copy"]
  A3 --> Q{"Does it match the register?"}
  Q -->|No| X["Stop, and say what is wrong"]
  Q -->|Yes| A4["A4. Our code cuts it into small pieces"]
  A4 --> A5["A5. Our code puts labels on each piece"]
  A5 --> A6["A6. Gemini Embedding 2 turns each piece into numbers"]
  A6 --> A7["A7. Chroma files the piece, its numbers and its labels"]
```

- **A1. Make the paper.** You and Claude make a guide of clinic rules, such as "Do not eat for 8 to 10 hours" (a made-up rule). You also fill in the **register**. It is like a library card for each paper and chapter: its test, its branch and its dates. *Saved in the `documents/` folder.*
- **A2. Copy the words.** pdfplumber copies every word, with its place on the page and its size. It copies everything, even the page numbers.
- **A3. Tidy the copy.** Our own code drops lines like "Page 6 of 16", reads from top to bottom, keeps tables whole with the small print under them, and spots the headings. If the guide and its library card don't match, it stops and says why. *The clean text is saved in `data/`, so you can compare.*
- **A4. Cut it up.** Our own code cuts the clean text into small pieces called **chunks**, one topic on each. One piece is about how long to fast. Our 10 PDFs give 200 pieces.
- **A5. Label each piece.** Our own code adds a name sticker: paper, page, chapter, section, branch and dates.
- **A6. Turn meaning into numbers.** Our own code sends each piece to Gemini Embedding 2. It sends back 768 numbers, like `0.12, -0.45, 0.08…`. Pieces with a similar meaning get similar numbers.
- **A7. File it.** Our own code hands Chroma three things together: the piece, its numbers and its labels. *All three are saved in `data/`.*

Only A6 happens at Google. The rest is on your Mac.

### Part B: answering Riya

Riya types: "How long should I not eat before a fasting sugar test?"

```mermaid
flowchart TD
  B1["B1. Streamlit takes the question"] --> B2["B2. Our code: empty, too long, or chat full?"]
  B2 --> B3["B3. Gemini Decision 2 gives safety numbers"]
  B3 --> B4{"B4. Our code: is any number too high?"}
  B4 -->|Yes| X["Riya sees a fixed safety message"]
  B4 -->|No| B5["B5. Only for a follow-up:<br/>Gemini 3.5 Flash-Lite completes the question,<br/>and it gets the safety check again"]
  B5 --> B6["B6. Gemini Embedding 2 turns it into numbers"]
  B6 --> B7["B7. Chroma finds the 5 closest pieces"]
  B7 --> B8{"B8. Our code: are they close enough?"}
  B8 -->|No| N["Riya sees: I couldn't find this information"]
  B8 -->|Yes| B9["B9. Gemini 3.5 Flash-Lite writes the answer"]
  B9 --> B10["B10. Our code checks the source,<br/>and asks which branch or test if it matters"]
  B10 --> B11["B11. Streamlit shows the reply"]
```

- **B1. Ask.** Riya types in the chat box and presses send. *The chat is kept only in the Mac's short-term memory. It is gone when the tab is closed or refreshed.*
- **B2. Check the message.** Our own code checks three things. Is it empty? Is it longer than 500 characters? Has this chat already had 30 questions?
- **B3. Ask the nurse.** Gemini Decision 2 reads the question and sends back numbers, such as "emergency: 1%, medical advice: 3%" (example numbers).
- **B4. Decide.** Our own code compares the numbers with our limits. Both are low, so it carries on. If one were too high, Riya would get a fixed safety message, such as "Call 112". If the check itself fails, a short list of danger words still shows "Call 112".
- **B5. Complete a follow-up.** Riya's first question skips this. See the example below.
- **B6. Turn it into numbers.** Gemini Embedding 2 turns the question into 768 numbers, just as it did with the pieces in Part A. They are used once and not saved.
- **B7. Search.** Chroma compares the numbers and hands over the 5 closest pieces. The one about how long to fast comes first. From step 10, it looks only at rules in force today. If one of the 5 is a branch's own rule, it also brings the other branches' version of it.
- **B8. Close enough?** Our own code drops any piece that scores under 0.65. If none are left, Riya sees "I couldn't find this information", with advice to contact the front desk. The app never guesses.
- **B9. Write.** Gemini 3.5 Flash-Lite reads the question and the pieces. It writes "Do not eat for 8 to 10 hours", and names the piece it used.
- **B10. Check the source.** Our own code checks that the named piece is one it really handed over, then adds the source line. *It saves one log line in `data/`: time, chat ID, result, seconds and tokens. It never saves the question or answer.*
- **B11. Show it.** Riya sees the reply. "Where this answer comes from" opens the source: the chapter, the section, and the name and page of the "Blood Test Preparation Guide".

B3, B5, B6 and B9 happen at Google. We don't save anything from those steps. But on the free plan, Google may keep the text it receives (see section 4).

**An example of B5: why does the first question skip it?**

- Riya's **first question** names the test, and there is no earlier chat. Nothing needs fixing.
- Riya's **second question** is "Can I drink water before it?" What is "it"? A person who heard the first question knows. The search does not.
- So B5 looks back at the chat and makes it "Can I drink water before a fasting sugar test?"
- The words have changed, so the full question gets the safety check (B3 and B4) once more. Then it goes to B6.

**When the question is unclear,** our own code asks instead of answering.

- **"Which test is this about?"** If nobody has named the test and it is needed, the app asks before searching. From step 10, it can also ask at B10, when the pieces used have different rules for different tests.
- **"Which branch are you visiting?"** (step 10) Asked at B10, only when the branches' rules really differ. The AI has already written an answer by then, but Riya doesn't see it.

### Part C: marking the exam

Only you see this part. Think of a school exam. First, who is who:

- **The student:** the app itself, everything in Part B.
- **The teacher who drafts the questions:** Gemini 3.5 Flash-Lite, an AI.
- **The office helper who carries the papers:** our own code, also called "the script". Not an AI.
- **The exam organiser:** DeepEval, a testing tool. Not an AI.
- **The examiner:** Gemini 3.1 Flash-Lite, an AI. It reads the answer and suggests the marks.
- **The head teacher:** you. You have the final say.

Now, what happens:

- **C1. Draft.** Gemini 3.5 Flash-Lite reads our papers and drafts questions, each with the answer we expect. *Saved in the `exam/` folder.*
- **C2. Approve.** You keep, change or throw away each question. *Saved in `exam/`.*
- **C3. Sit the exam.** Our own code gives each question to the app, as if Riya had asked it (B2 to B10). The app does not see the expected answer, just as a student does not see the answer sheet. *The answers are saved in `exam/runs/`, and so are all the marks below.*
- **C4. Mark the easy things.** Our own code marks what has a clear yes or no. Did it find the right piece, in the right version of the paper? Was the safety message exact?
- **C5. Carry the rest to the examiner.** Some answers need reading. DeepEval adds the marking instructions and passes them to Gemini 3.1 Flash-Lite.
- **C6. Suggest marks.** Gemini 3.1 Flash-Lite suggests two scores from 0 to 1, each with a reason, such as "0.9: matches the paper". Is the answer correct? Does it stick to the clinic's papers?
- **C7. Decide.** You say pass or fail, and only then see the examiner's scores, so they can't sway you. Your decision counts. (For most practice questions so far, you asked Claude to mark, and the scorecard says so.)
- **C8. Compare.** The exam screen shows the scorecard, and puts two runs side by side to show what got better or worse.

**Who passes what to whom, for one written answer:** our own code → the app → our own code → DeepEval → Gemini 3.1 Flash-Lite → DeepEval → our own code → you.

### The five mix-ups to avoid

- **Copying and understanding are two jobs.** pdfplumber copies the words. Our own code decides what is a heading, a table or a footer.
- **Making the numbers and storing them are two jobs.** Gemini Embedding 2 makes them at Google. Chroma stores them on your Mac.
- **Finding and writing are two jobs.** Chroma finds the pieces. Gemini 3.5 Flash-Lite writes the reply.
- **Judging and deciding are two jobs.** Gemini Decision 2 gives a number. Our own code decides what to do with it.
- **Organising and marking are two jobs.** DeepEval carries the answers and brings back the scores. Gemini 3.1 Flash-Lite does the marking.

## 3. The helpers backstage

Riya never sees these. Except for SQLite, they are not part of the app. They help us build, check and share it.

- **uv, a shopper with an exact list:** fetches the right version of every tool.
- **pytest, a checklist:** tests the app again after every change.
- **Playwright, a robot visitor:** opens the app and clicks like a person. We also use its browser to print our PDFs.
- **ruff, a spell-checker:** finds untidy code.
- **mypy, a second reader:** finds pieces of code that don't fit together.
- **Git, a save button that remembers every version:** lets us go back if something breaks.
- **Cloudflare quick tunnel, a temporary door** (step 12): will let a reviewer open the app from your Mac. It closes when you stop it.
- **SQLite, the index at the back of a book** (step 11): a database that will find exact words.

## 4. Questions you may have

**What does it cost?** ₹0. We stay inside Google's free limits.

**Where does everything live?** The app, the clinic papers and the cabinet are on your Mac. The AI models are on Google's computers, so the app needs the internet.

**Does Google see what is typed?** Yes. On the free plan, Google may use the text to improve its products, and people may read it. That is why we use made-up data only.

**What if Google is down, or the free limit runs out?** Riya sees "Something went wrong. Please try again, or contact the front desk." If Riya's words sound like an emergency, "Call 112" shows first. The app never guesses.

**Can we swap a tool later?** The writing AI is easy: one setting. The sorter is medium: all papers must be sorted again. The screen is hard: it would be built again.

**Is it installed?** Yes, since step 1. pdfplumber was added in step 2 (both on 28 Dec 2026).

## Where the other details live

- **Why we chose each tool, and what else we looked at:** [Decision guide: what we chose and why](../1-product/decision-guide.md)
- **What happens on each screen:** [Journey map: what happens in the app](journey-map.md)
- **Exact versions and limits:** [config.py](../../src/assistant/config.py) and `pyproject.toml`
