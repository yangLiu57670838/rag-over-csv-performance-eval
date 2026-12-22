# Purpose: step 6c. Combine keyword search and vector search.
#
# Input:  results from 06_search_bm25.py and 07_search_dense.py
#         for the same question.
# Output: one merged top-k list (both hit lists, scores combined).
#
# BM25 scores and cosine scores are on different scales, so the merge
# uses reciprocal rank fusion: each list votes 1 / (60 + rank).
# Each method first returns a wider candidate list, then the merge
# keeps the top-k. The question is not rewritten.
#
# Run it when the config says search: hybrid.
# Next: 09_rerank.py if a reranker is on, otherwise 10_generate.py.
#
# Usage (from the repo root):
#   python src/rag/08_search_hybrid.py --dataset co2 --storage A \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RRF_K = 60


def _load_module(filename, name):
    path = Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BM25_SEARCH = _load_module("06_search_bm25.py", "search_bm25")
DENSE_SEARCH = _load_module("07_search_dense.py", "search_dense")


def candidate_k(top_k, n_chunks):
    """Pull a wider list from each method so the merge can reorder."""
    want = max(int(top_k) * 4, 20)
    return max(1, min(want, n_chunks))


def rrf_score(rank):
    return 1.0 / (RRF_K + rank)


def merge_hits(bm25_hits, dense_hits, top_k):
    """Fuse two ranked lists. A row found by both methods gets both votes."""
    fused = {}
    for hit in bm25_hits:
        row_id = hit["row_id"]
        item = dict(hit)
        item["bm25_rank"] = hit["rank"]
        item["bm25_score"] = hit["score"]
        item["dense_rank"] = None
        item["dense_score"] = None
        item["score"] = rrf_score(hit["rank"])
        fused[row_id] = item
    for hit in dense_hits:
        row_id = hit["row_id"]
        if row_id in fused:
            fused[row_id]["dense_rank"] = hit["rank"]
            fused[row_id]["dense_score"] = hit["score"]
            fused[row_id]["score"] += rrf_score(hit["rank"])
        else:
            item = dict(hit)
            item["bm25_rank"] = None
            item["bm25_score"] = None
            item["dense_rank"] = hit["rank"]
            item["dense_score"] = hit["score"]
            item["score"] = rrf_score(hit["rank"])
            fused[row_id] = item

    ranked = sorted(
        fused.values(),
        key=lambda item: (
            -item["score"],
            item["bm25_rank"] if item["bm25_rank"] is not None else 10**9,
            item["dense_rank"] if item["dense_rank"] is not None else 10**9,
            item["row_id"],
        ),
    )
    hits = []
    for rank, item in enumerate(ranked[: max(1, int(top_k))], start=1):
        item["rank"] = rank
        hits.append(item)
    return hits


def search_dataset(question, dataset, storage, top_k):
    index = BM25_SEARCH.BM25.load_index(dataset, storage)
    pool = candidate_k(top_k, len(index["chunks"]))
    bm25_hits = BM25_SEARCH.search(question, index, pool)
    dense_hits = DENSE_SEARCH.search_dataset(question, dataset, storage, pool)
    return merge_hits(bm25_hits, dense_hits, top_k)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Hybrid search for one question.")
    parser.add_argument("--dataset", required=True, choices=BM25_SEARCH.BM25.DATASETS)
    parser.add_argument("--storage", required=True, choices=BM25_SEARCH.BM25.STORAGES)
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
        print(f"hybrid search failed: {exc}", file=sys.stderr)
        sys.exit(1)
