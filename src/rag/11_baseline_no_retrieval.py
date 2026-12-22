# Purpose: baseline, not a retrieval step. The LLM answers with no chunks.
#
# Input:  the question and the model from the config.
# Output: the model's answer, plus token counts and seconds.
#
# This measures what the model already remembers. Compare it with RAG
# to see whether search actually helped.
# This run does not use the RAG negative prompt. There are no rows.
# Next: 13_evaluate.py.
#
# Usage (from the repo root):
#   python src/rag/11_baseline_no_retrieval.py \
#     --question "What was Hungary's flaring CO2 per person in 2003?"

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SYSTEM_PROMPT = """You answer a question about a statistical dataset.

Use your own knowledge. No table rows are provided.
Reply with the answer only. No explanation.
If the question asks for a number, give that number.
If it asks which of two is larger, name the larger one.
If it asks whether a value went up or down, answer up or down.
If you do not know, answer exactly: I don't know"""


def _load_generate():
    path = Path(__file__).with_name("10_generate.py")
    spec = importlib.util.spec_from_file_location("generate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GENERATE = _load_generate()


def build_prompt(question):
    return SYSTEM_PROMPT, f"Question: {question}"


def answer_question(question, model="api"):
    system_prompt, user_message = build_prompt(question)
    return GENERATE.complete(system_prompt, user_message, model=model)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Answer one question with no retrieval.")
    parser.add_argument("--question", required=True)
    parser.add_argument("--model", default="api", choices=("api", "ollama"))
    args = parser.parse_args(argv)
    result = answer_question(args.question, model=args.model)
    print(result["answer"])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"no-retrieval baseline failed: {exc}", file=sys.stderr)
        sys.exit(1)
