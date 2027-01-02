# Health Farm Diagnostics: patient help assistant

An AI assistant that answers "how do I prepare for my test?" **only from a clinic's own documents**, shows where each answer came from, and refuses to give medical advice.

A product management portfolio project by **Yatin Bodke**. The clinic, patients and data are all made up.

## Start here

| Read | What you will find |
|---|---|
| [Product requirements](docs/1-product/prd.md) | Problem, user, product rules, releases, success measures, risks |
| [How it was built](docs/1-product/build-story.md) | The story step by step, in plain words, with what failed and what was fixed |
| [User stories](docs/2-user-stories/README.md) | Stories with acceptance criteria |
| [Workflow](docs/3-workflow/README.md) | Journey map, architecture, how it works |
| [Screens](docs/4-screens/README.md) | 21 designed chat screens, and the exam screens |
| [Build plan](docs/5-build-plan/README.md) | 12 steps in 3 releases, with status |
| [Decisions](docs/1-product/decision-guide.md) | What was chosen, why, and the trade-offs ([records](docs/6-decisions/)) |
| [Testing](docs/7-testing/) | Test reports with the bugs found, and the [fixes tried](docs/7-testing/experiments.md) |

<img src="docs/4-screens/pictures/04-where-from.png" width="320" alt="Designed answer screen showing the source of the answer">

*A designed screen, not a screenshot of the working app.*

## Status: steps 1 to 9 of 12 are built

| Part | State |
|---|---|
| 10 made-up clinic PDFs, and a reader that extracts them | Built and tested |
| Searching the documents and answering with the source | Built and tested |
| Safety checks, chat memory, "How this answer was made" | Built and tested |
| The exam: 115 practice questions, 20 hidden ones, a scorecard | Built and tested |
| Right branch and today's rules only (step 10) | Built, not accepted yet, so not in this repository |
| Better search, cost, feedback and contact (steps 11 and 12) | Planned |

## How good is it?

The goal is 90% of exam questions handled correctly. **It is not met yet.**

| Exam | Handled correctly |
|---|---|
| First practice run | 96 of 115 (83%) |
| After one fix | 99 of 115 (86%) |
| Hidden questions, never used for fixing | 16 of 20 (80%) |

After the fix, no medical advice was given and no trick worked in these runs. The biggest cause of mistakes was mixing old, current and future rules, which step 10 works on.

**Who marked it:** I marked all 20 hidden questions. An AI (Claude) gave or suggested most of the practice marks. Answers vary a little from run to run, so a gap of 2 or 3 questions proves nothing. Every fix tried, kept or dropped: [Experiments](docs/7-testing/experiments.md).

The hidden questions and their results are left out of this repository, so the final test stays fair.

## My role

I own the product: the problem, rules, scope, design choices, success measures and acceptance. The code and much of the document drafting were done with **Claude Code**, an AI coding assistant, under my direction.

## Run it

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and `make`.

```bash
make install
```

```bash
make check
```

`make check` runs the style check, type check and tests. It needs no key and calls no outside service.

To ask real questions, create a free key at https://aistudio.google.com/apikey, copy `.env.example` to `.env`, paste the key after `GEMINI_API_KEY=`, then:

```bash
make prepare
```

```bash
make dev
```

The chat opens at http://localhost:8501. Use made-up details only: on the free plan, Google may use the text to improve its products.

## Code

`src/assistant/` the assistant · `src/exam/` the exam · `app/` the two screens · `documents/` the made-up PDFs · `tests/` the tests · `exam/` practice questions and run results
