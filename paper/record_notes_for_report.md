# Running notes for the report

Notes taken while the project is built. Days 11–13 use this file as context for `report.md`.

Literature stays in `paper/notes.md` (report section 2). Scores stay in `results/`. Write what you decided, what changed from `prd.md`, and what surprised you. Point at a result file instead of copying a score before the runs exist.

## Day 3 — Data

What was downloaded, which columns and years were kept, and why.

## Days 4–5 — Questions

How the 300+ questions were built, which 20% were rewritten, and anything the templates miss.

## Days 6–7 — Ingest, search, generate

How storage A/B/C, chunking, and search actually work, and any change from sections 4–5 of `prd.md`.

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
