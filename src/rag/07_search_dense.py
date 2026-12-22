# Purpose: step 6b. Vector search for one question.
#
# Input:  the question text, embedded with the same BGE model as step 4,
#         plus the FAISS index from step 5.
# Output: the top-k nearest chunk ids and scores.
#
# Run it when the config says search: dense.
# The question is not rewritten. BGE only gets its retrieval prefix.
# Next: 10_generate.py.
#
# Usage (from the repo root):
#   python src/rag/07_search_dense.py --dataset co2 --storage A \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import sys
from pathlib import Path

_RAG_DIR = Path(__file__).resolve().parent
if str(_RAG_DIR) not in sys.path:
    sys.path.insert(0, str(_RAG_DIR))
import runtime  # noqa: E402  # pin OpenMP before faiss / torch

ROOT = Path(__file__).resolve().parents[2]


def _load_module(filename, name):
    path = Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EMBED = _load_module("04_embed_chunks.py", "embed_chunks")
FAISS_INDEX = _load_module("05_build_faiss_index.py", "build_faiss_index")


def search(question, chunks, index, top_k):
    """Return the top-k chunks for one question, highest cosine score first."""
    if not chunks:
        return []
    k = max(1, min(int(top_k), len(chunks)))
    query = EMBED.embed_texts([question], is_query=True)
    scores, ids = index.search(query, k)
    hits = []
    for rank, (idx, score) in enumerate(zip(ids[0], scores[0]), start=1):
        if idx < 0:
            continue
        chunk = chunks[int(idx)]
        hits.append(
            {
                "rank": rank,
                "row_id": chunk["row_id"],
                "title": chunk.get("title", ""),
                "text": chunk["text"],
                "score": float(score),
                "dataset": chunk.get("dataset"),
                "storage": chunk.get("storage"),
            }
        )
    return hits


def search_dataset(question, dataset, storage, top_k):
    chunks, _vectors = EMBED.load_embeddings(dataset, storage)
    index = FAISS_INDEX.load_index(dataset, storage)
    if index.ntotal != len(chunks):
        raise ValueError(
            f"{dataset} {storage}: FAISS has {index.ntotal} vectors, "
            f"but {len(chunks)} chunks"
        )
    return search(question, chunks, index, top_k)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dense search for one question.")
    parser.add_argument("--dataset", required=True, choices=EMBED.DATASETS)
    parser.add_argument("--storage", required=True, choices=EMBED.STORAGES)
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
        print(f"dense search failed: {exc}", file=sys.stderr)
        sys.exit(1)
