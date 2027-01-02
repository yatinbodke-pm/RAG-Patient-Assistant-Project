# ADR-004: PDF documents, read with pdfplumber, labelled in one register
Status: Accepted by Yatin, 28 Dec 2026. The reader was proven on our 10 PDFs in step 2 (28 Dec 2026).

**Context:** real clinics keep PDFs, not neat text files. The demo should show the hard part of RAG: getting clean text out of messy files. One PDF now holds many tests, so one set of labels per file is not enough.

**Options for reading**
- **pdfplumber:** small, MIT licence. Gives each word's position and size, and finds tables with drawn lines. We write the rules for footers, headings, tables and lists, so each one can be explained. Cannot read scans.
- **Docling:** MIT licence. AI models work out the layout, and it can read scans. A much heavier install, and harder to explain when it is wrong.
- **PyMuPDF4LLM:** fast and handles layout, but its AGPL licence can require publishing the app's code, or buying a licence.

**Options for labels**
- **One register file** (`documents/register.toml`), per PDF and per chapter: easy to read and check.
- **Hidden inside each PDF:** nobody sees them, so mistakes stay hidden.
- **AI guesses them:** a wrong date could give a patient an outdated rule.

**Decision:** pdfplumber 0.11.11 and one register. `make docs-check` compares the register with each PDF's printed cover and chapter headings. The PDFs are printed from our own web pages by Playwright's browser, which is already installed.

**Why:** every reading rule can be explained in plain words, no cost, and a label mistake is caught before search.

**Consequences**
- We own the reading rules. They fit one house style, and do not handle scans, tables without lines, merged cells, or pages with two or more columns.
- Yatin chose one-column PDFs on 28 Dec 2026. The hard parts are long tables, wrapped cells, small print, sub-steps, page breaks and boxed notes instead.
- We can compare the text we read with its source, word for word. Real PDFs have no such source: a person would compare sample pages.
- Steps 3 to 10 depend on the register's chapters, topics, branches and dates.

**Reversibility:** the reader is easy to swap (one file, `reading.py`). The register is hard to change, because search, sources, the exam and the branch rule all use it.

**Would change our mind:** the first PDF still has wrong words after two tries at the same problem, or we need to read scans or two-column pages. Then we look at Docling.
