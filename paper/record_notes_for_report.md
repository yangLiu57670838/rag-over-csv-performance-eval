# Running notes for the report

Notes taken while the project is built. Days 11–13 use this file as context for `report.md`.

Literature stays in `paper/notes.md` (report section 2). Scores stay in `results/`. Write what you decided, what changed from `prd.md`, and what surprised you. Point at a result file instead of copying a score before the runs exist.

## Day 3 — Data

What was downloaded, which columns and years were kept, and why. Download date, versions, and the column list are in `data/README.md`.

**OWID CO₂ is the main table** because each row is one country in one year. A lookup names that pair, which matches one chunk. An average across years needs many rows, and top-k search can miss some of them. That split is the hypothesis: retrieval can work for a single cell, and it can fail when the answer needs a span of years.

**Questions use the less famous columns**, such as methane per person and cement CO₂. Headline CO₂, CO₂ per person, population, and GDP are dropped before chunking, so they are not in the index. A model is less likely to recall a country-year cell from those columns. That makes the lookup test cleaner. It does not remove memory. The no-retrieval run asks the same questions with no chunks, and that score is the check. Retrieval logs show whether search returned the right row. They do not show whether the model used that row or already knew the number.

**Notable AI models is the second shape.** Each row is one model: publication year, organization, domain, country, parameters, training compute, and citations. A question names the model and asks for one of those numbers, or compares two models. The shape is not country by year, so it checks whether the result depends on that shape. Years before 1990 are dropped. The file is the Epoch AI notable-models CSV behind the OWID chart.

**OWID energy is the optional extra check.** Same country-by-year shape, different topic. Headline totals such as total energy per person, population, and GDP are left out. Years from 1990 on.

**Same chunk rule, separate indexes.** Every CSV is chunked the same way: one row, one chunk. Each dataset gets its own FAISS index, and each storage mode is indexed on its own. A CO₂ question searches only CO₂ chunks. The files live in the same project. They do not share one searchable index. If CO₂ chunks and AI-model chunks were in one index, the nearest vectors could come from either table, and recall@k would no longer mean the right row.

## Days 4–5 — Questions

How the 300+ questions were built, which 20% were rewritten, and anything the templates miss.

## Days 6–7 — Ingest, search, generate

How storage A/B/C, chunking, and search actually work, and any change from sections 4–5 of `prd.md`.

Each dataset is searched in its own index. See Day 3.

## Day 8 — Baselines

How no-retrieval and the code tool were set up, and what each one is measuring.

## Day 9 — Experiments

Which configs ran, which were dropped, seeds, and where the result files live.

## Day 10 — Wrong answers

30–50 wrong answers, grouped by cause, each group with one real example. This is the source for report section 5.

## Decisions that differ from the plan

What changed from `prd.md`, and why.

Answer labels (`quoted`, `computed`, `ungrounded`, `refusal`) are checked from the search log. The log stores each retrieved row id. The evaluator compares those ids with `rows_needed` and with the answer. The model does not name the rows. See `data/README.md`.

The labels exist so a right number can be traced. `quoted` is a cell from search. `computed` is math over every gold row search returned. `ungrounded` is memory or a guess. `refusal` is `I don't know`. The claim to test: sentence rows help lookups (`quoted`), many-row questions rarely reach `computed`, and the code tool wins on those.

## Limits

What was actually run: datasets, models, question types, and what was left out.

## Points the report should keep

Findings, caveats, and sentences worth using in the intro or the conclusion. Check every number against `results/` before it goes into `report.md`.
