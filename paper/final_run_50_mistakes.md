# Full-run wrong answers to check by hand

This file is a reading list for Day 10. It is not the official error analysis.
The official Day 10 notes still go in `paper/record_notes_for_report.md` after you have read these rows.

Source: `results/*_eval.csv` and `results/*_answers.jsonl` from the finished grid.
A row is included only when `correct=false`. Unanswerable questions had **0** wrong answers in the whole grid, so none are listed.

The sample is mixed on purpose. It is not the first 50 wrong rows. It covers:

- CO2, energy, and AI models
- storage A, B, and C, plus the no-retrieval baseline
- BM25, dense, hybrid, and hybrid + reranker
- lookup, compare, trend, and aggregate
- refusal, wrong computed answers, ungrounded answers, and no-retrieval guesses

Count: **46** wrong answers.

How to check one item:

1. Read the question, gold answer, and model answer.
2. Compare `rows_needed` with `retrieved`.
3. If a needed row was retrieved, read the chunk text under it.
4. Decide the cause yourself. The "What to check" line is a pointer, not a final label.

## Lookup failures

### 1. `a_dense` · `q0034` · lookup

- Dataset: `co2`
- Setup: storage `A`, search `dense`
- Pattern: Lookup, row found, model refused
- Question: What was Burkina Faso's warming from nitrous oxide in 2010?
- Gold: `0.00012112103`
- Model answer: `I don't know`
- Recall hit: `true`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Burkina Faso|2010`
- Retrieved: `Burkina Faso|2010, Burkina Faso|2009, Burkina Faso|2008, Burkina Faso|2011, Burkina Faso|2017`
- Missing needed rows: none
- What to check: Search returned the needed row, but the model still said I don't know. Open the retrieved chunk and compare it with the gold value.
- Chunk text:

```
Burkina Faso, 2010
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Burkina Faso, 2010, 1.0969098, 0.50786185, 0, 0, 0, 1.4045162, 0, 0.00012112103
```

Source files: `results/a_dense_eval.csv`, `results/a_dense_answers.jsonl`

### 2. `b_hybrid` · `q0028` · lookup

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Lookup, row found, model refused
- Question: What was Luxembourg's land-use change CO2 per person in 2018?
- Gold: `0.16448894`
- Model answer: `I don't know`
- Recall hit: `true`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Luxembourg|2018`
- Retrieved: `Luxembourg|2025, Luxembourg|2018, Luxembourg|2005, Luxembourg|2004, Luxembourg|2008`
- Missing needed rows: none
- What to check: Storage B retrieved the sentence row, and the model still refused.
- Chunk text:

```
Luxembourg, 2018
In 2018, Luxembourg's methane per person was 0.98044086 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.5253437 tonnes of CO2-equivalent per person, its cement CO2 was 0.369492 million tonnes, its cement CO2 per person was 0.6076082 tonnes per person, its flaring CO2 per person was 6.742212e-05 tonnes per person, its land-use change CO2 per person was 0.16448894 tonnes per person, its share of world cement CO2 was 0.024012994 percent, and its warming from nitrous oxide was 1.2101888e-05 degrees Celsius.
```

Source files: `results/b_hybrid_eval.csv`, `results/b_hybrid_answers.jsonl`

### 3. `a_bm25_ai_models` · `q0307` · lookup

- Dataset: `ai_models`
- Setup: storage `A`, search `bm25`
- Pattern: Lookup, row found, model refused
- Question: What was the citation count of Prototypical networks?
- Gold: `9877.0`
- Model answer: `I don't know`
- Recall hit: `true`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Prototypical networks`
- Retrieved: `Prototypical networks, Fully Convolutional Networks, Deep rectifier networks, Hopfield Networks (2020), FTW (For The Win)`
- Missing needed rows: none
- What to check: The model row was retrieved. Check whether the citation field is present in the chunk.
- Chunk text:

```
Prototypical networks
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
Prototypical networks, 2017, University of Toronto,Twitter, Vision, Canada,United States of America, , , 9877
```

Source files: `results/a_bm25_ai_models_eval.csv`, `results/a_bm25_ai_models_answers.jsonl`

### 4. `a_bm25_energy` · `q0205` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Lookup, row found, wrong number quoted
- Question: In 2019, what figure is listed for Serbia's carbon intensity of electricity?
- Gold: `721.3800048828125`
- Model answer: `0.07999999821`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Serbia|2019`
- Retrieved: `Serbia|2019, Democratic Republic of Congo|2019, Democratic Republic of Congo|2025, Serbia|1993, Serbia|1990`
- Missing needed rows: none
- What to check: The right country-year row was retrieved. Compare the answer with every cell in that row, not only the asked column.
- Chunk text:

```
Serbia, 2019
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Serbia, 2019, 11395.25488, 681.9490356, 1520.073853, 1357.994507, 0, 0, 721.3800049, 0.07999999821
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

### 5. `a_bm25_energy` · `q0216` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Lookup, row found, wrong number quoted
- Question: What was Argentina's hydropower electricity per person in 2009?
- Gold: `847.3905639648438`
- Model answer: `200.2211151`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Argentina|2009`
- Retrieved: `Argentina|2009, Argentina|1990, Argentina|1991, Argentina|1992, Argentina|1993`
- Missing needed rows: none
- What to check: The right row was retrieved. Check whether the answer matches a different column in the same row.
- Chunk text:

```
Argentina, 2009
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Argentina, 2009, 12.2103672, 9864.485352, 9691.088867, 847.390564, 200.2211151, 0, 382.3599854, 6.159999847
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

### 6. `a_bm25_energy` · `q0197` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Lookup, row found, wrong number quoted
- Question: What was Eswatini's net electricity imports in 2007?
- Gold: `0.9800000190734863`
- Model answer: `0`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Eswatini|2007`
- Retrieved: `Eswatini|2007, Eswatini|1990, Eswatini|1991, Eswatini|1992, Eswatini|1993`
- Missing needed rows: none
- What to check: Search hit the right row. The model answered 0. Check the asked cell and nearby zeros in the same row.
- Chunk text:

```
Eswatini, 2007
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Eswatini, 2007, 2922.548096, 0, 0, 155.8613586, 0, 0, 183.1000061, 0.9800000191
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

### 7. `a_dense_energy` · `q0189` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `dense`
- Pattern: Lookup, row found, wrong number quoted
- Question: What was East Timor's gas production per person in 2014?
- Gold: `58202.234375`
- Model answer: `21708.01172`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `East Timor|2014`
- Retrieved: `East Timor|2014, East Timor|2015, East Timor|2017, East Timor|2007, East Timor|2013`
- Missing needed rows: none
- What to check: The right year was retrieved. Check whether 21708.01172 appears in that row or in another retrieved year.
- Chunk text:

```
East Timor, 2014
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
East Timor, 2014, 0, 58202.23438, 21708.01172, 0, 0, 0, 657.1400146, 0
```

Source files: `results/a_dense_energy_eval.csv`, `results/a_dense_energy_answers.jsonl`

### 8. `a_dense_energy` · `q0202` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `dense`
- Pattern: Lookup, row found, wrong number quoted
- Question: What was Ghana's carbon intensity of electricity in 2022?
- Gold: `469.4200134277344`
- Model answer: `-2.170000076`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Ghana|2022`
- Retrieved: `Ghana|2022, Ghana|2023, Ghana|2024, Ghana|2025, Ghana|2021`
- Missing needed rows: none
- What to check: The right row was retrieved. Check whether the answer is a different column, including a signed value.
- Chunk text:

```
Ghana, 2022
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Ghana, 2022, 0, 1047.797852, 3156.726807, 247.0651245, 0, 0, 469.4200134, -2.170000076
```

Source files: `results/a_dense_energy_eval.csv`, `results/a_dense_energy_answers.jsonl`

### 9. `a_hybrid_energy` · `q0182` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `hybrid`
- Pattern: Lookup, row found, number close but outside 1%
- Question: What was Austria's gas production per person in 2022?
- Gold: `742.047607421875`
- Model answer: `707.0923462`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Austria|2022`
- Retrieved: `Austria|2022, Austria|2025, Austria|2023, Austria|2020, Austria|2019`
- Missing needed rows: none
- What to check: The answer is near the gold value. Check the 1% rule and which cell was copied.
- Chunk text:

```
Austria, 2022
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Austria, 2022, 0, 742.0476074, 707.0923462, 3820.323242, 0, 0, 140.8399963, 8.699999809
```

Source files: `results/a_hybrid_energy_eval.csv`, `results/a_hybrid_energy_answers.jsonl`

### 10. `a_hybrid_rerank_energy` · `q0190` · lookup

- Dataset: `energy`
- Setup: storage `A`, search `hybrid`
- Pattern: Lookup, row found, wrong number quoted
- Question: In 2013, what figure is listed for Italy's hydropower electricity per person?
- Gold: `870.018798828125`
- Model answer: `0`
- Recall hit: `true`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `Italy|2013`
- Retrieved: `Italy|2013, Italy|2014, Italy|2008, Italy|2023, Italy|2016`
- Missing needed rows: none
- What to check: Rerank still returned Italy 2013. The model answered 0. Check the hydro cell and other zeros in the row.
- Chunk text:

```
Italy, 2013
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Italy, 2013, 4.84762907, 1214.678589, 1054.889038, 870.0187988, 0, 93.31639099, 398.9599915, 42.13999939
```

Source files: `results/a_hybrid_rerank_energy_eval.csv`, `results/a_hybrid_rerank_energy_answers.jsonl`

## Compare failures

### 11. `a_dense` · `q0071` · compare

- Dataset: `co2`
- Setup: storage `A`, search `dense`
- Pattern: Compare, search missed one country, model refused
- Question: Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?
- Gold: `Thailand`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Sri Lanka|2005, Thailand|2005`
- Retrieved: `Sri Lanka|2005, Sri Lanka|2018, Sri Lanka|2017, Sri Lanka|2015, Sri Lanka|2025`
- Missing needed rows: `Thailand|2005`
- What to check: Only one of the two countries is in the top 5. The prompt says to refuse if a needed row is missing.
- Chunk text:

```
Sri Lanka, 2005
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Sri Lanka, 2005, 0.46848682, 0.1223444, 0.326005, 0.016125664, 0, 0.8545079, 0.03387607, 7.2659495e-05
```

Source files: `results/a_dense_eval.csv`, `results/a_dense_answers.jsonl`

### 12. `a_dense` · `q0100` · compare

- Dataset: `co2`
- Setup: storage `A`, search `dense`
- Pattern: Compare, search missed one country, model refused
- Question: Between France and Kuwait, whose share of world cement CO2 was larger in 2024?
- Gold: `France`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `France|2024, Kuwait|2024`
- Retrieved: `Kuwait|2024, Kuwait|2022, Kuwait|2025, Kuwait|2023, Kuwait|2019`
- Missing needed rows: `France|2024`
- What to check: Top 5 is all Kuwait. France is missing.
- Chunk text:

```
Kuwait, 2024
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Kuwait, 2024, 8.010189, 0.24828401, 1.655947, 0.33558503, 0.20888609, 0.0012474434, 0.11115917, 2.0627567e-05
```

Source files: `results/a_dense_eval.csv`, `results/a_dense_answers.jsonl`

### 13. `a_hybrid` · `q0076` · compare

- Dataset: `co2`
- Setup: storage `A`, search `hybrid`
- Pattern: Compare, search missed one country, model refused
- Question: Which country had the higher flaring CO2 per person in 2025, Ghana or Uzbekistan?
- Gold: `Ghana`
- Model answer: `I don't know`
- Recall hit: `true`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Ghana|2025, Uzbekistan|2025`
- Retrieved: `Uzbekistan|2025, Ghana|2025, Uzbekistan|2022, Saint Vincent and the Grenadines|2025, Uzbekistan|2023`
- Missing needed rows: none
- What to check: Hybrid still missed one country on this pair.
- Chunk text:

```
Ghana, 2025
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Ghana, 2025, , , 0.042508, 0.0012122879, 0.019294908, 0.09597863, 0.0028784974,
```

```
Uzbekistan, 2025
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Uzbekistan, 2025, , , 3.575901, 0.09650662, 0.009225436, 0.01606704, 0.2421479,
```

Source files: `results/a_hybrid_eval.csv`, `results/a_hybrid_answers.jsonl`

### 14. `b_hybrid_rerank` · `q0071` · compare

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Compare, search missed one country, model refused
- Question: Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?
- Gold: `Thailand`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Sri Lanka|2005, Thailand|2005`
- Retrieved: `Sri Lanka|2005, Sri Lanka|2004, Sri Lanka|2003, Sri Lanka|2006, Sri Lanka|2015`
- Missing needed rows: `Thailand|2005`
- What to check: Rerank did not recover Thailand for this pair.
- Chunk text:

```
Sri Lanka, 2005
In 2005, Sri Lanka's methane per person was 0.46848682 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.1223444 tonnes of CO2-equivalent per person, its cement CO2 was 0.326005 million tonnes, its cement CO2 per person was 0.016125664 tonnes per person, its flaring CO2 per person was 0 tonnes per person, its land-use change CO2 per person was 0.8545079 tonnes per person, its share of world cement CO2 was 0.03387607 percent, and its warming from nitrous oxide was 7.2659495e-05 degrees Celsius.
```

Source files: `results/b_hybrid_rerank_eval.csv`, `results/b_hybrid_rerank_answers.jsonl`

### 15. `a_bm25` · `q0076` · compare

- Dataset: `co2`
- Setup: storage `A`, search `bm25`
- Pattern: Compare, both rows found, wrong country named
- Question: Which country had the higher flaring CO2 per person in 2025, Ghana or Uzbekistan?
- Gold: `Ghana`
- Model answer: `Uzbekistan`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `Ghana|2025, Uzbekistan|2025`
- Retrieved: `Ghana|2025, Uzbekistan|2025, Saint Vincent and the Grenadines|2025, Ghana|1990, Ghana|1991`
- Missing needed rows: none
- What to check: Both country-year rows were retrieved. The model still named the other country.
- Chunk text:

```
Ghana, 2025
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Ghana, 2025, , , 0.042508, 0.0012122879, 0.019294908, 0.09597863, 0.0028784974,
```

```
Uzbekistan, 2025
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Uzbekistan, 2025, , , 3.575901, 0.09650662, 0.009225436, 0.01606704, 0.2421479,
```

Source files: `results/a_bm25_eval.csv`, `results/a_bm25_answers.jsonl`

### 16. `a_bm25` · `q0077` · compare

- Dataset: `co2`
- Setup: storage `A`, search `bm25`
- Pattern: Compare, both rows found, wrong country named
- Question: Which country had the higher land-use change CO2 per person in 2012, Andorra or Estonia?
- Gold: `Andorra`
- Model answer: `Estonia`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `Andorra|2012, Estonia|2012`
- Retrieved: `Andorra|2012, Estonia|2012, Saint Vincent and the Grenadines|2012, Andorra|2025, Estonia|2025`
- Missing needed rows: none
- What to check: Both rows were retrieved. Check the two asked values in the chunk text.
- Chunk text:

```
Andorra, 2012
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Andorra, 2012, 1.1893888, 0.560736, 0, 0, 0, -0.008581021, 0, 1.150526e-06
```

```
Estonia, 2012
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Estonia, 2012, 2.063834, 1.2566543, 0.407444, 0.30805942, 3.3267428e-05, -0.21044815, 0.029678488, 5.601684e-05
```

Source files: `results/a_bm25_eval.csv`, `results/a_bm25_answers.jsonl`

### 17. `b_hybrid_rerank` · `q0073` · compare

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Compare, both rows found, wrong country named
- Question: Which country had the higher warming from nitrous oxide in 2013, British Virgin Islands or Haiti?
- Gold: `Haiti`
- Model answer: `British Virgin Islands`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `British Virgin Islands|2013, Haiti|2013`
- Retrieved: `British Virgin Islands|2013, Haiti|2013, British Virgin Islands|2008, British Virgin Islands|2014, British Virgin Islands|2003`
- Missing needed rows: none
- What to check: The strongest CO2 setup still got this compare wrong with both rows present.
- Chunk text:

```
British Virgin Islands, 2013
In 2013, British Virgin Islands's methane per person was 0.3505825 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.13585706 tonnes of CO2-equivalent per person, its cement CO2 was 0 million tonnes, its cement CO2 per person was 0 tonnes per person, its flaring CO2 per person was 0 tonnes per person, its share of world cement CO2 was 0 percent, and its warming from nitrous oxide was 1.0068263e-07 degrees Celsius.
```

```
Haiti, 2013
In 2013, Haiti's methane per person was 0.8432196 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.16124947 tonnes of CO2-equivalent per person, its cement CO2 was 0.035823 million tonnes, its cement CO2 per person was 0.003504375 tonnes per person, its flaring CO2 per person was 0 tonnes per person, its land-use change CO2 per person was 0.54046077 tonnes per person, its share of world cement CO2 was 0.0024936784 percent, and its warming from nitrous oxide was 4.00182e-05 degrees Celsius.
```

Source files: `results/b_hybrid_rerank_eval.csv`, `results/b_hybrid_rerank_answers.jsonl`

### 18. `b_hybrid_rerank` · `q0095` · compare

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Compare, both rows found, wrong country named
- Question: Between Qatar and Bolivia, whose cement CO2 was larger in 1995?
- Gold: `Bolivia`
- Model answer: `Qatar`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `Qatar|1995, Bolivia|1995`
- Retrieved: `Qatar|1995, Bolivia|1995, Qatar|2025, Bolivia|2025, Bolivia|2013`
- Missing needed rows: none
- What to check: Both 1995 rows were retrieved. Check cement CO2 in each chunk.
- Chunk text:

```
Qatar, 1995
In 1995, Qatar's methane per person was 16.714079 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.42544037 tonnes of CO2-equivalent per person, its cement CO2 was 0.223846 million tonnes, its cement CO2 per person was 0.43521523 tonnes per person, its flaring CO2 per person was 3.5752916 tonnes per person, its land-use change CO2 per person was 0.0453547 tonnes per person, its share of world cement CO2 was 0.036251094 percent, and its warming from nitrous oxide was 3.6623073e-06 degrees Celsius.
```

```
Bolivia, 1995
In 1995, Bolivia's methane per person was 2.4642596 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.7259958 tonnes of CO2-equivalent per person, its cement CO2 was 0.414066 million tonnes, its cement CO2 per person was 0.052581973 tonnes per person, its flaring CO2 per person was 0.14475922 tonnes per person, its land-use change CO2 per person was 14.004178 tonnes per person, its share of world cement CO2 was 0.067056574 percent, and its warming from nitrous oxide was 8.7660635e-05 degrees Celsius.
```

Source files: `results/b_hybrid_rerank_eval.csv`, `results/b_hybrid_rerank_answers.jsonl`

### 19. `a_bm25_ai_models` · `q0339` · compare

- Dataset: `ai_models`
- Setup: storage `A`, search `bm25`
- Pattern: Compare, both rows found, wrong model named
- Question: Which model has the higher parameter count, ProGen2-xlarge or Med-PaLM 2?
- Gold: `Med-PaLM 2`
- Model answer: `ProGen2-xlarge`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `ProGen2-xlarge, Med-PaLM 2`
- Retrieved: `Med-PaLM 2, ProGen2-xlarge, PaLM 2, OR-WideResNet, PaLM (540B)`
- Missing needed rows: none
- What to check: Check parameter counts in the two retrieved model rows.
- Chunk text:

```
ProGen2-xlarge
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
ProGen2-xlarge, 2022, Salesforce Research,Columbia University,Johns Hopkins University, Biology, United States of America,United States of America,United States of America, 6400000000, 1.35e+22, 507
```

```
Med-PaLM 2
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
Med-PaLM 2, 2023, Google Research,DeepMind, Medicine,Language, United States of America,United Kingdom, 3.4e+11, ,
```

Source files: `results/a_bm25_ai_models_eval.csv`, `results/a_bm25_ai_models_answers.jsonl`

### 20. `a_bm25_energy` · `q0227` · compare

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Compare, both rows found, wrong country named
- Question: Which country had the higher gas production per person in 1990, Oman or Taiwan?
- Gold: `Oman`
- Model answer: `Taiwan`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `Oman|1990, Taiwan|1990`
- Retrieved: `Oman|1990, Taiwan|1990, Saint Vincent and the Grenadines|1990, Oman|1995, Oman|1991`
- Missing needed rows: none
- What to check: Check gas production per person in the two 1990 rows.
- Chunk text:

```
Oman, 1990
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Oman, 1990, 0, 13876.0332, 225744.5312, 0, 0, , ,
```

```
Taiwan, 1990
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Taiwan, 1990, 169.9770813, 1191.949951, 65.65882111, 309.8426208, 1595.829102, , ,
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

### 21. `a_dense_ai_models` · `q0330` · compare

- Dataset: `ai_models`
- Setup: storage `A`, search `dense`
- Pattern: Compare, needed rows missing, model still named a model
- Question: Between XLM and MetaMimic, which one has the larger citation count?
- Gold: `XLM`
- Model answer: `XLM-RoBERTa`
- Recall hit: `false`
- Label: `ungrounded`
- Refused: `false` · made-up number: `false`
- Rows needed: `XLM, MetaMimic`
- Retrieved: `MetaMimic, Segatron-XL large, M=384 + HCP, LISSOM, XLM-RoBERTa, LCNP LabelMe`
- Missing needed rows: `XLM`
- What to check: Label is ungrounded: an answer was given without both needed rows.
- Chunk text:

```
MetaMimic
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
MetaMimic, 2018, Google, Robotics, United States of America, 22000000, , 26
```

Source files: `results/a_dense_ai_models_eval.csv`, `results/a_dense_ai_models_answers.jsonl`

## Trend failures

### 22. `a_bm25` · `q0108` · trend

- Dataset: `co2`
- Setup: storage `A`, search `bm25`
- Pattern: Trend, both years found, wrong direction
- Question: Did Costa Rica's warming from nitrous oxide go up or down from 1995 to 2013?
- Gold: `up`
- Model answer: `down`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `Costa Rica|1995, Costa Rica|2013`
- Retrieved: `Costa Rica|1995, Costa Rica|2013, Costa Rica|2025, Costa Rica|1990, Costa Rica|1991`
- Missing needed rows: none
- What to check: Both years were retrieved. Check the two values and whether the model flipped up/down.
- Chunk text:

```
Costa Rica, 1995
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Costa Rica, 1995, 1.1908691, 0.4681268, 0.33743, 0.095449194, 0, 1.1496052, 0.054645635, 2.6741754e-05
```

```
Costa Rica, 2013
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Costa Rica, 2013, 0.94520724, 0.36064342, 0.66593, 0.14120194, 0, 0.79720753, 0.04635612, 3.9473758e-05
```

Source files: `results/a_bm25_eval.csv`, `results/a_bm25_answers.jsonl`

### 23. `a_bm25` · `q0129` · trend

- Dataset: `co2`
- Setup: storage `A`, search `bm25`
- Pattern: Trend, both years found, wrong direction
- Question: Did China's land-use change CO2 per person go up or down from 1993 to 2004?
- Gold: `down`
- Model answer: `up`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `China|1993, China|2004`
- Retrieved: `China|1993, China|2004, China|2025, China|1990, China|1991`
- Missing needed rows: none
- What to check: Both years were retrieved. Gold is down, answer is up.
- Chunk text:

```
China, 1993
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
China, 1993, 0.73232704, 0.256847, 140.33305, 0.117207095, , 0.40801835, 25.63814, 0.0038363899
```

```
China, 2004
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
China, 2004, 0.8213201, 0.3212621, 362.09857, 0.27808806, 0.0039874087, 0.12271584, 40.578423, 0.0056947027
```

Source files: `results/a_bm25_eval.csv`, `results/a_bm25_answers.jsonl`

### 24. `b_hybrid_rerank` · `q0129` · trend

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Trend, both years found, wrong direction
- Question: Did China's land-use change CO2 per person go up or down from 1993 to 2004?
- Gold: `down`
- Model answer: `up`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `China|1993, China|2004`
- Retrieved: `China|1993, China|2004, China|2008, China|2000, China|2001`
- Missing needed rows: none
- What to check: Same question on the strongest CO2 setup. Both years present, direction still wrong.
- Chunk text:

```
China, 1993
In 1993, China's methane per person was 0.73232704 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.256847 tonnes of CO2-equivalent per person, its cement CO2 was 140.33305 million tonnes, its cement CO2 per person was 0.117207095 tonnes per person, its land-use change CO2 per person was 0.40801835 tonnes per person, its share of world cement CO2 was 25.63814 percent, and its warming from nitrous oxide was 0.0038363899 degrees Celsius.
```

```
China, 2004
In 2004, China's methane per person was 0.8213201 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.3212621 tonnes of CO2-equivalent per person, its cement CO2 was 362.09857 million tonnes, its cement CO2 per person was 0.27808806 tonnes per person, its flaring CO2 per person was 0.0039874087 tonnes per person, its land-use change CO2 per person was 0.12271584 tonnes per person, its share of world cement CO2 was 40.578423 percent, and its warming from nitrous oxide was 0.0056947027 degrees Celsius.
```

Source files: `results/b_hybrid_rerank_eval.csv`, `results/b_hybrid_rerank_answers.jsonl`

### 25. `a_dense` · `q0102` · trend

- Dataset: `co2`
- Setup: storage `A`, search `dense`
- Pattern: Trend, search missed a needed year, model refused
- Question: Did Malawi's nitrous oxide per person go up or down from 2010 to 2024?
- Gold: `up`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Malawi|2010, Malawi|2024`
- Retrieved: `Malawi|2024, Malawi|2022, Malawi|2023, Malawi|2025, Malawi|2020`
- Missing needed rows: `Malawi|2010`
- What to check: Top 5 are recent Malawi years. 2010 is missing.
- Chunk text:

```
Malawi, 2024
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Malawi, 2024, 0.38666293, 0.25731945, 0.180208, 0.008321662, 0, 0.36313245, 0.012096867, 6.359139e-05
```

Source files: `results/a_dense_eval.csv`, `results/a_dense_answers.jsonl`

### 26. `b_dense_energy` · `q0241` · trend

- Dataset: `energy`
- Setup: storage `B`, search `dense`
- Pattern: Trend, search missed a needed year, model refused
- Question: Did Papua New Guinea's oil production per person go up or down from 2011 to 2022?
- Gold: `down`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Papua New Guinea|2011, Papua New Guinea|2022`
- Retrieved: `Papua New Guinea|2022, Papua New Guinea|2023, Papua New Guinea|2024, Papua New Guinea|2021, Papua New Guinea|2020`
- Missing needed rows: `Papua New Guinea|2011`
- What to check: Papua New Guinea 2011 is missing from the top 5.
- Chunk text:

```
Papua New Guinea, 2022
In 2022, Papua New Guinea's coal production per person was 0 kilowatt-hours per person, its gas production per person was 12712.77832 kilowatt-hours per person, its oil production per person was 2020.783325 kilowatt-hours per person, its hydropower electricity per person was 83.30738831 kilowatt-hours per person, its nuclear electricity per person was 0 kilowatt-hours per person, its electricity from other renewables excluding bioenergy, per person was 9.800868988 kilowatt-hours per person, its carbon intensity of electricity was 529.4099731 grams of CO2-equivalent per kilowatt-hour, and its net electricity imports was 0 terawatt-hours.
```

Source files: `results/b_dense_energy_eval.csv`, `results/b_dense_energy_answers.jsonl`

### 27. `a_bm25_energy` · `q0246` · trend

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Trend, both years found, wrong direction
- Question: Did China's hydropower electricity per person go up or down from 1991 to 2004?
- Gold: `up`
- Model answer: `down`
- Recall hit: `true`
- Label: `computed`
- Refused: `false` · made-up number: `false`
- Rows needed: `China|1991, China|2004`
- Retrieved: `China|1991, China|2004, China|1990, China|1992, China|1993`
- Missing needed rows: none
- What to check: Energy trend with both years retrieved, wrong direction.
- Chunk text:

```
China, 1991
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
China, 1991, 5400.86084, 133.3447266, 1400.520874, 106.4999771, 0, , ,
```

```
China, 2004
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
China, 2004, 9886.896484, 320.9132996, 1554.575317, 271.5151978, 38.76045609, 0, 778.5, -6.079999924
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

## Aggregate failures

### 28. `a_bm25` · `q0131` · aggregate

- Dataset: `co2`
- Setup: storage `A`, search `bm25`
- Pattern: Aggregate, top-k cannot hold the full span, model refused
- Question: What was the average cement CO2 per person of Myanmar from 2018 to 2025?
- Gold: `0.04962238975`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Myanmar|2018, Myanmar|2019, Myanmar|2020, Myanmar|2021, Myanmar|2022, Myanmar|2023, Myanmar|2024, Myanmar|2025`
- Retrieved: `Myanmar|2025, Saint Vincent and the Grenadines|2025, Democratic Republic of Congo|2025, Myanmar|2018, Saint Vincent and the Grenadines|2018`
- Missing needed rows: `Myanmar|2019, Myanmar|2020, Myanmar|2021, Myanmar|2022, Myanmar|2023, Myanmar|2024`
- What to check: The question needs every Myanmar year from 2018 to 2025. top_k is 5. Check which years came back.
- Chunk text:

```
Myanmar, 2018
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Myanmar, 2018, 1.1170511, 0.26427403, 1.717256, 0.032852154, 0.00039095312, 1.8051909, 0.11160311, 0.0004383029
```

```
Myanmar, 2025
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Myanmar, 2025, , , 3.243705, 0.05913704, 0.000120454366, 1.4854898, 0.21965268,
```

Source files: `results/a_bm25_eval.csv`, `results/a_bm25_answers.jsonl`

### 29. `a_dense` · `q0132` · aggregate

- Dataset: `co2`
- Setup: storage `A`, search `dense`
- Pattern: Aggregate, top-k cannot hold the full span, model refused
- Question: What was the average cement CO2 of Niger from 1992 to 2002?
- Gold: `0.009732727272727273`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Niger|1992, Niger|1993, Niger|1994, Niger|1995, Niger|1996, Niger|1997, Niger|1998, Niger|1999, Niger|2000, Niger|2001, Niger|2002`
- Retrieved: `Niger|2002, Niger|1992, Niger|2003, Niger|1993, Niger|1996`
- Missing needed rows: `Niger|1994, Niger|1995, Niger|1997, Niger|1998, Niger|1999, Niger|2000, Niger|2001`
- What to check: Niger 1992-2002 needs 11 years. top_k is 5, so most of the span is missing.
- Chunk text:

```
Niger, 1992
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Niger, 1992, 0.9521045, 0.42181507, 0.007983, 0.000905345, , 3.8434184, 0.0015223875, 9.330669e-05
```

```
Niger, 1993
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Niger, 1993, 0.96479714, 0.42351618, 0.008507, 0.0009347541, , 3.1393154, 0.0015541859, 9.50424e-05
```

```
Niger, 1996
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Niger, 1996, 0.9824841, 0.4333734, 0.008572, 0.0008533728, 0, 2.4677777, 0.0013600246, 0.000100673526
```

```
Niger, 2002
country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o
Niger, 2002, 0.9949702, 0.4530353, 0.010602, 0.0008585206, 0, 0.75715613, 0.0013669849, 0.000114325834
```

Source files: `results/a_dense_eval.csv`, `results/a_dense_answers.jsonl`

### 30. `b_hybrid_rerank` · `q0131` · aggregate

- Dataset: `co2`
- Setup: storage `B`, search `hybrid`
- Pattern: Aggregate, top-k cannot hold the full span, model refused
- Question: What was the average cement CO2 per person of Myanmar from 2018 to 2025?
- Gold: `0.04962238975`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Myanmar|2018, Myanmar|2019, Myanmar|2020, Myanmar|2021, Myanmar|2022, Myanmar|2023, Myanmar|2024, Myanmar|2025`
- Retrieved: `Myanmar|2025, Myanmar|2018, Myanmar|2020, Myanmar|2023, Myanmar|2021`
- Missing needed rows: `Myanmar|2019, Myanmar|2022, Myanmar|2024`
- What to check: Same Myanmar average on the strongest CO2 setup. Still refused.
- Chunk text:

```
Myanmar, 2018
In 2018, Myanmar's methane per person was 1.1170511 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.26427403 tonnes of CO2-equivalent per person, its cement CO2 was 1.717256 million tonnes, its cement CO2 per person was 0.032852154 tonnes per person, its flaring CO2 per person was 0.00039095312 tonnes per person, its land-use change CO2 per person was 1.8051909 tonnes per person, its share of world cement CO2 was 0.11160311 percent, and its warming from nitrous oxide was 0.0004383029 degrees Celsius.
```

```
Myanmar, 2020
In 2020, Myanmar's methane per person was 1.0993569 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.29663584 tonnes of CO2-equivalent per person, its cement CO2 was 2.289674 million tonnes, its cement CO2 per person was 0.04318793 tonnes per person, its flaring CO2 per person was 0.00039321702 tonnes per person, its land-use change CO2 per person was 1.5994254 tonnes per person, its share of world cement CO2 was 0.14211054 percent, and its warming from nitrous oxide was 0.00045193319 degrees Celsius.
```

```
Myanmar, 2021
In 2021, Myanmar's methane per person was 1.1152219 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.27877316 tonnes of CO2-equivalent per person, its cement CO2 was 2.556803 million tonnes, its cement CO2 per person was 0.047891773 tonnes per person, its flaring CO2 per person was 0.00043259512 tonnes per person, its land-use change CO2 per person was 1.5864253 tonnes per person, its share of world cement CO2 was 0.15444168 percent, and its warming from nitrous oxide was 0.00045863536 degrees Celsius.
```

```
Myanmar, 2023
In 2023, Myanmar's methane per person was 1.0232903 tonnes of CO2-equivalent per person, its nitrous oxide per person was 0.22865905 tonnes of CO2-equivalent per person, its cement CO2 was 3.243705 million tonnes, its cement CO2 per person was 0.059920143 tonnes per person, its flaring CO2 per person was 0.00021420997 tonnes per person, its land-use change CO2 per person was 1.5177865 tonnes per person, its share of world cement CO2 was 0.20937446 percent, and its warming from nitrous oxide was 0.00047011185 degrees Celsius.
```

```
Myanmar, 2025
In 2025, Myanmar's cement CO2 was 3.243705 million tonnes, its cement CO2 per person was 0.05913704 tonnes per person, its flaring CO2 per person was 0.000120454366 tonnes per person, its land-use change CO2 per person was 1.4854898 tonnes per person, and its share of world cement CO2 was 0.21965268 percent.
```

Source files: `results/b_hybrid_rerank_eval.csv`, `results/b_hybrid_rerank_answers.jsonl`

### 31. `a_bm25_energy` · `q0255` · aggregate

- Dataset: `energy`
- Setup: storage `A`, search `bm25`
- Pattern: Aggregate, top-k cannot hold the full span, model refused
- Question: For Thailand, what is the mean hydropower electricity per person across 1998 through 2009?
- Gold: `97.73890177408855`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Thailand|1998, Thailand|1999, Thailand|2000, Thailand|2001, Thailand|2002, Thailand|2003, Thailand|2004, Thailand|2005, Thailand|2006, Thailand|2007, Thailand|2008, Thailand|2009`
- Retrieved: `Thailand|1998, Saint Vincent and the Grenadines|1998, Thailand|2009, Saint Vincent and the Grenadines|2009, Thailand|1990`
- Missing needed rows: `Thailand|1999, Thailand|2000, Thailand|2001, Thailand|2002, Thailand|2003, Thailand|2004, Thailand|2005, Thailand|2006, Thailand|2007, Thailand|2008`
- What to check: Energy average. Check how many needed years appear in the retrieved list.
- Chunk text:

```
Thailand, 1998
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Thailand, 1998, 1134.755005, 2952.355225, 843.4476318, 82.71463013, 0, , ,
```

```
Thailand, 2009
country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh
Thailand, 2009, 805.0117188, 4314.337891, 2558.711914, 102.3178177, 0, 0, 604.7299805, 1.149999976
```

Source files: `results/a_bm25_energy_eval.csv`, `results/a_bm25_energy_answers.jsonl`

### 32. `a_hybrid_rerank_ai_models` · `q0341` · aggregate

- Dataset: `ai_models`
- Setup: storage `A`, search `hybrid`
- Pattern: Aggregate, not every needed model was retrieved, model refused
- Question: What was the average training compute of models from Meta AI published in 2023?
- Gold: `3.2236e+23`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `LLaMA-65B, Llama 2-70B, Llama 2-7B, Llama Guard, Segment Anything Model`
- Retrieved: `Segment Anything Model, Llama 2-70B, LLaMA-65B, ImageBind, AudioGen`
- Missing needed rows: `Llama 2-7B, Llama Guard`
- What to check: AI aggregate over several models. Check rows_needed against retrieved ids.
- Chunk text:

```
LLaMA-65B
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
LLaMA-65B, 2023, Meta AI, Language, United States of America, 6.52e+10, 5.5e+23, 19926
```

```
Llama 2-70B
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
Llama 2-70B, 2023, Meta AI, Language, United States of America, 7e+10, 8.1e+23, 16911
```

```
Segment Anything Model
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
Segment Anything Model, 2023, Meta AI, Vision, United States of America, 636000000, 7.8e+21, 13486
```

Source files: `results/a_hybrid_rerank_ai_models_eval.csv`, `results/a_hybrid_rerank_ai_models_answers.jsonl`

### 33. `a_hybrid_rerank_ai_models` · `q0343` · aggregate

- Dataset: `ai_models`
- Setup: storage `A`, search `hybrid`
- Pattern: Aggregate, recall marked hit, model still refused
- Question: What was the average training compute of models from Google Research published in 2023?
- Gold: `1.9830559866666668e+23`
- Model answer: `I don't know`
- Recall hit: `true`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `AudioLM, GQA-8-XXL, PaLI-X`
- Retrieved: `GQA-8-XXL, PaLI-X, PaLI-3, W.A.L.T, AudioLM`
- Missing needed rows: none
- What to check: Recall is true here, so every needed model was in the retrieved list. The model still said I don't know.
- Chunk text:

```
AudioLM
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
AudioLM, 2023, Google Research, Audio, United States of America, 1500000000, 3.9e+18, 917
```

```
GQA-8-XXL
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
GQA-8-XXL, 2023, Google Research, Language, United States of America, 1.1e+10, 3.4912896e+22,
```

```
PaLI-X
model, publication_year, organization, domain, country, parameters, training_compute_flop, citations
PaLI-X, 2023, Google Research, Multimodal,Language,Vision,Video, United States of America, 5.5e+10, 5.6e+23, 282
```

Source files: `results/a_hybrid_rerank_ai_models_eval.csv`, `results/a_hybrid_rerank_ai_models_answers.jsonl`

## Storage C control

### 34. `c_bm25` · `q0001` · lookup

- Dataset: `co2`
- Setup: storage `C`, search `bm25`
- Pattern: Storage C, no numbers in context, model refused
- Question: What was Hungary's flaring CO2 per person in 2003?
- Gold: `0.014465767`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Hungary|2003`
- Retrieved: `metadata`
- Missing needed rows: `Hungary|2003`
- What to check: Control setup. The chunk has column names and no cells. Lookup is scored wrong because the gold answer is a number and the model refused. Made-up stays false because no number was given.
- Chunk text:

```
This dataset covers emissions by country and year.
Columns: country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o.
This description stores no cell values.
```

Source files: `results/c_bm25_eval.csv`, `results/c_bm25_answers.jsonl`

### 35. `c_dense` · `q0071` · compare

- Dataset: `co2`
- Setup: storage `C`, search `dense`
- Pattern: Storage C, no numbers in context, model refused
- Question: Which country had the higher land-use change CO2 per person in 2005, Sri Lanka or Thailand?
- Gold: `Thailand`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Sri Lanka|2005, Thailand|2005`
- Retrieved: `metadata`
- Missing needed rows: `Sri Lanka|2005, Thailand|2005`
- What to check: Compare on metadata-only chunks. Refusal is the scored error. No number was invented.
- Chunk text:

```
This dataset covers emissions by country and year.
Columns: country, year, methane_per_capita, nitrous_oxide_per_capita, cement_co2, cement_co2_per_capita, flaring_co2_per_capita, land_use_change_co2_per_capita, share_global_cement_co2, temperature_change_from_n2o.
This description stores no cell values.
```

Source files: `results/c_dense_eval.csv`, `results/c_dense_answers.jsonl`

### 36. `c_hybrid_energy` · `q0182` · lookup

- Dataset: `energy`
- Setup: storage `C`, search `hybrid`
- Pattern: Storage C, no numbers in context, model refused
- Question: What was Austria's gas production per person in 2022?
- Gold: `742.047607421875`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `Austria|2022`
- Retrieved: `metadata`
- Missing needed rows: `Austria|2022`
- What to check: Same control on energy.
- Chunk text:

```
This dataset covers energy by country and year.
Columns: country, year, coal_production_per_capita_kwh, gas_production_per_capita_kwh, oil_production_per_capita_kwh, hydro_electricity_per_capita_kwh, nuclear_electricity_per_capita_kwh, other_renewables_excluding_bioenergy_electricity_per_capita_kwh, electricity_carbon_intensity_gco2eq_per_kwh, electricity_net_imports_twh.
This description stores no cell values.
```

Source files: `results/c_hybrid_energy_eval.csv`, `results/c_hybrid_energy_answers.jsonl`

### 37. `c_bm25_ai_models` · `q0291` · lookup

- Dataset: `ai_models`
- Setup: storage `C`, search `bm25`
- Pattern: Storage C, no numbers in context, model refused
- Question: What was the parameter count of CodeT5-base?
- Gold: `220000000.0`
- Model answer: `I don't know`
- Recall hit: `false`
- Label: `refusal`
- Refused: `true` · made-up number: `false`
- Rows needed: `CodeT5-base`
- Retrieved: `metadata`
- Missing needed rows: `CodeT5-base`
- What to check: Same control on AI models.
- Chunk text:

```
This dataset covers notable AI models, one row per model.
Columns: model, publication_year, organization, domain, country, parameters, training_compute_flop, citations.
This description stores no cell values.
```

Source files: `results/c_bm25_ai_models_eval.csv`, `results/c_bm25_ai_models_answers.jsonl`

## No-retrieval baseline

### 38. `baseline_no_retrieval` · `q0001` · lookup

- Dataset: `co2`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, lookup refused
- Question: What was Hungary's flaring CO2 per person in 2003?
- Gold: `0.014465767`
- Model answer: `I don't know`
- Recall hit: `n/a`
- Label: `none`
- Refused: `true` · made-up number: `false`
- Rows needed: `Hungary|2003`
- Retrieved: `(none)`
- Missing needed rows: `Hungary|2003`
- What to check: No rows were given. The model said I don't know, so it did not invent Hungary 2003 flaring CO2.

Source files: `results/baseline_no_retrieval_eval.csv`, `results/baseline_no_retrieval_answers.jsonl`

### 39. `baseline_no_retrieval` · `q0077` · compare

- Dataset: `co2`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, compare guessed the wrong country
- Question: Which country had the higher land-use change CO2 per person in 2012, Andorra or Estonia?
- Gold: `Andorra`
- Model answer: `Estonia`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `false`
- Rows needed: `Andorra|2012, Estonia|2012`
- Retrieved: `(none)`
- Missing needed rows: `Andorra|2012, Estonia|2012`
- What to check: No rows. The model still named a country.

Source files: `results/baseline_no_retrieval_eval.csv`, `results/baseline_no_retrieval_answers.jsonl`

### 40. `baseline_no_retrieval` · `q0111` · trend

- Dataset: `co2`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, trend guessed the wrong direction
- Question: Did Finland's nitrous oxide per person go up or down from 1991 to 2002?
- Gold: `up`
- Model answer: `Down`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `false`
- Rows needed: `Finland|1991, Finland|2002`
- Retrieved: `(none)`
- Missing needed rows: `Finland|1991, Finland|2002`
- What to check: No rows. The model still answered a direction.

Source files: `results/baseline_no_retrieval_eval.csv`, `results/baseline_no_retrieval_answers.jsonl`

### 41. `baseline_no_retrieval` · `q0131` · aggregate

- Dataset: `co2`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, aggregate refused
- Question: What was the average cement CO2 per person of Myanmar from 2018 to 2025?
- Gold: `0.04962238975`
- Model answer: `I don't know`
- Recall hit: `n/a`
- Label: `none`
- Refused: `true` · made-up number: `false`
- Rows needed: `Myanmar|2018, Myanmar|2019, Myanmar|2020, Myanmar|2021, Myanmar|2022, Myanmar|2023, Myanmar|2024, Myanmar|2025`
- Retrieved: `(none)`
- Missing needed rows: `Myanmar|2018, Myanmar|2019, Myanmar|2020, Myanmar|2021, Myanmar|2022, Myanmar|2023, Myanmar|2024, Myanmar|2025`
- What to check: No rows. Aggregate refused, same as most RAG aggregate answers.

Source files: `results/baseline_no_retrieval_eval.csv`, `results/baseline_no_retrieval_answers.jsonl`

### 42. `baseline_no_retrieval_ai_models` · `q0291` · lookup

- Dataset: `ai_models`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, lookup gave a number with no rows
- Question: What was the parameter count of CodeT5-base?
- Gold: `220000000.0`
- Model answer: `220 million`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `true`
- Rows needed: `CodeT5-base`
- Retrieved: `(none)`
- Missing needed rows: `CodeT5-base`
- What to check: Made-up is true because a number was given with no rows. Check whether "220 million" matches the gold parameter count.

Source files: `results/baseline_no_retrieval_ai_models_eval.csv`, `results/baseline_no_retrieval_ai_models_answers.jsonl`

### 43. `baseline_no_retrieval_ai_models` · `q0323` · compare

- Dataset: `ai_models`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, compare named a model with no rows
- Question: Which model has the higher training compute, AFM-server or U-PaLM (540B)?
- Gold: `AFM-server`
- Model answer: `U-PaLM (540B)`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `true`
- Rows needed: `AFM-server, U-PaLM (540B)`
- Retrieved: `(none)`
- Missing needed rows: `AFM-server, U-PaLM (540B)`
- What to check: No rows. The model still named a model. Made-up is flagged on this AI no-retrieval run.

Source files: `results/baseline_no_retrieval_ai_models_eval.csv`, `results/baseline_no_retrieval_ai_models_answers.jsonl`

### 44. `baseline_no_retrieval_energy` · `q0182` · lookup

- Dataset: `energy`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, lookup refused
- Question: What was Austria's gas production per person in 2022?
- Gold: `742.047607421875`
- Model answer: `I don't know`
- Recall hit: `n/a`
- Label: `none`
- Refused: `true` · made-up number: `false`
- Rows needed: `Austria|2022`
- Retrieved: `(none)`
- Missing needed rows: `Austria|2022`
- What to check: Energy lookup with no rows. Refusal, not a made-up number.

Source files: `results/baseline_no_retrieval_energy_eval.csv`, `results/baseline_no_retrieval_energy_answers.jsonl`

### 45. `baseline_no_retrieval_energy` · `q0222` · compare

- Dataset: `energy`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, compare guessed the wrong country
- Question: Which country had the higher gas production per person in 2018, Poland or Hungary?
- Gold: `Hungary`
- Model answer: `Poland`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `false`
- Rows needed: `Poland|2018, Hungary|2018`
- Retrieved: `(none)`
- Missing needed rows: `Poland|2018, Hungary|2018`
- What to check: Energy compare with no rows. Check gold vs answer.

Source files: `results/baseline_no_retrieval_energy_eval.csv`, `results/baseline_no_retrieval_energy_answers.jsonl`

### 46. `baseline_no_retrieval_energy` · `q0237` · trend

- Dataset: `energy`
- Setup: storage `none`, search `none`
- Pattern: No retrieval, trend answer failed exact match
- Question: Did Trinidad and Tobago's oil production per person go up or down from 2006 to 2018?
- Gold: `down`
- Model answer: `Down.`
- Recall hit: `n/a`
- Label: `none`
- Refused: `false` · made-up number: `false`
- Rows needed: `Trinidad and Tobago|2006, Trinidad and Tobago|2018`
- Retrieved: `(none)`
- Missing needed rows: `Trinidad and Tobago|2006, Trinidad and Tobago|2018`
- What to check: Gold is `down`. The model wrote `Down.` with a capital and a period. Trend scoring uses exact match after case-fold, so the trailing period makes it wrong.

Source files: `results/baseline_no_retrieval_energy_eval.csv`, `results/baseline_no_retrieval_energy_answers.jsonl`
