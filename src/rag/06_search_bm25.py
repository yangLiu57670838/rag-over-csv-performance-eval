# Purpose: step 6a. Keyword search for one question.
#
# Input:  the question text, plus the BM25 index from step 3.
# Output: the top-k chunk ids and scores.
#
# This is one of three search choices (see also 07 and 08).
# Run it when the config says search: bm25.
# Next: 10_generate.py (no reranker on the BM25-only setup).
#
# Usage (from the repo root):
#   python src/rag/06_search_bm25.py --dataset co2 --storage A \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_bm25_module():
    path = Path(__file__).with_name("03_build_bm25_index.py")
    spec = importlib.util.spec_from_file_location("build_bm25_index", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BM25 = _load_bm25_module()


def search(question, index, top_k):
    """Return the top-k chunks for one question, highest BM25 score first."""
    chunks = index["chunks"]
    if not chunks:
        return []
    k = max(1, min(int(top_k), len(chunks)))
    scores = index["bm25"].get_scores(BM25.tokenize(question))
    ranked = sorted(range(len(chunks)), key=lambda i: float(scores[i]), reverse=True)
    hits = []
    for rank, idx in enumerate(ranked[:k], start=1):
        chunk = chunks[idx]
        hits.append(
            {
                "rank": rank,
                "row_id": chunk["row_id"],
                "title": chunk.get("title", ""),
                "text": chunk["text"],
                "score": float(scores[idx]),
                "dataset": chunk.get("dataset"),
                "storage": chunk.get("storage"),
            }
        )
    return hits


def search_dataset(question, dataset, storage, top_k):
    index = BM25.load_index(dataset, storage)
    return search(question, index, top_k)


def main(argv=None):
    parser = argparse.ArgumentParser(description="BM25 search for one question.")
    parser.add_argument("--dataset", required=True, choices=BM25.DATASETS)
    parser.add_argument("--storage", required=True, choices=BM25.STORAGES)
    parser.add_argument("--question", required=True)
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args(argv)

    hits = search_dataset(args.question, args.dataset, args.storage, args.top_k)
    for hit in hits:
        print(f"{hit['rank']}\t{hit['score']:.4f}\t{hit['row_id']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"bm25 search failed: {exc}", file=sys.stderr)
        sys.exit(1)
