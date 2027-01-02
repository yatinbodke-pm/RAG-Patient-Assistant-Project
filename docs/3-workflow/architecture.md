# Architecture

> **Note:** the code here is steps 1 to 9. This page also describes step 10 and some newer message wording. Those are built but not accepted yet, so they are not in this repository.

One Python app on Yatin's Mac. No server to manage and no hosting. This is the technical view; the same story in plain words is in the [tech stack](how-it-works.md) and the [journey map](journey-map.md).

Parts marked "step 10" are built but not accepted yet; "step 11" is not built.

## Who uses it (context)
```mermaid
flowchart LR
  P[Patient or reviewer] -->|asks questions| S[Patient help assistant]
  Y[Yatin] -->|approves, judges, compares| S
  S -->|made-up text only| G[Google Gemini API, free tier]
  P -.->|temporary Cloudflare link, only during a call| S
```

## What it is made of (containers)
```mermaid
flowchart TB
  subgraph Mac[Yatin's Mac]
    UI[Chat screen<br/>Streamlit, port 8501]
    EX[Exam screen<br/>Streamlit, port 8502, private]
    CORE[Assistant<br/>safety, rewrite, search, answer]
    RUN[Exam runner and marker<br/>DeepEval]
    READ[Read and check<br/>pdfplumber and our rules]
    PREP[Prepare<br/>chunk and embed]
    DOCS[(10 PDFs and<br/>the register)]
    IDX[(Chroma index<br/>local folder)]
    SHEET[(Exam files<br/>CSV)]
  end
  subgraph Google[Google Gemini API]
    FL[Flash-Lite<br/>rewrite and answer]
    DE[Decision 2<br/>safety; re-ranking in step 11]
    EM[Embedding 2<br/>text to numbers]
    GE[Gemini 3.1 Flash-Lite<br/>exam marker]
  end
  UI --> CORE
  RUN --> CORE
  EX --> SHEET
  RUN --> SHEET
  DOCS --> READ --> PREP --> IDX
  PREP --> EM
  CORE --> IDX
  CORE --> DE & EM & FL
  RUN --> GE
```

DeepEval and the marker are used only in testing, never while a patient chats.

## From PDF to clean text (step 2)
```mermaid
flowchart LR
  A[PDF page] --> B[Drop repeated<br/>headers and footers]
  B --> C[Lift out tables<br/>and keep them whole]
  C --> D[Read top to bottom,<br/>one full line at a time]
  D --> E[Find chapters and sections<br/>by letter size]
  E --> F{Do the cover and chapters<br/>match the register?}
  F -->|Yes| G[Clean sections with labels<br/>and page numbers]
  F -->|No| H[Stop and name the file<br/>and the problem]
```

The PDFs are printed from our own web pages by Playwright's browser. The app never reads those pages, only the PDFs.

## One question, step by step
```mermaid
sequenceDiagram
  participant P as Patient
  participant A as Assistant
  participant D as Decision 2
  participant F as Flash-Lite
  participant S as Search (Embedding 2 and Chroma)
  P->>A: Can I drink water before it?
  A->>D: Emergency? Advice? Which test?
  D-->>A: Probabilities
  Note over A: Emergency or advice, or do I need this test: fixed message from code
  A->>F: Complete the question, using the last 10 messages
  F-->>A: Can I drink water before an MRI?
  A->>D: Is the full question safe too?
  D-->>A: Probabilities
  Note over A: Test still unknown and it matters? Ask which test
  A->>S: Find the 5 closest chunks in force today (step 10)
  S-->>A: Chunks with labels and similarity
  A->>F: Answer only from these chunks
  F-->>A: Answer and the chunks it used
  Note over A: Code checks the sources are real
  Note over A: Their rules differ by branch or test and none was named? Ask (step 10)
  A-->>P: Answer, source, How this answer was made
```

## When something fails
| What fails | What happens |
|---|---|
| Safety check | No answer. M-ERROR; M-EMERGENCY first if the message has an emergency word |
| Rewrite, search or answer | M-ERROR; the patient can ask again |
| The model cites a source it wasn't given | M-NOTFOUND |
| Re-ranking (step 11) | Use the order before re-ranking |
| Exam marker | The row says "not scored", never a pass |
| A PDF can't be read, or doesn't match the register | `make docs-check` and `make prepare` stop and name the file and the problem. The old index keeps working |
| Preparing documents stops halfway | The old index keeps working |

## Possible attacks on the chat (STRIDE pass)
| Threat | Response |
|---|---|
| Pretending to be someone else | No accounts and no personal data, so nothing to gain |
| Changing the rules through a question or document | Text treated as information; safety check first; fixed messages; sources checked by code |
| Denying what was asked | Not needed in a demo; logs hold no chat text |
| Seeing another chat, the key or hidden questions | Memory per tab; key in `.env`; exam screen on a separate private port |
| Using up the free limit | 500 characters, 30 questions per chat, link on only during a call. A visitor can still open new chats: accepted for a demo |
| Gaining more power | The assistant has no tools: it can only read documents and reply |
