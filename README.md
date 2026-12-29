# Health Farm Diagnostics: patient help assistant

An AI assistant that answers "how do I prepare for my test?" **only from a clinic's own documents**, shows where each answer came from, and refuses to give medical advice.

A product management portfolio project by **Yatin Bodke**. The clinic, patients and data are all made up.

## Start here

| Read | What you will find |
|---|---|
| [Product requirements](docs/1-product/prd.md) | Problem, user, product rules, releases, success measures, risks |
| [User stories](docs/2-user-stories/README.md) | Stories with acceptance criteria |
| [Workflow](docs/3-workflow/README.md) | Journey map, architecture, how it works |
| [Screens](docs/4-screens/README.md) | 21 designed chat screens, in order |
| [Build plan](docs/5-build-plan/README.md) | 12 steps in 3 releases, with status |
| [Decisions](docs/1-product/decision-guide.md) | What was chosen, why, and the trade-offs ([records](docs/6-decisions/)) |
| [Testing](docs/7-testing/) | Test reports, including the bugs found |

<img src="docs/4-screens/pictures/04-where-from.png" width="320" alt="Designed answer screen showing the source of the answer">

*A designed screen, not yet a screenshot of the working app.*

## Status: in progress

| Part | State |
|---|---|
| Project setup and model checks | Built and tested |
| 10 made-up clinic PDFs and a reader that extracts them | Built and tested |
| Preparing and searching the documents (the "retrieval" half) | Built and tested |
| Writing answers, safety checks, chat memory | Planned (steps 4 to 6) |
| Scored exam, improvements, hard cases | Planned (steps 7 to 12) |

The app does not answer questions yet.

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

To search the documents, create a free key at https://aistudio.google.com/apikey, copy `.env.example` to `.env`, paste the key after `GEMINI_API_KEY=`, then:

```bash
make prepare
```

```bash
make search q="fasting before sugar test"
```

`make dev` opens the chat screen at http://localhost:8501. It does not answer yet.

## Code

`src/assistant/` the assistant · `app/` the screen · `documents/` the made-up PDFs · `tests/` the tests · `exam/` starter questions
