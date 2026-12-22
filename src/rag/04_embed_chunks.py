# Purpose: step 4. Turn each chunk into a vector.
#
# Input:  chunk texts from 02_make_chunks.py.
# Output: one embedding per chunk, from a BGE model (sentence-transformers).
#         Saved under indexes/<dataset>_<storage>/.
#
# Used when the config search is "dense" or "hybrid".
# BM25-only runs skip this file.
# Next: 05_build_faiss_index.py.
#
# Usage (from the repo root):
#   python src/rag/04_embed_chunks.py
#   python src/rag/04_embed_chunks.py --dataset co2 --storage A

import argparse
import json
import sys
from pathlib import Path

_RAG_DIR = Path(__file__).resolve().parent
if str(_RAG_DIR) not in sys.path:
    sys.path.insert(0, str(_RAG_DIR))
import runtime  # noqa: E402  # pin OpenMP before torch / faiss

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
CHUNK_DIR = ROOT / "data" / "processed" / "chunks"
INDEX_DIR = ROOT / "indexes"

DATASETS = ("co2", "energy", "ai_models")
STORAGES = ("A", "B", "C")

# Small BGE model. Same model embeds the question in 07_search_dense.py.
MODEL_NAME = "BAAI/bge-small-en-v1.5"
# BGE v1.5 asks for this prefix on the query only, not on the chunks.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_MODEL = None
_DEVICE = None


def pick_device():
    """Pick CUDA, then MPS, then CPU.

    sentence-transformers uses the Apple GPU when MPS is available. PyTorch
    2.16 ships Metal 3.2 kernels, which macOS 14 cannot load. Probe the same
    embedding lookup the encoder uses, and fall back to CPU if that fails.
    """
    global _DEVICE
    if _DEVICE is not None:
        return _DEVICE

    if torch.cuda.is_available():
        _DEVICE = "cuda"
        return _DEVICE

    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        try:
            table = torch.nn.Embedding(4, 4).to("mps")
            ids = torch.arange(2, device="mps")
            _ = table(ids).sum().item()
            _DEVICE = "mps"
            return _DEVICE
        except Exception:
            pass

    _DEVICE = "cpu"
    return _DEVICE


def chunk_path(dataset, storage):
    return CHUNK_DIR / f"{dataset}_{storage}.jsonl"


def index_dir(dataset, storage):
    return INDEX_DIR / f"{dataset}_{storage}"


def embeddings_path(dataset, storage):
    return index_dir(dataset, storage) / "embeddings.npy"


def embed_chunks_path(dataset, storage):
    return index_dir(dataset, storage) / "embed_chunks.jsonl"


def embed_meta_path(dataset, storage):
    return index_dir(dataset, storage) / "embed_meta.json"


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


def load_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        device = pick_device()
        if device == "cpu":
            torch.set_num_threads(1)
        _MODEL = SentenceTransformer(MODEL_NAME, device=device)
        print(f"embedding model {MODEL_NAME} on {device}")
    return _MODEL


def embed_texts(texts, is_query=False):
    """Return L2-normalized float32 vectors, one row per text."""
    model = load_model()
    payload = list(texts)
    if is_query:
        payload = [QUERY_PREFIX + text for text in payload]
    vectors = model.encode(
        payload,
        batch_size=64,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=len(payload) > 32,
    )
    return np.asarray(vectors, dtype=np.float32)


def save_embeddings(dataset, storage, chunks, vectors):
    folder = index_dir(dataset, storage)
    folder.mkdir(parents=True, exist_ok=True)
    np.save(embeddings_path(dataset, storage), vectors)
    with embed_chunks_path(dataset, storage).open("w") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    meta = {
        "dataset": dataset,
        "storage": storage,
        "model": MODEL_NAME,
        "n_chunks": len(chunks),
        "dim": int(vectors.shape[1]),
        "normalized": True,
    }
    embed_meta_path(dataset, storage).write_text(json.dumps(meta, indent=2) + "\n")
    return embeddings_path(dataset, storage)


def load_embeddings(dataset, storage):
    path = embeddings_path(dataset, storage)
    chunks_file = embed_chunks_path(dataset, storage)
    if not path.exists() or not chunks_file.exists():
        raise FileNotFoundError(
            f"Missing embeddings for {dataset} {storage}. "
            "Run: python src/rag/04_embed_chunks.py "
            f"--dataset {dataset} --storage {storage}"
        )
    vectors = np.load(path)
    chunks = []
    with chunks_file.open() as handle:
        for line in handle:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    if len(chunks) != len(vectors):
        raise ValueError(
            f"{dataset} {storage}: {len(chunks)} chunks but {len(vectors)} vectors"
        )
    return chunks, vectors


def build_one(dataset, storage):
    chunks = load_chunks(dataset, storage)
    vectors = embed_texts([chunk["text"] for chunk in chunks], is_query=False)
    path = save_embeddings(dataset, storage, chunks, vectors)
    print(
        f"{dataset} {storage}: {len(chunks)} vectors, dim {vectors.shape[1]} "
        f"-> {path.relative_to(ROOT)}"
    )
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Embed chunks with BGE.")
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
        print(f"embed failed: {exc}", file=sys.stderr)
        sys.exit(1)
