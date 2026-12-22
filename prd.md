# RAG over Statistical Data – Project Plan

**Repo:** `rag-over-csv-performance-eval`
**Time:** 2 weeks
**Output:** a public GitHub repo + a research report in `report.md` (4–6 pages)
**Full run:** `python run.py --all` on a local machine with at least 16 GB RAM. Keep the Mac awake until `results/grid_metrics.csv` exists.

---

## 1. Goal

Find out if retrieve-then-read RAG can answer number questions about data tables, and which way of storing each row works best.

## 2. Research question

> Can RAG answer numeric questions about statistical datasets correctly, and how does the way we store each row change the result?

**Hypothesis:** turning rows into sentences helps simple lookups. Every RAG setup, including hybrid search and a reranker, fails on questions that need many rows, such as an average. The no-retrieval run shows what the model already remembers. Storage C shows whether the model invents a number when the cells were never stored.

**Scope.** This study measures retrieve-then-read RAG: search returns row text, and the model answers from that text. Gold answers are still computed with pandas from the CSV. A code tool, or an agent that can query the full table, is outside this comparison. The report may name that as future work. It is not a finding, because this repo does not run it.

## 3. Data

| Dataset | Shape | Use |
|---|---|---|
| [OWID CO₂ data](https://github.com/owid/co2-data) | country × year | main dataset |
| OWID notable AI models | one row per model | different shape, recent values |
| [OWID energy data](https://github.com/owid/energy-data) (optional) | country × year | extra check |

Rules:
- Keep about 8 columns and years from 1990 on. Small tables give cleaner tests.
- Pick less famous columns (e.g. methane per person), so the model can't answer from memory.
- Save the download date and version in `data/README.md`.

## 4. What we compare

**How the data is stored (3 ways):**

| ID | Storage | Example |
|---|---|---|
| A | Raw rows | `country,year,co2_per_capita` / `Australia,2020,15.4` |
| B | Rows as sentences | "In 2020, Australia's CO₂ per person was 15.4 tonnes." |
| C | Metadata only (control) | "This dataset has CO₂ data by country and year…" |

**How we search:**
- BM25 (keyword search)
- dense search (embeddings)
- hybrid (both)
- hybrid + reranker

**No prompt rewrite before search.** Questions are already standalone, and they name the country and year (or the model). We do not run an LLM to rewrite, expand, or route the question before BM25 or vector search. A rewrite would also mix a second change into the storage and search comparison. The reranker stays after search.

**Baseline:**
- **No retrieval:** the LLM answers alone. This shows what it already remembers.

Storage C is the control for made-up numbers. It is a RAG setup, not a second baseline.

**Models:** one API model and one small local model (via Ollama).

## 5. Chunking method

One data row is one chunk. A chunk does not hold a group of rows, such as every year for one country. A group would put a whole time span in one hit, so an average could be answered from a single chunk. The hypothesis says top-k search fails on those questions. One row per chunk also lets recall@k check the exact source row.

The first line of a chunk is the row key. The body is the whole row, including the numbers. Storage A and storage B use the same title, so the comparison is the body.

| Dataset | Title | Body |
|---|---|---|
| OWID CO₂, OWID energy | `country, year` | about 8 measure columns |
| OWID notable AI models | model name | the metric columns |

**A, raw row.** Title, then the column header once, then the cells:

```
Australia, 2020
country, year, methane_per_capita, cement_co2
Australia, 2020, 1.2, 0.04
```

**B, row as a sentence.** Same title, then one sentence that states every value:

```
Australia, 2020
In 2020, Australia's methane per person was 1.2 tonnes and its cement CO₂ was 0.04 million tonnes.
```

**C, metadata only.** Not a row chunk. One description of the dataset: what it covers and the column names, with no numbers.

The title helps lookup and compare. Those questions name a country and a year (or a model), so BM25 and the embedding can match the first line. The numbers stay in the body, so the model has a figure to quote. The title does not help trends or aggregates: each chunk is still one year, and top-k will not hold a long span.

About 8 columns keeps one row short. The header is repeated once per chunk, not once per column. Each chunk stores its source row id for recall@k. This step is `src/rag/02_make_chunks.py`.

## 6. Questions (the benchmark)

- Make 300+ questions from templates, e.g. "What was {column} of {country} in {year}?".
- Get the right answer with pandas from the CSV. No hand checking needed.
- Rewrite about 20% of the questions by hand, so they don't all sound the same.
- Save them in `eval/questions.jsonl`, with fields `id, type, question, answer, dataset, rows_needed`.

| Type | Example | Rows needed |
|---|---|---|
| Lookup | CO₂ per person of Australia in 2020? | 1 |
| Compare | Did Japan or Germany emit more in 2015? | 2 |
| Trend | Did France's emissions go up or down since 1990? | 2+ |
| Aggregate | Average emissions of India, 2000–2020? | many |
| Unanswerable | CO₂ of Australia in 1850? (not in data) | 0 |

## 7. Metrics

**Negative prompt.** Every RAG run, including storage C, uses the system instruction in `src/rag/10_generate.py`. The model is told:

- Use only the rows inside the context. Do not use outside knowledge.
- Do not supply a number, a name, or a year that is not written in those rows.
- The row id is an identifier, not a value. Read the numbers from the row text under it.
- Compare two values only when both numbers are written in the context.
- Do not average, sum, or judge a trend unless every row the question needs is present.
- If the context has no numbers, or any needed row is missing, answer exactly: `I don't know`.
- Reply with the answer only. No explanation, and no row ids.

The no-retrieval baseline does not use this prompt. That run has no rows, so it measures what the model already remembers. On compare, trend, and aggregate questions, the RAG model does the arithmetic itself from the retrieved rows.

- **Accuracy:** an answer is right if it is within 1% of the true number. Yes/no questions use exact match.
- **Recall@k:** did search find the right rows?
- **Made-up numbers:** the model gives a number when the right rows were not found, or in setup C.
- **Refusal:** does it say "I don't know" for unanswerable questions?
- **Cost and speed:** tokens and seconds per question.

**No second LLM check on the answer.** The draft from the generate step is scored as-is against the gold value from the CSV. Accuracy, made-up numbers, and refusal are that check. A judge prompt for grounding, relevance, or policy would add another model call and mix a second change into the comparison.

## 8. Repo layout

```
rag-over-csv-performance-eval/
├── README.md            # question, main results table, how to run
├── prd.md               # this file
├── configs/             # one YAML per storage + search setup
├── data/                # download script + data README (no big files)
├── src/
│   ├── make_questions.py
│   └── rag/             # load, chunk, search, generate, evaluate
├── eval/questions.jsonl
├── results/             # CSVs + charts per run
├── paper/
│   ├── notes.md         # reading notes → report section 2
│   └── record_notes_for_report.md  # notes taken during the build → report context
├── report.md            # research report (the written result)
└── run.py               # one config, or --all for the full grid
```

**Tools:** Python, pandas, `rank_bm25`, `sentence-transformers` (BGE), FAISS, a BGE reranker, Ollama.

**Rule:** build the pipeline yourself first. Don't use LangChain or LlamaIndex, so you learn how each part works.

## 9. Plan (14 days)

**Notes while you work.** After each step from day 3 on, add what you decided, what changed from this plan, and what surprised you to `paper/record_notes_for_report.md`. Days 11–13 use that file as context and reference for `report.md`. Literature stays in `paper/notes.md`. A score still comes from `results/`, not from the notes.

| Day | Task | Done when |
|---|---|---|
| 1–2 | Read 5–8 papers (RAG, table QA, RAG survey). Write the question and hypothesis. | 1-page notes in `paper/notes.md` |
| 3 | Download data, cut columns and years, set up the repo | data loads in one script; a note in `paper/record_notes_for_report.md` |
| 4–5 | Build the questions + answers from the CSV | 300+ questions, all 5 types; a note in `paper/record_notes_for_report.md` |
| 6–7 | Build ingest (A/B/C), search, and LLM call | one question runs end to end; a note in `paper/record_notes_for_report.md` |
| 8 | Add the no-retrieval baseline | the baseline runs; a note in `paper/record_notes_for_report.md` |
| 9 | Run all experiments, fix seeds, save configs | full results table from `results/grid_metrics.csv`; a note in `paper/record_notes_for_report.md` |
| 10 | Read 30–50 wrong answers by hand and group them by cause | error types with examples in `paper/record_notes_for_report.md` |
| 11–13 | Write the research report in `report.md` and make 2–3 charts | full draft; every number from `results/`; decisions and limits checked against `paper/record_notes_for_report.md` |
| 14 | Write the AI acknowledgement (section 10.1), clean the README, link the report, test a fresh run, publish | AI statement in `report.md` and README; one command reproduces the results |

## 10. Research report plan

The written result is `report.md` (about 4–6 pages). Reading notes stay in `paper/notes.md` and feed section 2. Notes taken during the build stay in `paper/record_notes_for_report.md` and are context for the other sections: decisions, surprises, error examples, and limits. Charts are made from `results/` and placed in the report.

**When:** days 11–13, after the full results table (day 9) and the hand read of wrong answers (day 10). Day 14 links `report.md` from the README.

**Rules:**
- Every number comes from `results/`. Do not fill in scores before the runs exist.
- Open with the research question and three findings a reader can check in the tables.
- Break results down by question type (lookup, compare, trend, aggregate, unanswerable). An overall average hides where RAG fails.
- In the error section, quote real wrong answers and name the cause.
- Close with an AI acknowledgement that follows section 10.1.

| Section | Write this | Take it from |
|---|---|---|
| 1. Intro | The problem, the research question, the hypothesis, and 3 main findings | Section 2 of this file, the results table, and `paper/record_notes_for_report.md` |
| 2. Related work | RAG, table QA, and retrieval over tables (~10 papers) | `paper/notes.md` |
| 3. Setup | Datasets, chunking, how questions were built, storage A/B/C, search methods, the no-retrieval baseline, models, metrics | Sections 3–7 of this file, plus decisions in `paper/record_notes_for_report.md` |
| 4. Results | One main table of all setups × question types, plus 2–3 charts | `results/` |
| 5. Error analysis | 30–50 wrong answers grouped by cause, each group with an example | Day-10 notes in `paper/record_notes_for_report.md`, and the run logs |
| 6. Limits | Small benchmark, few datasets, many template questions, and no code-tool or agent run | What was actually run, from `paper/record_notes_for_report.md` |
| 7. Conclusion | What the comparison showed, and what it does not show | Sections 4 and 5, plus `paper/record_notes_for_report.md` |
| AI acknowledgement | What AI did for the writing, the figures, and the code, and how it was checked | Section 10.1 |

### 10.1 AI acknowledgement

Written on day 14, as the last part of `report.md`, and repeated in the README. Before writing it, check the application instructions: some universities require declaring any AI use in application materials such as research proposals and writing samples.

**1. Writing (spelling and grammar).** Most journal policies do not require this. Add one sentence anyway: it costs nothing, shows integrity, and removes doubt if an AI-text detector flags the writing.

> Generative AI (ChatGPT) was used only for spelling and grammar correction. All ideas, analysis, and text are the author's own.

**2. Figures.**

| Figure type | Rule |
|---|---|
| Results and data plots (charts, tables, metrics) | Never AI-generated. Make them from the code and `results/` (matplotlib). This is a research integrity issue. |
| Method or architecture diagrams (the RAG pipeline) | Draw them yourself in draw.io, Excalidraw, TikZ, or Mermaid. AI may help write the Mermaid or TikZ code; you decide the content. |
| Decorative or illustrative images | Leave them out. They look unprofessional in academic writing. |
| Any AI image that is used | Label it in the caption ("Generated with …") and mention it in the statement. |

**3. Code (AI-assisted coding).** Declare it. It is part of the research process, and good judgement about it is a strength.
- Say what was yours and what the AI did. You designed the experiment (storage A/B/C, search methods, the no-retrieval baseline, questions, metrics); the implementation was AI-assisted.
- Say how it was checked: tests, manual review, and the one-command reproducible run.
- Link the GitHub repo, with the README and `requirements.txt`, so reviewers can see it runs.
- Understand every file before submitting. Interviewers will ask "why did you implement X this way?" or "what happens if…?". Not being able to explain your own code is the real risk, not the AI use.
- Optional: one or two sentences on where AI coding helped and where it failed. That reflection is a research point in its own right.

> Code was developed with AI assistance (Cursor). The author designed the system architecture, experiments, and evaluation; all generated code was reviewed, tested, and validated by the author. Source code is available at [GitHub URL].

## 11. Risks

| Risk | Fix |
|---|---|
| API cost too high | test on 50 questions first; use the local model for most runs |
| Model knows answers from memory | use less famous columns; report the no-retrieval score |
| Row chunks too long | fewer columns; repeat the header only once per chunk |
| Not enough time | drop the energy dataset and the reranker first |

## 12. Done means

- [ ] One command reproduces all results
- [ ] Questions + answers are public in the repo
- [ ] The results table covers all setups and question types
- [ ] The error analysis has real examples
- [ ] `paper/record_notes_for_report.md` has a note for each finished step from day 3 on
- [ ] The research report (`report.md`) is finished and linked in the README
- [ ] The AI acknowledgement (section 10.1) is in the report and the README
- [ ] Every chart comes from code and `results/`; no AI-generated figures
