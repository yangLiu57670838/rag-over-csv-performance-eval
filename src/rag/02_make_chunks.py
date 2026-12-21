# Purpose: step 2. Turn table rows into the text that search will index.
# This is the storage comparison. A config chooses one mode.
#
# Input:  filtered table from 01_load_data.py.
# Output: data/processed/chunks/<dataset>_<storage>.jsonl
#         one chunk per row for A and B, each with its source row id.
#         Storage C is one description of the dataset, with no numbers.
#
#   A  Raw rows. Title, the column header once, then the cells.
#   B  Same title, then one sentence that states every value.
#   C  Metadata only. What the dataset covers and the column names.
#
# Row ids match eval/questions.jsonl:
#   country-year tables: "<country>|<year>"
#   AI models: the model name
#   storage C: "metadata"
#
# Usage (from the repo root):
#   python src/rag/02_make_chunks.py
#   python src/rag/02_make_chunks.py --dataset co2 --storage A

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
CHUNK_DIR = PROCESSED / "chunks"

STORAGES = ("A", "B", "C")


def _load_data_module():
    path = Path(__file__).with_name("01_load_data.py")
    spec = importlib.util.spec_from_file_location("load_data", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LOAD = _load_data_module()

DATASET_SPEC = {
    "co2": {
        "columns": LOAD.CO2_COLUMNS,
        "units": LOAD.CO2_UNITS,
        "notes": LOAD.CO2_NOTES,
        "measures": LOAD.CO2_COLUMNS[2:],
        "about": "This dataset covers emissions by country and year.",
    },
    "energy": {
        "columns": LOAD.ENERGY_COLUMNS,
        "units": LOAD.ENERGY_UNITS,
        "notes": LOAD.ENERGY_NOTES,
        "measures": LOAD.ENERGY_COLUMNS[2:],
        "about": "This dataset covers energy by country and year.",
    },
    "ai_models": {
        "columns": LOAD.AI_COLUMNS,
        "units": LOAD.AI_UNITS,
        "notes": LOAD.AI_NOTES,
        "measures": [
            "publication_year",
            "organization",
            "domain",
            "country",
            "parameters",
            "training_compute_flop",
            "citations",
        ],
        "about": "This dataset covers notable AI models, one row per model.",
    },
}


def load_table(dataset):
    path = PROCESSED / f"{dataset}.csv"
    if path.exists():
        return pd.read_csv(path)
    return LOAD.load_table(dataset)


def row_id(dataset, row):
    if dataset == "ai_models":
        return str(row["model"])
    return f"{row['country']}|{int(row['year'])}"


def title_of(dataset, row):
    if dataset == "ai_models":
        return str(row["model"])
    return f"{row['country']}, {int(row['year'])}"


def format_value(value):
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return format(value, ".10g")
    return str(value)


def chunk_a(dataset, row, columns):
    """Title, header once, then the cells."""
    title = title_of(dataset, row)
    header = ", ".join(columns)
    cells = ", ".join(format_value(row[column]) for column in columns)
    text = f"{title}\n{header}\n{cells}"
    return title, text


# Spoken labels for storage B. Documentation notes are too stiff for a sentence.
SENTENCE = {
    "methane_per_capita": ("methane per person", "tonnes of CO2-equivalent per person"),
    "nitrous_oxide_per_capita": ("nitrous oxide per person", "tonnes of CO2-equivalent per person"),
    "cement_co2": ("cement CO2", "million tonnes"),
    "cement_co2_per_capita": ("cement CO2 per person", "tonnes per person"),
    "flaring_co2_per_capita": ("flaring CO2 per person", "tonnes per person"),
    "land_use_change_co2_per_capita": ("land-use change CO2 per person", "tonnes per person"),
    "share_global_cement_co2": ("share of world cement CO2", "percent"),
    "temperature_change_from_n2o": ("warming from nitrous oxide", "degrees Celsius"),
    "coal_production_per_capita_kwh": ("coal production per person", "kilowatt-hours per person"),
    "gas_production_per_capita_kwh": ("gas production per person", "kilowatt-hours per person"),
    "oil_production_per_capita_kwh": ("oil production per person", "kilowatt-hours per person"),
    "hydro_electricity_per_capita_kwh": ("hydropower electricity per person", "kilowatt-hours per person"),
    "nuclear_electricity_per_capita_kwh": ("nuclear electricity per person", "kilowatt-hours per person"),
    "other_renewables_excluding_bioenergy_electricity_per_capita_kwh": (
        "electricity from other renewables excluding bioenergy, per person",
        "kilowatt-hours per person",
    ),
    "electricity_carbon_intensity_gco2eq_per_kwh": (
        "carbon intensity of electricity",
        "grams of CO2-equivalent per kilowatt-hour",
    ),
    "electricity_net_imports_twh": ("net electricity imports", "terawatt-hours"),
    "publication_year": ("publication year", ""),
    "organization": ("organization", ""),
    "domain": ("domain", ""),
    "country": ("country", ""),
    "parameters": ("parameter count", ""),
    "training_compute_flop": ("training compute", "FLOP"),
    "citations": ("citation count", ""),
}


def _clause(row, column):
    value = row[column]
    if pd.isna(value) or format_value(value) == "":
        return None
    label, unit = SENTENCE[column]
    shown = format_value(value)
    if unit:
        shown = f"{shown} {unit}"
    return f"its {label} was {shown}"


def _join(clauses):
    if len(clauses) == 1:
        return clauses[0]
    return ", ".join(clauses[:-1]) + f", and {clauses[-1]}"


def chunk_b(dataset, row, spec):
    """Same title as A, then one sentence with every filled value."""
    title = title_of(dataset, row)
    clauses = []
    for column in spec["measures"]:
        clause = _clause(row, column)
        if clause:
            clauses.append(clause)
    if dataset == "ai_models":
        if not clauses:
            sentence = f"{row['model']} has no recorded values in this table."
        else:
            sentence = f"{row['model']}: {_join(clauses)}."
    elif not clauses:
        sentence = (
            f"In {int(row['year'])}, {row['country']} has no recorded values in this table."
        )
    else:
        # First clause uses the country name. Later clauses keep "its".
        clauses[0] = clauses[0].replace("its ", f"{row['country']}'s ", 1)
        sentence = f"In {int(row['year'])}, {_join(clauses)}."
    return title, f"{title}\n{sentence}"


def chunk_c(dataset, spec):
    """One description. Column names only, no cell values."""
    columns = ", ".join(spec["columns"])
    text = (
        f"{spec['about']}\n"
        f"Columns: {columns}.\n"
        "This description stores no cell values."
    )
    return "metadata", text


def make_chunks(dataset, storage):
    """Return chunks for one dataset and one storage mode."""
    if dataset not in DATASET_SPEC:
        raise ValueError(f"Unknown dataset {dataset!r}")
    if storage not in STORAGES:
        raise ValueError(f"Unknown storage {storage!r}")
    spec = DATASET_SPEC[dataset]
    if storage == "C":
        title, text = chunk_c(dataset, spec)
        return [
            {
                "row_id": "metadata",
                "title": title,
                "text": text,
                "dataset": dataset,
                "storage": "C",
            }
        ]

    frame = load_table(dataset)
    chunks = []
    for _, row in frame.iterrows():
        if storage == "A":
            title, text = chunk_a(dataset, row, spec["columns"])
        else:
            title, text = chunk_b(dataset, row, spec)
        chunks.append(
            {
                "row_id": row_id(dataset, row),
                "title": title,
                "text": text,
                "dataset": dataset,
                "storage": storage,
            }
        )
    return chunks


def write_chunks(dataset, storage, chunks):
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    path = CHUNK_DIR / f"{dataset}_{storage}.jsonl"
    with path.open("w") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Turn filtered rows into chunks.")
    parser.add_argument("--dataset", choices=tuple(DATASET_SPEC))
    parser.add_argument("--storage", choices=STORAGES)
    args = parser.parse_args(argv)

    datasets = (args.dataset,) if args.dataset else tuple(DATASET_SPEC)
    storages = (args.storage,) if args.storage else STORAGES
    for dataset in datasets:
        for storage in storages:
            chunks = make_chunks(dataset, storage)
            path = write_chunks(dataset, storage, chunks)
            print(f"{dataset} {storage}: {len(chunks)} chunks -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"make_chunks failed: {exc}", file=sys.stderr)
        sys.exit(1)
