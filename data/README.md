# Data download log

Raw CSVs live in `data/raw/` and filtered tables in `data/processed/`.
Neither directory is committed. Rebuild with:

```
python data/download.py
python src/rag/01_load_data.py
```

Download date: 2026-12-07.
Year filter: 1990 onward.
Country tables keep rows with an ISO alpha-3 code, so continents,
income groups, and world totals are dropped.

## OWID CO₂ (main)

OWID CO₂ and greenhouse gas emissions, country × year.

- Source page: https://catalog.ourworldindata.org/emissions/owid_co2/
- File URL: https://catalog.ourworldindata.org/garden/emissions/2026-11-10/owid_co2/owid_co2.csv
- Version: 2026-11-10
- Saved as: `data/raw/owid_co2.csv`
- sha256: `17b29f71b22bceff11989d86b89e77e33cf3034e7ed2a2a8a168436e4a99d302`
- Size: 21119886 bytes
- Filtered rows: 8028 (223 countries, 1990–2025)
- Filtered file: `data/processed/co2.csv` (not committed)

Columns kept:

- `country`: country name
- `year`: year of the row
- `methane_per_capita`: methane per person, including land use (tonnes of CO₂-equivalent per person)
- `nitrous_oxide_per_capita`: nitrous oxide per person, including land use (tonnes of CO₂-equivalent per person)
- `cement_co2`: yearly CO₂ from cement (million tonnes)
- `cement_co2_per_capita`: yearly cement CO₂ per person (tonnes per person)
- `flaring_co2_per_capita`: yearly CO₂ from gas flaring, per person (tonnes per person)
- `land_use_change_co2_per_capita`: yearly CO₂ from land-use change, per person (tonnes per person)
- `share_global_cement_co2`: share of world cement CO₂ that year (percent of global cement CO₂)
- `temperature_change_from_n2o`: warming from this country's nitrous oxide (degrees Celsius of warming)

## OWID notable AI models

One row per notable model. OWID's chart uses this Epoch AI file.

- Source page: https://ourworldindata.org/grapher/notable-ai-models
- File URL: https://epoch.ai/data/notable_ai_models.csv
- Version: notable-models CSV (no numbered release; sha256 is the snapshot)
- Saved as: `data/raw/notable_ai_models.csv`
- sha256: `05b26d3b445d1f6037aeb138ae2aed34bef5d0dc7146a512c9eb50a55ec436fc`
- Size: 2299814 bytes
- Filtered rows: 1060 (1060 models, 1990–2026)
- Filtered file: `data/processed/ai_models.csv` (not committed)

Columns kept:

- `model`: model name
- `publication_year`: year the model was published
- `organization`: organization that built the model
- `domain`: field, such as language or vision
- `country`: country of the organization
- `parameters`: number of parameters (parameter count)
- `training_compute_flop`: compute used to train the model (floating-point operations)
- `citations`: citations recorded for the model (citation count)

## OWID energy (optional)

OWID energy, country × year. Optional extra check.

- Source page: https://catalog.ourworldindata.org/energy/owid_energy/
- File URL: https://catalog.ourworldindata.org/garden/energy/2026-09-10/owid_energy/owid_energy.csv
- Version: 2026-09-10
- Saved as: `data/raw/owid_energy.csv`
- sha256: `238177564d56b21fd40caaf9572ad8f8382421899462c68952294fcce4f2eea9`
- Size: 14524837 bytes
- Filtered rows: 7731 (220 countries, 1990–2025)
- Filtered file: `data/processed/energy.csv` (not committed)

Columns kept:

- `country`: country name
- `year`: year of the row
- `coal_production_per_capita_kwh`: coal produced per person (kilowatt-hours per person)
- `gas_production_per_capita_kwh`: gas produced per person (kilowatt-hours per person)
- `oil_production_per_capita_kwh`: oil produced per person (kilowatt-hours per person)
- `hydro_electricity_per_capita_kwh`: hydropower electricity per person (kilowatt-hours per person)
- `nuclear_electricity_per_capita_kwh`: nuclear electricity per person (kilowatt-hours per person)
- `other_renewables_excluding_bioenergy_electricity_per_capita_kwh`: electricity from other renewables, excluding bioenergy, per person (kilowatt-hours per person)
- `electricity_carbon_intensity_gco2eq_per_kwh`: greenhouse gases per unit of generated electricity (grams of CO₂-equivalent per kilowatt-hour)
- `electricity_net_imports_twh`: electricity imports minus exports (terawatt-hours)

CO₂ and energy leave out the headline totals (CO₂ per person, population, GDP, total energy per person) so a model is less able to answer from memory. The AI table keeps parameters, training compute, and citations; those are the numeric fields with enough filled cells to score later.

## Answer labels

Accuracy only says the number is right. The labels say where it came from: a retrieved cell (`quoted`), arithmetic over a complete retrieved set (`computed`), or neither (`ungrounded`). `refusal` means the model answered `I don't know`.

That split is the research question. Sentence rows should raise `quoted` on lookups. Questions that need many rows should rarely be `computed`, because top-k search does not return the whole span, and the code tool should win there. A correct number with `ungrounded` is memory or a guess, which the no-retrieval run measures.

Each RAG answer gets one label. The evaluator computes it from the search log and the gold rows in `eval/questions.jsonl`. The model is not asked which rows it used. Search records `question_id`, `rank`, `row_id`, and `score` for every retrieved chunk. The first matching rule below wins.

- **quoted.** Lookup. The gold row is in the search log, and the answer matches that row's asked cell within 1%.
- **computed.** Compare, trend, or aggregate, and every gold row is in the search log. The model did the arithmetic from those rows.
- **ungrounded.** The model gave an answer, and the two rules above do not hold. This includes storage C and a partial retrieval.
- **refusal.** The answer is exactly `I don't know`.

`support_row_ids` records which logged rows justify the label: the matched gold row for `quoted`, all gold rows for `computed`, and none for `ungrounded` and `refusal`. The no-retrieval run and the code tool do not use these labels.
