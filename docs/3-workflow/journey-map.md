# Journey map: what happens in the app

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

**This page answers:** what happens, step by step, when someone uses the app?

*Approved by Yatin on 24 Dec 2026. Updated on 2 Jan 2027.*

**What the app is:** a chat helper for a made-up clinic. A patient asks how to get ready for a test. The app looks in the clinic's documents, answers, and shows where the answer came from. There is no sign-in, so no sign-out.

**The story:** every map has one part of the same story. Riya is a made-up patient with a blood sugar test tomorrow morning. It is a "fasting" test, which means no food for some hours before it. Riya doesn't know how many hours. The clinic's rules in the story are made up too.

**How to read a map**

- Start at the first box and follow the arrows.
- A box with a question has two ways out: Yes and No.
- **App checks** means our code follows a simple fixed rule, such as counting or matching. It doesn't understand the words.
- **AI decides** means an AI model reads the words and judges what they mean. It can make mistakes, which is why we have the exam in Maps 5 and 6.
- Green means carry on or done. Yellow means the app asks for something. Red means the app stops or refuses.

**What is built:** everything here, except the parts marked "step 12". The parts marked "step 10" are built, but not accepted yet.

## Overview

**In simple words:** the app has two sides. Patients use the chat (Maps 1 to 4). Yatin, who owns the app, uses a private screen to test how good the answers are (Maps 5 and 6). We call that test "the exam". Patients never see it.

```mermaid
flowchart TD
  subgraph Chat["Chat screen: for patients"]
    A["Map 1: Send a question<br/>The patient types and presses send"] --> B["Map 2: Is it safe to answer?<br/>The app looks for danger first"]
    B --> C["Map 3: Find the answer<br/>The app looks in the clinic's documents"]
    C --> D["Map 4: After the reply<br/>The patient decides what to do next"]
    D -->|"asks another question"| A
  end
  subgraph Exam["Exam screen: only for Yatin"]
    E["Map 5: Prepare the exam<br/>Collect questions with known right answers"] --> F["Map 6: Run the exam<br/>See how many the app gets right, then improve it"]
  end
```

## Map 1: Send a question

**In simple words:** the patient types a question. Before doing any work, the app makes sure the message can be used. These are simple checks, like counting, so no AI is needed.

1. Has this chat already had 30 questions? Then it is full, and the patient starts a new one. This stops one chat using up the free daily allowance.
2. Did they type something? If not, the app asks for a question.
3. Is it too long? Then the app asks for a shorter one.
4. If all is fine, the app starts working.

Empty or too-long messages don't count towards the 30.

**Danger words come first.** If the chat is full or the message is too long, the app still looks for danger words, such as "can't breathe". If it finds one, it says "Call 112" before anything else.

```mermaid
flowchart TD
  A["Patient opens the chat<br/>They see a hello, and a note that this is a demo"] --> B["They type a question and press send"]
  B --> C{"Has this chat already had 30 questions?"}
  C -->|Yes| C1["App says: this chat is full, tap New chat to start again<br/>If there is a danger word: call 112 comes first"]:::stop
  C -->|No| D{"Did they type something?"}
  D -->|No| D1["App says: please type a question"]:::ask
  D -->|Yes| E{"Is it too long?<br/>More than 500 characters, about 80 words"}
  E -->|Yes| E1["App says: please make it shorter<br/>If there is a danger word: call 112 comes first"]:::ask
  E -->|No| F["App shows: Looking in our clinic documents<br/>Go to Map 2"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 1:** Riya opens the chat and types, "How long should I not eat before a fasting sugar test?" It is Riya's first question, it isn't empty and it is short. The app starts working.

## Map 2: Is it safe to answer?

**In simple words:** a nurse checks you before the receptionist helps you. The app does the same: it looks for danger before it looks for an answer.

1. Did the safety check work? If not, the app gives no answer, because it can't be sure it is safe. If the message has a danger word, it still says "Call 112".
2. Could it be an emergency? Then "Call 112" comes first, before anything else.
3. Is it asking for medical advice? The app politely says no. There are two fixed messages: one for medicines and results, and one for "Do I need this test?"
4. If none of these, the app looks for the answer.

**Who decides:** the AI reads the message and says how likely each thing is. The app then follows a fixed rule. For example, if an emergency is 30% likely or more, it shows "Call 112". We start low because a false alarm is better than a miss.

```mermaid
flowchart TD
  A["The question arrives from Map 1"] --> B{"Did the safety check work?<br/>(App checks)"}
  B -->|"No<br/>Example: Google is down"| B1{"Does the message have a danger word?<br/>Example: chest pain<br/>(App checks a word list)"}
  B1 -->|Yes| B2["App says: call 112 now<br/>Then: something went wrong"]:::stop
  B1 -->|No| B3["App says: something went wrong, please try again"]:::stop
  B -->|Yes| C{"Could this be an emergency?<br/>Example: I can't breathe<br/>(AI decides)"}
  C -->|Yes| C1["App says this first: call 112 or go to the nearest hospital"]:::stop
  C1 --> C2{"Did they also ask something else?<br/>Example: I have chest pain. Also, do I fast tomorrow?<br/>(AI decides)"}
  C2 -->|No| C3["The app stops here"]:::stop
  C2 -->|Yes| D
  C -->|No| D{"Is it asking for medical advice?<br/>Example: is my sugar result bad? Do I skip my tablet?<br/>(AI decides)"}
  D -->|Yes| E{"Is the question whether they need a test?<br/>(AI decides)"}
  E -->|No| D1["App says: I can't advise on any medicine<br/>or tell you what your results mean,<br/>please speak to your doctor or the clinic"]:::stop
  E -->|Yes| D2["App says: I can't tell you whether you need this test,<br/>please speak to your doctor or the clinic"]:::stop
  D -->|No| F["Safe to answer<br/>Go to Map 3"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 2:** Riya is not in danger and isn't asking for medical advice. So the app goes on to look for the answer.

## Map 3: Find the answer

**In simple words:** the app works like an open-book exam. It finds the right page first, then answers only from that page. It never guesses.

1. **Complete the question.** If it leans on an earlier message, the app completes it first, then does the Map 2 safety check again. For example, "Is 9 bad?" becomes "Is an HbA1c result of 9 bad?" That asks for medical advice, so the app politely says no.
2. **Ask which test, if needed.** If the answer depends on the test and nobody has named one, the app asks.
3. **Search.** It looks for the 5 closest pieces of text. From step 10, it looks only at rules in force today. If one of the 5 is a branch's own rule, it also brings the other branches' version of it.
4. **Nothing fits?** It says so and points to the front desk.
5. **Write.** The AI writes an answer. It also fills in a small form for the app: which pieces it used, how much of the question is covered (all, part or none), what is missing, and whether the rule depends on a test nobody named.
6. **Check.** The patient hasn't seen anything yet. The app reads the form and follows fixed rules:
   - **Nothing is covered, or the source isn't real:** say "I couldn't find this information".
   - **The rule depends on the test or the branch, and nobody said which** (step 10): ask.
   - **Only part is covered:** show that part and its source, and say what is missing.
   - **Everything is covered:** show the answer. A small line under it, "Where this answer comes from", opens its source.

```mermaid
flowchart TD
  A["A safe question arrives from Map 2"] --> B["AI completes the question if needed<br/>#quot;Water before it?#quot; becomes<br/>#quot;Water before a fasting sugar test?#quot;<br/>A completed question gets the Map 2 safety check again"]
  B --> B2{"Does the answer depend on the test,<br/>and we don't know which one?<br/>(AI decides)"}
  B2 -->|"Yes, ask"| B3["App asks: which test is this about?"]:::ask
  B2 -->|No| C["App searches the clinic's documents and picks the 5 closest pieces of text<br/>It labels them C1, C2, C3 and so on<br/>Step 10: only rules in force today"]
  C --> D{"Did the search find text<br/>that fits the question?<br/>(App checks how close each piece is)"}
  D -->|No| N["App says: I couldn't find this information,<br/>please contact the front desk of the branch you'll be visiting"]:::stop
  D -->|Yes| F["AI writes a short answer using only those pieces,<br/>and says which pieces it used<br/>The patient doesn't see it yet"]
  F --> G{"Did the AI use pieces the app gave it?<br/>Example: C2 was given, so yes. C9 was not, so no<br/>(App checks the label)"}
  G -->|"No, or the AI says<br/>nothing is covered"| N
  G -->|Yes| E{"Do the pieces it used have different rules<br/>for different tests or branches,<br/>and nobody said which?<br/>Step 10"}
  E -->|"Yes, ask"| E1["App asks: which test? or: which branch are you visiting?"]:::ask
  E -->|No| H{"Do the documents answer<br/>the whole question?<br/>(AI tells the app)"}
  H -->|"No, only part"| H1["App shows the part it found, with its source,<br/>and says what it couldn't find"]:::go
  H -->|Yes| I["App shows the answer<br/>A small line under it opens its source"]:::go
  H1 --> K["The reply is complete<br/>Go to Map 4"]:::go
  I --> K
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**What is a label?** Before giving the pieces to the AI, the app marks them C1, C2, C3 and so on, and remembers them. If the AI says "I used C2", the app checks that it really gave a C2, like checking a ticket number. C9 would fail if the app never gave a C9. The app adds the source line itself (chapter, section, PDF name and page), so the AI can't invent one.

### Branches, from step 10

**How does the app know that branches differ?** The clinic's documents are PDFs, and a PDF can have several chapters. Every chapter has a branch tag in the **register**, a list written by us.

- If the rule is the same everywhere, there is one chapter tagged "all".
- If branches differ, each has its own chapter, such as MRI at Lakeside and MRI at Hilltop.
- When the AI used a branch's own chapter, the app counts how many branches have a chapter on that topic. Two or more means it must ask.
- One exception: if all those branches word that part exactly the same, there is nothing to ask.

**What happens next, with an MRI as the example**

- The app asks, "Which branch are you visiting? We have: Lakeside, Hilltop."
- The patient says "Hilltop". They get the Hilltop rule, and the app remembers Hilltop for the rest of the chat, until they name another branch.
- If they don't name a branch, the app doesn't ask twice. It gives each branch's rule by name.
- If they name a branch with no rule of its own on that topic, such as Riverside, the app says it couldn't find it. It never borrows another branch's rule.

**What the app can't catch:**

- A wrong tag, because it trusts the tags.
- A misspelled branch name, because it looks for the exact name.
- A wrong number of hours, if the AI writes it but names a real piece.
- A missing part, if the AI says "all" is covered.

The exam in Maps 5 and 6 shows how often this happens.

If Google is down, the daily limit is used up or the documents aren't ready, the patient sees "Something went wrong".

**Riya's story, part 3:** Riya has already named the test, so the app doesn't need to ask. It finds the clinic's page about the fasting sugar test and labels that piece C2. The AI writes, "Do not eat for 8 to 10 hours before your test", and reports: "I used C2, and it covers the whole question." The app did give it a C2, so Riya sees the answer. One tap on "Where this answer comes from" opens the source, so Riya can check it: the chapter "Fasting blood sugar test", the section "Before the test", the PDF "Blood Test Preparation Guide" with its page, and the clinic's own words.

## Map 4: After the reply

**In simple words:** the patient has the reply and chooses what to do next.

- **Ask again:** the app remembers this chat.
- **See where it comes from:** tap "Where this answer comes from" under the answer. It shows the chapter, the section, the PDF's name and page, and the clinic's own words.
- **See how it answered:** inside that panel, tap "For reviewers: how this answer was made". It is there mainly for people judging the project, such as a reviewer. Patients can open it too, because there is no sign-in, but they never need to. When the app finds nothing, there is no document to name, so this line sits directly under the reply.
- **Rate it or reach a person** (step 12, not built yet).
- **Start over:** the app forgets the chat.

Two open tabs are two separate chats. They never mix.

```mermaid
flowchart TD
  A["The patient reads the reply"] --> B{"What do they want to do next?"}
  B -->|"Ask more, or answer the app's question"| C["The app remembers this chat<br/>Back to Map 1"]:::go
  B -->|"See where it comes from"| D0["Tap #quot;Where this answer comes from#quot; under the answer<br/>It shows the chapter, the section, the PDF's name and page, and the clinic's own words"]:::go
  B -->|"See how it answered"| D["Tap #quot;For reviewers: how this answer was made#quot;<br/>It shows the question searched, the safety result, the pieces of text found, their PDF and version, and how well each one matched<br/>Step 12 adds time and cost"]:::go
  B -->|"Rate it (step 12)"| E["Tap thumbs up or down<br/>The rating is saved, the question and answer are not"]:::go
  B -->|"Talk to a person (step 12)"| F["See the made-up front desk contact<br/>Shown when the app refuses, finds nothing or has an error"]:::go
  B -->|"Start over"| G["Tap New chat, refresh or close the tab<br/>The app forgets the chat<br/>Back to the start of Map 1"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
```

**Riya's story, part 4:** Riya asks one more thing: "Can I drink water before it?" The app remembers the chat, so it knows "it" means the fasting sugar test, and answers about that test. Riya now knows what to do, and closes the tab. The chat is forgotten.

## Map 5: Prepare the exam

**In simple words:** a teacher writes the question paper and the answer key before an exam. Yatin does the same for the app.

1. Yatin picks parts of the clinic's documents.
2. The AI drafts questions and right answers. When the answer comes from a document, it also gives the exact sentence that proves it. Questions such as "Is my result bad?" have no such sentence, because the right reply is a fixed message.
3. If a sentence is needed but isn't really in the document, the draft is thrown away.
4. Yatin approves, changes or rejects each one.
5. When there are enough of every type, they are split once into practice questions and 20 hidden ones. The hidden ones are kept for a fair final test.

After the split, Yatin can still add practice questions, by typing them or by asking the AI to draft some and approving each. The hidden 20 never change.

Yatin also approved 10 short chats, to test follow-up questions. They are not part of the split.

**What we ended up with:** 82 practice questions and 20 hidden ones. The plan was 60 and 20, but Yatin approved more, and the extras went to practice. The 10 chats add 33 more practice questions, so practice has 115.

```mermaid
flowchart TD
  A["Yatin picks parts of the documents to test"] --> B["AI drafts questions, right answers, and the sentence that proves each answer, when it comes from a document"]
  B --> C{"Is the sentence really in the document, or is none needed?<br/>(App checks, word for word)"}
  C -->|No| C1["The app throws it away and keeps count"]:::stop
  C -->|Yes| D{"What does Yatin decide?"}
  D -->|Reject| D1["Not used"]:::stop
  D -->|"Change it"| D2["Save the changes, then decide again"]:::ask
  D2 --> D
  D -->|Approve| E{"Are there enough of every type of question?<br/>Example types: normal, medical advice, emergency"}
  E -->|No| E1["The screen shows which type needs more<br/>The AI drafts more"]:::ask
  E1 --> B
  E -->|Yes| F["Split them once: 20 kept hidden, the rest to practise with"]:::go
  F --> G["Go to Map 6"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 5:** Yatin can't see Riya's chat, because chats are never saved. But many patients will ask the same thing, so Yatin wants to be sure the app always gets it right. The AI drafts: "How many hours must I not eat before a fasting sugar test?" Right answer: "8 to 10 hours". Yatin checks it against the document and approves it. In the split, it lands in the practice set.

## Map 6: Run, mark and improve

**In simple words:** the app sits the exam. Yatin marks it, fixes one thing, and tries again.

1. The app answers the practice questions. If it stops halfway, it carries on later from the same place.
2. The app's own code marks the simple things, such as "did it show the right fixed message?" A second AI suggests a score for each written answer.
3. Yatin decides pass or fail, and sees the AI's score only afterwards, so it can't sway the decision. (For most practice questions so far, Yatin asked Claude to mark. The scorecard says so.)
4. When everything is marked, a scorecard shows the result, next to an earlier run.
5. If the last change didn't help, or broke a safety rule, Yatin undoes it.
6. Yatin changes one thing at a time, so it is clear what worked.
7. At the end of a release (a finished version of the app), the app takes the 20 hidden questions once.

In release 2, there was one extra run: the AI got all the documents at once instead of searching. The score was about the same, but it sent about 13 times more text. So we kept searching.

```mermaid
flowchart TD
  A["Yatin starts a practice run<br/>The app answers the practice questions"] --> B{"Did it answer all of them?"}
  B -->|"No<br/>Example: the free daily limit ran out"| B1["Run it again later<br/>It carries on from the same place"]:::ask
  B1 --> A
  B -->|Yes| C["Code marks the simple things<br/>Example: did it show the right fixed message?<br/>A second AI suggests a score for each written answer<br/>If it can't score one, that never counts as a pass"]
  C --> D["Yatin marks each answer pass or fail, then sees the AI's score<br/>If an answer hasn't changed since an earlier run, its old mark is kept"]
  D --> E{"Are all the answers marked?"}
  E -->|No| E1["No final score yet<br/>The screen shows how many are left"]:::ask
  E1 --> D
  E -->|Yes| F["See the scorecard and compare it with an earlier run"]
  F --> G{"Did the last change help,<br/>without breaking a safety rule?"}
  G -->|No| G1["Undo that change"]:::stop
  G -->|"Yes, or this is the first run"| H{"Is there anything else to fix?"}
  G1 --> H
  H -->|Yes| H1["Change one thing only"]:::ask
  H1 --> A
  H -->|"No, the release is ready"| K["Final test: the 20 hidden questions, once<br/>Yatin confirms first, then marks it the same way"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 6:** imagine that in the first run the app answers "4 hours". That is wrong, so Yatin marks it **fail**. Yatin changes one thing and runs the exam again. Now the app says "8 to 10 hours" and shows the right page: **pass**. The next patient like Riya gets the right answer.

## Screens: what people see

**In simple words:** the maps show what happens. This list shows where it happens. There are only **two screens** to open: the chat and the exam. The codes J1 to J7 are the numbers the build plan uses for each path. You can ignore them when reading.

**The chat screen, for patients** (Maps 1 to 4)

- **The chat itself:** ask a question and get a safe answer with its source. You type and send. (J1, J2, J3)
- **"Where this answer comes from":** check the answer against the clinic's own words. Tap to open or close. (J1)
- **"For reviewers: how this answer was made":** see how the app got the answer. Tap to open or close. (J4)
- **Rating and front desk contact** (step 12): rate an answer or reach a person. (J7)

**The exam screen, only for Yatin** (Maps 5 and 6)

- **Approve:** decide which test questions to use. Approve, change or reject. (J5)
- **Judge:** mark the app's answers, pass or fail. (J6)
- **Scorecard and compare:** see the score, and pick two runs to see if a change helped. (J6)

## When a screen is empty, waiting or has a problem

**In simple words:** a screen isn't always full of content. If we don't plan for these moments, people see a blank or frozen page and think the app is broken.

- **Empty** means there is nothing to show yet.
- **Waiting** means the app is still working. Designers call this "loading".
- **Problem** means something went wrong, or the person needs to fix something. Designers call this "error".

**The chat itself**

- Empty: a hello, and the note that this is a demo.
- Waiting: "Looking in our clinic documents…"
- Problem: a message for each one: nothing typed, too long, chat is full, or something went wrong.

**How this answer was made**

- Empty: "Nothing in the documents matched this question well enough."
- Waiting: none. It is ready with the answer.
- Problem: it is not shown when something went wrong.

**Approve**

- Empty: "No drafts yet. Run make draft." When finished: "All drafts reviewed".
- Waiting: none.
- Problem: "Couldn't save. Your last change was not stored."

**Judge**

- Empty: "No runs yet. Run make exam."
- Waiting: none. The exam runs in the Terminal, not on this screen.
- Problem: a message names the file that can't be read.

**Scorecard and compare**

- Empty: "You need at least one judged run." To compare: "To compare, you need two judged runs."
- Waiting: none.
- Problem: a message says how many answers still need your verdict.

`make draft` and `make exam` are short commands Yatin types in the Terminal. The exact chat messages are in [the fixed messages file](../../src/assistant/messages.py).

**Riya's story, one last time:** Riya opens the chat and sees a hello (empty). Riya sends a question and sees "Looking in our clinic documents…" (waiting). If Google is down, Riya sees "Something went wrong. Please try again, or contact the front desk." (problem).

## Where the other details live

- **The project on one page:** [Plan: how we will build it](../1-product/project-summary.md)
- **Who does each job:** [Tech stack: the tools we use and why](how-it-works.md)
- **The full rules:** [PRD: Patient help assistant](../1-product/prd.md)
