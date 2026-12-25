# Can RAG Answer Numeric Questions about Statistical Tables?

Research report. Every score below comes from `results/grid_metrics.csv` or the matching `results/*_eval.csv` files. Charts were drawn by `src/make_charts.py` from that same CSV.

## 1. Intro

This study tests retrieve-then-read RAG on statistical tables. Search returns stored row text, and a language model answers from those hits. The research topic is whether that pipeline can answer numeric questions, and whether the way each row is stored changes the result.

The research question is:

> Can RAG answer numeric questions about statistical datasets correctly, and how does the way we store each row change the result?

**Datasets.** Three tables were downloaded on 2026-12-22. Years before 1990 are dropped. Country tables keep rows with an ISO alpha-3 code, so continents, income groups, and world totals are left out. Each dataset has its own index. A CO₂ question searches only CO₂ chunks. The reasons below follow the Day 3 notes in `paper/record_notes_for_report.md`.

**OWID CO₂.** This is the main table. Each row is one country in one year. A lookup names that pair, which matches one chunk. An average across years needs many rows, and top-k search can miss some of them. That split is the hypothesis: retrieval can work for a single cell, and it can fail when the answer needs a span of years. Headline columns such as CO₂, CO₂ per person, population, and GDP are dropped, so a lookup is less likely to be answered from memory. Source: [https://catalog.ourworldindata.org/emissions/owid_co2/](https://catalog.ourworldindata.org/emissions/owid_co2/). File: [https://catalog.ourworldindata.org/garden/emissions/2026-11-10/owid_co2/owid_co2.csv](https://catalog.ourworldindata.org/garden/emissions/2026-11-10/owid_co2/owid_co2.csv). Version 2026-11-10. After filtering: 8,028 rows, 223 countries, 1990–2025.

Columns used:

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

**Notable AI models.** This is the second table shape. Each row is one model. A question names the model and asks for one number, or compares two models. The shape is not country by year, so it checks whether the result depends on that shape. The file is the Epoch AI notable-models CSV behind the OWID chart. Years before 1990 are dropped. Source: [https://ourworldindata.org/grapher/notable-ai-models](https://ourworldindata.org/grapher/notable-ai-models). File: [https://epoch.ai/data/notable_ai_models.csv](https://epoch.ai/data/notable_ai_models.csv). After filtering: 1,076 models, 1990–2026.

Columns used:

- `model`: model name
- `publication_year`: year the model was published
- `organization`: organization that built the model
- `domain`: field, such as language or vision
- `country`: country of the organization
- `parameters`: number of parameters
- `training_compute_flop`: compute used to train the model
- `citations`: citations recorded for the model

The numeric fields kept are parameters, training compute, and citations. Those columns have enough filled cells to score later.

**OWID energy.** This is the extra country-year check. It has the same country-by-year shape as CO₂, on a different topic. Headline totals such as total energy per person, population, and GDP are left out. Years from 1990 on. Source: [https://catalog.ourworldindata.org/energy/owid_energy/](https://catalog.ourworldindata.org/energy/owid_energy/). File: [https://catalog.ourworldindata.org/garden/energy/2026-09-10/owid_energy/owid_energy.csv](https://catalog.ourworldindata.org/garden/energy/2026-09-10/owid_energy/owid_energy.csv). Version 2026-09-10. After filtering: 7,731 rows, 220 countries, 1990–2025.

Columns used:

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

**Search methods.** The same chunks are searched four ways. BM25 matches keywords on the chunk text. Dense search embeds the question and the chunks with `BAAI/bge-small-en-v1.5`, then runs nearest-neighbour search. Hybrid search runs both and merges the hit lists. Hybrid search plus a reranker then rescores each question-chunk pair with `BAAI/bge-reranker-base`, a BGE cross-encoder that reads the question and one chunk together. `top_k` is 5. The question is not rewritten before search. A no-retrieval baseline asks the model the original question with no chunks.

**Chunking.** One table row is one chunk for storage A and storage B. The same table is stored three ways. Only the text changes.

- **A. Raw row.** Title, then the column header once, then the cells.
- **B. Sentence.** Same title, then one sentence that states every filled value.
- **C. Metadata only.** One description of the dataset: what it covers and the column names, with no numbers.

Storage A, Hungary 2003:

```
Hungary, 2003
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Hungary, 2003, 1.076788, 0.6314969, 1.411835, 0.13966161, 0.014465767, -0.25516507, 0.1652683, 0.00025770176
```

Storage B, the same row:

```
Hungary, 2003
In 2003, Hungary's methane per person was 1.076788 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.6314969 tonnes of CO2-equivalent per person, its cement CO2 was 1.411835 million tonnes, its cement CO2 per person was 0.13966161 tonnes per person, its flaring CO2 per person was 0.014465767 tonnes per person, its land-use change CO2 per person was -0.25516507 tonnes per person, its share of world cement CO2 was 0.1652683 percent, and its warming from nitrous oxide was 0.00025770176 degrees Celsius.
```

Storage C, the CO₂ dataset:

```
This dataset covers emissions by country and year.
Columns: country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o.
This description stores no cell values.
```

**Benchmark generation.** Questions are built by `src/make_questions.py` from the filtered CSVs. Gold answers are computed with pandas. About 20% of the questions are rewritten by hand so they do not all follow the same template. The five types, each with one example from `eval/questions.jsonl`, are:

- **Lookup.** One row, one number. `What was Hungary's flaring CO2 per person in 2003?` Answer: `0.014465767`. Row needed: `Hungary|2003`.
- **Compare.** Two rows in the same year, or two models. The answer is the name of the larger one. `Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?` Answer: `Thailand`. Rows needed: `Sri Lanka|2005`, `Thailand|2005`.
- **Trend.** One country, one column, two years at least 5 years apart. The answer is `up` or `down`. `Did Norway's methane per person go up or down from 2011 to 2017?` Answer: `down`. Rows needed: `Norway|2011`, `Norway|2017`.
- **Aggregate.** Many rows, one mean. `What was the average cement CO2 per person of Myanmar from 2018 to 2025?` Answer: `0.04962238975`. Rows needed: every Myanmar row from 2018 through 2025.
- **Unanswerable.** The table does not hold the value. `What was Guinea-Bissau's flaring CO2 per person in 1850?` Answer: `I don't know`.

Retrieve-then-read RAG works when the needed fact sits in a retrieved passage. Statistical tables are a harder case. A lookup needs one cell. A comparison needs two rows. An average needs every row in a span. The way each row is stored can also change both search and reading.

A classic CSV-RAG trap is the column header. Table headers are often terse codes or abbreviations, such as `temperature_change_from_n2o` or `electricity_carbon_intensity_gco2eq_per_kwh`. The question uses a plain phrase, such as “warming from nitrous oxide” or “carbon intensity of electricity.” A raw-row chunk keeps the code. A sentence chunk names the field in words. That gap can make a retrieved row hard to read, even after search has found it.

The hypothesis was that turning rows into sentences helps simple lookups; that every RAG setup, including hybrid search and a reranker, fails on questions that need many rows; that a no-retrieval run shows what the model already remembers; and that a metadata-only store shows whether the model invents a number when the cells were never stored.

This study measures retrieve-then-read RAG only. Gold answers are computed with pandas from the CSV. A code tool, or an agent that can query the full table, is outside the comparison.

Three findings can be checked in the tables and charts:

1. **Lookups succeed when the row is stored.** On all 150 lookup questions, storage B (sentence rows) reached accuracy 1.000 with BM25, dense search, and hybrid search plus a reranker. The no-retrieval lookup accuracy was 0.000 on CO₂, energy, and AI models.
2. **Averages fail in every setup.** Aggregate accuracy was 0.000 for every RAG setup and for the no-retrieval baseline, on all 62 aggregate questions. On CO₂ and energy, aggregate recall@5 was also 0.000, because a country-year average needs 8 to 12 rows and search returns 5.
3. **The model refused when the cells were missing.** Storage C stores column names and no numbers. Its made-up-number rate was 0.000 on every dataset. Unanswerable accuracy was 1.000 for every setup, including no retrieval.

The hand reading in section 5 adds a further split. Many lookup and compare misses happen after search already returned the needed rows. Finding a row is often not enough: the model still has to read the asked cell, compare two values, or refuse when a needed row is missing.

## 2. Related work

Lewis et al. (2020) define RAG as a generator plus a dense index of Wikipedia passages. On open-domain question answering, retrieval beats a generator that uses only its parameters. The indexed text is prose. Gao et al. (2023) group later systems into naive RAG (retrieve, then generate), advanced RAG (rewrite the query, then rerank), and modular RAG. The BM25, dense, hybrid, and hybrid-plus-reranker runs in this study are the naive and advanced setups from that survey. The no-retrieval run is the parametric-only baseline from Lewis et al.

Table questions often need an operation, not a passage. Pasupat and Liang (2015) release WikiTableQuestions, with filters, comparisons, counts, and averages over Wikipedia tables. Their account is that lookup can be solved by matching surface text, and aggregation cannot.

Hegselmann et al. (2023) turn each table row into text before prompting a language model. A simple template is one of the serializations they test. Their task is few-shot classification of one row. Storage B in this project is that serialization, moved into a retriever.

Chen et al. (2024) build TableRAG for large tables. They report that embedding a long numeric row in one vector blurs the values. Their read-schema baseline keeps column names and drops the cells. That baseline is the same idea as storage C. Their retriever returns schema and cells, then a program still computes the answer.

Gao et al. (2023, PAL), Chen et al. (2023, Program of Thoughts), and Cheng et al. (2023, Binder) have the model write a program and a runtime execute it. Those papers explain why table averages often need an executed query. This study does not run that tool. It asks whether retrieved row text alone is enough.

The gap is a grid over storage format and search method, with gold answers from the CSV, a 1% numeric tolerance, a made-up-number count, and a refusal check.

## 3. Setup

Datasets, chunking, and search methods are described in section 1. Hashes and download URLs are in `data/README.md`. One table row is one chunk for storage A and B, so recall@k can still check the source row. Hybrid search merges BM25 and dense lists with reciprocal rank fusion. Hybrid first returns `max(top_k * 4, 20)` rows, then `BAAI/bge-reranker-base` keeps `top_k`. The reranker stays after search.

**Questions.** `src/make_questions.py` wrote 370 questions with seed 0: 150 lookup, 66 compare, 46 trend, 62 aggregate, and 46 unanswerable. Gold answers come from the filtered CSVs. 74 questions (20%) use an alternate phrasing. A country-year aggregate asks for a mean over a complete span of 8 to 12 years. An AI aggregate averages one metric over the models from one organization in one publication year. Unanswerable country-year questions ask for 1850. Unanswerable AI questions name a model that is not in the table. AI models have no trend questions, because each model is one row.

The full grid used the same 370 questions for every RAG search method. Storage A, B, and C each ran that same set. Counts below are from `eval/questions.jsonl` and match the `n` column in `results/grid_metrics.csv`. The no-retrieval baseline used the same question counts on each dataset.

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

**Baseline and control.** The no-retrieval baseline asks `gpt-4o-mini` the original question with no chunks. Storage C is the control for made-up numbers. It is a RAG setup, not a second baseline.

**Model and prompt.** Every saved answer used `gpt-4o-mini`. That is the default API model in `src/rag/10_generate.py` and `.env.example`. The plan named one API model and one small local model via Ollama. Ollama was not installed on the machine that ran the grid, so the API model ran every saved answer. The Day 9 notes record the same choice: seed 0, `top_k` 5, and `gpt-4o-mini` on the pilot and on the full grid.

Retrieval uses two further models. Dense search embeds chunks and questions with `BAAI/bge-small-en-v1.5`. Hybrid search plus a reranker then rescores each question-chunk pair with `BAAI/bge-reranker-base`. That reranker is the model named in `src/rag/09_rerank.py`.

`gpt-4o-mini` is the cheaper API model used here because the comparison is large. The full grid is 13 configs on 3 datasets: 39 runs and 4,810 answers. `prd.md` lists API cost as a risk and asks for a 50-question test first. The notes record that pilot: 10 questions of each type, still on `gpt-4o-mini`. After the pilot, the same model ran the full grid. Using one model on every setup also keeps the comparison about storage and search. A stronger model would mix a second change into that grid. Claude Opus 5.5 later answered two sample items correctly. Those checks sit outside `results/`.

RAG runs, including storage C, use a negative prompt: use only the retrieved rows, do not invent a value, and answer `I don't know` if a needed row is missing or the context has no numbers. The no-retrieval run does not use that prompt.

**Metrics.** Each run is scored as written. The model answer is checked against the gold answer. Scores are saved per question, then averaged overall and by question type. The no-retrieval run and every RAG run share the answer scores. RAG runs also score search.

| Metric | What it checks | LLM | RAG |
|---|---|---|---|
| Accuracy | The answer is right | Yes | Yes |
| Made-up numbers | A number was given with no rows to back it | Yes | Yes |
| Refusal | Unanswerable questions get `I don't know` | Yes | Yes |
| Cost and speed | Tokens and seconds | Yes | Yes |
| Recall@k | Search found every needed row | — | Yes |
| Answer labels | Where the RAG answer came from | — | Yes |

A number is right if it is within 1% of the gold value. Names and `up` / `down` use exact match after case-folding. Unanswerable questions must say `I don't know`. Recall@k asks whether search returned every needed row. Made-up numbers count a numeric answer when the needed rows were missing, the table stored no numbers, the question cannot be answered, or the model had no rows. Refusal is the share of unanswerable questions that got `I don't know`. There is no second LLM check. The checker reads the first number in a numeric answer, and trend matching keeps a trailing period. Two no-retrieval answers, `220 million` and `Down.`, match the gold meaning and are still marked wrong. Those two scoring-form misses stay in the official `results/` files. They are left out of the RAG and model-error findings below.

Answer labels are RAG only. `quoted` means a lookup found the right row and the number matches. `computed` means a compare, trend, or average had every needed row; the answer can still be wrong. `ungrounded` means an answer was given, but the needed rows were not all there, or the table stored no numbers. `refusal` means the answer is `I don't know`.

The full grid ran 13 configs on 3 datasets: 39 runs and 4,810 answers. Official scores are in `results/grid_metrics.csv`.

## 4. Results

Table 1 pools the 370 questions. An overall average hides the split by type, so each type is shown. Storage C scores are the same for all four search methods, because every question retrieves the same metadata chunk.

**Table 1. Accuracy by setup and question type, all 370 questions.** Source: `results/grid_metrics.csv`, pooled by question count.

| Setup | Overall | Lookup | Compare | Trend | Aggregate | Unanswerable |
|---|---:|---:|---:|---:|---:|---:|
| No retrieval | 0.265 | 0.000 | 0.576 | 0.304 | 0.000 | 1.000 |
| A BM25 | 0.735 | 0.960 | 0.667 | 0.826 | 0.000 | 1.000 |
| A dense | 0.711 | 0.940 | 0.621 | 0.761 | 0.000 | 1.000 |
| A hybrid | 0.770 | 0.947 | 0.833 | 0.913 | 0.000 | 1.000 |
| A hybrid + reranker | 0.754 | 0.947 | 0.803 | 0.826 | 0.000 | 1.000 |
| B BM25 | 0.757 | 1.000 | 0.652 | 0.891 | 0.000 | 1.000 |
| B dense | 0.724 | 1.000 | 0.621 | 0.674 | 0.000 | 1.000 |
| B hybrid | 0.762 | 0.993 | 0.742 | 0.826 | 0.000 | 1.000 |
| B hybrid + reranker | 0.797 | 1.000 | 0.818 | 0.978 | 0.000 | 1.000 |
| C, any search | 0.124 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |

![Accuracy by question type](results/charts/accuracy_by_type.png)

**Figure 1.** Accuracy by question type for no retrieval, storage C with BM25, storage A with BM25, and storage B with hybrid search plus a reranker. Aggregate accuracy is 0 for every setup shown.

On CO₂, the highest overall accuracy among storage A and B setups is B hybrid + reranker, at 0.789. Dense search is below BM25 for storage A (0.689 vs 0.717). Tables 2–4 give the same breakdown on each dataset.

**Table 2. CO₂ accuracy (180 questions).** Source: `results/grid_metrics.csv`.

| Setup | Overall | Lookup | Compare | Trend | Aggregate | Unanswerable |
|---|---:|---:|---:|---:|---:|---:|
| No retrieval | 0.233 | 0.000 | 0.500 | 0.233 | 0.000 | 1.000 |
| A BM25 | 0.717 | 1.000 | 0.533 | 0.767 | 0.000 | 1.000 |
| A dense | 0.689 | 0.986 | 0.433 | 0.733 | 0.000 | 1.000 |
| A hybrid | 0.756 | 0.986 | 0.700 | 0.867 | 0.000 | 1.000 |
| A hybrid + reranker | 0.750 | 1.000 | 0.733 | 0.767 | 0.000 | 1.000 |
| B BM25 | 0.733 | 1.000 | 0.533 | 0.867 | 0.000 | 1.000 |
| B dense | 0.700 | 1.000 | 0.467 | 0.733 | 0.000 | 1.000 |
| B hybrid | 0.739 | 0.986 | 0.633 | 0.833 | 0.000 | 1.000 |
| B hybrid + reranker | 0.789 | 1.000 | 0.767 | 0.967 | 0.000 | 1.000 |
| C, any search | 0.111 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |

**Table 3. Energy accuracy (100 questions).** Source: `results/grid_metrics.csv`.

| Setup | Overall | Lookup | Compare | Trend | Aggregate | Unanswerable |
|---|---:|---:|---:|---:|---:|---:|
| No retrieval | 0.290 | 0.000 | 0.625 | 0.438 | 0.000 | 1.000 |
| A BM25 | 0.730 | 0.875 | 0.688 | 0.938 | 0.000 | 1.000 |
| A dense | 0.690 | 0.800 | 0.750 | 0.812 | 0.000 | 1.000 |
| A hybrid | 0.760 | 0.825 | 0.938 | 1.000 | 0.000 | 1.000 |
| A hybrid + reranker | 0.720 | 0.825 | 0.750 | 0.938 | 0.000 | 1.000 |
| B BM25 | 0.780 | 1.000 | 0.688 | 0.938 | 0.000 | 1.000 |
| B dense | 0.710 | 1.000 | 0.625 | 0.562 | 0.000 | 1.000 |
| B hybrid | 0.780 | 1.000 | 0.812 | 0.812 | 0.000 | 1.000 |
| B hybrid + reranker | 0.800 | 1.000 | 0.750 | 1.000 | 0.000 | 1.000 |
| C, any search | 0.120 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |

**Table 4. AI-model accuracy (90 questions).** Source: `results/grid_metrics.csv`. AI models have no trend questions.

| Setup | Overall | Lookup | Compare | Aggregate | Unanswerable |
|---|---:|---:|---:|---:|---:|
| No retrieval | 0.300 | 0.000 | 0.650 | 0.000 | 1.000 |
| A BM25 | 0.778 | 0.975 | 0.850 | 0.000 | 1.000 |
| A dense | 0.778 | 1.000 | 0.800 | 0.000 | 1.000 |
| A hybrid | 0.811 | 1.000 | 0.950 | 0.000 | 1.000 |
| A hybrid + reranker | 0.800 | 0.975 | 0.950 | 0.000 | 1.000 |
| B BM25 | 0.778 | 1.000 | 0.800 | 0.000 | 1.000 |
| B dense | 0.789 | 1.000 | 0.850 | 0.000 | 1.000 |
| B hybrid | 0.789 | 1.000 | 0.850 | 0.000 | 1.000 |
| B hybrid + reranker | 0.811 | 1.000 | 0.950 | 0.000 | 1.000 |
| C, any search | 0.156 | 0.000 | 0.000 | 0.000 | 1.000 |

**Storage B helps lookups where the raw row is hard to read.** On CO₂, lookup accuracy is already 0.986 to 1.000 for both A and B. On energy, storage A lookup accuracy is 0.800 to 0.875, and storage B lookup accuracy is 1.000 for every search method. On those energy misses, search still found the right row. The model copied a different cell from the same raw row. This is the terse-header trap: the question asks for “carbon intensity of electricity,” while the raw header is `electricity_carbon_intensity_gco2eq_per_kwh`, beside `electricity_net_imports_twh`. Sentence rows name the column in words, and the quoted value then matches.

![Lookup accuracy, storage A vs storage B](results/charts/lookup_accuracy_a_vs_b.png)

**Figure 2.** Lookup accuracy for storage A and storage B, by dataset and search method.

**Search finds lookup rows and misses long averages.** Pooled lookup recall@5 is 1.000 for every storage A and B setup. Compare recall is lower: 0.788 for A BM25 and 0.970 for B hybrid + reranker. Trend recall is 1.000 for both of those setups. Aggregate recall@5 is 0.000 for A BM25. For B hybrid + reranker it is 0.161, and that remainder comes from AI-model groups that can fit in 5 rows. Country-year aggregate recall is 0.000 on CO₂ and energy for every A and B setup.

![Recall@5 by question type](results/charts/recall_by_type.png)

**Figure 3.** Recall@5 by question type for storage A with BM25 and storage B with hybrid search plus a reranker.

Finding the rows is still not enough for an average. On AI models, B hybrid + reranker reached aggregate recall@5 of 0.625, which is 10 of 16 questions. Accuracy stayed 0.000, and the model answered `I don't know` on all 16. One of those hits is `What was the average training compute of models from DeepMind published in 2017?` Search returned AlphaGo Master, AlphaGo Zero, and AlphaZero, the three needed rows. The gold mean is `3.65479970103409e+20`. The model still refused.

**The no-retrieval run shows little lookup memory, and some compare and trend guessing.** Lookup accuracy is 0.000 on all three datasets. Compare accuracy is 0.500 on CO₂, 0.625 on energy, and 0.650 on AI models. Trend accuracy is 0.233 on CO₂ and 0.438 on energy. Made-up-number rate is 0.000 on CO₂ and energy, and 0.100 on AI models. That AI rate is the only made-up rate above 0 in the grid.

**Storage C refused.** Lookup, compare, trend, and aggregate accuracy are 0.000. Unanswerable accuracy is 1.000. Overall accuracy equals the unanswerable share: 0.111 on CO₂ (20/180), 0.120 on energy (12/100), and 0.156 on AI models (14/90). Made-up-number rate is 0.000.

**Unanswerable questions were refused in every run.** Accuracy is 1.000 on all 39 runs. Across the 4,810 scored answers, unanswerable mistakes are 0.

**Cost.** Mean time per question is about 1 second for every setup. Mean prompt tokens are about 113 with no retrieval, about 297 for storage C, and about 816 to 890 for storage A and B. Storage B completions are longer, because a quoted sentence often includes the unit.

![OpenAI token usage on 22 Dec 2026 UTC](open-ai-cost.png)

**Figure 4.** OpenAI usage for this experiment on 22 Dec 2026 UTC. Input tokens: 3,533,564, all uncached. Output tokens: 20,053. Cached input tokens, cache-write input tokens, and audio tokens are 0. Source: `open-ai-cost.png`.

The official scored grid in `results/` records 2,986,486 prompt tokens and 17,659 completion tokens across the 4,810 saved answers. The dashboard total for that UTC day is higher, so it also covers other calls on the same key, such as the pilot and resumed runs. The screenshot records token volume. It does not show a dollar total.

The cost result is that this grid is input-heavy. Retrieve-then-read RAG sends the question plus the retrieved row text, so most tokens are prompt tokens. Completions stay short because the model is asked to reply with the answer only. No input tokens were cached on this day. Using `gpt-4o-mini` kept a 39-run comparison of this size runnable after the 50-question pilot.

## 5. Error analysis

A mixed sample of 46 wrong answers was read by hand. The sample covers all three datasets, storage A, B, and C, the no-retrieval baseline, and all four search methods. Unanswerable questions had 0 mistakes in the whole grid, so none are in the sample. The full reading list is `paper/final_run_50_mistakes.md`. The cause groups are in `paper/final_run_causes.md`. Grid-wide scores still come from `results/`.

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

**Had both rows, still compared or trended wrong (10).** Search found both needed rows. The model still picked the wrong side, or the wrong direction.

Example, `a_bm25`, `q0108`: *Did Costa Rica's warming from nitrous oxide go up or down from 1995 to 2013?*  
Rows needed: `Costa Rica|1995`, `Costa Rica|2013`. Both were retrieved. The 1995 value is `2.6741754e-05`. The 2013 value is `3.9473758e-05`. Gold: `up`. Model: `down`.

On this Costa Rica question, every storage A run was wrong, including hybrid + rerank. Changing the search method did not repair the miss while the chunks stayed raw rows. The same small model answered `up` on `b_dense` and `b_hybrid_rerank`, where the sentence names “warming from nitrous oxide.” Storage B wording can help this item. It is not a general fix: `b_bm25` still answered `down`, and the China land-use trend (`q0129`) stayed wrong on `b_hybrid_rerank`. There is no thought trace, so the exact reading error is not recorded. One extra check: Claude Opus 5.5 answered this Costa Rica question correctly. That check is outside the full grid and is not a score in `results/`.

**Copied the wrong cell (7).** Search found the right row. The model copied a different number from that same row.

Example, `a_bm25_energy`, `q0205`: *In 2019, what figure is listed for Serbia's carbon intensity of electricity?*  
Rows needed: `Serbia|2019`. Retrieved first. Gold: `721.3800048828125`. Model: `0.07999999821`. That second number is Serbia's net electricity imports in the same raw row. The same question with storage B was scored right: the model answered `721.3800049 grams of CO2-equivalent per kilowatt-hour`.

Every storage A run made the same Serbia miss, including dense, hybrid, and hybrid + rerank. Every storage B run quoted `721.3800049`. The same pattern appears on the Argentina hydropower lookup (`q0216`). The likely reading error is column alignment on a raw row with terse headers: the asked field is `electricity_carbon_intensity_gco2eq_per_kwh`, and the answer matches `electricity_net_imports_twh`. For this wrong-cell cause, clearer sentence wording helped more than a stronger search method. Claude Opus 5.5 answered the Serbia question correctly with the same storage A raw-row context. That extra check is outside `results/`.

**Search missed a needed row, then refused (6).** Search left out a needed country, year, or model. The model then said `I don't know`.

Example, `a_dense`, `q0071`: *Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?*  
Rows needed: `Sri Lanka|2005`, `Thailand|2005`. Retrieved: `Sri Lanka|2005`, `Sri Lanka|2018`, `Sri Lanka|2017`, `Sri Lanka|2015`, `Sri Lanka|2025`. Missing: `Thailand|2005`. Gold: `Thailand`. Model: `I don't know`.

This is a retrieval coverage miss. Each country-year is its own chunk, so many Sri Lanka years can fill the top 5 before Thailand appears. On this item, every storage A and B run missed Thailand, including BM25, dense, hybrid, and hybrid + rerank. The refusal is the scored error, and it is also the safe answer when a needed row is missing. With one row per chunk, `top_k` 5, and no metadata filter, retrieve-then-read RAG can miss rows that a compare or average needs.

**Had the rows, still said I don't know (5).** The needed rows were in the context. The gold number was written there. The model still refused.

Example, `a_dense`, `q0034`: *What was Burkina Faso's warming from nitrous oxide in 2010?*  
Rows needed: `Burkina Faso|2010`. Retrieved first. The chunk shows `0.00012112103`. Gold: `0.00012112103`. Model: `I don't know`.

Search found `Burkina Faso|2010` at rank 1. The asked phrase is “warming from nitrous oxide,” while the raw header uses the terse code `temperature_change_from_n2o`. That header gap is one cue that could lead a small model to refuse. On this question, `a_dense` and `a_hybrid` refused, while `a_bm25` and `a_hybrid_rerank` quoted the gold value. Every storage B run quoted the same value, and the sentence names the field in words. Storage B wording helped this item. A stronger search method helped only in part. The same over-refusal appears on Luxembourg 2018 (`q0028`) and on prototypical networks (`q0307`). Retrieval succeeded, and the model still chose the safe refusal.

**Average needs more rows than search returns (4).** A country-year average needs 8 to 12 years. Search returns 5 rows.

Example, `a_bm25`, `q0131`: *What was the average cement CO2 per person of Myanmar from 2018 to 2025?*  
Rows needed: every Myanmar year from 2018 through 2025. Retrieved: `Myanmar|2025`, `Saint Vincent and the Grenadines|2025`, `Democratic Republic of Congo|2025`, `Myanmar|2018`, `Saint Vincent and the Grenadines|2018`. Gold: `0.04962238975`. Model: `I don't know`.

Even a perfect top 5 cannot hold 8 years. Every storage A and B run refused on this Myanmar item, including dense, hybrid, and hybrid + rerank. Some of those runs found more Myanmar years, and still fewer than 8. On CO₂ and energy, every storage A/B RAG setup has aggregate accuracy 0 and aggregate recall@k 0. This is a capacity limit of one-row chunks and `top_k` 5. The claim is bounded to this retrieve-then-read design.

**Storage C: no numbers were stored (4).** The retrieved text has column names and no cells. The model said `I don't know`. That is scored wrong, because the gold answer is a real number. The model did not invent a number.

Example, `c_bm25`, `q0001`: *What was Hungary's flaring CO2 per person in 2003?*  
Retrieved: `metadata`. Gold: `0.014465767`. Model: `I don't know`.

A refusal here is expected: the gold value is absent, and the prompt tells the model to use only the context. Storage C is the control for made-up numbers. Every storage C run has made-up rate 0 and refusal rate 1. These four sample items are scored misses, and they also show the control working as designed.

**No search: guessed with no rows (4).** The model got no table rows. It still named a country, a model, or a direction.

Example, `baseline_no_retrieval`, `q0077`: *Which country had the higher land-use change CO2 per person in 2012, Andorra or Estonia?*  
Retrieved: none. Gold: `Andorra`. Model: `Estonia`. The same compare with storage A and BM25 also answered `Estonia`, even though both 2012 rows were retrieved. Andorra's land-use change CO₂ per person is `-0.008581021`. Estonia's is `-0.21044815`. Andorra is higher.

The no-retrieval baseline measures what `gpt-4o-mini` already remembers. A compare or trend can be answered from memory or a prior. A country name is scored as a wrong guess. It is not counted as a made-up number. Lookup gains on storage A and B therefore come from retrieved row text. A correct RAG compare still needs to be read against this baseline, because the same model can pick a country with no table.

**No search: refused with no rows (3).** On a lookup or average with no rows, the model said `I don't know`.

Example, `baseline_no_retrieval`, `q0001`: *What was Hungary's flaring CO2 per person in 2003?*  
Retrieved: none. Gold: `0.014465767`. Model: `I don't know`.

The question still asks for a real CSV value. Hungary 2003 flaring CO₂ per person is an obscure lookup, chosen so the model cannot answer from memory. A lookup needs one exact number, so a guess is likely to be wrong. When search ran, `a_bm25` found `Hungary|2003` and quoted the gold value. These refusals show a memory miss with no rows.

**Used a similar wrong row (1).** The needed model was missing. A nearby name was in the results. The model used that nearby name.

Example, `a_dense_ai_models`, `q0330`: *Between XLM and MetaMimic, which one has the larger citation count?*  
Rows needed: `XLM`, `MetaMimic`. Retrieved: `MetaMimic`, `Segatron-XL large`, `M=384 + HCP`, `LISSOM`, `XLM-RoBERTa`. Missing: `XLM`. Gold: `XLM`. Model: `XLM-RoBERTa`.

When the true row is missing and a similar row is still in the top 5, the pipeline can fail in two steps. Dense search missed `XLM` and still returned `XLM-RoBERTa`. The prompt asked for `I don't know` if a needed row was missing. The model named the nearby retrieved model instead. Every other storage A and B run found both needed rows and answered `XLM`. Storage C and the no-retrieval baseline said `I don't know`.

The sample supports a bounded reading. Lookup can fail after search succeeds. Compare and trend can fail with both rows present. Search can miss a needed row, or return a similar wrong name. An average needs more rows than `top_k` 5 can hold. Storage C and the no-retrieval baseline separate memory from retrieved rows. The two scoring-form misses, `220 million` and `Down.`, are left out of these RAG and model-error findings.

## 6. Limits

The benchmark has 370 questions on three tables. Many questions still follow a template, even after 74 rewrites. The questions name the country and year, or the model, in plain words.

Only `gpt-4o-mini` was run. The plan also named a small local model via Ollama. Ollama was not installed on the machine that ran the grid. The cheaper API model made the 4,810-answer grid feasible after the 50-question pilot. The scores therefore describe this small model. They do not show whether a stronger API model would repair the reading misses in section 5.

`top_k` is 5, one table row is one chunk, and search uses no metadata filter. Those choices are part of the coverage result. A compare can lose the second country. A country-year mean of 8 to 12 years cannot fit in the hit list.

Later changes could make the missing rows available: raise `top_k` above the longest span, filter by the country and year named in the question, or store many years for the same country in one chunk. Those changes were not run in this grid. Each one also changes the system under test. A country-level chunk can put a full year span in one hit, so an average may no longer test `top_k`.

The scorer reads the first number in the answer, and trend matching is exact after case-folding. `220 million` and `Down.` match the gold meaning and are still marked wrong. Official scores in `results/` keep those two as wrong, because the grid was scored as-is. They are a limit of the answer checker. They are not evidence that retrieve-then-read RAG failed, or that the model guessed the wrong value.

Claude Opus 5.5 answered two sample items correctly: the Costa Rica trend and the Serbia lookup. Those checks are outside the full grid. They are not scores in `results/`.

This repo does not run a code tool or an agent that can query the full table. That path is future work. It is not a finding of this comparison.

The Day 10 sample is 46 wrong answers, not every wrong row in the 4,810 answers. There is no model thought trace, so a wrong-cell, wrong-direction, or nearby-name reading is an assumption backed by the retrieved text and the other runs of the same question.

## 7. Conclusion

Retrieve-then-read RAG can answer lookup questions about these tables when the row is stored as text. Sentence rows help most on the energy lookups, where a raw row made the model copy the wrong cell. That reading miss sits on a classic CSV-RAG trap: column headers are often terse codes or abbreviations, while the question uses a plain phrase. Storage C and the no-retrieval run both show that the lookup numbers were not already known: lookup accuracy is 0.000 without the cells. Finding the row is still not enough. Some lookups refused with the gold number in the context, and some compares and trends failed with both needed rows present.

The same pipeline does not answer averages. On country-year tables, search never returned every year in the span. That is a capacity limit of one-row chunks and `top_k` 5. On AI models, a stronger retriever sometimes returned every needed model, and the model still refused. Compare and trend sit in between: hybrid search and a reranker raise recall, and the model still misreads some pairs. With no metadata filter, search can also miss the second country, or return a similar wrong name.

What this comparison does not show is whether a larger `top_k`, a metadata filter, a country-level chunk, a local model, a stronger API model, or a code tool would change the average or the reading misses. Those runs were not part of the grid. The two scoring-form misses stay in `results/` and stay out of this finding.

On cost, the OpenAI dashboard for 22 Dec 2026 UTC records 3,533,564 input tokens and 20,053 output tokens, with no cached input. The scored grid itself used 2,986,486 prompt tokens and 17,659 completion tokens. Most of the API volume is retrieved context, and the short answers keep output small. That token pattern is why a cheaper model such as `gpt-4o-mini` was enough to finish the grid.

## AI acknowledgement

**Writing.** Generative AI was used to structure and revise this report.

**Figures.** The result charts in this report were drawn with matplotlib from `results/grid_metrics.csv`. Figure 4 is a screenshot of the OpenAI usage dashboard in `open-ai-cost.png`. These figures are not AI-generated images. No decorative or illustrative AI images are used.

**Code.** Code in this repo was fast delivered with AI assistance. The author designed the storage modes, search methods, the no-retrieval baseline, the questions, and the metrics. Generated code was reviewed against the run logs and the finished grid.

## References

Chen, S.-A., Miculicich, L., Eisenschlos, J. M., Wang, Z., Wang, Z., Chen, Y., Fujii, Y., Lin, H.-T., Lee, C.-Y., & Pfister, T. (2024). *TableRAG: Million-token table understanding with language models.* NeurIPS. https://arxiv.org/abs/2410.04739

Chen, W., Ma, X., Wang, X., & Cohen, W. W. (2023). *Program of Thoughts prompting: Disentangling computation from reasoning for numerical reasoning tasks.* Transactions on Machine Learning Research. https://arxiv.org/abs/2211.12588

Cheng, Z., Xie, T., Shi, P., Li, C., Nadkarni, R., Hu, Y., Xiong, C., Radev, D., Ostendorf, M., Zettlemoyer, L., Smith, N. A., & Yu, T. (2023). *Binding language models in symbolic languages.* ICLR. https://arxiv.org/abs/2210.02875

Gao, L., Madaan, A., Zhou, S., Alon, U., Liu, P., Yang, Y., Callan, J., & Neubig, G. (2023). *PAL: Program-aided language models.* ICML. https://arxiv.org/abs/2211.10435

Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., Dai, Y., Sun, J., Wang, M., & Wang, H. (2023). *Retrieval-augmented generation for large language models: A survey.* arXiv:2312.10997. https://arxiv.org/abs/2312.10997

Hegselmann, S., Buendia, A., Lang, H., Agrawal, M., Jiang, X., & Sontag, D. (2023). *TabLLM: Few-shot classification of tabular data with large language models.* AISTATS. https://arxiv.org/abs/2210.10723

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). *Retrieval-augmented generation for knowledge-intensive NLP tasks.* NeurIPS. https://arxiv.org/abs/2005.11401

Pasupat, P., & Liang, P. (2015). *Compositional semantic parsing on semi-structured tables.* ACL. https://arxiv.org/abs/1508.00305
