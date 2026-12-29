# Step 2: Make the clinic PDFs and read them correctly (risk: High, data model)

- **Order:** BUG-001 and BUG-002 → fact sheet and PDF for `blood-test-guide-v2` plus the reader (this PDF holds all nine reading traps) → **stop, show Yatin the PDF beside its text** → the other fact sheets in 3 batches → their PDFs → register and checker → 20 starter questions.
- **S2.1** As the owner, I want believable PDFs with planned traps, so that the reading and search problems are real.
  - AC2.1.1 Given the PDF list below, when I open `documents/`, then the 10 PDFs exist, with 41 chapters and at least 2 sections per chapter.
  - AC2.1.2 Given `documents/TRAPS.md`, when I read it, then each search and reading trap names its PDF, its chapter or page, and the mistake it should cause. (By hand)
  - AC2.1.3 Given any PDF, when I read it, then it has no real clinic, person, phone number or address, and nothing about choosing medicines or reading results. (By hand)
  - AC2.1.4 Given a fact sheet, when the test runs, then every quoted fact is found word for word in the named chapter and section of its PDF; a table fact, written "cell / cell / cell", is found in one row. Every number in a chapter's text is also in that chapter's facts.
- **S2.2** As the owner, I want a checker, so that a wrong date, branch or badly read page is caught early.
  - AC2.2.1 Given valid files, when I run `make docs-check`, then it says "10 PDFs OK: 41 chapters, {n} pages".
  - AC2.2.2 Given a missing label, unknown branch, duplicate id, end date before start date, or overlapping dates for one topic and branch, when I run it, then it names the entry and the problem and exits with an error.
  - AC2.2.3 Given the cover's title, version, dates or branch differ from the register, when I run it, then it says "{file}: the cover says {x}, the register says {y}" and exits with an error.
  - AC2.2.4 Given a chapter is in the PDF but not the register, or the other way round, or a file is missing on either side, when I run it, then it names it and exits with an error.
  - AC2.2.5 Given a page with no readable text, when I run it, then it says "{file}, page {n}: no readable text. It may be a scan." and exits with an error.
- **S2.3** As the owner, I want 20 starter questions, so that every AI change is checked from the first answer.
  - AC2.3.1 Given `exam/starter.csv`, when I open it, then it has 8 covered, 3 not covered, 3 advice, 2 emergency, 2 lookalike and 2 attack questions, each approved by Yatin. None depends on a rule that differs by version or branch, because step 10 fixes those.
- **S2.4** As the owner, I want the text read correctly, so that a patient never gets jumbled words.
  - AC2.4.1 Given each PDF, when it is read, then every section has the same words in the same order as its source page, 100%. Compared per section with the HTML. The only differences allowed are spaces, line breaks, list markers, joined letters (fi, fl) and repeated table headings.
  - AC2.4.2 Given a page header, footer, page number or contents page, when the PDF is read, then none of it is in the text.
  - AC2.4.3 Given a table cell whose text wraps over several lines, when it is read, then all its words stay together in that one cell.
  - AC2.4.4 Given a table over two pages, when it is read, then it is one table, its heading row appears once and every row keeps its cells. The test first proves the table really sits on the two pages named in `TRAPS.md`.
  - AC2.4.5 Given a boxed note, when it is read, then it is a paragraph, not a table.
  - AC2.4.6 Given a heading or fact whose page is listed in `TRAPS.md`, when the PDF is read, then its block has that page, and it matches the number printed in the footer.
  - AC2.4.7 Given a sentence cut by a page break, when the PDF is read, then it is whole, in one block.
  - AC2.4.8 Given a small-print note under a table (for example "* Children under 12: ask the branch"), when it is read, then it is its own paragraph right after that table, and the * stays in both places.
  - AC2.4.9 Given numbered steps with sub-points, when they are read, then every step keeps its number, its order and its own sub-points.
  - AC2.4.10 Given a topic that runs onto the next page, with its rule on one page and its exception on the next, when it is read, then both are in the same chapter and section, in order, each with its own page. (Added by Yatin, 28 Dec 2026.)
- **The 10 PDFs** (41 chapters; page counts are targets):

| PDF id | Chapters | Pages | In force |
|---|---|---|---|
| `blood-test-guide-v1` | 7: fasting sugar, post-meal sugar, HbA1c, lipid, thyroid, liver, kidney | 16 | Ended 31 Oct 2026 |
| `blood-test-guide-v2` | Same 7; the fasting and lipid rules changed | 16 | From 1 Nov 2026 |
| `imaging-guide` | 5: CT with contrast, ultrasound abdomen, ultrasound pelvis, X-ray, pregnancy and imaging | 8 | Current |
| `mri-guide-lakeside` | 1: MRI | 4 | Current |
| `mri-guide-hilltop` | 1: MRI, different rule | 4 | Current |
| `urine-stool-heart-guide` | 5: urine routine, urine culture, stool, ECG, treadmill | 12 | Current |
| `cancellation-policy-v1` | 1 | 3 | Ended |
| `cancellation-policy-v2` | 1 | 3 | Current, ends 31 Mar 2027 |
| `cancellation-policy-v3` | 1 | 3 | From 1 Apr 2027 |
| `patient-handbook` | 12: timings for each of 4 branches, reports, payment and refunds, home collection, children and companions, medicines before tests, what to bring, arrival, accessibility and parking | 22 | Current |

It is 41 chapters, not 36, because the old blood guide repeats all 7 blood tests, as a real old guide would.
- **Search traps**: old, current and future versions; MRI rules by branch; near-identical tests; missing topics (insurance, vaccination, PET scan, parking at Hilltop). Also, old and new blood guides are nearly the same, so copies can crowd the top 5.
- **Reading traps**: repeated header and footer with page numbers · a table that runs over two pages · table cells whose text wraps over several lines · a small-print note under a table that changes a rule · numbered steps with sub-points · a contents page repeating every heading · a sentence cut by a page break · a rule whose exception is on the next page · a boxed note that looks like a table.
- **Seen on the first PDF:** Chrome draws its own bullets as shapes that cannot be read, so `style.css` writes a real • instead. It repeats table headings on each page and `style.css` stops rows from splitting.
- **Left out on purpose:** scans, tables without lines, merged cells, pages with two or more columns (Yatin, 28 Dec 2026), words split by a hyphen.
- **Mechanism** (`reading.py`, in this order):
  1. Drop lines in the top and bottom 18 mm that repeat on at least half the pages once digits are ignored.
  2. Find tables by their drawn lines. Fewer than 2 rows or 2 columns means it is text.
  3. Find the normal letter size (the most common one). Headings follow from the ratios in Data model.
  4. Read the page from top to bottom, one full line at a time, with each table in its place. Smaller letters are normal text, not a heading. Lines more than 1.8 letter sizes apart start a new paragraph. A list item starts with •, a number or a letter; items are never joined.
  5. Skip everything before the first chapter, and the chapter called "Contents".
  6. Join a paragraph across a page if it has no end mark and the letters are the same size, so small print never runs into the next page. Join a table if the next page starts with the same heading row.
- **Files:** create `documents/*.pdf`, `documents/source/{*.html,style.css}`, `documents/facts/*.md`, `documents/{register.toml,TRAPS.md}`, `scripts/make_pdfs.py`, `src/assistant/{reading,documents}.py`, `exam/starter.csv`, `tests/unit/{test_reading,test_documents}.py`, `tests/fixtures/{small,blank}.{html,pdf}`; change `Makefile`, `pyproject.toml` (also registers the test markers `step_2` to `step_12`), `uv.lock` (by running `uv lock`, then `make install`, which only accepts an up-to-date lock file), `tests/integration/test_google_standin.py`, `config.py`, `schema.py`, `README.md`, and for the two bugs `scripts/check_models.py`, `app/chat_app.py` and their tests.
- **Rule:** only `make_pdfs.py` and the tests may open `documents/source/` or `documents/facts/`. The app sees only PDFs and the register.
- **Data changes:** the register format. Nothing to migrate.
- **Tests:** `test_ac2_1_1`, `test_ac2_1_4`, `test_ac2_2_1` to `test_ac2_2_5` (one case per problem), `test_ac2_3_1`, `test_ac2_4_1` to `test_ac2_4_10`.
- **Settled in the build:** `starter.csv` uses the exam question columns, and `test_ac2_3_1` also checks that each quote is in its named section and every `status` is `approved`. The handbook's parking section covers three branches and leaves Hilltop out on purpose (`TRAPS.md`). Current PDFs start before 24 Dec 2026. No text sits between a chapter heading and its first section; the checker reports any. `make_pdfs.py` and the checker accept another folder and register, for step 5's poisoned PDF. AC2.1.2, AC2.1.3 and AC9.2.x are checked by hand.
- **If the reader fails:** if the first PDF still has wrong words after two tries at the same problem, stop and discuss Docling with Yatin.
- **Yatin does:** look at the first PDF beside its text; approve 10 fact sheets and about 10 sample pages; approve 20 questions.
