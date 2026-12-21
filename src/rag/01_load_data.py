# Purpose: step 1. Turn a raw download into the small table every later step uses.
#
# Input:  data/raw/ CSVs from data/download.py.
# Output: a filtered table (country and year, or model, plus about 8 columns
#         in total; years from 1990 on). Also writes data/processed/<name>.csv
#         and refreshes the download log in data/README.md.
#
# Measure columns are the less famous ones (methane per person, cement,
# flaring, and so on) so the model cannot answer from memory.
# The same table feeds chunking (step 2), question building
# (src/make_questions.py), and the pandas code-tool baseline (step 12).
#
# Usage (from the repo root):
#   python src/rag/01_load_data.py
#   python src/rag/01_load_data.py --dataset co2

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
MANIFEST_PATH = RAW_DIR / "manifest.json"
README_PATH = ROOT / "data" / "README.md"

MIN_YEAR = 1990

# country + year + 8 measures. Headline totals (co2, co2_per_capita,
# population, gdp) are left out on purpose.
CO2_COLUMNS = [
    "country",
    "year",
    "methane_per_capita",
    "nitrous_oxide_per_capita",
    "cement_co2",
    "cement_co2_per_capita",
    "flaring_co2_per_capita",
    "land_use_change_co2_per_capita",
    "share_global_cement_co2",
    "temperature_change_from_n2o",
]
CO2_UNITS = {
    "methane_per_capita": "tonnes of CO₂-equivalent per person",
    "nitrous_oxide_per_capita": "tonnes of CO₂-equivalent per person",
    "cement_co2": "million tonnes",
    "cement_co2_per_capita": "tonnes per person",
    "flaring_co2_per_capita": "tonnes per person",
    "land_use_change_co2_per_capita": "tonnes per person",
    "share_global_cement_co2": "percent of global cement CO₂",
    "temperature_change_from_n2o": "degrees Celsius of warming",
}
# Short labels for data/README.md. Units stay in CO2_UNITS.
CO2_NOTES = {
    "country": "country name",
    "year": "year of the row",
    "methane_per_capita": "methane per person, including land use",
    "nitrous_oxide_per_capita": "nitrous oxide per person, including land use",
    "cement_co2": "yearly CO₂ from cement",
    "cement_co2_per_capita": "yearly cement CO₂ per person",
    "flaring_co2_per_capita": "yearly CO₂ from gas flaring, per person",
    "land_use_change_co2_per_capita": "yearly CO₂ from land-use change, per person",
    "share_global_cement_co2": "share of world cement CO₂ that year",
    "temperature_change_from_n2o": "warming from this country's nitrous oxide",
}

# Same shape as CO₂. Totals such as total_energy_per_capita_kwh are left out.
ENERGY_COLUMNS = [
    "country",
    "year",
    "coal_production_per_capita_kwh",
    "gas_production_per_capita_kwh",
    "oil_production_per_capita_kwh",
    "hydro_electricity_per_capita_kwh",
    "nuclear_electricity_per_capita_kwh",
    "other_renewables_excluding_bioenergy_electricity_per_capita_kwh",
    "electricity_carbon_intensity_gco2eq_per_kwh",
    "electricity_net_imports_twh",
]
ENERGY_UNITS = {
    "coal_production_per_capita_kwh": "kilowatt-hours per person",
    "gas_production_per_capita_kwh": "kilowatt-hours per person",
    "oil_production_per_capita_kwh": "kilowatt-hours per person",
    "hydro_electricity_per_capita_kwh": "kilowatt-hours per person",
    "nuclear_electricity_per_capita_kwh": "kilowatt-hours per person",
    "other_renewables_excluding_bioenergy_electricity_per_capita_kwh": "kilowatt-hours per person",
    "electricity_carbon_intensity_gco2eq_per_kwh": "grams of CO₂-equivalent per kilowatt-hour",
    "electricity_net_imports_twh": "terawatt-hours",
}
ENERGY_NOTES = {
    "country": "country name",
    "year": "year of the row",
    "coal_production_per_capita_kwh": "coal produced per person",
    "gas_production_per_capita_kwh": "gas produced per person",
    "oil_production_per_capita_kwh": "oil produced per person",
    "hydro_electricity_per_capita_kwh": "hydropower electricity per person",
    "nuclear_electricity_per_capita_kwh": "nuclear electricity per person",
    "other_renewables_excluding_bioenergy_electricity_per_capita_kwh": (
        "electricity from other renewables, excluding bioenergy, per person"
    ),
    "electricity_carbon_intensity_gco2eq_per_kwh": (
        "greenhouse gases per unit of generated electricity"
    ),
    "electricity_net_imports_twh": "electricity imports minus exports",
}

# One row per model. Eight columns: the model, the year, three labels,
# and three numeric metrics. Notes, abstracts, and sparse hardware fields
# are dropped. Training-set size is dropped because its unit is not the
# same on every row.
AI_KEEP = {
    "model": "Model",
    "publication_year": "Publication date",
    "organization": "Organization",
    "domain": "Domain",
    "country": "Country (of organization)",
    "parameters": "Parameters",
    "training_compute_flop": "Training compute (FLOP)",
    "citations": "Citations",
}
AI_COLUMNS = list(AI_KEEP)
AI_NUMERIC = ["parameters", "training_compute_flop", "citations"]
AI_UNITS = {
    "parameters": "parameter count",
    "training_compute_flop": "floating-point operations",
    "citations": "citation count",
}
# Raw names differ. publication_year is taken from Publication date.
# country is Country (of organization).
AI_NOTES = {
    "model": "model name",
    "publication_year": "year the model was published",
    "organization": "organization that built the model",
    "domain": "field, such as language or vision",
    "country": "country of the organization",
    "parameters": "number of parameters",
    "training_compute_flop": "compute used to train the model",
    "citations": "citations recorded for the model",
}

DATASETS = ("co2", "ai_models", "energy")
RAW_FILES = {
    "co2": "owid_co2.csv",
    "ai_models": "notable_ai_models.csv",
    "energy": "owid_energy.csv",
}


def _countries_only(frame):
    """Drop continents, income groups, and other rows that are not a country.

    In these OWID files those rows have no ISO alpha-3 code.
    """
    code = frame["iso_code"].fillna("").astype(str).str.strip()
    return frame.loc[code.str.fullmatch(r"[A-Za-z]{3}")].copy()


def _from_year(frame, year_column):
    frame = frame.copy()
    frame[year_column] = pd.to_numeric(frame[year_column], errors="coerce")
    frame = frame.loc[frame[year_column] >= MIN_YEAR].copy()
    frame[year_column] = frame[year_column].astype(int)
    return frame


def _load_country_year(name, columns):
    path = RAW_DIR / RAW_FILES[name]
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. Run: python data/download.py"
        )
    frame = pd.read_csv(path)
    missing = [column for column in columns + ["iso_code"] if column not in frame.columns]
    if missing:
        raise ValueError(f"{name} is missing columns: {', '.join(missing)}")
    frame = _countries_only(frame)
    frame = _from_year(frame, "year")
    frame = frame[columns].sort_values(["country", "year"])
    return frame.reset_index(drop=True)


def _load_ai_models():
    path = RAW_DIR / RAW_FILES["ai_models"]
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. Run: python data/download.py"
        )
    frame = pd.read_csv(path)
    renamed = frame.rename(columns={raw: kept for kept, raw in AI_KEEP.items() if kept != "publication_year"})
    if "Publication date" not in frame.columns or "Model" not in frame.columns:
        raise ValueError("AI models file is missing Model or Publication date")
    published = pd.to_datetime(frame["Publication date"], errors="coerce", format="mixed")
    renamed["publication_year"] = published.dt.year
    renamed = renamed[AI_COLUMNS]
    renamed = renamed.loc[renamed["model"].notna() & (renamed["model"].astype(str).str.strip() != "")]
    renamed = _from_year(renamed, "publication_year")
    for column in AI_NUMERIC:
        renamed[column] = pd.to_numeric(renamed[column], errors="coerce")
    renamed["model"] = renamed["model"].astype(str).str.strip()
    renamed = renamed.sort_values(["publication_year", "model"])
    return renamed.reset_index(drop=True)


def load_table(dataset):
    """Return the filtered table for co2, ai_models, or energy."""
    if dataset == "co2":
        return _load_country_year("co2", CO2_COLUMNS)
    if dataset == "energy":
        return _load_country_year("energy", ENERGY_COLUMNS)
    if dataset == "ai_models":
        return _load_ai_models()
    raise ValueError(f"Unknown dataset {dataset!r}. Choose from: {', '.join(DATASETS)}")


def _read_manifest():
    if not MANIFEST_PATH.exists():
        return None
    return json.loads(MANIFEST_PATH.read_text())


def _column_lines(columns, units, notes):
    lines = []
    for column in columns:
        note = notes[column]
        if column in units:
            lines.append(f"- `{column}`: {note} ({units[column]})")
        else:
            lines.append(f"- `{column}`: {note}")
    return lines


def write_readme(summaries):
    """Write data/README.md from the manifest and the filtered tables."""
    manifest = _read_manifest() or {}
    retrieved_at = manifest.get("retrieved_at", "unknown")
    downloaded = manifest.get("datasets", {})
    lines = [
        "# Data download log",
        "",
        "Raw CSVs live in `data/raw/` and filtered tables in `data/processed/`.",
        "Neither directory is committed. Rebuild with:",
        "",
        "```",
        "python data/download.py",
        "python src/rag/01_load_data.py",
        "```",
        "",
        f"Download date: {retrieved_at}.",
        f"Year filter: {MIN_YEAR} onward.",
        "Country tables keep rows with an ISO alpha-3 code, so continents,",
        "income groups, and world totals are dropped.",
        "",
    ]

    order = ("co2", "ai_models", "energy")
    titles = {
        "co2": "OWID CO₂ (main)",
        "ai_models": "OWID notable AI models",
        "energy": "OWID energy (optional)",
    }
    column_sets = {
        "co2": (CO2_COLUMNS, CO2_UNITS, CO2_NOTES),
        "ai_models": (AI_COLUMNS, AI_UNITS, AI_NOTES),
        "energy": (ENERGY_COLUMNS, ENERGY_UNITS, ENERGY_NOTES),
    }

    for name in order:
        lines.append(f"## {titles[name]}")
        lines.append("")
        source = downloaded.get(name)
        if source is None:
            lines.append("Not downloaded in this run.")
            lines.append("")
            continue
        lines.append(source["note"])
        lines.append("")
        lines.append(f"- Source page: {source['page']}")
        lines.append(f"- File URL: {source['url']}")
        lines.append(f"- Version: {source['version']}")
        lines.append(f"- Saved as: `data/raw/{source['filename']}`")
        lines.append(f"- sha256: `{source['sha256']}`")
        lines.append(f"- Size: {source['bytes']} bytes")
        summary = summaries.get(name)
        if summary is not None:
            lines.append(
                f"- Filtered rows: {summary['rows']} "
                f"({summary['entities']} {summary['entity_label']}, "
                f"{summary['year_min']}–{summary['year_max']})"
            )
            lines.append(f"- Filtered file: `data/processed/{name}.csv` (not committed)")
        lines.append("")
        lines.append("Columns kept:")
        lines.append("")
        columns, units, notes = column_sets[name]
        lines.extend(_column_lines(columns, units, notes))
        lines.append("")

    lines.append(
        "CO₂ and energy leave out the headline totals (CO₂ per person, "
        "population, GDP, total energy per person) so a model is less able "
        "to answer from memory. The AI table keeps parameters, training "
        "compute, and citations; those are the numeric fields with enough "
        "filled cells to score later."
    )
    lines.append("")
    lines.extend(
        [
            "## Answer labels",
            "",
            "Accuracy only says the number is right. The labels say where it came from: a retrieved cell (`quoted`), arithmetic over a complete retrieved set (`computed`), or neither (`ungrounded`). `refusal` means the model answered `I don't know`.",
            "",
            "That split is the research question. Sentence rows should raise `quoted` on lookups. Questions that need many rows should rarely be `computed`, because top-k search does not return the whole span, and the code tool should win there. A correct number with `ungrounded` is memory or a guess, which the no-retrieval run measures.",
            "",
            "Each RAG answer gets one label. The evaluator computes it from the search log and the gold rows in `eval/questions.jsonl`. The model is not asked which rows it used. Search records `question_id`, `rank`, `row_id`, and `score` for every retrieved chunk. The first matching rule below wins.",
            "",
            "- **quoted.** Lookup. The gold row is in the search log, and the answer matches that row's asked cell within 1%.",
            "- **computed.** Compare, trend, or aggregate, and every gold row is in the search log. The model did the arithmetic from those rows.",
            "- **ungrounded.** The model gave an answer, and the two rules above do not hold. This includes storage C and a partial retrieval.",
            "- **refusal.** The answer is exactly `I don't know`.",
            "",
            "`support_row_ids` records which logged rows justify the label: the matched gold row for `quoted`, all gold rows for `computed`, and none for `ungrounded` and `refusal`. The no-retrieval run and the code tool do not use these labels.",
            "",
        ]
    )
    README_PATH.write_text("\n".join(lines))


def _summarize(dataset, frame):
    if dataset == "ai_models":
        entities = frame["model"].nunique()
        entity_label = "models"
        year_column = "publication_year"
    else:
        entities = frame["country"].nunique()
        entity_label = "countries"
        year_column = "year"
    return {
        "rows": int(len(frame)),
        "entities": int(entities),
        "entity_label": entity_label,
        "year_min": int(frame[year_column].min()) if len(frame) else None,
        "year_max": int(frame[year_column].max()) if len(frame) else None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Filter raw CSVs into small tables.")
    parser.add_argument(
        "--dataset",
        choices=DATASETS,
        help="Load one dataset. Default: every file that was downloaded.",
    )
    args = parser.parse_args(argv)

    manifest = _read_manifest()
    if manifest is None:
        raise FileNotFoundError(
            "Missing data/raw/manifest.json. Run: python data/download.py"
        )
    wanted = (args.dataset,) if args.dataset else tuple(manifest["datasets"])
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    summaries = {}
    for name in wanted:
        frame = load_table(name)
        out = PROCESSED_DIR / f"{name}.csv"
        frame.to_csv(out, index=False)
        summaries[name] = _summarize(name, frame)
        summary = summaries[name]
        print(
            f"{name}: {summary['rows']} rows, "
            f"{summary['entities']} {summary['entity_label']}, "
            f"{summary['year_min']}–{summary['year_max']} -> {out.relative_to(ROOT)}"
        )
    write_readme(summaries)
    print(f"wrote {README_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"load failed: {exc}", file=sys.stderr)
        sys.exit(1)
