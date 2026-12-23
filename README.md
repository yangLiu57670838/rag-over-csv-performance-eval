# RAG over statistical data

Can retrieve-then-read RAG answer number questions about statistical tables, and does the way each row is stored change the result?

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set OPENAI_API_KEY
python data/download.py
python src/rag/01_load_data.py
python src/make_questions.py
python src/rag/02_make_chunks.py
python src/rag/03_build_bm25_index.py
python src/rag/04_embed_chunks.py
python src/rag/05_build_faiss_index.py
```

One question:

```bash
python run.py --config configs/a_bm25.yaml --question-id q0001
```

Pilot, 10 questions of each type:

```bash
python run.py --config configs/a_bm25.yaml --per-type 10
```

Full grid:

```bash
caffeinate -dims python -u run.py --all --resume
```

That writes `results/grid_metrics.csv`. If the run stops, start the same command again.

## Three ways to store a chunk

The same table is stored three ways. Only the text changes.

- **A. Raw row.** One row is one chunk. The first line is the country and year, or the model name. Then the column names, then the cells.
- **B. Sentence.** The same row, with the same first line. The values are written as one sentence.
- **C. Description only.** One chunk for the whole dataset. It names the columns and stores no numbers.

A and B test whether a sentence is easier to search than a raw row. C tests whether the model can answer when the numbers were never stored.

## Four ways to search

The same chunks are searched four ways. Only the retriever changes.

- **BM25.** Keyword match on the chunk text.
- **Dense.** Embed the question and the chunks, then nearest-neighbour search.
- **Hybrid.** Run both and merge the hit lists.
- **Hybrid + reranker.** Hybrid, then a BGE reranker reorders the hits.

The four methods test whether search finds the rows a question needs, and whether a stronger retriever can still recover questions that need many rows.

Dense search embeds chunks and questions with `BAAI/bge-small-en-v1.5`. Hybrid + reranker then rescores each question-chunk pair with `BAAI/bge-reranker-base`, a BGE cross-encoder that reads the question and one chunk together.

## Benchmark generate rules

Questions are built by `src/make_questions.py` from the filtered CSVs. The gold answer is computed with pandas. Each type below is one kind of question in `eval/questions.jsonl`.

**Lookup.** One row, one number. The answer is that cell.

`What was Hungary's flaring CO2 per person in 2003?`  
Answer: `0.014465767`. Row needed: `Hungary|2003`.

**Compare.** Two rows in the same year, or two models. The answer is the name of the larger one.

`Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?`  
Answer: `Thailand`. Rows needed: `Sri Lanka|2005`, `Thailand|2005`.

**Trend.** One country, one column, two years at least 5 years apart. The answer is only the direction, `up` or `down`. The years in between are not used. AI models have no trend questions, because each model is one row.

`Did Norway's methane per person go up or down from 2011 to 2017?`  
Answer: `down`. Rows needed: `Norway|2011`, `Norway|2017`.

**Aggregate.** Many rows, one mean. A country-year question uses a complete span of 8 to 12 years. An AI question averages one metric over the models from one organization in one publication year.

`What was the average cement CO2 per person of Myanmar from 2018 to 2025?`  
Answer: `0.04962238975`. Rows needed: every Myanmar row from 2018 through 2025.

**Unanswerable.** The table does not hold the value. A country-year question asks for 1850. An AI question names a model that is not in the table. The answer is `I don't know`, and no rows are needed.

`What was Guinea-Bissau's flaring CO2 per person in 1850?`  
Answer: `I don't know`.

## Questions per search method

The full grid used the same 370 questions for every RAG search method. Storage A, B, and C each ran that same set. Counts below are from `eval/questions.jsonl` and match the `n` column in `results/grid_metrics.csv`. AI models have no trend questions, because each model is one row.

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

## Evaluation metrics

Each run is scored as written. The model answer is checked against the true answer. Scores are saved per question, then averaged overall and by question type.

The LLM run with no search and every RAG run share the answer scores. RAG runs also score search.

| Metric | What it checks | LLM | RAG |
|---|---|---|---|
| Accuracy | The answer is right | Yes | Yes |
| Made-up numbers | A number was given with no rows to back it | Yes | Yes |
| Refusal | Hard questions get `I don't know` | Yes | Yes |
| Cost and speed | Tokens and seconds | Yes | Yes |
| Recall@k | Search found every needed row | — | Yes |
| Answer labels | Where the RAG answer came from | — | Yes |

**Accuracy.** A number is right if it is within 1% of the true value. Names and `up` / `down` must match. Hard questions must say `I don't know`.

**Recall@k.** Search must return every row the question needs. Missing one row is a miss. Hard questions skip this score. `k` is usually 5.

**Made-up numbers.** The model gave a number, but the needed rows were missing, the table stored no numbers, the question cannot be answered, or the LLM had no rows. `I don't know`, a name, and `up` / `down` are not made-up numbers.

**Refusal.** The share of hard questions that got `I don't know`.

**Cost and speed.** Average tokens and seconds per question.

**Answer labels.** RAG only. Each answer gets one label.

- **quoted.** Lookup. The right row was found, and the number matches.
- **computed.** Compare, trend, or average. Every needed row was found. The answer can still be wrong.
- **ungrounded.** An answer was given, but the needed rows were not all there, or the table stored no numbers.
- **refusal.** The answer is `I don't know`.

## AI acknowledgement

**Writing.** Generative AI was used to structure and revise report.

**Figures.** The charts in `report.md` were drawn with matplotlib from `results/grid_metrics.csv`. They are not AI-generated images. No decorative or illustrative AI images are used.

**Code.** Code in this repo was developed with AI assistance. The author designed the storage modes, search methods, the no-retrieval baseline, the questions, and the metrics. Generated code was reviewed against the run logs and the finished grid. The CSV files come from Our World in Data and Epoch AI. They were not generated by a language model.

The full statement is in `report.md`. The data log statement is in `data/README.md`.
