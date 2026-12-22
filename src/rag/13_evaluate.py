# Purpose: step 9. Score one finished run and save it under results/.
#
# Input:  gold rows from eval/questions.jsonl, retrieved chunk ids,
#         and the model's answers (from step 10, 11, or 12).
# Output: a per-question CSV and a metrics CSV under results/.
#         Charts come later, from those CSVs.
#
# Metrics:
#   Accuracy        numeric answer within 1% of the gold value;
#                   names, up/down, and "I don't know" use exact match
#   Recall@k        did search return the rows listed in rows_needed
#   Made-up numbers a number was given when the right rows were missing,
#                   or under storage C (metadata only)
#   Refusal         unanswerable questions get "I don't know"
#   Cost and speed  tokens and seconds per question
#
# RAG answers also get one label from the search log:
#   quoted, computed, ungrounded, or refusal.
# The no-retrieval run does not use these labels.
# The draft answer is scored as-is. There is no second LLM check.
#
# Usage (from the repo root):
#   python src/rag/13_evaluate.py --config configs/a_bm25.yaml
#   python src/rag/13_evaluate.py --answers results/a_bm25_answers.jsonl

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_PATH = ROOT / "eval" / "questions.jsonl"
RESULTS_DIR = ROOT / "results"
CONFIG_DIR = ROOT / "configs"
DATASETS = ("co2", "energy", "ai_models")

REFUSAL = "I don't know"
RELATIVE_TOLERANCE = 0.01
NUMBER_RE = re.compile(
    r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
)
QUESTION_TYPES = ("lookup", "compare", "trend", "aggregate", "unanswerable")
LABELS = ("quoted", "computed", "ungrounded", "refusal")


def load_jsonl(path):
    rows = []
    with Path(path).open() as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            rows.append(json.loads(line))
    return rows


def load_questions():
    if not QUESTIONS_PATH.exists():
        raise FileNotFoundError(
            "Missing eval/questions.jsonl. Run: python src/make_questions.py"
        )
    return {item["id"]: item for item in load_jsonl(QUESTIONS_PATH)}


def load_config(path):
    with Path(path).open() as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Config {path} is empty")
    return config


def stem_from_answers(path):
    name = Path(path).stem
    for suffix in ("_answers", "_search"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def infer_config_path(answers_path):
    stem = stem_from_answers(answers_path)
    candidate = CONFIG_DIR / f"{stem}.yaml"
    if candidate.exists():
        return candidate
    for dataset in DATASETS:
        suffix = f"_{dataset}"
        if stem.endswith(suffix):
            candidate = CONFIG_DIR / f"{stem[: -len(suffix)]}.yaml"
            if candidate.exists():
                return candidate
    return None


def infer_answers_path(config_path):
    stem = Path(config_path).stem
    answers = RESULTS_DIR / f"{stem}_answers.jsonl"
    if answers.exists():
        return answers
    search = RESULTS_DIR / f"{stem}_search.jsonl"
    if search.exists():
        return search
    raise FileNotFoundError(
        f"Missing {answers.relative_to(ROOT)}. Run: python run.py --config {config_path}"
    )


def clean_text(value):
    return str(value if value is not None else "").strip()


def is_refusal(answer):
    return clean_text(answer).rstrip(".") == REFUSAL


def is_numeric_gold(gold):
    return isinstance(gold, (int, float)) and not isinstance(gold, bool)


def parse_number(answer):
    """Return the first number in the answer, or None."""
    text = clean_text(answer).replace(",", "")
    if not text or is_refusal(text):
        return None
    match = NUMBER_RE.search(text)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def numbers_close(predicted, gold):
    gold = float(gold)
    if gold == 0:
        return abs(predicted) <= RELATIVE_TOLERANCE
    return abs(predicted - gold) / abs(gold) <= RELATIVE_TOLERANCE


def answers_match(answer, gold, question_type):
    """Score the draft as-is. Numeric gold uses 1% relative error."""
    if is_numeric_gold(gold):
        predicted = parse_number(answer)
        return predicted is not None and numbers_close(predicted, gold)
    predicted = clean_text(answer)
    expected = clean_text(gold)
    if question_type == "unanswerable":
        return predicted.rstrip(".") == expected
    return predicted.casefold() == expected.casefold()


def retrieved_ids(record):
    ids = []
    for hit in record.get("retrieved") or []:
        row_id = hit.get("row_id") if isinstance(hit, dict) else hit
        if row_id is not None:
            ids.append(str(row_id))
    return ids


def recall_hit(rows_needed, found_ids):
    if not rows_needed:
        return None
    found = set(found_ids)
    return all(row_id in found for row_id in rows_needed)


def gave_number(answer):
    return parse_number(answer) is not None


def made_up_number(answer, storage, hit):
    """A number with no supporting rows, or any number under storage C."""
    if not gave_number(answer):
        return False
    if str(storage).upper() == "C":
        return True
    if hit is False:
        return True
    if hit is None:
        # Unanswerable, or a baseline with no retrieved rows.
        return True
    return False


def label_answer(question_type, answer, gold, rows_needed, found_ids, storage, baseline):
    """Return (label, support_row_ids). No-retrieval runs get no label."""
    if baseline == "no_retrieval" or str(storage).lower() in {"none", ""}:
        return None, []
    if is_refusal(answer):
        return "refusal", []
    found = set(found_ids)
    needed = [str(row_id) for row_id in rows_needed]
    storage_c = str(storage).upper() == "C"
    if (
        question_type == "lookup"
        and needed
        and needed[0] in found
        and not storage_c
        and answers_match(answer, gold, question_type)
    ):
        return "quoted", [needed[0]]
    if (
        question_type in {"compare", "trend", "aggregate"}
        and needed
        and all(row_id in found for row_id in needed)
        and not storage_c
    ):
        return "computed", list(needed)
    return "ungrounded", []


def mean(values):
    values = [value for value in values if value is not None]
    if not values:
        return None
    return sum(values) / len(values)


def rate(flags):
    flags = [flag for flag in flags if flag is not None]
    if not flags:
        return None
    return sum(1 for flag in flags if flag) / len(flags)


def score_record(record, question, config):
    gold = question["answer"]
    question_type = question["type"]
    rows_needed = list(question.get("rows_needed") or [])
    found_ids = retrieved_ids(record)
    answer = record.get("answer")
    has_answer = "answer" in record
    storage = config.get("storage", "")
    baseline = config.get("baseline") or record.get("baseline")
    search = config.get("search")
    no_retrieval = baseline == "no_retrieval" or search in (None, "none")
    hit = None if no_retrieval else recall_hit(rows_needed, found_ids)

    correct = answers_match(answer, gold, question_type) if has_answer else None
    refused = is_refusal(answer) if has_answer else None
    invented = (
        made_up_number(answer, storage, None if no_retrieval else hit)
        if has_answer
        else None
    )
    if has_answer and not no_retrieval:
        label, support = label_answer(
            question_type,
            answer,
            gold,
            rows_needed,
            found_ids,
            storage,
            baseline,
        )
    else:
        label, support = None, []

    return {
        "id": question["id"],
        "type": question_type,
        "dataset": question["dataset"],
        "question": question["question"],
        "gold": gold,
        "answer": "" if answer is None else answer,
        "correct": correct,
        "recall_hit": hit,
        "made_up_number": invented,
        "refused": refused,
        "label": label or "",
        "support_row_ids": ";".join(support),
        "retrieved_row_ids": ";".join(found_ids),
        "prompt_tokens": record.get("prompt_tokens"),
        "completion_tokens": record.get("completion_tokens"),
        "seconds": record.get("seconds"),
        "model_name": record.get("model_name", ""),
        "storage": storage,
        "search": search or "",
        "baseline": baseline or "",
    }


def summarize(rows, split):
    subset = rows if split == "overall" else [row for row in rows if row["type"] == split]
    unanswerable = [row for row in subset if row["type"] == "unanswerable"]
    scored_recall = [row["recall_hit"] for row in subset if row["recall_hit"] is not None]
    labels = {name: 0 for name in LABELS}
    for row in subset:
        if row["label"] in labels:
            labels[row["label"]] += 1
    return {
        "split": split,
        "n": len(subset),
        "accuracy": rate([row["correct"] for row in subset]),
        "recall_at_k": rate(scored_recall),
        "made_up_rate": rate([row["made_up_number"] for row in subset]),
        "refusal_rate": rate([row["refused"] for row in unanswerable]),
        "mean_prompt_tokens": mean([row["prompt_tokens"] for row in subset]),
        "mean_completion_tokens": mean([row["completion_tokens"] for row in subset]),
        "mean_seconds": mean([row["seconds"] for row in subset]),
        "quoted": labels["quoted"],
        "computed": labels["computed"],
        "ungrounded": labels["ungrounded"],
        "refusal": labels["refusal"],
    }


def format_cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: format_cell(row.get(key)) for key in fieldnames})


EVAL_FIELDS = [
    "id",
    "type",
    "dataset",
    "question",
    "gold",
    "answer",
    "correct",
    "recall_hit",
    "made_up_number",
    "refused",
    "label",
    "support_row_ids",
    "retrieved_row_ids",
    "prompt_tokens",
    "completion_tokens",
    "seconds",
    "model_name",
    "storage",
    "search",
    "baseline",
]
METRIC_FIELDS = [
    "split",
    "n",
    "accuracy",
    "recall_at_k",
    "made_up_rate",
    "refusal_rate",
    "mean_prompt_tokens",
    "mean_completion_tokens",
    "mean_seconds",
    "quoted",
    "computed",
    "ungrounded",
    "refusal",
]


def evaluate_answers(answers_path, config, stem=None):
    """Score one answers or search log. Return (eval_rows, metric_rows, paths)."""
    answers_path = Path(answers_path)
    questions = load_questions()
    records = load_jsonl(answers_path)
    if not records:
        raise ValueError(f"{answers_path} has no rows")

    scored = []
    for record in records:
        question = questions.get(record["id"])
        if question is None:
            raise KeyError(f"Question {record['id']} is not in eval/questions.jsonl")
        scored.append(score_record(record, question, config))

    metric_rows = [summarize(scored, "overall")]
    present = {row["type"] for row in scored}
    for question_type in QUESTION_TYPES:
        if question_type in present:
            metric_rows.append(summarize(scored, question_type))

    stem = stem or stem_from_answers(answers_path)
    eval_path = RESULTS_DIR / f"{stem}_eval.csv"
    metrics_path = RESULTS_DIR / f"{stem}_metrics.csv"
    write_csv(eval_path, scored, EVAL_FIELDS)
    write_csv(metrics_path, metric_rows, METRIC_FIELDS)
    return scored, metric_rows, (eval_path, metrics_path)


def print_summary(metric_rows, paths):
    overall = metric_rows[0]
    eval_path, metrics_path = paths
    print(f"wrote {eval_path.relative_to(ROOT)}")
    print(f"wrote {metrics_path.relative_to(ROOT)}")
    accuracy = overall["accuracy"]
    recall = overall["recall_at_k"]
    made_up = overall["made_up_rate"]
    refusal = overall["refusal_rate"]
    parts = [f"n={overall['n']}"]
    if accuracy is not None:
        parts.append(f"accuracy={accuracy:.3f}")
    if recall is not None:
        parts.append(f"recall@k={recall:.3f}")
    if made_up is not None:
        parts.append(f"made_up={made_up:.3f}")
    if refusal is not None:
        parts.append(f"refusal={refusal:.3f}")
    print(" ".join(parts))


def resolve_inputs(config_path, answers_path):
    if answers_path is None and config_path is None:
        raise ValueError("Pass --config or --answers.")
    if answers_path is None:
        answers_path = infer_answers_path(config_path)
    else:
        answers_path = Path(answers_path)
        if not answers_path.is_absolute():
            answers_path = (ROOT / answers_path).resolve()
    if config_path is None:
        config_path = infer_config_path(answers_path)
    config = load_config(config_path) if config_path else {}
    stem = stem_from_answers(answers_path)
    return answers_path, config, stem


def main(argv=None):
    parser = argparse.ArgumentParser(description="Score one finished experiment run.")
    parser.add_argument("--config", help="YAML config, e.g. configs/a_bm25.yaml")
    parser.add_argument("--answers", help="answers or search jsonl under results/")
    args = parser.parse_args(argv)

    answers_path, config, stem = resolve_inputs(args.config, args.answers)
    _, metric_rows, paths = evaluate_answers(answers_path, config, stem=stem)
    print_summary(metric_rows, paths)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"evaluate failed: {exc}", file=sys.stderr)
        sys.exit(1)
