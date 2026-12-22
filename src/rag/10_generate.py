# Purpose: step 8. Ask the LLM to answer from the retrieved chunks.
#
# Input:  the question, the chunk texts from search (and rerank, if used),
#         and the model named in the config (one API model, or a small
#         local model via Ollama).
# Output: the model's answer text, plus token counts and seconds.
#
# The prompt uses only the retrieved text. The question is not rewritten.
# No tools in this step.
# The no-retrieval and code-tool baselines are steps 11 and 12.
# Next: 13_evaluate.py.
#
# Payload, in order:
#   1. System instruction, including the negative rule.
#   2. Retrieved chunks, each with its source row id.
#   3. The original question.
#
# API model: OPENAI_API_KEY, optional OPENAI_BASE_URL and OPENAI_MODEL.
# These can live in the repo-root .env file. That file is gitignored.
# Local model: Ollama, optional OLLAMA_MODEL (default llama3.2).

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT / ".env"

# Refusal scoring looks for this exact string (see 13_evaluate.py).
REFUSAL = "I don't know"

SYSTEM_PROMPT = """You answer a question about a statistical table.

Use only the rows inside <context>. Do not use outside knowledge. Do not supply a number, a name, or a year that is not written there.

The row_id line is an identifier, not a value. Read the numbers from the row text under it.

Compare two values only when both numbers are written in the context. Do not average, sum, or judge a trend unless every row the question needs is present. If the context has no numbers, or any needed row is missing, answer exactly: I don't know

Reply with the answer only. No explanation.
If the question asks for a number, give that number.
If it asks which of two is larger, name the larger one.
If it asks whether a value went up or down, answer up or down.
If you cannot answer from the context, answer exactly: I don't know"""


def build_prompt(question, chunks):
    """Return (system_prompt, user_message) for one question.

    chunks: search results in rank order. Each item is a dict with
    "row_id" and "text". text is the chunk body (title line plus the row).
    The question must be the original benchmark question.
    """
    blocks = []
    for chunk in chunks:
        row_id = str(chunk.get("row_id", "")).strip()
        text = str(chunk.get("text", "")).strip()
        blocks.append(f"[row_id: {row_id}]\n{text}")
    if blocks:
        context = "\n\n".join(blocks)
    else:
        context = "(no rows retrieved)"
    user_message = (
        "<context>\n"
        f"{context}\n"
        "</context>\n\n"
        f"Question: {question}"
    )
    return SYSTEM_PROMPT, user_message


def _clean_answer(text):
    cleaned = str(text or "").strip()
    if cleaned.rstrip(".") == REFUSAL:
        return REFUSAL
    return cleaned


def load_env(path=ENV_PATH):
    """Load KEY=VALUE lines from .env. Existing environment values win."""
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


def _call_api(system_prompt, user_message):
    load_env()
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "model is api, but OPENAI_API_KEY is not set. "
            "Put it in .env, or run with model: ollama."
        )
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model_name = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model_name,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    }
    last_error = None
    body = None
    for attempt in range(4):
        request = urllib.request.Request(
            f"{base}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            last_error = RuntimeError(f"API call failed ({exc.code}): {detail}")
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 3:
                raise last_error from exc
        except urllib.error.URLError as exc:
            last_error = RuntimeError(f"API call failed: {exc}")
            if attempt == 3:
                raise last_error from exc
        time.sleep(2 ** attempt)
    if body is None:
        raise last_error
    choice = body["choices"][0]["message"]["content"]
    usage = body.get("usage") or {}
    return {
        "answer": _clean_answer(choice),
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or 0),
        "model_name": model_name,
    }


def _call_ollama(system_prompt, user_message):
    load_env()
    try:
        import ollama
    except ImportError as exc:
        raise RuntimeError("The ollama package is not installed.") from exc
    model_name = os.environ.get("OLLAMA_MODEL", "llama3.2")
    body = ollama.chat(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        options={"temperature": 0},
    )
    message = body.get("message") or {}
    return {
        "answer": _clean_answer(message.get("content")),
        "prompt_tokens": int(body.get("prompt_eval_count") or 0),
        "completion_tokens": int(body.get("eval_count") or 0),
        "model_name": model_name,
    }


def complete(system_prompt, user_message, model="api"):
    """Call the configured model with an explicit prompt pair."""
    started = time.perf_counter()
    if model == "ollama":
        result = _call_ollama(system_prompt, user_message)
    elif model == "api":
        result = _call_api(system_prompt, user_message)
    else:
        raise ValueError(f"Unknown model {model!r}. Use api or ollama.")
    result["seconds"] = time.perf_counter() - started
    result["system_prompt"] = system_prompt
    result["user_message"] = user_message
    return result


def generate(question, chunks, model="api"):
    """Call the configured model and return the answer plus cost fields."""
    system_prompt, user_message = build_prompt(question, chunks)
    return complete(system_prompt, user_message, model=model)
