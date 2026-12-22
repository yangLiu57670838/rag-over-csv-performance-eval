# Purpose: one entry point for an experiment.
# Usage: python run.py --config configs/<name>.yaml
#
# Reads the YAML, then runs the RAG steps in order. Search steps are
# alternatives picked by the config, not steps that all run every time.
#
# Offline (once per dataset + storage mode):
#   data/download.py
#   src/rag/01_load_data.py
#   src/make_questions.py          # benchmark, not part of answering
#   src/rag/02_make_chunks.py      # storage A, B, or C
#   src/rag/03_build_bm25_index.py # when search is bm25 or hybrid
#   src/rag/04_embed_chunks.py     # when search is dense or hybrid
#   src/rag/05_build_faiss_index.py
#
# Online (once per question):
#   src/rag/06_search_bm25.py      # or 07 dense, or 08 hybrid
#   src/rag/09_rerank.py           # only when the config asks for a reranker
#   src/rag/10_generate.py
#   — or, instead of search + generate —
#   src/rag/11_baseline_no_retrieval.py
#
# After the run:
#   src/rag/13_evaluate.py         # writes into results/
#
# First checks, without an LLM call:
#   python run.py --config configs/a_bm25.yaml --search-only --limit 1
#   python run.py --config configs/a_dense.yaml --search-only --limit 1
#   python run.py --config configs/a_hybrid.yaml --search-only --limit 1
#   python run.py --config configs/a_hybrid_rerank.yaml --search-only --limit 1

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
QUESTIONS_PATH = ROOT / "eval" / "questions.jsonl"
RESULTS_DIR = ROOT / "results"


def _load_module(filename, name):
    path = ROOT / "src" / "rag" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_config(path):
    with Path(path).open() as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Config {path} is empty")
    return config


def load_questions(dataset):
    if not QUESTIONS_PATH.exists():
        raise FileNotFoundError(
            "Missing eval/questions.jsonl. Run: python src/make_questions.py"
        )
    questions = []
    with QUESTIONS_PATH.open() as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            item = json.loads(line)
            if item.get("dataset") == dataset:
                questions.append(item)
    if not questions:
        raise ValueError(f"No questions for dataset {dataset!r}")
    return questions


def ensure_chunks(dataset, storage):
    make_chunks = _load_module("02_make_chunks.py", "make_chunks")
    path = make_chunks.CHUNK_DIR / f"{dataset}_{storage}.jsonl"
    if not path.exists():
        chunks = make_chunks.make_chunks(dataset, storage)
        make_chunks.write_chunks(dataset, storage, chunks)
    return path


def ensure_bm25(dataset, storage):
    bm25 = _load_module("03_build_bm25_index.py", "build_bm25_index")
    if not bm25.index_path(dataset, storage).exists():
        bm25.build_one(dataset, storage)
    return bm25


def ensure_dense(dataset, storage):
    embed = _load_module("04_embed_chunks.py", "embed_chunks")
    faiss_index = _load_module("05_build_faiss_index.py", "build_faiss_index")
    if not embed.embeddings_path(dataset, storage).exists():
        embed.build_one(dataset, storage)
    if not faiss_index.faiss_path(dataset, storage).exists():
        faiss_index.build_one(dataset, storage)
    return embed, faiss_index


def retrieve(config, question):
    search = config["search"]
    dataset = config["dataset"]
    storage = config["storage"]
    top_k = int(config.get("top_k", 5))
    if search == "bm25":
        ensure_chunks(dataset, storage)
        ensure_bm25(dataset, storage)
        search_bm25 = _load_module("06_search_bm25.py", "search_bm25")
        return search_bm25.search_dataset(question, dataset, storage, top_k)
    if search == "dense":
        ensure_chunks(dataset, storage)
        ensure_dense(dataset, storage)
        search_dense = _load_module("07_search_dense.py", "search_dense")
        hits = search_dense.search_dataset(question, dataset, storage, top_k)
    elif search == "hybrid":
        ensure_chunks(dataset, storage)
        ensure_bm25(dataset, storage)
        ensure_dense(dataset, storage)
        if config.get("rerank"):
            rerank = _load_module("09_rerank.py", "rerank")
            return rerank.search_dataset(question, dataset, storage, top_k)
        search_hybrid = _load_module("08_search_hybrid.py", "search_hybrid")
        return search_hybrid.search_dataset(question, dataset, storage, top_k)
    else:
        raise NotImplementedError(
            f"search {search!r} is not wired yet. Wired paths: bm25, dense, hybrid."
        )
    if config.get("rerank"):
        raise NotImplementedError("rerank runs only after hybrid search.")
    return hits


def run_baseline(config, item):
    baseline = config.get("baseline")
    model = config.get("model", "api")
    if baseline == "no_retrieval":
        module = _load_module("11_baseline_no_retrieval.py", "baseline_no_retrieval")
        result = module.answer_question(item["question"], model=model)
    else:
        raise ValueError(
            "search is none, so the config needs baseline: no_retrieval"
        )
    record = {
        "id": item["id"],
        "type": item["type"],
        "dataset": item["dataset"],
        "question": item["question"],
        "gold": item["answer"],
        "rows_needed": item["rows_needed"],
        "retrieved": [],
        "recall_hit": None,
        "answer": result["answer"],
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "seconds": result["seconds"],
        "model_name": result["model_name"],
        "baseline": baseline,
    }
    return record


def run_one(config, item, search_only):
    if config.get("search") in (None, "none"):
        return run_baseline(config, item)
    hits = retrieve(config, item["question"])
    record = {
        "id": item["id"],
        "type": item["type"],
        "dataset": item["dataset"],
        "question": item["question"],
        "gold": item["answer"],
        "rows_needed": item["rows_needed"],
        "retrieved": [
            {"rank": hit["rank"], "row_id": hit["row_id"], "score": hit["score"]}
            for hit in hits
        ],
        "recall_hit": all(
            row_id in {hit["row_id"] for hit in hits} for row_id in item["rows_needed"]
        )
        if item["rows_needed"]
        else None,
    }
    if search_only:
        return record
    generate = _load_module("10_generate.py", "generate")
    result = generate.generate(item["question"], hits, model=config.get("model", "api"))
    record["answer"] = result["answer"]
    record["prompt_tokens"] = result["prompt_tokens"]
    record["completion_tokens"] = result["completion_tokens"]
    record["seconds"] = result["seconds"]
    record["model_name"] = result["model_name"]
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run one RAG experiment config.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--limit", type=int, help="Answer only the first N questions.")
    parser.add_argument("--question-id", help="Answer one question id, e.g. q0001.")
    parser.add_argument(
        "--search-only",
        action="store_true",
        help="Retrieve chunks and skip the LLM call.",
    )
    args = parser.parse_args(argv)

    config = load_config(args.config)
    search = config.get("search")
    if search in (None, "none") and args.search_only:
        raise ValueError("Baselines have no search step. Drop --search-only.")

    questions = load_questions(config["dataset"])
    if args.question_id:
        questions = [item for item in questions if item["id"] == args.question_id]
        if not questions:
            raise ValueError(f"No question {args.question_id} for {config['dataset']}")
    if args.limit is not None:
        questions = questions[: args.limit]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stem = Path(args.config).stem
    suffix = "search" if args.search_only else "answers"
    out_path = RESULTS_DIR / f"{stem}_{suffix}.jsonl"

    hits = 0
    with out_path.open("w") as handle:
        for item in questions:
            record = run_one(config, item, args.search_only)
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            retrieved = ", ".join(hit["row_id"] for hit in record["retrieved"])
            extra = ""
            if not args.search_only:
                extra = f" answer={record['answer']!r}"
            if record.get("code_error"):
                extra += f" code_error={record['code_error']!r}"
            print(f"{record['id']} retrieved=[{retrieved}]{extra}")
            if record["recall_hit"]:
                hits += 1

    scored = sum(1 for item in questions if item["rows_needed"])
    print(f"wrote {len(questions)} rows -> {out_path.relative_to(ROOT)}")
    if scored and config.get("search") not in (None, "none"):
        print(f"recall@{config.get('top_k', 5)}: {hits}/{scored} questions with needed rows")

    evaluate = _load_module("13_evaluate.py", "evaluate")
    _, metric_rows, paths = evaluate.evaluate_answers(out_path, config, stem=stem)
    evaluate.print_summary(metric_rows, paths)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"run failed: {exc}", file=sys.stderr)
        sys.exit(1)
