# Purpose: step 3. Build a keyword index over the chunks.
#
# Input:  chunk texts from 02_make_chunks.py.
# Output: a BM25 index (rank_bm25), saved under indexes/.
#
# Used when the config search is "bm25" or "hybrid".
# Dense search does not need this file.
# Next at question time: 06_search_bm25.py.
#
# Usage (from the repo root):
#   python src/rag/03_build_bm25_index.py
#   python src/rag/03_build_bm25_index.py --dataset co2 --storage A

import argparse
import json
import pickle
import re
import sys
from pathlib import Path

from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[2]
CHUNK_DIR = ROOT / "data" / "processed" / "chunks"
INDEX_DIR = ROOT / "indexes"

DATASETS = ("co2", "energy", "ai_models")
STORAGES = ("A", "B", "C")
TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text):
    """Lowercase word tokens. Hungary's and Hungary both yield hungary."""
    return TOKEN.findall(str(text).lower())


def chunk_path(dataset, storage):
    return CHUNK_DIR / f"{dataset}_{storage}.jsonl"


def index_dir(dataset, storage):
    return INDEX_DIR / f"{dataset}_{storage}"


def index_path(dataset, storage):
    return index_dir(dataset, storage) / "bm25.pkl"


def load_chunks(dataset, storage):
    path = chunk_path(dataset, storage)
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. Run: python src/rag/02_make_chunks.py"
        )
    chunks = []
    with path.open() as handle:
        for line in handle:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    if not chunks:
        raise ValueError(f"No chunks in {path.relative_to(ROOT)}")
    return chunks


def build_index(chunks):
    tokenized = [tokenize(chunk["text"]) for chunk in chunks]
    return BM25Okapi(tokenized), tokenized


def save_index(dataset, storage, chunks, bm25, tokenized):
    folder = index_dir(dataset, storage)
    folder.mkdir(parents=True, exist_ok=True)
    path = index_path(dataset, storage)
    payload = {
        "dataset": dataset,
        "storage": storage,
        "chunks": chunks,
        "tokenized": tokenized,
        "bm25": bm25,
    }
    with path.open("wb") as handle:
        pickle.dump(payload, handle)
    return path


def load_index(dataset, storage):
    path = index_path(dataset, storage)
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. "
            "Run: python src/rag/03_build_bm25_index.py "
            f"--dataset {dataset} --storage {storage}"
        )
    with path.open("rb") as handle:
        return pickle.load(handle)


def build_one(dataset, storage):
    chunks = load_chunks(dataset, storage)
    bm25, tokenized = build_index(chunks)
    path = save_index(dataset, storage, chunks, bm25, tokenized)
    print(
        f"{dataset} {storage}: {len(chunks)} chunks -> {path.relative_to(ROOT)}"
    )
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a BM25 index over chunks.")
    parser.add_argument("--dataset", choices=DATASETS)
    parser.add_argument("--storage", choices=STORAGES)
    args = parser.parse_args(argv)

    datasets = (args.dataset,) if args.dataset else DATASETS
    storages = (args.storage,) if args.storage else STORAGES
    for dataset in datasets:
        for storage in storages:
            build_one(dataset, storage)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"bm25 index failed: {exc}", file=sys.stderr)
        sys.exit(1)
