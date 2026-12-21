# RAG over statistical data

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
