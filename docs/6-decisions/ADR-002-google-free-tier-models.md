# ADR-002: Google free-tier models, one job each
Status: Accepted by Yatin, 24 Dec 2026. Marker changed to the backup by Yatin, 31 Dec 2026.

**Context:** no extra spend. The exam needs hundreds of calls, so the daily limit matters most. Limits read from Yatin's AI Studio page on 24 Dec 2026.

**Options**
- **One strong model for everything (Gemini 3.8 Flash):** simple, but 20 free requests a day, and it would mark its own work.
- **One job per model, all Google:** one key, enough free limit, marker differs from answerer.
- **Add a second company for marking:** more independent, but another account, key and set of terms.

**Decision**

| Job | Model |
|---|---|
| Answer, rewrite, draft questions | `gemini-3.5-flash-lite` |
| Safety check, re-ranking | `gemini-decision-2` |
| Embeddings | `gemini-embedding-2`, 768 dimensions |
| Exam marker | `gemini-3.1-flash-lite` (was `gemma-4-31b-it`, see below) |

**Why:** it fits the free limits, and the answering model does not mark itself.

**Consequences**
- Free-tier text may be used by Google and read by people: made-up data only.
- Google's terms rule out clinical use, medical advice, users under 18, and free-tier users in the EEA, UK or Switzerland.
- Answerer and marker may share blind spots: Yatin judges first, and we report how often the marker agrees.
- Not confirmed: whether hosted Gemma can return a strict JSON format. The backup model's earliest shutdown date is 7 May 2027.

**Reversibility:** easy; names sit in `config.py`. A new embedding model means preparing all documents again.

**Would change our mind:** the marker often disagrees with Yatin, or Google cuts the free limits.

**Step 1 live check (28 Dec 2026):** answer, safety (0.6 s) and embeddings were OK. `gemma-4-31b-it` failed twice with "503, high demand", so its JSON reply is still untested. The backup `gemini-3.1-flash-lite` was OK. Marker stays Gemma; run `make models` again before step 8 and switch only if it still fails. If the backup is used and it also drafts questions, say so in the results.

**Step 8 live check (31 Dec 2026):** Gemma passed the JSON test, but about half of its scoring calls returned "503, high demand" and three answers took over 4 minutes. The backup scored two answers in 4 seconds and marked a wrong answer 0.2. Yatin chose `gemini-3.1-flash-lite` (`config.EXAM_MARKER_MODEL`). Cost: answerer and marker are closer relatives, so Yatin's verdict matters more.
