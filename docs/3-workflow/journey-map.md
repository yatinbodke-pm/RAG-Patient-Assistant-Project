# Journey map

Status: approved by Yatin on 24 Dec 2026.

This page shows what happens in the app, step by step, in plain words. There is no sign-in, so no sign-out.

**What the app is:** a chat helper for a made-up clinic. A patient asks how to get ready for a test. The app looks in the clinic's documents, answers, and shows where the answer came from.

**How to read a map**
- Start at the first box and follow the arrows.
- A box with a question has two ways out: Yes and No.
- **App checks** = our code follows a simple fixed rule, such as counting or matching. It doesn't understand the words.
- **AI decides** = an AI model reads the words and judges what they mean. It can make mistakes, which is why we have the exam in Maps 5 and 6.
- "Build step 10" means a part we add later. We build the app in 12 steps, and that part arrives in the 10th.
- Colours: green = carry on or done, yellow = the app asks for something, red = the app stops or refuses.

**The story:** every map has one part of the same story. Riya is a made-up patient with a blood sugar test tomorrow morning. It is a "fasting" test, which means no food for some hours before it. Riya doesn't know how many hours. The clinic's rules in the story are made up too.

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
3. Does the patient want a doctor's opinion? The app politely says no.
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
  C -->|No| D{"Do they want a doctor's opinion?<br/>Example: is my sugar result bad?<br/>(AI decides)"}
  D -->|Yes| D1["App says: I can't give medical advice, please speak to your doctor"]:::stop
  D -->|No| F["Safe to answer<br/>Go to Map 3"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 2:** Riya is not in danger and isn't asking for a doctor's opinion. So the app goes on to look for the answer.

## Map 3: Find the answer

**In simple words:** the app works like an open-book exam. It finds the right page first, then answers only from that page. It never guesses.

1. If the question leans on an earlier message, the app completes it first, then does the Map 2 safety check again on the full question. For example, "Is 9 bad?" becomes "Is an HbA1c result of 9 bad?", which asks for a doctor's opinion, so the app politely says no. Only then, if the answer depends on the test and it still doesn't know which one, it asks.
2. It searches the clinic's documents for the closest pieces of text.
3. If nothing fits, it says so and points to the front desk.
4. If branches have different rules and the patient didn't name a branch, it asks which one. If the rule is the same everywhere, or we know the branch, it carries on.
5. The AI writes an answer. It also fills in a small form for the app: which piece of text it used, how much of the question is covered (all, part or none), and what is missing.
6. The app reads the form and follows fixed rules:
   - **The label is real and everything is covered:** show the answer. A small line under it, "Where this answer comes from", opens its source.
   - **Only part is covered:** show that part and its source, and say what is missing.
   - **Nothing is covered, or the label isn't real:** say "I couldn't find this". The patient never sees the AI's answer.
7. If the question is about the patient's own medicine, it adds "ask your doctor".

**What is a label?** The app marks the 5 pieces of text C1 to C5 before giving them to the AI. It remembers which 5 it gave for this question. If the AI says "I used C2", the app checks that C2 is one of those 5, like checking a ticket number. C9 would fail, because the app never gave a C9. The app adds the source line itself (chapter, section, PDF name and page), so the AI can't invent one.

**How does the app know that branches differ?** It doesn't read or compare the rules. The clinic's documents are PDFs, and a PDF can have several chapters. Every chapter has a branch tag in the register, a list written by us. If the rule is the same everywhere, there is one chapter tagged "all". If branches differ, each has its own chapter, such as MRI at Lakeside and MRI at Hilltop. The app counts them: two or more branch chapters on the same topic means it must ask.

**What the app can't catch:** a wrong tag, because it trusts the tags. Also, if the AI uses a real label but writes the wrong number of hours, or says "all" when a part is missing, the app won't notice. The exam in Maps 5 and 6 shows how often this happens.

The branch question and skipping out-of-date rules come later, in build step 10. If Google is down, the daily limit is used up or the documents aren't ready, the patient sees "Something went wrong".

```mermaid
flowchart TD
  A["A safe question arrives from Map 2"] --> B["AI completes the question if needed<br/>#quot;Water before it?#quot; becomes<br/>#quot;Water before a fasting sugar test?#quot;<br/>A completed question gets the Map 2 safety check again"]
  B --> B2{"Do we need to ask which test?<br/>Only if the answer depends on the test and we don't know which one<br/>(AI decides)"}
  B2 -->|"Yes, ask"| B3["App asks: which test is this about?"]:::ask
  B2 -->|No| C["App searches the clinic's documents and picks the 5 closest pieces of text<br/>It labels them C1 to C5<br/>Added in build step 10: skip out-of-date rules"]
  C --> D{"Did the search find text<br/>that fits the question?<br/>(App checks how close each piece is)"}
  D -->|No| N["App says: I couldn't find this, please contact the front desk"]:::stop
  D -->|Yes| E{"Do we need to ask which branch?<br/>Only if branches have their own chapters on this topic, and the patient didn't name a branch<br/>(App counts the branch chapters, AI spots a branch name)<br/>Added in build step 10"}
  E -->|"Yes, ask"| E1["App asks: which branch are you visiting?"]:::ask
  E -->|"No, same rule everywhere<br/>or we know the branch"| F["AI writes a short answer using only those pieces<br/>It also tells the app which piece it used, and if the answer covers all, part or none of the question"]
  F --> G{"Did the AI use one of the 5 pieces the app gave it?<br/>Example: C2 is one of C1 to C5, so yes. C9 is not, so no<br/>(App checks the label)"}
  G -->|"No, or the AI says<br/>nothing is covered"| N
  G -->|Yes| H{"Do the documents answer<br/>the whole question?<br/>(AI tells the app)"}
  H -->|"No, only part"| H1["App answers the part it found, with its source, and says what it couldn't find"]:::go
  H -->|Yes| I["App gives the answer<br/>A small line under it opens its source: chapter, section, PDF name and page"]:::go
  H1 --> J{"Is it about the patient's own medicine?<br/>Example: do I skip my tablet?<br/>(AI decides)"}
  I --> J
  J -->|Yes| J1["App adds: please ask your doctor about your own medicine"]:::go
  J -->|No| K["The reply is complete<br/>Go to Map 4"]:::go
  J1 --> K
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 3:** Riya has already named the test, so the app doesn't need to ask. It finds the clinic's page about the fasting sugar test and labels that piece C2. The AI writes, "Do not eat for 8 to 10 hours before your test", and reports: "I used C2, and it covers the whole question." C2 is one of the 5 pieces the app gave it, so Riya sees the answer. Below it is a small line, "Where this answer comes from". One tap opens the source, so Riya can check it: "Fasting blood sugar test, section Before your test", then "Blood Test Preparation Guide, page 6", then the clinic's own words.

## Map 4: After the reply

**In simple words:** the patient has the reply and chooses what to do next.

- **Ask again:** the app remembers this chat.
- **See where it comes from:** tap "Where this answer comes from" under the answer. It shows the chapter, the section, the PDF's name and page, and the clinic's own words.
- **See how it answered:** inside that panel, tap "For reviewers: how this answer was made" to see how the app got there. It is there mainly for people judging the project, such as a reviewer. Patients can open it too, because there is no sign-in, but they never need to. When the app finds nothing, there is no document to name, so this line sits directly under the reply.
- **Rate it or reach a person:** these come later, in build step 12.
- **Start over:** the app forgets the chat.

Two open tabs are two separate chats. They never mix.

```mermaid
flowchart TD
  A["The patient reads the reply"] --> B{"What do they want to do next?"}
  B -->|"Ask more, or answer the app's question"| C["The app remembers this chat<br/>Back to Map 1"]:::go
  B -->|"See where it comes from"| D0["Tap #quot;Where this answer comes from#quot; under the answer<br/>It shows the chapter, the section, the PDF's name and page, and the clinic's own words"]:::go
  B -->|"See how it answered"| D["Tap #quot;For reviewers: how this answer was made#quot;, inside that panel<br/>If nothing was found, it is directly under the reply<br/>It opens a small section showing: the question searched, the safety result, the pieces of text found, which version of the PDF each came from, and how well each one matched<br/>Added in build step 12: time and cost"]:::go
  B -->|"Rate it<br/>Added in build step 12"| E["Tap thumbs up or down<br/>The rating is saved, the question and answer are not"]:::go
  B -->|"Talk to a person<br/>Added in build step 12"| F["See the made-up front desk contact<br/>Shown when the app refuses, finds nothing or has an error"]:::go
  B -->|"Start over"| G["Tap New chat, refresh or close the tab<br/>The app forgets the chat<br/>Back to the start of Map 1"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
```

**Riya's story, part 4:** Riya asks one more thing: "Can I drink water before it?" The app remembers the chat, so it knows "it" means the fasting sugar test. It answers about that test. Riya now knows what to do, and closes the tab. The chat is forgotten.

## Map 5: Prepare the exam

**In simple words:** a teacher writes the question paper and the answer key before an exam. Yatin does the same for the app.

1. Yatin picks parts of the clinic's documents.
2. The AI drafts questions, right answers, and, when the answer comes from a document, the exact sentence that proves it. Questions such as "Is my result bad?" have no such sentence, because the right reply is a fixed message.
3. If a sentence is needed but isn't really in the document, the draft is thrown away.
4. Yatin approves, changes or rejects each one.
5. When there are enough of every type, they are split: 60 to practise with, and 20 kept hidden for a fair final test. This happens only once, so hidden questions stay hidden.

Yatin also approves 10 short chats, to test follow-up questions. They are not part of the split.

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
  E -->|Yes| F["Split the 80 questions: 60 to practise with, 20 kept hidden"]:::go
  F --> G["Go to Map 6"]:::go
  classDef go fill:#d7f0dd,stroke:#2e7d46,color:#111
  classDef ask fill:#fff1c9,stroke:#a67c00,color:#111
  classDef stop fill:#fbdcdc,stroke:#b23b3b,color:#111
```

**Riya's story, part 5:** Yatin can't see Riya's chat, because chats are never saved. But many patients will ask the same thing, so Yatin wants to be sure the app always gets it right. The AI drafts this: "How many hours must I not eat before a fasting sugar test?" Right answer: "8 to 10 hours". Yatin checks it against the document and approves it. In the split, it lands in the practice set.

## Map 6: Run, mark and improve

**In simple words:** the app sits the exam. Yatin marks it, fixes one thing, and tries again.

1. The app answers the practice questions. If it stops halfway, it carries on later from the same place.
2. The app's own code marks the simple things, such as "did it show the right fixed message?" A second AI suggests a score for each written answer.
3. Yatin decides pass or fail, and sees the AI's score only afterwards, so it can't sway the decision.
4. When everything is marked, a scorecard shows the result next to an earlier run.
5. If the last change didn't help, or broke a safety rule, Yatin undoes it.
6. Yatin changes one thing at a time, so it is clear what worked.
7. At the end of a release (a finished version of the app), the app takes the 20 hidden questions once.

In release 2, there is one extra run: the AI gets all the documents at once instead of searching. This shows whether searching was worth it.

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

**Riya's story, part 6:** in the first run, the app answers "4 hours". That is wrong, so Yatin marks it **fail**. Yatin changes one thing and runs the exam again. Now the app says "8 to 10 hours" and shows the right page: **pass**. The next patient like Riya gets the right answer.

## Screens: what people see

**In simple words:** the maps show what happens. This table shows where it happens. There are only **two screens** to open: the chat and the exam. The chat has four parts and the exam has three, which makes the seven rows.

| Screen | Part | What it is for | What you do there | Map | Journey |
|---|---|---|---|---|---|
| **Chat** (patients) | The chat itself | Ask a question and get a safe answer with its source | Type and send | 1 to 4 | J1, J2, J3 |
| | "Where this answer comes from" | Check the answer against the clinic's own words | Tap to open or close | 4 | J1 |
| | "For reviewers: how this answer was made" | See how the app got the answer | Tap to open or close | 4 | J4 |
| | Rating and front desk contact (build step 12) | Rate an answer or reach a person | Tap thumbs up or down | 4 | J7 |
| **Exam** (only Yatin) | Approve | Decide which test questions to use | Approve, change or reject | 5 | J5 |
| | Judge | Mark the app's answers | Pass or fail | 6 | J6 |
| | Scorecard and compare | See the score, and if a change helped | Pick two runs | 6 | J6 |

"Journey" is the number the build plan uses for each path. You can ignore it when reading.

## What the screen says when it is empty, waiting or has a problem

**In simple words:** a screen isn't always full of content. If we don't plan for these three moments, people see a blank or frozen page and think the app is broken.

- **Empty:** there is nothing to show yet.
- **Waiting:** the app is still working. Designers call this "loading".
- **Problem:** something went wrong, or the person needs to fix something. Designers call this "error".

| Part | Empty | Waiting | Problem |
|---|---|---|---|
| The chat itself | A hello, and the note that this is a demo | "Looking in our clinic documents…" | A message for each problem: nothing typed, too long, chat is full, or something went wrong |
| How this answer was made | "Nothing in the documents matched this question well enough." | No wait: it is ready with the answer | Not shown when something went wrong |
| Approve | "No drafts yet. Run make draft." When finished: "All drafts reviewed" | No wait | "Couldn't save. Your last change was not stored." |
| Judge | "No runs yet. Run make exam." | No wait: the exam runs in the Terminal, not on this screen | "This run's file can't be read: {file}" |
| Scorecard and compare | "You need at least one judged run." To compare: two | No wait | "{n} answers still need your verdict" |

`make draft` and `make exam` are short commands Yatin types in the Terminal. `{file}` and `{n}` are filled in by the app, for example "3 answers still need your verdict". The exact chat messages are in [the fixed messages file](../../src/assistant/messages.py).

**Riya's story, one last time:** Riya opens the chat and sees a hello (empty). Riya sends a question and sees "Looking in our clinic documents…" (waiting). If Google is down, Riya sees "Something went wrong. Please try again, or contact the front desk." (problem).
