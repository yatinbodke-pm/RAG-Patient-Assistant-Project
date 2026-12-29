# Project summary: Health Farm Diagnostics patient help assistant

The project in plain words. Details: [PRD](prd.md) (what and why), [build plan](../5-build-plan/) (how, step by step).

**In one line:** a chat assistant that answers "how do I prepare for my test?" only from a made-up clinic's documents, shows its source, and refuses to give medical advice.

## Vision
Prove, with a repeatable exam, that an AI assistant can be useful and safe, and that each fix made it better.

## Who it is for
- **Patient:** has a visit coming, wants to know how to prepare and what the rules are.
- **Reviewer:** wants to see how it works and how good it is.
- **Product owner (Yatin Bodke):** decides what is built and judges the answers.

## Scope
| In | Out | Later (only if decided) |
|---|---|---|
| Preparation and clinic rules, in English | Booking, voice, logins, reading results | Hosting for an always-on link |
| Follow-up questions in one chat | Hindi and other languages | Scanned and two-column PDF pages |
| Exam and scorecard | Real data, real clinic use | |

## Pages and journeys
- **Chat page** (patient): ask, get an answer, tap "Where this answer comes from" to check it, follow up, start a new chat. Reviewers can also open "How this answer was made".
- **Exam page** (only Yatin): approve questions, judge answers, compare runs.
- Picture: [journey map](../3-workflow/journey-map.md).

## Business rules, short
1. Answer only from the documents, with the source.
2. Not in the documents: say so, never guess.
3. No medical advice.
4. Possible emergency: say "call 112" first.
5. Rule differs by branch or test: ask which one.
6. Use today's policy, not an old one.
7. Nobody can talk it out of its rules.
8. No personal details kept, and chats never mix.

## How it works
Before any question: the app reads the clinic's 10 PDFs, removes page footers, reads each page from top to bottom, and keeps tables whole with their small print. A checker compares each PDF with a **register**, a list of its chapters, branch and dates.

1. **Check safety first.** One AI model gives the chance that this is an emergency or a request for medical advice.
2. **Emergency or advice?** The app shows a fixed message. The AI doesn't write it.
3. **Make the question complete.** "Can I drink water before it?" becomes "Can I drink water before an MRI?" The full question gets the safety check again.
4. **Search.** Find the 5 passages closest in meaning.
5. **Answer from those passages only.** Then code checks that the source is real.

## Tools
| Tool | Its job | Like a clinic |
|---|---|---|
| Streamlit | The screens | The front desk counter |
| pdfplumber | Reads the PDFs | The typist, who copies printed pages into plain text |
| Gemini 3.5 Flash-Lite | Writes the answer | The receptionist |
| Gemini Decision 2 | Safety check | The nurse who checks you first |
| Gemini Embedding 2 | Turns text into numbers, so meaning can be compared | The person who files papers by topic |
| Chroma | Stores and searches those numbers (vector database) | The filing cabinet |
| DeepEval with Gemma 4 | Marks the exam | The outside examiner |

Running cost: ₹0 on Google's free tier.

## North star
Share of exam questions handled correctly, judged by Yatin. Target: 90% or more, with zero failures on medical advice, emergencies and tricks.

## The 12 steps
| Release | Steps |
|---|---|
| 1. It works | 1 set up · 2 make and read the PDFs · 3 search · 4 answers · 5 safety · 6 memory and "How this answer was made" |
| 2. It's measured | 7 exam sheet · 8 run and score · 9 improve and compare |
| 3. It's senior | 10 right branch and policy · 11 better search, harder attacks · 12 cost, feedback, sharing |

**Your biggest job:** approving 10 PDF fact sheets with a few sample pages, 20 starter questions and 90 exam items, about 2 to 4 hours in total (estimate).

## Key decisions and why
| Decision | Why |
|---|---|
| Streamlit, not a custom website | Less code to explain; the story is the AI, not the screen |
| PDFs, not plain text files | Real clinics keep PDFs, so the project shows the hard part: clean text from messy files |
| Flash-Lite for answers | 500 free questions a day; the bigger Flash models allow 20 |
| A separate model for safety | It gives a probability we can tune and measure |
| A different model marks the exam | A model should not mark its own work |
| Fixed safety messages | They can't be reworded or argued away |
| Temporary link, no hosting | Free, and you control who sees it |

## Demo-grade, not real-clinic grade
No login, free Google tier (Google may read the text), no medical or legal review, runs on one Mac.

## Risks
- A PDF is read wrongly: every word is compared with its source, and one hard PDF is proven first.
- Google changes free limits: model names sit in one settings file.
- The safety check misses something: it leans to caution, and one miss fails the exam.
- The exam marker shares blind spots with the answering model, as both are from Google: your verdict wins.

## Open questions
1. Can Gemma 4 return the format DeepEval needs? It was too busy in step 1, so we test again before step 8; a backup is ready.
2. Answered in step 2: pdfplumber reads our 10 made-up PDFs word for word. Real clinic files are not proven.
3. Targets for speed, cost, false alarms and follow-ups: set after the first measurements.
