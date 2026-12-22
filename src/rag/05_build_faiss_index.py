# Purpose: step 5. Store the chunk vectors for nearest-neighbour search.
#
# Input:  embeddings from 04_embed_chunks.py.
# Output: a FAISS index under indexes/, aligned with chunk ids.
#
# Vectors are already L2-normalized, so inner product is cosine similarity.
# Next at question time: 07_search_dense.py (or 08_search_hybrid.py).
#
# Usage (from the repo root):
#   python src/rag/05_build_faiss_index.py
#   python src/rag/05_build_faiss_index.py --dataset co2 --storage A

import argparse
import importlib.util
import sys
from pathlib import Path

_RAG_DIR = Path(__file__).resolve().parent
if str(_RAG_DIR) not in sys.path:
    sys.path.insert(0, str(_RAG_DIR))
import runtime  # noqa: E402  # pin OpenMP before faiss

import faiss
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def _load_embed_module():
    path = Path(__file__).with_name("04_embed_chunks.py")
    spec = importlib.util.spec_from_file_location("embed_chunks", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EMBED = _load_embed_module()


def faiss_path(dataset, storage):
    return EMBED.index_dir(dataset, storage) / "faiss.index"


def build_index(vectors):
    vectors = np.asarray(vectors, dtype=np.float32)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return index


def save_index(dataset, storage, index):
    path = faiss_path(dataset, storage)
    path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(path))
    return path


def load_index(dataset, storage):
    path = faiss_path(dataset, storage)
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. "
            "Run: python src/rag/05_build_faiss_index.py "
            f"--dataset {dataset} --storage {storage}"
        )
    return faiss.read_index(str(path))


def build_one(dataset, storage):
    chunks, vectors = EMBED.load_embeddings(dataset, storage)
    index = build_index(vectors)
    path = save_index(dataset, storage, index)
    print(
        f"{dataset} {storage}: {index.ntotal} vectors -> {path.relative_to(ROOT)}"
    )
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a FAISS index from embeddings.")
    parser.add_argument("--dataset", choices=EMBED.DATASETS)
    parser.add_argument("--storage", choices=EMBED.STORAGES)
    args = parser.parse_args(argv)

    datasets = (args.dataset,) if args.dataset else EMBED.DATASETS
    storages = (args.storage,) if args.storage else EMBED.STORAGES
    for dataset in datasets:
        for storage in storages:
            build_one(dataset, storage)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"faiss index failed: {exc}", file=sys.stderr)
        sys.exit(1)
