# Tech stack: the tools we use and why

Written 24 Dec 2026, before any code. No knowledge of computers needed.

**In one line:** the app is like a small clinic, and each tool is one worker with one job.

## What is a "tech stack"?
To cook a meal you need ingredients, a pan and a stove. To make an app you need tools too. The full set of tools is called the **tech stack**.

## Six words to know first

| Word | In very simple words | In the clinic |
|---|---|---|
| **Front end** | The part people see and touch | The front desk, where Riya stands |
| **Back end** | The part that works behind the scenes. Riya never sees it | The rooms behind the door marked "Staff only" |
| **AI model** | A program that has learned from lots of text, so it can read, judge or write | A worker who can read and think a bit, but can make mistakes |
| **Database** | A place to keep information and find it again | A filing cabinet |
| **Programming language** | The words we use to give a computer instructions | The language the staff speak |
| **Code** | The instructions themselves | The rule book |

## 1. Meet the workers
Picture a clinic. Riya walks in with a question.

**Two places to know first.** Every job happens in one of these:
- **Your Mac** is the clinic building. The app, the papers and the filing cabinet are here.
- **Google's computers** are an outside office. The four AI models work there. Our app sends them text over the internet, and they send a result back.

### Who they are

| Tool | What kind of tool is it? | Front end or back end? | Who it is in the clinic |
|---|---|---|---|
| **Streamlit** | A kit for building screens | **Front end** | The front desk counter |
| **Our own code** | The instructions we write for this app | **Back end** | The manager with a rule book |
| **pdfplumber** | PDF reading tool | **Back end** | The typist, who copies printed pages into plain text |
| **Gemini Decision 2** | AI model | **Back end** | The nurse at the door |
| **Gemini Embedding 2** | AI model | **Back end** | The person who sorts papers by topic |
| **Chroma** | Database | **Back end** | The filing clerk, with a cabinet |
| **Gemini 3.5 Flash-Lite** | AI model | **Back end** | The receptionist, writing in the back office |
| **DeepEval** | Testing tool | **Neither**, only for testing | The exam organiser |
| **Gemma 4** | AI model | **Neither**, only for testing | The outside examiner |
| **Python** | Programming language | **Both** | The language everyone speaks |

**The easy way to remember it:** Riya only ever sees **one** of these, Streamlit. Everything else works behind the door.

### What each one does, and where

| Tool | What it does | What it does not do | Where it works |
|---|---|---|---|
| **Streamlit** | Shows the chat, takes Riya's question, shows the reply. Remembers the chat while the tab is open | Does not think or search | Your Mac |
| **Our own code** | Tidies what the typist copied, cuts the papers into pieces, passes work between everyone, applies the rules, checks the source | Does not write answers. It only shows our fixed messages | Your Mac |
| **pdfplumber** | Opens a PDF and reports every word, where it sits on the page and how big it is. Finds tables that have drawn lines | Does not know what is a heading or a footer: our own code works that out. Cannot read scanned pages. It is not an AI | Your Mac |
| **Gemini Decision 2** | Gives a number for "is this an emergency?" and "is this asking for medical advice?" | Does not decide what Riya sees. Our own code does, using the number | Google's computers |
| **Gemini Embedding 2** | Turns text into a list of 768 numbers that stand for its meaning | Does not store the numbers and does not search | Google's computers |
| **Chroma** | Stores the pieces with their numbers, and finds the 5 closest to a question | Does not make the numbers and does not write answers | Your Mac |
| **Gemini 3.5 Flash-Lite** | Reads the 5 pieces and writes the reply. Also rewrites follow-up questions and drafts exam questions | Does not search. It sees only the pieces we hand it | Google's computers |
| **DeepEval** | Sends each exam reply to the examiner and collects the scores | Does not judge by itself | Your Mac |
| **Gemma 4** | Reads an exam reply and suggests a score with a reason | Does not have the final say. You do | Google's computers |
| **Python** | Runs our own code, Streamlit, pdfplumber, Chroma and DeepEval | Is not a worker with its own step | Your Mac |

**Chroma and your Mac: who stores what?** Chroma is the filing clerk. Your Mac is the building where the cabinet stands. Chroma decides how to file each piece and how to find it. The files themselves sit on your Mac's disk, in the project's `data/` folder. There is no Chroma website or account involved.

## 2. The whole job, from start to end
There are three parts. Part A happens before Riya arrives. Part B happens each time Riya asks. Part C is only for testing.

### Part A: getting the papers ready
Done once, and again whenever a paper changes. Example paper: the "Blood Test Preparation Guide", a 16-page PDF. One chapter is "Fasting blood sugar test".

| Step | Who does it | What happens, with the example | Where | What is saved, and where |
|---|---|---|---|---|
| A1 | **You and Claude** | Make the paper, a PDF: "Do not eat for 8 to 10 hours." (A made-up rule.) Also fill in the **register**: a list of every paper and chapter, with its test, branch and dates | Your Mac | The PDF and the register, in the `documents/` folder |
| A2 | **pdfplumber** | Copies out every word, with its place on the page and its size | Your Mac | Nothing yet |
| A3 | **Our own code** | Tidies the copy: drops "Page 6 of 16", reads from top to bottom, keeps tables whole with the small print under them, spots the headings. Then checks it against the register | Your Mac | The clean text, in the `data/` folder, so you can compare |
| A4 | **Our own code** | Cuts the clean text into small pieces called **chunks**. One piece is "How long to fast" | Your Mac | Nothing yet |
| A5 | **Our own code** | Sticks labels on each piece: paper name, page, chapter, section, branch, dates | Your Mac | Nothing yet |
| A6 | **Gemini Embedding 2** | Gets the piece and sends back 768 numbers, like `0.12, -0.45, 0.08…` | Google's computers | Nothing in our app yet. The numbers come back to your Mac |
| A7 | **Chroma** | Files three things together: the piece, its numbers and its labels | Your Mac | All three, in the `data/` folder |

**Part A in simple words**

- **A1.** You and Claude make a guide of clinic rules, like a printed school textbook. The register is its library card: what it is, and from which date it counts.
- **A2.** pdfplumber copies the printed words, but it copies everything, even the page numbers.
- **A3.** Our own code tidies the copy. If the guide and its library card don't match, it stops and says why.
- **A4.** Our own code cuts the clean text into small pieces, one topic on each piece.
- **A5.** Our own code puts a name sticker on each piece, so we always know which page it came from.
- **A6.** Our own code sends each piece to Gemini Embedding 2. It sends back a list of numbers that stands for what the piece means. Pieces with a similar meaning get similar numbers.
- **A7.** Our own code gives the piece, its numbers and its sticker to Chroma. Chroma puts them in the cabinet.

**Who carries things?** Our own code, every time. Gemini Embedding 2 and Chroma never talk to each other.

### Part B: answering Riya
Riya types: "How long should I not eat before a fasting sugar test?"

| Step | Who does it | What happens, with the example | Where | What is saved, and where |
|---|---|---|---|---|
| B1 | **Streamlit** | Shows the chat box. Riya types and presses send | Your Mac | The chat, only in the Mac's short-term memory. Gone when the tab is closed or refreshed |
| B2 | **Our own code** | Checks the question is not empty or longer than 500 characters, and that this chat has had fewer than 30 questions | Your Mac | Nothing |
| B3 | **Gemini Decision 2** | Reads the question and sends back numbers, such as "emergency: 1%, medical advice: 3%" (example numbers) | Google's computers | Nothing in our app |
| B4 | **Our own code** | Compares the numbers with our limits. Both are low, so it carries on. If not, Riya gets a fixed safety message | Your Mac | Nothing |
| B5 | **Gemini 3.5 Flash-Lite** | **Only for a follow-up.** Turns "Can I drink water before it?" into "Can I drink water before a fasting sugar test?" Riya's first question skips this. The completed question then goes through B3 and B4 again | Google's computers | Nothing in our app |
| B6 | **Gemini Embedding 2** | Turns Riya's question into 768 numbers | Google's computers | Nothing. The numbers are used once |
| B7 | **Chroma** | Compares Riya's numbers with the stored ones and hands over the 5 closest pieces. "How long to fast" comes first | Your Mac | Nothing new. It only reads the cabinet |
| B8 | **Our own code** | Checks the pieces are close enough. If none are, Riya sees "I couldn't find this in our clinic documents" | Your Mac | Nothing |
| B9 | **Gemini 3.5 Flash-Lite** | Reads the question and the pieces, writes "Do not eat for 8 to 10 hours", and names the piece it used | Google's computers | Nothing in our app |
| B10 | **Our own code** | Checks that the named piece is one we really handed over, then adds the source line | Your Mac | One log line in `data/`: time, chat ID, result, seconds, tokens. Never the question or answer |
| B11 | **Streamlit** | Shows the reply. "Where this answer comes from" under it opens the source: "Fasting blood sugar test, section How long to fast", and under it "Blood Test Preparation Guide, page 6" | Your Mac | The reply joins the chat in short-term memory |

**Part B in simple words**

- **B1.** Riya types a question on the screen and presses send.
- **B2.** Our own code checks the question: is it empty, or too long? Has this chat already had 30 questions?
- **B3.** Gemini Decision 2 reads the question and gives scores: how likely is it an emergency? How likely is it asking for medical advice?
- **B4.** Our own code looks at the scores. If a score is too high, Riya gets a safety message, such as "Call 112". If the scores are low, the question moves on.
- **B5.** Sometimes a question makes sense only if you heard the one before it. Gemini 3.5 Flash-Lite turns it into a full question. See the example below.
- **B6.** Gemini Embedding 2 turns the question into numbers, just as it did with the pieces in Part A.
- **B7.** Chroma looks in the cabinet and picks the 5 pieces whose numbers are closest to the question's numbers.
- **B8.** Our own code checks that the pieces really are close. If none are, Riya is told "I couldn't find this". The app never guesses.
- **B9.** Gemini 3.5 Flash-Lite reads the pieces, writes a short answer and says which piece it used.
- **B10.** Our own code checks that this piece is one it really handed over. Then it adds where the answer came from.
- **B11.** Riya sees the answer on the screen.

**More about B5: why does the first question skip it?**

- Riya's **first question** is "How long should I not eat before a fasting sugar test?" It names the test, and there is no earlier chat to look back at. Nothing needs fixing, so B5 is skipped.
- Riya's **second question** is "Can I drink water before it?" What is "it"? A person who heard the first question knows. The search does not.
- So B5 looks back at the chat and changes "it" to "a fasting sugar test". The full question is now "Can I drink water before a fasting sugar test?"
- The words have changed, so the full question gets the safety check (B3 and B4) once more. Then it goes to B6.

**Who carries things?** Our own code. It hands work to each worker and brings the result back.

**When the question is unclear:** if the answer depends on the test and neither the question nor the chat says which one, our own code asks "Which test is this about?" before searching. If the rule differs by branch, it asks which branch before writing the reply.

"Nothing in our app" means we don't save it. On the free plan, Google may keep the text it receives (see section 4).

### Part C: marking the exam
Only you see this part. Riya never does.

| Step | Who does it | What happens, with the example | Where | What is saved, and where |
|---|---|---|---|---|
| C1 | **Gemini 3.5 Flash-Lite** | Drafts exam questions from the papers | Google's computers | The drafts, in the `exam/` folder on your Mac |
| C2 | **You** | Approve, change or reject each question | Your Mac | Your choices, in `exam/` |
| C3 | **Our own code** | Sends each approved question through Part B, from B2 to B10, like a real patient's | Both | The replies, in `exam/runs/` |
| C4 | **Our own code** | Marks what has a clear yes or no: was the right piece found, in the right version of the paper? Was the safety message exact? | Your Mac | The marks, in `exam/runs/` |
| C5 | **DeepEval** | Hands each written reply to the examiner and collects the score | Your Mac | Nothing by itself |
| C6 | **Gemma 4** | Suggests a score with a reason, such as "0.9: matches the paper" | Google's computers | The score, in `exam/runs/` on your Mac |
| C7 | **You** | Say pass or fail before seeing the AI's score. Your decision counts | Your Mac | Your decision, in `exam/runs/` |

**Part C in simple words**

Think of a school exam. First, who is who:

| In a school | In our exam | Is it an AI? |
|---|---|---|
| The student | **The app itself**, everything in Part B | Partly. Some of its workers are |
| The teacher who drafts the questions | **Gemini 3.5 Flash-Lite** | Yes |
| The office helper who carries the papers | **Our own code**. This is also called "the script" | No |
| The exam organiser | **DeepEval** | No. It is a testing tool on your Mac |
| **The examiner** | **Gemma 4** | Yes. It reads the answer and suggests the marks |
| The head teacher | **You** | No. You have the final say |

Now, what happens:

- **C1.** Gemini 3.5 Flash-Lite reads our papers and drafts questions, each with the answer we expect.
- **C2.** You read each question. You keep it, change it or throw it away.
- **C3.** Our own code gives one question to the app, as if Riya had asked it. The app does not see the expected answer, just as a student does not see the answer sheet. Our own code saves the app's answer.
- **C4.** Our own code marks the easy yes-or-no things itself, such as "Did it find the right piece, in the right version of the paper?"
- **C5.** Some answers need reading to be marked. Our own code gives these to DeepEval. DeepEval adds the marking instructions and passes everything to the examiner, Gemma 4.
- **C6.** Gemma 4 reads the answer and suggests two scores from 0 to 1, each with a reason: is it correct? Does it stick to the clinic's papers? DeepEval collects the scores and gives them to our own code, which saves them.
- **C7.** You read the answer and say pass or fail. Only then do you see Gemma 4's scores, so they cannot sway you. Your decision is the one that counts.

**Who passes what to whom, for one written answer:** our own code → the app → our own code → DeepEval → Gemma 4 → DeepEval → our own code → you.

**DeepEval or Gemma 4?** DeepEval carries the answer to the examiner and brings the scores back. It never marks anything. Gemma 4 is the examiner, and does the marking.

### The four mix-ups to avoid
- **Copying and understanding are two jobs.** pdfplumber copies the words out of the PDF. Our own code decides what is a heading, a table or a footer.
- **Making the numbers and storing them are two jobs.** Gemini Embedding 2 makes them at Google. Chroma stores them on your Mac.
- **Finding and writing are two jobs.** Chroma finds the pieces. Gemini 3.5 Flash-Lite writes the reply.
- **Judging and deciding are two jobs.** Gemini Decision 2 gives a number. Our own code decides what to do with it.

## 3. The helpers backstage
Riya never sees these. Except for SQLite, they are not part of the app. They help us build, check and share it.

| Tool | What kind of tool is it? | Like | Why we use it |
|---|---|---|---|
| uv | Installer | A shopper with an exact list | Fetches the right version of every tool |
| pytest | Testing tool | A checklist | Tests the app again after every change |
| Playwright | Testing tool | A robot visitor | Opens the app and clicks like a person. We also use its browser to print our PDFs |
| ruff | Code checker | A spell-checker | Finds untidy code |
| mypy | Code checker | A second reader | Finds pieces of code that don't fit together |
| Git | Version history | A save button that remembers every version | Lets us go back if something breaks |
| Cloudflare quick tunnel | Sharing tool | A temporary door | Lets a reviewer open the app from your Mac. It closes when you stop it |
| SQLite (from build step 11) | Database, part of the back end | The index at the back of a book | Finds exact words |

## 4. Questions you may have

**What does it cost?** ₹0. We stay inside Google's free limits.

**Where does everything live?** The app, the clinic papers and the cabinet (with all the stored numbers) are on your Mac. The AI models are on Google's computers, so the app needs the internet.

**Does Google see what is typed?** Yes. On the free plan, Google may use the text to improve its products, and people may read it. That is why we use made-up data only.

**What if Google is down, or the free limit runs out?** Riya sees "Something went wrong. Please try again, or contact the front desk." The app never guesses.

**Can we swap a tool later?** The writing AI is easy to swap: one setting. The sorter is medium: all papers must be sorted again. The screen is hard: it would be built again.

**Is it installed yet?** Yes, since build step 1 (28 Dec 2026); pdfplumber was added in build step 2 (28 Dec 2026).


## Where the other details live
- Why we chose each tool, what else we looked at and what would change our mind: [decision-guide.md](../1-product/decision-guide.md)
