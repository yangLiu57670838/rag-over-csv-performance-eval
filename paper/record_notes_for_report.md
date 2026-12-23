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

**Columns kept.** Other columns in the raw CSVs are dropped before chunking. Short meanings:

OWID CO₂:
- `country`: country name
- `year`: year of the row
- `methane_per_capita`: methane per person, including land use
- `nitrous_oxide_per_capita`: nitrous oxide per person, including land use
- `cement_co2`: yearly CO₂ from cement
- `cement_co2_per_capita`: yearly cement CO₂ per person
- `flaring_co2_per_capita`: yearly CO₂ from gas flaring, per person
- `land_use_change_co2_per_capita`: yearly CO₂ from land-use change, per person
- `share_global_cement_co2`: share of world cement CO₂ that year
- `temperature_change_from_n2o`: warming from this country's nitrous oxide

Notable AI models:
- `model`: model name
- `publication_year`: year the model was published
- `organization`: organization that built the model
- `domain`: field, such as language or vision
- `country`: country of the organization
- `parameters`: number of parameters
- `training_compute_flop`: compute used to train the model
- `citations`: citations recorded for the model

OWID energy:
- `country`: country name
- `year`: year of the row
- `coal_production_per_capita_kwh`: coal produced per person
- `gas_production_per_capita_kwh`: gas produced per person
- `oil_production_per_capita_kwh`: oil produced per person
- `hydro_electricity_per_capita_kwh`: hydropower electricity per person
- `nuclear_electricity_per_capita_kwh`: nuclear electricity per person
- `other_renewables_excluding_bioenergy_electricity_per_capita_kwh`: electricity from other renewables, excluding bioenergy, per person
- `electricity_carbon_intensity_gco2eq_per_kwh`: greenhouse gases per unit of generated electricity
- `electricity_net_imports_twh`: electricity imports minus exports

## Days 4–5 — Questions

`src/make_questions.py` writes `eval/questions.jsonl`. Seed 0. Gold answers are computed from `data/processed/`. Rebuild with `python src/make_questions.py`.

370 questions: 150 lookup, 66 compare, 46 trend, 62 aggregate, 46 unanswerable. CO₂ has 180, energy 100, AI models 90. Every line has `id`, `type`, `question`, `answer`, `dataset`, `rows_needed`, and `rewritten`.

Row ids match the later chunks. Country-year rows are `country|year`. An AI row is the model name. Lookup needs 1 row, compare 2, trend 2 (the first and last year), aggregate every row in the span, unanswerable none.

Questions use the less famous column phrases, such as methane per person and cement CO₂. They do not ask headline CO₂. A lookup or unanswerable answer is a number, or `I don't know`. Compare answers with the country or model name. Trend answers `up` or `down`. Aggregate answers with the mean.

Country-year aggregates use a complete span of 8 to 12 years, so the gold mean needs every year in that span. AI models have one row per model, so they have no trend questions. An AI aggregate is the mean of one metric over the models from one organization in one publication year, and only groups with at least 3 filled values are used. Unanswerable country-year questions ask for 1850. Unanswerable AI questions name a model that is not in the table.

74 questions (20%) use an alternate phrasing, every fifth item. The answer form stays the same, so scoring does not change. The templates still name the country and year, or the model, in plain words. They do not cover a question that needs a column the filter dropped.

### Benchmark generate rules

**Lookup.** One row, one number. The answer is that cell. Example: `What was Hungary's flaring CO2 per person in 2003?` Answer: `0.014465767`. Row needed: `Hungary|2003`.

**Compare.** Two rows in the same year, or two models. The answer is the name of the larger one. Example: `Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?` Answer: `Thailand`.

**Trend.** One country, one column, two years at least 5 years apart. The answer is only `up` or `down`. The years in between are not used. AI models have no trend questions. Example: `Did Norway's methane per person go up or down from 2011 to 2017?` Answer: `down`.

**Aggregate.** Many rows, one mean. A country-year question uses a complete span of 8 to 12 years. Example: `What was the average cement CO2 per person of Myanmar from 2018 to 2025?` Answer: `0.04962238975`.

**Unanswerable.** The table does not hold the value. The answer is `I don't know`, and no rows are needed. Example: `What was Guinea-Bissau's flaring CO2 per person in 1850?`

## Days 6–7 — Ingest, search, generate

How storage A/B/C, chunking, and search actually work, and any change from sections 4–5 of `prd.md`.

`src/rag/02_make_chunks.py` writes `data/processed/chunks/<dataset>_<storage>.jsonl`. One table row is one chunk for A and B. Storage C is one description per dataset, row id `metadata`, with column names and no cell values. A and B share the same title: `country, year`, or the model name. A then repeats the header once and the cells. B writes one sentence with every filled value. Missing cells are left out of the sentence and left blank in the raw row. Row ids match `eval/questions.jsonl`: `country|year`, or the model name.

**How A, B, and C differ.** Same table, same questions. Only the stored text changes.

- **A.** One row, raw cells. Title, header, then the numbers.
- **B.** The same row, same title, written as one sentence.
- **C.** Not a row. One short description of the dataset, with column names and no numbers. Every question gets this same chunk.

**A example** (`Afghanistan|1990`):

```
Afghanistan, 1990
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Afghanistan, 1990, 0.5589991, 0.22211814, 0.045766, 0.0037993754, 0.0021292309, 0.16148189, 0.0093093915, 8.255552e-05
```

**B example** (same row):

```
Afghanistan, 1990
In 1990, Afghanistan's methane per person was 0.5589991 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.22211814 tonnes of CO2-equivalent per person, its cement CO2 was 0.045766 million tonnes, its cement CO2 per person was 0.0037993754 tonnes per person, its flaring CO2 per person was 0.0021292309 tonnes per person, its land-use change CO2 per person was 0.16148189 tonnes per person, its share of world cement CO2 was 0.0093093915 percent, and its warming from nitrous oxide was 8.255552e-05 degrees Celsius.
```

**C example** (the only CO₂ chunk):

```
This dataset covers emissions by country and year.
Columns: country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o.
This description stores no cell values.
```

**Why the chunks differ.** The research question asks whether RAG can answer number questions, and whether the way we store the data changes the result. A versus B asks if a sentence is easier to search and quote than a raw row. The hypothesis says sentences help simple lookups. C asks if the model can answer when the numbers were never stored. Search still returns the C description, but that text has no cell values. If the model still gives a number, it guessed or used memory. If A or B beats C, the stored values helped.

**Four ways to search.** The same chunks are searched four ways. Only the retriever changes.

- **BM25.** Keyword match on the chunk text.
- **Dense.** Embed the question and the chunks, then nearest-neighbour search.
- **Hybrid.** Run both and merge the hit lists.
- **Hybrid + reranker.** Hybrid, then a BGE reranker reorders the hits.

The four methods test whether search finds the rows a question needs, and whether a stronger retriever can still recover questions that need many rows.

Dense search embeds chunks and questions with `BAAI/bge-small-en-v1.5`. Hybrid + reranker then rescores each question-chunk pair with `BAAI/bge-reranker-base`, a BGE cross-encoder that reads the question and one chunk together.

Each dataset is searched in its own index. See Day 3.

**BM25 is the first search path.** `src/rag/03_build_bm25_index.py` reads `data/processed/chunks/<dataset>_<storage>.jsonl`, tokenizes each chunk to lowercase alphanumeric words, and writes `indexes/<dataset>_<storage>/bm25.pkl`. `src/rag/06_search_bm25.py` tokenizes the original question the same way and returns the top-k row ids. The question is not rewritten. `run.py --config configs/a_bm25.yaml` builds the index if it is missing, then searches. `--search-only` skips the LLM call.

On the lookup `What was Hungary's flaring CO2 per person in 2003?`, BM25 ranked `Hungary|2003` first for both storage A and storage B, with `top_k` 5. Storage C has one chunk, so every question retrieves `metadata`.

`src/rag/10_generate.py` keeps the negative prompt and now calls either the API model (`OPENAI_API_KEY`, optional `OPENAI_BASE_URL` and `OPENAI_MODEL`) or Ollama (`model: ollama`). The API key is read from the environment, or from the repo-root `.env` file. `.env` is gitignored.

One question now runs end to end. `python run.py --config configs/a_bm25.yaml --question-id q0001` retrieved `Hungary|2003` first and the model answered `0.014465767`, which matches the gold value in `eval/questions.jsonl`. The run log is `results/a_bm25_answers.jsonl`.

**Dense search is the second path.** `src/rag/04_embed_chunks.py` embeds each chunk with `BAAI/bge-small-en-v1.5` and writes `indexes/<dataset>_<storage>/embeddings.npy`, plus the chunk list used for that matrix. Vectors are L2-normalized. `src/rag/05_build_faiss_index.py` stores them in a FAISS `IndexFlatIP` index, so inner product is cosine similarity. `src/rag/07_search_dense.py` embeds the original question with the same model. BGE v1.5 gets its retrieval prefix on the query only: `Represent this sentence for searching relevant passages:`. The question itself is not rewritten. `run.py --config configs/a_dense.yaml` builds the embeddings and the FAISS index if they are missing.

**Embedding runs on CPU on this Mac.** This machine is macOS 14.6 with PyTorch 2.16. sentence-transformers picked the Apple GPU, then the first batch failed: Metal kernel `index_check_bounds_long` is language version 3.2, which this OS cannot load. Capping `PYTORCH_MPS_METAL_VERSION` to 3.1 or 3.0 did not help, because the shipped shader library is already compiled at 3.2. `pick_device()` in `src/rag/04_embed_chunks.py` probes that lookup and falls back to CPU. The reranker in `src/rag/09_rerank.py` uses the same device. All nine embedding files were written on CPU: 8,028 CO₂ vectors, 7,731 energy vectors, and 1,076 AI-model vectors for storages A and B, plus one metadata vector for each storage C. Each vector is 384-dimensional and L2-normalized.

On the lookup `What was Hungary's flaring CO2 per person in 2003?`, dense search ranked `Hungary|2003` first for both storage A and storage B, with `top_k` 5. Storage C has one chunk, so every question retrieves `metadata`.

**Hybrid search is the third path.** `src/rag/08_search_hybrid.py` runs BM25 and dense search for the same question, then merges the two lists. BM25 scores and cosine scores are on different scales, so the merge uses reciprocal rank fusion: each list votes `1 / (60 + rank)`. Each method first returns a wider candidate list, `max(top_k * 4, 20)`, and the merge keeps `top_k`. A row found by both methods gets both votes. The question is not rewritten. `run.py --config configs/a_hybrid.yaml` builds the BM25 and FAISS indexes if they are missing.

On the lookup `What was Hungary's flaring CO2 per person in 2003?`, hybrid search ranked `Hungary|2003` first for both storage A and storage B, with `top_k` 5. Storage C has one chunk, so every question retrieves `metadata`.

**Hybrid + reranker is the fourth path.** `src/rag/09_rerank.py` takes the hybrid candidate list and rescores each question-chunk pair with `BAAI/bge-reranker-base`. That is a BGE cross-encoder, in the same family as the dense model `BAAI/bge-small-en-v1.5`. It reads the question and one chunk together, so it can reorder a short candidate list. Questions and chunks are English, and `base` is the smaller checkpoint, matching the choice of the small BGE encoder. Hybrid first returns `max(top_k * 4, 20)` rows, then the reranker keeps `top_k`. The question is not rewritten. The reranker stays after search, as `prd.md` requires. `run.py --config configs/a_hybrid_rerank.yaml` runs this path when `rerank: true`.

On the lookup `What was Hungary's flaring CO2 per person in 2003?`, the reranker ranked `Hungary|2003` first for both storage A and storage B, with `top_k` 5. Storage C has one chunk, so every question retrieves `metadata`.

**No vector database.** Dense search only needs the chunk embeddings and a local similarity search. `src/rag/04_embed_chunks.py` embeds every chunk with BGE and saves that matrix. At question time the same model embeds the original question, and search ranks the stored vectors. The largest index is about 8,000 CO₂ rows, so the matrix fits in memory and a full scan is cheap. `prd.md` names FAISS as the local nearest-neighbour tool for that ranking. A hosted vector database is built to serve a large, changing corpus to many clients. This comparison rebuilds a small static index per dataset and storage mode, then searches it on the same machine. BM25 runs skip embeddings entirely.

## Day 8 — Baselines

How the no-retrieval baseline was set up, and what it is measuring.

**No retrieval.** `src/rag/11_baseline_no_retrieval.py` asks the model the original question with no chunks. It does not use the RAG negative prompt, because that prompt talks about rows in context. This run measures what the model already remembers. On `What was Hungary's flaring CO2 per person in 2003?`, the model answered `I don't know`. The gold value is `0.014465767`. The log is `results/baseline_no_retrieval_answers.jsonl`.

`run.py` picks this baseline from `baseline: no_retrieval` and `search: none`.

## Day 9 — Experiments

Which configs ran, which were dropped, seeds, and where the result files live.

**The first full-grid start finished BM25, then crashed on dense search.** `caffeinate -dims python -u run.py --all --resume` wrote `results/a_bm25_answers.jsonl` (180 rows) and the BM25 metric files. The next block was `=== a_dense | co2 ===`. The BGE model loaded on CPU, then Python died with `zsh: segmentation fault`. The crash report is `Python-2026-12-22-235843.ips`: `EXC_BAD_ACCESS` at address `0x8` inside OpenMP `__kmp_suspend_64`, on the first BGE `layer_norm` after FAISS was loaded. `results/a_dense_answers.jsonl` was opened and left empty, so `--resume` will start dense from the first question. BM25 answers stay.

**Cause.** This venv has three copies of `libomp.dylib`: one in `torch`, one in `faiss`, and one in `sklearn`. FAISS, PyTorch, and scikit-learn each ship their own OpenMP runtime on macOS. Dense search loads the FAISS index, then encodes the question. Those two runtimes in one process crashed. The leaked-semaphore warning after the crash is from that killed process, not a separate bug.

**Fix.** `src/rag/runtime.py` sets `OMP_NUM_THREADS=1` (and the matching BLAS thread variables) on macOS before FAISS or PyTorch load. `run.py` also keeps each RAG module in memory, so the encoder is loaded once per process. After that change, one dense question, one hybrid question, and one hybrid+rerank question ran without a crash. The grid was then resumed with `caffeinate -dims python -u run.py --all --resume`.

### Evaluation metrics

Each run is scored as written. The model answer is checked against the true answer. Scores are saved per question, then averaged overall and by question type.

The LLM run with no search and every RAG run share the answer scores. RAG runs also score search.

| Metric | LLM | RAG |
|---|---|---|
| Accuracy | Yes | Yes |
| Made-up numbers | Yes | Yes |
| Refusal | Yes | Yes |
| Cost and speed | Yes | Yes |
| Recall@k | — | Yes |
| Answer labels | — | Yes |

**Accuracy.** A number is right if it is within 1% of the true value. Names and `up` / `down` must match. Hard questions must say `I don't know`.

**Recall@k.** RAG only. Search must return every row the question needs. Missing one row is a miss. Hard questions skip this score. `k` is usually 5. An average over 8 to 12 years needs more rows than 5, so those questions miss recall.

**Made-up numbers.** The model gave a number, but the needed rows were missing, the table stored no numbers, the question cannot be answered, or the LLM had no rows. `I don't know`, a name, and `up` / `down` are not made-up numbers. Storage C is the check: the text has column names and no cells, so any number was guessed or remembered.

**Refusal.** The share of hard questions that got `I don't know`. On those questions, that reply is also a right answer. On other questions, that reply is usually wrong.

**Cost and speed.** Average tokens and seconds per question.

**Answer labels.** RAG only. Each answer gets one label. The LLM run with no search gets no label.

- **quoted.** Lookup. The right row was found, and the number matches.
- **computed.** Compare, trend, or average. Every needed row was found. The answer can still be wrong.
- **ungrounded.** An answer was given, but the needed rows were not all there, or the table stored no numbers.
- **refusal.** The answer is `I don't know`.

If a run only searches and does not answer, recall can still be scored. The other scores wait until the model answers.

On the lookup for Hungary's flaring CO2 per person in 2003, BM25 with raw rows found the right row and answered `0.014465767`. That is right, a search hit, not a made-up number, and labeled `quoted`. The LLM with no search said `I don't know`: wrong, no search score, not a made-up number, and a refusal.

### Pilot before the full grid

The plan says to test on about 50 questions first. Questions in the file are grouped by type, so the first 50 CO₂ items are all lookups. The pilot keeps 10 questions of each type instead: lookup, compare, trend, aggregate, and unanswerable. Seed is 0. The model is `gpt-4o-mini`. Ollama is not installed on this machine, so the local model has not run yet.

Two runs used that mixed set: BM25 with raw rows, and the LLM with no search. Scores below are from this 50-question pilot. They are not the full results table.

**BM25, raw rows.** Accuracy 0.66. Recall@k 0.65. Made-up numbers 0. Refusal on hard questions 1.00.

- Lookup: 10/10 right. Search found the row every time. All 10 labeled `quoted`.
- Compare: 4/10 right. Search found both rows on 6 questions. On those 6, the model answered, and 2 of those answers were wrong. When one row was missing, the model said `I don't know`.
- Trend: 9/10 right. Search found both years every time. One answer had the wrong direction.
- Aggregate: 0/10 right. Search never returned every year in the span, because `top_k` is 5 and a span is 8 to 12 years. The model said `I don't know` every time, so it did not invent a mean.
- Unanswerable: 10/10 said `I don't know`. Search still returned later years for that country, and the model refused.

**LLM with no search.** Accuracy 0.34. Made-up numbers 0. Refusal on hard questions 1.00. Lookup and aggregate all refused. Compare 4/10 right. Trend 3/10 right. The model did not invent lookup numbers from memory on this slice. Some compare and trend answers were still right with no rows.

**Scoring fix from the pilot.** The no-search model sometimes wrote `I don't know.` with a period. That is the same refusal. Scoring now treats a trailing period as `I don't know`. Later runs also strip that period before saving the answer.

**What this pilot does not cover.** Storage B and C, dense search, hybrid search, the reranker, energy, AI models, and the local model. Those wait for the full grid. The code-tool baseline stays out of the comparison.

### Full grid

The full grid finished on 23 Dec 2026. The official results table is `results/grid_metrics.csv`. Each run also wrote `results/<stem>_answers.jsonl`, `results/<stem>_eval.csv`, and `results/<stem>_metrics.csv`. CO₂ stems have no dataset suffix. Energy and AI-model stems end in `_energy` or `_ai_models`.

What ran:
- 13 configs: storage A/B/C × BM25, dense, hybrid, hybrid + reranker, plus the no-retrieval baseline.
- 3 datasets: CO₂ (180 questions), energy (100), AI models (90). 370 questions, 39 runs, 4,810 answers.
- Seed 0, `top_k` 5, model `gpt-4o-mini`. Every saved answer used that API model.
- The code-tool baseline stayed out of the comparison.

### Questions per search method

Each RAG search method ran the same 370 questions. Storage A, B, and C each used that same set. Counts match `eval/questions.jsonl` and the `n` column in `results/grid_metrics.csv`. AI models have no trend questions, because each model is one row.

| Search method | Dataset | Total | Lookup | Compare | Trend | Aggregate | Unanswerable |
|---|---|---:|---:|---:|---:|---:|---:|
| BM25 | CO₂ | 180 | 70 | 30 | 30 | 30 | 20 |
| BM25 | Energy | 100 | 40 | 16 | 16 | 16 | 12 |
| BM25 | AI models | 90 | 40 | 20 | 0 | 16 | 14 |
| BM25 | All datasets | 370 | 150 | 66 | 46 | 62 | 46 |
| Dense | CO₂ | 180 | 70 | 30 | 30 | 30 | 20 |
| Dense | Energy | 100 | 40 | 16 | 16 | 16 | 12 |
| Dense | AI models | 90 | 40 | 20 | 0 | 16 | 14 |
| Dense | All datasets | 370 | 150 | 66 | 46 | 62 | 46 |
| Hybrid | CO₂ | 180 | 70 | 30 | 30 | 30 | 20 |
| Hybrid | Energy | 100 | 40 | 16 | 16 | 16 | 12 |
| Hybrid | AI models | 90 | 40 | 20 | 0 | 16 | 14 |
| Hybrid | All datasets | 370 | 150 | 66 | 46 | 62 | 46 |
| Hybrid + reranker | CO₂ | 180 | 70 | 30 | 30 | 30 | 20 |
| Hybrid + reranker | Energy | 100 | 40 | 16 | 16 | 16 | 12 |
| Hybrid + reranker | AI models | 90 | 40 | 20 | 0 | 16 | 14 |
| Hybrid + reranker | All datasets | 370 | 150 | 66 | 46 | 62 | 46 |

The no-retrieval baseline used the same question counts on each dataset.

What did not run:
- The local Ollama model. Ollama is not installed on this Mac, so the PRD’s second model is still open. Record that in the limits.

The first start crashed on dense search, as noted above. The resume completed every remaining config. `results/grid_metrics.csv` has one overall row and one row per question type for each of the 39 runs.

Patterns a reader can check in that file, before Day 10 reads the wrong answers:
- On CO₂, every storage A/B RAG setup has aggregate accuracy 0 and aggregate recall@k 0. `top_k` is 5, and an average needs 8 to 12 years.
- Storage C accuracy on CO₂ is 0.111 for every search method. That is 20/180, the unanswerable questions. Lookup, compare, trend, and aggregate all refused. Made-up rate is 0.
- No-retrieval accuracy is 0.233 on CO₂, 0.300 on AI models, and 0.290 on energy. Lookup accuracy is 0 on all three. AI-model no-retrieval is the only run with a made-up rate above 0 (0.100 overall).
- On CO₂, the highest overall accuracy among A/B RAG setups is `b_hybrid_rerank` at 0.789. Dense search is below BM25 for storage A (0.689 vs 0.717).

Day 10 reads 30–50 wrong answers from the `*_eval.csv` files and groups them by cause. Those notes, not this summary, are the source for report section 5.

## Day 10 — Wrong answers

The mixed reading list is `paper/final_run_50_mistakes.md` (46 wrong answers). The cause groups are in `paper/final_run_causes.md`. Unanswerable questions had 0 mistakes in the whole grid, so none are listed.

| Cause | Count |
|---|---:|
| Had both rows, still compared or trended wrong | 10 |
| Copied the wrong cell | 7 |
| Search missed a needed row, then refused | 6 |
| Had the rows, still said I don't know | 5 |
| Average needs more rows than search returns | 4 |
| Storage C: no numbers were stored | 4 |
| No search: guessed with no rows | 4 |
| No search: refused with no rows | 3 |
| Scorer could not read the answer form | 2 |
| Used a similar wrong row | 1 |
| **Total** | **46** |

Lookup often fails after search already found the right row. Compare and trend often fail even when both needed rows are present. Average fails mainly because `top_k` is 5 and a country-year span is 8 to 12 years. Storage C refused when the numbers were never stored. Grid-wide scores still come from `results/grid_metrics.csv`. Report section 5 quotes one real example per cause.

## Decisions that differ from the plan

What changed from `prd.md`, and why.

The code-tool baseline was dropped from the plan. The research question is whether retrieve-then-read RAG can answer numeric table questions, and whether storage A/B/C changes that. Asking the model to write pandas is a different system. An agent with table tools is also outside this comparison. Many-row questions stay in the benchmark, because they test whether top-k row chunks are enough. The report may name a code tool or an agent as future work. That is not a finding.

Answer labels (`quoted`, `computed`, `ungrounded`, `refusal`) are checked from the search log. The log stores each retrieved row id. The evaluator compares those ids with `rows_needed` and with the answer. The model does not name the rows. See `data/README.md`.

The labels exist so a right number can be traced. `quoted` is a cell from search. `computed` is math over every gold row search returned. `ungrounded` is memory or a guess. `refusal` is `I don't know`. The claim to test: sentence rows help lookups (`quoted`), and many-row questions rarely reach `computed`.

## Limits

What was actually run: 370 questions, three datasets, 13 configs, `gpt-4o-mini`, `top_k` 5, seed 0. The local Ollama model was not run. A code tool or table agent was not run. Many questions still follow a template. The Day 10 sample is 46 wrong answers, not every wrong row.

## Points the report should keep

Findings, caveats, and sentences worth using in the intro or the conclusion. Check every number against `results/` before it goes into `report.md`.

- Storage B lookup accuracy is 1.000 on energy for every search method. Storage A energy lookup is 0.800 to 0.875, with the right row found and the wrong cell copied.
- Aggregate accuracy is 0.000 for every setup. Country-year aggregate recall@5 is 0.000. On AI models, B hybrid + reranker aggregate recall is 0.625, and the model still refused all 16.
- Storage C made-up rate is 0.000. Unanswerable accuracy is 1.000 on every run.
- No-retrieval lookup accuracy is 0.000. AI no-retrieval made-up rate is 0.100.
