# ADR-003: Safety check first, fixed messages in code
Status: Accepted by Yatin, 24 Dec 2026

**Context:** R4, R5 and R8 allow zero failures. A wrong answer reaches the patient directly.

**Options**
- **Tell the answering model to police itself:** no extra call, but it can be talked round and can't be tuned.
- **Word list only:** simple and works offline, but misses unusual wording and raises false alarms ("heart test").
- **A separate safety check before the search:** one extra call on every message, with a probability we can tune.

**Decision:** a separate check with `gemini-decision-2` before anything else. Emergency, advice and not-found messages are fixed text in code. If the check fails, no answer is given, and a short word list still triggers the 112 message.

**Why:** the cautious level is one number we can test in the exam, and fixed text can't be reworded.

**Consequences:** each message needs one more call and a little more time. A follow-up is checked twice: as typed, and again once completed from the chat, because "Is 9 bad?" only becomes advice then (added 24 Dec 2026). Too much caution means more false alarms, so the exam scores those too. The model is new, and Google's documents say nothing about medical use: the exam is our evidence, not Google's claim.

**Reversibility:** medium; the check is one file, but every message and exam result depends on it.
