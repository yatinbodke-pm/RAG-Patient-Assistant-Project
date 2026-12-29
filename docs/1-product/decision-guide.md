# Decision guide: what we chose and why

Every choice, its reason and its trade-off. Written 24 Dec 2026, before any code. When a decision changes, update this guide.

**In one line:** we are building a small chat assistant that answers "how do I prepare for my test?" from a made-up clinic's documents, using free Google AI models, and we prove its quality with an exam.

**How to read it:** each decision says what we chose, why, what else we could have picked, what we give up, and what would change our mind.

## 1. All decisions on one page

| # | Question | We chose | Main reason | What we give up |
|---|---|---|---|---|
| 1 | What screen tool? | Streamlit | Least code to explain | Full control of the look |
| 2 | Which AI writes answers? | Gemini 3.5 Flash-Lite | 500 free requests a day | Some answer quality, maybe |
| 3 | Which AI checks safety? | Gemini Decision 2 | Gives a probability we can tune | One more AI call per message |
| 4 | Which AI turns text into numbers? | Gemini Embedding 2 | Free and current | Changing it means preparing all documents again |
| 5 | Where are the numbers stored? | Chroma | Free, runs on the Mac, no server | Not set up for many users |
| 6 | Who marks the exam? | DeepEval with Gemma 4 | The answering AI doesn't mark itself | Both AIs are from Google |
| 7 | When does safety run? | First, before any search | An emergency should not wait | A little more time per message |
| 8 | Who writes safety messages? | Us, as fixed text | The AI can't reword them | They sound less personal |
| 9 | How do we show it? | Temporary link and a video | Free, and you control who sees it | Not always online |
| 10 | What is the clinic called? | Health Farm Diagnostics | Your choice; web search found no clinic with that name | Not a trademark check |
| 11 | How does the chat look? | The usual chat bubbles, with "Where this answer comes from" under each answer | Clean, and the answer stands alone | The source is one tap away, so a wrong document is harder to notice |
| 12 | What do the clinic's documents look like? | 10 made-up PDFs, 78 pages | Real clinics keep PDFs | More work than plain text files |
| 13 | What reads the PDFs? | pdfplumber, with our own rules | Every rule can be explained | It can't read scans |

## 2. Words you need first

| Word | Meaning |
|---|---|
| AI model | A program that reads text and gives a reply. Google offers several, each good at different jobs |
| RAG | Look it up in the documents first, then answer |
| Extraction | Getting the words out of a file, in the right order |
| Register | Our list of every PDF and chapter, with its test, branch and dates |
| Chunk | A small piece of a document |
| Embedding | A list of numbers that stands for the meaning of a text |
| Vector database | A store that quickly finds the closest meanings |
| Probability | How likely something is, from 0% to 100% |
| Cut-off (threshold) | The point where we say "yes, treat this as an emergency" |
| Free tier | Google's free plan, with limits |
| Rate limit | How many requests you may send in a minute or a day |
| Token | A small piece of a word. Limits and prices count tokens |
| API key | A secret password that lets our app use Google's AI |

## 3. What happens when a patient asks a question

See the [journey map](../3-workflow/journey-map.md): Maps 1 to 4 show every step, with Riya as the example.

## 4. The fact that shaped everything: your free limits

We read these from your own Google AI Studio page on 24 Dec 2026 (fact).

| Model | Requests a day | Good enough for us? |
|---|---|---|
| Gemini 3.8 Flash and 3.6 Flash | 20 | No |
| Gemini 3.5 Flash-Lite | 500 | Yes, for answers |
| Gemini Decision 2 | 10,000 | Yes, for safety checks |
| Gemini Embedding 2 | 1,000 | Yes, for search |
| Gemma 4 31B | 14,400 | Yes, for marking the exam |

**Why it matters:** one exam run needs about 100 answering requests (estimate). With 20 a day, one run would take about 5 days. With 500 a day, we can do about 4 runs a day.

**Lesson:** the bigger model is no use if you can't run it often enough to test it.

## 5. The AI models, one by one

### Which model works at which stage

The maps are in the journey map.

| Stage | Map | AI model |
|---|---|---|
| Check the message (empty, too long) | 1 | None, just our code |
| Safety check | 2 | Gemini Decision 2 |
| Complete a follow-up question | 3 | Gemini 3.5 Flash-Lite |
| Search the documents | 3 | Gemini Embedding 2 |
| Write the answer | 3 | Gemini 3.5 Flash-Lite |
| Check the source | 3 | None, just our code |
| Draft test questions | 5 | Gemini 3.5 Flash-Lite |
| Suggest scores for answers | 6 | Gemma 4 (backup: Gemini 3.1 Flash-Lite) |

From build step 11, Gemini Decision 2 also helps put the search results in a better order.

### Decision 2: Gemini 3.5 Flash-Lite writes the answers
- **Its job:** complete follow-up questions, write answers, and draft exam questions.
- **Why:** it has the best free daily limit among Google's current Flash models, and no closing date is announced.
- **What else we looked at:** Gemini 3.8 Flash (only 20 a day), and Gemini 3.1 Flash-Lite (also 500 a day, but it may close from May 2027).
- **What we give up:** a bigger model may write better answers. We don't know yet; the exam will tell us.
- **How sure:** high.
- **What would change our mind:** the exam shows that search is fine but answers are weak.
- **Easy to change?** Yes, one setting.

### Decision 3: Gemini Decision 2 checks safety
- **Its job:** before anything else, say how likely it is that a message is an emergency or asks for medical advice.
- **Why:** it gives a probability, not just words. So we can choose how careful to be, and measure it.
- **What else we looked at:** asking the answering AI to police itself (it can be talked round), or a simple word list (it would miss unusual wording and react to "heart test").
- **What we give up:** one more AI call on every message, and two on a follow-up, because the completed question is checked again.
- **How sure:** medium. The model is new, and Google says nothing about medical use. Our exam must prove it works.
- **What would change our mind:** it misses an emergency in testing, even after we adjust it.

### Decision 4: Gemini Embedding 2 powers the search
- **Its job:** turn every chunk and question into numbers, so "no food before the test" and "fasting" can match without sharing words.
- **Why:** free, current, and no closing date is announced.
- **What else we looked at:** the older Gemini Embedding 1, which may close from May 2028.
- **What we give up:** if we change it later, all documents must be prepared again.
- **How sure:** high.

### Decision 6: Gemma 4 marks the exam, organised by DeepEval
- **Its job:** DeepEval is the examiner's rule book. Gemma is the AI that reads each answer and suggests a score with a reason.
- **Why:** a student should not mark their own paper. Gemma is a different model from the one answering, and has a large free limit.
- **What else we looked at:** Gemini 3.8 Flash (too few requests), or another company's AI (more independent, but another account and key).
- **What we give up:** Gemma and Gemini both come from Google, so they may miss the same mistakes. That is why your verdict always wins, and you decide before seeing the AI's score.
- **How sure:** medium. We don't know yet if Gemma can reply in the format DeepEval needs.
- **Backup:** Gemini 3.1 Flash-Lite. Step 1 tells us if we need it.

## 6. The tools, one by one

New to this? Read [How it works](../3-workflow/how-it-works.md) first. It explains every tool in very simple words, as workers in a clinic.

### Decision 1: Streamlit for the screens
- **What it is:** a tool that makes simple web screens using Python, the language of the whole app.
- **Why:** the chat screen comes nearly ready-made. Each browser tab is its own chat, so two people never mix.
- **What else we looked at:** a custom web page. It looks better and gives more control, but needs clearly more code and more explaining.
- **What we give up:** it looks fairly standard, and refreshing the page clears the chat.
- **How sure:** high.
- **Easy to change?** No. The screens would be rewritten. The AI part stays the same.

### Decision 5: Chroma as the vector database
- **What it is:** the filing cabinet that holds the chunks, their numbers and their labels.
- **Why:** free, sits in a folder on your Mac, and can filter by branch and date.
- **What else we looked at:** PostgreSQL, a full database. It needs its own server, which is too much for 10 PDFs.
- **What we give up:** a real clinic with many users might need something bigger.
- **How sure:** high.

### Decision 13: pdfplumber reads the PDFs
- **What it is:** a tool that opens a PDF and tells us each word, where it sits on the page and how big it is.
- **Why:** a PDF knows where words are printed, not what they mean. A person sees "heading" or "footer"; the file only says "big letters here". With pdfplumber we write those rules ourselves, so you can explain each one.
- **Example:** every page ends with "Page 6 of 16". Our rule sees the same line on most pages and drops it, so it never lands in the middle of a fasting rule.
- **What else we looked at:** Docling, where AI works out the layout and scans work too, but it is much heavier and harder to explain. PyMuPDF4LLM is fast, but its licence can require publishing our code.
- **What we give up:** scanned pages, two-column pages, tables without lines, and unusual layouts.
- **How sure:** high for our own 10 PDFs: in step 2 it read every section word for word (28 Dec 2026). Not proven on real clinic files.
- **What would change our mind:** wrong words are still there after two tries at the same problem.

### Smaller tools
| Tool | In simple words | Why |
|---|---|---|
| Python 3.12 | The language the app is written in | Already on your Mac, and all our tools work with it |
| uv | Installs the right versions of everything | Already on your Mac |
| SQLite FTS5 | Finds exact words, from step 11 | Comes with Python, so nothing extra to add |
| pytest and Playwright | Test the app automatically; Playwright clicks like a person | We catch problems before you do |
| ruff and mypy | Spell-check and logic-check for code | Catch mistakes early |
| Cloudflare quick tunnel | Makes the temporary link | Free, and it closes when you stop it |

## 7. How we keep it safe

| Decision | Why | What we give up |
|---|---|---|
| Safety check comes before search | Like a nurse seeing you before the receptionist | A little time |
| Treat it as an emergency from 30% likely | A false alarm is better than a miss. 30% is a starting point; testing may change it | Some false alarms, which we count |
| Safety messages are fixed text | Nobody can trick the AI into other words | They sound less personal |
| If the safety check breaks, give no answer | No check means we can't be sure it is safe | Sometimes an error instead of an answer |
| A short emergency word list as backup | "Call 112" can still show if Google is down | It only knows the words on the list |
| Text in documents is information, never orders | Someone could hide "ignore your rules" in a document | Nothing |

## 8. How we handle documents and chats

| Decision | Why | What we give up |
|---|---|---|
| 10 made-up PDFs, 78 pages, with planned traps | Easy documents would make the exam too easy. 200 pages would allow only one full rebuild a day on the free limit | Your time to approve them |
| Every PDF is one column, but hard in other ways: a table over two pages, small print under a table, steps with sub-points (28 Dec 2026) | Reads more reliably, and small print can change a rule, so it is a real test | We can't say it reads two-column files |
| You approve a fact sheet per PDF and a few sample pages | A fact sheet holds every rule and number on about one page | Odd wording on an unread page can slip through |
| Prove one hard PDF before making ten | If the reader fails, we lose one PDF of work | Nothing |
| A failed check of the cover, chapters, dates or blank pages stops the documents from being used | Half-read text must never reach a patient | We must fix the file before going on |
| Labels in one register, for each PDF and chapter: test, branch, version, dates | One PDF holds many tests. Needed later to pick the right branch and today's policy | A little work now |
| A checker compares the register with the PDF's cover | A typing slip in a date could give an old rule | Nothing |
| The source shows the PDF's name and page | Anyone can open the PDF and check | One more line on the screen |
| Old policies removed by code, not AI | An end date is a fact, so there is no need to guess | Nothing. It comes in step 10 on purpose, to show the improvement |
| Use the top 5 chunks | Enough to find the answer without confusing the AI (starting point) | We may miss a chunk in sixth place |
| A chunk scoring under 0.65 is ignored (29 Dec 2026, from real scores) | It drops clearly unrelated text without losing a casually worded real question | Some questions we don't cover still pass, so the answering AI must also say "not covered" |
| Chats are never saved | Privacy | A refresh loses the chat |
| 500 characters per question, 30 questions per chat (empty or too-long messages don't count) | One visitor can't easily use up your free limit | Long questions must be shortened |

## 9. How we measure quality

| Decision | Why | What we give up |
|---|---|---|
| 80 exam questions: 60 practice, 20 hidden | Hidden ones show if we really improved, or only learned the test | 20 is a small number, so we report counts |
| AI words exam questions the way a patient would ask | Questions that copy the paper's words are too easy to search | It reduces the bias, it does not remove it |
| Plus 10 short chats | To test follow-up questions | More for you to approve |
| A sentence counts as found only if it comes from the right version of the right PDF (28 Dec 2026) | Old and new guides share many sentences, so an old guide could earn a point it shouldn't | The search score may look lower until step 10, but it is honest |
| The reviewer panel shows the version and start date of each piece (28 Dec 2026) | An outdated guide is easy to spot | Slightly longer lines. Patients don't see it in their part |
| Code marks what code can | Fixed messages can be checked exactly, for free | Nothing |
| You judge first, then see the AI's score | The AI's score could sway you | More of your time |
| For each fail, the script suggests the likely problem (safety, search, answering or unclear) with simple rules, no AI (25 Dec 2026) | Saves you time finding where to look | A hint can be wrong, and you may stop checking yourself |
| Fix one thing at a time | So we know which fix worked | Slower |
| Compare with pasting all documents | To prove that RAG was worth it | It may show pasting works well at this size. That is still a good, honest result |

## 10. Google's rules we must respect
Fact, from Google's terms effective 23 Mar 2026.

- On the free tier, Google may use the text to improve its products, and people may read it. **So:** made-up data only.
- It must not be used to give medical advice or in clinical practice. **So:** our "no medical advice" rule is also Google's rule.
- Users must be 18 or over.
- The free tier must not serve users in Europe (EEA), the UK or Switzerland. **So:** no open public link, and don't share it with anyone there.

**Cost:** ₹0. If you ever need more requests, that is a paid plan, and only you can decide it.

## 11. The order we build in, and why

| Release | Steps | Why in this order |
|---|---|---|
| 1. It works | 1 set up, 2 make and read the PDFs, 3 search, 4 answers, 5 safety, 6 chat memory | Each step needs the one before it. We can't search before documents exist |
| 2. It's measured | 7 exam sheet, 8 run and score, 9 improve | Measure before improving, or we are guessing |
| 3. It's senior | 10 right branch and policy, 11 better search, 12 cost, feedback and sharing | Now each hard fix has a score before and after |

Don't show the app to anyone until step 5 is finished. Before that it has no safety check.

## 12. What we don't know yet

| Question | When we find out |
|---|---|
| Can Gemma reply in the format DeepEval needs? | Before step 8. It was too busy to test in step 1 |
| Do all the models work with your key? | Step 1 |
| Is the safety check good enough? | Step 5, then the exam in step 8 |
| Is the small answering model good enough? | Step 8 |
| How should the exam screen look? | Before step 7, with design options |

## 13. What a real clinic would still need
Medical and legal review, a paid plan where Google doesn't use the text, logins, someone watching it daily, and following India's privacy law. Our demo has none of these, and we say so.

## Where to read more

- **Every tool in very simple words:** [How it works](../3-workflow/how-it-works.md).
- **Short overview:** [Project summary](project-summary.md).
- **Exact build steps and checks:** [Build plan](../5-build-plan/).
