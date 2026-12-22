# Purpose: baseline. The LLM writes pandas code, and we run that code on the CSV.
#
# Input:  the question, the filtered table from 01_load_data.py,
#         and the model from the config.
# Output: the value the code printed, plus token counts and seconds.
#
# This is the strong baseline. It should beat RAG on questions that need
# many rows (averages, trends). The model does not see row chunks here.
# The table is already loaded as df. The model does not get a file path.
# Next: 13_evaluate.py.
#
# Usage (from the repo root):
#   python src/rag/12_baseline_code_tool.py --dataset co2 \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
DATASETS = ("co2", "energy", "ai_models")

SYSTEM_PROMPT = """You write pandas code that answers a question about a table.

The table is already loaded as df. pandas is already imported as pd.
Use only df. Do not read files. Do not import anything.

Reply with Python code only. Do not reply with the answer itself.
Do not use markdown.

The code must print only the answer. No explanation.
If the question asks for a number, print that number.
If it asks which of two is larger, print the larger name.
If it asks whether a value went up or down, print up or down.
If df cannot answer the question, the code must print exactly: I don't know

Example:
rows = df[(df["country"] == "Hungary") & (df["year"] == 2003)]
print(rows["flaring_co2_per_capita"].iloc[0] if len(rows) else "I don't know")"""


def _load_generate():
    path = Path(__file__).with_name("10_generate.py")
    spec = importlib.util.spec_from_file_location("generate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GENERATE = _load_generate()


def load_table(dataset):
    path = PROCESSED / f"{dataset}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path.relative_to(ROOT)}. Run: python src/rag/01_load_data.py"
        )
    return pd.read_csv(path)


def build_prompt(question, frame):
    columns = ", ".join(str(name) for name in frame.columns)
    user_message = (
        f"Columns: {columns}\n"
        f"Rows: {len(frame)}\n\n"
        f"Question: {question}"
    )
    return SYSTEM_PROMPT, user_message


def extract_code(text):
    raw = str(text or "").strip()
    if "```" not in raw:
        return raw
    parts = raw.split("```")
    for part in parts[1:]:
        block = part.strip()
        if block.lower().startswith("python"):
            block = block[6:].strip()
        if block:
            return block
    return raw


def run_code(code, frame):
    """Run the model's pandas on a copy of the table. Return printed text."""
    stdout = io.StringIO()
    namespace = {"df": frame.copy(), "pd": pd}
    with redirect_stdout(stdout):
        exec(code, namespace, namespace)  # noqa: S102
    return stdout.getvalue().strip()


def answer_question(question, dataset, model="api"):
    frame = load_table(dataset)
    system_prompt, user_message = build_prompt(question, frame)
    result = GENERATE.complete(system_prompt, user_message, model=model)
    result["model_text"] = result["answer"]
    code = extract_code(result["answer"])
    result["code"] = code
    if code.strip() == GENERATE.REFUSAL:
        result["answer"] = GENERATE.REFUSAL
        result["code_error"] = None
        return result
    try:
        printed = run_code(code, frame)
        result["answer"] = printed
        result["code_error"] = None
    except Exception as exc:
        result["answer"] = ""
        result["code_error"] = str(exc)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Answer one question with the pandas tool.")
    parser.add_argument("--dataset", required=True, choices=DATASETS)
    parser.add_argument("--question", required=True)
    parser.add_argument("--model", default="api", choices=("api", "ollama"))
    args = parser.parse_args(argv)
    result = answer_question(args.question, args.dataset, model=args.model)
    if result["code_error"]:
        raise RuntimeError(result["code_error"])
    print(result["answer"])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"code-tool baseline failed: {exc}", file=sys.stderr)
        sys.exit(1)
