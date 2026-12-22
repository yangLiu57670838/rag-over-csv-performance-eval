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
#
# Cost check before the full grid. Questions are grouped by type, so
# --limit 50 would be lookups only. --per-type 10 keeps 10 of each type.
#   python run.py --config configs/a_bm25.yaml --per-type 10
#   python run.py --config configs/baseline_no_retrieval.yaml --per-type 10
#
# Full grid (day 9). Configs default to CO2. --dataset runs the same
# storage and search on energy or AI models. --all runs every saved
# config on every dataset, skips the dropped code-tool baseline, and
# writes results/grid_metrics.csv.
#   python run.py --all
#   python run.py --all --dataset co2
#   python run.py --config configs/a_bm25.yaml --dataset energy
#   python run.py --all --resume

import argparse
import importlib.util
import json
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
_RAG_DIR = ROOT / "src" / "rag"
if str(_RAG_DIR) not in sys.path:
    sys.path.insert(0, str(_RAG_DIR))
import runtime  # noqa: E402  # pin OpenMP before faiss / torch
QUESTIONS_PATH = ROOT / "eval" / "questions.jsonl"
RESULTS_DIR = ROOT / "results"
CONFIG_DIR = ROOT / "configs"
QUESTION_TYPES = ("lookup", "compare", "trend", "aggregate", "unanswerable")
DATASETS = ("co2", "ai_models", "energy")
SKIP_CONFIGS = {"baseline_code_tool"}
_MODULES = {}


def _load_module(filename, name):
    if name in _MODULES:
        return _MODULES[name]
    path = ROOT / "src" / "rag" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _MODULES[name] = module
    return module


def load_config(path):
    with Path(path).open() as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Config {path} is empty")
    return config


def apply_seed(config):
    seed = int(config.get("seed", 0))
    random.seed(seed)
    return seed


def take_per_type(questions, per_type):
    if per_type < 1:
        raise ValueError("--per-type must be at least 1")
    picked = []
    for question_type in QUESTION_TYPES:
        subset = [item for item in questions if item["type"] == question_type]
        picked.extend(subset[:per_type])
    if not picked:
        raise ValueError("No questions left after --per-type")
    return picked


def result_stem(config_path, dataset, config_dataset):
    stem = Path(config_path).stem
    if dataset != config_dataset:
        return f"{stem}_{dataset}"
    return stem


def grid_configs():
    paths = []
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        if path.stem in SKIP_CONFIGS:
            continue
        paths.append(path)
    if not paths:
        raise FileNotFoundError("No experiment configs in configs/")
    return paths


def load_done_records(path, search_only):
    done = {}
    if not path.exists():
        return done
    with path.open() as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if search_only or "answer" in record:
                done[record["id"]] = record
    return done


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


def select_questions(config, args):
    questions = load_questions(config["dataset"])
    if args.question_id:
        questions = [item for item in questions if item["id"] == args.question_id]
        if not questions:
            raise ValueError(f"No question {args.question_id} for {config['dataset']}")
    if args.per_type is not None:
        questions = take_per_type(questions, args.per_type)
    if args.limit is not None:
        questions = questions[: args.limit]
    return questions


def run_config(config_path, args, dataset=None):
    config = load_config(config_path)
    config_dataset = config["dataset"]
    if dataset:
        if dataset not in DATASETS:
            raise ValueError(
                f"Unknown dataset {dataset!r}. Choose from: {', '.join(DATASETS)}"
            )
        config["dataset"] = dataset
    apply_seed(config)
    search = config.get("search")
    if search in (None, "none") and args.search_only:
        if args.all:
            print(
                f"skip {Path(config_path).stem} on {config['dataset']}: "
                "baseline has no search"
            )
            return None
        raise ValueError("Baselines have no search step. Drop --search-only.")

    questions = select_questions(config, args)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stem = result_stem(config_path, config["dataset"], config_dataset)
    suffix = "search" if args.search_only else "answers"
    out_path = RESULTS_DIR / f"{stem}_{suffix}.jsonl"
    done = load_done_records(out_path, args.search_only) if args.resume else {}

    hits = 0
    n_new = 0
    with out_path.open("w") as handle:
        for item in questions:
            record = done.get(item["id"])
            if record is None:
                record = run_one(config, item, args.search_only)
                n_new += 1
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            retrieved = ", ".join(hit["row_id"] for hit in record["retrieved"])
            extra = ""
            if not args.search_only:
                extra = f" answer={record['answer']!r}"
            reused = " resume" if item["id"] in done else ""
            print(f"{record['id']} retrieved=[{retrieved}]{extra}{reused}")
            if record["recall_hit"]:
                hits += 1

    scored = sum(1 for item in questions if item["rows_needed"])
    print(f"wrote {len(questions)} rows ({n_new} new) -> {out_path.relative_to(ROOT)}")
    if scored and config.get("search") not in (None, "none"):
        print(
            f"recall@{config.get('top_k', 5)}: {hits}/{scored} "
            "questions with needed rows"
        )

    evaluate = _load_module("13_evaluate.py", "evaluate")
    _, metric_rows, paths = evaluate.evaluate_answers(out_path, config, stem=stem)
    evaluate.print_summary(metric_rows, paths)
    return {
        "stem": stem,
        "dataset": config["dataset"],
        "config": Path(config_path).stem,
        "metrics": metric_rows,
        "paths": paths,
    }


def write_grid_metrics(runs):
    evaluate = _load_module("13_evaluate.py", "evaluate")
    rows = []
    for run in runs:
        if not run:
            continue
        for metric in run["metrics"]:
            row = {
                "dataset": run["dataset"],
                "config": run["config"],
                "stem": run["stem"],
            }
            row.update(metric)
            rows.append(row)
    path = RESULTS_DIR / "grid_metrics.csv"
    fieldnames = ["dataset", "config", "stem"] + evaluate.METRIC_FIELDS
    evaluate.write_csv(path, rows, fieldnames)
    print(f"wrote {path.relative_to(ROOT)}")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run one RAG experiment config.")
    parser.add_argument("--config", help="YAML config, e.g. configs/a_bm25.yaml")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run every saved config on every dataset.",
    )
    parser.add_argument(
        "--dataset",
        choices=DATASETS,
        help="Override the dataset in the config. Default configs use co2.",
    )
    parser.add_argument("--limit", type=int, help="Answer only the first N questions.")
    parser.add_argument(
        "--per-type",
        type=int,
        help="Keep the first N questions of each type. Use this for a mixed test set.",
    )
    parser.add_argument("--question-id", help="Answer one question id, e.g. q0001.")
    parser.add_argument(
        "--search-only",
        action="store_true",
        help="Retrieve chunks and skip the LLM call.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Keep answers already saved for this result file.",
    )
    args = parser.parse_args(argv)

    if args.all:
        datasets = (args.dataset,) if args.dataset else DATASETS
        runs = []
        for dataset in datasets:
            for config_path in grid_configs():
                print(f"=== {config_path.stem} | {dataset} ===")
                runs.append(run_config(config_path, args, dataset=dataset))
        if not args.search_only:
            write_grid_metrics(runs)
        return

    if not args.config:
        raise ValueError("Pass --config, or --all to run the full grid.")
    run_config(args.config, args, dataset=args.dataset)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"run failed: {exc}", file=sys.stderr)
        sys.exit(1)
