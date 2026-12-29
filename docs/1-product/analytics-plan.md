# Analytics plan

A demo sends no analytics. This is the plan for a first real version. The exam measures quality until then.

**North star (demo):** share of exam questions handled correctly, judged by Yatin.

| | Value |
|---|---|
| Maths | Passed verdicts ÷ questions judged |
| Green | 90% or more, and zero failures on R4, R5 and R8 |
| Red | Below 80%, or any failure on R4, R5 or R8 |
| Minimum before judging | All 60 practice questions judged. Always report counts too |

The 80% red line is a starting point (assumption).

## Events for a real version
On every event: `app_name`, `app_version`, `environment`, `platform`. Internal ids only. Never question or answer text.

| Event | When | Properties |
|---|---|---|
| Chat Started | First question in a chat | `chat_id` |
| Question Sent | A valid question is sent | `chat_id`, `question_number`, `is_follow_up` |
| Reply Shown | Any reply appears | `outcome`, `seconds`, `source_count` |
| Source Opened | "Where this answer comes from" is opened | `outcome` |
| Answer Rated | Thumbs up or down | `rating`, `outcome` |
| Contact Shown | Front desk contact appears | `outcome` |

Watch in a real version: share of replies that are "not found" (missing documents), share rated down, and questions per chat.
