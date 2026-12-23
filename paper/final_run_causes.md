# Why the answers were wrong

This note groups the wrong answers in `paper/final_run_50_mistakes.md`.

The sample has **46** wrong answers. It is a mixed set, not every wrong row in the full grid. Hard questions that cannot be answered had **0** mistakes in the whole grid, so none are listed here.

Each cause below has a count and one short example.

## Cause list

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

## 1. Had both rows, still compared or trended wrong

Count: **10**

Search found both needed rows. The model still picked the wrong side, or the wrong direction.

**Example.** Did Costa Rica's warming from nitrous oxide go up or down from 1995 to 2013?  
Dataset: `co2`. Search: `bm25`. Storage: `A`. Run: `a_bm25`, question `q0108`.  
The two values were `0.0000267` then `0.0000395`. That went **up**. The model said **down**.

**Conclusion for this item.** Search returned both needed rows, and `gpt-4o-mini` still answered `down`. There is no thought trace, so the exact reading error is not recorded. On this Costa Rica question, every storage A run was wrong, including `a_hybrid_rerank`. Changing BM25 to hybrid + rerank did not repair the miss while the chunks stayed raw rows. The same small model answered `up` on `b_dense` and `b_hybrid_rerank`, where each chunk is a sentence that names “warming from nitrous oxide.” That pattern suggests storage B wording can help this item. It is not a general fix: `b_bm25` still answered `down`, and the China land-use trend (`q0129`) stayed wrong on `b_hybrid_rerank` even with sentence chunks. One extra check: Claude Opus 5.5 answered the Costa Rica question correctly. That check is outside the full grid and is not a score in `results/`. It only shows that a stronger model can get this item right.

## 2. Copied the wrong cell

Count: **7**

Search found the right row. The model copied a different number from that same row.

**Example.** In 2019, what figure is listed for Serbia's carbon intensity of electricity?  
Dataset: `energy`. Search: `bm25`. Storage: `A`. Run: `a_bm25_energy`, question `q0205`.  
The right value is `721.38`. The model answered `0.08`. That `0.08` is Serbia's net electricity imports, not carbon intensity.

**Conclusion for this item.** Search found `Serbia|2019`. The raw row lists carbon intensity as `721.3800049` and ends with net imports `0.07999999821`. The model copied the last cell. There is no thought trace, so the exact slip is not recorded. The likely reading error is column alignment on a raw row: the asked field is `electricity_carbon_intensity_gco2eq_per_kwh`, while the answer matches `electricity_net_imports_twh`. On this question, every storage A run made the same mistake, including dense, hybrid, and hybrid + rerank. Changing the search method did not help while the chunk stayed a raw row. Every storage B run answered `721.3800049`, including `b_bm25_energy`. The sentence chunk names the asked field in words: “its carbon intensity of electricity was 721.3800049 grams of CO2-equivalent per kilowatt-hour.” The same pattern appears on the Argentina hydropower lookup (`q0216`): all storage A runs quoted the next cell, and all storage B runs quoted the hydro value. For this wrong-cell cause, clearer sentence wording helped more than a stronger search method. One extra check: Claude Opus 5.5 answered this Serbia question correctly with the same storage A raw-row context. That check is outside the full grid and is not a score in `results/`. It shows that a stronger model can read the right cell even when the chunk stays storage A.

## 3. Search missed a needed row, then refused

Count: **6**

Search left out a needed country, year, or model. The model then said `I don't know`.

**Example.** Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?  
Dataset: `co2`. Search: `dense`. Storage: `A`. Run: `a_dense`, question `q0071`.  
Search returned Sri Lanka years only. Thailand 2005 was missing. The model said `I don't know`.

**Conclusion for this item.** The needed rows are `Sri Lanka|2005` and `Thailand|2005`. Dense search returned five Sri Lanka years: 2005, 2018, 2017, 2015, and 2025. `Thailand|2005` was not in the top 5. The model then followed the prompt and said `I don't know`. The miss is a retrieval coverage failure, not a reading failure. One likely reason is the chunk rule plus `top_k` 5: each country-year is its own chunk, so many Sri Lanka years can fill the shortlist before the other country appears. The question also names two countries, and search ranks by similarity to the whole question, so one country name can dominate. On this item, every storage A and storage B run missed Thailand, including BM25, dense, hybrid, and hybrid + rerank. A stronger search method did not recover the second country. Storage B sentence chunks also did not recover it. The refusal is the scored error, and it is also the safe answer when a needed row is missing.

**Research conclusion.** With one row per chunk, `top_k` 5, and no metadata filter, retrieve-then-read RAG can miss rows that a compare or average needs.

**Assumed fixes, not run in this grid.** Two later changes could recover the missing row. First, apply a metadata filter from the country and year named in the question, then retrieve inside that smaller set. Second, store many rows for the same country in one chunk. Either change can make `top_k` hold the needed rows. Both also change the system under test. A metadata filter uses the table keys before search. A country-level chunk can put a full year span in one hit, so an average may no longer test `top_k`. These fixes belong in limits or future work. They are not results from the finished grid.

## 4. Had the rows, still said I don't know

Count: **5**

The needed rows were in the context. The gold number was written there. The model still refused.

**Example.** What was Burkina Faso's warming from nitrous oxide in 2010?  
Dataset: `co2`. Search: `dense`. Storage: `A`. Run: `a_dense`, question `q0034`.  
The Burkina Faso 2010 row was found. The chunk shows `0.00012112103`. The model said `I don't know`.

**Conclusion for this item.** Search found `Burkina Faso|2010` at rank 1. The raw row contains the gold value `0.00012112103` in the last column, `temperature_change_from_n2o`. The model still said `I don't know`. There is no thought trace, so the exact reason for the refusal is not recorded. Several cues in the chunk could have led a small model to refuse. The asked phrase is “warming from nitrous oxide,” but the raw header uses `temperature_change_from_n2o`. The value is a small scientific number. The same row also has four zeros. Extra Burkina Faso years were also in the context. On this question, `a_dense` and `a_hybrid` refused, while `a_bm25` and `a_hybrid_rerank` quoted `0.00012112103`. Every storage B run quoted the same value, and the sentence chunk names the field in words: “its warming from nitrous oxide was 0.00012112103 degrees Celsius.” Storage B wording helped this item. A stronger search method helped only in part: hybrid + rerank recovered the lookup on storage A, while dense and hybrid did not. The same over-refusal appears in the other sample lookups. Luxembourg 2018 (`q0028`) was refused on `b_hybrid` even though the sentence row held `0.16448894`. Prototypical networks (`q0307`) was refused on `a_bm25_ai_models` even though citations `9877` were present, beside blank parameter and compute cells. For this cause, retrieval succeeded and the model still chose the safe refusal.

## 5. Average needs more rows than search returns

Count: **4**

A country-year average needs 8 to 12 years. Search returns only 5 rows. The full span cannot fit, so the model refused.

**Example.** What was the average cement CO2 per person of Myanmar from 2018 to 2025?  
Dataset: `co2`. Search: `bm25`. Storage: `A`. Run: `a_bm25`, question `q0131`.  
That needs 8 Myanmar years. Search cannot return all 8. The model said `I don't know`.

**Conclusion for this item.** The gold mean needs every Myanmar row from 2018 through 2025: 8 rows. Search returns only `top_k` 5 chunks, and one chunk is one year. Even a perfect top 5 cannot hold 8 years. On `a_bm25`, the five hits were `Myanmar|2025`, `Saint Vincent and the Grenadines|2025`, `Democratic Republic of Congo|2025`, `Myanmar|2018`, and `Saint Vincent and the Grenadines|2018`. Six needed Myanmar years were missing. The model followed the prompt and said `I don't know`. The main reason is structural: the chunk rule plus `top_k` 5 cannot cover an 8-to-12-year average. Search method and storage did not repair this item. Every storage A and storage B run refused, including dense, hybrid, and hybrid + rerank. Some of those runs found more Myanmar years, such as `a_dense` and `b_hybrid_rerank`, but still fewer than 8. On CO₂ and energy, every storage A/B RAG setup has aggregate accuracy 0 and aggregate recall@k 0 in `results/grid_metrics.csv`. Under the current setup, retrieve-then-read RAG cannot gather the rows a country-year average needs.

**Research conclusion.** With one row per chunk and `top_k` 5, retrieve-then-read RAG cannot return the 8 to 12 year rows a country-year average needs. This is a capacity limit of the current setup: the span is longer than the shortlist, so recall@k stays 0 even when search finds the right country. The finished grid supports the study hypothesis that every RAG setup fails on questions that need many rows. The claim is bounded to this retrieve-then-read design. It is a limit of one-row chunks and `top_k` 5, and it leaves room for a later system that can return the full span.

**Assumed fixes, not run in this grid.** Three later changes could make the year span available. First, raise `top_k` above the longest span, such as 12 or more. Second, apply a metadata filter from the country and year range named in the question, then return every matching row. Third, store many years for the same country in one chunk. A table query that computes the average in pandas is also outside this retrieve-then-read comparison. Each change can make the needed rows available. Each also changes the system under test. A larger `top_k` still asks search to rank many similar year rows. A metadata filter uses the table keys before search. A country-level chunk can put the full span in one hit, so an average may no longer test `top_k`. These fixes belong in limits or future work. They are not results from the finished grid.

## 6. Storage C: no numbers were stored

Count: **4**

Storage C stores only a short dataset note. There are no cell values. The model said `I don't know`. That is scored wrong, because the gold answer is a real number. The model did not invent a number.

**Example.** What was Hungary's flaring CO2 per person in 2003?  
Dataset: `co2`. Search: `bm25`. Storage: `C`. Run: `c_bm25`, question `q0001`.  
The retrieved text said the dataset stores no cell values. The model said `I don't know`.

**Research conclusion.** Storage C stores column names and no cell values, so an answerable question cannot be solved from the retrieved text. The gold value is absent, and the prompt tells the model to use only the context. A refusal on this Hungary lookup is therefore expected. The same miss is scored wrong, because the gold answer is a real number. Storage C is the control for made-up numbers: if the model guessed a figure from memory, that guess would count as invented. On this grid, `gpt-4o-mini` refused instead. Every storage C run on CO₂, energy, and AI models has made-up rate 0 and refusal rate 1. Lookup, compare, trend, and aggregate accuracy are all 0. Overall C accuracy equals the unanswerable share only. Search method does not change C, because each dataset has one metadata chunk. Guessing without table values appears on the no-retrieval baseline, where a hard compare can be answered wrong from memory. These four sample items are scored misses, and they also show the control working as designed.

## 7. No search: guessed with no rows

Count: **4**

The model got no table rows. It still named a country, a model, or a direction. The guess was wrong.

**Example.** Which country had the higher land-use change CO2 per person in 2012, Andorra or Estonia?  
Dataset: `co2`. Search: `none`. Storage: `none`. Run: `baseline_no_retrieval`, question `q0077`.  
No rows were given. The gold answer is Andorra. The model said Estonia.

**Research conclusion.** The no-retrieval baseline measures what `gpt-4o-mini` already remembers. No table rows are given, and the baseline prompt tells the model to use its own knowledge. A compare or trend still asks for a country, a model, or a direction, so the model can answer from memory or a prior. On this Andorra and Estonia item, it named Estonia. The gold answer is Andorra. A country name is scored as a wrong guess. It is not counted as a made-up number. The same pattern appears on the Finland nitrous-oxide trend (`q0111`), the Poland and Hungary energy compare (`q0222`), and the AFM-server and U-PaLM compute compare (`q0323`). On the finished grid, no-retrieval lookup accuracy is 0 on CO₂, energy, and AI models. Compare accuracy is 0.50 on CO₂, 0.625 on energy, and 0.65 on AI models. Those scores show that some two-way questions can be answered with no rows, and some are guessed wrong. Lookup gains on storage A and B therefore come from retrieved row text. A correct RAG compare still needs to be read against this baseline, because the same model can pick a country with no table. On this Andorra item, every storage A and B run also answered Estonia after both needed rows were retrieved.

## 8. No search: refused with no rows

Count: **3**

The model got no table rows. On a lookup or average, it said `I don't know`. It did not invent a number.

**Example.** What was Hungary's flaring CO2 per person in 2003?  
Dataset: `co2`. Search: `none`. Storage: `none`. Run: `baseline_no_retrieval`, question `q0001`.  
No rows were given. The model said `I don't know`.

**Research conclusion.** The no-retrieval baseline gives no table rows, while the question still asks for a real CSV value. Hungary's flaring CO2 per person in 2003 is `0.014465767`. That figure is an obscure lookup, chosen so the model cannot answer from memory. A lookup needs one exact number, so a guess is likely to be wrong. On this item, `gpt-4o-mini` said `I don't know`. Made-up stays false. The same refusal appears on Austria gas production per person in 2022 and on the Myanmar 2018–2025 average. On the finished grid, no-retrieval lookup accuracy is 0 on CO₂, energy, and AI models. When search ran, `a_bm25` found `Hungary|2003` and quoted the gold value. These three sample refusals show a memory miss with no rows. There is no thought trace, so “too hard to guess” is the likely reason, backed by the 0 lookup score.

## 9. Scorer could not read the answer form

Count: **2**

The model was close to the gold answer. The scorer still marked it wrong, because of the written form.

**Example.** What was the parameter count of CodeT5-base?  
Dataset: `ai_models`. Search: `none`. Storage: `none`. Run: `baseline_no_retrieval_ai_models`, question `q0291`.  
The gold answer is `220000000`. The model said `220 million`. The scorer reads the first number, `220`, so it marks the answer wrong.

The other case: gold is `down`, and the model wrote `Down.` The extra period makes the exact match fail.  
Dataset: `energy`. Search: `none`. Storage: `none`. Run: `baseline_no_retrieval_energy`, question `q0237`.

**Note for the final research report.** These two items are evaluation mistakes. Both runs had no table rows, so the model answered from memory. The meaning of each answer matches the gold value: `220 million` is `220000000`, and `Down.` is `down`. The checker in `src/rag/13_evaluate.py` marked them wrong because it reads the first number only, and because trend matching keeps a trailing period. The official files in `results/` still record these two as wrong, because the grid was scored as-is. The final research report will leave these two scoring-form misses out of the RAG and model-error findings. They are a limit of the answer checker. They are not evidence that retrieve-then-read RAG failed, or that the model guessed the wrong value.

## 10. Used a similar wrong row

Count: **1**

The needed model was missing. A nearby name was in the results. The model used that nearby name.

**Example.** Between XLM and MetaMimic, which one has the larger citation count?  
Dataset: `ai_models`. Search: `dense`. Storage: `A`. Run: `a_dense_ai_models`, question `q0330`.  
`XLM` was not found. `XLM-RoBERTa` was found. The model answered `XLM-RoBERTa`.

**Research conclusion.** When the true row is missing and a similar row is still in the top 5, retrieve-then-read RAG can fail in two steps. On this item, dense search missed `XLM` and still returned `XLM-RoBERTa`. `MetaMimic` was present, with citations `26`. The prompt told the model to say `I don't know` if a needed row was missing. The model named `XLM-RoBERTa` instead. That name was written in the retrieved chunks, and it sat outside the two asked models. Gold is `XLM`. The scored label is `ungrounded`. Made-up stays false, because the answer is a model name. There is no thought trace, so treating the nearby name as the asked model is the likely reading error. This miss is specific to `a_dense_ai_models`. Every other storage A and B run found both `XLM` and `MetaMimic` and answered `XLM`. Storage C and the no-retrieval baseline said `I don't know`. Retrieval can place a similar wrong row in the context. The final wrong answer also needs the model to use that nearby row.

## Conclusion

This sample supports a bounded reading of retrieve-then-read RAG on these tables. Finding a row is often not enough. The model still has to read the asked cell, compare two values, or refuse when a needed row is missing. The current chunk rule also limits questions that need many rows.

1. **Lookup can fail after search succeeds.** On Serbia carbon intensity, every storage A run copied the last cell. Every storage B run quoted the asked value. On Burkina Faso nitrous-oxide warming, the gold number was in the context, and the model still said `I don't know`. Storage B wording helped both items. A stronger search method helped the refusal only in part. Claude Opus 5.5 answered the Serbia item correctly with the same raw-row context. That extra check is outside `results/`.
2. **Compare and trend can fail with both rows present.** On Costa Rica warming, every storage A run answered `down`, including hybrid + rerank. Storage B helped that item on dense and hybrid + rerank, and `b_bm25` still failed. The China land-use trend stayed wrong on `b_hybrid_rerank`. Finding the two rows does not finish the question.
3. **Search can miss a needed row.** With one row per chunk, `top_k` 5, and no metadata filter, a compare can lose the second country. On Sri Lanka and Thailand, every storage A and B run missed Thailand 2005, and the model refused. On XLM and MetaMimic, dense search missed `XLM` and returned the nearby name `XLM-RoBERTa`. The model then used that nearby name. Retrieval coverage and the model's use of a similar row are two separate steps.
4. **An average needs more rows than search returns.** A country-year mean needs 8 to 12 years. One chunk is one year, and search returns 5 rows. On CO₂ and energy, every storage A/B RAG setup has aggregate accuracy 0 and aggregate recall@k 0. This is a capacity limit of the current setup. Raising `top_k`, filtering by country and year, or storing many years in one chunk could make the span available. Those changes were not run in this grid.
5. **Storage C and the no-retrieval baseline separate memory from retrieved rows.** Storage C stores no cell values. Every C run refused, and made-up rate is 0. Those scored misses show the control working as designed. With no rows, lookup accuracy is 0 on all three datasets, and the model often refused an obscure number. A compare or trend can still be guessed from memory, sometimes wrong. Lookup gains on storage A and B therefore come from retrieved row text.

Two sample items, `220 million` and `Down.`, are scoring-form misses. The meaning matched the gold value. The final research report will leave those two out of the RAG and model-error findings. Official scores in `results/` still count them as wrong, because the grid was scored as-is.

This file is a teaching sample. Grid-wide scores still come from `results/grid_metrics.csv`.
