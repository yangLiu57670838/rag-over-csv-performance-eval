# Purpose: step 7. Reorder the retrieved chunks with a cross-encoder.
#
# Input:  the question plus the hybrid hit list from 08_search_hybrid.py.
# Output: the same chunks in a new order, scored by a BGE reranker.
#
# The reranker reads the question and one chunk together, so it can
# rescore a short candidate list. Hybrid first returns a wider list,
# then this step keeps top_k. The question is not rewritten.
#
# Only the "hybrid + reranker" experiments use this step.
# Next: 10_generate.py.
#
# Usage (from the repo root):
#   python src/rag/09_rerank.py --dataset co2 --storage A \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_NAME = "BAAI/bge-reranker-base"
_MODEL = None


def _load_module(filename, name):
    path = Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HYBRID = _load_module("08_search_hybrid.py", "search_hybrid")
EMBED = HYBRID.DENSE_SEARCH.EMBED


def load_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import CrossEncoder

        device = EMBED.pick_device()
        if device == "cpu":
            EMBED.torch.set_num_threads(1)
        _MODEL = CrossEncoder(MODEL_NAME, device=device)
        print(f"reranker {MODEL_NAME} on {device}")
    return _MODEL


def rerank(question, hits, top_k):
    """Score each question-chunk pair and keep the top-k."""
    if not hits:
        return []
    model = load_model()
    pairs = [(question, hit["text"]) for hit in hits]
    scores = model.predict(pairs)
    ranked = sorted(
        zip(hits, scores),
        key=lambda item: (-float(item[1]), item[0]["row_id"]),
    )
    out = []
    keep = max(1, min(int(top_k), len(ranked)))
    for rank, (hit, score) in enumerate(ranked[:keep], start=1):
        item = dict(hit)
        item["retrieve_rank"] = hit["rank"]
        item["retrieve_score"] = hit["score"]
        item["rank"] = rank
        item["score"] = float(score)
        item["reranker"] = MODEL_NAME
        out.append(item)
    return out


def search_dataset(question, dataset, storage, top_k):
    index = HYBRID.BM25_SEARCH.BM25.load_index(dataset, storage)
    pool = HYBRID.candidate_k(top_k, len(index["chunks"]))
    hits = HYBRID.search_dataset(question, dataset, storage, pool)
    return rerank(question, hits, top_k)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Hybrid search, then BGE rerank.")
    parser.add_argument("--dataset", required=True, choices=HYBRID.BM25_SEARCH.BM25.DATASETS)
    parser.add_argument("--storage", required=True, choices=HYBRID.BM25_SEARCH.BM25.STORAGES)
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
        print(f"rerank failed: {exc}", file=sys.stderr)
        sys.exit(1)
