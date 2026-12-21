# Purpose: build the benchmark from the filtered CSV, before any retrieval.
#
# Input:  filtered tables in data/processed/, from src/rag/01_load_data.py.
# Output: eval/questions.jsonl
#
# Gold answers are computed with pandas. Nothing is checked by hand.
# Five types: lookup (1 row), compare (2), trend (2), aggregate (many),
# unanswerable (0). About 20% of the wording uses an alternate phrasing.
#
# Each line: id, type, question, answer, dataset, rows_needed.
# Row ids match the chunk ids used later:
#   country-year tables: "<country>|<year>"
#   AI models: the model name
#
# Usage (from the repo root):
#   python src/make_questions.py

import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT_PATH = ROOT / "eval" / "questions.jsonl"

SEED = 0
REWRITE_EVERY = 5  # 20%

# Questions ask these columns only. Headline totals are already gone.
CO2_PHRASES = {
    "methane_per_capita": "methane per person",
    "nitrous_oxide_per_capita": "nitrous oxide per person",
    "cement_co2": "cement CO2",
    "cement_co2_per_capita": "cement CO2 per person",
    "flaring_co2_per_capita": "flaring CO2 per person",
    "land_use_change_co2_per_capita": "land-use change CO2 per person",
    "share_global_cement_co2": "share of world cement CO2",
    "temperature_change_from_n2o": "warming from nitrous oxide",
}
ENERGY_PHRASES = {
    "coal_production_per_capita_kwh": "coal production per person",
    "gas_production_per_capita_kwh": "gas production per person",
    "oil_production_per_capita_kwh": "oil production per person",
    "hydro_electricity_per_capita_kwh": "hydropower electricity per person",
    "nuclear_electricity_per_capita_kwh": "nuclear electricity per person",
    "other_renewables_excluding_bioenergy_electricity_per_capita_kwh": (
        "electricity from other renewables, excluding bioenergy, per person"
    ),
    "electricity_carbon_intensity_gco2eq_per_kwh": (
        "carbon intensity of electricity"
    ),
    "electricity_net_imports_twh": "net electricity imports",
}
AI_PHRASES = {
    "parameters": "parameter count",
    "training_compute_flop": "training compute",
    "citations": "citation count",
}

# How many questions to draw. Totals stay above 300.
TARGETS = {
    "co2": {
        "lookup": 70,
        "compare": 30,
        "trend": 30,
        "aggregate": 30,
        "unanswerable": 20,
    },
    "energy": {
        "lookup": 40,
        "compare": 16,
        "trend": 16,
        "aggregate": 16,
        "unanswerable": 12,
    },
    "ai_models": {
        "lookup": 40,
        "compare": 20,
        "aggregate": 16,
        "unanswerable": 14,
    },
}


def country_year_id(country, year):
    return f"{country}|{int(year)}"


def load_processed(name):
    path = PROCESSED / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. Run: python src/rag/01_load_data.py"
        )
    return pd.read_csv(path)


def _choice(rng, items):
    return items[rng.randrange(len(items))]


def _sample(rng, items, n):
    if len(items) < n:
        raise RuntimeError(f"Need {n} items, found {len(items)}")
    return rng.sample(items, n)


def country_year_questions(dataset, frame, phrases, targets, rng):
    """Build the five question types for a country-by-year table."""
    questions = []
    columns = list(phrases)

    # Lookup: one country, one year, one filled cell.
    filled = []
    for column in columns:
        part = frame.loc[frame[column].notna() & (frame[column] != 0), ["country", "year", column]]
        for row in part.itertuples(index=False):
            filled.append((row.country, int(row.year), column, float(getattr(row, column))))
    for country, year, column, value in _sample(rng, filled, targets["lookup"]):
        questions.append(
            {
                "type": "lookup",
                "dataset": dataset,
                "answer": value,
                "rows_needed": [country_year_id(country, year)],
                "fields": {
                    "phrase": phrases[column],
                    "country": country,
                    "year": year,
                },
            }
        )

    # Compare: two countries, same year and column, different values.
    pairs = []
    for column in columns:
        part = frame.loc[frame[column].notna() & (frame[column] != 0), ["country", "year", column]]
        for year, group in part.groupby("year"):
            rows = list(group.itertuples(index=False))
            if len(rows) < 2:
                continue
            for _ in range(min(8, len(rows))):
                left, right = rng.sample(rows, 2)
                if float(getattr(left, column)) == float(getattr(right, column)):
                    continue
                winner = left.country if getattr(left, column) > getattr(right, column) else right.country
                pairs.append((left, right, int(year), column, winner))
    for left, right, year, column, winner in _sample(rng, pairs, targets["compare"]):
        questions.append(
            {
                "type": "compare",
                "dataset": dataset,
                "answer": winner,
                "rows_needed": [
                    country_year_id(left.country, year),
                    country_year_id(right.country, year),
                ],
                "fields": {
                    "phrase": phrases[column],
                    "left": left.country,
                    "right": right.country,
                    "year": year,
                },
            }
        )

    # Trend: same country and column, two years at least 5 apart.
    trends = []
    for column in columns:
        part = frame.loc[frame[column].notna() & (frame[column] != 0), ["country", "year", column]]
        for country, group in part.groupby("country"):
            rows = list(group.sort_values("year").itertuples(index=False))
            if len(rows) < 2:
                continue
            for _ in range(3):
                early, late = sorted(rng.sample(rows, 2), key=lambda row: row.year)
                if late.year - early.year < 5:
                    continue
                start = float(getattr(early, column))
                end = float(getattr(late, column))
                if start == end:
                    continue
                trends.append(
                    (country, column, int(early.year), int(late.year), "up" if end > start else "down")
                )
    for country, column, year0, year1, direction in _sample(rng, trends, targets["trend"]):
        questions.append(
            {
                "type": "trend",
                "dataset": dataset,
                "answer": direction,
                "rows_needed": [
                    country_year_id(country, year0),
                    country_year_id(country, year1),
                ],
                "fields": {
                    "phrase": phrases[column],
                    "country": country,
                    "year0": year0,
                    "year1": year1,
                },
            }
        )

    # Aggregate: mean over a complete span of 8 to 12 years.
    aggregates = []
    for column in columns:
        for country, group in frame.groupby("country"):
            series = group.set_index("year")[column]
            years = sorted(int(year) for year in series.index)
            if not years:
                continue
            for _ in range(2):
                span = rng.randint(8, 12)
                start = rng.randint(min(years), max(years))
                window = list(range(start, start + span))
                if any(year not in series.index or pd.isna(series.loc[year]) for year in window):
                    continue
                values = [float(series.loc[year]) for year in window]
                mean = sum(values) / len(values)
                if mean == 0:
                    continue
                aggregates.append((country, column, window, mean))
    for country, column, window, mean in _sample(rng, aggregates, targets["aggregate"]):
        questions.append(
            {
                "type": "aggregate",
                "dataset": dataset,
                "answer": mean,
                "rows_needed": [country_year_id(country, year) for year in window],
                "fields": {
                    "phrase": phrases[column],
                    "country": country,
                    "year0": window[0],
                    "year1": window[-1],
                },
            }
        )

    # Unanswerable: a year before the table starts.
    countries = sorted(frame["country"].unique())
    for _ in range(targets["unanswerable"]):
        country = _choice(rng, countries)
        column = _choice(rng, columns)
        questions.append(
            {
                "type": "unanswerable",
                "dataset": dataset,
                "answer": "I don't know",
                "rows_needed": [],
                "fields": {
                    "phrase": phrases[column],
                    "country": country,
                    "year": 1850,
                },
            }
        )
    return questions


def ai_questions(frame, rng):
    """AI models are one row each, so there is no year-to-year trend."""
    targets = TARGETS["ai_models"]
    questions = []
    columns = list(AI_PHRASES)

    filled = []
    for column in columns:
        part = frame.loc[frame[column].notna() & (frame[column] != 0), ["model", column]]
        for row in part.itertuples(index=False):
            filled.append((row.model, column, float(getattr(row, column))))
    for model, column, value in _sample(rng, filled, targets["lookup"]):
        questions.append(
            {
                "type": "lookup",
                "dataset": "ai_models",
                "answer": value,
                "rows_needed": [model],
                "fields": {"phrase": AI_PHRASES[column], "model": model},
            }
        )

    pairs = []
    for column in columns:
        part = frame.loc[frame[column].notna() & (frame[column] != 0), ["model", column]]
        rows = list(part.itertuples(index=False))
        for _ in range(targets["compare"] * 4):
            left, right = rng.sample(rows, 2)
            if float(getattr(left, column)) == float(getattr(right, column)):
                continue
            winner = left.model if getattr(left, column) > getattr(right, column) else right.model
            pairs.append((left.model, right.model, column, winner))
    for left, right, column, winner in _sample(rng, pairs, targets["compare"]):
        questions.append(
            {
                "type": "compare",
                "dataset": "ai_models",
                "answer": winner,
                "rows_needed": [left, right],
                "fields": {
                    "phrase": AI_PHRASES[column],
                    "left": left,
                    "right": right,
                },
            }
        )

    groups = []
    usable = frame.dropna(subset=["organization"])
    for column in columns:
        part = usable.loc[usable[column].notna() & (usable[column] != 0)]
        for (organization, year), group in part.groupby(["organization", "publication_year"]):
            if len(group) < 3:
                continue
            groups.append(
                (
                    organization,
                    int(year),
                    column,
                    group["model"].tolist(),
                    float(group[column].mean()),
                )
            )
    for organization, year, column, models, mean in _sample(rng, groups, targets["aggregate"]):
        questions.append(
            {
                "type": "aggregate",
                "dataset": "ai_models",
                "answer": mean,
                "rows_needed": list(models),
                "fields": {
                    "phrase": AI_PHRASES[column],
                    "organization": organization,
                    "year": year,
                },
            }
        )

    known = set(frame["model"].astype(str))
    made = 0
    index = 1
    while made < targets["unanswerable"]:
        name = f"Unlisted Model {index}"
        index += 1
        if name in known:
            continue
        column = _choice(rng, columns)
        questions.append(
            {
                "type": "unanswerable",
                "dataset": "ai_models",
                "answer": "I don't know",
                "rows_needed": [],
                "fields": {"phrase": AI_PHRASES[column], "model": name},
            }
        )
        made += 1
    return questions


def render(question, rewritten):
    """Turn the structured fields into the question text."""
    kind = question["type"]
    fields = question["fields"]
    dataset = question["dataset"]

    if dataset == "ai_models":
        if kind == "lookup" and not rewritten:
            return f"What was the {fields['phrase']} of {fields['model']}?"
        if kind == "lookup":
            return f"Which {fields['phrase']} is recorded for {fields['model']}?"
        if kind == "compare" and not rewritten:
            return (
                f"Which model has the higher {fields['phrase']}, "
                f"{fields['left']} or {fields['right']}?"
            )
        if kind == "compare":
            return (
                f"Between {fields['left']} and {fields['right']}, "
                f"which one has the larger {fields['phrase']}?"
            )
        if kind == "aggregate" and not rewritten:
            return (
                f"What was the average {fields['phrase']} of models from "
                f"{fields['organization']} published in {fields['year']}?"
            )
        if kind == "aggregate":
            return (
                f"For {fields['organization']} models published in {fields['year']}, "
                f"what is the mean {fields['phrase']}?"
            )
        if not rewritten:
            return f"What was the {fields['phrase']} of {fields['model']}?"
        return f"Which {fields['phrase']} is recorded for {fields['model']}?"

    if kind == "lookup" and not rewritten:
        return (
            f"What was {fields['country']}'s {fields['phrase']} in {fields['year']}?"
        )
    if kind == "lookup":
        return (
            f"In {fields['year']}, what figure is listed for "
            f"{fields['country']}'s {fields['phrase']}?"
        )
    if kind == "compare" and not rewritten:
        return (
            f"Which country had the higher {fields['phrase']} in {fields['year']}, "
            f"{fields['left']} or {fields['right']}?"
        )
    if kind == "compare":
        return (
            f"Between {fields['left']} and {fields['right']}, whose "
            f"{fields['phrase']} was larger in {fields['year']}?"
        )
    if kind == "trend" and not rewritten:
        return (
            f"Did {fields['country']}'s {fields['phrase']} go up or down "
            f"from {fields['year0']} to {fields['year1']}?"
        )
    if kind == "trend":
        return (
            f"From {fields['year0']} to {fields['year1']}, did "
            f"{fields['phrase']} in {fields['country']} go up or down?"
        )
    if kind == "aggregate" and not rewritten:
        return (
            f"What was the average {fields['phrase']} of {fields['country']} "
            f"from {fields['year0']} to {fields['year1']}?"
        )
    if kind == "aggregate":
        return (
            f"For {fields['country']}, what is the mean {fields['phrase']} "
            f"across {fields['year0']} through {fields['year1']}?"
        )
    if not rewritten:
        return (
            f"What was {fields['country']}'s {fields['phrase']} in {fields['year']}?"
        )
    return (
        f"In {fields['year']}, what figure is listed for "
        f"{fields['country']}'s {fields['phrase']}?"
    )


def build_questions():
    rng = random.Random(SEED)
    drafted = []
    drafted.extend(
        country_year_questions(
            "co2", load_processed("co2"), CO2_PHRASES, TARGETS["co2"], rng
        )
    )
    drafted.extend(
        country_year_questions(
            "energy", load_processed("energy"), ENERGY_PHRASES, TARGETS["energy"], rng
        )
    )
    drafted.extend(ai_questions(load_processed("ai_models"), rng))

    records = []
    for index, item in enumerate(drafted, start=1):
        rewritten = index % REWRITE_EVERY == 0
        records.append(
            {
                "id": f"q{index:04d}",
                "type": item["type"],
                "question": render(item, rewritten),
                "answer": item["answer"],
                "dataset": item["dataset"],
                "rows_needed": item["rows_needed"],
                "rewritten": rewritten,
            }
        )
    return records


def write_questions(records):
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# One JSON object per line. Loader skips lines that start with #.",
        "# Fields: id, type, question, answer, dataset, rows_needed, rewritten",
    ]
    for record in records:
        lines.append(json.dumps(record, ensure_ascii=False))
    OUT_PATH.write_text("\n".join(lines) + "\n")


def main():
    records = build_questions()
    write_questions(records)
    counts = {}
    for record in records:
        counts[record["type"]] = counts.get(record["type"], 0) + 1
    rewritten = sum(1 for record in records if record["rewritten"])
    print(f"wrote {len(records)} questions to {OUT_PATH.relative_to(ROOT)}")
    print("by type:", ", ".join(f"{name} {counts[name]}" for name in sorted(counts)))
    print(f"rewritten: {rewritten} ({rewritten / len(records):.0%})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"make_questions failed: {exc}", file=sys.stderr)
        sys.exit(1)
